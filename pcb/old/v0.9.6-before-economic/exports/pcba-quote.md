# RobotDog Main v0.9.6 · JLCPCB 5장 실장 견적

**5장 합계 451.04달러, 장당 평균 90.21달러.** 2027년 1월 2일 22시 55분 JLCPCB의 Quote & Order 화면 기준이다. 한국 배송비와 통관 시 세금은 별도다. 발주나 결제는 하지 않았다.

| 5장 합계 USD | [v0.9.5](../old/v0.9.5-before-cost-down/exports/pcba-quote.md) | v0.9.6 | 절감액 | v0.9.6 원화 환산 |
|---|---:|---:|---:|---:|
| PCB 제작 | 58.69 | 57.64 | 1.05 | 76,696원 |
| 부품 60종 및 실장 여분 | 473.63 | 254.18 | 219.45 | 338,214원 |
| 스텐실·실장·포장 등 | 139.22 | 139.22 | 0.00 | 185,248원 |
| **총액** | **671.54** | **451.04** | **220.50** | **600,158원** |
| 장당 평균 | 134.31 | 90.21 | 44.10 | 120,032원 |

이전 견적과 같은 [1월 1일 기준 1달러당 1,330.61원](https://www.investing.com/currencies/usd-krw-historical-data)을 적용했다. 장당 원화는 총액에서 계산했다. **총액은 32.8%, 부품비는 46.3% 줄었다.** 이번에는 제작 파일 확인료 1.05달러가 없다. 기존과 같은 확인료를 가정하면 총액은 452.09달러다.

## 부품 교체 효과

| 위치 | 기존 품번 | 새 품번 | 기존 USD | 변경 USD | 절감 USD |
|---|---|---|---:|---:|---:|
| L1~L4, 20개 | XAL7030-332MEC | FEXU0660S3R3MGS | 151.0600 | 14.8420 | 136.2180 |
| L5, 5개 | XAL7030-103MEC | FEXU0660S100MGS | 38.6415 | 3.1535 | 35.4880 |
| U5, 5개 | MPU-6050 | MPU-6000 | 111.1165 | 63.3760 | 47.7405 |
| **합계** | | | **300.8180** | **81.3715** | **219.4465** |

[전원 설계](../POWER.md)에 인덕터의 전류 정격과 발열 계산을 정리했다. MPU-6000은 기존 I²C 주소와 센서 측정 범위를 유지한다. [단종 공지](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/5488/PCN-000614.pdf) 대상이므로 재주문 시 조달 가능 여부를 확인한다.

## 견적 조건

- 90 × 168 mm, FR-4 TG135, 4층, 1.6 mm, 내·외층 각각 1 oz, 청색 마스크, 백색 실크, Plugged 비아, 유연 HASL(납 함유). 실장용 가장자리 포함 시 100 × 168 mm다.
- Standard PCBA, 상면 한쪽, 장당 223개, 총 1,115개 실장. Molex 5267 단자 90개와 J20 5개를 포함한다. 실장 여분 및 최소 구매량을 포함한 견적 수량은 1,548개다.
- 기본 일정은 PCB 제작 3일과 조립 5~6일이며 배송 전 예상 중량은 2.52 kg이다. 특수 스텐실, 공정용 가장자리 제거 및 기능 시험은 선택하지 않았다. 추가 공정이나 개별 공차 요청에 따른 비용은 미확정이다.
- [거버](pcb/RobotDog_Main_v0.9.6_4L_1oz.zip) · [견적에 업로드한 BOM](quote/JLCPCB_quote_BOM_v0.9.6.csv) · [기준 부품표](smt-dfm/RobotDog_BOM_v0.9.6.csv) · [견적용 좌표](smt-dfm/JLCDFM_CPL_v0.9.6.csv) · [실장 검토](../SMT-DFM.md) · [제조사 확인 사항](pcb/fabrication-notes.txt)

## 견적에만 적용한 두 항목

기존 견적에서 품절로 대체한 두 품목은 동일한 조건으로 비교했다. 두 위치의 설계 부품 번호는 그대로다. 온라인 배치 목록에서 장당 223개를 대조했다. L5는 견적에 5개가 잡혔고, JLCPCB 배치 미리보기에서는 본체가 뚜렷이 보이지 않았다. 조립 전 공급사와 L5 기준점 및 패드 정렬, 각 부품 방향을 확인한다.

| 위치 | 기존 JLC 번호 | 견적에 사용한 번호 | 확인 사항 |
|---|---|---|---|
| J20 | C9900017179 | [C19268037](https://jlcpcb.com/partdetail/Changzhou_AmassElec-XT60PB_M_GY/C19268037) | AMASS XT60PB-M.G.Y. [공급사 도면](https://datasheet.lcsc.com/datasheet/pdf/ac3e984e4e880d174bc8bce4a23dd7f9.pdf?productCode=C19268037#page=3)과 [설계 기준 도면](https://www.china-amass.net/uploads/62.XT60PB-M-SPEC-2025V0.pdf)의 피치는 7.20 mm로 같지만 홀 지름과 전류 정격 표기가 다르다. 실제 공급품의 Ø4.60 mm 홀 적합성, 1번 양극 방향과 정격을 확인한다. |
| U25 | C316459 | [C311983](https://jlcpcb.com/partdetail/TexasInstruments-TPS54302DDCR/C311983) | TI TPS54302DDCR 동일 제조사 품번이다. 5개 실장과 예비 1개가 포함됐다. |

## 세부 비용

| 구분 | 항목 | USD |
|---|---|---:|
| PCB | 설계 검토 및 생산 준비 | 25.00 |
| PCB | 청색 마스크 | 5.00 |
| PCB | 내층 1 oz | 17.24 |
| PCB | 기판 5장 | 10.40 |
| PCB | 제작 파일 확인 | 0.00 |
| **PCB 소계** | | **57.64** |
| PCBA | 실장 준비 | 25.75 |
| PCBA | 스텐실 | 8.27 |
| PCBA | 부품 구입 | 254.18 |
| PCBA | 피더 장착 | 86.80 |
| PCBA | 표면실장 | 6.71 |
| PCBA | 수작업 납땜 공임 | 3.61 |
| PCBA | 수작업 조립 | 7.16 |
| PCBA | 포장 | 0.52 |
| PCBA | 특수 부품 수수료 | 0.40 |
| **PCBA 소계** | 부품 포함 | **393.40** |

## 품목별 부품비

5장분 합계 금액이 큰 순서다. 같은 부품인 U2·U11·U22는 한 행으로 합산했다. 61행의 BOM이 60종으로 집계된다. 실장 수량과 견적 수량의 차이는 여분과 최소 구매량이다.

| 품번 | JLC 번호 | 위치 | 실장 수량 | 견적 수량 | 금액 USD |
|---|---|---|---:|---:|---:|
| MPU-6000 | [C92401](https://jlcpcb.com/partdetail/C92401) | U5 | 5 | 5 | 63.3760 |
| TPS56837RPAR | [C22428366](https://jlcpcb.com/partdetail/C22428366) | U26, U27, U28, U29 | 20 | 20 | 36.9880 |
| FTSH-107-01-L-DV-K-A | [C5563894](https://jlcpcb.com/partdetail/C5563894) | J11 | 5 | 5 | 28.9855 |
| PCA9685PW,118 | [C2678753](https://jlcpcb.com/partdetail/C2678753) | U3 | 5 | 5 | 15.0540 |
| FEXU0660S3R3MGS | [C49232926](https://jlcpcb.com/partdetail/C49232926) | L1, L2, L3, L4 | 20 | 20 | 14.8420 |
| GRM32ER71E226KE15L | [C21397](https://jlcpcb.com/partdetail/C21397) | C110, C111, C122, C123, C124, C130, C131, C132, C138, C139, C140, C146, C147, C148 | 70 | 70 | 12.3340 |
| GRM32ER71H106KA12L | [C77102](https://jlcpcb.com/partdetail/C77102) | C109, C120, C121, C128, C129, C136, C137, C144, C145 | 45 | 45 | 9.9225 |
| LM74700QDBVRQ1 | [C2941042](https://jlcpcb.com/partdetail/C2941042) | U20 | 5 | 5 | 9.8205 |
| TPS3700DDCR | [C33002](https://jlcpcb.com/partdetail/C33002) | U21 | 5 | 5 | 7.5925 |
| STM32F103C8T6 | [C8734](https://jlcpcb.com/partdetail/C8734) | U1 | 5 | 5 | 7.2895 |
| 0451010.MRL | [C44479](https://jlcpcb.com/partdetail/C44479) | F1, F2, F3, F4 | 20 | 22 | 4.9060 |
| BSC010N04LS6ATMA1 | [C7220836](https://jlcpcb.com/partdetail/C7220836) | Q20 | 5 | 5 | 4.8735 |
| 22-03-5045 | [C185198](https://jlcpcb.com/partdetail/C185198) | J1, J2, J3, J4, J12, J13, J31, J32, J33, J34, J35, J36, J37, J38 | 70 | 71 | 4.5511 |
| CD74HC4067M96 | [C496123](https://jlcpcb.com/partdetail/C496123) | U4 | 5 | 5 | 4.5050 |
| TCA9548APWR | [C130026](https://jlcpcb.com/partdetail/C130026) | U10 | 5 | 5 | 3.6365 |
| FEXU0660S100MGS | [C56308145](https://jlcpcb.com/partdetail/C56308145) | L5 | 5 | 5 | 3.1535 |
| INA180A1IDBVR | [C122228](https://jlcpcb.com/partdetail/C122228) | U23 | 5 | 5 | 2.5230 |
| 22035065 | [C185191](https://jlcpcb.com/partdetail/C185191) | J9, J14, J15, J16 | 20 | 20 | 2.4540 |
| AP2112K-3.3TRG1 | [C51118](https://jlcpcb.com/partdetail/C51118) | U2, U11, U22 | 15 | 15 | 2.3085 |
| RTT25R010FTE | [C105142](https://jlcpcb.com/partdetail/C105142) | R107, R108, R109, R110 | 20 | 24 | 2.3016 |
| XT60PB-M.G.Y | [C19268037](https://jlcpcb.com/partdetail/C19268037) | J20 | 5 | 5 | 1.8105 |
| TPS54302DDCR | [C311983](https://jlcpcb.com/partdetail/C311983) | U25 | 5 | 6 | 1.4994 |
| BZT52C12-7-F | [C124196](https://jlcpcb.com/partdetail/C124196) | D21 | 5 | 13 | 1.2337 |
| SMAJ15A-13-F | [C110520](https://jlcpcb.com/partdetail/C110520) | D20 | 5 | 9 | 1.0962 |
| CL10C151JB8NNNC | [C37298](https://jlcpcb.com/partdetail/C37298) | C127, C135, C143, C151 | 20 | 30 | 0.6990 |
| 1N5819HW-7-F | [C82544](https://jlcpcb.com/partdetail/C82544) | D2 | 5 | 15 | 0.6615 |
| TLV9001IDBVR | [C398363](https://jlcpcb.com/partdetail/C398363) | U24 | 5 | 7 | 0.6377 |
| X49SM8MSD2SC | [C12674](https://jlcpcb.com/partdetail/C12674) | Y1 | 5 | 6 | 0.5850 |
| CC0603KRX7R9BB104 | [C14663](https://jlcpcb.com/partdetail/C14663) | C6, C7, C8, C9, C10, C11, C13, C14, C16, C19, C22, C30, C100, C101, C102, C103, C106, C108, C112, C125, C133, C141, C149 | 115 | 130 | 0.5070 |
| CL10A105KB8NNNC | [C15849](https://jlcpcb.com/partdetail/C15849) | C1, C2, C12, C31, C32, C34, C35, C104, C105 | 45 | 55 | 0.4785 |
| TS-1088-AR02016 | [C720477](https://jlcpcb.com/partdetail/C720477) | SW1 | 5 | 9 | 0.4545 |
| B-2100S02P-A110 | [C124375](https://jlcpcb.com/partdetail/C124375) | JP1 | 5 | 10 | 0.2720 |
| CL10A106KP8NNNC | [C19702](https://jlcpcb.com/partdetail/C19702) | C33, C36 | 10 | 20 | 0.2620 |
| CL10C680JB8NNNC | [C28262](https://jlcpcb.com/partdetail/C28262) | C113 | 5 | 20 | 0.2480 |
| KT-0603W | [C2290](https://jlcpcb.com/partdetail/C2290) | D1 | 5 | 20 | 0.2460 |
| CL10A475KO8NNNC | [C19666](https://jlcpcb.com/partdetail/C19666) | C3 | 5 | 20 | 0.2280 |
| 0603WAF1002T5E | [C25804](https://jlcpcb.com/partdetail/C25804) | R1, R2, R3, R5, R10, R23, R27, R32, R33, R34, R35, R36, R37, R38, R39, R40, R41, R42, R102, R105, R121, R124, R127, R130 | 120 | 130 | 0.1820 |
| CL10B103KB8NNNC | [C1589](https://jlcpcb.com/partdetail/C1589) | C18, C107 | 10 | 26 | 0.1742 |
| CL10B473KB8NNNC | [C1622](https://jlcpcb.com/partdetail/C1622) | C126, C134, C142, C150 | 20 | 30 | 0.1710 |
| CL10C330JB8NNNC | [C1663](https://jlcpcb.com/partdetail/C1663) | C4, C5 | 10 | 20 | 0.1520 |
| CL10B102KB8NNNC | [C1588](https://jlcpcb.com/partdetail/C1588) | C15, C20, C21 | 15 | 25 | 0.1375 |
| CL10B222KB8NNNC | [C16033](https://jlcpcb.com/partdetail/C16033) | C17 | 5 | 20 | 0.1300 |
| 0603WAF5602T5E | [C23206](https://jlcpcb.com/partdetail/C23206) | R140, R141, R142, R143, R144, R145, R146, R147, R148, R149, R150, R151 | 60 | 70 | 0.1260 |
| 0603WAF2200T5E | [C22962](https://jlcpcb.com/partdetail/C22962) | R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21, R22 | 60 | 70 | 0.1120 |
| 0603WAF4702T5E | [C25819](https://jlcpcb.com/partdetail/C25819) | R152, R153, R154, R155, R156, R157, R158, R159, R160, R161, R162, R163 | 60 | 70 | 0.0980 |
| 0603WAF1623T5E | [C22815](https://jlcpcb.com/partdetail/C22815) | R122, R125, R128, R131 | 20 | 30 | 0.0570 |
| 0603WAF1003T5E | [C25803](https://jlcpcb.com/partdetail/C25803) | R111, R112, R113, R114, R115 | 25 | 35 | 0.0490 |
| 0603WAF4701T5E | [C23162](https://jlcpcb.com/partdetail/C23162) | R7, R8, R30, R31 | 20 | 30 | 0.0420 |
| 0603WAF9102T5E | [C23265](https://jlcpcb.com/partdetail/C23265) | R120, R123, R126, R129 | 20 | 30 | 0.0420 |
| 0603WAF3301T5E | [C22978](https://jlcpcb.com/partdetail/C22978) | R100 | 5 | 20 | 0.0380 |
| 0603WAF2202T5E | [C31850](https://jlcpcb.com/partdetail/C31850) | R106 | 5 | 20 | 0.0380 |
| 0603WAF1001T5E | [C21190](https://jlcpcb.com/partdetail/C21190) | R24, R25, R26 | 15 | 25 | 0.0375 |
| 0603WAF2673T5E | [C22963](https://jlcpcb.com/partdetail/C22963) | R101 | 5 | 20 | 0.0360 |
| 0603WAF3163T5E | [C25814](https://jlcpcb.com/partdetail/C25814) | R104 | 5 | 20 | 0.0340 |
| 0603WAF2700T5E | [C22966](https://jlcpcb.com/partdetail/C22966) | R117 | 5 | 20 | 0.0340 |
| 0603WAF8201T5E | [C25981](https://jlcpcb.com/partdetail/C25981) | R118 | 5 | 20 | 0.0340 |
| 0603WAF1004T5E | [C22935](https://jlcpcb.com/partdetail/C22935) | R103 | 5 | 20 | 0.0320 |
| 0603WAF1332T5E | [C25952](https://jlcpcb.com/partdetail/C25952) | R116 | 5 | 20 | 0.0320 |
| 0603WAF2201T5E | [C4190](https://jlcpcb.com/partdetail/C4190) | R6 | 5 | 20 | 0.0300 |
| 0603WAF0000T5E | [C21189](https://jlcpcb.com/partdetail/C21189) | R9 | 5 | 20 | 0.0280 |
| **합계** | **60종** | | **1,115** | **1,548** | **254.1824** |
