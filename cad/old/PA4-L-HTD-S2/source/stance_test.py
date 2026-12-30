"""Independent gait check using the S mass distribution and motors."""
from pathlib import Path
import sys,json
import numpy as np
import gait_s2 as g
D=Path(__file__).resolve().parents[1]
S=D.parent/'PA4-L-HTD-S'
sys.path.insert(0,str(S/'source'))
from load_math import read,pose,stations,KEYS,rot
from kin import LIMITS
def assess():
    base=read(S/'evidence/loads.json')
    M=(base['kg'],0,{k:np.array(v) for k,v in base['groupMoments'].items()},base['spring']['movingKg'])
    report={'basis':'R assisted, original S CAD masses, no H-K assist or added hardware','modes':{}}
    modes={k:v['frames'] for k,v in read(D/'evidence/routines.json').items()}
    modes.update(read(D/'evidence/torque-paths.json'))
    for name in ['walk','wave','scrape','left','turnleft','back','right','turnright']:
        fs=modes[name]
        vals=[]
        slip=0.
        for i,f in enumerate(fs):
            y=g.yaw(-f['yaw_deg'])
            r=pose(M,np.array([[50,-131,-168]]),dict(f,feet={k:y@p for k,p in f['feet'].items()}))
            assert r['balanced']
            vals.append(r)
            if i==0:continue
            prev=fs[i-1]
            for k in set(f['contacts'])&set(prev['contacts']):
                delta=np.array(f['feet'][k])+f['shift']-prev['feet'][k]-prev['shift']
                slip=max(slip,float(np.linalg.norm(delta)))
        T=np.array([v['torque_Nm'] for v in vals])
        q=np.array([a for f in fs for a in f['q'].values()])
        assert np.all(q.min(0)>=np.array(LIMITS)[:,0]-1e-6) and np.all(q.max(0)<=np.array(LIMITS)[:,1]+1e-6)
        assert slip<1e-4
        summary=dict(min_angles=q.min(0).tolist(),max_angles=q.max(0).tolist(),slip_mm=slip,
            support_mm=min(v['support_margin_mm'] for v in vals),min_R=T[:,:,0].min(),max_R=T[:,:,0].max(),
            max_abs_Nm=abs(T).max((0,1)).tolist())
        print(name,round(summary['min_R'],4),round(summary['max_R'],4),round(summary['support_mm'],2),flush=True)
        report['modes'][name]=summary
    g.save('stance-test.json',report)
if __name__=='__main__':assess()

