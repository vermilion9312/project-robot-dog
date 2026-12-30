"""Read representative native sections through the added material and retained service clearances."""
from section_diff import read_part,ROOT,np,json
from pathlib import Path
import shapely as sh
from shapely.geometry import Polygon, Point, box
from math import pi
F=ROOT.parent/'old/PA4-L-MG125-F'/'evidence'
G=ROOT/'evidence'
def cut(folder,part,axis,level):
 label='leg' if part.startswith('P') else 'frame'
 v,f=read_part(folder/f'{label}.json',part)
 a=v[f]
 t=a[:,:,axis]
 a=a[(t.min(1)<level)&(t.max(1)>=level)]
 p,q=a.reshape(-1,3),a[:,[1,2,0]].reshape(-1,3)
 def edge(idx):
  i,j=p[idx],q[idx]
  return np.delete(i+(j-i)*((level-i[:,axis])/(j[:,axis]-i[:,axis]))[:,None],axis,axis=1)
 x=edge((p[:,axis]<level)&(q[:,axis]>=level))
 y=edge((q[:,axis]<level)&(p[:,axis]>=level))
 area=sh.build_area(sh.multilinestrings(sh.linestrings(np.stack([x,y],axis=1).round(6))))
 assert area.is_valid and area.area>0.
 return area
def row(d):
 land=cut(d,'P02_Cradle',1,-64.7)
 seats=json.loads((d/'leg-fasteners.json').read_bytes())['nuts']
 hk=[n for n in seats if n['id'].startswith(('N_HEar','N_KEar'))]
 reg=list(land.geoms) if land.geom_type=='MultiPolygon' else [land]
 gaps={}
 for nut in hk:
  x,y,z=nut['p']
  center=Point(x,z)
  pad=next(t for t in reg if Polygon(t.exterior).contains(center))
  bore=next(Polygon(r)for r in pad.interiors if Polygon(r).contains(center))
  gaps[nut['id']]=bore.distance(pad.exterior)
 assert len(gaps)==8
 pillar=cut(d,'P01_Dock',2,16.234).intersection(box(44,-44,53,-36))
 x,y,r,t=pillar.bounds
 keel=cut(d,'F19_Keel',0,1.721).intersection(box(7,-25,21,-17))
 thick=keel.bounds[3]-keel.bounds[1]
 return dict(ear_wall_minimums_mm=gaps,R_width_mm=t-y,R_depth_mm=r-x,R_area_mm2=pillar.area,splice_thickness_mm=thick)
if __name__=='__main__':
 a=row(F);b=row(G)
 print(a,b,flush=True)
 assert abs(b['splice_thickness_mm']-3.4)<1e-5 and abs(a['splice_thickness_mm']-2.4)<1e-5
 assert abs(b['R_width_mm']-3.10)<.001 and abs(b['R_depth_mm']-4.10)<.001
 assert min(b['ear_wall_minimums_mm'].values())>.8
 report=dict(F=a,G=b,column_area_ratio=b['R_area_mm2']/a['R_area_mm2'],note='Measured through the nut seat at local Y -64.7, R post Z 16.234 and F19 crossbar X 1.721. CAD display triangles, not allowable stresses.')
 (G/'mount-sections.json').write_text(json.dumps(report,indent=2))
