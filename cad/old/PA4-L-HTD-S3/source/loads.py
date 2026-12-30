"""Recompute PA4-L-HTD-S vertical spring, gravity and support loads from the current CAD."""
from load_math import *
from load_spring import (SPRING_ID, SKINS, spring_info, grams_from_volume, check_spring, stiffness_summary)
def serialize(obj):
    if isinstance(obj,np.ndarray):return obj.tolist()
    if isinstance(obj,(np.floating,np.integer,np.bool_)):return obj.item()
    raise ValueError(type(obj))
def save(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,default=serialize,separators=(',',':'),allow_nan=False),'utf8')

def grams(name,volume,kind):
    tag=name.split('_')[-1]
    if kind=='elastic':
        return 'tension',(.00793*np.pi*.6**2*np.pi*8.8*(39.5 if name=='HK_Coil' else 1.))
    if kind=='spring':
        assert name==SPRING_ID
        return 'spring',grams_from_volume(volume)
    if kind=='guide':return 'metal',volume*.00785
    if kind=='print':
        if name.startswith('P19_'):return 'tpu',3.32*volume/read(PREV/'evidence/unit.json')['P19_Sole']['volume']
        return 'pla',volume*.000840
    if tag=='Servo':return 'servo',64.
    if kind in ('servo','wire') or tag=='Spline':return 'included',0.
    if kind=='horn':return 'misc',volume*.00115
    if kind=='insert':
        return 'insert',(.15 if tag[1:].startswith(('Disc','Seat')) else .43)
    if tag in ('Outer','Inner'):
        small=name[0] in 'AB'
        outer=.835 if small else .86
        return 'bearing',(1.23 if small else 4.53)*(outer if tag=='Outer' else 1-outer)
    if tag in ('Thin1','Thin2'):return 'metal',volume*.0027
    if tag=='Sleeve':return 'metal',volume*.0085
    if kind in ('washer','bolt','oem'):return 'metal',volume*.00785
    raise ValueError(name)

def parts(source):
    prior=read(OLD/'evidence/torque.json')
    assert digest(OLD/'frame.json')==prior['snapshots_sha256']['frame']
    frame=read(OLD/'evidence/frame.json')
    rows=[x for x in prior['parts_per_unit_or_frame'] if x['group']=='Chassis']
    assert len(rows)==len(frame)+2
    for x in rows:
        if x['id'] in frame:
            assert abs(frame[x['id']]['volume']-x['volume_mm3'])<.012
        x['center_mm']=np.array(x['center_mm'])
    plateWeights=read(source/'evidence/light-slice.json')
    partIndex={x['id']:x for x in rows}
    assigned=set()
    for plate,p in plateWeights['plates'].items():
        batch=[partIndex[i] for i in p['parts']]
        v=sum(x['volume_mm3'] for x in batch)
        assert abs(p['volume_mm3']/v-1)<.01
        for x in batch:
            assert x['id'] not in assigned and x['category']=='pla'
            x['previous_g']=x['g']
            x['plate']=plate
            x['g']=p['filament_g']*x['volume_mm3']/v
            assigned.add(x['id'])
    assert len(assigned)==12 and {n.split('_')[0] for n in assigned}==SKINS
    assert abs(sum(partIndex[n]['g'] for n in assigned)-plateWeights['total_g'])<.01
    ev=source/'evidence'
    refs={}
    if source==ROOT:
        # The HTD connector clearance cuts replace only this chassis solid.
        ref='F02_Rear'
        info=read(ev/'rear-unit.json')
        assert list(info)==[ref] and info[ref]['closed']
        ((n,c,v,_),)=native_mesh(ev/'rear.json')
        V=info[ref]['volume'];err=abs(v/V-1)
        assert ref==n and err<.03 and V<frame[n]['volume']
        rear=next(x for x in rows if x['id']==n)
        assert rear['category']=='pla' and abs(rear['g']-rear['volume_mm3']*.000835)<1e-5
        rear.update(center_mm=c,g=V*.000835,volume_mm3=V,rel_volume_err=err,
                    cut_volume_mm3=frame[n]['volume']-V)
        refs=dict(rear=digest(ev/'rear.json'),rearUnit=digest(ev/'rear-unit.json'))
    meta=read(ev/'meta.json')
    solids=read(ev/'unit.json')
    seen=set()
    for n,c,v,points in native_mesh(ev/'mesh.json'):
        assert n not in seen and solids[n]['closed']
        seen.add(n)
        V=solids[n]['volume']
        err=abs(v/V-1)
        assert err<.03,(n,err)
        cat,g=grams(n,V,meta[n]['category'])
        rows.append(dict(id=n,group=meta[n]['group'],category=cat,g=g,center_mm=c,volume_mm3=V,rel_volume_err=err))
        if n=='P19_Sole':sole=np.unique(points,axis=0)
    assert seen==set(solids)==set(meta)
    assert sum(1 for x in rows if x['category']=='servo')==3
    # A plate estimate is aggregate; use relative B-rep volumes as mass weights.
    roll=read(ev/'cartridge-net.json')
    cohort={'P01','P03','P04','P10','P25','P27','P28'}
    members=[x for x in rows if x['id'].split('_')[0] in cohort]
    assert len(members)==roll['components']==7
    assert roll['sha256']==digest(source/'print/R/plates/R-01.3mf')
    V=sum(x['volume_mm3'] for x in members)
    for x in members:
        assert x['category']=='pla'
        x['rollPlate']='R-01'
        x['beforeSlicingG']=x['g']
        x['g']=roll['filament_g']*x['volume_mm3']/V
    proc=read(ev/'weight-test-Balance.json')
    for plate,batch in proc['plates'].items():
        partmap={x['id']:x for x in rows}
        subset=[partmap[x] for x in batch['parts']]
        sumv=sum(x['volume_mm3'] for x in subset)
        for p in subset:
            assert p['category']=='pla' and 'plate' not in p and 'rollPlate' not in p
            p['process']=plate;p['priorEst']=p['g']
            p['g']=batch['filament_g']*p['volume_mm3']/sumv
    refs['process']=digest(ev/'weight-test-Balance.json')
    refs['gait']=digest(ev/'routines.json')
    refs['trajectory']=digest(ev/'torque-paths.json')
    refs['cartridgeNet']=digest(ev/'cartridge-net.json')
    for n in [SPRING_ID,'P28_Shoe']:
        assert meta[n]['group']=='Base'
    refs['previousLoads']=digest(PREV/'evidence/loads.json')
    refs['lightSlice']=digest(ev/'light-slice.json')
    return rows,sole,dict(frame=prior['snapshots_sha256']['frame'],mesh=digest(ev/'mesh.json'),meta=digest(ev/'meta.json'),unit=digest(ev/'unit.json'),source=source.name,**refs)

def model(rows,scale=0):
    masses=defaultdict(float);mom=defaultdict(lambda:np.zeros(4));movingKg=0.
    for x in rows:
        cat=x['category'];group=x['group']
        mult=(.20 if cat in ['pla','tpu'] else .40 if cat=='electric' else 0)
        g=x['g']*(1+scale*mult)
        if g==0:continue
        masses[cat]+=g*(1 if group=='Chassis' else 4)
        # Moving mass of the spring is split between its ends. This gives
        # the exact midpoint for a symmetric uniform spring at each pose.
        if x['category']=='tension':
            if x['id']!='HK_EyeK':mom['Thigh']+=g*np.r_[-23.,-37.35,-46.,1.]/(2000 if x['id']=='HK_Coil' else 1000)
            if x['id']!='HK_EyeH':mom['Crank']+=g*np.r_[48.5,-37.35,-26.1,1.]/(2000 if x['id']=='HK_Coil' else 1000)
            continue
        mom[group]+=g*np.r_[x['center_mm'],1.]/1000.
        if x['id'] in [SPRING_ID,'P28_Shoe']:
            movingKg+=g*(.5 if cat=='spring' else 1.)/1000.
    k=sum(masses.values())/1000.
    assert abs(masses['servo']-768)<1e-7 and abs(masses['electric']-250*(1+.4*scale))<1e-7
    assert abs(k-mom['Chassis'][3]-4*sum(mom[x][3] for x in groups))<1e-8
    return k,dict(masses),dict(mom),movingKg

def local(f):
    # Undo free yaw for the gravity model, rotating feet with the body.
    r=np.array(f.get('rotation',rot(f.get('pitch_deg',0))@rot(f.get('roll_deg',0),True)))
    assert np.max(np.abs(r@r.T-np.eye(3)))<2e-6
    pit=math.degrees(math.atan2(-r[2,0],math.hypot(*r[2,1:])))
    roll=math.degrees(math.atan2(r[2,1],r[2,2]))
    U=(rot(pit)@rot(roll,True))@r.T
    assert np.max(np.abs(U[2]-[0.,0.,1.]))<2e-6
    return dict(q=f['q'],contacts=list(f['contacts']),feet={k:U@p for k,p in f['feet'].items()},pitch_deg=pit,roll_deg=roll)

def track(t):
    return sample(max(0,min(1,t))*32)
def angles(mode,t,key):
    seq=['FR','RL','FL','RR']
    if mode=='cycle':return track(t*4-seq.index(key))
    if mode=='trot':return track(t*2-(0 if key in ('FR','RL') else 1))
    if mode=='pace':return track(t*2-(0 if key[1]=='R' else 1))
    if mode=='front':return track(t*2-(0 if key=='FR' else 1)) if key[0]=='F' else [0]*3
    if mode=='single':return track(t) if key=='FR' else [0]*3
    if mode=='lift':return track(t)
    z=math.sin(math.pi*t)**2
    if mode=='squat':return [0,10*z,-21*z]
    if mode=='trim':return [5*z,12*z,8*z]
    q=[0.,0.,0.]
    if key=='FR' and mode!='manual':
        i=['roll','hip','knee'].index(mode)
        q[i]=[5,10,-18][i]*math.sin(2*math.pi*t)*(1 if t<=.5 else [1,.5,.33][i])
    return q
def four(q):
    # All four feet in the same angular position, with a level chassis.
    P=fk(q)['Shin']
    point=P@np.array([50.,-98.1,-155.,1.])
    return dict(q={k:q for k in KEYS},contacts=KEYS,
        feet={k:d+point*side-[0,0,13.] for k,(d,side) in stations.items()})
def inputs():
    source={**{k:x['frames'] for k,x in read(OUT/'routines.json').items()},
        **read(OUT/'torque-paths.json')}
    for k,v in source.items():yield k,False,[local(f) for f in v]
    for k in ['trot','cycle','pace','front','lift','squat','trim','single','roll','hip','knee','manual']:
        n=128 if k=='cycle' else 1 if k=='manual' else 64
        rows=[]
        for i in range(n+1):
            q={a:angles(k,i/n,a) for a in KEYS}
            f=four(q['FR']) if k=='squat' else dict(q=q,contacts=[])
            rows.append(f)
        yield k,k!='squat',rows

def result(v,fixture):
    valid=fixture or v['balanced'] and v['ideal_spread_mm']<=1.
    t=v['fixture_Nm'] if fixture else v['torque_Nm'] if valid else None
    p=leg=axis=None
    if valid:
        idx=np.argmax(abs(t))
        p=float(abs(t.flat[idx]));leg=KEYS[idx//3];axis=AXIS[idx%3]
    return dict(hkLength=v['hkLength'],hkForce=v['hkForce'],hkH=v['hkH'],hkK=v['hkK'],peak=p,leg=leg,axis=axis,support=v['support_margin_mm'],contacts=v['contacts'],torque=t.flatten() if valid else None,
                assist=v['assist'],forceN=v['forceN'],springLength=v['springLength'],momentArm=v['momentArm'],
                gravityR=v['gravity_Nm'][:,0],Rangle=v['Rangle'],
                forces=v.get('forces_N'),spread=v['mesh_spread_mm'],best=v.get('best_possible_peak_Nm'),worst=v.get('extreme_load_peak_Nm'))
def summarize(rs,fixture):
    ok=[i for i,r in enumerate(rs) if r['peak'] is not None]
    at=max(ok,key=lambda i:rs[i]['peak'],default=None)
    best=rs[at] if at is not None else {}
    return dict(peak=best.get('peak'),at=at,leg=best.get('leg'),axis=best.get('axis'),
      R=stiffness_summary(rs,LIMIT) if ok else None,
      minSupport=min((r['support'] for r in rs if r['support'] is not None),default=None),
      invalid=len(rs)-len(ok),count=len(rs),fixture=fixture,
      axisPeaks=np.max([abs(rs[i]['torque']).reshape(4,3) for i in ok],axis=(0,1)) if ok else None,
      worst=max((r['worst'] or r['peak'] for r in rs if r['peak'] is not None),default=None),
      maxSpread=max((r['spread'] for r in rs if r['spread'] is not None),default=None))
def report(source):
    rows,sole,sourceInfo=parts(source)
    print('read meshes',len(rows),sourceInfo,flush=True)
    kg,parts_g,mom,movingKg=normal=model(rows)
    light=model(rows,-1);heavy=model(rows,1)
    print('models',kg,parts_g,light[0],heavy[0],flush=True)
    standing={'neutral':[0,0,0],'standingTrim':[5,12,8],'low':[0,10,-21]}
    stat={k:pose(normal,sole,four(q)) for k,q in standing.items()}
    previous=read(PREV/'evidence/loads.json')
    savings=sum(x['previous_g']-x['g'] for x in rows if 'previous_g' in x)
    d=dict(kg=kg,lightKg=light[0],heavyKg=heavy[0],stall=STALL,voltage=11.1,target=LIMIT,priorTarget=STALL/2,order=KEYS,axis=AXIS,
       spring=spring_info(movingKg),tension=dict(sku='KSSC 2167',free=65.3,rate=.6527,initial=8.82,maximum=104.6,od=10,wire=1.2,turns=39.5),savedPlainG=savings,previousKg=previous['kg'],
       grams=parts_g,modes={},groupMoments=mom,source=sourceInfo,**{k:result(z,False) for k,z in stat.items()})
    details=dict(parts=rows,stationary=stat,source=sourceInfo,springCheck=check_spring(),
         rollPlateG=sum(x['g'] for x in rows if 'rollPlate' in x),
         slicedG=sum(x['g'] for x in rows if 'plate' in x))
    details['springCheck']['manualFR']=[]
    for deg in [-6.,0.,6.]:
        q={key:([deg,0,0] if key=='FR' else [0,0,0]) for key in KEYS}
        v=pose(normal,sole,dict(q=q,contacts=[]))
        details['springCheck']['manualFR'].append(dict(Rdeg=deg,gravityNm=v['gravity_Nm'][0,0],
            springNm=v['assist'][0],motorNm=v['fixture_Nm'][0,0]))
    import edge
    prior_edge=read(OUT/'s2-edge.json')['modes']
    sourceInfo['edgeRef']=digest(OUT/'s2-edge.json')
    worst=0.
    for name,fixture,frames in inputs():
        out={key:[] for key in ['base','light','heavy','rigid']}
        for i,f in enumerate(frames):
            for key,m in [('base',normal),('light',light),('heavy',heavy),('rigid',normal)]:
                if fixture and key=='rigid':continue
                v=pose(m,sole,f,key=='rigid')
                worst=max(worst,v['roll_moment_residual'])
                out[key].append(result(v,fixture))
                if key=='base':
                    out[key][-1]['edge']=None if fixture else edge.evaluate(m,sole,f,v)
        base=summarize(out['base'],fixture)
        base['edge']=None if fixture else edge.summarize([a['edge'] for a in out['base']])
        base['previousEdgeAxes']=None if fixture or name=='crawl' else prior_edge[name]['axisPeaks']
        if base['edge']:assert not base['edge']['invalid'],(name,base['edge']['invalid'])
        ref=previous['modes'].get(name,dict(count=len(frames),fixture=False,peak=None,axisPeaks=[None]*3))
        assert ref['count']==base['count'] and ref['fixture']==base['fixture']
        base.update(previousPeak=ref['peak'],previousAxisPeaks=ref['axisPeaks'])
        for k in ('light','heavy','rigid'):
            if out[k]:base[k]=summarize(out[k],fixture)
        d['modes'][name]=dict(**base,frames=out['base'])
        print(name,len(frames),round(base['peak'] or 0,4),base['invalid'],base['leg'],base['axis'],round(base['minSupport'] or 0,2),flush=True)
    assert len(d['modes'])==28
    d['allR']=stiffness_summary([f for mode in d['modes'].values() for f in mode['frames']],LIMIT)
    details['maxMomentError']=worst
    assert digest(source/'evidence/mesh.json')==sourceInfo['mesh']
    if source==ROOT:
        assert sourceInfo['rear']==digest(OUT/'rear.json')
        assert sourceInfo['rearUnit']==digest(OUT/'rear-unit.json')
        assert sourceInfo['lightSlice']==digest(OUT/'light-slice.json')
        assert sourceInfo['cartridgeNet']==digest(OUT/'cartridge-net.json')
    save(OUT/'loads.json',d)
    save(OUT/'loads-mass.json',details)
    return d,details

if __name__=='__main__':
    from load_text import write
    d,details=report(ROOT)
    write(d,details)
