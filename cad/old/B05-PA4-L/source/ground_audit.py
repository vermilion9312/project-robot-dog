"""World-space ground audit on every PA4-L support and swing pose, in mm.

The hypothetical rigid tread's tangential travel is separate from tracking
error of the support target. This measures slip demand, not actual friction.
"""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
from pathlib import Path
import hashlib,json,mmap
import numpy as np
from leg import Machine,rot,fk
from delivery import stations
D=Path(__file__).resolve().parents[1]
E=D/'evidence'

def sha(src):
    with src.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def vertices(src):
    # Same independent body position arrays as delivery.meshdata, without
    # allocating faces, which have no interior extrema of affine world Z.
    with src.open('rb') as fp,mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ) as mm:
        i=mm.find(b'"bodies":[')
        while True:
            key=b'"positions":[['
            p=mm.find(key,i)
            if p<0:break
            a=mm.rfind(b'"name":"',i,p)
            assert a>=0
            name=mm[a+8:mm.find(b'"',a+8)].decode()
            q=mm.find(b']]',p)
            v=np.fromstring(mm[p+len(key):q].replace(b'],[',b','),sep=',').reshape(-1,3)
            assert np.isfinite(v).all()
            yield name,v
            i=q+2

def pose_rows(frames):
    body=np.array([rot(f['pitch_deg'])@rot(f['roll_deg'],True) for f in frames])
    tr=np.array([f['shift'] for f in frames])
    out={'body':(body,tr)}
    for key,(o,s) in stations.items():
        seq=[fk(f['q'][key]) for f in frames]
        for g in seq[0]:
            v=np.array([m[g] for m in seq])
            cols=body@(s[None,:,None]*v[:,:,:3])
            shift=np.einsum('nij,nj->ni',body,o+s*v[:,:,3])+tr
            out[key,g]=cols,shift
    return out

def ground():
    paths=json.loads((E/'torque-paths.json').read_text('utf8'))
    floor=-168.
    frames=[f for key in ('sit','walk') for f in paths[key]]
    n=len(frames)
    assert n==162 and all(abs(f['roll_deg'])<1.e-8 for f in frames)
    matrices=pose_rows(frames)
    module=Machine().blanks().meta
    stat={}
    rigid={src:np.full(n,np.inf) for src in ['unit','frame']}
    who={src:np.full(n,'',dtype=object) for src in rigid}
    bad=[]
    soles={}
    for src in ['unit','frame']:
        file=D/(src+'.json')
        names=json.loads((E/(src+'.json')).read_text('utf8'))
        seen=set()
        for name,v in vertices(file):
            assert name not in seen and name in names
            seen.add(name)
            if name=='P19_Sole':
                for leg in stations:
                    rr,tt=matrices[leg,module[name]['group']]
                    lowest=np.argmin(rr[:,2]@v.T,axis=1)
                    high=np.einsum('ni,ni->n',rr[:,2],v[lowest])+tt[:,2]-floor
                    center=np.array([50.,-131.1,-155.])
                    origin=np.einsum('nij,j->ni',rr,center)+tt
                    # The ideal outer barrel is slightly faceted in the solid.
                    # Use its lowest actual vertex on each sample as a material
                    # point and difference the same local point over the next dt.
                    def slip(local):
                        return np.einsum('nij,nj->ni',np.diff(rr,axis=0),local)+np.diff(tt,axis=0)
                    d=(slip(v[lowest[:-1]])+slip(v[lowest[1:]]))*.5
                    soles[leg]=(origin,high,d)
                continue
            lo=v.min(0);hi=v.max(0);c=.5*(lo+hi);w=.5*(hi-lo)
            for leg in (stations if src=='unit' else ['']):
                rr,tt=matrices[(leg,module[name]['group']) if leg else 'body']
                axis=rr[:,2]
                bound=axis@c-np.abs(axis)@w+tt[:,2]-floor
                idx=np.where(bound<=np.maximum(rigid[src],0)+1.e-6)[0]
                if not len(idx):continue
                z=np.full(len(idx),np.inf)
                for a in range(0,len(v),5000):
                    z=np.minimum(z,np.min(axis[idx]@v[a:a+5000].T,axis=1))
                z+=tt[idx,2]-floor
                tag=(leg+'_' if leg else '')+name
                if z.min()<-1.e-5:bad.append([int(idx[z.argmin()]),tag,float(z.min())])
                take=z<rigid[src][idx];ii=idx[take]
                rigid[src][ii]=z[take];who[src][ii]=tag
        assert seen==set(names)
        if src=='unit':assert seen==set(module)
        stat[src]={'bodies':len(seen),'sha256':sha(file)}
        print(src,len(seen),'minimum non-TPU clearance',rigid[src].min(),flush=True)
    assert len(soles)==4
    results={}
    for mode,start in [('sit',0),('walk',len(paths['sit']))]:
        seq=paths[mode];count=len(seq);s=slice(start,start+count)
        out={'samples':count,'support_count_min':min(len(f['contacts']) for f in seq),'legs':{}}
        for tag in rigid:
            dist=rigid[tag][s];i=int(dist.argmin())
            out[tag+'_rigid_min']={'clearance_mm':float(dist[i]),'body':who[tag][s][i],'frame':i}
        for key,(origin,high,d) in soles.items():
            planted=np.array([key in f['contacts'] for f in seq])
            pairs=planted[:-1]&planted[1:]
            target=np.array([np.array(f['feet'][key])+f['shift'] for f in seq])
            step=np.diff(origin[s,:2],axis=0)
            material=d[start:start+count-1,:2][pairs]
            contact=high[s][planted]
            detail={
                'planted_samples':int(planted.sum()),
                'min_z_above_ground_mm':float(high[s].min()),
                'planted_gap_mm':[float(contact.min()),float(contact.max())],
                'peak_swing_mm':float(high[s].max()) if mode=='walk' else 0,
                'ideal_z_error_mm':float(np.max(abs(target[planted,2]-floor))),
                'nominal_xy_error_mm':float(np.linalg.norm(target[:,:2]-origin[s,:2],axis=1).max()),
                'planted_center_step_max_mm':float(np.max(np.linalg.norm(step[pairs],axis=1))),
                'tread_motion_step_max_mm':float(np.max(np.linalg.norm(material,axis=1))),
                'tread_motion_sum_mm':float(np.sum(np.linalg.norm(material,axis=1))),
                'tread_motion_vector_mm':material.sum(0).tolist(),
                'sole_gap_by_frame_mm':np.round(high[s],6).tolist(),
            }
            out['legs'][key]=detail
            print(mode,key,{k:round(u,6) for k,u in detail.items() if isinstance(u,float)},flush=True)
        results[mode]=out
        print(mode,out['unit_rigid_min'],out['frame_rigid_min'],flush=True)
    gap=min(min(v[1]) for v in soles.values())
    report=dict(ground_z_mm=floor,meshes=stat,motion_sha256=sha(E/'torque-paths.json'),
        sample_count=n,body_count=stat['unit']['bodies']*4+stat['frame']['bodies'],
        clear=bool(not bad and gap>=-.0001),rigid_penetrations=bad,
        tread_definition='Tangential travel demand at the actual lowest surface, using the average displacement of the two nearest sampled contact vertices during each interval with continuous support. Not a friction or compliance simulation. Sum is path length for each foot, not net displacement. Distinct from motion of the prescribed support reference.',
        sequence=results)
    (E/'ground.json').write_text(json.dumps(report,ensure_ascii=False,indent=1),'utf8')
if __name__=='__main__':ground()
