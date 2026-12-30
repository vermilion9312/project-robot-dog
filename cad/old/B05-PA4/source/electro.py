"""Separate provisional PCB component estimate based on existing project data, no file submission."""
from pathlib import Path
from collections import defaultdict,Counter
import json,csv,os,html,shutil
D=Path(__file__).resolve().parents[1];os.chdir(D)
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def records(p):return list(csv.DictReader(open(p,encoding='utf-8-sig')))
def won(x):return f'{round(x):,}원'
def link(u,name):return '<a target="_blank" rel="noreferrer" href="'+html.escape(u,quote=True)+'">'+html.escape(name)+'</a>'
ex=read('../../docs/jlc-stock-evidence.json')
lookup={v['componentCode']:v for k,y in ex.items() for v in y.get('items',[]) if 'componentCode' in v}
bom=records('../../docs/bom.csv')
m=records('../../pcb/exports/main-bom.csv')
db=defaultdict(Counter);mpn={};ref=defaultdict(list)
for v in m:
 if v['populate']=='FIT':
  sku=v['lcsc'];db['Main'][sku]+=1;mpn[sku]=v['mpn'];ref['Main',sku].append(v['reference'])
for v in bom:
 k=v['board'];sku=v['lcsc']
 if k!='Main' and v['status']!='DNP':
  db[k][sku]+=int(v['qty_per_robot']);mpn[sku]=v['mpn'];ref[k,sku].append(v['item'])
assert sum(db['Main'].values())==67
fx=1340
fresh={'C24112':22.0853,'C8734':1.4409}
links={'C24112':'https://jlcpcb.com/partdetail/TDKInvenSense-TDK_InvenSense_MPU6050/C24112','C8734':'https://jlcpcb.com/partdetail/STMicroelectronics-STM32F103C8T6/C8734'}
def price(k,n):
 if k in fresh and n<10:return fresh[k]
 q=sorted(lookup[k]['componentPrices'],key=lambda v:v['startNumber'])
 return (next((x for x in reversed(q) if x['startNumber']<=n),q[0]))['productPrice']
types={'Main':'메인 · 실제 BOM','Head':'헤드 · 후보','Power':'전원 · 설계 미확정','Feedback':'피드백 · 선택안'}
out=[];panels='';stats={}
for tag,label in types.items():
 rows=''
 for k,n in sorted(db[tag].items(),key=lambda r:-r[1]*price(*r)):
  url=links.get(k,'https://jlcpcb.com/partdetail/'+k)
  val=price(k,n);clas=lookup[k]['componentLibraryType'];qty=n*val
  src='상품 페이지' if k in links else '12월 7일 자료'
  refs=' '.join(ref[tag,k])
  out.append([tag,k,mpn[k],refs,n,clas,val,round(qty,5),round(qty*fx),src,url])
  rows+=f'<tr><td>{link(url,k)}</td><td>{html.escape(mpn[k])}<small>{refs}</small></td><td>{n}</td><td>{val:.4f}</td><td>{won(qty*fx)}</td><td>{src}</td></tr>'
 total=sum(n*price(k,n) for k,n in db[tag].items())
 stats[tag]=dict(total_usd=round(total,5),total_krw=round(total*fx),unique=len(db[tag]),qty=sum(db[tag].values()))
 panels+=f'<details><summary>{label}　{len(db[tag])}종 · {sum(db[tag].values())}개　{won(total*fx)}</summary><div><table><thead><tr><th>LCSC 링크</th><th>부품 번호와 위치</th><th>수량</th><th>단가 $</th><th>원화 환산</th><th>기준</th></tr></thead><tbody>{rows}</tbody></table></div></details>'
with open('buy/board-items.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow('구분 부품코드 MPN 위치 수량 구분코드 USD단가 USD상품액 원화참고 근거 링크'.split());w.writerows(out)
ext=sum(lookup[k]['componentLibraryType']=='expand' for k in db['Main'])
both=sum(price(k,n*2)*n*2 for k,n in db['Main'].items())
calc=[('2층 원판 5장, 90 × 75 mm 기본 조건 최저가 가정',2),('메인 보드 2장분 실장 부품',both),('Economic 세팅·스텐실',8.18+1.53),(f'확장 {ext}종 × $3.07',ext*3.07),('SMT 약 310점 × 2장 × $0.0016',620*.0016),('U3 MPU-6050 QFN X선 2개 가정',2*1.64),('한국 배송 예산 가정 · 실측 무게에 따라 변동',15)]
usd=sum(y for x,y in calc);charge=round(usd*fx*1.02)
stats['PCBA2']=dict(amount_usd=round(usd,5),allowance_krw=charge,extended=ext)
Path('buy/boards.json').write_text(json.dumps(stats,indent=2),'utf8')
print(stats)
def refurl(u,name):return link(u,name)
page=f"""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>B05 · 전장 예산</title><style>body{{font:16px/1.7 Segoe UI,Malgun Gothic,sans-serif;color:#20303d;margin:auto;padding:5vw;max-width:1050px;background:#f5f7fa}}h1,h2{{letter-spacing:-.04em}}a{{color:#075da0}}details,section{{background:white;padding:15px 20px;margin:10px 0;border:1px solid #dae1e6;border-radius:12px}}summary{{font-weight:700;cursor:pointer}}table{{width:100%;font-size:14px;border-collapse:collapse;text-align:left}}td,th{{padding:8px;border-bottom:1px solid #dee5ea}}div{{overflow:auto}}small{{display:block;color:#586979}}p{{max-width:880px}}b{{color:#b33716}}</style>
<a href="../Start.html">← 제작 안내</a> · <a href="board-items.csv">전자부품 CSV</a>
<h1>메인보드와 전장 예산</h1><p>기구 견적과 분리한 자료입니다. 메인보드는 기존 PCB 실장표에서 R4 미실장을 제외한 67개를 반영했습니다. 헤드·전원과 선택형 피드백은 설계 후보입니다. 피드백은 기본 MG996R 배선에 포함된 기능으로 간주하지 않습니다.</p>
<section><h2>메인 PCB 2장 실장 예시　{won(charge)}</h2><p>보드 1장분 부품가와 중복해서 더하지 마세요. 아래는 2장 실장을 가정한 예산입니다. 실제 견적이나 결제액과 다를 수 있습니다.</p><table>{''.join(f'<tr><td>{x}</td><td>USD {y:.3f}</td></tr>' for x,y in calc)}<tr><th>합계 · 결제수수료 2% 가정 전</th><th>USD {usd:.3f}</th></tr></table><p>{link("https://wise.com/us/currency-converter/usd-to-krw-rate","USD 1당 1,340원")}을 비교용으로 고정하고 결제수수료 2%를 추가했습니다. 운임 $15는 예산용 입력값입니다. 운임 $5 변화 시 약 6,834원 변동합니다. 환율 변동, 부품 최소 주문·실장 손실분, 기판 사양별 추가금, 검사 범위, 통관 및 세금은 미확정입니다.</p>
<p>{link("https://cart.jlcpcb.com/kr/quote","JLCPCB 견적")} · {link("https://jlcpcb.com/kr/help/article/how-do-i-place-an-order","원판 조건")} · {link("https://jlcpcb.com/blog/build-first-custom-pcba","실장 최소 수량")} · {link("https://jlcpcb.com/help/article/pcb-assembly-price","실장 요율")} · {link("https://jlcpcb.com/kr/help/article/how-much-does-shipping-cost","운임 확인")}</p></section>
<h2>기판별 부품 링크</h2><p>행을 펼쳐 LCSC 코드를 누르면 실장 후보를 조회할 수 있습니다. 메인 1장과 나머지 모듈의 로봇 1대분이며, 기판·실장·배송 전 부품 금액입니다. C24112, C8734는 공개 가격을 다시 확인했고 그 외 단가는 프로젝트의 2026년 12월 7일 가격 기록입니다. 부품 가격과 재고는 발주 시점에 달라집니다.</p>{panels}
<p><b>발주 전 확인</b>　전원부는 설계가 확정되지 않았고, 헤드의 표시기·거리 센서 모듈, 실제 배터리, 전력 배선 및 하네스, 충전기·공구는 위 금액에 없습니다. <a href="../PCB.md">커넥터 방향과 J9의 미정 6번 핀</a>을 확인하세요. 파일 업로드나 외부 견적 요청은 하지 않았습니다.</p></html>"""
Path('buy/boards.html').write_text(page,'utf8')
