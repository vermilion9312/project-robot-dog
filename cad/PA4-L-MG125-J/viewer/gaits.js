// Plot actual stance intervals. The last sample repeats the first one.
const gaitUI=(()=>{
 const order=['FR','FL','RR','RL'];
 const bar=Q('gaitPane'),cursor=Q('phaseSeek'),lanes=Q('phaseRows');
 const labels=Q('gaitKeys');
 const levelIcon='<svg aria-hidden="true" width="18" height="12" viewBox="0 0 18 12" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><path d="M1 6h5m6 0h5"/><circle cx="9" cy="6" r="3"/></svg>';
 labels.innerHTML=strides.map(([id,name,desc])=>
   '<button type="button" data-gait="'+id+'" title="'+desc+'" aria-label="'+name+' · '+desc+'">'+(id==='levelWalk'?levelIcon:'')+name+'</button>'
 ).join('');
 labels.onclick=e=>{
   const b=e.target.closest('button');
   if(!b||b.dataset.gait===mode)return;
   const r=Q('routine'),playing=state.active;
   r.value=b.dataset.gait;r.dispatchEvent(new Event('change'));
   if(playing)Q('play').click()
 };
 cursor.oninput=()=>{pause();seek(+cursor.value)};
 function bind(){
   bar.hidden=!isForward(mode);
   if(bar.hidden)return;
   for(const key of labels.children)press(key,key.dataset.gait===mode);
   Q('periodLabel').textContent=worldPath[0].distance.toFixed(0)+' mm / '+period.toFixed(1)+' s';
   const s=DATA.loadData.modes[mode].stroke;
   const used=100*Math.max(s.spring.utilization,s.tension.utilization);
   Q('strokeTag').textContent='최대 신장 '+used.toFixed(1)+'% / 권장 70%';
   Q('strokeSmall').textContent='신장 '+used.toFixed(1)+'% / 70%';
   bar.dataset.over=String(used>70+1e-7);
   cursor.max=last;
   lanes.innerHTML=order.map(id=>{
     let start=-1,parts='';
     for(let i=0;i<=last;i++){
       const contact=i<last&&worldPath[i].contacts.includes(id);
       if(contact&&start<0)start=i;
       if(!contact&&start>=0){
         parts+='<i style="left:'+100*start/last+'%;width:'+100*(i-start)/last+'%"></i>';
         start=-1
       }
     }
     return '<div data-leg="'+id+'"><b title="'+regionNames[id]+'">'+id+'</b><span>'+parts+'</span></div>'
   }).join('')
 }
 function show(f){
   if(bar.hidden||!f)return;
   const active=f.contacts;
   Q('stanceCount').textContent=active.length?active.length+'발 접지':'공중 구간';
   for(const row of lanes.children)row.dataset.planted=String(active.includes(row.dataset.leg));
   cursor.value=state.frame;
   cursor.setAttribute('aria-valuetext',(period*state.frame/last).toFixed(2)+'초, '+(active.length?active.map(k=>regionNames[k]).join(', ')+' 접지':'네 발 모두 공중'));
   lanes.style.setProperty('--phase',state.frame/last)
 }
 return {bind,show}
})();
