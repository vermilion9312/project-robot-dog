// The two 23 × 13 mm OLEDs light the same cylindrical area as PCB_Pixels_R/L.
// Neither the camera aperture nor any of the mechanical CAD bodies is modified.
const faceController=(()=>{
 const options=[
   ['auto','자동 표정'],['neutral','기본'],['happy','눈웃음'],['wink','윙크'],
   ['curious','호기심'],['focus','집중'],['surprise','깜짝'],['sleepy','졸림'],
   ['heart','하트'],['spark','반짝'],['cheer','신남']
 ];
 const byMotion={
   trot:'neutral',walk:'neutral',levelWalk:'neutral',back:'surprise',left:'curious',right:'curious',
   turnleft:'focus',turnright:'focus',pace:'happy',front:'cheer',lift:'surprise',
   squat:'focus',trim:'neutral',single:'curious',wave:'wink',bow:'happy',scrape:'cheer',
   look:'curious',pushup:'focus',sway:'happy',orbit:'spark',dance:'heart',sit:'sleepy'
 };
 const W=23,H=13,R=visor.radius,CX=visor.cx,N=24,S=16;
 const display=[],hidden=[];
 let choice='auto',live=false;
 function select(key){
   choice=options.some(([k])=>k===key)?key:'auto';
   if(Q('face'))Q('face').value=choice;
   view.dirty=true
 }
 function closure(time,expression){
   if(!state.active||state.page!=='motion'||['wink','heart','spark','sleepy','cheer'].includes(expression))return 0;
   // Deliberately unequal gaps, a short downstroke and a slightly slower opening.
   const t=time%19820;
   for(const start of [3890,10490,16190]){
     const d=t-start;
     if(d>=0&&d<203){
       const v=d<73?d/73:d<101?1:1-(d-101)/102;
       return Math.round(16*v*v*(3-2*v))/16
     }
   }
   return 0
 }
 function drawEye(tile,expression,blink){
   const key=expression+'-'+blink;
   if(tile.key===key)return;
   tile.key=key;
   const g=tile.canvas.getContext('2d',{willReadFrequently:!gl}),sign=tile.sign;
   g.clearRect(0,0,W*S,H*S);
   g.save();
   g.setTransform(S*sign,0,0,-S,W*S/2,H*S/2);
   g.lineCap=g.lineJoin='round';
   g.fillStyle=g.strokeStyle='#f3fdff';
   g.shadowColor='#62dbff';g.shadowBlur=1.04*S;
   function stroke(width,...points){
     g.lineWidth=width;g.beginPath();g.moveTo(...points[0]);
     for(const p of points.slice(1)){
       if(p.length===6)g.bezierCurveTo(...p);
       else if(p.length===4)g.quadraticCurveTo(...p);
       else g.lineTo(...p)
     }
     g.stroke()
   }
   function oval(x,y,rx,ry,wall=0){
     g.beginPath();g.ellipse(x,y,rx,ry,0,0,Math.PI*2);
     if(wall){g.lineWidth=wall;g.stroke()}else g.fill()
   }
   function sparkle(x,y,w,h){
     g.save();g.translate(x,y);g.scale(w,h);g.beginPath();g.moveTo(0,1);
     for(let i=0;i<4;i++){g.bezierCurveTo(.17,.25,.25,.17,1,0);g.rotate(-Math.PI/2)}
     g.closePath();g.fill();g.restore()
   }
   if(blink>=.94)stroke(1.55,[-7.5,0],[7.5,0]);
   else{
     g.scale(1,1-.84*blink);
     switch(expression){
       case 'happy':
         stroke(3.05,[-8,-2.6],[-4.9,5.8,4.9,5.8,8,-2.6]);break;
       case 'wink':
         if(sign<0)stroke(2.95,[7,4.2],[-5.8,.4],[7,-3.7]);
         else oval(0,0,3.9,5.65);
         break;
       case 'curious':
         if(sign>0)stroke(4.3,[-6,1.5],[3.8,3.2]);
         else {oval(.2,-.7,3.65,4.85);stroke(1.35,[-5,4.5],[-2,5.4],[1,5.4])}
         break;
       case 'focus':
         g.beginPath();g.moveTo(-9,-2.5);
         g.lineTo(9.5,4.95);g.lineTo(8,0);
         g.bezierCurveTo(6.4,-5.1,-4.9,-5.3,-9,-2.5);g.closePath();g.fill();break;
       case 'surprise':
         oval(0,0,5.1,4.6,2.45);oval(1.7,1.05,.88,.88);break;
       case 'sleepy':
         stroke(2.65,[-8,.9],[-4,-3.6,4,-3.6,8,.9]);stroke(1.45,[6.7,-.15],[8.6,-2.4]);break;
       case 'heart':
         g.beginPath();g.moveTo(0,-5.8);
         g.bezierCurveTo(-1.55,-4.2,-7.65,-1.3,-7.65,2.25);
         g.bezierCurveTo(-7.65,6.05,-2.45,7.1,0,3.6);
         g.bezierCurveTo(2.45,7.1,7.65,6.05,7.65,2.25);
         g.bezierCurveTo(7.65,-1.3,1.55,-4.2,0,-5.8);g.closePath();g.fill();break;
       case 'spark':
         sparkle(-1.7,-.1,7.6,6.22);sparkle(6.1,3.3,2.95,2.9);break;
       case 'cheer':
         stroke(3.3,[-8,-3.1],[0,3.75],[8,-3.1]);break;
       default:
         stroke(3.65,[-9.4,-1.88],[9.4,1.88]);
     }
     if(blink>.68)stroke(1.3,[-6,0],[6,0])
   }
   g.restore();
   if(gl)tile.texture.needsUpdate=true;
   else tile.pixels=g.getImageData(0,0,W*S,H*S).data
 }
 function createTile(sign){
   const canvas=document.createElement('canvas');canvas.width=W*S;canvas.height=H*S;
   const tile={canvas,sign,points:[],original:byID.get('PCB_Pixels_'+(sign<0?'R':'L'))};
   const indices=[],uv=[],verts=[];
   for(let i=0;i<=N;i++){
     const y=visor.y*sign+(i/N-.5)*W,x=CX+Math.sqrt(R*R-y*y);
     for(const t of [0,1]){
       const p=v3(x,y,visor.z+H*(t-.5));
       tile.points.push(p);verts.push(p.x,p.y,p.z);uv.push(i/N,t)
     }
     const j=2*i;
     if(i<N)indices.push(j,j+2,j+1,j+2,j+3,j+1)
   }
   if(gl){
     const mesh=new T.BufferGeometry();
     mesh.setAttribute('position',new T.Float32BufferAttribute(verts,3));
     mesh.setAttribute('uv',new T.Float32BufferAttribute(uv,2));mesh.setIndex(indices);
     const texture=tile.texture=new T.CanvasTexture(canvas);
     texture.colorSpace=T.SRGBColorSpace;
     texture.anisotropy=Math.min(4,gl.capabilities.getMaxAnisotropy());
     const material=new T.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false,depthTest:true,toneMapped:false});
     const panel=tile.panel=new T.Mesh(mesh,material);
     panel.matrixAutoUpdate=false;panel.visible=false;panel.renderOrder=3;
     scene.add(panel)
   }else tile.buffer=document.createElement('canvas');
   return tile
 }
 function restore(){
   for(const original of hidden)original.visible=true;
   hidden.length=0
 }
 function prepare(){
   restore();
   const screen=byID.get('F09_Optic');
   live=(state.page==='whole'||state.page==='motion')&&!studio&&!document.body.classList.contains('studio')&&
     !state.solo&&!state.mask&&!state.zone&&!state.filtered&&!state.id&&screen?.object.visible&&!screen.muted;
   const expression=choice==='auto'?(state.page==='motion'?byMotion[mode]||'neutral':'neutral'):choice;
   const blink=live?closure(performance.now(),expression):0;
   if(live&&!display.length)display.push(createTile(-1),createTile(1));
   const picker=Q('face');
   if(picker){
     if(picker.value!==choice)picker.value=choice;
     Object.assign(picker.dataset,{expression,visible:String(!!live),blink:String(blink)})
   }
   for(const tile of display){
     const on=live&&tile.original?.object.visible&&!tile.original.muted;
     tile.on=!!on;
     if(gl)tile.panel.visible=!!on;
     if(!on)continue;
     hidden.push(tile.original.object);tile.original.object.visible=false;
     drawEye(tile,expression,blink);
     if(gl){
       tile.panel.matrix.copy(frames[state.frame].Base);
       tile.panel.updateMatrixWorld(true)
     }
   }
 }
 // The fallback renderer stores orthographic depth in a 2400 mm interval.
 // Sample the same cylindrical strips per pixel, using its depth before blending.
 function softwareTile(tile,ctx,xy){
   if(!tile.on||!raster)return;
   const width=raster.img.width,height=raster.img.height;
   const dx=width/surface.clientWidth,dy=height/surface.clientHeight;
   const pts=tile.points.map(p=>{
     const point=p.clone().applyMatrix4(frames[state.frame].Base),[x,y]=xy(point);
     return [x*dx,y*dy,point.project(eye).z*1200]
   });
   const left=Math.max(0,Math.floor(Math.min(...pts.map(p=>p[0])))),
     top=Math.max(0,Math.floor(Math.min(...pts.map(p=>p[1])))),
     right=Math.min(width,Math.ceil(Math.max(...pts.map(p=>p[0])))),
     bottom=Math.min(height,Math.ceil(Math.max(...pts.map(p=>p[1]))));
   const w=right-left,h=bottom-top;
   if(w<=0||h<=0)return;
   const buf=tile.buffer;
   if(buf.width!==w||buf.height!==h){buf.width=w;buf.height=h}
   const g=buf.getContext('2d'),img=g.createImageData(w,h),out=img.data;
   for(let i=0;i<N;i++){
     const [x,y,z]=pts[2*i+1],a=pts[2*i+3],b=pts[2*i];
     const tx=a[0]-x,ty=a[1]-y,vx=b[0]-x,vy=b[1]-y;
     const det=tx*vy-ty*vx;
     if(det<1e-5)continue;
     const x0=Math.max(left,Math.floor(x+Math.min(0,tx)+Math.min(0,vx))),
       x1=Math.min(right,Math.ceil(x+Math.max(0,tx)+Math.max(0,vx))),
       y0=Math.max(top,Math.floor(y+Math.min(0,ty)+Math.min(0,vy))),
       y1=Math.min(bottom,Math.ceil(y+Math.max(0,ty)+Math.max(0,vy)));
     for(let j=y0;j<y1;j++)for(let k=x0;k<x1;k++){
       const u=((k-x)*vy-(j-y)*vx)/det,v=((j-y)*tx-(k-x)*ty)/det;
       if(u<0||u>=1||v<0||v>=1)continue;
       const depth=z+u*(a[2]-z)+v*(b[2]-z);
       if(depth>raster.z[j*width+k]+.012)continue;
       const source=(Math.floor(v*H*S)*W*S+Math.floor((i+u)/N*W*S))*4;
       const target=((j-top)*w+k-left)*4;
       out[target]=tile.pixels[source];out[target+1]=tile.pixels[source+1];
       out[target+2]=tile.pixels[source+2];out[target+3]=tile.pixels[source+3]
     }
   }
   g.putImageData(img,0,0);
   ctx.drawImage(buf,left/dx,top/dy,w/dx,h/dy)
 }
 function paint(ctx,xy,time){
   restore();
   if(!live||gl)return;
   ctx.save();
   for(const tile of display)softwareTile(tile,ctx,xy);
   ctx.restore()
 }
 return {options,select,prepare,paint}
})();
