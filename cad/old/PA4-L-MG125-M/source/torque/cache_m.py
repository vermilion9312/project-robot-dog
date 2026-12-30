from load_math import *
import edge
from motions import inputs
from mass import model
old=OUT.parent.parent/'PA4-L-MG125'/'evidence'
rows=read(old/'stock/loads-mass.json')['parts']
for row in rows:
 if row['id']=='Knee_Spring':row['g']=19.0
M=model(rows)
print(M[0])
sole=next(np.unique(pts,axis=0) for n,c,v,pts in native_mesh(old/'leg.json') if n=='P19_Sole')
out=[]
for name,fixture,frames in inputs():
 for i,fr in enumerate(frames):
    v=pose(M,sole,fr);grav=v['gravity_Nm']/DRIVE
    arr=[grav[None]] if fixture else []
    if not fixture and len(fr['contacts'])>=3:
      choices,pts,perN,f,margin,valid,extreme,spread=edge.sweep(M,sole,fr,v)
      if v['balanced']:arr.append((v['torque_Nm']-v['fixture_Nm']+grav)[None])
      arr.extend([grav+perN[valid]*f[valid,:,None]*1.05,(grav+perN[valid,None]*extreme[valid,:,:,None]).reshape(-1,4,3)])
    elif not fixture: arr=[grav[None]]
    a=np.concatenate(arr)
    for j,k in enumerate(KEYS):
       out.append((name+':'+str(i)+':'+k,fr['q'][k],a[:,j].min(0),a[:,j].max(0)))
 print(name,len(out),flush=True)
names,q,lo,hi=map(np.array,zip(*out))
print(q.min(0),q.max(0),lo.min(0),hi.max(0),((hi-lo)/2).max(0))
np.savez(OUT/'cache2_m.npz',names=names,q=q,lo=lo,hi=hi)
