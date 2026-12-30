"""Continuous lower gap bound for the K return, in the moving shoulder frame."""
from check import *
from math import hypot, radians, sin
from time import perf_counter
movers=['P15_Crank','P24_KFork']
fixed=['P26_Fairing','P22_Liner','P02_Cradle','P17_Cowl','I_Apron1','I_Apron2','B_Apron1','B_Apron2']
def bound(v, w, r, a, b):
    # Every vertex of a rigid body rotating about Y moves at most 2R sin(delta/2).
    stack=[(a,b)];samples=[];low=10.;gap=2.
    while stack:
        lo,hi=stack.pop();d=.5*(lo+hi)
        t=fk([0.,0.,d])['Crank']
        g=w.min_gap(v.transform(t),2.)
        samples.append((g,d))
        err=2*r*sin(radians(hi-lo)/4.)
        if g-err>.20 or hi-lo<.08:
            low=min(low,g-err)
        else:stack.extend([(lo,d),(d,hi)])
    value,at=min(samples)
    return dict(samples=len(samples),min_sample_mm=value,at_deg=at,lower_bound_mm=low,search_mm=2.,radius_mm=r)
if __name__=='__main__':
    t=perf_counter()
    src=OUT/'mesh.json';U={};radius={}
    for n,v,f in snapshot(src):
        if n in fixed+movers:
            U[n]=make(v,f)
            radius[n]=float(np.max(np.hypot(v[:,0]-43.,v[:,2])))+.00001
    rows=[]
    for a in movers:
        for b in fixed:
            result=bound(U[a],U[b],radius[a],*LIMITS[2])
            print(a,b,result['samples'],round(result['min_sample_mm'],4),round(result['lower_bound_mm'],4),round(perf_counter()-t,1),flush=True)
            rows.append(dict(moving=a,fixed=b,**result))
    data=dict(shaft_axis='Y',angle_deg=LIMITS[2],mesh_sha256=digest(src),lower_bound_mm=min(x['lower_bound_mm'] for x in rows),pairs=rows)
    dump('evidence/guard-gap.json',data)
    assert data['lower_bound_mm']>0

