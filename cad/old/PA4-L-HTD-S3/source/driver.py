"""Roll-support tool approach before body installation, in right leg coordinates."""
from check import *
def inspect():
    src=OUT/'mesh.json'
    # The locking nut is driven from below. Clearance path starts at its bearing face.
    # Screw insertion ends under the counterbore. Threads and head are checked separately.
    cases={'socket':(-116.,-14.5,4.8),'screw':(41.,120.,2.75),'thread':(-19.,120.,1.5),'washer':(-116.,-13.5,5.)}
    probes={k:Manifold.cylinder(b-a,r,quality=128).translate((36.,-26.,a)) for k,(a,b,r) in cases.items()}
    data={'mesh':digest(src),'envelopes':cases,'excluded':['R_Nut','R_Stop','R_Stud'],'hits':[]}
    for n,v,f in snapshot(src):
        if n in data['excluded']:continue
        if any(np.min(v,axis=0)>np.array([41,-21,120])) or any(np.max(v,axis=0)<np.array([31,-31,-116])):continue
        p=make(v,f)
        for k,g in probes.items():
            hit=(g^p).volume()
            if hit>1e-5:data['hits'].append([k,n,hit])
    dump('evidence/driver.json',data)
    print(data['hits'],flush=True)
    assert not data['hits']
if __name__=='__main__':inspect()

