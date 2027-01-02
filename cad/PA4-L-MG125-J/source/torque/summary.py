"""Korean report and spreadsheet-friendly UTF-8 CSV from current loads only."""
from load_math import *
from kin import CENT
import reference
NAMES=dict(gaitCrawl='Crawl',walk='Walk',levelWalk='Level Walk · 수평 직진',gaitTrot='Trot',gaitPace='Pace',bound='Bound',gallop='Gallop',
    crawl='낮은 포복',back='후진',left='왼쪽 옆걸음',right='오른쪽 옆걸음',
    turnleft='좌회전',turnright='우회전',sit='앉기·일어서기',squat='몸 낮추기',
    wave='앞발 인사',bow='기지개',scrape='땅 긁기',look='두리번거리기',pushup='팔굽혀펴기',
    sway='좌우로 흔들기',orbit='엉덩이 돌리기',dance='리듬 댄스',trot='대각선 교대 들기',
    cycle='한 발씩 들기',pace='좌우 교대 들기',front='앞발 교대 들기',lift='네 발 들기',
    trim='기립 전환',single='한 다리 들기',roll='벌림축 시험',hip='허벅지축 시험',
    knee='크랭크축 시험',manual='직접 조절 중립')
LABELS=dict(servo='MG996R',pla='PLA 출력물',tpu='TPU 발 패드',metal='체결품·혼·부싱·와셔',nut='일반 너트',
            spring='벌림축 스프링',tension='두 축을 잇는 스프링',bearing='베어링',electric='배터리·기판·센서·배선',misc='마감·기타')
def pos(x,d=1):return ', '.join(f'{(0. if abs(v)<.5*10**(-d) else v):.{d}f}' for v in x)
def axes(x,d=3):return ' / '.join(f'{v:.{d}f}' for v in x)
def f(x):return '—' if x is None else f'{x:.3f}'
def gap(x):return '—' if x is None else f'{LIMIT-x:+.3f}'
def tension(x,d=2):return f'{x[0]:.{d}f}~{x[1]:.{d}f}'
def allowed(x):return tension(x) if x[0]<=x[1] else '해당 범위 없음'
def export_csv(out,m):
    headers=['ID','동작','검토 조건','표본 수','정적 평형 제외 수','최대 부하 다리','최대 부하 축','최대 부하 표본 번호(0부터)',
         '서보 기준 N·m','최대 소요 N·m','여유 N·m','R 최대 N·m','H 최대 N·m','K 최대 N·m',
         '최소 지지 여유 mm','모서리 최소 지지 여유 mm','모서리 불안정 조합 수','모서리 최대 N·m','모서리 여유 N·m',
         '모서리 반력 105% 여유 N·m','반력 분배 극단 여유 N·m','극단 편중과 반력 105% 여유 N·m','최대 단일 발 하중 비율',
         '스프링 장력 90% 여유 N·m','스프링 장력 110% 여유 N·m','스프링 효과 제외 여유 N·m','중량 증가 여유 N·m',
         'R 최대 각속도 °/s','H 최대 각속도 °/s','K 최대 각속도 °/s','지그 전하중 지지 최대 N·m',
         '동적 모사 균등 분배 가정 N·m','동적 모사 균등 분배 가정 여유 N·m','균등 분배 목표 초과 표본 수',
         'R 신장 상한 mm','R 권장 신장 여유 mm','H-K 신장 상한 mm','H-K 권장 신장 여유 mm']
    headers.append('극단 편중과 반력 110% 여유 N·m')
    with out.open('w',encoding='utf-8-sig',newline='') as stream:
        w=csv.writer(stream)
        w.writerow(headers)
        for key in NAMES:
            a=m[key]
            dyn=a['dynamic']
            e=a['edge'] or {}
            s=a.get('screen',{})
            def delta(v):return None if v is None else LIMIT-v
            row=[key,NAMES[key],'동적 모사' if dyn else '지그' if a['fixture'] else '준정적',a['count'],a['invalid']]
            # Never rank a partial subset of four-foot frames as a dynamic gait.
            if dyn:row.extend([None]*3+[LIMIT]+[None]*18)
            else:
                row.extend([a['leg'],a['axis'],a['at'],LIMIT,a['peak'],a['gap'],*a['axisPeaks'],
                    a['minSupport'],e.get('minSupport'),e.get('invalid'),e.get('peak'),delta(e.get('peak')),
                    delta(e.get('reaction105')),delta(e.get('extreme')),delta(e.get('extreme105')),e.get('maxShare'),
                    delta(max(a['spring090'])),delta(max(a['spring110'])),delta(max(a['noSprings'])),delta(a['heavy']['peak'])])
            row.extend([*a['speedDegS'],s.get('maxUnloadedPeak',a['peak'] if a['fixture'] else None),
                s.get('peak'),s.get('gap'),s.get('exceeded')])
            for tag in ('spring','tension'):
                row.extend([a['stroke'][tag]['maxExtensionMm'],a['stroke'][tag]['spareMm']])
            row.append(None if dyn else delta(e.get('extreme110')))
            assert len(row)==len(headers),(key,len(row),len(headers))
            w.writerow([round(float(v),7) if isinstance(v,(float,np.floating)) else v for v in row])

def write(d,details,root=ROOT):
    m=d['modes']
    g={k:m[k] for k in NAMES if not m[k]['fixture'] and not m[k]['dynamic']}
    dynamic={k:m[k] for k in NAMES if m[k]['dynamic']}
    paths=read(OUT/'gait-report.json')
    speed=details['travel']
    assert m.keys()==NAMES.keys()
    peak=lambda fun:max(g,key=lambda n:fun(g[n]))
    extra=peak(lambda a:a['edge']['extreme110'])
    more=peak(lambda a:a['edge']['extreme105'])
    share=peak(lambda a:a['edge']['maxShare'])
    ref=reference.read()
    baseline=ref['modes']
    extreme=peak(lambda a:a['edge']['extreme'])
    heavy=peak(lambda a:a['heavy']['peak'])
    no=peak(lambda a:max(a['noSprings']))
    rate=max(m,key=lambda k:max(m[k]['speedDegS']))
    fast=max((k for k in m if not m[k]['dynamic']),key=lambda k:m[k]['speedSensitivity']['ratio'])
    paired=m[fast]['speedSensitivity']
    narrow=min(g,key=lambda n:g[n]['edge']['minSupport'])
    out=root/'evidence'
    export_csv(out/'torque.csv',m)
    lines=[]
    def section(txt):lines.extend([txt.strip(),''])
    def table(head,rows):
        lines.append('|'+'|'.join(head)+'|')
        lines.append('|'+'|'.join(['---']+['---:']*(len(head)-1))+'|')
        for row in rows:
            assert len(row)==len(head)
            lines.append('|'+'|'.join(map(str,row))+'|')
        lines.append('')
    worst=g[extreme]['edge']['concentrated']
    low=g['crawl']['stroke']['tension']
    gallop=m['gallop']['screen']
    section(f"""
# PA4-L MG125-J의 스프링 신장과 서보 토크

몸통과 네 다리의 조립 질량은 **{d['kg']:.3f} kg**으로 추정한다. 6 V에서 서보축 토크 목표를 **{LIMIT:.4f} N·m**로 두었다. 모서리 접촉과 반력 편중을 함께 적용한 {len(g)}개 지면 동작의 최대치는 {NAMES[extreme]}에서 **{worst['peak']:.4f} N·m**다. 설계 여유는 **{LIMIT-worst['peak']:+.4f} N·m**({(1-worst['peak']/LIMIT)*100:.1f}%)다.

- 편중된 반력을 일괄 5% 키우면 가장 작은 여유는 {NAMES[more]}에서 **{LIMIT-g[more]['edge']['extreme105']:+.4f} N·m**다. 10% 조건에서는 {NAMES[extra]}에서 **{LIMIT-g[extra]['edge']['extreme110']:+.4f} N·m**다. 두 조건 모두 충격 시험을 대체하지 않는다.
- 낮은 포복은 4초에 52 mm 이동한다. H–K 스프링의 신장 상한은 **{low['maxExtensionMm']:.3f} mm**, 반복 사용 권장값은 {low['recommendedMm']:.2f} mm다. **{low['spareMm']:.3f} mm**가 남는다.
- Trot·Pace·Bound·Gallop은 몸통을 외부에서 지지하는 동작 모사다. Gallop의 한 발 접지에서 전신 무게를 가정한 최대치는 **{gallop['peak']:.3f} N·m**로 목표를 넘는다. 네 패턴의 자립 주행 성능은 검증하지 않았다.

[동작 보기](Robot.html) · [장력 실측](Spring-Test.html) · [스프링 오차 검토](Spring-Check.md) · [34개 동작 CSV](evidence/torque.csv) · [프레임별 계산](evidence/loads.json) · [부품별 질량](evidence/loads-mass.json) · [경로 검산](evidence/gait-report.json) · [하중 검산](evidence/loads-validation.json)
""")
    section("""
## MG125-M과의 비교

앞뒤 다리 장착축 간격을 248 mm에서 224 mm로 줄였다. 좌우 벌림축 사이는 180 mm에서 164 mm로 줄었다. J안의 허벅지 감속기는 20T 피니언과 72T 환산 내접 섹터를 유지한다. H와 K의 피니언 높이는 모두 25.59 mm다. H 중심거리는 31.000 mm, K 중심거리는 36.125 mm다. 일반 전진은 H안의 보행 궤적을 유지한다. 통합 기판에 맞춰 수평 직진과 좌우 옆걸음·회전의 발 위치를 조정했다.
""")
    table(['항목','MG125-M','MG125-J'],[
        ['H–K 피니언 축간 거리 mm','85.04',f"{math.dist(CENT[2],CENT[1]):.2f}"],
        ['조립 질량 kg',f(ref['kg']),f(d['kg'])],
        ['전진 1주기','52 mm / 4초','52 mm / 4초'],
        ['좌·우 회전 1주기','5° / 3.8초','5° / 3.8초'],
        ['최소 지지 여유 mm',f(ref['minSupportMm']),f(g[narrow]['edge']['minSupport'])],
        ['편중 시 최소 여유 N·m',f"{ref['minExtremeMarginNm']:+.4f}",f"{LIMIT-worst['peak']:+.4f}"],
        ['편중 및 반력 +5% 시 최소 여유 N·m',f"{ref['minExtreme105MarginNm']:+.4f}",f"{LIMIT-g[more]['edge']['extreme105']:+.4f}"]])
    section("""
각 버전의 조립 질량과 무게중심, 발 위치를 따로 적용했다. 21개 경로의 소요 시간, 순이동, 회전각, 접지 순서와 발 높이를 대조했다. 좁아진 어깨에 맞춰 각 발의 기준 위치를 옮기고 관절각을 다시 풀었다. 회전 동작에서는 주기 중간에 몸통을 최대 5 mm 뒤로 옮기고 좌우 체중 이동 폭을 한쪽으로 2 mm, 기울기 진폭을 0.65° 늘렸다. 이동 보폭과 회전 주기는 그대로다.

## 스프링 장착 위치와 반복 사용 범위

오른쪽 다리의 조립 중립 좌표로 각 핀 중심을 표시했다. 단위는 mm다. 왼다리는 대칭이다. R은 벌림축, H는 허벅지축, K는 크랭크축이다.
""")
    table(['형번 × 4','첫 핀 XYZ','둘째 핀 XYZ','중립 간격 mm','중립 장력 N','개당 g'],[
        [s['code'],*[f'{name} ({pos(p)})' for name,p in s['anchors']],f"{s['neutralLength']:.3f}",f"{s['preload']:.3f}",f"{s['g']:.4f}"]
        for s in (d['spring'],d['tension'])])
    section("""
[미스미 AWU 사양표](https://sg.misumi-ec.com/vona2/detail/110302603670/)의 자유장과 변형량을 적용했다. Ø6 핀에 걸린 두 고리의 안쪽 길이를 핀 중심 거리 + 6 mm로 근사했다. 이 길이에서 자유장을 빼면 신장량이다. 장력은 초기 장력에 강성과 신장량의 곱을 더한 값이다. 반복 사용 기준은 [한국미스미 가이드](https://kr.misumi-ec.com/pdf/fa/2013/p1795.pdf)의 최대 허용 변형량 70%다. [초기 장력과 강성은 참고값](https://kr.misumi-ec.com/tech-info/categories/technical_data/td03/a0076.html)이므로 실물에서 확인해야 한다.
""")
    table(['형번','자유장 mm','초기 N','강성 N/mm','허용 N','허용 mm','권장 mm','전 동작 신장 범위 mm','최소 잔여 mm'],[
        [s['code'],s['L'],s['P'],s['rate'],s['maxN'],s['xmax'],f"{.7*s['xmax']:.2f}",
         tension([min(r['minExtensionMm'] for r in runs),max(r['maxExtensionMm'] for r in runs)],3),f"{min(r['spareMm'] for r in runs):.3f}"]
        for tag in ('spring','tension') for s in [d[tag]] for runs in [[v['stroke'][tag] for v in m.values()]]])
    section('### 주행 자세별 신장 상한')
    table(['동작','R 상한 mm','R 남은 양 mm','H–K 상한 mm','H–K 남은 양 mm','H–K 최대 장력 N'],[
        [NAMES[k],*[f(a[tag][key]) for tag in ('spring','tension') for key in ('maxExtensionMm','spareMm')],f(a['tension']['maxForceN'])]
        for k in ['crawl',*paths['gaitIds']] for a in [m[k]['stroke']]])
    section(f"""
인접 자세 사이에서 각 관절각이 선형으로 변한다고 가정했다. 회전하는 핀 궤적과 양 끝점을 잇는 현의 최대 거리 오차를 ‘회전 반경 × 각도 변화량² ÷ 8’로 제한했다. 각도 단위는 rad다. 두 핀의 오차를 양 끝점 간격 중 큰 값에 더해 신장 상한을 구했다. 실제 제어기의 오버슈트, 핀 공차, 모드 간 전환과 임의 수동 자세는 포함하지 않았다. 낮은 포복의 H–K 상한은 {low['leg']} 다리 {low['fromStep']}~{low['toStep']}번 구간에서 나온다.

## 접지 순서와 속도

7개 보행은 모두 한 주기에 52 mm를 4초 동안 이동한다. 평균 속도는 13 mm/s다. 96개 시간 구간과 다음 주기의 첫 자세까지 총 97개 자세를 저장했다. 아래 접지 통계는 마지막 중복 자세를 제외한다. FR·FL·RR·RL은 오른앞·왼앞·오른뒤·왼뒤다. 같은 박자에 닿는 발은 +로 묶었다.
""")
    def footfall(k):
        p=paths['motions'][k]['footfall']
        beats=' → '.join('+'.join(step['legs']) for step in p['touchdown'])
        return [NAMES[k],beats,f"{p['maxLiftMm']:.0f}",*[p['countHistogram'][str(i)] for i in (4,3,2,1,0)]]
    table(['보행','착지 순서','발 들기 mm','네 발','세 발','두 발','한 발','공중'],[footfall(k) for k in [*paths['gaitIds'],'crawl']])
    section("""
Crawl은 한 발의 스윙이 0.50초, Walk는 0.75초다. 같은 순서로 발을 디디되 Crawl에서 몸을 더 낮게 두고 네 발 지지 시간을 늘렸다. 기존 낮은 포복은 별도로 유지했다. Trot은 대각선, Pace는 같은 쪽, Bound는 앞뒤 한 쌍씩 교대한다. Gallop은 오른뒤부터 뒷발 두 번과 앞발 두 번의 착지를 시차로 분리했다. [4족 로봇의 상대 위상](https://pmc.ncbi.nlm.nih.gov/articles/PMC5428244/)과 [보행별 착지 순서](https://pmc.ncbi.nlm.nih.gov/articles/PMC4313093/)를 참고했으며 수치와 타이밍은 이 기체에 맞춰 정했다.
""")
    section(f"""
### [Level Walk · 수평 직진](Robot.html#levelWalk)

몸통의 롤·피치·요를 0°로, 원점 높이를 168 mm로 유지한다. 좌우 이동과 전후 속도 변화를 없애고 초당 13 mm로 직진한다. 기존 Walk와 같은 순서로 발을 놓되, 오른쪽 두 발과 왼쪽 두 발을 각각 연달아 옮긴다. 양쪽을 바꿀 때는 네 발을 모두 디딘다. 앞발 좌우 간격은 282 mm, 뒷발은 264 mm이며 고정된 발자국 중심선은 몸통 중심에서 오른쪽으로 0.65 mm 옮겼다. 발을 드는 높이는 16 mm에서 12 mm로 줄였다. 실물의 지면 요철과 자세 제어는 따로 확인해야 한다. 이 동작은 MG125-M에 없어 비교 칸을 비워 두었다.

## 준정적 하중과 편중 한계

패드 중심선 기준으로 접지 반력을 구하고, 지지발마다 안쪽·바깥쪽 모서리 접촉을 조합해 다시 풀었다. 세 발은 수직 힘과 모멘트 평형을 사용했다. 네 발은 비음수 평형해 중 반력 제곱합이 가장 작은 해가 기본값이다. 자유도 하나인 반력 분배 구간에서 토크 절댓값의 최대치는 양 끝 중 한 곳에서 생기므로 두 끝을 모두 계산했다.

정적 평형을 만족하는 한 발의 최대 하중 비율은 {NAMES[share]}의 **{g[share]['edge']['maxShare']*100:.2f}%**다. {NAMES[extreme]}의 최대 토크 표본은 {worst['at']}번 {worst['leg']} {worst['axis']}축이다. 그때의 FR·FL·RR·RL 반력은 {pos(worst['forces'],2)} N이다. 최대 하중 비율과 최대 토크는 서로 다른 자세에서 나타날 수 있다.

표의 토크와 여유는 서보축 기준 N·m다. ‘편중’은 모든 모서리 조합과 평형 분배의 최악값이다. ‘편중 +5%’는 같은 분배에서 지면 반력만 5% 늘린 민감도다. ‘M 여유’는 MG125-M의 모서리 편중 여유다. 두 버전 모두 AWU10-50과 AWU12-80을 쓴다.
""")
    table(['동작','기본 최대','모서리 최대','편중 최대','편중 여유','편중 +5% 여유','편중 +10% 여유','M 여유','지지 mm'],[
        [NAMES[n],f(a['peak']),f(e['peak']),f(e['extreme']),gap(e['extreme']),gap(e['extreme105']),gap(e['extreme110']),f"{baseline[n]['extremeGap']:+.3f}" if n in baseline else "—",f"{e['minSupport']:.2f}"]
        for n,a in g.items() for e in [a['edge']]])
    section(f"""
지면 자세 {sum(x['count'] for x in g.values()):,}개와 모서리 조합 {sum(x['edge']['count'] for x in g.values()):,}건을 검사했다. 평형이 성립하지 않은 경우는 각각 {sum(x['invalid'] for x in g.values()):,}개와 {sum(x['edge']['invalid'] for x in g.values()):,}건이다. 모서리 조건의 무게중심 투영에서 지지 다각형 경계까지 최소 거리는 {NAMES[narrow]}의 {g[narrow]['edge']['minSupport']:.2f} mm다.

## 몸통을 지지해야 하는 네 보행

두 발 이하의 지지나 비행 구간은 정적 평형 검증에서 제외했다. ‘지그’는 몸통을 완전히 지지하고 발에 힘이 없는 경우다. ‘균등’은 발이 닿으면 전신 무게를 해당 발 수로 균등 배분하고 비행 중에는 발 하중을 0으로 둔 가정이다. 균등 분배 때 무게중심에서 생기는 모멘트를 별도로 지탱해야 한다. ‘지지율’은 균등 분배를 유지할 때 접지 중 서보 목표에 맞추기 위해 지그에 옮겨야 할 전신 무게의 최소 비율 중 최댓값이다. 공중 구간에서는 지그가 모든 무게를 지탱한다.
""")
    table(['동작','정적 제외 / 표본','지그 N·m','균등 N·m','균등 여유 N·m','보정 모멘트 N·m','지지율'],[
        [NAMES[n],f"{a['invalid']} / {a['count']}",f(s['maxUnloadedPeak']),f(s['peak']),gap(s['peak']),f(s['maxBalanceMomentNm']),f"{s['maxContactJigFraction']*100:.1f}%"]
        for n,a in dynamic.items() for s in [a['screen']]])
    section('모멘트는 지그가 무게를 덜어주기 전 균등 분배 가정의 최댓값이다. 위 표는 지지 장치와 토크의 관계를 보여주는 민감도 계산이다. 동역학 해석, 착지 충격 시험과 자립 보행 검증은 별도다.')
    section('## 장착 중량')
    table(['구성','다리 한 개 평균 g','몸통 g','전신 g'],[
        [title,f"{d['legPartsG'].get(cat,0):.2f}",f"{d['framePartsG'].get(cat,0):.2f}",f"{d['grams'].get(cat,0):.2f}"] for cat,title in LABELS.items()
        if d['grams'].get(cat,0)>0]+[['합계',f"{d['legG']:.2f}",f"{d['frameG']:.2f}",f"{1000*d['kg']:.2f}"]])
    section(f"""
조립에 들어가는 출력물은 오른쪽 한 다리 {d['rightPrintG']:.2f} g, 왼쪽 한 다리 {d['leftPrintG']:.2f} g, 몸통 {d['framePrintG']:.2f} g으로 총 {4*d['legPrintG']+d['framePrintG']:.2f} g이다. H안의 추정 질량에 J안의 가공 전 SolidCraft 체적 변화분을 밀도 1.24 g/cm³로 환산해 반영했다. 새 헤드 고정구 F20 두 개와 F21 한 개는 가공 전 전체 부피를 같은 밀도의 PLA로 가정했다. J안은 새로 슬라이싱하지 않았다. 인서트는 개당 0.29 g을 가정해 총 11.60 g을 반영했다. 탭 절삭량과 열압입에 따른 수지 이동량은 별도 차감하지 않았다. 조립 후 실측이 필요하다.

새 고정구와 다리 출력물은 가공 전 형상의 부피 중심을 사용했다. 기존 몸통 출력물은 H안의 질량 모멘트에 추가·제거한 수지의 질량 모멘트를 반영했다. 전장품은 부품별 가정 질량을 각 CAD 형상의 부피 중심에 놓았다. 서보당 55 g에 기본 케이블과 출력 스플라인을 포함하고 금속 혼과 중앙 나사는 따로 더했다. MR105ZZ 8개와 625ZZ 3개는 한 다리 기준이며 개당 1.23 g과 4.53 g으로 잡았다. 지정 중량이 없는 금속은 CAD 부피에 강 7.85, 황동 8.50, 알루미늄 2.70 g/cm³를 적용했다. 나사산과 내부 공극 생략에 따른 오차가 있다. 각 다리에 마감재·윤활제 1 g을 더했다. 스프링은 코일과 양 끝 고리의 선재 길이에 단면적과 강철 밀도를 곱해 추정했다. 두 핀의 중간점을 스프링 무게중심으로 가정했다.

중립에서 전신 무게중심은 몸통 원점 기준 ({pos(d['neutral']['cg'])}) mm다. +X는 앞쪽, +Y는 왼쪽, +Z는 위쪽이다. FR·FL·RR·RL은 각각 오른앞·왼앞·오른뒤·왼뒤다.
""")
    nose=[p for p in details['parts'] if p['group']=='Chassis' and p['id'].startswith((
        'F07_','F09_','F18_','F20_','F21_','I_EndF','B_Optic','PCB_OLED','PCB_ToF',
        'PCB_Range','PCB_Pixels','PCB_Cam','PCB_Barrel','PCB_Rim','PCB_Lens','PCB_Pupil'))]
    def head_mass(*prefix):
        return sum(p['g'] for p in nose if not prefix or p['id'].startswith(prefix))
    center=sum(p['g']*np.asarray(p['center_mm']) for p in nose)/head_mass()
    section(f'''### 헤드 장착 중량

[조립 24단계](Robot.html#assembly/24)에서 완성한 헤드는 **{head_mass():.2f} g**이다. 몸통 좌표계에서 헤드 무게중심은 ({pos(center)}) mm다. 아래 값은 몸통 합계에 이미 포함했다. 바닥 체결품과 26단계 통합 기판은 몸통에 포함했다.''')
    table(['구성','질량 g'],[
        [title,f'{head_mass(*prefix):.2f}'] for title,prefix in [
            ('F07 범퍼와 F18 립, F09 필름, 인서트 2개',('F07_','F18_','F09_','I_EndF')),
            ('F20 좌우 고정판과 F21 중앙 고정판',('F20_','F21_')),
            ('고정판용 M3×8 볼트 6개',('B_Optic',)),
            ('ESP32-S3 카메라 모듈과 광학부',('PCB_Cam','PCB_Barrel','PCB_Rim','PCB_Lens','PCB_Pupil')),
            ('OLED 모듈 2개',('PCB_OLED','PCB_Pixels')),
            ('VL53L1X 모듈 3개',('PCB_ToF','PCB_Range'))]])
    section('''### 몸통 전장품과 배선의 중량 가정

[통합 기판](PCB-168x90.svg)은 가공 후 면적 14,559.76 mm², 두께 1.6 mm, 가정 밀도 1.85 g/cm³로 계산해 43.10 g이다. 이전 세 기판의 실장 상태 예산 129 g에서 각각의 기재 추정량을 빼고, 제어부 12.16 g은 CPU·PWM에 6 대 4, 인터페이스 12.20 g은 Vision과 FFC 두 곳에 8 대 1 대 1, 전원부 62.71 g은 전방 방열부와 Bus에 8 대 2로 배분했다. 배선 포함 커넥터 70 g은 기존 Loom 위치로 대표한다. 실장 소자의 실제 중량과 배선 경로는 미확정이다.

전방으로 옮겨진 전원부에 맞춰 수평 직진과 좌우 옆걸음·회전에서 발의 착지 기준을 전방으로 7.1 mm 옮겼다. 회전은 해당 발의 기준 방향을 따른다. 몸통 경로와 접지 시점, 속도는 유지했다.''')
    table(['부품','질량 g','중심 X, Y, Z mm'],[['추가 배선과 커넥터' if x['id']=='PCB_Loom' else x['name'],f"{x['g']:.1f}",pos(x['center_mm'])] for x in details['parts'] if x['group']=='Chassis' and x['category']=='electric' and x['g']])
    section(f"""
## 토크 기준

[TowerPro MG996R 사양](https://towerpro.com.tw/product/mg996R/)의 6 V 정지 토크 11 kgf·cm는 {STALL:.4f} N·m다. 여기에 설계상 30%를 적용해 **{LIMIT:.4f} N·m**를 비교 기준으로 잡았다. 제조사가 보장하는 연속 운전 정격은 별도로 확인해야 한다. 감속기 효율은 각 축 80%로 가정했다.

아래 동작 표의 토크와 여유는 모두 **감속기 앞 서보축 기준 N·m**다. 지면 반력과 중량으로 생긴 관절 토크에서 장력 보조분을 빼고 감속비와 효율의 곱으로 나눈다. 허벅지축 H는 내접이므로 모터와 출력축이 같은 방향으로 돈다. R과 K는 외접이므로 회전 방향이 반대다. JSON의 부호는 관절 기준을 따른다. 여유는 비교 기준에서 요구 토크 절댓값을 뺀 값이다.
""")
    table(['축','감속비','출력축 목표 N·m','동작에 쓴 서보 각도 폭','수동 한계 전체 각도 폭','동작 중 최고 각속도'],[
        [a,f'{RAT[i]:.1f}',f'{d["outputTarget"][i]:.3f}',f'{speed["motorSpanDeg"][i]:.1f}°',f'{speed["commandSpanDeg"][i]:.1f}°',f'{speed["speedDegS"][i]:.1f}°/s'] for i,a in enumerate(['R 벌림','H 허벅지','K 크랭크'])])
    section(f"""
제조사 표기 6 V 속도 0.15초/60°는 400°/s에 해당한다. HTML 1배속의 인접 표본 사이에 필요한 최고 평균 각속도는 {NAMES[rate]}에서 {max(m[rate]['speedDegS']):.1f}°/s이다. 실제 하중에서 속도가 낮아질 수 있다. 각 모터의 가용 회전 폭을 확인하고 혼의 설치각과 PWM 영점을 조정해야 한다. K축은 수동 한계 전체를 쓰면 약 152°가 필요하다.

### 속도와 하중을 함께 적용한 참고 계산

[이상적인 DC 모터의 선형 근사](https://support.maxongroup.com/hc/en-us/articles/360013761160-Motor-data-and-simulation)를 별도로 적용했다. 각 서보의 구간 평균 각속도를 400°/s로 나눈 값과 그 구간 양 끝의 큰 토크를 정지 토크로 나눈 값을 더했다. 지면에서는 모서리 편중, 지그에서는 발 하중 0을 적용했다. 동적 모사 4개는 제외했다. 가장 큰 합은 {NAMES[fast]} {paired['fromStep']}~{paired['toStep']}번의 {paired['leg']} {paired['axis']}축에서 **{paired['ratio']:.3f}**다({paired['speedDegS']:.1f}°/s, {paired['endpointNm']:.3f} N·m). 합이 1에 가까울수록 여유가 작다. MG996R의 제어기와 전원에서 실측한 곡선은 없으므로 실제 추종 속도는 실물 시험으로 확인해야 한다.

## 몸통을 지그가 지지하는 시험

지면 반력을 0으로 놓고 중력과 스프링만 적용했다. 대각선 들기와 좌우 교대 들기도 같은 조건이다. 수동 항목은 중립 기준이고 HTML에서 각도를 바꾸면 다시 계산한다.
""")
    table(['동작','R','H','K','기본 여유'],[[NAMES[n],*[f(x) for x in a['axisPeaks']],gap(a['peak'])] for n,a in m.items() if a['fixture']])
    section(f"""
## 중량과 스프링 오차에 따른 여유

H–K 강성 {d['tension']['rate']:.3f} N/mm를 고정하고 중립 장력만 바꾸면 지그 시험과 모서리 편중에서 토크 목표를 만족하는 공통 장력 범위는 **{allowed(d['preloadRanges']['preloadWorstN'])} N**이다. 이 구간은 장착 공차와 순간 충격을 포함하지 않는다.

스프링 효과만 제거하면 {NAMES[no]}에서 여유가 {gap(max(g[no]['noSprings']))} N·m다. 출력물 질량 ±20%와 전장품 질량 ±40%를 동시에 적용하면 전신 추정 범위는 {d['lightKg']:.3f}~{d['heavyKg']:.3f} kg이다. 증가 조건에서 가장 작은 기본 여유는 {NAMES[heavy]}의 {gap(g[heavy]['heavy']['peak'])} N·m다. 다음 표는 기본 접촉 조건에서 한 번에 한 요인만 바꾼 결과다.
""")
    table(['동작','장력 90%','장력 110%','보조 없음','중량 감소','중량 증가'],[
        [NAMES[n],*[gap(max(a[key])) for key in ('spring090','spring110','noSprings')],gap(a['light']['peak']),gap(a['heavy']['peak'])]
        for n,a in g.items()])
    section(f"""
## 계산 범위와 재현

- 4절 링크 두 개의 폐루프를 풀고 각 관절을 ±0.00001 rad 움직인 중심차분으로 무게중심과 지면 반력의 모멘트암을 구했다. 벌림축은 몸통 중심에서 좌우 82 mm, 중립 발 중심선은 좌우 136.1 mm다.
- MG125-M의 21개 동작을 기준으로 발이 바닥을 짚는 시점과 높이를 유지했다. 앉기는 65개 자세의 정방향과 역방향을 같은 하중으로 계산했다. 수평 걷기를 더한 고정 궤적 22개를 [자세 파일](evidence/poses.json)에 저장했다.
- 세 점 지지는 힘과 모멘트 평형으로, 네 점 지지는 이를 만족하는 수직 반력 중 제곱합이 가장 작은 분배로 풀었다. 각 모서리의 최저점과 단단한 수평면에서 패드 전체의 최저점을 따로 계산했다. 모서리 조합은 바닥 요철과 패드 변형에 대한 민감도 시험이다.
- 중력과 수직 반력만 포함한 준정적 계산이다. 바닥 마찰, 도약·착지 충격, 관성, 치면 강도·유격, 배터리 전압 강하, 연속 운전 발열 및 수명은 반영하지 않았다. 양수인 여유만으로 실제 보행 성능을 확정할 수 없다.
- 독립 벌림축 모멘트 검산 오차는 {details['maxMomentError']:.2e} 이하, 스프링 에너지 미분 검산 {details['springCheck']['tested']}건의 최대 토크 차이는 {details['springCheck']['maxResidualNm']:.2e} N·m다. 원본 입력 파일 해시는 [질량 상세](evidence/loads-mass.json)에 있다.
- 원본 작업 폴더에서 NumPy가 설치된 Python으로 `python -B source/torque/loads.py`를 실행한다. 저장된 궤적으로 재계산하고 `python -B source/torque/verify.py`로 검산한다. 경로까지 새로 만들 때는 cad/old/PA4-L-MG125-M 폴더를 유지하고 `python -B source/torque/paths.py`를 먼저 실행한다.
""")
    (root/'TORQUE.md').write_text('\n'.join(lines),'utf-8')
if __name__=='__main__':write(read(OUT/'loads.json'),read(OUT/'loads-mass.json'))

