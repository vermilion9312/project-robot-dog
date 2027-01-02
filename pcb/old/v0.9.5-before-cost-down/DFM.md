# RobotDog Main v0.9.5 로컬 제조성 재검사

**[JLCDFM 공식 PCB 재검사](JLCDFM.md)에서 위험 0건, 경고 0건을 확인했다.** 아래 수치는 저장한 EasyEDA Pro 프로젝트의 거버와 드릴을 별도로 측정한 결과다. FR-4 1.6 mm, 내·외층 모두 1 oz인 4층 기판과 청색 또는 녹색 솔더마스크를 기준으로 삼았다.

[검사한 거버 ZIP](exports/pcb/RobotDog_Main_v0.9.5_4L_1oz.zip) · [공식 PDF](exports/pcb/JLCDFM-v0.9.5.pdf) · [원본 ZIP](RobotDog_Main_EasyEDA_Pro.zip) · [측정 결과](exports/pcb/dfm-audit.json) · [제조사 전달용 사양](exports/pcb/fabrication-notes.txt) · [이전 검사](old/v0.9.4-before-power-smt/DFM.md)

## 상면 실크와 조립 방향

- 실크와 겹친 패드 및 홀은 모두 0개다. 실크에서 패드까지 최소 0.271 mm, 마스크 개구까지 0.224 mm, 비아 홀까지 0.201 mm, 부품 도금홀까지 0.920 mm다. 실제 인쇄 도형의 최소 글자 높이는 1.0055 mm, 최소 획은 0.180 mm다.
- J1~J4와 J31~J38에 다리와 관절, 4개 핀의 번호와 기능을 표시했다. [JP1 확대도](exports/pcb/jp1.png)에 BOOT0과 3.3 V, 캡을 빼면 실행하고 연결하면 부트로더로 진입하는 방법을 표시했다.
- 상면 표기 247개는 단자명 21개, 핀 98개, 부품 번호 116개, 안내 10개, 제목 2개다. 공간이 부족한 부품 번호 86개는 [배치도](exports/pcb/placement.html)와 [부품표](exports/main-bom.csv)에서 찾을 수 있다.

[패드별 실크 간격 707개](exports/pcb/dfm-silk.csv)와 [문자별 높이·획 두께 247개](exports/pcb/dfm-text.csv)는 상면 좌상단에서 오른쪽으로 X, 아래쪽으로 Y가 증가한다. 크기는 mm 단위다. 글자 높이는 회전을 보정하고 획을 포함한 거버 도형의 범위를 측정했다.

## 전원부와 스텐실

표면실장 패드 623개 중 납땜하는 622개에 페이스트 개구 636개가 대응한다. [MPU-6050 11.4.2절](https://cdn.sparkfun.com/assets/a/4/6/8/e/MPU_6050.pdf#page=43)에 따라 U5의 25번 중앙 접지 구리는 마스크로 덮고 납을 바르지 않는다. 나머지 개구는 해당 접점의 노출 동박 안에 있고, 누락과 중복 배정은 0건이다. 스텐실 개구 간 최소 간격은 0.200 mm다.

- Q20 소스·게이트·드레인에 각각 6개, 1개, 8개 창이 있다. [Infineon 그림 2](https://www.infineon.com/assets/row/public/documents/24/49/infineon-bsc010n04ls6-datasheet-en.pdf#page=11)의 소스와 드레인 패턴을 유지했다. 중앙 드레인의 창은 1.70 × 1.40 mm 4개다. 게이트 동박 폭은 0.54 mm로 확대하고 마스크를 편측 0.05 mm 열었다. 게이트 창은 0.43 × 0.79 mm로 바꾸고 부품 안쪽으로 0.145 mm 이동했다.
- U26~U29의 6번은 0.25 × 0.75 mm 두 개, 9번은 0.40 × 0.95 mm 두 개다. [TI의 0.10 mm 스텐실 예시](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=33)에 맞춰 모서리를 R0.05 mm로 둥글게 하고 두 창 사이 0.20 mm를 유지했다. 실제 개구 합계는 각 패드의 87.18%, 89.94%다. 8번 VIN의 세 갈래 형상은 그대로다.
- 1~4번 동박은 0.71 × 0.28 mm, 개구는 0.56 × 0.28 mm다. 솔더마스크 설계 여유는 편측 0.025 mm, 5·10번은 0.026 mm, 8번은 0.042 mm, 나머지는 0.040 mm다. 8번의 실제 최소 여유는 0.0388 mm다.

## 4층 동박과 드릴 검사

90 × 168 mm 외곽과 부품홀 및 기구홀 위치를 유지했다. 기존 배선과 비아 600개를 유지했다. 동박면 6개를 다시 채운 뒤 저장본에서 [ERC와 DRC, 미연결 모두 0건](exports/pcb/routing-audit.json)을 확인했다. 223개 부품의 회로도와 PCB 핀 연결이 일치하고 [STEP](exports/pcb/RobotDog_Main_STEP.zip)에도 223개가 모두 있다.

거버와 드릴을 Gerbonara와 Shapely로 분석했다. 4개 층의 동박 도형을 도금홀에서 연결한 결과 네트 145개와 독립된 미연결 지정 패드 50개가 구분됐다. 단선, 합선, 고립된 동박은 없었다. 다시 연 프로젝트에서도 같은 검사 결과를 얻었다.

| 검사 항목 | 최소 실측 mm | [JLCPCB 공개 기준](https://jlcpcb.com/capabilities/Capabilities?type=1) mm |
|---|---:|---:|
| 외층 거버 선폭, 상면 / 하면 | 0.160 / 0.180 | 0.090 |
| 다른 네트 동박 간격 | 0.20046 | 0.090 |
| 다른 네트 패드 간격 | 0.212 | 0.150 |
| 동박과 외곽 가공선 | 0.536 | 0.200 |
| 비도금홀과 주변 동박 | 0.219 | 0.200 |
| 내층 비아 홀 / 부품 도금홀과 다른 네트 동박 | 0.367 / 0.602 | 0.200 / 0.300 |
| 비아끼리 / 부품 도금홀끼리 홀 간격 | 0.506 / 1.440 | 0.200 / 0.450 |
| 부품 도금홀 링 | 0.350 | 권장 0.200 |
| 마스크 개구와 다른 네트 동박 | 0.159 | 0.090 |
| 상면 / 하면 마스크 개구 사이 폭 | 0.162 / 0.638 | 청색·녹색 0.100 |

## 제조사 확인 사항

- 도금홀 684개는 비아 600개, Molex 80개, JP1 2개, J20 2개다. 비도금 드릴 10개는 J11 정렬홀 2개와 H1~H8 고정홀 8개다. H9와 H10은 GKO의 Ø13 mm 내부 가공선이다. J11 정렬홀과 SWDIO 비아의 드릴 간격은 0.532 mm다.
- [TI RPA0010A 주 4](https://www.ti.com/lit/ds/symlink/tps56837.pdf#page=32)의 편측 0.07 mm 이상은 제조사별로 달라지는 예시다. 1~4번 패드 폭 0.28 mm와 피치 0.50 mm에 그대로 적용하면 마스크가 0.08 mm 남아 [JLCPCB 공개 기준](https://jlcpcb.com/capabilities/pcb-capabilities) 0.10 mm보다 좁다. 이번 도면은 편측 0.025 mm를 적용해 직선부에 0.17 mm를 남겼다. 이 때문에 마스크 위치 오차에 더 민감하다. LDI 정렬과 각 패드의 전면 노출을 확인한 뒤 [최종 스텐실 도면과 초도품을 검사](SMT-DFM.md)한다.
- [Molex 5267](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/526/5267/022035045_sd.pdf#page=2)은 피치 2.50 mm, 홀 Ø0.85 mm다. [XT60PB-M](https://www.china-amass.net/uploads/62.XT60PB-M-SPEC-2025V0.pdf)은 피치 7.20 mm, 홀 Ø4.60 mm다. 설계값은 도면 범위에 있다. [일반 도금홀 공차](https://jlcpcb.com/help/article/difference-and-tolerance-explanation-between-via-and-pad-holes)로는 필요한 완성홀 범위를 보장할 수 없어 각각 Ø0.80~0.90 mm, Ø4.60~4.70 mm를 별도 발주 조건으로 명시했다.
- [공식 SMT DFM](SMT-DFM.md)에서 위험 63건과 경고 0건이 표시됐다. 실물 체결, 실제 리플로 품질과 [12개 모터 부하·발열 시험](CURRENT.md)은 별도로 확인해야 한다. [전원 검증 절차](POWER.md)를 따른다.

검사한 PCB 원본 SHA-256은 `1fd1d8b9a112f50c979d1bd300fd3a3c136f24c5ed0f2a0493e1775cf63eec88`이다.
