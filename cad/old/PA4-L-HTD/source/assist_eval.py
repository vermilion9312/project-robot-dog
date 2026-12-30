"""Benchmarks a passive HAA spring against the released, unmodified PA4-L-HTD paths.
Usage: python -B source/assist_eval.py  (NumPy; requires sibling B05-PA4-L).
No CAD or input changes. Writes only evidence/assist-eval.json.

Checks signs by reconstructing both planar loops in complex coordinates and
differentiating their length constraints analytically. No kin.fk, load_math.pose,
equilibrium, or numerical-derivative routines are called. Angles use the original
local convention on each leg, so mirror physical spring hands across the body.
"""
from pathlib import Path
import math, json, hashlib, sys, mmap
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence'
OLD=ROOT.parent/'B05-PA4-L'/'evidence'
G=9.80665
LIM=0.30*45*G/100
ORDER=('FR','FL','RR','RL')
OFF=np.array([[124.,-18.,0.],[124.,18.,0.],[-124.,-18.,0.],[-124.,18.,0.]])
MIR=np.array([[1,1,1],[1,-1,1],[1,1,1],[1,-1,1]])
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def encode(t):
    if isinstance(t,np.ndarray):return t.tolist()
    if isinstance(t,(np.integer,np.floating,np.bool_)):return t.item()
    raise TypeError(type(t))
def rms(a):return np.sqrt(np.mean(a**2))
def ab(a):return np.max(np.abs(a))
def dot(a,b):return (a.conjugate()*b).real
def cross(a,b):return (a.conjugate()*b).imag
def mv(a,b):return np.einsum('...ij,...j->...i',a,b)
def RyRx(pitch,roll):
    p,r=map(math.radians,(pitch,roll))
    s,c=math.sin,math.cos
    return [[c(p),s(p)*s(r),s(p)*c(r)],[0,c(r),-s(r)],[-s(p),c(p)*s(r),c(p)*c(r)]]
def body_data(d):
    native=read(OUT/'full-native.json')
    info=read(OUT/'loads-mass.json')
    assert d['source']==info['source']
    for k,v in [('rearUnit','rear-unit'),('rear','rear'),('mesh','mesh'),('unit','unit'),('meta','meta')]:
        assert d['source'][k]==sha(OUT/(v+'.json'))
    seen=set();de=0.;wt=0.
    for row in info['parts']:
        isbody=row['group']=='Chassis'
        for i,k in enumerate(ORDER[:1] if isbody else ORDER):
            wt+=row['g']
            name=row['id'] if isbody else k+'_'+row['id']
            if name in ('loom','adhesives'):continue
            v=native[name];assert v['closed']
            assert name not in seen;seen.add(name)
            de=max(de,abs(v['volume']-row['volume_mm3']))
            center=np.array(row['center_mm'])
            if not isbody:center=center*MIR[i]+OFF[i]
            assert np.all(center>=np.array(v['box']['min'])-.01) and np.all(center<=np.array(v['box']['max'])+.01)
    assert native.keys()==seen and de<.012 and abs(wt/1000-d['kg'])<1e-10
    return info,dict(bodies=len(seen),maxCADVolumeDeltaMm3=de,massG=wt)
def mass(info,scale=0,added=0):
    groups={}
    for row in info['parts']:
        dt=.2 if row['category'] in ('pla','tpu') else .4 if row['category']=='electric' else 0.
        v=groups.setdefault(row['group'],np.zeros(4))
        v+=np.r_[row['center_mm'],1.]*row['g']*(1+dt*scale)/1000.
    # Bracket/assist masses on axis at each of four shoulder stations.
    groups['Base'][3]+=added/1000.
    return groups
def samples(d):
    from loads import angles
    # Use raw world-frame targets and rotations, including yaw.
    paths={**{k:v['frames'] for k,v in read(OLD/'routines.json').items()},**read(OLD/'torque-paths.json')}
    track={}
    Q=[];U=[];mask=[];feet=[];old=[];forces=[];fx=[]
    for k,v in d['modes'].items():
        n=v['count']
        if k in paths:assert n==len(paths[k])
        track[k]=slice(len(Q),len(Q)+n)
        for i,frame in enumerate(v['frames']):
            f=paths[k][i] if k in paths else {}
            q=f['q'] if f else {key:angles(k,i/(n-1),key) for key in ORDER}
            Q.append([q[key] for key in ORDER])
            U.append(f.get('rotation',RyRx(f.get('pitch_deg',0),f.get('roll_deg',0))))
            fx.append(v['fixture'])
            contacts=f['contacts'] if f else [] if v['fixture'] else ORDER
            assert set(contacts)==set(frame['contacts'])
            mask.append([key in contacts for key in ORDER])
            feet.append([f['feet'][key] for key in ORDER] if f else np.zeros((4,3)))
            old.append(np.reshape(frame['torque'],(4,3)))
            forces.append(frame['forces'] if frame['forces'] is not None else [0]*4)
    return track,*(np.array(x) for x in (Q,U,mask,feet,old,forces,fx))

class Mechanism:
    # X+iZ plane. Positive H and K turn clockwise when viewed in that plane.
    def __init__(self,Q,U,foot0,track):
        self.Q=Q;self.U=U
        self.station=mv(U[:,None],OFF)
        self.local=U[:,None,:,:]*MIR[None,:,None,:]
        self.up=self.local[:,:,2,:]
        r,h,k=np.radians(Q).transpose(2,0,1)
        c,s=np.cos(r),np.sin(r);self.c=c;self.s=s
        # In leg coordinates before HAA rotation, world height = u·(x,y,z).
        self.ux=self.up[:,:,0]
        self.uy=self.up[:,:,1]*c+self.up[:,:,2]*s
        self.uz=self.up[:,:,2]*c-self.up[:,:,1]*s
        N0=-57-99j;K0=43;A0=43+17j;B0=17+26j;P0=-27+20j
        Q0=-78+1j*(20-math.sqrt(109**2-51**2))
        def circle(a,b,ra,rb):
            # Choose oriented triangle by the assembled neutral reference.
            d=b-a;u=np.abs(d)
            phi=np.arccos((u*u+ra*ra-rb*rb)/(2*u*ra))
            return a+ra*(d/u)*np.exp(1j*phi)
        N=N0*np.exp(-1j*h);A=K0+17j*np.exp(-1j*k)
        B=circle(0,A,abs(B0),abs(B0-A0))
        P=P0*B/B0
        D=circle(N,P,abs(Q0-N0),109.)
        assert ab(np.abs(B-A)-abs(B0-A0))<1e-9 and ab(np.abs(D-P)-109.)<1e-9
        # Analytic passive speeds for independent H and K inputs.
        dA=np.stack([np.zeros_like(A),-1j*(A-K0)])
        dN=np.stack([-1j*N,np.zeros_like(N)])
        wRock=dot(B-A,dA)/dot(B-A,1j*B)
        wCouple=cross(B-A,1j*B*wRock-dA)/np.abs(B-A)**2
        dP=1j*P*wRock
        wShin=dot(D-P,dP-dN)/dot(D-P,1j*(D-N))
        wLink=cross(D-P,dN+1j*(D-N)*wShin-dP)/109.**2
        self.link={
            'Hip':(0,0,1,0,0),
            'Thigh':(0,0,N/N0,0,np.array([-1.,0.])[:,None,None]),
            'Crank':(K0,K0,(A-K0)/(A0-K0),0,np.array([0.,-1.])[:,None,None]),
            'Rocker':(0,0,B/B0,0,wRock),
            'Coupler':(A0,A,(B-A)/(B0-A0),dA,wCouple),
            'Shin':(N0,N,(D-N)/(Q0-N0),dN,wShin),
            'Link':(P0,P,(D-P)/(Q0-P0),dP,wLink)
        }
        body,der=self.transform('Shin',[50.,-131.1,-155.,1.])
        center=mv(self.local,body)+self.station
        nominal=center.copy()
        # Previous planner uses the pad support height below the ankle but keeps
        # the prescribed lateral pressure center. Check mesh edge separately.
        nominal[:,:,2]-=13*np.sqrt(1-self.uy**2)+np.where(self.uy>=0,7.,6.4)*np.abs(self.uy)
        # A vertical change of contact point along the normal force line has no moment.
        select=np.array([bool(np.any(f)) for f in foot0])
        self.footError=ab(foot0[select]-nominal[select])
        self.feet=nominal
        self.feet[select]=foot0[select]
        self.der=der
        assert self.footError<1e-4,self.footError
    def transform(self,name,v):
        x,y,z,m=v
        if name=='Base':
            return np.broadcast_to(v[:3],self.Q.shape),np.zeros_like(self.Q)
        ref,origin,turn,vel,omega=self.link[name]
        rel=turn*((x+1j*z)-ref*m)
        p=rel+origin*m
        dp=vel*m+1j*omega*rel
        b=np.broadcast_to(p,self.ux.shape)
        world=np.stack([b.real,self.c*y-self.s*b.imag,self.s*y+self.c*b.imag],axis=-1)
        # R torque from (r × F)·ex instead of a numerical height difference.
        dR=self.uy*(-b.imag)+self.uz*y
        dHK=dp.real*self.ux+dp.imag*self.uz
        if dHK.ndim==2:dHK=np.stack([dHK,dHK])
        return world,np.stack([dR,dHK[0],dHK[1]],axis=-1)
    def self_load(self,masses):
        weight=sum(v[3]*(1 if n=='Chassis' else 4) for n,v in masses.items())
        cg=mv(self.U,masses['Chassis'][:3])
        grav=np.zeros_like(self.Q)
        for n,v in masses.items():
            if n=='Chassis':continue
            b,t=self.transform(n,v)
            cg+=(mv(self.local,b)+self.station*v[3]).sum(axis=1)
            grav+=G*t/1000.
        return weight,cg/weight,grav

    def rigid_contacts(self):
        # Lowest vertices of the actual CAD pad, including its lateral edge.
        with (OUT/'mesh.json').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as buf:
            key=buf.find(b'{"name":"P19_Sole"')
            assert key>0
            obj=json.JSONDecoder().raw_decode(buf[key:buf.find(b'{"name":"',key+2)].decode('utf8'))[0]
            vertices=np.unique(np.array(obj['positions']),axis=0)
        turn=self.link['Shin'][2]
        w=np.stack([self.ux*turn.real+self.uz*turn.imag,self.uy,
                    self.uz*turn.real-self.ux*turn.imag],axis=2).reshape(-1,3)
        p=np.empty_like(w)
        for i in range(0,len(w),100):
            z=w[i:i+100]@vertices.T
            which=(z<=z.min(axis=1,keepdims=True)+1e-5)
            p[i:i+len(z)]=(which@vertices)/which.sum(axis=1,keepdims=True)
        b,v=self.transform('Shin',list(p.reshape(self.Q.shape).transpose(2,0,1))+[1.])
        return mv(self.local,b)+self.station,v

def solve(masses,m,mask,fixture,rigid=None,extremes=False):
    weight,cg,grav=m.self_load(masses)
    feet,der=rigid if rigid is not None else (m.feet,m.der)
    contacts=mask.astype(float)
    M=np.stack([contacts,contacts*feet[:,:,0]/100.,contacts*feet[:,:,1]/100.],axis=1)
    load=np.column_stack([np.ones(len(cg)),cg[:,:2]/100.])*G*weight
    # Choose minimum squared contact reactions using the three normal equations.
    f=np.zeros(mask.shape)
    Mt=M.transpose(0,2,1)
    a=np.linalg.solve((M@Mt)[~fixture],load[~fixture,:,None])
    f[~fixture]=(Mt[~fixture]@a)[:,:,0]
    res=ab((mv(M,f)-load)[~fixture])
    assert res<1e-7 and f.min()>-1e-8,(res,f.min())
    torque=grav-der*(f[:,:,None]/1000.)
    case=dict(kg=weight,tau=torque,forces=f,gravity=grav,der=der,cg=cg,eq=res)
    if extremes:
        # Four-contact one-dimensional force set endpoints, all contact forces nonnegative.
        p=mask.all(axis=1)
        vec=np.linalg.svd(M[p])[2][:,-1]
        a=-f[p]/vec
        lo=np.max(np.where(vec>0,a,-np.inf),axis=1)
        hi=np.min(np.where(vec<0,a,np.inf),axis=1)
        assert np.all(lo<=hi)
        y=[]
        for b in [lo,hi]:
            force=f.copy()
            force[p]+=vec*b[:,None]
            assert force.min()>-1e-7
            y.append(grav-der*(force[:,:,None]/1000.))
        case['edges']=y
    return case

def check():
    d=read(OUT/'loads.json')
    assert d['order']==list(ORDER) and d['axis']==['R','H','K']
    info,audit=body_data(d)
    track,Q,U,mask,feet,old,forces,fx=samples(d)
    print('frames',len(Q),flush=True)
    m=Mechanism(Q,U,feet,track)
    cases={'nominal':solve(mass(info),m,mask,fx,extremes=True)}
    base=cases['nominal']
    audit.update(maxFootTargetErrorMm=m.footError,maxNormalForceErrorN=ab(base['forces']-forces),
                 maxDriveErrorNm=np.max(abs(base['tau']-old),axis=(0,1)),maxEquilibriumResidualScaled=base['eq'])
    print('analytical check',audit,flush=True)
    assert ab(base['tau']-old)<2e-6 and ab(base['forces']-forces)<2e-6
    cases['light']=solve(mass(info,-1),m,mask,fx)
    cases['heavy']=solve(mass(info,1),m,mask,fx)
    cases['rigid']=solve(mass(info),m,mask,fx,m.rigid_contacts())
    for k in ['light','heavy','rigid']:
        err=max(abs(ab(cases[k]['tau'][v])-d['modes'][n][k]['peak']) for n,v in track.items() if k in d['modes'][n])
        print(k,err,flush=True)
        audit[k+'MaxPeakDeltaNm']=err
        assert err<2e-6
    for g in [10,20,30,40]:
        cases['mount'+str(g)]=solve(mass(info,added=g),m,mask,fx)
    return d,info,audit,track,m,mask,fx,cases

def optimum(R):
    return (R.min()+R.max())/2.
def spring_row(R,q,k):
    # Minimax constant intercept for this stiffness, with no spring mass.
    t=R+k*q
    p=optimum(t)
    lo=t.max()-LIM;hi=t.min()+LIM
    return dict(kNmPerRad=k,preloadNm=p,peakNm=ab(t-p),marginNm=LIM-ab(t-p),
                allowedPreloadNm=[lo,hi] if lo<=hi else None,
                unloadedAngleDeg=np.degrees(p/k) if k else None,
                springRangeWithinLimitsNm=[p-k*np.radians(6),p+k*np.radians(6)])
def any_law(R,angle,common=0.):
    # Unrestricted single-valued R-angle compensator. If the deduced angles overlap
    # under ±common uncertainty the same compensator output must satisfy both.
    order=np.argsort(angle.ravel())
    v=R.ravel()[order];x=angle.ravel()[order]
    right=np.searchsorted(x,x+2*common,side='right')
    best=0.;ix=None
    for i,j in enumerate(right):
        if j==i+1 or (i>0 and x[i-1]==x[i]):continue
        values=v[i:j];width=np.ptp(values)
        if width>best:
            best=width;ix=[order[i+np.argmin(values)],order[i+np.argmax(values)]]
    return best*.5,ix
def evaluate(data,info,audit,track,m,mask,fx,cases):
    base=cases['nominal']
    t=base['tau'];R=t[:,:,0];q=np.radians(m.Q[:,:,0])
    p=optimum(R)
    preload=np.array([p,0,0])
    air=~mask & ~fx[:,None]
    def where(it):
        k,j=np.unravel_index(it,mask.shape)
        mode,sl=next((u,v)for u,v in track.items()if v.start<=k<v.stop)
        return dict(mode=mode,frame=k-sl.start,leg=ORDER[j],Rdeg=m.Q[k,j,0],
                    signedNm=R[k,j],FzN=base['forces'][k,j],contact=mask[k,j])
    def compact(a):
        return dict(min=a.min(),max=a.max(),peak=ab(a),rms=rms(a),
                    afterMin=(a-p).min(),afterMax=(a-p).max(),
                    afterPeak=ab(a-p),afterRms=rms(a-p),afterMargin=LIM-ab(a-p))
    def combo(c):
        tau=c['tau'];a=tau[:,:,0];bias=optimum(a)
        off=a-p
        return dict(kg=c['kg'],R=compact(a),bestIdealPreloadNm=bias,bestPeakNm=ab(a-bias),
                    bestMarginNm=LIM-ab(a-bias),HpeakNm=ab(tau[:,:,1]),KpeakNm=ab(tau[:,:,2]),
                    allAxesPeakAfterNm=ab(tau-preload),
                    countAboveTarget=int(np.sum(np.abs(off)>LIM)),
                    worstRMode=where(np.argmax(np.abs(off)))['mode'])
    def assist(qRad,bias,stiffness):return bias-stiffness*qRad
    slope=[spring_row(R,q,k) for k in [0,.1,.2,.5,1.,1.5,2.,3.,5.]]
    low=0.;high=3.
    for _ in range(60):
        mid=(high+low)/2
        if spring_row(R,q,mid)['peakNm']<=LIM:low=mid
        else:high=mid
    # At q1 <= q2 a non-increasing spring law has T(q1) >= T(q2).
    # Hence even an arbitrary monotone law leaves residual >= (R2-R1)/2.
    ix=np.lexsort((R.ravel(),q.ravel()))
    a=R.ravel()[ix]
    i=np.argmax(a-np.minimum.accumulate(a))
    j=np.argmin(a[:i+1])
    bound=(a[i]-a[j])/2
    # Finite-sample same-angle lower bounds for arbitrary nonmonotone cams.
    bands=[]
    for common in [0.,.0001,.005,.05,.1,.5]:
        b,ids=any_law(R,m.Q[:,:,0],common)
        bands.append(dict(uncertaintyPlusMinusDeg=common,lowerBoundNm=b,pair=[where(x)for x in ids]))
    uncertainty=[]
    for fraction in [.01,.03,.05,.10]:
        for friction in [0,.025,.05]:
            # +/- relative error on constant torque and a worst-sign drag bound.
            a=ab(R-p)+p*fraction+friction
            uncertainty.append(dict(preloadToleranceFraction=fraction,frictionNm=friction,peakBoundNm=a,
                                    marginNm=LIM-a))
    spring=dict(
        formula='tauServoR = tauBaselineR - (P - k*qR_rad). Positive k is restorative. Mirror physical handedness left vs right.',
        peakRange=[where(np.argmin(R)),where(np.argmax(R))],
        optimalConstantNm=p,constantFeasibleNm=slope[0]['allowedPreloadNm'],
        maxSymmetricBiasErrorNm=LIM-ab(R-p),maxRelativeBiasError=(LIM-ab(R-p))/p,
        residualPeakNm=ab(R-p),residualPeakReductionFraction=1-ab(R-p)/ab(R),
        sweep=slope,maxIdealStiffnessForTarget=spring_row(R,q,low),
        lowerBoundAnyMonotonicRestoringNm=bound,monotonicWitness=[where(ix[j]),where(ix[i])],
        arbitraryAngleLawLowerBounds=bands,
        forceAtPerpendicularRadius=[dict(radiusMm=r,nominalN=p*1000/r) for r in (10,15,20,25,30)],
        workAcross12DegreesJ=p*np.radians(12),biasSensitivity=uncertainty,
        stiffnessErrorsNote='For P - k*q, add k*angular_zero_error_rad and |q|*stiffness_error to the torque error budget.'
    )
    # Continuous positive torque after the motor loses holding power can move the leg
    # toward positive q; the spring runs counter to motor torque in free suspension.
    states={}
    for k,v in info['stationary'].items():
        z=np.array(v['torque_Nm'])
        states[k]=dict(before=z,after=z-preload,R=compact(z[:,0]),allAfterPeak=ab(z-preload))
    states['swingR']=compact(R[air])
    states['fixtureR']=compact(R[fx])
    states['supportedR']=compact(R[mask])
    states['threeFeetStanceR']=compact(R[mask&(mask.sum(axis=1)[:,None]==3)])
    states['fourFeetStanceR']=compact(R[mask.all(axis=1)])
    states['byLeg']={k:compact(R[:,i]) for i,k in enumerate(ORDER)}
    scenario={k:combo(v) for k,v in cases.items()}
    ends=base['edges']
    worst=np.maximum(abs(ends[0][:,:,0]-p),abs(ends[1][:,:,0]-p))
    scenario['fourFootLoadSplit']={
        'meaning':'Enumerate both endpoints of nonnegative, equilibrated vertical reactions per frame. Not a gait forecast.',
        'minRawR':min(np.min(x[:,:,0]) for x in ends),
        'maxRawR':max(np.max(x[:,:,0]) for x in ends),
        'maxWithConstantNm':worst.max(),'marginNm':LIM-worst.max(),
        'worstNominalFrame':where(np.argmax(worst))}
    # Both signs matter: low-force legs can become less loaded at fixed posture.
    slopeG=(cases['mount40']['tau'][:,:,0]-R)/40.
    use=mask&(abs(slopeG)>1e-12)
    mount=(np.sign(slopeG[use])*LIM+p-R[use])/slopeG[use]
    scenario['addedMountLimitGPerLeg']=np.min(mount)
    assert 20<np.min(mount)<30 and abs(ab(R+slopeG*np.min(mount)-p)-LIM)<1e-9
    # Compound sensitivity checks combine corner cases without assuming their probabilities.
    scenario['combined']=[]
    for name in ['nominal','rigid','mount10','mount20','mount30','mount40','light','heavy']:
        a=cases[name]['tau'][:,:,0]
        for gain,loss in [(0.,.00),(.05,.00),(.05,.025),(.10,.05)]:
            # A positive command whose spring varies independently in [P(1-g),P(1+g)].
            low=(a.max()-LIM+loss)/(1-gain)
            high=(a.min()+LIM-loss)/(1+gain)
            best=optimum(a)
            biasPeak=ab(a-p)+p*gain+loss
            tunedPeak=ab(a-best)+best*gain+loss
            scenario['combined'].append(dict(case=name,plusMinus=gain,extraDragNm=loss,peakAtNominalP=biasPeak,
                peakRetunedP=tunedPeak,retunedP=best,validPinterval=[low,high] if low<=high else None))
    scenario['byLegConstantOptimal']={k:dict(P=optimum(R[:,i]),peak=ab(R[:,i]-optimum(R[:,i]))) for i,k in enumerate(ORDER)}
    scenario['allWeightAndContactCasesOneFixedP']={
        'minRawR':min(b['tau'][:,:,0].min() for b in cases.values()),
        'maxRawR':max(b['tau'][:,:,0].max() for b in cases.values())}
    comp=scenario['allWeightAndContactCasesOneFixedP']
    comp.update(P=(comp['minRawR']+comp['maxRawR'])/2,peak=(comp['maxRawR']-comp['minRawR'])/2)
    c=base['forces']*(-base['der'][:,:,0])/1000.
    delta=np.abs(np.diff(R,axis=0))
    for sl in track.values():
        if sl.start>0:delta[sl.start-1]=0.
    idx=np.argmax(delta)
    transitions=dict(
        maxAdjacentStepNm=np.max(delta),pair=[where(idx),where(idx+4)],
        maxVerticalReactionN=np.max(base['forces']),
        minLocalReactionIncreaseFractionToTarget=np.min(((LIM+p-R)[mask]/c[mask])),
        minLocalReactionIncreaseNToTarget=np.min(((LIM+p-R)[mask]/(-base['der'][:,:,0]/1000.)[mask])),
        minAllMassVerticalAccelerationInGToTarget=min((LIM+p)/R.max()-1,(LIM-p)/(-R.min())-1),
        contactScaleNote='Scale just vertical pad reaction to see a single-axis disturbance. No whole-body equilibrium imposed on this perturbation.',
        accelerationNote='All-mass scaling models only uniform vertical translational acceleration, q frozen, no limb inertia or impact response.',
        perturbation=[]
    )
    for z in [.01,.02,.03,.05,.10,.15,.20,.30]:
        b=ab(R+z*c-p);g=ab((1+z)*R-p)
        transitions['perturbation'].append(dict(fraction=z,reactionOnlyPeakNm=b,reactionOnlyMarginNm=LIM-b,
                                             uniformAccelerationPeakNm=g,uniformAccelerationMarginNm=LIM-g))
    modes={}
    for key,v in track.items():
        z=R[v];after=t[v]-preload
        w=ab(after)
        step=abs(np.diff(z,axis=0))
        i=np.argmax(step)
        sel=air[v];sel2=mask[v]
        h,j=np.unravel_index(np.argmax(abs(after).reshape(len(z),-1)),(len(z),12))
        modes[key]=dict(
            count=len(z),fixture=bool(fx[v.start]),R=compact(z),RrmsChangeFraction=rms(z-p)/rms(z)-1,
            swing=compact(z[sel]) if sel.any() else None,
            contact=compact(z[sel2]) if sel2.any() else None,
            angleRangeDeg=[m.Q[v,:,0].min(),m.Q[v,:,0].max()],
            idealPForModeOnlyNm=optimum(z),HpeakNm=ab(t[v,:,1]),KpeakNm=ab(t[v,:,2]),
            allAfterPeakNm=w,allAfterMarginNm=LIM-w,allAfterPeakLeg=ORDER[j//3],
            allAfterPeakAxis='RHK'[j%3],allAfterPeakFrame=h,
            maxAdjacentStepNm=step.max(),stepFrame0=i//4,stepLeg=ORDER[i%4],
            RpeakBySpring=[ab(z-assist(q[v],x['preloadNm'],x['kNmPerRad'])) for x in slope],
            series=[list(np.round(np.r_[m.Q[n,:,0],R[n],R[n]-p,base['forces'][n]],7)) for n in range(v.start,v.stop)]
        )
    audit['frames']=len(R)
    audit['signedServoSamples']=t.size
    audit['fixtureFrames']=np.count_nonzero(fx)
    audit['threeFootFrames']=np.count_nonzero(mask.sum(axis=1)==3)
    audit['fourFootFrames']=np.count_nonzero(mask.sum(axis=1)==4)
    result={
        'description':'PA4-L-HTD · 벌림축 보조 검토. 기존 구조와 경로를 고정했을 때의 계산이며 실제 스프링 또는 CAD 변경을 적용하지 않았다.',
        'inputs':{str(path.relative_to(ROOT.parent)):sha(path) for path in
                  [OUT/'loads.json',OUT/'loads-mass.json',OUT/'full-native.json',OLD/'routines.json',OLD/'torque-paths.json']},
        'basis':dict(kg=data['kg'],gravity=G,stallAt11V1Nm=data['stall'],advisory30PctNm=LIM,
                     continuousRatingKnown=False,axes=['R','H','K'],legOrder=ORDER),
        'scope':[
            'Each frame repeats the original planned contacts, poses and vertical equilibrium. Passive and active torque sum to the same demand. H and K are not assisted.',
            'All torques in N·m. RMS values use equal sample weights within a path, not a thermal current or duty-cycle prediction.',
            'Per-mode spring comparisons reuse the same globally optimized preload for each stiffness in sweep. P-only optimum is unconstrained for each separate mode.',
            'Spring and hardware mass are zero unless mountXX specifies XX grams on each HAA pivot, fixed to body.',
            'Swing gravity and a positive passive bias act in the same direction. The servo must oppose both. With power off, positive bias can drive the leg toward a stop.',
            'No contact impulse model, tangential friction, backlash, impact, flexure, torque-speed curve, thermal or endurance qualification.',
            'Moment check is independent of prior finite differences and contact solver. It reuses the part centroids, mass assumptions, angle tracks and specified contact schedule.',
            'Series per frame has four R angles in deg, four raw R torques, four assisted R torques, four upward reactions in N. Each group follows legOrder.',
        ],
        'independentCheck':audit,'spring':spring,'states':states,'scenarios':scenario,
        'transitions':transitions,'modes':modes
    }
    return result
if __name__=='__main__':
    result=evaluate(*check())
    target=OUT/'assist-eval.json'
    target.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'),default=encode,allow_nan=False),'utf8')
    print(target,target.stat().st_size,flush=True)

