"""MG125 full-assembly quasi-static torque. Run after paths.py and CAD exports."""
from mass import *
from motions import inputs, result, summarize, four, screen, screen_summary
import edge, elastic_load, travel
from kin import LIMITS

def inspect_motion(name,frames,gait):
    q=np.array([[f['q'][k] for k in KEYS] for f in frames])
    n=len(frames)-1
    if name=='sit':dt=6./(2*n+16)
    elif name in gait:dt=gait[name]['seconds']/n
    elif name=='cycle':dt=8./n
    else:dt=4./n
    speed=np.abs(np.diff(q,axis=0)*RAT/dt)
    lo=q.min(axis=(0,1))
    hi=q.max(axis=(0,1))
    assert np.all(lo>=np.array(LIMITS)[:,0]-1e-7) and np.all(hi<=np.array(LIMITS)[:,1]+1e-7)
    return dict(axisDeg=[lo,hi],speedDegS=speed.max(axis=(0,1)),motorSpanDeg=(hi-lo)*RAT,
                secondsPerSample=dt)

def speed_sensitivity(frames,rows,fixture,dt):
    """Optional ideal DC motor line at interval ends, not a servo rating."""
    q=np.array([[f['q'][k] for k in KEYS] for f in frames])
    speed=np.abs(np.diff(q,axis=0)*RAT/dt)
    torque=abs(np.array([r['torque'] if fixture else r['edge']['extremeByMotor'] for r in rows])).reshape(-1,4,3)
    endpoint=np.maximum(torque[1:],torque[:-1])
    ratio=speed/400.+endpoint/STALL
    n,i,j=np.unravel_index(ratio.argmax(),ratio.shape)
    return dict(ratio=ratio[n,i,j],fromStep=n,toStep=n+1,leg=KEYS[i],axis=AXIS[j],
                speedDegS=speed[n,i,j],endpointNm=endpoint[n,i,j])

def check_assembly(d,details):
    modes=d['modes']
    allq=np.array([x['axisDeg'] for x in modes.values()])
    lo=allq[:,0].min(0);hi=allq[:,1].max(0)
    speeds=np.max([x['speedDegS'] for x in modes.values()],axis=0)
    details['travel']=dict(axisDeg=[lo,hi],motorSpanDeg=(hi-lo)*RAT,speedDegS=speeds,
        commandSpanDeg=np.diff(np.array(LIMITS),axis=1).ravel()*RAT,nominalSpeedDegS=400.)
    ss={}
    for key in ['springLength','forceN','hkLength','hkForce','assist','hkH','hkK']:
        data=np.array([f[key] for m in modes.values() for f in m['frames']])
        ss[key]=[data.min(),data.max()]
    details['elasticRange']=ss
    base=elastic_load.common_range(x['preloadN'] for x in modes.values() if not x['dynamic'])
    d['preloadRanges']={'base':base}
    for key in ['preloadN','preloadWorstN','preload105N']:
        d['preloadRanges'][key]=elastic_load.common_range([base]+[x['edge'][key] for x in modes.values() if x['edge'] and not x['dynamic']])
    assert ss['forceN'][0]>0 and ss['hkForce'][0]>0
    assert abs(1000*d['kg']-d['frameG']-4*d['legG'])<1e-8
    assert abs(4*d['legPrintG']-2*d['leftPrintG']-2*d['rightPrintG'])<1e-8

def serialize(obj):
    if isinstance(obj,np.ndarray):return obj.tolist()
    if isinstance(obj,(np.floating,np.integer,np.bool_)):return obj.item()
    raise ValueError(type(obj))

def save(path,obj):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,default=serialize,separators=(',',':'),allow_nan=False),'utf8')
    tmp.replace(path)

def spring_sensitivity(frames):
    ok=[r for r in frames if r['torque'] is not None]
    if not ok:return {}
    base=np.array([r['torque'].reshape(4,3) for r in ok])
    passive=np.array([np.column_stack([r['assist'],r['hkH'],r['hkK']]) for r in ok])/DRIVE
    return {name:np.max(np.abs(base+(1-factor)*passive),axis=(0,1)) for name,factor in [('noSprings',0.),('spring090',.90),('spring110',1.10)]}

def report(folder=OUT,quick=False):
    rows,sole,source=parts(folder)
    print('read meshes',len(rows),flush=True)
    kg,masses,mom=normal=model(rows)
    light=model(rows,-1);heavy=model(rows,1)
    print('models',kg,masses,light[0],heavy[0],flush=True)
    standing={'neutral':[0,0,0],'standingTrim':[5,12,8],'low':[0,10,-21]}
    stat={k:pose(normal,sole,four(q)) for k,q in standing.items()}
    source.update({n:digest(OUT/n) for n in ['routines.json','torque-paths.json']})
    d=dict(kg=kg,lightKg=light[0],heavyKg=heavy[0],stall=STALL,voltage=6,target=LIMIT,order=KEYS,axis=AXIS,
           ratios=RAT,efficiency=EFF,outputTarget=LIMIT*DRIVE,grams=masses,modes={},groupMoments=mom,source=source,
           **breakdown(rows),**elastic_load.info(),**{k:result(z,False) for k,z in stat.items()})
    details=dict(parts=rows,stationary=stat,source=source,springMass=check_spring_mass(rows))
    gait=read(OUT/'gait-report.json')['motions']
    worst=0.
    allq=[]
    trials=[('base',normal)] if quick else [('base',normal),('light',light),('heavy',heavy),('rigid',normal)]
    for name,fixture,frames in inputs():
        dynamic=gait.get(name,{}).get('dynamic',False)
        out={key:[] for key,m in trials}
        for i,f in enumerate(frames):
            allq.extend(f['q'].values())
            for key,m in trials:
                if fixture and key=='rigid':continue
                v=pose(m,sole,f,key=='rigid')
                worst=max(worst,v['roll_moment_residual'])
                out[key].append(result(v,fixture))
                if key=='base':
                    t=out[key][-1]['torque']
                    out[key][-1]['priorHK']=None if t is None else float(abs(t.reshape(4,3)+elastic_load.prior_delta(v,DRIVE)).max())
                    if t is not None:out[key][-1]['preloadN']=elastic_load.preload_bounds(v,DRIVE,LIMIT,t.reshape(4,3))
                    out[key][-1]['edge']=None if fixture or t is None else edge.evaluate(m,sole,f,v)
                    if dynamic:out[key][-1]['screen']=screen(v,kg)
        base=summarize(out['base'],fixture)
        base.update(inspect_motion(name,frames,gait))
        base['dynamic']=dynamic
        if dynamic:base['screen']=screen_summary(out['base'])
        elif not base['invalid']:
            base['speedSensitivity']=speed_sensitivity(frames,out['base'],fixture,base['secondsPerSample'])
        base['stroke']=travel.certify(frames,out['base'],d)
        base['priorHK']=max((r['priorHK'] for r in out['base'] if r['priorHK'] is not None),default=None)
        base['preloadN']=elastic_load.common_range(r['preloadN'] for r in out['base'] if 'preloadN' in r) if base['peak'] is not None else None
        base['edge']=None if fixture else edge.summarize([a['edge'] for a in out['base']])
        base.update(spring_sensitivity(out['base']))
        if base['axisPeaks'] is not None:
            base['axisMargins']=LIMIT-base['axisPeaks']
            base['jointPeaks']=DRIVE*base['axisPeaks']
        for key,m in trials[1:]:
            if out[key]:base[key]=summarize(out[key],fixture)
        d['modes'][name]=dict(**base,frames=out['base'])
        print(name,len(frames),round(base['peak'] or 0,4),base['invalid'],base['leg'],base['axis'],round(base['minSupport'] or 0,2), ('edge peak/inv/mm: %.4f %d %.2f'%(base['edge']['peak'],base['edge']['invalid'],base['edge']['minSupport'])) if base['edge'] else '', flush=True)
    assert len(d['modes'])==34
    details['maxMomentError']=worst
    details['springCheck']=elastic_load.check(np.array(allq)[::50])
    check_assembly(d,details)
    for k,sha in source.items():
        assert digest((OUT if k in ('torque-paths.json','routines.json') else folder)/k)==sha,k
    save(folder/'loads.json',d)
    save(folder/'loads-mass.json',details)
    return d,details

if __name__=='__main__':
    d,details=report()
    from summary import write
    write(d,details)

