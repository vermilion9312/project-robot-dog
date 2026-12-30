"""K1 Max FR net deposition, mirrored; chassis differential by SolidCraft volume."""
from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parents[1]
E=D/'evidence'
G=D.parent/'old/PA4-L-MG125-G'/'evidence'
net=D.parent/'PA4-L-MG125-H-FR-One/checks/net-grams.json'
def r(p):return json.loads(p.read_bytes())
def w(n,d):(E/(n+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False),'utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bodies(folder,unit):return {x['name']:x for x in r(folder/(unit+'-inspect.json'))['bodies']}
report=r(G/'mass-method.json')['report']
gparts={x['id']:x for x in r(G/'loads-mass.json')['parts']}
centroids={};delta={};added={}
for ident,unit in [('leg','leg'),('left','leg'),('frame','frame')]:
 g=bodies(G,unit);h=bodies(E,unit)
 s=0
 for n,v in r(G/(ident+'-grams.json')).items():
  x,y=g[n]['volume_mm3'],h[n]['volume_mm3']
  if unit=='leg':
   grams=r(net)[n] if n!='P19_Sole' else r(G/'leg-grams.json')[n]
   centroids[n]=h[n]['center_of_mass']
  else:
   dm=(y-x)*.00124 if abs(x-y)>.001 else 0
   grams=round(v+dm,6)
   centroids[n]=[(c*v+(b*y-a*x)*.00124)/grams for a,b,c in zip(g[n]['center_of_mass'],h[n]['center_of_mass'],gparts[n]['center_mm'])]
  report[ident][n].update(G_mm3=x,G_g=v,new_mm3=y,delta_g=grams-v,estimated_g=grams)
  s+=grams-v
  added[n]=dict(count=4 if unit=='leg' else 1,each_g=grams-v,delta_mm3=y-x)
 delta[ident]=s
 w(ident+'-grams',{n:d['estimated_g']for n,d in report[ident].items()})
tot=delta['frame']+2*(delta['leg']+delta['left'])
w('mass-method',dict(method='K1 Max H PLA FR deposition before cutting times four. Sole from G. Chassis G plus net differential at 1.24 g/cc. CAD leg centroids. Does not subtract chips.',report=report,centroids=centroids,geometry={n:sha(E/n)for n in ['leg-inspect.json','frame-inspect.json']},baseline={n:sha(G/n)for n in ['leg-inspect.json','frame-inspect.json','loads-mass.json','mass-method.json']},netSHA=sha(net),total_added_g=tot,delta_by_unit=delta,H=dict(total_added_g=tot,**delta)))
print(tot,delta)
