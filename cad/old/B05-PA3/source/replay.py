from build import *
from history import join
import shutil
p=join()
m=CAD();m.c('document.inspect',measure=True);diagnostic(m)
r=sc(m.cmds,'--in',p,'--out',D/'B05-PA3.step')
doc=r[0]
failures=[f for f in doc['timeline'] if f.get('warning') or f.get('error')]
print('warnings',failures[:3],flush=True)
b={x['name']:dict(box=x['bbox'],volume=x['volume_mm3'],closed=x['closed']) for x in doc['bodies']}
dump('evidence/native.json',b)
assert b.keys()==assembly().meta.keys() and all(x['closed'] and x['volume']>0 for x in b.values())
assert not failures and all(f['wires_ok'] and not f['dof'] and f['status']=='solved' for f in doc['sketches'])
err=verify(r,True)
g=geo_legs();g.update(read('evidence/frame.json'))
bad=[n for n,x in b.items() if not (abs(x['volume']-g[n]['volume'])<.012 and np.allclose(x['box']['min'],g[n]['box']['min'],atol=.002) and np.allclose(x['box']['max'],g[n]['box']['max'],atol=.002))]
assert not bad,bad
shutil.copyfile(p,D/'B05-PA3.sc')
dump('evidence/build.json',dict(features=len(doc['timeline']),profiles=len(doc['sketches']),bodies=len(b),warnings=0,errors=0,closed=True,groups=29,joints=36,drive_axes=12,FK_error=err,sha256={f:hashlib.sha256((D/f).read_bytes()).hexdigest() for f in ['B05-PA3.sc','B05-PA3.step']}))
assert p.read_bytes()==(D/'B05-PA3.sc').read_bytes()
dump('evidence/sc-import.json',dict(bodies=len(b),closed=True,volume_difference=max(abs(v['volume']-g[n]['volume']) for n,v in b.items()),compared_to='individual native subassemblies, matching body names',identical_saved_file_sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
print(time.ctime(),len(b),flush=True)
