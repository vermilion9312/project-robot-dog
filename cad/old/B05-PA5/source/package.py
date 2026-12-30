"""Portable CAD and K1 Max production files. No cache or printer commands."""
from pathlib import Path
import json,hashlib,zipfile,re
root=Path(__file__).resolve().parents[1]
def read(s):return json.loads((root/s).read_text("utf-8-sig"))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def package():
    build=read('evidence/build.json');qa=read('evidence/viewer.json');parts=read('print/catalog.json')
    assert build['closed'] and build['warnings']==0 and build['errors']==0 and build['joints']==44 and build['bodies']==qa['parts']==1120
    assert parts['quantity']==109 and parts['unique']==63 and parts['runs']==33
    for item in parts['parts']:assert sha(root/'print'/item['file'])==item['sha256']
    assert not qa['errors'] and qa['offline'] and qa['loop']
    assert read('evidence/routine-clash.json')['clear'] and read('evidence/cycle.json')['samples']==4812
    for f,d in {**build['sha256'],**qa['sha256'],**qa['screenshots']}.items():assert sha(root/f)==d,f
    names=set()
    for pat in ['*.md','*.csv','*.png','*.sc','Robot.html','fit/*','bench/**/*','print/**/*','evidence/*.csv','evidence/*.json','source/*.py','source/requirements.txt','viewer/*','viewer/vendor/*']:
        for p in root.glob(pat):
            if not p.is_file() or p.name.startswith('.') or p.name in ('fit.json','roundtrip.py','refresh.py','ground_audit.py','routine_check.py','routine_load.py','routines.py','paths.py') or '__pycache__' in p.parts:continue
            names.add(p.relative_to(root).as_posix())
    for name in names:
        if name.endswith('.md'):
            for u in re.findall(r'\]\(([^)]+)\)',(root/name).read_text('utf8')):
                if u.startswith(('https://','http://')):continue
                p=((root/name).parent/u.split('#')[0]).resolve()
                assert p.is_dir() or p.relative_to(root).as_posix() in names,(name,u)
    files=sorted(names)
    digests={p:sha(root/p) for p in files}
    (root/'SHA256SUMS.txt').write_text(''.join(v+'  '+k+'\n' for k,v in digests.items()),encoding='utf8')
    files.append('SHA256SUMS.txt')
    path=root/'B05-PA5-K1-Max.zip'
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for name in files:z.write(root/name,'B05-PA5/'+name)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None and len(z.namelist())==len(files)
        assert sum(p.endswith('.3mf') for p in z.namelist())==23
        assert sum(p.endswith('.stl') for p in z.namelist())==71
    print('Verified',path.name,len(files),'files',round(path.stat().st_size/1e6,1),'MB')
if __name__=='__main__':package()
