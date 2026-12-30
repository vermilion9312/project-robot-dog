"""B05-PA4-S. Solve spatial foot trajectories on the original five-bar linkage.
All distances in mm, local angles in degrees. No motor outputs."""
import math,json,sys
from functools import lru_cache
import numpy as np
from paths import D,keys,stations,floor,radius,tip,point,rot,LIMITS
from kin import N,P,Q,B,A,K0
from math import pi,cos,sin,sqrt,atan2,radians,degrees,hypot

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
    return np.array([o[0]+x,-96.1*s[1],floor])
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
        y+=76.
        z0=-sqrt(y*y+z*z-20.1**2)
        r=atan2(y,-z)-atan2(-20.1,-z0)
        nz=dz[1]*cos(r)+dz[2]*sin(r)
        h=radius*sqrt(1-nz*nz)+(7 if nz>=0 else 6.4)*abs(nz)
    ankle=(x,z0)
    knee=circle(ankle,hypot(*N),hypot(32,41),-1)
    hip=angle(N,knee)
    phi=angle((32,-41),sub(ankle,knee))
    q=add(knee,apply(sub(Q,N),phi))
    p=circle(q,hypot(*P),hypot(*N),-1)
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
def gesture(name,t):
    u=2*pi*t
    w=sin(pi*t)**2
    h=pulse(t,0,.23,.77,1)
    s={k:xy(k,-5) for k in keys}
    if name=='bow':
        v=pulse(t,.04,.39,.64,.98)
        return frame(s,(6*v,0,1-5*v),pitch=3.7*v)
    if name=='pushup':
        v=sin(u)**2
        return frame(s,(2*v,0,2-10*v),pitch=1.6*v)
    if name=='look':
        v=h*sin(u)
        return frame(s,(0,0,-2+2*h),pitch=-2*h+1.4*h*cos(3*u),heading=3.6*v)
    if name=='sway':
        v=h*sin(2*u)
        return frame(s,(0,13.5*v,-1-2*v*v),roll=-3.3*v)
    if name=='orbit':
        y=h*sin(2*u)
        z=h*cos(2*u)
        return frame(s,(2*z,4.6*y,-3+5*z),pitch=2.7*z,heading=-1.4*y)
    if name=='dance':
        a=h*math.sin(3*u)
        b=h*math.cos(3*u)
        return frame(s,(2*b,10*a,0-4*h*(1-math.cos(6*u))/2),pitch=2.2*b,roll=-2.6*a,heading=1.4*b)
    if name in ['wave','scrape']:
        v=pulse(t,.13,.34,.69,.89)
        if name=='wave':
            beat=sin(2*pi*2.5*(t-.33))
            s['FR']+=np.array([(6+3*beat)*v,8*v,(10+2*beat)*v])
            return frame(s,(-4*h,8*h,3.),pitch=-1.8*h)
        for i in range(2):
            a=(t-.14-i*.36)/.36
            if 0<=a<=1:
                s['FR']+=np.array([10*sin(2*pi*a)*sin(pi*a),4,8+14*sin(2*pi*a)])*np.array([1,sin(pi*a)**2,sin(pi*a)**2])
                s['FR'][2]=floor+sin(pi*a)**2*(7+3*sin(2*pi*a))
        return frame(s,(-5*h,8*h,1+3*h),pitch=1.3*h)
    raise KeyError(name)
def locomotion(name,t):
    # Each foot has a stationary support point fixed halfway between swings.
    # Lateral and turning steps transfer weight fore/aft between supports.
    lateral=16 if name=='left' else -16 if name=='right' else 0
    turn=5 if name=='turnleft' else -5 if name=='turnright' else 0
    duty=.1875
    def anchor(k,when):return yaw(turn*when)@xy(k,-5)+[0,lateral*when,0]
    s={}
    order=['RL','FL','RR','FR'] if name in ('left','turnleft') else ['RR','FR','RL','FL']
    for i,k in enumerate(order):
        origin=(i+.5)/4-duty/2
        a=(t-origin)%1
        start=t-a+(.5*duty-.5)
        target=anchor(k,start)
        s[k]=target+(anchor(k,start+1)-target)*ease(a/duty)
        s[k][2]+=7*sin(pi*min(1,a/duty))**2
    dx=8*math.tanh(3*sin(4*pi*t))
    shift=yaw(turn*t)@np.array([dx,0.,3.])+[0,lateral*t,0]
    return frame(s,shift,heading=turn*t)
def reverse(t):
    # The previously checked forward crawl runs in the opposite contact order.
    f=back_frames[round(t*96)]
    return dict(f,rotation=np.eye(3).tolist(),yaw_deg=0.,shift=[f['shift'][0]-back_frames[0]['shift'][0],*f['shift'][1:]])
back_frames=list(reversed(json.loads((D/'evidence/torque-paths.json').read_text('utf8'))['walk']))
# Number of samples per cycle, duration per cycle and number of cycles
plans={'wave':(96,4,1),'bow':(80,3.5,1),'scrape':(96,4,1),'look':(96,4.5,1),'pushup':(96,4,1),'sway':(96,4,1),'orbit':(96,5,1),'dance':(144,6,1),
       'back':(96,9.6,3),'left':(96,3.8,3),'right':(96,3.8,3),'turnleft':(96,3.8,5),'turnright':(96,3.8,5)}
def cycle(name,t):
    if name=='back':return reverse(t)
    if plans[name][-1]>1:return locomotion(name,t)
    return gesture(name,t)
def check(name,frames):
    a=np.array([list(f['q'].values()) for f in frames])
    print(name,'min',a.min((0,1)).round(2),'max',a.max((0,1)).round(2),flush=True)
    err=[]
    for f in frames:
        for k,q in f['q'].items():
            origin,s=stations[k];R=np.array(f['rotation'])
            r=radians(q[0]);nz=R[2,1]*s[1]*cos(r)+R[2,2]*sin(r)
            actual=R@(origin+point(q)*s)-[0,0,13*sqrt(1-nz*nz)+(7 if nz>=0 else 6.4)*abs(nz)]
            err.append(np.linalg.norm(actual-f['feet'][k]))
    assert max(err)<1e-5,(name,max(err))
    for i,(low,high) in enumerate(LIMITS):
        assert a[:,:,i].min()>=low-1e-6 and a[:,:,i].max()<=high+1e-6,(name,i)
def main():
    obj={}
    for name,(n,duration,count) in plans.items():
        frames=[cycle(name,i/n) for i in range(n+1)]
        if '--probe' in sys.argv:
            try: check(name,frames)
            except Exception as e: print('Failed',e)
        else:check(name,frames)
        obj[name]=dict(seconds=duration,cycles=count,frames=frames)
    if '--probe' not in sys.argv:(D/'evidence'/'routines.json').write_text(json.dumps(obj,separators=(',',':'),allow_nan=False),'utf8')
if __name__=='__main__':main()
