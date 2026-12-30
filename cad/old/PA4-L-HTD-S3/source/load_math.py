"""Static reaction solver for the HTD-45H PA4-L assembly.
Adapted from B05-PA4-L/torque.py. All derivatives include the two closed loops.
Rows are defined at each mesh centroid. A model stores kg and kg·mm moments.
"""
from pathlib import Path
import csv, hashlib, json, math, mmap, re, sys
from collections import defaultdict
from functools import lru_cache
import numpy as np
from kin import sample,rot,fk,groups
from load_spring import spring_frame,sample_spring
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence'
OLD=ROOT.parent/'B05-PA4-L'
PREV=ROOT.parent/'PA4-L-HTD-S2'
G=9.80665
STALL=45*G/100
LIMIT=STALL*.30
KEYS=['FR','FL','RR','RL']
AXIS=['R','H','K']
stations={k:(np.array([124 if k[0]=='F' else -124,-18 if k[1]=='R' else 18,0]),np.array([1,1 if k[1]=='R' else -1,1])) for k in KEYS}
def read(p):
    return json.loads(p.read_text('utf-8-sig'))
def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def native_mesh(path):
    # Extract one SolidCraft body at a time. Never read the full assembly mesh.
    with path.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as buf:
        start=buf.find(b'"bodies":[')
        assert start>0
        markers=[i.start() for i in re.compile(rb'\{"name":"[^"]+","material":').finditer(buf,start)]
        marks=markers+[len(buf)]
        dec=json.JSONDecoder()
        for j,k in zip(marks,marks[1:]):
            row=dec.raw_decode(buf[j:k].decode())[0]
            assert row['closed']
            v=np.array(row['positions'],dtype=float)
            f=np.concatenate([np.array(g['triangles'],dtype=np.int32).reshape(-1,3) for g in row['faces']])
            anchor=v.mean(0)
            a,b,c=(v-anchor)[f].transpose(1,0,2)
            six=np.einsum('ij,ij->i',a,np.cross(b,c))
            center=anchor+six@(a+b+c)/(4*six.sum())
            yield row['name'],center,abs(six.sum()/6),v

@lru_cache(maxsize=160)
def transforms(q):
    from kin import solution,fk,groups
    t,sh,rock,la,lb=solution(np.asarray(q))
    # Derivatives of every affine transformation w.r.t. the three LOCAL
    # actuator angles in radians. Includes both four-bar loop closures.
    e=1e-5
    diffs=[]
    for dq in np.eye(3)*np.degrees(e):
        pp,mm=fk(q+dq),fk(q-dq)
        diffs.append({g:(pp[g]-mm[g])/(2*e) for g in groups})
    return t,{g:np.array([j[g] for j in diffs]) for g in groups},(la,lb)

def hull_margin(xy,c):
    # Signed distance to the closest supporting line of the convex hull.
    seq=sorted(map(tuple,xy))
    def half(seq):
        h=[]
        for p in seq:
            while len(h)>1:
                a,b=h[-2:]
                if (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])>0:break
                h.pop()
            h.append(p)
        return h
    h=np.array(half(seq)[:-1]+half(seq[::-1])[:-1])
    if len(h)<=2:
        if len(h)==0:return None
        d=h[-1]-h[0]
        p=h[0]+d*np.clip((c-h[0])@d/max(1e-16,d@d),0,1)
        return -np.linalg.norm(c-p)
    d=np.roll(h,-1,axis=0)-h
    w=c-h
    return np.min((d[:,0]*w[:,1]-d[:,1]*w[:,0])/np.linalg.norm(d,axis=1))

def equilibrium(feet,cg,W,contacts,grav,coeff):
    ix=np.array([KEYS.index(k) for k in contacts],dtype=int)
    assert len(set(ix))==len(ix)
    pos=feet[ix,:2]
    margin=hull_margin(pos,cg[:2])
    res=dict(support_margin_mm=margin,balanced=False)
    if not len(ix):return res
    # Force and moment equilibrium. Scale moments for numerical conditioning.
    M=np.vstack([np.ones(len(ix)),(pos-cg[:2]).T/200.])
    b=np.array([W,0,0])
    f,*_=np.linalg.lstsq(M,b,rcond=None)
    if np.linalg.norm(M@f-b)>1e-7:return res
    # Overconstrained stance has one free diagonal load transfer variable.
    # For 4 feet choose minimum norm (symmetric when geometry is symmetric).
    f0=np.zeros(4);f0[ix]=f
    if len(ix)==4:
        if np.linalg.matrix_rank(M)<3:return res
        n=np.zeros(4); n[ix]=np.linalg.svd(M)[2][-1]
        lo=max(-f0[i]/n[i] for i in range(4) if n[i]>1e-10)
        hi=min(-f0[i]/n[i] for i in range(4) if n[i]<-1e-10)
        if lo>hi+1e-8:return res
        f0+=n*np.clip(0.,lo,hi)
        # A convex piecewise-linear objective. Exact minimax via line crossings.
        a=(grav+coeff*f0[:,None]).ravel()
        s=(coeff*n[:,None]).ravel()
        a=np.r_[a,-a];s=np.r_[s,-s]
        i,j=np.triu_indices(len(a),1)
        sel=np.abs(s[i]-s[j])>1e-10
        i=i[sel];j=j[sel]
        ts=(a[j]-a[i])/(s[i]-s[j])
        low=max(-f0[i]/n[i] for i in range(4) if n[i]>1e-10)
        high=min(-f0[i]/n[i] for i in range(4) if n[i]<-1e-10)
        ts=np.r_[low,0,high,ts[(ts>=low)&(ts<=high)]]
        peaks=(a[:,None]+s[:,None]*ts).max(axis=0);q=np.argmin(peaks)
        res.update(best_possible_peak_Nm=peaks[q],best_load_N=f0+n*ts[q],
                   extreme_load_peak_Nm=peaks.max())
    if f0.min()<-1e-7:return res
    assert abs(f0.sum()-W)<1e-6 and np.linalg.norm(f0@feet[:,:2]-cg[:2]*W)<1e-4
    tau=grav+coeff*f0[:,None]
    i,j=np.unravel_index(np.argmax(abs(tau)),tau.shape)
    peak=abs(tau[i,j])
    res.update(balanced=True,forces_N=f0,torque_Nm=tau,peak_Nm=peak)
    return res

def biarticular(qs):
    # A and B turn about two separate Y shafts, parallel to the hinge pins.
    q=np.radians(np.array([qs[k] for k in KEYS],float))
    h=q[:,1];k=q[:,2]
    x=-23.*np.cos(h)-46.*np.sin(h);z=23.*np.sin(h)-46.*np.cos(h)
    u=5.5*np.cos(k)-26.1*np.sin(k);v=-5.5*np.sin(k)-26.1*np.cos(k)
    dx=43.+u-x;dz=v-z
    center=np.hypot(dx,dz)
    length=center+6.
    assert min(length)>65.3 and max(length)<104.6, (qs,length)
    load=8.82+.6527*(length-65.3)
    return dict(hkLength=length,hkForce=load,hkH=load*.001*(z*dx-x*dz)/center,hkK=load*.001*(u*dz-v*dx)/center)
def pose(model,sole,frame,mesh_contact=False):
    from kin import rot,groups

    kg,_,masses,movingKg=model
    qs=frame['q'];contacts=list(frame.get('contacts',KEYS))
    rotation=rot(float(frame.get('pitch_deg',0)))@rot(float(frame.get('roll_deg',0)),True)
    cog=rotation@masses['Chassis'][:3]
    actual=[];gravity=[];slope=[];feet=[];crosscheck=[];levers=[]
    for k in KEYS:
        t,j,arms=transforms(tuple(float(a) for a in qs[k]))
        levers.extend(arms)
        loc,mirror=stations[k]
        # Reflection acts on spatial positions, not the left-leg motor commands.
        R=rotation@np.diag(mirror)
        x0=rotation@loc
        up=R[2]
        gterm=np.zeros(3)
        roll_weight=0.
        for g in groups:
            body=masses[g]
            p=t[g]@body
            cog+=R@p+x0*body[3]
            gterm+=G/1000*((j[g]@body)@up)
            if g!='Base':
                roll_weight+=G*(p[1]*up[2]-p[2]*up[1])/1000
        sh=t['Shin']
        h=sole@(up@sh[:,:3])
        # Centroid of the lowest mesh vertices. The cylinder may touch at a
        # single lateral edge when the leg rolls, rather than at its midpoint.
        pt=sole[h<=h.min()+1e-5].mean(axis=0)
        pos=R@(sh[:,:3]@pt+sh[:,3])+x0
        actual.append(pos)
        if not mesh_contact and k in frame.get('feet',{}):
            pos=np.asarray(frame['feet'][k],dtype=float)
            pt=sh[:,:3].T@(R.T@(pos-x0)-sh[:,3])
        footlocal=R.T@(pos-x0)
        perN=-(j['Shin']@np.r_[pt,1])@up/1000
        crosscheck.extend([abs(gterm[0]-roll_weight),abs(perN[0]+(footlocal[1]*up[2]-footlocal[2]*up[1])/1000)])
        gravity.append(gterm);slope.append(perN);feet.append(pos)
    assert max(crosscheck)<1e-7
    feet=np.array(feet);actual=np.array(actual);gravity=np.array(gravity);slope=np.array(slope)
    sp=spring_frame(qs,KEYS)
    # P28 and the two ends of the spring stay on the fixed local Z guide.
    # Neutral group moments already contain their full mass at assembly height.
    # The shoe translates by -deltaL, the uniform coil centroid by -deltaL/2.
    dz=sample_spring(0.)[2]-sp['springLength']
    cog+=rotation[:,2]*(movingKg*dz.sum())
    cog/=kg
    gravity[:,0]-=G*.001*rotation[2,2]*movingKg*sp['momentArm']
    actuator=gravity.copy()
    actuator[:,0]-=sp['assist']
    tether=biarticular(qs)
    actuator[:,1]-=tether['hkH']
    actuator[:,2]-=tether['hkK']
    res=equilibrium(feet,cog,kg*G,contacts,actuator,slope)
    res.update(**sp,**tether,fixture_Nm=actuator)
    def spread(points):
        z=[points[KEYS.index(k),2] for k in contacts]
        return max(z)-points[:,2].min() if z else None
    res.update(contacts=contacts,cg_mm=cog,foot_mm=feet,sole_mm=actual,gravity_Nm=gravity,
               contact_Nm_per_N=slope,ideal_spread_mm=spread(feet),mesh_spread_mm=spread(actual),
               max_sole_xy_difference_mm=np.linalg.norm(feet[:,:2]-actual[:,:2],axis=1).max(),
               min_link_arm_mm=min(levers),roll_moment_residual=max(crosscheck))
    return res

