from pathlib import Path
import sys,subprocess,json
program="""
from probe_e import Assembly,subset
import hashlib,json
m=Assembly().geometry()
print(json.dumps({n:hashlib.sha256(json.dumps([v.get('anim',v['group']),subset(m,[n])],sort_keys=True).encode()).hexdigest()for n,v in m.meta.items()}))
"""
root=Path(__file__).resolve().parents[1]
def hashes(folder):
 return json.loads(subprocess.check_output([sys.executable,'-c',program],cwd=folder/'source'))
baseline=root.parent/'PA4-L-MG125-E'
a=hashes(baseline);b=hashes(root)
assert a.keys()==b.keys()
old=json.loads((baseline/'evidence/audit-all.json').read_bytes())
ma=json.loads((root/'evidence/leg-meta.json').read_bytes())
diff=[n for n in a if a[n]!=b[n] or ma[n]['group'] in ('HInput','KInput')]
print(len(diff),diff)
for f in ['source/pose.py','source/kin.py','evidence/poses.json','source/elastic.py']:
 assert (root/f).read_bytes()==(baseline/f).read_bytes()
def facts(folder):return {o['name']:o for o in json.loads((folder/'evidence/leg-inspect.json').read_bytes())['bodies']}
x,y=facts(baseline),facts(root)
for n in a:
 if n not in diff:
  assert abs(x[n]['volume_mm3']-y[n]['volume_mm3'])<1.e-5
  assert abs(x[n]['area_mm2']-y[n]['area_mm2'])<1.e-5
  assert x[n]['bbox']==y[n]['bbox'] or all(abs(u-v)<1e-7 for k in ('min','max')for u,v in zip(x[n]['bbox'][k],y[n]['bbox'][k]))
(root/'evidence/command-diff.json').write_text(json.dumps(dict(old=a,new=b,recheck=diff)))
