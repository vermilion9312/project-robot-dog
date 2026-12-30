"""Apply the verified one-sketch correction to the front floor before merging component histories."""
from history import *
import shutil
a=design(D/'Chassis.sc');b=design(D/'frontFix.sc')
diff=[i for i,(x,y) in enumerate(zip(a['features'],b['features'])) if x!=y]
assert diff==[17] and all(q in a['params'] for q in b['params'])
a['features'][17]=b['features'][17]
for f in a['features']:f.pop('edge_names',None)
p=OUT/'deck.sc'
with ZipFile(p,'w',compression=ZIP_DEFLATED) as z:
    z.writestr('document.json',json.dumps(a,ensure_ascii=False,separators=(',',':')))
    z.writestr('container.json','{"format":"solidcraft-container/1"}')
old=read('evidence/frame.json');new=read('evidence/subFront.json')
assert [k for k,v in new.items() if abs(v['volume']-old[k]['volume'])>.001]==['F01_Front']
print('Floor mass after reinforcement',new['F01_Front']['volume']*.000835)
old.update(new)
if 'install' in sys.argv:
    sub=read('subFront.json')
    sk=next(q for q in sub['bodies'] if q['name']=='F01_Front')
    path=D/'frame.json'
    s=path.read_text('utf8')
    i=s.index('{"name":"F01_Front","material"')
    ref,j=json.JSONDecoder().raw_decode(s,i)
    assert ref['name']==sk['name'] and sk['closed']
    for k in ['positions','faces','edges','normals','indices','vertices','bbox','volume_mm3','closed','watertight','triangles','size','shells','mass','record']:
        if k in sk:ref[k]=sk[k]
    missing=[k for k in sk if ref.get(k)!=sk[k]]
    print('Nongeometry fields',missing)
    assert set(missing).issubset({'id','material','color','name','appearance','index','source','component','occurrence','visible'})
    with path.open('w',encoding='utf8') as w:
        w.write(s[:i]);json.dump(ref,w,separators=(',',':'));w.write(s[j:])
    dump('evidence/frame.json',old)
    shutil.copyfile(p,D/'Chassis.sc')
    print('Installed',len(old))
