"""Sample Level Walk at 192 Hz. Check both contact sets at every transition.
This is a quasi-static test of the planned motion, not a balance controller.
"""
from pathlib import Path
import json,sys
import numpy as np
S=Path(__file__).resolve().parent
sys.path.insert(0,str(S/'torque'))
from paths import level_sample,LEVEL_TICKS,unpack
from load_math import OUT,KEYS,read,pose,digest,native_mesh,LIMIT,STALL,RAT
from edge import sweep
from kin import LIMITS

def check():
    d=read(OUT/'loads.json')
    model=d['kg'],None,{k:np.asarray(v) for k,v in d['groupMoments'].items()}
    sole=next(np.unique(points,axis=0) for name,_,_,points in native_mesh(OUT/'leg.json') if name=='P19_Sole')
    frames=read(OUT/'routines.json')['levelWalk']['frames']
    n=8
    margins=[];centres=[];positions=[];speed_load=[];peaks=[];cases=0
    last={};slip=height=0.
    for i in range(n*96+1):
        tick=i/n
        f=level_sample(tick)
        if i%n==0:assert f==frames[i//n]
        assert f['shift'][1:]==[0,0] and np.array_equal(f['rotation'],np.eye(3))
        assert abs(f['shift'][0]-3.5-13.*tick/24)<1.e-9
        positions.append([f['q'][k] for k in KEYS])
        current={k:unpack(f,k)+f['shift'] for k in f['contacts']}
        for k,pt in current.items():
            if k in last:slip=max(slip,float(np.linalg.norm(pt-last[k])))
            height=max(height,abs(float(pt[2]+168.)))
        last=current
        tests=[f]
        for k,j in LEVEL_TICKS.items():
            if tick in (j,j+10):
                assert len(f['contacts'])==4
                tests.append(dict(f,contacts=[u for u in KEYS if u!=k]))
        bound=[]
        for test in tests:
            sol=pose(model,sole,test)
            _,_,arm,_,margin,valid,ends,_=sweep(model,sole,test,sol)
            assert valid.all() and sol['balanced'],(tick,test['contacts'],margin)
            cases+=len(valid)
            centres.append([sol['support_margin_mm'],tick])
            margins.append([float(margin.min()),tick])
            load=arm[:,None,:,:]*ends[:,:,:,None]
            torques=[np.max(abs(sol['fixture_Nm']+r*load),axis=(0,1)) for r in (1.,1.05,1.10)]
            bound.append(torques[0])
            peaks.append([float(z.max()) for z in torques])
        speed_load.append(np.max(bound,axis=0))
    q=np.array(positions)
    speed=np.abs(np.diff(q,axis=0)*RAT*24*n)
    ratio=speed/400.+np.maximum(speed_load[1:],speed_load[:-1])/STALL
    limits=np.array(LIMITS)
    assert np.all(q>=limits[:,0]) and np.all(q<=limits[:,1])
    assert np.max(abs(q[-1]-q[0]))<1.e-7
    assert max(slip,height)<1.e-6 and min(margins)[0]>0
    assert np.max(peaks)<LIMIT and ratio.max()<1.
    report=dict(samples=len(q),Hz=24*n,edgeCases=cases,contactSets=len(margins),
        kg=d['kg'],minCenterSupportMm=min(centres)[0],minEdgeSupportMm=min(margins)[0],
        criticalTimeSec=min(margins)[1]/24,maxPlantedSlipMm=slip,maxPlantedZErrorMm=height,
        maxServoDegS=speed.max(axis=(0,1)).tolist(),maxIdealSpeedLoadRatio=float(ratio.max()),
        minMarginsNm=(LIMIT-np.max(peaks,axis=0)).tolist(),reactionPercent=[100,105,110],
        source={k:digest(OUT/k) for k in ['routines.json','leg.json','loads.json']},
        scope='Analytic path and both contact limits at all eight switches. Quasi-static screening, no inertial or floor-disturbance model.')
    print(report,flush=True)
    (OUT/'straight-check.json').write_text(json.dumps(report,indent=2),encoding='utf8')
if __name__=='__main__':check()
