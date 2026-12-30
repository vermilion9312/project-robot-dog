from pathlib import Path
import csv,zipfile,os
os.chdir(Path(__file__).resolve().parents[1])
m=[['Sleeve.step','625ZZ 내륜 슬리브',4.98,3.2,4.9,16],['Collar.step','625ZZ 내륜 칼라',7,3.2,1.5,16],['Mini.step','623ZZ 소형 칼라',4.2,3.2,1.5,16]]
b=Path('buy')
with open(b/'CNC.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['STEP 파일','품목','외경 mm','내경 mm','길이 mm','전신 수량','오른쪽 앞다리 선행분','소재 후보']);w.writerows(row+[4,'C3604'] for row in m)
s="""B05 로봇개용 황동 선삭품 견적 요청

안녕하세요. 첨부 STEP 3종의 황동 선삭 견적을 부탁드립니다. 모든 치수는 mm 단위이며 치수 순서는 외경 × 내경 × 길이입니다.

1. Sleeve.step   Ø4.98 × Ø3.2 × 4.9    16개
2. Collar.step   Ø7.0  × Ø3.2 × 1.5    16개
3. Mini.step     Ø4.2  × Ø3.2 × 1.5    16개

C3604 기준으로 소재, 세팅, 절단면 버 제거, 부가세, 국내 일반 택배를 포함한 총액과 납기를 알려주세요. 한 번에 각 16개씩 총 48개를 제작하는 견적과, 먼저 각 4개를 제작한 뒤 확인 후 잔량 각 12개를 제작할 때의 추가 비용을 구분해 주시면 감사하겠습니다.

도면은 공칭치입니다. 슬리브가 625ZZ의 내경 5 mm에 끼워져야 하므로 외경 차이는 지름 기준 0.02 mm입니다. 임의로 대체하거나 일반 공차로 진행하기 전에 가능한 외경 상·하한과 내경, 길이 공차, 평행도 및 측정 방법을 제안해 주세요. 칼라는 실드에 닿지 않게 내륜을 지지하는 용도입니다. 표면 버와 찌그러짐이 없는 상태로 필요합니다.

현재 요청은 견적 확인용입니다. 공차와 샘플을 확인한 뒤에 제작 여부를 결정할 예정입니다.
"""
(b/'CNC.txt').write_text(s,'utf-8-sig')
with zipfile.ZipFile(b/'CNC-B05.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
 for n in ['CNC.csv','CNC.txt']:z.write(b/n,n)
 for row in m:z.write(Path('hardware')/row[0],row[0])
