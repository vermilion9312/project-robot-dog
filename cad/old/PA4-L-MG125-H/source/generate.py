from cad import *
def make(m,stem,leg=False):
 for n,(ax,d) in m.axes.items():
  if n in ('P06_Shin','P07_Rocker'):d=-d
  m.meta[n]['axis']=[ax,d]
 m.finish()
 if leg:
  from pose import joints125
  joints125(m)
  for b in m.bolts:
   if 'Pin' in b['id']: b['receiver']=b['id'][2]+' 금속 혼'
 dump('evidence/'+stem+'-meta.json',m.meta)
 dump('evidence/'+stem+'-fasteners.json',dict(bolts=m.bolts,nuts=m.seats,tapped=m.tapped))
 m.c('document.inspect',measure=True)
 path=D/(stem+'.sc')
 print(stem,len(m.meta),len(m.cmds),flush=True)
 j=sc(m.cmds,'--save',path)[-1]
 dump('evidence/'+stem+'-inspect.json',j)
 print('saved',str(path),list(j.keys()),flush=True)
 subprocess.run(['solidcraft-cli','export-snapshot',str(path),'--tolerance','.028','--out',str(OUT/(stem+'.json'))],check=True,stdout=subprocess.DEVNULL)
if __name__=='__main__':
 if sys.argv[1]=='leg':
  from build import Assembly
  make(Assembly().geometry(),'leg',True)
 else:
  from hull import Hull
  make(Hull().geometry(),'frame')
