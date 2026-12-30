"""Create a reproducible shop-floor package without machine-specific files."""
from cad import *
from zipfile import ZipFile,ZIP_DEFLATED
from hashlib import sha256
def package():
 shared=['ASSEMBLY.md','Hardware.csv','Fasteners.csv','Printable.csv','TORQUE.md','PROJECT.md','Spring-Mount.svg','Spring-Check.md','Spring-Test.html','Layout.html','viewer/qa.json','evidence/force-qa.json','evidence/limits-C.json','evidence/inboard.json','evidence/layout-qa.json','evidence/link-loads.json','evidence/compare.json','Changes.csv']
 sets={'K1-Max':shared+['printFrame','printLeg','printLeft'],
       'CAD':['frame.sc','leg.sc','PA4-L-MG125-D.sc','PA4-L-MG125-D.step','Robot.html',*shared]}
 evidence=['evidence/'+x for x in ('native/spring-sweep.json','robust-m.json','native/full-build.json','native/cross-check.json','frame-audit.json','audit-all.json','nut-loading.json','tooth.json','loads-validation.json','torque.csv','loads.json','loads-mass.json','gait-report.json','poses.json')]
 sets['K1-Max']+=evidence+['viewer/Hero.png','Robot.html']
 sets['CAD']+=evidence+['viewer/Hero.png','printFrame','printLeg','printLeft']
 outputs=[]
 for kind,parts in sets.items():
  bundle=D/('PA4-L-MG125-D-'+kind+'.zip')
  with ZipFile(bundle,'w',compression=ZIP_DEFLATED,compresslevel=3) as out:
   for item in parts:
    path=D/item
    assert path.exists(),item
    for f in sorted(path.rglob('*')) if path.is_dir() else [path]:
     if not f.is_file() or f.suffix.lower()=='.gcode' or any(n.startswith('.') for n in f.relative_to(D).parts):continue
     if kind=='K1-Max' and f.name=='PROJECT.md':
      s=f.read_text('utf-8').replace('[SolidCraft 원본](PA4-L-MG125-D.sc) · [STEP](PA4-L-MG125-D.step) · ','')
      out.writestr(f.name,s)
     else:out.write(f,f.relative_to(D).as_posix())
  with ZipFile(bundle) as z:
   assert not z.testzip()
   if kind=='K1-Max':
    assert sum(n.endswith('.stl') for n in z.namelist())==68
  outputs.append(bundle)
 with (D/'SHA256SUMS.txt').open('w') as out:
  for p in [D/'PA4-L-MG125-D-Upgrade.zip',*outputs,*[D/x for x in sets['CAD'] if (D/x).is_file()]]:
   h=sha256()
   with p.open('rb') as f:
    for b in iter(lambda:f.read(262144),b''):h.update(b)
   out.write(h.hexdigest()+'  '+p.relative_to(D).as_posix()+'\n')
 print([(p.name,p.stat().st_size) for p in outputs])
if __name__=='__main__':package()
