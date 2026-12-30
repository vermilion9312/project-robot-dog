"""Re-solve the S2 world foot paths about the MG996R roll pivots and full-width foot line.
Distances in mm, angles in degrees.  S2 cadence, yaw, reach and lift are preserved.
"""
from pathlib import Path
import json, math, hashlib
from math import *
import numpy as np
from kin import N,P,Q,B,A,K0,LIMITS,rot,fk
D=Path(__file__).resolve().parents[2]
BASE=D.parent/'PA4-L-HTD-S2'/'evidence'
TOE_Y=59.1
TOE_SHIFT=0
LATERAL={'left','right','turnleft','turnright'}
WEIGHT_SHIFT=11.
TURN_DX=10.
EASE=1.25
LEAN=1.
keys=['FR','FL','RR','RL']
floor=-168.
radius=13.
stations={k:(np.array([124 if k[0]=='F' else -124,-90 if k[1]=='R' else 90,0]),np.array([1,1 if k[1]=='R' else -1,1])) for k in keys}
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
    return np.array([o[0]+x,-149.1*s[1],floor])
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
    center=R@(x0+s*(tr@np.array([50.,-131.1,-155.,1.])))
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
        assert g['contacts']==f['contacts'],(name,g['contacts'],f['contacts'])
        assert abs(g.get('yaw_deg',0)-f.get('yaw_deg',0))<1.e-8
        for k in keys:
            foot=unpack(g,k)
            delta=foot+g['shift']-f['feet'][k]-f['shift']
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

def sequence(ref,drop=26.,bias=9.,narrow=3.,lift=8.,scale=1.05,tilt=1.26,pitch=0.,stride=5.5,extra=.48,tip=0.):
    seq=[]
    for f in ref:
        old=np.array(f['shift'])
        a=old[0]*4*pi/52.
        bend=tanh(2.5*sin(a))
        dy=scale+max(0,bend)*extra
        shift=np.array([old[0]+stride*bend,old[1]*dy,-drop])
        goal={}
        for k in keys:
            pp=old+f['feet'][k]
            pp[0]+=bias
            pp[1]+=(narrow-10.)*stations[k][1][1]
            pp[2]=floor+(pp[2]-floor)*lift/16
            goal[k]=pp
        g=frame(goal,shift,pitch=pitch+tip*bend,roll=(tilt+max(0,bend)*extra)*f['roll_deg'])
        seq.append(g)
    return seq


# Body transfer in mm and degrees while the original world foot anchors,
# cadence, stride, lift and turning radius stay unchanged.
# X bias, 2/rev X, Z bias, lateral travel, roll, pitch, 4/rev X, 2/rev Z.
TRANSFER={
 'walk':(8.,.7,-1.,5.,2.1,1.4,0.,-.9),
 'crawl':(12.,1.,4.,4.,1.4,2.7,2.,-1.5),
 'left':(13.,0.,5.,2.,.4,0.,0.,.7),
 'turnleft':(13.5,-1.,4.5,3.,.9,.2,.5,.4)}
def transfer(k,v):
    n={'back':'walk','right':'left','turnright':'turnleft'}.get(k,k)
    if n not in TRANSFER:return v
    x0,dx,dz,dy,dr,dp,step,zosc=TRANSFER[n]
    out=[]
    for i,f in enumerate(v):
        t=i/(len(v)-1.)
        if k=='back':t=1.-t
        b=tanh(2.7*sin(4*pi*t))
        side=(-1 if k in ('left','turnleft') else 1)*tanh(5.*sin(2*pi*t))
        sh=np.array(f['shift']);hd=f.get('yaw_deg',0.)
        delta=yaw(hd)@np.array([x0+dx*b+step*sin(8*pi*t),dy*side,dz+zosc*b])
        stance={j:sh+f['feet'][j] for j in keys}
        g=frame(stance,sh+delta,pitch=f['pitch_deg']+dp,roll=f['roll_deg']-dr*side,heading=hd)
        assert g['contacts']==f['contacts']
        out.append(g)
    assert np.linalg.norm(np.subtract(out[-1]['shift'],out[0]['shift'])-np.subtract(v[-1]['shift'],v[0]['shift']))<1e-6 or k.startswith('turn')
    return out

def crawl_step(walk,low):
    """Same 52 mm foot placement as the old paths, with more four-foot dwell."""
    def mix(a,b):return .55*np.asarray(a)+.45*np.asarray(b)
    out=[]
    for i,(a,b) in enumerate(zip(walk,low)):
        feet={}
        for j,k in enumerate(['RR','FR','RL','FL']):
            u=min(1.,max(0.,(i-24*j-6)/12.))
            p=mix(np.add(walk[0]['feet'][k],walk[0]['shift']),
                  np.add(low[0]['feet'][k],low[0]['shift']))
            feet[k]=p+[52.*ease(u),0.,10.*sin(pi*u)**2]
        out.append(frame(feet,*(mix(a[tag],b[tag]) for tag in ('shift','pitch_deg','roll_deg'))))
    return out

# Touchdown offsets in a 96-interval period, swing duration, pad clearance.
# Gallop uses separate right/left contacts for both pairs (left lead).
DYNAMIC={
    'gaitTrot':({'FR':0,'RL':0,'FL':48,'RR':48},40,16.),
    'gaitPace':({'FR':0,'RR':0,'FL':48,'RL':48},40,16.),
    'bound':({'RR':0,'RL':0,'FR':48,'FL':48},52,18.),
    'gallop':({'RR':0,'RL':8,'FR':42,'FL':50},56,18.)}

def stride(name,i):
    timing,swing,lift=DYNAMIC[name]
    t=i/96.
    stance=96-swing
    ground={}
    for k,at in timing.items():
        age=(i-at)%96
        u=max(0.,(age-stance)/swing)
        x=15.5+52.*((i-age+.5*stance)/96.+ease(u))
        ground[k]=xy(k,x)+[0.,8.*stations[k][1][1],lift*sin(pi*u)**2]
    # Body motion supplies the visible beat. At 13 mm/s this is a supported
    # kinematic demonstration, not a ballistic trajectory for a free body.
    side=sin(2*pi*t) if name=='gaitPace' else 0.
    pitch=1.4
    if name in ('bound','gallop'):pitch-=1.6*sin(2*pi*t)
    return frame(ground,(8.+52.*t,-8.*side,-6.+2.*cos(4*pi*t)),pitch,2.6*side)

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
    seq={k:transform(k,v,-1 if k in ('left','right') else 0) for k,v in src.items()}
    seq['crawl']=sequence(seq['walk'],tilt=.90,extra=.1,stride=8.5)
    moves['crawl']=dict(seconds=4.,cycles=1,frames=seq['crawl'])
    fr=json.loads((D.parent/'PA4-L-MG125-FR/evidence/poses.json').read_text('utf-8-sig'))
    delta={k:float(np.max(abs(np.array([f['q']['FR'] for f in seq[k]])-v))) for k,v in fr.items() if k in seq}
    print('leg reference deviations in degrees',delta)
    assert max(delta.values())<1e-5
    ref=seq
    seq={k:transfer(k,v) for k,v in ref.items()}
    added={'gaitCrawl':crawl_step(seq['walk'],seq['crawl']),
           **{name:[stride(name,i) for i in range(97)] for name in DYNAMIC}}
    for name,frames in added.items():
        moves[name]=dict(seconds=4.,cycles=1,frames=frames)
        seq[name]=ref[name]=frames
    for k in paths:paths[k]=seq[k]
    for k in moves:moves[k]['frames']=seq[k]
    reports={}
    for k,v in seq.items():
        print(k,len(v),flush=True)
        rec=check(k,v,ref[k])
        if k in moves: rec.update(seconds=moves[k]['seconds'],cycles=moves[k]['cycles'])
        elif k=='sit':rec.update(seconds=6.,oneWaySeconds=6.*(len(v)-1)/(2*(len(v)-1)+16))
        else: rec.update(seconds=4.)
        if k in added or k in ('walk','crawl'):
            rec.update(footfall=footfall(v),dynamic=k in DYNAMIC)
            assert abs(rec['travel_mm'][0]-52.)<1e-6 and rec['seconds']==4.
        reports[k]=rec
    if not write:return seq
    save('poses.json',{k:[f['q'] for f in v] for k,v in seq.items()})
    save('torque-paths.json',paths)
    save('routines.json',moves)
    save('gait-report.json',dict(priorToBalanceLegReferenceDeg=delta,transfer=TRANSFER,contact_y_mm=-149.1,rollPivot_y_mm=-90.,
        gaitIds=['gaitCrawl','walk',*DYNAMIC],dynamicIds=list(DYNAMIC),
        samples=sum(map(len,seq.values())),motions=reports,
        path_sha256={n:digest(D/'evidence'/n) for n in ['torque-paths.json','routines.json','poses.json']}))
if __name__=='__main__':build()
