"""P08 tension from the free body of the shin. Positive values are tension.
Bearing centres are P and Q. Put half the long link's small weight on each axle.
These are static screens, not strength / endurance tests.
"""
from load_math import *
from kin import N,P,Q,pt
from mass import model
from motions import inputs
from edge import sweep
details=read(OUT/'loads-mass.json')
for f,h in details['source'].items(): assert digest(OUT/f)==h
M=model(details['parts'])
sole=next(np.unique(p,axis=0) for n,c,v,p in native_mesh(OUT/'leg.json') if n=='P19_Sole')
d=read(OUT/'gait-report.json')
m=M[2]
report={}
for mode,fixture,frames in inputs():
    if fixture or mode in d['dynamicIds']: continue
    maxima={}
    for i,f in enumerate(frames):
        v=pose(M,sole,f)
        choices,feet,_,_,_,valid,ext,_=sweep(M,sole,f,v)
        assert v['balanced'] and valid.all()
        R=rot(f.get('pitch_deg',0.))@rot(f.get('roll_deg',0.),True)
        for j,k in enumerate(KEYS):
            t,_,arms=transforms(tuple(f['q'][k]))
            origin,mirror=stations[k]
            up=(R*mirror)[2]
            y=t['Hip'][:,1]
            knee=t['Thigh']@np.r_[pt(N),1.]
            p=t['Rocker']@np.r_[pt(P),1.]
            q=t['Shin']@np.r_[pt(Q),1.]
            axis=(p-q)/109.
            arm=float(np.cross(q-knee,axis)@y)
            assert abs(abs(arm)-arms[1])<1.e-5
            horizontal=np.cross(up,y)
            gravity=-G*float((t['Shin']@m['Shin']-knee*m['Shin'][3]+.5*m['Link'][3]*(q-knee))@horizontal)
            def recover(pts,reactions):
                offset=(pts-R@origin)@(R*mirror)-knee
                return -(gravity+(offset@horizontal).reshape(-1,1)*reactions)/arm
            normal=recover(v['foot_mm'][j],v['forces_N'][j])
            extremal=recover(feet[:,j],ext[:,:,j])
            bump=recover(feet[:,j],1.05*ext[:,:,j])
            for tag,arr in [('normal',normal),('biased',extremal),('reaction105',bump),('compression',-bump)]:
                value=float(arr.max())
                if maxima.get(tag,{}).get('N',-999.)<value:
                    maxima[tag]=dict(N=value,station=k,frame=i,arm_mm=arm)
    report[mode]=maxima
    print(mode, *(round(t['N'],3) for t in maxima.values()),flush=True)
assert len(report)==19
result=dict(kg=M[0],source=details['source'],assumptions=__doc__,modes=report)
(OUT/'link-loads.json').write_text(json.dumps(result,indent=2),'utf8')
