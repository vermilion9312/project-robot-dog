"""B05 kinematic reference, mm, deg. +X forward, +Y port, +Z up."""
from cad import *
import numpy as np
from math import degrees,atan2
H0=(0,0);K0=(43,0);P=(-27,20);N=(-15,-sqrt(109**2-15**2));Q=shift(N,*P)
R_ZERO=-9.4; D_ZERO=25.4; ECC=7.
def driver(r):
    return r+degrees(math.asin((D_ZERO-R_ZERO)/ECC*sin(radians(r))))
def ratio(r):
    u=(D_ZERO-R_ZERO)/ECC;t=radians(r)
    return 1+u*cos(t)/sqrt(1-u*u*sin(t)**2)
A=(43,17);B=(17,26)
FOOT=(8,-131.1,-196)
LINK=109.
groups=['Base','Hip','Thigh','Shin','Crank','Coupler','Rocker','Link','Driver','Slider']
def rot(a,x=False):
    c,s=cos(radians(a)),sin(radians(a))
    return np.array([[1,0,0],[0,c,-s],[0,s,c]]) if x else np.array([[c,0,s],[0,1,0],[-s,0,c]])
def pt(p):return np.array([p[0],0,p[1]],float)
def aff(r,t=(0,0,0)):return np.column_stack((r,t))
def move(t,p):return t[:,:3]@p+t[:,3]
def theta(v,w):return degrees(atan2(v[2]*w[0]-v[0]*w[2],v@w))
def solution(angles,L=LINK):
    r,h,k=angles;rx=rot(r,True);rh=rot(h);rk=rot(k)
    n=rh@pt(N);aa=pt(K0)+rk@(pt(A)-pt(K0))
    t=np.linalg.norm(aa);u=aa/t
    a=(pt(B)@pt(B)+t*t-norm(vec(A,B))**2)/(2*t)
    bb=a*u+sqrt(pt(B)@pt(B)-a*a)*np.array([-u[2],0,u[0]])
    rr=rot(theta(pt(B),bb));rc=rot(theta(pt(B)-pt(A),bb-aa))
    assert abs(norm(bb-aa)-norm(vec(A,B)))<1e-6
    p=rr@pt(P)
    d=p-n;t=np.linalg.norm(d);u=d/t
    b=pt(Q)-pt(N);a=(b@b+t*t-L*L)/(2*t)
    v=np.array([-u[2],0,u[0]])
    q=n+a*u+sqrt(b@b-a*a)*v
    ph=theta(b,q-n);th=theta(pt(Q)-pt(P),q-p);s=rot(ph);l=rot(th)
    assert abs(np.linalg.norm(p-q)-L)<1e-6
    off=pt((0,R_ZERO))-rx@pt((0,R_ZERO))
    drive=rot(driver(r),True)
    t={'Base':aff(np.eye(3)),'Hip':aff(rx,off),'Thigh':aff(rx@rh,off),'Rocker':aff(rx@rr,off),'Coupler':aff(rx@rc,rx@(aa-rc@pt(A))+off),'Crank':aff(rx@rk,rx@(pt(K0)-rk@pt(K0))+off),
       'Shin':aff(rx@s,rx@(n-s@pt(N))+off),'Link':aff(rx@l,rx@(p-l@pt(P))+off),
       'Driver':aff(drive,pt((0,D_ZERO))-drive@pt((0,D_ZERO)))}
    t['Slider']=aff(rx,pt((0,D_ZERO))+drive@pt((0,ECC))-rx@pt((0,D_ZERO+ECC)))
    return t,ph,th,abs(np.cross(p,(q-p)/L)[1]),abs(np.cross(q-n,(q-p)/L)[1])
def fk(a):return solution(a)[0]
def state(v):return {k:np.array([ps[coord] for coord in ('x','y','z','origin')]).T for k,ps in v.items()}
TRACK=[(0,0,0),(0,2,-6),(-1,5,-13),(-2,8,-19),(-3,10,-24),(-2,6,-19),(-1,2,-12),(0,0,-5),(0,0,0)]
LIMITS=[(-5,5),(-8,15),(-35,16)]
def sample(t):
    i=min(7,int(t//4));u=(t-i*4)/4
    return [(1-u)*a+u*b for a,b in zip(TRACK[i],TRACK[i+1])]
def joints(m):
    for i,(name,a,b,p,axis) in enumerate([('HAA','Base','Hip',(0,0,R_ZERO),'X'),('HFE','Hip','Thigh',(0,-101.6,0),'Y'),
          ('KFE','Hip','Crank',(43,-101.6,0),'Y'),('Knee','Thigh','Shin',pos('Y',-127,N),'Y'),
          ('RockerHub','Hip','Rocker',(0,-109,0),'Y'),('FollowerA','Crank','Coupler',pos('Y',-117,A),'Y'),
          ('FollowerB','Rocker','Coupler',pos('Y',-117,B),'Y'),('RodTop','Rocker','Link',pos('Y',-136.85,P),'Y'),
          ('RodEnd','Shin','Link',pos('Y',-136.85,Q),'Y'),('Motor','Base','Driver',(0,0,D_ZERO),'X'),('SlidePin','Driver','Slider',(60,0,D_ZERO+ECC),'X')]):
        pin=dict(point=p,z=unit(axis,1))
        m.c('joint.create',name=name,type='revolute',flip=True,a=dict(occurrence=a,**pin),b=dict(occurrence=b,**pin),**(dict(limits=[LIMITS[i]]) if i<3 else {}))
    m.c('motion.study',name='Lift',steps=32,keys=[dict(joint=n,points=[[i*4,(*r,driver(r[0]),r[0]-driver(r[0]))[j]] for i,r in enumerate(TRACK)]) for j,n in enumerate(('HAA','HFE','KFE','Motor','SlidePin'))])
def dry():
    m=CAD()
    for j,k in enumerate(groups):
        m.group=k;m.register('Body'+k,k,C,'other',[0]*3);m.cyl('Body'+k,'Y',0,1,(10*j,0),2)
    m.finish();joints(m);m.c('joint.list');m.c('motion.export',study='Lift',samples=33)
    r=sc(m.cmds);print(str(r[-2])[:230]);print(str(r[-1].keys()))
    for i,f in enumerate(r[-1]['samples']):
        v=state({p['occurrence'].split(':')[0]:p['pose'] for p in f['positions']})
        y=sample(i);t,ph,th,j1,j2=solution(y)
        err={k:round(float(np.max(abs(t[k]-v[k]))),7) for k in groups}
        if i%4==0:print(i,y,'phi',round(ph,2),'arms',round(j1,2),round(j2,2),'foot',np.round(move(t['Shin'],FOOT),1),err)
    dump('evidence/loop-test.json',r[-2:])
if __name__=='__main__':dry()
