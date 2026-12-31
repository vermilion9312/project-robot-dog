"""Position top-side legends from the rotated pads, in mm as seen from above."""
import json
import math
import sys
from shapely.geometry import box, LineString, Point
from shapely.strtree import STRtree
from eda_cli import ROOT, invoke
from place_main import positions, holes
native = json.loads((ROOT/'automation/pcb/geometry.json').read_text(encoding='utf8'))
pads = {c['ref']:sorted(c['pads'],key=lambda p:int(p['num'])) for c in native['parts']}
labels, lines, obstacles = [], [], []
def rect(x,y,w,h,a=0):
    if round(a)%180:
        w,h = h,w
    return box(x-w/2,y-h/2,x+w/2,y+h/2)

def extent(ref):
    x,y,a = positions[ref]
    if ref[0]=='J' and ref!='J11':
        dx,dy={0:(0,.65),90:(.65,0),180:(0,-.65),270:(-.65,0)}[a]
        return rect(x+dx,y+dy,2.5*(len(pads[ref])-1)+4.9,4.9,a)
    w,h={'U1':(10.25,10.25),'U2':(3.1,3.9),'U3':(8.3,9.9),'U4':(15.7,12.2),
         'U5':(5.3,5.3),'Y1':(14.65,5.1),'D1':(3.25,1.7),'SW1':(5.8,3.25),
         'J11':(9.6,7.35)}.get(ref,(2.96,1.5) if ref[0]=='R' else (2.4,1.57))
    return rect(x,y,w,h,a)

bodies={ref:extent(ref) for ref in positions}
obstacles.extend(bodies.values())
obstacles.extend(Point(*xy).buffer(3.2) for xy in holes)
for ps in pads.values():
    for p in ps:
        obstacles.append(rect(p['x']*.0254,-p['y']*.0254,p['shape'][1]*.0254,
                              p['shape'][2]*.0254,p['rotation']).buffer(.19))
tree=STRtree(obstacles)
area=box(.45,.45,89.55,74.55)
occupied=[]
def free(b):
    return area.contains(b) and not len(tree.query(b,predicate='intersects')) and all(b.disjoint(o) for o in occupied)

def bounds(s,x,y,h,a):
    return rect(x,y,(len(s)*.84+.15)*h+.15,1.19*h+.14,a)

def label(s,x,y,h,role='legend',ref=None,pin=None,a=0):
    x,y=round(x,3),round(y,3)
    b=bounds(s,x,y,h,a)
    if not free(b):
        raise ValueError((s,x,y,[r for r,o in bodies.items() if b.intersects(o)], [l['text'] for o,l in zip(occupied,labels) if b.intersects(o)]))
    occupied.append(b.buffer(.135))
    labels.append(dict(text=s,x=x,y=y,h=h,a=a,role=role,ref=ref,pin=pin))

motors=['HAA','HFE','KFE']
for i in range(1,12):
    ref=f'J{i}'
    ps=pads[ref]
    if i<=8:
        leg=['FL','FR','RL','RR'][(i-1)%4]
        names=(['GND'] if i<=4 else ['3V3','GND'])+motors
        group=leg+(' PWM' if i<=4 else ' FB')
        y=min(-p['y']*.0254 for p in ps)-2.35
        label(ref+' '+group,12.4 if i%2 else 77.6,y,1.1,'group',ref)
    elif i==9:
        names=['5V','GND','TX1','RX1','GND','NC']
        label('J9  HEAD',45,1.28,1.08,'group',ref)
    elif i==10:
        names=['5V','GND','VBAT','ISNS','FLT_N','GND']
        label('J10  POWER',45,73.72,1.08,'group',ref)
    else:
        names=['NC','NC','3V3','SWDIO','GND','SWCLK','GND','SWO','NC','NC','NC','NRST','RX2','TX2']
        label('J11  STDC14',positions[ref][0],1.65,1.02,'group',ref)
    assert len(ps)==len(names)
    for p in ps:
        n=int(p['num'])
        x,y,a,h=p['x']*.0254,-p['y']*.0254,0,1.02
        if i<=8:
            x=10.45 if i%2 else 79.55
        elif i<=10:
            y,a,h=(10.05 if i==9 else 64),90,.95
        else:
            x,h=positions[ref][0]+(-7.05 if n%2 else 7.05),.78
        label(str(n)+' '+names[n-1],x,y,h,'pin',ref,n,a)

label('ROBOTDOG',64.8,21.4,1.65,'title')
label('MAIN  V0.6  4L',64.8,24.1,1.0,'title')
label('RESET',20.8,30.8,1.03)
label('STATUS',24.4,8.3,1)
label('5V ONLY',60,70.75,1.17)
label('FL / FR   FRONT',64.8,46.2,.98)
label('RL / RR   REAR',64.8,48.4,.98)
label('HAA   ABDUCTION',64.8,52.2,.95)
label('HFE   HIP FLEX',64.8,54.4,.95)
label('KFE   KNEE FLEX',64.8,56.6,.95)
# Front arrow, power marker and short dividers. All coordinates are on silk.
lines.extend([[32,7,32,2,.25],[30.75,3.5,32,2,.25],[33.25,3.5,32,2,.25],
              [55,70.75,56,70.75,.25],[58,50.3,71.6,50.3,.17],[58,26.1,71.6,26.1,.17]])
for n in range(1,9):
    y=min(-p['y']*.0254 for p in pads[f'J{n}'])-1.12
    x=7.85 if n%2 else 82.15
    lines.append([x,round(y,3),x+(9.15 if n%2 else -9.15),round(y,3),.16])
line_shapes=[]
for x,y,u,v,w in lines:
    b=LineString([(x,y),(u,v)]).buffer(w/2)
    assert free(b),(x,y)
    line_shapes.append(b.buffer(.1))
occupied.extend(line_shapes)

# Prefer aligned, outward-facing reference rows. Allow a vertical designator
# in narrow gaps rather than printing over solder mask openings or bodies.
def reference(ref):
    x,y,a=positions[ref]
    l,t,r,b=bodies[ref].bounds
    h=.85 if ref[0] in 'CR' else 1.0
    w=(len(ref)*.84+.15)*h+.15
    choices=[(x,t-.89,0),(x,b+.89,0),(l-w/2-.25,y,0),(r+w/2+.25,y,0)]
    if ref.startswith('R') and 11<=int(ref[1:])<=22:
        choices.insert(0,(x+(-3.2 if x<44 else 3.2),y,0))
    if ref in ('C4','C10','R2','C6','C11','C5'):
        choices.insert(0,(31.34,y,0))
    if ref in ('C15','C20','C21','C7','R5'):
        choices.insert(0,(x,46.6,90))
    if ref in ('R24','R25','R26'):
        choices.insert(0,(x,52.4,90))
    if ref[0] in 'RC' and a%180:
        choices.extend([(x,t-w/2-.21,90),(x,b+w/2+.21,90)])
    for ring in range(3,23):
        rad=ring*.4
        for k in range(28):
            theta=math.pi*k/14
            u,v=round(x+rad*math.cos(theta),2),round(y+rad*math.sin(theta),2)
            choices.append((u,v,0))
            if ref[0] in 'RC':
                choices.append((u,v,90))
    for u,v,angle in choices:
        if free(bounds(ref,u,v,h,angle)):
            label(ref,u,v,h,'ref',ref,a=angle)
            return
    raise ValueError('No space for '+ref)

order=['U1','U2','U3','U4','U5','SW1','Y1','D1']+[f'R{i}' for i in range(11,23)]
order+=['C6','C11','R2','C10','C5','C4','C15','C20','C21','R24','R25','R26','C7','R5']
for ref in order+sorted(r for r in positions if r not in order and not r.startswith('J')):
    reference(ref)
plan=dict(labels=labels,lines=lines)
if __name__=='__main__':
    if '--apply' in sys.argv:
        result=invoke("""const d=DATA;
        const a=(await eda.pcb_PrimitiveAttribute.getAll()).filter(o=>o.getState_Key()==='Designator');
        const byRef=new Map(a.map(o=>[o.getState_Value(),o.getState_PrimitiveId()]));
        if(byRef.size!==68 || !(byRef.has('J11')&&byRef.has('U1'))) throw Error('Wrong PCB');
        const texts=await eda.pcb_PrimitiveString.getAll();
        const ids=texts.filter(o=>o.getState_Layer()===3 && o.getState_PrimitiveId().length===16).map(o=>o.getState_PrimitiveId());
        const lines=(await eda.pcb_PrimitivePolyline.getAll()).filter(o=>o.getState_Layer()===3 && o.getState_PrimitiveId().length===16).map(o=>o.getState_PrimitiveId());
        if(ids.length)await eda.pcb_PrimitiveString.delete(ids);
        if(lines.length)await eda.pcb_PrimitivePolyline.delete(lines);
        for(const t of d.labels){
          if(t.role==='group'||t.role==='ref'){
            await eda.pcb_PrimitiveAttribute.modify(byRef.get(t.ref),{x:t.x/.0254,y:-t.y/.0254,
              fontSize:t.h/.0254,lineWidth:.15/.0254,rotation:t.a,alignMode:5,keyVisible:false,valueVisible:t.role==='ref'});
            if(t.role==='ref')continue;
          }
          const s=await eda.pcb_PrimitiveString.create(3,t.x/.0254,-t.y/.0254,t.text,'default',t.h/.0254,.15/.0254,5,t.a,false,0,false,true);
          if(!s)throw Error('Text failed '+t.text);
        }
        for(const [x,y,u,v,w] of d.lines){
          const poly=eda.pcb_MathPolygon.createPolygon([x/.0254,-y/.0254,'L',u/.0254,-v/.0254]);
          const line=await eda.pcb_PrimitivePolyline.create('',3,poly,w/.0254,true);
          if(!line)throw Error('Silk line failed');
        }
        await eda.pcb_Document.zoomToBoardOutline();
        return {saved:await eda.pcb_Document.save(),strings:(await eda.pcb_PrimitiveString.getAll()).length};
        """.replace("DATA",json.dumps(plan)), 'pcb/silk')
        print(result)
        assert result['saved']
    (ROOT/'exports/pcb/silk.json').write_text(json.dumps(plan,indent=2)+'\n',encoding='utf8',newline='\n')
    print('Connector pins',sum(l['role']=='pin' for l in labels),'| labels',len(labels))
    print('Check refs',[(l['ref'],l['x'],l['y']) for l in labels if l['role']=='ref'
                          and math.dist((l['x'],l['y']),positions[l['ref']][:2])>4])
