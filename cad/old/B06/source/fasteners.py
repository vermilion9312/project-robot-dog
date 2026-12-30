"""Socket-head fasteners from the CAD assembly, independent of the BOM."""
from build import *
import csv
def out(file,titles,rows):
    with (D/file).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(titles);w.writerows(rows)
def audit():
    a=mult(Machine().blanks());c=Frame().make()
    a.meta.update(c.meta)
    inserts={q['id']:q for q in a.inserts+c.inserts}
    bolts=a.bolts+c.bolts
    assert len(inserts)==184 and len(bolts)==224
    table=[];seen=set()
    for v in bolts:
        n=v['id'];s=v['axis'];top=v['top'];L=v['length'];k=v['receiver']
        if k in inserts:
            p=inserts[k]['p'];dep=5.7;assert inserts[k]['s']==s
            assert k not in seen;seen.add(k)
        else:
            drive={'H':H,'R':R,'K':K}[k[3]]
            o,sign=stations[k[:2]]
            candidates=[pos(drive.ax,drive.h(FACE),q) for q in plus(drive.p(0,0))]
            if drive==R:candidates=[[x,-z,y] for x,y,z in candidates]
            p=min([o+q*sign for q in candidates],key=lambda p:np.linalg.norm(p-top));dep=2.5
        assert all(abs(x-y)<1e-5 for x,y,h in zip(p,top,s) if not h),(n,p,top)
        stack=round(float(sum(x*y for x,y in zip(s,vec(top,p))))-3,3);reach=round(L-stack,3)
        assert 0<reach<=dep and reach in (4.9,5.,2.,5.5,5.6,5.2),(n,reach)
        washer=n.replace('B_','W_',1)
        table.append([n,a.meta[n]['name'],L,washer if washer in a.meta else '',k,stack,reach,round(dep-reach,3),round(7.2-reach,3) if k in inserts else '',*s])
    out('evidence/bolts.csv',['볼트 ID','용도','머리 밑 길이 mm','와셔 ID','체결 대상','통과 mm','물림 mm','암나사 잔여 mm','포켓 잔여 mm','진행 X','Y','Z'],table)
    out('evidence/inserts.csv',['인서트','가공부품','시작 X','Y','Z','압입 X','Y','Z','체결품'],[[k,v['part'],*[round(x,3) for x in v['p']],*v['s'],next((x[0] for x in table if x[4]==k),'M3 전산볼트')] for k,v in inserts.items()])
    uncovered=[k for k in inserts if k not in seen]
    assert len(uncovered)==8
    print('Rod ends',uncovered)
    print('Counts',Counter(x[2] for x in table),sum(bool(x[3]) for x in table),Counter(x[6] for x in table))
    assert sum(bool(x[3]) for x in table)==168
    dump('evidence/engagement.json',dict(count=len(table),inserts=len(inserts),washer=sum(bool(x[3]) for x in table),reach=Counter(x[6] for x in table),by_length=Counter(x[2] for x in table),threaded_rod=uncovered))
def bom():
    ss=read('evidence/engagement.json')
    rows=[[v['id'],v['name'],v['quantity'],v['material'],'print/'+v['file']] for v in read('parts.json')]
    assert sum(x[2] for x in rows)==111
    rows+=[['B_*','M3×'+l,n,'육각구멍 원통머리 · 대변 2.5','evidence/bolts.csv'] for l,n in sorted(ss['by_length'].items(),key=lambda x:int(x[0]))]
    rows+=[
      ['W_*','평와셔',156,'7 × 3.2 × 0.5','기판 제외'],
      ['W_Main/Head/Power','절연 와셔',12,'6 × 3.2 × 0.8','기판 상부'],
      ['I_*','M3 황동 열압입 인서트',184,'Ø4.6 L5.7 · 포켓 Ø4.0 깊이 7.2','시편 소모분 별도'],
      ['R/H/K_Servo','위치제어형 MG996R',12,'25T 가정','받은 로트 전수 실측'],
      ['R/H/K_Horn','25T 원판 금속 혼',12,'Ø20 · PCD14 · 4×M3 암나사 · 2.5T','일반 십자혼과 호환되지 않음'],
      ['R/H/K_OEM','서보 동봉 중앙 나사',12,'실물 혼과 스플라인 확인','224개 M3 볼트와 별도'],
      ['R/N/U/L_Outer + Inner','625ZZ',16,'5 × 16 × 5','내외륜 한 쌍이 한 개'],
      ['R/N/U/L_Sleeve','황동 슬리브',16,'4.98 × 3.2 × 4.9','hardware/Sleeve.step'],
      ['R/N/U/L_Spacer','내륜 황동 칼라',16,'7 × 3.2 × 1.5','hardware/Collar.step'],
      ['A/B_Outer + Inner','623ZZ',8,'3 × 10 × 4','내외륜 한 쌍이 한 개'],
      ['A/B_Mini1 + Mini2','소형 황동 칼라',16,'4.2 × 3.2 × 1.5','hardware/Mini.step'],
      ['M3Rod','M3×0.5 전산볼트',4,'길이 77 · 양끝 5 물림','끝단 정리 후 축간 109로 조정'],
      ['JamU + JamL','M3 육각너트',8,'대변 5.5 · 두께 2.4','지그용 별도'],
      ['AlTube','보호관',4,'알루미늄 6 × 4 × 61','장식 슬리브 부착'],
      ['Main','메인 기판',1,'75 × 90 × 1.6 가정','프로젝트 실장 데이터'],
      ['Head','헤드 기판 자리',1,'60 × 56 × 1.6','제안 치수'],
      ['Power','전원 기판 자리',1,'60 × 70 × 1.6','제안 치수'],
      ['F05/06/09/10 + P12/13/20/21','양면 접착재',1,'0.2~0.3 · 표면 적합성 시험','임시 조립 후 설치'],
      ['P18','금속과 PLA용 접착재',1,'접착 시험 후 사용','보호관 중앙'],
      ['Harness','배선과 분기·타이',1,'실물 커넥터에 맞춤','전력계통과 별개로 준비']]
    out('BOM.csv',['모델 ID','품목','전신 수량','사양 mm','위치 또는 비고'],rows)
if __name__=='__main__':
    audit()
    if (D/'parts.json').exists():bom()


