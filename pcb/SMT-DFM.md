# RobotDog Main v0.9.8 · JLCDFM 공식 SMT 검사

**U25 실장 방향 지적 0건. SMT 전체는 위험 62건, 경고 0건이다.** [공식 기판 검사](JLCDFM.md)는 위험과 경고가 모두 0건이다. 발주 전 조립사와 아래 단자의 완성홀 및 전원부 스텐실을 확인한다.

[공식 통합 보고서](exports/pcb/JLCDFM-v0.9.8.pdf) · [부품별 지적](exports/smt-dfm/findings.csv) · [항목별 집계 및 해시](exports/smt-dfm/inspection.json) · [이전 검사](old/v0.9.7-before-dfm-fixes/SMT-DFM.md)

[JLCDFM](https://jlcdfm.com/)에서 2027년 1월 3일 0시 16분 50초에 발행한 보고서 기준이다. [제조 ZIP](exports/pcb/RobotDog_Main_v0.9.8_4L_1oz.zip), [기존 견적과 같은 부품 구성](exports/quote/JLCPCB_quote_BOM_v0.9.8.csv), [공통 검사 좌표](exports/smt-dfm/JLCDFM_CPL_v0.9.8.csv)를 함께 넣었다. 부품표 60행 모두 매칭됐고 주문 코드 59종과 실장 위치 221개를 확인했다. 온라인에서 추가 회전이나 부품 이동을 적용하지 않았다.

| 공식 검사 화면 | 표시 위험 수 | 상세 판정 |
|---|---:|---|
| Molex 5267 홀 여유 부족 | 50 | −5.91 mil, 약 −0.15 mm |
| J20 XT60 홀 여유 과다 | 2 | 23.62 mil, 약 0.60 mm |
| Q20 리드 접촉 면적 | 2 | 비율 0.15, 0.18 |
| U26~U29 리드 접촉 면적 | 8 | 비율 0.47, 0.49 각 4건 |

위험 수는 불량 부품 수와 다르다. 첫 항목은 결과 82개 중 50개까지만 표시됐다. 보이는 50개는 전부 Molex이며, 미표시 32개의 부품과 등급은 확인할 수 없다. 홀 치수 차이는 화면 값을 mil로 해석했다. CSV에서는 `displayed_count`를 합산한다.

## U25 공통 실장 방향

[설계 BOM](exports/smt-dfm/RobotDog_BOM_v0.9.8.csv)과 견적 BOM에서 TPS54302DDCR의 주문 코드를 **C311983**으로 통일했다. 두 부품표의 차이는 J11과 J20이다. 기존 설계용 C316459의 270°는 사용하지 않는다. C311983은 네이티브 보드와 검사 좌표 모두 **0°**다.

- U25 중심은 X 17.40, Y −88.50 mm다. 헤드를 위로 둔 상면 기준으로 좌하단 1번 GND가 X 16.45, Y −89.75 mm에 있다. [6개 접점의 핀 번호와 동박·페이스트 위치](exports/smt-dfm/u25-alignment.csv)가 모두 맞는다. 접점과 드릴 간격은 최소 0.7751 mm다.
- [이전 견적용 270° 검사](old/v0.9.7-quote-270/JLCDFM-v0.9.7.pdf)에서 발생한 U25 리드와 홀 간격 1건, 패드 미인식 2건, 핀 돌출 4건, 접촉 면적 4건이 모두 0건이다.
- 좌상단 원점에서 오른쪽이 +X, 위가 +Y다. 설계 회전값 기준으로 U10과 U23·U24·U26~U29는 −90°, J20은 +180°를 적용했다. 라이브러리 기준점은 Q20에서 X +0.6320 mm, Y −0.8977 mm, U26~U29에서 X −0.0624 mm, Y +0.0001 mm 보정했다. **검사 좌표는 실장 장비별 보정이 반영되지 않았다.** 조립 도면에서 1번 핀과 J20의 양극 방향을 대조한다.

## 남은 실장 검토

1. [Molex 5267과 J20의 홀 사양](DFM.md#제조사-확인-사항)을 기준으로 실물 핀과 완성홀을 대조한다. Molex는 Ø0.80~0.90 mm, J20은 Ø4.60~4.70 mm로 지정했다. J20은 [견적용 XT60PB-M.G.Y와 설계용 XT60PB-M의 차이](exports/pcba-quote.md)를 함께 확인한다.
2. Q20과 U26~U29는 분할 인쇄창이 있는 부품이다. 공식 접촉 비율과 [여러 창을 합쳐 계산한 면적](exports/smt-dfm/contact-check.csv)을 구분한다. 최종 스텐실 가공 도면과 마스크 정렬 확인, 초도품 X선 검사가 남아 있다. 공식 10건은 미해결로 관리한다.
3. U5와 L1~L5에는 표시된 실장 지적이 없다.

## 부품별 조립 조건

- L1~L5에 [제조사 지정](https://datasheet.lcsc.com/datasheet/pdf/4158325a7fe9ac494ae8a43ae07b39d2.pdf?productCode=C49232926#page=6) 패드 2.25 × 6.30 mm 두 개를 중심 간격 4.25 mm로 배치했다. L5는 기존 비아를 피해 X 18.10 mm로 0.35 mm 옮겼다. 다리 전원 L1~L4와 U5는 중심 좌표를 유지한다. 회로도와 PCB에는 로컬 인덕터의 주문 코드를 LCSC Part # 속성에 기록했다.
- [U5 LSM6DSVETR](https://www.st.com/resource/en/datasheet/lsm6dsv.pdf#page=167)는 180° 회전한 LGA-14다. 상면에서 헤드를 위로 두면 1번은 우하단이다. NC인 9~11번도 납땜한다. J11의 견적용 Samtec 부품은 키와 고정핀을 유지하며 장착 후 흡착 패드를 제거한다.
- Q20과 U26~U29의 [스텐실](exports/smt-dfm/power-stencil.png)과 [접점별 계산](exports/smt-dfm/contact-check.csv)을 유지한다. 인쇄 도면, 솔더마스크 정렬, 커넥터 완성홀 및 J20의 극성을 [제조사 확인 사항](exports/pcb/fabrication-notes.txt)과 대조한다.
