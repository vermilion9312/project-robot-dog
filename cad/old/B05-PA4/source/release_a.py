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
            z.write(p,'B05-PA4/'+p.as_posix(),compress_type=zipfile.ZIP_STORED if p.suffix in ('.png','.3mf','.sc') else zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dst) as z:
        assert z.testzip() is None
        print(dst,len(z.namelist()),Path(dst).stat().st_size,flush=True)
def readcsv(p):
    with Path(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f))[1:]

def plates():
    c=data('print/catalog.json')
    assert c['quantity']==101 and not c['sliced'] and c['unique']==59
    assert sum(i['repeat'] for i in c['plates'])==c['runs']
    delta=data('evidence/changes.json')
    active=set(delta['reprint'])
    rows=[]
    share=['source/torque.py','evidence/torque.json','evidence/torque-paths.json','LegSection.png','TORQUE.md','Torque.png','print/Knee-Fit.3mf','print/Bridge-Fit.3mf','print/Hip-Fit.3mf','print/README.md','BOM.csv','evidence/bolts.csv','evidence/recess.csv','FlushSection.png','Joints.png','Bridge.png','print/changes.md']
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
            for key in ('B05-PA　','B05-PA3　'):
                if key in raw:preview.write_text(raw.replace(key,'B05-PA4　'),'utf8')
        rows.append(f"| [{tag}]({plate['model3mf']}) | {plate['name']} | {plate['colorName']} · {plate['material']} | {plate['repeat']} | [배치]({plate['preview']}) · [하향면]({plate['supportPreview']}) |")
    for r in c['parts']: assert digest(Path('print')/r['file'])==r['sha256']
    Path('print/README.md').write_text(f"""# B05-PA4 · Creality K1 Max

[기존 기체의 교체 목록](changes.md) · [부품표](../BOM.csv) · [실제 조립 단면](../FlushSection.png)

**출력 전 확인**　[토크 계산](../TORQUE.md)에서 MG996R의 하중 여유가 부족하다. 전신 출력에 앞서 시험편과 한 다리를 지그에 고정해 맞춤을 확인한다.

## 시험 조립

1. [허벅지 혼 시험편](Hip-Fit.3mf)은 오른쪽 앞다리 P05의 상단과 P14 저널, P07 로커, P20 캡이다. 실제 Ø20 금속 혼의 나사 네 곳이 PCD 14의 M3인지 확인한다. 혼의 바깥쪽에 P14의 큰 턱을 대고 P07을 끼운 후 P05 돌기를 P14에 맞춘다. M3×12 네 개를 와셔 없이 대각선 순서로 조금씩 조인다. 나사 물림은 명목 2.0 mm다. 로커가 혼과 독립적으로 회전하고, 캡을 떼고 중앙 나사에 접근할 수 있어야 한다. 실제 서보에는 전원을 연결하지 않는다.
2. [무릎 시험편](Knee-Fit.3mf)은 오른쪽 P05, P06, P12 관절 주위를 잘라 낸 세 부품이다. P05에 M3 열압입 인서트를 넣는다. P06에 625ZZ와 Ø3 × Ø5 × 길이 4 부싱을 끼운다. P05와 내륜 사이에 Ø7×0.5 와셔 세 개를 겹치고 바깥 내륜에는 Ø3×6×0.2 심을 한 개 댄다. P12는 0.2 mm 접착층을 고려해 임시로 붙인 뒤 M3×12 둥근머리로 조인다. 외측 심을 일반 와셔로 바꾸면 머리 여유가 0.30 mm 줄어든다.
3. [상부 브리지 시험편](Bridge-Fit.3mf)은 F01 앞 기둥과 F11, F14의 접합부다. 기둥 끝에 인서트를 설치하고 회색 덮개와 빨간 브리지 순으로 포갠다. Ø7×0.5 와셔 한 개와 M3×12 둥근머리로 체결한다. 아래가 곡면인 F14는 지지재를 검토한다. 이 시험은 형상 맞춤용이며 기둥을 받치고 조립한다.
4. 각 인서트가 완전히 식은 뒤 체결한다. 고정부 균열과 들뜸, 와셔의 외륜 또는 실드 접촉, 움직일 때 걸림이 있으면 본 출력 전에 수정한다. 무릎은 직선자를 대고, 곡면은 구멍 둘레에서 가장 낮은 쪽과 비교해 볼트 머리가 들어갔는지 확인한다. 인서트와 심, 나사 실물을 먼저 측정한다. 시편에 소모되는 인서트 두 개는 별도다.

## 본체 출력

300 × 300 × 300 mm, 0.4 mm 노즐 기준이다. 총 {len(rows)}종의 3MF를 반복 수량대로 출력하면 {c['runs']}판, {c['quantity']}개다. 파일은 배치와 mm 단위 형상을 담고 있다. 슬라이싱과 G-code 생성은 포함하지 않는다. Hyper PLA와 TPU는 분리한다. Creality Print에서 플레이트와 재료를 지정하고 슬라이스 전 각 판의 첫 층과 지지재 제거 경로를 검토한다. P05는 외측 장식 홈이 베드를 향한다. 홈과 깊은 볼트 자리의 브리지 처짐 및 지지재를 점검한다. P08·16의 바깥 면에는 깊은 포켓이 있다. 베어링 자리와 볼트 받침에 지지재가 남지 않도록 확인한다.

[평바닥 시험편](Pan-Fit.3mf)과 [배터리 시험편](A-Fit.3mf)도 수량에 포함되지 않는다. [전면 PVC 전개도](F09.svg)는 A4 가로 100%로 종이에 인쇄하고 치수를 확인한 뒤 0.3T 투명검정 필름에 옮긴다.

| 판 | 구성 | 재료 | 반복 | 미리보기 |
|---|---|---|---:|---|
"""+'\n'.join(rows)+'\n','utf8')
    guide=Path('print/README.md').read_text('utf8').split('## 본체 출력')[0]
    Path('print/Fit.md').write_text(guide+'\nK1 Max, 0.4 mm 노즐, Hyper PLA를 기준으로 삼았다. 세 시편은 실물 크기 3MF다. Creality Print에서 각 부품의 지지재와 첫 층을 확인하고 슬라이스한다.\n','utf8')
    whole.append('print/Fit.md')
    bundle('../B05-PA4-K1Max-3MF.zip',whole)
    bundle('../B05-PA4-Upgrade.zip',[p for p in kit if str(p)!='print/README.md']+['print/Fit.md'])
    return whole

def package():
    s=data('evidence/build.json')
    assert s['bodies']==1044 and s['closed'] and not s['warnings'] and not s['errors']
    assert all(digest(n)==v for n,v in s['sha256'].items())
    assert data('evidence/step-import.json')['closed'] and data('evidence/step-import.json')['bodies']==1044
    check=data('evidence/viewer-check.json')
    assert check['bottom_view'] and check['manual_legs']==4 and len(check['auto'])==26 and not check['errors']
    assert len(check['inspection_views'])>=2 and len(check['sections'])==9 and max(check['world_path_error_mm'].values())<.00001
    assert data('evidence/engagement.json')['bottom28']==28
    assert data('evidence/recess.json')['measured']==166 and not data('evidence/recess.json')['partial_or_proud']
    assert len(readcsv('evidence/flat-bottom.csv'))==28
    main=data('evidence/collisions.json')
    trials=data('evidence/trials.json')
    assert main['clear'] and trials['clear'] and len(trials['samples'])>=56 and min(trials["phase_box_gap_mm"].values())>0 and main['sample_count']==33
    for part in ('unit','frame'):
        assert main[part+'_snapshot_sha256']==trials[part+'_sha256']==digest(part+'.json')
    assert data('evidence/service-check.json')['frame_snapshot_sha256']==main['frame_snapshot_sha256']
    assert data('evidence/service-check.json')['ok']
    assert data('evidence/joint-fit.json')['checked']
    path_hash=digest('evidence/torque-paths.json')
    torque=data('evidence/torque.json')
    ground=data('evidence/ground.json')
    assert torque['native_count_checked']==1044 and ground['clear'] and ground['sample_count']==162
    assert path_hash==torque['paths_sha256']==trials['path_sha256']==ground['motion_sha256']
    assert len(trials['indices']['walk'])==97 and len(trials['indices']['sit'])==65
    assert data('evidence/engagement.json')['by_button']=={'8':154,'12':72}
    assert data('model.json')['paths']==data('evidence/torque-paths.json')
    import math
    with zipfile.ZipFile('B05-PA4.sc') as z:
        doc=json.loads(z.read('document.json'))
    joints={v['id']:v['name'] for v in doc['assembly']['joints']}
    for name,sequence in data('evidence/torque-paths.json').items():
        study=next(s for s in doc['assembly']['studies'] if s['name']==name.title())
        assert len(study['keys'])==12 and study['steps']==len(sequence)-1
        for key in study['keys']:
            j=joints[key['joint']]
            index=['HAA','HFE','KFE'].index(j.split('_')[-1])
            assert len(key['points'])==len(sequence)
            for i,(t,r) in enumerate(key['points']):
                assert i==t and abs(math.degrees(r)-sequence[i]['q'][j[:2]][index])<1e-6
    phone=data('evidence/phone-check.json')
    faces=data('evidence/expression-check.json')
    assert digest('Robot.html')==phone['html_sha256']==faces['html_sha256']
    assert len(faces['manual'])==10 and phone['max_laps']>=4 and not phone['errors'] and not faces['errors']
    r=data('evidence/routine-load.json')
    g=data('evidence/routine-check.json')
    c=data('evidence/routine-clash.json')
    assert g['clear'] and c['clear'] and len(r['routines'])==13
    assert g['motion_sha256']==c['path_sha256']==r['sha256']['routines.json']==digest('evidence/routines.json')
    assert c['unit_sha256']==digest('unit.json') and c['frame_sha256']==digest('frame.json')
    assert r['sha256']['torque.json']==digest('evidence/torque.json')
    extra='Wave.html Face.html MOVES.md Wave.png Turn.png Mobile.png SectionMobile.png FaceMobile.png Face-happy.png Face-spark.png Face-wink.png Face-heart.png Face-focus.png'.split()
    files=plates()+extra
    objects=list(Path('print/parts').glob('*.stl'))
    assert len(objects)==59
    files+=objects+['Module.sc','Chassis.sc']
    files+='Robot.html Walk.html Sit.html Section.html Motion.html B05-PA4.sc B05-PA4.step Hero.png Sit.png Walk.png Section.png Bearing.png Torque.png TORQUE.md Motion.png Control.png Service.png Battery.png PROJECT.md COLLISIONS.md PCB.md parts.json print/Fit.md'.split()
    for s in 'routine-check.json routine-load.json routine-clash.json routines.json phone-check.json expression-check.json previous-floor.npz leg-section.json changes.json sections.json skin.json recess.json pan-fit.json fit-a.json joint-fit.json build.json sc-import.json step-import.json step-reader.txt native.json joints.json poses.json ground.json torque.json torque-paths.json service-check.json collisions.json collisions-leg.json trials.json viewer-check.json inserts.csv engagement.json electronics-pnp.json electronics-via.json electronics-check.json'.split():files.append('evidence/'+s)
    for s in 'routines.py routine_load.py routine_check.py routine_clash.py leg_section.py joint_fit.py changes.py flush_section.py pan_check.py pan_section.py fit_a.py trials.py leg.py shoulder.py frame.py electronics.py cad.py pack.py visor.py kin.py forms.py surface.py paths.py torque.py ground_audit.py service_check.py recess_check.py delivery.py history.py build.py presenter.py collisions.py replay.py roundtrip.py prepare.py fasteners.py requirements.txt release_a.py'.split():files.append('source/'+s)
    for s in 'face.js face.css mobile.py phone_check.py expressions.py section_capture.py section-overview.png section-detail.png section-cameras.json motion.js section.js section.css panel.js render.js style.css software.js input.js index.in.html build.py verify.py vendor/LICENSE vendor/three.min.js'.split():files.append('viewer/'+s)
    files+=['print/plates.py']
    files=sorted({Path(f).as_posix() for f in files})
    Path('SHA256SUMS.txt').write_text(''.join(f'{digest(f)}  {f}\n' for f in files),'utf8')
    bundle('../B05-PA4.zip',files+['SHA256SUMS.txt'])
if __name__=='__main__':
    if '--plates' in sys.argv:plates()
    else:package()
