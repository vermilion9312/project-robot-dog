"""Axial spring model. Millimetres, radians, newtons and N m, local right-leg convention."""
import math
from functools import lru_cache
import numpy as np

# Leg-local references: vertical guide axis and neutral end contact.
A=(36.,-26.,37.5)
B=(36.,-26.,-5.)
CAM_Y=-26.
CAM_Z=-13.
CAM_R=6.
SHOE_T=2.
SPRING_ID='R_Coil'
FREE=57.
RATE=1.735
MAX_FORCE=44.98
MIN_LENGTH=31.1
COIL_D=12.
WIRE=1.4
TURNS=18
SKU='KSSC 1143'
PART_URL='https://kr.misumi-ec.com/vona2/detail/221000746899/?HissuCode=1143'
REF_URL='https://www.kssc.co.jp/catalog/K_a_pack.html?mo=1'
SKINS={'F05','F06','F07','F08','F10','F11','F12','F14','F15','F16','F17','F18'}

def spring_info(movingKg=0.):
    zero=sample_spring(0.)
    return dict(A=A,B=B,rate=RATE,free=FREE,maxForce=MAX_FORCE,minLength=MIN_LENGTH,od=COIL_D,wire=WIRE,turns=TURNS,
                sku=SKU,url=PART_URL,reference=REF_URL,neutralLength=zero[2],preload=zero[1],movingKg=movingKg,camY=CAM_Y,camZ=CAM_Z,camRadius=CAM_R,shoeT=SHOE_T)
def grams_from_volume(volume):
    # Constant wire mass from nominal mean circumference and total turns.
    # Ignore pitch and ground ends; compare to the native CAD reference.
    swept=math.pi*(WIRE*.5)**2 * math.pi*(COIL_D-WIRE)*TURNS
    assert abs(volume/swept-1)<.001
    return .00793*swept

@lru_cache(maxsize=4096)
def sample_spring(angle):
    r=math.radians(angle)
    co=math.cos(r);si=math.sin(r)
    z=CAM_Y*si+CAM_Z*co+CAM_R+SHOE_T
    L=A[2]-z
    arm=-CAM_Y*co+CAM_Z*si
    force=RATE*max(0.,FREE-L)
    return arm*force*.001,force,L,arm
def spring_frame(qs,keys):
    angles=[qs[k][0] for k in keys]
    u,f,L,lever=np.array([sample_spring(q) for q in angles]).T
    assert L.min()>=MIN_LENGTH and f.max()<=MAX_FORCE and f.min()>0.
    return dict(assist=u,forceN=f,springLength=L,Rangle=angles,momentArm=lever)
def check_spring():
    errors=[]
    for a in np.linspace(-6,6,241):
        torque,F,L,t=sample_spring(a)
        assert 0<F<=MAX_FORCE and MIN_LENGTH<=L<FREE and t>0
        # Independent virtual work check using the negative derivative of stored energy.
        def U(angle):
            s=math.radians(angle)
            c=np.array([[1.,0,0],[0,math.cos(s),-math.sin(s)],[0,math.sin(s),math.cos(s)]])
            point=c@np.array([B[0],CAM_Y,CAM_Z])
            distance=A[2]-point[2]-CAM_R-SHOE_T
            return .5*.001*RATE*max(0.,FREE-distance)**2
        delta=1e-5
        test=(U(a-math.degrees(delta))-U(a+math.degrees(delta)))/(2*delta)
        errors.append(abs(test-torque))
    assert max(errors)<1e-7
    return dict(maxResidualNm=max(errors),extrema=[dict(Rdeg=r,Nm=x,forceN=f,lengthMm=L,armMm=t)
        for r in [-6,0,6] for x,f,L,t in [sample_spring(r)]])
def stiffness_summary(rows,limit):
    good=[r for r in rows if r['torque'] is not None]
    R=np.array([r['torque'][::3] for r in good])
    spring=np.array([r['assist'] for r in good])
    moment=np.array([r['momentArm'] for r in good])*.001
    raw=R+spring
    spread=np.array([r['gravityR'] for r in good])
    # Contact-only perturbation with gravity and passive compensation fixed.
    impact=R+.05*(raw-spread)
    above=(R+limit)/moment
    below=(R-limit)/moment
    i,j=np.unravel_index(np.argmax(abs(R)),R.shape)
    return dict(peak=float(abs(R[i,j])),at=i,leg=['FR','FL','RR','RL'][j],signed=R[i,j],
       rawPeak=abs(raw).max(),rawRMS=np.sqrt((raw**2).mean()),rms=np.sqrt((R**2).mean()),
       reaction105=abs(impact).max(),force090=abs(R+.10*spring).max(),force110=abs(R-.10*spring).max(),
       preloadDeltaN=[below.max(),above.min()],minNm=R.min(),maxNm=R.max(),
       countOver=int((abs(R)>limit).sum()))

