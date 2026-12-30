"""Independent mesh checks at the exact load peaks, one pose per motion."""
import check12 as world
from check12 import *
from loads import inputs
def run():
    mm=read(OUT/'loads.json')['modes'];q={};ranges=[]
    for k,fixture,seq in inputs():
        m=mm[k]
        assert m['count']==len(seq) and m['fixture']==fixture
        q[k]=seq[m['at']]['q']
        ranges += [j for frame in seq for j in frame['q'].values()]
    ext=np.array(ranges)
    lengths=[check_length(q) for q in ranges]
    assert (ext.min(0)>=np.array(LIMITS)[:,0]).all() and (ext.max(0)<=np.array(LIMITS)[:,1]).all()
    part=Machine().blanks()
    U,sig=bodies('unit',part.meta)
    provenance=dict(mesh_sha256=sig,loads_sha256=digest(OUT/'loads.json'),paths_sha256=digest(OUT/'torque-paths.json'),routines_sha256=digest(OUT/'routines.json'),all_angles_deg=[ext.min(0).tolist(),ext.max(0).tolist()],leg_poses=len(ext),peak_angles_deg=q)
    provenance['hk_installed_mm']=[min(lengths),max(lengths)]
    if 'unit' in sys.argv:
        check.angles=[list(x) for x in dict.fromkeys(tuple(j) for t in q.values() for j in t.values())]
        check.fk_states=[fk(x) for x in check.angles]
        scan=unit_check(part,U,sig,save=False)
        dump('evidence/peak-collision.json',scan)
        result=audit('peak-collision')
        result.update(provenance)
        dump('evidence/peak-leg.json',result)
        assert not result['remaining']
    else:
        world.fk_states=[{k:fk(t) for k,t in frame.items()} for frame in q.values()]
        frame=D.parent/'B05-PA4-L/frame.json';rear=OUT/'rear.json'
        report=world.whole(U,part,frame,rear)
        report.update(provenance,frame_sha256=digest(frame),rear_sha256=digest(rear))
        dump('evidence/peak-body.json',report)
        print('Peak checks',len(q),len(report['unique_hits']),flush=True)
        assert not report['unique_hits']
if __name__=='__main__':run()

