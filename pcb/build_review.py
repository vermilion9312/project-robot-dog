"""Package review artifacts from the verified native netlist and native renderer."""
import csv,json,subprocess,shutil,sys,zipfile
from pathlib import Path
from PIL import Image
import pymupdf as fitz
ROOT=Path(__file__).resolve().parent
subprocess.run([sys.executable,str(ROOT/'final_audit.py'),'--check-layout-only'],check=True)
m=json.loads((ROOT/'main-manifest.json').read_text(encoding='utf8'))
n=json.loads((ROOT/'exports/native-netlist.json').read_text(encoding='utf8'))
report=json.loads((ROOT/'exports/connectivity-audit.json').read_text(encoding='utf8'))
assert not report['failures'] and not report['unnamed_nets'] and not report['erc_counts'] and report['bom_matches']
assert report['pins']==report['planned_pins']
parts={v['props']['Designator']:v for v in n['components'].values()}
library=json.loads((ROOT/'main-library.json').read_text(encoding='utf8'))
urls={code:f"https://www.lcsc.com/product-detail/{part['otherProperty']['Supplier Part']}.html"
      for code,part in library.items()}
rows=[];pinrows=[]
for c in m['components']:
    p=parts[c['ref']]['props']
    assert p['Supplier Part']==c['code'], f"Re-export the current schematic before packaging {c['ref']}"
    rows.append(dict(reference=c['ref'],sheet=m['pages'][c['page']]['name'],lcsc=c['code'],mpn=p['Manufacturer Part'],manufacturer=p['Manufacturer'],footprint=p['FootprintName'],populate='DNP' if c['dnp'] else 'FIT',value=p.get('Value') or p['Manufacturer Part'],source_url=urls[c['code']]))
    # Preserve Samtec's 01..09 pad names, but order the rows by physical pin number.
    pins=parts[c['ref']]['pinInfoMap'].items()
    if c['ref']=='J11':pins=sorted(pins,key=lambda p:int(p[0]))
    for num,pin in pins:pinrows.append(dict(reference=c['ref'],pin=num,pin_name=pin['name'],net=pin['net'],state='CONNECTED' if pin['net'] else 'NC'))
assert len(pinrows)==report['pins'] and len(rows)==report['component_count']
for name,data in [('main-bom.csv',rows),('main-pin-net.csv',pinrows)]:
    with (ROOT/'exports'/name).open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
pdf=fitz.open(ROOT/'exports/RobotDog_Main.pdf');assert len(pdf)==4
out=ROOT/'exports/pdf-check';out.mkdir(exist_ok=True)
subprocess.run([shutil.which('pdftoppm'),'-scale-to','1800','-png',str(ROOT/'exports/RobotDog_Main.pdf'),str(out/'sheet')],check=True,capture_output=True)
pdfreport=dict(pages=len(pdf),page_sizes_pt=[[round(p.rect.width,2),round(p.rect.height,2)] for p in pdf],render_engine='Poppler pdftoppm',rendered_pages=[p.name for p in out.glob('sheet-*.png')])
(ROOT/'exports/pdf-check.json').write_text(json.dumps(pdfreport,indent=2),encoding='utf8')
nativeimgs=[]
for pg in m['pages']:
    matches=list((ROOT/'exports/pages').glob(f"*{pg['name']}*.png"))
    if not matches:raise FileNotFoundError(f"No EasyEDA image for {pg['name']}")
    nativeimgs.append(max(matches,key=lambda p:p.stat().st_mtime_ns))
crops=[(0,'mcu-clock',(440,680,1120,1030)),(0,'ldo',(40,770,535,1050)),(0,'reset-boot',(60,400,830,700)),(1,'pwm-driver',(80,670,590,1040)),(1,'pwm-connectors',(700,415,1550,1090)),(2,'feedback-mux',(880,670,1560,1050)),(2,'feedback-inputs',(100,480,760,1090)),(3,'imu',(80,650,850,1065)),(3,'external-harnesses',(1080,510,1560,1060)),(3,'adc-swd',(60,230,1220,585))]
cropdir=ROOT/'exports/dense-crops';cropdir.mkdir(exist_ok=True)
for page,name,box in crops:
    img=Image.open(nativeimgs[page]);scale=img.width/1670
    x0,y0,x1,y1=box;b=(int((x0+8)*scale),int((1180-y1)*scale),int((x1+8)*scale),int((1180-y0)*scale))
    img.crop(b).save(cropdir/f'{page+1}-{name}.png')
cards=[]
titles=['전원 · STM32 MCU','12축 서보 PWM','피드백 MUX · ADC','IMU · 외부 인터페이스']
for i,(pg,img) in enumerate(zip(m['pages'],nativeimgs)):
    cards.append(f'<section class="sheet" id="sheet-{i}" {"hidden" if i else ""}><div class="sheetbar"><div><b>{i+1:02d} / {titles[i]}</b><small>{pg["name"]} · EasyEDA 원본 렌더링</small></div><a href="{img.relative_to(ROOT).as_posix()}" target="_blank">원본 이미지 ↗</a></div><div class="viewport"><img src="{img.relative_to(ROOT).as_posix()}" alt="{titles[i]} 회로도" loading="lazy"></div></section>')
tabs=''.join(f'<button class="tab {"active" if i==0 else ""}" data-page="{i}">{i+1:02d} {title}</button>' for i,title in enumerate(titles))
payload=json.dumps(dict(bom=rows,pins=pinrows),ensure_ascii=False).replace('<','\\u003c')
text='''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RobotDog Main · 회로도 검토</title><style>
:root{font-family:Segoe UI,Malgun Gothic,sans-serif;color:#192b40;background:#eef2f7;--blue:#1850be}*{box-sizing:border-box}body{margin:0}main{max-width:1600px;margin:auto;padding:36px 24px}header{display:flex;justify-content:space-between;gap:24px;align-items:center}h1{font-size:32px;margin:8px 0 12px;letter-spacing:-1px}p{line-height:1.65;color:#51647c}.eyebrow{font-size:12px;letter-spacing:2px;color:var(--blue);font-weight:750}.actions{display:flex;gap:10px;flex-wrap:wrap}a{color:var(--blue);text-decoration:none}a:hover{text-decoration:underline}.action{background:white;border:1px solid #cbd5e3;padding:12px 16px;border-radius:10px;font-weight:650}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:24px 0}.stat{background:white;border:1px solid #dae1ec;border-radius:12px;padding:20px}.stat strong{font-size:28px;display:block}.stat span{font-size:13px;color:#53677e}.pass{color:#168148}.toolbar{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin:24px 0 12px}nav{display:flex;gap:6px;flex-wrap:wrap}button{font:inherit;cursor:pointer}.tab{border:0;padding:11px 15px;border-radius:8px;background:#dfe6f1;color:#344961}.tab.active{background:var(--blue);color:white}input[type=range]{accent-color:var(--blue);vertical-align:middle;width:150px}label{font-size:13px}.sheet,.tablecard{background:white;border:1px solid #d4deeb;border-radius:14px;overflow:hidden}.sheetbar{padding:18px 22px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #e1e7ef}.sheetbar small{display:block;margin-top:6px;color:#6b7c92}.viewport{overflow:auto;max-height:78vh;background:#dfe5ed;padding:14px}.viewport img{display:block;width:var(--zoom,100%);max-width:none;background:white;box-shadow:0 4px 24px #24364c18}.notes{border-left:3px solid #3c6bc2;background:#e7eefb;padding:12px 18px;margin:22px 0;color:#344b6a;font-size:14px;line-height:1.7}.tablecard{margin-top:28px}.tablehead{padding:20px;display:flex;justify-content:space-between;gap:12px;align-items:center}h2{font-size:18px;margin:0}.search{padding:10px;border:1px solid #bac8da;border-radius:8px;min-width:240px;font:inherit}.scroll{overflow:auto;max-height:480px}table{width:100%;border-collapse:collapse;font-size:13px}td,th{text-align:left;padding:12px 18px;border-top:1px solid #e5ebf2}th{background:#f5f8fc;position:sticky;top:0;color:#526881}td:first-child{font-weight:650}.mono{font-family:Consolas,monospace}.badge{padding:4px 7px;background:#edf3fa;border-radius:5px;display:inline-block}footer{font-size:12px;color:#62758d;margin:28px 0}.muted{color:#7a8b9e}@media(max-width:750px){main{padding:22px 12px}header{display:block}h1{font-size:26px}.stats{grid-template-columns:repeat(2,1fr)}.sheetbar{padding:14px}.tablehead{display:block}.search{width:100%;margin-top:12px}.viewport{max-height:65vh}.actions{margin-top:18px}}@media print{.toolbar,.actions,.tablecard,.stats,.notes,footer{display:none}.sheet[hidden]{display:block}main{padding:0}.viewport{overflow:visible;max-height:none;padding:0}.viewport img{width:100%}.sheet{break-after:page;border:0}}
</style><main><header><div><span class="eyebrow">ROBOTDOG / HARDWARE / v0.6</span><h1>메인 보드 회로도</h1><p>J11 STDC14 · SWO · USART2 · PA4 전류 측정<br>4층 PCB의 부품 배치와 실크 작업을 마쳤습니다. <strong>미배선 상태이며 제조 파일은 없습니다.</strong></p></div><div class="actions"><a class="action" href="exports/pcb/placement.html">4층 PCB 배치와 핀 보기</a><a class="action" href="RobotDog_Main/RobotDog_Main.eprj3">EasyEDA 프로젝트</a><a class="action" href="exports/RobotDog_Main.pdf">회로도 PDF ↗</a><a class="action" href="exports/main-bom.csv">BOM CSV ↓</a></div></header><div class="stats"><div class="stat"><strong>4</strong><span>A3 회로도 시트</span></div><div class="stat"><strong>68</strong><span>부품 · 67개 실장 예정 · R4 미실장</span></div><div class="stat"><strong>NET_COUNT</strong><span>넷 · PIN_COUNT개 핀 전수 대조</span></div><div class="stat"><strong class="pass">PASS</strong><span>회로도 넷 일치 · ERC 오류/경고 0</span></div></div><div class="toolbar"><nav aria-label="회로도 페이지">TABS</nav><label>확대 <input id="zoom" type="range" min="60" max="220" value="100" step="10"><output id="scale">100%</output></label></div>SHEETS<div class="notes"><b>회로도 검증 범위</b> · 선정 BOM PART_COUNT종의 부품번호·풋프린트와 실제 넷리스트를 대조했습니다. PWM은 신호 전용이며 서보 전원은 별도 Power 보드에서 공급합니다. J1~J10은 Molex 5267입니다. J11은 STDC14로 교체했습니다. 8번은 SWO, 13번은 PA3 RX, 14번은 PA2 TX입니다. 전류는 PA4에서 측정합니다.<br><b>초기 기동 확인</b> · 3.3 V 전원·리셋·SWD → I²C 0x40/0x68 → 한 축 PWM → ADC 정착 시간 순으로 확인합니다.</div><div class="tablecard"><div class="tablehead"><h2>부품 목록 <small class="muted">/ 실제 회로도 기준</small></h2><input class="search" id="bom-search" aria-label="부품 검색" placeholder="부품 번호, Ref, 시트 검색"></div><div class="scroll"><table><thead><tr><th>Ref</th><th>부품 / 값</th><th>LCSC</th><th>풋프린트</th><th>시트</th><th>실장</th></tr></thead><tbody id="bom"></tbody></table></div></div><div class="tablecard"><div class="tablehead"><h2>핀 · 연결 검색 <small class="muted">/ EasyEDA 내보내기</small></h2><input class="search" id="pin-search" aria-label="핀 연결 검색" placeholder="U1, PWM_00, SWDIO 등 검색"></div><div class="scroll"><table><thead><tr><th>Ref</th><th>핀</th><th>기능</th><th>넷</th><th>상태</th></tr></thead><tbody id="pins"></tbody></table></div></div><footer>EasyEDA Pro · 메인 보드 v0.6 · <a href="exports/connectivity-audit.json">회로도 연결 검증 결과</a> · <a href="exports/native-erc.json">원본 ERC</a> · <a href="exports/main-pin-net.csv">전체 연결 CSV</a> · <a href="README.md">메인 보드 설계 기록</a></footer></main><script>
const data=PAYLOAD;const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));const match=(r,q)=>Object.values(r).join(' ').toLowerCase().includes(q.toLowerCase());
function drawBOM(){let q=document.querySelector('#bom-search').value;document.querySelector('#bom').innerHTML=data.bom.filter(r=>match(r,q)).map(r=>`<tr><td>${esc(r.reference)}</td><td>${esc(r.mpn)}<br><small class="muted">${esc(r.value)}</small></td><td class="mono"><a href="${esc(r.source_url)}">${esc(r.lcsc)}</a></td><td>${esc(r.footprint)}</td><td>${esc(r.sheet)}</td><td><span class="badge">${esc(r.populate)}</span></td></tr>`).join('')}
function drawPins(){let q=document.querySelector('#pin-search').value;document.querySelector('#pins').innerHTML=data.pins.filter(r=>match(r,q)).map(r=>`<tr><td>${esc(r.reference)}</td><td>${esc(r.pin)}</td><td>${esc(r.pin_name)}</td><td class="mono">${esc(r.net)||'—'}</td><td>${esc(r.state)}</td></tr>`).join('')}
document.querySelectorAll('[data-page]').forEach(b=>b.onclick=()=>{document.querySelectorAll('.tab').forEach(t=>t.classList.toggle('active',t===b));document.querySelectorAll('.sheet').forEach((s,i)=>s.hidden=i!==+b.dataset.page)});document.querySelector('#zoom').oninput=e=>{document.querySelector('#scale').value=e.target.value+'%';document.documentElement.style.setProperty('--zoom',e.target.value+'%')};document.querySelector('#bom-search').oninput=drawBOM;document.querySelector('#pin-search').oninput=drawPins;drawBOM();drawPins();
</script></html>'''.replace('NET_COUNT',str(report['named_nets'])).replace('PART_COUNT',str(report['unique_parts'])).replace('PIN_COUNT',str(report['pins'])).replace('TABS',tabs).replace('SHEETS',''.join(cards)).replace('PAYLOAD',payload)
(ROOT/'main-board.html').write_text(text,encoding='utf8')
with zipfile.ZipFile(ROOT/'RobotDog_Main_EasyEDA_Pro.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in (ROOT/'RobotDog_Main').rglob('*'):
        if p.is_file():z.write(p,p.relative_to(ROOT))
print('Packaged HTML, BOM, pin table, native project ZIP, PDF pages and',len(crops),'dense crops.')
