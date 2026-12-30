"""Delta to H at solid PLA density using pre-machining geometry. No slicing."""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parents[1]
E=D/'evidence'
H=next(x/'evidence' for x in (D.parent/'old/PA4-L-MG125-H',D.parent/'PA4-L-MG125-H') if x.is_dir())
def r(p):return json.loads(p.read_bytes())
def w(n,d):(E/(n+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False),'utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bodies(folder,unit):return {x['name']:x for x in r(folder/(unit+'-pilot-inspect.json'))['bodies']}
def calc():
 report=r(H/'mass-method.json')['report']
 hp={x['id']:x for x in r(H/'loads-mass.json')['parts']}
 centroids={};delta={}
 for ident,unit in [('leg','leg'),('left','leg'),('frame','frame')]:
  h=bodies(H,unit);j=bodies(E,unit)
  assert set(h)==set(j)==set(report[ident])
  s=0
  for n,v in r(H/(ident+'-grams.json')).items():
   x,y=h[n]['volume_mm3'],j[n]['volume_mm3']
   dm=(y-x)*.00124 if abs(x-y)>.001 else 0.
   grams=round(v+dm,6)
   assert grams>0
   if unit=='leg':centroids[n]=j[n]['center_of_mass']
   else:centroids[n]=[(c*v+(b*y-a*x)*.00124)/grams for a,b,c in zip(h[n]['center_of_mass'],j[n]['center_of_mass'],hp[n]['center_mm'])]
   report[ident][n].update(H_mm3=x,H_g=v,new_mm3=y,delta_g=grams-v,estimated_g=grams)
   s+=grams-v
  delta[ident]=s
  w(ident+'-grams',{n:d['estimated_g']for n,d in report[ident].items()})
 tot=delta['frame']+2*(delta['leg']+delta['left'])
 source=['leg-pilot-inspect.json','frame-pilot-inspect.json']
 w('mass-method',dict(method='H ledger plus pre-tap material volume changes at 1.24 g/cc. Excludes chip mass and thermal flash. Installed brass separately at 0.29 g each in hardware.',report=report,centroids=centroids,geometry={n:sha(E/n)for n in source},baseline={n:sha(H/n)for n in source+['leg-grams.json','left-grams.json','frame-grams.json','loads-mass.json','mass-method.json']},total_added_g=tot,delta_by_unit=delta,J=dict(total_added_g=tot,**delta)))
 print(tot,delta)
if __name__=='__main__':calc()
