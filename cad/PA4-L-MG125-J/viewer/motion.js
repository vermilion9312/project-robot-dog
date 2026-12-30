// MG125. Solve the rocker and shin from two circle intersections, in mm.
const referenceFrames=frames.slice(), axisNames=['벌림','허벅지','크랭크'];
const strides=[
 ['gaitCrawl','Crawl','한 발씩 이동'],['walk','Walk','전진 걷기'],['levelWalk','Level Walk','수평 직진'],
 ['gaitTrot','Trot','대각선 두 발씩'],['gaitPace','Pace','같은 쪽 두 발씩'],
 ['bound','Bound','앞·뒷발 교대'],['gallop','Gallop','앞뒤 순차 착지']
];
const strideName=Object.fromEntries(strides.map(([id,name])=>[id,name]));
const isForward=id=>Object.hasOwn(strideName,id)||id==='crawl';
const motionMenu=[
 ['전진 보행',strides.map(([id,name,desc])=>[id,name+' · '+desc])],
 ['인사와 놀이', [['wave','앞발 흔들어 인사'],['bow','기지개 켜기'],['scrape','앞발로 땅 긁기'],['look','두리번거리기'],['pushup','팔굽혀펴기'],['sway','좌우로 흔들기'],['orbit','엉덩이 돌리기'],['dance','리듬 댄스']]],
 ['이동과 자세',[['crawl','낮은 포복 걷기'],['back','뒤로 걷기'],['left','왼쪽 옆걸음'],['right','오른쪽 옆걸음'],['turnleft','왼쪽으로 돌기'],['turnright','오른쪽으로 돌기'],['sit','앉기 · 일어서기']]],
 ['다리 동작 시험',[['trot','대각선 교대 들기'],['cycle','한 발씩 순서대로'],['pace','좌우 교대 들기'],['front','앞발 번갈아 들기'],['lift','네 발 동시에 들기'],['squat','몸 낮추기'],['trim','기립 자세 전환'],['single','선택 다리 들기']]],
 ['관절별 시험',[['roll','벌림축 시험'],['hip','허벅지축 시험'],['knee','무릎 구동축 시험'],['manual','직접 조절']]]
];
const motions=motionMenu.flatMap(x=>x[1]);
const motionNames=Object.fromEntries(motions);
const tracks=(key)=>isForward(key)||['back','left','right'].includes(key);
const turning=(key)=>['turnleft','turnright'].includes(key);
const fixedPath=(key)=>Object.hasOwn(DATA.routines,key)||key==='walk'||key==='sit';
const criticalCase=()=>motions.map(([id])=>id).filter(id=>DATA.loadData.modes[id].edge&&!DATA.loadData.modes[id].dynamic)
 .sort((a,b)=>DATA.loadData.modes[b].edge.extreme-DATA.loadData.modes[a].edge.extreme)[0]||'walk';
const routeMode=()=>!location.hash||location.hash==='#motion'?'walk':location.hash==='#critical'?criticalCase():['#margins','#edge'].includes(location.hash)?'walk':Object.hasOwn(motionNames,location.hash.slice(1))?location.hash.slice(1):'wave';
const previewFrames={wave:40,look:25,bow:40,scrape:26,pushup:24,dance:34,orbit:36,sway:36,walk:12,levelWalk:12,crawl:12,gaitCrawl:12,gaitTrot:12,gaitPace:12,bound:12,gallop:12,back:12,left:12,right:12,turnleft:60,turnright:60,sit:72};
let laps=0;
function motionView(){
 if(state.zone||!fixedPath(mode))return;
 const angle=turning(mode)?[.6,1.03]:['left','right','dance','look','sway'].includes(mode)?[1.15,.43]:
             mode==='orbit'?[-.78,.50]:['wave','scrape'].includes(mode)?[.77,.20]:[.56,.25];
 direction('right');view.heading=angle[0];view.pitch=angle[1];Q('angle').value='orbit';
}
function motionTitle(){
 const n=motions.findIndex(([k])=>mode===k);
 Q('title').textContent=motionNames[mode];
 Q('eyebrow').textContent=(strideName[mode]?'GAIT':'MOTION')+'   /   '+String(n+1).padStart(2,'0')+'  ·  '+String(strideName[mode]?strides.length:motions.length).padStart(2,'0');
}
const localLegs=Object.fromEntries(regionKeys.map(k=>[k,[0,0,0]]));
const neutral=()=>[0,0,0];
let samples=[],mode='walk',selectedLeg='FR',repeating=true,amplitude=1;
function localFK(angles){
 const [r,h,k]=angles.map(q=>q*Math.PI/180);
 const rot=(p,t)=>[p[0]*Math.cos(t)+p[1]*Math.sin(t),p[1]*Math.cos(t)-p[0]*Math.sin(t)];
 const add=(u,v)=>[u[0]+v[0],u[1]+v[1]],sub=(u,v)=>[u[0]-v[0],u[1]-v[1]];
 const angle=(u,v)=>Math.atan2(u[1]*v[0]-u[0]*v[1],u[0]*v[0]+u[1]*v[1]);
 function circle(d,r2,b2){
   const t=Math.hypot(...d),a=(r2+t*t-b2)/(2*t),b=Math.sqrt(Math.max(0,r2-a*a));
   if(r2-a*a<-.0001)throw Error('링크의 조립 가능 범위를 벗어났습니다.');
   return [(a*d[0]-b*d[1])/t,(a*d[1]+b*d[0])/t]
 }
 const n=rot([-57,-99],h),aa=add([43,0],rot([0,17],k)),bb=circle(aa,965,757);
 const rr=angle([17,26],bb),rc=angle([-26,9],sub(bb,aa)),p=rot([-27,20],rr);
 const b=[-21,119-Math.sqrt(109*109-51*51)],q=add(n,circle(sub(p,n),b[0]*b[0]+b[1]*b[1],109*109));
 const ph=angle(b,sub(q,n)),th=angle([-51,-Math.sqrt(109*109-51*51)],sub(q,p));
 const translation=(x,y,z)=>new T.Matrix4().makeTranslation(x,y,z);
 const rotAt=(p,a,x=false)=>translation(...p)
    .multiply(x?new T.Matrix4().makeRotationX(a):new T.Matrix4().makeRotationY(a))
    .multiply(translation(...p.map(u=>-u)));
 const out={Base:new T.Matrix4(),Hip:rotAt([0,...rollPivot],r,true)};
 function place(g,t,offset=[0,0]){
    out[g]=out.Hip.clone().multiply(translation(offset[0],0,offset[1])).multiply(new T.Matrix4().makeRotationY(t))
 }
 place('Thigh',h);place('Crank',k,sub([43,0],rot([43,0],k)));
 place('Coupler',rc,sub(aa,rot([43,17],rc)));place('Rocker',rr);
 place('Shin',ph,sub(n,rot([-57,-99],ph)));place('Link',th,sub(p,rot([-27,20],th)));
 out.RInput=rotAt(pinions.R,driveRatio[0]*r,true);
 out.HInput=out.Hip.clone().multiply(rotAt(pinions.H,driveRatio[1]*h));
 out.KInput=out.Hip.clone().multiply(rotAt(pinions.K,driveRatio[2]*k));
 function elastic(label,g0,g1,a,b,ax,neck){
   const p=a.clone().applyMatrix4(out[g0]),q=b.clone().applyMatrix4(out[g1]);
   const U=b.clone().sub(a),V=q.clone().sub(p),la=U.length(),lb=V.length();
   const basis=(i,j)=>new T.Matrix4().makeBasis(i.normalize(),j,i.clone().cross(j));
   const past=basis(U,ax).transpose(),now=basis(V,ax.applyMatrix4(new T.Matrix4().extractRotation(out[g0])));
   const rot=now.clone().multiply(past);
   const coil=now.scale(v3((lb-2*neck)/(la-2*neck),1,1)).multiply(past);
   const align=(m,x,y)=>m.setPosition(y.clone().sub(x.clone().applyMatrix4(m)));
   out[label+'_SpringEnd0']=align(rot.clone(),a,p);
   out[label+'_SpringEnd1']=align(rot.clone(),b,q);
   out[label+'_Eye0']=out[label+'_SpringEnd0'].clone();
   out[label+'_Eye1']=out[label+'_SpringEnd1'].clone();
   out[label+'_Spring']=align(coil,a.addScaledVector(U,neck),p.addScaledVector(V,neck));
 }
 for(const [label,s] of [['Roll',DATA.loadData.spring],['Knee',DATA.loadData.tension]]){
   const [[g0,a],[g1,b]]=s.anchors;
   elastic(label,g0,g1,v3(...a),v3(...b),label==='Roll'?v3(1,0,0):v3(0,1,0),label==='Roll'?7:9)
 }
 return out
}
// Both hook spans are measured inside the eyes on 6 mm pin sleeves.
const tendon=(()=>{
 const R=DATA.loadData.spring,HK=DATA.loadData.tension;
 const [[,[,by,bz]],[,[,ry,rz]]]=R.anchors;
 const [[,[hx,,hz]],[,[kx,,kz]]]=HK.anchors;
 const recommended=s=>.7*s.xmax;
 function extension(s,span){
   const mm=span+s.pin-s.L,limit=recommended(s);
   return {mm,limit,used:mm/s.xmax,force:mm>=0?s.P+s.rate*mm:0,ok:mm>=0&&mm<=limit}
 }
 function at(q){
   const [r,h,k]=q.map(a=>a*Math.PI/180);
   const y=(ry-rollPivot[0])*Math.cos(r)-rz*Math.sin(r),z=(ry-rollPivot[0])*Math.sin(r)+rz*Math.cos(r);
   const dy=by-rollPivot[0]-y,dz=bz-z,roll=Math.hypot(dy,dz),arm=(y*dz-z*dy)/roll;
   const x=hx*Math.cos(h)+hz*Math.sin(h),v=hz*Math.cos(h)-hx*Math.sin(h);
   const u=(kx-43)*Math.cos(k)+kz*Math.sin(k),w=kz*Math.cos(k)-(kx-43)*Math.sin(k);
   const X=43+u-x,Z=w-v,length=Math.hypot(X,Z);
   const a=extension(R,roll),b=extension(HK,length);
   const help=[a.force*arm*.001,b.force*.001*(v*X-x*Z)/length,b.force*.001*(u*Z-w*X)/length];
   return {minK:-24+Math.max(0,q[1]-10)*.4,length,roll,safe:a.ok&&b.ok,arm,help,R:a,HK:b}
 }
 function constrained(q){
   // Sample the full path so a slider cannot jump across an excluded angle.
   const n=Math.max(1,Math.ceil(Math.max(...q.map(Math.abs))/.25));
   for(let i=1;i<=n;i++)if(!at(q.map(v=>v*i/n)).safe)return q.map(v=>v*(i-1)/n);
   return q
 }
 return {at,recommended,extension,constrained}
})();
function legMatrices(key,angles){
 const mirror=key[1]==='R'?1:-1;
 const station=new T.Matrix4().makeTranslation(...mounts[key]).scale(v3(1,mirror,1));
 const inv=station.clone().invert(),transforms={};
 for(const [group,m] of Object.entries(localFK(angles))){
   if(group!=='Base')transforms[key+'_'+group]=station.clone().multiply(m).multiply(inv)
 }
 return transforms
}
function poseFor(f){
 const mats={Base:new T.Matrix4()};
 for(const k of regionKeys)Object.assign(mats,legMatrices(k,f[k]));
 return mats
}
function calibration(){
 let peak=0;
 for(const [q,truth] of DATA.checks){
  const model=localFK(q);
  for(const [name,part] of Object.entries(model))for(let i=0;i<3;i++)for(let j=0;j<4;j++){
   peak=Math.max(peak,Math.abs(part.elements[i+4*j]-truth[name][i][j]))
  }
 }
 return peak
}
function trackAt(p){
 const t=limit(p,0,1)*(DATA.angles.length-1),i=Math.min(Math.floor(t),DATA.angles.length-2);
 return DATA.angles[i].map((a,j)=>a+(DATA.angles[i+1][j]-a)*(t-i))
}
function anglesAt(k,t){
 const slot=(st,dur)=>trackAt((t-st)/dur),pulse=Math.sin(Math.PI*t)**2;
 const on=k===selectedLeg;
 switch(mode){
 case 'manual':return [...localLegs[k]];
 case 'cycle':return slot(['FR','RL','FL','RR'].indexOf(k)*.25,.25);
 case 'trot':return slot(k==='FR'||k==='RL'?0:.5,.5);
 case 'pace':return slot(k[1]==='R'?0:.5,.5);
 case 'front':return k[0]==='F'?slot(k==='FR'?0:.5,.5):neutral();
 case 'single':return on?trackAt(t):neutral();
 case 'lift':return trackAt(t);
 case 'squat':return [0,10*pulse,-21*pulse];
 case 'trim':return [5*pulse,12*pulse,8*pulse];
 default:{
   const j=['roll','hip','knee'].indexOf(mode),ar=neutral();
   if(on)ar[j]=[5,10,-18][j]*Math.sin(2*Math.PI*t)*(t<=.5?1:[1,.5,.33][j]);
   return ar;
 }}
}
let worldPath=[];
function rebuildMotion(){
 worldPath=[];
 if(fixedPath(mode)){
   const spec=DATA.routines[mode],path=spec?.frames||DATA.paths[mode],length=path.length-1;
   const sit=mode==='sit',turn=turning(mode),steps=turn?spec.cycles:1;
   last=sit?2*length+16:steps*length;
   period=sit?6:(spec?.seconds||4)*steps;
   const delta=path[length].shift.map((v,j)=>v-path[0].shift[j]);
   for(let i=0;i<=last;i++){
     const lap=Math.min(steps-1,Math.floor(i/length));
     const id=sit?Math.min(i,last-i,length):i-lap*length;
     const f=path[id],shift=[...f.shift],scroll=[0,0,0];
     const theta=turn?lap*path[length].yaw_deg:0;
     const zRot=new T.Matrix4().makeRotationZ(theta*Math.PI/180);
     let R=f.rotation?new T.Matrix4().set(...f.rotation[0],0,...f.rotation[1],0,...f.rotation[2],0,0,0,0,1):
                       new T.Matrix4().makeRotationY((f.pitch_deg||0)*Math.PI/180).multiply(new T.Matrix4().makeRotationX((f.roll_deg||0)*Math.PI/180));
     let feet=f.feet;
     if(turn){
       R.premultiply(zRot);
       new T.Vector3(...shift).applyMatrix4(zRot).toArray(shift);
       feet=Object.fromEntries(regionKeys.map(k=>[k,new T.Vector3(...f.feet[k]).applyMatrix4(zRot).toArray()]));
     }
     // The tracking view subtracts only the camera's travel. Ground markings
     // and planted feet move by the very same vector; no 3-cycle reset.
     if(tracks(mode))for(let j=0;j<2;j++){
       scroll[j]=delta[j]*id/length;
       shift[j]-=scroll[j];
     }
     worldPath.push({...f,shift,feet,R,scroll,heading:theta+(f.yaw_deg||0),distance:Math.hypot(...delta),
       frameIndex:id});
   }
   samples=worldPath.map(f=>f.q);
   const sequence=worldPath.map(f=>{
     const m=poseFor(f.q),base=new T.Matrix4().makeTranslation(...f.shift).multiply(f.R);
     for(const a of Object.values(m))a.premultiply(base);
     return m
   });
   frames.splice(0,frames.length,...sequence);
   let residual=0;
   for(const trace of traces){
     const group=trace.shoe.info.group,key=group.slice(0,2);
     const center=trace.pt.clone();center.z+=13;
     trace.points=worldPath.map((f,i)=>{
       const expect=new T.Vector3(...f.feet[key]).add(new T.Vector3(...f.shift));
       const actual=center.clone().applyMatrix4(sequence[i][group]);
       const r=f.q[key][0]*Math.PI/180;
       const nz=f.R.elements[6]*(key[1]==='R'?1:-1)*Math.cos(r)+f.R.elements[10]*Math.sin(r);
       actual.z-=13*Math.sqrt(Math.max(0,1-nz*nz))+(nz>=0?7:6.4)*Math.abs(nz);
       residual=Math.max(residual,actual.distanceTo(expect));
       return expect;
     });
   }
   document.body.dataset.pathError=String(residual);
   if(!(residual<.0001))throw Error('발의 위치 오차가 허용 범위를 넘었습니다. '+residual);
   return
 }
 const n=mode==='cycle'?128:mode==='manual'?1:64;
 period=mode==='cycle'?8:mode==='manual'?1:4;
 last=n;
 samples=Array.from({length:n+1},(_,i)=>Object.fromEntries(regionKeys.map(k=>[k,anglesAt(k,i/n).map(a=>mode==='manual'?a:amplitude*a)])));
 const sequence=samples.map(poseFor);
 if(mode==='squat'){
   const shoe=traces[0],name=shoe.shoe.info.group,start=shoe.pt.clone();start.z+=13;
   for(const f of sequence){
     const foot=start.clone().applyMatrix4(f[name]),shift=new T.Matrix4().makeTranslation(start.x-foot.x,0,start.z-foot.z);
     for(const matrix of Object.values(f))matrix.premultiply(shift)
   }
 }
 frames.splice(0,frames.length,...sequence);
 for(const trace of traces)trace.points=frames.map(f=>{const p=trace.pt.clone();p.z+=13;p.applyMatrix4(f[trace.shoe.info.group]);p.z-=13;return p});
}
function restoreMotion(){
 worldPath=[];
 frames.splice(0,frames.length,...referenceFrames);
 last=frames.length-1; period=4;
 for(const trace of traces)trace.points=frames.map(f=>{const p=trace.pt.clone();p.z+=13;p.applyMatrix4(f[trace.shoe.info.group]);p.z-=13;return p});
}
function manualReadout(q,alert=''){
 const badge=Q('motionLoad'),s=tendon.at(q);
 badge.hidden=false;badge.classList.toggle('over',!!alert);badge.dataset.blocked=String(!!alert);
 badge.textContent=alert?alert+' · 정지':selectedLeg+' 신장 R '+s.R.mm.toFixed(2)+' · H–K '+s.HK.mm.toFixed(2)+' mm';
 badge.title='반복 사용 신장 한계 R '+s.R.limit.toFixed(2)+' mm · H–K '+s.HK.limit.toFixed(2)+' mm. 허벅지 10°를 넘으면 크랭크 하한은 1°마다 0.4°씩 증가합니다.';
}
// Read the body transform used by the renderer, independent of the camera.
const attitude=document.createElement('span'),lateral=document.createElement('span');
attitude.id='walkAttitude';
lateral.id='walkLateral';
function showAttitude(load){
 const m=frames[state.frame].Base.elements,deg=180/Math.PI;
 const roll=Math.atan2(m[6],m[10])*deg,pitch=Math.atan2(-m[2],Math.hypot(m[0],m[1]))*deg;
 const yaw=Math.atan2(m[1],m[0])*deg,height=168+m[14];
 const angle=a=>(Math.abs(a)<.05?0:a).toFixed(1)+'°';
 const y=Math.abs(m[13])<.05?0:m[13];
 Object.assign(attitude.dataset,{roll,pitch,yaw,height,lateral:m[13],trackingX:m[12]});
 lateral.textContent='좌우 '+(y>0?'+':'')+y.toFixed(1)+' mm';
 attitude.textContent='몸통 롤 '+angle(roll)+' · 피치 '+angle(pitch)+' · 높이 '+height.toFixed(1)+' mm';
 load.append(lateral,attitude)
}
function readout(){
 const now=samples[state.frame];if(!now)return;
 loadUI.show(state.frame);
 const q=now[selectedLeg],p=traces.find(z=>z.shoe.info.group===selectedLeg+'_Shin');
 Q('guide').textContent=regionNames[selectedLeg]+'　'+q.map((v,i)=>axisNames[i]+' '+v.toFixed(1)+'°').join('　');
 const f=worldPath[state.frame],swing=f&&regionKeys.find(k=>!f.contacts.includes(k));
 let status='ΔZ '+(p.points[state.frame].z-p.pt.z).toFixed(1)+' mm';
 const load=Q('motionLoad');load.hidden=!f;
 if(mode==='manual')manualReadout(q);
 else delete load.dataset.blocked;
 if(f){
   const progress=tracks(mode)?(isForward(mode)||mode==='back')?(mode!=='back'?'전진 ':'후진 '):(mode==='left'?'왼쪽 ':'오른쪽 '):'';
   const dt=f.distance*(laps+state.frame/last);
   const detail=tracks(mode)?progress+dt.toFixed(1)+' mm':
     turning(mode)?'방향 '+f.heading.toFixed(1)+'°':
     mode==='sit'?'몸통 기울기 '+(-f.pitch_deg).toFixed(1)+'°':
     swing?'발 높이 '+(f.feet[swing][2]+f.shift[2]+168).toFixed(1)+' mm':
     '몸통 높이 '+(168+f.shift[2]).toFixed(0)+' mm';
   const airborne=regionKeys.filter(k=>!f.contacts.includes(k));
   status=detail+' · '+(!airborne.length?'네 발 지지':airborne.length===4?'공중 구간':airborne.length===1?regionNames[swing]+' 들기':airborne.join(' + ')+' 들기');
   gaitUI.show(f);
   load.classList.remove('over');
   load.textContent=detail;
   const g=DATA.routines[mode]||DATA.gait.motions[mode];
   if(tracks(mode))load.textContent=detail+' · '+(f.distance/g.seconds).toFixed(1)+' mm/s';
   if(mode==='walk'||mode==='levelWalk')showAttitude(load);
   load.title='MG125-J 설계 기준 · 재생 배속과 무관'+(tracks(mode)?' · 한 주기 '+f.distance.toFixed(1)+' mm / '+g.seconds+'초':'');
   if(mode==='crawl'){
     const height=168+f.shift[2];
     const walk=DATA.paths.walk,ref=walk[Math.round(f.frameIndex*(walk.length-1)/(DATA.routines.crawl.frames.length-1))];
     const drop=ref.shift[2]-f.shift[2];
     load.textContent+=' · 몸통 '+(drop>0?'−':'+')+Math.abs(drop).toFixed(1)+' mm';
     load.title+=' · 동일 진행률의 전진 걷기와 비교한 몸통 기준점 높이 차이';
     load.dataset.height=height;
     load.dataset.drop=drop
   }else{
     delete load.dataset.height;
     delete load.dataset.drop
   }
   Q('live').dataset.distance=String(dt);Q('live').dataset.laps=String(laps);
 }
 Q('live').textContent=selectedLeg+'　'+q.map(v=>v.toFixed(1)+'°').join(' / ')+'　'+status;
}
function motionControlHTML(){
 const select='<select id="routine" aria-label="동작 선택">'+motionMenu.map(([g,rows])=>'<optgroup label="'+g+'">'+rows.map(q=>opt(...q)).join('')+'</optgroup>').join('')+'</select>';
 const legs='<select id="target" aria-label="제어할 다리">'+regionKeys.map(k=>opt(k,regionNames[k])).join('')+'</select>';
 return '<div class="motionRow">'+select+legs+
 '<div id="transport" class="cluster">'+button('play','재생 ▶','class="red"')+button('prev','−','title="한 프레임 이전"')+
 '<input type="range" min="0" aria-label="동작 자세" id="slider">'+button('next','+','title="한 프레임 다음"')+'<output id="clock"></output>'+
 button('repeat','반복')+'<select id="speed" aria-label="재생 속도">'+[[.25,'¼배'],[.5,'½배'],[1,'1배'],[2,'2배']].map(q=>opt(...q)).join('')+'</select></div>'+
 '<div id="servos">'+axisNames.map((name,i)=>'<label>'+name+' <input type="range" step="'+(i===2?'.1':'.5')+'" min="'+[-6,-7,-24][i]+'" max="'+[6,32,39.2][i]+'" id="joint'+i+'"><output id="deg'+i+'"></output></label>').join('')+button('zero','선택 다리 중립')+button('neutral','전체 중립')+'</div></div>'+
 '<div class="motionRow"><label id="stride">동작 크기 <input type="range" min="10" max="100" value="100" step="5" id="power"><output id="pct">100%</output></label>'+
 button('trace','발끝 경로')+button('mask-link','감속기 강조','data-mask="link"')+button('isolate','선택 다리만')+button('guard','어깨 외장 숨기기')+
 '<output id="live" title="벌림 / 허벅지 / 크랭크 각과 기준점 높이 변화"></output></div>'
}
function initMotion(){
 mode=routeMode();selectedLeg='FR';amplitude=1;repeating=!turning(mode);laps=0;
 Q('routine').value=mode;
 for(const k of regionKeys)localLegs[k]=neutral();
 const btn=Q('play'),speed=Q('speed'),slider=Q('slider');
 speed.value=1;
 function change(alsoFit=true,frame=0){
   pause();
   const manual=mode==='manual';
   for(const id of ['transport','stride'])Q(id).hidden=manual;
   Q('stride').hidden=manual||fixedPath(mode);
   Q('repeat').textContent='반복';
   Q('repeat').title=tracks(mode)?'다음 보행 주기로 계속 이어집니다.':'동작을 처음부터 다시 재생합니다.';
   document.body.dataset.motion=mode;
   Q('power').disabled=Q('stride').hidden;
   Q('servos').hidden=!manual;
   if(manual)for(let i=0;i<3;i++){
     const v=localLegs[selectedLeg][i];Q('joint'+i).value=v;Q('deg'+i).value=v+'°'
   }
   rebuildMotion();slider.max=last;gaitUI.bind();loadUI.bind();
   state.frame=0;update();seek(frame);if(alsoFit)fit()
 }
 Q('routine').onchange=e=>{
   state.markers=true;mode=e.target.value;repeating=!turning(mode);laps=0;press(Q('repeat'),repeating);
   try{history.replaceState(null,'','#'+mode)}catch(_){}
   motionView();change();
 };
 Q('target').onchange=e=>{
   selectedLeg=e.target.value;if(state.zone)state.zone=selectedLeg;
   change(true,Math.min(state.frame,last))
 };
 for(let i=0;i<3;i++)Q('joint'+i).oninput=e=>{
   const q=localLegs[selectedLeg],prior=q[i],want=+e.target.value;
   const step=i===2?.1:.5,steps=Math.round(Math.abs(want-prior)/step),sign=Math.sign(want-prior);
   let alert='';
   for(let j=1;j<=steps;j++){
     const p=q.slice();p[i]=Math.round(10*(prior+sign*j*step))/10;
     const hk=tendon.at(p);
     if(p[2]<hk.minK-1e-7||p[2]>39.2){alert='크랭크 연동 제한   '+hk.minK.toFixed(1)+'° ~ +39.2°';break}
     if(!hk.safe){
       const [label,s]=hk.R.ok?['H–K',hk.HK]:['R',hk.R];
       alert=label+' '+(s.mm<0?'자유장 미달':'반복 신장 한계 '+s.limit.toFixed(2)+' mm');
       break
     }
     try{legMatrices(selectedLeg,p)}catch(_){alert='링크가 조립되는 각도까지 제한';break}
     q[i]=p[i]
   }
   change(false);
   manualReadout(q,alert);
 };
 Q('zero').onclick=()=>{localLegs[selectedLeg]=neutral();change(false)};
 Q('neutral').onclick=()=>{for(const k of regionKeys)localLegs[k]=neutral();change()};
 Q('isolate').onclick=()=>{
   state.zone=state.zone?'':selectedLeg;
   press(Q('isolate'),!!state.zone);choose('');direction(state.zone?(selectedLeg[1]==='R'?'right':'left'):'hero');fit()
 };
 Q('power').oninput=e=>{amplitude=+e.target.value/100;Q('pct').textContent=e.target.value+'%';change(false,state.frame)};
 Q('repeat').onclick=()=>{repeating=!repeating;press(Q('repeat'),repeating)};
 press(Q('repeat'),repeating);
 speed.onchange=e=>{state.speed=+e.target.value;state.start=performance.now()-period*1000*state.frame/last/state.speed};
 slider.oninput=e=>{pause();seek(+e.target.value)};
 Q('prev').onclick=()=>{pause();seek(state.frame-1)};
 Q('next').onclick=()=>{pause();seek(state.frame+1)};
 btn.onclick=()=>{
   if(state.active)return pause();if(state.frame===last){if(tracks(mode)&&repeating)laps++;else laps=0;seek(0)}
   state.active=true;state.start=performance.now()-period*1000*state.frame/last/state.speed;
   Q('tip').hidden=true;btn.textContent='일시 정지'
 };
 change(false,location.hash?previewFrames[mode]||0:0)
}
const fkDeviation=calibration();
document.body.dataset.fkError=String(fkDeviation);
if(!(fkDeviation<0.0001))throw Error('CAD 자세와 링크 계산이 다릅니다. '+fkDeviation);

