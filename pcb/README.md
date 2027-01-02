# RobotDog Main v0.9.8 · MG125-J 통합 기판

**3S 배터리 1개와 4선으로 개조한 MG996R 12개를 4층 기판 한 장에 직접 연결한다.** 배터리 선을 분기할 필요가 없다. 저장한 EasyEDA Pro ZIP을 다시 열어 회로도 ERC, PCB DRC, 미연결이 모두 0건임을 확인했다. 실물로 12개 모터를 동시에 구동하는 부하·발열 시험은 남아 있다.

**[이전 5장 제작·2장 전체 실장 견적 234.25달러](exports/pcba-quote.md)** · [거버 ZIP](exports/pcb/RobotDog_Main_v0.9.8_4L_1oz.zip) · [설계 BOM](exports/smt-dfm/RobotDog_BOM_v0.9.8.csv) · [공통 검사 좌표](exports/smt-dfm/JLCDFM_CPL_v0.9.8.csv)

전원부는 [다리당 8 A 강압기 4개와 보호 회로](POWER.md)를 유지했다. J11은 키와 고정핀이 있는 STDC14다. 녹색 기판 5장을 만들고 2장에 221개씩 모두 실장하는 조건으로 견적을 냈다.

**U5를 사용하려면 기존 MPU용 드라이버를 교체해야 한다.** [ST LSM6DSVETR](https://www.st.com/resource/en/datasheet/lsm6dsv.pdf#page=44)용 드라이버로 바꾼다. 12번 CS는 3.3 V, 1번 SA0은 GND다. I²C 7비트 주소는 `0x6A`다. `WHO_AM_I` 레지스터 `0x0F`의 응답을 확인한 뒤 가속도계와 자이로의 출력 속도와 범위를 설정한다. [공급사 사양](https://www.lcsc.com/product-detail/C41785564.html)은 최대 ±16 g와 ±4,000 °/s다. ETR 전용 제조사 원문을 확인하지 못해 LSM6DSV 제품군의 연결 예와 ETR 라이브러리를 대조했다. 발주 전 세부 사양과 레지스터 호환성을 공급사에 확인한다. 4번 INT1은 PB14에 연결된다. U5를 180° 회전 배치했으므로 실물에서 기체 축에 대한 각 축의 방향과 영점, 인터럽트를 확인한다. C16과 C19는 VDDIO와 VDD의 100 nF 바이패스다. 이전 IMU 전용 C17·C18은 제거했다.

[공식 PCB 검사](JLCDFM.md)의 **위험 6건과 경고 5건이 모두 해소됐다.** [공식 SMT 검사](SMT-DFM.md)는 위험 62건, 경고 0건이다. U25는 회로도와 [설계 BOM](exports/smt-dfm/RobotDog_BOM_v0.9.8.csv), [견적 BOM](exports/quote/JLCPCB_quote_BOM_v0.9.8.csv) 모두 C311983이며 [검사 좌표](exports/smt-dfm/JLCDFM_CPL_v0.9.8.csv)는 0°다. U25 지적은 없다. 발주 전 커넥터 완성홀, 전원부 마스크와 스텐실, 1번 핀 방향을 확인한다. [공식 보고서](exports/pcb/JLCDFM-v0.9.8.pdf)

[로컬 제조성 재검사](DFM.md) · [제조사 전달 사양](exports/pcb/fabrication-notes.txt) · [패드별 실크 간격](exports/pcb/dfm-silk.csv) · [글자 크기](exports/pcb/dfm-text.csv)

[배선도 PNG](exports/pcb/routing.png) · [모터 전류와 전압 강하](CURRENT.md) · [피드백 회로와 측정법](FEEDBACK.md) · [EasyEDA DRC](exports/pcb/native-drc.json)

[단자·핀 및 외층 배선 탐색](exports/pcb/placement.html) · [상면 배치도](exports/pcb/placement.png) · [회로도 PDF 9장](exports/RobotDog_Main.pdf) · [EasyEDA 프로젝트](RobotDog_Main/RobotDog_Main.eprj3) · [전체 원본 ZIP](RobotDog_Main_EasyEDA_Pro.zip)

[부품과 좌표](exports/main-bom.csv) · [핀별 넷과 실크](exports/main-pin-net.csv) · [헤드 하네스](HEAD.md) · [전원 설계](POWER.md) · [기구 검토](MECHANICAL.md) · [검사 결과](exports/pcb/routing-audit.json)

## JP1 부팅 점퍼

[회로도 1쪽](exports/RobotDog_Main.pdf#page=1) · [부팅 점퍼 위치](exports/pcb/placement.html) · [JP1 실크 확대](exports/pcb/jp1.png) · [헤더 부품 정보](https://www.lcsc.com/product-detail/C124375.html)

기존 미실장 저항 R4를 대체한 JP1은 리셋 버튼 위에 배치했다. **2.54 mm 수직 2핀 헤더(B-2100S02P-A110)를 실장하고 평상시에는 캡을 빼 둔다.** 1번 사각 패드는 BOOT0이고 2번은 MAIN_3V3다. 캡은 2.54 mm 피치용 2핀 쇼트 캡을 쓴다. 캡은 별도 부속품이다.

| 상면 실크 | 캡 상태 | 전원 인가 또는 리셋 시 동작 |
|---|---|---|
| OPEN: RUN | 제거 | R3 10 kΩ이 BOOT0을 낮춰 플래시의 펌웨어 실행 |
| SHORT: BOOT | 두 핀 연결 | BOOT0은 3.3 V, BOOT1은 R5로 낮게 유지되어 내장 ROM 부트로더 진입 |

전원을 끄고 캡을 바꾼 다음 다시 켠다. 정상 운전으로 돌아가려면 캡을 빼고 다시 켠다. J11의 SWD로 프로그램할 때는 캡을 꽂을 필요가 없다. ROM 부트로더로 통신할 때에는 헤드 모듈을 분리하고 J9의 USART1을 사용한다. [STM32F103 부팅 설정](https://www.st.com/resource/en/reference_manual/rm0008-.pdf#page=60) · [ST 부트로더 통신 핀](https://www.st.com/resource/en/application_note/an2606-.pdf#page=120)

## EasyEDA Pro 3D 실장 확인

L1~L5는 공급 라이브러리에서 연결한 FEXU0640S 공용 외형을 쓴다. 높이 간섭은 화면 형상 대신 실제 FEXU0660S의 최대 6.0 mm를 적용했다. D21과 1210 커패시터는 같은 패키지의 외형 모델을 유지했다.

[실장 미리보기](exports/pcb/assembly-3d.png) · [기판과 부품이 포함된 STEP 압축 파일](exports/pcb/RobotDog_Main_STEP.zip) · [3D 모델 연결 정보](models-3d.json)

기존에 가져온 사본은 그대로 남을 수 있다. 작업 중인 다른 변경을 저장한 뒤 위의 최신 프로젝트를 다시 열거나 새 폴더에 최신 ZIP을 풀고 RobotDog_Main.eprj3을 연다. PCB의 3D 보기에서 JP1의 두 핀, 오른쪽 뒤 XT60, 인덕터 L1~L5와 퓨즈 F1~F4가 표시되는지 확인한다. 라이브러리 접속 없이 형상을 확인하려면 STEP 압축 파일을 사용한다.

회로도와 PCB 양쪽에 모델을 연결했다. EasyEDA에서 자동 대체 형상을 끄고 내보낸 STEP의 부품 번호를 대조해 실장 대상 **221개 모두** 확인했다. JP1은 캡을 뺀 상태로 표시된다. 조립 기준은 [부품표](exports/main-bom.csv)의 populate 열이다. 실장 미리보기는 실제 내보낸 OBJ 부품의 배치와 방향을 볼 수 있도록 렌더링한 그림이다. 패드와 실크는 [배치도](exports/pcb/placement.html)에서 확인한다.

[모델 연결 코드](component_models.py)는 기판의 패드와 부품 좌표를 유지한 채 기기별 모델 정보만 적용한다. 0603 저항과 커패시터는 같은 외형을 공유한다. XT60은 원본 모델의 단자 방향을 180° 돌려 1번 양극을 꼬리 쪽에 맞췄다. 일부 IC도 1번 패드에 맞춰 회전했다. 라이브러리 모형은 실물 치수와 다를 수 있으므로 [기구 검사](MECHANICAL.md)에 쓰는 여유 공간은 유지한다.

## 배선과 전류 조건

- L1에는 부품, 신호 배선 및 강압기 주변의 출력 동박이 있다. L2는 전체 GND다. L3 전면은 헤드와 제어부의 3.3 V 전원면으로 나누고 후면은 보호된 배터리 입력으로 채웠다. L4에는 다리별 6 V 배전, 5 V 배전, 보조 신호와 고전류 보강 동박을 두었다. L1과 L4 후방에서 GND 동박을 추가로 채웠다.
- 전 층 35 µm(1 oz), 완성 두께 1.6 mm를 가정한다. **JLCPCB 주문 시 내층도 1 oz로 견적을 확인한다.** 내층 0.5 oz로 변경하면 전원과 귀환 경로를 다시 검토한다.
- 6.06 V 출력은 다리당 4.2 A, 네 다리 합계 16.8 A다. 3S 입력은 10.2 V, 효율 90%, 로직 10 W 기준 약 12.2 A다. J20 양극의 가로 주 경로는 상면 5.05 mm, 하면 10.50 mm이고 션트 뒤에는 Ø0.40 mm 드릴의 비아 18개를 분산했다. IC·퓨즈·패드 접속부의 국소 폭과 손실은 [전류 검토서](CURRENT.md)에서 구분했다.
- 대화형 배치도에서 L1과 L4를 켜고 끄거나 단자 핀과 배선을 선택해 같은 넷을 따라갈 수 있다. 내층 및 외층의 자동 접지 채움은 EasyEDA 원본에서 확인한다.

## 설치 방향과 단자

부품면을 보고 머리가 위로 오도록 놓는다. [MG125-J DXF](../cad/PA4-L-MG125-J/PCB-168x90.dxf)에서 외곽 168 × 90 mm, 양쪽 18 mm 홈과 R1 안쪽 모서리 4곳, Ø3.56 체결홀 8개, Ø13 기둥 통과홀 2개를 읽었다. 두께 1.6 mm이며 동박 순서는 Top → Inner1 → Inner2 → Bottom이다.

| 다리 | 실크 | 벌림 HAA | 허벅지 HFE | 무릎 KFE | PWM과 FB 채널 |
|---|---|---|---|---|---|
| 왼쪽 앞 | FL | J1 | J31 | J32 | 00, 01, 02 |
| 오른쪽 앞 | FR | J2 | J33 | J34 | 03, 04, 05 |
| 왼쪽 뒤 | RL | J3 | J35 | J36 | 06, 07, 08 |
| 오른쪽 뒤 | RR | J4 | J37 | J38 | 09, 10, 11 |

- 각 다리에서 머리 쪽부터 HAA, HFE, KFE 순서다. 서보 단자는 모두 **1 GND · 2 +6V · 3 PWM · 4 FB**다. 사각 1번 패드는 왼쪽 단자에서는 머리 쪽, 오른쪽에서는 꼬리 쪽이다. FB는 서보 내부 가변저항에서 뽑은 위치 전압이다. 채널별 56 kΩ과 47 kΩ으로 전압을 낮춘다.
- 보드에는 [Molex 5267 4핀](https://www.molex.com/en-us/products/part-detail/22035045) 12개를 쓴다. 개조한 서보 선마다 [5264 4핀 하우징](https://www.molex.com/en-us/products/part-detail/50375043)과 전선 굵기에 맞는 암단자 4개가 필요하다. 기존 3핀 플러그는 교체한다. 헤더 피치는 2.50 mm, 도금홀은 Ø0.85 mm다. **J12·J13 OLED도 같은 4핀 외형이지만 전원은 3.3 V다.** 하네스에 구분 표시를 한다.
- 배터리는 오른쪽 뒤 J20 [XT60PB-M](https://www.china-amass.net/xt60pb-m-product/) 한 곳만 쓴다. 1번 +VB는 꼬리 쪽, 2번 GND는 머리 쪽이다. 배터리 쪽 XT60 암플러그를 위에서 꽂는다. 사출 극성 표시와 실제 전압을 대조한다. 이전의 분리형 피드백 단자 J5~J8과 다리 전원 단자 J21~J24는 제거했다.
- J9는 중앙 카메라 모듈의 전원·UART·I²C, J12·J13은 좌우 OLED, J14~J16은 좌·중·우 ToF다. 여섯 모듈 모두 앞 범퍼에 남는다. 같은 I²C 주소를 쓰는 모듈은 U10에서 채널을 한 번에 하나씩 선택한다. **이전 J9 케이블은 교체한다.** 5번 GND와 6번 NC가 각각 SDA와 SCL로 변경됐다. 거리 센서의 5·6번은 NC이며 모듈의 XSHUT 풀업을 확인한다.
- 전원 보드 연결용 J10은 제거했다. 로직 5 V, 전압·전류 감시와 전원 고장 신호는 같은 기판의 넷이다. J11은 STDC14 디버그와 USART2용이다. 전류 감지는 기존 PA4를 유지한다.

## 회로와 검증 범위

| 시트 | 회로 |
|---|---|
| 01~04 | STM32F103, 12채널 PWM, 12채널 피드백, IMU, 디버그와 전원 감시 입력 |
| 05 | XIAO ESP32S3 Sense 인터페이스, TCA9548A, 전용 3.3 V 전원 |
| 06 | 3S 입력 역극성 보호, 저·과전압 감시와 강압기 정지, 션트 전류 및 전압 측정 |
| 07 | 로직용 TPS54302 5 V 강압기 |
| 08~09 | 다리별 TPS56837 강압기 4개와 분기 퓨즈. 명목 6.06 V 출력은 서로 독립이다. |

3S 팩(만충 12.6 V)의 셀 보호, 배터리 가까이의 주 퓨즈와 수동 차단기는 외부 구성으로 가정했다. 충전 회로는 없다. 전압이 회복되면 전원부가 자동 재기동할 수 있다. 회로 계산과 부품 정격만으로 연속 출력 전류를 확정하지 않는다. [전원 검토서](POWER.md)에 입력 조건, 시험 항목과 제조사 도면을 정리했다.

회로도와 PCB의 배치 항목 221개, 넷 143개와 패드 692개를 대조했다. 선분 1,443개, 비아 595개, 고정 동박 50개, 재계산한 구리면 6개를 사용했다. 단자 21곳과 98핀을 상면에 표시했다. 밀집 구간에서 번호를 숨긴 부품 85개는 [배치도](exports/pcb/placement.html)에서 검색할 수 있다.

[기구 검사](exports/pcb/mechanical.json)에서 부품 221개와 점퍼 캡을 포함한 결합 공간 20곳, 아랫면 돌출 20곳이 고정 프레임을 피했다. **CAD에 누워 있는 배터리 플러그는 보관 위치에서 옮겨 J20에 세워 꽂아야 한다.** 손가락 공간과 케이블 굽힘을 확인한다. 거버와 드릴의 [DFM 재검사](DFM.md)를 마쳤다. 청색 또는 녹색 솔더마스크를 사용하고 발주 전 Molex 5267과 XT60PB-M의 완성홀 공차를 제조사에 확인한다.

## 검사 재현

저장소 루트에서 Python, ezdxf, NumPy, Shapely 2, Gerbonara와 EasyEDA Pro를 사용한다. 원본을 직접 열 때는 프로젝트 하위의 sch, pcb, panel 폴더를 함께 유지한다.

```powershell
python -B pcb/board_dxf.py --parts pcb/exports/pcb/parts.json
python -B pcb/check_editor.py --step --gerber
python -B pcb/battery_drop.py
python -B pcb/servo_drop.py
python -B pcb/plane_sections.py
```

두 번째 명령은 프로젝트와 ZIP의 바이트 일치를 확인하고 별도 사본을 EasyEDA에서 열어 넷·좌표·실크·DRC를 검사한다. 자동 대체 모델 없이 STEP을 내보내 실장 부품을 대조한다. 검사용 거버를 저장한 폴더가 `CAM check directory`에 출력된다.

그 폴더의 마지막 이름을 `python -B pcb/jlc_cam.py verify-숫자`의 `verify-숫자` 자리에 넣는다. [제조 파일 검사](jlc_cam.py)에서 동박, 연결, 마스크, 실크, 페이스트 및 홀을 측정한 다음 해당 폴더에 검사용 ZIP을 만든다. [두 내층의 거버 출력](jlc_plane.py)은 동박 형상이 유지되는지 검사한다. 이후 [JLCDFM](https://jlcdfm.com/)에서 생성한 ZIP을 검사한다. 이 명령들은 제조사 사이트에 자동 업로드하지 않는다.

### 설계 변경 재현

[보관한 v0.9.7](old/v0.9.7-before-dfm-fixes/RobotDog_Main_EasyEDA_Pro.zip)에서 [비아 위치와 실크 간격을 조정하고 U25 품번과 좌표를 통일](dfm_revision98.py)했다. 아래 명령은 pcb/automation에 새로 만든 작업본에서 동박면을 재계산하고 저장본을 다시 열어 검사한다. trial098은 사용하지 않은 폴더 이름으로 바꾼다.

```powershell
python -B pcb/dfm_revision98.py trial098
python -B pcb/check_editor.py --rebuild trial098
python -B -c "import sys; sys.path.insert(0,'pcb'); from check_editor import ROOT,inspect; inspect(ROOT/'automation/trial098',step=True,gerber=True)"
python -B pcb/jlc_cam.py trial098
```

[전원 배선](battery_routes.py) · [서보 배전](servo_routes.py) · [로직 전원](logic_routes.py) · [초기 신호 경로](signal-paths.json) · [이전 버전 제작 절차](old/v0.9.7-before-dfm-fixes/README.md) · [버전 이력](old/README.md)
