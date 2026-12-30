"""Measure entrance annuli where tapped material starts behind a relief or counterbore."""
from fit_check import *
q=read(D/'checks/bores.json')
models=tm.load_scene(D/'checks/MG125-H-FR-24.3mf').geometry
result={}
for key,r in q.items():
 n=r['part'];m=models[n]
 axis=np.array(r['axis']);p=np.array(r['start'])
 v=np.eye(3)[np.argmin(np.abs(axis))]
 v-=np.dot(v,axis)*axis;v/=np.linalg.norm(v)
 u=np.cross(axis,v)
 hits=[]
 for a in np.linspace(.01,2*math.pi+.01,12,endpoint=False):
    pt=p+(v*math.cos(a)+u*math.sin(a))*(r['diameter_mm']/2+.12)-.10*axis
    d=first_material(m,pt,axis)
    if d is None:print('no material',key,a)
    else:hits.append(round(d-.1,5))
 result[key]=hits
 if not hits or max(abs(d) for d in hits)>.01:print(key,hits,flush=True)
store(D/'checks/entrance.json',result)
