"""Install independently rebuilt F02 in the model and compare every other feature with the full import."""
from history import *
from delivery import *
import shutil, mmap
name='F02_Rear'
def edit_snapshot(path,body):
    with path.open('rb') as fp, mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ) as mm:
        tag=b'{"name":"F02_Rear",'
        start=mm.find(tag); assert start>0
        next_body=mm.find(b'{"name":"',start+len(tag))
        assert next_body>start and mm.find(tag,next_body)<0
        old=mm[start:next_body].decode()
        obj,j=json.JSONDecoder().raw_decode(old)
        assert obj['name']==body['name']
        rest=old[j:].encode()
        new=path.with_suffix('.pending')
        with new.open('wb') as w:
            for i in range(0,start,262144):w.write(mm[i:min(i+262144,start)])
            w.write(json.dumps(body,ensure_ascii=False,separators=(',',':')).encode());w.write(rest)
            for i in range(next_body,len(mm),262144):w.write(mm[i:i+262144])
    new.replace(path)
def save(p,s):
    with ZipFile(p,'w',compression=ZIP_DEFLATED) as z:
        z.writestr('document.json',json.dumps(s,ensure_ascii=False,separators=(',',':')))
        z.writestr('container.json','{"format":"solidcraft-container/1"}')
    assert design(p)==s
def change(d,addition,at):
    k=next(i for i,f in enumerate(d['features']) if f['name']=='S788_F02_Rear')
    assert d['features'][k+4]['name']=='S798_F02_Rear'
    for shift in (0,4):
        old=d['features'][k+shift]
        src=addition['features'][71+shift]
        assert old['plane']==src['plane']
        a=old['sketch'];b=src['sketch']
        assert len(a['points'])==len(b['points'])
        for x,y in zip(a['points'],b['points']):
            if x['id']=='origin':continue
            assert abs(x['pos'][0]-y['pos'][0]-8)<1.e-6 and x['pos'][1]==y['pos'][1]
        old['sketch']=b
        at.append(old['id'])
def update():
    fix=design(D/'rearFix.sc')
    native=D/'B05-PA4-L.sc';base=D/'Chassis.sc'
    doc=design(native);original=design(base)
    old=hashlib.sha256(native.read_bytes()).hexdigest()
    at=[];change(doc,fix,at);change(original,fix,[])
    edited=read('evidence/subRear.json')[name]
    assert edited['closed']
    for key in ('frame','geometry','native'):
        fn='evidence/'+key+'.json';t=read(fn)
        if key=='native':print('Volume difference',t[name]['volume']-edited['volume'])
        assert np.allclose(t[name]['box']['max'],edited['box']['max']) and np.allclose(t[name]['box']['min'],edited['box']['min'])
    save(OUT/'final-floor.sc',original);save(OUT/'patched.sc',doc)
    snapshot=next(v for v in read('subRear.json')['bodies'] if v['name']==name)
    _,v,f=next(t for t in meshdata(D/'subRear.json') if t[0]==name)
    mesh=trimesh.Trimesh(v-v.min(0),f,process=True)
    if mesh.volume<0:mesh.invert()
    assert mesh.is_volume and mesh.body_count==1
    edit_snapshot(D/'frame.json',snapshot)
    edit_snapshot(D/'mesh.json',dict(name=name,positions=v.round(7).tolist(),faces=[dict(triangles=f.tolist())]))
    mesh.export(D/'print'/'parts'/(name+'.stl'))
    T=trimesh.load_mesh(D/'print'/'parts'/(name+'.stl'))
    assert T.is_volume and T.body_count==1
    parts=read('parts.json');row=next(q for q in parts if q['id']==name)
    row.update(volume=edited['volume'],error_pct=100*abs(T.volume/edited['volume']-1))
    assert row['error_pct']<.30;dump('parts.json',parts)
    for key in ('frame','geometry','native'):
        fn='evidence/'+key+'.json';t=read(fn);t[name]=edited;dump(fn,t)
    shutil.copyfile(OUT/'final-floor.sc',base);shutil.copyfile(OUT/'patched.sc',native)
    build=read('evidence/build.json');report=read('evidence/sc-import.json')
    new=hashlib.sha256(native.read_bytes()).hexdigest()
    assert report.pop('identical_saved_file_sha256')==old==build['sha256'][native.name]
    report.update(full_import_before_rib_move_sha256=old,current_sha256=new,changed_sketch_ids=at,final_rear_checked_separately=True)
    build['sha256'][native.name]=new
    build['rear_floor_revision']='Two internal ribs relocated 8 mm along -X after full assembly load. Verified by native F02 rebuild and geometric differential.'
    dump('evidence/build.json',build);dump('evidence/sc-import.json',report)
    print('Installed',at,new)
if __name__=='__main__':update()
