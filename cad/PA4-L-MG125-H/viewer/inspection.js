function showSpring(kind){
 const which=kind==='tension'?'tension':'spring';
 if(location.hash==='#'+which)activate();else location.hash=which
}
const springUI=(()=>{
 let tension=false,cycling=false,last=0,filter='kit',q=[0,0,0],u=0;
 const spec=()=>tension?DATA.loadData.tension:DATA.loadData.spring;
 function select(isTension){
   tension=isTension;filter='kit';q=[0,0,0];u=0;
 }
 function markup(){
   return button('backDrive','← 감속기')+
    cluster(button('lookR','R 벌림')+button('lookHK','H·K 연동'))+
    '<select id="springFilter" aria-label="스프링 부품 격리">'+[['kit','스프링과 고정 핀'],['rod','고리와 와셔'],['inPlace','장착 상태']].map(x=>opt(...x)).join('')+'</select>'+
    '<div id="springActuator"><label>변위 <input type="range" id="springProgress" min="0" max="100" value="0"><span id="springAngle"></span></label>'+button('springPlay','재생 ▶','class="red"')+'</div>'
 }
 function init(){
   const s=spec();
   press(Q(tension?'lookHK':'lookR'),true);
   Q('springSku').textContent=tension?'MISUMI   /   H + K':'MISUMI   /   R';
   Q('springTitle').textContent=(tension?'H–K · ':'R · ')+s.code;
   Q('springSpec').innerHTML=[['자유장',s.L+' mm'],['코일 외경',s.D+' mm'],['초기 장력',s.P+' N'],['스프링 상수',s.rate+' N/mm'],['중립 핀 간격',s.neutralLength.toFixed(2)+' mm'],['중립 장력',s.preload.toFixed(2)+' N'],['최대 허용 신장',s.xmax+' mm'],['반복 권장 한계',tendon.recommended(s).toFixed(2)+' mm']].map(([a,b])=>'<div>'+a+'<b>'+b+'</b></div>').join('');
   Q('springNotes').textContent='신장량은 핀 중심 간격에 부싱 지름 6 mm를 더한 뒤 자유장 '+s.L+' mm를 뺀 값입니다. 반복 사용 시 허용 신장의 70%인 '+tendon.recommended(s).toFixed(2)+' mm 이하를 권장합니다. 원통은 코일 외경을 나타냅니다.';
   Q('springKey').innerHTML='<span><i style="background:#dc6938"></i>스프링</span><span><i style="background:#488f99"></i>핀과 지지부</span>';
   Q('springSection').onclick=()=>{Q('cut-joint').value=tension?'TH':'S';location.hash='section'};
   Q('springCompare').onclick=()=>loadUI.open('balance');
   Q('backDrive').onclick=()=>location.hash='drive';
   Q('lookR').onclick=()=>showSpring('spring');Q('lookHK').onclick=()=>showSpring('tension');
   Q('springFilter').onchange=e=>{filter=e.target.value;choose('');center()};
   Q('springProgress').oninput=e=>{stop();shift(+e.target.value/100)};
   Q('springPlay').onclick=()=>{
    if(cycling)return stop();
    cycling=true;last=performance.now()-4000*u;Q('springPlay').textContent='일시 정지'
   }
 }
 function visible(b){
   const n=b.info.id.slice(3);
   if(filter==='inPlace'&& (tension?/^(P05_|P15_|G_[HK]Sector)/:/^(P01_|P04_|RS_|B_RSPivot)/).test(n))return true;
   if(filter==='rod'&&n.includes('_Spring'))return false;
   return (tension?/^(Knee_|[HK]Tie_|B_[HK]Tie)/:/^(Roll_|RTie_|RLever_|B_R(Tie|Lever))/).test(n)
 }
 function tint(b){return b.info.category==='spring'?'#dc6938':b.info.category==='washer'?'#488f99':b.tint}
 function readout(){
   const calc=tendon.at(q),L=tension?calc.length:calc.roll,s=tension?calc.HK:calc.R;
   Q('title').textContent=tension?'허벅지 · 크랭크 보조':'벌림축 보조';
   Q('eyebrow').textContent='FR   /   '+(tension?'H + K':'R');
   Q('springAngle').textContent=tension?'H '+q[1].toFixed(1)+'°　K '+q[2].toFixed(1)+'°':'R '+q[0].toFixed(1)+'°';
   Q('springStatus').innerHTML='<span>핀 간격<b>'+L.toFixed(2)+' mm</b></span><span>장력<b>'+s.force.toFixed(2)+' N</b></span><span>신장량<b>'+s.mm.toFixed(2)+' mm</b></span><span>권장 여유<b>'+(s.limit-s.mm).toFixed(2)+' mm</b></span>';
 }
 function orient(){direction('orbit');view.heading=tension?.24:-1.25;view.pitch=.31}
 function center(){frameView();view.scale=.89}
 function stop(){cycling=false;if(Q('springPlay'))Q('springPlay').textContent='재생 ▶'}
 function shift(value){
   u=value;Q('springProgress').value=100*u;
   const t=Math.sin(2*Math.PI*u);
   q=tendon.constrained(tension?[0,15*t*t,t>=0?32*t:14*t]:[6*t,0,0]);moveParts();readout()
 }
 function tick(time){if(cycling)shift(((time-last)/4000)%1)}
 return {markup,init,select,visible,tint,readout,orient,center,stop,tick,get current(){return q},get tension(){return tension}}
})();
