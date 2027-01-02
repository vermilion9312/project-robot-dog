"""Build the offline top-side placement inspector from the EasyEDA readback."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "exports" / "pcb"
MM = 0.0254
# Nominal package envelopes, in footprint-local axes. Pad geometry comes from PCB1.
BODIES = {"U1": (7, 7), "U2": (2.9, 1.6), "U3": (4.4, 9.7), "U4": (15.4, 7.5),
          "U5": (4, 4), "SW1": (3.9, 3), "Y1": (11.5, 4.8), "J11": (8.89, 3.43)}


def data():
    native = json.loads((ROOT / "automation/pcb/geometry.json").read_text(encoding="utf8"))
    silk = json.loads((OUT / "silk.json").read_text(encoding="utf8"))
    with (ROOT / "exports/main-bom.csv").open(encoding="utf-8-sig") as f:
        bom = {r["reference"]: r for r in csv.DictReader(f)}
    parts = {}
    for part in native["parts"]:
        ref = part["ref"]
        row = bom[ref]
        pads = []
        for pin in sorted(part["pads"], key=lambda p: int(p["num"])):
            kind, w, h, *_ = pin["shape"]
            pads.append(dict(num=str(pin["num"]), net=pin["net"] or "NC", kind=kind,
                             x=pin["x"] * MM, y=-pin["y"] * MM, a=-pin["rotation"],
                             w=w * MM, h=h * MM, hole=pin["hole"][1] * MM if pin["hole"] else 0))
        width, height = BODIES.get(ref, (1.6, .8))
        if ref.startswith("J") and ref != "J11":
            width, height = 2.5 * (len(pads) - 1) + 4.9, 4.9
        parts[ref] = dict(x=part["x"] * MM, y=-part["y"] * MM, a=-part["rotation"],
                          w=width, h=height, pads=pads, value=row["value"], mpn=row["mpn"],
                          dnp=row["populate"] == "DNP")
    if set(parts) != set(bom) or len(parts["J11"]["pads"]) != 14:
        raise ValueError("Refresh the native placement readback for the STDC14 revision.")
    return dict(parts=parts, silk=silk)


PAGE = r"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>RobotDog · 메인 보드 부품 배치</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f5f7;color:#18292f;font:14px/1.5 "Segoe UI","Malgun Gothic",sans-serif;word-break:keep-all}
main{max-width:1650px;margin:auto;padding:20px clamp(12px,3vw,48px)}header,.row,nav,footer{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header{margin-bottom:16px}h1,h2,p{margin:0}h1{font-size:clamp(21px,2vw,30px);letter-spacing:-.055em}h2{font-size:15px;letter-spacing:-.03em}
small,.sub,footer{font-size:12px;color:#596a72}.brand{font:bold 11px/1.5 Consolas,monospace;color:#007060;letter-spacing:.14em}
.state{color:#734919;background:#fff1d8;border:1px solid #f4daac;padding:4px 10px;font-weight:700;border-radius:6px}
.layout{display:grid;grid-template-columns:minmax(0,1fr) 342px;gap:16px;align-items:start}
section,aside{background:white;border:1px solid #d9e1e4;border-radius:14px;box-shadow:0 2px 5px #14293206;overflow:hidden}
nav,footer{padding:11px 15px}nav{border-bottom:1px solid #dee5e8}footer{border-top:1px solid #dee5e8}
button,select{font:inherit;color:inherit;background:white;border:1px solid #ced9dd;border-radius:7px;padding:6px 10px;cursor:pointer}
button:hover,select:hover{background:#f0f7f6;border-color:#6aa69c}button[aria-pressed=true]{background:#e0f5ef;border-color:#198370;color:#065d4f}
button:focus-visible,select:focus-visible,input:focus-visible{outline:3px solid #ce8310;outline-offset:2px}
button:disabled{opacity:.45;cursor:default}nav button{font-size:13px;min-width:32px}nav .row{gap:5px}
input{accent-color:#007664}label{display:flex;align-items:center;gap:3px;font-size:13px;cursor:pointer}
#canvas{display:grid;place-items:center;padding:14px;background:radial-gradient(#b5c6c9 0.7px,transparent 1px) 0 0/16px 16px,#e7edef}
svg{display:block;aspect-ratio:6/5;width:min(100%,max(570px,calc((100svh - 245px)*1.2)));box-shadow:0 6px 15px #102d2e2b;overflow:hidden;user-select:none}
svg.close{touch-action:none;cursor:grab}svg.drag{cursor:grabbing}#live{font:600 13px Consolas,"Malgun Gothic",monospace;color:#075a4d}
aside>div{padding:16px}aside>div+div{border-top:1px solid #dee5e8}#groups{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin-top:10px}
#groups button,.padrow{display:flex;align-items:center;justify-content:space-between;gap:6px;font-weight:600}#groups button:last-child{grid-column:1/-1}
#groups span,.padrow b{font:600 12px Consolas,monospace;color:#4d6c6b}#groups button{padding:9px;font-size:13px}
select{width:100%;margin:8px 0;font-size:13px}.pins{max-height:clamp(210px,calc(100svh - 530px),500px);overflow:auto;margin-top:10px;scrollbar-gutter:stable}
.padrow{width:100%;font:13px Consolas,monospace;border:none;border-top:1px solid #e9eef0;border-radius:0;text-align:left;justify-content:flex-start}
.padrow b{width:24px}.padrow small{margin-left:auto;font:12px "Malgun Gothic",sans-serif}.padrow.on{background:#ffedbc;color:#683b00}
#detail{overflow-wrap:anywhere}#detail strong{font-size:16px}.tag{font-weight:700;margin:8px 0 4px;color:#086756}
#coords{font:12px/1.65 Consolas,"Malgun Gothic",monospace;color:#526871}
.note{color:#526871;font-size:12px;line-height:1.75;margin-top:10px}.silk{fill:#fffdf4;font:bold 1px Consolas,"Courier New",monospace;text-anchor:middle;dominant-baseline:central}
.silk text[data-ref],.item,.pin{cursor:pointer}.selected .focus{stroke:#ffc658;fill:#ffce590c;stroke-width:.22}
.trace{display:none}.pin.on .trace,.item:hover .focus{display:inline;stroke:#ffdc76;stroke-width:.2;fill:#ffc65819;pointer-events:none}
#silkscreen text.hot{fill:#ffde7e;paint-order:stroke;stroke:#043633;stroke-width:.16}
@media(max-width:950px){.layout{grid-template-columns:1fr}aside{display:grid;grid-template-columns:1fr 1fr}aside>div+div{border-top:none;border-left:1px solid #dee5e8}svg{width:100%}.pins{max-height:345px}}
@media(max-width:620px){main{padding:12px}aside{display:block}aside>div+div{border-top:1px solid #dee5e8;border-left:none}#canvas{padding:6px}nav,footer{padding:9px;gap:7px}header{gap:8px}nav button{padding:6px}#groups{gap:5px}.sub{font-size:11px}.layout{gap:10px}}
</style></head><body><main>
<header><div><div class="brand">ROBOTDOG / MAIN PCB</div><h1>메인 보드 부품 배치</h1></div>
<div class="row"><span class="sub">90 × 75 mm　·　4층　·　상면 기준</span><span class="state">배선 전</span></div></header>
<div class="layout"><section>
<nav><div class="row"><label><input type="checkbox" id="showBody" checked>부품</label><label><input type="checkbox" id="showSilk" checked>실크</label></div>
<div class="row"><button id="minus" aria-label="축소">−</button><output id="zoom">100%</output><button id="plus" aria-label="확대">＋</button><button id="fit">전체 보기</button></div></nav>
<div id="canvas"><svg id="board" viewBox="0 0 90 75" role="img" aria-label="보드 상면. 위쪽이 머리, 아래쪽이 전원입니다. 핀 정보는 부품 목록에서도 확인할 수 있습니다.">
<defs><linearGradient id="mask" x2=".8" y2="1"><stop stop-color="#166854"/><stop offset="1" stop-color="#0b493f"/></linearGradient>
<linearGradient id="gold" x2=".4" y2="1"><stop stop-color="#ffecb0"/><stop offset="1" stop-color="#d7a655"/></linearGradient></defs>
<rect width="90" height="75" fill="url(#mask)" stroke="#093a32" stroke-width=".2"/>
<g id="hardware"></g><g id="silkscreen" class="silk"></g><g id="hits"></g>
</svg></div>
<footer><span id="live" aria-live="polite">핀을 가리키거나 선택하세요.</span><span>확대 후 드래그로 이동</span></footer>
</section><aside>
<div><div class="row"><h2>커넥터 찾기</h2><small>위쪽이 로봇 전방</small></div><div id="groups"></div>
<p class="note">다리마다 PWM과 피드백 단자를 한 쌍으로 표시합니다. 서보 구동 전원은 별도 배선입니다.</p></div>
<div><div class="row"><h2>부품과 핀</h2><button id="focus">선택 확대</button></div>
<select id="picker" aria-label="부품 선택"></select><div id="detail"></div><div id="coords"></div>
<div id="pins" class="pins"></div></div>
</aside></div>
<p class="note">좌상단 기준으로 오른쪽이 +X, 아래쪽이 +Y입니다. 패드 위치와 실크는 설계 데이터에서 가져왔습니다. 부품 외형은 크기와 방향을 확인하기 위한 근사치입니다. 이 화면은 배치 검토용입니다.</p>
</main><script>
'use strict';
const {parts,silk}=PAYLOAD;
const $=id=>document.getElementById(id),board=$('board'),hardware=$('hardware'),ss=$('silkscreen'),hits=$('hits');
const esc=x=>String(x).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const groups=[['왼쪽 앞 FL','J1','J5'],['오른쪽 앞 FR','J2','J6'],['왼쪽 뒤 RL','J3','J7'],['오른쪽 뒤 RR','J4','J8'],['헤드','J9'],['전원','J10'],['디버그 · STDC14','J11']];
const key=(r,n)=>r+'-'+Number(n), short=r=>{const p=parts[r];return (!p.value||p.value==='-'||p.value.startsWith('='))?p.mpn:p.value};
const xy=(x,y,a=0)=>`translate(${x} ${y}) rotate(${a})`;
const box=(w,h,rx,fill,extra='')=>`<rect x="${-w/2}" y="${-h/2}" width="${w}" height="${h}" rx="${rx}" fill="${fill}" ${extra}/>`;
const dot=(x,y,r,fill)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
function body(r,p){
 const {w,h,dnp}=p;
 if(dnp)return box(w,h,.08,'none','stroke="#e3e6da" stroke-dasharray=".27 .16" stroke-width=".075"');
 if(r==='J11')return box(w,h,.15,'#17272d');
 if(r.startsWith('J'))return `<g transform="translate(0 .65)">${box(w,h,.25,'#c7d9bd60','stroke="#e4efcf" stroke-width=".08"')}${box(w-.7,.28,.07,'#dae4c8','transform="translate(0 2.05)"')}</g>`;
 if(r==='Y1')return box(w,h,h/2,'#a8b9be')+box(w-.46,h-.46,h/2-.22,'#dfe6e9');
 if(r==='SW1')return box(w,h,.17,'#bcc7c4')+dot(0,0,1.13,'#364448')+dot(0,0,.87,'#16272c');
 if(r.startsWith('U'))return box(w,h,.16,'#1b2a2f')+box(w-.25,h-.25,.1,'#26373b');
 return box(w,h,.06,'#c6ccca')+box(w*.66,h,.04,r.startsWith('C')?'#d5a86c':r==='D1'?'#ffde7e':'#263339');
}
let art='',hit='';
for(const [r,p] of Object.entries(parts)){
 const tr=xy(p.x,p.y,p.a),offset=r.startsWith('J')&&r!=='J11' ? .65 : 0;
 let pads='';
 const pegs=r==='J11'?[-3.175,3.175].map(x=>dot(x,0,.51,'#e7edef')).join(''):'';
 for(const q of p.pads){
   const shape=box(q.w,q.h,q.kind==='RECT'?(r==='J11' ? .11 : 0):Math.min(q.w,q.h)/2,'url(#gold)');
   pads+=`<g transform="${xy(q.x,q.y,q.a)}">${shape}${q.hole?dot(0,0,q.hole/2,'#0b2325'):''}</g>`;
   const radius=r.startsWith('J')?(r==='J11' ? .6 : 1.12):Math.max(.22,Math.min(q.w,q.h)*.66);
   hit+=`<g class="pin" id="pin-${key(r,q.num)}" data-ref="${r}" data-pin="${q.num}" transform="${xy(q.x,q.y,q.a)}">
      ${box(Math.max(q.w,2*radius),Math.max(q.h,2*radius),.12,'transparent')}<circle class="trace" r="${Math.max(.65,radius+.16)}"/></g>`;
 }
 art+=`<g class="item" id="item-${r}" data-ref="${r}"><g transform="${tr}"><g transform="translate(0 ${offset})">${box(p.w+.68,p.h+.68,.3,'transparent','class="focus"')}</g>
 <g class="body">${body(r,p)}</g>${pegs}</g>${pads}</g>`;
}
for(const x of [10,80])for(const y of [5,70])art+=dot(x,y,1.69,'#092f2b')+dot(x,y,1.6,'#e7edef');
hardware.innerHTML=art;hits.innerHTML=hit;
ss.innerHTML=silk.lines.map(([x,y,u,v,w])=>`<line x1="${x}" y1="${y}" x2="${u}" y2="${v}" stroke="currentColor" color="#fffdf4" stroke-width="${w}" stroke-linecap="round"/>`).join('')+
 silk.labels.map(l=>`<text transform="${xy(l.x,l.y,-l.a)}" font-size="${l.h*1.28}" ${parts[l.ref]?'data-ref="'+l.ref+'"':''} ${l.pin!=null?'data-pin="'+esc(l.pin)+'"':''}>${esc(l.text)}</text>`).join('');
const refs=Object.keys(parts).sort((a,b)=>a.localeCompare(b,'en',{numeric:true}));
$('picker').innerHTML=refs.map(r=>`<option value="${r}">${r}　${esc(short(r))}${parts[r].dnp?' · 미실장':''}</option>`).join('');
$('groups').innerHTML=groups.map(([label,...ids],i)=>`<button data-index="${i}">${label}<span>${ids.join(' · ')}</span></button>`).join('');
const groupFor=r=>groups.findIndex(g=>g.slice(1).includes(r));
function meaning(r,n){
 const i=groupFor(r);
 if(i>=0&&i<4)return (r===groups[i][1]?['접지','벌림','허벅지','무릎']:['3.3 V','접지','벌림','허벅지','무릎'])[n-1];
 if(r==='J9')return ['5 V','접지','송신','수신','접지','미연결'][n-1];
 if(r==='J10')return ['5 V 입력','접지','전압 감지','전류 감지','고장 신호','접지'][n-1];
 return '';
}
let chosen=[],pinned=null,last=null;
function show(id){
 if(last===(id||pinned))return;
 last=id||pinned;
 document.querySelectorAll('.pin.on,.padrow.on').forEach(e=>e.classList.remove('on'));
 if(!last){$('live').textContent='핀을 가리키거나 선택하세요.';return}
 const [r,n]=last.split('-'),q=parts[r].pads.find(p=>Number(p.num)===Number(n));
 if(!q)return;
 $('pin-'+last)?.classList.add('on');$('row-'+last)?.classList.add('on');
 $('live').textContent=`${r} · ${q.num}　${q.net}　${meaning(r,+n)}　(${q.x.toFixed(2)}, ${q.y.toFixed(2)}) mm`;
}
function choose(r,pin=null){
 const i=groupFor(r),p=parts[r];
 chosen=i<0?[r]:groups[i].slice(1);
 document.querySelectorAll('#groups button').forEach((b,k)=>b.setAttribute('aria-pressed',k===i));
 for(const ref of refs)$('item-'+ref).classList.toggle('selected',chosen.includes(ref));
 ss.querySelectorAll('text[data-ref]').forEach(el=>el.classList.toggle('hot',chosen.includes(el.dataset.ref)));
 $('picker').value=r;
 $('detail').innerHTML=`<strong>${i<0?esc(p.mpn):groups[i][0]}</strong>${p.dnp?' · 미실장':''}`;
 $('coords').textContent=`${r}　X ${p.x.toFixed(2)}　Y ${p.y.toFixed(2)} mm　${Math.round(((360-p.a)%360+360)%360)%360}°`;
 $('pins').innerHTML=chosen.map(ref=>{
   const pair=chosen.length===2?(ref===chosen[0]?'PWM':'피드백'):'';
   return `<div class="tag">${ref}　${pair} <small>${esc(short(ref))}</small></div>`+
   parts[ref].pads.map(q=>{
     const id=key(ref,q.num),desc=meaning(ref,+q.num)||(q.net==='NC'?'미연결':'');
     return `<button class="padrow" id="row-${id}" data-id="${id}" aria-label="${ref} ${q.num}번 ${esc(q.net)} ${desc}"><b>${q.num}</b> ${esc(q.net)}<small>${desc}</small></button>`;
   }).join('');
 }).join('');
 $('pins').scrollTop=0;
 pinned=pin==null?null:key(r,pin);last='';show(null);
 if(pinned){const row=$('row-'+pinned);if(row)$('pins').scrollTop=row.offsetTop-$('pins').firstChild.offsetTop-55}
}
function point(e){return new DOMPoint(e.clientX,e.clientY).matrixTransform(board.getScreenCTM().inverse())}
let scale=1,left=0,topY=0,drag=null,moved=false;
function view(z,x,y){
 scale=Math.min(8,Math.max(1,z));
 const w=90/scale,h=75/scale;
 left=Math.max(0,Math.min(x,90-w));topY=Math.max(0,Math.min(y,75-h));
 board.setAttribute('viewBox',[left,topY,w,h].join(' '));board.classList.toggle('close',scale>1);
 $('zoom').textContent=Math.round(scale*100)+'%';$('minus').disabled=scale<=1;$('plus').disabled=scale>=8;
}
function enlarge(){
 const pins=chosen.flatMap(r=>parts[r].pads),xs=pins.map(q=>q.x),ys=pins.map(q=>q.y);
 const x=(Math.min(...xs)+Math.max(...xs))/2,y=(Math.min(...ys)+Math.max(...ys))/2;
 const z=Math.min(4,90/(Math.max(...xs)-Math.min(...xs)+18),75/(Math.max(...ys)-Math.min(...ys)+16));
 view(z,x-45/z,y-37.5/z);
}
function zoom(f){const z=Math.max(1,Math.min(8,scale*f));view(z,left+45/scale-45/z,topY+37.5/scale-37.5/z)}
$('plus').onclick=()=>zoom(1.4);$('minus').onclick=()=>zoom(1/1.4);$('fit').onclick=()=>view(1,0,0);$('focus').onclick=enlarge;
$('showSilk').onchange=e=>ss.style.display=e.target.checked?'':'none';
$('showBody').onchange=e=>hardware.querySelectorAll('.body').forEach(b=>b.style.display=e.target.checked?'':'none');
$('picker').onchange=e=>{choose(e.target.value);if(scale>1)enlarge()};
$('groups').onclick=e=>{const b=e.target.closest('button');if(b){choose(groups[+b.dataset.index][1]);enlarge()}};
for(const event of ['pointerover','focusin'])$('pins').addEventListener(event,e=>show(e.target.closest('button')?.dataset.id));
$('pins').onpointerleave=$('pins').onfocusout=()=>show(null);
$('pins').onclick=e=>{const b=e.target.closest('button');if(!b)return;pinned=b.dataset.id;show(null);if(scale>1)enlarge()};
board.onpointerover=e=>{const d=e.target.closest('[data-pin]')?.dataset;if(!drag)show(d?.ref?key(d.ref,d.pin):null)};
board.onpointerleave=()=>show(null);
board.onpointerdown=e=>{moved=false;if(scale>1&&e.button===0)drag={start:point(e),id:e.pointerId}};
board.onpointermove=e=>{
 if(!drag||e.pointerId!==drag.id)return;
 const pt=point(e),dx=drag.start.x-pt.x,dy=drag.start.y-pt.y;
 if(!moved&&Math.hypot(dx,dy)<.35/scale)return;
 moved=true;board.setPointerCapture(drag.id);board.classList.add('drag');view(scale,left+dx,topY+dy);
};
board.onpointerup=board.onpointercancel=()=>{drag=null;board.classList.remove('drag')};
board.onclick=e=>{
 if(moved)return;
 const d=e.target.closest('[data-ref]')?.dataset;
 if(d&&parts[d.ref])choose(d.ref,d.pin);
};
view(1,0,0);choose('J9');
</script></body></html>"""


if __name__ == "__main__":
    payload = json.dumps(data(), ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    (OUT / "placement.html").write_text(PAGE.replace("PAYLOAD", payload), encoding="utf8",newline='\n')
