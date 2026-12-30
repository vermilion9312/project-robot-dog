const cursor=new T.Raycaster(),touches=new Map(),tip=Q('tip');
function hitAt(event){
  const bounds=surface.getBoundingClientRect();
  if(state.page==='whole'&&state.mask==='reducer'&&!state.solo&&Q('annotations').dataset.gearCuts)
    return jointSection.reducerHit(event.clientX-bounds.left,event.clientY-bounds.top);
  const point=new T.Vector2(2*(event.clientX-bounds.left)/bounds.width-1,1-2*(event.clientY-bounds.top)/bounds.height);

  cursor.setFromCamera(point,eye);
  const objects=bodies.filter(b=>b.object.visible&&!b.muted).map(b=>b.object);
  return cursor.intersectObjects(objects,false)[0]?.object.name||''
}
function zoom(mult){
  tip.hidden=true;
  view.scale=limit(view.scale*mult,.28,28);
  view.dirty=true
}
function rotate(dx,dy){
  Q('angle').value='orbit';
  view.heading-=(dx)*.007;view.pitch=limit(view.pitch+dy*.007,-1.5707,1.5707);view.dirty=true
}
function shift(dx,dy){
  const factor=view.span/view.scale/surface.clientHeight;
  view.center.add(v3((-dx)*factor,dy*factor,0).applyQuaternion(eye.quaternion));view.dirty=true
}
let drag=null,hoverTick=0;
surface.oncontextmenu=e=>e.preventDefault();
surface.onpointerdown=e=>{
  tip.hidden=true;surface.setPointerCapture(e.pointerId);
  touches.set(e.pointerId,[e.clientX,e.clientY]);
  drag=touches.size===1?{dist:0,pan:e.button!==0||e.shiftKey}:null
};
surface.onpointermove=e=>{
  if(!touches.has(e.pointerId)){
    if(e.pointerType!=='mouse'||state.active||state.tapping)return;
    if(performance.now()-hoverTick<48)return;
    hoverTick=performance.now();
    const id=hitAt(e);
    if(!id){tip.hidden=true;return}
    const obj=byID.get(id).info,r=viewport.getBoundingClientRect();
    tip.textContent=obj.name;tip.hidden=false;
    tip.style.left=limit(e.clientX-r.left+15,4,r.width-tip.offsetWidth-4)+'px';
    tip.style.top=limit(e.clientY-r.top+13,4,r.height-tip.offsetHeight-4)+'px';
    return
  }
  const [x,y]=touches.get(e.pointerId),dx=e.clientX-x,dy=e.clientY-y;
  const here=[e.clientX,e.clientY];
  touches.set(e.pointerId,here);
  if(touches.size===2){
    const other=Array.from(touches.values()).find(p=>p!==here);
    const previous=Math.hypot(x-other[0],y-other[1]);
    zoom(Math.hypot(e.clientX-other[0],e.clientY-other[1])/Math.max(1,previous));
    shift(dx*.5,dy*.5);return
  }
  if(!drag)return;
  drag.dist+=Math.abs(dx)+Math.abs(dy);
  if(drag.dist>3){
    if(drag.pan)shift(dx,dy);else rotate(dx,dy)
  }
};
surface.onpointerup=e=>{
  touches.delete(e.pointerId);
  if(drag&&drag.dist<=3&&!drag.pan){if(state.tapping)tapping.pick(e);else choose(hitAt(e))}
  drag=null
};
surface.onpointercancel=e=>{touches.delete(e.pointerId);drag=null};
surface.onpointerleave=()=>tip.hidden=true;
surface.addEventListener('wheel',e=>{e.preventDefault();zoom(Math.exp(-e.deltaY*.0013))},{passive:false});
surface.onkeydown=e=>{
  const arrows={ArrowRight:[20,0],ArrowLeft:[-20,0],ArrowDown:[0,-20],ArrowUp:[0,20]};
  if(arrows[e.key])rotate(...arrows[e.key]);
  else if(e.key==='Home')Q('fit').click();
  else if(e.key==='Escape')choose('');
  else if(['+','=','-'].includes(e.key))zoom(e.key==='-'?.83:1.2);
  else return;
  e.preventDefault()
};
Q('plus').onclick=()=>zoom(1.24);
Q('minus').onclick=()=>zoom(1/1.24);

function animate(time){
 if(state.page==='spring')springUI.tick(time);
 if(state.active){
   const length=period*1000/state.speed;
   const elapsed=Math.max(0,time-state.start);
   const full=repeating?Math.floor(elapsed/length):0;
   if(full){state.start+=full*length;if(tracks(mode))laps+=full}
   const next=limit(Math.floor((elapsed-full*length)*last/length),0,last);
   if(next!==state.frame||full)seek(next);
   if(next===last&&!repeating)pause()
 }
 if(view.dirty)paint();
 requestAnimationFrame(animate)
}
document.addEventListener('visibilitychange',()=>{if(document.hidden){pause();springUI.stop()}});
window.addEventListener('keydown',e=>{
 if(e.key!=='Escape')return;
 if(!Q('parts').hidden)catalog(false);
 else{choose('');fit()}
});
activate();
if(studio){direction(new URLSearchParams(location.search).get("photo"));fit()}
new ResizeObserver(()=>{
 if(viewport.clientWidth===view.width&&viewport.clientHeight===view.height)return;
 resizeSurface();fit();if(view.dirty)paint()
}).observe(viewport);
Q('loading').hidden=true;
requestAnimationFrame(animate);
