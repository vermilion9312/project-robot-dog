"""Parallel-axis reducer tooth checks in each gear's extrusion plane."""
from drive import *
from shapely.affinity import rotate
def check():
 result={}
 for tag,q1,q2,alpha,l,h in [('R',-6,6,0,-3,3),('H',-7,32,HG,-4,9),('K',-24,39.2,KG,-5,7)]:
  n=int(RAT[tag]*20);p=OUTS[tag];c=CENT[tag]
  out=Polygon(gear(p,n,alpha,l,h))
  driver=Polygon(gear(c,20,alpha+189))
  step=.05
  vals=[]
  for q in np.linspace(q1,q2,round((q2-q1)/step)+1):
   angle=q if tag=='R' else -q
   a=rotate(out,angle,p);b=rotate(driver,-angle*RAT[tag],c)
   vals.append([float(q),a.distance(b),a.intersection(b).area])
  r1,r2=MOD*10,MOD*n/2
  ra,rb=r1+MOD,r2+MOD
  ang=radians(20);d=r1+r2+.2
  aw=math.acos((r1+r2)*cos(ang)/d)
  cr=(sqrt(ra**2-(r1*cos(ang))**2)+sqrt(rb**2-(r2*cos(ang))**2)-d*sin(aw))/(pi*MOD*cos(ang))
  result[tag]=dict(samples=len(vals),output_deg=[q1,q2],ratio=RAT[tag],motor_sweep_deg=(q2-q1)*RAT[tag],center_mm=d,min_gap_mm=min(v[1] for v in vals),max_gap_mm=max(v[1]for v in vals),penetration_mm2=max(v[2] for v in vals),involute_contact_ratio=cr)
  print(tag,result[tag])
 dump('evidence/tooth.json',result)
if __name__=='__main__':check()

