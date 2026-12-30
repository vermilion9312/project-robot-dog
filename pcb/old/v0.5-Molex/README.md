# RobotDog Main v0.5 · 기존 2층 기판

J11이 Molex 5267 5핀이고 전류 측정 입력은 PA2인 이전 설계다. [새 회로도](../../README.md)용 제조 파일로 사용하지 않는다.

[EasyEDA 원본 ZIP](RobotDog_Main_EasyEDA_Pro.zip) · [회로도 PDF](RobotDog_Main.pdf) · [Gerber ZIP](RobotDog_Main_Gerber.zip) · [BOM](main-bom.csv) · [핀 연결](main-pin-net.csv) · [연결 기준](actual-connectivity.json) · [ERC](native-erc.json) · [원본 해시](native-source-sha256.json)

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
