# RobotDog Main v0.7 · MG125-J 통합 기판

**4층 기판 한 장에 헤드 인터페이스, 제어, 전원부를 배치했다.** 회로도와 부품 배치, 상면 실크를 검토하는 단계다. 배선·비아·구리면은 비워 두었으며 제작용 Gerber와 조립 파일은 없다.

[단자와 핀을 확대해 보기](exports/pcb/placement.html) · [상면 배치도](exports/pcb/placement.png) · [회로도 PDF 9장](exports/RobotDog_Main.pdf) · [EasyEDA 프로젝트](RobotDog_Main/RobotDog_Main.eprj3) · [전체 원본 ZIP](RobotDog_Main_EasyEDA_Pro.zip)

[부품과 좌표](exports/main-bom.csv) · [핀별 넷과 실크](exports/main-pin-net.csv) · [헤드 하네스](HEAD.md) · [전원 설계](POWER.md) · [기구 검토](MECHANICAL.md) · [검사 결과](exports/pcb/placement-audit.json)

## 설치 방향과 단자

부품면을 보고 머리가 위로 오도록 놓는다. [MG125-J DXF](../cad/PA4-L-MG125-J/PCB-168x90.dxf)에서 외곽 168 × 90 mm, 양쪽 18 mm 홈과 R1 안쪽 모서리 4곳, Ø3.56 체결홀 8개, Ø13 기둥 통과홀 2개를 읽었다. 두께 1.6 mm이며 동박 순서는 Top → Inner1 → Inner2 → Bottom이다.

| 다리 | 실크 | PWM | 피드백 | 모터 전원 |
|---|---|---|---|---|
| 왼쪽 앞 | FL | J1 | J5 | J21 |
| 오른쪽 앞 | FR | J2 | J6 | J22 |
| 왼쪽 뒤 | RL | J3 | J7 | J23 |
| 오른쪽 뒤 | RR | J4 | J8 | J24 |

- PWM은 1 GND, 2 HAA(벌림), 3 HFE(허벅지), 4 KFE(무릎)다. 피드백은 1 MAIN_3V3, 2 GND, 3 HAA, 4 HFE, 5 KFE다. 외부 피드백 신호는 0~3.3 V 범위로 조정돼 있어야 한다.
- J1~J9와 J12~J16은 Molex 5267 수직형이다. 프로젝트 내장 풋프린트의 2.50 mm 피치, Ø0.85 mm 도금홀과 사각 1번 패드를 유지했다. 4핀은 22-03-5045, 5핀은 22-03-5055, 6핀은 22-03-5065다.
- J9는 중앙 카메라 모듈의 전원·UART·I²C, J12·J13은 좌우 OLED, J14~J16은 좌·중·우 ToF다. 여섯 모듈 모두 앞 범퍼에 남는다. 같은 I²C 주소를 쓰는 모듈은 U10에서 채널을 한 번에 하나씩 선택한다. **이전 J9 케이블은 교체한다.** 5번 GND와 6번 NC가 각각 SDA와 SCL로 변경됐다. 거리 센서의 5·6번은 NC이며 모듈의 XSHUT 풀업을 확인한다.
- 전원 보드 연결용 J10은 제거했다. 로직 5 V, 전압·전류 감시와 전원 고장 신호는 같은 기판의 넷이다. J11은 STDC14 디버그와 USART2용이다. 전류 감지는 기존 PA4를 유지한다.
- 배터리는 J20, 다리별 모터 전원은 J21~J24의 전선 납땜 패드로 연결할 계획이다. 각 쌍에서 1번이 양극, 2번이 GND다. 케이블을 옆으로 꺾어 고정할 공간과 납땜부 허용 전류를 검증해야 한다.

## 회로와 검증 범위

| 시트 | 회로 |
|---|---|
| 01~04 | STM32F103, 12채널 PWM, 12채널 피드백, IMU, 디버그와 전원 감시 입력 |
| 05 | XIAO ESP32S3 Sense 인터페이스, TCA9548A, 전용 3.3 V 전원 |
| 06 | 3S 입력 역극성 보호, 저·과전압 감시와 강압기 정지, 션트 전류 및 전압 측정 |
| 07 | 로직용 TPS54302 5 V 강압기 |
| 08~09 | 다리별 TPS56837 강압기 4개와 분기 퓨즈. 명목 6.06 V 출력은 서로 독립이다. |

3S 팩(만충 12.6 V)의 셀 보호, 배터리 가까이의 주 퓨즈와 수동 차단기는 외부 구성으로 가정했다. 충전 회로는 없다. 전압이 회복되면 전원부가 자동 재기동할 수 있다. 회로 계산과 부품 정격만으로 연속 출력 전류를 확정하지 않는다. [전원 검토서](POWER.md)에 입력 조건, 시험 항목과 제조사 도면을 정리했다.

회로도·PCB·설계 명세를 대조한 결과는 199개 배치 항목, 133개 넷, 655핀이다. R4는 미실장이고 J20~J24는 전선 납땜부다. 부품표는 설계 검토용이다. 회로도 ERC는 0건이다. PCB DRC에서 미연결 패드 605개가 표시되며 에어와이어는 472개다. 미연결 외 오류는 없었다. 총 20곳의 단자와 92핀은 모두 상면에 표기했다. 밀집 구간의 수동 부품 14개는 참조 번호를 숨겼으며 [배치도](exports/pcb/placement.html)에서 검색할 수 있다.

[CAD 모형 검사](exports/pcb/mechanical.json)에서 199개 실장 외형과 플러그 14개, 하부 돌출 19곳에 간섭이 없었다. 후방의 J3·J4·J7·J8은 낮은 부품만 허용되는 배터리 아래를 피하고 양쪽 빈 공간을 쓴다. 케이블 굽힘과 탈착, 납땜 공차, 진동, 방열과 전원 과도응답은 아직 실물 검증 전이다. 전원 IC와 전력 소자용 내장 풋프린트는 발주 전 제조사 권장 랜드·스텐실과 재대조한다.

## 검사 재현

저장소 루트에서 Python, ezdxf, NumPy, Shapely와 EasyEDA Pro가 설치된 환경을 사용한다. 원본을 직접 열 때는 프로젝트 하위의 sch, pcb, panel 폴더를 함께 유지한다.

```powershell
python -B pcb/board_dxf.py --parts pcb/exports/pcb/parts.json
python -B pcb/check_editor.py
```

두 번째 명령은 프로젝트와 ZIP의 바이트 일치를 확인하고 별도 사본을 EasyEDA에서 열어 넷·좌표·실크·DRC를 검사한다. 검증용 사본은 로컬 automation 아래에 둔다. 기판 재생성에는 [회로 생성기](integrate.py), [헤드 정의](head_block.py), [전원 정의](power_block.py), [배치 좌표](layout.py), [실크 배치](place_integrated.py)를 사용했다.

[이전 90 × 75 mm 제어 기판 원본](old/v0.6-90x75/RobotDog_Main_EasyEDA_Pro.zip) · [버전 이력](old/README.md)
