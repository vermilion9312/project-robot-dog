"""Assemble original SolidCraft features for the E leg with D's unchanged linkage joints."""
from leg_sections_e import *
from drive import CENT
def combine():
    m=Assembly().geometry()
    m.finish();joints125(m)
    # Reuse the full previous leg tree with the revised joint anchors and drive sign.
    doc=design(SRC/'leg.sc')
    doc['name']='PA4-L-MG125-E-FR'
    cid={a['id']:a['name'] for a in doc['components']}
    assert {n:cid[f['component']] for f in doc['features']if f['type']=='body_transfer'for n in f['bodies']}=={n:v['group'] for n,v in m.meta.items()}
    features=[];params=[]
    inspected={n:[]for n in ['timeline','bodies','sketches']}
    new=E/'leg.json'
    with new.open('w',encoding='utf8')as fp:
        fp.write('{"schema":1,"unit":"mm","design":"leg","parameters":[],"bodies":[')
        start=True
        for idx,names in enumerate(units(m)):
            stem=F/str(idx)
            assert stem.with_suffix('.key').exists()
            z=design(stem.with_suffix('.sc'))
            assert set(z['appearances']['bodies'])==set(names)
            fs,ps=geometry(z,{},idx*1500)
            assert max(f['id']for f in z['features'])<1500
            features.extend(fs);params.extend(ps)
            meta=read(stem.with_suffix('.inspect'))
            for key in inspected:inspected[key].extend(meta[key])
            snap=read(stem.with_suffix('.json'))
            for b in snap['bodies']:
                if not start:fp.write(',')
                start=False
                fp.write(json.dumps(b,separators=(',',':')))
            del snap
        fp.write('],"edits":[],"failures":[]}')
    assert max(f['id'] for f in features)<8000 and len(set(r['name'] for r in params))==len(params)
    assert len(inspected['bodies'])==227
    (E/'leg-inspect.json').write_text(json.dumps(inspected,separators=(',',':')))
    for part in doc['components']:part['id']+=8000
    for occ in doc['occurrences']:
        occ['id']+=8000;occ['component']+=8000
    for f in doc['features']:
        if f['type']=='body_transfer':
            for k in ('component','id','to'):f[k]+=8000
            features.append(f)
    assembly=doc['assembly']
    motors={v['params']['name']:v['params']for v in m.cmds if v['command']=='joint.create'}
    for j in assembly['joints']:
        j['id']+=8000
        for tag in 'ab':
            j[tag]['occurrence']+=8000
            j[tag]['snap']['point']=motors[j['name']][tag]['point']
    for j in assembly['links']:
        j['a']+=8000;j['b']+=8000
        if abs(j['ratio'])==3.6:j['ratio']=3.6
    for track in assembly['studies']:
        track['id']+=8000
        for a in track['keys']:a['joint']+=8000
    doc.update(features=features,params=params,next_id=doc['next_id']+8000)
    write_native(LEG,doc)
    print(len(features),'features and',len(params),'parameters',flush=True)
if __name__=='__main__':combine()
