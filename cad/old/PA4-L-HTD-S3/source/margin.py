"""Summarise measured geometry and quasi-static load envelopes. No motor duty rating is assumed."""
from load_math import ROOT,OUT,PREV,AXIS,KEYS,LIMIT,read,digest
import csv,json
def render(d,details,names):
    M=d['modes']
    B=read(OUT/'s2-edge.json')
    assert B['hashes']['loads']==d['source']['previousLoads']
    feet={k:v for k,v in M.items() if not v['fixture']}
    fixed={k:v for k,v in M.items() if v['fixture']}
    E={k:v['edge'] for k,v in feet.items()}
    assert len(E)==17 and all(v and not v['invalid'] for v in E.values())
    def peaks(rows,field='axisPeaks'):return [max(v[field][j] for v in rows.values()) for j in range(3)]
    def gap(x):return [LIMIT-v for v in x]
    nominal=peaks(feet)
    current=peaks(E)
    critical=[max(E,key=lambda k:E[k]['axisPeaks'][j]) for j in range(3)]
    rigid=peaks({k:v['rigid'] for k,v in feet.items()})
    extreme=peaks(E,'extremeAxes')
    high=peaks(E,'axis105')
    prior=B['axisPeaks']
    oldext=B['extremeAxes']
    counts=sum(v['count'] for v in E.values())
    ground=sum(v['count'] for v in feet.values())
    full=sum(v['count'] for v in M.values())
    minS=min(E,key=lambda k:E[k]['minSupport'])
    S=E[minS]['minSupport']
    assert counts-E['crawl']['count']==B['count'] and ground-E['crawl']['samples']==B['samples']
    digest0=digest(OUT/'loads.json')
    study=dict(source=digest0,baseline=digest(OUT/'s2-edge.json'),old=prior,new=current,gap=gap(current),
         critical=critical,fixture=peaks(fixed),nominal=nominal,edge105=high,extreme=extreme,rigid=rigid,
         contacts=ground,combinations=counts,frames=full,minSupport=S,minMode=minS,limit=LIMIT)
    (OUT/'s3-margin.json').write_text(json.dumps(study,indent=2),'utf8')
    with (OUT/'edge-modes.csv').open('w',encoding='utf-8-sig',newline='') as f,(OUT/'edge-frames.csv').open('w',encoding='utf-8-sig',newline='') as g:
        a,b=csv.writer(f),csv.writer(g)
        a.writerow(['id','동작','표본 수','조합 수','평형 불가','최소 지지 mm','최대 높이차 mm']+[t+' '+j+' N·m' for t in ['S2 모서리','S3 모서리','기준 차이','반력 105%','반력 편중 한계','강체 최저점'] for j in AXIS])
        b.writerow(['id','동작','프레임','축','다리','최대 N·m','여유 N·m','지지 mm','높이차 mm']+
           [k+' 모서리' for k in KEYS]+[k+' N' for k in KEYS]+[k+' '+j+' N·m' for k in KEYS for j in AXIS])
        for k,v in feet.items():
            e=E[k]
            a.writerow([k,names[k],v['count'],e['count'],e['invalid'],e['minSupport'],e['maxSpread'],
                *(v['previousEdgeAxes'] or ['']*3),*e['axisPeaks'],*gap(e['axisPeaks']),*e['axis105'],*e['extremeAxes'],*v['rigid']['axisPeaks']])
            for i,x in enumerate(v['frames']):
                for tag in ['roll','hip','knee']:
                    h=x['edge'][tag]
                    b.writerow([k,names[k],i,h['axis'],h['leg'],h['peak'],LIMIT-h['peak'],h['support'],h['spread'],*h['signs'],*h['forces'],*h['torque']])
    def col(x):return '|'.join(f'{v:.3f}' if v is not None else '신규' for v in x)
    def row(t,x):return '|'+t+'|'+col(x)+'|'+col(gap(x))+'|'
    labels=['벌림','허벅지','무릎 구동']
    loc={'FR':'오른앞','FL':'왼앞','RR':'오른뒤','RL':'왼뒤'}
    lines=[row(t,arr) for t,arr in [('S2 양쪽 모서리',prior),('S3 계획 접점',nominal),('S3 평면 최저점',rigid),
        ('**S3 양쪽 모서리**',current),('S3 모서리에서 반력 105%',high),('S2 반력 편중 한계',oldext),('S3 반력 편중 한계',extreme),('S3 몸통 고정 11종',peaks(fixed))]]
    modes=['|'+names[k]+'|'+str(v['count'])+'|'+col([(v['previousEdgeAxes'] or [None])[0],*E[k]['axisPeaks'],LIMIT-E[k]['axisPeaks'][0],E[k]['minSupport']])+'|' for k,v in feet.items()]
    cases=[]
    for j,(tag,k) in enumerate(zip(['roll','hip','knee'],critical)):
        h=E[k][tag]
        cases.append(f"- {labels[j]}축은 {names[k]} {h['at']}번 표본의 {loc[h['leg']]} 다리에서 {h['peak']:.4f} N·m이다. 이때 해당 발의 수직반력은 {h['forces'][KEYS.index(h['leg'])]:.2f} N이다.")
    g=read(OUT/'gait-report.json')
    w=E['walk']
    oldwalk=B['modes']['walk']
    nl=chr(10)
    doc=f"""# PA4-L-HTD-S3 · 발바닥 모서리 하중과 토크

[최악 자세](Robot.html#critical) · [전진 보행](Robot.html#edge) · [발목 확대](Robot.html#ankle) · [동작별 비교](Robot.html#margins) · [발 조립](print/ANKLE.md)

HTD-45H 12개와 본체, 링크 길이를 유지했다. 압축 스프링만 강하게 하면 공중으로 든 발에서 역방향 토크가 증가한다. 대신 발 접점을 한쪽당 33 mm 안으로 옮겨 지면반력의 팔길이를 줄이고, 압축 스프링의 중립 반력도 25.16 N에서 19.95 N으로 낮췄다. 중립 중심 간격은 298.2 → 232.2 mm다. 추정 중량은 S2 {d['previousKg']:.3f} kg에서 S3 {d['kg']:.3f} kg으로 바뀐다.

## 같은 기준으로 비교

[Hiwonder 사양](https://www.hiwonder.com/products/htd-45h)의 11.1 V 최대 토크 45 kgf·cm를 4.413 N·m로 환산했다. 기존과 같은 30%인 **{LIMIT:.4f} N·m**를 임시 설계 기준으로 쓴다. 제조사가 보증한 연속 허용 토크는 확인되지 않았다. 여유는 각 축의 최대 절댓값을 이 기준에서 뺀 값이다. 모든 값은 N·m이고 각 열의 최댓값은 서로 다른 순간일 수 있다.

|조건|벌림 R|허벅지 H|무릎 K|R 여유|H 여유|K 여유|
|---|---:|---:|---:|---:|---:|---:|
{nl.join(lines)}

전진 보행의 모서리 벌림축은 {oldwalk['axisPeaks'][0]:.3f} → {w['axisPeaks'][0]:.3f} N·m이다. 전후진은 한 주기 52 mm / 4초, 옆걸음은 14 mm / 3.8초, 회전은 5° / 3.8초다. 옆걸음과 회전에서는 몸통 좌우 이동 진폭을 7 → 11 mm로 넓히고 피치를 1°로 맞췄다. 회전 동작에 한해 몸통 전후 이동 진폭은 12 → 10 mm로 줄였다. 옆걸음과 회전 모두 전후 이동 곡선의 기울기를 완만하게 해 방향 전환 때의 가속도를 낮췄다. 발의 기준 위치와 회전량은 유지했다. 발의 계획 접점 기준으로 지지 중 위치 오차는 최대 {g['max_projected_contact_slip_mm']:.2g} mm다. 실제 마찰과 미끄러짐을 측정한 값은 아니다.

{nl.join(cases)}

S2는 접지 16종이다. S3에서 추가한 [낮은 포복 걷기](Robot.html#crawl)는 몸통을 일반 보행보다 {g['motions']['crawl']['drop_mm']-2:.1f} mm 낮춘다. 접지 동작 16종만 맞춰 비교하면 S3 최대 토크는 R·H·K 순으로 {' / '.join(f'{x:.3f}' for x in peaks({k:v for k,v in E.items() if k!='crawl'}))} N·m이다.

## 접지 동작별 최대값

모서리 조합 중 벌림축의 최소 여유와 무게중심 투영점에서 지지 다각형 경계까지의 최소 거리도 표시했다. 표본 번호는 0부터 시작한다.

|동작|표본|S2 R|S3 R|S3 H|S3 K|R 여유|지지 여유 mm|
|---|---:|---:|---:|---:|---:|---:|---:|
{nl.join(modes)}

## 하중 모델과 한계

- 28종 {full:,}표본에서 각 다리의 링크 중력과 스프링 가상일을 적용했다. 접지 17종 {ground:,}표본은 실제 TPU 메시의 양쪽 끝단에서 각 자세의 최저점을 구했다. 세 발 지지에서는 8가지, 네 발에서는 16가지로 총 {counts:,}조합이다. 한 발에 몸무게 전부가 실리는 낙하나 충돌은 포함하지 않는다.
- 조합마다 수직력과 두 방향 모멘트가 평형인 음이 아닌 반력을 구한다. 주 결과는 반력 제곱합 최소 해를 쓴다. 쏠림 한계는 4점 지지에서 같은 평형을 만족하는 모든 수직반력 배분의 양 끝을 비교한다. 105%는 기존 반력만 키운 민감도다.
- 모서리 강제 조건의 발 사이 높이 차이는 최대 {max(v['maxSpread'] for v in E.values()):.2f} mm다. 모든 점이 같은 평면에 닿으려면 국소 요철이나 패드 변형이 필요하다. 평면 최저점 결과와 구분한다. 최소 지지 여유는 S2 {B['minSupport']:.2f} → S3 {S:.2f} mm이며 S3 최저는 {names[minS]}다. 수평 관성, 마찰, 차체 진동과 넘어짐은 별도 검증이 필요하다.
- 압축 스프링은 [KSSC 1143](https://www.kssc.co.jp/catalog/K_a_pack.html?mo=1), 허벅지·무릎 보조는 [KSSC 2167](https://www.kssc.co.jp/catalog/K_h_pack.html)이다. 스프링의 초기 힘과 마찰, 인쇄물 강성은 실측 전이다. 출력물 질량 ±20%, 전장 ±40% 민감도 범위는 {d['lightKg']:.3f} ~ {d['heavyKg']:.3f} kg이다.
- [추가 반력 검산](evidence/edge-crosscheck.json)의 rollSensitivity는 벌림축의 스프링 힘 90·100·110% 중 최대값이다. nominal은 기본 질량, heavy는 상한 질량이다. all_reactions는 편중 한계, balanced는 최소 제곱합, 105는 접지반력 5% 증가를 의미한다. force 단위는 N, 그 외 피크는 N·m이다. 토크 여유가 양수여도 연속 보행과 출력물 파손 한계를 보장하지 않는다.

[동작별 모서리 비교 CSV](evidence/edge-modes.csv) · [표본별 세 축의 최악 조합 CSV](evidence/edge-frames.csv) · [전체 동작 CSV](evidence/loads-modes.csv) · [전체 관절·반력 CSV](evidence/loads-frames.csv) · [진단용 JSON](evidence/s3-margin.json)
"""
    if (OUT/'inertia-screen.json').exists() and read(OUT/'inertia-screen.json')['source']==digest0:
        dyn=read(OUT/'inertia-screen.json')['modes']
        report='\n'.join('|'+names[k]+'|'+col(item['peak'])+'|'+col(item['extreme'])+f"|{item['minSupport']:.2f}|" for k,item in dyn.items())
        doc+=f"""
## 이동 중 가속도의 영향

전진, 후진, 포복, 좌우 옆걸음, 좌우 회전의 주기 시작과 끝을 연결해서 무게중심 위치의 2차 차분으로 가속도를 추정했다. 각 링크가 같은 병진 가속도로 움직인다고 가정하고 접촉 반력 방향을 함께 기울였다. 각 발의 수평 반력은 수직 반력에 비례하도록 놓았다. 표의 마지막 열은 이 조건에서 투영한 지지 다각형의 최소 여유다.

|이동|벌림|허벅지|무릎|편중 벌림|편중 허벅지|편중 무릎|지지 mm|
|---|---:|---:|---:|---:|---:|---:|---:|
{report}

단위는 N·m이다. [가속도 검산 파일](evidence/inertia-screen.json)에 표본별 가속도, 수평력과 수직력의 비, 평형 여부를 기록했다. 링크별 각운동량 변화와 모터 회전자 관성, 착지 충격, 패드 탄성 및 실제 마찰은 반영하지 않았다. 이 계산은 무게중심 병진의 영향만 살피는 보조 지표다.
"""
    (ROOT/'TORQUE.md').write_text(doc,'utf8')
    print('Estimate',study,flush=True)
if __name__=='__main__':
    from load_text import NAMES
    render(read(OUT/'loads.json'),read(OUT/'loads-mass.json'),NAMES)
