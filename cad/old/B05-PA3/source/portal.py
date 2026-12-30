from pathlib import Path
import csv, json, os, math
from html import escape
D=Path(__file__).resolve().parents[1];os.chdir(D)
def read(n):return json.loads(Path(n).read_text('utf-8-sig'))
def num(n):return f'{n:,}'
def ext(u,t):return '<a href="'+escape(u)+'" rel="noopener noreferrer" target="_blank">'+escape(t)+' ↗</a>'
p=read('buy/calc.json')
g=p['groups'];s=read('print/body/summary.json');t=read('print/trial/manifest.json');et=read('buy/boards.json')
assert len(g)==9 and p['budget']==151857
q=read('source/bench.json')['groups'][0]['items']
groups=''
for ix,x in enumerate(g[:8]):
 items=''
 for v in x['items']:
  typ='잠정' if v['sku']=='W-ISO' else '규격 확인' if v['sku'] in ['W-M3','I-M3'] else ''
  count=f"{num(v['packs'])} × {num(v['pack'])}{v['unit']}" if v['pack']>1 else f"{v['qty']}{v['unit']}"
  items+=f"""<tr><td>{ext(v['url'],v['name'])}<small>{escape(v['option'])}</small></td><td>{num(v['need'])}{v['unit']}</td><td>{count}<small>잔량 {v['remaining']}{v['unit']}</small></td><td>{num(v['price'])}</td><td>{num(v['amount'])}</td><td>{f'<strong>{typ}　</strong>' if typ else ''}{escape(v['note'])}</td></tr>"""
 groups+=f"""<details {'open' if ix==0 else ''}><summary><span>{ix+1:02}　{x['seller']}</span><em>상품 {num(x['subtotal'])}　배송 {num(x['ship'])}　기타 {num(x['fees'])}</em><b>{num(x['known'])}원</b></summary><div class="inside"><p>{x['note']}</p><div class="scroll"><table class="goods"><thead><tr><th>상품 링크와 옵션</th><th>필요</th><th>주문</th><th>포장가</th><th>상품액</th><th>주문 전 확인</th></tr></thead><tbody>{items}</tbody></table></div></div></details>"""
cards=''
for v in [t[2],t[0],t[1]]:
 folder='print/trial/'+v['folder']+'/'
 cards+=f"""<article><img src="{folder}first.png" alt="{v['desc']} 첫 층"><b>{v['folder']}</b><h3>{v['desc']}</h3><p>{v['filament_g']:.2f} g　·　{v['estimated_time']}<br>관통 영역 {v['through_regions']}곳 / {v['layers']}층</p><a href="{v['gcode']}" download class="btn">시험 G-code ↓</a>　<a href="{folder}layers.png">단면 비교</a></article>"""
notes={v['출력판']:v['준비 메모'] for v in csv.DictReader(open('print/checklist.csv',encoding='utf-8-sig'))}
plates=''
for v in s['plates']:
 k=v['id'];base='print/plates/'+k
 checks=' '.join(f'<label><input type=checkbox data-k="{k}-{n}" aria-label="{k} {n}회">{n}회</label>' for n in range(1,v['runs']+1))
 plates+=f"""<tr data-group="{k[4]}"><td><b>{k}</b><small>{v['name']}</small></td><td><a href="{base}.3mf" download>3MF</a>　<a href="{base}.stl" download>STL</a><small><a href="{base}.svg">배치도</a>　<a href="{base}-support.svg">하향면</a></small></td><td>{v['color']}<small>{v['material']}</small></td><td>{v['one_g']:.2f} g<small>{v['one_time']}</small></td><td>{checks}</td><td><b>{'자동 지지 사용' if v['support'] else '자동 지지 끔'}</b><small>{notes[k]}</small></td></tr>"""
parts=''.join(f"""<tr><td>{ext(v['url'],v['name'])}</td><td>{v['option']}</td><td>{v['order_qty']}개</td><td>{num(v['amount'])}원</td></tr>""" for v in q)
page=Path('source/portal.in.html').read_text('utf8')
grams=s['materials']['Hyper PLA']['grams']+sum(x['filament_g'] for x in t)
minutes=round((s['total']['seconds']+7276)/60)
for k,v in dict(GRAMS=f'{grams:,.2f}',SPOOL=f'{grams*.0011:.2f}',DUR=f'{minutes//60}시간 {minutes%60}분',GROUPS=groups,CARDS=cards,PLATES=plates,PARTS=parts,PCBA=str(et['PCBA2']['allowance_krw'])).items():
 page=page.replace('@@'+k+'@@',v)
assert '@@' not in page
Path('Start.html').write_text(page,'utf8')
