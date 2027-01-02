// The application treats all CAD positions as millimetres, with Z pointing up.
const studio=['hero','detail','front','leg','rear'].includes(new URLSearchParams(location.search).get('photo'));
if(studio)document.body.classList.add('studio');
const Q=id=>document.getElementById(id), T=THREE, v3=(...p)=>new T.Vector3(...p);
const {mounts,foot:localFoot,pinions,ratios,dimensions,visor,armInset,rollPivot,roof,hkGap,hkPost,hkPitch,gearModules,earZ,cases,outputs,driveRatio}=DATA.layout;
const localAt=(leg,x,y,z)=>[mounts[leg][0]+x,mounts[leg][1]+(leg[1]==='R'?y:-y),mounts[leg][2]+z];
const halfLength=mounts.FR[0],baseOffset=-mounts.FR[1];
const limit=(v,low,high)=>Math.max(low,Math.min(v,high));
const viewport=Q('mount'), scene=new T.Scene(), eye=new T.OrthographicCamera(-1,1,1,-1,1,2401);
const portable=!studio&&(matchMedia('(pointer: coarse)').matches||navigator.maxTouchPoints>0||window.innerWidth<=760);
const gl=(()=>{
  try{
    const canvas=document.createElement('canvas'),options={alpha:true,antialias:true,preserveDrawingBuffer:portable,powerPreference:portable?'default':'high-performance'};
    const context=canvas.getContext('webgl2',options);
    if(context)return new T.WebGLRenderer({canvas,context,...options})
  }catch(_){}
  return null
})();
const fallbackGPU=(()=>{
 if(!gl)return true;
 const g=gl.getContext(),e=g.getExtension('WEBGL_debug_renderer_info');
 return !!e&&/swiftshader|llvmpipe|software rasterizer/i.test(g.getParameter(e.UNMASKED_RENDERER_WEBGL))
})();
const lean=!studio&&(portable||fallbackGPU);
const surface=gl?gl.domElement:document.createElement('canvas');
surface.tabIndex=0;
surface.setAttribute('aria-label','조립도. 방향키로 회전, 더하기와 빼기로 확대 및 축소, 홈 키로 보기 복원');
viewport.appendChild(surface);
eye.up.set(0,0,1);
const lamps=[
  [0xfff3e4,1.35,384,538,742],
  [0xe2ecff,2.75,-120,-357,384],
  [0xffdeb6,1.46,460,-430,118],
  [0xf8f5ed,.69,-470,370,86]
].map(([color,power,x,y,z])=>{
  const l=new T.DirectionalLight(color,power);l.position.set(x,y,z);return l
});
scene.add(...lamps,new T.HemisphereLight(0xfdf8f1,0x494350,.59));
// Fill only when looking up at the chassis. The original lamps all sit above it.
const underLight=new T.DirectionalLight(0xfffaf3,0);
underLight.position.set(310,-265,-440);
scene.add(underLight);
if(gl){
  // Local reflective studio lamps illuminate nearby and distant panels at
  // different angles and intensities, retaining the actual surface normals.
  const mainLight=new T.PointLight(0xfff2e2,408000);
  mainLight.position.set(250,255,375);
  const kicker=new T.PointLight(0xffeee1,155000);
  kicker.position.set(-300,180,175);
  scene.add(mainLight,kicker);
  const key=lamps[0];
  gl.shadowMap.enabled=!lean;gl.shadowMap.type=T.PCFSoftShadowMap;
  // The light and its projection are fixed. Orbiting and zooming do not
  // require rasterizing the entire assembly a second time on each frame.
  gl.shadowMap.autoUpdate=false;
  key.castShadow=true;key.shadow.mapSize.set(2048,2048);
  Object.assign(key.shadow.camera,{left:-320,right:320,top:330,bottom:-350,near:10,far:1760});
  key.shadow.bias=-.00018;key.shadow.normalBias=.29;
  // A neutral studio with elongated white light panels for metal reflections.
  const w=384,h=192,pixels=new Uint8Array(4*w*h);
  for(let j=0;j<h;j++)for(let i=0;i<w;i++){
    const x=i/w,y=j/h;
    const strip=(u,v,a,b)=>Math.exp(-Math.pow((x-u)/a,10)-Math.pow((y-v)/b,10));
    const value=5+12*y+239*strip(.33,.69,.14,.07)+240*strip(.69,.58,.018,.20)+
      218*strip(.03,.45,.032,.2)+170*strip(.6,.27,.11,.025)+233*strip(.27,.42,.22,.025),k=(j*w+i)*4;
    pixels[k]=Math.min(255,value);pixels[k+1]=Math.min(255,value*1.02);
    pixels[k+2]=Math.min(255,value*1.06);pixels[k+3]=255
  }
  const illumination=new T.DataTexture(pixels,w,h);
  illumination.mapping=T.EquirectangularReflectionMapping;illumination.needsUpdate=true;
  scene.environment=illumination
}

// A view-space, depth-aware ambient occlusion pass. The orthographic depth
// interval is exactly 2400 mm and the normal comes from local depth gradients.
function occlusionPass(){
  if(!gl?.capabilities.isWebGL2)return null;
  const fb=new T.WebGLRenderTarget(1,1,{samples:Math.min(4,gl.capabilities.maxSamples),depthBuffer:true});
  fb.depthTexture=new T.DepthTexture(1,1,T.UnsignedIntType);
  const screen=new T.Scene(),ortho=new T.OrthographicCamera(-1,1,1,-1,0,2);
  const uniforms={source:{value:fb.texture},depthMap:{value:fb.depthTexture},size:{value:new T.Vector2(1,1)},pixel:{value:1}};
  const material=new T.ShaderMaterial({
    uniforms,depthTest:false,depthWrite:false,
    vertexShader:'varying vec2 coord;void main(){coord=uv;gl_Position=vec4(position.xy,0.,1.);}',
    fragmentShader:[
      'varying vec2 coord;',
      'uniform sampler2D source, depthMap;',
      'uniform vec2 size;',
      'uniform float pixel;',
      'void main(){',
      ' vec4 c=texture2D(source,coord);',
      ' float z=texture2D(depthMap,coord).r*2400.;',
      ' vec3 n=normalize(vec3(dFdx(z),dFdy(z),pixel));',
      ' float sum=0.;',
      ' if(z<2399.){',
      '   vec2 dir=vec2(.819,.574);',
      '   for(int i=0;i<16;i++){',
      '     float t=(float(i)+.5)/16.;',
      '     float r=clamp(10./pixel,7.,68.);',
      '     vec2 xy=dir*(1.5+(r-1.5)*t*t);',
      '     float other=texture2D(depthMap,coord+xy/size).r*2400.;',
      '     vec3 delta=vec3(xy*pixel,z-other);',
      '     float cosine=dot(n,normalize(delta));',
      '     sum+=max(0.,cosine-.12)*(1.-smoothstep(1.,12.,length(delta)));',
      '     dir=mat2(-.73737,.67549,-.67549,-.73737)*dir;',
      '   }',
      ' }',
      ' float grain=(fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))-.5)*.073;',
      ' gl_FragColor=vec4(c.rgb*(1.-clamp(.21*sum,0.,.68))*(1.+grain),c.a);',
      ' #include <colorspace_fragment>',
      '}'
    ].join('\n')
  });
  screen.add(new T.Mesh(new T.PlaneGeometry(2,2),material));
  return ()=>{
    const w=surface.width,h=surface.height;
    fb.setSize(w,h);uniforms.size.value.set(w,h);uniforms.pixel.value=(eye.top-eye.bottom)/h;
    gl.setRenderTarget(fb);gl.render(scene,eye);gl.setRenderTarget(null);gl.render(screen,ortho)
  }
}
const ao=lean?null:occlusionPass();
const unpack=(text,Type)=>{
  if(Uint8Array.fromBase64)return new Type(Uint8Array.fromBase64(text).buffer);
  const value=atob(text),bytes=new Uint8Array(value.length);
  for(let i=0;i<bytes.length;i++)bytes[i]=value.charCodeAt(i);
  return new Type(bytes.buffer)
};
document.body.dataset.layout='whole';
document.body.dataset.solids=String(DATA.bodies.length);
document.body.dataset.frameSha256=DATA.meshSources['frame.json'];
document.body.dataset.legSha256=DATA.meshSources['leg.json'];
document.body.dataset.loadsSha256=DATA.loadSha256;
const byID=new Map(), bodies=[], parts=DATA.bodies;
const frames=[Object.fromEntries(parts.map(b=>[b.group,new T.Matrix4()]))];
const geos=new Map();
// Decode each chunk once into the final CAD allocation. Avoid a second full
// uncompressed response body on memory-constrained phones.
async function inflateCAD(text,size){
  const out=new Uint8Array(size);
  const input=new ReadableStream({
    start(controller){
      for(let i=0;i<text.length;i+=65536)controller.enqueue(unpack(text.slice(i,i+65536),Uint8Array));
      controller.close()
    }
  });
  const stream=input.pipeThrough(new DecompressionStream('gzip')).getReader();
  let n=0;
  for(;;){
    const {done,value}=await stream.read();
    if(done)break;
    out.set(value,n);n+=value.length
  }
  if(n!==size)throw Error('CAD 표시 데이터 길이 오류');
  return out.buffer
}
let raw=await inflateCAD(binary,DATA.bytes);binary=null;
// Duplicate vertices only at creases. Smooth lighting on cylinders and curved
// rims while preserving the exact input coordinates and triangle ordering.
function smoothNormals(mesh){
  const xyz=mesh.attributes.position.array,idx=mesh.index.array;
  const heads=new Int32Array(xyz.length/3).fill(-1),next=new Int32Array(idx.length);
  const points=new Float32Array(3*idx.length),normals=new Float32Array(3*idx.length);
  const seeds=new Float32Array(3*idx.length),indices=new Uint32Array(idx.length);
  let count=0;
  const crease=Math.cos(26*Math.PI/180);
  for(let t=0;t<idx.length;t+=3){
    const a=3*idx[t],b=3*idx[t+1],c=3*idx[t+2];
    const ux=xyz[b]-xyz[a],uy=xyz[b+1]-xyz[a+1],uz=xyz[b+2]-xyz[a+2];
    const vx=xyz[c]-xyz[a],vy=xyz[c+1]-xyz[a+1],vz=xyz[c+2]-xyz[a+2];
    let x=uy*vz-uz*vy,y=uz*vx-ux*vz,z=ux*vy-uy*vx;
    const length=Math.sqrt(x*x+y*y+z*z)||1;x/=length;y/=length;z/=length;
    for(let i=t;i<t+3;i++){
      const j=idx[i];
      let k=heads[j];
      while(k!==-1&&seeds[3*k]*x+seeds[3*k+1]*y+seeds[3*k+2]*z<crease)k=next[k];
      if(k===-1){
        k=count++;next[k]=heads[j];heads[j]=k;
        seeds[3*k]=x;seeds[3*k+1]=y;seeds[3*k+2]=z;
        for(let m=0;m<3;m++)points[3*k+m]=xyz[3*j+m]
      }
      indices[i]=k;
      // Corner-angle weights keep long, narrow tessellation fans from bending
      // highlights on tangent fillets. Positions and face indices stay intact.
      const u=idx[t+(i-t+1)%3]*3,v=idx[t+(i-t+2)%3]*3,d=3*j;
      const dot=(xyz[u]-xyz[d])*(xyz[v]-xyz[d])+
        (xyz[u+1]-xyz[d+1])*(xyz[v+1]-xyz[d+1])+
        (xyz[u+2]-xyz[d+2])*(xyz[v+2]-xyz[d+2]);
      const w=Math.atan2(length,dot);
      normals[3*k]+=x*w;normals[3*k+1]+=y*w;normals[3*k+2]+=z*w
    }
  }
  mesh.setIndex(new T.BufferAttribute(count>65535?indices:new Uint16Array(indices),1));
  mesh.setAttribute('position',new T.BufferAttribute(points.slice(0,3*count),3));
  mesh.setAttribute('normal',new T.BufferAttribute(normals.slice(0,3*count),3));
  mesh.normalizeNormals()
}

// The surface on each of these covers is the intersection with an X-axis
// cylinder. Long triangles along the rim bias averaged vertex normals.
// Evaluate d(y²+z²)/d(y,z) in the unposed CAD coordinate system instead.
// Only touch tangent faces, keeping the separate rim, recess and bore normals.
function crownNormals(mesh,info){
  const id=info.id, [cx,cy,cz]=info.center;
  let arcs, y0=cy;
  if(!Object.hasOwn(roof,id))return;
  const skin=/^F1[45]_/.test(id)?2.86:1;
  arcs=[[0,roof[id]-850,850,1],[0,roof[id]-skin-850,850,-1]];
  const p=mesh.attributes.position.array,n=mesh.attributes.normal.array;
  for(const [yc,zc,r,s] of arcs)for(let i=0;i<p.length;i+=3){
    const y=p[i+1]+y0-yc,z=p[i+2]+cz-zc,h=Math.sqrt(y*y+z*z);
    if(Math.abs(h-r)>.002 || s*(n[i+1]*y+n[i+2]*z)<.88*h)continue;
    n[i]=0;n[i+1]=s*y/h;n[i+2]=s*z/h;
  }
}
const lowCost=lean;
const lite=lowCost?await inflateCAD(DATA.mobile.packed,DATA.mobile.bytes):null;
delete DATA.mobile.packed;
if(lite&&lite.byteLength!==DATA.mobile.bytes)throw Error('모바일 표시 데이터 길이 오류');
function geometry(key,small=false){
  if(small)key+=DATA.geometry.length;
  if(geos.has(key))return geos.get(key);
  const [start,points,indices]=small?DATA.mobile.geometry[key-DATA.geometry.length]:DATA.geometry[key],data=small?lite:raw;
  const mesh=new T.BufferGeometry();
  const p=new Float32Array(data,start,points*3);
  const idx=new (points>65535?Uint32Array:Uint16Array)(data,start+points*12,indices);
  mesh.setAttribute('position',new T.BufferAttribute(p,3));
  mesh.setIndex(new T.BufferAttribute(idx,1));
  mesh.computeBoundingBox();mesh.computeBoundingSphere();
  if(gl)smoothNormals(mesh);
  geos.set(key,mesh);
  return mesh
}
const legPart=/^(FR|FL|RR|RL)_/,lidPanel=p=>/^(L\d|F1[1-5]_)/.test(p.id);
const hatch=p=>/^(F1[67]_|[BW]_Hatch)/.test(p.id);
const battery=p=>/^BAT_/.test(p.id);
const isLid=p=>hatch(p)||battery(p)||lidPanel(p)||/^[BW]_(Crown|Spine)/.test(p.id);
const isBoard=p=>p.category==='pcb'||/^(B)_PCB/.test(p.id);
const isMotor=p=>p.category==='servo'||p.category==='horn'||p.category==='oem';
const section=p=>legPart.exec(p.id)?.[1]||(isLid(p)?'lid':isBoard(p)?'pcb':'base');
const regionNames={all:'전체',FR:'오른쪽 앞다리',FL:'왼쪽 앞다리',RR:'오른쪽 뒷다리',RL:'왼쪽 뒷다리',lid:'상판',pcb:'기판',base:'몸통'};
for(const info of parts){
  const mesh=geometry(info.mesh);
  if(gl&&!mesh.userData.crownChecked){
    crownNormals(mesh,info);mesh.userData.crownChecked=true
  }
  const steel=['elastic','spring','guide','bolt','oem','horn','washer','insert','bearing','metal','rod','spacer'].includes(info.category)||
    /M3Rod|AlTube|_Pitch|PCB_Y1/.test(info.id);
  const paintRed=['#d71d23','#d71924'].includes(info.color.toLowerCase());
  const dark=['#181e25','#212328'].includes(info.color.toLowerCase());
  const matte=/P19_|PCB_|_Lead|_Wire/.test(info.id);
  const tint=info.category==='bolt'?'#b0b5b7':paintRed?'#c31417':dark?'#212124':info.color;
  const coat=new T.MeshStandardMaterial({color:tint,metalness:steel?.63:.055,
    roughness:steel?.26:matte?.64:paintRed?.41:dark?.46:info.category==='print'?.425:.325,envMapIntensity:steel?1.84:paintRed?.54:dark?.25:.67,flatShading:!gl,side:T.DoubleSide});
  if(info.id.startsWith('PCB_Pixels')){coat.emissive.setHex(0xd9f2ff);coat.emissiveIntensity=1.4}
  if(info.id==='F09_Optic'){coat.metalness=.18;coat.roughness=.16}
  const finish=[coat];
  const object=new T.Mesh(mesh,coat);
  object.name=info.id;object.matrixAutoUpdate=false;
  object.castShadow=object.receiveShadow=true;
  const mid=v3(...info.center),offset=v3(...info.explode),corners=[];
  const lo=mesh.boundingBox.min,hi=mesh.boundingBox.max;
  for(const x of [lo.x,hi.x])for(const y of [lo.y,hi.y])for(const z of [lo.z,hi.z])corners.push(v3(x,y,z));
  const item={original:mesh,info,object,coat,finish,steel,tint,mid,offset,corners,muted:false,pos:section(info)};
  item.origin=new T.Matrix4().makeTranslation(mid.x,mid.y,mid.z);
  if(info.mirror)item.origin.scale(v3(1,-1,1));
  byID.set(info.id,item);bodies.push(item);scene.add(object)
}
raw=null;
function displayGeometry(tab){
  // Keep the sculpted exterior at native resolution even on phones. In the
  // reduced set only hidden hardware and secondary parts can use proxies.
  const small=lowCost&&!state.underbody&&!state.tapping&&tab!=='assembly'&&tab!=='section'&&tab!=='drive'&&tab!=='spring';
  if(gl)gl.shadowMap.enabled=!lean&&tab!=='motion';
  if(surface.dataset.mesh===(small?'hybrid':'full'))return;
  let triangles=0;
  for(const b of bodies){
    const exterior=/^PCB_Unified$|^F1[1-8]_|_P(05|06|09|11|12|13|17|19|20|21)_/.test(b.info.id);
    b.object.geometry=small&&!exterior?geometry(b.info.mesh,true):b.original;
    triangles+=b.object.geometry.index.count/3;
    b.projected=null;
  }
  surface.dataset.mesh=small?'hybrid':'full';
  surface.dataset.triangles=String(triangles);
  view.dirty=true;
}
if(gl){
  surface.addEventListener('webglcontextlost',e=>{e.preventDefault();pause()});
  surface.addEventListener('webglcontextrestored',()=>{gl.shadowMap.enabled=!lean;view.dirty=true});
}

const regionKeys=['FR','FL','RR','RL'];
const shoes=bodies.filter(b=>/P19_Sole/.test(b.info.id));
const traces=shoes.map(shoe=>{
  const xyz=shoe.object.geometry.attributes.position.array;
  let min=Infinity;
  for(let n=2;n<xyz.length;n+=3)min=Math.min(min,xyz[n]);
  let x=0,y=0,k=0;
  for(let n=2;n<xyz.length;n+=3)if(xyz[n]<min+.02){x+=xyz[n-2];y+=xyz[n-1];k++}
  const p=v3(...localAt(shoe.pos,...localFoot));
  // Use the original P19 end faces for load markers even if a phone draws a reduced mesh.
  const edge={inner:[],outer:[]},bounds=shoe.object.geometry.boundingBox;
  for(let n=0;n<xyz.length;n+=3){
    const y=xyz[n+1],face=Math.abs(y-bounds.max.y)<.0001?'inner':Math.abs(y-bounds.min.y)<.0001?'outer':null;
    if(face)edge[face].push(v3(xyz[n],y,xyz[n+2]))
  }
  return {shoe,edge,pt:p,points:frames.map(frame=>p.clone().applyMatrix4(frame[shoe.info.group]))}
});
// Front F01 deck, F14 bridge and right front P08 link. Inspection cameras
// only move the eye: all components remain in the assembled pose.
const inspections={
 bottom:{angle:[Math.PI-.29,-1.21],center:[halfLength+37,0,-26.55],span:121,width:146,content:91},
 bridge:{angle:[Math.PI-.24,.97],center:[halfLength+4.5,0,52],span:158,width:208,content:122},
 joints:{angle:[-.205,.153],center:localAt('FR',-12,-123+armInset,-34),span:185,width:218,content:149},
 ankle:{angle:[1.96,-.22],center:localAt('FR',localFoot[0],localFoot[1],-151),span:98,width:108,content:83}
};
const inspectionKeys=Object.keys(inspections);
const cameraAngles={face:[Math.PI/2,.025],hero:[.596,.292],detail:[.518,.336],leg:[.272,.14],rear:[-.68,.467],right:[0,0],left:[Math.PI,0],front:[Math.PI/2,0],
 back:[-Math.PI/2,0],top:[Math.PI,Math.PI/2-.00005],base:[Math.PI,-Math.PI/2+.00005],board:[Math.PI-.088,1.232]};
const view={center:v3(),heading:cameraAngles.hero[0],pitch:cameraAngles.hero[1],span:300,scale:1,dirty:true};
function orient(){
  const c=Math.cos(view.pitch);
  const offset=v3(Math.sin(view.heading)*c,-Math.cos(view.heading)*c,Math.sin(view.pitch));
  eye.position.copy(view.center).addScaledVector(offset,1201);
  eye.lookAt(view.center);eye.updateMatrixWorld()
}

function moveParts(){
  if(gl)gl.shadowMap.needsUpdate=true;
  const inspect=state.page==='spring';
  const pose=inspect?{...frames[0],...legMatrices('FR',springUI.current)}:
    state.page==='drive'?{...frames[0],...legMatrices('FR',drivePose())}:frames[state.frame];
  for(const item of bodies){
    const {object,info,offset,mid,pos}=item;
    object.matrix.multiplyMatrices(pose[info.group],item.origin);
    const m=object.matrix.elements;
    if(state.page==='assembly')assembly.offset(info.id,m);
    if(state.page==='explode'){
      const s=state.gap/100,detail=state.detail;
      if(assembly.separateHead(info.id,m,s,detail)){
        object.matrixWorldNeedsUpdate=true;continue
      }
      if(regionKeys.includes(pos)){
        m[12]+=(pos[0]==='F'?34:-34)*s;
        m[13]+=(pos[1]==='R'?-96:96)*s;
        m[14]-=s*20;
      }else if(pos==='pcb'){
        m[14]+=(info.category==='pcb'?58:84)*s
      }else if(pos==='lid'){
        m[14]+=(lidPanel(info)?116:144)*s
      }
      if((detail && info.category!=='pcb') || pos==='base'){
        m[12]+=offset.x*s;m[13]+=offset.y*s;m[14]+=offset.z*s
      }
    }else if(state.lid==='pack'&&hatch(info)){
      m[14]+=info.category==='bolt'||info.category==='washer'?105:80
    }else if(state.lid==='out'&&(hatch(info)||battery(info))){
      if(hatch(info)){m[14]+=info.category==='bolt'||info.category==='washer'?190:163}
      else if(info.id==='BAT_Strap'){m[13]-=104;m[14]+=87}
      else m[14]+=79;
    }else if(isLid(info)&&state.lid==='lifted'){
      m[14]+=hatch(info)?(info.category==="print"?180:202):battery(info)?128:lidPanel(info)?84:106
    }
    object.matrixWorldNeedsUpdate=true
  }
  view.dirty=true
}
function appearance(item,show,mute,emphasis,focus){
  const {coat,object,finish,steel,tint}=item;
  object.visible=show;item.muted=mute;
  if(!show)return;
  object.castShadow=object.receiveShadow=!mute;
  object.renderOrder=mute?0:2;
  coat.metalness=steel ? (emphasis||focus ? .17 : .61) : .117;
  coat.color.set(focus?'#ffb544':emphasis?'#fa352d':mute?'#7b8189':tint);
  coat.emissive.set(focus?'#a24b08':emphasis?'#830c03':'#000000');
  for(const m of finish){
    m.transparent=mute;m.opacity=mute?.064:1;m.depthWrite=!mute;
    m.forceSinglePass=true
  }
  view.dirty=true
}
function frameView(ids=null,options={}){
  // The photographic comparison uses identical millimetre framing on both revisions.
  const fixed=document.body.dataset.photograph;
  if(fixed==='profile'||fixed==='joint'){
    const joint=fixed==='joint';
    view.heading=Math.PI-(joint?.49:.323);view.pitch=joint?.334:.228;
    if(joint)view.center.set(...localAt('FL',-5,rollPivot[0],17));
    else view.center.set(0,0,-55);
    view.span=(joint?258:570)*surface.clientHeight/surface.clientWidth;
    view.scale=1;orient();view.dirty=true;return
  }
  const underside=state.underbody&&!ids&&!state.filtered&&Q('angle').value==='underbody';
  if(underside){view.heading=0;view.pitch=-Math.PI/2+.00005}
  orient();
  const inverse=eye.quaternion.clone().invert(),box=new T.Box3(),point=v3();
  for(const b of bodies){
    if(!b.object.visible||(ids&&!ids.has(b.info.id)))continue;
    const transforms=options.motion?frames.filter((_,i)=>i%Math.ceil(frames.length/56)===0||i===frames.length-1).map(f=>new T.Matrix4().multiplyMatrices(f[b.info.group],b.origin)):[b.object.matrix];
    for(const m of transforms)for(const p of b.corners){
      point.copy(p).applyMatrix4(m).applyQuaternion(inverse);box.expandByPoint(point)
    }
  }
  if(box.isEmpty())return;
  if(options.head){
    const b=byID.get(options.head);
    if(b.info.head)box.setFromCenterAndSize(v3(...b.info.head.center).applyMatrix4(b.object.matrix).applyQuaternion(inverse),v3(19,19,19))
  }
  const d=box.getSize(v3()),w=surface.clientWidth||1,h=surface.clientHeight||1;
  if(underside){belly.frame(box,d,w,h);return}
  const angle=Q('angle').value,inspection=inspections[angle];
  if(!ids&&angle==='face'&&!state.zone){
    const margin=state.page==='motion'?330:264;
    view.center.set(visor.cx+visor.radius-5.57,0,visor.z-2.5);view.span=Math.max(state.page==='motion'?204:136,margin*h/w);
    view.scale=1;view.dirty=true;return
  }
  if(!ids&&state.page==='whole'&&!state.zone&&!state.filtered&&(inspection||angle==='detail'||angle==='leg')){
    if(inspection){
      view.center.set(...inspection.center);
      view.span=Math.max(inspection.span,inspection.width*h/w,inspection.content/Math.max(.45,1-118/h))
    }else if(angle==='detail'){
      view.center.set(...localAt('FR',2,-71+armInset,8));view.span=Math.max(148,258*h/w)
    }else{
      view.center.set(...localAt('FR',-6,-112+armInset,-66));view.span=Math.max(239,224*h/w)
    }
    view.scale=1;view.dirty=true;return
  }
  const clean=studio||document.body.classList.contains('studio');
  const gaitH=state.page==='motion'?Q('gaitPane').offsetHeight:0;
  const top=clean?0:state.tapping?Math.min(87,h*.21):state.page==='compare'?54:gaitH?Math.min(93,h*.24):w<580?63:69,bottom=clean?0:state.tapping?Math.min(h*.34,132):options.focus?120:gaitH?gaitH+10:state.page==='motion'&&w<860?61:41;
  const aspect=options.preview?640/276:w/h;
  view.span=Math.max(9,d.y/Math.max(.38,1-(top+bottom)/h),d.x/aspect)*(clean?1.065:1.08);
  view.center.copy(box.getCenter(point));view.center.y+=view.span*(top-bottom)/(2*h);
  view.center.applyQuaternion(eye.quaternion);view.scale=1;view.dirty=true
}
function direction(key){
  const pair=inspections[key]?.angle||cameraAngles[key]||cameraAngles.hero;
  view.heading=pair[0];view.pitch=pair[1];Q('angle').value=key
  // In the PCB plan the DXF +X axis points to the right, +Y upwards.
  if(key==='top'&&state.page==='boards')view.heading=0;
  if(key==='hero'&&state.page==='compare'){view.pitch=.216;view.heading=Math.PI-.324}
}
function resizeSurface(){
  const w=viewport.clientWidth,h=viewport.clientHeight;
  if(!w||!h)return;
  if(view.width===w&&view.height===h)return;
  view.width=w;view.height=h;
  if(gl){
    const ratio=limit(Math.sqrt(1200000/(w*h)),1,1.45);
    const density=fallbackGPU&&!studio?Math.min(1.18,Math.sqrt(1100000/(w*h))):portable?Math.min(1.4,Math.sqrt(820000/(w*h))):Math.max(ratio,Math.min(1.75,window.devicePixelRatio||1));
    if(gl.getPixelRatio()!==density)gl.setPixelRatio(density);
    gl.setSize(w,h,false)
  }
  else{
    const ratio=limit(Math.sqrt(1800000/(w*h)),1,2);
    surface.width=Math.round(w*ratio);surface.height=Math.round(h*ratio)
  }
  view.dirty=true
}
function paint(preview=false){
  if(state.page==='section'){view.dirty=false;return}
  underLight.intensity=2.65*Math.max(0,-Math.sin(view.pitch));
  Q('viewport').classList.toggle('inspection',inspectionKeys.includes(Q('angle').value)||
    (view.pitch<-.05||inspectionKeys.includes(location.hash.slice(1)))&&view.span/view.scale<350);
  const factor=preview?640/276:surface.clientWidth/surface.clientHeight;
  eye.top=view.span/(2*view.scale);eye.bottom=-eye.top;
  eye.right=eye.top*factor;eye.left=-eye.right;
  eye.updateProjectionMatrix();orient();scene.updateMatrixWorld(true);
  faceController.prepare();
  if(!gl)drawSoftware();
  else if(ao&&state.page!=='motion')ao();
  else gl.render(scene,eye);
  overlay();view.dirty=false
}

// Orthographic dimensions are anchored to the same CAD coordinates as the gears.
// Hide them while orbiting, so an oblique projection cannot suggest a false gap.
function drawAxisLayout(ctx,xy,w,h){
  const layer=Q('annotations'),zone=state.zone,layout=state.mask;
  delete layer.dataset.axes;delete layer.dataset.gearCuts;delete layer.dataset.postSide;delete layer.dataset.pinionHeight;
  if(state.page!=='whole'||!zone||state.solo||state.filtered||(state.id&&layout!=='reducer')||
    !['servo','reducer'].includes(layout)||Math.abs(view.pitch)>.00001||
    Math.abs(Math.cos(view.heading)-(zone[1]==='R'?1:-1))>.00001)return;
  const project=(x,z)=>xy(v3(...localAt(zone,x,0,z)));
  const small=w<580,ink='#20333c',teal='#006c70',accent='#b2292a';
  layer.dataset.axes=layout;
  layer.dataset.caseGap=hkGap.toFixed(5);
  layer.dataset.pinionHeight=pinions.H[2].toFixed(5);
  ctx.save();ctx.lineCap='round';ctx.lineJoin='round';ctx.textAlign='center';ctx.textBaseline='middle';
  ctx.font='bold '+(small?11:14)+'px "Malgun Gothic",sans-serif';
  const line=(a,b,color=teal,dashed=false)=>{
    ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);
    ctx.setLineDash([]);ctx.strokeStyle='#fffffff2';ctx.lineWidth=3.6;ctx.stroke();
    ctx.setLineDash(dashed?[5,4]:[]);ctx.strokeStyle=color;ctx.lineWidth=1.5;ctx.stroke();ctx.setLineDash([])
  };
  const tag=(x,y,t,color=ink)=>{
    const r=ctx.measureText(t).width*.5+(small?8:11),s=small?10:14;
    x=limit(x,r+3,w-r-3);y=limit(y,s+3,h-s-3);
    ctx.beginPath();ctx.roundRect(x-r,y-s,2*r,2*s,5);
    ctx.strokeStyle='#fff';ctx.lineWidth=2.6;ctx.stroke();ctx.fillStyle=color;ctx.fill();
    ctx.fillStyle='#fff';ctx.fillText(t,x,y+.5)
  };
  const point=(p,color)=>{
    ctx.beginPath();ctx.arc(...p,small?3:4,0,2*Math.PI);
    ctx.fillStyle=color;ctx.fill();ctx.strokeStyle='#fff';ctx.lineWidth=1.6;ctx.stroke()
  };
  // The horizontal datum joins the two separate pinion centre axes.
  const centers=['H','K'].map(id=>project(pinions[id][0],pinions[id][2]));
  if(layout==='servo'){
    line(...centers,teal,true);
    centers.forEach(p=>point(p,teal));
    const left=cases.H[1][0],right=cases.K[0][0];
    const z=Math.max(cases.H[0][2],cases.K[0][2])+3;
    const base=Math.min(earZ.H[0],earZ.K[0]);
    const ends=[project(left,z),project(right,z)].sort((a,b)=>a[0]-b[0]);
    const [[x1],[x2]]=ends,mid=(x1+x2)*.5;
    // Dashed circle is the projected P02 boss on the H output shaft.
    const [u,v]=project(...outputs.H),rad=Math.abs(project(hkPost.diameter/2,0)[0]-u);
    layer.dataset.postSide=hkPost.side.toFixed(5);
    ctx.save();ctx.translate(u,v);
    ctx.beginPath();ctx.arc(0,0,rad,0,Math.PI*2);
    ctx.fillStyle='#cce5e3';ctx.fill();ctx.strokeStyle=teal;
    ctx.lineWidth=small?1.25:1.65;ctx.setLineDash([4,3]);ctx.stroke();ctx.setLineDash([]);
    if(rad>10){
      const a=Math.min(.32*rad,18);
      ctx.beginPath();ctx.moveTo(-a,0);ctx.lineTo(a,0);ctx.moveTo(0,-a);ctx.lineTo(0,a);
      ctx.strokeStyle=teal;ctx.lineWidth=1.25;ctx.stroke();
    }
    ctx.restore();
    const y=Math.min(project(left,base)[1]+(small?14:22),h-(small?78:85));
    const L=small?6:9,wide=x2-x1>3*L;
    const arrow=(x,sign)=>{
      ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x+sign*L,y-L*.39);ctx.lineTo(x+sign*L,y+L*.39);
      ctx.closePath();ctx.fillStyle=teal;ctx.fill()
    };
    for(const p of ends){line(p,[p[0],y+5]);point(p,teal)}
    line([x1-(wide?0:2*L),y],[x2+(wide?0:2*L),y]);
    arrow(x1,wide?1:-1);arrow(x2,wide?-1:1);
    tag(mid,y+(small?17:23),'케이스 간격  '+hkGap.toFixed(2)+' mm',teal);
    tag(mid,y+(small?41:55),'축 받침 Ø'+hkPost.diameter.toFixed(1)+' mm  ·  한쪽 여유 '+hkPost.side.toFixed(2)+' mm',ink);
    const top=Math.max(earZ.H[1],earZ.K[1],earZ.R[1]);
    const ty=Math.max(project(0,top)[1]-(small?17:25),small?76:88);
    const names={H:'허벅지',K:'크랭크',R:'벌림'};
    const pitch=Math.abs(project(pinions.K[0],0)[0]-project(pinions.H[0],0)[0]);
    for(const id of ['H','K','R']){
      const c=cases[id];
      // The R ear is edge-on in this view, so mark its central case roof.
      const p=id==='R'?project((c[0][0]+c[1][0])*.5,c[1][2]):project(pinions[id][0],earZ[id][1]);
      line(p,[p[0],ty],ink);point(p,ink);
      tag(p[0],ty,small||pitch<100?id:id+'  '+names[id])
    }
  }else{
    layer.dataset.gearCuts=String(jointSection.reducerLayout(ctx,project,w,h));
    line(...centers,ink,true);
    for(const id of ['H','K']){
      const a=project(pinions[id][0],pinions[id][2]),b=project(...outputs[id]);
      const color=id==='H'?teal:accent;
      line(a,b,color,true);
      point(a,color);point(b,color);
      const y=Math.max(small?78:86,project(0,Math.max(47,earZ[id][1]))[1]-(small?16:22));
      const x=a[0]+(zone[1]==='R'?1:-1)*(id==='K'?1:-1)*(small?16:26);
      line([a[0],a[1]-4],[x,y],color);
      tag(x,y,id+(small?'  ':id==='H'?' 내접  ':' 외접  ')+hkPitch[id].toFixed(2)+' mm',color)
    }
  }
  ctx.restore()
}
function overlay(){
  const w=surface.clientWidth,h=surface.clientHeight;
  const layer=id=>{
    const c=Q(id),r=Math.min(window.devicePixelRatio||1,1.75);
    if(c.width!==Math.floor(w*r)||c.height!==Math.floor(h*r)){
      c.width=w*r;c.height=h*r
    }
    const ctx=c.getContext('2d');
    ctx.setTransform(r,0,0,r,0,0);ctx.clearRect(0,0,w,h);return ctx
  };
  const floor=layer('floor'),ctx=layer('annotations');
  const xy=p=>{const q=p.clone().project(eye);return [(1+q.x)*w/2,(1-q.y)*h/2]};
  faceController.paint(ctx,xy,performance.now());
  drawAxisLayout(ctx,xy,w,h);
  belly.annotate(ctx,xy,w,h);
  if(state.tapping)tapping.draw(ctx,xy,w,h);
  if(state.page==='assembly'&&!state.solo&&!state.id)assembly.annotate(ctx,xy,w,h);
  const dot=(x,y,r,col)=>{ctx.fillStyle=col;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill()};
  function patch(c,a,b,k){
    const [x,y]=xy(c),[u,v]=xy(c.clone().add(v3(a,0,0))),[i,j]=xy(c.clone().add(v3(0,b,0)));
    floor.save();floor.transform(u-x,v-y,i-x,j-y,x,y);
    const g=floor.createRadialGradient(0,0,0,0,0,1);
    g.addColorStop(0,'rgba(50,35,25,'+k+')');g.addColorStop(.52,'rgba(63,45,34,'+k*.37+')');g.addColorStop(1,'rgba(63,44,30,0)');
    floor.fillStyle=g;floor.fillRect(-1,-1,2,2);floor.restore()
  }
  if(!state.solo&&!state.tapping&&!state.id&&state.page!=='explode'&&state.page!=='assembly'&&view.pitch>=0&&view.pitch<1.35){
    if(!state.zone&&!state.mask&&!state.filtered){patch(v3(-16,0,-168.3),295,193,.18);patch(v3(-18,-10,-168.3),211,151,.11)}
    if(state.page==='motion'&&tracks(mode)&&!state.mask&&!state.zone&&worldPath.length){
      const here=worldPath[state.frame].scroll,end=worldPath[worldPath.length-1].scroll;
      const dx=here[0]+laps*end[0],dy=here[1]+laps*end[1];
      floor.save();floor.fillStyle='rgba(104,90,72,.25)';
      const offset=(s,g)=>((s%g)+g)%g;
      for(let i=-260;i<=312;i+=52)for(let j=-216;j<=240;j+=24){
        const X=i-offset(dx,52), Y=j-offset(dy,24);
        const [x,y]=xy(v3(X,Y,-168.3));
        floor.globalAlpha=Math.max(0,Math.min(1,(260-Math.abs(X))/45,(216-Math.abs(Y))/45));
        floor.beginPath();floor.arc(x,y,1.12,0,Math.PI*2);floor.fill();
      }
      floor.restore()
    }
    if(state.page==='motion'&&(isForward(mode)||mode==='back')&&!state.mask&&!state.zone&&worldPath.length){
      floor.save();floor.strokeStyle='rgba(95,85,72,.22)';floor.lineWidth=1;
      for(let tick=-286;tick<=286;tick+=26){
        const t=tick-worldPath[state.frame].scroll[0];
        floor.globalAlpha=limit((219-Math.abs(t))/40,0,1);
        floor.beginPath();floor.moveTo(...xy(v3(t,-186,-168.3)));floor.lineTo(...xy(v3(t,-(tick%52?177:168),-168.3)));floor.stroke()
      }
      floor.restore()
    }
    for(const {shoe,points} of traces){
      if(!shoe.object.visible||shoe.muted||state.page==='spring'||state.page==='drive')continue;
      const p=points[state.frame].clone(),rise=Math.max(0,p.z+168);
      p.z=-168.2;
      if(view.pitch<.01){
        const [x,y]=xy(p),k=h*view.scale/view.span;
        floor.save();floor.translate(x,y);floor.scale(k*38,k*3.6);
        const g=floor.createRadialGradient(0,0,0,0,0,1);g.addColorStop(0,'rgba(73,60,48,'+.49/(1+rise*.1)+')');g.addColorStop(1,'rgba(73,60,48,0)');floor.fillStyle=g;floor.fillRect(-1,-1,2,2);floor.restore()
      }else{
        patch(p,59+rise,24+rise,.36/(1+rise*.055));
        patch(p,20+rise,11+rise,.78/(1+rise*.18))
      }
    }
  }
  if(state.page==='motion'&&state.trace&&!state.solo){
    for(const {shoe,points} of traces){
      if(!shoe.object.visible||shoe.muted||state.page==='spring'||state.page==='drive')continue;
      const curve=(count,color,size)=>{
        ctx.strokeStyle=color;ctx.lineWidth=size;ctx.lineCap='round';ctx.beginPath();
        for(let i=0;i<count;i++){const [x,y]=xy(points[i]);i?ctx.lineTo(x,y):ctx.moveTo(x,y)}ctx.stroke()
      };
      curve(points.length,'#fffffff0',4.5);curve(points.length,'#a29c97',1.5);
      curve(state.frame+1,'#d32b28',2.4);const [x,y]=xy(points[state.frame]);dot(x,y,5,'white');dot(x,y,3.3,'#cf2d2a')
    }
  }
  if(state.solo)return;
  const load=state.page==='motion'&&loadUI.active;
  if(load?.signs&&state.markers&&!state.mask&&!studio&&!state.id){
    const crowded=w<580,scaled=w<390;
    ctx.save();
    ctx.font='600 '+(crowded?10:11)+'px "Malgun Gothic",sans-serif';
    ctx.textAlign='center';ctx.textBaseline='middle';
    const boxes=[];
    const list=traces.slice().sort((a,b)=>Number(b.shoe.pos===load.leg)-Number(a.shoe.pos===load.leg));
    for(const {shoe,edge} of list){
      const {object,pos}=shoe,i=regionKeys.indexOf(pos),sign=load.signs[i],rim=edge[sign];
      if(!object.visible||shoe.muted||!rim?.length)continue;
      const pt=v3(),q=v3();let min=Infinity,n=0;
      for(const vertex of rim){
        q.copy(vertex).applyMatrix4(object.matrix);
        if(q.z<min-.0001){min=q.z;pt.copy(q);n=1}
        else if(q.z<min+.0001){pt.add(q);n++}
      }
      const [x,y]=xy(pt.multiplyScalar(1/n)),main=load.leg===pos,ink=main?'#b12b26':'#1f4242';
      dot(x,y,main?5.8:4,'#fff');dot(x,y,main?4:2.7,ink);
      if((scaled||state.trace)&&!main)continue;
      const label=pos+' '+(sign==='outer'?'밖':'안')+(crowded?'':'  '+load.forces[i].toFixed(1)+' N');
      const width=ctx.measureText(label).width+13,height=crowded?17:20;
      const left=limit(x-width/2,3,w-width-3),top=y+11;
      if(top+height>h||top<3||x<0||x>w||boxes.some(([l,t,r,b])=>l<left+width&&left<r&&t<top+height&&top<b))continue;
      boxes.push([left-2,top-2,left+width+2,top+height+2]);
      ctx.beginPath();ctx.moveTo(x,y+4);ctx.lineTo(x,top);ctx.strokeStyle=ink;ctx.lineWidth=1.2;ctx.stroke();
      ctx.fillStyle=ink;ctx.beginPath();ctx.roundRect(left,top,width,height,4);ctx.fill();
      ctx.fillStyle='#fff';ctx.fillText(label,left+width/2,top+height/2+.5)
    }
    ctx.restore()
  }
  const guide=(a,b)=>{
    ctx.strokeStyle='#7134289c';ctx.lineWidth=1.15;ctx.setLineDash([4,4]);
    ctx.beginPath();ctx.moveTo(...xy(a));ctx.lineTo(...xy(b));ctx.stroke();ctx.setLineDash([])
  };
  if(state.lid==='lifted'&&view.pitch<1.34){
    for(const b of bodies)if(b.object.visible&&isLid(b.info)&&b.info.category==='bolt'){
      guide(b.mid,v3().setFromMatrixPosition(b.object.matrix))
    }
  }
  if(state.page==='explode'&&state.gap>7&&state.guides)for(const b of bodies){
    if(!b.object.visible||b.muted)continue;
    if(state.id?state.id!==b.info.id:!(b.info.id==='PCB_Unified'||/P02_/.test(b.info.id)||lidPanel(b.info)))continue;
    guide(b.mid,v3().setFromMatrixPosition(b.object.matrix))
  }
  if(state.page!=='boards'||!state.labels||state.id||!['hidden','lifted'].includes(state.lid)||view.pitch<.32)return;
  if(state.mask==='outline'){
    // Only show DXF coordinates in the matching top view. Bore positions
    // are projected from the installed screw axes, not a screen-space grid.
    if(view.pitch<1.5706||Math.cos(view.heading)<.999999||state.filtered)return;
    const board=byID.get('PCB_Unified'),[length,width,t]=DATA.layout.pcb.size;
    const at=(x,y)=>xy(v3(x-length/2,y,t/2).applyMatrix4(board.object.matrix));
    const [left,top]=at(0,width/2),[right,bottom]=at(length,-width/2);
    const px=(right-left)/length,small=px<3.6;
    ctx.save();ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.font='bold '+(small?10:13)+'px "Malgun Gothic",sans-serif';
    if(top>97&&right-left>250){
      ctx.fillStyle='#144f52';ctx.textAlign='left';ctx.fillText('후단 중앙  (0, 0)',left,top-22);
      ctx.textAlign='right';ctx.fillText('전방 +X  →',right,top-22);
      ctx.textAlign='center';
    }
    const {posts,holes,holeD,postD}=DATA.layout.pcb;
    for(const [x,y] of posts){
      ctx.strokeStyle='#a1e4e0';ctx.lineWidth=1.6;
      ctx.beginPath();ctx.arc(...at(x,y),postD/2*px+2,0,Math.PI*2);ctx.stroke()
    }
    for(const [x,y] of holes){
      const [u,v]=at(x,y),r=holeD/2*px+2;
      ctx.strokeStyle='#ffdc91';ctx.lineWidth=1.6;
      ctx.beginPath();ctx.arc(u,v,r,0,Math.PI*2);ctx.stroke();
      if(y<0||px<1.66)continue;
      const middle=(top+bottom)/2;
      ctx.strokeStyle='#f6ece398';ctx.lineWidth=1;ctx.setLineDash([3,3]);
      ctx.beginPath();ctx.moveTo(u,v+r);ctx.lineTo(u,at(x,-y)[1]-r);ctx.stroke();ctx.setLineDash([]);
      const label=x+', ±'+y,half=ctx.measureText(label).width/2+4;
      const cx=limit(u,left+half+2,right-half-2),dy=small?8:11;
      ctx.fillStyle='#14353b';ctx.beginPath();ctx.roundRect(cx-half,middle-dy,2*half,2*dy,4);ctx.fill();
      ctx.fillStyle='#fff';ctx.fillText(label,cx,middle);
    }
    if(bottom<h-66&&right-left>250){
      ctx.fillStyle='#144f52';ctx.fillText('체결홀 중심 (X, Y)  ·  mm     /     기둥 ('+posts[0][0]+', ±'+Math.abs(posts[0][1])+')',(left+right)/2,bottom+22)
    }
    ctx.restore()
  }else if(w>490){
    const labels=state.mask==='pcb'?[['PCB_CPU','제어 · PWM'],['PCB_Vision','헤드 연결'],['PCB_Bus','전원 분배']]:
      [['PCB_Unified','통합 PCB  ·  168 × 90 mm']];
    ctx.font='600 13px "Malgun Gothic",sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';
    const order=labels.map(([key,text])=>{
      const b=byID.get(key);if(!b||!b.object.visible)return null;
      const p=v3().setFromMatrixPosition(b.object.matrix);
      if(key==='PCB_Unified')p.x-=30;
      const [x,y]=xy(p);return {x,y,text}
    }).filter(x=>x&&x.x>0&&x.x<w&&x.y>0&&x.y<h).sort((a,b)=>a.x-b.x);
    let next=115;
    order.forEach(({x,y,text},i)=>{
      const tx=limit(x,next,w-115-125*(order.length-1-i)),ty=state.lid==='lifted'?h-80:Math.min(h*.20,94);
      next=tx+125;
      const half=ctx.measureText(text).width/2+15;
      ctx.lineWidth=1.6;ctx.strokeStyle='#fdf8ec';ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(tx,ty);ctx.stroke();
      ctx.lineWidth=.8;ctx.strokeStyle='#0a2423';ctx.stroke();
      dot(x,y,4.5,'#fffbf3');dot(x,y,2.8,'#9a2926');
      ctx.fillStyle='#21282a';ctx.beginPath();ctx.roundRect(tx-half,ty-15,2*half,30,6);ctx.fill();
      ctx.fillStyle='#fff';ctx.fillText(text,tx,ty+.5)
    })
  }
}
