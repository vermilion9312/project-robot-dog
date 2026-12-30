# RobotDog Main · 회로도 v0.6

**회로도만 갱신했다.** EasyEDA 프로젝트와 ZIP 안의 PCB1, `exports/pcb/`의 제조 파일은 모두 v0.5다. J11과 전류 측정 핀이 다르므로 새 회로도 제작에 이 파일을 사용하지 않는다.

[EasyEDA 원본](RobotDog_Main/RobotDog_Main.eprj3) · [회로도 PDF](exports/RobotDog_Main.pdf) · [시트와 핀 검색](main-board.html) · [프로젝트 ZIP](RobotDog_Main_EasyEDA_Pro.zip) · [회로도 BOM](exports/main-bom.csv) · [핀 연결표](exports/main-pin-net.csv)

원본을 편집할 때는 `RobotDog_Main` 폴더 안의 프로젝트와 `sch`, `pcb`, `panel` 하위 폴더를 함께 유지한다. ZIP에는 회로도 4장과 배선된 PCB가 들어 있다.

## J11 · STLINK-V3MINIE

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

## 다음 PCB 설계 권장안

기존 90 × 75 mm와 두께 1.6 mm를 기준으로 4층을 권장한다. 상면은 부품·주요 신호, 2층은 연속 GND, 3층은 연속 MAIN_3V3, 하면은 보조 신호와 넓은 LOGIC_5V 배선으로 구성한다. R26·C21은 PA4 가까이에 두고 아날로그 입력이 PWM·SWCLK와 길게 나란히 달리지 않게 한다. 헤더 정렬 돌기 구멍과 리본 탈착 공간도 확인한다. [ST AN1709](https://www.st.com/resource/en/application_note/an1709-emc-design-guide-for-st-microcontrollers-stmicroelectronics.pdf#page=27) · [ST AN2834](https://www.st.com/resource/en/application_note/an2834-how-to-get-the-best-adc-accuracy-in-stm32-microcontrollers-stmicroelectronics.pdf#page=37)

- **Molex 5267 프로젝트 내장 풋프린트를 유지한다.** 공급사 등록 명칭을 유지하고 Molex 도면에 맞게 핀 피치 2.50 mm, 패드 폭 1.70 mm, 도금홀 지름 0.85 mm로 조정했다. 라이브러리를 교체하면 홀과 피치를 다시 검증한다.
- **발주 보류**. 메인보드의 Ø3.2 mm 장착홀 4개는 70 × 65 mm 직사각형을 유지했다. 기존에 확인된 MG125-H 받침 위치 불일치가 남아 있다. 체결 방식과 하네스 간섭을 확인하고 제조사 DFM 및 실물 동작 시험을 진행한다.

## 검증과 이력

회로도 68개 부품, 73개 넷, 296개 핀 중 259개가 연결됐다. [회로 검사](exports/connectivity-audit.json), [EasyEDA ERC](exports/native-erc.json), [검증 기록](exports/schematic-visual-audit.json)을 확인한다. U1의 12·13·14·39번 및 J11 이외의 연결은 v0.5와 같아야 한다.

프로젝트를 열어 회로도를 편집할 때는 `build_main.py`의 연결 명세도 맞춘다. 인자 없이 실행하면 명세를 갱신한다. EasyEDA Pro에서 회로도 시트를 연 뒤 `export_main.py`, `export_pdf.py`, `audit_main.py`, `build_review.py`, `final_audit.py` 순서로 검사한다. 모든 렌더링을 검토한 뒤 마지막 단계에 `--visual-reviewed`를 사용한다. `migrate_5267.py`와 `verify_5267.py`는 구판 전용이다.

[v0.5 백업](old/v0.5-Molex/README.md) · [이전 설계](old/README.md)
