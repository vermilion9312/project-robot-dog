"""Bundle native design, neutral exchange, viewer, printing layouts and diagnostic data."""
from cad import *
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
def digest(p):
    with p.open('rb') as inp:return hashlib.file_digest(inp,'sha256').hexdigest()
def run():
    assert read('evidence/build.json')['sha256']==digest(D/'FR.sc')
    marked=digest(OUT/'mesh.json')
    assert read('evidence/audit.json')['mesh_sha256']==read('print/catalog.json')['source_sha256']==marked
    assert marked in (D/'Robot.html').read_text('utf8')
    assert read('viewer/whole/qa.json')['html']==digest(D/'Robot.html')
    assert marked in (D/'Leg.html').read_text('utf8')
    include=['FR.sc','FR.step','Robot.html','Leg.html','BOM.csv','PROJECT.md','reference/HTD-45H.stp','reference/PlasticHorn.stp']
    paths=[D/p for p in include]
    paths.extend(p for p in (D/'source').glob('*.py') if p.stem not in ('forms','delivery','surface'))
    paths.extend(p for p in (D/'viewer').rglob('*') if p.is_file() and '.cache' not in p.parts and p.suffix in ('','.py','.js','.png','.html','.css','.json'))
    paths.extend(p for p in (D/'print').rglob('*') if p.is_file() and p.suffix.lower()!='.zip')
    paths.extend(p for p in (D/'reference').glob('*.jpg') if p.name.startswith('HTD-45H'))
    paths.extend(p for p in OUT.glob('*') if p.is_file() and '.cache' not in p.parts and p.suffix in ('.json','.csv') and p.stem not in ('mesh','quick'))
    assert len(set(paths))==len(paths)
    checks=D/'SHA256SUMS.txt'
    checks.write_text(''.join(digest(p)+'  '+p.relative_to(D).as_posix()+'\n' for p in sorted(paths)),'utf8')
    bundle=D/'PA4-L-HTD-FR.zip'
    with ZipFile(bundle,'w',compression=ZIP_DEFLATED,compresslevel=4) as z:
        for p in [checks]+sorted(paths):z.write(p,p.relative_to(D).as_posix())
    with ZipFile(bundle) as z:
        assert z.testzip() is None and all(p in z.namelist() for p in include)
        assert len([p for p in z.namelist() if p.endswith('.stl')])==24
        assert len([p for p in z.namelist() if p.endswith('.3mf')])==read('print/catalog.json')['runs']
        print('Verified',len(z.namelist()),'files',bundle.stat().st_size,'bytes')
if __name__=='__main__':run()
