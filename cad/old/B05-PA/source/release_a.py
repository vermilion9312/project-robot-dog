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
            z.write(p,'B05-PA/'+p.as_posix(),compress_type=zipfile.ZIP_STORED if p.suffix in ('.png','.3mf','.sc') else zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dst) as z:
        assert z.testzip() is None
        print(dst,len(z.namelist()),Path(dst).stat().st_size,flush=True)
def plates():
    c=data('print/catalog.json')
    assert c['quantity']==105 and not c['sliced']
    rows=[]
    files=['print/A-Fit.3mf','print/Pan-Fit.3mf','print/F09.svg','print/catalog.json','print/README.md','BOM.csv','evidence/bolts.csv','evidence/flat-bottom.csv','FlatSection.png','Underside.png']
    for p in c['plates']:
        path=Path('print')/p['model3mf']
        assert digest(path)==p['sha256_3mf']
        assert p['dimensions'][0]<=282.01 and p['dimensions'][1]<=282.01
        files.extend([path,Path('print')/p['preview'],Path('print')/p['supportPreview']])
        mat=p['material']; times=p['repeat'];title=p['name']; link=Path(p['model3mf']).as_posix()
        rows.append(f"| [{p['id']}]({link}) | {title} | {p['colorName']} · {mat} | {times} | {'검토 필요' if p['manualSupport'] else '형상 확인'} | [배치]({p['preview']}) · [하향면]({p['supportPreview']}) |")
    Path('print/README.md').write_text(f"""# K1 Max 출력판 · B05-PA 평바닥 개정

## 하부 전용 볼트와 맞춤 시험

[앞바닥 시험편](Pan-Fit.3mf)은 F01과 오른쪽 앞다리 P01의 나사 두 자리를 그대로 잘라 낸 것이다. 평판은 넓은 바닥면이 베드에 닿는다. 구멍 내부의 수평 턱이 처지지 않는지 슬라이서에서 점검한다. F01·02 본판에도 같은 설정을 사용한다.

1. 시험편의 좁은 고정부에 M3 열압입 인서트 두 개를 접합면과 같은 높이까지 설치하고 식힌다. 인서트가 있는 면을 평판의 작은 관통 구멍 쪽에 댄다.
2. 넓은 자리파기 안에 Ø7 × 0.5 와셔를 하나씩 넣고 M3×8 육각구멍 **둥근머리** 두 개로 조인다. 공구 대변은 2 mm다. 하부 28곳 모두 같은 조합을 사용한다. M3×8 원통머리는 높이가 달라 사용할 수 없다.
3. 판에 금이 가지 않고 양쪽 면이 밀착되어야 한다. 자를 바닥에 가로질러 대고 볼트 머리와 자 사이에 빛이 보이는지 확인한다. 명목 여유 0.45 mm, 자리파기 깊이 2.60 mm, 잔여 두께 2.40 mm다. 머리나 출력 잔여물이 자에 닿으면 본판을 출력하기 전에 실제 치수부터 확인한다. [CAD 단면](../FlatSection.png) · [하부 조립](../Underside.png)

시험편은 모두 완성 수량에서 제외했다. 하부 시험에 별도 인서트 2개가 필요하고 볼트와 와셔는 회수해 쓸 수 있다.

## 배터리 시험과 출력판

먼저 [배터리와 볼트 시험편](A-Fit.3mf)을 출력한다. 큰 부품은 F13 받침의 바닥 9.8 mm 단면이다. 실제 팩을 가볍게 내려놓고 가이드, 고정띠 슬롯과 배선 방향을 확인한다. 작은 부품 두 개는 같은 축에서 잘라 낸 F13 인서트 보스와 F16 덮개의 카운터보어다. 인서트 M3 × 길이 5.7을 받침에 설치하고 Ø7 × 0.5 와셔와 M3×8 원통머리 나사를 사용한다. 나사 머리가 덮개보다 낮고 보스에 금이 가지 않아야 한다. 공구와 나사 시험은 팩을 분리한 상태로 한다. 이 시편은 대체 장착품이 아니며 세 부품 모두 본체 수량에서 제외했다.

300 × 300 × 300 mm, 0.4 mm 노즐 기준이다. {len(rows)}종을 반복 수량대로 출력하면 {c['runs']}판, 부품 {c['quantity']}개다. F09는 인쇄물에 포함하지 않는다. [실물 크기 전개도](F09.svg)를 종이에 인쇄하고 0.3 mm 투명검정 필름에 옮겨 자른다.

3MF에는 mm 단위 형상과 배치가 들어 있다. 프린터 프로필이나 G-code를 내장하지 않았다. Creality Print에서 실제 재료를 지정하고 각 판의 첫 층, 지지재와 제거 방향을 검토한 뒤 슬라이스한다. 특히 받침턱을 추가한 바닥, 전면 범퍼, 어깨와 링크는 아래쪽 포켓에 지지재가 남지 않도록 확인한다. 곡면의 접촉 면적이 부족하면 자세와 브림을 조정한다. TPU는 PLA와 분리해 출력한다.

| 판 | 부품 | 소재 | 반복 | 지지재 | 그림 |
|---|---|---|---:|---|---|
"""+'\n'.join(rows)+'\n','utf8')
    bundle('../B05-PA-K1Max-3MF.zip',files)
    update=['print/Pan-Fit.3mf','FlatSection.png','Underside.png','BOM.csv','evidence/flat-bottom.csv','evidence/bolts.csv',
            'print/parts/F01_Front.stl','print/parts/F02_Rear.stl']
    for p in c['plates']:
        if p['id'] in ('B05A-C01','B05A-C02'):
            update.extend([Path('print')/p[k] for k in ('model3mf','preview','supportPreview')])
    assert len(update)==14 and sum(str(p).endswith('.3mf') for p in update)==3
    head=Path('print/README.md').read_text('utf8').split('## 배터리 시험과 출력판')[0]
    Path('print/Flat.md').write_text(head+"""## 교체 부품

이전 B05-PA의 출력 부품 61종 중 두 종류만 변경했다. 앞쪽 [C01](plates/B05A-C01.3mf)과 뒤쪽 [C02](plates/B05A-C02.3mf)를 각각 한 번 사용한다. 같은 형상의 STL도 포함했다. 중복 출력하지 않는다. 하부 M3×10 원통머리 28개는 M3×8 둥근머리로 바꾼다. 기존 와셔와 인서트는 재사용할 수 있다.

3MF는 K1 Max용 배치 파일이다. 0.4 mm 노즐, Hyper PLA를 기준으로 Creality Print에서 지지재와 첫 층을 확인하고 슬라이스한다.
""",'utf8')
    bundle('../B05-PA-Flat.zip',update+['print/Flat.md'])
    files.append('print/Flat.md')
    return files
def package():
    files=plates()
    build=data('evidence/build.json')
    assert all(digest(p)==h for p,h in build['sha256'].items())
    assert build['bodies']==1048 and build['closed'] and not build['errors'] and not build['warnings']
    matches=[x for x in Path('print/parts').glob('*.stl')]
    assert len(matches)==61
    files+=matches
    files+=['evidence/pan-fit.json','source/pan_check.py','source/pan_section.py','evidence/previous-floor.npz','evidence/fit-a.json','Robot.html','Motion.html','Hero.png','Motion.png','Control.png','Service.png','Battery.png','PROJECT.md','B05-PA.step','B05-PA.sc','COLLISIONS.md','PCB.md','parts.json']
    assert data('evidence/engagement.json')['button8']==28
    assert data('evidence/trials.json')['clear'] and data('evidence/collisions.json')['clear']
    trials=data('evidence/trials.json')
    main=data('evidence/collisions.json')
    for part in ('unit','frame'):
        assert main[part+'_snapshot_sha256']==trials[part+'_sha256']==digest(part+'.json')
    assert data('evidence/viewer-check.json')['bottom_view']
    assert len(trials['samples'])==32 and main['sample_count']==33
    gap=min(trials['phase_box_gap_mm'].values())
    assert gap>0
    report=Path('COLLISIONS.md').read_text('utf8')
    if '## 검사 범위' in report:
        report=report.replace('## 검사 범위',f"""## HTML 동작의 추가 검사

기립 전환, 몸 낮추기, 벌림·허벅지·크랭크 각 축의 양방향 시험을 추가했다. 목표 8개에 대해 중립에서 25%, 50%, 75%, 100%까지 이동한 32개 자세에서 다리 내부와 차체에 미해결 간섭이 없었다. 다리별로 기본 경로와 추가 자세를 감싼 축 정렬 상자 사이의 최소 분리 거리는 {gap:.4f} mm였다. 이 값은 다리끼리의 상자 비교에만 해당한다. 보간된 모든 순간이나 임의의 수동 조합, 전선과 지면의 접촉을 보증하지 않는다. [추가 각도와 측정 결과](evidence/trials.json)

## 하부 28곳의 매립

두 평판의 전체 바닥면과 와셔 지지면을 24방향으로 검사했다. 모든 볼트 머리는 바닥면에서 0.45 mm 안쪽이고 원형 받침 돌출은 없다. [28곳 측정](evidence/flat-bottom.csv) · [단면 비교](FlatSection.png)

## 기본 경로 33개 자세의 검사 범위""")
        Path('COLLISIONS.md').write_text(report,'utf8')
    assert data('evidence/step-import.json')['closed']
    if Path('evidence/pan-delta.json').is_file():files+=['evidence/pan-delta.json']
    assert len(list(csv.DictReader(Path('evidence/flat-bottom.csv').open(encoding='utf-8-sig'))))==28
    for s in 'recess.csv recess.json sc-import.json native.json build.json joints.json poses.json loadcase.json track.csv service-check.json collisions.json collisions-leg.json motions.json viewer-check.json bolts.csv inserts.csv engagement.json electronics-pnp.json electronics-via.json electronics-check.json'.split():files.append('evidence/'+s)
    for s in ['trim.json','step-import.json','step-reader.txt','trials.json']:
        if (Path('evidence')/s).is_file():files.append('evidence/'+s)
    files+=['source/'+f for f in 'fit_a.py trials.py leg.py shoulder.py frame.py electronics.py cad.py pack.py visor.py kin.py forms.py surface.py loadcase.py service_check.py recess_check.py delivery.py history.py build.py presenter.py collisions.py replay.py roundtrip.py prepare.py fasteners.py requirements.txt release_a.py'.split()]
    files+=['viewer/'+f for f in 'motion.js panel.js render.js style.css software.js input.js index.in.html build.py verify.py vendor/LICENSE vendor/three.min.js'.split()]
    files+=['print/plates.py','print/pipeline.py']
    files=sorted({str(Path(f).as_posix()) for f in files})
    Path('SHA256SUMS.txt').write_text(''.join(f'{digest(f)}  {f}\n' for f in files),'utf8')
    bundle('../B05-PA.zip',files+['SHA256SUMS.txt'])
if __name__=='__main__':
    if '--plates' in sys.argv:plates()
    else:package()
