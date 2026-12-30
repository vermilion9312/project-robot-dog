"""Spot-check each enclosed bay in the G neutral CAD snapshot against the F air gap."""
from section_diff import read_part,ROOT,np,json
import hull
from shapely.geometry import Point,Polygon,box
from shapely.ops import unary_union,polylabel
from pathlib import Path
import hashlib
E=ROOT/'evidence'
F=ROOT.parent/'old/PA4-L-MG125-F/evidence'
def triangulate(path,n):
 v,f=read_part(path/'frame.json',n)
 p=v[f]
 a=p[:,0];b=p[:,1]-a;c=p[:,2]-a
 det=b[:,0]*c[:,1]-b[:,1]*c[:,0]
 mask=abs(det)>1e-10
 return a[mask],b[mask],c[mask],det[mask]
def ray(t,x,y):
 a,b,c,d=t
 u=((x-a[:,0])*c[:,1]-(y-a[:,1])*c[:,0])/d
 v=((y-a[:,1])*b[:,0]-(x-a[:,0])*b[:,1])/d
 m=(u>=-1e-8)&(v>=-1.e-8)&(u+v<=1+1e-8)
 return np.unique((a[:,2]+u*b[:,2]+v*c[:,2])[m].round(6)).tolist()
def inspect():
 plans={}
 old=hull.section
 def capture(m,n,ax,a,b,poly,mode='new'):
  plans[n]=poly.simplify(.34,preserve_topology=True)
  old(m,n,ax,a,b,poly,mode)
 hull.section=capture
 model=hull.Hull()
 for sign in [1,-1]: model.floor(sign)
 hull.section=old
 rows=[]
 for n,a in [('F01_Front',1),('F02_Rear',-1)]:
  tg=triangulate(E,n);tf=triangulate(F,n)
  holes=plans[n].interiors
  assert len(holes)==36
  reserved=[box(x*a-1.04,-45,x*a+1.04,45) for x in (15,94,173)]
  reserved.extend(Point(p).buffer(5.72) for p in (hull.anchors(a)+hull.seam(a)+hull.pads(a)+hull.pads(0)+hull.posts(a)))
  avoid=unary_union(reserved)
  for i,ring in enumerate(holes):
   area=Polygon(ring).difference(avoid)
   if area.geom_type=='MultiPolygon':area=max(area.geoms,key=lambda q:q.area)
   p=polylabel(area,tolerance=.04)
   oldz=ray(tf,p.x,p.y)
   newz=ray(tg,p.x,p.y)
   assert oldz==[] and newz==[-25.4,-24.2],(n,i,oldz,newz)
   rows.append(dict(name=n,index=i,x=p.x,y=p.y,F=oldz,G=newz))
 print('Verified',len(rows),'windows at 1.2 mm')
 data=dict(samples=rows,planes_mm=[-25.4,-24.2],count=len(rows),thickness_mm=1.2,method='One interior vertical ray per truss opening, avoiding ribs, fasteners and PCB mounting holes. F and G inspected mesh triangles.')
 (E/'window-rays.json').write_text(json.dumps(data,indent=2))
if __name__=='__main__':inspect()
