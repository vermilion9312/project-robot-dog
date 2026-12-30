"""Korean report, 27-row CSV and frame-level 12-servo reaction audit."""
from load_math import *
NAMES={'wave':'앞발 흔들어 인사','bow':'기지개 켜기','scrape':'앞발로 땅 긁기','look':'두리번거리기','pushup':'팔굽혀펴기','sway':'좌우로 흔들기','orbit':'엉덩이 돌리기','dance':'리듬 댄스','back':'뒤로 걷기','left':'왼쪽 옆걸음','right':'오른쪽 옆걸음','turnleft':'왼쪽으로 돌기','turnright':'오른쪽으로 돌기','sit':'앉기 · 일어서기','walk':'전진 걷기','trot':'대각선 교대 들기','cycle':'한 발씩 순서대로','pace':'좌우 교대 들기','front':'앞발 번갈아 들기','lift':'네 발 동시에 들기','squat':'몸 낮추기','trim':'기립 자세 전환','single':'선택 다리 들기','roll':'벌림축 시험','hip':'허벅지축 시험','knee':'무릎 구동축 시험','manual':'직접 조절 · 초기 중립'}
LEG={'FR':'오른앞','FL':'왼앞','RR':'오른뒤','RL':'왼뒤'}
AX={'R':'벌림','H':'허벅지','K':'무릎 크랭크'}
FORM={False:'접지',True:'몸통 고정'}
def num(v,n=3):return f'{v:.{n}f}' if v is not None else '—'
def hot(d):return LEG[d['leg']]+' '+AX[d['axis']] if d['leg'] else '—'
def split(x):return x if x is not None else ''
def write(d,details):
    modes=d['modes'];assert set(modes)==set(NAMES)
    standing=d['neutral'];walk=modes['walk']
    spring=d['spring'];effect=d['allR'];check=details['springCheck']
    springRows='\n'.join(f"| {x['Rdeg']:+}° | {x['lengthMm']:.3f} | {x['forceN']:.3f} | {x['armMm']:.3f} | {x['Nm']:.3f} | {r['motorNm']:+.3f} |"
        for x,r in zip(check['extrema'],check['manualFR']))
    oldR=max(x['previousAxisPeaks'][0] for x in modes.values())
    stiffWorst=max(modes,key=lambda k:modes[k]['R']['peak'])
    rpeak=modes[stiffWorst]['R']
    targetOffset=effect['preloadDeltaN']
    allowable=(f"중립 스프링 힘 {spring['preload']+targetOffset[0]:.3f}~{spring['preload']+targetOffset[1]:.3f} N에서 이론상 해당 기준에 든다."
               if targetOffset[0]<=targetOffset[1] else "중립 힘만 바꿔서는 모든 표본을 30% 기준 안에 넣을 수 없다.")
    assert all(x['peak'] for x in modes.values())
    with (OUT/'loads-modes.csv').open('w',encoding='utf-8-sig',newline='') as a,(OUT/'loads-frames.csv').open('w',encoding='utf-8-sig',newline='') as b:
        A=csv.writer(a);B=csv.writer(b)
        A.writerow(['id','동작','시험 조건','자세 수','평형 불가 수','최대 프레임(0부터)','최대 다리','최대 축','최대 N·m','구속 대비 사용률 %','구속 한계까지 N·m','구속 한계 배수','30% 기준 차이 N·m','50% 기준 차이 N·m','최소 지지 여유 mm','벌림 최대 N·m','허벅지 최대 N·m','무릎 구동 최대 N·m','가벼운 조건 최대 N·m','무거운 조건 최대 N·m','강체 접점 최대 N·m','지면반력 배분 최악 N·m','이전 HTD R 최대 N·m','현재 중량 보조 미적용 R 최대 N·m','R 표본 RMS N·m','R 최대 다리','R 최대 프레임(0부터)','R 30% 기준 차이 N·m','반력 105% R 최대 N·m','스프링 힘 90% R 최대 N·m','스프링 힘 110% R 최대 N·m'])
        B.writerow(['id','동작','시험 조건','프레임(0부터)','접지 다리','지지 여유 mm','최대 다리','최대 축','최대 N·m','구속 한계까지 N·m','30% 기준 차이 N·m']+[k+'_'+j+' N·m' for k in KEYS for j in AXIS]+[k+' N' for k in KEYS]+[k+' '+attr for attr in ('R °','길이 mm','스프링 힘 N','유효 모멘트팔 mm','보조 N·m') for k in KEYS])
        for k,m in modes.items():
            p=m['peak'];prefix=[k,NAMES[k],FORM[m['fixture']]]
            r=m['R']
            A.writerow(prefix+[m['count'],m['invalid'],m['at'],m['leg'],m['axis'],p,100*p/STALL,STALL-p,STALL/p,LIMIT-p,STALL/2-p,split(m['minSupport']),*m['axisPeaks'],m['light']['peak'],m['heavy']['peak'],m.get('rigid',{}).get('peak',''),m['worst'] if not m['fixture'] else '',m['previousAxisPeaks'][0],r['rawPeak'],r['rms'],r['leg'],r['at'],LIMIT-r['peak'],r['reaction105'],r['force090'],r['force110']])
            for i,f in enumerate(m['frames']):
                t=f['peak']
                B.writerow(prefix+[i,' '.join(f['contacts']),split(f['support']),f['leg'],f['axis'],t,STALL-t if t else '',LIMIT-t if t else '']+
                   list(f['torque'] if f['torque'] is not None else ['']*12)+list(f['forces'] if f['forces'] is not None else ['']*4)+
                   [x for attr in ('Rangle','springLength','forceN','momentArm','assist') for x in f[attr]])
    kg=d['kg'];grams=d['grams'];base=d['groupMoments']['Chassis'][3]
    group={k:v for k,v in modes.items() if not v['fixture']}
    key=max(group,key=lambda k:group[k]['peak']);crit=group[key]
    skey=min(group,key=lambda k:group[k]['minSupport'])
    rr=min(group,key=lambda k:group[k]['rigid']['minSupport'])
    rc=max(group,key=lambda k:group[k]['rigid']['peak'])
    count=sum(x['count'] for x in group.values())
    allcount=sum(x['count'] for x in modes.values())
    m=walk['frames'][walk['at']]
    top=KEYS.index(m['leg'])
    stat=details['stationary']
    rear=next(x for x in details['parts'] if x['id']=='F02_Rear')
    f=standing['forces']
    comparison=''
    if (OUT/'normal-slice.json').exists():
        normal=read(OUT/'normal-slice.json')
        comparison=f"같은 외장 12종을 벽 3줄·인필 20%로 슬라이스하면 {normal['total_g']:.2f} g이고, 벽 2줄·인필 8%·상하 3층으로 슬라이스하면 {details['slicedG']:.2f} g이다. 두 설정의 차이는 {normal['total_g']-details['slicedG']:.2f} g이다. 이는 이전 모델의 CAD 밀도 추정치와 비교한 차이와 구분해야 한다."
    if (OUT/'roll-old.json').exists():
        rollOld=read(OUT/'roll-old.json')
        comparison+=f" 이전 모듈의 같은 조건 [5개 부품 프린트판](evidence/roll-old.json)은 {rollOld['filament_g']:.2f} g이다."
    text=[f"""# PA4-L-HTD-S · 벌림축 스프링과 HTD-45H 12축의 토크 여유

[동작 시험](Robot.html#walk) · [동작 27종 요약 CSV](evidence/loads-modes.csv) · [프레임별 12축 토크와 반력 CSV](evidence/loads-frames.csv) · [계산 데이터](evidence/loads.json) · [질량과 무게중심](evidence/loads-mass.json)

배터리와 전장을 포함한 예상 질량은 **{kg:.3f} kg**, 무게는 {kg*G:.1f} N이다. 전진 시 가장 큰 준정적 요구 토크는 **{walk['peak']:.3f} N·m**로 {hot(walk)}축에서 나온다. 해당 자세에서 그 발의 수직 반력은 {m['forces'][top]:.2f} N이다. 가장 큰 토크를 요구하는 접지 동작은 {NAMES[key]}이며, 최대 {crit['peak']:.3f} N·m다.

[Hiwonder HTD-45H 사양](https://www.hiwonder.com/products/htd-45h)의 11.1 V 구속 토크 45 kgf·cm는 {STALL:.3f} N·m다. **전진 시 구속 한계까지 {STALL-walk['peak']:.3f} N·m가 남는다.** 회전이 멈춘 상태의 최대치라 지속 운전 허용치로 해석할 수 없다. 제조사 사양표에 연속 정격이 명시되지 않아 비교용으로 기존 PA4-L의 50%({STALL/2:.3f} N·m)와 더 보수적인 30%({LIMIT:.3f} N·m)를 함께 계산했다. 30%는 발열과 동하중을 검토하기 위해 임의로 설정한 값이다.

- 전진 시 기존 50% 기준의 차이는 {STALL/2-walk['peak']:+.3f} N·m, 30% 기준의 차이는 {LIMIT-walk['peak']:+.3f} N·m다. 음수는 선택한 목표를 넘긴 양이다.
- {NAMES[key]}에는 50% 기준으로 {STALL/2-crit['peak']:+.3f} N·m만 남는다. 같은 조건에서 요구 토크가 {100*(STALL/2/crit['peak']-1):.1f}%만 커져도 이 비교 기준에 도달한다.
- 전진의 최소 지지 여유는 계획 접점 기준 {walk['minSupport']:.2f} mm이고 발바닥 메쉬의 최저 접점 기준 {walk['rigid']['minSupport']:.2f} mm다. 무게중심의 수직 투영점에서 지지 다각형 가장자리까지의 거리다. 작을수록 기울기나 접촉 위치 변화에 민감하다.
- 피크와 여유는 계산된 정지 자세별 값이다. 보행 중 충격, 가속·제동, 마찰과 백래시, 전압 강하 및 열 누적을 포함하지 않았다. 실제 보행 성능이나 안전한 구동 속도를 보증할 수 없다.

## 벌림축 보조 효과

동작 시험 27종에서 벌림축 모터의 최대 요구량은 이전 PA4-L-HTD의 {oldR:.3f} N·m에서 **{effect['peak']:.3f} N·m**로 {100*(1-effect['peak']/oldR):.1f}% 줄었다. 새 기구의 질량을 유지한 채 스프링 보조만 빼면 {effect['rawPeak']:.3f} N·m다. 보조 후 절댓값이 가장 큰 지점은 {NAMES[stiffWorst]}의 {rpeak['at']}번 표본, {LEG[rpeak['leg']]} 벌림축으로 부호를 포함해 {rpeak['signed']:+.3f} N·m다.

| 동작 | 이전 R 최대 | 새 중량에서 보조 제외 | 보조 후 R 최대 | 보조 후 R 표본 RMS | 보조 후 전 축 최대 |
|---|---:|---:|---:|---:|---:|
{chr(10).join(f"| {NAMES[k]} | {v['previousAxisPeaks'][0]:.3f} | {v['R']['rawPeak']:.3f} | {v['R']['peak']:.3f} | {v['R']['rms']:.3f} | {v['peak']:.3f} |" for k in ('walk','right','turnleft','sit','lift') for v in [modes[k]])}

단위는 N·m다. 표본 RMS는 각 프레임과 네 다리를 같은 비중으로 계산했다. 발을 띄우면 다리 무게와 스프링이 같은 방향으로 작용하므로 서보가 둘을 모두 버텨야 한다. 허벅지와 무릎 크랭크에는 직접 보조가 없다. 전체 27종 중 {sum(x['peak']>LIMIT for x in modes.values())}개가 한 축 이상에서 30% 기준을 넘는다.

### 캠과 스프링

각 어깨에 [한국미스미 {spring['sku']}]({spring['url']}) 압축 스프링을 한 개씩 적용했다. [KSSC 규격표]({spring['reference']})상 외경 {spring['od']:g} mm, 선경 {spring['wire']:g} mm, 총 {spring['turns']}권, 자유장 {spring['free']:g} mm, 공칭 강성 {spring['rate']:.3f} N/mm다. 허용 하중은 높이 {spring['minLength']:g} mm에서 {spring['maxForce']:.2f} N이다. [공차표](https://www.kssc.co.jp/e_catalog2024.pdf#page=15)의 허용 하중 공차 ±10%는 변형 4 mm 이상 조건이며 자유장·강성·밀착 높이는 참고값이다. 장착 전 아래 세 높이에서 각 스프링의 힘을 따로 측정해야 한다.

| R 각도 | 길이 mm | 힘 N | 모멘트팔 mm | 스프링 토크 N·m | 발을 띄운 모터 토크 N·m |
|---|---:|---:|---:|---:|---:|
{springRows}

마지막 열은 허벅지와 크랭크를 0°에 두고 몸통을 고정한 수동 시험 결과다. ±6° 양 끝은 기본 동작 표본과 별도로 계산했다. 전원을 끄면 스프링이 다리를 양의 방향으로 밀 수 있다.

- 다리별 벌림각 q에 대해 슈가 캠을 따라 움직인다. 길이 L = 40 + 26 sin(q) + 13(cos(q) − 1) mm이고 모멘트팔 dL/dq = 26 cos(q) − 13 sin(q) mm다. 미분은 라디안 기준이다.
- 스프링이 공급하는 토크는 1.735 × (57 − L) × (dL/dq) ÷ 1,000 N·m다. 이를 부호 있는 기존 요구 토크에서 뺀다. 저장 에너지를 미분해 검산한 최대 차이는 {check['maxResidualNm']:.2e} N·m다.
- 고정 가이드 안에서 슈는 길이 변화만큼, 코일 무게중심은 그 절반만큼 수직 이동한다. 이 이동에 따른 무게중심과 중력 토크 변화를 반영했다. 캠과 슈의 마찰·들뜸·탄성 변형·피로는 별도 시험이 필요하다.

### 벌림축 민감도

기본 27종에서 벌림축의 30% 기준 여유는 {LIMIT-effect['peak']:+.3f} N·m다. 캠 형상과 스프링 강성을 고정하고 초기 압축력만 바꾼다고 가정하면 {allowable}

| 조건 | R 최대 N·m | 30% 기준 여유 N·m |
|---|---:|---:|
{chr(10).join(f"| {label} | {p:.3f} | {LIMIT-p:+.3f} |" for label,p in [('기본',effect['peak']),('스프링 힘 90%',effect['force090']),('스프링 힘 110%',effect['force110']),('수직 반력만 105%',effect['reaction105']),('가벼운 조립',max(v['light']['R']['peak'] for v in modes.values())),('무거운 조립',max(v['heavy']['R']['peak'] for v in modes.values())),('강체 접점',max(v['rigid']['R']['peak'] for v in group.values()))])}

90%와 110%는 전 구간에서 스프링 힘 전체를 일괄 조정해 본 가정이다. 반력 105%는 접점의 하중 변화에 대한 민감도이며 그 순간의 다른 반력과 관성을 다시 풀지는 않았다. 표의 조건은 하나씩 바꿨다.

## 중량 산정

몸통·전장·배터리가 {base:.3f} kg, 부착용 나사를 포함한 다리 하나가 {(kg-base)/4:.3f} kg이다. 좌우는 대칭이고 앞뒤는 장착 위치가 다르다. 전후 축 중심은 X = ±124 mm, 좌우 기준은 Y = ±18 mm다.

| 항목 | 합계 g | 산정 방식 |
|---|---:|---|
| PLA 출력물 | {grams['pla']:.1f} | 몸통 0.835, 다리 0.840 g/cm³를 기본값으로 사용하고 외장 12종과 다리 7종은 슬라이스 질량 적용 |
| 스프링 | {grams['spring']:.1f} | {spring['sku']} 4개, SUS304 계열 7.93 g/cm³ 가정 |
| TPU 발 패드 | {grams['tpu']:.1f} | 앞뒤 네 개, 각 3.32 g |
| HTD-45H | {grams['servo']:.1f} | 제조사 표기 64 g × 12, 보조축 포함 |
| 3S 배터리 | {grams['battery']:.1f} | [CNHL S220403BK 2200 mAh](https://chinahobbyline.com/collections/best-lipo-battery-for-durafly-brewster-buffalo-v2-920mm/products/cnhl-black-series-shorty-2200mah-3s-11-1v-40c-lipo-battery-with-xt60-plug) 한 팩 |
| 기판·센서·배선·고정재 | {grams['electric']:.1f} | 기판과 센서 162 g, 하네스 70 g, 부착재 18 g 예산 |
| 베어링 | {grams['bearing']:.1f} | [625ZZ](https://www.ezo-brg.co.jp/english/product/spec.php?eid=00545) 4.53 g × 12, [MR105ZZ](https://www.ezo-brg.co.jp/english/product/spec.php?eid=00457&unit=mm) 1.23 g × 8 |
| 인서트 | {grams['insert']:.1f} | M2 0.15 g, M3 0.43 g으로 가정 |
| 나사·와셔·부싱 | {grams['metal']:.1f} | CAD 체적과 재료 밀도. 강재 7.85, 황동 8.5, 알루미늄 2.7 g/cm³ |
| 플라스틱 혼·기타 | {grams['misc']:.1f} | 기본 혼 1.15 g/cm³, 배터리 고정띠와 광학창 등 |
| **합계** | **{kg*1000:.1f}** | 측정 전 예상치 |

이전 HTD 총 {1000*d['previousKg']:.1f} g과 비교해 외장 12종은 {-d['savedPlainG']:+.1f} g, 다리 모듈은 합계 {1000*(kg-d['previousKg'])+d['savedPlainG']:+.1f} g 변했다. 외장 F05·06·07·08·10·11·12·14·15·16·17·18은 [다섯 플레이트 슬라이스 결과](evidence/light-slice.json)의 합계 {details['slicedG']:.1f} g을 적용했다. 각 플레이트의 필라멘트 사용량을 부품별 CAD 체적 비율로 나누고 각 부품의 질량 중심은 해당 솔리드 중심으로 근사했다. 서포트를 제외한 추정값이다.

다리의 P01·03·04·10·25·27·28은 벽 4줄·인필 35%로 산출한 [R-01 슬라이스 결과](evidence/cartridge-net.json) {details['rollPlateG']:.2f} g을 다리당 한 번씩 적용했다. 좌우는 대칭이라고 가정했다. {comparison}

서보의 위치는 케이스 체적 중심으로 근사했고 보조축 받침과 스플라인 등은 본체 질량에 포함했다. 양쪽 혼과 중앙 나사는 따로 더했다. 서보선의 기하학적 부피는 하네스와 중복해서 더하지 않았다. UART 기판, 전력 분배와 하네스는 실측 전 예산이다.

후방 몸통 F02_Rear는 내측 두 곳에서 합계 {rear['cut_volume_mm3']:.1f} mm³를 덜어내고 체적과 무게중심을 다시 계산했다. 이 부품은 {rear['g']:.3f} g으로 이전 형상보다 {rear['cut_volume_mm3']*.000835:.3f} g 가볍다.

| 조건 | 출력물 | 전장 등 | 전체 kg | 전진 최대 N·m | 전진 30% 기준 차이 N·m | 전진 50% 기준 차이 N·m |
|---|---:|---:|---:|---:|---:|---:|
| 가벼움 | 80% | 150 g | {d['lightKg']:.3f} | {walk['light']['peak']:.3f} | {LIMIT-walk['light']['peak']:+.3f} | {STALL/2-walk['light']['peak']:+.3f} |
| 기준 | 100% | 250 g | {kg:.3f} | {walk['peak']:.3f} | {LIMIT-walk['peak']:+.3f} | {STALL/2-walk['peak']:+.3f} |
| 무거움 | 120% | 350 g | {d['heavyKg']:.3f} | {walk['heavy']['peak']:.3f} | {LIMIT-walk['heavy']['peak']:+.3f} | {STALL/2-walk['heavy']['peak']:+.3f} |

위 시나리오는 인필과 부품 선택의 영향만 따로 본 비교다. 배터리·기구·서보 질량을 포함해 모든 불확실성을 감싼 오차 범위로 해석하지 않는다.

### 조립 후 확인할 값

1. 서포트 제거 후 출력물과 전장 무게를 재고, 네 발을 같은 높이의 저울에 올려 앞뒤 반력 분포를 아래 중립값과 대조한다.
2. 제조사 사양상 입력 범위는 9~12.6 V이고 축당 구속 전류는 3 A다. 12축을 모두 구속했다고 가정한 단순 합계는 36 A다. 보행 전류는 이 값으로 추정할 수 없다. 기존 기판, 커넥터, 배선의 전류 용량은 별도 검증이 필요하다.
3. 몸통을 지지한 상태부터 단계적으로 하중을 늘리고, 서보의 UART 전압·온도·위치와 외부 전류계로 구한 공급 전류를 함께 기록한다. 같은 동작을 반복할 때 온도 상승과 명령각 추종 오차를 확인한다.

## 기립 자세와 접지 동작

중립에서 한 발이 받는 수직 반력은 앞발 평균 {(f[0]+f[1])/2:.2f} N, 뒷발 평균 {(f[2]+f[3])/2:.2f} N이다. 중립 기립 시 무게중심은 몸통 기준 X = {stat['neutral']['cg_mm'][0]:.2f}, Y = {stat['neutral']['cg_mm'][1]:.2f}, Z = {stat['neutral']['cg_mm'][2]:.2f} mm이다.

| 자세 | 벌림 / 허벅지 / 무릎 크랭크 ° | 최대 N·m | 구속 한계 배수 | 30% 기준 차이 N·m |
|---|---|---:|---:|---:|
| 중립 기립 | 0 / 0 / 0 | {standing['peak']:.3f} | {STALL/standing['peak']:.2f} | {LIMIT-standing['peak']:+.3f} |
| 네 발을 디딘 대체 기립 | 5 / 12 / 8 | {d['standingTrim']['peak']:.3f} | {STALL/d['standingTrim']['peak']:.2f} | {LIMIT-d['standingTrim']['peak']:+.3f} |
| 가장 낮은 자세 | 0 / 10 / −21 | {d['low']['peak']:.3f} | {STALL/d['low']['peak']:.2f} | {LIMIT-d['low']['peak']:+.3f} |

아래 표에서 각 축의 최댓값은 네 다리 전체와 해당 동작 전 구간에서 구했다. 구속 한계 배수는 4.413 N·m를 해당 동작 피크로 나눈 값이다. 피크를 구한 프레임과 지지 여유가 최소인 프레임은 서로 다를 수 있다.

| 동작 | 최대 위치 | 벌림 / 허벅지 / 크랭크 최대 N·m | 구속 한계 배수 | 30% 기준 차이 N·m | 50% 기준 차이 N·m | 최소 지지 여유 mm |
|---|---|---|---:|---:|---:|---:|"""]
    for k,v in group.items():
        tri=' / '.join(num(x) for x in v['axisPeaks'])
        text.append(f"| [{NAMES[k]}](Robot.html#{k}) | {hot(v)} | {tri} | {STALL/v['peak']:.2f} | {LIMIT-v['peak']:+.3f} | {STALL/2-v['peak']:+.3f} | {v['minSupport']:.2f} |")
    text.append(f"""
## 몸통 고정 시험

다음 {len(modes)-len(group)}개 동작은 몸통을 지그로 지지하고 발을 띄우는 시험이다. 바닥 반력 없이 네 다리의 자중과 스프링 힘을 계산했다. 화면의 ‘기립 자세 전환’은 각도 변화 시험이고 네 발을 디딘 최종 자세의 요구량은 위 기립 표에서 따로 볼 수 있다. ‘직접 조절’은 중립에서 시작하고 사용자가 각도를 바꾸면 현재 자세의 토크를 브라우저에서 다시 계산한다. 아래 표는 동작 크기 100%, 오른쪽 앞다리 선택 시의 값이다.

| 동작 | 최대 위치 | 최대 N·m | 구속 한계 배수 | 30% 기준 차이 N·m |
|---|---|---:|---:|---:|""")
    for k,v in modes.items():
        if v['fixture']:text.append(f"| [{NAMES[k]}](Robot.html#{k}) | {hot(v)} | {v['peak']:.3f} | {STALL/v['peak']:.2f} | {LIMIT-v['peak']:+.3f} |")
    text.append(f"""
## 계산·검증 범위

1. 각 솔리드의 무게중심을 삼각형의 부호 있는 사면체 체적으로 구했다. 몸통은 새로 산출한 F02_Rear를 제외하고 기존 PA4-L의 형상 해시와 대조한 부품 중심을 재사용했다. 회전축 반대편 혼은 수동 지지점이며 모터의 토크를 더하지 않았다.
2. 네 발 또는 세 발의 수직 반력 합이 무게와 같고 무게중심에 대한 모멘트 합이 0이 되도록 풀었다. 네 발 접촉에는 음수가 없는 최소제곱합 분포를 썼다. 허용되는 범위에서 하중이 한쪽으로 쏠리면 중립에서도 최대 {standing['worst']:.3f} N·m, 전진에서는 최대 {walk['worst']:.3f} N·m가 필요할 수 있다.
3. 닫힌 링크를 포함한 순기구학으로 강체 부품의 중력 위치에너지와 접점 높이를 축마다 ±0.00001 rad씩 중앙차분했다. 여기서 발 반력 × 접점 높이 변화율과 스프링 보조 토크를 차감하고 슈 및 코일의 수직 이동을 반영했다. 벌림축 강체 모멘트를 직접 계산한 값과의 최대 차이는 {details['maxMomentError']:.2e} N·m이다.
4. 총 {allcount:,}개 표본 중 접지 동작이 {count:,}개다. 음수 반력이 필요하거나 접지 높이 차가 1 mm를 초과한 표본은 계획 접점에서 {sum(v['invalid'] for v in group.values())}개, 강체 접점에서 {sum(v['rigid']['invalid'] for v in group.values())}개다. 앉기의 역재생과 반복 회전은 동일한 중력 조건이어서 원본 한 경로를 검사했다.
5. 지지 여유의 전체 최솟값은 계획 접점에서 {NAMES[skey]} {group[skey]['minSupport']:.2f} mm, 강체 접점에서 {NAMES[rr]} {group[rr]['rigid']['minSupport']:.2f} mm이다. 강체 접점에서 요구 토크가 가장 큰 동작은 {NAMES[rc]} {group[rc]['rigid']['peak']:.3f} N·m다. 정지 상태에서의 지지 여유가 양수여도 동적 안정성이 입증되는 것은 아니다.
6. [브라우저 수치 검산](evidence/loads-check.json)은 스프링 운동·토크와 몸통 고정 시험 및 몸 낮추기 동작의 모터 부하를 파이썬과 대조한다. CSV의 프레임 번호는 0부터 시작하며 R은 벌림, H는 허벅지, K는 크랭크다. 부호는 다리별 로컬 각도 기준이다.

재생성에는 원본 프로젝트의 B05-PA4-L 및 PA4-L-HTD 폴더, 새 모듈의 메쉬·솔리드·그룹 정보와 슬라이스 결과, Python과 NumPy가 필요하다. 순서는 `python -B source/loads.py`, `python -B source/load_check.py`다. 두 번째 단계에는 Node.js가 필요하다.
""")
    (ROOT/'TORQUE.md').write_text('\n'.join(text),'utf8')
