"""Independent CAD pilot, deposited-path and three-servo-clearance checks for H."""
from outlines import *

def deposition(path):
    x=y=None;l=0;w=.45;aid=False
    words=re.compile(r'([XYE])([-\.\d]+)')
    with path.open(encoding='utf8') as stream:
        for z in stream:
            if z.startswith(';LAYER_CHANGE'):l+=1
            elif z.startswith(';TYPE:'):aid=z.split(':')[1].strip().lower().startswith(('support','brim','skirt','wipe tower','prime tower'))
            elif z.startswith(';WIDTH:'):w=float(z[7:])
            elif l and z.startswith(('G1 ','G0 ')) and ('X' in z or 'Y' in z):
                m=dict(words.findall(z.split(';')[0]))
                u=float(m.get('X',x));v=float(m.get('Y',y))
                e=float(m.get('E','0'))
                if e>0:yield (x,y,u,v,l,w,aid,e)
                x,y=u,v

def actual_point(part,pt):
    return np.asarray(part['matrix'])@np.asarray(pt)+np.asarray(part['translation'])

def ring_diameter(mesh,point,axis,depth):
    # Every 3 degrees, the first nonnegative crossing of the reconstructed
    # 3MF boundary yields the radial profile from the nominal bore center.
    p=point+depth*axis
    u=np.eye(3)[np.argmin(abs(axis))];u=u-np.dot(u,axis)*axis;u/=np.linalg.norm(u)
    v=np.cross(axis,u)
    cut=tm.intersections.mesh_plane(mesh,axis,p)
    xy=(cut-p)@np.array([u,v]).T
    start=xy[:,0];sl=xy[:,1]-start
    radii=[]
    for a in np.linspace(.0003,2*np.pi+.0003,120,endpoint=False):
        dx,dy=np.cos(a),np.sin(a)
        det=dx*sl[:,1]-dy*sl[:,0]
        good=np.abs(det)>1.e-11
        det=np.where(good,det,1)
        t=(start[:,0]*sl[:,1]-start[:,1]*sl[:,0])/det
        l=(start[:,0]*dy-start[:,1]*dx)/det
        t=t[good&(l>=-1.e-6)&(l<=1+1.e-6)&(t>0)]
        if not len(t):return None
        radii.append(float(min(t)))
    return [min(radii)*2,max(radii)*2]

def first_material(mesh,pt,axis):
    tri=np.asarray(mesh.triangles)
    side1=tri[:,1]-tri[:,0];side2=tri[:,2]-tri[:,0]
    normal=np.cross(axis,side2)
    det=(side1*normal).sum(axis=1)
    valid=abs(det)>1.e-10
    inv=1./np.where(valid,det,1.)
    base=pt-tri[:,0];q=np.cross(base,side1)
    u=(base*normal).sum(axis=1)*inv
    v=(q*axis).sum(axis=1)*inv
    distance=(q*side2).sum(axis=1)*inv
    good=valid&(u>=-1.e-8)&(v>=-1.e-8)&(u+v<=1+1.e-8)&(distance>=-.0001)
    return float(distance[good].min()) if good.any() else None

def pilot_checks(bed):
    chosen={item['id']:item for item in bed['items']}
    root=read(E/'leg-tap.json')
    assert len(set(r['key'] for r in root))==len(root)>0
    records={}
    models=tm.load_scene(D/'checks/MG125-H-FR-24.3mf').geometry
    for row in root:
        key=row['key'];n=row['part'];part=chosen[n]
        start=actual_point(part,row['p']);axis=np.array(part['matrix'])@np.array(row['s'])
        assert abs(np.linalg.norm(axis)-1)<1e-6
        diam={'M3':2.50,'M2':1.60}[row['metric']]
        depths=np.asarray([.08,.26,.5,.74,.92])*row['depth']
        bounds=[ring_diameter(models[n],start,axis,float(t)) for t in depths]
        # The export uses chords. Verify circumscribed diameter independently
        # of the inward deviation of the facets (0.03 mm radial allowance).
        expected=np.full(5,diam)
        ok=all(z and abs(z[1]-d)<=.006 and d-z[0]<=.060 for z,d in zip(bounds,expected))
        if not ok and key=='LAxle' and abs(bounds[0][1]-4.)<.006:
            # A separate annular seat at the mouth is larger than the tap drill.
            expected[0]=4.
            ok=all(z and abs(z[1]-d)<=.006 and d-z[0]<=.060 for z,d in zip(bounds,expected))
        material=first_material(models[n],start,axis)
        if row['through']:
            length_ok=material is None or material>=row['depth']-.005
        else:
            length_ok=material is not None and abs(material-row['depth'])<.005
            print(key,'blind depth',material,'expected',row['depth'],flush=True)
        if not length_ok:print('DEPTH FLAG',key,material,row['depth'],flush=True)
        records[key]=dict(row,depth_ok=length_ok,first_material_mm=material,start=start.tolist(),axis=axis.tolist(),depths_mm=depths.tolist(),section_nominal_mm=expected.tolist(),
            diameter_mm=diam,pilot_diameter_bounds_mm=bounds,ring_ok=ok)
        if not ok:print('SECTION FLAG',key,bounds,flush=True)
    store(D/'checks/bores.json',records)
    print(len(records),'pilots checked at 5 sections each',flush=True)
    assert all(q['ring_ok'] and q['depth_ok'] for q in records.values())
    return records

class PathQueries:
    def __init__(self,a):
        self.a=a
        self.lo=np.minimum(a[:,:2],a[:,2:4]);self.hi=np.maximum(a[:,:2],a[:,2:4])
        self.z=(a[:,4]-.5)*.2
    def xy(self,lo,hi):
        return (self.z>=lo[2])&(self.z<=hi[2])&(self.lo[:,0]<=hi[0])&(self.hi[:,0]>=lo[0])&(self.lo[:,1]<=hi[1])&(self.hi[:,1]>=lo[1])
    def box(self,pt0,pt1):
        lo=np.minimum(pt0,pt1);hi=np.maximum(pt0,pt1)
        seg=self.a[self.xy(lo,hi)]
        if not len(seg):return dict(model=0,removable=0)
        inside=sh.intersects(sh.linestrings(seg[:,:4].reshape(-1,2,2)),sh.box(lo[0],lo[1],hi[0],hi[1]))
        return dict(model=int(np.sum(inside&(seg[:,6]==0))),removable=int(np.sum(inside&(seg[:,6]!=0))))
    def drill(self,r):
        # Clip each segment centerline to the usable depth, then minimize
        # distance to the axis. Arbitrary in-plane rotations are supported.
        start=np.array(r['start']);axis=np.array(r['axis']);depth=r['depth']
        end=start+axis*depth
        R=r['diameter_mm']/2
        keep=self.xy(np.minimum(start,end)-R,np.maximum(start,end)+R)
        seg=self.a[keep]
        if not len(seg):raise AssertionError(r['key'])
        p=np.column_stack((seg[:,:2],self.z[keep]))-start
        step=np.column_stack((seg[:,2:4]-seg[:,:2],np.zeros(len(seg))))
        d0=p@axis;dd=step@axis
        flat=np.abs(dd)<1.e-10
        L=.16;U=depth-.16
        k0=(L-d0)/np.where(flat,1.,dd)
        k1=(U-d0)/np.where(flat,1.,dd)
        low=np.where(flat,0,np.maximum(np.minimum(k0,k1),0))
        high=np.where(flat,1,np.minimum(np.maximum(k0,k1),1))
        valid=(low<=high)&(~flat|((d0>=L)&(d0<=U)))
        rp=p-d0[:,None]*axis;rd=step-dd[:,None]*axis
        t=np.clip(-np.sum(rp*rd,axis=1)/np.maximum(np.sum(rd**2,axis=1),1.e-20),low,high)
        radius=np.linalg.norm(rp+t[:,None]*rd,axis=1)
        def count(inside):
            return dict(model=int(np.sum(valid&inside&(seg[:,6]==0))),removable=int(np.sum(valid&inside&(seg[:,6]!=0))))
        core=R*.5
        return dict(core_check=count(radius<=core),core_radius_mm=core,nominal_check=count(radius<R),
                    nearest_model_axis_distance_mm=float(np.min(radius[valid&(seg[:,6]==0)])))
def fit(a,b):
    from collections import Counter
    m=read(E/'leg-inspect.json')
    bb={body['name']:body['bbox'] for body in m['bodies']}
    chosen={q['id']:q for q in b['items']}
    notes=pilot_checks(b)
    query=PathQueries(a)
    for key,row in notes.items():
        row.update(query.drill(row))
        if any(row['core_check'].values()):print('CORE FLAG',key,row['core_check'],flush=True)
    print('checks',Counter(r['metric'] for r in notes.values()),flush=True)
    for k,n in [('R','P01_Dock'),('H','P02_Cradle'),('K','P02_Cradle')]:
        r=chosen[n]
        assert np.all(np.abs(np.asarray(r['matrix'])-np.rint(r['matrix']))<1.e-6)
        bounds=bb[k+'_Servo']
        u,v=(np.array(bounds[t]) for t in ('min','max'))
        box=query.box(actual_point(r,u+.32),actual_point(r,v-.32))
        print('servo',k,box,flush=True)
        assert not box['model'],(k,box)
        notes[k]=box
    store(D/'checks/clearance.json',notes)
    assert all(not r['core_check']['model'] for r in notes.values() if 'core_check' in r)
if __name__=='__main__':pilot_checks(read(D/'checks/bed.json'))
