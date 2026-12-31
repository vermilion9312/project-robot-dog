"""Verify the released schematic, routed PCB, IPC and actual plated drill output."""
import csv, json, math, re, zipfile
from itertools import combinations
from migrate_5267 import ROOT, OLD, CODES, center, count, pin, info

exports=ROOT/'exports'
board=exports/'pcb'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def table(p,sep=','):
    encoding='utf-16' if p.read_bytes().startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig'
    with p.open(encoding=encoding,newline='') as f:return list(csv.DictReader(f,delimiter=sep))
def write(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def pins(path):
    return {(r['reference'],int(r['pin'])):r['net'] for r in table(path) if r['reference'].startswith('J')}
legacy=pins(OLD/'exports/main-pin-net.csv')
current=pins(exports/'main-pin-net.csv')
assert current=={k:v for k,v in legacy.items() if k[1]<=count(k[0])}
assert len(current)==53 and [k for k,v in current.items() if not v]==[('J9',6)]
# Check housing rectangles on the PCB, independent of the enclosure.
def housing(ref):
    x,y,a=center(ref)
    w=(count(ref)-1)*1.25+2.45
    return {0:(x-w,y-1.8,x+w,y+3.1),180:(x-w,y-3.1,x+w,y+1.8),
            90:(x-1.8,y-w,x+3.1,y+w),270:(x-3.1,y-w,x+1.8,y+w)}[a]
def separation(a,b):
    return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))
shells=[housing(f'J{i}') for i in range(1,12)]
gap=min(separation(a,b) for a,b in combinations(shells,2))
assert gap>1.3 and all(0<x<u<90 and 0<y<v<75 for x,y,u,v in shells)
audit=read(exports/'connectivity-audit.json')
assert audit['connected_pins']==252 and audit['named_nets']==70 and audit['pins']==287
assert not audit['failures'] and not audit['unnamed_nets'] and not audit['erc_counts'] and audit['bom_matches']
for name in ('rebuilt','reopened'):
    check=read(board/f'{name}.json')
    assert check['drc']['totalCount']==0 and check['drc']['state']=='passed' and check['drc']['failedItems']==0
    assert check['ratlines']['total']==0
    assert len(check['pins'])==53
    for p in check['pins']:
        ref=p['ref'];num=int(p['pin'])
        assert (p['net'] or '')==current[ref,num]
        assert p['layer']==12 and p['hole'][0]=='ROUND' and abs(.0254*p['hole'][1]-.85)<.001
        assert math.dist(p['xy'],pin(ref,num))<.003
    if name=='rebuilt':assert {r['layer'] for r in check['rebuilt'] if r['count']>0}=={1,2}

with zipfile.ZipFile(board/'RobotDog_Main_Gerber.zip') as z:
    assert z.testzip() is None
    for file in z.namelist():assert z.read(file)==(board/'gerber'/file).read_bytes()
    raw=z.read('Drill_PTH_Through.DRL').decode('utf-8-sig')
    holes=[];tools={};active=None
    for s in raw.splitlines():
        if m:=re.fullmatch(r'(T\d+)C([\d.]+)',s):tools[m[1]]=float(m[2])
        if s in tools:active=tools[s]
        if (m:=re.fullmatch(r'X(-?[\d.]+)Y(-?[\d.]+)',s)) and active and abs(active-.85)<.001:
            holes.append((float(m[1]),-float(m[2])))
    assert len(holes)==53, (tools,len(holes))
    for k in current:assert sum(math.dist(h,pin(*k))<.003 for h in holes)==1,k
    for fn in ['Gerber_TopLayer.GTL','Gerber_BottomLayer.GBL']:
        assert b'G36*' in z.read(fn)
ipc={}
for s in (board/'RobotDog_Main.ipc').read_text(encoding='utf8').splitlines():
    if m:=re.match(r'^3\d\d(\S+)\s+(J\d+)\s*-(\d+)\s',s):
        assert s.startswith('317') and 'D0335P' in s, s
        ipc[m[2],int(m[3])]='' if m[1]=='N/C' else m[1]
assert ipc==current, set(ipc.items())^set(current.items())

bom=table(exports/'main-bom.csv')
assert len(bom)==68
assert [r['reference'] for r in bom if r['populate']=='DNP']==['R4']
tht=[r for r in bom if r['reference'].startswith('J')]
assert len(tht)==11
for r in tht:
    n=count(r['reference'])
    assert (r['lcsc'],r['mpn'],r['footprint'])==(CODES[n],*info(n)[:2])
pos=table(board/'native-pick-place.csv','\t')
assert len(pos)==68
for r in pos:
    ref=r['Designator']
    if ref.startswith('J'):
        assert r['SMD']=='No' and r['Device']==info(count(ref))[0] and int(r['Pins'])==count(ref)
smt=[r for r in pos if r['Designator']!='R4' and not r['Designator'].startswith('J')]
assert len(smt)==56 and all(r['SMD']=='Yes' for r in smt)
assert {r['Designator'] for r in smt}=={r['reference'] for r in bom if r['populate']=='FIT'}-{r['reference'] for r in tht}
write(board/'smt-pick-place.csv',smt)
write(board/'smt-bom.csv',[r for r in bom if r['populate']=='FIT' and r not in tht])
write(board/'tht-bom.csv',tht)
layout=read(ROOT/'main-pcb-placement.json')
geometry=read(ROOT/'automation/pcb/geometry.json')
layout['placements']=[{k:r[k] for k in ('ref','id','x','y','rotation','layer')} for r in geometry['parts']]
for part in layout['placements']:
    if part['ref'].startswith('J'):
        x,y,a=center(part['ref'])
        assert math.dist((part['x']*.0254,-part['y']*.0254),(x,y))<.003 and (part['rotation']-a)%360==0
(ROOT/'main-pcb-placement.json').write_text(json.dumps(layout,indent=2),encoding='utf8')
with zipfile.ZipFile(ROOT/'RobotDog_Main_EasyEDA_Pro.zip') as z:
    for path in (ROOT/'RobotDog_Main').rglob('*'):
        if path.is_file():assert z.read(path.relative_to(ROOT).as_posix())==path.read_bytes()
summary=dict(revision='0.5',headers=11,contacts=len(current),connected=52,NC=['J9.6'],pitch_mm=2.5,
            minimum_nominal_housing_gap_mm=round(gap,3),
            nominal_finished_hole_mm=.85,plated_holes_verified=len(holes),schematic_erc=audit['erc_counts'],
            pcb_drc=check['drc']['totalCount'],unrouted=check['ratlines']['total'],smt=len(smt),tht=len(tht),DNP=['R4'],
            checks=['v0.4 function by pin','v0.5 schematic','PCB pads','IPC-D-356A','Gerber ZIP drills','both copper layers','assembly split','project ZIP'])
(board/'connector-check.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
print(summary)
