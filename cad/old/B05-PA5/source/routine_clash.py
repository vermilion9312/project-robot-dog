"""Sample angles at motion extrema and test station envelopes for every pose."""
import collisions as audit
from collisions import *
from frame import Frame
if __name__=='__main__':
    path=D/'evidence'/'gait.json'
    src={'walk':dict(frames=read('evidence/gait.json')['walk'])}
    selected=[];indices={};seen=set();allq=[]
    for name,entry in src.items():
        seq=entry['frames']
        qs=np.asarray([list(f['q'].values()) for f in seq])
        allq.extend(qs.reshape(-1,3).tolist())
        # For each motion examine extrema of each axis and two flexion diagonals.
        samples=[]
        for coord in [qs[:,:,i] for i in range(3)]+[qs[:,:,1]+qs[:,:,2],qs[:,:,1]-qs[:,:,2]]:
            for idx in (coord.argmin(),coord.argmax()):samples.append(divmod(int(idx),4))
        samples.extend((int((len(seq)-1)*s/8),s%4) for s in range(8))
        indices[name]=[]
        for i,j in samples:
            q=qs[i,j];k=tuple(q.round(6))
            if k not in seen:seen.add(k);selected.append(q.tolist())
            indices[name].append([i,list(seq[i]['q'])[j]])
    if 'quick' not in sys.argv:
        selected=[list(v) for v in dict.fromkeys(tuple(x) for x in allq)]
    selected=[[0,0,0]]+selected
    from gait import desired, WIDTH,SECONDS
    dense=np.asarray([[q for q in desired(i*4*WIDTH/(50*SECONDS))['q'].values()] for i in range(int(50*SECONDS)+1)])
    for i in range(3):
        for j in (dense[:,:,i].argmin(),dense[:,:,i].argmax()):
            selected.append(dense.reshape(-1,3)[j].tolist())
    allq.extend(dense.reshape(-1,3).tolist())
    selected=[list(v) for v in dict.fromkeys(tuple(x) for x in selected)]
    audit.angles=selected
    audit.fk_states=[fk(x) for x in selected]
    print('Testing',len(selected),'angles',flush=True)
    m,u,sig=loadUnit()
    leg=qualify(u,m,unit_check(m,u,sig,False),'Module')
    fm=Frame().make();f,fsig=bodies('frame',fm.meta)
    z=qualify(f,fm,whole(u,m,f),'Chassis')
    # Rectangular envelopes of the union over all actual angles. These are
    # conservative for arbitrary phase and invariant to body rotation.
    envelope={}
    parts=partitions(u,m)
    transforms=[fk(x) for x in allq]
    bounds=[]
    for g,(names,bb,*_) in parts.items():
        t=np.stack([v[g] for v in transforms])
        c=(bb[:,:3]+bb[:,3:])/2;d=(bb[:,3:]-bb[:,:3])/2
        centers=t[:,:,:3]@c.T+t[:,:,3,None];extent=np.abs(t[:,:,:3])@d.T
        bounds.append([(centers-extent).min((0,2)),(centers+extent).max((0,2))])
    for k,(o,s) in stations.items():
        a=o+s*np.asarray(bounds)
        envelope[k]=[a.min((0,1)),a.max((0,1))]
    gaps={}
    for a,b in combinations(stations,2):
        lo,hi=envelope[a];p,q=envelope[b]
        gaps[a+'-'+b]=round(float(np.maximum(lo-q,p-hi).max()),4)
    clear=leg['clear'] and z['clear'] and min(gaps.values())>0
    print('All legs',gaps,'sampled clear',clear,flush=True)
    dump('evidence/routine-clash.json',dict(indices=indices,path_sha256=digest(path),
         angles=selected,leg=leg,world=z,clear=clear,phase_box_gap_mm=gaps,unit_sha256=sig,frame_sha256=fsig))
    assert clear
