"""Regenerate the B05-P public-price purchasing worksheet in KRW."""
from pathlib import Path
import csv,json,math,os,sys,subprocess
D=Path(__file__).resolve().parents[1];os.chdir(D)
T=Path.home()/'.codex/skills/mechanism-builder/scripts'
sys.dont_write_bytecode=True
sys.path.insert(0,str(T));import order_plan as op

def read(f):return json.loads(Path(f).read_text('utf-8-sig'))
def save(f,x):Path(f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf8')
def clean(x):
    g={n:x[n] for n in ['seller','group','shipping','fees','note']}
    g['items']=[{k:y for k,y in v.items() if k in 'sku name option url build pack_price reuse loss spare stock pack min_qty unit note'.split()} for v in x['items']]
    return g
def row(s,n,o,url,build,pack,price,unit,note,**kw):
    return dict(sku=s,name=n,option=o,url=url,build=build,pack=pack,pack_price=price,min_qty=pack,unit=unit,note=note,**kw)
def group(s,g,ship,note,items,fee=0):return dict(seller=s,group=g,fees=fee,shipping=ship,note=note,items=items)

a=read('source/drive.json');b=read('source/fasteners.json')
dev,bw,dr,rc=map(clean,a['groups'])
good,mis,dm,ins=map(clean,b['groups'])
dev['items']+=dm['items']
dev['items'].append(row('TIE','케이블 타이','검정 100 × 2.5 mm · 100개','https://www.devicemart.co.kr/goods/view?no=15933201',24,100,550,'개','각 서보 선에 2개 배정. 가동부의 배선을 압박하지 않게 여유를 둔다.'))
dev['note']='일반 택배 2,700원. 부가세 포함 66,000원 이상 무료. 원판 혼 12개, 와셔, 타이를 같은 판매처에서 함께 주문하는 조건이다.'
tape=group('성운씨앤씨','장식 부착',3400,'일반 택배. 7만원 이상 무료. 재단 후 반품 제한 확인.',[
    row('TAPE','PET 양면테이프 후보','tesa 4965 · 0.205T × 5 mm × 50 m','https://www.swcnc.co.kr/shop/shopdetail.html?GfDT=bmx4W19E&branduid=2536163&current_category=012&mcode=&scode=&search=&sort=order&type=X&xcode=012',1,1,7700,'롤','F05·06·09·10, P12·13 등에 사용. 0.2~0.3 mm 범위. P20·21은 점검 후 소량만, 탈착성 별도 확인.')])

# Use the measured slice estimates whenever the plate report is available.
pla,tpu=2098.41,13.28
mfile=Path('print/body/summary.json')
if mfile.exists():
    mats=read(mfile)['materials']
    pla,tpu=mats['Hyper PLA']['grams'],mats['TPU 95A']['grams']
trials=read('print/trial/manifest.json')
assert len(trials)==3 and {x['folder'] for x in trials}=={'01-G01-05','02-G06','03-Pivot'}
trial=round(sum(x['filament_g'] for x in trials),2)
owned=group('보유품','새 구매 없음',0,'필라멘트는 충분히 보유한 조건이다. 본체와 시험에 필요한 g 수량은 각각 정수로 올렸다. 재출력 예비분은 별도다.',[
    row('MG996R','MG996R','위치제어형 · 보유 12개',a['owned'][0]['url'],12,1,0,'개','각 다리 3개. 실제 25T 축과 혼 끼움, 나사 상태 대조.',stock=12,reuse=1),
    row('OEM','서보 중앙 나사','MG996R 동봉품',None,12,1,0,'개','보유 서보와 함께 12개가 있다고 가정했다. 누락 시 축 나사 확인 후 조달.',stock=12),
    row('PLA','Hyper PLA',f'본체 {pla:,.2f} g + 시험 {trial:,.2f} g',None,math.ceil(pla),1,0,'g','필요량만 재고로 상계. 실제 보유량 미측정.',stock=math.ceil(pla)+math.ceil(trial),loss=math.ceil(trial)),
    row('TPU','TPU 95A','검정 · 1.75 mm · 발바닥 4개','https://m.3dprinterstore.co.kr/product/detail.html?cate_no=269&display_group=1&product_no=689',math.ceil(tpu),1,0,'g',f'Generic TPU로 {tpu:,.2f} g 추정. 보유분이 PLA뿐이면 29,500원 + 4,000원 배송을 더한다.',stock=math.ceil(tpu))])
groups=[dev,bw,ins,good,mis,tape,dr,rc,owned]
# No user budget was set. Use the computed total as the initial comparison value.
plan=dict(project='B05-P · 기성품과 K1 Max 출력물',as_of=a['as_of'],budget=1,groups=groups)
data=op.make_plan(plan);plan['budget']=sum(g['known'] for g in data['groups'])
Path('buy').mkdir(exist_ok=True)
save('buy/input.json',plan)
subprocess.run([sys.executable,'-B','-X','utf8',str(T/'order_plan.py'),'buy/input.json','--out','buy'],check=True)
h=Path('buy/order_plan.html')
text=h.read_text('utf8')
text=text.replace('예산 '+op.krw(plan['budget']),'기준 견적 '+op.krw(plan['budget'])).replace(' 초과 · 결제 보류',' 증가').replace("'잔액 '","'기준 대비 절감 '")
text=text.replace('미확인 비용과 예산 초과는 결제 전에 해결하세요.','기판과 전장, 공구는 별도입니다. 기판 절연 와셔 11,220원과 알씨구 배송비 4,500원은 잠정액입니다.')
links='<p>구매 전 확인　<a href="https://www.dreamparts.co.kr/goods/goods_view.php?goodsNo=1000000044">기성 부싱 공차표</a>　·　<a href="https://teamyokomo.com/users/hr_pictures/zc.html">요코모 심 규격</a>　·　<a href="https://m.rc9.co.kr/product/list.html?cate_no=525">알씨구 운임 참고</a>　·　<a href="order_plan.csv" download>주문 수량 CSV</a></p>'
h.write_text(text.replace('<section data-sum=',links+'<section data-sum=',1),'utf8')
data=op.make_plan(plan);save('buy/calc.json',data)
with open('buy/order_plan.csv',encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
def total(col):return sum(int(r.get(col) or 0) for r in rows)
assert sum(total(h) for h in ['상품금액원','배송원_그룹당1회','기타비용원_그룹당1회'])==plan['budget']
assert sum(g['active'] for g in data['groups'])==8
assert all(not g['missing'] for g in data['groups'])
sku={r['sku']:r for g in data['groups'] for r in g['items']}
assert len(sku)==len(rows) and all(r['url'] for r in sku.values() if r['qty'])
assert sum(r['build'] for k,r in sku.items() if k.startswith('SC-'))==224
assert {k:sku[k]['build'] for k in ['W-M3','I-M3','BR625','MR105ZZ','BS-L4','BS-L3','ZC-A3615']}=={'W-M3':204,'I-M3':176,'BR625':16,'MR105ZZ':8,'BS-L4':16,'BS-L3':8,'ZC-A3615':16}
assert sku['I-M3']['remaining']==14 and sku['W-M3']['remaining']==6
assert all(sku[k]['qty']==0 for k in ('MG996R','OEM','PLA','TPU'))
for g in data['groups']:print(g['seller'],g['subtotal'],g['ship'],g['fees'],g['known'])
print('reference',plan['budget'],'shipping',total('배송원_그룹당1회'),'PLA',pla,trial,'TPU',tpu)
