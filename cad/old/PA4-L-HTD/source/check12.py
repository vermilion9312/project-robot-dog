from check import *
from full import STATIONS as stations
from itertools import product
import check
from verify import audit
def whole(U,um,body):
    # Entire chassis, all covers, boards, supports, washers and feet in a joint coordinate system.
    blocks=partitions(U,um);main=pack(body,list(body));S=Scan()
    stage={k:mat(np.column_stack((np.diag(scale),offset))) for k,(offset,scale) in stations.items()}
    feet=[];windows={};clips=0
    for k in stations:
        for g in groups:
            # The box encloses every transformed member bbox at all requested positions.
            # Trim large, irregular hull meshes only where an entire group may reach.
            bb=blocks[g][1];c=(bb[:,:3]+bb[:,3:])*.5;e=(bb[:,3:]-bb[:,:3])*.5
            lo=[];hi=[]
            for tt in fk_states:
                t=tt[k]
                T=stage[k]@mat(t[g]);M=T[:3,:3].T
                mid=c@M+T[:3,3];rad=e@np.abs(M)
                lo.append((mid-rad).min(0));hi.append((mid+rad).max(0))
            mn=np.min(lo,axis=0)-.01;mx=np.max(hi,axis=0)+.01
            zone=Manifold.cube(mx-mn).translate(mn)
            keep={}
            for i,n in enumerate(main[0]):
                z=main[1][i]
                if np.any(z[:3]>mx) or np.any(z[3:]<mn):continue
                v=body[n]
                if n.startswith(('F0','F1')):
                    clips+=1
                    v=v^zone
                    assert v.status().name=='NoError'
                    if v.is_empty():continue
                keep[n]=v
            if keep:windows[k,g]=pack(keep,list(keep)),keep
    print('Prepared',len(windows),'chassis windows',clips,'clips',flush=True)
    for i,tt in enumerate(fk_states):
        S.i=i
        # The unchanged PA4-L chassis was tested internally in that revision.
        transforms={k:{g:stage[k]@mat(tt[k][g]) for g in groups} for k in stations}
        feet.append({k:(transforms[k]['Shin']@np.array([50.,-131.1,-168,1.]))[:3].tolist() for k in stations})
        for k in stations:
            for g in groups:
                if (k,g) not in windows:continue
                mw,wb=windows[k,g]
                S.scan('chassis_leg','Chassis',g,mw,blocks[g],wb,U,transforms[k][g],'',k+'_')
        for a,b in combinations(stations,2):
            for g in groups:
                inv=np.linalg.inv(transforms[a][g])
                for h in groups:
                    S.scan('leg_leg',g,h,blocks[g],blocks[h],U,U,inv@transforms[b][h],a+'_',b+'_')
        S.progress()
    out=S.results()
    for row in out['unique_hits']:
        if row['kind']=='chassis_internal':row['frames']=list(range(len(fk_states)))
    out['feet_mm']=feet;out['chassis_window_booleans']=clips;out['window_margin_mm']=.01
    for key in ('broad_candidates','boolean_tests'):
        for fam in ('chassis_internal','chassis_leg','leg_leg'):out[key].setdefault(fam,0)
    return out


if __name__=='__main__':
    frames=read('../B05-PA4-L/evidence/torque-paths.json')
    limits=[list(x) for x in product(*LIMITS)]
    qs=[dict.fromkeys(stations,t) for t in [[0,0,0],sample(16)]+limits]
    for mode in ['walk','sit']:
        rows=frames[mode]
        for n in (range(0,len(rows)-1,12) if mode=='walk' else [32,len(rows)-1]):
            qs.append(rows[n]['q'])
    module=Machine().blanks()
    U,sig=bodies('unit',module.meta)
    if 'unit' in sys.argv:
        check.angles=[q['FR'] for q in qs]
        check.fk_states=[fk(x) for x in check.angles]
        collision=unit_check(module,U,sig,save=False)
        dump('evidence/collision.json',collision)
        result=audit('collision')
        result.update(mesh_sha256=sig)
        dump('evidence/leg-fit.json',result)
        assert not result['remaining']
    else:
        fk_states=[{k:fk(t)for k,t in q.items()} for q in qs]
        frame=D.parent/'B05-PA4-L/frame.json'
        rear=OUT/'rear.json'
        body={n:make(v,f) for n,v,f in snapshot(frame) if n!='F02_Rear'}
        body.update({n:make(v,f) for n,v,f in snapshot(rear) if n=='F02_Rear'})
        assert len(body)==236
        report=whole(U,module,body)
        report.update(mesh_sha256=sig,frame_sha256=digest(frame),rear_sha256=digest(rear),angles=qs,solids=len(body)+4*len(U))
        dump('evidence/body-fit.json',report)
        print('INTERFERENCE',report['unique_hits'][:4],flush=True)
        assert not report['unique_hits']
