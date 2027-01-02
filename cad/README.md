# 로봇개 CAD

현재 설계는 **PA4-L MG125-J**다. MG996R 12개와 M3×5×4.2 황동 인서트 40개를 쓴다. 손탭 190곳과 금속 혼의 기존 나사산 48곳을 포함해 일반 볼트는 M3 네 길이로 통일했다.

|목적|열 파일|
|---|---|
|전신 편집|[SolidCraft 원본](PA4-L-MG125-J/PA4-L-MG125-J.sc) · [STEP](PA4-L-MG125-J/PA4-L-MG125-J.step)|
|동작과 조립|[Robot.html](PA4-L-MG125-J/Robot.html) · [수평 직진](PA4-L-MG125-J/Robot.html#levelWalk) · [조립 31단계](PA4-L-MG125-J/ASSEMBLY.md)|
|통합 기판|[기판 배치](PA4-L-MG125-J/Robot.html#boards) · [168×90 mm DXF](PA4-L-MG125-J/PCB-168x90.dxf) · [외곽 및 체결홀 치수도](PA4-L-MG125-J/PCB-168x90.svg)|
|헤드 조립|[24단계 확대](PA4-L-MG125-J/Robot.html#assembly/24) · [6핀 센서와 OLED 배치 및 배선](PA4-L-MG125-J/HEAD.md) · [실측 가이드](PA4-L-MG125-J/Head-Fit.svg) · [후면 장착도](PA4-L-MG125-J/Head-Mount.svg)|
|나사 가공|[손탭과 인서트 위치](PA4-L-MG125-J/Taps.html) · [가공표](PA4-L-MG125-J/Taps.csv)|
|하부 확인|[평바닥](PA4-L-MG125-J/viewer/Underbody.png) · [볼트 단면](PA4-L-MG125-J/viewer/BellySection.png)|
|설계 검토|[설계 기록](PA4-L-MG125-J/PROJECT.md) · [중량과 토크 계산](PA4-L-MG125-J/TORQUE.md)|
|체결품과 중량|[전신 부품표](PA4-L-MG125-J/BOM.csv) · [동작별 계산표](PA4-L-MG125-J/evidence/torque.csv)|
|이전 설계|[old 폴더의 모델별 목록](old/README.md)|

HTML은 내려받은 파일을 브라우저에서 연다. 손탭 밑구멍과 인서트 자리가 있는 부품 형상은 [오른쪽 다리](PA4-L-MG125-J/leg-pilot.sc)와 [몸통](PA4-L-MG125-J/frame-pilot.sc)에 따로 있다. 기존 H 시험 출력물은 이번 J의 체결부와 호환되지 않는다. 새 출력물과 슬라이싱 파일은 만들지 않았다. 실물 강도와 구동 시험은 남아 있다.
