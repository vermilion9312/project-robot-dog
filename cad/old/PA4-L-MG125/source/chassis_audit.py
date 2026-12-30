from audit import *
def verify():
 from plates import chunks
 shapes={};db=read('evidence/frame-meta.json')
 for n,v,f in chunks(OUT/'frame.json',db):
  geo=Mesh64(vert_properties=np.array(v,dtype=float),tri_verts=np.array(f,dtype=np.uint64))
  geo.merge();m=Manifold(geo)
  if m.status().name!='NoError' or m.volume()<=0 or len(m.decompose())!=1:print('CHECK',n,m.status(),len(m.decompose()),flush=True)
  shapes[n]=m
 assert len(shapes)==len(db)
 hits=[];pairs=0
 box=np.array([q.bounding_box() for q in shapes.values()])
 left=np.minimum(box[None,:,3:],box[:,None,3:])-np.maximum(box[None,:,:3],box[:,None,:3])
 ns=list(shapes)
 for i,j in zip(*np.where(np.triu(left.min(2)>1.e-5,1))):
  a,b=ns[i],ns[j]
  pairs+=1
  cross=shapes[a]^shapes[b]
  if cross.volume()>.001:
   hits.append([a,b,round(cross.volume(),4),[round(v,3) for v in cross.bounding_box()]])
   print(hits[-1],flush=True)
 dump('evidence/frame-audit.json',dict(pairs=pairs,count=len(shapes),hits=hits))
 print('chassis',len(shapes),len(hits),pairs)
if __name__=='__main__':verify()
