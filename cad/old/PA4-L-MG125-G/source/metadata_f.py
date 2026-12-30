from build import Assembly
from cad import dump
m=Assembly().geometry()
for n,(ax,d) in m.axes.items():m.meta[n]['axis']=[ax,-d if n in ('P06_Shin','P07_Rocker') else d]
for b in m.bolts:
 if 'Pin' in b['id']: b['receiver']=b['id'][2]+' 금속 혼'
dump('evidence/leg-meta.json',m.meta)
dump('evidence/leg-fasteners.json',dict(bolts=m.bolts,nuts=m.seats,tapped=m.tapped))
