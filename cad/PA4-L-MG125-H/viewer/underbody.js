// Neutral underside inspection. Each layer filters real assembly parts in place.
const belly=(()=>{
 const routes=['underbody','splice','motorMounts'];
 const geometry=DATA.layout.underbody,{G,H}=DATA.printMass;
 const deck='underbody',joint='splice',mount='motorMounts';
 const names=['하부 전체','중앙 연결부','모터 받침'];
 const headingText=['하부 보강','F19 중앙 연결부','어깨 모터 받침'];
 const teal='#006b70',red='#ad2d31',ink='#233640';
 const pins={splice:[],dock:[],edge:[]};
 for(const b of bodies){
   if(/^B_Splice/.test(b.info.id))pins.splice.push(b);
   if(/^B_Dock/.test(b.info.id))pins.dock.push(b);
   if(/^B_(Wing|End)/.test(b.info.id))pins.edge.push(b)
 }
 if(pins.splice.length!==8||pins.dock.length!==16||pins.edge.length!==8)throw Error('하부 체결점 수가 다릅니다.');
 const open=(key=deck)=>{if(location.hash==='#'+key)activate();else location.hash=key};
 function controls(){
   const here=state.underbody;
   const select=routes.map((key,i)=>button('belly-'+key,names[i],'data-belly="'+key+'" aria-pressed="'+(key===here)+'"')).join('');
   const tools=Q('tools');
   tools.innerHTML=button('returnWhole','← 전신')+cluster(select)+
     (here===mount?button('bareMounts','모터 숨기기','aria-pressed="false"'):'')+
     (here===deck?button('deckCut','바닥 단면'):'')+button('markBottom','위치 표시','aria-pressed="true"')+button('massInfo','중량 변화')+button('bellyTaps','탭 위치');
   if(here===deck)Q('deckCut').onclick=()=>floorSection.open();
   Q('bellyTaps').onclick=()=>tapping.open(here===mount?'P02_Cradle':here===joint?'F19_Keel':'F01_Front');
   Q('returnWhole').onclick=()=>open('whole');
   for(const key of routes)Q('belly-'+key).onclick=()=>open(key);
   Q('massInfo').onclick=()=>loadUI.open('mass');
   Q('markBottom').onclick=()=>{
     if(Q('angle').value!=='underbody'||state.id||state.solo||state.filtered||Math.abs(view.scale-1)>.001){
       state.filtered=false;choose('');Q('angle').value='underbody';fit();state.labels=true
     }else state.labels=!state.labels;
     press(Q('markBottom'),state.labels);view.dirty=true
   };
   if(here===mount)Q('bareMounts').onclick=()=>{
     state.bare=!state.bare;press(Q('bareMounts'),state.bare);
     Q('bareMounts').textContent=state.bare?'모터 표시':'모터 숨기기';
     choose('');fit()
   }
 }
 function visible(p){
   const here=state.underbody;
   if(here===joint)return p.id==='F19_Keel'||/^[BW]_Splice/.test(p.id);
   if(!legPart.test(p.id))return here===deck||(!state.bare&&/^[BW]_Dock/.test(p.id));
   const id=p.id.slice(3);
   if(/^P0[12]_/.test(id))return true;
   if(state.bare)return false;
   return /^(P03_Flank|[RHK]_(Servo|Ear|Spline|Horn)|[BW]_(?:[RHK]Ear|Flank|Mount))/.test(id)
 }
 function tint(b){
   const id=b.info.id;
   if(id==='F19_Keel')b.coat.color.set(red);
   if(state.underbody===mount){
     if(/_P01_Dock$/.test(id))b.coat.color.set('#15767b');
     if(/_P02_Cradle$/.test(id))b.coat.color.set('#ce3839')
   }
 }
 const delta=(...ids)=>{
   const grams=ids.reduce((s,k)=>s+H[k]-G[k],0);
   return (grams>0?'+':'')+grams.toFixed(2)+' g'
 };
 function heading(){
   const here=state.underbody;
   Q('title').textContent=headingText[routes.indexOf(here)];
   Q('eyebrow').textContent='MG125-H   /   아래에서 본 모습';
   const d=geometry;
   Q('count').textContent=here===deck?'평면 바닥 '+d.skin.toFixed(1)+' mm  ·  볼트 '+d.headCount+'개 모두 '+d.recess.toFixed(2)+' mm 안쪽  ·  G 대비 전신 출력물 '+delta('whole'):
     here===joint?'바닥판 안쪽 연결판 '+d.splice.toFixed(1)+' mm  ·  M3 직접 탭 8곳  ·  G 대비 '+delta('F19'):
     'P01 벌림축 기둥 '+d.columnWidth.toFixed(1)+' × '+d.columnDepth.toFixed(1)+' mm  ·  P02 모터 장착부 M3 직접 탭  ·  네 다리 G 대비 '+delta('P01','P02')
 }
 let topLeft,lowerRight;
 function frame(box,d,w,h){
   const small=w<650;
   const a=Math.min(h*.32,small?105:135),b=Math.min(h*.31,small?103:116);
   const margin=small?14:Math.min(100,w*.075);
   view.span=Math.max(d.x*h/(w-2*margin),d.y*h/(h-a-b));
   view.center.copy(box.getCenter(v3()));
   view.center.y+=view.span*(a-b)/(2*h);
   view.center.applyQuaternion(eye.quaternion);view.scale=1;view.dirty=true;
   topLeft=v3(box.min.x,box.max.y,0).applyQuaternion(eye.quaternion);
   lowerRight=v3(box.max.x,box.min.y,0).applyQuaternion(eye.quaternion)
 }
 function annotate(ctx,xy,w,h){
   const layer=Q('annotations'),here=state.underbody;
   delete layer.dataset.underside;delete layer.dataset.mounts;delete layer.dataset.shown;delete layer.dataset.headCount;
   if(!here||!state.labels||state.solo||state.id||state.filtered||!topLeft||
      Q('angle').value!=='underbody'||view.scale>1.001)return;
   const [x0,y0]=xy(topLeft),[x1,y1]=xy(lowerRight),small=w<650;
   if(x0<1||x1>w-1||y0<(small?91:101)||y1>h-(small?85:75))return;
   layer.dataset.underside=here;
   layer.dataset.mounts=String(bodies.filter(b=>b.object.visible&&/_P0[12]_/.test(b.info.id)).length);
   layer.dataset.shown=String(bodies.filter(b=>b.object.visible).length);
   ctx.save();ctx.font='bold '+(small?11:14)+'px "Malgun Gothic",sans-serif';
   ctx.textAlign='center';ctx.textBaseline='middle';ctx.lineCap='round';
   const top=y0-(small?19:27),bottom=y1+(small?19:27),span=x1-x0;
   const target=b=>xy(b.mid);
   const pt=(x,y)=>xy(v3(x,y,geometry.faceZ));
   const mm=h*view.scale/view.span;
   function ring(p,r,c){
     ctx.beginPath();ctx.arc(...p,r,0,Math.PI*2);ctx.strokeStyle='#fffe';ctx.lineWidth=small?2.1:3.4;ctx.stroke();
     ctx.strokeStyle=c;ctx.lineWidth=small?1.05:1.8;ctx.stroke()
   }
   function label(p,x,y,text,color){
     const pad=small?6:9,l=ctx.measureText(text).width/2+pad,k=small?10:14;
     x=limit(x,l+4,w-4-l);
     ctx.beginPath();ctx.moveTo(...p);ctx.lineTo(x,y);
     ctx.strokeStyle='#fff';ctx.lineWidth=small?2.6:3.8;ctx.stroke();
     ctx.strokeStyle=color;ctx.lineWidth=small?1.14:1.6;ctx.stroke();
     ctx.fillStyle=color;ctx.beginPath();ctx.arc(...p,small?2.6:3.7,0,Math.PI*2);
     ctx.fill();ctx.strokeStyle='#fff';ctx.lineWidth=1.4;ctx.stroke();
     ctx.beginPath();ctx.roundRect(x-l,y-k,2*l,2*k,5);ctx.fill();ctx.lineWidth=2;ctx.stroke();
     ctx.fillStyle='#fff';ctx.fillText(text,x,y+.4)
   }
   const center=(x0+x1)*.5;
   if(here===deck){
     // Actual bolt axes indicate the covered F19 plate, not a floating overlay.
     const rad=Math.max(mm*geometry.bore*.5,3.3);
     for(const b of pins.splice)ring(target(b),rad,red);
     for(const b of pins.dock)ring(target(b),rad,teal);
     for(const b of pins.edge)ring(target(b),rad,'#b26a12');
     layer.dataset.headCount=String([...pins.splice,...pins.dock,...pins.edge].filter(b=>b.object.visible).length);
     const unit=' '+geometry.skin.toFixed(1)+' mm';
     label(pt(-99.95,-18.75),x0+.19*span,top,'F02 후방'+unit,ink);
     label(target(byID.get('B_SpliceF3')),center,top,small?'F19 · 8곳':'F19 연결부 · 8곳',red);
     label(pt(102.69,-17.94),x1-.19*span,top,'F01 전방'+unit,ink);
     label(target(byID.get('B_DockR4')),x0+.23*span,bottom,small?'후방 어깨 · 8':'후방 어깨 · 좌우 각 4곳',teal);
     label(target(byID.get('B_WingF2')),center,bottom,small?'외장 · 8':'범퍼·측면 외장 8곳','#a46013');
     label(target(byID.get('B_DockF8')),x1-.23*span,bottom,small?'전방 어깨 · 8':'전방 어깨 · 좌우 각 4곳',teal)
   }else if(here===joint){
     label(target(byID.get('B_SpliceR3')),center-Math.max(span*.34,small?49:72),top,'F02 후방',ink);
     label(target(byID.get('B_SpliceF3')),center+Math.max(span*.34,small?49:72),top,'F01 전방',ink);
     label(pt(0,38),center,bottom,'F19 연결판 '+geometry.splice.toFixed(1)+' mm',red)
   }else{
     for(const a of ['F','R']){
       const x=center+(a==='F'?1:-1)*span*.285;
       // The P02 label targets an ear seat, and P01 targets the frame rail.
       const pos=(leg,x,y,z)=>xy(v3(...localAt(a+leg,x,y,z)));
       label(pos('R',pinions.H[0],-73.9+armInset,pinions.H[2]-35),x,top,'P02 · H / K',red);
       label(pos('L',48.7,-40.2,-20.6),x,bottom,'P01 · R',teal)
     }
   }
   ctx.restore()
 }
 return {routes,open,controls,visible,tint,heading,frame,annotate}
})();
