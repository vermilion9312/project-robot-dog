"""Assemble verified hand-off without CAD caches, test scratch files or legacy outputs."""
from pathlib import Path
import hashlib,json,zipfile,csv,os,sys
D=Path(__file__).resolve().parents[1]
os.chdir(D)
def data(f):return json.loads(Path(f).read_text('utf8'))
def digest(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def bundle(dst,files):
    with zipfile.ZipFile(dst,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for p in sorted(set(map(Path,files))):
            assert p.is_file(),p
            z.write(p,'B05-PA3/'+p.as_posix(),compress_type=zipfile.ZIP_STORED if p.suffix in ('.png','.3mf','.sc') else zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dst) as z:
        assert z.testzip() is None
        print(dst,len(z.namelist()),Path(dst).stat().st_size,flush=True)
def readcsv(p):
    with Path(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f))[1:]

def plates():
    c=data('print/catalog.json')
    assert c['quantity']==97 and not c['sliced'] and c['unique']==57
    assert sum(i['repeat'] for i in c['plates'])==c['runs']
    delta=data('evidence/changes.json')
    active=set(delta['reprint'])
    rows=[]
    share=['print/Knee-Fit.3mf','print/Bridge-Fit.3mf','print/README.md','BOM.csv','evidence/bolts.csv','evidence/recess.csv','FlushSection.png','Joints.png','Bridge.png','print/changes.md']
    kit=share+[Path('print/parts')/(n+'.stl') for n in sorted(active)]
    whole=share+['print/Pan-Fit.3mf','print/A-Fit.3mf','print/F09.svg','print/catalog.json','evidence/flat-bottom.csv','FlatSection.png','Underside.png']
    for plate in c['plates']:
        path=Path('print')/plate['model3mf']
        assert digest(path)==plate['sha256_3mf']
        assert max(plate['dimensions'][:2])<282.01
        group=[path,Path('print')/plate['preview'],Path('print')/plate['supportPreview']]
        whole.extend(group)
        tag=plate['id']
        for preview in group[1:]:
            raw=preview.read_text('utf8')
            if 'B05-PA　' in raw:preview.write_text(raw.replace('B05-PA　','B05-PA3　'),'utf8')
        rows.append(f"| [{tag}]({plate['model3mf']}) | {plate['name']} | {plate['colorName']} · {plate['material']} | {plate['repeat']} | [배치]({plate['preview']}) · [하향면]({plate['supportPreview']}) |")
    for r in c['parts']: assert digest(Path('print')/r['file'])==r['sha256']
    Path('print/README.md').write_text(f"""# B05-PA3 · Creality K1 Max

[기존 기체의 교체 목록](changes.md) · [부품표](../BOM.csv) · [실제 조립 단면](../FlushSection.png)

## 시험 조립

1. [무릎 시험편](Knee-Fit.3mf)은 오른쪽 P05, P06, P12 관절 주위를 잘라 낸 세 부품이다. P05에 M3 열압입 인서트를 넣는다. P06에 625ZZ와 Ø3 × Ø5 × 길이 4 부싱을 끼운다. P05와 내륜 사이에 Ø7×0.5 와셔 세 개를 겹치고 바깥 내륜에는 Ø3×6×0.2 심을 한 개 댄다. P12는 0.2 mm 접착층을 고려해 임시로 붙인 뒤 M3×12 둥근머리로 조인다. 외측 심을 일반 와셔로 바꾸면 머리 여유가 0.30 mm 줄어든다.
2. [상부 브리지 시험편](Bridge-Fit.3mf)은 F01 앞 기둥과 F11, F14의 접합부다. 기둥 끝에 인서트를 설치하고 회색 덮개와 빨간 브리지 순으로 포갠다. Ø7×0.5 와셔 한 개와 M3×12 둥근머리로 체결한다. 아래가 곡면인 F14는 지지재를 검토한다. 이 시험은 형상 맞춤용이며 기둥을 받치고 조립한다.
3. 각 인서트가 완전히 식은 뒤 체결한다. 고정부 균열과 들뜸, 와셔의 외륜 또는 실드 접촉, 움직일 때 걸림이 있으면 본 출력 전에 수정한다. 무릎은 직선자를 대고, 곡면은 구멍 둘레에서 가장 낮은 쪽과 비교해 볼트 머리가 들어갔는지 확인한다. 인서트와 심, 나사 실물을 먼저 측정한다. 시편에 소모되는 인서트 두 개는 별도다.

## 본체 출력

300 × 300 × 300 mm, 0.4 mm 노즐 기준이다. 총 {len(rows)}종의 3MF를 반복 수량대로 출력하면 {c['runs']}판, {c['quantity']}개다. 파일은 배치와 mm 단위 형상을 담고 있다. 슬라이싱과 G-code 생성은 포함하지 않는다. Hyper PLA와 TPU는 분리한다. Creality Print에서 플레이트와 재료를 지정하고 슬라이스 전 각 판의 첫 층과 지지재 제거 경로를 검토한다. P08·16의 바깥 면에는 깊은 포켓이 있다. 베어링 자리와 볼트 받침에 지지재가 남지 않도록 확인한다.

[평바닥 시험편](Pan-Fit.3mf)과 [배터리 시험편](A-Fit.3mf)도 수량에 포함되지 않는다. [전면 PVC 전개도](F09.svg)는 A4 가로 100%로 종이에 인쇄하고 치수를 확인한 뒤 0.3T 투명검정 필름에 옮긴다.

| 판 | 구성 | 재료 | 반복 | 미리보기 |
|---|---|---|---:|---|
"""+'\n'.join(rows)+'\n','utf8')
    guide=Path('print/README.md').read_text('utf8').split('## 본체 출력')[0]
    Path('print/Fit.md').write_text(guide+'\nK1 Max, 0.4 mm 노즐, Hyper PLA를 기준으로 삼았다. 두 시편은 실물 크기 3MF다. Creality Print에서 각 부품의 지지재와 첫 층을 확인하고 슬라이스한다.\n','utf8')
    whole.append('print/Fit.md')
    bundle('../B05-PA3-K1Max-3MF.zip',whole)
    bundle('../B05-PA3-Upgrade.zip',[p for p in kit if str(p)!='print/README.md']+['print/Fit.md'])
    return whole

def package():
    s=data('evidence/build.json')
    assert s['bodies']==1040 and s['closed'] and not s['warnings'] and not s['errors']
    assert all(digest(n)==v for n,v in s['sha256'].items())
    assert data('evidence/step-import.json')['closed'] and data('evidence/step-import.json')['bodies']==1040
    check=data('evidence/viewer-check.json')
    assert check['bottom_view'] and check['manual_legs']==4 and len(check['auto'])==11 and not check['errors']
    assert len(check['inspection_views'])>=2
    assert data('evidence/engagement.json')['bottom28']==28
    assert data('evidence/recess.json')['measured']==166 and not data('evidence/recess.json')['partial_or_proud']
    assert len(readcsv('evidence/flat-bottom.csv'))==28
    main=data('evidence/collisions.json')
    trials=data('evidence/trials.json')
    assert main['clear'] and trials['clear'] and len(trials['samples'])==32 and main['sample_count']==33
    for part in ('unit','frame'):
        assert main[part+'_snapshot_sha256']==trials[part+'_sha256']==digest(part+'.json')
    assert data('evidence/service-check.json')['frame_snapshot_sha256']==main['frame_snapshot_sha256']
    assert data('evidence/service-check.json')['ok']
    assert data('evidence/joint-fit.json')['checked']
    files=plates()
    objects=list(Path('print/parts').glob('*.stl'))
    assert len(objects)==57
    files+=objects
    files+='Robot.html Motion.html B05-PA3.sc B05-PA3.step Hero.png Motion.png Control.png Service.png Battery.png PROJECT.md COLLISIONS.md PCB.md parts.json print/Fit.md'.split()
    for s in 'changes.json sections.json skin.json recess.json pan-fit.json fit-a.json joint-fit.json build.json sc-import.json step-import.json step-reader.txt native.json joints.json poses.json loadcase.json track.csv service-check.json collisions.json collisions-leg.json trials.json viewer-check.json inserts.csv engagement.json electronics-pnp.json electronics-via.json electronics-check.json'.split():files.append('evidence/'+s)
    for s in 'joint_fit.py changes.py flush_section.py pan_check.py fit_a.py trials.py leg.py shoulder.py frame.py electronics.py cad.py pack.py visor.py kin.py forms.py surface.py loadcase.py service_check.py recess_check.py delivery.py history.py build.py presenter.py collisions.py replay.py roundtrip.py prepare.py fasteners.py requirements.txt release_a.py'.split():files.append('source/'+s)
    for s in 'motion.js panel.js render.js style.css software.js input.js index.in.html build.py verify.py vendor/LICENSE vendor/three.min.js'.split():files.append('viewer/'+s)
    files+=['print/plates.py','print/pipeline.py']
    files=sorted({Path(f).as_posix() for f in files})
    Path('SHA256SUMS.txt').write_text(''.join(f'{digest(f)}  {f}\n' for f in files),'utf8')
    bundle('../B05-PA3.zip',files+['SHA256SUMS.txt'])
if __name__=='__main__':
    if '--plates' in sys.argv:plates()
    else:package()
