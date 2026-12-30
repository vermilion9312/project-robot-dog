from frame125 import *
from lower import Lower
from elastic import add_springs
import hashlib,re
class Assembly(Drive,Lower):
 def geometry(self):
  model_frame(self);cover(self)
  for g in RAT:self.motor(g)
  for g in "HK":self.output(g)
  for k in [True,False]:self.rplate(k)
  self.lower()
  add_springs(self)
  for n,axis in self.axes.items():self.meta[n]['axis']=list(axis)
  return self
