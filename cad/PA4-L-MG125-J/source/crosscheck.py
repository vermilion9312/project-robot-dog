"""Cross-module mesh checks for the installed assembly and all HTML keyframes.

Use python -B source/crosscheck.py after exporting the frame and leg snapshots and preparing poses.json.
Intra-leg and intra-frame checks are separate. A conservative per-frame swept AABB
filter eliminates disjoint pairs. The narrow phase computes intersected polyhedral
volumes, including spring transformations. This is a discrete rigid-geometry check.
"""
from full_native import D,STATIONS,OUT,read,dump,digest
POSES=D/"evidence/poses.json"
from pose import fk125
from manifold3d import Manifold,Mesh64
from itertools import combinations,product
from functools import lru_cache
import numpy as np
import sys,time

E=D/'evidence'
VOLUME_LIMIT_MM3=.001
TOUCH_MM=1.e-6
def bodies(path):
    # Stream individual CAD bodies to bound peak commit for the four-station run.
    import mmap, re, json
    with path.open("rb") as handle, mmap.mmap(handle.fileno(),0,access=mmap.ACCESS_READ) as buf:
        start=buf.find(b'"bodies":[')
        assert start>=0
        ids=[m.start() for m in re.compile(rb'\{"name":"[^"]+","material":').finditer(buf,start)]
        assert ids
        dec=json.JSONDecoder()
        for a,b in zip(ids,ids[1:]+[len(buf)]):
            yield dec.raw_decode(buf[a:b].decode('utf8'))[0]
class CachedMesh:
    # Keep triangle arrays and exact bounds. Reconstruct manifold acceleration
    # structures for only the active candidate solids on memory-limited hosts.
    def __init__(self,b,label):
        self.name=b['name']
        self.points=np.asarray(b['positions'],float)
        self.tri=np.asarray([t for face in b['faces'] for t in face['triangles']],np.uint64)
        m=self.real()
        self.bounds=m.bounding_box()
        assert m.status().name=='NoError' and m.volume()>0,(label,self.name,m.status())
    @lru_cache(maxsize=18)
    def real(self):
        data=Mesh64(vert_properties=self.points,tri_verts=self.tri)
        data.merge()
        return Manifold(data)
    def bounding_box(self):return self.bounds
    def transform(self,t):return self.real().transform(t)
    def to_mesh64(self):return self.real().to_mesh64()
    def __getattr__(self,k):return getattr(self.real(),k)
def load(label):
    return {b['name']:CachedMesh(b,label) for b in bodies(E/(label+'.json'))}
def tracks():
    poses=read(POSES)
    assert {'gaitCrawl','walk','gaitTrot','gaitPace','bound','gallop','crawl'} <= poses.keys()
    rows=[('neutral',0,{k:[0.,0.,0.] for k in STATIONS})]
    rows.extend((mode,i,row) for mode,seq in poses.items() for i,row in enumerate(seq))
    return rows
def dock_check():
    """Verify all sixteen through taps in the four leg frames."""
    bolts=read(E/'frame-fasteners.json')['bolts']
    taps=[a for a in read(E/'leg-tap.json')if a['key'].startswith('Mount')]
    used=set();report={}
    for bolt in bolts:
        if not bolt['id'].startswith('B_Dock'):continue
        station,n=bolt['receiver'].split('_',1)
        off,sign=STATIONS[station]
        axis=np.array(bolt['axis'])
        base=bolt['top']+axis*bolt['head_height']
        lateral,t=min(((float(np.linalg.norm(np.cross(off+sign*t['p']-base,axis))),t)for t in taps),key=lambda pr:pr[0])
        point=off+sign*t['p']
        assert n==t['part'] and (station,t['key'])not in used
        used.add((station,t['key']))
        assert np.allclose(sign*t['s'],axis) and bolt['length']==t['length']
        grip=float((point-base)@axis)
        entry=bolt['length']-grip
        assert lateral<1e-6 and abs(t['grip']-grip)<1e-6 and abs(entry-t['penetration'])<1e-6 and 5<=entry<t['depth'] and t['kind']=='insert'
        report[bolt['id']]=dict(receiver=bolt['receiver'],hole=t['key'],lateral_offset_mm=lateral,grip_mm=round(grip,4),penetration_mm=round(entry,4),engagement_mm=t['engagement'],insert=station+'_I_'+t['key'])
    assert len(used)==16
    return report
def roll_clearance(leg,frame,groups):
    """Gap from each complete roll spring installation to the torso, through ±6°."""
    from pose import springs,R0
    _,axis,a,b,_,g0,g1=next(s for s in springs if s[0]=='Roll')
    assert axis=='X' and (g0,g1)==('Base','Hip')
    names=[n for n in leg if n.startswith(('Roll_','RTie_','RLever_')) or n in
           {'B_RTie','B_RLever'}]
    assert len(names)==15
    # A moving pin advances by at most lever*angle. An offset along a
    # spring additionally moves by the change of the unit span times that
    # offset. Include the neck, eyes and coil radius in the offset bound.
    angles=np.linspace(-6.,6.,49)
    lever=np.linalg.norm(np.subtract(b,R0))
    span_min=np.linalg.norm(np.subtract(a,b))-lever*np.deg2rad(6.)
    assert span_min>14
    bound=lever*(1+np.hypot(7.,5.)/span_min)
    for n in names:
        if n.startswith('Roll_'):continue
        assert groups[n] in ('Base','Hip')
        if groups[n]=='Hip':
            vertex=leg[n].to_mesh64().vert_properties
            bound=max(bound,np.linalg.norm(vertex[:,1:3]-R0,axis=1).max())
    allowance=bound*np.deg2rad(angles[1]-angles[0])*.5
    rows=[('roll',i,{k:[x,0.,0.] for k in STATIONS}) for i,x in enumerate(angles)]
    body_names=list(frame)
    box=np.array([frame[n].bounding_box() for n in body_names])
    checked={}
    for k in STATIONS:
        transforms=world(k,rows)
        best=2.0
        closest=None
        for n in names:
            for i,t in enumerate(transforms[groups[n]]):
                if i and groups[n]=='Base':break
                m=leg[n].transform(t)
                bounds=np.array(m.bounding_box())
                lower=np.linalg.norm(np.maximum(0,np.maximum(box[:,:3]-bounds[3:],bounds[:3]-box[:,3:])),axis=1)
                for idx in np.flatnonzero(lower<best):
                    other=body_names[idx]
                    gap=m.min_gap(frame[other].real(),best)
                    if gap<best:
                        best=gap
                        closest=[k+'_'+n,other,float(angles[i])]
        print('Roll spring vs frame',k,'sampled gap',round(best,4),closest,flush=True)
        checked[k]=dict(min_sampled_gap_mm=best,closest_leg_body_frame_body_angle_deg=closest,
                        lower_bound_mm=max(0.,best-allowance))
    return dict(haa_deg=[-6.,6.],samples=len(angles),installation_bodies_per_leg=len(names),
                max_between_sample_deviation_mm=allowance,search_limit_mm=2.0,
                min_lower_bound_mm=min(item['lower_bound_mm'] for item in checked.values()),stations=checked)
@lru_cache(maxsize=10240)
def pose(q):
    return fk125(q)
def world(k,rows):
    """Map each leg's local neutral parts to world coordinates including reflection."""
    offset,sig=STATIONS[k]
    local=[pose(tuple(q[k])) for _,_,q in rows]
    values={}
    for name in local[0]:
        matrix=np.array([g[name] for g in local])
        matrix*=sig[None,:,None]
        matrix[:,:,3]+=offset
        values[name]=matrix
    return values
class Module:
    def __init__(self,key,meshes,groups,transforms):
        self.key=key
        self.names=list(meshes)
        self.meshes=meshes
        self.tracks={n:transforms[groups[n]] for n in self.names}
        low=[];high=[]
        for n in self.names:
            bounds=np.array(meshes[n].bounding_box()).reshape(2,3)
            matrix=self.tracks[n]
            r=matrix[:,:,:3]
            centers=r@bounds.mean(axis=0)+matrix[:,:,3]
            radii=np.abs(r)@((bounds[1]-bounds[0])*.5)
            low.append(centers-radii)
            high.append(centers+radii)
        self.lo=np.array(low)
        self.hi=np.array(high)
        self.low=self.lo.min(axis=1)
        self.high=self.hi.max(axis=1)
    def body_name(self,n):
        return (self.key+'_' if self.key!='frame' else '')+n
    def track(self,n,count):
        return np.broadcast_to(self.tracks[n],(count,3,4))
def pairs(a,b,rows):
    depth=np.minimum(a.high[:,None],b.high[None,:])-np.maximum(a.low[:,None],b.low[None,:])
    ia,ib=np.where(depth.min(axis=2)>TOUCH_MM)
    print('Candidate pairs',a.key,b.key,len(ia),flush=True)
    hit={}
    total=0
    booleans=0
    cases=0
    worst=0.
    for i,j in zip(ia,ib):
        overlap=np.minimum(a.hi[i],b.hi[j])-np.maximum(a.lo[i],b.lo[j])
        frames=np.flatnonzero(overlap.min(axis=1)>TOUCH_MM)
        if not len(frames):continue
        cases+=len(frames)
        x=a.names[i];y=b.names[j]
        u=a.track(x,len(rows))[frames]
        v=b.track(y,len(rows))[frames]
        # Equal poses reuse one Boolean. Matrix roundoff of 1e-10 is far below mesh tolerance.
        uv=np.round(np.concatenate([u,v],axis=1).reshape(len(frames),24),10)
        _,unique=np.unique(np.ascontiguousarray(uv).view(np.dtype((np.void,uv.dtype.itemsize*24))),return_index=True)
        total+=len(unique)
        label=a.body_name(x)+' / '+b.body_name(y)
        samples=np.sort(unique)
        prune=b.key=='frame' and len(samples)>64
        if prune:
            # For a fixed frame body, the closest gap at any tested pose bounds
            # permissible displacement of the moving solid. An affine change in
            # placement reaches its maximum displacement over a box at a corner.
            bounds=np.array(a.meshes[x].bounding_box()).reshape(2,3)
            corners=np.array([(*p,1.) for p in product(*bounds.T)])
            moved=u[samples]@corners.T
            pending=np.ones(len(samples),bool)
        for index,t in enumerate(samples):
            if prune and not pending[index]:continue
            booleans+=1
            ma=a.meshes[x].transform(u[t])
            mb=b.meshes[y].transform(v[t])
            body=ma^mb
            volume=body.volume()
            assert body.status().name=='NoError',(label,body.status())
            worst=max(worst,volume)
            if prune and body.is_empty():
                pending[index]=False
                gap=ma.min_gap(mb,2.)
                if gap>.001:
                    ids=np.flatnonzero(pending)
                    displacement=moved[ids]-moved[index]
                    close=((displacement*displacement).sum(axis=1).max(axis=1)<(.98*gap-.0001)**2)
                    pending[ids[close]]=False
            if volume<VOLUME_LIMIT_MM3:continue
            if label in hit and volume<=hit[label]['volume_mm3']:continue
            mode,frame,_=rows[frames[t]]
            if label not in hit:print('Overlap',label,round(volume,6),mode,frame,flush=True)
            hit[label]=dict(volume_mm3=volume,mode=mode,frame=frame,bbox=list(body.bounding_box()))
    print('Tested',a.key,b.key,total,'unique placements',len(hit),'hits',flush=True)
    return dict(candidate_pairs=len(ia),candidate_placements=cases,unique_placements=total,
                boolean_checks=booleans,covered_by_displacement_bound=total-booleans,
                swept_aabb_separation_lower_bound_mm=float(np.linalg.norm(np.minimum(depth,0),axis=2).min()),
                worst_mesh_intersection_mm3=worst,intersections=hit)
def run(leg_only=False):
    started=time.time()
    rows=tracks()
    print('Keyframes including neutral',len(rows),flush=True)
    files=[POSES,E/'leg-meta.json',E/'leg.json']+([] if leg_only else [E/'frame.json',E/'leg-fasteners.json',E/'frame-fasteners.json'])
    sig={p.name:digest(p) for p in files}
    meta=read(E/'leg-meta.json')
    groups={n:x.get('anim',x['group']) for n,x in meta.items()}
    leg=load('leg')
    assert leg.keys()==groups.keys()
    modules=[Module(k,leg,groups,world(k,rows)) for k in STATIONS]
    if not leg_only:
        frame=load('frame')
        modules.append(Module('frame',frame,{n:'Base' for n in frame},{'Base':np.eye(4)[None,:3,:]}))
    reports={}
    for a,b in combinations(modules,2):
        reports[a.key+'-'+b.key]=pairs(a,b,rows)
    del modules,a,b
    pose.cache_clear()
    import gc
    gc.collect()
    clearance={} if leg_only else roll_clearance(leg,frame,groups)
    assert sig=={p.name:digest(p) for p in files}
    nhits=sum(len(x['intersections']) for x in reports.values())
    summary=dict(keyframes_inc_neutral=len(rows),per_mode={mode:len(s) for mode,s in read(POSES).items()},
                 dock_alignment={} if leg_only else dock_check(),roll_to_frame=clearance,
                 method='Discrete transformed SolidCraft display meshes. Flexible spring path follows FK. Equivalent and conservatively bounded placements share Boolean evaluations. No continuous sweep, wiring, elastic deflection or as-printed tolerance check.',
                 skip_touch_mm=TOUCH_MM,min_volume_mm3=VOLUME_LIMIT_MM3,sha256=sig,
                 candidate_placements=sum(r['candidate_placements'] for r in reports.values()),
                 unique_placements=sum(r['unique_placements'] for r in reports.values()),
                 boolean_checks=sum(r['boolean_checks'] for r in reports.values()),
                 module_pairs=reports,overlapping_pairs=nhits)
    dump('cross-legs.json' if leg_only else 'cross-check.json',summary)
    print('Completed',len(reports),'module pairs in',round(time.time()-started,1),'s.',nhits,'overlapping body pairs',flush=True)
    if nhits:raise RuntimeError('Inspect overlapping solids in the cross-check report.')
    if clearance:assert clearance['min_lower_bound_mm']>0.,clearance
if __name__=='__main__':run('--legs' in sys.argv)

