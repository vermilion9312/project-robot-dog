// Vertical follower in the body frame. The positive spring moment assists +R.
function springAssist(r){
 const s=DATA.loadData.spring,a=r*Math.PI/180,c=Math.cos(a),v=Math.sin(a);
 const springLength=s.A[2]-(s.camY*v+s.camZ*c+s.camRadius+s.shoeT);
 const arm=-s.camY*c+s.camZ*v;
 const forceN=s.rate*Math.max(0,s.free-springLength);
 return {springLength,forceN,arm,assist:arm*forceN*.001,gravity:-9.80665*s.movingKg*arm*.001}
}
// Central differences of gravitational potential energy, in SI units.
// All 4 assemblies have identical local coordinates. Reflection across Y
// preserves height. The squat path has identical commands and four contacts.
function gravityFrame(q,ground=false){
 const {groupMoments,order,axis,kg}=DATA.loadData,eps=1e-5,d=eps*180/Math.PI;
 const gravity=9.80665,locals=Object.entries(groupMoments).filter(([k])=>!['Chassis','Base'].includes(k));
 const xyz=(a,b)=>[a[0]+124*a[3],a[1]-18*a[3],a[2],a[3]];
 function potential(s){
   const mats=legMatrices('FR',s);
   let energy=0;
   for(const [key,z] of locals){
     const m=mats['FR_'+key].elements,p=xyz(z);
     energy+=m[2]*p[0]+m[6]*p[1]+m[10]*p[2]+m[14]*p[3];
   }
   const t=mats.FR_Shin.elements;
   const footZ=t[2]*174-t[6]*149.1-t[10]*155+t[14];
   return [energy*gravity/1000,footZ/1000];
 }
 let support=null,forces=order.map(()=>0),contacts=[];
 if(ground){
    const r=q.FR;
    if(Math.abs(r[0])>1e-7||order.some(k=>q[k].some((n,i)=>Math.abs(n-r[i])>1e-7)))
      throw Error('네 발 대칭 자세 전용');
    const mats=legMatrices('FR',r),t=mats.FR_Shin.elements;
    let mx=groupMoments.Chassis[0]+4*groupMoments.Base[0];
    for(const [key,z] of locals){
      const m=mats['FR_'+key].elements,p=xyz(z);
      mx+=4*(m[0]*p[0]+m[4]*p[1]+m[8]*p[2]+(m[12]-124)*p[3]);
    }
    const offset=t[0]*174-t[4]*149.1-t[8]*155+t[12]-124;
    const dx=mx/kg-offset,dy=groupMoments.Chassis[1]/kg;
    support=Math.min(124-Math.abs(dx),149.1-Math.abs(dy));
    forces=order.map(k=>kg*gravity*(1+(k[0]==='F'?1:-1)*dx/124+(k[1]==='L'?1:-1)*dy/149.1)/4);
    contacts=[...order];
    if(Math.min(...forces)<0)return {peak:null,leg:null,axis:null,torque:null,contacts,support};
 }
 const memo=new Map(),torque=[],assist=[],forceN=[],springLength=[],momentArm=[];
 for(const [i,k] of order.entries()){
   const key=q[k].join(',');
   if(!memo.has(key))memo.set(key,q[k].map((a,j)=>{
      const x=[...q[k]],y=[...q[k]];x[j]+=d;y[j]-=d;
      const p=potential(x),n=potential(y);
      return [(p[0]-n[0])/(2*eps),(p[1]-n[1])/(2*eps)];
   }));
   torque.push(...memo.get(key).map(([g,r])=>g-forces[i]*r));
   const s=springAssist(q[k][0]);
   torque[i*3]+=s.gravity-s.assist;
   assist.push(s.assist);springLength.push(s.springLength);forceN.push(s.forceN);momentArm.push(s.arm);
 }
 const abs=torque.map(Math.abs),peak=Math.max(...abs),i=abs.indexOf(peak);
 return {peak,leg:order[Math.floor(i/3)],axis:axis[i%3],support,torque,contacts,assist,forceN,springLength,momentArm};
}
