"""Independent checks on the exported 34-mode calculation. No CAD session needed."""
from load_math import OUT, read, digest, LIMIT, DRIVE, KEYS, G
import csv, json, numpy as np
import reference
from kin import CENT
from load_math import stations

def check_paths():
    files=read(OUT/'gait-report.json')
    for n,h in files['path_sha256'].items():assert digest(OUT/n)==h
    paths={**read(OUT/'torque-paths.json'),**{k:v['frames'] for k,v in read(OUT/'routines.json').items()}}
    poses=read(OUT/'poses.json')
    prior=reference.read()
    fr=read(OUT/'qFR.json')
    assert len(paths)==len(poses)==len(files['motions'])==len(fr)==22
    assert files['reference']==prior['version']
    assert files['stationX_mm']==112. and files['rollPivot_y_mm']==-82. and files['contact_y_mm']==-136.1
    for k,(p,mirror) in stations.items():
        assert p.tolist()==[112 if k[0]=='F' else -112,-10 if k[1]=='R' else 10,0]
    assert abs(np.linalg.norm(CENT[1])-31.0)<1e-8
    assert abs(np.linalg.norm(np.subtract(CENT[2],[43.,0.,0.]))-36.12478373637689)<1e-8
    assert CENT[1][2]==CENT[2][2]
    for k,seq in paths.items():
        assert poses[k]==[f['q'] for f in seq]
        assert fr[k]==[q['FR'] for q in poses[k]]
        a=files['motions'][k]
        if k=='levelWalk':
            assert a['in_range'] and a['samples']==97 and len(seq)==97
            assert a['cycles']==1 and a['seconds']==files['motions']['walk']['seconds']
            assert a['footfall']['countHistogram']=={'0':0,'1':0,'2':0,'3':36,'4':60}
            assert abs(a['footfall']['maxLiftMm']-12)<1.e-6
            assert all(f['roll_deg']==f['pitch_deg']==f['yaw_deg']==0 for f in seq)
            assert all(np.array_equal(np.asarray(f['rotation']),np.eye(3)) for f in seq)
            shifts=np.array([f['shift'] for f in seq])
            assert np.all(shifts[:,1:]==0.) and np.max(abs(np.diff(shifts[:,0])*24.-13.))<1.e-9
            for j in KEYS:
                pts=np.array([np.add(f['feet'][j],f['shift'])for f in seq])
                lat=(141 if j[0]=='F' else 132)*(1 if j[1]=='L' else -1)-.65
                assert np.allclose(pts[:,1],lat) and np.min(np.diff(pts[:,0]))>=-1.e-7
                assert abs(pts[-1,0]-pts[0,0]-52.)<1.e-6
                assert all(np.linalg.norm(pts[t+1]-pts[t])<1.e-6
                           for t in range(96) if j in seq[t]['contacts'] and j in seq[t+1]['contacts'])
            continue
        b=prior['modes'][k]
        assert len(seq)==a['samples']==b['samples']
        assert a['seconds']==b['seconds'] and a.get('cycles')==b.get('cycles')
        assert np.linalg.norm(np.subtract(a['travel_mm'],b['travel_mm']))<1.e-6
        assert abs(a['yaw_travel_deg']-b['yaw_travel_deg'])<1.e-6
        assert a['priorLiftDeviationMm']<1.e-6 and a['in_range']
        assert a['projected_contact_slip_mm']<1.e-5
        if 'footfall' in b:
            for t in ('liftoff','touchdown','countHistogram'):
                assert a['footfall'][t]==b['footfall'][t]
    expected={'gaitCrawl':[(18,'RR'),(42,'FR'),(66,'RL'),(90,'FL')],
              'walk':[(21,'RR'),(45,'FR'),(69,'RL'),(93,'FL')],
              'levelWalk':[(23,'RR'),(35,'FR'),(71,'RL'),(83,'FL')],
              'gaitTrot':[(0,'FR RL'),(48,'FL RR')],
              'gaitPace':[(0,'FR RR'),(48,'FL RL')],
              'bound':[(0,'RL RR'),(48,'FL FR')],
              'gallop':[(0,'RR'),(8,'RL'),(42,'FR'),(50,'FL')]}
    assert list(expected)==files['gaitIds']
    expected['crawl']=expected['walk']
    for k,events in expected.items():
        seq=paths[k]
        a=files['motions'][k]
        assert a['seconds']==4. and len(seq)==97 and a['in_range']
        assert np.max(abs(np.subtract(seq[-1]['shift'],seq[0]['shift'])-[52.,0.,0.]))<1.e-6
        assert a['projected_contact_slip_mm']<1.e-5 and a['loop_joint_error_deg']<1.e-6
        contacts=[set(f['contacts']) for f in seq[:-1]]
        actual=[(i,' '.join(sorted(c-contacts[i-1]))) for i,c in enumerate(contacts) if c-contacts[i-1]]
        assert actual==events,(k,actual)
        for leg in KEYS:
            points=np.array([np.add(f['shift'],f['feet'][leg]) for f in seq])
            assert np.max(abs(points[-1]-points[0]-[52.,0.,0.]))<1.e-5
            assert np.min(points[:,2])>=-168.-1.e-5
            assert all((leg in f['contacts'])==(p[2]<-168.+1.e-5) for f,p in zip(seq,points))
    return files

def check_stroke(d,m):
    for tag,length,force in [('spring','springLength','forceN'),('tension','hkLength','hkForce')]:
        spec=d[tag]
        s=m['stroke'][tag]
        positions=np.array([r[length] for r in m['frames']])
        x=positions+spec['pin']-spec['L']
        assert abs(x.max()-s['maxSampleExtensionMm'])<1.e-7
        assert s['minExtensionMm']-1.e-7<=x.min() and s['maxExtensionMm']+1.e-7>=x.max()
        assert abs(s['spareMm']-.7*spec['xmax']+s['maxExtensionMm'])<1.e-8
        assert min(s['spareMm'],s['minExtensionMm'])>0 and s['maxForceN']<spec['maxN']
        assert np.max(abs(spec['P']+spec['rate']*x-[r[force] for r in m['frames']]))<1.e-7

def check_dynamic(d,m):
    frames=m['frames']
    for f in frames:
        s=f['screen']
        tau=abs(np.array(s['torque']))
        assert abs(s['peak']-tau.max())<1.e-8 and abs(s['gap']+s['peak']-LIMIT)<1.e-8
        assert abs(sum(s['forces'])+s['missingForceN']-d['kg']*G)<1.e-6
        n=len(f['contacts'])
        for k,w in zip(KEYS,s['forces']):
            assert abs(w-(d['kg']*G/n if k in f['contacts'] else 0.))<1.e-7
        if n<3:
            assert all(f[k] is None for k in ('peak','gap','leg','axis','torque','edge','forces'))
    assert m['invalid']==sum(r['peak'] is None for r in frames)>0
    assert m['screen']['maxUnloadedPeak']<LIMIT
    assert abs(m['screen']['peak']-max(r['screen']['peak'] for r in frames))<1.e-8

def validate(folder=OUT):
    d=read(folder/'loads.json')
    details=read(folder/'loads-mass.json')
    assert d['source']==details['source']
    for name,h in d['source'].items():
        assert digest((OUT if name in ('torque-paths.json','routines.json') else folder)/name)==h,name
    assert len(d['modes'])==34 and d['target']==LIMIT and d['order']==KEYS
    assert abs(sum(d['grams'].values())-1000*d['kg'])<1e-6
    assert abs(2*(d['leftPrintG']+d['rightPrintG'])+d['framePrintG']-d['grams']['pla']-d['grams']['tpu'])<1e-6
    assert abs(d['grams']['servo']-12*55)<1e-9
    for i,n in enumerate('HK',start=1):
        hub=next(v for v in details['parts'] if v['id']==n+'_Horn')
        assert np.linalg.norm(np.subtract(hub['center_mm'],CENT[i])[[0,2]])<.02
    assert (np.abs(np.asarray(d['outputTarget'])-LIMIT*DRIVE)<1e-9).all()
    assert abs(sum(x['g']*(1 if x['group']=='Chassis' else 4) for x in details['parts'])-1000*d['kg'])<1e-6
    assert all(x['category']!='insert' for x in details['parts'])
    for tag in ('spring','tension'):assert abs(d['grams'][tag]-4*d[tag]['g'])<1.e-8
    files=check_paths()
    report=dict(reference=files['reference'],pathsCompared=len(files['motions'])-1,totalPaths=len(files['motions']),extraPaths=['levelWalk'],
                maxLiftDeviationMm=max(m['priorLiftDeviationMm'] for k,m in files['motions'].items() if k!='levelWalk'),
                maxProjectedSlipMm=max(m['projected_contact_slip_mm'] for m in files['motions'].values()),
                kg=d['kg'],modes=len(d['modes']),samples=0,groundSamples=0,edgeCases=0,
                maxForceResidualN=0.,invalid=0,edgeInvalid=0,minSupportMm=1000.,
                minMarginNm=LIMIT,minEdgeMarginNm=LIMIT,minExtremeMarginNm=LIMIT,
                minExtreme105MarginNm=LIMIT,minExtreme110MarginNm=LIMIT,maxReactionFraction=0.,minRSpareMm=100.,minHKSpareMm=100.,
                dynamicSamples=0,dynamicOutsideStatic=0,dynamicScreens={})
    for n,a in d['modes'].items():
        frames=a['frames'];fixture=a['fixture']
        assert len(frames)==a['count']
        if n in files['motions']:assert len(frames)==files['motions'][n]['samples']
        report['samples']+=len(frames)
        assert max(a['speedDegS'])<400.
        check_stroke(d,a)
        for tag,key in [('spring','minRSpareMm'),('tension','minHKSpareMm')]:
            report[key]=min(report[key],a['stroke'][tag]['spareMm'])
        assert a['dynamic']==(n in files['dynamicIds'])
        if a['dynamic']:
            check_dynamic(d,a)
            report['dynamicSamples']+=len(frames)
            report['dynamicOutsideStatic']+=a['invalid']
            report['dynamicScreens'][n]={k:a['screen'][k] for k in ('peak','gap','maxUnloadedPeak','maxContactJigFraction','exceeded')}
            continue
        z=a['speedSensitivity']
        assert abs(z['ratio']-z['speedDegS']/400.-z['endpointNm']/d['stall'])<1.e-8
        ok=[r for r in frames if r['peak'] is not None]
        report['invalid']+=len(frames)-len(ok)
        assert a['invalid']==len(frames)-len(ok)
        tau=abs(np.array([r['torque'] for r in ok])).reshape(-1,4,3)
        assert np.max(abs(a['axisPeaks']-tau.max((0,1))))<1.e-8
        assert np.max(abs(np.array([r['peak'] for r in ok])-tau.max((1,2))))<1.e-8
        assert abs(a['gap']-(LIMIT-tau.max()))<1.e-9
        report['minMarginNm']=min(report['minMarginNm'],a['gap'])
        if fixture:
            assert a['edge'] is None and all(x['forces'] is None for x in ok)
            continue
        report['groundSamples']+=len(frames)
        edge=a['edge']
        count=sum(2**len(x['contacts']) for x in frames)
        assert count==edge['count']
        report['edgeCases']+=count
        report['edgeInvalid']+=edge['invalid']
        report['minSupportMm']=min(report['minSupportMm'],edge['minSupport'],a['minSupport'])
        report['minEdgeMarginNm']=min(report['minEdgeMarginNm'],LIMIT-edge['peak'])
        report['minExtremeMarginNm']=min(report['minExtremeMarginNm'],LIMIT-edge['extreme'])
        report['minExtreme105MarginNm']=min(report['minExtreme105MarginNm'],LIMIT-edge['extreme105'])
        report['minExtreme110MarginNm']=min(report['minExtreme110MarginNm'],LIMIT-edge['extreme110'])
        report['maxReactionFraction']=max(report['maxReactionFraction'],edge['maxShare'])
        assert abs(edge['concentrated']['peak']-edge['extreme'])<1.e-9
        assert edge['extreme']+1.e-8>=edge['peak']
        for r in ok:
            force=np.asarray(r['forces'])
            assert force.min()>-1.e-7
            assert all(abs(force[i])<1.e-8 for i,k in enumerate(KEYS) if k not in r['contacts'])
            report['maxForceResidualN']=max(report['maxForceResidualN'],abs(force.sum()-G*d['kg']))
            e=r['edge'];p=e['concentrated']
            assert abs(e['extreme']-max(map(abs,p['torque'])))<1.e-9
            assert np.allclose(np.reshape(e['extremeByMotor'],(4,3)).max(0),e['extremeAxes'],rtol=0,atol=1.e-9)
            for j,tag in enumerate(('roll','hip','knee')):
                z=p[tag]
                assert abs(e['extremeAxes'][j]-max(map(abs,z['torque'][j::3])))<1.e-9
                assert min(z['forces'])>=-1.e-7 and abs(sum(z['forces'])-G*d['kg'])<1.e-6
                assert max(z['forces'])<=G*d['kg']*e['maxShare']+1.e-6
    assert report['maxForceResidualN']<1.e-6
    assert report['invalid']==report['edgeInvalid']==0
    assert min(report[k] for k in ('minSupportMm','minMarginNm','minExtremeMarginNm','minExtreme105MarginNm'))>0
    print(json.dumps(report,indent=2))
    return report

if __name__=='__main__':
    report=validate()
    with (OUT/'torque.csv').open(encoding='utf-8-sig') as f:assert len(list(csv.reader(f)))==35
    (OUT/'loads-validation.json').write_text(json.dumps(report,indent=2),'utf8')

