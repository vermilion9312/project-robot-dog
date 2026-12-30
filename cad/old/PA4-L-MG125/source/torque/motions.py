from load_math import *
def local(f):
    # Undo free yaw for the gravity model, rotating feet with the body.
    r=np.array(f.get('rotation',rot(f.get('pitch_deg',0))@rot(f.get('roll_deg',0),True)))
    assert np.max(np.abs(r@r.T-np.eye(3)))<2e-6
    pit=math.degrees(math.atan2(-r[2,0],math.hypot(*r[2,1:])))
    roll=math.degrees(math.atan2(r[2,1],r[2,2]))
    U=(rot(pit)@rot(roll,True))@r.T
    assert np.max(np.abs(U[2]-[0.,0.,1.]))<2e-6
    return dict(q=f['q'],contacts=list(f['contacts']),feet={k:U@p for k,p in f['feet'].items()},pitch_deg=pit,roll_deg=roll)

def track(t):
    return sample(max(0,min(1,t))*32)
def angles(mode,t,key):
    seq=['FR','RL','FL','RR']
    if mode=='cycle':return track(t*4-seq.index(key))
    if mode=='trot':return track(t*2-(0 if key in ('FR','RL') else 1))
    if mode=='pace':return track(t*2-(0 if key[1]=='R' else 1))
    if mode=='front':return track(t*2-(0 if key=='FR' else 1)) if key[0]=='F' else [0]*3
    if mode=='single':return track(t) if key=='FR' else [0]*3
    if mode=='lift':return track(t)
    z=math.sin(math.pi*t)**2
    if mode=='squat':return [0,10*z,-21*z]
    if mode=='trim':return [5*z,12*z,8*z]
    q=[0.,0.,0.]
    if key=='FR' and mode!='manual':
        i=['roll','hip','knee'].index(mode)
        q[i]=[5,10,-18][i]*math.sin(2*math.pi*t)*(1 if t<=.5 else [1,.5,.33][i])
    return q
def four(q):
    # All four feet in the same angular position, with a level chassis.
    P=fk(q)['Shin']
    point=P@np.array([50.,-131.1,-155.,1.])
    return dict(q={k:q for k in KEYS},contacts=KEYS,
        feet={k:d+point*side-[0,0,13.] for k,(d,side) in stations.items()})
def inputs():
    source={**{k:x['frames'] for k,x in read(OUT/'routines.json').items()},
        **read(OUT/'torque-paths.json')}
    for k,v in source.items():yield k,False,[local(f) for f in v]
    for k in ['trot','cycle','pace','front','lift','squat','trim','single','roll','hip','knee','manual']:
        n=128 if k=='cycle' else 1 if k=='manual' else 64
        rows=[]
        for i in range(n+1):
            q={a:angles(k,i/n,a) for a in KEYS}
            f=four(q['FR']) if k=='squat' else dict(q=q,contacts=[])
            rows.append(f)
        yield k,k!='squat',rows

def result(v,fixture):
    valid=fixture or v['balanced'] and v['ideal_spread_mm']<=1.
    t=v['fixture_Nm'] if fixture else v['torque_Nm'] if valid else None
    p=leg=axis=None
    if valid:
        idx=np.argmax(abs(t))
        p=float(abs(t.flat[idx]));leg=KEYS[idx//3];axis=AXIS[idx%3]
    return dict(hkLength=v['hkLength'],hkForce=v['hkForce'],hkH=v['hkH'],hkK=v['hkK'],peak=p,gap=LIMIT-p if valid else None,leg=leg,axis=axis,support=v['support_margin_mm'],contacts=v['contacts'],torque=t.flatten() if valid else None,
                assist=v['assist'],forceN=v['forceN'],springLength=v['springLength'],momentArm=v['momentArm'],
                cg=v['cg_mm'],gravityR=v['gravity_Nm'][:,0],Rangle=v['Rangle'],
                forces=v.get('forces_N'),spread=v['mesh_spread_mm'],best=v.get('best_possible_peak_Nm'),worst=v.get('extreme_load_peak_Nm'))
def summarize(rs,fixture):
    ok=[i for i,r in enumerate(rs) if r['peak'] is not None]
    at=max(ok,key=lambda i:rs[i]['peak'],default=None)
    best=rs[at] if at is not None else {}
    return dict(gap=best.get('gap'),peak=best.get('peak'),at=at,leg=best.get('leg'),axis=best.get('axis'),
      
      minSupport=min((r['support'] for r in rs if r['support'] is not None),default=None),
      invalid=len(rs)-len(ok),count=len(rs),fixture=fixture,
      axisPeaks=np.max([abs(rs[i]['torque']).reshape(4,3) for i in ok],axis=(0,1)) if ok else None,
      worst=max((r['worst'] or r['peak'] for r in rs if r['peak'] is not None),default=None),
      maxSpread=max((r['spread'] for r in rs if r['spread'] is not None),default=None))
