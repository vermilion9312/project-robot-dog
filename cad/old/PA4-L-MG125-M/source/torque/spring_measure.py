"""Offline two-point spring force assessment using actual contact extrema."""
from summary import NAMES
from load_math import *
data=read(OUT/'force-m.json')
d=read(OUT/'loads.json')
assert abs(d['kg']-data['kg'])<1e-8
data['modes']=[NAMES[m] for m in data['modes']]
data['stroke']=[ [min(m['stroke'][tag]['minLengthMm'] for m in d['modes'].values()),max(m['stroke'][tag]['maxLengthMm'] for m in d['modes'].values())] for tag in ('spring','tension')]
for x in data['stroke']:print(x)
template="""<!DOCTYPE html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>MG125-M · 장력 실측</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#16243b;background:#eff3f7;font-family:'Malgun Gothic',sans-serif;line-height:1.6;word-break:keep-all}main{max-width:1050px;padding:24px;margin:auto}header,.cols{display:flex;gap:16px;align-items:center;justify-content:space-between}h1{font-size:clamp(23px,3vw,32px);margin:3px 0}h2{margin:0;font-size:18px}p,small,summary{color:#496077;font-size:14px}button,input{font:inherit;color:inherit;border:1px solid #b9c7d5;background:#fff;border-radius:7px;padding:7px 10px}button{cursor:pointer;white-space:nowrap;font-weight:bold;font-size:14px}
button:hover{color:#047365;border-color:#047365}.cols{align-items:stretch}section{background:#fff;border:1px solid #dce5ed;padding:18px 22px;border-radius:14px;margin:0 0 16px;flex:1;min-width:0}label{display:flex;align-items:center;justify-content:space-between;font-size:15px;margin:12px 0;gap:6px}input{width:105px;text-align:right;font-variant-numeric:tabular-nums}output{font-size:14px;font-weight:bold;color:#006759}.bad,.bad strong{color:#ad303c}strong{font-size:27px;display:block;color:#006759;letter-spacing:-.6px}#out .cols>div{flex:1}#out .cols{margin-top:14px}#msg{background:#edf4f6;font-weight:bold;padding:12px 16px;border-radius:6px;margin-top:12px}summary{cursor:pointer}td,th{text-align:right;font-size:14px;border-bottom:1px solid #dce5ec;padding:7px 2px}td:first-child,th:first-child{text-align:left}table{width:100%;border-collapse:collapse}b.tag{color:#a42336;font-size:13px;letter-spacing:1px}details{padding-top:13px}
@media(max-width:680px){.cols{display:block}main{padding:12px}section{padding:15px}label{font-size:14px}strong{font-size:22px}#out .cols>div+div{margin-top:12px}h1{max-width:233px}td,th{font-size:12px}}
</style>
<main><header><div><b class="tag">PA4-L　 /　 MG125-M</b><h1>실측 장력과 토크 여유</h1></div><button id="reset">공칭값 복원</button></header>
<p>Ø6 mm 평행 핀에 걸고 아래 두 중심 거리에 맞춰 힘을 N 단위로 입력하세요. 첫 화면은 카탈로그 값으로 계산합니다. 다리 네 개에 같은 특성의 스프링을 쓴다고 가정합니다.</p>
<div class="cols" id="parts"></div>
<section id="out"><h2>발 모서리에 하중이 몰릴 때</h2><div id="msg" aria-live="polite"></div><div id="stats"></div>
<details><summary>지면 동작 18개 비교　/　단위 N·m</summary><table id="modes"></table></details></section>
<p id="scope"></p>
<p>두 힘 사이를 직선으로 연결해 계산합니다. 실측 자유장은 신장량과 고리 이탈 판정에만 씁니다. 측정 전에 고리의 방향과 핀 사이 거리를 확인하고, 스프링을 누르거나 권장 길이보다 늘리지 마세요. 각 다리에서 측정한 두 힘을 한 쌍씩 넣고 가장 불리한 값을 확인하세요.</p>
<p>반력 5% 추가는 하중 민감도 계산입니다. 기어 효율 80%와 6 V 스톨 토크 30% 목표를 사용합니다. 착지 충격, 관성, 발열은 포함하지 않습니다. Trot, Pace, Bound, Gallop은 동적 시연으로 별도 분류합니다.</p></main>
<script>
const D=DATASET;
const cfg=[['AWU10-50 · 벌림축',50,56.5,61,4.71,.71,18.41],['AWU12-80 · 허벅지와 무릎',80,76,102.5,10.49,.74,34.79]],el=id=>document.getElementById(id);
const n=x=>x.toFixed(4),sg=x=>(x>=0?'+':'')+n(x),L=D.limit;
el('scope').textContent='전신 '+D.kg.toFixed(3)+' kg과 기존 궤적을 고정한 준정적 계산입니다. 토크는 18개 지면 동작의 접지 조합으로, 신장은 33개 동작의 프레임 사이까지 평가합니다.';
function init(){
 el('parts').innerHTML=cfg.map(([title,l,a,b,f,k],i)=>'<section><h2>'+title+'</h2>'+['자유장 (mm)','핀 간격 '+a+' mm (N)','핀 간격 '+b+' mm (N)'].map((t,j)=>'<label>'+t+'<input type="number" inputmode="decimal" min="0.01" step="any" id="v'+i+j+'" value="'+[l,(f+k*(a+6-l)).toFixed(3),(f+k*(b+6-l)).toFixed(3)][j]+'"></label>').join('')+'<output id="s'+i+'"></output></section>').join('');
 solve()
}
function solve(){
 let warn=false;
 const laws=cfg.map(([title,l,a,b,f,k,m],i)=>{
    const [free,F,G]=[0,1,2].map(j=>el('v'+i+j).valueAsNumber),[lo,hi]=D.stroke[i].map(x=>x+6-free);
    const target=el('s'+i),valid=free>0&&F>0&&G>F&&lo>0&&hi<=m&&a+6>free&&b+6-free<=m;
    target.className=valid?'':'bad';warn||=!valid;
    target.textContent=free>0?'신장 '+lo.toFixed(2)+' ~ '+hi.toFixed(2)+' mm　/　권장 '+m+' mm'+(valid?'':' · 확인 필요'):'자유장 입력 필요';
    return x=>F+(x-a)*(G-F)/(b-a)
 });
 el('modes').innerHTML='';el('stats').innerHTML='';
 if(warn){el('msg').className='bad';el('msg').textContent='자유장과 측정 구간, 신장 한도 및 장력 증가 방향을 확인하세요.';return}
 const cases=D.modes.map(()=>[0,0]),axes=Array(3).fill(0);
 let high=-1,where='',bump=0;
 for (const [m,i,j,k,x,g,low,upper,arm] of D.rows){
    const base=g-arm*laws[+(k!==0)](x);
    const p=Math.max(Math.abs(base+low),Math.abs(base+upper)),q=Math.max(Math.abs(base+low*1.05),Math.abs(base+upper*1.05));
    if(p>high){high=p;where=D.modes[m]+' · '+['오른쪽 앞','왼쪽 앞','오른쪽 뒤','왼쪽 뒤'][j]+'다리 · '+['벌림축','허벅지축','무릎축'][k]+' · 표본 '+(i+1)}
    cases[m][0]=Math.max(p,cases[m][0]);cases[m][1]=Math.max(q,cases[m][1]);axes[k]=Math.max(axes[k],p);bump=Math.max(bump,q)
 }
 const pair=(s,x)=>'<div><small>'+s+'</small><strong class="'+(x<0?'bad':'')+'">'+sg(x)+' N·m</strong></div>';
 el('stats').innerHTML='<div class="cols"><div><small>최대 요구 토크</small><strong>'+n(high)+' N·m</strong></div>'+pair('목표 '+n(L)+' 대비 여유',L-high)+pair('반력 5% 추가 시 여유',L-bump)+'</div><p>축별 최대　 R '+n(axes[0])+'　 H '+n(axes[1])+'　 K '+n(axes[2])+' N·m</p>';
 el('msg').textContent=(high>L?'목표 초과　':'최대 요구 지점　')+where;el('msg').className=high>L?'bad':'';
 el('modes').innerHTML='<tr><th>동작</th><th>요구</th><th>여유</th><th>+5% 여유</th></tr>'+cases.map(([p,q],i)=>'<tr><td>'+D.modes[i]+'</td><td>'+n(p)+'</td>'+[p,q].map(t=>'<td class="'+(t>L?'bad':'')+'">'+sg(L-t)+'</td>').join('')+'</tr>').join('')
}
el('reset').onclick=init;el('parts').oninput=solve;init();
</script></html>"""
(ROOT/'Spring-Test.html').write_text(template.replace('DATASET',json.dumps(data,ensure_ascii=False,separators=(',',':'))),'utf8')
