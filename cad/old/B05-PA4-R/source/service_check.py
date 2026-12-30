"""Open the two-bolt hatch, remove the strap, test an upward sweep of the pack.
The pack shape and reserved box are tested separately. Lead bends need a real pack."""
from collisions import *
from frame import Frame
def check():
    f,fs=bodies('frame',Frame().make().meta)
    lid={'F16_Hatch','F17_Grip'}
    hardware={n for n in f if n.startswith(('B_Hatch','W_Hatch'))}
    loose={n for n in f if n.startswith('BAT_')}
    tests=[]
    def lift(part,o,ignore):
        # Per 1 mm step for removal to 50 mm. Above the maximum Z of surrounding fixtures.
        bad=[]
        for z in range(0,51,1):
            v=o.translate((0.,0.,float(z)))
            bb=bbox(v)
            for k,t in f.items():
                if k in ignore:continue
                a=bbox(t)
                if np.any(a[:3]>=bb[3:]-BB_EPS) or np.any(bb[:3]>=a[3:]-BB_EPS):continue
                ov=t^v
                assert ov.status().name=='NoError'
                if ov.volume()>EPS:bad.append([z,k,round(ov.volume(),7)])
        tests.append(dict(part=part,bad=bad))
        print(part,'overlaps',len(bad),bad[:2],flush=True)
    for n in sorted(lid):lift(n,f[n],lid|hardware)
    for n in ['BAT_Pack','BAT_XT60','BAT_XH']:
        lift(n,f[n],lid|hardware|{'BAT_Strap',n})
    envelope=Manifold.cube((88.,42.,35.)).translate((-44.,-21.,16.7))
    lift('88x42x35 bounding envelope, no strap',envelope,lid|hardware|loose)
    # The 35 mm envelope is also checked with the hatch in its installed location.
    for n in lid|hardware:
        assert (envelope^f[n]).volume()<=EPS,n
    dump('evidence/service-check.json',dict(frame_snapshot_sha256=fs,step_mm=1,lift_mm=50,tests=tests,ok=all(not x['bad'] for x in tests)))
if __name__=='__main__':check()
