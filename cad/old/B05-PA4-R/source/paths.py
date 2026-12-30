"""PA4-S 4-beat, 3-contact crawl with rolling correction on a r=13 tread."""
from kin import *
from scipy.optimize import brentq,root
from delivery import stations
WHEELBASE=float(stations['FR'][0][0]-stations['RR'][0][0])
keys=['FR','FL','RR','RL']
tip=np.array([0.,-96.1,-112.])
floor=-125.
radius=13.
stride=20.
cycle=9.6
amp=13.
bias=-10.
width=96.1
raise_z=8.5
height=8.
surge=4.5
def point(q):return move(fk(q)['Shin'],tip)
def localfoot(q):
    r=radians(q[0])
    return point(q)-[0,0,13*cos(r)+(7. if r>=0 else 6.4)*abs(sin(r))]
def xyz(k,q):
    o,s=stations[k]
    return o+point(q)*s
def sit(t):
    u=t*t*(3-2*t)
    front=[0,-6*u,24*u]
    f=point(front)
    def rear(h):return [0,float(h),-17*u]
    pf=radians(solution(front)[1])
    pr=radians(solution(rear(0))[1])
    span0=WHEELBASE+radius*(pf-pr)
    def span(h):
        a=f-point(rear(h))+[WHEELBASE,0,0]
        return np.linalg.norm(a)-span0
    h=brentq(span,-17,38)
    p=rear(h)
    pitch=degrees(atan2(f[2]-point(p)[2],WHEELBASE+f[0]-point(p)[0]))
    rr=rot(pitch)
    q={k:(front if k[0]=='F' else p) for k in keys}
    feet={k:(rr@xyz(k,x)-[0,0,radius]).tolist() for k,x in q.items()}
    shift=xyz('FR',[0,0,0])-[0,0,radius]-feet['FR']+[radius*(pf+radians(pitch)),0,0]
    return dict(q=q,pitch_deg=pitch,roll_deg=0.,contacts=keys,feet=feet,shift=shift.tolist())
def ik(x,y,z):
    # x,y are virtual rolling coordinates. Cancel horizontal velocity
    # of the material point at the bottom by translating the pad centre.
    # Abduction tilts the cylinder, so use the lower edge of the tread.
    delta=tip[1]-ROLL[1]
    edge=7. if y>=tip[1] else -6.4
    sy=y-ROLL[1]-edge
    z0=-sqrt(sy*sy+z*z-(delta-edge)**2)
    r=atan2(sy,-z)-atan2(delta-edge,-z0)
    def angle_error(phi):
        stage=x+radius*phi-32*cos(phi)+41*sin(phi)
        vertical=z0+radius+32*sin(phi)+41*cos(phi)
        return stage**2+vertical**2-LINK**2
    phi=brentq(angle_error,-.36,.68)
    thigh=np.array([x+radius*phi-32*cos(phi)+41*sin(phi),0,z0+radius+32*sin(phi)+41*cos(phi)])
    h=theta(pt(N),thigh)
    b=rot(degrees(phi))@pt(B)-pt(K0)
    d=np.linalg.norm(b)
    mid=atan2(b[0],b[2])
    da=math.acos((d*d+17*17-norm(vec(A,B))**2)/(2*d*17))
    k=degrees(mid+da)
    return [float(degrees(r)),float(h),float(k)]
def smooth(t):
    t=min(1.,max(0.,t))
    return t*t*t*(10+t*(-15+6*t))
order=['RR','FR','RL','FL']
def walk(t):
    u=(4*t)%4
    i=int(u);v=u-i
    sign=1 if i<2 else -1
    lateral=sign*amp*(2*smooth((v+.25)/.5)-1 if i%2==0 else 1-2*smooth((v-.75)/.5))
    lead=(-1)**i*surge*(2*smooth((v+.25)/.5)-1 if v<.5 else 1-2*smooth((v-.75)/.5))
    shift=np.array([t*stride+lead,lateral,raise_z])
    q={};feet={};contacts=[]
    ref={}
    for j,k in enumerate(order):
        phase=(u-j-.25)%4
        a=min(1.,phase/.5)
        x=bias-lead+stride*(smooth(a)-phase/4-.4375)
        lift=height*64*a**3*(1-a)**3
        if lift<1.e-7:contacts.append(k)
        o,s=stations[k]
        target=np.array([x,-width-shift[1]*s[1],floor+lift-shift[2]])
        ang=ik(*target)
        q[k]=ang
        feet[k]=(o+s*localfoot(ang)).tolist()
        ref[k]=(o+s*target).tolist()
    # Time through the transfer from the preceding airborne foot to
    # the next one. Used only as an explicit normal-load hypothesis.
    z=(u-.75)%4
    before=int(z)
    return dict(q=q,contacts=contacts,pitch_deg=0.,roll_deg=0.,shift=shift.tolist(),feet=feet,
        reference_mm=ref,transfer=[order[before],order[(before+1)%4],smooth((z-before)*2)])
def solve():
    paths=dict(sit=[sit(i/64) for i in range(65)],walk=[walk(i/96) for i in range(97)])
    for name,frames in paths.items():
        a=np.array([q for f in frames for q in f['q'].values()])
        for j,(lo,hi) in enumerate(LIMITS):
            assert a[:,j].min()>=lo-1e-5 and a[:,j].max()<=hi+1e-5,(name,j,a.min(0),a.max(0))
        error=[]
        for f,g in zip(frames,frames[1:]):
            for k in set(f['contacts'])&set(g['contacts']):
                def world(row):
                    if name=='walk':return np.array(row['reference_mm'][k])+row['shift']
                    return np.array(row['feet'][k])+row['shift']-[radius*radians(solution(row['q'][k])[1]+row['pitch_deg']),0,0]
                error.append(np.linalg.norm(world(f)-world(g)))
        assert max(error)<.0001
        print(name,a.min(0),a.max(0),'max rolling coordinate displacement',max(error),flush=True)
    dump('evidence/torque-paths.json',paths)
    return paths
if __name__=='__main__':solve()
