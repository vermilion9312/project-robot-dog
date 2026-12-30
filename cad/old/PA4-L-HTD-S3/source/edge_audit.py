"""Generate the S2 lateral edge baseline and cross-check batched reactions.

python -B source/edge_audit.py       # writes evidence/s2-edge.json
python -B source/edge_audit.py --s3  # independent validation after S3 build
"""
from pathlib import Path
import sys,json,numpy as np

BASE=Path(__file__).resolve().parents[1]
S3='--s3' in sys.argv
PROJECT=BASE if S3 else BASE.parent/'PA4-L-HTD-S2'
sys.path.insert(0,str(PROJECT/'source'))
import loads
from check import lean_snapshot
from edge import evaluate,summarize,sweep

def audit():
    src=PROJECT/'evidence'
    assert loads.OUT.resolve()==src.resolve()
    data=loads.read(src/'loads.json')
    rows=loads.read(src/'loads-mass.json')['parts']
    for row in rows:row['center_mm']=np.array(row['center_mm'])
    model=loads.model(rows)
    assert abs(model[0]-data['kg'])<1e-9
    meta=loads.read(src/'meta.json')
    _,v,f=next(lean_snapshot(src/'mesh.json',skip=set(meta)-{'P19_Sole'}))
    sole=np.unique(v,axis=0)
    bounds=[float(sole[:,1].min()),float(sole[:,1].max())]
    report=dict(source=PROJECT.name,kg=model[0],order=loads.KEYS,axes=loads.AXIS,soleY=bounds,
                hashes={n:loads.digest(src/(n+'.json')) for n in ('mesh','loads','loads-mass','routines','torque-paths')},
                modes={})
    error=0.;checks=0
    stress={}
    def update(k,values):
        i=np.unravel_index(np.argmax(abs(values)),values.shape)
        v=float(abs(values[i]))
        if v>stress.get(k,{}).get('peak',-1):
            stress[k]=dict(peak=v,mode=name,leg=loads.KEYS[i[-1]],frame=idx)
    if S3:heavy=loads.model(rows,1)
    for name,fixture,seq in loads.inputs():
        if fixture:continue
        ref=data['modes'][name]
        assert ref['count']==len(seq)
        records=[]
        for i,frame in enumerate(seq):
            value=loads.pose(model,sole,frame)
            assert np.max(abs(value['torque_Nm'].ravel()-ref['frames'][i]['torque']))<1e-7
            obj=evaluate(model,sole,frame,value)
            records.append(obj)
            if S3:
                idx=i
                assert np.max(abs(np.array(ref['frames'][i]['edge']['axisPeaks'])-obj['axisPeaks']))<1e-7
                for m,pose,label in [(model,value,'nominal'),(heavy,loads.pose(heavy,sole,frame),'heavy')]:
                    choices,pts,perN,f,margin,valid,extreme,span=sweep(m,sole,frame,pose)
                    assert valid.all()
                    update(label+'_force',f)
                    update(label+'_extreme_force',extreme)
                    reaction=perN[:,None,:,0]*extreme
                    for factor in (.9,1.,1.1):
                        fixed=pose['gravity_Nm'][:,0]-factor*pose['assist']
                        update(label+'_all_reactions',fixed+reaction)
                        update(label+'_all_reactions_105',fixed+1.05*reaction)
                        update(label+'_balanced_105',fixed+1.05*perN[:,:,0]*f)
            if i%16==0 or i in (ref['at'],ref['R']['at'],len(seq)-1):
                choices,pts,perN,f,margin,valid,extreme,span=sweep(model,sole,frame,value)
                for j in range(len(f)):
                    r=loads.equilibrium(pts[j],value['cg_mm'],model[0]*loads.G,value['contacts'],value['fixture_Nm'],perN[j])
                    assert valid[j]==r['balanced']
                    if not r['balanced']:continue
                    err=max(np.max(abs(f[j]-r['forces_N'])),abs(margin[j]-r['support_margin_mm']))
                    if 'extreme_load_peak_Nm' in r:
                        bound=abs(value['fixture_Nm']+perN[j]*extreme[j,:,:,None]).max()
                        err=max(err,abs(bound-r['extreme_load_peak_Nm']))
                    error=max(float(err),error);checks+=1
        info=summarize(records)
        report['modes'][name]=dict(info,frames=records)
        print(name,info['count'],np.round(info['axisPeaks'],4),info['invalid'],flush=True)
    assert error<1e-6
    report.update(summarize(list(report['modes'].values())))
    report['samples']=sum(v['samples'] for v in report['modes'].values())
    # The index fields in a mode refer to frames. At the higher level report
    # the source mode and restore the actual frame number for each extremum.
    names=list(report['modes'])
    report['mode']=names[report['at']]
    report['at']=report['modes'][report['mode']]['at']
    report['axisMode']=[names[i] for i in report['axisAt']]
    report['axisAt']=[report['modes'][n]['axisAt'][j] for j,n in enumerate(report['axisMode'])]
    for tag in ('roll','hip','knee'):
        rk=names[report[tag]['at']]
        report[tag]=dict(report['modes'][rk][tag],mode=rk)
    report.update(scalarChecks=checks,maxResidual=error)
    print(report['peak'],report['roll']['mode'],report['samples'],report['count'],checks,error)
    if S3:
        report['rollSensitivity']=stress
        (BASE/'evidence/edge-crosscheck.json').write_text(json.dumps({k:v for k,v in report.items() if k not in ['modes','frames']},ensure_ascii=False,allow_nan=False,indent=2),'utf8')
        print('Sensitivity',stress,flush=True)
    if not S3:
        out=BASE/'evidence/s2-edge.json'
        tmp=out.with_suffix('.tmp')
        tmp.write_text(json.dumps(report,ensure_ascii=False,allow_nan=False,separators=(',',':')),'utf8')
        tmp.replace(out)
    return report

if __name__=='__main__':audit()
