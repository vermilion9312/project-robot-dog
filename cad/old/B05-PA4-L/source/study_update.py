"""Patch only motion keys, preserving all already reopened geometry. Verify the entire trajectory with the same joints on lightweight rigid groups."""
from build import *
from history import design,ZipFile,ZIP_DEFLATED
import copy
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=D/'B05-PA4-L.sc'
    a=design(p)
    prior=copy.deepcopy(a)
    info=read('evidence/build.json');assert info['sha256'][p.name]==hashfile(p)
    byid={j['id']:j['name'] for j in a['assembly']['joints']}
    seq=read('evidence/torque-paths.json')
    m=CAD()
    for i,g in enumerate(sorted(set(group(k,n) for k in stations for n in groups))):
        m.group=g;name='Body'+g
        m.register(name,g,C,'other',[0,0,0]);m.cyl(name,'Z',0,2,(i*6,0),1)
    m.finish();hinges(m)
    snap={j['name']:j for j in a['assembly']['joints']}
    for c in m.cmds:
        if c['command']!='joint.create':continue
        q=c['params']
        for side in ('a','b'):
            for unit in ('point','z'):assert np.allclose(snap[q['name']][side]['snap'][unit],q[side][unit])
    for kind in ('sit','walk'):
        st=next(t for t in a['assembly']['studies'] if t['name'].lower()==kind)
        keys=[]
        assert len(st['keys'])==12 and st['steps']==len(seq[kind])-1
        for row in st['keys']:
            joint=byid[row['joint']]
            leg,key=joint.split('_')
            i=['HAA','HFE','KFE'].index(key)
            data=[[float(n),radians(f['q'][leg][i])] for n,f in enumerate(seq[kind])]
            if kind=='sit':row['points']=data
            else:assert np.allclose(data,row['points'])
            keys.append(dict(joint=joint,points=[[n,degrees(q)] for n,q in row['points']]))
        m.c('motion.study',name=st['name'],steps=st['steps'],keys=keys)
        m.c('motion.export',study=st['name'],samples=len(seq[kind]))
    r=sc(m.cmds)
    check={}
    for (kind,frames),z in zip([('sit',seq['sit']),('walk',seq['walk'])],[r[-3],r[-1]]):
        assert len(z['samples'])==len(frames)
        err=0.
        for f,s in zip(frames,z['samples']):
            results=state({p['occurrence'].split(':')[0]:p['pose'] for p in s['positions']})
            assert len(results)==29
            for k in stations:
                for n,u in fk(f['q'][k]).items():err=max(err,float(abs(transform(k,u)-results[group(k,n)]).max()))
        assert err<.002,err
        check[kind]=dict(frames=len(frames),max_pose_residual=err)
    new=OUT/'revision.sc'
    with ZipFile(new,'w',compression=ZIP_DEFLATED) as z:
        z.writestr('document.json',json.dumps(a,ensure_ascii=False,separators=(',',':')))
        z.writestr('container.json','{"format":"solidcraft-container/1"}')
    assert design(new)==a
    def omit(x):
        x=copy.deepcopy(x)
        for s in x['assembly']['studies']:
            if s['name']=='Sit':del s['keys']
        return x
    assert omit(prior)==omit(a)
    print(check,flush=True)
    sc_info=read('evidence/sc-import.json')
    if prior!=a:
        sc_info['source_before_sit_update']=sc_info.pop('identical_saved_file_sha256',hashfile(p))
        sc_info['only_sit_keys_changed']=True
        sc_info['geometry_and_joints_unchanged']=True
        p.write_bytes(new.read_bytes())
    info['sha256'][p.name]=hashfile(p);info['checked_studies']=check
    sc_info['current_sha256']=hashfile(p);sc_info['rigid_group_checks']=check
    dump('evidence/sc-import.json',sc_info);dump('evidence/build.json',info)
if __name__=='__main__':main()
