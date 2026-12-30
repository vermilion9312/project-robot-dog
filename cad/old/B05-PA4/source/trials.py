"""Additional checks for the offline motion presets. Fixed torso, same local
angles at all stations. In addition use swept group bounds to check stations
against each other independently of phase at these discrete samples."""
from collisions import *
import collisions as audit
from frame import Frame
if __name__=='__main__':
    cases={'trim':[5,12,8],'squat':[0,10,-21],'roll_plus':[5,0,0],'roll_minus':[-5,0,0],
          'hip_plus':[0,10,0],'hip_minus':[0,-5,0],'crank_minus':[0,0,-18],'crank_plus':[0,0,5.94]}
    samples=[[v*t for v in x] for x in cases.values() for t in (.25,.5,.75,1.)]
    from itertools import product
    paths=read('evidence/torque-paths.json')
    indices={k:list(range(len(v))) for k,v in paths.items()}
    samples+=list(map(list,product([-6,0,6],[-7,32],[-32,42])))
    seen={tuple(np.round(s,8)) for s in samples}
    for mode,idx in indices.items():
        for i in idx:
            for pose in paths[mode][i]['q'].values():
                if tuple(np.round(pose,8)) not in seen:
                    samples.append(pose);seen.add(tuple(np.round(pose,8)))
    audit.angles=samples
    audit.fk_states=[fk(x) for x in samples]
    m,u,sig=loadUnit()
    q=qualify(u,m,unit_check(m,u,sig,False),'Module')
    fm=Frame().make();f,fsig=bodies('frame',fm.meta)
    z=qualify(f,fm,whole(u,m,f),'Chassis')
    envelope={}
    for k,(O,S) in stations.items():
        bounds=[];groups=partitions(u,m)
        for v in [fk(x) for x in angles]+audit.fk_states:
            for g,(names,bb,*_) in groups.items():
                r=v[g][:,:3]
                t=v[g][:,3]
                c=(bb[:,:3]+bb[:,3:])/2
                d=(bb[:,3:]-bb[:,:3])/2
                centers=O+(c@r.T+t)*S
                sizes=d@np.abs(r.T)
                bounds.append([(centers-sizes).min(0),(centers+sizes).max(0)])
        envelope[k]=[np.min(bounds,0)[0],np.max(bounds,0)[1]]
    gaps={}
    for a,b in combinations(stations,2):
        lo,hi=envelope[a];p,q2=envelope[b]
        gaps[a+'-'+b]=round(float(np.maximum(lo-q2,p-hi).max()),4)
    print('Inter-leg bounding box separation (mm)',gaps,flush=True)
    dump('evidence/trials.json',dict(extra_degrees=cases,indices=indices,path_sha256=digest(D/'evidence/torque-paths.json'),samples=samples,leg=q,world=z,clear=q['clear'] and z['clear'],phase_box_gap_mm=gaps,unit_sha256=sig,frame_sha256=fsig))

