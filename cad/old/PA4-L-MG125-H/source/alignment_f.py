"""Measure motor planes and shaft locations from each regenerated STEP export's SolidCraft inspection."""
from full_native import OUT,D,read,dump,digest,STATIONS,LEG
from drive import LEVEL,HC,KC,MODULES,K_TRIM
import math
from pathlib import Path
def middle(box):
 return [(p+q)*.5 for p,q in zip(box['min'],box['max'])]
def check():
 path=OUT/'full-native.json'
 solids=read(path)
 prev=read(D.parent/'old/PA4-L-MG125-F/evidence/native/full-native.json')
 def row(db,k,t):
  box=lambda name:db[k+'_'+name]['box']
  c=middle(box(t+'_Spline'))
  return dict(axis_x=c[0],shaft_z=c[2],case_top_z=box(t+'_Servo')['max'][2],upper_ear_z=box(t+'_Ear1')['max'][2],
              lower_ear_z=box(t+'_Ear2')['min'][2],upper_screw_z=middle(box('B_'+t+'Ear1'))[2],
              lower_screw_z=middle(box('B_'+t+'Ear4'))[2])
 rows={}
 for k,(pos,sig) in STATIONS.items():
  h,r=[row(solids,k,t) for t in 'HK']
  dh={n:abs(h[n]-r[n]) for n in h if n.endswith('_z')}
  assert max(dh.values())<1.e-6
  assert abs(h['axis_x']-pos[0]-HC[0])<1.e-6 and abs(r['axis_x']-pos[0]-KC[0])<1.e-6
  for val,dz in [('shaft_z',0),('case_top_z',10),('upper_ear_z',16.55)]:
   assert abs(h[val]-LEVEL-dz)<1.e-6
  gap=solids[k+'_K_Servo']['box']['min'][0]-solids[k+'_H_Servo']['box']['max'][0]
  old=[row(prev,k,t)for t in 'HK']
  assert abs(gap-15)<1.e-6
  rows[k]=dict(previous=old,H=h,K=r,delta_mm=dh,case_gap_mm=gap,pillar_side_gap_mm=(gap-13.1)/2)
 metrics=dict(stations=rows,module_mm=MODULES,K_sector_tip_reduction_mm=K_TRIM,
              frame_unchanged=digest(D/'frame.sc')==digest(D.parent/'old/PA4-L-MG125-F/frame.sc'),source=digest(path))
 assert not metrics['frame_unchanged']
 dump('motor-alignment.json',metrics)
 print(rows['FR'])
if __name__=='__main__':check()
