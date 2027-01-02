# RobotDog Main v0.9.7 · JLCPCB 5장 제작, 2장 전체 실장

**234.25달러, 약 311,677원.** JLCPCB Quote & Order에서 2027년 1월 2일 23시 30분에 확인했다. 부품이 실장된 기판 2장과 빈 기판 3장이다. 배송비, 세금과 환전 수수료는 별도다. 쿠폰은 적용하지 않았으며 주문하지 않았다.

| 항목 | 변경 전 5장 제작·2장 실장 USD | 최종 USD | 절감 USD | 최종 환산액 |
|---|---:|---:|---:|---:|
| PCB 5장 | 51.57 | 51.57 | 0.00 | 68,615원 |
| 2장분 부품 및 여분 | 111.99 | 85.61 | 26.38 | 113,907원 |
| 확장 부품 수수료 | 89.61 | 77.25 | 12.36 | 102,783원 |
| 준비·스텐실·납땜 등 | 20.19 | 19.82 | 0.37 | 26,371원 |
| **합계** | **273.36** | **234.25** | **39.11** | **311,677원** |

[1월 1일 환율](https://www.investing.com/currencies/usd-krw-historical-data) 1달러당 1,330.53원으로 환산했다. 합계는 달러 총액을 한 번에 환산해 원 단위로 반올림했다. 같은 조건의 v0.9.6 대비 약 52,037원(14.3%) 절약했다. 20만원 예산을 약 111,677원 초과한다. 현재 비용에서 부품값만 모두 빼도 제작과 실장에 148.64달러가 든다.

## 비교 기준과 변경 사항

- 세 견적 모두 90 × 168 mm 단일 기판, FR-4 TG135 1.6 mm, 4층 전체 1 oz, 녹색 마스크, 백색 실크, 납 함유 HASL, 상면 조립 기준이다. 최종 견적은 Economic, PCB 3일, 조립 3~4일, 표시 중량 1.85 kg이다. 이전 [청색 5장 전체 실장](../old/v0.9.6-before-economic/exports/pcba-quote.md)의 451.04달러와는 수량과 서비스가 다르다.
- [U5 LSM6DSVETR](https://jlcpcb.com/partdetail/STMicroelectronics-LSM6DSVETR/C41785564)는 2개 5.6874달러다. 이전 MPU-6000 2개 25.3504달러에서 19.6630달러 절감했다. 더 저렴한 LSM6DS3TR-C는 견적에서 Standard 전용으로 표시됐다. 센서까지 실장한 [Standard 비교안](../old/v0.9.7-standard-trial/README.md)은 270.49달러였다.
- **펌웨어 변경이 필요하다.** ETR 전용 제조사 원문은 확보하지 못했다. [ST 제품군 연결도](https://www.st.com/resource/en/datasheet/lsm6dsv.pdf#page=44)와 [ETR 공급사 자료](https://www.lcsc.com/product-detail/C41785564.html)를 대조했다. 발주 전 ETR의 호환성을 확인하고 초도품에서 I²C 0x6A, 장치 ID, 축 방향과 인터럽트를 검사한다.
- [전원부](../POWER.md)는 다리별 TPS56837 4개, 3.3 µH 인덕터, 퓨즈와 역극성·서지·저전압·과전압 보호를 유지했다. 동일 정격의 삼성 1210 커패시터로 바꾸고, 감시 전원 제너는 12 V 500 mW에서 허용차를 좁혔다. 5 V 피드백 분압은 공용 부품으로 변경했다. 커패시터의 부하 시 실효 용량과 실물 온도, 12개 동시 구동은 시제품 시험 대상이다.
- U5 전용 C17·C18을 제거하고 C107·R116·R117과 D21을 Basic 또는 Preferred로 전환했다. [JLCPCB 수수료 안내](https://jlcpcb.com/help/article/pcb-assembly-faqs)에 따라 부품 단가와 품번별 비용을 함께 비교했다. 실제 화면에 청구된 확장 부품 수수료는 29종에서 25종으로 줄었다. 전원 보호와 동작 모드를 정하는 저항은 유지했다.

## 실장 범위와 견적용 대체품

상면 실장 목록 60행과 JLCPCB 배치 목록의 부품 번호·위치가 모두 일치했다. 한 장에 **221개**, 두 장에 **442개**를 실장한다. AP2112K가 들어가는 U2·U11·U22는 한 품번으로 6개가 잡혔다. STDC14 2개, XT60 2개, Molex 5267 4핀 28개와 6핀 8개, JP1 2개를 포함한다. 배터리·모터·상대 커넥터·점퍼 캡과 펌웨어 기록·기능 시험은 포함하지 않았다.

| 위치 | 설계 기준 | 견적에 사용한 번호 | 확인 사항 |
|---|---|---|---|
| J11 | C5563894 | [C7423888](https://jlcpcb.com/partdetail/C7423888) | 키·고정핀·접점 길이를 유지한 [Samtec FTSH-107-01-L-DV-K-A-P](https://www.samtec.com/products/ftsh-107-01-l-dv-k-a-p-tr)로 2개 1.4218달러 절약했다. 조립 후 흡착 패드를 제거한다. |
| J20 | C9900017179 | [C19268037](https://jlcpcb.com/partdetail/Changzhou_AmassElec-XT60PB_M_GY/C19268037) | AMASS XT60PB-M.G.Y. [공급사 도면](https://datasheet.lcsc.com/datasheet/pdf/ac3e984e4e880d174bc8bce4a23dd7f9.pdf?productCode=C19268037#page=3)과 [설계 기준 도면](https://www.china-amass.net/uploads/62.XT60PB-M-SPEC-2025V0.pdf)의 피치는 7.20 mm로 같지만 홀 지름과 전류 정격 표기가 다르다. 실제 공급품의 Ø4.60 mm 홀 적합성, 1번 양극 방향과 정격을 확인한다. |
| U25 | C316459 | [C311983](https://jlcpcb.com/partdetail/TexasInstruments-TPS54302DDCR/C311983) | TI TPS54302DDCR 동일 제조사 품번이다. 2개 실장과 예비 3개가 포함됐다. |

## 세부 비용

| 화면 항목 | USD |
|---|---:|
| 제작 준비비 | 25.00 |
| 내층 동박 1 oz | 17.17 |
| 기판 | 9.40 |
| **PCB 합계** | **51.57** |
| 실장 준비비 | 8.24 |
| 스텐실 | 1.55 |
| 부품 59종 | 85.61 |
| 확장 부품 수수료 25종 × 3.09 | 77.25 |
| SMT 실장 | 2.56 |
| 수작업 납땜 공임 | 3.61 |
| 수작업 조립 | 3.00 |
| 질소 리플로 | 0.86 |
| **조립 합계** | **182.68** |
| **제작 및 조립 합계** | **234.25** |

[최신 거버](pcb/RobotDog_Main_v0.9.7_4L_1oz.zip) · [견적 BOM](quote/JLCPCB_quote_BOM_v0.9.7.csv) · [설계 BOM](smt-dfm/RobotDog_BOM_v0.9.7.csv) · [견적 산출 당시 좌표](smt-dfm/JLCDFM_CPL_v0.9.7.csv) · [견적 BOM 재검사용 좌표](smt-dfm/JLCDFM_quote_CPL_v0.9.7.csv) · [제조사 확인 사항](pcb/fabrication-notes.txt)

[견적에 사용한 거버](../old/v0.9.7-standard-trial/exports/pcb/RobotDog_Main_v0.9.7_4L_1oz.zip)는 두 센서 시안의 공통 배선이다. 최종 센서 품번 반영 후 다시 내보내 [제조성 검사](../DFM.md)를 실시했다. 외곽, 드릴, 마스크, 스텐실 및 실크는 같다. 동박 재출력 시 상면 면적 차이는 0.000001 mm² 미만이고 나머지 3층은 같다. [공식 재검사](../SMT-DFM.md)에서 견적용 U25(C311983)의 방향 오류 11건을 확인했다. 검사 사본에서 U25만 270°에서 0°로 변경하자 11건이 모두 사라졌다. 견적 산출 당시 좌표를 실장에 사용하지 않는다. 제조사와 1번 핀 및 나머지 지적 사항을 확인한다. 도면 확인, 스텐실 별도 요구, 엑스레이 검사나 공차 요청에 따라 견적이 달라질 수 있다.

## 두 장분 부품비

견적 수량은 최소 구매량과 여분을 포함한다. 금액이 큰 순서다.

| 품번 | JLC 번호 | 위치 | 실장 수량 | 견적 수량 | 금액 USD |
|---|---|---|---:|---:|---:|
| TPS56837RPAR | [C22428366](https://jlcpcb.com/partdetail/C22428366) | U26, U27, U28, U29 | 8 | 8 | 17.6384 |
| FTSH-107-01-L-DV-K-A-P | [C7423888](https://jlcpcb.com/partdetail/C7423888) | J11 | 2 | 2 | 10.1724 |
| FEXU0660S3R3MGS | [C49232926](https://jlcpcb.com/partdetail/C49232926) | L1, L2, L3, L4 | 8 | 8 | 7.3256 |
| PCA9685PW,118 | [C2678753](https://jlcpcb.com/partdetail/C2678753) | U3 | 2 | 2 | 6.0216 |
| LSM6DSVETR | [C41785564](https://jlcpcb.com/partdetail/C41785564) | U5 | 2 | 2 | 5.6874 |
| LM74700QDBVRQ1 | [C2941042](https://jlcpcb.com/partdetail/C2941042) | U20 | 2 | 2 | 3.9282 |
| CL32B226KAJNNNE | [C309062](https://jlcpcb.com/partdetail/C309062) | C110, C111, C122, C123, C124, C130, C131, C132, C138, C139, C140, C146, C147, C148 | 28 | 30 | 3.2340 |
| TPS3700DDCR | [C33002](https://jlcpcb.com/partdetail/C33002) | U21 | 2 | 2 | 3.0370 |
| STM32F103C8T6 | [C8734](https://jlcpcb.com/partdetail/C8734) | U1 | 2 | 2 | 2.9158 |
| CL32B106KBJNNNE | [C138687](https://jlcpcb.com/partdetail/C138687) | C109, C120, C121, C128, C129, C136, C137, C144, C145 | 18 | 18 | 2.8674 |
| INA180A1IDBVR | [C122228](https://jlcpcb.com/partdetail/C122228) | U23 | 2 | 5 | 2.5230 |
| 22-03-5045 | [C185198](https://jlcpcb.com/partdetail/C185198) | J1, J2, J3, J4, J12, J13, J31, J32, J33, J34, J35, J36, J37, J38 | 28 | 29 | 2.3490 |
| 0451010.MRL | [C44479](https://jlcpcb.com/partdetail/C44479) | F1, F2, F3, F4 | 8 | 10 | 2.2300 |
| BSC010N04LS6ATMA1 | [C7220836](https://jlcpcb.com/partdetail/C7220836) | Q20 | 2 | 2 | 1.9494 |
| CD74HC4067M96 | [C496123](https://jlcpcb.com/partdetail/C496123) | U4 | 2 | 2 | 1.8020 |
| TCA9548APWR | [C130026](https://jlcpcb.com/partdetail/C130026) | U10 | 2 | 2 | 1.4546 |
| FEXU0660S100MGS | [C56308145](https://jlcpcb.com/partdetail/C56308145) | L5 | 2 | 2 | 1.2614 |
| TPS54302DDCR | [C311983](https://jlcpcb.com/partdetail/C311983) | U25 | 2 | 5 | 1.2495 |
| RTT25R010FTE | [C105142](https://jlcpcb.com/partdetail/C105142) | R107, R108, R109, R110 | 8 | 12 | 1.1508 |
| 22035065 | [C185191](https://jlcpcb.com/partdetail/C185191) | J9, J14, J15, J16 | 8 | 8 | 0.9816 |
| AP2112K-3.3TRG1 | [C51118](https://jlcpcb.com/partdetail/C51118) | U2, U11, U22 | 6 | 6 | 0.9234 |
| SMAJ15A-13-F | [C110520](https://jlcpcb.com/partdetail/C110520) | D20 | 2 | 6 | 0.7308 |
| XT60PB-M.G.Y | [C19268037](https://jlcpcb.com/partdetail/C19268037) | J20 | 2 | 2 | 0.7242 |
| 1N5819HW-7-F | [C82544](https://jlcpcb.com/partdetail/C82544) | D2 | 2 | 15 | 0.6615 |
| CL10C151JB8NNNC | [C37298](https://jlcpcb.com/partdetail/C37298) | C127, C135, C143, C151 | 8 | 20 | 0.4660 |
| TLV9001IDBVR | [C398363](https://jlcpcb.com/partdetail/C398363) | U24 | 2 | 5 | 0.4555 |
| CL10C680JB8NNNC | [C28262](https://jlcpcb.com/partdetail/C28262) | C113 | 2 | 20 | 0.2480 |
| BZT52B12 | [C22395569](https://jlcpcb.com/partdetail/C22395569) | D21 | 2 | 15 | 0.2010 |
| X49SM8MSD2SC | [C12674](https://jlcpcb.com/partdetail/C12674) | Y1 | 2 | 2 | 0.1950 |
| B-2100S02P-A110 | [C124375](https://jlcpcb.com/partdetail/C124375) | JP1 | 2 | 7 | 0.1904 |
| CC0603KRX7R9BB104 | [C14663](https://jlcpcb.com/partdetail/C14663) | C6, C7, C8, C9, C10, C11, C13, C14, C16, C19, C22, C30, C100, C101, C102, C103, C106, C108, C112, C125, C133, C141, C149 | 46 | 46 | 0.1794 |
| CL10A105KB8NNNC | [C15849](https://jlcpcb.com/partdetail/C15849) | C1, C2, C12, C31, C32, C34, C35, C104, C105 | 18 | 18 | 0.1566 |
| TS-1088-AR02016 | [C720477](https://jlcpcb.com/partdetail/C720477) | SW1 | 2 | 2 | 0.1010 |
| 0603WAF1002T5E | [C25804](https://jlcpcb.com/partdetail/C25804) | R1, R2, R3, R5, R10, R23, R27, R32, R33, R34, R35, R36, R37, R38, R39, R40, R41, R42, R102, R105, R121, R124, R127, R130 | 48 | 48 | 0.0672 |
| CL10A106KP8NNNC | [C19702](https://jlcpcb.com/partdetail/C19702) | C33, C36 | 4 | 4 | 0.0524 |
| CL10B473KB8NNNC | [C1622](https://jlcpcb.com/partdetail/C1622) | C126, C134, C142, C150 | 8 | 8 | 0.0456 |
| 0603WAF5602T5E | [C23206](https://jlcpcb.com/partdetail/C23206) | R140, R141, R142, R143, R144, R145, R146, R147, R148, R149, R150, R151 | 24 | 24 | 0.0432 |
| 0603WAF2200T5E | [C22962](https://jlcpcb.com/partdetail/C22962) | R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21, R22 | 24 | 24 | 0.0384 |
| 0603WAF1623T5E | [C22815](https://jlcpcb.com/partdetail/C22815) | R122, R125, R128, R131 | 8 | 20 | 0.0380 |
| 0603WAF2673T5E | [C22963](https://jlcpcb.com/partdetail/C22963) | R101 | 2 | 20 | 0.0360 |
| 0603WAF3163T5E | [C25814](https://jlcpcb.com/partdetail/C25814) | R104 | 2 | 20 | 0.0340 |
| 0603WAF4702T5E | [C25819](https://jlcpcb.com/partdetail/C25819) | R152, R153, R154, R155, R156, R157, R158, R159, R160, R161, R162, R163 | 24 | 24 | 0.0336 |
| CL10B102KB8NNNC | [C1588](https://jlcpcb.com/partdetail/C1588) | C15, C20, C21 | 6 | 6 | 0.0330 |
| CL10C330JB8NNNC | [C1663](https://jlcpcb.com/partdetail/C1663) | C4, C5 | 4 | 4 | 0.0304 |
| 0603WAF9102T5E | [C23265](https://jlcpcb.com/partdetail/C23265) | R120, R123, R126, R129 | 8 | 20 | 0.0280 |
| KT-0603W | [C2290](https://jlcpcb.com/partdetail/C2290) | D1 | 2 | 2 | 0.0246 |
| CL10A475KO8NNNC | [C19666](https://jlcpcb.com/partdetail/C19666) | C3 | 2 | 2 | 0.0228 |
| 0603WAF1003T5E | [C25803](https://jlcpcb.com/partdetail/C25803) | R111, R112, R113, R114, R115 | 10 | 10 | 0.0140 |
| 0603WAF4701T5E | [C23162](https://jlcpcb.com/partdetail/C23162) | R7, R8, R30, R31 | 8 | 8 | 0.0112 |
| 0603B103K500NT | [C57112](https://jlcpcb.com/partdetail/C57112) | C107 | 2 | 2 | 0.0090 |
| 0603WAF1001T5E | [C21190](https://jlcpcb.com/partdetail/C21190) | R24, R25, R26 | 6 | 6 | 0.0090 |
| 0603WAF5600T5E | [C23204](https://jlcpcb.com/partdetail/C23204) | R117 | 2 | 2 | 0.0064 |
| 0603WAF3301T5E | [C22978](https://jlcpcb.com/partdetail/C22978) | R100 | 2 | 2 | 0.0038 |
| 0603WAF2202T5E | [C31850](https://jlcpcb.com/partdetail/C31850) | R106 | 2 | 2 | 0.0038 |
| 0603WAF8201T5E | [C25981](https://jlcpcb.com/partdetail/C25981) | R118 | 2 | 2 | 0.0034 |
| 0603WAF1004T5E | [C22935](https://jlcpcb.com/partdetail/C22935) | R103 | 2 | 2 | 0.0032 |
| 0603WAF1302T5E | [C22797](https://jlcpcb.com/partdetail/C22797) | R116 | 2 | 2 | 0.0032 |
| 0603WAF2201T5E | [C4190](https://jlcpcb.com/partdetail/C4190) | R6 | 2 | 2 | 0.0030 |
| 0603WAF0000T5E | [C21189](https://jlcpcb.com/partdetail/C21189) | R9 | 2 | 2 | 0.0028 |
| **합계** | **59종** | | **442** | **585** | **85.6119** |
