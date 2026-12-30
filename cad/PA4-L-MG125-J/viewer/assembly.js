// A disjoint parts schedule imported from the assembly plan.
// Visibility and callouts refer to the same neutral solids as the section tool.
const assembly=(()=>{
 const plan=DATA.assemblySteps;
 const ord=n=>String(n+1).padStart(2,'0');
 const owners=new Map(),list=Q('assemblyList'),panel=Q('assemblyPanel');
 const steps=plan.map((row,i)=>{
   const el=document.createElement('button');
   el.type='button';el.dataset.step=i;el.innerHTML='<b>'+ord(i)+'</b><span>'+escapeName(row.title)+'</span>';
   el.onclick=()=>change(i);list.appendChild(el);
   for(const key of row.parts)owners.set(key,i);
   const inserts=row.parts.filter(id=>byID.get(id).info.category==='insert').length;
   // A receiver may take both inserts and cut threads. Open a hole used in
   // this step even when the receiver was installed many steps earlier.
   const keys=new Set(row.parts.map(id=>id.replace(/^(FR|FL|RR|RL)_/,'').replace(/^[BI]_/,'')));
   const receiver=row.tap?.replace(/^(FR|FL|RR|RL)_/,'');
   const target=[...DATA.tapGuide.leg,...DATA.tapGuide.frame].find(h=>(h.part===receiver||h.key===receiver)&&keys.has(h.key));
   return {...row,el,added:new Set(row.parts),inserts,target:target?.key||receiver||''}
 });
 let step=0,onlyNew=false,highlight=true,wholeFit=false;
 const current=()=>steps[step];
 const splitModules=()=>step>=owners.get('FR_P02_Cradle')&&step<owners.get('FR_G_RSector');
 const looseLegs=()=>step>=owners.get('FL_P01_Dock')&&step<owners.get('B_DockF1');
 function offset(id,m){
   if(splitModules()&&owners.get(id)>=owners.get('FR_P02_Cradle'))m[14]+=78;
   if(looseLegs()&&legPart.test(id))m[13]+=(id[1]==='R'?-1:1)*62
 }
 const visible=id=>onlyNew?current().added.has(id):owners.get(id)<=step;
 const color=new T.Color('#007f80'),gray=new T.Color('#81888c'),brass=new T.Color('#da9324');
 const mark=b=>b.info.category==='insert'?brass:color;
 function tint(b){
   if(!highlight)return;
   if(current().added.has(b.info.id)){
     b.coat.color.copy(mark(b));b.coat.emissive.set(mark(b)===brass?'#422400':'#003033');
     b.coat.metalness=.10
   }else{
     b.coat.color.lerp(gray,.27)
   }
 }
 function caption(){
   const row=current(),n=bodies.filter(b=>b.object.visible).length;
   const count=row.parts.length;
   const marked=highlight?bodies.filter(b=>b.object.visible&&row.added.has(b.info.id)&&b.coat.color.equals(mark(b))):[];
   Object.assign(panel.dataset,{visible:n,highlighted:marked.length,brass:marked.filter(b=>mark(b)===brass).length});
   Q('eyebrow').textContent='MG125-J   /   '+ord(step)+' · '+steps.length;
   Q('title').textContent=onlyNew?'이번 단계만':splitModules()?'두 받침 분리 표시':looseLegs()?'결합 전 배치':wholeFit?'현재까지 조립':'조립 위치';
   const legend='청록색 · 새 형상 '+(count-row.inserts)+'개'+(row.inserts?'　황금색 · 인서트 '+row.inserts+'개':'');
   Q('count').textContent=(highlight&&count?legend:'표시 중인 형상 '+n+'개')+'　/　누적 '+panel.dataset.installed+'개';
   Q('count').title='CAD 솔리드 수 기준입니다. 베어링처럼 여러 솔리드로 구성된 구매품은 부품표에서 수량을 확인하세요.';
   press(Q('showAdded'),onlyNew);press(Q('markAdded'),highlight);
   press(Q('fitStage'),!wholeFit);press(Q('fitAllStages'),wholeFit)
 }
 function frame(){
   const row=current();
   const target=onlyNew?[...row.parts]:wholeFit||splitModules()||step===steps.length-1?[]:[...row.parts,...(row.focus||[])].filter(visible);
   frameView(target.length?new Set(target):null);
   if(target.length&&!onlyNew)view.scale=.88
 }
 function repaint(){
   state.id='';state.solo=false;state.filtered=false;Q('tip').hidden=true;
   update();fit()
 }
 function label(id,value){
   const node=Q(id);
   node.textContent=Array.isArray(value)?value.join(' · '):value||'';
   node.hidden=!value||value.length===0
 }
 function change(index,url=true){
   step=limit(index,0,steps.length-1);onlyNew=false;wholeFit=false;
   const row=current(),n=steps.length;
   for(const [i,s] of steps.entries()){
     s.el.setAttribute('aria-current',i===step?'step':'false');
     s.el.classList.toggle('done',i<step)
   }
   Q('assemblyIndex').textContent='조립 순서';
   Q('assemblyFraction').textContent=ord(step)+' / '+n;
   const progress=Q('assemblyProgress');progress.max=n;progress.value=step+1;
   label('assemblyTitle',row.title);
   label('assemblyText',row.text);
   label('assemblyHardware',row.hardware);
   label('assemblyNote',row.note);
   Q('assemblyDetail').scrollTop=0;
   Q('stepTaps').textContent=row.target?'가공 위치 · '+row.target:'탭·인서트';
   Q('stepTaps').onclick=()=>tapping.open(row.target,step+1);
   Q('prevStage').disabled=step===0;
   Q('nextStage').textContent=step+1===n?'동작 시험 →':'다음 →';
   Q('showAdded').disabled=!row.parts.length;
   Q('markAdded').disabled=!row.parts.length;
   Object.assign(panel.dataset,{stage:step+1,total:n,added:row.parts.length,installed:steps.slice(0,step+1).reduce((s,t)=>s+t.parts.length,0)});
   const cam=cameraAngles[row.camera]?row.camera:'hero';
   direction(cam);resizeSurface();repaint();
   const box=list.getBoundingClientRect(),item=row.el.getBoundingClientRect();
   if(item.top<box.top||item.bottom>box.bottom)list.scrollTop+=item.top-box.top-(box.height-item.height)*.5;
   if(item.left<box.left||item.right>box.right)list.scrollLeft+=item.left-box.left-(box.width-item.width)*.5;
   if(url)try{history.replaceState(null,'','#assembly/'+(step+1))}catch(_){}
 }
 function controls(){
   Q('tools').innerHTML=cluster(button('prevStage','← 이전')+button('nextStage','다음 →','class="red"'))+
     cluster(button('fitStage','단계 맞춤')+button('fitAllStages','누적 전체'))+
     cluster(button('showAdded','새 부품만')+button('markAdded','색상 구분'));
   Q('prevStage').onclick=()=>change(step-1);
   Q('nextStage').onclick=()=>{if(step+1===steps.length)location.hash='walk';else change(step+1)};
   Q('showAdded').onclick=()=>{onlyNew=!onlyNew;wholeFit=false;repaint()};
   Q('markAdded').onclick=()=>{highlight=!highlight;update()};
   Q('fitStage').onclick=()=>{wholeFit=false;direction(current().camera||'hero');repaint()};
   Q('fitAllStages').onclick=()=>{wholeFit=true;onlyNew=false;direction('hero');repaint()}
 }
 function start(page){
   highlight=true;
   const num=Number(page.split('/')[1]);
   change(Number.isInteger(num)&&num>0?num-1:0,false)
 }
 function reveal(id){
   if(!visible(id))change(owners.get(id))
 }
 return {controls,start,reveal,caption,frame,visible,tint,offset}
})();
