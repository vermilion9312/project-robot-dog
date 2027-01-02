"""Generate an offline assembly and outer-copper inspector from PCB1 and the DXF."""
import json
import math

from board_dxf import holes, outline
from direct_schematic import AXES, LEGS, servos
from integrate import MM, ROOT, read as read_project
from pack_connector import board_pads

OUT = ROOT / "exports" / "pcb"
BODY = {"U1": (7, 7), "U2": (2.9, 1.6), "U3": (4.4, 9.7), "U4": (15.4, 7.5),
        "U5": (4, 4), "U10": (4.4, 7.8), "U11": (2.9, 1.6),
        "SW1": (3.9, 3), "Y1": (11.5, 4.8), "J11": (8.89, 3.43)}
PASSIVES = {"0402": (1, .5), "0603": (1.6, .8), "0805": (2, 1.25),
            "1206": (3.2, 1.6), "1210": (3.2, 2.5), "2512": (6.35, 3.2)}


def read(name):
    return json.loads((OUT / name).read_text(encoding="utf-8-sig"))


def case(ref, part):
    if ref in BODY:
        return BODY[ref]
    if ref.startswith("J"):
        return part["w"], part["h"]
    pkg = part["pkg"]
    if ref[0] in "CR":
        for code, size in PASSIVES.items():
            if code in pkg:
                return size
    if "SOT23" in pkg or "SOT-23" in pkg:
        return 2.9, 1.6
    if "SOD123" in pkg:
        return 2.7, 1.6
    if pkg.startswith("RPA"):
        return 3, 3
    if pkg.startswith("TDSON"):
        return 5, 6
    w, h = part["w"], part["h"]
    if ref.startswith("L"):
        return min(7.5, w), min(7.5, h)
    return w*.83, h*.76


def routing(source):
    """Group native outer tracks, solid copper and through vias by net and side."""
    nets = {}
    for header, obj in read_project(source)[-1]:
        kind = header["type"]
        if kind not in ("LINE", "FILL", "VIA") or not obj.get("netName"):
            continue
        if kind != "VIA" and obj["layerId"] not in (1, 2):
            continue
        net = nets.setdefault(obj["netName"], {"top": [], "bottom": [], "vias": []})
        if kind == "VIA":
            net["vias"].append([obj["centerX"], -obj["centerY"],
                                obj["viaDiameter"], obj["holeDiameter"]])
            continue
        layer = net["top" if obj["layerId"] == 1 else "bottom"]
        if kind == "LINE":
            layer.append([obj["width"], obj["startX"], -obj["startY"],
                          obj["endX"], -obj["endY"]])
        else:
            # This board uses closed, straight-edged FILL polygons. Keep their
            # outline width. Rebuilt global POUR objects are intentionally hidden.
            path, = obj["path"]
            if obj["fillStyle"] != "SOLID" or path[2] != "L":
                raise ValueError("Expected solid polygon in " + header["id"])
            coords = path[:2] + path[3:]
            if len(coords) < 6 or len(coords) % 2 or any(isinstance(v, str) for v in coords):
                raise ValueError("Unsupported polygon in " + header["id"])
            layer.append([obj["width"], *[(-v if i % 2 else v) for i, v in enumerate(coords)]])
    if not nets:
        raise ValueError("PCB1 has no routed copper")
    # Convert EasyEDA mils to mm only after converting to the top-view Y axis.
    for net in nets.values():
        for entries in net.values():
            for record in entries:
                record[:] = [round(v * MM, 6) for v in record]
    return nets


def data(source=ROOT / "RobotDog_Main" / "pcb" / "PCB1.epcb2"):
    catalog = {p["ref"]: p for p in read("parts.json")}
    parts = {}
    for item in read("geometry.json")["parts"]:
        ref = item["ref"]
        p = catalog[ref]
        pins = []
        for q in item["pads"]:
            polygon = []
            if q["shape"][0] == "POLYGON":
                # EasyEDA returns absolute, already rotated coordinates for the VIN fingers.
                path = [v for v in q["shape"][1] if v != "L"]
                polygon = [[(x-q["x"])*MM, (q["y"]-y)*MM]
                           for x, y in zip(path[::2], path[1::2])]
                w = h = 0
                kind = "POLYGON"
            else:
                kind, width, height, *_ = q["shape"]
                w, h = width*MM, height*MM
            pins.append(dict(n=str(q["num"]), net=q["net"] or "NC",
                             x=q["x"]*MM, y=-q["y"]*MM, a=0 if polygon else -q["rotation"],
                             w=w, h=h, kind=kind, poly=polygon,
                             hole=q["hole"][1]*MM if q.get("hole") and q["layer"] == 12 else 0))
        pins.sort(key=lambda q: int(q['n']) if q['n'].isdigit() else 10000)
        w, h = case(ref, p)
        parts[ref] = dict(x=item["x"]*MM, y=-item["y"]*MM, a=-item["rotation"],
                          w=w, h=h, ew=p["w"], eh=p["h"], z=p.get("z"),
                          section=p["section"], pkg=p["pkg"], mpn=p["mpn"],
                          value=p["value"], dnp=p.get("populate") == "DNP" or p.get("dnp", False), pins=pins)
    if set(parts) != set(catalog):
        raise ValueError("Placement inspector needs the current PCB1 and part list")
    # Verify the on-screen orientation against the actual plated holes, not the BOM.
    def check_pad(ref, number, net, x, y, shape):
        q = parts[ref]["pins"][int(number)-1]
        if ((q["n"], q["net"], q["kind"]) != (str(number), net, shape)
                or max(abs(q["x"]-x), abs(q["y"]-y)) > .01):
            raise ValueError(f"Unexpected {ref} pin {number} in exported geometry")

    for pad in board_pads():
        check_pad("J20", *pad)
    jumper = parts["JP1"]
    angle = math.radians(jumper["a"])
    if len(jumper["pins"]) != 2 or jumper["dnp"]:
        raise ValueError("JP1 must be a fitted 2-pin header")
    for i, net in enumerate(("BOOT0", "MAIN_3V3")):
        dx = 1.27 if i else -1.27
        check_pad("JP1", i+1, net, jumper["x"]+dx*math.cos(angle), jumper["y"]+dx*math.sin(angle),
                  "ELLIPSE" if i else "RECT")
        q = jumper["pins"][i]
        if max(abs(q["w"]-1.8), abs(q["h"]-1.8), abs(q["hole"]-1.10)) > .01:
            raise ValueError(f"Unexpected JP1 land or hole on pin {i+1}")
    for port in servos:
        ref = port["ref"]
        p = parts[ref]
        sign = 1 if port["value"].split()[0].endswith("L") else -1
        for j, net in enumerate(port["nets"]):
            check_pad(ref, j+1, net, p["x"], p["y"]+sign*(2.5*j-3.75),
                      "ELLIPSE" if j else "RECT")
    by_axis = {port["value"]: port["ref"] for port in servos}
    motors = {leg: [by_axis[leg+" "+axis] for axis in AXES] for leg in LEGS}
    return dict(parts=parts, silk=read("silk.json"), holes=holes, outline=outline,
                motors=motors, routes=routing(source))


PAGE = r"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>RobotDog v0.9.6 · 통합 기판 배치와 배선</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#edf2f3;color:#172f37;font:14px/1.5 "Segoe UI","Malgun Gothic",sans-serif;word-break:keep-all}
main{max-width:1800px;margin:auto;padding:16px clamp(12px,2.2vw,40px)}
header,.row,nav,footer{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
header{margin-bottom:13px}h1,h2,p{margin:0}h1{font-size:clamp(21px,2vw,29px);letter-spacing:-.055em}h2{font-size:15px;letter-spacing:-.02em}
small,footer,.sub,.note{font-size:12px;color:#526873}.brand{font:bold 11px/1.5 Consolas,monospace;color:#007060;letter-spacing:.12em}
.state{color:#065d4f;background:#e0f5ef;border:1px solid #99cebf;padding:4px 10px;font-weight:700;border-radius:6px}
.layout{display:grid;grid-template-columns:240px minmax(0,1fr) 320px;gap:14px;align-items:start}
section,aside{background:white;border:1px solid #d6e1e3;border-radius:14px;box-shadow:0 2px 6px #14293207;overflow:hidden}
aside{padding:16px}nav,footer{padding:10px 13px}nav{border-bottom:1px solid #dee5e8}footer{border-top:1px solid #dee5e8}
button,select{font:inherit;color:inherit;background:white;border:1px solid #ced9dd;border-radius:7px;padding:6px 9px;cursor:pointer}
button:hover,select:hover{background:#f0f7f6;border-color:#6aa69c}
button[aria-pressed=true]{background:#e0f5ef;border-color:#198370;color:#065d4f}
button:focus-visible,select:focus-visible,input:focus-visible{outline:3px solid #ce8310;outline-offset:2px}
button:disabled{opacity:.45;cursor:default}nav button{font-size:13px;min-width:30px}nav .row{gap:6px}
input{accent-color:#007664;margin:0}label{display:flex;align-items:center;gap:4px;font-size:13px;cursor:pointer}
#canvas{background:radial-gradient(#b5c6c9 .65px,transparent 1px) 0 0/15px 15px,#e5edef}
svg{display:block;width:100%;height:max(490px,calc(100svh - 275px));overflow:hidden;user-select:none}
svg.close{touch-action:none;cursor:grab}svg.drag{cursor:grabbing}
#live{font:600 12px/1.5 Consolas,"Malgun Gothic",monospace;color:#075a4d}
#groups{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:5px;margin-top:10px}
#groups button{display:flex;flex-direction:column;text-align:left;font-size:13px;font-weight:600;padding:6px 7px}
#groups button span,.padrow b{font:600 12px Consolas,monospace;color:#4d6c6b}
#groups .caption{grid-column:1/-1;color:#4e706b;font-weight:600;font-size:12px;margin-top:8px}
select{width:100%;margin:12px 0;font-size:13px}
#pins{max-height:max(270px,calc(100svh - 382px));overflow:auto;margin-top:10px;scrollbar-gutter:stable}
.padrow{display:flex;width:100%;align-items:center;font:13px Consolas,monospace;border:none;border-top:1px solid #e9eef0;border-radius:0;text-align:left;gap:5px;padding:7px 4px;overflow-wrap:anywhere}
.padrow b{min-width:19px}.padrow small{margin-left:auto;font:12px "Malgun Gothic",sans-serif}.padrow.on{background:#ffedbc;color:#683b00}
#detail,.tag{overflow-wrap:anywhere}#detail strong{font-size:16px}.tag{font-weight:700;margin:9px 0 4px;color:#086756}
#coords{font:12px/1.75 Consolas,"Malgun Gothic",monospace;color:#526871;margin-top:6px}
.note{line-height:1.75;margin-top:12px}.silk{fill:#fffdf4;font:bold 1px Consolas,"Courier New",monospace;text-anchor:middle;dominant-baseline:central}
.silk [data-ref],.item,.pin{cursor:pointer}.selected .focus{stroke:#ffce52;fill:#ffce5914;stroke-width:.23}
.pin.on>*,.item:hover .focus{stroke:#fff084;stroke-width:.25;fill:#ffc65844}
.pin.peer>*{stroke:#64edff;stroke-width:.18;fill:#71e6ff40}
.silk path.hot{stroke:#ffdf6a}.silk text.hot{fill:#ffde7e;paint-order:stroke;stroke:#043633;stroke-width:.15}
.layers{padding-block:7px}.layers label{font-weight:600;gap:6px}.layers label:before{content:"";width:14px;height:5px;border-radius:2px;background:#dc8827}
.layers label[for=showBottom]:before{background:#1489c6}#netPicker{width:auto;flex:1;min-width:140px;max-width:260px;margin:0}
#routes,#highlight{stroke-linejoin:round;stroke-linecap:round}#routes{cursor:pointer}
.top{color:#ffb355}.bottom{color:#6ad5ff}.vias{color:#e6d598}
#routes .top{opacity:.74}#routes .bottom{opacity:.72}
#highlight .top{color:#ffd15f}#highlight .bottom{color:#77eaff}#highlight .vias{color:white}
.noTop .top,.noBottom .bottom,.noTop.noBottom .vias,.noBody .body{display:none}
.noBody .focus{pointer-events:none}.tracing #routes{opacity:.18}.tracing .body,.tracing .silk{opacity:.38}
.padrow.peer{background:#dcf5fc}a{color:#006c60}
@media(max-width:1140px){.layout{grid-template-columns:208px minmax(0,1fr) 277px;gap:9px}aside{padding:11px}nav,footer{padding:8px}}
@media(max-width:920px){.layout{grid-template-columns:minmax(0,1fr) 269px}.guide{grid-row:1/-1;grid-column:1}#info{grid-column:2}#pins{max-height:300px}section{grid-row:1;grid-column:1}.guide{grid-row:2}#groups{grid-template-columns:repeat(4,minmax(0,1fr))}svg{height:72svh}}
@media(max-width:660px){.layout{display:flex;flex-direction:column}.layout>*{width:100%}main{padding:11px}#groups{grid-template-columns:repeat(3,minmax(0,1fr))}svg{height:68svh}.sub{font-size:11px}nav button{padding:5px}#info{order:3}section{order:1}.guide{order:2}}
</style></head><body><main>
<header><div><div class="brand">ROBOTDOG　/　PA4-L MG125-J</div><h1>통합 기판 배치와 배선</h1></div>
<div class="row"><span class="sub" id="status"></span><span class="state">v0.9.6 · 배선 검토본</span></div></header>
<div class="layout">
<aside class="guide"><h2>영역별 확대</h2><div id="groups"></div>
<p class="note">위쪽이 머리입니다. 다리마다 앞에서 뒤로 벌림(HAA), 엉덩관절 굽힘(HFE), 무릎 굽힘(KFE) 순서입니다.</p>
<p class="note">MG996R 4선 개조형은 Molex 5267 단자에 연결합니다. 1번 접지는 왼쪽 단자에서는 위쪽, 오른쪽 단자에서는 아래쪽입니다.</p>
<p class="note">상면과 하면 배선을 모두 부품면에서 본 방향으로 표시합니다. L2 접지면, L3 전원면과 외층의 GND 보강면은 생략했습니다.</p>
<p class="note">DXF 표시를 켜면 M3 체결 여유 Ø8, 기둥 통과홀 Ø13, 배터리 아래 저상 구역이 보입니다. 저상 구역의 권장 부품 높이는 6.5 mm 이하입니다.</p></aside>
<section>
<nav><div class="row"><label><input type="checkbox" id="showBody" checked>부품</label><label><input type="checkbox" id="showSilk" checked>실크</label><label><input type="checkbox" id="showDxf">DXF</label></div>
<div class="row"><button id="minus" aria-label="축소">−</button><output id="zoom">100%</output><button id="plus" aria-label="확대">＋</button><button id="fit">전체 보기</button></div></nav>
<nav class="layers" aria-label="외층 배선 보기">
<label for="showTop"><input type="checkbox" id="showTop" checked>L1 상면</label>
<label for="showBottom"><input type="checkbox" id="showBottom" checked>L4 하면</label>
<select id="netPicker" aria-label="배선 강조"></select></nav>
<div id="canvas"><svg id="board" viewBox="0 0 90 168" role="img" aria-label="통합 기판 부품과 외층 배선. 전방이 위쪽, 배터리가 아래쪽입니다.">
<defs><linearGradient id="mask" x2=".8" y2="1"><stop stop-color="#176c57"/><stop offset="1" stop-color="#0a483f"/></linearGradient>
<linearGradient id="gold" x2=".4" y2="1"><stop stop-color="#ffecb0"/><stop offset="1" stop-color="#d7a655"/></linearGradient>
<clipPath id="edge"><path id="clip"/></clipPath></defs>
<path id="outline" fill="url(#mask)" fill-rule="evenodd" stroke="#093a32" stroke-width=".18"/>
<g id="routes" clip-path="url(#edge)"></g>
<g id="highlight" pointer-events="none" clip-path="url(#edge)"></g><g id="hardware"></g>
<g id="silkscreen" class="silk"></g><g id="limits" pointer-events="none" style="display:none"></g><g id="hits"></g>
</svg></div>
<footer><span id="live" aria-live="polite"></span><span>확대 후 드래그로 이동</span></footer>
</section>
<aside id="info">
<div class="row"><h2>부품과 핀</h2><button id="focus">선택 확대</button></div>
<select id="picker" aria-label="부품 선택"></select><div id="detail"></div><div id="coords"></div>
<div id="pins"></div><p class="note">핀이나 배선을 선택하면 같은 신호의 패드와 배선, 비아가 함께 강조됩니다. 두 층을 모두 끄면 부품 배치만 볼 수 있습니다.</p>
<p class="note"><a href="placement.png">부품 배치도 PNG</a></p></aside>
</div>
<p class="note">후단 중앙을 원점으로 하는 DXF 좌표는 전방이 +X, 로봇 왼쪽이 +Y입니다. 화면 좌표는 왼쪽 위 기준 오른쪽과 아래가 양수입니다. 패드와 실크는 설계 데이터이며 부품 외형은 근사치입니다. 체결과 커넥터 간섭은 실물 확인이 필요합니다.</p>
</main><script>
'use strict';
const {parts,silk,holes,outline,motors,routes}=PAYLOAD;
const $=id=>document.getElementById(id),board=$('board'),ss=$('silkscreen');
const esc=x=>String(x).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const key=(r,n)=>r+'-'+(Number(n)||n);
const short=r=>parts[r].value||parts[r].mpn;
const refs=Object.keys(parts).sort((a,b)=>a.localeCompare(b,'en',{numeric:true}));
$('status').textContent='168 × 90 mm　·　4층　·　부품 '+refs.length+'개';
const xy=(x,y,a=0)=>'translate('+x+' '+y+') rotate('+a+')';
const rect=(w,h,rx,fill,extra='')=>'<rect x="'+(-w/2)+'" y="'+(-h/2)+'" width="'+w+'" height="'+h+'" rx="'+rx+'" fill="'+fill+'" '+extra+'/>';
const dot=(x,y,r,fill)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+fill+'"/>';
function body(r,p){
 const {w,h,dnp}=p;
 if(dnp)return rect(w,h,.08,'none','stroke="#e3e6da" stroke-dasharray=".27 .16" stroke-width=".075"');
 if(r==='JP1')return [-1.27,1.27].map(x=>
   '<path transform="'+xy(x,0)+'" fill="#1a262e" stroke="#637a80" stroke-width=".06" d="M-.92 -1.27H.92L1.27 -.92V.92L.92 1.27H-.92L-1.27 .92V-.92Z"/>').join('');
 if(r==='J11')return rect(w,h,.15,'#17272d');
 if(r==='J20'){
   // In the footprint frame, +X is the chamfered GND end.
   const a=w/2,b=h/2,c=1.45;
   return '<path d="M'+(-a)+' '+(-b)+'H'+(a-c)+'l'+c+' '+c+'V'+(b-c)+'l-'+c+' '+c+'H'+(-a)+'Z" fill="#efa713cc" stroke="#ffe383" stroke-width=".17"/>';
 }
 if(p.pkg.startsWith('5267-')){
   const a=w/2,one=a-2.45;
   return '<path d="M'+(-a)+' -1.8H'+(a-.75)+'l.75 .75V3.1H'+(-a)+'Z" fill="#c7d9bd60" stroke="#e4efcf" stroke-width=".08"/>'+
     rect(w-1,.28,.07,'#dae4c8','transform="translate(0 2.7)"')+
     '<path d="M'+one+' 1.22l.46 .88h-.92Z" fill="#fffadc"/>';
 }
 if(r==='Y1')return rect(w,h,h/2,'#a8b9be')+rect(w-.46,h-.46,h/2-.22,'#dfe6e9');
 if(r==='SW1')return rect(w,h,.17,'#bcc7c4')+dot(0,0,1.13,'#364448')+dot(0,0,.87,'#16272c');
 if(r.startsWith('U')||r.startsWith('Q'))return rect(w,h,.16,'#18282e')+rect(w-.25,h-.25,.1,'#293b40');
 if(r.startsWith('L'))return rect(w,h,.52,'#354148')+rect(w-.65,h-.65,.35,'#57676c');
 return rect(w,h,.06,'#c6ccca')+rect(w*.66,h,.04,r.startsWith('C')?'#d5a86c':r==='D1'?'#ffde7e':'#263339');
}
const edge='M'+outline.map(q=>q.join(' ')).join(' L')+'Z';
$('clip').setAttribute('d',edge);
$('outline').setAttribute('d',edge+holes.map(([x,y,d])=>' M'+(x-d/2)+' '+y+' a'+d/2+' '+d/2+' 0 1 1 '+d+' 0 a'+d/2+' '+d/2+' 0 1 1 '+(-d)+' 0 Z').join(''));
$('limits').innerHTML='<g clip-path="url(#edge)"><rect x="0" y="79" width="90" height="89" fill="#fdd0671f"/><path d="M0 73H90M0 79H90" stroke="#fce67c" stroke-width=".24" stroke-dasharray="1 .7"/></g>'+
 holes.map(([x,y,d])=>'<circle cx="'+x+'" cy="'+y+'" r="'+(d<5?4:d/2)+'" fill="none" stroke="#96ffdd" stroke-width=".23" stroke-dasharray="1 .5"/>').join('');
let art='',hit='';
const peers=new Map();
for(const [r,p] of Object.entries(parts)){
 const tr=xy(p.x,p.y,p.a),offset=p.pkg.startsWith('5267-') ? .65 : 0;
 let pads='';
 if(r==='Q20'){
   // Shared exposed bus areas joining the individually numbered lands.
   pads+='<g transform="'+tr+'"><path fill="url(#gold)" d="M-2.305 2.27H.885V2.775H-2.305Z M-2.205 -2.525H2.205V1.13H-2.205Z"/></g>';
 }
 const pegs=r==='J11'?[-3.175,3.175].map(x=>dot(x,0,.51,'#e7edef')).join(''):'';
 for(const q of p.pins){
   const id=key(r,q.n),rad=q.kind==='RECT'?(r==='J11' ? .11 : 0):Math.min(q.w,q.h)/2;
   const trans=xy(q.x,q.y,q.a);
   const shape=(margin,color)=>q.poly.length?'<polygon points="'+q.poly.map(a=>a.join(',')).join(' ')+'" fill="'+color+'"/>':rect(q.w+margin,q.h+margin,rad,color);
   const surface=r==='U5'&&q.n==='25'?'#135348':'url(#gold)';
   pads+='<g transform="'+trans+'">'+shape(0,surface)+(q.hole?dot(0,0,q.hole/2,'#113130'):'')+'</g>';
   if(r==='JP1')pads+='<g class="body" transform="'+trans+'">'+rect(.64,.64,.03,'#ffe18d')+'</g>';
   if(r==='J20'){
     const plus=q.net==='VBAT_RAW';
     pads+='<path class="body" transform="'+xy(q.x,q.y)+'" d="M-1.3 0H1.3'+(plus?'M0 -1.3V1.3':'')+'" stroke="'+(plus?'#ff8674':'#8ce8ff')+'" stroke-width=".52" stroke-linecap="round"/>';
   }
   hit+='<g class="pin" id="pin-'+id+'" data-ref="'+r+'" data-pin="'+q.n+'" transform="'+trans+'">'+shape(.12,'transparent')+'</g>';
   if(q.net!=='NC'){
     if(!peers.has(q.net))peers.set(q.net,[]);
     peers.get(q.net).push(id);
   }
 }
 art+='<g class="item" id="item-'+r+'" data-ref="'+r+'"><g transform="'+tr+'"><g transform="translate(0 '+offset+')">'+rect(p.ew+.42,p.eh+.42,.26,'transparent','class="focus"')+'</g><g class="body">'+body(r,p)+'</g>'+pegs+'</g>'+pads+'</g>';
}
$('hardware').innerHTML=art;$('hits').innerHTML=hit;
const sides=['bottom','top','vias'];
const netNames=Object.keys(routes).sort((a,b)=>a.localeCompare(b,'en',{numeric:true}));
const netPicker=$('netPicker');
netPicker.add(new Option('배선 강조 없음',''));
for(const name of netNames)netPicker.add(new Option(name,name));
function copper(side,row){
 if(side==='vias'){
   const [x,y,d,h]=row;
   return dot(x,y,d/2,'currentColor')+dot(x,y,h/2,'#0b3033');
 }
 const [width,...coords]=row, filled=coords.length>4;
 return '<path d="M'+coords.join(' ')+(filled?' Z':'')+'" stroke="currentColor" stroke-width="'+width+
        '" fill="'+(filled?'currentColor':'none')+'"/>';
}
// Reuse the native paths below the pads to keep plated holes visible.
$('routes').innerHTML=sides.map(side=>'<g class="'+side+'">'+netNames.map((name,i)=>{
 const records=routes[name][side];
 return records.length?'<g data-net="'+esc(name)+'" id="'+side+i+'">'+
        records.map(row=>copper(side,row)).join('')+'</g>':'';
}).join('')+'</g>').join('');
function highlight(name){
 const i=netNames.indexOf(name),active=i<0?[]:sides.filter(side=>routes[name][side].length&&
    (side==='vias'?$('showTop').checked||$('showBottom').checked:side==='top'?$('showTop').checked:$('showBottom').checked));
 board.classList.toggle('tracing',!!active.length);
 $('highlight').innerHTML=active.map(side=>'<use class="'+side+'" href="#'+side+i+'"/>').join('');
}
// Draw the same strokes EasyEDA plotted, including package outlines and pin-one marks.
if (silk.outlines) {
 const path=(d,w,attrs='',name='')=>'<path d="'+d+'" stroke-width="'+w+'" '+attrs+'>'+(name?'<title>'+esc(name)+'</title>':'')+'</path>';
 ss.innerHTML='<g fill="none" stroke="#fffdf4" stroke-linecap="round" stroke-linejoin="round">'+
   silk.outlines.map(([w,d])=>path(d,w)).join('')+
   silk.labels.map(l=>path(l.path,l.stroke,(parts[l.ref]?'data-ref="'+l.ref+'"':'')+
      (l.pin!=null?' data-pin="'+l.pin+'"':''),l.text)).join('')+'</g>';
} else ss.innerHTML=(silk.lines||[]).map(([x,y,u,v,w])=>'<line x1="'+x+'" y1="'+y+'" x2="'+u+'" y2="'+v+'" stroke="#fffdf4" stroke-width="'+w+'" stroke-linecap="round"/>').join('')+
 silk.labels.map(l=>'<text transform="'+xy(l.x,l.y,-l.a)+'" font-size="'+l.h*.94+'" '+(parts[l.ref]?'data-ref="'+l.ref+'"':'')+' '+(l.pin!=null?'data-pin="'+esc(l.pin)+'"':'')+'>'+esc(l.text)+'</text>').join('');

const groups=[];
function group(category,name,tag,ids,focus=ids){
 const list=ids.filter(r=>parts[r]); if(list.length)groups.push({category,name,tag,ids:list,focus:focus.filter(r=>parts[r])});
}
const section=name=>refs.filter(r=>parts[r].section===name);
const legs={FL:'왼쪽 앞',FR:'오른쪽 앞',RL:'왼쪽 뒤',RR:'오른쪽 뒤'};
const joints={HAA:'벌림',HFE:'엉덩관절 굽힘',KFE:'무릎 굽힘'};
function portName(r){
 if(r==='JP1')return '부팅 점퍼';
 if(r==='J20')return '3S 배터리';
 if(parts[r].section!=='SERVO')return '';
 const [leg,axis]=parts[r].value.split(' ');
 return legs[leg]+' '+joints[axis];
}
for(const [leg,ids] of Object.entries(motors))
 group('다리별 서보 · MG996R',legs[leg]+' '+leg,ids.join(' '),ids);
group('입력과 전압 변환','3S 배터리','J20 · XT60',['J20']);
group('입력과 전압 변환','입력 보호','U20 · U21',['U20','U21','Q20'],section('INPUT').filter(r=>r!=='J20'));
group('입력과 전압 변환','전압·전류 측정','U23 · U24',['U23','U24'],section('SENSE'));
group('입력과 전압 변환','로직 5 V','U25',['U25','L5'],section('LOGIC'));
Object.keys(motors).forEach((leg,i)=>{
 const u='U'+(26+i),f='F'+(1+i);
 group('입력과 전압 변환',leg+' 6 V',u+' · '+f,[f,u,'L'+(1+i)],section(leg));
});
group('헤드와 제어','헤드 회로','U10 · U11',['U10','U11'],section('HEAD').filter(r=>!r.startsWith('J')));
group('헤드와 제어','카메라','J9',['J9']);
group('헤드와 제어','OLED','J12 · J13',['J12','J13']);
group('헤드와 제어','거리 센서','J14–J16',['J14','J15','J16']);
group('헤드와 제어','제어 MCU','U1',['U1']);
group('헤드와 제어','디버그','J11',['J11']);
group('헤드와 제어','부팅 점퍼','JP1 · BOOT0',['JP1']);
group('헤드와 제어','리셋','SW1',['SW1']);
group('헤드와 제어','서보 PWM','U3',['U3']);
group('헤드와 제어','위치 피드백','U4 · 분압기',['U4'],['U4',...section('FEEDBACK')]);
$('groups').innerHTML=groups.map((g,i)=>(groups[i-1]?.category===g.category?'':'<div class="caption">'+g.category+'</div>')+
 '<button data-index="'+i+'">'+g.name+'<span>'+g.tag+'</span></button>').join('');
$('picker').innerHTML=refs.map(r=>'<option value="'+r+'">'+r+'　'+esc(short(r))+(parts[r].dnp?' · 미실장':'')+'</option>').join('');
function meaning(r,n){
 if(r==='U5'&&n===25)return '접지 차폐 · 마스크로 덮음 · 납땜 금지';
 if(r==='Q20')return n===4?'게이트':n<4?'소스 공통 접점':'드레인 공통 접점';
 const i=Number(r.slice(1)),j=n-1;
 if(!r.startsWith('J'))return '';
 if(r==='JP1')return ['부팅 모드 선택','3.3 V'][j];
 if(parts[r].section==='SERVO')return ['접지','서보 +6 V','PWM 제어','위치 피드백'][j];
 if(i===9)return ['XIAO 전원','접지','D7로 송신','D6에서 수신','D4 데이터','D5 클럭'][j];
 if(i===11)return ['예약','예약','전압 기준','디버그 데이터','접지','디버그 클럭','접지','트레이스','미연결','미연결','미연결','리셋','MCU 수신','MCU 송신'][j];
 if(i===12||i===13)return ['접지','3.3 V','클럭','데이터'][j];
 if(i>=14&&i<=16)return ['3.3 V','접지','클럭','데이터','GPIO1 비움','XSHUT 비움'][j];
 if(i===20)return j?'배터리 − (접지)':'배터리 +';
 return '';
}
let chosen=[],focus=[],pinned=null,last='';
function signal(id){
 if(!id)return '';
 if(id.startsWith('@'))return id.slice(1);
 const [r]=id.split('-');
 return parts[r]?.pins.find(q=>key(r,q.n)===id)?.net||'';
}
function pin(id){
 pinned=id;
 const name=signal(id);
 netPicker.value=routes[name]?name:'';
 last='';show(null);
}
function show(id){
 const dst=id||pinned;
 if(last===dst)return;
 last=dst;
 document.querySelectorAll('.pin.on,.pin.peer,.padrow.on,.padrow.peer').forEach(el=>el.classList.remove('on','peer'));
 const name=signal(dst);
 highlight(name);
 $('live').textContent='핀이나 배선을 선택해 신호를 확인하세요.';
 if(!dst)return;
 for(const peer of peers.get(name)||[])if(peer!==dst){
   $('pin-'+peer)?.classList.add('peer');
   $('row-'+peer)?.classList.add('peer');
 }
 if(dst.startsWith('@')){
   const net=routes[name];
   $('live').textContent=name+'　·　패드 '+(peers.get(name)?.length||0)+'개　·　비아 '+net.vias.length+'개';
   return;
 }
 const [r]=dst.split('-'),q=parts[r]?.pins.find(q=>key(r,q.n)===dst);
 if(!q)return;
 $('pin-'+dst)?.classList.add('on');$('row-'+dst)?.classList.add('on');
 $('live').textContent=r+' · '+q.n+'　'+q.net+'　'+(meaning(r,+q.n)||'')+'　('+q.x.toFixed(2)+', '+q.y.toFixed(2)+') mm';
}
function choose(r,num=null,groupIndex=-1){
 const p=parts[r],g=groups[groupIndex];
 chosen=g?g.ids:[r];focus=g&&g.focus.length?g.focus:[r];
 document.querySelectorAll('#groups button').forEach((b,i)=>b.setAttribute('aria-pressed',i===groupIndex));
 for(const id of refs)$('item-'+id).classList.toggle('selected',chosen.includes(id));
 ss.querySelectorAll('[data-ref]').forEach(el=>el.classList.toggle('hot',chosen.includes(el.dataset.ref)));
 $('picker').value=r;
 $('detail').innerHTML='<strong>'+esc(g?.name||p.mpn)+'</strong>　'+esc(p.pkg)+(p.dnp?' · 미실장':'');
 if(r==='JP1')$('detail').innerHTML+='<p class="note">2.54 mm · 2핀 헤더<br><b>OPEN</b>　캡을 빼면 펌웨어 실행<br><b>SHORT</b>　캡을 꽂으면 ROM 부트로더 진입<br>변경한 뒤 SW1을 눌러 리셋합니다.</p>';
 if(r==='J20')$('detail').innerHTML+='<p class="note">위쪽 모서리가 잘린 쪽이 2번 음극(−), 아래쪽 평평한 쪽이 1번 양극(+)입니다. 연결 전 플러그의 극성을 확인하세요.</p>';
 if(p.section==='SERVO')$('detail').innerHTML+='<p class="note">Molex 5267 · 2.50 mm · 4핀<br>1번 접지는 '+(p.pins[0].y<p.y?'머리':'꼬리')+' 쪽입니다. 4번은 분압 전 위치 신호입니다.</p>';
 $('coords').innerHTML=r+'　'+Math.round(((360-p.a)%360+360)%360)%360+'°'+(p.z!=null?'　높이 '+esc(p.z)+' mm':'')+
  '<br>화면　'+p.x.toFixed(2)+'　'+p.y.toFixed(2)+' mm<br>DXF　 X '+(168-p.y).toFixed(2)+'　Y '+(45-p.x).toFixed(2)+' mm';
 $('pins').innerHTML=chosen.map(ref=>{
   return '<div class="tag">'+ref+'　'+esc(portName(ref))+' <small>'+esc(short(ref))+'</small></div>'+
   parts[ref].pins.map(q=>{
     const id=key(ref,q.n),desc=meaning(ref,+q.n)||(q.net==='NC'?'미연결':'');
     return '<button class="padrow" id="row-'+id+'" data-id="'+id+'" aria-label="'+ref+' '+q.n+'번 '+esc(q.net)+' '+desc+'"><b>'+
       q.n+'</b> '+esc(q.net)+'<small>'+desc+'</small></button>';
   }).join('');
 }).join('');
 $('pins').scrollTop=0;
 pin(num==null?null:key(r,num));
 if(pinned){const row=$('row-'+pinned);if(row)$('pins').scrollTop=row.offsetTop-$('pins').firstChild.offsetTop-55}
}
function point(e){return new DOMPoint(e.clientX,e.clientY).matrixTransform(board.getScreenCTM().inverse())}
let scale=1,cx=45,cy=84,drag=null,moved=false;
function baseline(){return Math.min(board.clientWidth/94,board.clientHeight/172)}
function view(z,x,y){
 scale=Math.min(14,Math.max(1,z));
 const unit=baseline()*scale,w=board.clientWidth/unit,h=board.clientHeight/unit;
 const clamp=(c,w,s)=>w>=s+4?s/2:Math.max(w/2-2,Math.min(c,s+2-w/2));
 cx=clamp(x,w,90);cy=clamp(y,h,168);
 board.setAttribute('viewBox',[cx-w/2,cy-h/2,w,h].join(' '));board.classList.toggle('close',scale>1);
 $('zoom').textContent=Math.round(scale*100)+'%';$('minus').disabled=scale<=1;$('plus').disabled=scale>=14;
}
function enlarge(){
 const pins=focus.flatMap(r=>parts[r].pins),xs=pins.map(q=>q.x),ys=pins.map(q=>q.y);
 if(!pins.length)return;
 if(focus.length===1&&focus[0]==='JP1'){
   for(const l of silk.labels.filter(l=>l.ref==='JP1')){xs.push(l.x);ys.push(l.y)}
 }
 const x=(Math.min(...xs)+Math.max(...xs))/2,y=(Math.min(...ys)+Math.max(...ys))/2;
 const s=Math.min(board.clientWidth/(Math.max(...xs)-Math.min(...xs)+16),board.clientHeight/(Math.max(...ys)-Math.min(...ys)+16));
 view(s/baseline(),x,y);
}
$('plus').onclick=()=>view(scale*1.5,cx,cy);$('minus').onclick=()=>view(scale/1.5,cx,cy);
$('fit').onclick=()=>view(1,45,84);$('focus').onclick=enlarge;
$('showSilk').onchange=e=>ss.style.display=e.target.checked?'':'none';
$('showBody').onchange=e=>board.classList.toggle('noBody',!e.target.checked);
$('showDxf').onchange=e=>$('limits').style.display=e.target.checked?'':'none';
function layers(){
 board.classList.toggle('noTop',!$('showTop').checked);
 board.classList.toggle('noBottom',!$('showBottom').checked);
 highlight(signal(last));
}
$('showTop').onchange=$('showBottom').onchange=layers;
netPicker.onchange=()=>pin(netPicker.value?'@'+netPicker.value:null);
$('picker').onchange=e=>{choose(e.target.value);enlarge()};
$('groups').onclick=e=>{const b=e.target.closest('button');if(b){const i=+b.dataset.index;choose(groups[i].ids[0],null,i);enlarge()}};
for(const event of ['pointerover','focusin'])$('pins').addEventListener(event,e=>show(e.target.closest('button')?.dataset.id));
$('pins').onpointerleave=$('pins').onfocusout=()=>show(null);
$('pins').onclick=e=>{const b=e.target.closest('button');if(!b)return;pin(b.dataset.id);
 const ref=pinned.split('-')[0]; focus=[ref];enlarge()};
board.onpointerover=e=>{
 const d=e.target.closest('[data-pin],[data-net]')?.dataset;
 if(!drag)show(d?.net?'@'+d.net:d?.ref?key(d.ref,d.pin):null);
};
board.onpointerleave=()=>show(null);
board.onpointerdown=e=>{moved=false;if(scale>1&&e.button===0)drag={start:point(e),id:e.pointerId}};
board.onpointermove=e=>{
 if(!drag||e.pointerId!==drag.id)return;
 const pt=point(e),dx=drag.start.x-pt.x,dy=drag.start.y-pt.y;
 if(!moved&&Math.hypot(dx,dy)<.35/scale)return;
 moved=true;board.setPointerCapture(drag.id);board.classList.add('drag');view(scale,cx+dx,cy+dy);
};
board.onpointerup=board.onpointercancel=()=>{drag=null;board.classList.remove('drag')};
board.onclick=e=>{
 if(moved)return;
 const d=e.target.closest('[data-ref],[data-net]')?.dataset;
 if(d?.net)pin('@'+d.net);
 else if(d&&parts[d.ref])choose(d.ref,d.pin);
 else pin(null);
};
new ResizeObserver(()=>view(scale,cx,cy)).observe(board);
view(1,45,84);choose(motors.FL[0],null,0);layers();
</script></body></html>"""


if __name__ == "__main__":
    payload = json.dumps(data(), ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    (OUT / "placement.html").write_text(PAGE.replace("PAYLOAD", payload), encoding="utf8", newline="\n")
