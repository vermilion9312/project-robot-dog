"""Merge native SolidCraft feature histories, then replay to check the combined assembly."""
from kin import *
import re
from zipfile import ZipFile,ZIP_DEFLATED
def design(k):
    with ZipFile(OUT/'segments'/(k+'.sc')) as z:return json.loads(z.read('document.json'))
def shifted(features,base):
    def sub(x):
        if isinstance(x,dict):return {k:sub(v) for k,v in x.items()}
        if isinstance(x,list):return [sub(y) for y in x]
        if not isinstance(x,str):return x
        match=re.fullmatch('d([0-9]+)',x)
        if match:return 'd'+str(base+int(match[1]))
        return re.sub('F([0-9]+):',lambda m:'F'+str(base+int(m[1]))+':',x)
    q=sub(features)
    for t in q:
        if 'id' in t:t['id']+=base
        if isinstance(t.get('sketch'),int):t['sketch']+=base
        if t.get('sections'):
            for z in t['sections']:z['sketch']+=base
    return q
def join():
    src=design('Skin')
    meta=read('evidence/meta.json')
    assign=[f for f in src['features'] if f['type']=='body_transfer']
    assign=list({x['component']:x for x in assign}.values())
    src['features']=[f for f in src['features'] if f['type']!='body_transfer']
    for i,k in enumerate(['Motor','Pin','Insert','Axle'],1):
        g=design(k)
        assert src['format']==g['format'] and g['next_id']<3000
        src['features']+=shifted(g['features'],3000*i)
        src['params']+=shifted(g['params'],3000*i)
        src['appearances']['bodies'].update(g['appearances']['bodies'])
    src['next_id']=15000
    names={c['id']:c['name'] for c in src['components']}
    for t in assign:
        t['bodies']=[n for n,m in meta.items() if m['group']==names[t['component']]]
        t['id']=src['next_id'];src['next_id']+=1
        src['features'].append(t)
    assert sum(len(t['bodies']) for t in assign)==len(meta)
    for v in src['features']:v.pop('edge_names',None)
    for joint in src['assembly']['joints']:
        if joint['name']=='KFE':joint['limits']=[[radians(-24.),radians(39.2)]]
    axes=['HAA','HFE','KFE']
    drives={j['id']:axes.index(j['name']) for j in src['assembly']['joints'] if j['name'] in axes}
    assert len(drives)==3
    for kind,frames in read('evidence/paths.json').items():
        controls=[dict(index=0,joint=j,points=[[float(i),radians(f['q']['FR'][axis])] for i,f in enumerate(frames)]) for j,axis in drives.items()]
        src['assembly']['studies'].append(dict(id=src['next_id'],name=kind.title(),steps=len(frames)-1,keys=controls))
        src['next_id']+=1
    src['name']='PA4-L HTD-45H S3 FR'
    assert len(src['features'])==len({t['id'] for t in src['features']})
    p=D/'FR.sc'
    with ZipFile(p,'w',compression=ZIP_DEFLATED) as z:
        z.writestr('document.json',json.dumps(src,ensure_ascii=False,separators=(',',':')))
        z.writestr('container.json','{"format":"solidcraft-container/1"}')
    return p
if __name__=='__main__':print(join())
