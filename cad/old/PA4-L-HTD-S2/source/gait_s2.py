"""Scale the PA4-L support track and solve stationary world contacts with counter-roll.
Units are degrees, millimetres and seconds. Outputs remain relative to each body centre.
"""
from pathlib import Path
import json, math
from math import *
import numpy as np
from kin import N,P,Q,B,A,K0,LIMITS,rot
D=Path(__file__).resolve().parents[1]
keys=['FR','FL','RR','RL']
floor=-168.
radius=13.
stations={k:(np.array([124 if k[0]=='F' else -124,-18 if k[1]=='R' else 18,0]),np.array([1,1 if k[1]=='R' else -1,1])) for k in keys}
def source(name):return json.loads((D.parent/'B05-PA4-L'/'evidence'/name).read_text('utf-8-sig'))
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
        z0=-sqrt(y*y+z*z-131.1**2)
        r=atan2(y,-z)-atan2(-131.1,-z0)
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
def pulse(t,a,b,c,d):return ease((t-a)/(b-a))-ease((t-c)/(d-c))
def crawl(f):
    # Same 52 mm stride, timing, lift and order as PA4-L.
    shift=np.array(f['shift'])
    roll=-.8*degrees(atan2(shift[1],155.))
    stance={k:np.array(f['feet'][k])+shift+[0,10.*stations[k][1][1],0] for k in keys}
    return frame(stance,shift,roll=roll)
def run_walk():
    paths=source('torque-paths.json')
    paths['walk']=[crawl(f) for f in paths['walk']]
    save('torque-paths.json',paths)
    return paths['walk']
def gesture(name,t,narrow=9.,beta=.88,hand=1.8):
    h=pulse(t,0,.23,.77,1)
    s={k:xy(k,15)+[0,narrow*stations[k][1][1],0] for k in keys}
    if name in ['wave','scrape']:
        v=pulse(t,.13,.34,.69,.89)
        if name=='wave':
            beat=sin(2*pi*2.5*(t-.33))
            s['FR']+=np.array([(20+7*beat)*v,hand*v,(34+6*beat)*v])
            return frame(s,(-7*h,10*h,-4),pitch=-3*h,roll=-beta*degrees(atan2(10*h,151)))
        for i in range(2):
            a=(t-.14-i*.36)/.36
            if 0<=a<=1:
                s['FR']+=np.array([32*sin(2*pi*a)*sin(pi*a),hand,8+14*sin(2*pi*a)])*np.array([1,sin(pi*a)**2,sin(pi*a)**2])
                s['FR'][2]=floor+sin(pi*a)**2*(16+13*sin(2*pi*a))
        return frame(s,(-8*h,9*h,-4+4.*h),pitch=2*h,roll=-beta*degrees(atan2(9*h,151+4.*h)))
    raise KeyError(name)
def locomotion(name,t,step=14.,theta=5.,narrow=9.,dx=12.,dy=7.,beta=1.):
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
    dx=dx*math.tanh(3*sin(4*pi*t))
    dy=(-1 if name in ("left","turnleft") else 1)*dy*tanh(5*sin(2*pi*t))
    shift=yaw(turn*t)@np.array([dx,dy,-4.])+[0,lateral*t,0]
    return frame(s,shift,roll=-beta*degrees(atan2(dy,151.)),heading=turn*t)
def reverse(f):return dict(f,shift=[f['shift'][0]-52,*f['shift'][1:]])
def build(write=True):
    forward=run_walk() if write else [crawl(f) for f in source('torque-paths.json')['walk']]
    moves=source('routines.json')
    moves['back']['frames']=[reverse(f) for f in reversed(forward)]
    for name in ('left','right','turnleft','turnright'):
        moves[name]['frames']=[locomotion(name,i/96) for i in range(97)]
    for name in ('wave','scrape'):
        moves[name]['frames']=[gesture(name,i/96) for i in range(97)]
    for name,frames in [('walk',forward),*((name,moves[name]['frames']) for name in ('left','right','turnleft','turnright','back','wave','scrape'))]:
        angles=np.array([f['q'][k] for f in frames for k in keys])
        assert len(frames)==97 and np.all(angles.min(0)>=np.array(LIMITS)[:,0]) and np.all(angles.max(0)<=np.array(LIMITS)[:,1]), name
        assert np.allclose([frames[0]['q'][k] for k in keys],[frames[-1]['q'][k] for k in keys],atol=1e-6),name
        for a,b in zip(frames,frames[1:]):
            for k in set(a['contacts'])&set(b['contacts']):
                slip=np.array(a['feet'][k])+a['shift']-b['feet'][k]-b['shift']
                assert np.linalg.norm(slip)<1e-4, (name,k,slip)
    if write:save('routines.json',moves)
    return {**{k:v['frames'] for k,v in moves.items()},'walk':forward}
if __name__=='__main__':build()
