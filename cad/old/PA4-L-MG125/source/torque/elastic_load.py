"""Extension-spring targets measured between pin centers, mm, N, N·m.
Loaded lengths and moment arms come from assembly geometry, not a vendor SKU.
"""
import math
import numpy as np
R_REF=math.hypot(58.,10.)
HK_REF=math.hypot(71.5,19.9)
R_PRE,R_RATE=16.8,1.70
HK_PREVIOUS=12.06
HK_PRE,HK_RATE=15.60,.424
ANCHORS={
 'Roll':(('Base',(-85.,-14.,-12.)),('Hip',(-85.,-72.,-22.))),
 'Knee':(('Thigh',(-23.,-87.,-46.)),('Crank',(48.5,-87.,-26.1)))}
ALLOW_G={'Roll':6.,'Knee':8.}

def spring_frame(qs,keys):
    a=np.array([qs[k][0] for k in keys])
    r=np.radians(a)
    y=22*np.sin(r)
    z=-22*np.cos(r)
    dy=58-y
    dz=-12-z
    length=np.hypot(dy,dz)
    force=np.maximum(0.,R_PRE+R_RATE*(length-R_REF))
    arm=(y*dz-z*dy)/length
    return dict(assist=arm*force*.001,forceN=force,springLength=length,Rangle=a,momentArm=arm)

def biarticular(qs,keys):
    q=np.radians(np.array([qs[k] for k in keys],float))
    h=q[:,1];k=q[:,2]
    x=-23.*np.cos(h)-46.*np.sin(h);z=23.*np.sin(h)-46.*np.cos(h)
    u=5.5*np.cos(k)-26.1*np.sin(k);v=-5.5*np.sin(k)-26.1*np.cos(k)
    dx=43.+u-x;dz=v-z
    length=np.hypot(dx,dz)
    load=np.maximum(0.,HK_PRE+HK_RATE*(length-HK_REF))
    return dict(hkLength=length,hkForce=load,hkH=load*.001*(z*dx-x*dz)/length,hkK=load*.001*(u*dz-v*dx)/length)

def info():
    return dict(spring=dict(anchors=ANCHORS['Roll'],neutralLength=R_REF,preload=R_PRE,rate=R_RATE,g=ALLOW_G['Roll']),
                tension=dict(anchors=ANCHORS['Knee'],neutralLength=HK_REF,preload=HK_PRE,previousPreload=HK_PREVIOUS,rate=HK_RATE,g=ALLOW_G['Knee']))

def prior_delta(v,drive):
    # Retain exactly the same masses, pose, stiffness and reactions.
    F=v['hkForce']
    assert np.min(F)>0 and np.min(F-HK_PRE+HK_PREVIOUS)>0
    return (HK_PRE-HK_PREVIOUS)*np.column_stack([np.zeros_like(F),v['hkH']/F,v['hkK']/F])/drive

def preload_bounds(v,drive,limit,torques):
    """Allowable neutral preload. At fixed stiffness every torque is affine in F0."""
    F=v['hkForce']
    slope=-np.column_stack([v['hkH']/F,v['hkK']/F])/drive[1:]
    assert np.min(abs(slope))>1.e-9
    t=np.asarray(torques)[...,1:]
    if np.max(np.abs(np.asarray(torques)[...,0]))>limit:return [1.,0.]
    mid=HK_PRE-t/slope
    radius=limit/abs(slope)
    return [float(max((mid-radius).max(),HK_PRE-F.min())),float((mid+radius).min())]

def common_range(ranges):
    rr=list(ranges)
    return [max(a for a,b in rr),min(b for a,b in rr)]

def check(allq):
    """Verify both signed elastic torques via virtual work for the actual transforms."""
    from kin import fk
    def energy(q):
        m=fk(q)
        lr,lh=[np.linalg.norm(m[a]@np.r_[pa,1.]-m[b]@np.r_[pb,1.]) for (a,pa),(b,pb) in ANCHORS.values()]
        return .0005*(max(0.,R_PRE+R_RATE*(lr-R_REF))**2/R_RATE + max(0.,HK_PRE+HK_RATE*(lh-HK_REF))**2/HK_RATE)
    err=0.
    angles={i:q for i,q in enumerate(allq)}
    r=spring_frame(angles,angles)
    h=biarticular(angles,angles)
    e=1e-5
    for q,a,b,c in zip(allq,r['assist'],h['hkH'],h['hkK']):
        d=np.array([(energy(q-dq)-energy(q+dq))/(2*e) for dq in np.eye(3)*math.degrees(e)])
        err=max(err,float(np.max(abs(d-[a,b,c]))))
    assert err<1e-7
    return dict(tested=len(angles),maxResidualNm=err)

