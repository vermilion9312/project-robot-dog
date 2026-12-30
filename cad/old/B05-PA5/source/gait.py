"""Zero-to-zero four-beat walking reference. Degrees, millimetres and seconds."""
from math import sin,cos,sqrt,hypot,atan2,degrees,pi
from pathlib import Path
import numpy as np
import json
from kin import N, H0, A, B, K0, R_ZERO, LINK, LIMITS, fk, move, driver

ROOT=Path(__file__).resolve().parents[1]
LEGS=('FR','FL','RR','RL')
ORDER=('RR','FR','RL','FL')
TIP=np.array([8.,-131.1,-183.])
RAD=13.
FLOOR=-196.
SECONDS=8.
STRIDE=18.
LIFT=5.
# Body position when each foot is in the air, in world millimetres. The
# unequal offsets compensate the longitudinal mass bias and the pad edges.
TRANSFERS=((4.,5.1,-3.),(-5.5,4.2,-5.45),(13.,-5.5,-2.),(3.7,-4.9,-3.2))
WIDTH=24
SWING_START=5
SWING_END=19

def ease(u):
    a=min(1.,max(0.,u))
    return a*a*a*(10+a*(-15+6*a))

def origin(key):
    return np.array([140 if key[0]=='F' else -140,-18 if key[1]=='R' else 18,0.])

def ik(x,y,z):
    # For the cylindrical sole the lowest edge sets the contact height.
    # Solve for the output roll with the centre Y fixed. Rigid toe edge in
    # the stance plane is checked separately with the actual CAD mesh.
    r=0.
    for _ in range(7):
        c,s=cos(r),sin(r)
        b=7. if r>=0 else -6.4
        v=z-R_ZERO+RAD*c+b*s
        dy= -s*y+c*v+s*(-RAD*s+b*c)
        r-=(c*y+s*v-TIP[1])/dy
    zz=R_ZERO-sin(r)*y+cos(r)*(z-R_ZERO+RAD*cos(r)+(7. if r>=0 else -6.4)*sin(r))
    # The 109 mm parallelogram makes the lower blade angle equal to the
    # rocker angle. Select the same bend and crank branch as the home pose.
    tx,tz=TIP[0]-N[0],TIP[2]-N[1]
    d=hypot(x,zz)
    a=(LINK**2+d*d-tx*tx-tz*tz)/(2*d)
    w=sqrt(LINK**2-a*a)
    nx,nz=(a*x+w*zz)/d,(a*zz-w*x)/d
    hip=atan2(N[1],N[0])-atan2(nz,nx)
    rocker=atan2(tz,tx)-atan2(zz-nz,x-nx)
    u=B[0]*cos(rocker)+B[1]*sin(rocker)-K0[0]
    v=B[1]*cos(rocker)-B[0]*sin(rocker)-K0[1]
    d=hypot(u,v)
    b=hypot(A[0]-K0[0],A[1]-K0[1])
    a=(b*b+d*d-(A[0]-B[0])**2-(A[1]-B[1])**2)/(2*d)
    w=sqrt(b*b-a*a)
    crank=atan2(a*u+w*v,a*v-w*u)
    return [degrees(x) if abs(x)>1e-11 else 0. for x in (r,hip,crank)]

def desired(i):
    # Hold the body during each swing. Load transfers take place on four
    # planted feet, with zero speed and acceleration at the transition knots.
    targets=np.array(((0.,0.,0.),*TRANSFERS,(STRIDE,0.,0.)))
    body=targets[0].copy()
    contacts=[];feet={};q={}
    for j in range(5):
        t0=0 if not j else (j-1)*WIDTH+SWING_END
        t1=j*WIDTH+(SWING_START if j<4 else 0)
        body+=ease((i-t0)/(t1-t0))*(targets[j+1]-targets[j])
    for j,key in enumerate(ORDER):
        a=(i-WIDTH*j-SWING_START)/(SWING_END-SWING_START)
        zlift=LIFT*sin(pi*a)**3 if 0<a<1 else 0.
        if zlift<=1.e-10:contacts.append(key)
        side=1 if key[1]=='R' else -1
        x=TIP[0]+STRIDE*ease(a)-body[0]
        y=TIP[1]-side*body[1]
        z=FLOOR+zlift-body[2]
        q[key]=ik(x,y,z)
        feet[key]=(origin(key)+[x,y*side,z]).tolist()
    return dict(q=q,shift=body.tolist(),feet=feet,contacts=contacts,pitch_deg=0.,roll_deg=0.)

def build():
    return [desired(i) for i in range(4*WIDTH+1)]

def verify(seq):
    err=0.
    for frame in seq:
        for key,q in frame['q'].items():
            assert all(lo<=v<=hi for (lo,hi),v in zip(LIMITS,q)),(key,q)
            p=move(fk(q)['Shin'],TIP)
            r=q[0]*pi/180
            p[2]-=RAD*cos(r)+(7. if r>=0 else -6.4)*sin(r)
            if key[1]=='L':p[1]*=-1
            err=max(err,np.linalg.norm(origin(key)+p-frame['feet'][key]))
    drift=max(np.linalg.norm(np.array(f['feet'][k])+f['shift']-g['feet'][k]-g['shift'])
              for f,g in zip(seq,seq[1:]) for k in set(f['contacts'])&set(g['contacts']))
    assert err<1e-6 and drift<1e-6,(err,drift)
    arr=np.array([q for f in seq for q in f['q'].values()])
    assert not arr[:4].any() and not arr[-4:].any()
    print('samples',len(seq),'extrema',arr.min(0),arr.max(0),'IK mm',err,'stance mm',drift)

if __name__=='__main__':
    frames=build()
    verify(frames)
    (ROOT/'evidence/gait.json').write_text(json.dumps({'walk':frames},separators=(',',':'),allow_nan=False),'utf8')
