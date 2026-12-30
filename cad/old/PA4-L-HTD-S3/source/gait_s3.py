"""Re-solve the S2 world foot paths about the inboard ankle contact line.
Distances in mm, angles in degrees.  S2 cadence, yaw, reach and lift are preserved.
"""
from pathlib import Path
import json, math, hashlib
from math import *
import numpy as np
from kin import N,P,Q,B,A,K0,LIMITS,rot,fk
D=Path(__file__).resolve().parents[1]
BASE=D.parent/'PA4-L-HTD-S2'/'evidence'
TOE_Y=98.1
TOE_SHIFT=131.1-TOE_Y
LATERAL={'left','right','turnleft','turnright'}
WEIGHT_SHIFT=11.
TURN_DX=10.
EASE=1.25
LEAN=1.
keys=['FR','FL','RR','RL']
floor=-168.
radius=13.
stations={k:(np.array([124 if k[0]=='F' else -124,-18 if k[1]=='R' else 18,0]),np.array([1,1 if k[1]=='R' else -1,1])) for k in keys}
def source(name):return json.loads((BASE/name).read_text('utf-8-sig'))
def save(name,data):
    p=D/'evidence'/name
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,separators=(',',':'),allow_nan=False),'utf8')
    tmp.replace(p)
def circle(d,r,l,side):
    t=hypot(*d)
    a=(r*r+t*t-l*l)/(2*t)
    b=side*sqrt(r*r-a*a)
    return ((d[0]*a-d[1]*b)/t,(d[1]*a+d[0]*b)/t)
def angle(v,w):
    return degrees(atan2(v[1]*w[0]-v[0]*w[1],v[0]*w[0]+v[1]*w[1]))
def apply(p,a):
    t=radians(a)
    return p[0]*cos(t)+p[1]*sin(t),p[1]*cos(t)-p[0]*sin(t)
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def add(a,b):return (a[0]+b[0],a[1]+b[1])
def xy(k,x):
    o,s=stations[k]
    return np.array([o[0]+x,-(TOE_Y+18)*s[1],floor])
def yaw(t):
    a=radians(t)
    return np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1.]])
def inverse(k,foot,shift,R):
    # The supporting surface of the rounded pad depends on the transformed
    # axle direction. Iterate the small end correction, then solve each circle.
    origin,s=stations[k]
    local=(R.T@(foot-shift)-origin)*s
    dz=R[2]*s
    h=radius
    for _ in range(10):
        x,y,z=local+dz*h
        z0=-sqrt(y*y+z*z-TOE_Y**2)
        r=atan2(y,-z)-atan2(-TOE_Y,-z0)
        nz=dz[1]*cos(r)+dz[2]*sin(r)
        h=radius*sqrt(1-nz*nz)+(7 if nz>=0 else 6.4)*abs(nz)
    ankle=(x,z0)
    knee=circle(ankle,hypot(*N),hypot(107,56),-1)
    hip=angle(N,knee)
    phi=angle((107,-56),sub(ankle,knee))
    q=add(knee,apply(sub(Q,N),phi))
    p=circle(q,hypot(*P),109,-1)
    b=apply(B,angle(P,p))
    a=add(K0,circle(sub(b,K0),17,hypot(26,9),-1))
    crank=angle((0,17),sub(a,K0))
    angles=[degrees(r),hip,crank]
    return [round(v,9) for v in angles]
def frame(stance,shift=(0,0,-4),pitch=0.,roll=0.,heading=0.):
    shift=np.asarray(shift,float)
    R=yaw(heading)@rot(pitch)@rot(roll,True)
    q={k:inverse(k,x,shift,R) for k,x in stance.items()}
    return dict(q=q,shift=shift.tolist(),rotation=R.round(12).tolist(),pitch_deg=pitch,roll_deg=roll,yaw_deg=heading,
      contacts=[k for k in keys if stance[k][2]<floor+1.e-5],feet={k:(x-shift).tolist() for k,x in stance.items()})
def ease(x):
    x=min(1,max(0,x))
    return x*x*x*(10+x*(-15+6*x))
def locomotion(name,t,step=14.,theta=5.,narrow=9.,dx=12.,dy=WEIGHT_SHIFT,beta=1.):
    # Each foot has a stationary support point fixed halfway between swings.
    # Lateral and turning steps transfer weight fore/aft between supports.
    lateral=step if name=='left' else -step if name=='right' else 0
    turn=theta if name=='turnleft' else -theta if name=='turnright' else 0
    duty=.1875
    def anchor(k,when):return yaw(turn*when)@(xy(k,10)+[0,narrow*stations[k][1][1],0])+[0,lateral*when,0]
    s={}
    order=['RL','FL','RR','FR'] if name in ('left','turnleft') else ['RR','FR','RL','FL']
    for i,k in enumerate(order):
        origin=(i+.5)/4-duty/2
        a=(t-origin)%1
        start=t-a+(.5*duty-.5)
        target=anchor(k,start)
        s[k]=target+(anchor(k,start+1)-target)*ease(a/duty)
        s[k][2]+=11*sin(pi*min(1,a/duty))**2
    dx=dx*tanh(EASE*sin(4*pi*t))/tanh(EASE)
    dy=(-1 if name in ("left","turnleft") else 1)*dy*tanh(5*sin(2*pi*t))
    shift=yaw(turn*t)@np.array([dx,dy,-4.])+[0,lateral*t,0]
    return frame(s,shift,pitch=LEAN,roll=-beta*degrees(atan2(dy,151.)),heading=turn*t)

def transform(name,seq,extra=0):
    if name in LATERAL:
        return [locomotion(name,i/96,narrow=9.+extra,dx=TURN_DX if name.startswith("turn") else 12.) for i in range(97)]
    out=[]
    for f in seq:
        shift=np.array(f['shift'])
        stance={k:np.array(f['feet'][k])+shift+[0,(TOE_SHIFT+extra)*stations[k][1][1],0] for k in keys}
        g=frame(stance,shift,f['pitch_deg'],f['roll_deg'],f.get('yaw_deg',0))
        if name=='sit':
            # The new toe location lies along Y. Fixed-foot pitch never rotates Y.
            assert all(np.allclose(f['q'][k],g['q'][k],atol=1e-6) for k in keys)
            g.pop('rotation');g.pop('yaw_deg')
        out.append(g)
    return out

def limits(name,seq):
    q=np.array([[f['q'][k] for k in keys]for f in seq]).reshape(-1,3)
    r,h,k=q.T
    x=-23*np.cos(np.radians(h))-46*np.sin(np.radians(h))
    z=23*np.sin(np.radians(h))-46*np.cos(np.radians(h))
    u=43+5.5*np.cos(np.radians(k))-26.1*np.sin(np.radians(k))
    v=-5.5*np.sin(np.radians(k))-26.1*np.cos(np.radians(k))
    L=np.hypot(u-x,v-z)+6.
    kl=k+24.-np.maximum(h-10,0)*.4
    good=bool(np.all(q.min(0)>=np.array(LIMITS)[:,0]-1e-8) and np.all(q.max(0)<=np.array(LIMITS)[:,1]+1e-8) and L.min()>=66.1 and L.max()<=100 and kl.min()>=-1e-7)
    return dict(angles_deg=[q.min(0).tolist(),q.max(0).tolist()],length_mm=[L.min(),L.max()],k_lower_margin_deg=kl.min(),in_range=good)
def sets():
    paths=source('torque-paths.json')
    moves=source('routines.json')
    return {**paths,**{k:x['frames'] for k,x in moves.items()}}

def unpack(f,k):
    # Ground contact convention in loads.py: the lateral projection of the axle
    # center, lowered vertically by the true radius envelope projected on Z.
    R=np.array(f.get('rotation',rot(f['pitch_deg'])@rot(f['roll_deg'],True)))
    x0,s=stations[k]; tr=fk(f['q'][k])['Shin']
    center=R@(x0+s*(tr@np.array([50.,-TOE_Y,-155.,1.])))
    up=(R[2]*s)@tr[:,:3];tilt=up[1]
    radial=radius*sqrt(1-tilt**2)
    h=radial+(7. if tilt>=0 else 6.4)*abs(tilt)
    th=degrees(atan2(-up[2],-up[0]))
    assert -157.3<th<22.6,th
    foot=center-[0.,0.,h]
    return foot

def check(name,seq,ref):
    assert len(seq)==len(ref)
    assert np.allclose(np.array(seq[-1]['shift'])-seq[0]['shift'],
                       np.array(ref[-1]['shift'])-ref[0]['shift'],atol=1.e-8,rtol=0)
    pt_error=slip=height=0.
    for step_i,(g,f) in enumerate(zip(seq,ref)):
        assert g['contacts']==f['contacts'],(name,g['contacts'],f['contacts'])
        if name in LATERAL:
            # Only the cyclic weight transfer and body lean differ. The foot
            # anchors, time grid, net travel, yaw, support and lift stay fixed.
            R=yaw(-f.get('yaw_deg',0))
            delta=R@(np.array(g['shift'])-f['shift'])
            assert abs(delta[2])<1.e-8
            phase=(f['yaw_deg']/(5. if name=='turnleft' else -5.) if name.startswith('turn') else step_i/(len(seq)-1))
            wave=sin(4*pi*phase)
            expected=(TURN_DX if name.startswith('turn') else 12.)*tanh(EASE*wave)/tanh(EASE)-12.*tanh(3*wave)
            assert abs(delta[0]-expected)<1e-7,(delta,expected,phase)
            assert abs(delta[1])<=WEIGHT_SHIFT-7.+1e-8
            assert g['pitch_deg']==LEAN
            if name in ('left','right'):
                for k in keys:
                    expected=np.array(f['feet'][k])+f['shift']+[0,TOE_SHIFT*stations[k][1][1],0]
                    assert np.allclose(np.array(g['feet'][k])+g['shift'],expected,atol=1e-7,rtol=0)
        else:assert np.allclose(g['shift'],f['shift'],atol=1.e-8,rtol=0)
        for att in (('yaw_deg',) if name in LATERAL else ('yaw_deg','pitch_deg','roll_deg')):
            assert abs(g.get(att,0)-f.get(att,0))<1.e-8
        for k in keys:
            foot=unpack(g,k)
            pt_error=max(pt_error,float(np.linalg.norm(foot-g['feet'][k])))
            height=max(height,float(abs(foot[2]-f['feet'][k][2])))
            assert foot[2]+g['shift'][2]>=floor-1e-5
    for f,g in zip(seq,seq[1:]):
        for k in set(f['contacts'])&set(g['contacts']):
            error=np.array(f['feet'][k])+f['shift']-g['feet'][k]-g['shift']
            slip=max(slip,float(np.linalg.norm(error)))
    loop=None
    if name!='sit':
        loop=float(np.max(np.abs(np.array([seq[0]['q'][k] for k in keys])-[seq[-1]['q'][k] for k in keys])))
        assert loop<=1e-6,name
    status=limits(name,seq)
    assert status['in_range'] and max(pt_error,slip,height)<1e-5,(name,status,pt_error,slip,height)
    return dict(samples=len(seq),travel_mm=(np.array(seq[-1]['shift'])-seq[0]['shift']).tolist(),
        yaw_travel_deg=seq[-1].get('yaw_deg',0)-seq[0].get('yaw_deg',0),
        xyz_error_mm=pt_error,projected_contact_slip_mm=slip,height_error_mm=height,
        loop_joint_error_deg=loop,**status)

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def build(write=True):
    src=sets();out={};report={}
    for name,frames in src.items():
        seq=transform(name,frames)
        report[name]=check(name,seq,frames)
        out[name]=seq
        print(name,len(seq),report[name]['xyz_error_mm'],flush=True)
    paths=source('torque-paths.json')
    moves=source('routines.json')
    for k in paths:paths[k]=out[k]
    for k in moves:moves[k]['frames']=out[k]
    report['walk']['seconds']=4
    for k,x in moves.items():report[k].update(seconds=x['seconds'],cycles=x['cycles'])
    if write:
        if not (D/'evidence/torque-paths.json').exists():save('torque-paths.json',paths)
        assert json.loads((D/'evidence/torque-paths.json').read_text('utf-8-sig'))==paths
        save('routines.json',moves)
        files=['torque-paths.json','routines.json']
        save('gait-report.json',dict(contact_y_mm=-TOE_Y,lateral_and_turn=dict(turn_fore_aft_mm=TURN_DX,ease=EASE,pitch_deg=LEAN,shift_amplitude_mm=WEIGHT_SHIFT,prior_shift_amplitude_mm=7.),
            samples=sum(len(r) for r in out.values()),
            reference_sha256={n:digest(BASE/n) for n in files},
            path_sha256={n:digest(D/'evidence'/n) for n in files},
            max_xyz_error_mm=max(x['xyz_error_mm'] for x in report.values()),
            max_height_change_mm=max(x['height_error_mm'] for x in report.values()),
            max_projected_contact_slip_mm=max(x['projected_contact_slip_mm'] for x in report.values()),
            evaluation='Foot center projection and theoretical cylindrical contact support, not pad deformation or friction.',
            motions=report))
    return out
if __name__=='__main__':
    build()
    from crawl import publish
    publish()
