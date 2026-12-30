from delivery import *
from frame import Frame
import hashlib
def transform(k,t):
    o,s=stations[k];r=s[:,None]*t[:,:3]*s[None,:]
    return aff(r,s*t[:,3]+o-r@o)
def study():
    return read('evidence/gait.json')['walk']
def poses(f):
    from presenter import groupMatrices
    return groupMatrices(f['q'])
def hinges(m):
    keys=[];frames=study()
    for k,(o,s) in stations.items():
        j=CAD();joints(j)
        for e in j.cmds[:-1]:
            q=e['params'];q['name']=k+'_'+q['name']
            for p in [q['a'],q['b']]:
                p['point']=(o+s*p['point']).tolist()
                p['z']=(p['z']*s*s[1]).tolist()
                p['occurrence']=group(k,p['occurrence'])
            m.cmds.append(e)
        def command(f):
            r,h,c=f['q'][k];d=driver(r)
            return [r,h,c,d,r-d]
        for i,jt in enumerate(['HAA','HFE','KFE','Motor','SlidePin']):
            keys.append(dict(joint=k+'_'+jt,points=[[n,command(f)[i]] for n,f in enumerate(frames)]))
    m.c('motion.study',name='Walk',steps=len(frames)-1,keys=keys)
def diagnostic(m):
    m.c('joint.list');m.c('motion.export',study='Walk',samples=len(study()))
def verify(r,save=False):
    j,t=r[-2:]
    print('Joint stats',len(j['joints']),*[str(j[x])[:200] for x in ['errors','conflicts','floating']],flush=True)
    assert len(j['joints'])==44 and not any(j[key] for key in ('floating','errors','conflicts'))
    pos=[{v['occurrence'].split(':')[0]:v['pose'] for v in f['positions']} for f in t['samples']]
    err=0;frames=study()
    for z,f in zip(pos,frames):
        expected=state(poses(f))
        for k,mat in state(z).items():err=max(err,np.max(abs(mat-expected[k])))
    print('samples, groups, max residual',len(pos),len(pos[0]),err,flush=True)
    if save:
        dump('evidence/joints.json',j);dump('evidence/poses.json',pos)
    assert len(pos)==len(frames) and len(pos[0])==37 and err<.002
    return err
def dry():
    m=CAD()
    for i,g in enumerate(sorted(set(group(k,n) for k in stations for n in groups))):
        m.group=g;name='Body'+g
        m.register(name,g,C,'other',[0,0,0]);m.cyl(name,'Z',0,2,(i*6,0),1)
    m.finish();hinges(m);diagnostic(m);verify(sc(m.cmds,'--save',D/'evidence'/'scaffold.sc'))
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
if __name__=='__main__':dry()
