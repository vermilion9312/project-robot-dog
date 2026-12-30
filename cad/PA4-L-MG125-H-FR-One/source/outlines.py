from pathlib import Path
import sys,json,os
D=Path(__file__).resolve().parents[1]
FR=D.parent/'old'/'PA4-L-MG125-G-FR'
sys.path.insert(0,str(FR/'source'))
from platecore import *
from shapely import affinity as af
from manifold3d import Manifold,Mesh64
from hashlib import sha256
E=D.parent/'PA4-L-MG125-H'/'evidence'
source=read(D/'checks/parts.json')
src=source['parts']
for fn,val in source['source'].items():assert sha(E/fn)==val,fn
def load_shape(name):
 with np.load(D/'checks/solids.npz',allow_pickle=False)as raw:
    v=raw[name+'_v'];f=raw[name+'_f']
 assert sha256(v.tobytes()+f.tobytes()).hexdigest()==src[name]['sha256']
 return tm.Trimesh(v,f,process=False)

keys=[k for k in sorted(src) if k!='P19_Sole']
def project(name):
 m=load_shape(name)
 mesh=Mesh64(vert_properties=np.asarray(m.vertices,dtype=float),tri_verts=np.asarray(m.faces,dtype=np.uint64))
 mesh.merge()
 o=Manifold(mesh)
 assert o.volume()>0
 polygons=[sh.Polygon(v).buffer(0)for v in o.project().to_polygons() if len(v)>=3]
 shape=sh.union_all(polygons).buffer(.0001)
 assert shape.geom_type=='Polygon',name
 assert np.max(abs(np.array(shape.bounds)-[0,0,*m.extents[:2]]))<.01,(name,shape.bounds)
 return sh.Polygon(shape.exterior)
def place(s,degrees,x=0,y=0):
 a=af.rotate(s,degrees,origin=(0,0))
 return af.translate(a,x-a.bounds[0],y-a.bounds[1])
def get():
 return {k:sh.from_wkb(bytes.fromhex(v)) for k,v in read(D/'checks/outlines.json').items()}
if __name__=='__main__':
 a={k:project(k)for k in keys}
 store(D/'checks/outlines.json',{k:sh.to_wkb(v).hex() for k,v in a.items()})
 print('areas',sum(v.area for v in a.values()),sum(v.minimum_rotated_rectangle.area for v in a.values()),sum(v.buffer(3).area for v in a.values()))
 for k,v in a.items():
  r=v.minimum_rotated_rectangle
  dx,dy=np.diff(r.exterior.coords,axis=0)[0]
  t=-math.degrees(math.atan2(dy,dx))%90
  u=place(v,t)
  if u.bounds[3]>u.bounds[2]:t-=90;u=place(v,t)
  print(k,int(v.area),[round(a,2)for a in [t,*u.bounds[2:]]])
