"""Retain F estimates. Charge every mm³ of reinforcement at solid PLA density.
Keep nominal F first moments and apply the exact incremental CAD first moments.
"""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parents[1]
E=D/'evidence'
baseline=D.parent/'old/PA4-L-MG125-F'/'evidence'
rho=1.24
def read(p):return json.loads(p.read_bytes())
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False),'utf8')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def bodies(folder,unit):return {x['name']:x for x in read(folder/(unit+'-inspect.json'))['bodies']}
old=read(baseline/'mass-method.json')['report']
fparts={x['id']:x for x in read(baseline/'loads-mass.json')['parts']}
report={};centroids={};increase={};added={}
for ident,unit in [('leg','leg'),('left','leg'),('frame','frame')]:
 f=bodies(baseline,unit);g=bodies(E,unit)
 assert f.keys()==g.keys()
 sums=0
 report[ident]={}
 for n,grams in read(baseline/(ident+'-grams.json')).items():
  v=f[n]['volume_mm3'];u=g[n]['volume_mm3']
  dv=u-v
  if abs(dv)<.001:dv=0.
  dm=rho*dv/1000
  assert dm>=0,(n,dm)
  if dm:
   cf=f[n]['center_of_mass'];cg=g[n]['center_of_mass']
   extra=[(y*u-x*v)/dv for x,y in zip(cf,cg)]
   m=fparts[n]['g'];c=fparts[n]['center_mm']
   centroids[n]=[(x*m+y*dm)/(m+dm) for x,y in zip(c,extra)]
   count=4 if unit=='leg' else 1
   added[n]=dict(count=count,each_g=dm,added_g=dm*count,delta_mm3=dv,added_centroid_mm=extra)
  sums+=dm
  report[ident][n]=dict(old[ident][n],F_mm3=v,F_g=grams,new_mm3=u,delta_g=dm,estimated_g=round(grams+dm,6))
 increase[ident]=sums
 save(E/(ident+'-grams.json'),{n:d['estimated_g']for n,d in report[ident].items()})
total=sum(d['added_g'] for d in added.values())
assert set(added)=={'F01_Front','F02_Rear','F19_Keel','P01_Dock','P02_Cradle'}
assert abs(total-(increase['frame']+2*(increase['leg']+increase['left'])))<1e-7
print('Added',total,added,flush=True)
assert total<=25.,total
save(E/'mass-method.json',dict(method='F baseline and added SolidCraft net volume at 1.24 g/cc, no infill discount. Exact differential CAD first moments added to F masses and centers.',report=report,geometry={n:sha(E/n)for n in ['frame-inspect.json','leg-inspect.json']},baseline={n:sha(baseline/n)for n in ['frame-inspect.json','leg-inspect.json','loads-mass.json','mass-method.json']},reinforced=added,centroids=centroids,total_added_g=total,remaining_g=25-total,delta_by_unit=increase))
