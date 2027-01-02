# 이전 PCB 설계

[현재 v0.9.8](../README.md)은 MG125-J용 168 × 90 mm 통합 기판이다. 이전 제조 파일을 이 설계에 사용하지 않는다.

- [v0.9.7 PCB 지적 11건 수정 전](v0.9.7-before-dfm-fixes/RobotDog_Main_EasyEDA_Pro.zip) · [거버와 검사 보고서](v0.9.7-before-dfm-fixes/JLCDFM.md) · [공식 SMT 검사](v0.9.7-before-dfm-fixes/SMT-DFM.md) · [당시 견적](v0.9.7-before-dfm-fixes/exports/pcba-quote.md)

- [v0.9.7 견적 BOM 1차 검사](v0.9.7-quote-270/JLCDFM-v0.9.7.pdf) · [U25가 270°인 경우의 지적](v0.9.7-quote-270/findings.csv) · [검사 전 문서](v0.9.7-before-online-dfm/JLCDFM.md) · [방향 보정 후 검사](v0.9.7-before-dfm-fixes/SMT-DFM.md)

- [v0.9.7 Standard 비교용 시안](v0.9.7-standard-trial/README.md) · U5가 LSM6DS3TR-C인 시안이다.

- [v0.9.6 원가 절감 전 설계](v0.9.6-before-economic/RobotDog_Main_EasyEDA_Pro.zip) · [5장 전체 실장 견적](v0.9.6-before-economic/exports/pcba-quote.md) · [설계 기록](v0.9.6-before-economic/README.md)

- [v0.9.5 인덕터 및 IMU 변경 전 설계](v0.9.5-before-cost-down/RobotDog_Main_EasyEDA_Pro.zip) · [공식 PDF](v0.9.5-before-cost-down/exports/pcb/JLCDFM-v0.9.5.pdf) · [SMT 판정](v0.9.5-before-cost-down/SMT-DFM.md) · [5장 견적](v0.9.5-before-cost-down/exports/pcba-quote.md)

- [v0.9.5 게이트 1차 수정본](v0.9.5-gate-trial/RobotDog_Main_EasyEDA_Pro.zip) · [공식 PDF](v0.9.5-gate-trial/JLCDFM-v0.9.5.pdf) · 표시 위험 63건, Q20 게이트 경고 1건. 최종판과 파일명이 같다. 이 폴더의 파일은 비교 전용이다.

- [v0.9.4 전원부 실장 수정 전 원본](v0.9.4-before-power-smt/RobotDog_Main_EasyEDA_Pro.zip) · [공식 PDF](v0.9.4-before-power-smt/exports/pcb/JLCDFM-v0.9.4.pdf) · [SMT 판정](v0.9.4-before-power-smt/SMT-DFM.md) · 표시 위험 96건, 경고 0건.

- [v0.9.3 SMT 수정 전 원본](v0.9.3-before-smt/RobotDog_Main_EasyEDA_Pro.zip) · [기존 SMT 결과](v0.9.3-before-smt/SMT-DFM.md) · [공식 PDF](v0.9.3-before-smt/exports/smt-dfm/JLCDFM-SMT-v0.9.3.pdf) · 표시 위험 112건, 경고 66건.

- [v0.9.3 첫 SMT DFM](v0.9.3-smt-first/JLCDFM-SMT-v0.9.3.pdf) · 설계 중심 좌표로 검사한 결과다. [같은 거버로 진행한 기준점 비교](v0.9.3-before-smt/SMT-DFM.md)에 두 회차의 결과를 정리했다.

- [v0.9.2 JLCDFM 수정 전](v0.9.2-before-jlcdfm/RobotDog_Main_EasyEDA_Pro.zip) · [기존 공식 PDF](v0.9.2-before-jlcdfm/exports/pcb/JLCDFM-PCB-v0.9.2.pdf) · [판정 내역](v0.9.2-before-jlcdfm/JLCDFM.md) · 위험 94건, 경고 233건이 나온 원본과 당시의 검사 자료다.

- [v0.9.1 DFM 수정 전](v0.9.1-before-dfm/RobotDog_Main_EasyEDA_Pro.zip) · [검사 보고서](v0.9.1-before-dfm/DFM.md) · [실크 겹침](v0.9.1-before-dfm/exports/pcb/dfm-overlap.png) · JP1 도입 후 실크·스텐실과 J11 주변을 수정하기 전 원본이다.

- [v0.9 3D 모델 보완본](v0.9-models/RobotDog_Main_EasyEDA_Pro.zip) · [회로도](v0.9-models/exports/RobotDog_Main.pdf) · [실장 미리보기](v0.9-models/exports/pcb/assembly-3d.png) · BOOT0에 미실장 0 Ω 저항 R4를 사용한 마지막 버전이다.

- [v0.9 3D 모델 보완 전](v0.9-before-3d/RobotDog_Main_EasyEDA_Pro.zip) · 153개 부품의 3D 모델이 빠진 사본이다. 전기적 연결과 부품 좌표는 위 v0.9와 동일하다.

- [v0.8 분리형 신호·전원 단자 배선본](v0.8-routed/RobotDog_Main_EasyEDA_Pro.zip) · [배치도](v0.8-routed/exports/pcb/placement.html) · [회로도](v0.8-routed/exports/RobotDog_Main.pdf) · [검사 결과](v0.8-routed/exports/pcb/routing-audit.json)

- [v0.7 미배선 통합 기판](v0.7-unrouted/RobotDog_Main_EasyEDA_Pro.zip) · [배치도](v0.7-unrouted/exports/pcb/placement.html) · [검사 결과](v0.7-unrouted/exports/pcb/placement-audit.json)

- [v0.6 제어 기판 90 × 75 mm](v0.6-90x75/README.md) · [원본 ZIP](v0.6-90x75/RobotDog_Main_EasyEDA_Pro.zip) · [배치도](v0.6-90x75/exports/pcb/placement.html) · [회로도](v0.6-90x75/exports/RobotDog_Main.pdf)

- [v0.6 회로도 변경 직후](v0.6-schematic/RobotDog_Main_EasyEDA_Pro.zip) · J11 STDC14 회로도와 변경 전 v0.5 PCB가 같이 있던 시점의 보관본

- [v0.5 Molex 5267](v0.5-Molex/README.md) · [원본 ZIP](v0.5-Molex/RobotDog_Main_EasyEDA_Pro.zip) · [회로도](v0.5-Molex/RobotDog_Main.pdf)

- [v0.4 JST 원본](v0.4-JST/RobotDog_Main/RobotDog_Main.eprj3) · [Gerber](v0.4-JST/exports/pcb/RobotDog_Main_Gerber.zip) · [핀 연결](v0.4-JST/exports/main-pin-net.csv) · [배선 확인 당시 검사](v0.4-JST/exports/pcb/tree-connected.json)
- [v0.3 회로도 ZIP](v0.4-JST/RobotDog_Main_EasyEDA_Pro.zip)에는 배선 전 PCB가 들어 있다. v0.4의 원본은 위 폴더형 프로젝트다.

구판의 중간 출력, 편집기 로그와 백업 사본은 로컬에만 보관한다.
