import sys
from build import *
from pose import joints125,fk125,publish
def native():
 m=Assembly().geometry();m.finish();joints125(m);publish()
 dst=D/'PA4-L-MG125-FR.sc';step=dst.with_suffix('.step')
 v=CAD();v.c('document.inspect',measure=True);v.c('joint.list')
 v.c('motion.export',study='Walk',samples=97)
 dump('evidence/native-commands.json',{'commands':m.cmds})
 if '--verify' in sys.argv:
  r=sc(v.cmds,'--in',dst,'--out',step)
 else:
  r=sc(m.cmds+v.cmds,'--save',dst,'--out',step)
 doc,j,samples=r[-3:]
 issues=[p for p in doc['timeline'] if p.get('error') or p.get('warning')]
 orig=read('evidence/volume.json')
 actual={b['name']:b['volume_mm3'] for b in doc['bodies']}
 closed=sum(1 for b in doc['bodies'] if b['closed'])
 assert set(orig)==set(actual)
 err=0
 for q,row in zip(read('evidence/poses.json')['walk'],samples['samples']):
  sol=state({p['occurrence'].split(':')[0]:p['pose'] for p in row['positions']})
  truth=fk125(q)
  err=max(err,max(np.abs(truth[g]-sol[g]).max() for g in sol))
 out=dict(features=len(doc['timeline']),bodies=len(actual),closed=closed,warnings=issues,joints=len(j['joints']),floating=j['floating'],errors=j['errors'],conflicts=j['conflicts'],samples=len(samples['samples']),max_matrix_delta=err,max_volume_difference_mm3=max(abs(orig[k]-actual[k]) for k in orig),step_solid_count=step.read_bytes().count(b'MANIFOLD_SOLID_BREP('))
 dump('evidence/native.json',out);print(str(out)[:1200])
 assert closed==len(orig) and not any([issues,j['floating'],j['errors'],j['conflicts']]) and err<.001
if __name__=='__main__':native()

