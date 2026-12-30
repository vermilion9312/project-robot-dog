"""Check the F load path is carried to G without changing any lower-leg CAD commands."""
import json,hashlib
from pathlib import Path
from section_diff import read_part
import numpy as np
root=Path(__file__).resolve().parents[1]
old=root.parent/'old/PA4-L-MG125-F'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def item(p):
 return {b['name']:b for b in json.loads((p/'evidence/leg-inspect.json').read_text('utf8'))['bodies']}
def samples(v):
 return np.unique(v.round(5),axis=0)
a,b=map(item,[old,root])
keys=['P05_Thigh','P06_Shin','P07_Rocker','P08_Link109','P16_Coupler','P14_Hub','P15_Crank','P19_Sole']
result={}
for k in keys:
 x=a[k];y=b[k]
 u,v=[read_part(q/'evidence/leg.json',k)[0] for q in [old,root]]
 out=dict(volume_delta_mm3=y['volume_mm3']-x['volume_mm3'],area_delta_mm2=y['area_mm2']-x['area_mm2'],
 bbox_delta_mm=float(abs(np.subtract(list(x['bbox'].values()),list(y['bbox'].values()))).max()),
 identical_sampled_vertices=bool(np.array_equal(samples(u),samples(v))))
 assert max(abs(out[t])for t in ('volume_delta_mm3','area_delta_mm2','bbox_delta_mm'))<.001,(k,out)
 result[k]=out
same={k:h(root/k)==h(old/k)for k in ('source/lower.py','source/kin.py','evidence/poses.json','evidence/routines.json','evidence/torque-paths.json')}
assert all(same.values()),same
print(same,result)
(root/'evidence/leg-match.json').write_text(json.dumps(dict(same_files=same,parts=result),indent=2))
