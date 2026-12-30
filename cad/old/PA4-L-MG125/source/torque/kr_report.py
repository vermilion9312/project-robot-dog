from pathlib import Path
import json,csv
D=Path(__file__).resolve().parents[2]
E=D/'evidence'
S=E/'stock'
def read(p):return json.loads(p.read_text('utf8'))
ref=read(E/'loads.json')
sets=[('미스미',S),('KSSC',S/'KSSC-6676_KSSC-6678'),('미스미 + 사미니',S/'AWU10-50_SAMINI-22-1043'),('미스미 + K2167',S/'AWU10-50_KSSC-2167')]
pairs={n:read(p/'loads.json') for n,p in sets}
labels={r['ID']:r['동작'] for r in csv.DictReader((E/'torque.csv').read_text('utf-8-sig').splitlines())}
def study(d):
 for k,name in labels.items():
  m=d['modes'][k];e=m['edge']
  hi=max(max(f['hkLength']) for f in m['frames'])
  lo=min(min(f['hkLength']) for f in m['frames'])
  s=d['tension']
  hz=(hi+6-s['L'])/s['xmax']
  yield [name,'지그' if m['fixture'] else '지면',m['leg'],m['axis'],m['count'],m['peak'],m['gap'],*[d['target']-e[x] if e else None for x in ['peak','reaction105','extreme']],*m['axisMargins'],*([d['target']-x for x in e['axisPeaks']] if e else [None]*3),lo,hi,hi+6-s['L'],hz*100,('70% 초과' if hz>.7 else '70% 이내') if s['code'].startswith('AWU') else '',ref['modes'][k]['gap']]
with (D/'Spring-torque-KR.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f)
 w.writerow('조합,R 품번,H-K 품번,전체 kg,동작,지지,기본 최대 다리,기본 최대 축,자세 수,기본 최대요구 N·m,기본 여유,모서리 여유,모서리 반력 +5% 여유,반력 편중 한계 여유,기본 R 여유,기본 H 여유,기본 K 여유,모서리 R 여유,모서리 H 여유,모서리 K 여유,HK 핀 간 최소 mm,HK 핀 간 최대 mm,HK 최대 신장 mm,HK 적용 한계 대비 %,미스미 반복 권고,이전 가정 기본 여유'.split(','))
 for n,d in pairs.items():
  for row in study(d):w.writerow([n,d['spring']['code'],d['tension']['code'],round(d['kg'],6),*[round(x,6) if isinstance(x,float) else x for x in row]])
def f(x):return '—' if x is None else f'{x:+.4f}'
txt="""# PA4-L MG125 · 국내 판매 스프링 적용 계산

[스프링 조합 전환과 동작 시험](Robot-KR.html) · [4개 조합 112개 결과 CSV](Spring-torque-KR.csv) · [구매 단위와 링크](Spring-orders-KR.csv) · [기존 설계 목표](TORQUE.md)

**가격을 우선하면 미스미 AWU10-50과 AWU10-65를 검토하고, 고리 방향이 명시된 규격을 원하면 KSSC D 6676과 6678을 선택한다.** 미스미 조합으로 전진 보행에서 모서리 하중을 적용하면 서보축 여유는 +0.0411 N·m다. 다만 오른쪽 옆걸음에서 모서리 반력을 5% 높이면 +0.0029 N·m만 남는다. 네 발의 반력이 한쪽 대각선에 가장 불리하게 몰리면 좌회전에서 −0.0236 N·m다. 모든 접지 상황을 보장할 여유는 없다.

## 한국미스미에서 확인한 구매 단위

|조합|벌림 R|허벅지와 크랭크 H–K|1대분 표시 가격|추정 완성 중량|
|---|---|---|---:|---:|
|미스미|[AWU10-50](https://kr.misumi-ec.com/vona2/detail/110302603670/?HissuCode=AWU10-50) 2,346원 × 4|[AWU10-65](https://kr.misumi-ec.com/vona2/detail/110302603670/?HissuCode=AWU10-65) 2,814원 × 4|20,640원|2.506 kg|
|KSSC|[D 6676](https://kr.misumi-ec.com/vona2/detail/221000746877/?HissuCode=6676) 5개입 27,970원|[D 6678](https://kr.misumi-ec.com/vona2/detail/221000746877/?HissuCode=6678) 5개입 27,882원|55,852원|2.492 kg|

각각 4개씩 장착한다. 가격은 국내 판매 페이지의 원화 표시값 합계이며 배송비를 제외했다. 국내 창고 재고 수량과 실제 결제 금액, 납기는 확인되지 않았다. KSSC는 종류별로 한 개씩 남는다.

## 장착 검토

기존 핀 위치, Ø6 부싱, 2 mm 걸이 폭, 외경 10 mm 공간을 유지했다. 핀 중심 거리 C에 양쪽 부싱 반지름을 더한 C+6 mm가 고리 안쪽 접촉점 사이 거리다. 자유장 L을 뺀 값이 신장량이다. 초기장력 P와 강성 k를 사용해 **힘 = P + k × (C + 6 − L)** 로 계산했다. 기존 계산의 중립 설치 장력 16.8 N과 15.6 N은 구매품의 무하중 초기장력과 다르다. R의 핀 간격은 56.67~60.73 mm, H–K는 61.49~93.07 mm다.

|품번|외경 × 선경 mm|자유장 mm|초기장력 N|강성 N/mm|중립 N|동작 장력 N|최대 신장 / 한계 mm|한 개 질량 추정 g|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
"""
for d in list(pairs.values())[:2]:
 for s in [d['spring'],d['tension']]:
  txt+=f"|{s['code']}|{s['D']} × {s['d']}|{s['L']}|{s['P']}|{s['k']}|{s['neutralN']:.3f}|{s['minN']:.2f}~{s['peakN']:.2f}|{s['extension'][1]:.2f} / {s['xmax']:.2f}|{s['g']:.2f}|\n"
txt+="""
[한국미스미 치수도와 동하중표](https://kr.misumi-ec.com/pdf/fa/2015/p2_0357.pdf) · [현행 규격표](https://kr.misumi-ec.com/vona2/detail/110302603670/?Page=17) · [KSSC D 시리즈 도면](https://www.kssc.co.jp/e_catalog2024.pdf#page=21) · [KSSC 하중표](https://www.kssc.co.jp/e_catalog2024.pdf#page=26)

**반복 운전**에서 [미스미가 권장하는 신장률](https://kr.misumi-ec.com/pdf/fa/2013/p1795.pdf)은 최대 변형의 70% 이하다. AWU10-65는 27.02 mm, 핀 중심 간격으로 86.02 mm가 이에 해당한다. 전진과 후진은 26.04 mm로 67.5%다. 권장 범위까지 약 0.98 mm만 남는다. 포복은 33.80 mm로 87.6%, 팔굽혀펴기는 34.07 mm로 88.3%다. 이 동작들은 최대 동하중 변형 38.6 mm 안에 있지만 장시간 반복용으로 권하지 않는다. AWU10-50은 최대 63.6%다. KSSC 6678은 허용 신장의 62.7%까지 쓰며 미스미의 70% 권고는 적용하지 않았다. D 시리즈의 허용하중도 피로수명 보증은 아니다.

**발주 전**에 고리 두 개가 평행한 핀에 무리 없이 걸리는지 확인한다. 미스미 A형 도면은 같은 평면에 두 고리가 그려져 있지만 한국 판매 페이지의 시리즈 공통 설명에는 90°라는 문구가 있다. 180° 대향형 여부를 발주 형번 단위로 확인한다. KSSC D는 180° 대향형이 명시되어 있다. Ø10 외경은 기존 설계 공간과 공칭치가 같으므로 외경 편차와 와셔 간섭도 확인한다. 부싱 지름과 축 간격을 바꿨다면 이 결과를 그대로 사용할 수 없다.

## 동작별 서보축 여유

FR·FL·RR·RL은 각각 오른앞·왼앞·오른뒤·왼뒤다. R은 벌림, H는 허벅지, K는 무릎 구동축이다.

양수는 비교 기준까지 남은 값이며 음수는 그 기준을 넘는 값이다. [MG996R 공칭 6 V 정지 토크](https://towerpro.com.tw/product/mg996r/) 11 kgf·cm의 30%인 0.323619 N·m를 비교 기준으로 사용했다. 연속 정격은 확인되지 않았다. 감속비 R/H/K는 3.0/3.6/2.4, 효율은 80%다. 기준 보행은 52 mm / 4초이며 보폭과 궤적을 유지했다. 모든 값은 N·m다.

기본은 발 중앙을 지지점으로 삼고 모서리는 접지하는 각 발의 안팎 끝을 조합한다. 두 경우 모두 힘과 모멘트 평형을 만족하는 비음수 반력 중 제곱합이 작은 해를 쓴다. +5%는 모서리 반력의 크기를 일괄로 5% 키운 민감도 시험이다. 편중은 네 발로 지지할 때 평형이 가능한 반력 분배의 양 끝까지 포함한다. 지그 시험은 몸통이 받쳐진 상태로 구동하므로 지면 항목은 생략했다.
"""
for n,d in list(pairs.items())[:2]:
 txt+=f"\n### {n}\n\n|동작|지지|기본 최대 축|기본 여유|모서리|반력 +5%|편중|H–K 최대 신장률|\n|---|---|---|---:|---:|---:|---:|---:|\n"
 for row in study(d):
  txt+='|'+row[0]+'|'+row[1]+'|'+row[2]+' '+row[3]+'|'+'|'.join(f(a) for a in row[6:10])+f"|{row[19]:.1f}%|\n"
txt+="""
## 강한 스프링도 비교한 결과

같은 R축 AWU10-50에 연동 스프링만 바꿔 다시 계산했다. 중립에서 힘이 맞더라도 무릎이 크게 접히면서 과도하게 당기면 K축이 힘을 더 내야 한다. 이 두 조합은 후보에서 제외했다.

|H–K 비교품|중립 장력 N|전진 모서리 여유|포복 모서리 여유|팔굽혀펴기 편중 여유|
|---|---:|---:|---:|---:|
|[SAMINI 22-1043](https://kr.misumi-ec.com/vona2/detail/221000572289/?HissuCode=22-1043)|15.84|+0.0306|−0.0199|−0.0563|
|[KSSC 2167](https://kr.misumi-ec.com/vona2/detail/221000746901/?HissuCode=2167)|18.56|−0.0060|−0.0544|−0.0907|

[사미니 규격표](https://www.spring-net.com/pdf/vol34/pdf/75.pdf)와 [KSSC K 시리즈 규격표](https://www.kssc.co.jp/e_catalog2024.pdf#page=20)를 사용했다. CSV에서 사미니는 최대 신장의 80%를 비교 상한으로 삼았다. AWU10-60은 필요한 최대 신장 39.07 mm가 허용 35.7 mm보다 크다. D 6677은 최대 장착 길이 99.07 mm가 허용 길이 97.1 mm를 넘는다.

## 계산 검증과 실물 확인

- 각 조합별로 28개 모드의 2,333개 자세와 모서리 하중 20,936조합을 비교했다. 전신 중량은 기존 출력물과 전장품을 유지하고 인장 스프링 8개의 질량을 바꿔 다시 계산했다. 선재 체적은 평균 코일 지름과 권수, 양끝 두 고리로 추정했다. 권수가 명시되지 않은 경우 유효 몸통 길이를 선경으로 나눴다. 스프링 무게중심은 두 핀의 중간점으로 근사했다.
- 실제 조립 전 스프링 1세트로 부싱 외경과 고리 정렬, 최소 간격에서의 이완, 최대 간격에서의 코일 간섭을 확인한다. Ø6 핀 중심 간격을 R 58.86 mm와 H–K 74.22 mm로 둔 상태에서 장력을 재고 표의 중립값과 대조한다. 각 끝점에서도 장력을 측정해 로트 편차를 확인한다.
- 미스미 조합에서 H–K 강성을 0.48 N/mm에 고정하면 모서리 반력 +5%까지의 공통 중립 장력 하한은 11.73 N이다. 공칭 12.014 N과 약 0.29 N 차이다. 극단 편중까지 포함하면 가능한 계산 구간은 14.51~15.02 N이므로 현재 공칭값은 벗어난다.
- 동역학, 충격, 온도, 마찰과 실제 서보 토크 저하는 별도 시험이 필요하다. 본 계산에서 음수는 설계 목표 초과를 뜻하며 실제 정지 여부를 판정하지 않는다. HTML에서 스프링은 장착 공간을 표시하며 실제 권선과 후크를 모델링한 형상은 아니다.
- [미스미 검산 기록](evidence/stock/validation.json) · [KSSC 검산 기록](evidence/stock/KSSC-6676_KSSC-6678/validation.json) · [계산 코드](source/torque/korean_stock.py)
"""
(D/'Spring-KR.md').write_text(txt,'utf8')
print('Wrote',len(txt),len(list(csv.reader((D/'Spring-torque-KR.csv').open(encoding='utf-8-sig')))))
