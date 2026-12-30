# RobotDog Main — EasyEDA Pro

메인 보드 회로도 v0.3. 2026-12-07 KST.

- [EasyEDA Pro 프로젝트](RobotDog_Main/RobotDog_Main.eprj3): 이 파일을 열어 편집한다. 옆의 `sch` 폴더까지 함께 유지한다.
- [회로도 미리보기 HTML](main-board.html): 페이지 전환·확대, 부품 검색, 핀·넷 검색.
- [4장 PDF](exports/RobotDog_Main.pdf)
- [프로젝트 전체 ZIP](RobotDog_Main_EasyEDA_Pro.zip)
- [실제 부품별 BOM](exports/main-bom.csv), [전체 핀 연결표](exports/main-pin-net.csv)

| 시트 | 내용 |
|---|---|
| 01_Power_MCU | AP2112K 3.3 V, STM32F103C8T6, 8 MHz HSE, 리셋·부트·LED, I²C 풀업, 디커플링 |
| 02_Servo_PWM | PCA9685 0x40, /OE 풀업, 12개 220 Ω, 다리별 PH4 PWM 커넥터 |
| 03_Feedback_ADC | CD74HC4067, 12축 PH5 입력, /EN 풀업, PA0 RC 필터 |
| 04_IMU_Interfaces | MPU6050 0x68, REGOUT/CPOUT, Head·Power·SWD 커넥터, PA1/PA2 RC 필터 |

68개 부품, JLCPCB 선정품 24종, 70개 넷, 총 309개 핀을 전수 대조했다. 67개 실장, R4 0 Ω 부트 옵션 1개는 DNP다. 모든 부품에 제조사 부품번호·LCSC 코드·심볼·풋프린트가 연결되어 있다. PH 커넥터의 추가 기계 고정 패드는 NC다.

검증 결과는 [연결 검사](exports/connectivity-audit.json), [정규화 연결 비교](exports/connectivity-comparison.json), [원본 ERC](exports/native-erc.json)에 남겼다. 실제 EasyEDA 넷리스트와 명세의 부품·넷·핀 연결이 일치하며, EasyEDA strict ERC 오류/경고는 모두 0개다. 모든 시트와 고밀도 영역 10곳을 렌더링해서 검사했고, PDF도 Poppler로 다시 렌더링해 확인했다.

기존 문서의 PCA9685 물리 핀 오기를 함께 정정했다. SCL=26, SDA=27, /OE=23, EXTCLK=25, A5=24, CH0..11=6..13 및 15..18이다.

회로도 단계까지 완료했다. 프로젝트의 `PCB1`은 초기 빈 문서이며 PCB 배치·배선은 아직 시작하지 않았다. 초기 기동에서는 전원·리셋·SWD → I²C → 한 축 PWM → ADC 정착 시간을 확인한다. 33 pF HSE 부하값, 서보의 3.3 V HIGH 인식, LDO 온도는 기존 설계 문서에 적은 실측 항목이다.

`build_main.py`와 `main-manifest.json`은 회로 의도와 좌표를 기록한 생성 소스다. `regroup_wires.py`는 실제 T 접점에서 선분을 나눠 네이티브 WIRE 그룹을 만든다. `export_main.py`, `audit_main.py`, `build_review.py`는 이 프로젝트를 연 EasyEDA CLI 세션에서 내보내기·검토 자료를 갱신한다. 생성 기록은 `automation`에 보관했다. 원본 수정 후에는 넷리스트와 미리보기도 다시 내보낸다.
