"""Final digital checks and portable handoff, run inside B04."""
from cad import *
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,re,csv
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def pack():
    build=read('evidence/build.json')
    for n,v in build['sha256'].items():assert sha(D/n)==v
    assert build['sha256']['B04.sc'].encode() in (D/'Start.html').read_bytes()
    for ext in ['step','sc']:
        r=read('evidence/'+ext+'-import.json')
        assert r['bodies']==1010 and r['closed'] and r['volume_difference']<.00001
    assert len(read('evidence/poses.json'))==33
    assert len(read('evidence/joints.json')['joints'])==36
    assert read('evidence/collisions.json')['clear'] and read('evidence/trim.json')['clear']
    m=read('model.json');b=m['bodies']
    assert {x['id'] for x in b}==read('evidence/native.json').keys()
    assert len(b)==1010 and len([x for x in b if x['id'].endswith('_Servo')])==12
    assert sum(q['category']=='print' for q in b)==111
    assert sum(q['category']=='bolt' for q in b)==224
    parts=read('parts.json');panel=read('print/catalog.json')
    assert len(parts)==panel['unique']==63 and sum(x['quantity'] for x in parts)==panel['quantity']==111
    assert max(x['error_pct'] for x in parts)<.269
    assert len(read('print/fit-audit.json')['insert'])==184
    layers=read('print/layer-audit.json')
    assert layers['no_overlap']==0
    for x in layers['parts']:
        assert sha(D/'print/parts'/(x['id']+'.stl'))==x['sha256']
    with (D/'print/checklist.csv').open('r',encoding='utf-8-sig') as f:
        rows=list(csv.reader(f))[1:]
    actual=Counter(k for x in rows for k in x[1].split())
    assert len(rows)==35 and actual==Counter({x['id']:x['quantity'] for x in parts}),(len(rows),actual)
    panels=list((D/'print/plates').glob('*.3mf'))
    assert len(panels)==21
    for path in D.rglob('*.3mf'):
        with ZipFile(path) as z:assert z.testzip() is None
    for f in D.rglob('*.md'):
        for v in re.findall(r'\]\(([^)]+)\)',f.read_text('utf8')):
            if v.startswith(('http','#','mailto')):continue
            assert (f.parent/v.split('#')[0]).exists(),(f,v)
    files=[x for x in sorted(D.rglob('*')) if x.is_file() and x.suffix not in {'.bak','.log','.pyc'} and x.relative_to(D).as_posix() not in {'mesh.json','frame.json','unit.json','SHA256SUMS.txt'} and not any(p.startswith('.') or p=='__pycache__' for p in x.relative_to(D).parts)]
    sums=D/'SHA256SUMS.txt';sums.write_text(''.join(sha(p)+'  '+p.relative_to(D).as_posix()+'\n' for p in files),encoding='utf8')
    target=D.parent/'B04-kit.zip'
    with ZipFile(target,'w',compression=ZIP_DEFLATED,compresslevel=4) as z:
        for p in [*files,sums]:z.write(p,p.relative_to(D.parent).as_posix())
    with ZipFile(target) as z:
        assert not z.testzip()
        assert len(z.namelist())==len(files)+1
        for name,val in build['sha256'].items():assert hashlib.sha256(z.read('B04/'+name)).hexdigest()==val
    print('Verified',len(files)+1,'files',target.stat().st_size,'bytes',flush=True)
if __name__=='__main__':pack()
