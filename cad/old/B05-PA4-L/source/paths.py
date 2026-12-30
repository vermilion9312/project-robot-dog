"""Solve a four-beat crawl in world coordinates and a fixed-foot seated pose."""
from kin import *
from scipy.optimize import brentq,root
from delivery import stations
WHEELBASE=float(stations['FR'][0][0]-stations['RR'][0][0])
keys=['FR','FL','RR','RL']
tip=np.array([50.,-131.1,-155.])
floor=-168.
radius=13.
stride=52.
def point(q):return move(fk(q)['Shin'],tip)
def localfoot(q):
    # Support line of the 14 mm wide cylindrical TPU pad, in sagittal section.
    r=radians(q[0])
    return point(q)-[0,0,13*cos(r)+(7. if r>=0 else 6.4)*abs(sin(r))]
def xyz(k,q):
    o,s=stations[k]
    return o+point(q)*s
def sit(t):
    u=t*t*(3-2*t)
    # At wheelbase 248, 42 degrees leaves 0.019 mm rear-shin clearance.
    front=[0,5*u,38*u]
    f=point(front)
    def rear(h):return [0,float(h),-4.5*u]
    def span(h):
        a=f-point(rear(h))+[WHEELBASE,0,0]
        return np.linalg.norm(a)-WHEELBASE
    h=brentq(span,-7,38)
    p=rear(h)
    pitch=degrees(atan2(f[2]-point(p)[2],WHEELBASE+f[0]-point(p)[0]))
    rr=rot(pitch)
    q={k:(front if k[0]=='F' else p) for k in keys}
    feet={k:(rr@xyz(k,x)-[0,0,radius]).tolist() for k,x in q.items()}
    shift=xyz('FR',[0,0,0])-[0,0,radius]-feet['FR']
    for k in keys:
        assert np.allclose(shift+feet[k],xyz(k,[0,0,0])-[0,0,13],atol=1e-6)
    return dict(q=q,pitch_deg=pitch,roll_deg=0,contacts=keys,feet=feet,shift=shift.tolist())
def ik(x,y,z):
    # Angles are solved at the sole center with a vertical correction for roll.
    def fun(q):return localfoot(q)-[x,y,z]
    guess=[(y+131.1)*.4,15-.41*(x-15),17-.57*(x-15)]
    sol=root(fun,guess)
    assert np.max(abs(sol.fun))<1.e-5,(x,y,z,sol)
    return sol.x.tolist()
def walk(t):
    duty=.18
    shift=np.array([t*stride,12*math.tanh(5*math.sin(2*pi*t))/math.tanh(5),-2.])
    q={};feet={};contacts=[]
    for i,k in enumerate(['RR','FR','RL','FL']):
        # Time zero is the all-feet-down transition. Support feet stay fixed
        # in world X/Y. One leg swings at a time through a smooth toe arc.
        phase=(t-(i+.5)/4+.5*duty)%1
        a=min(1.,phase/duty)
        x=9+stride*(-(1-duty)/2-phase+a*a*a*(10-15*a+6*a*a))
        lift=16*math.sin(pi*a)**2
        if lift<1.e-6:contacts.append(k)
        o,s=stations[k]
        ang=ik(x,-131.1-shift[1]*s[1],floor+lift-shift[2])
        q[k]=ang
        feet[k]=(o+s*localfoot(ang)).tolist()
    return dict(q=q,contacts=contacts,pitch_deg=0,roll_deg=0,shift=shift.tolist(),feet=feet)
def solve():
    paths=dict(sit=[sit(i/64) for i in range(65)],walk=[walk(i/96) for i in range(97)])
    for name,frames in paths.items():
        a=np.array([q for f in frames for q in f['q'].values()])
        for j,(lo,hi) in enumerate(LIMITS):
            assert a[:,j].min()>=lo-1e-5 and a[:,j].max()<=hi+1e-5,(name,j,a.min(0),a.max(0))
        error=[]
        for f,g in zip(frames,frames[1:]):
            for k in set(f['contacts'])&set(g['contacts']):
                error.append(np.linalg.norm((np.array(f['feet'][k])+f['shift'])-(np.array(g['feet'][k])+g['shift'])))
        assert max(error)<.0001
        print(name,a.min(0),a.max(0),'max support point displacement',max(error),flush=True)
    print(paths['sit'][-1],flush=True)
    dump('evidence/torque-paths.json',paths)
    return paths
if __name__=='__main__':solve()
