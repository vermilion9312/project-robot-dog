from probe_e import Assembly,subset,sc,joints125
from full_native import *
from start_safe import wait
E=D/'evidence'
SRC=D.parent/'old/PA4-L-MG125-D'
F=E/'unit-geom'
F.mkdir(exist_ok=True)
def units(m):
 names=list(m.meta)
 parts=[['P02_Cradle'],['G_HSector','P17_Cowl','P11_Bridge'],['P01_Dock','P04_Idler']]
 rest=[n for n in names if not any(n in a for a in parts)]
 return parts+[rest[i::7] for i in range(7)]
def unit(m,idx,names):
 stem=F/str(idx); path=stem.with_suffix('.sc')
 cmds=subset(m,names)
 for col in {v['color'] for v in m.meta.values()}:
    h=[n for n in names if m.meta[n]['color']==col]
    if h:cmds.append(dict(command='appearance.assign',params=dict(bodies=h,color=col,pbr=dict(metallic=.72 if col in ('#829498','#cfd9df','#eaa940') else .05,roughness=.29 if col in ('#829498','#cfd9df') else .44,dielectric_ior=1.5))))
 cmds.append(dict(command='document.inspect',params=dict(measure=True)))
 sig=stem.with_suffix('.key')
 hash_=hashlib.sha256(json.dumps(cmds).encode()).hexdigest()
 if sig.exists() and sig.read_text()==hash_ and path.exists():
    print('reuse',idx,len(names),flush=True);return
 wait(575 if idx==0 else 415)
 print('checking',idx,len(names),flush=True)
 j=sc(cmds,'--save',path)[-1]
 bad=[v for v in j['timeline'] if v.get('error') or v.get('warning')]
 assert not bad,bad[:2]
 assert set(names)=={b['name'] for b in j['bodies'] if b['closed'] and b['volume_mm3']>0}
 stem.with_suffix('.inspect').write_text(json.dumps({k:j[k] for k in ('timeline','sketches','bodies')}))
 subprocess.run(['solidcraft-cli','export-snapshot',str(path),'--tolerance','.028','--out',str(stem.with_suffix('.json'))],check=True)
 sig.write_text(hash_)
def run():
 m=Assembly().geometry()
 for j,names in enumerate(units(m)):unit(m,j,names)
 print('All SolidCraft bodies checked')
if __name__=='__main__':run()
