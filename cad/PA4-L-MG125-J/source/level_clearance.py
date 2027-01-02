"""Check rigid intra-leg pairs on each rebalanced motion in the neutral leg frame."""
import json, math, time
from collections import Counter
from itertools import product, combinations
import numpy as np
from crosscheck import E, POSES, STATIONS, load, read, digest, Manifold, TOUCH_MM, VOLUME_LIMIT_MM3
from spring_sweep import local

def relative(a,b):
    R=a[:,:,:3].transpose(0,2,1)
    return np.concatenate((R@b[:,:,:3],R@(b[:,:,3:]-a[:,:,3:])),axis=2)

class Shape:
    def __init__(self,mesh):
        self.mesh=mesh
        self.box=np.array(mesh.bounding_box()).reshape(2,3)
        self.center=self.box.mean(0)
        self.radius=self.box[1]-self.center
        self.corners=np.array([(*x,1.) for x in product(*self.box.T)]).T
        self.radii=[np.linalg.norm((mesh.points-self.center)[:,np.arange(3)!=i],axis=1).max() for i in (0,1)]
    def moved(self,t):
        c=t[:,:,:3]@self.center+t[:,:,3]
        r=np.abs(t[:,:,:3])@self.radius
        return np.stack([c-r,c+r],axis=1)

def overlaps(box,track):
    depth=np.minimum(box[1],track[:,1])-np.maximum(box[0],track[:,0])
    return np.min(depth,1)>TOUCH_MM

def volume(s):
    v=s.volume()
    assert s.status().name=='NoError',s.status()
    return max(v,0.)

def cylinder_cover(fixed,moving,T,axis):
    # All members preserve this axis. Every moving point projects within the
    # body's maximum vertex radius of its (moving) box centre. Bound that path
    # by a second disk, then circumscribe both radii with a 64-sided prism.
    e=np.eye(3)[axis]
    c=T[:,:,:3]@moving.center+T[:,:,3]
    origin=(c.min(0)+c.max(0))*.5
    r=moving.radii[axis]+np.linalg.norm(c-origin,axis=1).max()
    if r>23:return False
    r=(r+.0001)/math.cos(math.pi/64)
    lo=c[:,axis].min()-moving.radius[axis]-.0001
    hi=c[:,axis].max()+moving.radius[axis]+.0001
    origin[axis]=lo
    u=np.roll(e,1)
    prism=Manifold.cylinder(hi-lo,r,r,64).transform(np.column_stack([u,np.cross(e,u),e,origin]))
    result=fixed.mesh.real()^prism
    volume(result)
    return result.is_empty()

def run(mode="levelWalk"):
    start=time.monotonic()
    sources=[E/'leg.json',E/'leg-meta.json',POSES]
    hashes={p.name:digest(p) for p in sources}
    rows=read(POSES)[mode]
    assert len(rows)==97 and all(set(q)==set(STATIONS) for q in rows)
    states={}
    for i,row in enumerate(rows):
        for k,q in row.items():states.setdefault(tuple(q),[]).append((i,k))
    qs=list(states)
    meta=read(E/'leg-meta.json')
    groups={n:v.get('anim',v['group']) for n,v in meta.items() if not n.startswith(('Roll_','Knee_'))}
    src=load('leg')
    assert len(groups)==179 and len(src)==189
    shapes={n:Shape(src[n]) for n in groups}
    members={g:[n for n in groups if groups[n]==g] for g in sorted(set(groups.values()))}
    matrices={g:np.stack([local(q)[g] for q in qs]) for g in members}
    assert all(np.max(abs(m[:,:,:3].transpose(0,2,1)@m[:,:,:3]-np.eye(3)))<1e-10 for m in matrices.values())
    report={};hits={};totals=Counter()
    worst=0.
    for ga,gb in combinations(members,2):
        ab=relative(matrices[ga],matrices[gb])
        ba=relative(matrices[gb],matrices[ga])
        # Equal relative placements are shared even when common roll differs.
        key=np.round(ab,10).reshape(len(ab),12)
        _,ids=np.unique(key,axis=0,return_index=True)
        ab,ba=ab[ids],ba[ids]
        axis=next((i for i in (0,1) if np.max(abs(ab[:,:,i]-np.eye(3)[i]))<1e-10),None)
        boxes_a={n:shapes[n].moved(ba) for n in members[ga]}
        boxes_b={n:shapes[n].moved(ab) for n in members[gb]}
        counts=Counter()
        for x,y in product(members[ga],members[gb]):
            a,b=shapes[x],shapes[y]
            counts['body_pairs']+=1
            counts['unique_relative_placements']+=len(ids)
            valid=np.flatnonzero(overlaps(a.box,boxes_b[y])&overlaps(b.box,boxes_a[x]))
            counts['box_separated']+=len(ids)-len(valid)
            if not len(valid):continue
            counts['candidate_pairs']+=1
            forward,reverse=ab[valid],ba[valid]
            if axis is not None and len(valid)>3:
                if a.radii[axis]<b.radii[axis]:
                    covered=cylinder_cover(b,a,reverse,axis)
                else:covered=cylinder_cover(a,b,forward,axis)
                if covered:
                    counts['cylinder_separated']+=len(valid)
                    continue
            # Compute displacement in both reference frames. In either one
            # the affine difference reaches its maximum over a box at a corner.
            d1=forward@b.corners;d2=reverse@a.corners
            remain=np.arange(len(valid))
            fixed,moving,track=(a,b,forward) if len(a.mesh.tri)>len(b.mesh.tri) else (b,a,reverse)
            base=fixed.mesh.real()
            try_gap=len(valid)>3 and not ('Sector' in x+y and 'Pinion' in x+y)
            while len(remain):
                j=remain[len(remain)//2]
                remain=remain[remain!=j]
                moved=moving.mesh.transform(track[j])
                common=base^moved
                v=volume(common)
                counts['boolean_checks']+=1
                worst=max(worst,v)
                if v>=VOLUME_LIMIT_MM3:
                    label=x+' / '+y
                    q=qs[ids[valid[j]]]
                    if label not in hits or v>hits[label]['volume_mm3']:
                        hits[label]=dict(volume_mm3=v,angles_deg=q,frame_station=states[q])
                        print('Overlap',label,v,states[q],flush=True)
                if try_gap and common.is_empty() and len(remain):
                    gap=base.min_gap(moved,4.)
                    counts['gap_checks']+=1
                    if gap>.001:
                        dist=np.minimum(*(np.linalg.norm(u[remain]-u[j],axis=1).max(1) for u in (d1,d2)))
                        keep=dist>=.98*gap-.0001
                        counts['gap_separated']+=int((~keep).sum())
                        remain=remain[keep]
                    if gap<.1 and counts['gap_checks']>1:try_gap=False
        assert counts['unique_relative_placements']==sum(counts[k] for k in ('box_separated','cylinder_separated','boolean_checks','gap_separated'))
        totals.update(counts)
        report[ga+' / '+gb]=dict(counts)
        if counts['candidate_pairs']:
            print(round(time.monotonic()-start,1),ga,gb,'pairs',counts['candidate_pairs'],
                  'Boolean',counts['boolean_checks'],'gap',counts['gap_separated'],'prism',counts['cylinder_separated'],flush=True)
    assert hashes=={p.name:digest(p) for p in sources}
    result=dict(motion=mode,frames=len(rows),station_placements=len(rows)*len(STATIONS),
        distinct_angle_triples=len(qs),rigid_leg_bodies=len(shapes),sha256=hashes,counts=dict(totals),
        group_pairs=report,intersections=hits,max_mesh_overlap_mm3=worst,threshold_mm3=VOLUME_LIMIT_MM3,
        box_touch_threshold_mm=TOUCH_MM,seconds=round(time.monotonic()-start,3),
        scope='Intra-leg SolidCraft meshes at the listed poses. Same rigid group pairs omitted. Flexible springs, inter-module checks, interpolation, tolerance and physical deflection outside this test.',
        method='Common placement and reflection cancel. Relative transforms shared to 10 decimals. Opposing local boxes, empty intersections with circumscribed axial prisms, and empty intersection plus a displacement bound in either relative frame certify separation. Remaining poses use mesh Boolean volume.')
    (E/('level-clearance.json' if mode=='levelWalk' else mode+'-clearance.json')).write_text(json.dumps(result,indent=1),encoding='utf8')
    print(result['seconds'],totals,'hits',len(hits),flush=True)
    assert not hits,hits

if __name__=='__main__':
    import sys
    for name in (sys.argv[1:] or list(read(E/'gait-report.json')['footAdvance_mm'])):
        assert name in read(E/'gait-report.json')['footAdvance_mm']
        run(name)
