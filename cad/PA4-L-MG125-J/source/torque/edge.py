"""Lateral edge-load sweep for each grounded frame, in the body-centred level frame.

The two rim cases intentionally differ from the lowest-vertex rigid-flat-floor
case.  Either extreme can carry the vertical force on a bump or with compliant
tread compression. A forced high rim is a sensitivity case, not a claim that
all prescribed rigid rim points simultaneously lie on one horizontal plane.
"""
from functools import lru_cache
from itertools import product
import numpy as np
from elastic_load import prior_delta,preload_bounds,common_range
from load_math import AXIS, G, DRIVE, KEYS, LIMIT, rot, stations, transforms


@lru_cache(maxsize=16)
def _choices(active):
    # 0=inner, 1=outer, 2=no support. All dimensions in a leg's local frame.
    a=np.full((2**len(active),4),2,dtype=int)
    a[:,list(active)]=list(product((0,1),repeat=len(active)))
    return a


def _reaction(points,cg,W,active):
    """Vectorised analogue of load_math.equilibrium. Solve unilateral minimum-norm reactions."""
    rows=len(points)
    # Counterclockwise station order. All legal three/four-foot poses have
    # convex hulls with this fixed cyclic order, checked below for every case.
    ii=[k for k in (0,1,3,2) if k in active]
    assert len(ii) in (3,4)
    xy=points[:,ii,:2]-cg[:2]
    ab=np.roll(xy,-1,axis=1)-xy
    bc=np.roll(ab,-1,axis=1)
    assert np.all(ab[:,:,0]*bc[:,:,1]-ab[:,:,1]*bc[:,:,0]>1.e-6)
    support=((xy[:,:,0]*ab[:,:,1]-xy[:,:,1]*ab[:,:,0])/np.linalg.norm(ab,axis=-1)).min(1)
    M=np.concatenate([np.ones((rows,1,len(ii))),xy.transpose(0,2,1)/200.],axis=1)
    rhs=np.zeros((rows,3,1))
    rhs[:,0,0]=W
    f=np.zeros((rows,4))
    if len(ii)==3:
        ans=np.linalg.solve(M,rhs)[:,:,0]
        lo=hi=np.zeros(rows)
        null=np.zeros_like(ans)
    else:
        u,s,v=np.linalg.svd(M,full_matrices=True)
        assert np.min(s)>1e-8
        ans=np.einsum('nij,ni->nj',v[:,:3,:],W*u[:,0,:]/s)
        null=v[:,3,:]
        # A cyclic convex quadrilateral has alternating nonzero null signs.
        assert np.all(abs(null)>1e-9)
        lo=np.max(np.where(null>0,-ans/null,-np.inf),axis=1)
        hi=np.min(np.where(null<0,-ans/null,np.inf),axis=1)
        shift=np.clip(np.zeros(rows),lo,hi)
        ans+=null*shift[:,None]
        lo-=shift
        hi-=shift
    f[:,ii]=ans
    valid=(lo<=hi+1e-8)&(ans.min(1)>=-1e-7)
    assert np.max(abs((M@ans[...,None])-rhs))<1e-7
    assert np.max(abs(f.sum(axis=1)-W))<1e-6
    # Also retain the entire feasible four-contact load distribution envelope
    # as a separate sensitivity. The primary result uses the same nominal rule as S2.
    direction=np.zeros_like(f)
    direction[:,ii]=null
    extremal=f[:,None,:]+np.stack((lo,hi),axis=1)[:,:,None]*direction[:,None,:]
    return f,support,valid,extremal


def _edge_data(sole,frame,contacts):
    # Reflect the whole leg, not the direction of abduction. In either leg's
    # local coordinates +Y lies towards the centreline. Include the 0.6 mm
    # inner chamfer using the ACTUAL lowest vertex on that end face.
    ys=sole[:,1]
    rims=[sole[ys>=ys.max()-1.e-5],sole[ys<=ys.min()+1.e-5]]
    assert min(map(len,rims))>=3
    R=rot(float(frame.get('pitch_deg',0)))@rot(float(frame.get('roll_deg',0)),True)
    xyz=np.zeros((4,3,3))
    slope=np.zeros_like(xyz)
    for i in contacts:
        key=KEYS[i]
        t,j,_=transforms(tuple(float(a) for a in frame['q'][key]))
        origin,mirror=stations[key]
        world=R*mirror
        up=world[2]
        sh=t['Shin']
        for side,face in enumerate(rims):
            heights=face@(up@sh[:,:3])
            pt=face[heights<=heights.min()+1e-5].mean(axis=0)
            local=sh[:,:3]@pt+sh[:,3]
            xyz[i,side]=world@local+R@origin
            coeff=-(j['Shin']@np.r_[pt,1.])@up/1000.
            assert abs(coeff[0]+((local[1]+72)*up[2]-local[2]*up[1])/1000.)<1e-7
            slope[i,side]=coeff/DRIVE
    return xyz,slope


def sweep(model,sole,frame,v):
    active=tuple(i for i,k in enumerate(KEYS) if k in v['contacts'])
    choices=_choices(active)
    pos,deriv=_edge_data(sole,frame,active)
    pts=pos[np.arange(4),choices]
    perN=deriv[np.arange(4),choices]
    f,margin,valid,extreme=_reaction(pts,v['cg_mm'],model[0]*G,active)
    spread=np.ptp(pts[:,list(active),2],axis=1)
    return choices,pts,perN,f,margin,valid,extreme,spread


def evaluate(model,sole,frame,v):
    """Pass the raw pose() result v once per nominal ground frame. JSON-safe output."""
    choices,pts,perN,f,margin,valid,extreme,spread=sweep(model,sole,frame,v)
    ans=dict(count=len(f),invalid=int((~valid).sum()),minSupport=float(margin.min()),
             maxSpread=float(spread.max()))
    if not valid.any():
        ans.update(peak=None,axisPeaks=[None]*3,leg=None,axis=None,torque=None,signs=None,
                   forces=None,roll=None,hip=None,knee=None,gap=None,reaction105=None,axis105=[None]*3,
                   extreme=None,extremeAxes=[None]*3)
        return ans
    base=np.asarray(v['fixture_Nm'])
    loads=perN*f[:,:,None]
    tau=base+loads
    peaks=np.where(valid[:,None,None],abs(tau),-np.inf)
    a=peaks.max(axis=(0,1))
    high=np.max(abs(base+1.05*loads[valid]),axis=(0,1))
    ext_torque=base+perN[valid,None,:,:]*extreme[valid,:,:,None]
    ext=np.max(abs(ext_torque),axis=(0,1,2))
    ans['extremeByMotor']=np.max(abs(ext_torque),axis=(0,1)).ravel().tolist()
    # Keep the actual endpoint that produced the peak (same case for all 12
    # motor outputs). Componentwise maxima cannot be rendered as a load case.
    def limiting(j):
        vals=abs(ext_torque[...,j])
        row,end,i=np.unravel_index(np.argmax(vals),vals.shape)
        n=np.flatnonzero(valid)[row]
        force=extreme[n,end]
        assert force.min()>=-1.e-7
        assert abs(force.sum()-model[0]*G)<1.e-6
        assert np.linalg.norm(force@(pts[n,:,:2]-v['cg_mm'][:2]))<1.e-4
        return dict(peak=float(ext[j]),leg=KEYS[i],axis=AXIS[j],
                torque=ext_torque[row,end].ravel().tolist(),forces=force.tolist(),
                signs=[('inner','outer','off')[s] for s in choices[n]],
                support=float(margin[n]),spread=float(spread[n]))
    endpoints=[limiting(j) for j in range(3)]
    ans['concentrated']=dict(endpoints[int(ext.argmax())],roll=endpoints[0],hip=endpoints[1],knee=endpoints[2])
    ans['extreme105']=float(abs(base+1.05*perN[valid,None,:,:]*extreme[valid,:,:,None]).max())
    ans['extreme110']=float(abs(base+1.10*perN[valid,None,:,:]*extreme[valid,:,:,None]).max())
    ans['maxShare']=float(extreme[valid].max()/(model[0]*G))
    ans['preloadN']=preload_bounds(v,DRIVE,LIMIT,tau[valid])
    ans['preloadWorstN']=preload_bounds(v,DRIVE,LIMIT,ext_torque)
    ans['preload105N']=preload_bounds(v,DRIVE,LIMIT,base+1.05*loads[valid])
    prior=base+prior_delta(v,DRIVE)
    ans['priorHK']=dict(peak=float(abs(prior+loads[valid]).max()),
        reaction105=float(abs(prior+1.05*loads[valid]).max()),
        extreme=float(abs(prior+perN[valid,None,:,:]*extreme[valid,:,:,None]).max()))
    def case(j=None):
        if j is None:
            n,i,j=np.unravel_index(np.argmax(peaks),peaks.shape)
        else:
            n,i=np.unravel_index(np.argmax(peaks[:,:,j]),peaks.shape[:2])
        return dict(peak=float(peaks[n,i,j]),leg=KEYS[i],axis=AXIS[j],
                    torque=tau[n].ravel().tolist(),forces=f[n].tolist(),
                    signs=[('inner','outer','off')[v] for v in choices[n]],
                    support=float(margin[n]),spread=float(spread[n]))
    ans.update(**case(),axisPeaks=a.tolist(),gap=float(LIMIT-a.max()),
               roll=case(0),hip=case(1),knee=case(2),reaction105=float(high.max()),axis105=high.tolist(),
               extreme=float(ext.max()),extremeAxes=ext.tolist())
    return ans


def summarize(frames):
    """Aggregate a list of grounded evaluate() results. Invalid counts are pose combinations."""
    valid=[i for i,f in enumerate(frames) if f and f['peak'] is not None]
    if not valid:return None
    worst=max(valid,key=lambda i:frames[i]['peak'])
    ans=dict(frames[worst])
    ans.update(at=worst,
               minSupport=min(x['minSupport'] for x in frames if x),
               maxSpread=max(x['maxSpread'] for x in frames if x),
               invalid=sum(x['invalid'] for x in frames if x),count=sum(x['count'] for x in frames if x),
               samples=sum(x is not None for x in frames))
    for key in ('axisPeaks','axis105','extremeAxes'):
        ans[key]=np.max([frames[i][key] for i in valid],axis=0).tolist()
    ans['axisAt']=[max(valid,key=lambda i:frames[i]['axisPeaks'][j]) for j in range(3)]
    for j,tag in enumerate(('roll','hip','knee')):
        i=ans['axisAt'][j]
        if tag in frames[i]:ans[tag]=dict(frames[i][tag],at=i)
    ans['reaction105']=max(ans['axis105'])
    ans['extreme']=max(ans['extremeAxes'])
    ans['extremeByMotor']=np.max([frames[i]['extremeByMotor'] for i in valid],axis=0).tolist()
    i=max(valid,key=lambda i:frames[i]['extreme'])
    ans['concentrated']=dict(frames[i]['concentrated'],at=i)
    for j,tag in enumerate(('roll','hip','knee')):
        k=max(valid,key=lambda i:frames[i]['extremeAxes'][j])
        ans['concentrated'][tag]=dict(frames[k]['concentrated'][tag],at=k)
    ans['extreme105']=max(frames[i]['extreme105'] for i in valid)
    ans['extreme110']=max(frames[i]['extreme110'] for i in valid)
    ans['maxShare']=max(frames[i]['maxShare'] for i in valid)
    ans['priorHK']={k:max(frames[i]['priorHK'][k] for i in valid) for k in ('peak','reaction105','extreme')}
    for key in ['preloadN','preloadWorstN','preload105N']:ans[key]=common_range(frames[i][key] for i in valid)
    return ans
