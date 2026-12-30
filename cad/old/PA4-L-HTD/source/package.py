"""Bundle generated CAE/CAD/print files after checking provenance and ZIP integrity."""
from pathlib import Path
import json, hashlib, zipfile
from cad import D
def digest(f):
    with f.open('rb') as r:return hashlib.file_digest(r,'sha256').hexdigest()
def bundle():
    def read(p):return json.loads((D/p).read_text('utf-8-sig'))
    files={}
    for name in ('Robot.html','Leg.html','PROJECT.md','TORQUE.md','BALANCE.md','BOM.csv','FR.sc','PA4-L-HTD.sc','PA4-L-HTD.step'):
        path=D/name
        assert path.stat().st_size>30,name
        files[name]=path
    mesh=digest(D/'evidence/mesh.json')
    rear=digest(D/'evidence/rear.json')
    loads=digest(D/'evidence/loads.json')
    build=read('evidence/full-build.json')
    qa=read('viewer/whole/qa.json')
    assert qa['html']==digest(D/'Robot.html') and not qa['errors'] and qa['loads']==loads==read('evidence/loads-check.json')['dataHash']
    assert build['closed'] and build['bodies']==build['step_breps']==1276 and not build['warnings'] and not build['errors']
    assert all(build['sha256'][k]==digest(D/k) for k in ['PA4-L-HTD.sc','FR.sc','PA4-L-HTD.step'])
    info=read('evidence/loads.json')['source']
    assert read('evidence/roll-balance.json')['loadsHash']==loads
    assert all(row['maxErrorDeg']<.04 for row in read('viewer/whole/finish/After.json'))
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
    for folder in ['source','reference','viewer','print','evidence']:
        for p in sorted((D/folder).rglob('*')):
            if not p.is_file() or any(part.startswith('.') or part=='__pycache__' for part in p.relative_to(D).parts):continue
            name=p.relative_to(D).as_posix()
            if p.suffix in {'.log','.bak','.pyc','.tmp'}:continue
            if folder=='evidence' and (p.parent!=D/'evidence' or p.name in ['full-rear-mesh.json']):continue
            if folder=='viewer' and p.parent==D/'viewer' and (p.suffix=='.png' or p.name=='qa.json'):continue
            files[name]=p
    sums={n:digest(f) for n,f in files.items()}
    for key,subset in [('PA4-L-HTD-K1-Max',[k for k in files if k.startswith('print/') or k in ('BOM.csv','evidence/bolts.csv')]),('PA4-L-HTD',list(files))]:
        path=D/(key+'.zip');tmp=path.with_suffix('.zip.tmp')
        manifest=''.join(sums[n]+'  '+n+'\n' for n in sorted(subset))
        with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
            for n in subset:z.write(files[n],n)
            z.writestr('SHA256SUMS',manifest.encode('utf8'))
        with zipfile.ZipFile(tmp) as z:
            assert z.testzip() is None
            for n in subset:
                if n in ('Robot.html','PA4-L-HTD.step','PA4-L-HTD.sc','BOM.csv') or n.endswith('.3mf'):
                    assert hashlib.sha256(z.read(n)).hexdigest()==sums[n]
        tmp.replace(path)
        print(key,len(subset),path.stat().st_size,digest(path),flush=True)
if __name__=='__main__':bundle()

