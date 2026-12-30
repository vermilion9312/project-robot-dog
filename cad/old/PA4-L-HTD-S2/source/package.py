"""Bundle generated CAE/CAD/print files after checking provenance and ZIP integrity."""
from pathlib import Path
import json, hashlib, zipfile
from cad import D
def digest(f):
    with f.open('rb') as r:return hashlib.file_digest(r,'sha256').hexdigest()
def bundle():
    def read(p):return json.loads((D/p).read_text('utf-8-sig'))
    files={}
    for name in ('Robot.html','Leg.html','PROJECT.md','TORQUE.md','BOM.csv','FR.sc','PA4-L-HTD-S2.sc','PA4-L-HTD-S2.step'):
        path=D/name
        assert path.stat().st_size>30,name
        files[name]=path
    mesh=digest(D/'evidence/mesh.json')
    rear=digest(D/'evidence/rear.json')
    loads=digest(D/'evidence/loads.json')
    build=read('evidence/full-build.json')
    qa=read('viewer/whole/qa.json')
    assert qa['html']==digest(D/'Robot.html') and not qa['errors'] and qa['loads']==loads==read('evidence/loads-check.json')['dataHash']
    assert build['closed'] and build['bodies']==build['step_breps']==1344 and not build['warnings'] and not build['errors']
    assert all(build['sha256'][k]==digest(D/k) for k in ['PA4-L-HTD-S2.sc','FR.sc','PA4-L-HTD-S2.step'])
    info=read('evidence/loads.json')['source']
    for filename,record in read('evidence/positions.json').items():
        assert record['solids']==8 and record['sha256']==digest(D/('Cartridge/S-'+filename+'.sc'))
    spring=read('evidence/cartridge.json')
    path=read('evidence/driver.json')
    assert spring['source']==mesh and len(spring['tests'])==49 and not spring['interference']
    assert path['mesh']==mesh and not path['hits']
    preload=read('evidence/mount-spring.json')
    assert preload['source']==mesh and not preload['hits'] and len(preload['travel_mm'])==30
    assert digest(D/'evidence/light-slice.json')==info['lightSlice']
    assert digest(D/'evidence/cartridge-net.json')==info['cartridgeNet']
    assert digest(D/'print/R/plates/R-01.3mf')==read('evidence/cartridge-net.json')['sha256']
    for k,filename in [('gait','routines'),('trajectory','torque-paths'),('process','weight-test-Balance')]:
        assert digest(D/'evidence'/(filename+'.json'))==info[k]
    assert read('evidence/s2-margin.json')['source']==loads
    assert read('evidence/virtual-work.json')['violations']==0
    light=read('evidence/light-slice.json')
    assert digest(D/light['preset'])==light['preset_sha256']
    for plate,stats in light['plates'].items():
        assert digest(D/'print/C/plates'/(plate+'.stl'))==stats['sha256']==read('evidence/normal-slice.json')['plates'][plate]['sha256']
    # Top shell and bridge are unchanged from the previous HTD design.
    assert info['mesh']==mesh and info['rear']==rear==read('print/C/catalog.json')['rear_sha256']
    assert qa['rear']['hash']==rear and read('evidence/guard-gap.json')['mesh_sha256']==mesh
    native=read('evidence/full-native.json')
    parts={prefix+row['id']:row for row in read('evidence/loads-mass.json')['parts']
           for prefix in ([''] if row['group']=='Chassis' else ['FR_','RR_','FL_','RL_'])}
    assert set(parts)-set(native)=={'loom','adhesives'}
    assert max(abs(body['volume']-parts[n]['volume_mm3']) for n,body in native.items())<.012
    assert abs(sum(x['g'] for x in parts.values())-1000*read('evidence/loads.json')['kg'])<1e-6
    assert read('evidence/guard-gap.json')['lower_bound_mm']>0.
    for name in ['leg-fit','body-fit','peak-leg','peak-body']:
        rec=read('evidence/'+name+'.json')
        assert rec['mesh_sha256']==mesh and not rec.get('remaining') and not rec.get('unique_hits')
        if 'body' in name: assert rec['rear_sha256']==rear
        if 'peak' in name: assert rec['loads_sha256']==loads
    for side in 'RL':
        assert read('print/'+side+'/catalog.json')['source_sha256']==mesh
    for folder in ['Cartridge','source','reference','viewer','print','evidence']:
        for p in sorted((D/folder).rglob('*')):
            if not p.is_file() or any(part.startswith('.') or part=='__pycache__' for part in p.relative_to(D).parts):continue
            name=p.relative_to(D).as_posix()
            if p.suffix in {'.log','.bak','.pyc','.tmp'} or p.name.startswith('full-coil') or p.name in ['stance_test.py','hk_trial.py','finish_check.py']:continue
            if folder=='viewer' and p.suffix=='.png':
                prev=D.parent/'PA4-L-HTD-S'/p.relative_to(D)
                if prev.exists() and digest(prev)==digest(p) and p.name not in ['section-detail.png','section-overview.png']:continue
            if folder=='evidence' and (p.parent!=D/'evidence' or p.name in ['full-rear-mesh.json']):continue
            if folder=='viewer' and ('finish' in p.parts or p.name=='finish_check.py'): continue
            if folder=='viewer' and p.parent==D/'viewer' and (p.suffix=='.png' or p.name=='qa.json'):continue
            files[name]=p
    sums={n:digest(f) for n,f in files.items()}
    for key,subset in [('PA4-L-HTD-S2-K1-Max',[k for k in files if k.startswith('print/') or k in ('BOM.csv','evidence/bolts.csv','evidence/light-slice.json','evidence/weight-test-Balance.json','evidence/weight-test-Compare.json','evidence/normal-slice.json','evidence/cartridge-net.json','evidence/mount-spring.json','viewer/whole/Tension.png','viewer/whole/TensionSection.png','viewer/whole/Spring.png','viewer/whole/SpringSection.png','viewer/whole/Spring-kit.png','viewer/whole/Whole.png')]),('PA4-L-HTD-S2',list(files))]:
        path=D/(key+'.zip');tmp=path.with_suffix('.zip.tmp')
        manifest=''.join(sums[n]+'  '+n+'\n' for n in sorted(subset))
        with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
            for n in subset:z.write(files[n],n,compress_type=zipfile.ZIP_STORED if n.endswith(('.3mf','.png','.sc')) else zipfile.ZIP_DEFLATED)
            z.writestr('SHA256SUMS',manifest.encode('utf8'))
        with zipfile.ZipFile(tmp) as z:
            assert z.testzip() is None
            for n in subset:
                if n in ('Robot.html','PA4-L-HTD-S2.step','PA4-L-HTD-S2.sc','BOM.csv') or n.endswith('.3mf'):
                    assert hashlib.sha256(z.read(n)).hexdigest()==sums[n]
        tmp.replace(path)
        print(key,len(subset),path.stat().st_size,digest(path),flush=True)
if __name__=='__main__':bundle()

