from build import Assembly
from cad import dump
m=Assembly().geometry()
for n,(ax,d) in m.axes.items():m.meta[n]['axis']=[ax,-d if n in ('P06_Shin','P07_Rocker') else d]
for b in m.bolts:
 if 'Pin' in b['id']: b['receiver']=b['id'][2]+' 금속 혼'
dump('evidence/leg-meta.json',m.meta)


assert len(m.taps)==46 and not m.seats and len(m.meta)==189
for t in m.taps:
 t['pitch']=.5 if t['metric']=='M3' else .4
 t['pilot_diameter']=t['drill']
 t['penetration']=round(t['length']-t['grip'],4)
 t['bottom_margin']=None if t['through'] else round(t['depth']-t['penetration'],4)
 if t['key']=='LAxle': t.update(lead_clearance=2.,engagement=5.,thread_stock=6.)
 if t['key'].startswith('Mount'):
  t['insert_id']='I_'+t['key']
  assert t['insert_id'] in m.meta and t['penetration']==5.9
  continue
 b,=[b for b in m.bolts if b['id']=='B_'+t['key']]
 b['grip']=t['grip']
 k=b['axis']
 assert k==t['s'] and b['length']==t['length'] and b['receiver']==t['part'],(b,t)
 d=[v+(b['head_height']+t['grip'])*x for x,v in zip(k,b['top'])]
 assert max(abs(x-y) for x,y in zip(d,t['p']))<1e-6,(t,b,d)
assert all(b['head_type']=='ISO 7380-1' and b['length'] in [8,14,16,20]for b in m.bolts)
dump('evidence/leg-fasteners.json',dict(bolts=m.bolts,nuts=m.seats,tapped=m.tapped))
dump('evidence/leg-tap.json',m.taps)
print('leg',len(m.meta),'taps',len(m.taps),'bolts',len(m.bolts))
