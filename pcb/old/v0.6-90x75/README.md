# RobotDog Main · v0.6 · 4층 PCB 배치 검토본

**부품 배치와 상면 실크까지 진행했다.** 90 × 75 mm, 두께 1.6 mm의 4층 보드다. 배선, 비아, 구리면은 모두 비워 두었다. 현재 버전으로 발주하지 않는다.

[단자별 확대와 핀 검색](exports/pcb/placement.html) · [배치도 PNG](exports/pcb/placement.png) · [PCB 검증 결과](exports/pcb/placement-audit.json)

[EasyEDA 원본](RobotDog_Main/RobotDog_Main.eprj3) · [회로도 PDF](exports/RobotDog_Main.pdf) · [시트와 핀 검색](main-board.html) · [프로젝트 ZIP](RobotDog_Main_EasyEDA_Pro.zip) · [회로도 BOM](exports/main-bom.csv) · [핀 연결표](exports/main-pin-net.csv)

원본을 편집할 때는 `RobotDog_Main` 폴더 안의 프로젝트와 `sch`, `pcb`, `panel` 하위 폴더를 함께 유지한다. ZIP에는 회로도 4장과 미배선 PCB가 들어 있다.

## 부품면 기준 방향과 실크

머리 방향 화살표가 위로 오도록 놓는다. 좌우는 이 상태에서 로봇의 좌우와 같다. 각 커넥터의 실크는 실제 패드 위치에 맞췄다. 양옆의 핀 순서가 서로 반대이므로 각 단자의 핀 번호를 읽는다.

| 위치 | 실크 | PWM | 피드백 |
|---|---|---|---|
| 왼쪽 앞 | FL | J1 | J5 |
| 오른쪽 앞 | FR | J2 | J6 |
| 왼쪽 뒤 | RL | J3 | J7 |
| 오른쪽 뒤 | RR | J4 | J8 |

모터 표시는 HAA(벌림), HFE(허벅지), KFE(무릎) 순서다. 위 중앙은 J9 HEAD, 아래 중앙은 J10 POWER, 오른쪽 위는 J11 STDC14다. J9의 TX1·RX1과 J11의 TX2·RX2는 MCU 기준이다. J10의 VBAT·ISNS는 측정 입력, FLT_N은 저활성 고장 신호다. 전원은 1번에 정전압 5 V만 입력한다.

![상면 배치 및 단자별 핀 이름](exports/pcb/placement.png)

## J11 · STLINK-V3MINIE

[Samtec 권장 풋프린트 1쪽 표 1](https://suddendocs.samtec.com/prints/ftsh-1xx-xx-xxx-dv-xxx-footprint.pdf)에 따라 -A 정렬홀 2개를 Ø1.02 mm, 중심 간 6.35 mm로 맞췄다. 0.74 × 2.79 mm 패드의 외곽 치수는 유지하고, 정렬홀과의 간격을 확보하도록 모서리를 둥글게 처리했다. 회로도에 내장된 풋프린트와 PCB에 동일하게 적용했다.

동봉된 STDC14 리본 케이블에 맞춰 [Samtec FTSH-107-01-L-DV-K-A](https://www.samtec.com/products/ftsh-107-01-l-dv-k-a) 수직 실장 헤더를 선택했다. [C5563894](https://www.lcsc.com/product-detail/C5563894.html), 1.27 mm 피치, 2×7핀이다. 핀 번호는 [ST UM2910 표 4](https://www.st.com/resource/en/user_manual/dm00813040-.pdf#page=11)를 따른다. 심볼과 풋프린트에서 1~9번은 01~09로 표시된다.

| J11 | 신호 | 연결 |
|---|---|---|
| 3 | MAIN_3V3 | 타깃 전압 감지용. 보드에 별도 전원 공급 |
| 4, 6 | SWDIO, SWCLK | PA13, PA14 |
| 5, 7 | GND | 공통 접지 |
| 8 | SWO | PB3, U1 39번 |
| 12 | NRST | U1 7번, 기존 리셋 회로 |
| 13 | USART2_RX | PA3, U1 13번. 디버거에서 MCU로 수신 |
| 14 | USART2_TX | PA2, U1 12번. MCU에서 디버거로 송신 |
| 1, 2, 9, 10, 11 | NC | 예약 핀, JTAG 입력, 사용하지 않는 디버거 접속 감지 |

J10의 4번 전류 측정 신호는 기존 R26·C21 필터를 거쳐 U1의 PA4(14번)에 연결된다. 펌웨어에서 전류 측정 채널을 ADC1_IN4로 지정하고 PA2·PA3을 USART2 기본 핀으로 사용한다. 헤드 J9의 USART1과 전압 측정 PA1은 유지한다. [STM32F103C8 핀 기능](https://www.st.com/resource/en/datasheet/stm32f103c8.pdf#page=29)

## J1~J10 · 기존 하네스

J1~J10을 [Molex Mini-SPOX 5267 수직 관통형](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/526/5267/022035045_sd.pdf)으로 유지한다. 핀 순서는 기판의 **사각 패드 1번**에서 시작한다. 케이블 쪽은 [5264 하우징](https://www.molex.com/en-us/products/series-chart/5264)에 [5263 압착 단자](https://www.molex.com/en-us/products/part-detail/08-70-1040)를 쓴다. 기존 JST PH 플러그는 교체한다.

| 기판 위치 | 용도 | 헤더 · 주문번호 | LCSC | 수량 | 케이블 하우징 |
|---|---|---|---|---:|---|
| J1~J4 | FL · FR · RL · RR의 PWM | 5267-04A · 22-03-5045 | [C185198](https://www.lcsc.com/product-detail/C185198.html) | 4 | 50-37-5043 |
| J5~J8 | 같은 순서의 피드백 4개 | 5267-05A · 22-03-5055 | [C293436](https://www.lcsc.com/product-detail/C293436.html) | 4 | 50-37-5053 |
| J9, J10 | 헤드, 전원 보드 | 5267-06A · 22-03-5065 | [C185191](https://www.lcsc.com/product-detail/C185191.html) | 2 | 50-37-5063 |

| 위치 | 1번 | 2번 | 3번 | 4번 | 5번 | 6번 |
|---|---|---|---|---|---|---|
| J1~J4 | GND | 벌림 PWM | 허벅지 PWM | 무릎 PWM | — | — |
| J5~J8 | MAIN_3V3 | GND | 벌림 FB | 허벅지 FB | 무릎 FB | — |
| J9 | LOGIC_5V | GND | HEAD_UART_TX | HEAD_UART_RX | GND | **비움** |
| J10 | LOGIC_5V | GND | VBAT_SENSE | CURRENT_SENSE | PWR_FAULT_N | GND |

J9의 6번은 NC다. J1~J10 케이블에는 보드 쪽 하우징 10개와 압착 단자 47개가 필요하다. 핀 수가 같은 J9와 J10에는 서로 바꿔 끼우지 않도록 양끝에 번호를 표시한다. J1~J4에는 서보 구동 전원이 없다. J10에는 정전압 5 V를 연결한다.

## 배선 전 확인 사항

실제 적층 순서는 Top → Inner1 → Inner2 → Bottom이다. 배선 단계에서는 내층을 각각 GND와 MAIN_3V3에 사용할 수 있다. 현재 네 층 모두 배선과 구리면이 없다. R26·C21은 PA4 가까이에 배치했다. 아날로그 입력과 PWM·SWCLK의 평행 구간을 줄이고 리본 탈착 공간을 확인한다.

- **Molex 5267 프로젝트 내장 풋프린트를 유지한다.** 공급사 등록 명칭을 유지하고 Molex 도면에 맞게 핀 피치 2.50 mm, 패드 폭 1.70 mm, 도금홀 지름 0.85 mm로 조정했다. 라이브러리를 교체하면 홀과 피치를 다시 검증한다.
- **발주 보류**. 메인보드의 Ø3.2 mm 장착홀 4개는 70 × 65 mm 직사각형을 유지했다. 기존에 확인된 MG125-H 받침 위치 불일치가 남아 있다. 체결 방식과 하네스 간섭을 확인하고 제조사 DFM 및 실물 동작 시험을 진행한다.

## 검증과 이력

회로도 68개 부품, 73개 넷, 296개 핀 중 259개가 연결됐다. [회로 검사](exports/connectivity-audit.json), [EasyEDA ERC](exports/native-erc.json), [검증 기록](exports/schematic-visual-audit.json)을 확인한다. U1의 12·13·14·39번 및 J11 이외의 연결은 v0.5와 같아야 한다.

프로젝트를 열어 회로도를 편집할 때는 `build_main.py`의 연결 명세도 맞춘다. EasyEDA Pro에서 회로도 시트를 연 뒤 `export_main.py`, `export_pdf.py`, `audit_main.py`, `build_review.py`, `final_audit.py` 순서로 검사한다. 모든 렌더링을 검토한 뒤 마지막 단계에 `--visual-reviewed`를 사용한다.

PCB1을 열고 `pcb_inspect.py`와 `pcb_geometry.py`로 편집기의 배치·배선 상태를 읽는다. `verify_placement.py --live`는 핀과 실크, 적층, 부품 간 간격, 미배선 상태를 확인한다. 인자 없이 실행하면 저장된 결과를 대조한다. 배선 전이라 에어와이어 186개와 패드 259개의 미연결 경고가 예상된다. `placement_view.py`는 이 좌표와 실크에서 HTML 배치도를 생성한다.

[v0.5 백업](old/v0.5-Molex/README.md) · [이전 설계](old/README.md)
