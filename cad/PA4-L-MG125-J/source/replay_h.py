"""Reuse only byte-equivalent document histories and their previously verified STEP exports."""
from leg_partition import *
import shutil
base=D.parent/'old/PA4-L-MG125-G'
record=read(base/'evidence/native/full-build.json')
checks={e['name']:e['sha256']for e in record['step_children']}
reuse=[];redo=[]
for i in range(12):
 name=f'Legs{i}'
 new=SPLIT/(name+'.sc');old=base/'evidence/native/parts'/new.name
 a,b=design(new),design(old)
 if i==0 or a!=b or not all(old.with_suffix(ext).is_file() for ext in ['.json','.step']):
  redo.append(i)
  print('native replay required',i,[k for k in a if b.get(k)!=a[k]])
  continue
 assert checks['LegSet%02d'%i]==digest(old.with_suffix('.step'))
 reuse.append(i)
 for ext in ['.json','.step']:shutil.copyfile(old.with_suffix(ext),new.with_suffix(ext))
print('unchanged',reuse,'rebuild',redo,flush=True)
dump('replay-j.json',dict(reuse=reuse,redo=redo,base=base.name))
if '--run' in sys.argv:
 from start_safe import wait
 for i in redo:
  wait(800)
  print('building',i,flush=True)
  subprocess.run([sys.executable,'-B','-u',str(D/'source/leg_partition.py'),str(i)],check=True)
