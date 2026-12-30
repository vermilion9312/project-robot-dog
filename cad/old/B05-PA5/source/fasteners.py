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
    assert len(inserts)>=176 and len(bolts)==len(inserts)+36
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
            if drive==R:candidates=[[x,z,D_ZERO-y] for x,y,z in candidates]
            p=min([o+q*sign for q in candidates],key=lambda p:np.linalg.norm(p-top));dep=2.5
        assert all(abs(x-y)<1e-5 for x,y,h in zip(p,top,s) if not h),(n,p,top)
        stack=round(float(sum(x*y for x,y in zip(s,vec(top,p))))-v.get('head_height',3.),3);reach=round(L-stack,3)
        # Only the eight guard insert screws project past their through-insert.
        # The empty Ø4 blind-pocket tail is included in bottoming clearance,
        # never in threaded engagement.
        if 'Shield' in n:
            assert reach==6.05 and dep==5.7 and 7.2-reach>1.
        else:assert (4.0 if k in inserts else 2.0)<=reach<=dep,(n,reach)
        washer=n.replace('B_','W_',1)
        table.append([n,a.meta[n]['name'],L,washer if washer in a.meta else '',k,stack,min(reach,dep),max(0,round(dep-reach,3)),round(7.2-reach,3) if k in inserts else '',*s])
    out('evidence/bolts.csv',['볼트 ID','용도','머리 밑 길이 mm','와셔 ID','체결 대상','통과 mm','물림 mm','암나사 잔여 mm','포켓 잔여 mm','진행 X','Y','Z'],table)
    out('evidence/inserts.csv',['인서트','가공부품','시작 X','Y','Z','압입 X','Y','Z','체결품'],[[k,v['part'],*[round(x,3) for x in v['p']],*v['s'],next((x[0] for x in table if x[4]==k),'M3 전산볼트')] for k,v in inserts.items()])
    uncovered=[k for k in inserts if k not in seen]
    assert len(uncovered)==0
    print('Uncovered',uncovered)
    print('Counts',Counter(x[2] for x in table),sum(bool(x[3]) for x in table),Counter(x[6] for x in table))
    assert sum(bool(x[3]) for x in table)==len(inserts)-4
    rounded=[v for v in bolts if v.get('head_type')=='ISO 7380-1']
    assert len(rounded)==len(bolts)==226 and set(v['length'] for v in bolts)=={8,12}
    button=[v for v in rounded if v['axis']==[0,0,1] and any(k in v['id'] for k in ('_Foot','_Splice','_End'))]
    assert len(button)==28 and all(v['length']==8 for v in button)
    assert all(x[5:8]==[2.9,5.1,.6] for x in table if x[0] in {v['id'] for v in button})
    dump('evidence/engagement.json',dict(count=len(table),inserts=len(inserts),washer=sum(bool(x[3]) for x in table),reach=Counter(x[6] for x in table),by_length=Counter(x[2] for x in table),by_socket=Counter(v['length'] for v in bolts if not v.get('head_type')),by_button=Counter(v['length'] for v in rounded),bottom28=len(button),uncovered=uncovered))
def bom():
    ss=read('evidence/engagement.json')
    rows=[[v['id'],v['name'],v['quantity'],v['material'],'print/'+v['file']] for v in read('parts.json')]
    assert sum(x[2] for x in rows)==109
    usage={'8':'바닥·서보 귀·크랭크 혼·가드·기판·배터리·발 등','12':'어깨 블록·상부 브리지·관절축·허벅지 혼·벌림 편심핀'}
    rows+=[['B_* 둥근머리','M3×'+l+' 육각구멍 둥근머리',n,'ISO 7380-1 · 대변 2 · 머리 Ø5.7 × 1.65 이하',usage[l]] for l,n in sorted(ss['by_button'].items(),key=lambda v:int(v[0]))]
    rows+=[['B_* 기타','M3×'+l,n,'육각구멍 원통머리 · 대변 2.5','evidence/bolts.csv'] for l,n in sorted(ss['by_socket'].items(),key=lambda x:int(x[0]))]
    rows+=[
      ['W_* 및 R/V/N/U/L_Shim 1~3','평와셔',ss['washer']-12-4+60+4,'7 × 3.2 × 0.5','일반 체결부와 베어링 뒤 60개·핀 안쪽 4개'],
      ['W_NAxle','무릎 외측 심 링',4,'DIN 988 · 3 × 6 × 0.2','625ZZ 내륜과 볼트 머리 사이 한 개씩'],
      ['W_Main/Head/Power','절연 와셔',12,'6 × 3.2 × 0.8','기판 상부'],
      ['I_*','M3 관통형 황동 열압입 인서트',ss['inserts'],'Ø4.6 L5.7 · 포켓 Ø4.0 깊이 7.2','가드 8곳은 관통형 필수 · 시편 소모분 별도'],
      ['R/H/K_Servo','위치제어형 MG996R',12,'25T 가정','받은 로트 전수 실측'],
      ['R/H/K_Horn','25T 원판 금속 혼',12,'Ø20 · PCD14 · 4×M3 암나사 · 2.5T','일반 십자혼과 호환되지 않음'],
      ['R/H/K_OEM','서보 동봉 중앙 나사',12,'실물 혼과 스플라인 확인','M3 볼트와 별도'],
      ['R/V/N/U/L_Outer + Inner','625ZZ',20,'5 × 16 × 5','내외륜 한 쌍이 한 개'],
      ['R/V/N/U/L_Sleeve','BS-d3*D5*L4',20,'기성 황동 부싱 3 × 5 × 4','625ZZ 안쪽'],
      ['A/B_Outer + Inner','MR105ZZ',8,'5 × 10 × 4','P16 양쪽'],
      ['A/B_Sleeve','BS-d3*D5*L3',8,'기성 황동 부싱 3 × 5 × 3','MR105ZZ 안쪽'],
      ['A/B/D_Thin1 + Thin2','ZC-A3615',24,'알루미늄 심 3 × 6 × 1.5','MR105ZZ 양쪽 각 1개·편심핀 각 2개'],
      ['D_Sleeve','편심핀 부싱',4,'황동 3 × 5 × 6','실측 내경 3.05 외경 4.95 가정'],
      ['Main','메인 기판',1,'75 × 90 × 1.6 가정','프로젝트 실장 데이터'],
      ['Head','헤드 기판 자리',1,'60 × 56 × 1.6','제안 치수'],
      ['Power','전원 기판 자리',1,'60 × 70 × 1.6','제안 치수'],
      ['F05/06/09/10 + P09/12/13/20/21','양면 접착재',1,'0.2~0.3 · 표면 적합성 시험','임시 조립 후 설치'],
      ['BAT_Pack','CNHL S220403BK',1,'3S 2200mAh XT60 · 79×33×26 기준','제품 외형과 배선 확인'],
      ['BAT_Strap','배터리 고정띠',1,'폭 15 · 모델 두께 1 · 경로 약 144','겹침 길이 별도 확보 · 덮개와 간격 실측'],
      ['F09_Optic','FFB433 투명검정 PVC',1,'0.3T','발광량은 실물 확인'],
      ['Vision','카메라 1, OLED 2, VL53L1X 3',1,'실물 배치 검토용','모듈별 사양 미확정'],
      ['Harness','배선과 분기·타이',1,'실물 커넥터에 맞춤','전력계통과 별개로 준비']]
    out('BOM.csv',['모델 ID','품목','전신 수량','사양 mm','위치 또는 비고'],rows)
if __name__=='__main__':
    audit()
    if (D/'parts.json').exists():bom()

