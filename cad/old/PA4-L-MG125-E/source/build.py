from frame125 import *
from lower import Lower
from elastic import add_springs
import hashlib,re
from contextlib import contextmanager
class Assembly(Drive,Lower):
 @contextmanager
 def arm(self):
  # Shift finished local sketch definitions and their fastener datums together.
  # Moving the H/K assembly inboard leaves the R centre and bolt line invariant.
  c,b,n=len(self.cmds),len(self.bolts),len(self.seats)
  yield
  plane=None
  def trans(x):return [x[0],x[1]+INSET,x[2]]
  def pt(x):return [x[0]+(INSET if plane=='YZ' else 0),x[1]+(INSET if plane=='XY' else 0)]
  for op in self.cmds[c:]:
   k=op['command'];p=op['params']
   if k=='sketch.create':
    plane=p['plane']
    if plane=='XZ':p['offset']+=INSET
   elif k.startswith('sketch.'):
    if 'points' in p:p['points']=[pt(t) for t in p['points']]
    for tag in ('center','p0','p1'):
     if tag in p:p[tag]=pt(p[tag])
   elif k=='solid.cylinder':p['base']=trans(p['base'])
   elif k in ('solid.chamfer','solid.fillet'):p['edges']=[trans(t) for t in p['edges']]
   else:assert k=='solid.extrude',k
  for e in self.bolts[b:]:e['top']=trans(e['top'])
  for e in self.seats[n:]:e['p']=trans(e['p'])
 def geometry(self):
  model_frame(self)
  self.motor('R')
  with self.arm():
   cover(self)
   for g in 'HK':self.motor(g)
   for g in 'HK':self.output(g)
  for k in [True,False]:self.rplate(k)
  with self.arm():self.lower()
  add_springs(self)
  for n,axis in self.axes.items():self.meta[n]['axis']=list(axis)
  return self
