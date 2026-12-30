"""Offline print guide. All links resolve within the printable-parts archive."""
from html import escape
from pathlib import Path
import re

def guide(folder:Path,data):
    bypart={p['id']:p for p in data['parts']}
    tabs=[]
    panels=[]
    for i,p in enumerate(data['plates']):
        pid=p['id']
        trial=all(x['id'].split('_')[0] in {'P01','P03','P04','P10','P25','P27','P28'} for x in p['items'])
        m=p['material']
        codes={x['id'].split('_')[0] for x in p['items']}
        label=('벌림축 맞춤' if trial else '발바닥' if m.startswith('TPU')
               else '모터 포켓' if 'P02' in codes else '다리와 링크' if 'P06' in codes
               else '로커와 장식' if 'P07' in codes else '저널과 캡' if 'P14' in codes
               else '크랭크와 내피' if 'P15' in codes else p['colorName'])
        active='true' if i==0 else 'false'
        tabs.append(f'<button class="pick" data-id="{pid}" aria-pressed="{active}" aria-controls="{pid}"><span style="background:{p["color"]}"></span><b>{pid}</b> {escape(label)}</button>')
        pt=[]
        for x in sorted(p['items'],key=lambda z:z['id']):
            a=bypart[x['id']]
            code=x['id'].split('_')[0]
            dims=' × '.join(f'{v:.1f}' for v in a['dimensions'])
            pt.append(f'<li><b>{code}</b><div>{escape(a["name"])}<small>{dims} mm</small></div><a href="{a["file"]}" download aria-label="{code} 개별 STL 내려받기">STL ↓</a></li>')
        gap=f' · 최소 간격 {p["minHullGap_mm"]:.1f} mm' if p['minHullGap_mm'] is not None else ''
        note=('S2용 P10·P28을 짝으로 사용하세요. P27의 굵은 쪽이 베드에 닿도록 하고 브림을 권장합니다. P01 안쪽 천장에 베드에서 올라오는 서포트가 필요한지 확인하세요. 전원을 분리하고 P10으로 P03과 P04 간격을 맞춰 양쪽 혼에 대세요. 나사를 조이지 않아도 두 축의 중심이 맞아야 합니다.' if trial
              else 'P02의 포켓 두 곳은 입구가 아래로 향합니다. 천장에 필요한 서포트만 남기고, 인서트 구멍과 축 통로 안에 지지재가 갇히지 않는지 확인하세요.' if 'P02' in codes
              else '허벅지 지지암과 정강이의 하향면을 확인하세요. 얇은 귀와 나사받이가 층 미리보기에서 끊기지 않아야 합니다.' if 'P05' in codes
              else 'P11 브리지 아래를 살펴보세요. 양 끝 사이의 긴 구간에 필요한 서포트를 넣고, 함께 출력하는 얇은 장식의 첫 층이 들뜨지 않는지 확인하세요.' if 'P11' in codes
              else 'P15의 긴 지지암이 기울지 않도록 첫 층과 돌출부를 확인하세요. 가는 링크와 캡에 서포트가 붙지 않도록 설정하세요.' if 'P15' in codes
              else '베드와 필라멘트에 맞는 TPU 설정을 선택합니다. 눌림과 마찰 특성 때문에 경질 PLA로 대체하지 마세요.' if m.startswith('TPU')
              else '주황색은 아래를 향해 넓게 열린 면입니다. 서포트가 필요한 곳과 출력 후 서포트를 제거할 경로를 확인하세요.')
        panels.append(f'''<section class="plate" id="{pid}" {'' if not i else 'hidden'}>
<figure><a href="{p['preview']}" target="_blank" rel="noopener"><img src="{p['preview']}" data-normal="{p['preview']}" data-over="{p['supportPreview']}" alt="{pid} 위에서 본 출력판"></a>
<figcaption>최소 여백 {p["minBedMargin_mm"]:.1f} mm{gap}</figcaption></figure>
<div class="right"><div class="row"><div><h2>{pid} · {p['quantity']}개</h2><p>{m} · {p['colorName']}</p></div><a href="{p['model3mf']}" class="save" download>3MF ↓</a></div>
<div class="remark">{note}</div>
<h3>개별 부품 <small>가로 × 세로 × 높이</small></h3>
<ul>{''.join(pt)}</ul></div></section>''')
    page=template.replace('@TABS@',''.join(tabs)).replace('@PANELS@',''.join(panels))
    page=page.replace('@COUNT@',str(len(tabs))).replace('@PARTS@',str(len(bypart)))
    for name in re.findall(r'(?:href|src|data-over)="([^"]+)"',page):
        assert (folder/name).is_file(),name
    (folder/'index.html').write_text(page,encoding='utf8')

template='''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#f5f5f4"><title>HTD-45H · 오른쪽 앞다리 인쇄 | K1 Max</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#232429;background:#f5f5f4;font:15px/1.54 Pretendard,system-ui,"Malgun Gothic",sans-serif;word-break:keep-all}
[hidden]{display:none!important}main{width:min(1160px,94%);margin:auto;padding:30px 0}h1,h2,h3,p,figure,ul{margin:0}h1,h2,h3{line-height:1.32;letter-spacing:-.045em}h1{font-size:clamp(23px,3.4vw,33px);margin:5px 0}h2{font-size:23px}h3{font-size:15px;display:flex;justify-content:space-between;align-items:center;margin:19px 0 8px}
p,small,figcaption{color:#666970;font-size:14px}small,figcaption{font-size:13px;font-weight:400}small{display:block;font-variant-numeric:tabular-nums}
a{color:#07727a;text-underline-offset:3px}button,a{touch-action:manipulation}
.row,header,.toolbar,footer,nav{display:flex;align-items:center;gap:8px;justify-content:space-between;flex-wrap:wrap}
header{margin:0 0 17px;gap:18px}header b{font:600 14px/1.4 Consolas,monospace;letter-spacing:.05em;color:#b41b26}.setup{border-left:3px solid #b8babf;padding:3px 0 3px 14px}
nav{justify-content:flex-start;margin:9px 0 20px;gap:6px}button{appearance:none;border:1px solid #d7d9dc;background:white;color:#354352;padding:8px 12px;cursor:pointer;border-radius:7px;font:inherit;font-size:14px}
button:focus-visible,a:focus-visible{outline:3px solid #0a828e;outline-offset:2px}button:hover{border-color:#647785}button[aria-pressed=true]{background:#203448;color:#fff;border-color:#203448}.pick{display:flex;align-items:center;gap:7px}.pick span{display:inline-block;width:13px;height:13px;box-shadow:inset 0 0 0 1px #969ba0;border-radius:50%}
.pick b,li b{font:700 14px Consolas,monospace}.toolbar span{color:#495e68;font-size:14px}.toolbar>div{display:flex;gap:4px}
.plate{display:grid;grid-template-columns:minmax(0,1.23fr) minmax(335px,1fr);gap:clamp(18px,3vw,36px);padding:18px;background:white;border:1px solid #e0e3e4;border-radius:16px;margin:8px 0 14px}
img{display:block;width:100%;height:auto;max-height:63vh}figcaption{margin-top:8px;text-align:center}.right{padding:7px 6px 0}.save{padding:9px 19px;border-radius:8px;color:white;background:#c8212c;text-decoration:none;font-weight:bold}.save:hover{background:#ad1621}
.remark{margin-top:13px;font-size:14px;line-height:1.62;background:#edf5f5;color:#205657;border-radius:7px;padding:10px 13px}
ul{padding:0}li{list-style:none;display:grid;grid-template-columns:34px 1fr auto;align-items:center;gap:6px;padding:9px 0;border-top:1px solid #e5e7e9}li a{font-size:14px}
aside{display:grid;grid-template-columns:repeat(3,1fr);gap:25px;padding:12px 5px}aside strong{display:block;font-size:15px;margin-bottom:4px}footer{justify-content:flex-start;gap:20px;margin-top:14px;padding:12px 5px 0;border-top:1px solid #d7d9de;font-size:14px}
@media(max-width:760px){.plate,aside{grid-template-columns:1fr}.plate{padding:10px;gap:10px}.right{padding:7px 4px}aside{gap:11px}main{padding:19px 0}nav{margin-bottom:12px}button{padding:6px 9px;font-size:13px}.pick{gap:5px}.pick b{font-size:13px}.toolbar span,.setup{font-size:13px}h2{font-size:21px}img{max-height:none}.setup{padding:0;border-left:0}header{gap:7px}footer{gap:13px}}
</style></head><body><main>
<header><div><b>PA4-L / HTD-45H</b><h1>오른쪽 앞다리 출력 순서</h1><p>한 세트 @COUNT@판 · 출력 부품 @PARTS@개 · 각 1회</p></div>
<p class="setup">Creality K1 Max · 노즐 0.4 mm<br>300 × 300 mm · 배율 100%</p></header>
<nav aria-label="출력판 선택">@TABS@</nav>
<div class="toolbar"><div><button id="normal" aria-pressed="true">부품 배치</button><button id="over" aria-pressed="false">하향면 검토</button></div><span id="legend">그림을 누르면 크게 볼 수 있습니다.</span></div>
@PANELS@
<aside>
<div><strong>1　맞춤부터 확인</strong><p>벌림축을 먼저 출력합니다. 두 혼의 구멍과 커넥터 출구를 확인한 뒤 다음 판을 출력하세요. 시험에 쓴 부품은 다시 출력할 필요가 없습니다.</p></div>
<div><strong>2　3MF를 모델로 열기</strong><p>Creality Print에서 배치와 방향을 유지합니다. PLA의 시작값으로 0.20 mm 적층, 외벽 4줄, 상하 5층, 채움 25%를 제안합니다.</p></div>
<div><strong>3　초층과 지지대 확인</strong><p>모델만 포함한 파일입니다. 소재·베드를 지정하고 슬라이스 미리보기에서 첫 층, 관통구멍과 지지대를 확인하세요. 실물 검증 전입니다.</p></div>
</aside>
<footer><a href="README.md">출력 안내</a><a href="parts.csv">부품표</a><a href="catalog.json">형상 검사 기록</a></footer>
</main><script>
const picks=[...document.querySelectorAll('.pick')],plates=[...document.querySelectorAll('.plate')],normal=document.getElementById('normal'),over=document.getElementById('over');
function show(){
 const id=picks.some(b=>b.dataset.id===location.hash.slice(1))?location.hash.slice(1):picks[0].dataset.id;
 for(const b of picks)b.setAttribute('aria-pressed',String(b.dataset.id===id));
 for(const p of plates)p.hidden=p.id!==id;
}
for(const b of picks)b.onclick=()=>{history.replaceState(null,'','#'+b.dataset.id);show()};
function layer(on){
 normal.setAttribute('aria-pressed',String(!on));over.setAttribute('aria-pressed',String(on));
 for(const img of document.querySelectorAll('img')){img.src=img.parentElement.href=on?img.dataset.over:img.dataset.normal}
 document.getElementById('legend').textContent=on?'청록은 바닥 접촉면, 주황은 확인할 하향면입니다.':'그림을 누르면 크게 볼 수 있습니다.';
}
normal.onclick=()=>layer(false);over.onclick=()=>layer(true);window.addEventListener('hashchange',show);show();
</script></body></html>'''

