const pages=['whole','assembly','drive','spring','boards','explode','motion','section','compare'];
const labels={assembly:['PA4-L · MG125-J','조립 순서'],spring:['FR  /  R','벌림 보조 장치'],drive:['FR  /  MG996R','오른쪽 앞다리 감속기'],whole:['PA4-L · MG125-J   /   MG996R','전신 조립체'],boards:['SERVICE','배터리와 통합 기판'],explode:['EXPLODED VIEW','모듈 분해도'],motion:['MOTION','동작 시험'],section:['SECTION','관절 단면'],compare:['B05-PA4-L  /  CAD','실제 조립 모델']};
const types={elastic:'인장 스프링',spring:'인장 스프링',guide:'가이드 체결품',oem:'혼 중앙 나사',battery:'배터리',strap:'고정띠',print:'출력물',pcb:'기판·실장품',servo:'서보',horn:'혼',wire:'배선',spacer:'스페이서',bearing:'베어링',bolt:'볼트',insert:'황동 인서트',washer:'와셔',other:'기타'};
const state={};
const defaultState={page:'whole',tapping:false,underbody:'',bare:false,lid:'closed',zone:'',mask:'',caps:true,guard:true,gap:0,detail:false,guides:true,
  frame:0,active:false,start:0,speed:1,trace:false,markers:true,labels:true,id:'',solo:false,filtered:false};
const apron=p=>/_(P11_Bridge|P17_Cowl|B_Roof[12])$/.test(p.id);
const caps=p=>/P(?:20|21)_/.test(p.id);
const classOf=p=>types[p.category]||p.category;
const servoCount=parts.filter(p=>/_Servo$/.test(p.id)).length;
const isFastener=p=>p.category==='bolt'||p.category==='oem'||/_OEM$/.test(p.id);
const totalBolts=parts.filter(p=>p.category==='bolt').length;
const pcbSize=DATA.layout.pcb.size.join(' × ')+' mm';
const boardDrawing=URL.createObjectURL(new Blob([DATA.layout.pcb.svg],{type:'image/svg+xml;charset=utf-8'}));
const boardSolids=new Set(DATA.assemblySteps.slice(25,27).flatMap(step=>step.parts));
const kitName='MG996R × '+servoCount+'  ·  예상 총중량 '+DATA.loadData.kg.toFixed(3)+' kg';
const totalText=kitName+'  /  M3 볼트 '+totalBolts+'개  /  혼 중앙 나사 '+servoCount+'개  /  인서트 '+DATA.fastening.inserts+'개  /  솔리드 '+bodies.length+'개';
const sizeText=dimensions.map(mm=>mm.toFixed(1)).join(' × ')+' mm';
const metricText='중립 외형 '+sizeText+'　·　'+kitName;
const changes='';
let period=+DATA.duration||4;
let last=frames.length-1;
const instructions=Q('guide').textContent;
const press=(el,on)=>el.setAttribute('aria-pressed',String(!!on));
const escapeName=t=>String(t).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const opt=(value,label)=>'<option value="'+escapeName(value)+'">'+escapeName(label)+'</option>';
const button=(id,text,attr='')=>'<button id="'+id+'" '+attr+'>'+text+'</button>';
const cluster=s=>'<div class="cluster">'+s+'</div>';
const note=t=>'<small>'+t+'</small>';
const matches=new Set();
const activePart=()=>byID.get(state.id);
function hasMask(p){
 if(!state.mask)return true;
 if(state.mask==='servo')return isMotor(p);
 if(state.mask==='reducer'){
   const local=p.id.slice(3);
   return /^(G_[HK](Pinion|Sector)|[HK]_.*|B_[HK]Pin[1-4])$/.test(local)
 }
 if(state.mask==='bolt')return isFastener(p);
 if(state.mask==='wire')return /^(PCB_(Port|Loom|Bus)|BAT_(XT60|XH))/.test(p.id)||p.category==='wire';
 if(state.mask==='pcb')return boardSolids.has(p.id);
 if(state.mask==='outline')return p.id==='PCB_Unified';
 if(state.mask==='link'&&state.page==='motion')return /_G_[RHK]/.test(p.id)||/(Crank|Coupler|Rocker|Link|Input)$/.test(p.group);
 if(state.mask==='link')return /^(FR|FL|RR|RL)_((P07|P08|P16)_|[ABUL]_(Outer|Inner|Sleeve|Thin)|B_[ABUL]Axle)/.test(p.id);
 return p.category===state.mask
}
let driveStep=0;
function driveOrientation(){
 direction('orbit');view.heading=state.axis==='R'?1.22:state.axis==='all'?.83:.18;view.pitch=.24;Q('angle').value='orbit'
}
function drivePose(){
 const a={R:[6,0,0],H:[0,25,0],K:[0,0,32],all:[6,25,32]}[state.axis]||[0,0,0];
 return tendon.constrained(a.map(q=>q*Math.max(-.25,driveStep/100)))
}
function driveSide(p){
 const n=p.id.slice(3);
 for(const k of state.axis==='all'?'RHK':state.axis){
   if(n==='G_'+k+'Pinion')return 1;
   if(n==='G_'+k+'Sector')return -1;
   if(!state.support)continue;
   if(n.startsWith(k+'_')||n.startsWith('B_'+k+'Pin')||n.startsWith('B_'+k+'Disc')||n.startsWith('N_'+k+'Disc')||n.startsWith('B_'+k+'Pivot')||n.startsWith('N_'+k+'Pivot'))return 3;
   if(k==='R'&&/^(RD_|RS_|P04_|[WB]_R[DS]Pivot)/.test(n))return 3
 }
 return 0
}
function driveReadout(){
 const j='RHK'.indexOf(state.axis),ratio=ratios[j],a=drivePose()[j];
 const gear=Q('gearReadout');if(gear)gear.textContent=j<0?ratios.map((r,i)=>'RHK'[i]+' '+(driveRatio[i]>0?'+':'−')+r.toFixed(1)).join('  /  '):('20T → '+20*ratio+'T 환산 · '+(driveRatio[j]*a).toFixed(1)+'° → '+a.toFixed(1)+'°')
}
function update(){
  moveParts();
  let visible=0,solid=0;
  for(const b of bodies){
    const p=b.info,isPicked=state.id===p.id;
    if(state.page==='spring'&&!state.solo){
      const on=b.pos==='FR'&&springUI.visible(b);
      appearance(b,on,false,false,isPicked);
      if(on&&!isPicked)b.coat.color.set(springUI.tint(b));
      if(on){visible++;solid++}continue
    }
    if(state.page==='drive'&&!state.solo){
      const side=driveSide(p),on=b.pos==='FR'&&!!side;
      appearance(b,on,false,false,isPicked);
      if(on){
        if(!isPicked&&Math.abs(side)===1){b.coat.color.set(side===1?'#e52623':'#009b9e');b.coat.metalness=.2}
        visible++;solid++
      }
      continue
    }
    if(state.page==='assembly'&&!state.solo){
      const on=assembly.visible(p.id);
      appearance(b,on,false,false,isPicked);
      if(on){if(!isPicked)assembly.tint(b);visible++;solid++}continue
    }
    if(state.tapping){
      const on=p.id===tapping.part();
      appearance(b,on,false,false,false);
      if(on){visible++;solid++}continue
    }
    if(state.underbody&&!state.solo){
      const on=belly.visible(p)&&(!state.filtered||matches.has(p.id));
      appearance(b,on,false,false,isPicked);
      if(on){if(!isPicked)belly.tint(b);visible++;solid++}continue
    }
    const isolated=state.page==='whole'&&['servo','reducer','link'].includes(state.mask)||
      state.page==='boards'&&['pcb','outline'].includes(state.mask);
    const show=state.solo?isPicked:(!isolated||hasMask(p))&&(!state.zone||state.zone===b.pos)&&
      !(state.lid==='hidden'&&isLid(p))&&(state.caps||!caps(p))&&(state.guard||!apron(p))&&
      (!state.filtered||matches.has(p.id));
    const muted=!state.solo&&!!state.mask&&!hasMask(p)&&!isPicked;
    const emph=['bolt','wire'].includes(state.mask)&&hasMask(p);
    appearance(b,show,muted,emph,isPicked);
    if(show)visible++;
    if(show&&!muted)solid++
  }
  Q('title').textContent=state.solo?'단독 보기':state.filtered?'검색 결과':state.zone?regionNames[state.zone]:
    ({servo:'서보와 혼',reducer:'허벅지·크랭크 감속기',wire:'배선 접속부',bolt:'볼트와 고정 나사',pcb:'통합 PCB · 실장 예시',outline:'통합 PCB · 외곽과 홀',link:state.page==='motion'?'감속기와 링크':'보강 링크와 로커'})[state.mask]||labels[state.page][1];
  if(state.page==='drive'){
    driveReadout();press(Q('showSupport'),state.support);
    for(const btn of Q('tools').querySelectorAll('[data-axis]'))press(btn,state.axis===btn.dataset.axis);
    if(!state.solo)Q('title').textContent=({all:'오른쪽 앞다리',R:'어깨 벌림축',H:'허벅지 회전축',K:'무릎 크랭크'})[state.axis]
  }
  const full=state.page==='whole'&&!state.solo&&!state.zone&&!state.mask&&!state.filtered&&solid===bodies.length;
  Q('eyebrow').textContent=full&&changes?'PA4 대비  /  '+changes:labels[state.page][0];
  Q('count').title=full?totalText:'';
  Q('count').textContent=full?metricText:state.page==='drive'?'모듈 R '+gearModules.R.toFixed(2)+' / H '+gearModules.H.toFixed(2)+' / K '+gearModules.K.toFixed(4)+'  ·  H·K 피니언 높이 Z '+pinions.H[2].toFixed(2)+' mm':
    state.page==='whole'&&state.mask==='link'?'P07 받침 Ø11  ·  P08 단면 8 × 6  ·  P16 폭 14.6 mm':
    state.mask==='servo'?'MG996R × '+(state.zone?3:servoCount)+'  ·  H·K 세로 배치  ·  피니언 높이 Z '+pinions.H[2].toFixed(2)+' mm  ·  케이스 간격 '+hkGap.toFixed(2)+' mm':
    state.mask==='reducer'?'H·K 감속기  ·  측면은 피니언 중앙 단면  ·  축간 거리 H 내접 '+hkPitch.H.toFixed(2)+' / K 외접 '+hkPitch.K.toFixed(2)+' mm':
    state.page==='boards'?(['pack','out'].includes(state.lid)?'3S 배터리 가정  ·  79 × 33 × 26 mm':
      state.mask==='outline'?'Ø3.56 체결홀 8개  ·  Ø13 기둥 통과홀 2개  ·  양쪽 홈 6 × 18 mm':
      '통합 PCB '+pcbSize+'  ·  M3 × 8 볼트 8개'):
    state.page==='motion'?'모터축 추정 · 충격·발열 제외':
    state.page==='compare'?'시안과 CAD는 서로 다른 투영 방식입니다.':
    state.page==='explode'?'분해 간격은 부품 위치 확인용입니다.':'표시 '+solid+'개　/　전체 '+parts.length+'개';
  if(state.page==='motion'&&!state.zone&&!state.mask&&!state.solo&&!state.filtered)motionTitle();
  if(state.underbody&&!state.solo&&!state.filtered)belly.heading();
  if(state.tapping)tapping.heading();
  if(state.page==='assembly'&&!state.solo)assembly.caption();
  if(state.page==='boards')Q('count').dataset.boardSolids=String(solid);
  else delete Q('count').dataset.boardSolids;
  Q('choice').hidden=!state.id;
  Q('tip').hidden=true;
  if(state.id){
    const b=activePart();Q('part-name').textContent=b.info.name;
    Q('part-code').textContent=b.info.id+'　·　'+regionNames[b.pos]+'　·　'+classOf(b.info);
    Q('one').textContent=state.solo?'복귀':'단독';press(Q('one'),state.solo)
  }
  for(const btn of Q('tools').querySelectorAll('[data-mask]'))press(btn,btn.dataset.mask===state.mask);
  for(const btn of Q('tools').querySelectorAll('[data-lid]'))press(btn,!state.mask&&btn.dataset.lid===state.lid);
  for(const key of ['guides','detail','labels','trace'])if(Q(key))press(Q(key),state[key]);
  if(Q('caps'))press(Q('caps'),!state.caps);
  if(state.page==='spring')springUI.readout();
  if(Q('guard')){press(Q('guard'),!state.guard);Q('guard').textContent=state.guard?'어깨 외장 숨기기':'어깨 외장 복귀'}
  if(Q('gapval'))Q('gapval').textContent=state.gap+'%';
  if(Q('zones'))Q('zones').value=state.zone;
  press(Q('only-matches'),state.filtered);
  for(const row of Q('list').querySelectorAll('[data-id][aria-pressed=true]'))press(row,false);
  if(state.id){const el=Q('list').querySelector('[data-id="'+CSS.escape(state.id)+'"]');if(el)press(el,true)}
  if(state.page==='compare'){
    Q('closed').hidden=false;Q('opened').hidden=true
  }
  view.dirty=true
}
function fit(focus=false){
 if(state.tapping)return tapping.frame();
 if(state.page==='section')return;
 if(state.page==='spring'&&!state.solo&&!focus)return springUI.center();
 if(state.solo||focus&&state.id)return frameView(new Set([state.id]),{focus:true});
 if(state.page==='assembly')return assembly.frame();
 const isMotion=state.page==='motion'&&!state.mask;
 const narrowed=state.mask&&!(state.mask==='link'&&state.page==='motion')&&state.mask!=='bolt'?new Set(bodies.filter(b=>!b.muted).map(b=>b.info.id)):null;
 frameView(narrowed,{motion:isMotion,focus:!!state.id});
 if(narrowed)view.scale=state.mask==='servo'?.78:state.mask==='reducer'?.84:.85
}
function choose(id){
  if(state.active)pause();if(state.page==='spring')springUI.stop();
  state.solo=false;state.id=id;update()
}
function fromList(id){
 if(state.page==='assembly'){assembly.reveal(id);catalog(false);choose(id);fit(true);return}
 if(state.tapping){state.tapping=false;controls();displayGeometry('whole');direction('hero');Q('face').hidden=false}
 if(['spring','drive'].includes(state.page)){state.solo=true;state.id=id;update();fit(true);if(window.innerWidth<=870)catalog(false);return}
 const p=byID.get(id);
 if(!p.object.visible||p.muted){
   if(state.underbody){state.underbody='';controls();displayGeometry('whole');direction('hero');Q('face').hidden=false}
   state.zone='';state.mask='';state.caps=state.guard=true;
   if(isLid(p.info))state.lid='closed'
 }
 if(isBoard(p.info)&&state.lid==='closed')state.lid='hidden';
 choose(id);fit(true);
 if(window.innerWidth<=870)catalog(false)
}
function list(){
 const q=Q('query').value.trim().toLowerCase(),area=Q('region').value,kind=Q('category').value;
 matches.clear();
 const rows=bodies.filter(b=>{
   const p=b.info;
   if(area!=='all'&&area!==b.pos||kind!=='all'&&kind!==p.category||!(p.id+' '+p.name).toLowerCase().includes(q))return false;
   matches.add(p.id);return true
 });
 Q('result').textContent=rows.length+'개';
 Q('only-matches').disabled=rows.length===0&&!state.filtered;
 Q('list').innerHTML=rows.map(({info:p})=>
    '<button data-id="'+escapeName(p.id)+'" aria-pressed="'+(p.id===state.id)+'"><i style="background-color:'+escapeName(p.color)+'"></i><span>'+
    escapeName(p.name)+'<small>'+escapeName(p.id)+'</small></span></button>').join('')||'<p>검색 결과가 없습니다.</p>';
 if(state.filtered){choose('');if(rows.length)fit()}
}
function catalog(open){
 Q('parts').hidden=!open;Q('catalog').setAttribute('aria-expanded',String(open));
 if(open){list();Q('query').focus({preventScroll:true})}
 if(!open&&state.filtered){state.filtered=false;choose('');fit()}
 resizeSurface();fit()
}
Q('category').innerHTML=opt('all','모든 종류')+[...new Set(parts.map(p=>p.category))].map(k=>opt(k,types[k]||k)).join('');
Q('region').innerHTML=Object.entries(regionNames).map(([k,v])=>opt(k,v)).join('');
Q('list').onclick=e=>{const row=e.target.closest('[data-id]');if(row)fromList(row.dataset.id)};
Q('query').oninput=Q('region').onchange=Q('category').onchange=list;
Q('only-matches').onclick=()=>{
 state.filtered=!state.filtered;
 state.zone='';state.mask='';state.caps=state.guard=true;
 if(state.filtered)state.lid='closed';
 choose('');fit()
};
Q('catalog').onclick=()=>catalog(Q('parts').hidden);
Q('close').onclick=()=>catalog(false);
Q('one').onclick=()=>{state.solo=!state.solo;update();fit()};
Q('closer').onclick=()=>fit(true);
Q('clear').onclick=()=>{choose('');fit()};
function pause(){
 state.active=false;
 if(Q('play'))Q('play').textContent=state.frame===last?'다시 재생':'재생 ▶'
}
function seek(n){
 state.frame=limit(Math.round(n),0,last);moveParts();
 Q('slider').value=state.frame;
 Q('clock').textContent=(period*state.frame/Math.max(last,1)).toFixed(2)+' s';
 readout();
 if(!state.active)pause()
}
function controls(){
 document.body.toggleAttribute('data-underbody',!!state.underbody);
 document.body.toggleAttribute('data-tapping',!!state.tapping);
 Q('tapSpec').hidden=!state.tapping;
 if(state.tapping)return tapping.controls();
 if(state.page==='assembly')return assembly.controls();
 if(state.underbody)return belly.controls();
 const zone='<select id="zones" aria-label="다리 선택">'+[['','네 다리 전체'],...regionKeys.map(k=>[k,regionNames[k]])].map(q=>opt(...q)).join('')+'</select>';
 const lid=(kind,title)=>button('lid-'+kind,title,'data-lid="'+kind+'"');
 const mask=(kind,title)=>button('mask-'+kind,title,'data-mask="'+kind+'"');
 const views=cluster(lid('hidden','기판 배치')+mask('pcb','실장 예시')+mask('outline','외곽과 홀')+button('labels','주석'));
 const docs=cluster('<a class="pcbDoc" href="'+boardDrawing+'"  target="_blank" rel="noopener">치수도 ↗</a>'+
   '<a class="pcbDoc" href="data:application/dxf;base64,'+DATA.layout.pcb.dxf+'" download="PCB-168x90.dxf">DXF ↓</a>');
 const tools=Q('tools');
 tools.innerHTML=({
  spring:springUI.markup(),
  whole:zone+button('openSpring','축 보조')+button('massInfo','중량·토크')+button('jointFocus','감속기 보기','class="red"')+cluster(button('tapOpen','탭·인서트')+button('underbodyView','하부 보강')+mask('servo','서보 배치')+mask('reducer','기어 배치')+mask('link','보강 링크')+mask('bolt','체결 볼트')+mask('wire','배선 접속부')+button('caps','관절 캡 숨기기')+button('guard','어깨 외장 숨기기')),
  drive:button('toWhole','← 전신')+cluster(['all','R','H','K'].map((a,i)=>button('drive'+a,['세 축','R 벌림','H 허벅지','K 무릎'][i],'data-axis="'+a+'"')).join(''))+button('openSpring','축 보조')+button('showSupport','모터·지지부')+button('driveCut','단면 보기')+'<span class="driveKey"><i></i>피니언<i></i>섹터</span><input type="range" id="gearStep" aria-label="감속기 각도" min="-25" max="100" value="0"><output id="gearReadout"></output>',
  boards:views+docs+cluster(lid('closed','닫기')+lid('pack','덮개 열기')+lid('out','배터리 분리')+lid('lifted','상판 분해')+button('toHead','헤드 장착')),
  compare:cluster(lid('closed','조립 상태')+lid('pack','배터리 덮개 열기'))+note('오른쪽 CAD를 드래그해 원하는 각도로 확인하세요.'),
  explode:cluster(button('assembled','조립')+'<input type="range" min="0" max="100" value="'+state.gap+'" id="spacing" aria-label="분해 간격">'+button('exploded','분해')+'<output id="gapval"></output>')+
    cluster(button('detail','세부 분해')+button('guides','안내선')),
  motion:motionControlHTML()
 })[state.page];
 if(state.page==='drive'){
   driveStep=0;Q('gearStep').oninput=e=>{driveStep=+e.target.value;moveParts();driveReadout()};Q('toWhole').onclick=()=>location.hash='whole';
   Q('driveCut').onclick=()=>{const v=state.axis==='all'?'R':state.axis;Q('cut-joint').value=v;location.hash='section'};
   Q('showSupport').onclick=()=>{state.support=!state.support;choose('');fit()};
   for(const btn of tools.querySelectorAll('[data-axis]'))btn.onclick=()=>{state.axis=btn.dataset.axis;choose('');driveOrientation();fit()}
 }
 if(Q('openSpring'))Q('openSpring').onclick=()=>showSpring(state.page==='drive'&&['H','K'].includes(state.axis)?'tension':'spring');
 if(state.page==='spring')springUI.init();

 if(Q('toHead'))Q('toHead').onclick=()=>location.hash='assembly/'+assembly.headStage;
 if(Q('massInfo'))Q('massInfo').onclick=()=>loadUI.open('mass');
 if(Q('underbodyView'))Q('underbodyView').onclick=()=>belly.open();
 if(Q('tapOpen'))Q('tapOpen').onclick=()=>tapping.open();
 if(Q('jointFocus'))Q('jointFocus').onclick=()=>{location.hash='drive'};
 if(Q('zones'))Q('zones').onchange=e=>{
  state.zone=e.target.value;state.filtered=false;choose('');
  direction(state.zone?(state.zone[1]==='R'?'right':'left'):'hero');fit()
 };
 for(const btn of tools.querySelectorAll('[data-mask]'))btn.onclick=()=>{
   state.filtered=false;
   state.mask=state.mask===btn.dataset.mask?'':btn.dataset.mask;
   if(state.page==='whole'&&['servo','reducer'].includes(state.mask)){
     state.zone=state.zone||'FR';direction(state.zone[1]==='R'?'right':'left')
   }
   if(state.page==='boards'){
     state.lid='hidden';direction(state.mask?'top':'board')
   }
   choose('');fit()
 };
 for(const btn of tools.querySelectorAll('[data-lid]'))btn.onclick=()=>{
   state.filtered=false;state.mask='';state.lid=btn.dataset.lid;
   direction(state.lid==='closed'?'hero':state.lid==='lifted'?'hero':'board');
   if(state.lid==='lifted')view.pitch=.46;
   if(['pack','out'].includes(state.lid)){direction('hero');view.pitch=.59}
   choose('');fit()
 };
 if(Q('guard'))Q('guard').onclick=()=>{state.guard=!state.guard;state.id='';state.solo=false;update()};
 if(Q('caps'))Q('caps').onclick=()=>{state.caps=!state.caps;choose('')};
 for(const key of ['detail','guides','labels','trace'])if(Q(key))Q(key).onclick=()=>{
   state[key]=!state[key];update();if(key==='detail')fit()
 };
 if(state.page==='explode'){
   const change=x=>{state.gap=x;Q('spacing').value=x;update();fit()};
   Q('assembled').onclick=()=>change(0);Q('exploded').onclick=()=>change(100);
   Q('spacing').oninput=e=>change(+e.target.value)
 }
 if(state.page==='motion')initMotion()
}
function activate(){
 const page=location.hash.slice(1),autoplay=!page&&!studio,tab=autoplay?'motion':page.startsWith('assembly/')?'assembly':page==='tension'?'spring':['margins','edge','critical'].includes(page)?'motion':page==='rollDrive'?'drive':Object.hasOwn(motionNames,page)?'motion':pages.includes(page)?page:'whole';
 Object.assign(state,defaultState,{page:tab,markers:!autoplay,axis:page==='rollDrive'?'R':'all',support:true});
 if(tab==='whole'&&belly.routes.includes(page))state.underbody=page;
 state.tapping=tab==='whole'&&/^taps(?:=|$)/.test(page);
 loadUI.close();springUI.stop();springUI.select(page==='tension');
 Q('springPanel').hidden=tab!=='spring';
 Q('assemblyPanel').hidden=tab!=='assembly';
 document.body.toggleAttribute('data-tapping',state.tapping);
 Q('tapSpec').hidden=!state.tapping;
 if(tab!=='motion'){delete document.body.dataset.motion;Q('motionLoad').hidden=true}
 Q('face').hidden=state.tapping||!!state.underbody||tab!=='whole'&&tab!=='motion';
 Q('angle').querySelector('[value=underbody]').hidden=tab!=='whole';
 Q('angle').querySelector('[value=face]').hidden=Q('face').hidden;
 Q('guide').textContent=instructions;
 document.body.dataset.tab=tab;
 displayGeometry(tab);
 for(const option of Q('angle').options)if(inspectionKeys.includes(option.value))option.hidden=tab!=='whole';
 Q('parts').hidden=true;Q('catalog').setAttribute('aria-expanded','false');
 Q('drawing').hidden=tab!=='compare';
 for(const item of Q('tabs').querySelectorAll('button'))press(item,item.dataset.tab===(['spring','drive'].includes(tab)?'whole':tab));
 if(tab==='explode')state.gap=68;
 if(tab==='boards')state.lid='hidden';
 if(tab!=='motion')restoreMotion();
 Q('cut-view').hidden=tab!=='section';
 if(tab==='section'){jointSection.open();return}
 controls();resizeSurface();
 if(tab==='assembly'){assembly.start(page);return}
 update();
 if(state.underbody){Q('angle').value='underbody';fit();return}
 if(state.tapping){tapping.orient();fit();return}
 if(['servos','reducers','links'].includes(page)){
   state.zone='FR';state.mask=page.slice(0,-1);update();
   direction(page==='links'?'leg':'right');fit();return
 }
 direction(inspectionKeys.includes(page)?page:'hero');if(tab==='boards')direction('board');if(tab==='drive')driveOrientation();if(tab==='spring')springUI.orient();if(tab==='motion')motionView();if(page==='face'){direction('face');faceController.select('happy')}fit();
 if(autoplay){Q('play').click();return}
 if(['margins','edge','critical'].includes(page)){
   loadUI.chooseContact('concentrated',true);
   if(page==='margins')loadUI.open('balance','ground')
 }
}
for(const el of Q('tabs').querySelectorAll('button')){

 el.onclick=()=>{if(location.hash==='#'+el.dataset.tab)activate();else location.hash=el.dataset.tab}
}
Q('face').innerHTML=faceController.options.map(([id,label])=>opt(id,'표정 · '+label)).join('');
Q('face').onchange=e=>{faceController.select(e.target.value);view.dirty=true};
Q('angle').onchange=e=>{
 const key=e.target.value;
 if(key==='underbody'){belly.open(state.underbody||'underbody');return}
 if(inspectionKeys.includes(key)){
   if(location.hash==='#'+key)activate();else location.hash=key;
   return
 }
 direction(key);fit()
};
Q('fit').onclick=()=>fit();Q('reset').onclick=()=>state.page==='section'?jointSection.reset():activate();
window.addEventListener('hashchange',activate);
