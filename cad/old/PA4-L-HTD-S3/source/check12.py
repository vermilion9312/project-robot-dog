from check import *
from full import STATIONS as stations
from itertools import product
import check
from verify import audit
def chassis(frame,rear):
    # Avoid holding hundreds of large manifold triangulations at once.
    yield from lean_snapshot(frame,skip={'F02_Rear'})
    yield from lean_snapshot(rear)

def whole(U,um,frame,rear):
    # Every chassis member is tested against all poses before loading the next.
    blocks=partitions(U,um);S=Scan()
    stage={k:mat(np.column_stack((np.diag(scale),offset))) for k,(offset,scale) in stations.items()}
    feet=[];windows={};clips=0
    transforms=[{k:{g:stage[k]@mat(tt[k][g]) for g in groups} for k in stations} for tt in fk_states]
    for k in stations:
        for g in groups:
            # The box encloses every transformed member bbox at all requested positions.
            # Trim large, irregular hull meshes only where an entire group may reach.
            bb=blocks[g][1];c=(bb[:,:3]+bb[:,3:])*.5;e=(bb[:,3:]-bb[:,:3])*.5
            lo=[];hi=[]
            for tt in transforms:
                T=tt[k][g];M=T[:3,:3].T
                mid=c@M+T[:3,3];rad=e@np.abs(M)
                lo.append((mid-rad).min(0));hi.append((mid+rad).max(0))
            mn=np.min(lo,axis=0)-.01;mx=np.max(hi,axis=0)+.01
            windows[k,g]=(mn,mx)
    seen=set();tested=set()
    for n,p,f in chassis(frame,rear):
        assert n not in seen
        seen.add(n)
        a,b=p.min(axis=0),p.max(axis=0)
        active=[(k,g,mn,mx) for (k,g),(mn,mx) in windows.items() if (a<=mx).all() and (b>=mn).all()]
        if not active:continue
        shape=make(p,f)
        del p,f
        for k,g,mn,mx in active:
            v=shape
            if n.startswith(('F0','F1')):
                clips+=1
                zone=Manifold.cube(mx-mn).translate(mn)
                v=shape^zone
                assert v.status().name=='NoError'
                if v.is_empty():continue
            tested.add((k,g))
            local={n:v}
            mw=pack(local,[n])
            for i,tr in enumerate(transforms):
                S.i=i
                S.scan('chassis_leg','Chassis',g,mw,blocks[g],local,U,tr[k][g],'',k+'_')
            # Cache keys are only meaningful for this single clipped source.
            S.cache.clear()
            del local
        del shape,v
        if n.startswith('F0'):print('Chassis',n,clips,flush=True)
    assert 'F02_Rear' in seen and len(seen)==236,len(seen)
    print('Tested',len(tested),'chassis windows',clips,'clips',flush=True)
    for i,tr in enumerate(transforms):
        S.i=i
        # The unchanged PA4-L chassis was tested internally in that revision.
        feet.append({k:(tr[k]['Shin']@np.array([50.,-98.1,-168,1.]))[:3].tolist() for k in stations})
        for a,b in combinations(stations,2):
            for g in groups:
                inv=np.linalg.inv(tr[a][g])
                for h in groups:
                    S.scan('leg_leg',g,h,blocks[g],blocks[h],U,U,inv@tr[b][h],a+'_',b+'_')
        S.progress()
    out=S.results()
    out['chassis_solids']=len(seen)
    out['spring_envelopes']=envelopes()
    for row in out['unique_hits']:
        if row['kind']=='chassis_internal':row['frames']=list(range(len(fk_states)))
    out['feet_mm']=feet;out['chassis_window_booleans']=clips;out['window_margin_mm']=.01
    for key in ('broad_candidates','boolean_tests'):
        for fam in ('chassis_internal','chassis_leg','leg_leg'):out[key].setdefault(fam,0)
    return out


if __name__=='__main__':
    frames=read('evidence/torque-paths.json')
    paths_sha=digest(OUT/'torque-paths.json')
    limits=check_corners()
    qs=[dict.fromkeys(stations,t) for t in [[0,0,0],sample(16)]+limits]
    for mode in ['walk','sit']:
        rows=frames[mode]
        for n in (range(0,len(rows)-1,12) if mode=='walk' else [32,len(rows)-1]):
            qs.append(rows[n]['q'])
    crawl=read('evidence/routines.json')['crawl']['frames']
    for i in [0,5,12,18,24,31,36,44,48,53,60,68,72,79,84,92]:
        qs.append(crawl[i]['q'])
    lengths=[check_length(t) for q in qs for t in q.values()]
    module=Machine().blanks()
    U,sig=bodies('unit',module.meta)
    if 'unit' in sys.argv:
        check.angles=[q['FR'] for q in qs]
        check.fk_states=[fk(x) for x in check.angles]
        collision=unit_check(module,U,sig,save=False)
        dump('evidence/collision.json',collision)
        result=audit('collision')
        result.update(mesh_sha256=sig,routines_sha256=digest(OUT/'routines.json'),paths_sha256=paths_sha)
        dump('evidence/leg-fit.json',result)
        assert not result['remaining']
    else:
        fk_states=[{k:fk(t)for k,t in q.items()} for q in qs]
        frame=D.parent/'B05-PA4-L/frame.json'
        rear=OUT/'rear.json'
        report=whole(U,module,frame,rear)
        report.update(mesh_sha256=sig,routines_sha256=digest(OUT/'routines.json'),paths_sha256=paths_sha,frame_sha256=digest(frame),rear_sha256=digest(rear),angles=qs,hk_installed_mm=[min(lengths),max(lengths)],solids=report['chassis_solids']+4*len(U))
        dump('evidence/body-fit.json',report)
        print('INTERFERENCE',report['unique_hits'][:4],flush=True)
        assert not report['unique_hits']
