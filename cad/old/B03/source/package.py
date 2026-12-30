"""Cross-check the deliverables before packing. No machine, payment or network commands."""
from cad import *
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,re,csv
from PIL import Image,ImageSequence
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def package():
    a=read('evidence/build.json');c=read('evidence/contact.json')
    assert a['sc']==sha(D/'B03.sc')==c['sc'] and a['step']==sha(D/'B03.step')
    assert c['clear'] and not c['unresolved'] and len(c['frames'])==49
    assert all(x[2]<=1e-7 for x in c['refined_bores']) and len(c['refined_bores'])>=40
    assert not any(x['blocked_in_sequence'] for x in read('evidence/service.json'))
    assert len(read('evidence/variants.json'))==6 and len(read('evidence/webs.json'))==2
    assert len(read('evidence/load.json')['cycles'])>=408
    assert len(read('evidence/fastening.json')['inserts'])==33
    assert len(read('evidence/fastening.json')['bolts'])==43
    assert len(read('model.json')['bodies'])==189 and len(read('model.json')['steps'])==10
    im=Image.open(D/'Motion.gif');assert im.n_frames==49
    ims=[hashlib.sha256(frame.convert('RGB').tobytes()).digest() for frame in ImageSequence.Iterator(im)]
    assert ims[0]!=ims[24] and len(set(ims))>=25
    for name in ['Studio.png','Preview.png']:Image.open(D/name).verify()
    p=D/'print';cat=read('print/catalog.json')
    assert cat['quantity']==len(list((p/'parts').glob('*.stl')))==24
    assert len(list((p/'plates').glob('*.stl')))==len(cat['plates'])==7
    for row in cat['plates']:assert sha(p/'plates'/(row['id']+'.stl'))==row['sha256']
    for row in cat['plates']:assert sha(p/'plates'/(row['id']+'.3mf'))==row['sha256_3mf']
    audit=read('print/fit-audit.json')
    assert [len(audit[k]) for k in ('insert','bearing','horn')]==[33,4,3]
    assert len(audit['bearing623'])==2 and len(audit['journal'])==2 and audit['jig_pitch_mm']==109
    assert read('print/layer-audit.json')['no_overlap']==0
    assert read('print/layer-audit.json')['sections']>1501
    assert len(read('parts.json'))==24
    for row in read('parts.json'):assert (p/row['file']).is_file()
    Image.open(D/'Comparison.png').verify()
    Image.open(D/'Shoulder.png').verify()
    assert read('evidence/wiring.json')['clear']
    assert len(list((D/'print'/'shoulder').glob('*.3mf')))==3
    assert read('evidence/step-import.json')['closed']==189
    assert len(read('evidence/turning.json'))==3
    for item in p.rglob('*.3mf'):
        with ZipFile(item) as f:assert f.testzip() is None
    trial,=list(p.rglob('*.gcode'))
    t=read(trial.with_name('check.json'))
    assert sha(trial)==t['sha256'] and t['status']=='file_checks_passed' and t['through_regions']==10
    for file in D.rglob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',file.read_text('utf8')):
            if '://' not in link:assert (file.parent/link.split('#')[0]).exists(),(file,link)
    with ZipFile(p/'fit'/'B03-FIT.3mf') as f:assert f.testzip() is None
    paths=[p for p in sorted(D.rglob('*')) if p.is_file() and not p.name.startswith('precision.') and p.name not in ('mesh.json','dev.json','dev2.json','test.log','SHA256.txt') and p.suffix not in ('.bak','.pyc') and '__pycache__' not in p.parts and '.qa' not in p.parts and not p.name.endswith('.sc.lock')]
    record=D/'SHA256.txt'
    record.write_text(''.join(sha(p)+'  '+p.relative_to(D).as_posix()+'\n' for p in paths),'utf8')
    archive=D.parent/'B03-kit.zip'
    with ZipFile(archive,'w',compression=ZIP_DEFLATED,compresslevel=5) as f:
        for p in paths+[record]:f.write(p,p.relative_to(D.parent).as_posix())
    with ZipFile(archive) as f:
        assert f.testzip() is None
        for p in paths:assert hashlib.sha256(f.read(p.relative_to(D.parent).as_posix())).hexdigest()==sha(p)
        print('Passed',len(f.namelist()),'files.',archive.stat().st_size,'bytes.',sha(archive))
if __name__=='__main__':package()
