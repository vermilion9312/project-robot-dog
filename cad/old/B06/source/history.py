"""Recombine the two SolidCraft feature histories and the existing B04 joint layout.
No B-rep or display caches are copied. Load the new feature list with the SolidCraft CLI to verify it.
Used only for low-memory builds of this specific revision."""
from cad import *
from zipfile import ZipFile,ZIP_DEFLATED
import re,hashlib
def design(p):
    with ZipFile(p) as z:return json.loads(z.read('document.json'))
def join():
    src=design(D/'source/layout.zip');l=design(D/'Module.sc');f=design(D/'Chassis.sc')
    assert src['format']==l['format']==f['format']=='solidcraft/102'
    names=set(read('evidence/unit.json'))
    def maps(x,string):
        if isinstance(x,dict):return {k:maps(v,string) for k,v in x.items()}
        if isinstance(x,list):return [maps(y,string) for y in x]
        return string(x) if isinstance(x,str) else x
    leg=maps(l['features'],lambda s: 'FR_'+s if s in names else s)
    def shifted(features,base):
        def sub(x):
            match=re.fullmatch('d([0-9]+)',x)
            if match:return 'd'+str(base+int(match[1]))
            return re.sub('F([0-9]+):',lambda m:'F'+str(base+int(m[1]))+':',x)
        q=maps(features,sub)
        for t in q:
            if 'id' in t:t['id']+=base
            if isinstance(t.get('sketch'),int):t['sketch']+=base
            if t.get('sections'):
                for z in t['sections']:z['sketch']+=base
        return q
    place=shifted([v for v in src['features'] if v['name'] in ['Starboard_fore','Starboard_aft','Port_pair']],6000)
    assign=[v for v in src['features'] if v['type']=='body_transfer']
    assert len(place)==3 and len(assign)==1010
    assert set(place[0]['bodies'])=={'FR_'+n for n in names}
    src['features']=leg+shifted(f['features'],3200)+place+assign
    for v in src['features']:v.pop('edge_names',None)
    src['params']=l['params']+shifted(f['params'],3200)
    src['next_id']=max(t['id'] for t in src['features'])+1
    src['name']='B06'
    # Preserve group and joint keys, but take material assignments from the current assembly.
    from build import assembly
    for k,r in assembly().meta.items():
        src['appearances']['bodies'][k]['color']=list(bytes.fromhex(r['color'][1:]))
    assert len(src['features'])==len({t['id'] for t in src['features']})
    p=D/'evidence'/'assembly-draft.sc'
    with ZipFile(p,'w',compression=ZIP_DEFLATED) as z:
        z.writestr('document.json',json.dumps(src,ensure_ascii=False,separators=(',',':')))
        z.writestr('container.json','{"format":"solidcraft-container/1"}')
    return p
if __name__=='__main__':print(join())


