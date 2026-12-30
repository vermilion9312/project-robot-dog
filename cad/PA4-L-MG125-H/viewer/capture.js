window.takeLocatorView=(kind)=>{
  if(state.page!=='whole'||state.frame!==0)throw Error('Expected a WebGL neutral assembly');
  const detail=kind==='detail';
  view.heading=detail?.31:.63;
  view.pitch=detail?.245:.54;
  state.caps=state.guard=!detail;update();
  resizeSurface();fit();
  if(detail){
    view.center.set(...localAt('FR',0,-92+armInset,-31));
    view.span=259;
  }
  view.scale=1;
  paint();
  const camera=new T.Matrix4().multiplyMatrices(eye.projectionMatrix,eye.matrixWorldInverse);
  return {width:surface.clientWidth,height:surface.clientHeight,matrix:camera.toArray(),meshHash:DATA.meshHash};
};
window.validateFK=()=>{
 let delta=0,who='',maxMm=0,maxN=0,ticks=0,maxPinionShiftMm=0,maxMeshAngleErrorDeg=0;
 const pinionAxes=regionKeys.flatMap(k=>DATA.loadData.axis.map(axis=>({
   point:byID.get(k+'_G_'+axis+'Pinion').mid,
   sector:byID.get(k+'_G_'+axis+'Sector').info.group,axis,
   host:axis==='R'?'Base':k+'_Hip',drive:k+'_'+axis+'Input'
 })));
 for(const [k,path] of Object.entries(DATA.loadData.modes)){
  mode=k;
  rebuildMotion();
  for(let i=0;i<samples.length;i++){
    const wanted=path.frames[worldPath[i]?.frameIndex??i];
    // The measured pinion center must remain on the motor axis through all
    // joint angles, mirrored legs and whole-body translations and turns.
    for(const {point,host,drive,sector,axis} of pinionAxes){
      const center=point.clone().applyMatrix4(frames[i][drive]);
      maxPinionShiftMm=Math.max(maxPinionShiftMm,center.distanceTo(point.clone().applyMatrix4(frames[i][host])));
      // Check the actual relative rotations, independent of world movement,
      // the mirrored base and the motor control readout. Only H is internal.
      const inv=frames[i][host].clone().invert();
      const angleOf=group=>{
        const m=inv.clone().multiply(frames[i][group]).elements;
        return axis==='R'?Math.atan2(m[6],m[5]):Math.atan2(m[8],m[0])
      };
      const err=angleOf(drive)-angleOf(sector)*({R:-60,H:72,K:-48})[axis]/20;
      maxMeshAngleErrorDeg=Math.max(maxMeshAngleErrorDeg,Math.abs(Math.atan2(Math.sin(err),Math.cos(err)))*180/Math.PI)
    }
    for(const [slot,leg] of DATA.loadData.order.entries()){
      const m=tendon.at(samples[i][leg]);
      maxMm=Math.max(maxMm,Math.abs(m.roll-wanted.springLength[slot]),Math.abs(m.length-wanted.hkLength[slot]));
      maxN=Math.max(maxN,Math.abs(m.R.force-wanted.forceN[slot]),Math.abs(m.HK.force-wanted.hkForce[slot]));
      ticks++;
    }
    if(!(path.fixture||k==='squat'))continue;
    const actual=gravityFrame(samples[i],k==='squat');
    if(!wanted.torque)continue;
    const err=Math.max(...actual.torque.map((v,j)=>Math.abs(v-wanted.torque[j])));
    if(err>delta){delta=err;who=[k,i]}
  }
 }
 restoreMotion();
 return {delta,who,maxMm,maxN,ticks,maxPinionShiftMm,maxMeshAngleErrorDeg,pinionSamples:ticks*3}
};
