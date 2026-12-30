HTML=r"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>FR01 · 오른쪽 앞다리 모터 가조립</title>
<style>
*{box-sizing:border-box}body,h1,h2,p{margin:0}body{font:15px/1.6 "Malgun Gothic",system-ui,sans-serif;background:#f5f4ef;color:#202326;word-break:keep-all}
header,.bar,nav,.row,.foot{display:flex;align-items:center;gap:12px}
header{height:70px;background:#161a1e;color:white;padding:0 3.5vw}header b{font:italic 900 21px Arial;letter-spacing:-1px}header b:before{content:'';display:inline-block;vertical-align:-1px;width:8px;height:17px;background:#ee3835;transform:skew(-18deg);margin-right:9px}header span{padding-left:18px;border-left:1px solid #555;color:#acb5bc;font:600 13px monospace}
a{color:inherit;text-underline-offset:4px}header a{margin-left:auto;font-size:13px;color:#f1ede9;text-decoration:none}
main{max-width:1660px;margin:auto;padding:25px 3.5vw 18px}.bar{justify-content:space-between;margin-bottom:21px}
h1{font-size:clamp(20px,2vw,30px);letter-spacing:-1.3px}h1 small,.mono{font:bold 13px Consolas,monospace;letter-spacing:1px;color:#b32e2d}
h1 small{display:block;margin-bottom:3px}
button{border:1px solid #dddeda;background:#fff;color:#22282b;font:inherit;font-size:14px;line-height:1.4;font-weight:700;border-radius:8px;padding:10px 15px;cursor:pointer;white-space:nowrap}
button:hover{background:#f2f1ed}button:focus-visible,a:focus-visible{outline:3px solid #159194;outline-offset:2px}
nav{gap:4px;background:#e6e6df;border-radius:11px;padding:4px}nav button{background:none;border:0;color:#545c62;padding:12px 20px;font-size:15px}
nav button[aria-pressed=true]{background:#22272b;color:white}
.work{display:grid;grid-template-columns:minmax(0,1fr) clamp(350px,30vw,435px);border:1px solid #dadbd5;border-radius:17px;overflow:hidden;background:white;box-shadow:0 6px 25px #242d3205}
.view{position:relative;min-height:clamp(470px,65vh,790px);background:radial-gradient(ellipse at 44% 43%,#fffefb,#eeece4);overflow:hidden}
canvas,#marks,#marks svg{position:absolute;inset:0;width:100%;height:100%;touch-action:none}
canvas{cursor:grab;outline:none}canvas:active{cursor:grabbing}#marks{pointer-events:none}#marks span{position:absolute;transform:translate(-50%,-50%);border-radius:6px;padding:5px 11px;background:var(--tone);color:white;box-shadow:0 0 0 2px #fffe;white-space:nowrap;font-size:13px;font-weight:700}
.view .row{position:absolute;top:18px;left:18px;right:18px;gap:6px}.row button{font-size:13px;padding:8px 11px;border-radius:7px}
#position{margin-right:auto;color:#474e51;font-size:13px;font-weight:700}.note{position:absolute;bottom:16px;left:0;right:0;text-align:center;color:#687074;font-size:12px;pointer-events:none}
#state{position:absolute;inset:38% 8% auto;text-align:center}
aside{border-left:1px solid #e4e4df;display:flex;flex-direction:column;padding:clamp(19px,2vw,32px);gap:14px}
#steps{display:grid;gap:5px}#steps button{text-align:left;display:flex;gap:11px;align-items:center;border-color:transparent;padding:8px 10px;font-size:14px;color:#515a60}
#steps b{font:700 13px monospace;color:#70767d}#steps button[aria-current=step]{border-color:#ecc9c3;background:#fff1ed;color:#a32220}
#steps button[aria-current=step] b{color:#b82926}
article{border-top:1px solid #e5e6e3;padding-top:16px;flex:1}h2{font-size:21px;letter-spacing:-.75px;margin:4px 0 9px}
#desc{color:#414c51;line-height:1.78;font-size:15px}#check{border-left:3px solid #168083;background:#eef6f5;margin:15px 0 0;padding:11px 14px;font-size:13px;color:#205259}
.foot{gap:8px}.foot button{flex:1}.foot button:last-child{flex:1.6;background:#c52f2e;color:white;border-color:#c52f2e}
button:disabled{opacity:.42;cursor:default}.info{margin:16px 2px 0;font-size:13px;color:#555f62}.info b{color:#292f31}
@media(max-width:850px){
 header{height:51px}header b{font-size:18px}header span{padding-left:9px;font-size:11px}header a{font-size:12px}
 main{padding:16px 12px}.bar{align-items:stretch;flex-direction:column;gap:12px;margin-bottom:11px}h1 small{font-size:11px}nav button{flex:1;font-size:13px;padding:9px 8px}
 .work{display:block;border-radius:12px}.view{min-height:0;height:clamp(298px,42svh,490px)}
 .view .row{top:11px;left:11px;right:11px}.row button{padding:6px 9px;font-size:12px}#position{font-size:11px}
 #marks span{font-size:11px;padding:4px 7px}.note{font-size:11px;bottom:9px}
 aside{border-top:1px solid #ddd;border-left:0;padding:14px;gap:11px}
 #steps{display:flex;gap:4px}#steps button{padding:6px 0;flex:1;display:grid;text-align:center;justify-items:center;gap:2px;font-size:12px}
 #steps b{font-size:11px}article{padding-top:9px}article .mono{font-size:11px}h2{font-size:18px;margin:2px 0 6px}
 #desc{font-size:14px;line-height:1.6}#check{margin-top:10px;padding:8px 10px}.info{font-size:12px}
}
</style></head><body>
<header><b>KANGAL</b><span>PA4-L · MG125-G</span><a href="ASSEMBLY-FR.md">조립 안내 ↗</a></header>
<main><div class="bar"><h1><small>FR01　/　MG996R × 3</small>오른쪽 앞다리 모터 가조립</h1>
<nav aria-label="장착부"><button id="r">R　벌림축</button><button id="hk">H · K　허벅지와 무릎</button></nav></div>
<div class="work"><section class="view" id="view"><canvas id="scene" aria-label="오른쪽 앞다리의 실제 CAD 모델" tabindex="0"></canvas>
<div id="marks"></div><div class="row"><div id="position"></div><button id="mark">위치 표시</button><button id="reset">↺ 시점 복원</button></div>
<div class="note">드래그로 회전　·　휠 또는 두 손가락으로 확대</div><div id="state">장착부 불러오는 중…</div></section>
<aside><div id="steps" aria-label="조립 순서"></div><article aria-live="polite"><div class="mono" id="parts"></div>
<h2 id="title"></h2><p id="desc"></p><p id="check"></p></article>
<div class="foot"><button id="prev">← 이전</button><button id="next">다음 →</button></div></aside></div>
<p class="info"><b>두 받침은 따로 조립합니다.</b> P01·P03과 P02는 감속기와 회전축을 조립할 때 연결합니다. 전원을 끄고 혼을 분리한 상태로 시작하세요. 실물 모터의 치수와 배선 경로는 직접 확인하세요.</p></main>
<!-- Three.js · @@LICENSE@@ -->
<script>@@THREE@@</script>
<script>
'use strict';
const $=id=>document.getElementById(id);
(async()=>{
const T=THREE, V=(...a)=>new T.Vector3(...a),panel=$('view'),canvas=$('scene'),table=@@TABLE@@;
const stream=new Blob([Uint8Array.from(atob('@@MESH@@'),s=>s.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream('gzip'));
const bytes=await new Response(stream).arrayBuffer(),scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,1,2200);
const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true});
camera.up.set(0,0,1);
scene.add(new T.HemisphereLight(0xfffdf7,0xaab6c6,1.8));
for(const [p,i] of [[[160,-200,270],2.1],[[-180,260,155],1.9],[[60,140,-270],1.4]]){
 const lamp=new T.DirectionalLight(0xffffff,i);lamp.position.set(...p);scene.add(lamp)
}
const objects={},centers={};
const metal=0xadb6bb,red=0xc82527,teal=0x087475,steel=0x566674;
for(const [id,[start,n,m]] of Object.entries(table)){
 const g=new T.BufferGeometry();
 g.setAttribute('position',new T.BufferAttribute(new Float32Array(bytes,start,n),3));
 g.setIndex(new T.BufferAttribute(new Uint32Array(bytes,start+4*n,m),1));g.computeBoundingBox();
 const color=id.startsWith('P01')?steel:id.startsWith('P02')?teal:id.startsWith('P03')?red:id.startsWith('N_')?0xc99546:
 id.startsWith('B_')||/Spline|Horn|OEM|Neck/.test(id)?metal:id.includes('Ear')?0x394047:0x272b31;
 const mat=new T.MeshPhongMaterial({color,side:T.DoubleSide,flatShading:true,shininess:color===metal?58:24,specular:0x242729});
 const obj=objects[id]=new T.Mesh(g,mat);obj.name=id;centers[id]=g.boundingBox.getCenter(V());scene.add(obj)
}
document.body.dataset.cad='@@SHA@@';
const pages=[[
 ['삽입','P01　＋　R','P01 앞에서 뒤로 삽입','P03을 빼 둡니다. 배선을 먼저 꺼내고 출력축이 앞쪽, 축이 달린 쪽이 아래로 오도록 벌림 모터를 넣습니다.','혼을 분리한 상태입니다. 그림은 삽입 전 위치를 보여 줍니다.'],
 ['볼트','M3 × 10　4개　/　너트 4개','장착 귀 네 곳 고정','뒤쪽 홈에 M3 육각너트를 넣고 앞에서 와셔 없이 볼트를 몇 산씩 걸어 둡니다. 대각선으로 번갈아 조이세요.','장착 귀가 들뜨면 모터를 빼고 창과 너트 홈에 남은 돌출물을 확인하세요.'],
 ['탭 가공','P03　/　M3 × 0.5','P03 바닥 두 곳만 탭 가공','아래에서 본 P03입니다. Ø2.5 mm 밑구멍의 공칭 깊이는 7.15 mm입니다. 막힌 구멍이므로 바닥 탭을 사용하세요.','P01 관통 구멍과 장착 귀에는 탭을 내지 않습니다. 공구가 없으면 P03은 손으로 대 보기만 하세요.'],
 ['지지대','P03　/　M3 × 8　2개','혼보다 먼저 P03을 고정','P03의 둥근 구멍을 모터의 원형 보스에 맞춘 뒤 P01 아래에서 위로 볼트 두 개를 넣습니다.','P03 구멍은 Ø17.4 mm이고 혼은 Ø20 mm입니다. 혼을 먼저 끼우면 지지대를 통과할 수 없습니다.'],
 ['혼 확인','후속 조립　/　25T 금속 혼','P03 바깥쪽에 혼이 옵니다','FR01 가조립은 앞 단계까지입니다. 이 그림은 나중에 장착할 금속 혼과 중앙 나사의 위치를 보여 줍니다.','지금은 혼을 빼 둡니다. 다음은 별도 받침인 P02에 모터 두 대를 끼우는 단계입니다.']
],[
 ['삽입','P02　＋　H · K','오른쪽 바깥에서 안쪽으로','두 모터의 출력축이 바깥을 향하고 축이 달린 쪽이 위로 오도록 맞춥니다. 기체 앞쪽은 K, 뒤쪽은 H입니다.','두 모터를 받침에서 분리해 보여 줍니다. 배선이 끼이지 않도록 먼저 빼세요.'],
 ['너트','M3 육각너트　8개','안쪽에서 너트 홈 확인','두 모터의 장착 귀 뒤쪽에 너트를 넣습니다. 너트의 평평한 면이 위아래를 향해야 합니다.','P02 너트 홈의 최소 벽 두께는 0.805 mm입니다. 억지로 밀어 넣지 마세요.'],
 ['볼트','M3 × 10　8개','바깥쪽에서 볼트 체결','모터당 네 개씩 와셔 없이 조입니다. 한꺼번에 조이지 말고 각 모터의 대각선 방향을 번갈아 조이세요.','장착 귀가 받침에 평평하게 닿아야 합니다. 볼트 힘으로 치우친 구멍을 당겨 맞추지 마세요.'],
 ['검사','기준 치수　/　mm','출력축 높이와 간격 확인','두 출력축 중심은 같은 높이에 있어야 합니다. 축 중심 간격은 35 mm, 케이스 사이 간격은 15 mm입니다.','케이블이 눌리거나 흰 자국·균열이 보이면 분해하고 확인하세요. P01과는 아직 연결하지 않습니다.']
]];
let axis=0,step=0,az=0,el=0,scale=1,span=1,center=V(),tags=[],show=true,home=true;
const world=id=>centers[id].clone().add(objects[id].position);
function orient(){
 const c=Math.cos(el);
 camera.position.copy(center).addScaledVector(V(Math.sin(az)*c,-Math.cos(az)*c,Math.sin(el)),1000);
 camera.lookAt(center);camera.updateMatrixWorld()
}
function frame(){
 const w=panel.clientWidth,h=panel.clientHeight;
 renderer.setPixelRatio(Math.min(1.6,devicePixelRatio||1));renderer.setSize(w,h,false);
 orient();const inv=camera.quaternion.clone().invert(),box=new T.Box3();
 for(const o of Object.values(objects))if(o.visible){
  const {min,max}=o.geometry.boundingBox;
  for(const x of [min.x,max.x])for(const y of [min.y,max.y])for(const z of [min.z,max.z])
    box.expandByPoint(V(x,y,z).add(o.position).applyQuaternion(inv))
 }
 const d=box.getSize(V());center=box.getCenter(V()).applyQuaternion(camera.quaternion);
 span=Math.max(d.x*h/(w*.87),d.y*h/Math.max(100,h-(w<490?165:210)));
 draw()
}
function draw(){
 const w=panel.clientWidth,h=panel.clientHeight;
 camera.top=span/(2*scale);camera.bottom=-camera.top;camera.right=camera.top*w/h;camera.left=-camera.right;
 camera.updateProjectionMatrix();orient();renderer.render(scene,camera);
 const marks=$('marks');marks.innerHTML='';
 $('mark').textContent=show&&home?'표시 숨기기':'위치 표시';if(!show||!home)return;
 let lines='',badges='';
 const r=w<485?9:14;
 for(const [name,point,fx,low,color='#253440'] of tags){
  const t=point.clone().project(camera),x=w*(1+t.x)/2,y=h*(1-t.y)/2;
  const u=Math.min(w-47,Math.max(47,w*fx)),v=low?h-(r+42):(r+(w<485?51:66));
  const path='M'+u+' '+v+'L'+x+' '+y;
  lines+='<path d="'+path+'" stroke="white" stroke-width="3.5"/><path d="'+path+'" stroke="'+color+'" stroke-width="1.6"/><circle cx="'+x+'" cy="'+y+'" r="3.7" fill="'+color+'" stroke="white" stroke-width="1.4"/>';
  badges+='<span style="--tone:'+color+';left:'+u+'px;top:'+v+'px">'+name+'</span>'
 }
 marks.innerHTML='<svg>'+lines+'</svg>'+badges
}
function init(){
 const k=axis,s=step;
 for(const [id,o] of Object.entries(objects)){
  const servo=/^([RHK])_(Servo|Ear|Spline|Boss)/.exec(id);
  o.position.set(0,0,0);
  if(k===0){
   o.visible=s===2?id==='P03_Flank':id==='P01_Dock'||servo?.[1]==='R'||s>=1&&/^[BN]_REar/.test(id)||s>=3&&/P03_Flank|B_Flank/.test(id)||s===4&&/^R_(Horn|Neck|OEM)/.test(id);
   if(!s&&servo)o.position.x=55
  }else{
   o.visible=id==='P02_Cradle'||!!servo&&servo[1]!=='R'||s>=1&&/^N_[HK]Ear/.test(id)||s>=2&&/^B_[HK]Ear/.test(id);
   if(!s&&servo)o.position.y=-54
  }
 }
 const c='#b22429',g='#016c6d',a='#845719';
 const views=k?[
  [-.62,.5,'오른쪽 바깥면',[['P02',V(4,-69,31),.29,0,g],['H · 후방',world('H_Spline'),.39,1],['K · 전방',world('K_Spline'),.76,1]]],
  [Math.PI,.15,'안쪽면',[['K',world('K_Servo'),.25,0],['H',world('H_Servo'),.75,0],['육각너트 8개',world('N_HEar4'),.57,1,a]]],
  [.32,.15,'오른쪽 바깥면',[['H · 후방',world('H_Spline'),.32,0],['K · 전방',world('K_Spline'),.68,0],['M3 × 10',world('B_KEar4'),.64,1,c]]],
  [0,0,'측면 정투영',[['H',world('H_Spline'),.29,0],['K',world('K_Spline'),.71,0],['P02',V(0,-70,0),.5,1,g]]]
 ]:[
  [.65,.47,'전방 사선',[['P01',V(-49,-27,-19),.23,0],['R · 벌림',world('R_Servo'),.77,0],['출력축',world('R_Spline'),.8,1,c]]],
  [1.05,.27,'전방 사선',[['M3 × 10',world('B_REar4'),.69,0,c],['P01',V(-48,-37,-17),.23,1]]],
  [Math.PI/2,-1.49,'P03 밑면',[['탭 ①',V(62.5,-37.4,-19.65),.46,1,c],['탭 ②',V(62.5,-18.2,-19.65),.83,1,c]]],
  [1.04,-.75,'전방 아래쪽',[['P03',V(63,-27.8,10),.76,0,c],['M3 × 8',world('B_Flank1'),.53,1,c],['M3 × 8',world('B_Flank2'),.82,1,c]]],
  [1.15,.18,'전방 사선',[['P03',V(63,-53,1),.32,0,c],['금속 혼',world('R_Horn'),.8,0],['P01',V(-48,-37,-17),.27,1]]]
 ];
 [az,el,$('position').textContent,tags]=views[s];
 scale=1;home=true;frame()
}
function go(k,s){
 axis=k;step=s;const list=pages[k],entry=list[s];
 $('steps').innerHTML=list.map(([name],i)=>'<button aria-current="'+(i===s?'step':'false')+'"><b>0'+(i+1)+'</b>'+name+'</button>').join('');
 Array.from($('steps').children).forEach((b,i)=>b.onclick=()=>go(k,i));
 ['parts','title','desc','check'].forEach((key,i)=>$(key).textContent=entry[i+1]);
 $('r').setAttribute('aria-pressed',!k);$('hk').setAttribute('aria-pressed',!!k);
 $('prev').disabled=!k&&!s;$('next').textContent=s===list.length-1?(k?'처음으로 ↺':'H · K 받침 →'):'다음 →';
 init();document.body.dataset.stage=k+'-'+s;document.body.dataset.visible=Object.values(objects).filter(o=>o.visible).map(o=>o.name).join(' ');
}
$('r').onclick=()=>go(0,0);$('hk').onclick=()=>go(1,0);
$('next').onclick=()=>step+1===pages[axis].length?go(1-axis,0):go(axis,step+1);
$('prev').onclick=()=>step?go(axis,step-1):go(0,4);
$('reset').onclick=init;
$('mark').onclick=()=>{show=!home||!show;$('mark').setAttribute('aria-pressed',show);if(!home)init();else draw()};
$('mark').setAttribute('aria-pressed',true);
const points=new Map();
canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);points.set(e.pointerId,[e.clientX,e.clientY])};
canvas.onpointerup=canvas.onpointercancel=e=>points.delete(e.pointerId);
const zoom=f=>{scale=Math.max(.4,Math.min(5,scale*f));home=false;draw()};
canvas.onwheel=e=>{e.preventDefault();zoom(Math.exp(-.001*e.deltaY))};
canvas.onpointermove=e=>{
 if(!points.has(e.pointerId))return;
 const [x,y]=points.get(e.pointerId),u=e.clientX,v=e.clientY;
 points.set(e.pointerId,[u,v]);
 if(points.size===2){
  const [a,b]=[...points].find(([id])=>id!==e.pointerId)[1];
  zoom(Math.hypot(u-a,v-b)/Math.max(1,Math.hypot(x-a,y-b)));return
 }
 az-=(u-x)*.009;el=Math.min(1.565,Math.max(-1.565,el+(v-y)*.009));home=false;draw()
};
go(location.hash==='#hk'?1:0,0);
new ResizeObserver(frame).observe(panel);$('state').hidden=true;
})().catch(e=>{$('state').textContent='모델을 열 수 없습니다. WebGL을 지원하는 Chrome 또는 Edge에서 열어 주세요.';console.error(e)});
</script></body></html>"""
