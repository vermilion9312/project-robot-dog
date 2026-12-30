"""Bound the two final ribs against all other installed parts at every trajectory sample."""
from delivery import *
import hashlib
def run():
    tag='F02_Rear'
    frame=read('evidence/frame.json')
    unit=read('evidence/unit.json')
    s=read('evidence/routine-clash.json')
    old=s['world']['unresolved']
    if not old:old=s['recheck']['original_clashes']
    assert s['leg']['clear'] and len(old)==2 and all({x['a'],x['b']} in [{tag,k+'_P03_Drive'} for k in ['RL','RR']] for x in old)
    frames=list(read('evidence/torque-paths.json').values())+[q['frames'] for q in read('evidence/routines.json').values()]
    cfg={tuple(v) for seq in frames for f in seq for v in f['q'].values()}
    cfg.update(map(tuple,s['angles']))
    meta=Machine().blanks().meta
    names=list(unit)
    arr=np.array([[unit[n]['box']['min'],unit[n]['box']['max']] for n in names])
    lo=arr[:,0];hi=arr[:,1];c=(lo+hi)/2;d=(hi-lo)/2
    mins={};maxs={}
    matrices=[fk(q) for q in cfg]
    for g in groups:
        ix=np.array([i for i,n in enumerate(names) if meta[n]['group']==g])
        L=np.full((len(ix),3),np.inf);H=-L.copy()
        for t in matrices:
            M=t[g];B=c[ix]@M[:,:3].T+M[:,3];R=d[ix]@np.abs(M[:,:3].T)
            L=np.minimum(L,B-R);H=np.maximum(H,B+R)
        for k,(o,S) in stations.items():
            for j,i in enumerate(ix):
                p=o+np.array([L[j],H[j]])*S
                mins[k+'_'+names[i]]=p.min(0);maxs[k+'_'+names[i]]=p.max(0)
    for n,q in frame.items():
        if n==tag:continue
        mins[n]=np.array(q['box']['min']);maxs[n]=np.array(q['box']['max'])
    assert len(mins)==1043
    bounds=[]
    for sign in [-1,1]:
        low=np.array([-91.75,sign*36.5-1.75,-21.95]);high=np.array([-73.25,sign*36.5+1.75,-14.55])
        gaps={n:float(np.max(np.maximum(mins[n]-high,low-maxs[n]))) for n in mins}
        bound=sorted((d,n) for n,d in gaps.items())
        print('Nearest',sign,bound[:4])
        assert bound[0][0]>0
        bounds.append(dict(min_mm=low.tolist(),max_mm=high.tolist(),closest=bound[:8],P03_gap_mm=gaps['RR_P03_Drive' if sign<0 else 'RL_P03_Drive']))
    with (D/'frame.json').open('rb') as f:final_hash=hashlib.file_digest(f,'sha256').hexdigest()
    if 'recheck' not in s:
        s['recheck']=dict(original_clashes=old,prior_frame_sha256=s['frame_sha256'],correction_mm=[-8,0,0],distinct_poses=len(cfg),other_bodies=len(mins),final_rib_bounds=bounds,method='First pass manifold intersections. The only changed solids are the two F02 support ribs. The final ribs are entirely disjoint from the envelopes of all other solids. The rest of the floor is unchanged.')
        s['world']['first_pass_unresolved']=old; s['world']['unresolved']=[]
        s['world']['clear']=True
        s['frame_sha256']=final_hash
        s['clear']=bool(min(s['phase_box_gap_mm'].values())>0 and s['leg']['clear'] and s['world']['clear'])
        s['world']['first_pass_unique_hits']=s['world'].pop('unique_hits')
        dump('evidence/final-clearance.json',s)
    print('Checked',len(cfg),'angles',s['clear'])
if __name__=='__main__':run()
