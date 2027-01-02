"""Re-solve 21 MG125-M paths and add a level-body walk for the compact M-series shoulder stations."""
from pathlib import Path
import json, math, hashlib
from math import *
import numpy as np
from kin import N,P,Q,B,A,K0,LIMITS,rot,fk
D=Path(__file__).resolve().parents[2]
BASE=D.parent/'old/PA4-L-MG125-M'/'evidence'
TOE_Y=54.1
STATION_X=112.
PIVOT_Y=82.
CONTACT_Y=PIVOT_Y+TOE_Y
WEIGHT_SHIFT=11.
TURN_DX=10.
# The power stage moves from the rear posts to the forward half of the PCB.
# Keep the body trajectory, footfall timing and stride. Move stance anchors
# in world coordinates (at each pivot heading for turns), never slide a foot.
PCB_ADVANCE=7.1
PCB_TRIM=('left','right','turnleft','turnright','levelWalk')
def stance_bias(name):return PCB_ADVANCE if name in PCB_TRIM else 0.
EASE=1.25
LEAN=1.
keys=['FR','FL','RR','RL']
floor=-168.
radius=13.
stations={k:(np.array([STATION_X if k[0]=='F' else -STATION_X,-PIVOT_Y if k[1]=='R' else PIVOT_Y,0]),np.array([1,1 if k[1]=='R' else -1,1])) for k in keys}
def source(name):return json.loads((BASE/name).read_text('utf-8-sig'))
def save(name,data):
    p=D/'evidence'/name
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,separators=(',',':'),allow_nan=False),'utf8')
    if p.exists() and p.read_bytes()==tmp.read_bytes():
        tmp.unlink()
        return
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
    return np.array([o[0]+x,-CONTACT_Y*s[1],floor])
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
def locomotion(name,t,theta=5.,narrow=9.,dx=TURN_DX,dy=WEIGHT_SHIFT):
    # Each foot has a stationary support point fixed halfway between swings.
    assert name in ('turnleft','turnright')
    turn=theta if name=='turnleft' else -theta
    duty=.1875
    def anchor(k,when):return yaw(turn*when)@(xy(k,10+stance_bias(name))+[0,narrow*stations[k][1][1],0])
    s={}
    order=['RL','FL','RR','FR'] if name=='turnleft' else ['RR','FR','RL','FL']
    for i,k in enumerate(order):
        origin=(i+.5)/4-duty/2
        a=(t-origin)%1
        start=t-a+(.5*duty-.5)
        target=anchor(k,start)
        s[k]=target+(anchor(k,start+1)-target)*ease(a/duty)
        s[k][2]+=11*sin(pi*min(1,a/duty))**2
    dx=dx*tanh(EASE*sin(4*pi*t))/tanh(EASE)
    dy=(-1 if name=='turnleft' else 1)*dy*tanh(5*sin(2*pi*t))
    shift=yaw(turn*t)@np.array([dx,dy,-4.])
    return frame(s,shift,pitch=LEAN,roll=-degrees(atan2(dy,151.)),heading=turn*t)

def compact(name,seq):
    if name.startswith('turn'):
        return transfer(name,[locomotion(name,i/96) for i in range(97)])
    out=[]
    for f in seq:
        shift=np.array(f['shift'])
        stance={}
        for k in keys:
            # Translate each foot's entire ground path, not the instantaneous
            # body frame. Stance anchors must remain fixed through pitch/roll.
            delta=[(STATION_X-124.)*(1 if k[0]=='F' else -1)+stance_bias(name),
                   (149.1-CONTACT_Y)*stations[k][1][1],0.]
            stance[k]=np.array(f['feet'][k])+shift+delta
        g=frame(stance,shift,f['pitch_deg'],f['roll_deg'],f.get('yaw_deg',0))
        if name=='sit':
            g.pop('rotation')
            g.pop('yaw_deg')
        out.append(g)
    return out

# The diagonal support line is shared by the last front foot of one side and
# the first rear foot of the other. Cross it on all four feet, not in swing.
# Right and left sequences are 48 ticks apart. Tick rate is 24 Hz.
LEVEL_TICKS={'RR':13,'FR':25,'RL':61,'FL':73}
LEVEL_START_X={'RR':-123.25,'FR':115.25,'RL':-97.25,'FL':141.25}
def level_progress(u):
    # Raised-cosine velocity ramps, with a mild forward bias to spread the
    # two motor speed peaks. Zero velocity and acceleration at the endpoints.
    ramp=.17
    v=min(u,1.-u)
    d=.5*(v-ramp/pi*sin(pi*v/ramp)) if v<ramp else v-ramp/2
    x=d/(1.-ramp)
    if u>.5:x=1.-x
    return x+.16*x*(1.-x)

def level_sample(i):
    shift=[3.5+52.*i/96.,0.,0.]
    stance={}
    for k in keys:
        u=min(1.,max(0.,(i-LEVEL_TICKS[k])/10.))
        x=LEVEL_START_X[k]+stance_bias('levelWalk')+52.*level_progress(u)
        # The small fixed offset centres the stance on the lateral mass bias.
        y=-(141. if k[0]=='F' else 132.)*stations[k][1][1]-.65
        stance[k]=np.array([x,y,floor+12.*sin(pi*u)**2])
    return frame(stance,shift)

def level_walk():
    return [level_sample(i) for i in range(97)]

def limits(name,seq):
    from elastic_load import biarticular,spring_frame
    q=np.array([[f['q'][k] for k in keys]for f in seq]).reshape(-1,3)
    r,h,k=q.T
    L=biarticular(q,range(len(q)))['hkLength']
    R=spring_frame(q,range(len(q)))['springLength']
    kl=k+24.-np.maximum(h-10,0)*.4
    good=bool(np.all(q.min(0)>=np.array(LIMITS)[:,0]-1e-8) and np.all(q.max(0)<=np.array(LIMITS)[:,1]+1e-8) and kl.min()>=-1e-7)
    return dict(angles_deg=[q.min(0).tolist(),q.max(0).tolist()],length_mm=[L.min(),L.max()],
                roll_length_mm=[R.min(),R.max()],k_lower_margin_deg=kl.min(),in_range=good)
def sets():
    paths=source('torque-paths.json')
    moves=source('routines.json')
    return {**paths,**{k:x['frames'] for k,x in moves.items()}}

def unpack(f,k):
    # Ground contact convention in loads.py: the lateral projection of the axle
    # center, lowered vertically by the true radius envelope projected on Z.
    R=np.array(f.get('rotation',rot(f['pitch_deg'])@rot(f['roll_deg'],True)))
    x0,s=stations[k]; x0=x0+[0.,72*s[1],0.]; tr=fk(f['q'][k])['Shin']
    center=R@(x0+s*(tr@np.array([50.,-126.1,-155.,1.])))
    up=(R[2]*s)@tr[:,:3];tilt=up[1]
    radial=radius*sqrt(1-tilt**2)
    h=radial+(7. if tilt>=0 else 6.4)*abs(tilt)
    th=degrees(atan2(-up[2],-up[0]))
    assert -157.3<th<22.6,th
    foot=center-[0.,0.,h]
    return foot

def check(name,seq,ref):
    assert len(seq)==len(ref)
    # With fixed feet a yawed body's longitudinal offset rotates too.
    a=seq[-1].get('yaw_deg',0)-seq[0].get('yaw_deg',0)
    assert np.allclose(np.subtract(seq[-1]['shift'],ref[-1]['shift']),
                       yaw(a)@np.subtract(seq[0]['shift'],ref[0]['shift']),atol=1.e-8,rtol=0)
    pt_error=slip=height=0.
    for step_i,(g,f) in enumerate(zip(seq,ref)):
        if name!='levelWalk':assert g['contacts']==f['contacts'],(name,g['contacts'],f['contacts'])
        assert abs(g.get('yaw_deg',0)-f.get('yaw_deg',0))<1.e-8
        for k in keys:
            foot=unpack(g,k)
            delta=foot+g['shift']-g['feet'][k]-g['shift']
            # Non-turning world trajectories differ only by the fixed station
            # translation. Turns have new pivot radii and the original yaw.
            if name=='levelWalk':
                world=foot+g['shift']
                assert np.linalg.norm(g['shift']-np.array([3.5+52.*step_i/96.,0.,0.]))<1.e-8
                assert np.array_equal(np.asarray(g['rotation']),np.eye(3))
                assert abs(world[1]-(-.65-stations[k][1][1]*(141 if k[0]=='F' else 132)))<1.e-5
                assert (k in g['contacts'])==(world[2]-floor<1.e-5)
            elif not name.startswith('turn'):
                shift=[(STATION_X-124.)*(1 if k[0]=='F' else -1)+stance_bias(name),(149.1-CONTACT_Y)*stations[k][1][1],0.]
                assert np.linalg.norm(foot+g['shift']-f['feet'][k]-f['shift']-shift)<1.e-5
            pt_error=max(pt_error,float(np.linalg.norm(delta)))
            height=max(height,float(abs(delta[2])))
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

# Turn-specific body transfer, preserving footfall timing and endpoint yaw.
# X bias, 2/rev X, Z bias, lateral travel, roll, pitch, 4/rev X, 2/rev Z.
def transfer(k,v):
    x0,dx,dz,dy,dr,dp,step,zosc=13.5,-1.,4.5,5.,1.55,.2,.5,.4
    out=[]
    for i,f in enumerate(v):
        t=i/(len(v)-1.)
        b=tanh(2.7*sin(4*pi*t))
        side=(-1 if k=='turnleft' else 1)*tanh(5.*sin(2*pi*t))
        sh=np.array(f['shift']);hd=f.get('yaw_deg',0.)
        # Reduce peak load on the front hip at the second support transfer.
        # The translation and its derivative vanish at each loop boundary.
        rear=2.5*(cos(2*pi*t)-1)
        delta=yaw(hd)@np.array([x0+rear+dx*b+step*sin(8*pi*t),dy*side,dz+zosc*b])
        stance={j:sh+f['feet'][j] for j in keys}
        g=frame(stance,sh+delta,pitch=f['pitch_deg']+dp,roll=f['roll_deg']-dr*side,heading=hd)
        assert g['contacts']==f['contacts']
        out.append(g)
    assert abs(out[-1]['yaw_deg']-out[0]['yaw_deg'])==5.
    return out

DYNAMIC=['gaitTrot','gaitPace','bound','gallop']

def footfall(seq):
    n=len(seq)-1
    feet=[set(f['contacts']) for f in seq[:-1]]
    result={}
    for event,j in [('touchdown',-1),('liftoff',1)]:
        result[event]=[dict(step=i,legs=sorted(c-feet[(i+j)%n]))
                       for i,c in enumerate(feet) if c-feet[(i+j)%n]]
        assert sorted(k for e in result[event] for k in e['legs'])==sorted(keys)
    result['countHistogram']={j:sum(len(c)==j for c in feet) for j in range(5)}
    result['maxLiftMm']=max(x[2]+f['shift'][2]-floor for f in seq for x in f['feet'].values())
    return result

def build(write=True):
    src=sets()
    paths=source('torque-paths.json')
    moves=source('routines.json')
    seq={k:compact(k,v) for k,v in src.items()}
    previous=source('gait-report.json')['motions']
    delta={}
    for k in paths:paths[k]=seq[k]
    for k in moves:moves[k]['frames']=seq[k]
    reports={}
    for k,v in seq.items():
        print(k,len(v),flush=True)
        ref=src[k]
        rec=check(k,v,ref)
        prev=previous[k]
        assert all(a['contacts']==b['contacts'] for a,b in zip(ref,v))
        assert all(abs(a.get('yaw_deg',0)-b.get('yaw_deg',0))<1e-7 for a,b in zip(ref,v))
        if not k.startswith('turn'):
            assert np.allclose([a['shift'] for a in ref],[b['shift'] for b in v],atol=1e-7,rtol=0)
        assert np.allclose(rec['travel_mm'],prev['travel_mm'],atol=1e-6,rtol=0)
        assert abs(rec['yaw_travel_deg']-prev['yaw_travel_deg'])<1e-6
        dq=np.array([[np.subtract(a['q'][leg],b['q'][leg]) for leg in keys] for a,b in zip(v,ref)])
        delta[k]=np.max(abs(dq),axis=(0,1)).tolist()
        dz=max(abs(a['feet'][leg][2]+a['shift'][2]-b['feet'][leg][2]-b['shift'][2]) for leg in keys for a,b in zip(v,ref))
        assert dz<1.e-6
        rec.update(priorTravelMm=prev['travel_mm'],priorSeconds=prev['seconds'],priorLiftDeviationMm=dz,priorAngleDeviationDeg=delta[k])
        if k in moves: rec.update(seconds=moves[k]['seconds'],cycles=moves[k]['cycles'])
        elif k=='sit':rec.update(seconds=6.,oneWaySeconds=6.*(len(v)-1)/(2*(len(v)-1)+16))
        else: rec.update(seconds=4.)
        assert rec['seconds']==prev['seconds'] and rec.get('cycles')==prev.get('cycles')
        if k in DYNAMIC or k in ('walk','crawl','gaitCrawl'):
            rec.update(footfall=footfall(v),dynamic=k in DYNAMIC)
            assert abs(rec['travel_mm'][0]-52.)<1e-6 and rec['seconds']==4.
        reports[k]=rec
    level=seq['levelWalk']=level_walk()
    rec=check('levelWalk',level,seq['walk'])
    rec.update(seconds=4.,cycles=1,footfall=footfall(level),dynamic=False,
               body=dict(roll_deg=0.,pitch_deg=0.,yaw_deg=0.,height_mm=-floor,
                         lateralLimit_mm=0.,forward_mm_s=13.,frontTrack_mm=282.,
                         rearTrack_mm=264.,trackCenterY_mm=-.65))
    assert [t['legs']for t in rec['footfall']['touchdown']]==[t['legs']for t in reports['walk']['footfall']['touchdown']]
    reports['levelWalk']=rec
    moves['levelWalk']=dict(seconds=4.,cycles=1,frames=level)
    if not write:return seq
    save('qFR.json',{k:[f['q']['FR'] for f in v] for k,v in seq.items()})
    poses={k:[f['q'] for f in v] for k,v in seq.items()}
    save('poses.json',poses)
    save('native/poses.json',poses)
    save('torque-paths.json',paths)
    save('routines.json',moves)
    save('gait-report.json',dict(footAdvance_mm={k:stance_bias(k) for k in PCB_TRIM},turnWeightTransfer=dict(peakRearMm=5.,lateralIncrementMm=2.,rollIncrementDeg=.65),
        reference='PA4-L-MG125-M',stationX_mm=STATION_X,contact_y_mm=-CONTACT_Y,rollPivot_y_mm=-PIVOT_Y,
        gaitIds=['gaitCrawl','walk','levelWalk',*DYNAMIC],dynamicIds=list(DYNAMIC),
        samples=sum(map(len,seq.values())),motions=reports,
        path_sha256={n:digest(D/'evidence'/n) for n in ['torque-paths.json','routines.json','poses.json','qFR.json']}))
if __name__=='__main__':build()
