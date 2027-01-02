# RobotDog Main v0.9.7 · 실장 확인 사항

현재 버전의 공식 SMT DFM 재검사가 남아 있다. [이전 공식 보고서](old/v0.9.5-before-cost-down/exports/pcb/JLCDFM-v0.9.5.pdf)의 표시 위험 63건은 [v0.9.5 기록](old/v0.9.5-before-cost-down/SMT-DFM.md)이다. [로컬 검사](DFM.md)와 [실장 견적](exports/pcba-quote.md)만으로 양산 가능 여부를 결정하지 않는다.

- L1~L5에 [제조사 지정](https://datasheet.lcsc.com/datasheet/pdf/4158325a7fe9ac494ae8a43ae07b39d2.pdf?productCode=C49232926#page=6) 패드 2.25 × 6.30 mm 두 개를 중심 간격 4.25 mm로 배치했다. L5는 기존 비아를 피해 X 18.10 mm로 0.35 mm 옮겼다. 다리 전원 L1~L4와 U5는 중심 좌표를 유지한다. 회로도와 PCB에는 로컬 인덕터의 주문 코드를 LCSC Part # 속성에 기록했다.
- [U5 LSM6DSVETR](https://www.st.com/resource/en/datasheet/lsm6dsv.pdf#page=167)는 180° 회전한 LGA-14다. 상면에서 헤드를 위로 두면 1번은 우하단이다. NC인 9~11번도 납땜한다. J11의 견적용 Samtec 부품은 키와 고정핀을 유지하며 장착 후 흡착 패드를 제거한다.
- Q20과 U26~U29의 [스텐실](exports/smt-dfm/power-stencil.png)과 [접점별 계산](exports/smt-dfm/contact-check.csv)을 유지한다. 인쇄 도면, 솔더마스크 정렬, 커넥터 완성홀 및 J20의 극성을 [제조사 확인 사항](exports/pcb/fabrication-notes.txt)과 대조한다.

## 검사 입력

[검사 BOM](exports/smt-dfm/RobotDog_BOM_v0.9.7.csv)과 [검사 CPL](exports/smt-dfm/JLCDFM_CPL_v0.9.7.csv)을 함께 사용한다. 좌상단 원점에서 오른쪽이 +X, 위가 +Y다. 설계 회전에 대해 U10과 U23~U29는 −90°, J20은 +180°를 적용했다. 라이브러리 기준점은 Q20에서 X +0.6320 mm, Y −0.8977 mm, U26~U29에서 X −0.0624 mm, Y +0.0001 mm 보정했다. **검사 CPL을 실장 주문에 그대로 사용하지 않는다.** 장비의 좌표 기준과 1번 핀 방향, 특히 J20의 양극을 확인한다.
