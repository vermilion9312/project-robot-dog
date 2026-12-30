"""Consolidate the independent native SolidCraft snapshots. Checks run again against the full native leg and full assembly."""
from leg import *
import re
old={};results={}
for key,file in [('top','top'),('shin-ref','evidence/shin'),('repairtop','repairtop')]:
    ref=read('evidence/'+key+'.json')
    p=(D/(file+'.json')).read_bytes()
    marks=[m.start() for m in re.finditer(rb'\{"name":"[^"]+","material":',p)]
    assert len(marks)==len(ref)
    dec=json.JSONDecoder()
    for start,end in zip(marks,marks[1:]+[len(p)]):
        rec=p[start:end].decode()
        item,used=dec.raw_decode(rec)
        n=item['name']
        assert n in ref and item['closed']
        old[n]=rec[:used]
        results[n]=ref[n]
m=Machine().blanks()
assert set(m.meta)==set(old)
dump('evidence/unit.json',results)
(D/'unit.json').write_text('{"schema":1,"unit":"mm","bodies":['+','.join(old[n] for n in m.meta)+']}',encoding='utf8')
print('Consolidated',len(results),flush=True)
