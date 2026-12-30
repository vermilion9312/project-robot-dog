from delivery import *
from frame import Frame
import hashlib
def transform(k,t):
    o,s=stations[k];r=s[:,None]*t[:,:3]*s[None,:]
    return aff(r,s*t[:,3]+o-r@o)
def poses(t):
    return {group(k,n):dict(zip(('x','y','z','origin'),transform(k,a).T.tolist())) for k in stations for n,a in fk(sample(t)).items()}
def hinges(m):
    keys=[]
    for k,(o,s) in stations.items():
        j=CAD();joints(j)
        for e in j.cmds[:-1]:
            q=e['params'];q['name']=k+'_'+q['name']
            for p in [q['a'],q['b']]:
                p['point']=(o+s*p['point']).tolist()
                p['z']=(p['z']*s*s[1]).tolist()
                p['occurrence']=group(k,p['occurrence'])
            m.cmds.append(e)
        for y in j.cmds[-1]['params']['keys']:
            y['joint']=k+'_'+y['joint'];keys.append(y)
    m.c('motion.study',name='Lift',steps=32,keys=keys)
def diagnostic(m):
    m.c('joint.list');m.c('motion.export',study='Lift',samples=33)
def verify(r,save=False):
    j,t=r[-2:]
    print('Joint stats',len(j['joints']),*[str(j[x])[:200] for x in ['errors','conflicts','floating']],flush=True)
    assert len(j['joints'])==36 and not any(j[key] for key in ('floating','errors','conflicts'))
    pos=[{v['occurrence'].split(':')[0]:v['pose'] for v in f['positions']} for f in t['samples']]
    err=max(np.max(abs(mat-state(poses(i))[k])) for i,z in enumerate(pos) for k,mat in state(z).items())
    print('samples, groups, max residual',len(pos),len(pos[0]),err,flush=True)
    if save:
        dump('evidence/joints.json',j);dump('evidence/poses.json',pos)
    assert len(pos)==33 and len(pos[0])==29 and err<.002
    return err
def dry():
    m=CAD()
    for i,g in enumerate(sorted(set(group(k,n) for k in stations for n in groups))):
        m.group=g;name='Body'+g
        m.register(name,g,C,'other',[0,0,0]);m.cyl(name,'Z',0,2,(i*6,0),1)
    m.finish();hinges(m);diagnostic(m);verify(sc(m.cmds))
def assembly():
    leg=Machine().blanks();m=mult(leg)
    def rename(v):
        if isinstance(v,list):return [rename(e) for e in v]
        if isinstance(v,dict):return {k:rename(x) for k,x in v.items()}
        return 'FR_'+v if isinstance(v,str) and v in leg.meta else v
    chassis=Frame().make()
    m.cmds=rename(leg.cmds)+chassis.cmds
    ns=lambda p:[p+'_'+n for n in leg.meta]
    m.c('solid.move',bodies=ns('FR'),translate=stations['FR'][0].tolist(),name='Starboard_fore')
    m.c('solid.move',bodies=ns('FR'),translate=[-280,0,0],copy=True,body_names=ns('RR'),name='Starboard_aft')
    m.c('solid.mirror',bodies=ns('FR')+ns('RR'),plane='XZ',body_names=ns('FL')+ns('RL'),name='Port_pair')
    m.meta.update(chassis.meta)
    m.finish();hinges(m);return m
def build():
    m=assembly();m.c('document.inspect',measure=True)
    dump('evidence/features.json',dict(commands=m.cmds))
    print('Start',time.ctime(),len(m.cmds),len(m.meta),flush=True)
    r=sc(m.cmds,'--save',D/'B06.sc')
    print('Saved',time.ctime(),flush=True)
    doc=r[-1];failures=[f for f in doc['timeline'] if f.get('warning') or f.get('error')]
    print('warnings',failures[:3],flush=True)
    b={x['name']:dict(box=x['bbox'],volume=x['volume_mm3'],closed=x['closed']) for x in doc['bodies']}
    dump('evidence/native.json',b)
    assert b.keys()==m.meta.keys() and all(x['closed'] and x['volume']>0 for x in b.values())
    assert not failures and all(f['wires_ok'] and not f['dof'] and f['status']=='solved' for f in doc['sketches'])
    err=None
    g=geo_legs();g.update(read('evidence/frame.json'))
    assert all(abs(x['volume']-g[n]['volume'])<.012 and np.allclose(x['box']['min'],g[n]['box']['min'],atol=.002) and np.allclose(x['box']['max'],g[n]['box']['max'],atol=.002) for n,x in b.items())
    dump('evidence/build.json',dict(features=len(doc['timeline']),profiles=len(doc['sketches']),bodies=len(b),warnings=0,errors=0,closed=True,groups=29,joints=36,drive_axes=12,FK_error=err,sha256={f:hashlib.sha256((D/f).read_bytes()).hexdigest() for f in ['B06.sc']}))
def check(fmt):
    r=sc([dict(command='document.inspect',params={'measure':True})],'--in',D/('B06.'+fmt),'--fail-on-import-warnings')[0]
    g=read('evidence/native.json')
    b=r['bodies'];err=max(abs(p-q) for p,q in zip(sorted(i['volume_mm3'] for i in b),sorted(i['volume'] for i in g.values())))
    print(fmt,len(b),err,flush=True)
    assert len(b)==len(g) and all(i['closed'] for i in b) and err<.015
    dump('evidence/'+fmt+'-import.json',dict(bodies=len(b),closed=True,volume_difference=err))
if __name__=='__main__':
    for x in sys.argv[1:]:
        if x in ['step','sc']:check(x)
        else:globals()[x]()

