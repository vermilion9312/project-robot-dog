"""Korean report and spreadsheet-friendly UTF-8 CSV from current loads only."""
from load_math import *
from elastic_load import info
NAMES=dict(walk='전진',crawl='낮은 포복',back='후진',left='왼쪽 옆걸음',right='오른쪽 옆걸음',
    turnleft='좌회전',turnright='우회전',sit='앉기·일어서기',squat='몸 낮추기',
    wave='앞발 인사',bow='기지개',scrape='땅 긁기',look='두리번거리기',pushup='팔굽혀펴기',
    sway='좌우로 흔들기',orbit='엉덩이 돌리기',dance='리듬 댄스',trot='대각선 교대 들기',
    cycle='한 발씩 들기',pace='좌우 교대 들기',front='앞발 교대 들기',lift='네 발 들기',
    trim='기립 전환',single='한 다리 들기',roll='벌림축 시험',hip='허벅지축 시험',
    knee='크랭크축 시험',manual='직접 조절 중립')
LABELS=dict(servo='MG996R',pla='PLA 출력물',tpu='TPU 발 패드',metal='체결품·혼·부싱·와셔',nut='일반 너트',
            spring='벌림축 스프링',tension='두 축을 잇는 스프링',bearing='베어링',electric='배터리·기판·센서·배선',misc='기판 스페이서·마감·기타')
def pos(x,d=1):return ', '.join(f'{(0. if abs(v)<.5*10**(-d) else v):.{d}f}' for v in x)
def axes(x,d=3):return ' / '.join(f'{v:.{d}f}' for v in x)
def f(x):return '—' if x is None else f'{x:.3f}'
def gap(x):return '—' if x is None else f'{LIMIT-x:+.3f}'
def tension(x,d=2):return f'{x[0]:.{d}f}~{x[1]:.{d}f}'
def allowed(x):return tension(x) if x[0]<=x[1] else '해당 범위 없음'
def export_csv(out,m):
    headers=['ID','동작','지지 조건','표본 수','불안정 표본 수','최대 부하 다리','최대 부하 축','최대 부하 표본 번호(0부터)',
         '서보 기준 N·m','최대 소요 N·m','여유 N·m','R 최대 N·m','H 최대 N·m','K 최대 N·m',
         '최소 지지 여유 mm','모서리 최소 지지 여유 mm','모서리 불안정 조합 수','모서리 최대 N·m','모서리 여유 N·m',
         '모서리 반력 105% 여유 N·m','반력 분배 극단 여유 N·m','스프링 장력 90% 여유 N·m','스프링 장력 110% 여유 N·m',
         '스프링 효과 제외 여유 N·m','중량 증가 여유 N·m','R 최대 각속도 °/s','H 최대 각속도 °/s','K 최대 각속도 °/s']
    with out.open('w',encoding='utf-8-sig',newline='') as stream:
        w=csv.writer(stream)
        w.writerow(headers)
        for key in NAMES:
            a=m[key]
            e=a['edge'] or {}
            def delta(v):return None if v is None else LIMIT-v
            row=[key,NAMES[key],'지그' if a['fixture'] else '지면',a['count'],a['invalid'],a['leg'],a['axis'],a['at'],
                 LIMIT,a['peak'],a['gap'],*a['axisPeaks'],a['minSupport'],e.get('minSupport'),e.get('invalid'),
                 e.get('peak'),delta(e.get('peak')),delta(e.get('reaction105')),delta(e.get('extreme')),
                 delta(max(a['spring090'])),delta(max(a['spring110'])),delta(max(a['noSprings'])),
                 delta(a['heavy']['peak']),*a['speedDegS']]
            assert len(row)==len(headers)
            w.writerow([round(float(v),7) if isinstance(v,(float,np.floating)) else v for v in row])

def write(d,details,root=ROOT):
    m=d['modes']
    g={k:m[k] for k in NAMES if not m[k]['fixture']}
    s=details['elasticRange']
    speed=details['travel']
    assert m.keys()==NAMES.keys()
    peak=lambda fun:max(g,key=lambda n:fun(g[n]))
    top=peak(lambda a:a['peak'])
    corner=peak(lambda a:a['edge']['peak'])
    extreme=peak(lambda a:a['edge']['extreme'])
    heavy=peak(lambda a:a['heavy']['peak'])
    no=peak(lambda a:max(a['noSprings']))
    rate=max(m,key=lambda k:max(m[k]['speedDegS']))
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
    section(f"""
# PA4-L MG125 전신 중량과 동작별 토크

장착 상태 추정 중량은 **{d['kg']:.3f} kg**이다. 6 V 기준 전진 때 가장 큰 서보 요구 토크는 {g['walk']['peak']:.3f} N·m, 설계 목표까지 여유는 **{g['walk']['gap']:+.3f} N·m**다. 낮은 포복의 여유는 **{g['crawl']['gap']:+.3f} N·m**다. 두 동작 모두 4초마다 52 mm 이동한다.

지면을 짚는 {len(g)}개 동작 중 기본 조건에서 가장 여유가 작은 동작은 {NAMES[top]}({g[top]['leg']} {g[top]['axis']}, {g[top]['gap']:+.3f} N·m)다. 발 안팎 모서리에 하중이 실리면 최소 여유는 {NAMES[corner]}의 {gap(g[corner]['edge']['peak'])} N·m다. 네 발 반력 분배까지 가장 불리하게 바꾸면 {NAMES[extreme]}에서 **{gap(g[extreme]['edge']['extreme'])} N·m**가 된다. 이 조건은 실물 오차와 착지 충격을 감당할 여유가 작다. 요구 토크가 설계 목표를 초과하면 여유를 음수로 표시했다.

[HTML 동작 시험](Robot.html) · [28개 동작 CSV](evidence/torque.csv) · [프레임별 계산](evidence/loads.json) · [부품별 질량과 위치](evidence/loads-mass.json) · [보행 검산](evidence/gait-report.json)
""")
    section('## 장착 중량')
    table(['구성','다리 한 개 평균 g','몸통 g','전신 g'],[
        [title,f"{d['legPartsG'].get(cat,0):.2f}",f"{d['framePartsG'].get(cat,0):.2f}",f"{d['grams'].get(cat,0):.2f}"] for cat,title in LABELS.items()
        if d['grams'].get(cat,0)>0]+[['합계',f"{d['legG']:.2f}",f"{d['frameG']:.2f}",f"{1000*d['kg']:.2f}"]])
    section(f"""
조립에 들어가는 출력물은 오른쪽 한 다리 {d['rightPrintG']:.2f} g, 왼쪽 한 다리 {d['leftPrintG']:.2f} g, 몸통 {d['framePrintG']:.2f} g으로 총 {4*d['legPrintG']+d['framePrintG']:.2f} g이다. K1 Max 슬라이서의 부품별 순질량을 적용하고 지지대·브림·퍼지 소모분은 제외했다. 대칭 계산에는 좌우 대응 부품의 평균을 썼다. 실제 무게는 조립 후 확인해야 한다.

각 강체의 질량중심은 밀폐 삼각망의 부피 중심으로 근사했다. 서보당 55 g에 기본 케이블과 출력 스플라인을 포함하고 금속 혼과 중앙 나사는 따로 더했다. MR105ZZ 8개와 625ZZ 3개는 한 다리 기준이며 개당 1.23 g과 4.53 g으로 잡았다. 지정 중량이 없는 금속은 CAD 부피에 강 7.85, 황동 8.50, 알루미늄 2.70 g/cm³를 적용했다. 나사산과 내부 공극 생략에 따른 오차가 있다. 각 다리에 마감재·윤활제 1 g을 더했다.

중립에서 전신 무게중심은 몸통 원점 기준 ({pos(d['neutral']['cg'])}) mm다. +X는 앞쪽, +Y는 왼쪽, +Z는 위쪽이다. FR·FL·RR·RL은 각각 오른앞·왼앞·오른뒤·왼뒤다.
""")
    section('### 몸통 전장품과 배선의 중량 가정')
    table(['부품','질량 g','중심 X, Y, Z mm'],[['추가 배선과 커넥터' if x['id']=='PCB_Loom' else x['name'],f"{x['g']:.1f}",pos(x['center_mm'])] for x in details['parts'] if x['group']=='Chassis' and x['category']=='electric' and x['g']])
    section(f"""
## 토크 기준

[TowerPro MG996R 사양](https://towerpro.com.tw/product/mg996r/)의 6 V 정지 토크 11 kgf·cm는 {STALL:.4f} N·m다. 여기에 설계상 30%를 적용해 **{LIMIT:.4f} N·m**를 비교 기준으로 잡았다. 제조사가 보장하는 연속 운전 정격은 별도로 확인해야 한다. 감속기 효율은 각 축 80%로 가정했다.

아래 동작 표의 토크와 여유는 모두 **감속기 앞 서보축 기준 N·m**다. 지면 반력과 중량으로 생긴 관절 토크에서 장력 보조분을 빼고 감속비와 효율의 곱으로 나눈다. 출력축과 모터축은 서로 반대 방향으로 돈다. JSON의 부호는 관절 기준을 따른다. 여유는 비교 기준에서 요구 토크 절댓값을 뺀 값이다.
""")
    table(['축','감속비','출력축 목표 N·m','동작에 쓴 서보 각도 폭','수동 한계 전체 각도 폭','동작 중 최고 각속도'],[
        [a,f'{RAT[i]:.1f}',f'{d["outputTarget"][i]:.3f}',f'{speed["motorSpanDeg"][i]:.1f}°',f'{speed["commandSpanDeg"][i]:.1f}°',f'{speed["speedDegS"][i]:.1f}°/s'] for i,a in enumerate(['R 벌림','H 허벅지','K 크랭크'])])
    section(f"""
제조사 표기 6 V 속도 0.15초/60°는 400°/s에 해당한다. HTML 1배속의 인접 표본 사이에 필요한 최고 평균 각속도는 {NAMES[rate]}에서 {max(m[rate]['speedDegS']):.1f}°/s이다. 실제 하중에서 속도가 낮아질 수 있다. 각 모터의 가용 회전 폭을 확인하고 혼의 설치각과 PWM 영점을 조정해야 한다. K축은 수동 한계 전체를 쓰면 약 152°가 필요하다.

## 지면을 짚는 동작

R·H·K는 네 다리 중 각 축의 가장 큰 요구 토크다. ‘기본’은 발 패드 중심선 기준 여유, ‘모서리’는 지지발마다 패드 안쪽과 바깥쪽을 조합한 최소 여유다. ‘반력 +5%’는 모서리 조건에서 수직 반력만 5% 늘린 근사다. ‘편중’은 모서리별 정적 평형을 유지하는 모든 비음수 반력 분배 중 가장 작은 여유다. ‘지지’는 모서리 조합에서 무게중심 투영과 지지 다각형 경계 간 최소 거리다.
""")
    table(['동작','R','H','K','기본','모서리','반력 +5%','편중','지지 mm'],[
        [NAMES[n],*[f(x) for x in a['axisPeaks']],gap(a['peak']),gap(a['edge']['peak']),gap(a['edge']['reaction105']),gap(a['edge']['extreme']),f"{a['edge']['minSupport']:.2f}"] for n,a in g.items()])
    section(f"""
지면 자세 {sum(x['count'] for x in g.values()):,}개와 모서리 조합 {sum(x['edge']['count'] for x in g.values()):,}건을 검사했다. 평형이 성립하지 않은 경우는 각각 {sum(x['invalid'] for x in g.values()):,}개와 {sum(x['edge']['invalid'] for x in g.values()):,}건이다. 수치는 평형이 성립한 표본으로 집계했다. 모서리 조건에서 지지 여유가 가장 작은 동작은 {NAMES[narrow]}이고 {g[narrow]['edge']['minSupport']:.2f} mm다. 지면 경사, 착지 오차, 가속으로 줄어들 수 있다.

## 몸통을 지그가 지지하는 시험

지면 반력을 0으로 놓고 중력과 스프링만 적용했다. 대각선 들기와 좌우 교대 들기도 같은 조건이다. 수동 항목은 중립 기준이고 HTML에서 각도를 바꾸면 다시 계산한다.
""")
    table(['동작','R','H','K','기본 여유'],[[NAMES[n],*[f(x) for x in a['axisPeaks']],gap(a['peak'])] for n,a in m.items() if a['fixture']])
    section(f"""
## 스프링과 중량 오차

아래는 핀 사이 거리 기준 설계 목표다. 스프링 형번·조립 길이·허용 스트로크·장력은 실물로 검증해야 한다. 핀 두 개의 중간점을 스프링 무게중심으로 두었다.
""")
    table(['인장 스프링','중립 길이 mm','중립 장력 N','강성 N/mm','동작 길이 mm','동작 장력 N','질량 가정 g'],[
        [name,f'{d[tag]["neutralLength"]:.3f}',f'{d[tag]["preload"]:.2f}',f'{d[tag]["rate"]:.3f}',tension(s[length]),tension(s[force]),d[tag]['g']]
        for name,tag,length,force in [('R','spring','springLength','forceN'),('H–K','tension','hkLength','hkForce')]])
    prior=peak(lambda a:a['edge']['priorHK']['extreme'])
    section(f"""
### H–K 스프링의 중립 장력을 바꾼 이유

전신 하중을 적용한 뒤 두 핀의 위치와 강성을 유지하면서 H–K 중립 장력 목표를 {d['tension']['previousPreload']:.2f} N에서 **{d['tension']['preload']:.2f} N**으로 올렸다. 이전 목표에서 모서리와 반력 편중을 함께 적용한 최소 여유는 {NAMES[prior]}의 {gap(g[prior]['edge']['priorHK']['extreme'])} N·m다. 장력이 커지면 착지 중 허벅지축의 부담은 줄고, 다리를 들어 올릴 때 크랭크축이 장력을 이기는 데 필요한 토크는 커진다. 이전 값은 동일한 전신과 동작 경로에서 장력만 달리한 비교값이다.
""")
    table(['동작','이전 기본 여유','변경 기본 여유','이전 편중 여유','변경 편중 여유'],[
        [NAMES[n],gap(g[n]['priorHK']),gap(g[n]['peak']),gap(g[n]['edge']['priorHK']['extreme']),gap(g[n]['edge']['extreme'])] for n in ['walk','crawl','left','right','turnleft','turnright','wave','pushup']])
    section(f"""
스프링을 고를 때는 위 표의 최소·중립·최대 핀 간격에서 인장력을 각각 측정한다. 기성품의 자유장과 초기 장력 조합은 아직 확정하지 않았다. 실물 장력이 다르면 같은 강성이라도 보조 토크가 달라진다. 홈이나 외장과의 간섭, 고리의 변형, 장기 반복 피로는 조립 시험에서 별도로 확인한다.

H–K 강성 {d['tension']['rate']:.3f} N/mm와 나머지 하중 조건을 고정하면, 기본 지면과 지그 시험에서 목표를 만족하는 중립 장력의 공통 구간은 {allowed(d['preloadRanges']['base'])} N이다. 모서리 조건까지 적용하면 {allowed(d['preloadRanges']['preloadN'])} N, 반력의 극단적 편중까지 적용하면 **{allowed(d['preloadRanges']['preloadWorstN'])} N**이다. 이 구간은 정적 계산의 한계다. 실제 제작 공차와 움직일 때의 충격을 고려하면 더 좁아질 수 있다.

### 오차에 따른 여유 변화

스프링 효과만 제거하면 {NAMES[no]}에서 여유가 {gap(max(g[no]['noSprings']))} N·m다. 출력물 질량 ±20%와 전장품 질량 ±40%를 동시에 적용하면 전신 추정 범위는 {d['lightKg']:.3f}~{d['heavyKg']:.3f} kg이다. 증가 조건에서 가장 작은 기본 여유는 {NAMES[heavy]}의 {gap(g[heavy]['heavy']['peak'])} N·m다. 다음 표는 기본 접촉 조건에서 한 번에 한 요인만 바꾼 결과다.
""")
    table(['동작','장력 90%','장력 110%','보조 없음','중량 감소','중량 증가'],[
        [NAMES[n],*[gap(max(a[key])) for key in ('spring090','spring110','noSprings')],gap(a['light']['peak']),gap(a['heavy']['peak'])]
        for n,a in g.items()])
    section(f"""
## 계산 범위와 재현

- 4절 링크 두 개의 폐루프를 풀고 각 관절을 ±0.00001 rad 움직인 중심차분으로 무게중심과 지면 반력의 모멘트암을 구했다. 벌림축은 몸통 중심에서 좌우 90 mm, 중립 발 중심선은 좌우 149.1 mm다.
- 전진·후진·낮은 포복·옆걸음·회전은 기존 발의 월드 좌표와 순서를 유지하며 몸통의 전후·좌우 이동, 높이와 기울기를 바꿔 무게를 옮긴다. 앉기는 65개 자세의 정방향과 역방향을 같은 하중으로 계산했다. 고정 궤적 16개를 [자세 파일](evidence/poses.json)에 저장했다.
- 세 점 지지는 힘과 모멘트 평형으로, 네 점 지지는 이를 만족하는 수직 반력 중 제곱합이 가장 작은 분배로 풀었다. 각 모서리의 최저점과 단단한 수평면에서 패드 전체의 최저점을 따로 계산했다. 모서리 조합은 바닥 요철과 패드 변형에 대한 민감도 시험이다.
- 중력과 수직 반력만 포함한 준정적 계산이다. 바닥 마찰, 도약·착지 충격, 관성, 치면 강도·유격, 배터리 전압 강하, 연속 운전 발열 및 수명은 반영하지 않았다. 양수인 여유만으로 실제 보행 성능을 확정할 수 없다.
- 독립 벌림축 모멘트 검산 오차는 {details['maxMomentError']:.2e} 이하, 스프링 에너지 미분 검산 {details['springCheck']['tested']}건의 최대 토크 차이는 {details['springCheck']['maxResidualNm']:.2e} N·m다. 원본 입력 파일 해시는 [질량 상세](evidence/loads-mass.json)에 있다.
- 프로젝트 루트에서 NumPy가 설치된 Python으로 `python -B source/torque/loads.py`를 실행한다. 저장된 궤적으로 재계산할 수 있다. 경로까지 새로 만들 때는 원본 S2와 MG125-FR 폴더를 유지하고 `python -B source/torque/paths.py`를 먼저 실행한다.
""")
    (root/'TORQUE.md').write_text('\n'.join(lines),'utf-8')
if __name__=='__main__':write(read(OUT/'loads.json'),read(OUT/'loads-mass.json'))

