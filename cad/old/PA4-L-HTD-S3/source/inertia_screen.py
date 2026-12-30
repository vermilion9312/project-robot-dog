"""Point-mass translation screen. No inverse-dynamics claim.
Use the inertial load from the finite-difference assembly CoM acceleration.
Hold the actual rim points fixed when tilting the net reaction direction.
"""
import loads as L, edge
import numpy as np
import json,math
from gait_s3 import yaw
from load_math import ROOT,OUT,read,KEYS,G,LIMIT,digest,rot,transforms
from check import lean_snapshot

def screen(model,sole,seq,frames,total):
    # All coordinates are mm in a level frame with yaw removed, as for loads.py.
    n=len(seq)-1
    dt=total/n
    raw=[L.pose(model,sole,f) for f in frames]
    world=np.array([yaw(x.get('yaw_deg',0))@v['cg_mm']+x['shift'] for x,v in zip(seq,raw)])
    between=yaw(seq[-1].get('yaw_deg',0)-seq[0].get('yaw_deg',0))
    offset=np.array(seq[-1]['shift'])-between@seq[0]['shift']
    assert np.linalg.norm(world[-1]-between@world[0]-offset)<1e-5
    cyc=np.vstack([between.T@(world[-2]-offset),world,between@world[1]+offset])
    a=np.diff(cyc,2,axis=0)*(.001/dt**2)
    results=[]
    for i,(frame,v,p) in enumerate(zip(frames,raw,seq)):
        acc=yaw(-p.get('yaw_deg',0))@a[i]
        ratio=1.+acc[2]/G
        shear=acc[:2]/(G*ratio)
        R=rot(frame['pitch_deg'])@rot(frame['roll_deg'],True)
        nrm=acc/G+[0,0,1.]
        magnitude=np.linalg.norm(nrm)
        # Rotate load axes relative to the body. Keep spring compensation fixed.
        up=nrm@R/magnitude
        angles=dict(pitch_deg=math.degrees(math.atan2(-up[0],math.hypot(*up[1:]))),
                    roll_deg=math.degrees(math.atan2(up[1],up[2])))
        grav=L.pose(model,sole,dict(frame,**angles))['gravity_Nm']*magnitude
        fixed=grav+v['fixture_Nm']-v['gravity_Nm']
        active=tuple(i for i,k in enumerate(KEYS) if k in frame['contacts'])
        choices,pts,perN,f,margin,valid,extreme,span=edge.sweep(model,sole,frame,v)
        coeff=np.zeros_like(perN)
        for j in active:
            k=KEYS[j]
            transform,jac,_=transforms(tuple(frame['q'][k]))
            sh=transform['Shin'];o,s=L.stations[k]
            ptsLocal=((pts[:,j,:]@R-o)*s-sh[:,3])@sh[:,:3]
            J=jac['Shin']
            def projected(vec):
                deriv=np.einsum('abc,b->ac',J,(vec@R)*s)
                return -np.column_stack([ptsLocal,np.ones(len(ptsLocal))])@deriv.T*.001
            assert np.max(abs(projected(np.array([0.,0.,1.]))-perN[:,j]))<1e-7
            coeff[:,j]=projected(nrm/ratio)
        P=np.eye(3);P[:2,2]=-shear
        f,support,valid,extremes=edge._reaction(pts@P.T,P@v['cg_mm'],model[0]*G*ratio,active)
        peak=abs(fixed+coeff*f[:,:,None])
        worst=abs(fixed+coeff[:,None]*extremes[:,:,:,None])
        results.append(dict(at=i,axial=peak[valid].max(axis=(0,1)).tolist() if valid.any() else None,
           extreme=worst[valid].max(axis=(0,1,2)).tolist() if valid.any() else None,
           mu=float(np.linalg.norm(shear)),acceleration=acc.tolist(),support=float(support.min()),
           infeasible=int(sum(~valid)),cases=len(valid)))
    return dict(dt=dt,peak=np.max([r['axial'] for r in results if r['axial']],0).tolist(),
            extreme=np.max([r['extreme'] for r in results if r['extreme']],0).tolist(),
            mu=max(r['mu'] for r in results),minSupport=min(r['support'] for r in results),
            invalid=sum(r['infeasible'] for r in results),combinations=sum(r['cases'] for r in results),frames=results)

def run():
    rows=read(OUT/'loads-mass.json')['parts']
    for row in rows:row['center_mm']=np.array(row['center_mm'])
    model=L.model(rows)
    meta=read(OUT/'meta.json')
    _,v,f=next(lean_snapshot(OUT/'mesh.json',skip=set(meta)-{'P19_Sole'}))
    sole=np.unique(v,axis=0)
    motions=read(OUT/'routines.json')
    motions['walk']=dict(frames=read(OUT/'torque-paths.json')['walk'],seconds=4.)
    records={}
    for k in ['walk','back','crawl','left','right','turnleft','turnright']:
        v=motions[k]; frames=v['frames']
        r=screen(model,sole,frames,[L.local(f) for f in frames],v['seconds'])
        print(k,np.round(r['peak'],4),np.round(r['extreme'],4),round(r['minSupport'],2),r['invalid'],flush=True)
        records[k]=r
    L.save(OUT/'inertia-screen.json',dict(source=digest(OUT/'loads.json'),modes=records))
if __name__=='__main__':run()
