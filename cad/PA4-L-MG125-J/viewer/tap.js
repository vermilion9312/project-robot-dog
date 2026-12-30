// Tap coordinates are the actual receiving faces, in the same neutral CAD
// system as the body. The right-front part is the reference for a single leg.
const tapping=(()=>{
 const guide=DATA.tapGuide,all=[...guide.leg,...guide.frame];
 const red='#bb2829',teal='#007579',brass='#995709';
 const kind=t=>t.kind==='insert'?'인서트':'손탭';
 const short=id=>id.startsWith('G_')?id:id.split('_')[0];
 let unit='leg',code,holes=[],selected=0,targets=[],origin=0;
 const part=()=>unit==='leg'?'FR_'+code:code;
 const current=()=>holes[selected];
 const open=(receiver='',step=0)=>{
   const key='taps'+(receiver||step?'='+receiver+(step?'&from='+step:''):'');
   if(location.hash==='#'+key)activate();else location.hash=key
 };
 function controls(){
   const route=new URLSearchParams(location.hash.slice(1));
   const requested=(route.get('taps')||'').replace(/^(FR|FL|RR|RL)_/,'');
   origin=+(route.get('from')||0);
   const match=all.find(row=>row.part===requested||row.key===requested||short(row.part)===requested);
   unit=guide.frame.includes(match)?'frame':'leg';
   code=match?.part||'P01_Dock';
   Q('tools').innerHTML=button('tapBack',origin?'← 조립 순서':'← 전신')+
     '<select id="tapUnit" aria-label="조립 구역">'+opt('leg','오른쪽 앞다리')+opt('frame','몸통')+'</select>'+
     '<select id="tapPart" aria-label="가공 부품"></select>'+
     '<select id="tapHole" aria-label="가공 위치와 종류"></select>'+
     button('tapFace','가공면 정면')+'<a id="tapGuide" href="Taps.html" rel="noopener" target="_blank">가공표 ↗</a>';
   Q('tapBack').onclick=()=>{location.hash=origin?'assembly/'+origin:'whole'};
   Q('tapFace').onclick=()=>{orient();frame()};
   Q('tapUnit').onchange=e=>{unit=e.target.value;fillParts();selectPart();change(0)};
   Q('tapPart').onchange=e=>{code=e.target.value;selectPart();change(0)};
   Q('tapHole').onchange=e=>change(+e.target.value);
   fillParts();selectPart();
   if(match?.key===requested){selected=holes.indexOf(match);Q('tapHole').value=selected}
 }
 function fillParts(){
   const codes=[...new Set(guide[unit].map(h=>h.part))].sort();
   if(!codes.includes(code))code=codes.find(k=>k.startsWith(unit==='leg'?'P01':'F01'))||codes[0];
   Q('tapUnit').value=unit;Q('tapPart').innerHTML=codes.map(id=>opt(id,id+' · '+guide[unit].filter(t=>t.part===id).length+'곳')).join('');
   Q('tapPart').value=code
 }
 function selectPart(){
   holes=guide[unit].filter(t=>t.part===code);selected=0;
   Q('tapHole').innerHTML=holes.map((t,i)=>opt(i,t.key+' · '+kind(t))).join('')
 }
 function change(i){
   selected=i;Q('tapHole').value=i;state.id='';state.solo=false;Q('tip').hidden=true;
   update();orient();frame()
 }
 function heading(){
   const t=current(),insert=t.kind==='insert',pilot=t.pilot_diameter.toFixed(2);
   Q('eyebrow').textContent=(unit==='leg'?'FR':'BODY')+'   /   '+(insert?'황동 인서트':'직접 손탭');
   Q('title').textContent=short(t.part)+' · '+t.key;
   const direction=t.s.map((v,i)=>v?(v>0?'+':'−')+'XYZ'[i]:'').join('');
   const prep=insert?
     '<b>황동 M3×5×4.2</b><span>자리 <strong>Ø'+pilot+' × '+t.socket_depth+' mm</strong></span><span>끝 여유홀 Ø3.40</span>':
     '<b>손탭 M3×'+t.pitch+'</b><span>밑구멍 <strong>Ø'+pilot+' mm</strong></span><span>조립 모델 Ø3.04 mm</span>';
   const extra=t.cut_mm>t.depth?'가공 길이 '+t.cut_mm.toFixed(2)+' mm':
     t.key==='LAxle'?'입구 단차 2 mm':t.through&&t.penetration>t.depth?'돌출 '+(t.penetration-t.depth).toFixed(2)+' mm':'';
   const {manual,inserts}=DATA.fastening;
   Q('tapSpec').innerHTML='<div>'+prep+'</div>'+
     '<div><span>볼트 방향 '+direction+'</span><span>'+(t.through?'관통 길이 ':'막힌 구멍 깊이 ')+t.depth.toFixed(2)+' mm</span>'+(extra?'<span>'+extra+'</span>':'')+'</div>'+
     '<div><span>볼트 M3×'+t.length+'</span><span>진입 '+t.penetration.toFixed(2)+' mm</span><span>물림 '+t.engagement.toFixed(2)+' mm</span></div>'+
     '<div class="tapKey">전신<span>○ 손탭 '+manual+'</span><span>◇ 인서트 '+inserts+'</span><span>◎ 선택 위치</span></div>';
   Object.assign(Q('tapSpec').dataset,{hole:t.key,part:part(),metric:t.metric,kind:t.kind,through:t.through,depth:t.depth,pilot:t.pilot_diameter,
     socket:t.socket_depth??'',length:t.length,penetration:t.penetration,engagement:t.engagement});
   Q('count').textContent=kind(t)+' · '+t.part
 }
 function orient(){
   const [x,y,z]=current().s;
   view.heading=z?0:Math.atan2(-x,y);
   view.pitch=z?-z*(Math.PI/2-.00005):0;
   Q('angle').value='orbit'
 }
 function frame(){
   frameView(new Set([part()]));
   view.scale=.92;view.dirty=true
 }
 function draw(ctx,xy,w,h){
   const small=w<560;
   const here=current(),normal=here.s;
   targets=[];
   ctx.save();
   const drawPoint=(t,i)=>{
     if(t.s.some((v,j)=>v!==normal[j]))return;
     const p=v3(...(unit==='leg'?localAt('FR',...t.p):t.p));
     const [x,y]=xy(p),active=i===selected;
     const insert=t.kind==='insert';
     const r=limit((insert?2.1:1.52)*h*view.scale/view.span+2.6,small?4:5,small?11:16);
     targets.push({x,y,i,r});
     ctx.beginPath();
     if(insert){
       const q=1.26*r;
       ctx.moveTo(x-q,y);ctx.lineTo(x,y-q);ctx.lineTo(x+q,y);ctx.lineTo(x,y+q);ctx.closePath()
     }else ctx.arc(x,y,r,0,Math.PI*2);
     ctx.lineJoin='round';ctx.strokeStyle='#fffffff5';ctx.lineWidth=4;ctx.stroke();
     ctx.strokeStyle=insert?brass:teal;ctx.lineWidth=2;ctx.stroke();
     if(active){
       const halo=r*(insert?1.26:1)+4;
       ctx.beginPath();ctx.arc(x,y,halo,0,Math.PI*2);
       ctx.strokeStyle='white';ctx.lineWidth=4;ctx.stroke();ctx.strokeStyle=red;ctx.lineWidth=2;ctx.stroke();
       const tag=t.key;
       ctx.font='bold '+(small?11:13)+'px Consolas,monospace';
       const m=ctx.measureText(tag).width/2+9;
       const dx=limit(x+(x<w*.5?-1:1)*(m+24),m+6,w-m-6);
       const dy=limit(y+(y>h*.5?1:-1)*(r+21),small?72:89,h-Q('tapSpec').offsetHeight-32);
       const len=Math.hypot(dx-x,dy-y);
       if(len<halo+15||x<0||x>w||y<0||y>h)return;
       ctx.beginPath();ctx.moveTo(x+(dx-x)*halo/len,y+(dy-y)*halo/len);ctx.lineTo(dx,dy);
       ctx.strokeStyle='#fff';ctx.lineWidth=3.6;ctx.stroke();ctx.strokeStyle=red;ctx.lineWidth=1.6;ctx.stroke();
       ctx.beginPath();ctx.roundRect(dx-m,dy-11,2*m,22,5);ctx.fillStyle=red;ctx.fill();
       ctx.strokeStyle='#fff';ctx.lineWidth=1.5;ctx.stroke();
       ctx.fillStyle='white';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(tag,dx,dy+.6)
     }
   };
   for(let i=0;i<holes.length;i++)if(i!==selected)drawPoint(holes[i],i);
   drawPoint(here,selected);
   ctx.restore()
 }
 function pick(event){
   const box=surface.getBoundingClientRect();
   const x=event.clientX-box.left,y=event.clientY-box.top;
   const nearest=targets.map(t=>({...t,d:Math.hypot(x-t.x,y-t.y)})).sort((a,b)=>a.d-b.d)[0];
   if(nearest&&nearest.d<Math.max(15,nearest.r+7))change(nearest.i)
 }
 return {part,open,controls,draw,pick,heading,orient,frame}
})();
