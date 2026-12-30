from cad import *
def make():
    build=read('evidence/build.json')
    step=read('evidence/step-import.json')
    native=read('evidence/sc-import.json')
    l=read('print/layer-audit.json')
    c=read('print/catalog.json')
    pts=read('parts.json')
    cols=read('evidence/collisions-shell.json')
    n=sum(len(x['no_overlap']) for x in l['parts'])
    affected=' · '.join(x['id'] for x in l['parts'] if x['no_overlap']) or '해당 없음'
    msg='[읽기 로그](evidence/step-reader.txt)에 '+str(step['warnings'])+'줄의 메시지가 남았다.' if step['warnings'] else '읽기 경고는 없었다.'
    s=f"""# B06 검증 기록

## 모델

- [몸통](Chassis.sc) 206개 부품과 [오른쪽 다리 원점 모듈](Module.sc) 201개 부품을 SolidCraft CLI로 각각 다시 생성했다. 두 모듈의 설계 이력, 기존 배치와 조인트를 결합한 [전신](B06.sc)은 캐시가 없어 처음 열 때 다시 계산한다.
- [전신 파일 재열기](evidence/build.json)에서 설계 피처 {build['features']:,}개, 스케치 {build['profiles']:,}개, 닫힌 솔리드 {build['bodies']:,}개를 확인했다. 오류 {build['errors']}건, 경고 {build['warnings']}건이다. [각 바디의 이름과 경계 상자 및 체적](evidence/native.json)을 [모듈별 기준](evidence/geometry.json)과 대조했다. 체적 차이 최댓값은 {native['volume_difference']:.8f} mm³다.
- [조인트](evidence/joints.json)는 36개, 독립 구동축은 12개다. [33개 자세](evidence/poses.json)에서 직접 계산한 위치 및 회전 행렬과 추출한 값의 최대 성분 차이는 {build['FK_error']:.8g}이다. 위치 성분의 단위는 mm다.
- [STEP 다시 읽기](evidence/step-import.json)에서 닫힌 솔리드 {step['bodies']:,}개를 확인했다. 체적을 크기순으로 비교한 최대 편차는 {step['volume_difference']:.8f} mm³다. {msg} 편집에는 SC를 권장한다.

## 외피와 출력

[간섭 보고서](COLLISIONS.md)에 중립, 기본 동작, 별도 비교 자세, 외피 가동 간격 {len(cols['angles_deg'])}개 표본을 기록했다. [외피 장착 경로](evidence/collisions-drop.json)도 따로 검사했다. 실제 조립 순서와 조립 오차는 [조립 안내](Assembly.md)를 따라 확인한다.

[K1 Max용 배치](print/README.md)는 출력물 {c['quantity']}개, 형상 {c['unique']}종, 판 {len(c['plates'])}종이며 반복 포함 {c['runs']}회다. 원본 대비 STL의 체적 차이는 최대 {max(x['error_pct'] for x in pts):.4f}%다. 단면 검사에서 직전 층과 겹치지 않는 영역은 {n}건이다. 해당 부품은 {affected}이다. 지지재·접착력·열변형과 실제 노즐 경로는 슬라이서에서 확인해야 한다. 실제 출력, 파괴 시험, 정격 부하와 보행 시험은 하지 않았다.

## 재생성

사본의 B06 폴더에서 SolidCraft CLI와 [Python 패키지](source/requirements.txt)를 사용한다. 조립 구속과 몸체 배치 정보는 [layout.zip](source/layout.zip)에 넣었다. 아래 명령은 원본과 출력용 파일을 다시 쓴다.

~~~powershell
python -B source/prepare.py unit frame
python -B source/delivery.py legs frame mesh
python -B source/presenter.py
python -B source/replay.py
python -B source/roundtrip.py
python -B source/fasteners.py
python -B source/report_load.py
python -B source/collisions.py unit whole trim shell drop
python -B viewer/build.py
~~~

[체결 목록](evidence/bolts.csv) · [압입 좌표](evidence/inserts.csv) · [하중 추정](Load.md)
"""
    (D/'Check.md').write_text(s,'utf8')
if __name__=='__main__':make()
