from leg import *
import hashlib
def build():
    machine=Machine().assembly()
    for n,axis in machine.axes.items():machine.meta[n]['axis']=list(axis)
    from modules import prepare
    from join import join
    if '--cached' not in sys.argv:prepare()
    model=join()
    v=CAD();v.c('document.inspect',measure=True);v.c('joint.list')
    moves={'Lift':[sample(i) for i in range(33)]}
    moves.update({k.title():[f['q']['FR'] for f in frames] for k,frames in read('evidence/paths.json').items()})
    for name,qs in moves.items():v.c('motion.export',study=name,samples=len(qs))
    print('Replaying assembly',model,flush=True)
    result=sc(v.cmds,'--in',model,'--out',D/'FR.step')
    doc,j=result[:2]
    warnings=[p for p in doc['timeline'] if p.get('error') or p.get('warning')]
    print('Built',len(doc['bodies']),str(warnings)[:450],'Joint status',len(j['joints']),str(j['errors'])[:250],flush=True)
    assert not warnings
    assert not any(j[key] for key in ('floating','errors','conflicts')) and len(j['joints'])==9
    assert all(f['wires_ok'] and not f['dof'] and f['status']=='solved' for f in doc['sketches'])
    err=0
    for (name,qs),motion in zip(moves.items(),result[2:]):
        assert len(motion['samples'])==len(qs)
        for q,x in zip(qs,motion['samples']):
            y=state({p['occurrence'].split(':')[0]:p['pose'] for p in x['positions']})
            err=max(err,max(np.max(abs(fk(q)[t]-y[t])) for t in groups))
        print(name,len(qs),'max FK error',err)
    assert err<.002
    b={x['name']:dict(box=x['bbox'],volume=x['volume_mm3'],closed=x['closed']) for x in doc['bodies']}
    assert b.keys()==machine.meta.keys() and all(x['closed'] and x['volume']>0 for x in b.values())
    unit=read('evidence/unit.json')
    delta=max(abs(x['volume']-unit[k]['volume']) for k,x in b.items())
    assert delta<.012 and all(np.allclose(x['box'][h],unit[k]['box'][h],atol=.002) for k,x in b.items() for h in ('min','max')),delta
    dump('evidence/build.json',dict(bodies=len(b),sketches=len(doc['sketches']),timeline=len(doc['timeline']),closed=True,errors=0,warnings=0,joints=9,volume_delta_mm3=delta,motion_samples={k:len(v) for k,v in moves.items()},max_FK_delta=err,sha256=hashlib.sha256((D/'FR.sc').read_bytes()).hexdigest()))
    dump('evidence/meta.json',machine.meta)
    dump('evidence/native.json',b)
    dump('evidence/joints.json',j)
    dump('evidence/hardware.json',dict(inserts=machine.inserts,bolts=machine.bolts))
    print('Native replay OK',flush=True)
if __name__=='__main__':build()
