"""Verify the v0.6 layout from the saved PCB, EasyEDA readback and pin table."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import csv
import hashlib
import json
import math
import sys

from eda_cli import ROOT, invoke
from silk_main import plan, bodies, positions, holes, pads, native, area

OUT=ROOT/'exports/pcb'
pcb=ROOT/'RobotDog_Main/pcb/PCB1.epcb2'
def read(f):
    return json.loads(f.read_text(encoding='utf8'))

def check(cond,msg):
    if not cond:
        raise ValueError(msg)

def coord(x):
    return round(x*.0254,3)

# The embedded footprint and board use separate coordinate systems.
board=[]
pegs=[]
for row in pcb.read_text(encoding='utf8').splitlines():
    h,data=row.split('||',1)
    h=json.loads(h)
    data=data.rstrip('|')
    if not data:
        continue
    d=json.loads(data)
    k=h['type']
    if k=='DOCHEAD':
        in_board=d['docType']=='PCB'
        in_debug=d['uuid']=='d5dcab7a5d040eeb'
    if in_debug and k=='FILL' and d['layerId']==12:
        shape,x,y,r=d['path']
        check(shape=='CIRCLE','J11 hole shape')
        pegs.append((coord(x),coord(y),coord(r*2)))
    if in_board:
        board.append((k,d))
check(sorted(pegs)==[(-3.175,0,1.02),(3.175,0,1.02)],'J11 alignment holes')
check(sorted((coord(d['centerX']),-coord(d['centerY']),coord(d['hole']['width'])) for k,d in board if k=='PAD')
      ==sorted((*xy,3.2) for xy in holes),'Mounting holes')
check(not any(k in ('VIA','POUR','POURED') or (k in ('LINE','POLY','FILL','ARC') and d['layerId'] in (1,15,16,2))
              for k,d in board),'Unexpected routing')
check(read(ROOT/'automation/pcb/native-geometry.json')==dict(tracks=[],vias=[]),'Native track readback')
stack=native['stackup']
copper=[l['layerId'] for l in stack['layers'] if l['kind']=='copper']
check(copper==[1,15,16,2] and coord(stack['totalThickness'])==1.6,'Four-layer stack')
check(len(positions)==len(native['parts'])==68,'Part count')
for part in native['parts']:
    ref=part['ref']
    x,y,a=positions[ref]
    check(part['layer']==1 and abs(part['x']*.0254-x)<.003 and abs(part['y']*.0254+y)<.003
          and round(part['rotation'])%360==a and area.contains(bodies[ref]),ref)
check(all(a.disjoint(b) for a,b in combinations(bodies.values(),2)),'Package envelopes overlap')
with (ROOT/'exports/main-pin-net.csv').open(encoding='utf-8-sig') as f:
    expected={(r['reference'],int(r['pin'])):r['net'] for r in csv.DictReader(f)}
actual={(r,int(p['num'])):p['net'] for r,ps in pads.items() for p in ps}
check(expected==actual and len(actual)==296,'Wrong pad or net')
nets=Counter(n for n in actual.values() if n)
rats=native['ratlines']
check(not rats['hasMore'] and Counter(r['net'] for r in rats['items'])=={n:c-1 for n,c in nets.items()},
      'Check unexpected connections and missing airwires')
for i in range(1,12):
    ps=pads[f'J{i}']
    for p,q in zip(ps,ps[1:]):
        if i<=10:
            pitch=math.hypot(q['x']-p['x'],q['y']-p['y'])*.0254
            check(abs(pitch-2.5)<.005 and abs(p['shape'][1]*.0254-1.7)<.005,'5267 pitch/width')
    if i<=10:
        check(all(coord(p['hole'][1])==.85 for p in ps),'5267 drill')
    else:
        check(len(ps)==14 and all(p['shape'][3]==30 for p in ps),'STDC14 lands')
check(plan==read(OUT/'silk.json'),'Outdated silk plan')
strings=[]
for k,b in board:
    if k=='STRING' or (k=='ATTR' and b['key']=='Designator' and b['valueVisible']):
        check(b['layerId']==3 and b['origin']=='CENTER_MIDDLE' and not b['mirror'],'Silk layer or alignment')
        strings.append((b.get('text',b.get('value')),coord(b['x']),-coord(b['y']),coord(b['fontSize']),b['angle']%360))
check(Counter(strings)==Counter((l['text'],l['x'],l['y'],l['h'],l['a']) for l in plan['labels']),'Silk readback')
lines=[(coord(v[0]),-coord(v[1]),coord(v[3]),-coord(v[4]),coord(b['width']))
       for k,b in board if k=='POLY' and b['layerId']==3 for v in [b['path']]]
check(sorted(lines)==sorted(map(tuple,plan['lines'])),'Silk dividers')
pins={(l['ref'],l['pin']):l for l in plan['labels'] if l['role']=='pin'}
check(len(pins)==62 and set(pins)=={k for k in expected if k[0].startswith('J')},'Connector labels')
names={'LOGIC_5V':'5V','MAIN_3V3':'3V3','HEAD_UART_TX':'TX1','HEAD_UART_RX':'RX1',
       'VBAT_SENSE':'VBAT','CURRENT_SENSE':'ISNS','PWR_FAULT_N':'FLT_N',
       'USART2_RX':'RX2','USART2_TX':'TX2','':'NC'}
for (ref,num),label in pins.items():
    net=expected[ref,num]
    name=names.get(net,net)
    if net.startswith(('PWM_','FB_')):
        channel=int(net.split('_')[1])
        name=['HAA','HFE','KFE'][channel%3]
        leg=['FL','FR','RL','RR'][channel//3]
        check(any(l['text']==f"{ref} {leg} {net.split('_')[0]}" for l in plan['labels']),ref+' leg')
    check(label['text']==f'{num} {name}',ref+' pin label')
    pad=pads[ref][num-1]
    check(abs(label['x']-coord(pad['x']))<.004 if ref in ('J9','J10') else
          abs(label['y']+coord(pad['y']))<.004,ref+' alignment')
digest=hashlib.sha256(pcb.read_bytes()).hexdigest()
if '--live' in sys.argv or '--drc' in sys.argv:
    drc=(invoke('return await eda.pcb_Drc.checkDetailed({includeGroups:true});','pcb/unrouted-drc')
         if '--live' in sys.argv else read(Path(sys.argv[sys.argv.index('--drc')+1])))
    check(drc['failedItems']==0 and drc['totalCount']==259 and
          Counter((v['errorType'],v['obj1']) for v in drc['violations'])==
          Counter(('No Connection',p['id']) for ps in pads.values() for p in ps if p['net']),'Unexpected DRC results')
    audit=dict(sha256=digest,stage='placement only',fabrication_ready=False,copper_layers=copper,
               thickness_mm=coord(stack['totalThickness']),components=len(pads),pads=len(actual),
               nets=len(nets),unassigned_pads=len(actual)-sum(nets.values()),tracks=0,vias=0,pours=0,
               ratlines=rats['total'],connector_groups=11,connector_pin_labels=len(pins),
               silk_texts=len(strings),drc={'No Connection':259,'other':0})
    (OUT/'placement-audit.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf8',newline='\n')
else:
    check(read(OUT/'placement-audit.json')['sha256']==digest,'Run with --live to refresh DRC')
print('4 layers / 68 parts / 296 pads / 62 labeled pins / 186 airwires / no routing')
