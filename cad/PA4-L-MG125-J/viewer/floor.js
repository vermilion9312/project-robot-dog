// True X-Z section through the front-right shoulder screw. The profile
// comes from F01, P01, the brass insert, screw and washer in neutral pose.
const floorSection=(()=>{
 const dialog=Q('floorDialog'),canvas=Q('floorGraph'),spec=DATA.layout.underbody;
 const screw=byID.get('B_DockF1');
 const insert=byID.get('FR_I_MountL2');
 const pieces=[['F01_Front','#69949c'],['FR_P01_Dock','#a8b6c3'],[insert.info.id,'#dfa73e'],['B_DockF1','#df7162'],['W_DockF1','#987cb3']];
 const datum=spec.faceZ,head=screw.mid.z+screw.original.boundingBox.min.z;
 let cuts;
 function section(){
   return pieces.map(([id,fill])=>{
     const b=byID.get(id),mesh=b.original,p=mesh.attributes.position;
     const xy=new Float64Array(p.count*3);
     for(let j=0;j<p.count;j++){
       xy[3*j]=p.getY(j)+b.mid.y;
       xy[3*j+1]=p.getX(j)+b.mid.x-screw.mid.x;
       xy[3*j+2]=p.getZ(j)+b.mid.z-datum
     }
     const result=jointSection.slice({xy,faces:mesh.index.array},0,1,screw.mid.y,true);
     if(!result)throw Error('바닥 단면 누락 · '+id);
     return {id,fill,path:result.path}
   })
 }
 function draw(){
   if(!dialog.open||!canvas.clientWidth)return;
   const w=canvas.clientWidth,h=canvas.clientHeight,small=w<540,ratio=Math.min(2,Math.max(1,devicePixelRatio));
   canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
   const c=canvas.getContext('2d');c.setTransform(ratio,0,0,ratio,0,0);
   const cx=w*.5,base=h-(small?81:96),scale=Math.min((base-22)/15.5,w/(small?24:31));
   const t=new DOMMatrix([scale,0,0,scale,cx,base]);
   const Y=base-(head-datum)*scale,L=cx-spec.bore*scale/2,R=2*cx-L;
   const ink='#26353e',teal='#065f67',accent='#b42b2a';
   function line(x,y,u,v,color=ink,width=1,dash=[]){
     c.strokeStyle=color;c.lineWidth=width;c.setLineDash(dash);c.beginPath();c.moveTo(x,y);c.lineTo(u,v);c.stroke();c.setLineDash([])
   }
   function label(x,y,value,color){
     const wide=c.measureText(value).width/2+8;
     x=limit(x,wide+3,w-3-wide);
     c.beginPath();c.roundRect(x-wide,y-12,wide*2,24,5);
     c.fillStyle=color;c.fill();c.lineWidth=1.6;c.strokeStyle='#fff';c.stroke();
     c.fillStyle='#fff';c.fillText(value,x,y+.5)
   }
   function arrow(x,y,dx,dy,color){
     const n=small?5:7;c.fillStyle=color;c.beginPath();c.moveTo(x,y);
     for(const m of [-1,1])c.lineTo(x+(dx+.37*m*dy)*n,y+(dy-.37*m*dx)*n);
     c.closePath();c.fill()
   }
   c.font='bold '+(small?11:14)+'px "Malgun Gothic",sans-serif';
   c.textAlign='center';c.textBaseline='middle';
   for(let i=0;i<w/scale;i++)for(const d of [-1,1])line(cx+i*d*scale,0,cx+i*d*scale,h,'#dae0de',.65);
   for(let i=0;i<h/scale;i++)for(const d of [-1,1])line(0,base+i*d*scale,w,base+i*d*scale,'#dae0de',.65);
   for(const {path,fill} of cuts){
     const s=new Path2D();s.addPath(path,t);c.fillStyle=fill;c.fill(s,'evenodd');
     c.save();c.clip(s,'evenodd');
     for(let x=-h;x<w;x+=9)line(x,h,x+h,0,'#172b372b',.8);
     c.restore();c.lineWidth=small?.85:1.2;c.strokeStyle=ink;c.stroke(s)
   }
   line(cx,12,cx,base+24,'#3f4c5380',1,[6,3,1,3]);
   line(0,base,w,base,teal,1.45,[7,4]);
   const brass='#87520a',iy=base-(insert.mid.z-datum)*scale;
   const ix=cx-1.8*scale,lx=Math.max(50,cx-scale*8.5);
   line(ix,iy,lx,iy-1.9*scale,brass,1.6);
   c.beginPath();c.arc(ix,iy,3,0,2*Math.PI);c.fillStyle=brass;c.fill();
   label(lx,iy-1.9*scale,'황동 인서트',brass);
   const meas=cx+Math.min(w*.34,scale*8);
   line(cx+scale*2.1,Y,meas+8,Y,accent,1.5);
   line(meas,Y-23,meas,base+24,accent,1.45);
   arrow(meas,Y,0,-1,accent);arrow(meas,base,0,1,accent);
   label(meas,Y-37,(head-datum).toFixed(2)+' mm 안쪽',accent);
   const surfX=Math.max(59,cx-8.8*scale);
   line(surfX,base,surfX,base+18,teal,1.6);
   label(surfX,base+24,'Z '+datum.toFixed(2),teal);
   const cy=base+(small?48:55);
   for(const x of [L,R])line(x,base+1,x,cy+8,ink);
   line(L,cy,R,cy,ink,1.4);arrow(L,cy,1,0,ink);arrow(R,cy,-1,0,ink);
   label(cx,cy+(small?18:22),'Ø'+spec.bore.toFixed(2)+' mm',ink);
   Object.assign(canvas.dataset,{cuts:cuts.length,insert:insert.info.id,recess:head-datum,diameter:spec.bore,faceZ:datum})
 }
 function open(){
   cuts=cuts||section();
   Q('floorSummary').textContent='오른쪽 앞 어깨 P01의 황동 인서트(M3 × 5 × 4.2)와 M3×8 볼트 단면입니다. 바닥 볼트 '+spec.headCount+'개 모두 머리가 바닥면보다 '+spec.recess.toFixed(2)+' mm 안쪽에 있습니다.';
   dialog.showModal();draw()
 }
 Q('floorClose').onclick=()=>dialog.close();
 new ResizeObserver(draw).observe(canvas);
 return {open}
})();
