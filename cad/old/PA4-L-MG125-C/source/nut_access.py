"""Check hex axial insertion with a short approach, excluding removable neighbours."""
from audit import *
from plates import chunks
def inspect():
 data=read('evidence/leg-fasteners.json')
 keep={k for q in data['nuts'] for k in [q['part'],q['id']]}
 solids={}
 for n,v,f in chunks(OUT/'leg.json',keep):
  mesh=Mesh64(vert_properties=np.array(v,dtype=float),tri_verts=np.array(f,dtype=np.uint64))
  mesh.merge();solids[n]=Manifold(mesh)
 results=[]
 for q in data['nuts']:
  n,p=q['id'],q['part']
  axis=np.array(q['s'])
  # Lead starts 0.25 mm beyond the entry plane. Side-feed before seating.
  d=q['depth']-q['seat']+.25
  v=np.array(solids[n].to_mesh64().vert_properties)[:,:3]
  swept=Manifold.hull_points(np.vstack((v,v+axis*d)))
  hit=swept^solids[p]
  results.append(dict(nut=n,housing=p,travel=d,overlap=round(hit.volume(),6)))
 dump('evidence/nut-loading.json',results)
 print(len(results),'checked, overlaps:',[r for r in results if r['overlap']>.001])
if __name__=='__main__':inspect()