# RobotDog Main v0.5 · Molex 5267

2026-12-30 · EasyEDA Pro · 90 × 75 mm · 2층 · 기판 두께 1.6 mm 기준

[EasyEDA 원본](RobotDog_Main/RobotDog_Main.eprj3) · [프로젝트 ZIP](RobotDog_Main_EasyEDA_Pro.zip) · [회로도와 핀 검색](main-board.html) · [회로도 PDF](exports/RobotDog_Main.pdf) · [상면](exports/pcb/native-layer-1.png) · [하면](exports/pcb/native-layer-2.png)

원본을 편집할 때는 `RobotDog_Main` 폴더 안의 프로젝트와 `sch`, `pcb`, `panel` 하위 폴더를 함께 유지한다. ZIP에는 회로도 4장과 배선된 PCB가 들어 있다.

## J1~J11 케이블 작업

기판 단자를 모두 [Molex Mini-SPOX 5267 수직 관통형](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/526/5267/022035045_sd.pdf)으로 바꿨다. 핀 순서는 기판의 **사각 패드 1번**에서 시작한다. 케이블 쪽은 [5264 하우징](https://www.molex.com/en-us/products/series-chart/5264)에 [5263 압착 단자](https://www.molex.com/en-us/products/part-detail/08-70-1040)를 쓴다. 기존 JST PH 플러그는 교체한다.

| 기판 위치 | 용도 | 헤더 · 주문번호 | LCSC | 수량 | 케이블 하우징 |
|---|---|---|---|---:|---|
| J1~J4 | FL · FR · RL · RR의 PWM | 5267-04A · 22-03-5045 | [C185198](https://www.lcsc.com/product-detail/C185198.html) | 4 | 50-37-5043 |
| J5~J8, J11 | 같은 순서의 피드백 4개와 SWD | 5267-05A · 22-03-5055 | [C293436](https://www.lcsc.com/product-detail/C293436.html) | 5 | 50-37-5053 |
| J9, J10 | 헤드, 전원 보드 | 5267-06A · 22-03-5065 | [C185191](https://www.lcsc.com/product-detail/C185191.html) | 2 | 50-37-5063 |

| 위치 | 1번 | 2번 | 3번 | 4번 | 5번 | 6번 |
|---|---|---|---|---|---|---|
| J1~J4 | GND | 벌림 PWM | 허벅지 PWM | 무릎 PWM | — | — |
| J5~J8 | MAIN_3V3 | GND | 벌림 FB | 허벅지 FB | 무릎 FB | — |
| J9 | LOGIC_5V | GND | HEAD_UART_TX | HEAD_UART_RX | GND | **비움** |
| J10 | LOGIC_5V | GND | VBAT_SENSE | CURRENT_SENSE | PWR_FAULT_N | GND |
| J11 | MAIN_3V3 | SWDIO | GND | SWCLK | NRST | — |

J9의 6번은 NC다. 보드 쪽 케이블 11개를 모두 만들면 하우징 11개와 압착 단자 52개가 필요하다. 핀 수가 같은 J9와 J10, J5~J8과 J11은 서로 잘못 꽂을 수 있으므로 케이블 양끝에 위치 번호를 표시한다. J1~J4에는 서보 구동 전원이 없다. J10에는 정전압 5 V를 연결한다.

## 조립 및 제작 파일

- [전체 BOM](exports/main-bom.csv)과 [전체 핀 연결표](exports/main-pin-net.csv)에서 부품과 연결을 확인한다.
- [SMT BOM](exports/pcb/smt-bom.csv)과 [SMT 좌표](exports/pcb/smt-pick-place.csv)는 56개 실장 기준이다. R4는 미실장이고 [관통형 단자 11개](exports/pcb/tht-bom.csv)는 별도 조립한다. EasyEDA에서 내보낸 원시 좌표에는 R4와 관통형 부품도 포함된다.
- [Gerber ZIP](exports/pcb/RobotDog_Main_Gerber.zip) · [동박 및 실크 상면](exports/pcb/gerber-top.svg) · [하면](exports/pcb/gerber-bottom.svg) · [IPC-D-356A](exports/pcb/RobotDog_Main.ipc)
- **프로젝트 내장 풋프린트를 유지한다.** 공급사 등록 명칭을 유지하고 Molex 도면에 맞게 핀 피치 2.50 mm, 패드 폭 1.70 mm, 도금홀 지름 0.85 mm로 조정했다. 라이브러리를 교체하면 홀과 피치를 다시 검증한다.

## 확인 결과와 제작 전 남은 작업

- 회로도 68개 부품, 70개 넷, 287개 핀 중 252개 연결. [회로 연결 대조](exports/connectivity-audit.json)와 [EasyEDA ERC](exports/native-erc.json)에서 오류 및 경고 0건을 확인했다. 이전 버전의 기계 고정용 패드 22개를 없앴다.
- [양면 GND 동박 재생성 후 검사](exports/pcb/rebuilt.json)와 [프로젝트 재개방 검사](exports/pcb/reopened.json) 모두 PCB DRC 위반 0건, 미연결 0건이다. [커넥터 검증](exports/pcb/connector-check.json)은 구판 핀 기능과 새 회로도, PCB 패드, IPC, Gerber 드릴 53곳을 대조한다.
- 커넥터 하우징 간 명목 최소 간격은 1.35 mm다. 위에서 꽂는 구조로 바뀌어 결합 높이 약 10.9 mm와 전선의 굽힘 공간을 실제 조립품에서 확인해야 한다. 기판 아래로 나오는 납땜 핀과 바닥의 여유도 확인한다.
- **발주 보류**. 메인보드의 Ø3.2 mm 장착홀 4개는 70 × 65 mm 직사각형을 유지했다. 기존에 확인된 MG125-H 받침 위치 불일치가 남아 있다. 체결 방식과 하네스 간섭을 확인하고 제조사 DFM 및 실물 동작 시험을 진행한다.

## 재검사와 이력

기존 회로도와 PCB를 편집한 후 EasyEDA Pro 세션에서 `export_main.py`, `export_pdf.py`, `audit_main.py`로 회로도를 검사한다. PCB는 `verify_board.py --rebuild`로 동박을 재생성한 후 저장한다. 프로젝트를 다시 열어 `verify_board.py`와 `pcb_inspect.py`를 실행한다. `pcb_export.py`, `pcb_layer_images.py`로 제조 자료와 화면을 갱신하고 `build_review.py`, `final_audit.py`, `verify_5267.py`로 최종 자료를 대조한다. `migrate_5267.py`는 구판에서 변경 초안을 만드는 일회성 작업용이다.

이전 JST 설계는 [old](old/README.md)에 보관한다.
