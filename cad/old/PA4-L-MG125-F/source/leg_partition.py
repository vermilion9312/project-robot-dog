"""Memory-bounded native replay of the exact compact leg history.
Partitions contain all 41 occurrences and exactly the same joints and motion tracks.
"""
from full_native import *
import collections
SPLIT=OUT/'parts'
SPLIT.mkdir(exist_ok=True)
def partitions(count):
    v=design(LEG);g={n:x['group'] for n,x in read(D/'evidence/leg-meta.json').items()}
    features={}; costs=collections.Counter()
    for f in v['features']:
        t=f['type']
        if t=='sketch':continue
        targets=f.get('targets') or f.get('participants') or f.get('bodies') or f.get('body_names') or [f.get('body')]
        assert len(targets)==1 and targets[0] in g,(t,targets)
        n=targets[0];features[f['id']]=n
        if t=='extrude':features[f['sketch']]=n
        costs[n]+=1
    for f in v['features']:
        if f['type']=='sketch':costs[features[f['id']]]+=len(str(f))/1300.
    groups=[set()for _ in range(count)]
    weight=np.zeros(count)
    for key in sorted(set(g.values()),key=lambda k:sum(x==k for x in g.values())):
        ranked=sorted((n for n in g if g[n]==key),key=lambda n:-costs[n])
        for i,n in enumerate(ranked):
            choices=range(count) if i>=count else [j for j in range(count) if not any(g[t]==key for t in groups[j])]
            k=min(choices,key=lambda j:weight[j])
            groups[k].add(n);weight[k]+=costs[n]
    groups.sort(key=lambda group:(-len({g[n] for n in group}),sum(costs[n] for n in group)))
    print('Feature budgets',weight,flush=True)
    assert sum(len(s) for s in groups)==len(g)
    for i,names in enumerate(groups):
        doc=deepcopy(v)
        doc['features']=[f for f in doc['features'] if features[f['id']] in names]
        doc['appearances']['bodies']={k:a for k,a in doc['appearances']['bodies'].items() if k in names}
        empty=dict(format='solidcraft/102',units='mm',features=[],params=[],appearances={'bodies':{}})
        built,assign=construct(doc,empty,paths(),include_empty=True)
        assert {x["name"]for x in built["components"]}=={'Base'}|{k+'_'+t for t in g.values() if t!='Base' for k in STATIONS}
        base=SPLIT/('Legs'+str(i))
        built['name']=base.name
        write_native(base.with_suffix('.sc'),built)
        print(base,len(assign),flush=True)
def do(i):
    base=SPLIT/('Legs'+str(i));p=base.with_suffix('.sc')
    s=base.with_suffix('.step')
    moves=paths() if i==0 else {}
    doc,joint,*poses=execute(p,moves,s)
    errors=[t for t in doc['timeline'] if t.get('error') or t.get('warning')]
    assert not errors,errors[:1]
    assert all(v['wires_ok'] and v['dof']==0 and v['status']=='solved' for v in doc['sketches'])
    assert len(joint['joints'])==48 and len(joint['links'])==12
    assert not any(joint[k] for k in ('errors','conflicts','floating'))
    if moves:
        dump('full-joints.json',joint)
        dump('checked.json',pose_errors(moves,poses))
    b={x['name']:dict(box=x['bbox'],volume=x['volume_mm3'],closed=x['closed'],center_of_mass=x['center_of_mass']) for x in doc['bodies']}
    assert len(b)==len(doc['bodies']) and all(t['closed'] and t['volume']>0 for t in b.values())
    dump('parts/'+base.name+'.json',b)
    print(base.name,len(b),'verified',flush=True)
if __name__=='__main__':
    what=sys.argv[1]
    if what=='prepare':partitions(int(sys.argv[2]))
    else:do(int(what))
