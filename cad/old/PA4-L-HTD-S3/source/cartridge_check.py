"""Full-size spring envelope, real final seat geometry, guide and moving saddle."""
from check import *
from balancer import NAMES
from math import sin,cos,radians
def delta(q):
    return -26*sin(radians(q))+13*(1-cos(radians(q)))
def cylinder(h,r,z):return Manifold.cylinder(h,r,quality=80).translate((36,-26,z))
def installed(d):
    return cylinder(45.5-d,6,-5.+d)-cylinder(47.5-d,4.6,-6.+d)
def run():
    M=Machine().blanks()
    selected='trial' in sys.argv
    src=OUT/('segments/Balance.json' if selected else 'mesh.json')
    a={n:make(v,f) for n,v,f in snapshot(src) if n in NAMES}
    assert len(a)==8
    data=dict(source=digest(src),tests=[],minimum={},interference=[])
    for n in ('P01_Dock','P10_Saddle','P27_Guide','P28_Shoe'):
        assert len([x for x in a[n].decompose() if x.volume()>.001])==1,n
    for u in NAMES:
        if u!='R_Coil':
            vol=(a['R_Coil']^a[u]).volume()
            if vol>.00001:print('Coil mesh hit',u,vol)
    for q in np.linspace(-6,6,13 if selected else 49):
        moving=dict(a);q=float(q)
        dz=delta(q)
        moving['P10_Saddle']=a['P10_Saddle'].rotate((q,0,0))
        moving['P28_Shoe']=a['P28_Shoe'].translate((0,0,dz))
        moving['R_Coil']=installed(dz)
        gaps={}
        for u,v in combinations(NAMES,2):
            if q!=-6 and not {'P10_Saddle','P28_Shoe','R_Coil'}.intersection([u,v]):continue
            f=moving[u];g=moving[v]
            box1,box2=bbox(f),bbox(g)
            if np.any(box1[:3]>box2[3:]+3.) or np.any(box2[:3]>box1[3:]+3.):continue
            k=u+'/'+v;gap=f.min_gap(g,3.)
            if gap<1e-6:
                vol=(f^g).volume()
                if vol>1e-5:
                    data['interference'].append([u,v,q,vol]);print('HIT',u,v,q,vol,flush=True)
            data['minimum'][k]=min(data['minimum'].get(k,3.),gap)
            gaps[k]=gap
        data['tests'].append(dict(q=q,length=45.5-dz,gap=gaps))
    print('Min',data['minimum'],flush=True)
    dump('evidence/cartridge.json',data)
    assert not data['interference']
if __name__=='__main__':run()

