# 이전 기구 설계

현재 작업은 [PA4-L MG125-J](../PA4-L-MG125-J/PROJECT.md)에서 진행한다. 아래 H의 한 판 시험 세트는 H 전용이다.

이곳에는 실험안과 구판의 SolidCraft 원본, 모델링 코드와 현재 설계의 비교·재계산에 쓰는 기준 데이터를 모았다. [예전 배포본의 로컬 경로](LOCAL.md)에는 중복되는 인쇄물, 뷰어, 압축 파일과 작업 중간 결과도 포함된다. 이들은 기존 작업 폴더에 보존하며 Git에는 중복해서 올리지 않는다.

|버전|주요 설계 파일|
|---|---|
|MG125-J 기판 3장|[전신 원본](PA4-L-MG125-J-3PCB/PA4-L-MG125-J.sc) · [몸통](PA4-L-MG125-J-3PCB/frame.sc) · [변경 이력](PA4-L-MG125-J-3PCB/README.md)|
|MG125-J 7핀 센서|[전신 원본](PA4-L-MG125-J-Pololu/PA4-L-MG125-J.sc) · [장착도](PA4-L-MG125-J-Pololu/Head-Mount.svg) · [이력](PA4-L-MG125-J-Pololu/README.md)|
|MG125-J 헤드 변경 전|[전신 원본](PA4-L-MG125-J-before-head/PA4-L-MG125-J.sc) · [몸통](PA4-L-MG125-J-before-head/frame.sc) · [변경 이력](PA4-L-MG125-J-before-head/README.md)|
|archive|[B05-PA.sc](archive/B05-PA-r1/B05-PA.sc)|
|B01|[B01.sc](B01/B01.sc)|
|B02|[B02.sc](B02/B02.sc)|
|B03|[B03.sc](B03/B03.sc) · [preliminary.sc](B03/preliminary.sc)|
|B04|[B04.sc](B04/B04.sc) · [Chassis.sc](B04/Chassis.sc) · [Module.sc](B04/Module.sc)|
|B05|[B05.sc](B05/B05.sc) · [Chassis.sc](B05/Chassis.sc) · [Module.sc](B05/Module.sc)|
|B05-Make|[생성 코드](B05-Make/source/)|
|B05-P|[B05-P.sc](B05-P/B05-P.sc) · [Chassis.sc](B05-P/Chassis.sc) · [Module.sc](B05-P/Module.sc)|
|B05-PA|[B05-PA.sc](B05-PA/B05-PA.sc) · [Chassis.sc](B05-PA/Chassis.sc) · [Module.sc](B05-PA/Module.sc)|
|B05-PA3|[B05-PA3.sc](B05-PA3/B05-PA3.sc) · [Chassis.sc](B05-PA3/Chassis.sc) · [Module.sc](B05-PA3/Module.sc)|
|B05-PA4|[B05-PA4.sc](B05-PA4/B05-PA4.sc) · [Chassis.sc](B05-PA4/Chassis.sc) · [Module.sc](B05-PA4/Module.sc)|
|B05-PA4-L|[B05-PA4-L.sc](B05-PA4-L/B05-PA4-L.sc) · [Chassis.sc](B05-PA4-L/Chassis.sc) · [Module.sc](B05-PA4-L/Module.sc) · [frontFix.sc](B05-PA4-L/frontFix.sc) · [rearFix.sc](B05-PA4-L/rearFix.sc)|
|B05-PA4-R|[생성 코드](B05-PA4-R/source/)|
|B05-PA4-S|[B05-PA4-S.sc](B05-PA4-S/B05-PA4-S.sc) · [Chassis.sc](B05-PA4-S/Chassis.sc) · [Module.sc](B05-PA4-S/Module.sc)|
|B05-PA5|[B05-PA5.sc](B05-PA5/B05-PA5.sc) · [Chassis.sc](B05-PA5/Chassis.sc) · [Module.sc](B05-PA5/Module.sc)|
|B06|[B06.sc](B06/B06.sc) · [Chassis.sc](B06/Chassis.sc) · [Module.sc](B06/Module.sc)|
|PA4-L-HTD|[PA4-L-HTD.sc](PA4-L-HTD/PA4-L-HTD.sc) · [FR.sc](PA4-L-HTD/FR.sc)|
|PA4-L-HTD-FR|[FR.sc](PA4-L-HTD-FR/FR.sc)|
|PA4-L-HTD-S|[PA4-L-HTD-S.sc](PA4-L-HTD-S/PA4-L-HTD-S.sc) · [FR.sc](PA4-L-HTD-S/FR.sc)|
|PA4-L-HTD-S2|[PA4-L-HTD-S2.sc](PA4-L-HTD-S2/PA4-L-HTD-S2.sc) · [FR.sc](PA4-L-HTD-S2/FR.sc)|
|PA4-L-HTD-S3|[PA4-L-HTD-S3.sc](PA4-L-HTD-S3/PA4-L-HTD-S3.sc) · [FR.sc](PA4-L-HTD-S3/FR.sc)|
|PA4-L-MG125|[PA4-L-MG125.sc](PA4-L-MG125/PA4-L-MG125.sc) · [frame.sc](PA4-L-MG125/frame.sc) · [leg.sc](PA4-L-MG125/leg.sc)|
|PA4-L-MG125-C|[PA4-L-MG125-C.sc](PA4-L-MG125-C/PA4-L-MG125-C.sc) · [frame.sc](PA4-L-MG125-C/frame.sc) · [leg.sc](PA4-L-MG125-C/leg.sc)|
|PA4-L-MG125-D|[PA4-L-MG125-D.sc](PA4-L-MG125-D/PA4-L-MG125-D.sc) · [frame.sc](PA4-L-MG125-D/frame.sc) · [leg.sc](PA4-L-MG125-D/leg.sc)|
|PA4-L-MG125-E|[PA4-L-MG125-E.sc](PA4-L-MG125-E/PA4-L-MG125-E.sc) · [frame.sc](PA4-L-MG125-E/frame.sc) · [leg.sc](PA4-L-MG125-E/leg.sc)|
|PA4-L-MG125-F|[PA4-L-MG125-F.sc](PA4-L-MG125-F/PA4-L-MG125-F.sc) · [frame.sc](PA4-L-MG125-F/frame.sc) · [leg.sc](PA4-L-MG125-F/leg.sc)|
|PA4-L-MG125-FR|[PA4-L-MG125-FR.sc](PA4-L-MG125-FR/PA4-L-MG125-FR.sc)|
|PA4-L-MG125-G|[PA4-L-MG125-G.sc](PA4-L-MG125-G/PA4-L-MG125-G.sc) · [frame.sc](PA4-L-MG125-G/frame.sc) · [leg.sc](PA4-L-MG125-G/leg.sc)|
|PA4-L-MG125-G-FR|[생성 코드](PA4-L-MG125-G-FR/source/)|
|PA4-L-MG125-G-FR-One|[생성 코드](PA4-L-MG125-G-FR-One/source/)|
|PA4-L-MG125-H|[SolidCraft](PA4-L-MG125-H/PA4-L-MG125-H.sc) · [동작 검토](PA4-L-MG125-H/Robot.html) · [설계 기록](PA4-L-MG125-H/PROJECT.md)|
|PA4-L-MG125-H-FR-One|[이전 오른쪽 앞다리 시험 세트](PA4-L-MG125-H-FR-One/START.html) · [부품표](PA4-L-MG125-H-FR-One/BOM-FR.csv)|
|PA4-L-MG125-M|[PA4-L-MG125-M.sc](PA4-L-MG125-M/PA4-L-MG125-M.sc) · [frame.sc](PA4-L-MG125-M/frame.sc) · [leg.sc](PA4-L-MG125-M/leg.sc)|
|R01|[R01.sc](R01/R01.sc)|
