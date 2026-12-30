"""Korean report, 27-row CSV and frame-level 12-servo reaction audit."""
from load_math import *
NAMES={'crawl':'낮은 포복 걷기','wave':'앞발 흔들어 인사','bow':'기지개 켜기','scrape':'앞발로 땅 긁기','look':'두리번거리기','pushup':'팔굽혀펴기','sway':'좌우로 흔들기','orbit':'엉덩이 돌리기','dance':'리듬 댄스','back':'뒤로 걷기','left':'왼쪽 옆걸음','right':'오른쪽 옆걸음','turnleft':'왼쪽으로 돌기','turnright':'오른쪽으로 돌기','sit':'앉기 · 일어서기','walk':'전진 걷기','trot':'대각선 교대 들기','cycle':'한 발씩 순서대로','pace':'좌우 교대 들기','front':'앞발 번갈아 들기','lift':'네 발 동시에 들기','squat':'몸 낮추기','trim':'기립 자세 전환','single':'선택 다리 들기','roll':'벌림축 시험','hip':'허벅지축 시험','knee':'무릎 구동축 시험','manual':'직접 조절 · 초기 중립'}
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
    oldR=max(x['previousAxisPeaks'][0] or 0 for x in modes.values())
    stiffWorst=max(modes,key=lambda k:modes[k]['R']['peak'])
    rpeak=modes[stiffWorst]['R']
    targetOffset=effect['preloadDeltaN']
    allowable=(f"중립 스프링 힘 {spring['preload']+targetOffset[0]:.3f}~{spring['preload']+targetOffset[1]:.3f} N에서 이론상 해당 기준에 든다."
               if targetOffset[0]<=targetOffset[1] else "중립 힘만 바꿔서는 모든 표본을 30% 기준 안에 넣을 수 없다.")
    assert all(x['peak'] for x in modes.values())
    with (OUT/'loads-modes.csv').open('w',encoding='utf-8-sig',newline='') as a,(OUT/'loads-frames.csv').open('w',encoding='utf-8-sig',newline='') as b:
        A=csv.writer(a);B=csv.writer(b)
        A.writerow(['id','동작','시험 조건','자세 수','평형 불가 수','최대 프레임(0부터)','최대 다리','최대 축','최대 N·m','구속 대비 사용률 %','구속 한계까지 N·m','구속 한계 배수','30% 기준 차이 N·m','50% 기준 차이 N·m','최소 지지 여유 mm','벌림 최대 N·m','허벅지 최대 N·m','무릎 구동 최대 N·m','가벼운 조건 최대 N·m','무거운 조건 최대 N·m','강체 접점 최대 N·m','지면반력 배분 최악 N·m','이전 S2 R 최대 N·m','현재 중량 보조 미적용 R 최대 N·m','R 표본 RMS N·m','R 최대 다리','R 최대 프레임(0부터)','R 30% 기준 차이 N·m','반력 105% R 최대 N·m','스프링 힘 90% R 최대 N·m','스프링 힘 110% R 최대 N·m'])
        B.writerow(['id','동작','시험 조건','프레임(0부터)','접지 다리','지지 여유 mm','최대 다리','최대 축','최대 N·m','구속 한계까지 N·m','30% 기준 차이 N·m']+[k+'_'+j+' N·m' for k in KEYS for j in AXIS]+[k+' N' for k in KEYS]+[k+' '+attr for attr in ('R °','길이 mm','스프링 힘 N','유효 모멘트팔 mm','보조 N·m','H-K 길이 mm','H-K 인장력 N','H 보조 N·m','K 보조 N·m') for k in KEYS])
        for k,m in modes.items():
            p=m['peak'];prefix=[k,NAMES[k],FORM[m['fixture']]]
            r=m['R']
            A.writerow(prefix+[m['count'],m['invalid'],m['at'],m['leg'],m['axis'],p,100*p/STALL,STALL-p,STALL/p,LIMIT-p,STALL/2-p,split(m['minSupport']),*m['axisPeaks'],m['light']['peak'],m['heavy']['peak'],m.get('rigid',{}).get('peak',''),m['worst'] if not m['fixture'] else '',m['previousAxisPeaks'][0],r['rawPeak'],r['rms'],r['leg'],r['at'],LIMIT-r['peak'],r['reaction105'],r['force090'],r['force110']])
            for i,f in enumerate(m['frames']):
                t=f['peak']
                B.writerow(prefix+[i,' '.join(f['contacts']),split(f['support']),f['leg'],f['axis'],t,STALL-t if t else '',LIMIT-t if t else '']+
                   list(f['torque'] if f['torque'] is not None else ['']*12)+list(f['forces'] if f['forces'] is not None else ['']*4)+
                   [x for attr in ('Rangle','springLength','forceN','momentArm','assist','hkLength','hkForce','hkH','hkK') for x in f[attr]])

    from margin import render
    render(d,details,NAMES)
