"""AWU extension spring loads from hook-inner-face dimension at Ø6 pins, N, mm, Nm."""
import math
import numpy as np
R_REF=math.hypot(58.,10.)
HK_REF=math.hypot(81.5,30.)
R_PRE,R_RATE=4.71+.71*(R_REF-44.),.71
HK_PREVIOUS=4.71+.48*(math.hypot(71.5,19.9)-59.)
HK_PRE,HK_RATE=10.49+.74*(HK_REF-74.),.74
ANCHORS={
 'Roll':(('Base',(-85.,-14.,-12.)),('Hip',(-85.,-72.,-22.))),
 'Knee':(('Thigh',(-24.,-81.5,-45.)),('Crank',(57.5,-81.5,-15.)))}
ALLOW_G={'Roll':6.9453,'Knee':18.5266}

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
    x=-24.*np.cos(h)-45.*np.sin(h);z=24.*np.sin(h)-45.*np.cos(h)
    u=14.5*np.cos(k)-15.*np.sin(k);v=-14.5*np.sin(k)-15.*np.cos(k)
    dx=43.+u-x;dz=v-z
    length=np.hypot(dx,dz)
    load=np.maximum(0.,HK_PRE+HK_RATE*(length-HK_REF))
    return dict(_hkangles=(h,k),hkLength=length,hkForce=load,hkH=load*.001*(z*dx-x*dz)/length,hkK=load*.001*(u*dz-v*dx)/length)

def info():
    return dict(spring=dict(code='AWU10-50',P=4.71,L=50,D=10,d=1.1,pin=6,xmax=26.3,maxN=23.24,anchors=ANCHORS['Roll'],neutralLength=R_REF,preload=R_PRE,rate=R_RATE,g=ALLOW_G['Roll']),
                tension=dict(code='AWU12-80',P=10.49,L=80,D=12,d=1.4,pin=6,xmax=49.7,maxN=47.70,anchors=ANCHORS['Knee'],neutralLength=HK_REF,preload=HK_PRE,previousPreload=HK_PREVIOUS,rate=HK_RATE,g=ALLOW_G['Knee']))

def prior_delta(v,drive):
    # Reference geometry AWU10-65 on prior pin positions, at unchanged reactions & masses.
    f=v['hkForce'];h,k=v['_hkangles']
    x=-23.*np.cos(h)-46.*np.sin(h);z=23.*np.sin(h)-46.*np.cos(h)
    u=5.5*np.cos(k)-26.1*np.sin(k);w=-5.5*np.sin(k)-26.1*np.cos(k)
    dx=43+u-x; dz=w-z; length=np.hypot(dx,dz)
    old=(4.71+.48*(length-59))*.001/length
    return np.column_stack([np.zeros_like(f),v['hkH']-(z*dx-x*dz)*old,v['hkK']-(u*dz-w*dx)*old])/drive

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

