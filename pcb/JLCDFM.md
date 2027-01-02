# RobotDog Main v0.9.5 · JLCDFM 온라인 PCB 재검사

**PCB 제조성 검사 35개 항목에서 위험과 경고가 모두 0건이다.** 같은 파일로 진행한 [SMT 실장 검사](SMT-DFM.md)에는 표시 위험 63건이 남아 있어 실장 발주를 보류한다. 2027년 1월 2일 22시 8분 17초에 발행된 [공식 통합 PDF](exports/pcb/JLCDFM-v0.9.5.pdf)의 앞부분이 PCB 검사, 뒷부분이 실장 검사다.

[검사한 거버 ZIP](exports/pcb/RobotDog_Main_v0.9.5_4L_1oz.zip) · [EasyEDA Pro 원본](RobotDog_Main_EasyEDA_Pro.zip) · [배치도](exports/pcb/placement.html) · [로컬 측정 결과](DFM.md) · [제조사 전달 사양](exports/pcb/fabrication-notes.txt)

## 이전 판과 비교

| 검사판 | PCB 위험 / 경고 | SMT 표시 위험 / 경고 |
|---|---:|---:|
| [v0.9.2](old/v0.9.2-before-jlcdfm/JLCDFM.md) | 94 / 233 | 미실시 |
| [v0.9.3](old/v0.9.3-before-smt/JLCDFM.md) | 0 / 0 | [112 / 66](old/v0.9.3-before-smt/SMT-DFM.md) |
| [v0.9.4](old/v0.9.4-before-power-smt/JLCDFM.md) | 0 / 0 | [96 / 0](old/v0.9.4-before-power-smt/SMT-DFM.md) |
| [게이트 1차 수정](old/v0.9.5-gate-trial/JLCDFM-v0.9.5.pdf) | 0 / 0 | 63 / 1 |
| v0.9.5 최종 | 0 / 0 | [63 / 0](SMT-DFM.md) |

90 × 168 mm 4층 기판의 외곽, 부품 위치와 배선을 유지했다. 전원부 Q20과 U26~U29에 한해 납땜 패드, 솔더마스크와 스텐실을 수정하고 실크에 새 버전을 표시했다. 동박면 6개를 다시 채웠다. 두 수정안을 각각 [JLCDFM](https://jlcdfm.com/)의 새 프로젝트에서 기본 규칙으로 검사했다. 두 파일의 이름이 같으므로 아래 해시로 최종판을 구별한다.

## 검사 파일 확인

[검사용 ZIP 생성 절차](README.md#검사-재현)에서 거버 10개와 도금·비도금 드릴 2개를 묶었다. 도금 드릴에 비아 600개가 이미 들어 있어 비아 전용 파일은 중복으로 넣지 않았다. 내층 2의 외곽과 내부 빈 영역을 [별도 윤곽으로 변환](jlc_plane.py)하고 변환 전후 동박면의 차이가 0 mm²인지 확인했다. 나머지 11개 파일은 EasyEDA의 해당 출력과 바이트 단위로 같다.

저장한 원본을 다시 열어 거버를 별도로 내보낸 뒤 동박을 비교했다. 상면의 면적 차이는 약 0.00000063 mm², 나머지 세 층은 0 mm²였다. 두 출력의 [로컬 검사](exports/pcb/dfm-audit.json) 수치가 일치했다. 온라인 검사와 대조할 때는 아래 해시의 ZIP을 사용한다.

- 거버 ZIP SHA-256 `bfa5be7538e6a5b581079211836873799b11638ac16a6a2a4f18445930cae2aa`
- 통합 보고서 SHA-256 `52058b5b1a98aaea4c4786464eb6fb4cb2070441eb41e64e6d0f43486d0d6639`
