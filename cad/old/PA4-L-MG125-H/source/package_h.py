"""Audit the referenced H deliverables and pack only the FR K1 job and matching guides."""
from pathlib import Path
import csv,json,hashlib,zipfile,re,os
from collections import Counter
from urllib.parse import unquote
D=Path(__file__).resolve().parents[1]
E=D/'evidence'
P=D.parent/(D.name+'-FR-One')
def read(p):return json.loads(p.read_bytes())
def sha(p):
 with p.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def test(p):
 d=read(p)
 for f,h in d['sha256'].items():
    opt=[n for n in [D/f,E/f,D/'source'/f] if n.is_file()]
    assert any(sha(x)==h for x in opt),(p,f,opt,h)
 return d
j=test(E/'native/full-build.json')
assert j['closed'] and j['bodies']==j['step_closed_shells']==914 and j['errors']==j['warnings']==0
assert test(E/'native/cross-check.json')['overlapping_pairs']==0
assert not test(E/'native/spring-sweep.json')['findings']
assert not test(E/'frame-audit.json')['hits']
assert not test(E/'frame-pcb-gap.json')['hits']
fr=read(E/'frame-access.json')
assert fr['snapshot']==sha(E/'frame.json') and len(fr['bottom_hardware'])==32 and all(abs(b['head_recess_mm']-.85)<1e-5 for b in fr['bottom_hardware'].values())
for n,q in [('leg',25),('frame',18)]:
 d=read(E/(n+'-pilot-inspect.json'))
 assert len(d['bodies'])==q and all(b['closed'] for b in d['bodies']) and not any(v.get('warning')or v.get('error') for v in d['timeline'])
 assert not read(E/(n+'-fasteners.json'))['nuts']
 assert not any(v['category']=='nut'for v in read(E/(n+'-meta.json')).values())
loc=read(E/'leg-tap.json')
frame=read(E/'frame-tap.json')
assert len(loc)==46 and len(frame)==44
with (D/'Taps.csv').open('r',encoding='utf-8-sig') as f:t=list(csv.reader(f))[1:]
assert len(t)==len(set((x[0],x[4]) for x in t))==228 and Counter(x[6]for x in t)=={'M2':32,'M3':196}
assert sum(1 for r in t if r[4]=='UAxle' and float(r[9])==16)==4
assert sum(1 for r in t if r[4]=='LAxle' and float(r[12])==5)==4
bs=[n for s in read(E/'assembly-steps.json') for n in s['parts']]
assert len(set(bs))==len(bs)==914
assert len(read(E/'assembly-steps.json'))==31
print('CAD, contacts, taps and assembly validated',flush=True)
load=read(E/'loads.json');val=read(E/'loads-validation.json')
assert len(load['modes'])==val['modes']==33 and val['kg']==load['kg']==read(E/'mass-torque-h.json')['kg']
assert not val['edgeInvalid'] and not val['invalid']
for f,h in load['source'].items():assert sha(E/f)==h,f
for key in ['geometry','inputs','results']:
 for f,h in read(E/'mass-torque-h.json')[key].items():assert sha(D/f)==h,f
g,=list(P.glob('*.gcode'));q,=list(P.glob('*.3mf'))
ck=P/'checks'
v=read(ck/'verified.json')
assert sha(g)==v['sha256'] and sha(q)==v['model_3mf']==read(ck/'project.json')['sha256']
assert read(ck/'project.json')['solids']==24 and read(ck/'project.json')['plates']==1
bore=read(ck/'bores.json')
assert set(bore)=={r['key']for r in loc}
assert abs(load['rightPrintG']-read(ck/'mass-summary.json')['net_g']-read(E/'leg-grams.json')['P19_Sole'])<1e-5
print('Verified mass, all load reports and K1 files',flush=True)
parts=[P/'START.html',P/'BOM-FR.csv',q,g,*sorted((P/'views').glob('*.png'))]+[ck/(f+'.json')for f in ['mass-summary','verified','net-grams','through-support','clearance','project','bores','entrance','bed','map']]
docs=[D/k for k in ('Robot.html','PROJECT.md','ASSEMBLY.md','BOM.csv','Taps.html','Taps.csv','TORQUE.md','Spring-Mount.svg','Spring-Test.html','Spring-Check.md','leg-pilot.sc','frame-pilot.sc','PA4-L-MG125-H.sc','PA4-L-MG125-H.step','viewer/FlatBottom.png','viewer/FloorSection.png')]
docs+=[E/k for k in ['loads-validation.json','loads.json','loads-mass.json','torque.csv','gait-report.json','poses.json','mass-torque-h.json','frame-access.json','frame-pcb-gap.json','native/full-build.json','native/cross-check.json','native/spring-sweep.json','robust-m.json','audit-all.json','leg-tap.json','frame-tap.json','assembly-steps.json']]
for parent,members in [(P,parts),(D,docs)]:
 for f in members:
    assert f.exists(),f
    if f.suffix in ('.html','.md') and f.name not in ('Robot.html','Spring-Test.html'):
        tx=f.read_text(encoding='utf-8-sig')
        for a,b in re.findall(r'\]\(([^)]+)\)|(?:href|src)="([^"]+)"',tx):
            u=unquote(a or b).split('#')[0]
            if u and not u.startswith(('https:','http:','data:')):
                assert (f.parent/u).resolve() in parts+docs,(f,u)
 m=parent/'SHA256SUMS.txt'
 m.write_text(''.join(sha(f)+'  '+f.relative_to(parent).as_posix()+'\n'for f in members),'utf8')
 members.append(m)
z=P.parent/(P.name+'.zip')
with zipfile.ZipFile(z.with_suffix('.part'),'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as out:
 for f in parts+docs:out.write(f,f.relative_to(D.parent).as_posix())
with zipfile.ZipFile(z.with_suffix('.part')) as a:
 assert len(a.namelist())==len(set(a.namelist()))==len(parts+docs)
 assert sum(k.endswith('.gcode')for k in a.namelist())==1
 assert sum(k.endswith('.3mf') for k in a.namelist())==1
 assert a.testzip() is None
z.with_suffix('.part').replace(z)
print(z,len(parts+docs),z.stat().st_size,sha(z),flush=True)
