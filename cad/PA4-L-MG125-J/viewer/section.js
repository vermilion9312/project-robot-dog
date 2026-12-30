// Exact triangle-plane intersections in the unloaded CAD pose, independent of WebGL.
// Each row defines the participating parts, not their shapes or positions.
const jointSection=(()=>{
 const sets={
 R:['벌림 출력축','RD_Sleeve','어깨 기어 중심에 있는 벌림축입니다. 두께 방향으로 절단면을 움직여 베어링과 부싱, 체결부를 확인합니다.'],
 RP:['벌림 피니언','G_RPinion','MG996R 25T 혼에 체결한 20T 피니언입니다. 모듈 '+gearModules.R.toFixed(2)+'이며 60T 상당 섹터의 바깥쪽에서 맞물립니다.'],
 RS:['벌림 반대편 지지','RS_Sleeve','벌림축 반대편 베어링이 어깨를 지지합니다.'],
 H:['허벅지 출력축','H_Sleeve','허벅지와 72T 상당 내접 섹터가 함께 회전합니다. 안쪽에 있는 20T 피니언과 같은 방향입니다.'],
 HP:['허벅지 피니언','G_HPinion','모듈 '+gearModules.H.toFixed(2)+' · 축간 거리 '+hkPitch.H.toFixed(2)+' mm. 20T 피니언이 72T 상당 섹터의 안쪽에 맞물려 두 기어가 같은 방향으로 회전합니다.'],
 K:['크랭크 출력축','K_Sleeve','48T 상당 섹터와 크랭크가 무릎 링크를 구동합니다.'],
 KP:['크랭크 피니언','G_KPinion','모듈 '+gearModules.K.toFixed(4)+' · 축간 거리 '+hkPitch.K.toFixed(2)+' mm. 20T 피니언이 48T 상당 섹터의 바깥쪽에 맞물려 두 기어가 반대 방향으로 회전합니다.'],
 S:['벌림 인장 핀','RLever_Pin','어깨와 함께 회전하는 핀입니다. 고리와 지지 와셔 사이의 틈을 확인합니다.'],
 TH:['허벅지 인장 핀','HTie_Pin','허벅지와 크랭크를 잇는 스프링의 허벅지 쪽 고리입니다.'],
 TK:['크랭크 인장 핀','KTie_Pin','허벅지와 크랭크를 잇는 스프링의 크랭크 쪽 고리입니다.'],
 B:['로커 쪽 짧은 링크','B_Outer','폭 14.6 mm의 짧은 링크 P16과 로커 P07이 만나는 회전축입니다.'],
 A:['크랭크 쪽 짧은 링크','A_Outer','짧은 링크와 무릎 크랭크가 만나는 회전축입니다.'],
 N:['무릎','N_Outer','허벅지와 종아리 사이의 회전축입니다.'],
 U:['긴 링크 위쪽','U_Outer','P08의 위쪽 베어링을 로커 P07이 지지합니다. Ø11 mm 받침과 둥글게 보강한 뿌리를 확인합니다.'],
 L:['긴 링크 아래쪽','L_Outer','축 간격 109 mm인 P08과 종아리의 연결부입니다. P08 양 끝은 Ø16 mm이며 몸체는 홈이 없는 8 × 6 mm 단면입니다.']
 };
 const canvas=Q('cut-canvas'),ctx=canvas.getContext('2d'),joint=Q('cut-joint'),plane=Q('cut-plane');
 const windows={RP:[-53,15],HP:[-16,54],KP:[-16,54],R:[-24,18],H:[-33,22],K:[-22,23],RS:[-16,22]};
 let rows=[],slices=[],picked='',hover='',current,shiftX=0,shiftY=0,magnify=1,scale=1,frame=0,dirty=true;
 let hatch=true,tap=null,measuring=false,marks=[],hoverMark=null,screenMatrix;
 joint.innerHTML=Object.entries(sets).map(([id,[name]])=>opt(id,id+'　'+name)).join('');
 joint.value='R';
 const transverse=()=>plane.value==='transverse';
 // The two stills and their orthographic matrices are exported together from
 // the same neutral CAD snapshot. Only the indicators change during slicing.
 const anchors=new Map(Object.entries(sets).map(([id,entry])=>{
   const center=byID.get("FR_"+entry[1]).mid.clone();
   // Pinion sections pass through the drive axis even if the mesh bounds are rounded.
   if(id.endsWith('P')){
     const pin=v3(...localAt('FR',...pinions[id[0]]));
     if(id==='RP')pin.x=center.x;else pin.y=center.y;
     if(pin.distanceTo(center)>.002)throw Error(id+' 피니언 중심과 CAD 구동축이 다릅니다.');
     return [id,pin]
   }
   return [id,center]
 }));
 const locator=(()=>{
   const cameras=JSON.parse(Q('cut-cameras').textContent);
   const markers=Q('cut-targets'),targetButtons=new Map(),views=[];
   const pins={HP:[0,.06],RS:[0,.21],S:[0,.35],U:[0,.50],TH:[0,.65],L:[0,.79],N:[0,.94],KP:[1,.06],RP:[1,.19],R:[1,.32],B:[1,.45],H:[1,.57],A:[1,.69],K:[1,.81],TK:[1,.94]};
   const reference=id=>sets[id][1];

   function select(id){
     if(!id||id===joint.value)return;
     joint.value=id;
     joint.dispatchEvent(new Event('change',{bubbles:true}))
   }
   for(const id of anchors.keys()){
     const b=document.createElement('button');b.type='button';
     b.textContent=id;b.dataset.joint=id;
     b.title=id+' · '+sets[id][0];b.setAttribute('aria-label',b.title);
     b.onclick=()=>select(id);markers.appendChild(b);targetButtons.set(id,b)
   }
   const watch=new ResizeObserver(()=>{if(state.page==='section'&&current)paintMaps()});
   for(const [key,element] of [['overview','cut-map'],['detail','cut-detail']]){
     const data=cameras[key],elementCanvas=Q(element),photo=new Image();
     const view={element:elementCanvas,photo,detail:key==='detail',data,points:[]};
     view.matrix=new T.Matrix4().fromArray(data.matrix);
     photo.onload=()=>{if(state.page==='section'&&current)paintMaps()};
     photo.src=data.src;views.push(view);watch.observe(elementCanvas);
     elementCanvas.onclick=e=>{
       const bounds=elementCanvas.getBoundingClientRect();
       const nearest=view.points.map(([id,x,y])=>[id,Math.hypot(x-e.clientX+bounds.left,y-e.clientY+bounds.top)]).sort((a,b)=>a[1]-b[1])[0];
       if(nearest&&nearest[1]<=18)select(nearest[0])
     }
   }
   function localPlane(){
     const x=current.along==='X',z=current.along==='Z';
     const a=z?v3(0,0,1):x?v3(1,0,0):v3(0,1,0),d=x?v3(0,1,0):v3(1,0,0),h=z?v3(0,1,0):v3(0,0,1);
     const theta=+Q('cut-turn').value*Math.PI/180,c=Math.cos(theta),s=Math.sin(theta);
     // Invert the same basis used by slice(): q=d*cos + z*sin.
     const q=d.clone().multiplyScalar(c).addScaledVector(h,s);
     const up=d.clone().multiplyScalar(-s).addScaledVector(h,c);
     const normal=transverse()?a:q,along=transverse()?q:a;
     const center=anchors.get(current.id).clone().addScaledVector(normal,+Q('cut-offset').value);
     const half=current.horn?19:current.small?11:14;
     const range=(!transverse()&&current.horn)?windows[current.id]:[-half,half];
     const at=(i,j)=>center.clone().addScaledVector(along,i===1?range[1]:range[0]).addScaledVector(up,half*.79*j);
     return {corners:[at(-1,-1),at(1,-1),at(1,1),at(-1,1)],center,tip:at(1,0),origin:anchors.get(current.id)}
   }
   function render(view,cut){
     const {element,detail,photo,data,matrix}=view;
     const w=element.clientWidth,h=element.clientHeight;
     if(!w||!h||!photo.naturalWidth)return;
     const density=limit(devicePixelRatio||1,1.5,2);
     if(element.width!==Math.round(w*density)||element.height!==Math.round(h*density)){
       element.width=Math.round(w*density);element.height=Math.round(h*density)
     }
     const g=element.getContext('2d');
     g.setTransform(density,0,0,density,0,0);g.clearRect(0,0,w,h);
     const k=detail?Math.min(h/(data.height*.9),w/(data.width*.79)):Math.min(h/data.height,w/(data.width*.87));
     const width=k*data.width,height=k*data.height;
     const px=(w-width)/2,py=(h-height)/2;
     const project=point=>{
       const p=point.clone().applyMatrix4(matrix);
       return [px+width*(p.x+1)/2,py+height*(1-p.y)/2]
     };
     g.imageSmoothingQuality='high';
     g.drawImage(photo,px,py,width,height);
     const line=(points,color,weight=1.5,fill='')=>{
       g.beginPath();g.moveTo(...points[0]);
       for(const p of points.slice(1))g.lineTo(...p);
       if(fill){g.closePath();g.fillStyle=fill;g.fill()}
       g.lineJoin='round';g.strokeStyle=color;g.lineWidth=weight;g.stroke()
     };
     const circle=([x,y],r,fill,color,weight=1)=>{
       g.beginPath();g.arc(x,y,r,0,2*Math.PI);g.fillStyle=fill;g.fill();
       g.strokeStyle=color;g.lineWidth=weight;g.stroke()
     };
     view.points=Array.from(anchors,([id,p])=>[id,...project(p)]);
     const marker=project(cut.origin),center=project(cut.center);
     const active=joint.value,short=h<175||w<210;
     if(detail){
       const size=limit(Math.min(h*.165,w*.122),16,26);
       markers.style.setProperty('--pin-size',size+'px');
       for(const [id,x,y] of view.points){
         const [right,fraction]=pins[id],b=targetButtons.get(id),on=id===active;
         const tx=right?w-size*.5-7:size*.5+7,ty=limit(fraction*h,size/2+2,h-size/2-2);
         b.style.left=tx+'px';b.style.top=ty+'px';press(b,on);
         const points=[[tx,ty],[tx*.68+x*.32,ty],[x,y]];
         line(points,'#13191d8c',on?3.7:2.6);
         line(points,on?'#fff8e8':'#ffffffe0',on?2:1);
         if(!on)circle([x,y],short?1.75:2.8,'#ffffff','#20282c',1)
       }
     }else{
       const [x,y]=marker,r=short?9:12;
       const label=[x+(x>w*.58?-1:1)*r*2.55,y+(y>h*.62?-1:1)*r*2.25];
       label[0]=limit(label[0],r+2,w-r-2);label[1]=limit(label[1],r+2,h-r-2);
       line([marker,label],'#ffffff',3.7);line([marker,label],'#be2631',1.7);
       circle(label,r,'#b51d2d','#fff',1.7);
       g.font='700 '+(short?9:11)+'px Arial,sans-serif';g.fillStyle='white';
       g.textAlign='center';g.textBaseline='middle';g.fillText(active,...label)
     }
     // Highlight the selected *physical* plane, including inboard/occluded axes.
     // A tick on the positive horizontal edge shows in-plane rotation.
     const corners=cut.corners.map(project);
     line(corners,'#053d49c2',detail?3:2.3,'#04dbc244');
     line(corners,'#38ffe2',detail?1.7:1,'#03e3d12e');
     if(detail){
       const tip=project(cut.tip);
       line([center,tip],'#124e55',3);line([center,tip],'#75ffeb',1.5);
       circle(tip,2,'#b3fff3','#005453');
       if(Math.hypot(center[0]-marker[0],center[1]-marker[1])>5){
         line([marker,center],'#fff',2);line([marker,center],'#9e2f32',1);
         circle(center,2.8,'#00e6c8','#0b5056')
       }
     }
     const radius=detail?(short?3.4:4.6):(short?2.6:3.8);
     circle(marker,radius+2.5,'#be27322a','#1c1d20c4',1.1);
     circle(marker,radius,'#d82936','#fff',1.9);
     Object.assign(element.dataset,{joint:active,plane:plane.value,turn:Q('cut-turn').value,offset:Q('cut-offset').value,
       origin:marker.map(v=>v.toFixed(4)).join(','),center:center.map(v=>v.toFixed(4)).join(',')});
     element.setAttribute('aria-label',(detail?'오른쪽 앞다리':'전신 부감도')+' · '+sets[active][0]+' · '+(transverse()?'횡단면':'종단면'))
   }
   function paintMaps(){
     const cut=localPlane(),offset=+Q('cut-offset').value;
     Q('cut-map-name').textContent=current.id+' · '+sets[current.id][0];
     Q('cut-map-name').dataset.code='FR / '+current.id;
     Q('cut-map-pose').textContent=(offset>0?'+':'')+offset.toFixed(1)+' mm　'+Q('cut-turn').value+'°';
     for(const view of views)render(view,cut)
   }
   return paintMaps
 })();
 const motions=new Map();
 function style(b){
   const p=b.info,n=p.id.slice(3),suffix=n.split('_').pop();
   const colors={servo:'#bbc1c7',bolt:'#d15a4c',insert:'#d79a39',spring:'#d49433',bearing:'#4888a5',washer:'#ad92c2',horn:'#697578',oem:'#d15a4c'};
   const color=n.endsWith('Pinion')?'#de655a':n.endsWith('Sector')?'#45a499':suffix.startsWith('Inner')?'#99cce1':
       suffix==='Sleeve'?'#d8a33d':colors[p.category]||['#a8a1a5','#b0bccb','#c9a29a','#c7cdd7','#97877e'][parseInt(n.slice(1,3),10)%5]||'#8996a3';
   return [color,n.startsWith('G_')?p.name:p.name.split(' · ')[0]];
 }
 function collect(){
   const id=joint.value,k=id[0],horn=!!windows[id],entry=sets[id];
   const anchor=anchors.get(id),xAxis=k==='R'||k==='S',zAxis=false,a=xAxis?'x':'y',d=xAxis?'y':'x';
   const mounts={R:'01|02|03',RS:'01|04|02',RP:'01|02|03',H:'02|05|07|14|20',HP:'02|05|07|14|20',
     K:'02|15|21',KP:'02|15|21',S:'01|04',TH:'05|14',TK:'15',B:'07|16',A:'15|16',N:'05|06|12|13',U:'07|08',L:'06|08'};
   const tag=id==='R'?'RD':id==='S'?'RLever':k==='T'?id[1]+'Tie':id==='RS'?id:k;
   const gear=horn&&id!=='RS'?('|G_'+k+'|'+k+'_|B_'+k+'(Pin|Disc)'):'';
   const tether=id==='S'?'|Roll_':k==='T'?'|Knee_':'';
   const pattern=new RegExp('^(P('+mounts[id]+')_|'+tag+'_|[BW]_'+tag+'(Axle|Pivot|$)'+gear+tether+')');
   rows=[];
   for(const b of bodies){
     if(!b.info.id.startsWith('FR_'))continue;
     const code=b.info.id.slice(3),index=code.startsWith('P')?1:-1;
     if(!pattern.test(code))continue;

     const mesh=b.original||b.object.geometry,pos=mesh.attributes.position;
     const xy=new Float64Array(pos.count*3);
     for(let i=0;i<pos.count;i++){
       xy[i*3]=(zAxis?pos.getZ(i):xAxis?pos.getX(i):pos.getY(i))+b.mid[a]-anchor[a];
       xy[i*3+1]=(xAxis?pos.getY(i):pos.getX(i))+b.mid[d]-anchor[d];
       xy[i*3+2]=zAxis?pos.getY(i)+b.mid.y-anchor.y:pos.getZ(i)+b.mid.z-anchor.z
     }
     const [color,label]=style(b);
     rows.push({xy,faces:mesh.index.array,code,label,color,rank:index<0?(b.info.category==='bolt'?0:1):index+2})
   }
   rows.sort((x,y)=>x.rank-y.rank);
   current={id,horn,along:a.toUpperCase(),small:k==='A'||k==='B'||k==='T'};
   Q('cut-title').textContent=entry[0]+' 단면';
   Q('cut-info').textContent=entry[2];
 }
 // Join segments by shared endpoints. A 0.000013 mm half-open offset excludes
 // coincident mesh faces and makes sections through vertices unambiguous.
 function slice(row,s,c,depth,cross){
   const xyz=row.xy,f=row.faces,verts=new Float64Array(xyz.length);
   for(let i=0;i<xyz.length;i+=3){
     const x=xyz[i],y=xyz[i+1],z=xyz[i+2],q=y*c+z*s;
     verts[i]=cross?q:x;
     verts[i+1]=y*s-z*c;
     verts[i+2]=(cross?x:q)-depth-.000013
   }
   const nodes=new Map(),edges=[];
   function point(i,j){
     if(verts[i+2]>0){const t=i;i=j;j=t}
     const a=verts[i+2]/(verts[i+2]-verts[j+2]);
     const x=verts[i]+(verts[j]-verts[i])*a,y=verts[i+1]+(verts[j+1]-verts[i+1])*a;
     const key=Math.round(x*1e7)+','+Math.round(y*1e7);
     let p=nodes.get(key);
     if(!p){p={x,y,edges:[]};nodes.set(key,p)}
     return p
   }
   for(let i=0;i<f.length;i+=3){
     const a=f[i]*3,b=f[i+1]*3,d=f[i+2]*3;
     const u=verts[a+2]>0,v=verts[b+2]>0,w=verts[d+2]>0;
     if(u===v&&v===w)continue;
     const from=u!==v?point(a,b):point(b,d),to=w!==u?point(d,a):point(b,d);
     if(from===to)continue;
     const edge={from,to,used:false};edges.push(edge);from.edges.push(edge);to.edges.push(edge)
   }
   const path=new Path2D();let count=0;
   for(const start of edges){
     if(start.used)continue;
     const chain=[start.from];let p=start.from,edge=start;
     do{
       edge.used=true;p=p===edge.from?edge.to:edge.from;chain.push(p);
       edge=p.edges.find(e=>!e.used)
     }while(edge&&p!==start.from);
     if(p!==start.from||chain.length<4)continue;
     path.moveTo(p.x,p.y);for(const pt of chain)path.lineTo(pt.x,pt.y);path.closePath();count++
   }
   return count?{...row,path}:null
 }
 function calculate(){
   const angle=+Q('cut-turn').value*Math.PI/180;
   slices=rows.map(r=>slice(r,Math.sin(angle),Math.cos(angle),+Q('cut-offset').value,transverse())).filter(Boolean);
   if(!slices.some(s=>s.code===picked))picked='';
   hover='';
   const key=slices.map(v=>v.code).join(' ');
   if(Q('cut-list').dataset.parts!==key){
     Q('cut-list').dataset.parts=key;
     Q('cut-list').innerHTML=slices.map(v=>'<button data-cut="'+v.code+'" title="'+escapeName(v.label+' · FR_'+v.code)+'"><i style="background:'+v.color+'"></i><span>'+escapeName(v.label)+'</span><code>'+v.code+'</code></button>').join('');
     Q('cut-list').scrollTop=0
   }
   Q('cut-count').textContent=slices.length+'개';
   canvas.dataset.joint=current.id;canvas.dataset.plane=plane.value;canvas.dataset.offset=Q('cut-offset').value;
   locator();
   marks=[];hoverMark=null;dirty=false
 }
 function stripeTexture(reverse){
   const tile=document.createElement('canvas');tile.width=tile.height=9;
   const g=tile.getContext('2d');g.strokeStyle='#12233045';g.lineWidth=.9;
   g.beginPath();g.moveTo(-1,reverse?-1:10);g.lineTo(10,reverse?10:-1);g.stroke();
   return ctx.createPattern(tile,'repeat')
 }
 const stripes=[stripeTexture(false),stripeTexture(true)];
 function draw(){
   frame=0;if(state.page!=='section')return;
   if(dirty)calculate();
   const w=canvas.clientWidth,h=canvas.clientHeight;if(!w||!h)return;
   const dpi=Math.max(1,Math.min(2,window.devicePixelRatio||1));
   if(canvas.width!==Math.round(w*dpi)||canvas.height!==Math.round(h*dpi)){canvas.width=Math.round(w*dpi);canvas.height=Math.round(h*dpi)}
   ctx.setTransform(dpi,0,0,dpi,0,0);
   ctx.fillStyle='#faf8f3';ctx.fillRect(0,0,w,h);
   const caption=Q('cut-caption'),tools=Q('cut-zoom');
   const top=Math.max(caption.offsetTop+caption.offsetHeight,tools.offsetTop+tools.offsetHeight)+9;
   const bottom=h<460?34:47,height=Math.max(1,h-top-bottom);
   const span=current.horn?(current.id.endsWith('P')?57:44):current.small?20:25;
   const [lo,hi]=current.id[0]==='T'&&!transverse()?[-22,10]:transverse()?(current.horn?[-30,30]:[-15,15]):windows[current.id]||[-12.5,17.5];
   scale=Math.min(Math.max(1,w-42)/(hi-lo),height/span)*magnify;
   const ox=w/2+shiftX-scale*(lo+hi)/2,oy=top+height/2+shiftY;
   const tr=screenMatrix=new DOMMatrix([scale,0,0,scale,ox,oy]);
   ctx.save();ctx.beginPath();ctx.rect(0,top,w,height);ctx.clip();
   const unit=scale<6?5:scale<16?2:scale>65?.5:1;
   const step=unit*scale;
   ctx.lineWidth=.7;
   function line(x,y,u,v,col){ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);ctx.strokeStyle=col;ctx.stroke()}
   for(let i=Math.ceil(-ox/step);i*step+ox<w;i++)line(i*step+ox,top,i*step+ox,h-bottom,i%5?'#e3e4e1':'#cfd3d2');
   for(let i=Math.ceil((top-oy)/step);i*step+oy<h-bottom;i++)line(0,i*step+oy,w,i*step+oy,i%5?'#e3e4e1':'#cfd3d2');
   const active=hover||picked;
   for(const r of slices){
     r.display=new Path2D();r.display.addPath(r.path,tr);
     ctx.globalAlpha=active&&active!==r.code?.36:1;
     ctx.fillStyle=r.color;ctx.fill(r.display,'evenodd');
     if(hatch){ctx.fillStyle=stripes[(r.rank+(r.code.endsWith('_Inner')?1:0))%2];ctx.fill(r.display,'evenodd')}
     ctx.strokeStyle=active===r.code?'#8a241d':'#263039';ctx.lineWidth=active===r.code?2.1:1.15;
     ctx.lineJoin='round';ctx.stroke(r.display)
   }
   ctx.globalAlpha=1;ctx.setLineDash([14,5,3,5]);ctx.lineWidth=1;
   line(0,oy,w,oy,'#093452b3');
   if(transverse())line(ox,top,ox,h-bottom,'#093452b3');
   ctx.setLineDash([]);
   let distance='';
   if(measuring&&marks.length){
     const start=marks[0],end=marks[1]||hoverMark;
     const a=start.matrixTransform(tr),b=end?.matrixTransform(tr);
     if(b){
       ctx.lineWidth=4;line(a.x,a.y,b.x,b.y,'white');
       ctx.lineWidth=2;line(a.x,a.y,b.x,b.y,'#b20d28');
       distance='두 점 사이 약 '+Math.hypot(end.x-start.x,end.y-start.y).toFixed(2)+' mm'
     }
     for(const p of b?[a,b]:[a]){
       ctx.beginPath();ctx.arc(p.x,p.y,4,0,Math.PI*2);
       ctx.fillStyle='#b20d28';ctx.fill();ctx.strokeStyle='white';ctx.lineWidth=1.5;ctx.stroke()
     }
   }
   ctx.restore();
   ctx.font='600 11px Consolas,monospace';ctx.fillStyle='#47505a';
   const unitLength=[.2,.5,1,2,5,10,20,50].filter(v=>v*scale<Math.min(132,w*.25)).pop()||.1;
   const x=w<600?13:28,y=h-(bottom/2)+3,dx=unitLength*scale;
   ctx.lineWidth=1.5;line(x,y,x+dx,y,'#263039');line(x,y-4,x,y+4,'#263039');line(x+dx,y-4,x+dx,y+4,'#263039');
   ctx.fillText(unitLength+' mm',x+dx+8,y+3);
   Q('cut-readout').textContent=(transverse()?'횡단면':'종단면')+'　'+current.along+'축　·　'+unit+' mm 격자';
   const hit=slices.find(b=>b.code===active);
   Q('cut-picked').hidden=!(hit||measuring);
   if(measuring)Q('cut-picked').textContent=distance||(marks.length?'끝점을 선택하세요':'거리를 잴 두 점을 차례로 선택하세요');
   else if(hit)Q('cut-picked').textContent=hit.label+'　·　FR_'+hit.code;
   for(const el of Q('cut-list').children)press(el,el.dataset.cut===active);
 }
 function refresh(recut=false){
   dirty=dirty||recut;
   if(!frame)frame=requestAnimationFrame(draw)
 }
 function seekCut(){
   const val=+Q('cut-offset').value;
   Q('cut-distance').textContent=(val>0?'+':'')+val.toFixed(1)+' mm';
   Q('cut-degrees').textContent=Q('cut-turn').value+'°';
   refresh(true)
 }
 function fitCut(){magnify=1;shiftX=shiftY=0;refresh()}
 function centerCut(){Q('cut-turn').value=Q('cut-offset').value=0;seekCut()}
 function chooseJoint(){
   picked=hover='';collect();
   const off=Q('cut-offset'),range=transverse()?(current.horn?24:12):(current.horn?15:current.small?6:10);
   const bounds=transverse()&&current.horn?windows[current.id]:[-range,range];
   off.min=bounds[0];off.max=bounds[1];
   centerCut();fitCut()
 }
 function measureMode(on){
   measuring=on;marks=[];hoverMark=null;picked=hover='';
   canvas.classList.toggle('measuring',on);press(Q('cut-measure'),on);refresh()
 }
 function reset(){plane.value='axial';hatch=true;press(Q('cut-hatch'),true);measureMode(false);chooseJoint()}
 function toggle(code){if(measuring)measureMode(false);hover='';picked=picked===code?'':code;refresh()}
 function zoomCut(factor){magnify=limit(magnify*factor,.38,8);refresh()}
 function hit(e){
   const rect=canvas.getBoundingClientRect(),x=e.clientX-rect.left,y=e.clientY-rect.top;
   ctx.save();ctx.resetTransform();
   const entry=slices.find(r=>r.display&&ctx.isPointInPath(r.display,x,y,'evenodd'));ctx.restore();return entry?.code||''
 }
 function point(e){return [e.clientX,e.clientY]}
 function worldPoint(e){
   const box=canvas.getBoundingClientRect();
   return new DOMPoint(e.clientX-box.left,e.clientY-box.top).matrixTransform(screenMatrix.inverse())
 }
 const spread=()=>{const [a,b]=motions.values();return Math.hypot(a[0]-b[0],a[1]-b[1])};
 canvas.onpointerdown=e=>{
   canvas.setPointerCapture(e.pointerId);motions.set(e.pointerId,point(e));tap=motions.size===1?point(e):null
 };
 canvas.onpointermove=e=>{
   if(motions.has(e.pointerId)){
     const [x,y]=motions.get(e.pointerId),distance=motions.size===2?spread():0;
     motions.set(e.pointerId,point(e));
     hover='';
     if(distance)zoomCut(spread()/distance);
     else {shiftX+=e.clientX-x;shiftY+=e.clientY-y;refresh()}
   }else if(measuring){
     if(marks.length===1){hoverMark=worldPoint(e);refresh()}
   }else{
     const id=hit(e);if(hover!==id){hover=id;refresh()}
   }
 };
 canvas.onpointerup=e=>{
   motions.delete(e.pointerId);
   if(tap&&Math.hypot(e.clientX-tap[0],e.clientY-tap[1])<4){
     if(measuring){
       if(marks.length===2)marks=[];
       marks.push(worldPoint(e));hoverMark=null;refresh()
     }else toggle(hit(e))
   }
   tap=null
 };
 canvas.onpointercancel=e=>{motions.delete(e.pointerId);tap=null};
 canvas.onpointerleave=()=>{hover='';hoverMark=null;refresh()};
 canvas.addEventListener('wheel',e=>{e.preventDefault();zoomCut(Math.exp(-.00135*e.deltaY))},{passive:false});
 canvas.onkeydown=e=>{
   if(e.key==='Home')fitCut();
   else if(e.key==='+'||e.key==='=')zoomCut(1.2);
   else if(e.key==='-')zoomCut(1/1.2);
   else if(e.key==='Escape')measureMode(false);
   else if(e.key.startsWith('Arrow')){
     const input=Q(['ArrowUp','ArrowDown'].includes(e.key)?'cut-turn':'cut-offset');
     if(['ArrowUp','ArrowRight'].includes(e.key))input.stepUp();else input.stepDown();seekCut()
   }else return;
   e.stopPropagation();e.preventDefault()
 };
 Q('cut-plus').onclick=()=>zoomCut(1.23);Q('cut-minus').onclick=()=>zoomCut(1/1.23);
 Q('cut-fit').onclick=fitCut;
 Q('cut-list').onclick=e=>{const b=e.target.closest('button');if(b)toggle(b.dataset.cut)};
 joint.onchange=plane.onchange=chooseJoint;
 new ResizeObserver(()=>{if(state.page==='section')refresh()}).observe(canvas);
 function open(){
   Q('tools').innerHTML='<label class="cut-adjust">절단면 이동<output id="cut-distance"></output><input type="range" id="cut-offset" aria-label="절단면 이동 mm" step=".1" min="-10" max="10" value="0"></label>'+
     '<label class="cut-adjust">축 둘레 회전<output id="cut-degrees"></output><input type="range" id="cut-turn" aria-label="축 둘레 회전 각도" step="1" min="-90" max="90" value="0"></label>'+
     cluster(button('cut-center','축 중심')+button('cut-hatch','해칭')+button('cut-measure','거리 측정'))+note('드래그로 이동 · 휠로 확대 · 부품을 눌러 강조');
   Q('cut-turn').oninput=Q('cut-offset').oninput=seekCut;
   Q('cut-center').onclick=centerCut;
   Q('cut-measure').onclick=()=>measureMode(!measuring);
   Q('cut-hatch').onclick=()=>{hatch=!hatch;press(Q('cut-hatch'),hatch);refresh()};
   reset()
 }
 // The internal H web is in front of the pinion from the right. To expose
 // the teeth in the profile, intersect the four originals with a common
 // plane through the pinion centers. Orbiting restores the uncut assembly.
 let reducerPaths,projectedGears=[];
 function reducerLayout(c,project,width,height){
   if(!reducerPaths){
     const depth=byID.get('FR_G_HPinion').mid.y;
     if(Math.abs(depth-byID.get('FR_G_KPinion').mid.y)>.002)throw Error('H·K 피니언 단면 불일치');
     reducerPaths=['HSector','KSector','HPinion','KPinion'].map((part,index)=>{
       const b=byID.get('FR_G_'+part),geom=b.original,pos=geom.attributes.position;
       const xy=new Float64Array(pos.count*3);
       for(let i=0;i<pos.count;i++){
         xy[i*3]=pos.getY(i)+b.mid.y-depth;
         xy[i*3+1]=pos.getX(i)+b.mid.x-mounts.FR[0];
         xy[i*3+2]=pos.getZ(i)+b.mid.z-mounts.FR[2]
       }
       const layer=slice({xy,faces:geom.index.array},0,1,0,true);
       if(!layer)throw Error(part+' 단면 추출 실패');
       return {path:layer.path,part,fill:['#cb3d37','#37454f','#c6dce1','#c6dce1'][index]}
     })
   }
   const [x,y]=project(0,0),u=project(1,0)[0]-x,v=y-project(0,1)[1];
   const trans=new DOMMatrix([u,0,0,v,x,y]);
   c.save();
   c.fillStyle='#fbf9f4';c.fillRect(0,0,width,height);
   const step=Math.max(10*Math.abs(u),8);
   c.strokeStyle='#ddd9d150';c.lineWidth=1;c.beginPath();
   for(let a=(x%step+step)%step;a<width;a+=step){c.moveTo(a,0);c.lineTo(a,height)}
   for(let a=(y%step+step)%step;a<height;a+=step){c.moveTo(0,a);c.lineTo(width,a)}
   c.stroke();
   projectedGears=[];
   reducerPaths.forEach(({path,fill,part},i)=>{
     const projected=new Path2D();projected.addPath(path,trans);
     const id=state.zone+'_G_'+part;
     projectedGears.push({projected,id});
     c.fillStyle=state.id===id?'#e9a343':fill;c.fill(projected,'evenodd');
     c.fillStyle=stripes[i<2?0:1];c.fill(projected,'evenodd');
     c.strokeStyle='#1b2930';c.lineWidth=width<580?.72:1.14;c.stroke(projected)
   });
   c.restore();
   return reducerPaths.length
 }
 function reducerHit(x,y){
   const c=Q('annotations').getContext('2d');
   c.save();c.resetTransform();
   const picked=projectedGears.find(v=>c.isPointInPath(v.projected,x,y,'evenodd'));
   c.restore();
   return picked?.id||''
 }
 return {open,reset,reducerLayout,reducerHit,slice}
})();
