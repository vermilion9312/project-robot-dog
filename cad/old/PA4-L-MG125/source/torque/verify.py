"""Independent checks on the exported 28-mode calculation. No CAD session needed."""
from load_math import OUT, read, digest, LIMIT, DRIVE, KEYS, G
import csv, json, numpy as np

def validate(folder=OUT):
    d=read(folder/'loads.json')
    details=read(folder/'loads-mass.json')
    assert d['source']==details['source']
    for name,h in d['source'].items():
        assert digest((OUT if name in ('torque-paths.json','routines.json') else folder)/name)==h,name
    assert len(d['modes'])==28 and d['target']==LIMIT and d['order']==KEYS
    assert abs(sum(d['grams'].values())-1000*d['kg'])<1e-6
    assert abs(2*(d['leftPrintG']+d['rightPrintG'])+d['framePrintG']-d['grams']['pla']-d['grams']['tpu'])<1e-6
    assert abs(d['grams']['servo']-12*55)<1e-9
    assert (np.abs(np.asarray(d['outputTarget'])-LIMIT*DRIVE)<1e-9).all()
    assert abs(sum(x['g']*(1 if x['group']=='Chassis' else 4) for x in details['parts'])-1000*d['kg'])<1e-6
    assert all(x['category']!='insert' for x in details['parts'])
    files=read(OUT/'gait-report.json')
    for n,h in files['path_sha256'].items():assert digest(OUT/n)==h
    assert abs(files['motions']['walk']['travel_mm'][0]-52)<1e-6
    assert abs(files['motions']['crawl']['travel_mm'][0]-52)<1e-6
    assert files['motions']['crawl']['seconds']==files['motions']['walk']['seconds']==4.
    report=dict(kg=d['kg'],modes=len(d['modes']),samples=0,groundSamples=0,edgeCases=0,
                maxForceResidualN=0.,invalid=0,edgeInvalid=0,minSupportMm=1000.,
                minMarginNm=LIMIT,minEdgeMarginNm=LIMIT,minExtremeMarginNm=LIMIT)
    for n,a in d['modes'].items():
        frames=a['frames'];fixture=a['fixture']
        assert len(frames)==a['count']
        if n in files['motions']:assert len(frames)==files['motions'][n]['samples']
        report['samples']+=len(frames)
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
        assert edge['extreme']+1.e-8>=edge['peak']
        for r in ok:
            force=np.asarray(r['forces'])
            assert force.min()>-1.e-7
            assert all(abs(force[i])<1.e-8 for i,k in enumerate(KEYS) if k not in r['contacts'])
            report['maxForceResidualN']=max(report['maxForceResidualN'],abs(force.sum()-G*d['kg']))
    assert report['maxForceResidualN']<1.e-6
    assert report['invalid']==report['edgeInvalid']==0
    print(json.dumps(report,indent=2))
    return report

if __name__=='__main__':
    report=validate()
    with (OUT/'torque.csv').open(encoding='utf-8-sig') as f:assert len(list(csv.reader(f)))==29
    (OUT/'loads-validation.json').write_text(json.dumps(report,indent=2),'utf8')

