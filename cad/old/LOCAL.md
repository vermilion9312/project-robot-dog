# 이전 설계별 로컬 자료

전체 원본 폴더에 있는 과거 뷰어와 중복 배포 파일의 위치를 기록했다. 일부 링크는 로컬 작업 폴더에만 있다. Git에서 내려받을 수 있는 설계 원본은 [이전 설계 목록](README.md)에 정리했다.

## PA4-L-HTD-S3 · 발바닥 모서리 하중과 포복 보행

[전진 자동 재생](PA4-L-HTD-S3/Robot.html) · [낮은 포복](PA4-L-HTD-S3/Robot.html#crawl) · [모서리 하중 최대 자세](PA4-L-HTD-S3/Robot.html#critical) · [SolidCraft 전신](PA4-L-HTD-S3/PA4-L-HTD-S3.sc) · [K1 Max 출력](PA4-L-HTD-S3/print/README.md) · [조립과 검증](PA4-L-HTD-S3/PROJECT.md)

S2에서 P01·P06·P19를 바꿨다. HTD-45H 12개를 유지하고 일반 전진과 포복 모두 4초에 52 mm 이동한다. 포복에서 몸통은 24 mm 낮아진다. 접지 17종의 모서리 하중 20,936개 조건에서 벌림축 준정적 최대값은 0.931 N·m이다. [축별 토크와 하중 편차](PA4-L-HTD-S3/TORQUE.md)는 실물 보행 전의 추정값이다.

## PA4-L-HTD-S2 · 벌림과 허벅지 보조

[설계와 검증](PA4-L-HTD-S2/PROJECT.md) · [전신 보행](PA4-L-HTD-S2/Robot.html#walk) · [인장 스프링 확대](PA4-L-HTD-S2/Robot.html#tension) · [축별 여유 비교](PA4-L-HTD-S2/Robot.html#margins) · [전신 SolidCraft](PA4-L-HTD-S2/PA4-L-HTD-S2.sc) · [출력 순서](PA4-L-HTD-S2/print/README.md)

기존 PA4-L 외장과 HTD-45H 12개를 유지한다. 벌림축의 KSSC 1143 초기 압축량을 줄이고 허벅지와 무릎 구동 암 사이에 KSSC 2167을 건다. 토크 비교는 준정적 조건이며 실물 부하와 발열 시험 전이다.

## PA4-L-HTD-S · 어깨 스프링과 경량 외장

[전신 조립과 검증 결과](PA4-L-HTD-S/PROJECT.md) · [스프링 왕복 시험](PA4-L-HTD-S/Robot.html#spring) · [보행 시험](PA4-L-HTD-S/Robot.html#walk) · [전신 SolidCraft](PA4-L-HTD-S/PA4-L-HTD-S.sc) · [시험판 조립](PA4-L-HTD-S/print/CARTRIDGE.md) · [토크 계산](PA4-L-HTD-S/TORQUE.md)

HTD-45H 12개와 기존 외장을 유지하고 어깨마다 KSSC 1143 한 개를 넣었다. 출력은 오른쪽 R-01 한 장부터 맞춰본다. 기구와 토크는 계산 검토 단계이며 실물 시험 전이다.

## PA4-L · HTD-45H 12축 전신

[벌림축 보조 방안과 예상 효과](PA4-L-HTD/BALANCE.md) · [어깨 단면 검토](PA4-L-HTD/evidence/spring-section.svg) · [동작별 비교 CSV](PA4-L-HTD/evidence/roll-balance.csv)

네 다리에 짧아진 크랭크와 분리형 곡면 가드를 적용했다. 후방 바닥은 새 고정대와 맞도록 보강부 안쪽 두 곳을 수정했다. 전장과 배터리까지 포함한 예상 중량은 3.837 kg이다. 전진 시 최대 2.070 N·m, 옆걸음 시 최대 2.130 N·m가 필요하다. 연속 정격이 공개되지 않아 실물 부하 시험이 필요하다.

- [전신 조립도](PA4-L-HTD/Robot.html) · [동작 시험과 12축 토크](PA4-L-HTD/Robot.html#walk) · [관절 단면](PA4-L-HTD/Robot.html#section) · [27가지 동작 분석](PA4-L-HTD/TORQUE.md)
- [제작과 조립](PA4-L-HTD/PROJECT.md) · [부품표](PA4-L-HTD/BOM.csv) · [SolidCraft](PA4-L-HTD/PA4-L-HTD.sc) · [STEP](PA4-L-HTD/PA4-L-HTD.step)
- [K1 Max 출력 배치](PA4-L-HTD/print/README.md) · [출력 파일 모음](PA4-L-HTD/PA4-L-HTD-K1-Max.zip) · [프로젝트 압축본](PA4-L-HTD/PA4-L-HTD.zip)

## 오른쪽 앞다리 시제품 · PA4-L HTD-45H

PA4-L 외형과 무릎 링크를 유지하고 HTD-45H 3개의 구동 혼과 보조 혼을 모두 사용했다. 전신 HTML에서는 새 모듈을 네 곳에 적용한 미리보기와 오른쪽 앞다리만 교체한 모습을 선택할 수 있다. 제작용 CAD는 오른쪽 앞다리 한 세트다. 첫 판의 벌림축 부품 5개부터 실물로 맞춰본다.

- [전신 조립도](PA4-L-HTD-FR/Robot.html) · [전신 동작 시험](PA4-L-HTD-FR/Robot.html#walk) · [관절 단면](PA4-L-HTD-FR/Robot.html#section) · [앞다리 상세](PA4-L-HTD-FR/Leg.html) · [제작 및 체결 순서](PA4-L-HTD-FR/PROJECT.md) · [부품표](PA4-L-HTD-FR/BOM.csv)
- [SolidCraft](PA4-L-HTD-FR/FR.sc) · [STEP](PA4-L-HTD-FR/FR.step) · [K1 Max 출력 배치](PA4-L-HTD-FR/print/index.html) · [일괄 다운로드](PA4-L-HTD-FR/PA4-L-HTD-FR.zip)

## 기존 전신 기구 · B05-PA4-S

MG996R 12개를 유지했다. PA4-L 대비 전폭 36 mm, 높이 43 mm, 예상 중량 188 g을 줄였다. 벌림축을 어깨 쪽으로 옮기고 발을 안쪽으로 들여 저속 보행의 최대 정적 요구 토크를 0.469 N·m로 낮췄다. 실물로 보행과 발열을 확인하기 전이다.

- [전신 모델](B05-PA4-S/Robot.html) · [저속 보행](B05-PA4-S/Robot.html#walk) · [지지 영역과 하중 시험](B05-PA4-S/WalkBench.html) · [계산서](B05-PA4-S/TORQUE.md)
- [설계 및 조립](B05-PA4-S/PROJECT.md) · [SolidCraft](B05-PA4-S/B05-PA4-S.sc) · [전체 ZIP](B05-PA4-S/B05-PA4-S.zip) · [K1 Max용 3MF](B05-PA4-S/PA4-S-K1-Max.zip)

## 이전 기구 · B05-PA4-L

PA4의 직결식 벌림축과 굽은 다리를 유지하고 몸통을 32 mm 줄였다. 중립 자세에서 전장은 452.6 mm, 배터리와 MG996R 12개를 포함한 예상 중량은 3.362 kg이다. 자립 보행에는 여전히 토크가 부족하므로 몸통을 지지한 상태에서 시험한다.

- [3D 조립체와 동작 시험](B05-PA4-L/Robot.html) · [변경 내역과 검증](B05-PA4-L/PROJECT.md) · [하중과 토크](B05-PA4-L/TORQUE.md)
- [SolidCraft 원본](B05-PA4-L/B05-PA4-L.sc) · [전체 ZIP](B05-PA4-L/B05-PA4-L.zip) · [K1 Max 3MF](B05-PA4-L/PA4-L-K1-Max.zip) · [출력 순서](B05-PA4-L/print/README.md)

## 이전 기구 · B05-PA4

[연속 보행](B05-PA4/Walk.html) · [인사와 놀이](B05-PA4/Wave.html) · [OLED 표정](B05-PA4/Face.html) · [동작 추가 내역과 검사](B05-PA4/MOVES.md)

허벅지 관통창을 막고 종아리 폭을 키운 개정이다. MG996R의 토크가 부족해 자립과 보행은 기구 시뮬레이션으로만 검토한다. 몸통이 지지된 상태에서 한 다리씩 맞춤을 확인한다.

- [조립체](B05-PA4/Robot.html) · [앉기](B05-PA4/Sit.html) · [전진 걷기](B05-PA4/Walk.html) · [관절 단면](B05-PA4/Section.html)
- [검토 기록](B05-PA4/PROJECT.md) · [하중과 토크](B05-PA4/TORQUE.md) · [다리 단면 비교](B05-PA4/LegSection.png) · [부품표](B05-PA4/BOM.csv)
- [SolidCraft](B05-PA4/B05-PA4.sc) · [STEP](B05-PA4/B05-PA4.step) · [전체 ZIP](B05-PA4.zip) · [PA3 교체용](B05-PA4-Upgrade.zip) · [K1 Max 3MF](B05-PA4-K1Max-3MF.zip)

## 이전 기구 · B05-PA3 상부 브리지와 관절 매립

평바닥 개정 2에서 이어진 변경이다. 상부 브리지, 어깨 가드, 벌림축, 혼과 무릎 링크의 외부 받침을 제거했다. 어깨와 링크, 체결품이 달라서 교체 목록을 먼저 확인한다.

- [상부 확대](B05-PA3/Robot.html#bridge) · [관절 확대](B05-PA3/Robot.html#joints) · [평바닥](B05-PA3/Robot.html#bottom) · [동작 시험](B05-PA3/Robot.html#motion)
- [SolidCraft](B05-PA3/B05-PA3.sc) · [STEP](B05-PA3/B05-PA3.step) · [형상 비교](B05-PA3/FlushSection.png) · [검토 기록](B05-PA3/PROJECT.md)
- [전체 ZIP](B05-PA3.zip) · [기존 기체 교체용](B05-PA3-Upgrade.zip) · [K1 Max 3MF](B05-PA3-K1Max-3MF.zip) · [부품표](B05-PA3/BOM.csv)

## 이전 기구 · B05-PA 평바닥 개정 2

바닥 돌출 턱을 제거했다. 앞뒤 바닥판 F01·02는 5 mm이고 하부 볼트는 M3×8 둥근머리 28개다. 기존 원통머리와 구분한다. [바닥 교체용 ZIP](B05-PA-Flat.zip) · [하부 확대](B05-PA/Robot.html#bottom) · [단면 비교](B05-PA/FlatSection.png) · [조립 시험편](B05-PA/print/Pan-Fit.3mf) · [28곳 측정](B05-PA/evidence/flat-bottom.csv)

A안의 낮은 헤드, CNHL S220403BK 상부 배터리실과 외부 체결부 매립을 반영했다. 기존 B05-P는 별도로 보존했다. 두 개정의 출력 부품과 나사 길이가 다르다.

- [전체 묶음](B05-PA.zip) · [SolidCraft 원본](B05-PA/B05-PA.sc) · [STEP](B05-PA/B05-PA.step)
- [동작 시험 12종](B05-PA/Robot.html#motion) · [조립체](B05-PA/Robot.html) · [배터리 교환](B05-PA/Robot.html#boards) · [실제 CAD 렌더](B05-PA/Hero.png)
- [조립 조건과 한계](B05-PA/PROJECT.md) · [부품표](B05-PA/BOM.csv) · [간섭 검사](B05-PA/COLLISIONS.md) · [체결부 측정](B05-PA/evidence/recess.csv)
- [시험편 3MF](B05-PA/print/A-Fit.3mf) · [K1 Max용 3MF 모음](B05-PA-K1Max-3MF.zip) · [출력판별 수량](B05-PA/print/README.md) · [PVC 전개도](B05-PA/print/F09.svg)

가상 동작은 CAD 위치 검토용이다. 자립·보행과 실물 체결은 아직 검증하지 않았다. 3MF는 기구 형상과 배치만 포함한다. 전원보드와 XT60 하네스 설계는 별도 검토가 필요하다.

## 당시 제작 기준 · B05-P 기성품과 3D 출력

B05의 외장과 12축 구성을 유지한다. 관절은 시판 부싱과 심으로 조립하고, 축간 109 mm 연결 링크 P08은 한 조각으로 출력한다. 별도 선삭과 금속 절단이 필요 없다. B05-P의 R02·L02·R05·L05를 사용하고 구판 R06·L06은 제외한다.

- [B05-P 전체 시스템 블록도](../../docs/robot-dog-layout.html) · [A3 PDF](../../docs/B05-P-system.pdf) · [PNG](../../docs/B05-P-system.png) · [SVG](../../docs/B05-P-system.svg) · [기존 블록도](../../docs/robot-dog-layout-initial.html#blocks-heading)
- [B05-P 제작 및 구매](B05-P/Start.html) · [전체 ZIP](B05-P.zip) · [본체 3MF 19종](B05-P-K1Max-3MF.zip) · [시험판 안내](B05-P/print/gauges/fit/guide.html#pivot)
- [SolidCraft](B05-P/B05-P.sc) · [분해도](B05-P/Robot.html#explode) · [조립 순서](B05-P/Assembly.md) · [기구 구매표](B05-P/buy/order_plan.html) · [변경 사항과 검증](B05-P/PROJECT.md)

## 설계 원본 보관 · B05 곡면 외장과 다리

아래 원본은 선삭품과 절단 봉을 쓰던 개정이다. 현재 제작에는 위 B05-P 자료를 사용한다.

- [B05 K1 Max 출력과 구매 견적](B05-Make/Start.html) · [제작 자료 ZIP](B05-Make.zip) · [전신 3MF 21종 ZIP](B05-K1Max-3MF.zip) · [판매처별 주문표](B05-Make/buy/order_plan.html)
- [전신 3D](B05/Start.html) · [분해 조립](B05/Start.html#explode) · [B04와 비교](B05/Revision.png) · [어깨 확대](B05/Detail.png)
- [SolidCraft 원본](B05/B05.sc) · [STEP](B05/B05.step) · [제작 안내](B05/PROJECT.md) · [패키지](B05-kit.zip)
- [K1 Max 출력판](B05/print/README.md) · [조립](B05/Assembly.md) · [간섭 검사](B05/COLLISIONS.md) · [하중 검토](B05/Load.md)

## 비교용 보관 · B06 범퍼와 어깨 일체형 외피

- [전신 3D](B06/Start.html) · [B05와 비교](B06/Revision.png) · [외피](B06/Shell.png) · [어깨 확대](B06/Detail.png)
- [SolidCraft 원본](B06/B06.sc) · [STEP](B06/B06.step) · [제작 안내](B06/PROJECT.md) · [패키지](B06-kit.zip)
- [K1 Max 출력판](B06/print/README.md) · [조립](B06/Assembly.md) · [간섭 검사](B06/COLLISIONS.md) · [하중 검토](B06/Load.md)

## 구판 · B04 전신 12축

- [전신 3D 뷰어](B04/Start.html) · [기판 배치](B04/Start.html#boards) · [분해 조립](B04/Start.html#explode) · [시안 비교](B04/Start.html#compare)
- [SolidCraft 원본](B04/B04.sc) · [STEP](B04/B04.step) · [제작 안내](B04/PROJECT.md) · [패키지](B04-kit.zip)
- [K1 Max 출력 순서](B04/print/README.md) · [조립 순서](B04/Assembly.md) · [부품표](B04/BOM.csv) · [하중 검토](B04/Load.md) · [간섭 검사](B04/COLLISIONS.md)

## 구판 · B03 어깨 가드와 오른쪽 앞다리

- [기구 검토](B03/Start.html) · [SolidCraft](B03/B03.sc) · [제작 안내](B03/PROJECT.md)

## 구판 · B02 오른쪽 앞다리

- [B 시안과 CAD 비교 및 동작](B02/Start.html) · [SolidCraft](B02/B02.sc) · [조립 STEP](B02/B02.step) · [제작 안내](B02/PROJECT.md)
- [출력판과 시험편](B02/print/README.md) · [조립 순서](B02/Assembly.md) · [부품과 비용](B02/buy/order_plan.html) · [검증 기록](B02/Check.md)

## 구판 · B01 오른쪽 앞다리

- [3D 조립과 동작](B01/Start.html) · [SolidCraft](B01/B01.sc) · [제작 안내](B01/PROJECT.md)
- [맞춤 시험](B01/print/fit/guide.html) · [본체 출력판](B01/print/README.md) · [조립 순서](B01/Assembly.md) · [부품과 비용](B01/buy/order_plan.html)

## 구판 · 오른쪽 앞다리 R01

- [조립 모델과 분해 순서](R01/Start.html) · [SolidCraft](R01/R01.sc) · [제작 안내](R01/PROJECT.md)
- [K1 Max 맞춤 시험](R01/print/fit/guide.html) · [배송 포함 구매표](R01/buy/order_plan.html)

