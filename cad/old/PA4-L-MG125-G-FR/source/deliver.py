from pathlib import Path
import csv,hashlib,json,zipfile,re
D=Path(__file__).resolve().parents[1]
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def get(f):return json.loads((D/f).read_bytes())
def validate():
    parts=get('checks/parts.json')
    g=D.parent/'PA4-L-MG125-G/evidence'
    assert all(h(g/n)==v for n,v in parts['source'].items())
    names=set()
    weights=0
    for key,plate in parts['plates'].items():
        r=get('slices/'+key+'.json')
        assert h(D/plate['file'])==r['plate']==plate['sha256']
        assert h(D/'profiles'/('MG125-G-'+key+'.json'))==r['process']
        assert r['first_layer_for_all']
        assert set(r['per_part_g'])=={q['id'] for q in plate['items']}
        for q in plate['items']:
            n=q['id']
            part=parts['parts'][n]
            assert n not in names and part['plate']==key and h(D/part['file'])==part['sha256']
            names.add(n)
        weights+=r['net_g']
        if key=='FR06':continue
        f,=(D/'Gcode').glob(key+'*.gcode')
        check=get('checks/'+key+'.json')
        assert h(f)==check['sha256']==r['gcode_sha256'] and check['status']=='file_checks_passed'
        assert r['layers']==check['layers'] and check['nozzle_C']==220 and check['bed_C']==50
    assert len(names)==25 and len(list((D/'Gcode').glob('*')))==5
    clear=get('checks/clearance.json')
    for k in ('Flank1','Flank2','Roof1','Roof2'):
        assert clear[k]['core_check']==dict(model=0,removable=0) and clear[k]['square_2_5']['removable']==0
    assert len([q for q in clear if 'Ear' in q])==12
    for f in D.glob('*.md'):
        for ref in re.findall(r'\]\(([^)]+)\)',f.read_text()):
            if not ref.startswith('http'):assert (D/ref.split('#')[0]).exists(),(f,ref)
    for f in ('START.html','Motor-Fit.html','BOM-FR.csv','ASSEMBLY-FR.md','README.md','Parts-FR.csv'):
        assert (D/f).stat().st_size>200
    print('verified',len(names),'parts',weights,flush=True)
def deliver():
    validate()
    files=[f for f in D.rglob('*') if f.is_file() and f.suffix.lower() in ('.html','.md','.csv','.gcode','.stl','.3mf','.png','.svg','.json')]
    manifest=D/'SHA256SUMS.txt'
    manifest.write_text(''.join(f'{h(f)}  {f.relative_to(D).as_posix()}\n' for f in sorted(files)),encoding='utf-8')
    files.append(manifest)
    out=D.parent/'PA4-L-MG125-G-FR-K1-Max.zip'
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5)as z:
        for f in sorted(files):z.write(f,f.relative_to(D.parent).as_posix())
    with zipfile.ZipFile(out)as z:
        assert len(z.namelist())==len(files) and z.testzip() is None
        for f in files:
            k=f.relative_to(D.parent).as_posix()
            assert hashlib.sha256(z.read(k)).hexdigest()==h(f),k
    print(out,len(files),out.stat().st_size)
if __name__=='__main__':deliver()
