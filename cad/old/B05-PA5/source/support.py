"""50 Hz centre-of-pressure sensitivity and hard-ground clearance. SI forces, mm geometry."""
from delivery import *
from gait import WIDTH,SECONDS,origin,desired,FLOOR
import torque as tq
from scipy.spatial import ConvexHull
def inspect():
    records,sole,_=tq.records(D)
    kg,parts,mass=tq.scaled(records,(1.,1.))
    meta=Machine().blanks().meta
    # Convex hulls preserve lower support for every linear direction.
    hard=defaultdict(list)
    for n,v,f in meshdata(D/'unit.json'):
        if n!='P19_Sole':hard[meta[n]['group']].append(v)
    for n,a in hard.items():
        p=np.concatenate(a);hard[n]=p[ConvexHull(p).vertices]
    hz=50;N=int(SECONDS*hz)
    frames=[desired(i*4*WIDTH/N) for i in range(N+1)]
    xyz=[];contacts=[];clearance=[];sole_error=[]
    for i,f in enumerate(frames):
        shift=np.array(f['shift'])-[0,0,FLOOR]
        pts=[mass['Chassis'][:3]/mass['Chassis'][3]+shift]
        w=[mass['Chassis'][3]]
        foot=[]
        for k,(base,s) in stations.items():
            off=shift+base;T=fk(f['q'][k])
            for g,M in T.items():
                weight=mass[g][3]
                w.append(weight);pts.append(off+s*(M@mass[g])/weight)
                clearance.append((float((hard[g]@M[2,:3]).min()+M[2,3]+off[2]),k,g,i))
            p=sole@T['Shin'][:,:3].T*s+off+T['Shin'][:,3]*s
            z=p[:,2].min()
            if k in f['contacts']:
                foot.append(p[p[:,2]<z+1e-6,:2].mean(axis=0))
                sole_error.append(abs(z))
        assert abs(sum(w)-kg)<1e-6
        xyz.append(pts);contacts.append(foot)
    xyz=np.array(xyz);w=np.array(w)
    acc=(np.roll(xyz,-1,0)-2*xyz+np.roll(xyz,1,0))*(hz**2/1000)
    acc[0]=acc[-1]=0.
    F=w[None,:,None]*(acc+[0,0,tq.G])
    moments=np.cross(xyz,F).sum(axis=1)
    resultant=F.sum(axis=1)
    cop=np.stack((-moments[:,1],moments[:,0]),axis=1)/resultant[:,2,None]
    cog=np.sum(xyz*w[None,:,None],axis=1)[:,:2]/kg
    summary={}
    for label,seq in [('com',cog),('cop',cop)]:
        m=[tq.hull_margin(np.asarray(feet),p) for feet,p in zip(contacts,seq)]
        summary[label]=dict(min_margin_mm=float(min(m)),time_s=int(np.argmin(m))/hz)
    summary.update(samples=N+1,mass_kg=kg,groups=len(w),peak_tangential_resultant_N=float(np.linalg.norm(resultant[:,:2],axis=1).max()),max_cop_shift_mm=float(np.linalg.norm(cop-cog,axis=1).max()),hard_clearance_mm=min(clearance),max_sole_z_error_mm=float(max(sole_error)),assumptions='Rigid sole lowest mesh plateau, group point masses at centroids, 20 ms second difference with end acceleration set to zero. No spin inertia, impacts, compliance, PWM errors or friction model.')
    print(summary);dump('evidence/support.json',summary)
if __name__=='__main__':inspect()
