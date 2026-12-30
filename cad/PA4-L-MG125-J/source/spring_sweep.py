"""Spring installation and interference audit for the four identical leg modules.

Run after leg_merge_e.py and pose preparation. The frame and other modules are
covered by crosscheck.py. Here a displacement bound covers motion *between*
joint keys, including elastic length changes. Inputs are in mm and degrees.
"""
from crosscheck import D,E,POSES,STATIONS,TOUCH_MM,VOLUME_LIMIT_MM3,load,read,dump,digest
from pose import springs,fk125,R0,RC,H0,HC,K0,KC,RAT,pos
from itertools import combinations
from functools import lru_cache
import time
import numpy as np

NODES={'Roll':('RTie','RLever'),'Knee':('HTie','KTie')}
PLANAR={'Thigh':(H0,1,1.),'Crank':(K0,2,1.),'HInput':(HC,1,RAT['H']),'KInput':(KC,2,RAT['K'])}
DISTAL={'Shin','Link','Rocker','Coupler'}
def xyz(mesh):
    return np.array(mesh.to_mesh64().vert_properties[:,:3],dtype=float)
def close(a,b,tol=2.e-5):
    assert np.max(np.abs(np.asarray(a)-b))<tol,(a,b)
def installation(meshes,groups):
    """Verify the real mesh rings, bolt heads and tapped seats along each eye axis."""
    f=read(E/'leg-fasteners.json')
    items={b['id']:b for b in f['bolts']}
    taps={t['key']:t for t in read(E/'leg-tap.json')}
    checked={};hardware={};contacts={}
    for label,axis,a,b,level,g0,g1 in springs:
        radius,wire=(5.,1.1) if label=='Roll' else (6.,1.4)
        offset=radius-wire-3.
        v=np.subtract(pos(axis,level,b),pos(axis,level,a))
        for j,(key,pt,group) in enumerate(zip(NODES[label],(a,b),(g0,g1))):
            center=np.array(pos(axis,level,pt))
            eye_center=center+v*((1-2*j)*offset/np.linalg.norm(v))
            screw,tap=items['B_'+key],taps[key]
            direction=np.array(screw['axis'],float)
            assert screw['receiver']==tap['part'] and screw['length']==tap['length']
            assert direction['XYZ'.index(axis)] in (-1,1)
            close(direction,tap['s'])
            face=np.array(tap['p'])
            head=np.array(screw['top'])+screw['head_height']*direction
            close(face-head,tap['grip']*direction)
            distance=float((face-center)@direction)
            close(face-center,distance*direction)
            assert distance>0 and groups[tap['part']]==group
            def dims(n,origin=center):
                points=xyz(meshes[n])-origin
                along=points@direction
                radius=np.linalg.norm(points-np.outer(along,direction),axis=1)
                return np.array([along.min(),along.max(),radius.min(),radius.max()])
            def hardware_dims(n):
                assert groups[n]==group
                hardware[n]=label
                return dims(n)
            eye_name=f'{label}_Eye{j}'
            eye=dims(eye_name,eye_center)
            lift,lower,pin,upper=(hardware_dims(key+'_'+s) for s in ('Lift','Lower','Pin','Upper'))
            shaft=hardware_dims(screw['id'])
            receiver=tap['part']
            close(pin,[-1.,1.,1.53,3.])
            close(lower,[1.,1.5,1.53,radius])
            close(upper,[-1.5,-1.,1.53,radius])
            close(lift,[1.5,distance,1.53,3.])
            close(eye,[-wire/2,wire/2,radius-wire,radius])
            close(shaft[:2],[upper[0]-screw['head_height'],upper[0]+screw['length']])
            close(shaft[1]-distance,tap['length']-tap['grip'])
            # All necks and coils start beyond the maximum radius of any
            # hardware. The eye remains between the two washers. The bolt
            # (including its head) lies radially inside the loaded eye.
            assert shaft[3]<pin[3] and receiver in meshes
            axial=pin[1]-eye[1]
            radial=eye[2]-pin[3]
            retained=upper[3]-eye[2]
            tip=min(shaft[1]-distance,tap['depth'])
            assert tip>=5.9
            assert min(axial,radial,retained,tip)>0,(key,axial,radial,retained,tip)
            close(radial,offset)
            # An eye bears on the pin throughout the stroke. Tessellated
            # circles can overlap at tangency. Use the fitted radii above.
            contacts[eye_name]=key+'_Pin'
            checked[key]=dict(parent=tap['part'],pin_center_mm=center.tolist(),
                              eye_center_neutral_mm=eye_center.tolist(),eye_id_mm=2*eye[2],
                              eye_od_mm=2*eye[3],eye_thickness_mm=2*eye[1],pin_od_mm=2*pin[3],
                              loaded_eye_offset_mm=offset,axial_clearance_per_side_mm=axial,
                              retaining_washer_radial_overlap_mm=retained,lift_mm=lift[1]-lift[0],
                              bolt_mm=screw['length'],grip_mm=tap['grip'],thread_engagement_mm=tip)
    assert len(hardware)==20
    return checked,hardware,contacts

def intervals(poses):
    # Time reversal or a mirrored leg visits the same set of placements.
    zero=(0.,0.,0.)
    segments={(zero,zero):('neutral','FR',0)}
    for mode,seq in poses.items():
        for k in STATIONS:
            q=[tuple(row[k]) for row in seq]
            for i,(a,b) in enumerate(zip(q,q[1:])):
                segments.setdefault(tuple(sorted((a,b))),(mode,k,i))
    return np.asarray(list(segments)),list(segments.values())

@lru_cache(maxsize=8192)
def local(q):
    # Undo the common HAA motion. Now every planar link stays in a fixed Y slab.
    t=fk125(q);h=t['Hip']
    return {g:h[:,:3].T@np.column_stack((m[:,:3],m[:,3]-h[:,3])) for g,m in t.items()}

def levers(g,points):
    """Bound displacement of a rigid body by |angular change in radians| dot c."""
    c=np.zeros(3)
    if g in ('Base','RInput'):
        o=R0 if g=='Base' else RC
        r=np.linalg.norm(points[:,1:]-o,axis=1).max()
        c[0]=r if g=='Base' else r*(1+RAT['R'])+np.linalg.norm(np.subtract(R0,RC))
    elif g in PLANAR:
        o,i,f=PLANAR[g]
        c[i]=f*np.linalg.norm(points[:,[0,2]]-o,axis=1).max()
    else:
        assert g=='Hip' or g in DISTAL,g
    return c

def spring_bounds(meshes,groups,matrices,half):
    """Bound each flexible part in the plane normal to the pin axis.

    A material point in a coil is a fraction of the pin-to-pin segment plus a
    fixed offset in a basis rotating with its direction. The same holds at
    either hook (fraction 0 or 1). For spans v,w no shorter than L, the unit
    direction rotates by a chord <= |v-w| / L.
    """
    bounds={};sections={};owners={}
    for label,ax,a,b,level,g0,g1 in springs:
        p,r=np.array([pos(ax,level,v) for v in (a,b)],float)
        d=r-p;length=np.linalg.norm(d);u=d/length
        c0,c1=levers(g0,p[None]),levers(g1,r[None])
        m0,m1=matrices[g0],matrices[g1]
        diff=m1@np.r_[r,1.]-m0@np.r_[p,1.]
        spans=np.linalg.norm(diff,axis=1)
        lower=float((spans-half@(c0+c1)).min())
        assert lower>0
        coil=label+'_Spring'
        points=xyz(meshes[coil])-p
        z=points@u
        start,stop=z.min(),z.max()
        close(start,length-stop)
        assert 0<2*start<lower
        rad=float(np.linalg.norm(points-np.outer(z,u),axis=1).max())
        close(rad,5. if label=='Roll' else 6.)
        assert start>rad
        sections[label]=dict(od_mm=2*rad,coil_end_inset_mm=start,
                             span_lower_bound_mm=lower,span_upper_bound_mm=float((spans+half@(c0+c1)).max()))
        for j,n in enumerate([coil+'End0',coil+'End1',coil]):
            owners[n]=label
            if j<2:
                eye=f'{label}_Eye{j}'
                close(matrices[eye],matrices[n])
                anchor=(p,r)[j]
                close(matrices[n]@np.r_[anchor,1.],(m0,m1)[j]@np.r_[anchor,1.])
                close(matrices[n][:,:,:3]@u,diff/spans[:,None])
                owners[eye]=label
                neck=(xyz(meshes[n])-anchor)@(u*(1-2*j))
                assert neck.min()>rad
                close(neck.max(),start)
                offset=max(np.linalg.norm(xyz(meshes[k])-anchor,axis=1).max() for k in (n,eye))
                assert np.linalg.norm(xyz(meshes[eye])-anchor,axis=1).max()<start
                c=(c0,c1)[j]
            else:
                offset=np.hypot(start,rad)
                c=np.maximum(c0,c1)
                for point,anchor,sign in [(p+u*start,p,1),(r-u*start,r,-1)]:
                    endmat=m0 if sign>0 else m1
                    expected=endmat@np.r_[anchor,1.]+sign*start*diff/spans[:,None]
                    close(matrices[n]@np.r_[point,1.],expected)
            bounds[n]=c+(offset/lower)*(c0+c1)
            if j<2:bounds[eye]=bounds[n]
    return bounds,sections,owners

class Envelope:
    """Global box for the complete path. Nonlinear links only use axial separation."""
    def __init__(self,n,g,mesh,T,half,bounds):
        self.name=n
        self.mesh=mesh
        self.group=g
        box=np.array(mesh.bounding_box()).reshape(2,3)
        if g in DISTAL:
            self.lo=np.array([-np.inf,box[0,1],-np.inf])
            self.hi=np.array([np.inf,box[1,1],np.inf])
            return
        self.c=bounds[n] if n in bounds else levers(g,xyz(mesh))
        center=T@np.r_[box.mean(axis=0),1.]
        radius=np.abs(T[:,:,:3])@((box[1]-box[0])*.5)
        mask=np.array([0.,1.,1.]) if g in ('Base','RInput') or g.startswith('Roll_') else np.array([1.,0.,1.])
        reach=radius+np.outer(half@self.c,mask)
        self.lo=(center-reach).min(axis=0)
        self.hi=(center+reach).max(axis=0)

def check_pair(a,b,segments,labels,counts,findings):
    if np.any(np.minimum(a.hi,b.hi)-np.maximum(a.lo,b.lo)<=TOUCH_MM):return
    label=a.name+' / '+b.name
    assert a.group not in DISTAL and b.group not in DISTAL,('Check axial separation',label)
    counts['candidates']+=1
    if a.group==b.group or not (a.c+b.c).any():
        counts['rigid_pairs']+=1
        body=a.mesh.real()^b.mesh.real()
        assert body.status().name=='NoError',label
        if body.volume()>=VOLUME_LIMIT_MM3:findings[label]=dict(volume_mm3=body.volume(),rigid=True)
        return
    # For an entire segment to be clear, the initial gap must exceed the
    # maximum relative displacement of *any* two material points on that segment.
    # The same inequality also certifies all other segments inside the bound.
    coefficients=np.deg2rad(a.c+b.c)
    mid=segments.mean(axis=1)
    budget=np.abs(segments[:,1]-mid)@coefficients
    ids=np.arange(len(mid))
    depth=0
    while len(ids):
        pending=np.ones(len(mid),bool)
        for j in np.argsort(-budget):
            if not pending[j]:continue
            q=tuple(mid[j])
            m=local(q)
            x=a.mesh.transform(m[a.group]);y=b.mesh.transform(m[b.group])
            gap=x.min_gap(y,max(3.,budget[j]+.1))
            counts['gap_queries']+=1
            safe=.995*gap-1.e-5
            if safe<=0:
                body=x^y
                assert body.status().name=='NoError',label
                counts['booleans']+=1
                findings[label]=dict(volume_mm3=body.volume(),gap_mm=gap,where=labels[ids[j]],q_deg=q,
                                     unresolved=body.volume()<VOLUME_LIMIT_MM3)
                return
            near=np.flatnonzero(pending)
            delta=np.abs(mid[near]-q)@coefficients
            pending[near[delta+budget[near]<safe]]=False
        if not pending.any():break
        if depth>=12:
            findings[label]=dict(unresolved=True,where=labels[ids[np.argmax(pending)]])
            return
        counts['bisected']+=int(pending.sum())
        ids=np.repeat(ids[pending],2)
        p=segments[pending]
        halves=np.stack((p[:,0],mid[pending],mid[pending],p[:,1]),axis=1)
        segments=halves.reshape(-1,2,3)
        mid=segments.mean(axis=1)
        budget=np.abs(segments[:,1]-mid)@coefficients
        depth+=1

def run():
    begin=time.monotonic()
    sources=[POSES,E/'leg-meta.json',E/'leg.json',E/'leg-fasteners.json',D/'source/elastic.py',D/'source/pose.py']
    hashes={f.name:digest(f) for f in sources}
    meshes=load('leg')
    groups={k:v.get('anim',v['group']) for k,v in read(E/'leg-meta.json').items()}
    installation_report,hardware,contacts=installation(meshes,groups)
    poses=read(POSES)
    segments,labels=intervals(poses)
    print('Distinct joint segments incl. neutral',len(segments),flush=True)
    mid=segments.mean(axis=1)
    half=np.deg2rad(np.abs(segments[:,1]-mid))
    states=[local(tuple(q)) for q in mid]
    matrices={g:np.array([t[g] for t in states]) for g in states[0]}
    bounds,sections,owners=spring_bounds(meshes,groups,matrices,half)
    target=owners.keys()|hardware.keys()
    assert len(target)==30
    parts=[Envelope(n,groups[n],m,matrices[groups[n]],half,bounds) for n,m in meshes.items()]
    counts=dict(pairs=0,axisymmetric_fit_checks=0,candidates=0,rigid_pairs=0,gap_queries=0,booleans=0,bisected=0)
    findings={}
    for a,b in combinations(parts,2):
        if a.name not in target and b.name not in target:continue
        if a.name in owners and owners[a.name]==owners.get(b.name):continue
        counts['pairs']+=1
        # installation() and spring_bounds() certify these by the measured
        # radial and axial envelopes at the pins, including intended tangency.
        if ((a.name in owners and owners[a.name]==hardware.get(b.name)) or
            (b.name in owners and owners[b.name]==hardware.get(a.name))):
            counts['axisymmetric_fit_checks']+=1
            continue
        tick=time.monotonic()
        check_pair(a,b,segments,labels,counts,findings)
        if time.monotonic()-tick>.5:print(a.name,b.name,counts,round(time.monotonic()-tick,2),flush=True)
        if findings.get(a.name+' / '+b.name):print(a.name,b.name,'requires inspection',flush=True)
    assert hashes=={f.name:digest(f) for f in sources}
    report=dict(scope='Installed springs and attachment hardware against leg solids. Excludes pairs internal to one spring. Identical modules and mirror images share the same local audit.',
                method='Analytic axisymmetric fits at pins. Affine coil envelope and rigid display meshes in hip coordinates. Linear joint interpolation, angular displacement bounds, axial separation and adaptive minimum-gap checks. Nominal geometry only. Frame and other legs checked separately.',
                skip_touch_mm=TOUCH_MM,rigid_volume_threshold_mm3=VOLUME_LIMIT_MM3,sha256=hashes,
                modes={k:len(v)-1 for k,v in poses.items()},leg_intervals=sum(4*(len(v)-1) for v in poses.values()),
                unique_segments_inc_neutral=len(segments),components_tested=len(target),
                leg_bodies=len(meshes),mounts=installation_report,sections=sections,
                analytical_eye_contacts=contacts,checks=counts,findings=findings)
    dump('spring-sweep.json',report)
    print(counts,findings,'seconds',round(time.monotonic()-begin,2),flush=True)
    assert not findings

if __name__=='__main__':run()
