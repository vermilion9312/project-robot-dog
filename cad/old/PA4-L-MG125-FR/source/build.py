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
def subsets(m):
 sets=defaultdict(list)
 for n in m.meta:
  if n in ['P01_Dock','P02_Cradle','P03_Flank']:a=n[:3]
  elif n in ['P17_Cowl','P11_Bridge']:a='Top'
  elif n.startswith('G_') or n=='P04_Idler':a='Gears'
  elif n in m.axes:a='Lower'
  else:a='Hardware'
  sets[a].append(n)
 return sets
def emit(m,names,part):
 folder=OUT/'sets';folder.mkdir(exist_ok=True)
 path=folder/(part+'.sc')
 cmds=[];prev=[]
 for z in m.cmds:
  p=z['params'];op=z['command']
  if op.startswith('sketch.'):prev.append(z);continue
  if (p.get('body_name') or p.get('body') or p['targets'][0]) in names:cmds+=prev+[z]
  prev=[]
 v=CAD();v.meta={n:m.meta[n] for n in names};v.finish()
 cmds+=[z for z in v.cmds if z['command']=='appearance.assign']
 cmds.append(dict(command='document.inspect',params=dict(measure=True)))
 sig=hashlib.sha256(json.dumps(cmds).encode()).hexdigest()
 info=path.with_suffix('.info');mesh=path.with_suffix('.json')
 if info.is_file() and mesh.is_file() and json.loads(info.read_text())['sig']==sig:return
 print('Build',part,flush=True)
 try:r=sc(cmds,'--save',path)[-1]
 except Exception as e:
  f=re.search('step (\\d+)',str(e))
  if f:print(str(cmds[int(f[1])])[:400])
  raise
 bad=[s for s in r['timeline'] if s.get('warning') or s.get('error')]
 print('warning',part,str(bad)[:580] if bad else 'none',flush=True)
 stats={b['name']:round(b['volume_mm3'],3) for b in r['bodies']}
 assert set(stats)==set(names) and all(b['closed'] for b in r['bodies']),set(names)-set(stats)
 print(part,round(sum(stats.values())),flush=True)
 subprocess.run(['solidcraft-cli','export-snapshot',str(path),'--tolerance','.028','--out',str(mesh)],check=True,stdout=subprocess.DEVNULL)
 info.write_text(json.dumps(dict(sig=sig,volume=stats,warnings=bad)),'utf8')
def combine(m,sets):
 v={}
 with (OUT/'mesh.json').open('w',encoding='utf8') as dst:
  dst.write('{"bodies":[')
  comma=''
  for k in sets:
   root=OUT/'sets'/k
   obj=json.loads(root.with_suffix('.json').read_text('utf8'))
   v.update(json.loads(root.with_suffix('.info').read_text('utf8'))['volume'])
   for s in obj['bodies']:
    dst.write(comma+json.dumps(s,separators=(',',':')));comma=','
  dst.write(']}')
 dump('evidence/volume.json',v)
 print({k:round(sum(v[n] for n in names)) for k,names in sets.items()})
if __name__=='__main__':
 m=Assembly().geometry()
 sets=subsets(m)
 for n,s in [('P06_Shin',1),('P07_Rocker',-1)]:m.meta[n]['axis']=['Y',s]
 dump('evidence/meta.json',m.meta)
 dump('evidence/hardware.json',dict(bolts=m.bolts,inserts=m.inserts))
 for k,names in sets.items():
  if len(sys.argv)==1 or k in sys.argv:emit(m,names,k)
 if len(sys.argv)==1 or 'combine' in sys.argv:combine(m,sets)

