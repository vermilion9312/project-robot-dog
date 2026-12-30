// 3-axis motor demands in N·m. Replace fixture forces with symmetric
// minimum-norm four-foot reactions only for a level, equal-leg squat.
function gravityFrame(q,squat=false){
 const d=DATA.loadData,keys=d.order,g=d.groupMoments,rad=Math.PI/180,step=1e-5;
 const mass=d.kg,gear=d.ratios.map(x=>x*d.efficiency),G=9.80665;
 const data={cg:g.Chassis.slice(0,3),contacts:squat?[...keys]:[],forces:squat?[]:null,
    Rangle:[],hkLength:[],hkForce:[],hkH:[],hkK:[],assist:[],forceN:[],springLength:[],momentArm:[],
    gravityR:[],torque:[],leg:null,axis:null,peak:null,gap:null,spread:squat?0:null,support:null,
    best:null,worst:null,edge:null};
 const point=(m,x)=>v3(...x).applyMatrix4(m).toArray();
 function properties(angles){
   const M=localFK(angles),sum=[0,0,0];
   for(const [key,[x,y,z,w]] of Object.entries(g)){
     if(key==='Chassis'||!w)continue;
     const center=point(M[key],[x/w,y/w,z/w]);
     for(let j=0;j<3;j++)sum[j]+=center[j]*w
   }
   return {sum,foot:point(M.Shin,[50,-131.1,-155])}
 }
 const terms=[];
 keys.forEach((key,i)=>{
    const a=q[key],sign=key[1]==='R'?1:-1,front=key[0]==='F'?1:-1;
    const {sum,foot}=properties(a);
    data.cg[0]+=sum[0]+front*124*d.legG/1000;
    data.cg[1]+=sign*(sum[1]-18*d.legG/1000);
    data.cg[2]+=sum[2];
    const [r,h,k]=a.map(x=>x*rad);
    const y=22*Math.sin(r),z=-22*Math.cos(r),dy=58-y,dz=-12-z;
    const roll=Math.hypot(dy,dz),arm=(y*dz-z*dy)/roll;
    const pull=(s,L)=>Math.max(0,s.preload+s.rate*(L-s.neutralLength));
    const F=pull(d.spring,roll);
    const x=-23*Math.cos(h)-46*Math.sin(h),v=23*Math.sin(h)-46*Math.cos(h);
    const u=5.5*Math.cos(k)-26.1*Math.sin(k),w=-5.5*Math.sin(k)-26.1*Math.cos(k);
    const X=43+u-x,Z=w-v,L=Math.hypot(X,Z),N=pull(d.tension,L);
    const help=[F*arm*.001,N*.001*(v*X-x*Z)/L,N*.001*(u*Z-w*X)/L];
    for(const [name,value] of Object.entries({Rangle:a[0],hkLength:L,hkForce:N,
     hkH:help[1],hkK:help[2],assist:help[0],forceN:F,springLength:roll,momentArm:arm}))data[name].push(value);
    const coeff=[],base=[];
    for(let j=0;j<3;j++){
      const u=a.slice(),v=a.slice();u[j]+=step/rad;v[j]-=step/rad;
      const plus=properties(u),minus=properties(v);
      const grav=(plus.sum[2]-minus.sum[2])*G*.001/(2*step);
      if(!j)data.gravityR.push(grav);
      coeff.push(-.001*(plus.foot[2]-minus.foot[2])/(2*step*gear[j]));
      base.push((grav-help[j])/gear[j])
    }
    terms.push({foot,base,coeff,front,sign})
 });
 data.cg=data.cg.map(x=>x/mass);
 if(squat){
   if(keys.some(k=>q[k].some((x,j)=>Math.abs(x-q.FR[j])>1e-8)))throw Error('몸 낮추기 시험에서는 네 다리의 각도가 같아야 합니다.');
   const [x,y]=terms[0].foot;
   data.support=Math.min(124-Math.abs(data.cg[0]-x),18-y-Math.abs(data.cg[1]));
   if(data.support<0){data.torque=null;data.forces=null;return data}
   const fx=(data.cg[0]-x)/124,fy=data.cg[1]/(18-y);
   const diag=Math.max(-1+Math.abs(fx-fy),Math.min(0,1-Math.abs(fx+fy)));
   for(const {front,sign} of terms)data.forces.push(mass*G/4*(1+front*fx-sign*fy+diag*front*sign))
 }
 for(const [i,{base,coeff}] of terms.entries()){
   for(let j=0;j<3;j++){
     const t=base[j]+coeff[j]*(squat?data.forces[i]:0);
     data.torque.push(t);
     if(data.peak===null||Math.abs(t)>data.peak){
       data.peak=Math.abs(t);data.leg=keys[i];data.axis=d.axis[j]
     }
   }
 }
 data.gap=d.target-data.peak;
 return data
}
