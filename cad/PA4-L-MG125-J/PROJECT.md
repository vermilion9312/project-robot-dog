# PA4-L MG125-J

[전신 SolidCraft](PA4-L-MG125-J.sc) · [STEP](PA4-L-MG125-J.step) · [동작 시험](Robot.html) · [조립 31단계](Robot.html#assembly) · [체결 위치](Taps.html) · [부품표](BOM.csv)

MG996R 12개를 쓰는 4족 로봇의 M3 통일안이다. [이전 H](../old/PA4-L-MG125-H/PROJECT.md)의 외형과 52 mm / 4초 전진 보행을 유지했다. 중립 자세의 외곽 치수는 약 405.1 × 291.8 × 226.3 mm다. 좌표는 X 전방, Y 좌측, Z 위쪽이다.

## 168 × 90 mm 통합 PCB

[기판 보기](Robot.html#boards) · [조립 26단계](Robot.html#assembly/26) · [PCB 외곽 DXF](PCB-168x90.dxf) · [홀 좌표와 높이 제한](PCB-168x90.svg) · [기판 3장 버전](../old/PA4-L-MG125-J-3PCB/README.md)

제어·PWM, 헤드 인터페이스와 전원 분배를 1.6 mm 기판 한 장으로 합쳤다. 카메라와 OLED 두 개, 거리 센서 세 개는 앞 범퍼에 둔다. 이전 하판에 맞게 받침 위치를 유지했다. 8개 받침에만 M3×8 볼트를 조이고 후방의 높은 받침 네 곳은 비워 둔다.

- 기판 후단 중앙을 (0, 0)으로 두고 +X를 전방, +Y를 좌측으로 본다. CAD 몸통 좌표에서 원점은 (−34, 0, 4)이며 기판 윗면은 Z 5.6 mm다.
- DXF를 mm 단위 1배율로 불러온다. `BOARD_OUTLINE`은 닫힌 외곽선이다. 양쪽 X 89~95에 깊이 18 mm의 홈을 내고, 안쪽 모서리 네 곳은 R1로 둔다. `M3_NPTH`는 Ø3.56 mm 볼트 통과홀 8개, `POST_NPTH`는 Ø13 mm 기둥 통과홀 2개다. 원을 불러온 뒤 PCB 편집기에서 비도금 홀 또는 가공 외곽으로 지정하고 같은 자리에 구멍을 중복 생성하지 않는다.
- 배터리 스트랩 아래는 기판 위로 7.9 mm가 남는다. 부품은 6.5 mm 이하를 권장한다. 높은 부품은 X 95~168의 전방 구역에 두고 플러그를 포함해 35~38 mm 이하로 계획한다. 기판 아래쪽은 3 mm 이하로 두고 받침을 피한다. 부품 배치는 실장 공간 예시이며 배선과 방열 설계는 별도다.
- [장착 경로](evidence/frame-access.json)에서 F13과 후드를 닫기 전에 위에서 75 mm 내릴 때 기판과 실장 예시의 간섭이 없었다. 체결축 8곳은 Ø7 mm 원통으로 확인했다. [다리와의 삽입 간격](evidence/frame-pcb-gap.json)은 중립 기준 최소 1.75 mm다.

## 헤드 장착부

[24단계 확대](Robot.html#assembly/24)에서 장착면, 분해도, 정면을 전환한다. [실측 가이드](Head-Fit.svg)에서 사진 치수와 추정값을 구분했다. [장착도](HEAD.md)에서 기판 규격과 배선 통로를 확인한다. [직전 J 모델](../old/PA4-L-MG125-J-Pololu/README.md)은 7핀 센서와 27 × 27 OLED용이다.

- 전면 중앙에 XIAO ESP32S3 Sense를 넣고 사진의 26.5 × 27.7 OLED 2개와 25 × 10 VL53L1X 6핀 보드 3개를 배치했다. F07의 돌기 두 개로 각 센서의 귀를 잡고 F20·F21은 후면 소자를 피해서 지지한다. OLED의 하단 FPC는 F20 중앙 홈을 지난다. 필름과 레드 립은 기존처럼 부착한다.
- [가공 위치](Robot.html#taps=Optic1)에서 Optic1~6을 찾을 수 있다. Ø2.50 깊이 7.60에 M3×0.5 직접 탭을 낸다. F20·F21 두께 1.60, 물림 6.40이며 나사 6개가 모두 내부에 있다.
- [후방 삽입 검사](evidence/frame-access.json)와 [광로·배선 통로 검사](evidence/head-clearance.json)를 마쳤다. 렌즈 높이와 기판 뒷면 부품, 납땜부와 전선 여유는 조립 전에 확인한다.

## 전진 보행 두 가지

브라우저에서 [동작 시험](Robot.html)을 열면 기존 [Walk](Robot.html#walk)가 반복된다. 바로 옆의 [Level Walk · 수평 직진](Robot.html#levelWalk)을 누르면 몸통을 기울이거나 좌우로 옮기지 않고 초당 13 mm로 직진한다. 두 동작의 평균 속도와 한 주기 전진 거리는 같다.

|한 주기 기준|Walk|Level Walk|
|---|---:|---:|
|보폭과 주기|52 mm / 4초|52 mm / 4초|
|몸통 좌우 기울기|약 ±5.6°|0°|
|몸통 앞뒤 기울기|1.4°|0°|
|몸통 원점 높이|약 164~166 mm|168 mm 고정|
|좌우 이동|±17 mm|0 mm|
|발 들기 높이|16 mm|12 mm|
|모서리 접지 시 최소 지지 여유|2.30 mm|1.22 mm|
|극단 편중 시 최소 토크 여유|+0.0682 N·m|+0.0694 N·m|
|편중과 반력 110% 시 최소 여유|+0.0340 N·m|+0.0325 N·m|

표는 뷰어의 97개 자세 기준이다. 이전 수평 걷기의 좌우 ±10.5 mm 이동과 주기 내 속도 변화를 없앴다. 한쪽 뒷발과 앞발을 연달아 딛고 네 발로 지지하는 동안 다음 쪽으로 넘어간다. 앞발 좌우 간격은 282 mm, 뒷발은 264 mm이며 발자국의 중심선을 몸통 중심에서 오른쪽으로 0.65 mm 옮겼다. 발을 드는 높이는 짧아진 이동 시간에 맞춰 12 mm로 줄였다.

[192 Hz 추가 검산](evidence/straight-check.json)은 연속 궤적 769개 시점에서 8번의 접지 전환마다 발이 닿기 전과 후를 따로 확인했다. 9,840가지 모서리 접촉 조합에서 최소 지지 여유는 **0.76 mm**였다. 같은 조건에서 최소 토크 여유는 편중 시 +0.0691 N·m, 편중과 반력 110% 시 +0.0324 N·m다. 전원부 이동에 따라 수평 직진과 좌우 옆걸음·회전의 발 기준점을 각 7.1 mm 앞으로 옮겼다. 몸통 궤적과 접지 순서는 유지했다. 평지 준정적 계산이라 지면 요철과 관성, 모터 오차로 균형이 무너질 수 있다. 실제 기울기를 측정해 보정하는 기능은 포함하지 않는다. SolidCraft와 HTML은 같은 관절각 22세트를 사용한다.

## 체결부 선택

|일반 볼트|다리 한 개|몸통과 다리 장착용|전체|
|---|---:|---:|---:|
|M3×8|33|54|186|
|M3×14|9|8|44|
|M3×16|7|0|28|
|M3×20|5|0|20|
|합계|54|62|278|

ISO 7380-1 둥근머리, 머리 지름 5.7 mm, 높이 1.65 mm 기준이다. 일반 볼트 278개가 들어갈 곳은 인서트 40곳, 직접 손탭 190곳, 구입한 금속 혼의 기존 나사산 48곳이다. 각 혼 중앙에는 별도로 MG996R 동봉 나사 1개씩 총 12개를 쓴다. 별도 너트는 없다. [볼트별 검산](evidence/fastener-audit.json)과 [작업표](Taps.csv)에 위치 코드를 수록했다.

|M3×5×4.2 황동 열압입 인서트|수량|체결 대상|
|---|---:|---|
|[P01 네 다리 장착대](Robot.html#taps=MountL1)|16|다리마다 4곳|
|F19 중앙 연결부|8|앞뒤 하판|
|F03·F04 측면|4|하부 측면|
|F07·F08 앞뒤 끝|4|범퍼|
|[F01·F02 상부 체결부](Robot.html#taps=CrownF1)|8|후드와 상부 외장|

- [다리 가공 전 모델](leg-pilot.sc)과 [몸통 가공 전 모델](frame-pilot.sc)에 인서트 구멍 Ø4 깊이 6 mm와 볼트 끝 여유부 Ø3.4를 적용했다. 길이 5 mm의 인서트 상단을 입구와 맞춘다. 조립 모델은 열압입 후의 매끈한 외곽과 나사산 여유를 나타낸다. 실제 너링과 나선은 생략했다. 상부 지름 3.7 mm의 띠 높이는 사진에서 알 수 없어 0.35 mm로 가정했다.
- [직접 손탭](Robot.html#taps=HDisc1)은 밑구멍 Ø2.50에 M3×0.5다. 작업표에서 진입 방향, 깊이, 막힌 구멍과 공구 돌출량을 확인한다. 금속 혼과 황동 인서트의 나사산은 그대로 사용한다.
- [감속기](Robot.html#reducers)의 H·K 디스크 32개 체결 위치도 직접 손탭이다. 볼트 중심원 Ø16.4, 통과 구멍 Ø3.4, 머리 자리 Ø6.4로 잡고 K의 4개 홀은 30° 돌렸다. H는 M3×20으로 7.50 mm, K는 M3×14로 8.00 mm 물린다. [조립과 가공 전 구멍 검사](evidence/disc-check-j/report.json)에서 머리와 커버 사이는 H 4.786 mm, K 0.350 mm다.
- 하부 볼트 머리 32개는 바닥 외면에서 0.85 mm 들어간다. 각 다리의 RLever는 볼트 끝이 관통부에서 내부 빈 공간으로 0.50 mm 나온다. [조립 안내](ASSEMBLY.md)에 따라 조립 중 무부하에서 간격과 회전을 확인한다.

## 중량과 구동 한계

전신 추정 질량은 **2.4965 kg**이다. [기판 3장 버전](../old/PA4-L-MG125-J-3PCB/README.md)에서 전장부가 1.16 g 늘고 M3×8 볼트 4개가 빠져 약 1.42 g 줄었다. 기판 기재 43.10 g, 실장 소자 포함 약 130.16 g, 추가 배선 및 커넥터 70 g을 가정했다. 중립 무게중심 X는 3.39 mm에서 10.14 mm로 약 6.74 mm 전진했다. 실장 후 측정한 질량과 무게중심으로 재검산해야 한다. 황동 인서트 40개는 기존과 같이 개당 0.29 g이다. H의 출력물 추정치에 가공 전 솔리드의 체적 차이와 PLA 1.24 g/cm³를 적용했다. 오른쪽 다리 출력물은 TPU를 포함해 약 138.10 g이다. J용 프린터 파일이나 슬라이싱 결과는 생성하지 않았다.

[동작별 표](TORQUE.md) · [34개 동작 CSV](evidence/torque.csv) · [중량 상세](evidence/loads-mass.json) · [장력 실측 입력](Spring-Test.html) · [계산 검산](evidence/loads-validation.json)

[TowerPro MG996R](https://towerpro.com.tw/product/mg996R/)의 6 V 정지 토크에 30%를 적용한 **0.3236 N·m**를 비교 기준으로 쓴다. 감속 효율은 80%로 가정했다. 이 기준은 제조사가 보증하는 연속 운전 정격이 아니다.

|지면 동작 19종의 반력 조건|최소 여유 N·m|결정 동작|
|---|---:|---|
|발 모서리 접지와 극단 편중|+0.0341|몸 낮추기|
|같은 편중과 반력 105%|+0.0341|몸 낮추기|
|같은 편중과 반력 110%|+0.0245|두리번거리기|

반력 110% 조건에서는 목표의 약 7.6%만 남는다. 실측 중량, 스프링 장력, 전압 강하와 착지 충격에 따라 초과할 수 있다. Trot·Pace·Bound·Gallop은 외부 지지 상태의 동작 모사다. Gallop 한 발 접지에 전신 하중을 걸면 약 0.645 N·m가 필요해 목표를 넘는다.

## 형상 검사 기록

- [전신 조립체](evidence/native/full-build.json)에는 닫힌 솔리드 965개, 관절 48개와 연동 12개가 있다. SolidCraft의 부품별 재생성과 STEP 내보내기를 분할 실행하고 통합 파일의 구조, 몸체 수, 부피와 경계 좌표를 검산했다. 전신을 한 번에 GUI에서 재생성하는 검사는 수행하지 않았다.
- [몸통](evidence/frame-audit.json) 후보 432쌍과 [기판 간격](evidence/frame-pcb-gap.json)을 확인했다. 기판은 CAD에 들어 있는 외형과 고정 나사 기준이다. 최신 PCB의 개별 커넥터와 실제 케이블 경로는 별도 대조가 필요하다. [다리 사이와 다리 대 몸통](evidence/native/cross-check.json)은 중립 포함 2,135개 자세의 10개 모듈 조합에서 겹침이 검출되지 않았다. [스프링 검사](evidence/native/spring-sweep.json)는 8,448구간을 확인했다.
- 발 위치를 조정한 [수평 직진](evidence/level-clearance.json), 옆걸음 [좌](evidence/left-clearance.json)·[우](evidence/right-clearance.json), 회전 [좌](evidence/turnleft-clearance.json)·[우](evidence/turnright-clearance.json)은 각 97개 자세에서 네 다리 내부를 확인했다. 한 다리의 강체 179개 중 서로 다른 그룹에 속한 부품을 검사했다. 다섯 동작의 네 다리 총 1,940개 자세에서 새 겹침은 검출되지 않았다.
- [기존 다리 형상 대조](evidence/audit-all.json)는 H의 기준 동작에서 추린 대표 오른쪽 앞다리 231자세에서 57,588쌍을 검사했다. H와 같은 15쌍의 심과 축, 스플라인과 목, 스프링 고리와 핀에서 최대 0.00889 mm³의 국부 겹침이 남는다. 새 겹침은 검출되지 않았다. 기어의 [치면 검사](evidence/tooth.json)에서 R·H·K의 간섭 면적은 0이다.
- 삼각망 겹침 판정 기준은 0.001 mm³다. 자세 표본 사이의 모든 연속 경로, 배선, 공차, 탄성 변형, 열압입 강도와 손탭 반복 수명은 실물 확인이 필요하다. [최종 검산](evidence/checked-j.json)에 조립 파일과 보고서의 해시를 기록했다.

## 재계산

저장소에서 cad/old의 기준 자료를 유지한다. 중량 갱신 시 수평 직진의 접지 전환도 자동으로 추가 검산한다. HTML의 고정 궤적은 `python -B source/torque/paths.py`로 생성한다. SolidCraft CLI 0.77.0, Python과 NumPy, manifold3d, Shapely, ezdxf 등이 설치된 개발 환경에서 이 폴더를 작업 위치로 쓴다. [뷰어 설명](viewer/README.md)을 함께 본다.

- 형상이 바뀌면 다리와 몸통의 조립 형상 및 가공 전 모델을 모두 다시 만든 뒤 `python -B source/refresh_j.py --mass`로 재계산한다. 가공 전 검사 결과와 H의 부품별 질량을 대조한다.
- 실측한 부품 질량을 evidence의 leg-grams.json, left-grams.json, frame-grams.json에 반영했다면 `python -B source/refresh_j.py --ensure`로 다시 계산한다. 이때 --mass 옵션은 실측값을 덮어쓰므로 사용하지 않는다.
- `python -B source/assembly_steps.py`, `python -B source/guides_j.py`로 조립 순서와 부품표를 갱신한다. `python -B viewer/assemble.py --pack`, `python -B viewer/assemble.py`로 뷰어를 만들고 `python -B source/check_j.py`로 전신 모델, 체결품, 기존 동작 경로와 하중 보고서를 대조한다. PC와 모바일 뷰어 검증 후에는 같은 명령에 --viewer를 붙여 HTML 해시와 화면의 19개 지면 동작 토크 값을 확인한다.

### SolidCraft 원본 재생성 순서

다음은 가공 전 모델과 조립 모델을 새로 만들 때 쓴 순서다. 기판과 동작 데이터부터 갱신한다. 각 명령은 J 폴더에서 실행하고 각 단계가 정상 종료한 것을 확인한다. CAD 도구가 만드는 중간 파일은 로컬에만 남는다.

```powershell
python -B source/pcb_outline.py
python -B source/torque/paths.py
python -B source/metadata_f.py
python -B source/leg_sections_e.py
python -B source/leg_merge_e.py
python -B source/frame_h.py build
python -B source/frame_h.py audit
python -B source/pcb_outline.py --verify-only --check-cad
python -B source/frame_h.py access
python -B source/frame_h.py rear
python -B source/frame_h.py pcb
python -B source/pilots.py leg frame
python -B source/frame_h.py mass
python -B source/head_clearance.py
python -B source/assembly_steps.py
python -B source/head_sheet.py
python -B source/leg_partition.py prepare 12
python -B source/replay_h.py --run
python -B source/full_native.py --prepare
python -B source/join_c.py evidence/frame-sections 12
python -B source/test_discs_j.py
python -B source/meshcheck.py
python -B source/audit.py --full
python -B source/level_clearance.py
python -B source/crosscheck.py
python -B source/spring_sweep.py
python -B source/tap_access_leg.py
python -B source/tapguide.py
```

가공 전 모델과 본체의 기존 계산 결과를 덮어쓰므로 형상을 바꿀 때만 재생성한다. 위 단계가 끝나면 중량 재계산과 뷰어 갱신을 진행한다.
