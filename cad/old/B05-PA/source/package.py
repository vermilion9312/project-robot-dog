from pathlib import Path
import hashlib,zipfile,os,csv,json,re,subprocess,sys,tempfile,collections
from urllib.parse import unquote,urlsplit
from html.parser import HTMLParser
from functools import lru_cache
root=Path(__file__).resolve().parents[1]
os.chdir(root)
def J(f):return json.loads(Path(f).read_text('utf-8-sig'))
def C(f):
 with open(f,encoding='utf-8-sig',newline='') as t:return list(csv.DictReader(t))
def digest(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
orig={p:h for h,p in [x.split('  ',1) for x in Path('../B05/SHA256SUMS.txt').read_text('utf-8-sig').splitlines() if x.strip()]}
def include(f):
 if not f.is_file() or f.suffix in {'.log','.tmp','.pyc'}:return False
 if f.parts[0]=='viewer':return False
 if f.as_posix() in ['evidence/assembly-draft.sc','evidence/testlog.txt','mesh.json','model.json','frame.json','unit.json','Chassis.sc','parts_legs.json','SHA256SUMS.txt']:return False
 if f.parts[0]=='source' and f.name not in ['cad.py','leg.py','build.py','history.py','delivery.py','replay.py','frame.py','kin.py','surface.py','shoulder.py','forms.py','presenter.py','fasteners.py','loadcase.py','electronics.py','collisions.py','prepare.py','roundtrip.py','requirements.txt','drive.json','fasteners.json','bench.json','plan.py','stack.py']:return False
 return True
paths=sorted(f for f in Path('.').rglob('*') if include(f))
hashes={x.as_posix():digest(x) for x in paths}
build=J('evidence/build.json')
assert build['bodies']==1018 and build['closed'] and build['joints']==36 and build['errors']==0
for f,h in build['sha256'].items():assert h==hashes[f]
for n,count in [('trim',5),('collisions',33)]:
 r=J('evidence/'+n+'.json')
 assert r['clear'] and r['sample_count']==count and r['world_bodies']==1018
assert J('evidence/step-import.json')['closed']
assert len(C('evidence/inserts.csv'))==176 and len(C('evidence/bolts.csv'))==224
assert len(J('print/trial/03-Pivot/pivot-sections.json')['layers'])==30
assert len(J('parts.json'))==59
assert len([k for k in paths if k.suffix=='.gcode'])==3
class Links(HTMLParser):
 def handle_starttag(self,tag,attrs):
  for k,v in attrs:
   if k in ('src','href') and v:self.params.append(v)
links=web=0
for f in paths:
 if f.suffix not in ['.md','.html']:continue
 s=f.read_text('utf8')
 if f.suffix=='.md':params=re.findall(r'\]\(([^)]+)\)',s)
 else:
  t=Links(); t.params=[];t.feed(s);params=t.params
 for x in params:
  if x.startswith(('https://','http://')):
   assert urlsplit(x).netloc;web+=1;continue
  if x.startswith(('data:','#')):continue
  q=(f.parent/unquote(x.split('#')[0])).resolve().relative_to(root).as_posix()
  assert q in hashes or any(i.startswith(q+'/') for i in hashes),(f,x)
  links+=1
print('links',links,web,flush=True)
for name in hashes:
 if name.endswith(('.3mf','.zip')):
  with zipfile.ZipFile(name) as z:
   assert not z.testzip()
   if name.endswith('.3mf'):assert any(f.lower().endswith('.model') for f in z.namelist())
ps=J('print/body/summary.json')['plates']
assert len(ps)==19 and sum(p['runs'] for p in ps)==31 and sum(p['parts'] for p in ps)==103
assert sum(p['seconds'] for p in ps)==358779 and round(sum(p['grams'] for p in ps),2)==2117.95
checklist=C('print/checklist.csv')
assert len(checklist)==31 and len(list(Path('print/parts').glob('*.stl')))==59
for p in ps:
 name=p['id']
 v=J('print/body/estimates/'+name+'.json')
 assert (orig['print/plates/'+name+'.stl']!=v['sha256'])==(name[4:] in ('R02','R05','L02','L05'))
 assert v['estimate_only'] and v['sha256']==hashes['print/plates/'+name+'.stl'],name
 assert v['filament_g']==p['one_g'] and v['support']==p['support'] and v['printer']=='Creality K1 Max 0.4 nozzle'
 assert sum(x['출력판']==name for x in checklist)==p['runs']
 assert all(hashes['print/parts/'+k+'.stl'] for k in p['items'])
m=J('print/trial/manifest.json')
assert len(m)==3 and sum(i['through_regions'] for i in m)==19
for i,g in zip(m,['fit/B04-FIT','g06/G06','pivot/Pivot']):
 base=Path(i['gcode']).parent
 c=J(base/'check.json'); r=J(base/'layer-review.json'); a=J(base/'slice.json')
 assert c['status']=='file_checks_passed' and r['status']=='sampled_layers_match' and len(r['samples'])==3
 assert c['sha256']==r['gcode_sha256']==a['gcode_sha256']==i['sha256']==hashes[i['gcode']]
 assert a['sha256']==r['input_sha256']==hashes['print/gauges/'+g+'.3mf'] and r['stl_sha256']==hashes['print/gauges/'+g+'.stl']
 assert not a['estimate_only'] and c['nozzle_C']==220 and c['bed_C']==50
 assert all(not x['unrepresented_sections'] and x['centerline_outside_length_mm']==0 for x in r['samples'])
items=C('buy/order_plan.csv')
def amt(col):return sum(int(i[col] or 0) for i in items)
tot=sum(amt(k) for k in ['상품금액원','배송원_그룹당1회','기타비용원_그룹당1회'])
assert tot==151857 and amt('배송원_그룹당1회')==21000
for i in items:
 if int(i['주문수량']):assert i['상품링크'].startswith('https://')
 assert int(i['주문수량'])>=int(i['부족분'])
assert sum(v['known'] for v in J('buy/calc.json')['groups'][:8])==151857
print('BOM, trial slices, plate geometry and price checks passed',tot,flush=True)
manifest=''.join(f'{d}  {n}\n' for n,d in hashes.items())
Path('SHA256SUMS.txt').write_bytes(manifest.encode('utf8'))
def make(name,files,extract=False):
 dest=root.parent/(name+'.zip')
 with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
  for src,arc in files:z.write(src,name+'/'+arc)
 with zipfile.ZipFile(dest) as z:
  assert len(z.namelist())==len(set(z.namelist()))==len(files)
  if extract:
   with tempfile.TemporaryDirectory(prefix='b05-check-') as folder:
    z.extractall(folder)
    base=Path(folder)/name
    assert (base/'SHA256SUMS.txt').read_text('utf8')==manifest
    for n,d in hashes.items():assert digest(base/n)==d,n
    subprocess.run([sys.executable,'-X','utf8','-B','source/qa.py',str(base)],check=True)
  else:assert not z.testzip()
 print(dest.name,len(files),dest.stat().st_size,'bytes',flush=True)
make('B05-P-K1Max-3MF',[(f,'plates/'+f.name) for f in paths if f.parent.as_posix()=='print/plates' and f.suffix=='.3mf']+[('print/body/estimate.csv','body/estimate.csv'),('print/checklist.csv','checklist.csv'),('K1Max.txt','K1Max.txt')])
make('B05-P',[(f,f.as_posix()) for f in paths]+[('SHA256SUMS.txt','SHA256SUMS.txt')],True)
