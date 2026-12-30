import numpy as np,sys
from scipy.optimize import differential_evolution as de
from pathlib import Path
d=np.load(Path(__file__).resolve().parents[2]/'evidence/cache2_m.npz')
names,q,lo,hi=[d[n] for n in ['names','q','lo','hi']]
def reduce(q,lo,hi):
 a,w=np.unique(q,axis=0,return_inverse=True);w=w.ravel()
 mx=np.full((len(a),3),-100.);mn=-mx
 np.maximum.at(mx,w,hi);np.minimum.at(mn,w,lo)
 return a,mn,mx
def trig(q):
 r,h,k=np.radians(q).T
 return (np.cos(h),np.sin(h),np.cos(k),np.sin(k),np.cos(r),np.sin(r))
def calc(p,t=trig(q)):
 a,b,c,d=p[:4];C,S,U,V,r,s=t
 x=a*C+b*S;z=-a*S+b*C;u=c*U+d*V;v=-c*V+d*U
 dx=43+u-x;dz=v-z;L=np.hypot(dx,dz)
 F=(4.71+.48*(L-59))*.001/L
 H=(z*dx-x*dz)*F/2.88;K=(u*dz-v*dx)*F/1.92
 return H,K,L,x,z,u,v
def report(p):
 H,K,L,x,z,u,v=calc(p);print('L',L.min(),L.max(),'z',z.max(),v.max(),'x',x.min(),x.max(),u.min()+43,u.max()+43)
 for j,t in enumerate((H,K),1):
    a=lo[:,j]-t;b=hi[:,j]-t
    for i in (np.argmin(a),np.argmax(b)):
     print(j,names[i],q[i].round(3),*(round(v[i],5) for v in (a,b,t,L)))
def opt(bounds,pen=lambda *a:0,lmin=59.6,lmax=85.4):
 q1,mn,mx=reduce(q,lo,hi)
 t=trig(q1)
 def loss(p):
    H,K,L,x,z,u,v=calc(p,t)
    return max((mx[:,1]-H).max(),(mx[:,2]-K).max(),(H-mn[:,1]).max(),(K-mn[:,2]).max())+.04*max(0,lmin-L.min(),L.max()-lmax)+pen(p,x,z,u,v)
 m=de(loss,bounds,seed=5,popsize=9,tol=1e-6,maxiter=145)
 print(m.fun,m.x,flush=True);report(m.x)
if __name__=='__main__':
 np.set_printoptions(precision=4,suppress=True)
 report([-23,-46,5.5,-26.1])
 opt([(-55,25),(-70,-5),(-25,45),(-55,-3)])
 opt([(-47,10),(-65,-15),(-15,26),(-44,-15)],lambda p,x,z,u,v:.02*max(0.,z.max()+14,v.max()+14))
