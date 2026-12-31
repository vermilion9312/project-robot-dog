// Inputs in N·m. Headroom is relative to the selected design reference.
const loadUI=(()=>{
 const data=DATA.loadData, goal=data.target, stall=data.stall, rule=100*goal/stall;
 const axisID=['R','H','K'];
 const isNum=Number.isFinite;
 const round=(x,n=2)=>isNum(x)?x.toFixed(n):'—';
 const nm=(x,n=2)=>isNum(x)?round(x,n)+' N·m':'—';
 const headroom=(v,target=goal)=>isNum(v)?100*(1-v/target):null;
 const pct=(v,target=goal)=>isNum(v)?round(headroom(v,target),1)+'%':'—';
 const theme=v=>!isNum(v)?'none':v>goal?'high':v>.9*goal?'tight':'good';
 const name=(x,brief=false)=>x?.leg?(brief?x.leg:regionNames[x.leg])+' · '+axisNames[axisID.indexOf(x.axis)]:'평형 불가';
 const masses={tension:'허벅지–크랭크 스프링 4개',elastic:'인장 스프링 4개',spring:'벌림 보조 스프링 4개',pla:'PLA 출력물',tpu:'TPU 발바닥',servo:'MG996R 12개',bearing:'베어링',metal:'금속 체결품',misc:'기타 부품',battery:'배터리·고정띠·플러그',electric:'전자부품·배선'};
 const d=Q('loadDialog'),sheet=Q('loadSheet');
 const cases=['roll','hip','knee'],limits=cases.map(x=>'max-'+x),edgeSelections=['concentrated','edge',...cases,...limits];
 const sideNames={off:'들림',inner:'안쪽',outer:'바깥'};
 let current=[],central=[],worst,level=1,scenario='',contact='concentrated',usingEdge=false,studyEdge=true,dynamic=false;
 const focusAxis=()=>usingEdge?cases.indexOf(contact.replace('max-','')):-1;
 const selectContact=Q('edgeAxis');
 const concentrated=()=>usingEdge&&(contact==='concentrated'||limits.includes(contact));
 const edgeCase=(edge,id)=>{
   if(!edge)return null;
   if(limits.includes(id))return edge.concentrated?.[id.slice(4)]||edge.concentrated||edge;
   return edge[id]||edge
 };
 const edgeValue=(f,i)=>concentrated()?f.edge?.extremeAxes[i]:f.edge?.axisPeaks[i];
 const direction=(leg,sign)=>leg+' '+(sideNames[sign]||'—');
 const axisTorque=(f,j)=>f?.torque?Math.max(...data.order.map((_,k)=>Math.abs(f.torque[3*k+j]))):null;
 function chooseContact(value,jump=false){
   contact=value;state.markers=value!=='center';
   bind();
   if(jump&&isNum(worst.peak)){pause();seek(worst.at)}
   else show(state.frame);
   view.dirty=true
 }
 Q('contactMode').onclick=e=>{
   const b=e.target.closest('[data-contact]');
   if(b)chooseContact(b.dataset.contact)
 };
 Q('edgeDirections').onclick=()=>{
   state.markers=!state.markers;press(Q('edgeDirections'),state.markers);view.dirty=true
 };
 selectContact.onchange=()=>chooseContact(selectContact.value);
 
 const setter=(id,v)=>{if(Q(id).textContent!==v)Q(id).textContent=v};
 const summary=t=>t.fixture?'몸통 고정 · 자중과 스프링':t.invalid?'정적 평형 불가 '+t.invalid+' / '+t.count+'자세':'지면 지지 · 준정적 추정';
 const describe=(f,initial=false)=>{
   if(!f)return '';
   if(f.range)return '인장 스프링 범위 초과';
   if(dynamic)return f.contacts.length?f.contacts.length+'발 균등 분배 · 불평형 '+nm(f.balanceMomentNm,2):'공중 구간 · 지면 반력 0 N';
   if(!isNum(f.peak))return '지지 영역 밖 · 정적 평형 불가';
   if(!isNum(f.support))return '몸통 고정 시험 · 지면 반력 제외';
   return (initial?'중립 · ':'')+f.contacts.length+'발 지지 · 지지 여유 '+round(f.support,1)+' mm'
 };
 const matrix=Q('axisMatrix');
 matrix.innerHTML='<span>N·m</span>'+axisNames.map(x=>'<span>'+x+'</span>').join('')+
   data.order.map(k=>'<span title="'+regionNames[k]+'">'+k+'</span>'+data.axis.map(a=>'<div data-cell="'+k+'-'+a+'"><span>—</span></div>').join('')).join('');
 const cells=[...matrix.querySelectorAll('div')];
 const signed=(v,precision=3)=>isNum(v)?(v<0?'−':'+')+round(Math.abs(v),precision):'—';
 function axisButtons(){
   const peaks=axisID.map((axis,j)=>{
     let peak=null,at=0;
     for(const [index,f] of current.entries()){
       if(!f.torque)continue;
       const value=usingEdge?edgeValue(f,j):axisTorque(f,j);if(!isNum(value))continue;
       if(peak===null||value>peak){peak=value;at=index}
     }
     return {axis,peak,at,j}
   });
   const part=Q('priorMargin');
   part.innerHTML='<span>'+(concentrated()?'극단 편중 시 최소':usingEdge?'모서리 축별 최소':'동작 중 최소')+' 여유　·　N·m</span><div>'+peaks.map(({axis,peak,at,j})=>{
     const margin=isNum(peak)?goal-peak:null;
     return '<button data-maxaxis="'+axis+'" data-state="'+theme(peak)+'" data-at="'+at+'" data-gap="'+(margin??'')+'" title="'+axisNames[j]+' 최대 '+nm(peak,3)+' 자세로 이동">'+axisNames[j]+' <b>'+signed(margin)+'</b></button>'
   }).join('')+'</div>';
   part.onclick=e=>{
     const button=e.target.closest('[data-at]');
     if(!button)return;
     if(usingEdge)chooseContact((concentrated()?limits:cases)[axisID.indexOf(button.dataset.maxaxis)],true);
     else{pause();seek(+button.dataset.at)}
   }
 }
 setter('massEstimate','예상 '+round(data.kg,3)+' kg');
 function graph(){
   level=Math.max(goal*1.16,1.13*(worst.peak||0));
   const y=v=>56-52*v/level;
   let ink='',fill='',beg=null,prev=null;
   const stop=()=>{if(beg!=null)fill+='L'+prev+' 56H'+beg+'Z';beg=null};
   current.forEach((f,i)=>{
     if(!isNum(f.peak)){stop();return}
     const x=round(280*i/last,2);
     const cmd=(beg==null?'M':'L')+x+' '+round(y(f.peak),2);
     ink+=cmd;fill+=cmd;
     if(beg==null)beg=x;prev=x
   });
   stop();
   Q('traceInk').setAttribute('d',ink);Q('traceFill').setAttribute('d',fill);
   for(const attr of ['y1','y2'])Q('traceGoal').setAttribute(attr,y(goal));
 }
 function bind(){
   const fixed=fixedPath(mode),source=data.modes[mode];
   dynamic=!!source.dynamic;
   if(fixed){
     current=worldPath.map(f=>source.frames[f.frameIndex]);
     worst={...source,at:Math.max(0,worldPath.findIndex(f=>f.frameIndex===source.at))}
   }else{
     current=amplitude===1&&selectedLeg==='FR'&&mode!=='manual'?data.modes[mode].frames:samples.map(q=>{
       const outside=data.order.filter(k=>!tendon.at(q[k]).safe);
       return outside.length?{peak:null,torque:null,range:outside}:gravityFrame(q,mode==='squat')
     });
     const at=current.reduce((best,x,i)=>!isNum(x.peak)?best:best<0||current[best].peak<x.peak?i:best,-1);
     worst={...(current[at]||{peak:null}),at,fixture:mode!=='squat',count:current.length,invalid:current.filter(x=>!isNum(x.peak)).length}
   }
   const available=!dynamic&&source.edge&&(fixed||mode==='squat'&&amplitude===1);
   Q('contactMode').hidden=!available;press(Q('edgeDirections'),state.markers);
   Q('dynamicNotice').hidden=!dynamic;
   usingEdge=!!available&&contact!=='center';
   for(const b of Q('contactMode').querySelectorAll('[data-contact]'))press(b,b.dataset.contact===contact);
   selectContact.value=focusAxis()<0?'':contact;
   selectContact.dataset.active=String(focusAxis()>=0);
   if(available&&!fixed)current=source.frames;
   central=current;
   if(dynamic){
     current=central.map(f=>({...f,...f.screen,staticOK:isNum(f.peak)}));
     worst={...source.screen,fixture:false,invalid:source.invalid,count:source.count}
   }else if(usingEdge){
     current=central.map(f=>({...f,...edgeCase(f.edge,contact)}));
     const at=current.reduce((best,x,i)=>!isNum(x.peak)?best:best<0||current[best].peak<x.peak?i:best,-1);
     worst={...(current[at]||{peak:null}),at,fixture:false,count:source.edge.count,invalid:source.edge.invalid}
   }
   if(current.length!==last+1||current.some(x=>!x||isNum(x.peak)&&x.torque.length!==12))throw Error('토크와 동작 표본이 일치하지 않습니다.');
   const peak=Math.max(...current.map(f=>isNum(f.peak)?f.peak:-1));
   if(isNum(worst.peak)&&Math.abs(peak-worst.peak)>.0001)throw Error('최대 토크 표본 오류');
   const over=current.find(f=>f.range);
   setter('scope',over?'인장 스프링 범위 초과':dynamic?'동적 시연 · 자립 미검증':usingEdge?(worst.invalid?'평형 불가 '+worst.invalid+' / '+worst.count+'조합':concentrated()?'모서리 · 반력 편중 한계':'안팎 모서리 · 준정적 추정'):mode==='squat'&&!available?'크기 100%에서 모서리 지원':summary(worst));
   const label=focusAxis()<0?'':axisNames[focusAxis()]+'축';
   setter('peakLabel',dynamic?'균등 하중 가정':label?label+' 최대':'최대 부하 기준');
   setter('liveLabel',label?'현재 '+axisNames[focusAxis()]:'현재 최대');
   Q('scope').dataset.alarm=String(dynamic||!!worst.invalid);
   Q('reserve').dataset.state=theme(worst.peak);
   setter('worstTag',dynamic?'동역학 미검증':mode==='manual'?'수동 자세':worst.invalid?'평형 자세 한정':worst.fixture?'지면 반력 제외':concentrated()?'극단 편중':label?'모서리 최대':'전신 최대');
   setter('worstMargin',pct(worst.peak));
   setter('worstBalance',isNum(worst.peak)?nm(Math.abs(goal-worst.peak),3)+(worst.peak>goal?' 초과':' 여유'):'산출 불가');
   setter('peakSeries','필요 '+nm(worst.peak,3));
   setter('peakTarget',round(rule,0)+'% 기준 '+nm(goal,3));
   setter('worstPart',name(worst));
   Q('jumpWorst').disabled=mode==='manual'||!isNum(worst.peak);
   axisButtons();
   const baseNote='구속 토크의 '+round(rule,0)+'% 기준 · 연속 정격 미검증';
   if(mode==='manual'){
     const {R,HK}=tendon.at(samples[0][selectedLeg]);
     setter('limitNote','권장 신장 여유 R '+round(R.limit-R.mm)+' · H–K '+round(HK.limit-HK.mm)+' mm');
     Q('limitNote').dataset.state='none'
   }else if(usingEdge&&!concentrated()){
     const ext=source.edge.extremeAxes,maximum=focusAxis()<0?Math.max(...ext):ext[focusAxis()];
     setter('limitNote','반력 편중 한계 '+round(maximum,3)+' N·m (여유 '+signed(goal-maximum)+') · '+baseNote);
     Q('limitNote').dataset.state=theme(maximum)
   }else{
     setter('limitNote',baseNote);
     Q('limitNote').dataset.state='none'
   }
   Object.assign(Q('dynamics').dataset,{mode,contact:dynamic?'screen':usingEdge?contact:'center',peak:worst.peak??'',criticalFrame:worst.at,fixture:worst.fixture,invalid:worst.invalid,totalKg:data.kg});
   const strokes=amplitude===1&&mode!=='manual'||fixed?source.stroke:null;
   if(strokes){
     const percent=Math.max(strokes.spring.utilization,strokes.tension.utilization)*100;
     const exceeded=percent>70+1e-7;
     Q('limitNote').dataset.stroke=exceeded?'warn':'ok';
     if(!isForward(mode))Q('limitNote').textContent='최대 신장 '+round(percent,1)+'% / 권장 70%'+(exceeded?' 초과':'')+' · '+Q('limitNote').textContent;
     Q('dynamics').dataset.strokePercent=percent;
   }else{
     delete Q('limitNote').dataset.stroke;
     delete Q('dynamics').dataset.strokePercent;
   }
   graph()
 }
 function show(i){
   const f=current[i];if(!f)return;
   const ok=isNum(f.peak),x=280*i/last;
   Q('liveLoads').dataset.state=theme(f.peak);
   setter('livePart',ok?name(f):'정적 평형 불가');setter('liveLeft',ok?'여유 '+pct(f.peak):'산출 불가');
   setter('liveValue',nm(f.peak,3));setter('supportStats',concentrated()&&f.forces?f.contacts.length+'발 접지 · 최대 반력 '+round(Math.max(...f.forces),2)+' N ('+round(100*Math.max(...f.forces)/(9.80665*data.kg),1)+'%)':describe(f));
   setter('edgeDirections',usingEdge&&f.signs?data.order.map((k,j)=>direction(k,f.signs[j])).join('　'):'');
   Q('dynamics').dataset.signs=usingEdge&&f.signs?f.signs.join(','):'';
   const slot=data.order.indexOf(selectedLeg);
   if(f.range){
     const leg=f.range[0],length=tendon.at(samples[i][leg]).length;
     setter('worstTag','계산 범위 밖');
     setter('worstPart',leg+' · '+round(length,1)+' mm');
     setter('livePart',leg+' · '+round(length,1)+' mm');
     setter('liveLeft','허용 범위 밖');
     setter('supportStats','반복 사용 신장 범위 초과');setter('springLive','인장축 길이를 확인하세요');
     setter('worstBalance','작동 중지');setter('worstMargin','경고');
     Q('reserve').dataset.state='high';
   }
   const q=samples[i][selectedLeg],hk=tendon.at(q);
   setter('springLive',selectedLeg+' 신장　R '+round(hk.R.mm,1)+' · H–K '+round(hk.HK.mm,1)+' mm');
   Q('springLive').title='핀 간격 R '+round(hk.roll)+' · H–K '+round(hk.length)+' mm. 클릭하면 반복 사용 시 여유를 표시합니다.';
   if(f.assist&&f.springLength&&(Math.abs(f.springLength[slot]-hk.roll)>.001||Math.abs(f.hkLength[slot]-hk.length)>.001))throw Error('인장 스프링과 현재 자세 불일치');
   Object.assign(Q('dynamics').dataset,{hkLength:hk.length,springLength:hk.roll,hkExtension:hk.HK.mm,springExtension:hk.R.mm});
   Object.assign(Q('dynamics').dataset,{frame:i,torque:f.peak??'',margin:headroom(f.peak)??''});
   for(const attr of ['x1','x2'])Q('traceCursor').setAttribute(attr,x);
   Q('traceDot').setAttribute('visibility',ok?'visible':'hidden');
   if(ok){Q('traceDot').setAttribute('cx',x);Q('traceDot').setAttribute('cy',56-52*f.peak/level)}
   cells.forEach((cell,j)=>{
     const v=ok?Math.abs(f.torque[j]):null;
     cell.firstChild.textContent=round(v,3);
     cell.dataset.state=theme(v);
     cell.dataset.max=String(ok&&j===3*data.order.indexOf(f.leg)+data.axis.indexOf(f.axis));
     cell.style.setProperty('--amount',ok?Math.min(100,v/goal*100)+'%':'0%')
   })
 }
 const txt=(v,target=goal)=>'<span class="dynPct" data-state="'+theme(isNum(v)?v*goal/target:null)+'">'+pct(v,target)+'</span>';
 const header=(cols,rows)=>'<table class="loadTable"><thead><tr>'+cols.map(s=>'<th>'+s+'</th>').join('')+'</tr></thead><tbody>'+rows+'</tbody></table>';
 function reactionMargins(choices){
   const ground=choices.filter(([id])=>!data.modes[id].dynamic&&!data.modes[id].fixture);
   ground.sort(([a],[b])=>data.modes[b].edge.extreme110-data.modes[a].edge.extreme110);
   const rows=ground.map(([id,label])=>{
     const e=data.modes[id].edge;
     return '<tr data-reactions="'+id+'"><td><button data-routine="'+id+'">'+label+' ↗</button></td>'+
       [e.extreme,e.extreme105,e.extreme110].map(v=>gapCell(v,4)).join('')+'</tr>'
   }).join('');
   return '<h3>극단 편중 시 최소 토크 여유 N·m</h3>'+
     '<p>기본 중량에서 평형을 이루는 반력 분배의 양 끝을 계산했습니다. 스프링 힘은 유지하고 지면 반력만 일괄 늘렸을 때의 전 축 최소 여유입니다. 음수면 설계 기준을 초과합니다.'+
     (ground.length>1?' 반력 +10%에서 여유가 작은 동작부터 표시합니다.':'')+'</p>'+
     header(['지면 지지','기본 반력','반력 +5%','반력 +10%'],rows)
 }
 function comparison(){
   const rows=key=>motions.filter(([id])=>{
     const t=data.modes[id];return (t.dynamic?'dynamic':t.fixture?'fixture':'ground')===key
   }).map(([id,label])=>{
     const base=data.modes[id],edge=edgeSelections.includes(scenario);
     let t=base.dynamic?base.screen:edge&&base.edge?{...base.edge,...edgeCase(base.edge,scenario)}:scenario?base[scenario]||base:base;
     return '<tr'+(state.page==='motion'&&id===mode?' class="chosenLoad"':'')+'><td><button data-routine="'+id+'">'+label+' ↗</button>'+
       (t.invalid?'<small>평형 불가 '+t.invalid+' / '+t.count+'</small>':'')+'</td><td>'+name(t,true)+'</td><td>'+round(t.peak,3)+'</td><td>'+txt(t.peak)+'</td><td>'+signed(isNum(t.peak)?goal-t.peak:null)+'</td></tr>'
   }).join('');
   const cols=['동작','최대 축','N·m','기준 여유','여유 N·m'];
   const choices=[['roll','모서리 벌림'],['hip','모서리 허벅지'],['knee','모서리 크랭크'],['edge','모서리 전체'],
     ['max-roll','편중 벌림'],['max-hip','편중 허벅지'],['max-knee','편중 크랭크'],['concentrated','극단 편중'],
     ['','중앙',data.kg],['light','경량',data.lightKg],['heavy','중량',data.heavyKg]];
   const picker='<div id="scenarioSelect" role="group" aria-label="하중 위치와 조립 중량 가정">'+
     choices.map(([id,label,kg])=>'<button data-scenario="'+id+'" aria-pressed="'+(scenario===id)+'">'+label+(kg?' '+round(kg,3)+' kg':'')+'</button>').join('')+'</div>';
   return picker+'<p>모서리 하중은 기본 중량, 중량별 비교는 발 중앙 기준입니다. 축을 지정하면 네 다리의 해당 축 최대값을 비교합니다. 지그 시험은 항상 전체 축을 표시합니다. 동작을 누르면 기본 중량으로 시험합니다. 최대값은 기본 동작에서 평형을 계산할 수 있는 자세 기준입니다. 관절 시험은 오른쪽 앞다리, 직접 조절은 중립 기준입니다.</p>'+
     '<h3>지면 지지</h3>'+header(cols,rows('ground'))+reactionMargins(motions)+'<h3>동적 보행 시연</h3>'+screenNote+header(cols,rows('dynamic'))+'<h3>몸통을 고정한 다리 시험</h3><p>공중에서 다리 자중과 스프링의 힘을 반영합니다. 이 값으로 자립 보행 가능 여부를 판단할 수 없습니다.</p>'+header(cols,rows('fixture'))
 }
 const screenNote='<p class="warn">동적 보행은 보폭과 속도를 고정한 동작 시연입니다. 표에는 기본 중량을 접지한 발에 균등 분배하고 공중 구간의 반력을 0으로 둔 추정값을 표시합니다. 힘과 모멘트의 평형, 자립 주행 및 착지 충격은 검증하지 않았습니다.</p>';
 const edgeNote='<p>울퉁불퉁한 바닥이나 발바닥 변형으로 어느 한쪽 끝에 힘이 몰리는 경우를 가정했습니다. 각 발의 안팎 끝단에서 실제 메쉬의 가장 낮은 점을 골라 3발은 8조합, 4발은 16조합을 계산합니다. 모든 끝단이 평평한 바닥에 동시에 닿는다는 뜻은 아닙니다.</p>';
 const reactionNote='<p>기본값은 평형에 필요한 수직 반력의 제곱합이 최소인 분배입니다. 반력 +5%는 반력을 일괄 확대해 본 민감도입니다. 편중 한계는 네 발 지지에서 평형을 유지하는 모든 반력 분배의 한계까지 계산한 값입니다. 실제 분배는 발의 변형과 지면 상태에 따라 달라집니다.</p>';
 function limitsTable(e){
   const rows=axisNames.map((axis,j)=>'<tr><td>'+axis+'</td>'+[e.peak[j],e.axis105[j],e.extreme[j]].map(v=>'<td><span class="dynPct" data-state="'+theme(v)+'">'+signed(goal-v)+'</span></td>').join('')+'</tr>').join('');
   return header(['최소 여유 N·m','모서리','반력 +5%','편중 한계'],rows)+reactionNote
 }
 let studyMotion='walk',metric=0;
 const gapCell=(x,precision=3)=>'<td><span class="dynPct" data-state="'+theme(x)+'">'+signed(isNum(x)?goal-x:null,precision)+'</span></td>';
 const methodology='<p>'+data.voltage+' V 구속 토크 '+round(stall/.0980665,1)+' kgf·cm의 '+round(rule,0)+'%를 설계 기준으로 적용했습니다. 감속기 효율은 '+round(100*data.efficiency,0)+'%로 가정했습니다. 모터축 필요 토크는 스프링 보조를 반영한 출력축 토크를 감속비와 효율의 곱으로 나눈 값입니다.</p><p>여유율 = (1 − 필요 토크 ÷ 설계 기준) × 100%. 음수이면 설계 기준을 넘습니다. 구속 토크는 연속 정격이 아닙니다. 가속과 착지 충격, 전압 강하, 발열, 치면 강도는 별도 검증이 필요합니다.</p>';
 function springSheet(t){
   const specs=[['R','spring'],['H–K','tension']];
   const rows=specs.map(([name,id])=>{
     const s=t.stroke[id];
     return '<tr><td>'+name+'</td><td>'+round(s.minExtensionMm)+' ~ '+round(s.maxExtensionMm)+'</td><td>'+round(s.recommendedMm)+'</td><td><span class="dynPct" data-state="'+(s.spareMm<0?'high':'good')+'">'+round(s.spareMm)+'</span></td><td>'+round(100*s.utilization,1)+'%</td></tr>'
   }).join('');
   const stock=specs.map(([name,id])=>{
     const s=data[id];return '<tr><td>'+name+'</td><td>'+s.code+'</td><td>'+s.L+'</td><td>'+s.P+'</td><td>'+s.rate+'</td><td>'+s.xmax+'</td></tr>'
   }).join('');
   return '<h3>미스미 인장 스프링 · 기본 동작</h3>'+header(['축','신장 범위 mm','권장 mm','여유 mm','허용 대비'],rows)+
     '<p>반복 사용 시 최대 허용 신장의 70% 이하를 권장합니다. 표는 이 동작의 네 다리와 인접 자세 사이의 선형 각도 보간을 포함한 보수적인 범위입니다. 직접 조절은 중립 기준입니다.</p>'+
     header(['축','품번','자유장 mm','초기 N','N/mm','허용 mm'],stock)+
     '<p>핀 간격에 부싱 지름 6 mm를 더하고 자유장을 빼면 신장량입니다. 공칭 장력은 초기 장력에 신장량과 스프링 상수를 곱한 값을 더해 산출합니다.</p>'+
     '<div id="scenarioSelect">'+[['spring','벌림축'],['tension','허벅지 · 크랭크']].map(([id,label])=>'<button data-spring="'+id+'">'+label+' 스프링 ↗</button>').join('')+'</div>'
 }
 function jointSheet(){
   const f=current[state.frame],t=f.torque;
   const desc=describe(f);
   const rows=data.order.map((leg,i)=>data.axis.map((axis,j)=>{
     const v=t?Math.abs(t[i*3+j]):null;
     return '<tr'+(leg===f.leg&&axis===f.axis?' class="chosenLoad"':'')+'><td>'+regionNames[leg]+'</td><td>'+axisNames[j]+'</td><td>'+round(v,3)+'</td>'+gapCell(v)+'<td>'+txt(v)+'</td></tr>'
   }).join('')).join('');
   const contactRows=data.order.map((k,j)=>{
     const loc=f.signs?sideNames[f.signs[j]]:f.contacts?.includes(k)?'중앙':'들림';
     return '<tr><td>'+regionNames[k]+'</td><td>'+loc+'</td><td>'+round(f.forces?.[j])+'</td><td>'+signed(t?.[3*j])+'</td></tr>'
   }).join('');
   const e=central[state.frame].edge;
   const springRows=data.order.map(k=>{
     const {R,HK}=tendon.at(samples[state.frame][k]);
     return '<tr><td>'+regionNames[k]+'</td>'+[R.mm,R.force,HK.mm,HK.force].map(v=>'<td>'+round(v)+'</td>').join('')+'</tr>'
   }).join('');
   return '<h3>'+motionNames[mode]+' · '+Q('clock').textContent+'</h3>'+(dynamic?screenNote:concentrated()?'<p>모서리 접촉 · 반력 편중 한계</p>':'')+'<p>'+desc+'</p>'+header(['다리','축','필요 N·m','여유 N·m','여유율'],rows)+
     (f.contacts?.length?'<h3>발바닥 접촉과 반력</h3>'+header(['다리','위치','반력 N','벌림 N·m'],contactRows):'')+
     '<h3>현재 신장량과 장력</h3>'+header(['다리','R mm','R N','H–K mm','H–K N'],springRows)+
     (!dynamic&&e?.axisPeaks?'<h3>현재 자세의 모서리 하중</h3>'+limitsTable({peak:e.axisPeaks,axis105:e.axis105,extreme:e.extremeAxes}):'')+methodology
 }
 function massSheet(){
   const g={...data.grams};
   const batteryG=parts.filter(p=>p.category==='battery').reduce((s,p)=>s+(p.g||0),0);
   if(!g.battery&&batteryG&&g.electric>=batteryG){g.battery=batteryG;g.electric-=batteryG}
   const rows=Object.entries(g).filter(([k,v])=>v>0).map(([k,v])=>'<tr><td>'+(masses[k]||k)+'</td><td>'+round(v,1)+'</td><td>'+round(v/(data.kg*10),1)+'%</td></tr>').join('');
   const [left,right]=DATA.legPairG,hardware=data.legG-data.legPrintG;
   const {H,J}=DATA.printMass;
   const tray=DATA.layout.underbody;
   const {manual,inserts,horns,lengths}=DATA.fastening;
   const brassG=parts.filter(p=>p.category==='insert').reduce((s,p)=>s+p.g,0);
   const seats=[['몸통',DATA.tapGuide.frame],['다리 한 개',DATA.tapGuide.leg]].map(([title,holes])=>{
     const n=holes.filter(t=>t.kind==='insert').length;
     return '<tr><td>'+title+'</td><td>'+(holes.length-n)+'</td><td>'+n+'</td><td>'+holes.length+'</td></tr>'
   }).join('')+'<tr><td>전신</td><td>'+manual+'</td><td>'+inserts+'</td><td>'+(manual+inserts)+'</td></tr>';
   const screws=Object.entries(lengths).map(([mm,n])=>'M3×'+mm+' '+n+'개').join(' · ');
   const changes=[['frame','몸통'],['leg','오른쪽 한 다리'],['left','왼쪽 한 다리'],['whole','전신 출력물']].map(changeRow).join('');
   const optics=[['bow','F07 헤드 범퍼'],['plates','F20 × 2 · F21']].map(changeRow).join('');
   const reinforcement=[['F01','F01 앞바닥'],['F02','F02 뒷바닥'],['F19','F19 연결판'],['P01','P01 × 4'],['P02','P02 × 4']].map(changeRow).join('');
   function changeRow([key,label]){
     const delta=J[key]-H[key];
     return '<tr><td>'+label+'</td><td>'+round(H[key],2)+'</td><td>'+round(J[key],2)+'</td><td>'+(delta>0?'+':'')+round(delta,2)+'</td></tr>'
   }
   const assembly=[['몸통 · 전장 포함',1,data.framePrintG,data.frameG],['오른쪽 다리',2,right,right+hardware],['왼쪽 다리',2,left,left+hardware]];
   const row=([part,n,print,unit])=>'<tr><td>'+part+'</td><td>'+n+'</td><td>'+round(print,2)+'</td><td>'+round(unit,1)+'</td><td>'+round(unit*n,1)+'</td></tr>';
   const rowsHK=['H','K'].map(key=>'<tr><td>'+key+' · '+axisNames[key==='H'?1:2]+'</td><td>'+round(pinions[key][0],2)+'</td><td>'+round(pinions[key][2],2)+'</td></tr>').join('');
   return '<h3>MG125-J · 중립 외형</h3><p id="sizeInfo">길이 × 너비 × 높이　'+sizeText+'</p>'+
   '<p>앞뒤 어깨 간격 '+round(2*halfLength,0)+' mm · 좌우 벌림축 간격 '+round(-2*DATA.gait.rollPivot_y_mm,0)+' mm. 허벅지(H)와 크랭크(K) 서보 케이스 사이의 앞뒤 간격은 '+round(hkGap,2)+' mm입니다. 두 피니언의 높이는 같습니다. 가운데 축 받침 지름은 '+round(hkPost.diameter,1)+' mm로 받침 양옆에 각각 '+round(hkPost.side,2)+' mm가 남습니다. 아래 좌표는 중립 자세의 허벅지 출력축을 원점으로 하며 앞쪽과 위쪽이 양수입니다.</p>'+
   header(['피니언 중심','앞뒤 X mm','높이 Z mm'],rowsHK)+
   '<p class="reportLinks"><a href="PROJECT.md" target="_blank" rel="noopener">설계 변경과 간섭 검사 ↗</a>　<a href="TORQUE.md" target="_blank" rel="noopener">기존 모델과 토크 비교 ↗</a></p>'+
   '<h3>예상 총중량　'+round(data.kg,3)+' kg</h3><p>출력물 합계 '+round(data.framePrintG+4*data.legPrintG,1)+' g　·　조립 편차 가정 '+round(data.lightKg,3)+' ~ '+round(data.heavyKg,3)+' kg</p>'+
   header(['모듈','수량','출력 g/개','조립 g/개','합계 g'],assembly.map(row).join(''))+
   '<p>조립 총중량에 황동 인서트 '+inserts+'개('+round(brassG,2)+' g)와 변경된 볼트를 포함했습니다. 다리에는 감속기와 발 패드가 포함됩니다. 하중 계산에는 좌우 평균을 쓰며 경량·중량 시나리오에는 출력물 ±20%, 전자부품 및 배터리 ±40%를 반영합니다.</p>'+
   '<h3>M3 체결부 가공　'+(manual+inserts)+'곳</h3>'+header(['부위','손탭','인서트','합계'],seats)+
   '<p>손탭은 Ø2.50 mm 밑구멍에 M3 × 0.5 나사산을 냅니다. 조립 모델에서는 나사산 여유를 포함해 Ø3.04 mm로 표시합니다. 황동 인서트 M3 × 5 × 4.2는 Ø4.00 mm, 깊이 6 mm 자리에 넣습니다.</p>'+
   '<p>'+screws+'입니다. 이 수량에는 금속 혼의 기존 나사산에 조이는 볼트 '+horns+'개가 포함됩니다. 혼 중앙의 전용 나사 12개는 별도입니다.</p>'+
   '<p class="tapLink"><a href="Taps.html" target="_blank" rel="noopener">손탭·인서트 가공표 ↗</a></p>'+
   '<h3>출력물 중량 변화</h3>'+header(['부위','H 기준 g','J 추정 g','차이 g'],changes)+
   '<p>아래 표도 출력물만 비교합니다. F01과 F02의 기판 지지대는 일체형입니다. F19의 기본 판 두께는 '+tray.splice.toFixed(1)+' mm이고 앞뒤 네 곳씩 인서트 자리를 보강했습니다.</p>'+
   '<h3>하부 보강 부품</h3>'+header(['부위','H 기준 g','J 추정 g','차이 g'],reinforcement)+
   '<p>오른쪽 한 다리 추정값에는 로커와 두 링크(P07·P08·P16)의 합계 '+round(J.links,2)+' g이 포함됩니다.</p>'+
   '<h3>헤드 출력물</h3>'+header(['부위','H 기준 g','J 추정 g','차이 g'],optics)+
   '<p>F20 두 개와 F21 한 개는 후면 고정판입니다. 이 표의 출력물은 몸통 합계에 포함됩니다. 카메라 모듈, OLED 두 개와 거리 센서 세 개, M3×8 볼트 여섯 개는 조립 중량에 포함됩니다.</p>'+
   '<h3>전신 구성</h3>'+header(['항목','합계 g','비중'],rows)+
   '<h3>모터와 출력축</h3>'+gears()+methodology
 }
 function gears(){
    return header(['축','이수 환산','감속비','출력 기준 N·m'],data.ratios.map((v,j)=>'<tr><td>'+axisNames[j]+(driveRatio[j]>0?' · 내접':' · 외접')+'</td><td>20 → '+round(v*20,0)+'</td><td>'+round(v,1)+' ∶ 1</td><td>'+round(data.outputTarget[j],3)+'</td></tr>').join(''))+
      '<p>기어 모듈은 벌림축 '+gearModules.R.toFixed(2)+', 허벅지축 '+gearModules.H.toFixed(2)+', 크랭크축 '+gearModules.K.toFixed(4)+'입니다. 허벅지축은 내접 기어를 사용해 피니언과 섹터가 같은 방향으로 회전합니다.</p>'
 }
 function preloadRows(t,e){
   const prior=data.tension.previousPreload,design=data.tension.preload;
   if(!isNum(prior)||!isNum(t.priorHK)||!data.preloadRanges)return '';
   const cells=[[t.fixture?'지그 시험':'발 중앙',t.priorHK,t.peak]];
   if(e?.priorHK)cells.push(['발 모서리',e.priorHK.peak,e.peak],['반력 +5%',e.priorHK.reaction105,e.reaction105],['반력 편중 한계',e.priorHK.extreme,e.extreme]);
   const span=[['base','발 중앙'],['preloadN','모서리 포함'],['preload105N','모서리 · 반력 +5%'],['preloadWorstN','모서리 · 반력 편중 한계']];
   const intervals=span.map(([id,name])=>{
      const [a,b]=data.preloadRanges[id],ok=a<=design&&design<=b;
      return '<tr><td>'+name+'</td><td>'+(a<=b?round(a,2)+' ~ '+round(b,2):'공통 범위 없음')+'</td><td><span class="dynPct" data-state="'+(ok?'good':'high')+'">'+(ok?'포함':'벗어남')+'</span></td></tr>'
   }).join('');
   return '<h3>H–K 스프링 사양별 최소 여유 N·m</h3><p>MG125-M과 MG125-J는 모두 '+data.tension.code+'를 사용합니다. 비교를 위해 현재 중량과 지면 반력에서 다른 위치에 AWU10-65를 장착한 경우를 가정했습니다.</p>'+
     header(['하중 조건','가정 '+round(prior,2)+' N','현재 '+round(design,2)+' N'],cells.map(([label,a,b])=>'<tr><td>'+label+'</td>'+gapCell(a)+gapCell(b)+'</tr>').join(''))+
     '<h3>동적 시연을 제외한 공통 중립 장력</h3><p>조립 중량·강성은 그대로 두고 허벅지–크랭크 중립 장력만 바꿨을 때 기본 동작 표본이 토크 기준에 드는 계산 범위입니다. 좁은 범위는 스프링 편차에 민감합니다.</p>'+
     header(['하중 조건','허용 범위 N','현재 장력'],intervals)
 }
 function balanceSheet(){
   const t=data.modes[studyMotion],e=t.edge;
   const picker='<label>분석 동작　<select id="balanceMotion">'+motions.map(row=>opt(...row).replace('value="'+studyMotion+'"','value="'+studyMotion+'" selected')).join('')+'</select></label>';
   const axisRows=axisNames.map((name,j)=>'<tr><td>'+name+'</td><td>'+round(t.jointPeaks?.[j],3)+'</td><td>'+round(t.axisPeaks?.[j],3)+'</td>'+gapCell(t.axisPeaks?.[j])+gapCell(e?.axisPeaks?.[j])+'</tr>').join('');
   const travel=t.axisDeg?'<h3>관절 회전과 모터 요구 속도</h3>'+header(['축','출력각 범위 °','모터 이동폭 °','최대 °/s'],axisNames.map((name,j)=>'<tr><td>'+name+'</td><td>'+round(t.axisDeg[0][j],1)+' ~ '+round(t.axisDeg[1][j],1)+'</td><td>'+round(t.motorSpanDeg[j],1)+'</td><td>'+round(t.speedDegS[j],1)+'</td></tr>').join(''))+'<p>네 다리의 명령각 범위와 연속 표본 사이에서 가장 큰 모터 회전 속도를 계산했습니다. 부하 상태의 실측 속도는 별도 검증이 필요합니다.</p>':'';
   if(t.dynamic){
     const s=t.screen;
     return picker+screenNote+'<p>정적 평형 미확립 '+t.invalid+' / '+t.count+'자세 · 균등 분배 시 최대 불평형 모멘트 '+nm(s.maxBalanceMomentNm,3)+' · 몸통 고정 시 최대 '+nm(s.maxUnloadedPeak,3)+'</p>'+
       '<p class="'+(s.exceeded?'warn':'')+'">균등 분배 시 토크 기준 초과 '+s.exceeded+' / '+t.count+'자세</p>'+
       '<p>토크 기준을 맞추려면 접지 중 가장 불리한 자세에서 외부 지그가 체중의 '+round(100*s.maxContactJigFraction,1)+'% 이상을 분담해야 합니다. 공중에서는 전 중량을 받치고 평형 모멘트도 별도로 제공한다고 가정합니다.</p>'+
       header(['축','균등 분배 N·m','여유 N·m'],axisNames.map((name,j)=>'<tr><td>'+name+'</td><td>'+round(s.axisPeaks[j],3)+'</td>'+gapCell(s.axisPeaks[j])+'</tr>').join(''))+
       springSheet(t)+travel+'<h3>출력 기준</h3>'+gears()+methodology
   }
   const rows=axisNames.map((name,j)=>'<tr><td>'+name+'</td>'+['noSprings','spring090','axisPeaks','spring110'].map(key=>gapCell(t[key]?.[j])).join('')+'</tr>').join('');
   const base=t.fixture?'몸통을 고정한 다리 시험입니다.':'발 중앙에 하중이 실리는 경우와 안팎 모서리에 하중이 몰리는 경우를 나누어 계산했습니다.';
   const warn=t.invalid||e?.invalid?'<p class="warn">평형 불가 표본은 최대값에서 제외했습니다. 중앙 '+t.invalid+' / '+t.count+(e?' · 모서리 '+e.invalid+' / '+e.count+'조합':'')+'</p>':'';
   const footing=studyMotion==='levelWalk'?'<p class="warn">수평 직진은 접지 전환 시 지지 여유가 작습니다. '+t.count+'개 자세에서 모서리 접지의 최소 정적 여유는 '+round(e.minSupport,2)+' mm입니다. 자세 사이에서 더 줄어들 수 있으며 실제 지면 요철과 착지 충격은 계산에 포함하지 않았습니다.</p>':'';
   return picker+footing+springSheet(t)+'<h3>감속 전후의 축별 최대 부하</h3><p>'+base+' 기본 동작의 양의 여유는 기준 이내, 음수는 초과를 뜻합니다. 단위는 N·m입니다.</p>'+warn+
     header(['축','출력축 필요','모터 필요','모터 여유','모서리 여유'],axisRows)+
     (e?reactionMargins([[studyMotion,motionNames[studyMotion]]]):'')+preloadRows(t,e)+travel+
     '<h3>장력 변화에 따른 모터축 여유 N·m</h3><p>중립 장력은 벌림축 '+round(data.spring.preload,2)+' N, 허벅지–크랭크 '+round(data.tension.preload,2)+' N으로 가정합니다. 기구 중량과 동작을 유지하고 두 스프링의 힘만 비례 조정했습니다. 모서리 편중은 제외한 값입니다.</p>'+
     header(['축','보조 없음','90%','설계값','110%'],rows)+
     (e?'<h3>모서리 하중에서의 축별 최소 여유</h3>'+limitsTable({peak:e.axisPeaks,axis105:e.axis105,extreme:e.extremeAxes})+edgeNote:'')+
     '<h3>출력 기준</h3>'+gears()+methodology
 }
 function renderSheet(which){
   if(which==='balance'&&!data.modes[studyMotion])studyMotion='walk';
   if(which!=='compare')scenario=studyEdge?contact:'';
   for(const b of d.querySelectorAll('[data-sheet]')){
     b.hidden=b.dataset.sheet==='now'&&state.page!=='motion';press(b,b.dataset.sheet===which)
   }
   sheet.innerHTML='<div id="sheetBasis">설계 기준 '+nm(goal,3)+'　·　구속 토크 '+nm(stall,3)+'　·　'+data.voltage+' V</div>'+
     (which==='now'?jointSheet():which==='compare'?comparison():which==='balance'?balanceSheet():massSheet());
   sheet.scrollTop=0
 }
 function open(which,preset=''){
   if(state.page==='spring')springUI.stop();
   studyMotion=preset||(state.page==='motion'?mode:'walk');
   studyEdge=contact!=='center';
   scenario=studyEdge?contact:'';
   metric=state.page==='spring'&&springUI.tension?1:state.page==='motion'?Math.max(0,focusAxis()):0;
   if(state.active)pause();
   renderSheet(which);
   if(!d.open)d.showModal()
 }
 function close(){if(d.open)d.close();scenario=''}
 Q('massDetails').onclick=()=>open('mass');
 Q('openDetails').onclick=()=>open('now');
 Q('springLive').onclick=Q('openBalance').onclick=()=>open('balance');
 sheet.onchange=e=>{if(e.target.id==='balanceMotion'){studyMotion=e.target.value;renderSheet('balance')}};
 Q('openCompare').onclick=()=>open('compare');
 Q('jumpWorst').onclick=()=>{
   if(!isNum(worst.peak))return;
   pause();seek(worst.at)
 };
 Q('dismissAnalysis').onclick=close;
 d.onclick=e=>{if(e.target===d)close()};
 for(const node of d.querySelectorAll('[data-sheet]'))node.onclick=()=>renderSheet(node.dataset.sheet);
 sheet.onclick=e=>{
   if(e.target.closest('#seeAnkle')){close();if(location.hash==='#ankle')activate();else location.hash='ankle';return}
   if(e.target.closest('#seeCritical')){close();if(location.hash==='#critical')activate();else location.hash='critical';return}
   const basis=e.target.closest('[data-study]');
   if(basis){studyEdge=basis.dataset.study==='edge';renderSheet('balance');return}
   const option=e.target.closest('[data-option]');
   if(option){metric=+option.dataset.option;renderSheet('balance');return}
   const spring=e.target.closest('[data-spring]');
   if(spring){close();showSpring(spring.dataset.spring);return}
   const item=e.target.closest('[data-scenario]');
   if(item){scenario=item.dataset.scenario;renderSheet('compare');return}
   const b=e.target.closest('[data-routine]');if(!b)return;
   contact=edgeSelections.includes(scenario)?scenario:'center';
   close();const id=b.dataset.routine;
   if(location.hash==='#'+id)activate();else location.hash=id
 };
 return {bind,show,close,open,chooseContact,get active(){return usingEdge?current[state.frame]:null}}
})();
