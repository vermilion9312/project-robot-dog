"""Regenerate B05 purchasing calculations in KRW with the installed mechanism-builder."""
from pathlib import Path
import csv,json,math,os,sys,subprocess,copy
D=Path(__file__).resolve().parents[1];os.chdir(D)
T=Path.home()/'.codex/skills/mechanism-builder/scripts'
sys.path.insert(0,str(T));import order_plan as op
def read(f):return json.loads(Path(f).read_text('utf-8-sig'))
def save(f,x):Path(f).write_text(json.dumps(x,ensure_ascii=False,indent=2),'utf8')
a=read('source/drive.json');b=read('source/fasteners.json')
def clean(x):
 g={n:x[n] for n in ['seller','group','shipping','fees','note']}
 g['items']=[{k:y for k,y in v.items() if k in 'sku name option url build pack_price reuse loss spare stock pack min_qty unit note'.split()} for v in x['items']]
 return g
dev,bw=map(clean,a['groups'])
good,mis,dm,ins=map(clean,b['groups'])
dev['items']+=dm['items']
dev['note']='일반 택배 2,700원. 상품 66,000원 이상 무료 조건. 1 m 전산볼트 별도 발송 여부 확인. 혼은 서보 12개 모두에 필요하다.'
def row(s,n,o,url,build,pack,price,unit,note,**kw):
 return dict(sku=s,name=n,option=o,url=url,build=build,pack=pack,pack_price=price,unit=unit,note=note,**kw)
def group(s,g,ship,note,items,fee=0):return dict(seller=s,group=g,fees=fee,shipping=ship,note=note,items=items)
dev['items'] += [
 row('TIE','케이블 타이','검정 100 × 2.5 mm · 100개','https://www.devicemart.co.kr/goods/view?no=15933201',24,100,550,'개','축당 2개 배정. 가동부의 배선을 압박하지 않게 여유를 둔다.'),
 row('EP','금속·PLA용 접착제 후보','AXIA EP-05 20 g','https://www.devicemart.co.kr/goods/view?no=1289983',1,1,6600,'세트','P18과 알루미늄 관의 접착 시험 후 사용한다. 축과 베어링에 묻히지 않는다.')]
al=group('옥션 · 09one닷컴','알루미늄 관',5000,'장척물 배송비 1회. 절단 서비스 별도.',[
 row('TUBE','알루미늄 보호관','외경 6 × 내경 4 × 1,000 mm','https://itempage3.auction.co.kr/DetailView.aspx?itemno=A635029603',244,1000,5220,'mm','61 mm로 4개 절단. 절단 손실은 매회 2 mm 가정.',loss=8)])
tape=group('성운씨앤씨','장식 부착',3400,'일반 택배. 7만원 이상 무료. 재단 후 반품 제한 확인.',[
 row('TAPE','PET 양면테이프 후보','tesa 4965 · 0.205T × 5 mm × 50 m','https://www.swcnc.co.kr/shop/shopdetail.html?GfDT=bmx4W19E&branduid=2536163&current_category=012&mcode=&scode=&search=&sort=order&type=X&xcode=012',1,1,7700,'롤','F05·06·09·10, P12·13 등에 사용. 0.2~0.3 mm 범위. P20·21은 점검 후 소량만, 탈착성 별도 확인.')])
owned=group('보유품','새 구매 없음',0,'필라멘트는 충분히 보유한 조건. 색상 대체 가능. 아래 g 수량은 정수 올림이며 10%의 재출력 예비분은 별도다.',[
 row('MG996R','MG996R','위치제어형 · 보유 12개',a['owned'][0]['url'],12,1,0,'개','각 다리 3개. 실제 25T 축과 혼 끼움, 나사 상태 대조.',stock=12,reuse=1),
 row('OEM','서보 중앙 나사','MG996R 동봉품',None,12,1,0,'개','보유 서보와 함께 12개가 있다고 가정했다. 누락 시 축 나사 확인 후 조달.',stock=12),
 row('PLA','Hyper PLA','본체 2,098.41 g + 시험 45.50 g',None,2099,1,0,'g','필요량만 재고로 상계. 실제 보유량 미측정.',stock=2145,loss=46),
 row('TPU','TPU 95A','검정 · 1.75 mm · 발바닥 4개','https://m.3dprinterstore.co.kr/product/detail.html?cate_no=269&display_group=1&product_no=689',14,1,0,'g','Generic TPU로 13.28 g 추정. 보유분이 PLA뿐이면 29,500원 + 4,000원 배송을 더한다.',stock=14)])
cnc=group('황동 선삭 외주 · 예산 가정','도면 3종 합산',4000,'업체 견적 전 비교값. 세팅·검사 포함 1.5시간 × 100,000원, 가공 VAT 가정 15,000원. 소재 8,000원은 업체 조달로 계산해 봉재 별도 운임은 없다. 납품 택배는 4,000원으로 가정했다.',[
 row('CNC48','C3604 가공비 가정','슬리브·칼라·소형 칼라 각 16개, 총 48개','https://dyengcnc.com/brass-copper-cnc-machining',1,1,150000,'식','사양과 수량은 buy/CNC-B05.zip 참고. 업체 견적서가 도착하면 이 그룹 전체를 배송·세금 포함 금액으로 교체.'),
 row('MAT','소재비 가정','C3604 Ø8 × 500 mm 가격 참조','https://www.11st.co.kr/products/2486828119',1,1,8000,'봉','외주업체 소재 포함 시 따로 주문하지 않는다. 직접 구매할 경우 택배비 3,500원. 필요한 봉재 길이는 가공처 확인.')],15000)
groups=[dev,bw,ins,good,mis,al,tape,cnc,owned]
# The installed estimator requires a positive reference budget. Use the result itself
# as a reference for changes, never as a user-stated limit.
plan=dict(project='B05 · 기구부와 황동 가공 가정',as_of='2026-12-27',budget=1,groups=groups)
data=op.make_plan(plan);plan['budget']=sum(g['known'] for g in data['groups'])
save('buy/input.json',plan)
subprocess.run([sys.executable,'-B','-X','utf8',str(T/'order_plan.py'),'buy/input.json','--out','buy'],check=True)
h=Path('buy/order_plan.html')
h.write_text(h.read_text('utf8').replace('예산 '+op.krw(plan['budget']),'기준 견적 '+op.krw(plan['budget'])).replace(' 초과 · 결제 보류',' 증가').replace("'잔액 '","'기준 대비 절감 '").replace('미확인 비용과 예산 초과는 결제 전에 해결하세요.','황동 가공·절연 와셔는 가정 금액입니다. 기판과 전장, 공구는 별도입니다. 상단 비교 기준은 최초 예상액입니다.'),'utf8')
data=op.make_plan(plan);save('buy/calc.json',data)
rows=list(csv.DictReader(open('buy/order_plan.csv',encoding='utf-8-sig')))
assert sum(sum(int(r.get(h) or 0) for h in ['상품금액원','배송원_그룹당1회','기타비용원_그룹당1회']) for r in rows)==plan['budget']
assert sum(r['build'] for g in data['groups'] for r in g['items'] if r['sku'].startswith('SC-'))==224
for g in data['groups']:print(g['seller'],g['subtotal'],g['ship'],g['fees'],g['known'])
print('reference',plan['budget'])
