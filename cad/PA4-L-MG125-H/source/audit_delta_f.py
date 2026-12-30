from pose import *
from manifold3d import Manifold,Mesh64
from itertools import combinations
from collections import defaultdict
meta=read("evidence/leg-meta.json")
def shapes():
 import mmap,re
 def streaming():
  with (OUT/'leg.json').open('rb') as fp,mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ) as b:
   marks=[m.start() for m in re.finditer(rb'\{"name":"[^"]+","material":',b)]+[len(b)]
   for p,q in zip(marks,marks[1:]):
    yield json.JSONDecoder().raw_decode(b[p:q].decode('utf8'))[0]
 for b in streaming():
  p=np.array(b['positions'],float)
  f=np.array([x for face in b['faces'] for x in face['triangles']],np.uint64)
  geo=Mesh64(vert_properties=p,tri_verts=f);geo.merge();m=Manifold(geo)
  assert m.status().name=='NoError' and m.volume()>0,(b['name'],m.status())
  yield b['name'],m
def check():
 g={n:v.get('anim',v['group']) for n,v in meta.items()}
 meshes=dict(shapes());ns=list(meshes);G=list(set(g.values()))
 f0=[(n,len(m.decompose())) for n,m in meshes.items() if len(m.decompose())!=1]
 print('meshes',len(ns),'split',f0,flush=True)
 poses=read('evidence/poses.json')
 q=[[0,0,0]]+[[r,h,k] for r in (-6,6) for h,k in [(-7,-24),(-7,20),(32,-3),(32,39.2)]]
 if '--quick' in sys.argv:q=q[:1]
 if '--full' in sys.argv:
  seen=set()
  for seq in poses.values():
   for i in np.linspace(0,len(seq)-1,7).round().astype(int):
    for v in seq[i].values():
     sig=tuple(np.round(v,2))
     if sig not in seen:q.append(v);seen.add(sig)
 from pathlib import Path
 baseline=read('../old/PA4-L-MG125-F/evidence/audit-all.json')
 changed=set(read('evidence/command-diff.json')['recheck'])
 assert baseline['poses']==q and not baseline['split']
 assert changed=={'P01_Dock','P02_Cradle'}|{f'N_{k}Ear{i}'for k in 'HK'for i in range(1,5)}
 hits={};tested=0;uni=set()
 for name,row in baseline['intersections'].items():
  a1,b1=name.split(' / ')
  if a1 not in changed and b1 not in changed:
   if ns.index(a1)>ns.index(b1):name=b1+' / '+a1
   hits[name]=row
 start=-1
 if '--resume' in sys.argv:
  assert '--full' in sys.argv
  prior=read('evidence/interim-delta.json')
  hits=prior['hits'];tested=prior['pairs'];start=prior['index']
  print('Resuming after case',start,'tested',tested,flush=True)
 for k,v in enumerate(q):
  if k<=start:continue
  world=fk125(v)
  # Express all bodies in the moving cradle frame. Removes common roll before
  # broad phase and keeps parallel contact planes exactly aligned.
  R=world['Hip'][:,:3].T;p=world['Hip'][:,3]
  t={k1:np.column_stack([R@m1[:,:3],R@(m1[:,3]-p)]) for k1,m1 in world.items()}
  cur={n:m.transform(t[g[n]]) for n,m in meshes.items()}
  box=np.array([m.bounding_box() for m in cur.values()])
  left=np.minimum(box[None,:,3:],box[:,None,3:])-np.maximum(box[None,:,:3],box[:,None,:3])
  a,b=np.where(np.triu(left.min(2)>1.e-5,1))
  for i,j in zip(a,b):
   x,y=ns[i],ns[j]
   if k and g[x]==g[y]:continue
   if k and x not in changed and y not in changed:continue
   rel=np.round(np.linalg.inv(np.vstack([t[g[x]],[0,0,0,1]]))@np.vstack([t[g[y]],[0,0,0,1]]),6)
   uid=(x,y,rel.tobytes())
   if uid in uni:continue
   uni.add(uid)
   tested+=1
   m=cur[x]^cur[y];vol=m.volume()
   if vol<.001:continue
   pair=x+' / '+y
   if pair not in hits:
    print(pair,round(vol,3),v,flush=True)
   if pair not in hits or vol>hits[pair][0]:hits[pair]=[round(vol,5),v,list(m.bounding_box())]
  if k%10==0:dump('evidence/interim-delta.json',dict(index=k,pairs=tested,hits=hits))
  if k%10==0:print('case',k,'tests',tested,flush=True)
 out=dict(poses=q,pairs=tested,intersections=hits,split=f0,resumed_after=start,scope="Current pair checks for all changed geometry and input groups. F audit reused only for pairs with both CAD histories and relative motion unchanged. See command-diff.json.")
 dump('evidence/'+('audit-all.json' if '--full' in sys.argv else 'audit.json'),out)
 print('hits',len(hits),flush=True)
if __name__=='__main__':check()

