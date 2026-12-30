"""Package the inspected PA4-S geometry, offline viewer, drawings and print plates."""
import csv,hashlib,json,zipfile,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def load(name):return json.loads((root/name).read_text('utf8'))
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(n,files,prefix):
    dest=root/(n+'.zip')
    with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for k in sorted(files):z.write(root/k,prefix+k)
    with zipfile.ZipFile(dest) as z:
        assert len(z.namelist())==len(set(files)) and z.testzip() is None
        assert sum(n.endswith('.3mf') for n in z.namelist())==21
    print(n,len(files),round(dest.stat().st_size/1.e6,1),'MB',flush=True)
def run():
    assert digest(root/'B05-PA4-S.sc')==load('evidence/build.json')['sha256']['B05-PA4-S.sc']
    assert digest(root/'Robot.html')==load('evidence/phone-check.json')['html_sha256']
    assert load('evidence/routine-clash.json')['clear'] and load('evidence/ground.json')['clear'] and load('evidence/routine-check.json')['clear']
    data=load('print/catalog.json')
    assert data['quantity']==101 and data['runs']==33
    for r in data['parts']:assert digest(root/'print'/r['file'])==r['sha256']
    for r in data['plates']:assert digest(root/'print'/r['model3mf'])==r['sha256_3mf']
    def files(*patterns):
        return {p.relative_to(root).as_posix() for a in patterns for p in root.glob(a) if p.is_file()}
    kit=files('print/plates/*.3mf','print/plates/*.svg','print/*.svg','print/README.md','print/changes.csv','print/catalog.json','BOM.csv')
    guide=root/'print'/'QUICKSTART.txt'
    guide.write_text('PA4-S | K1 Max · 0.4 mm\n오른쪽 R01~05와 R07, 왼쪽 L01~05와 L07은 각각 두 번, 몸통 C01~09는 한 번 인쇄합니다.\n07은 TPU 발바닥, 나머지는 Hyper PLA입니다. 자세한 배치는 README.md와 각 판의 SVG에 있습니다.\n3MF에는 출력 조건이 없습니다. 슬라이서에서 지지대, 소재와 첫 층을 확인하세요.\nMG996R 저속 보행은 계산으로 평가했고 실물 시험 전입니다. 몸통을 지지한 상태로 무부하 시험하세요.\n',encoding='utf-8-sig')
    kit.add('print/QUICKSTART.txt')
    write('PA4-S-K1-Max',kit,'PA4-S-K1-Max/')
    uses=['build','cad','collisions','delivery','electronics','fasteners','forms','frame','ground_audit','history','kin','leg','pack','paths','prepare','presenter','replay','routine_check','routine_clash','routine_load','routines','shoulder','surface','torque','visor','shortleg','walkbench','motor_screen','pack_small']
    names=kit|{'source/'+q+'.py' for q in uses}|files('*.md','*.png','*.sc','Robot.html','WalkBench.html','Walk.csv','evidence/*.json','evidence/*.csv','source/requirements.txt','print/*.py','print/parts/*.stl','viewer/*.py','viewer/*.css','viewer/*.html','viewer/*.js','viewer/*.json','viewer/*.png','viewer/vendor/*')
    names={k for k in names if not k.startswith(('evidence/heel','evidence/repairtop','evidence/top','evidence/stem','evidence/fixedframe','evidence/shin','evidence/sub','viewer/incremental'))}
    for category in ['unit','frame']:
        v=digest(root/(category+'.json'))
        assert load('evidence/torque.json')['snapshots_sha256'][category]==v==load('evidence/routine-clash.json')[category+'_sha256']
    assert load('evidence/torque.json')['cycle']['unbalanced_count']==0
    assert len(load('evidence/native.json'))==1044
    assert len(load('evidence/viewer-check.json')['auto'])==26
    assert sum(x.endswith('.stl') for x in names)==59
    for k in names:
        p=root/k
        if p.suffix=='.md':
            for u in re.findall(r'\]\(([^)]+)\)',p.read_text('utf8')):
                if not u.startswith('http'):assert (p.parent/u.split('#')[0]).resolve().relative_to(root).as_posix() in names,(k,u)
    (root/'SHA256SUMS.txt').write_text(''.join(digest(root/k)+'  '+k+'\n' for k in sorted(names)),'utf8')
    names.add('SHA256SUMS.txt')
    write('B05-PA4-S',names,'B05-PA4-S/')
if __name__=='__main__':run()
