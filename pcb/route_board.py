"""MG125-J: power copper, signal escape and native EasyEDA Pro work copy.
Rebuild from the checked-in board or a new synchronized v0.9 placement.
"""
import os, subprocess, math
from collections import defaultdict
import numpy as np
from shapely.geometry import Point, Polygon, LineString, box
from shapely import contains_xy, STRtree
from integrate import ROOT, MM, read, write, stamp, uid, docid, collect, rec, update, tick, json
from board_dxf import board, keepouts, bottom_keepouts
import logic_routes, battery_routes, servo_routes

ORIG=ROOT/'old/v0.8-routed'
CELLS=[logic_routes, battery_routes, servo_routes]
from layout import parts
W,H=901,1681
WIDTHS=[.18,.25,.4,.6]
plane_id={'GND':1,'MAIN_3V3':2,'HEAD_3V3':4,'VBAT_PROTECTED':8}
planes={'GND':box(0,0,90,168),
        'VBAT_PROTECTED':box(0,79.15,90,168),
        'HEAD_3V3':Polygon([(0,0),(90,0),(90,23),(54,23),(54,40.15),(37.55,40.15),(37.55,23),(0,23)]),
        'MAIN_3V3':Polygon([(0,23.4),(37.15,23.4),(37.15,40.55),(54.4,40.55),(54.4,23.4),(90,23.4),(90,78.75),(0,78.75)])}

def pad_shape(p,x,y):
    k,w,*rest=p['shape']
    if k=='POLYGON':
        val=[c for c in w if type(c)!=str]
        return Polygon([(u*MM,-v*MM) for u,v in zip(val[::2],val[1::2])])
    a,b=w*MM/2,rest[0]*MM/2
    if round(p['rotation']/90)%2:a,b=b,a
    if k=='ELLIPSE':
        assert abs(a-b)<.001
        return Point(x,y).buffer(a,32)
    r=min(a,b)*(.01*rest[1] if k=='RECT' else 1)
    return box(x-a+r,y-b+r,x+a-r,y+b-r).buffer(r,24) if r else box(x-a,y-b,x+a,y+b)

class Board:
    def __init__(self):
        self.pins={};self.copper=[];self.lines=[];self.vias=[];self.fills=[]
        self.done=set()
        original=json.loads((ORIG/'exports/pcb/geometry.json').read_bytes())['parts']
        # The v0.8 power libraries predate the FEXU0660S lands and L5 move.
        coils={c['ref']:c for c in json.loads((ROOT/'exports/pcb/geometry.json').read_bytes())['parts']
               if c['ref'] in ('L1','L2','L3','L4','L5')}
        for c in original:
            ref=c['ref']
            if ref in coils:
                c=coils[ref]
            if ref not in parts or parts[ref]['section'] in ('SERVO','FEEDBACK') or ref=='J20':continue
            for p in c['pads']:
                x,y=p['x']*MM,-p['y']*MM
                through=p['layer']==12
                key=ref+'.'+p['num']
                self.pins[key]=(p['net'],x,y,3 if through else 1)
                self.copper.append((key,p['net'],3 if through else 1,pad_shape(p,x,y)))
        for ref,c in parts.items():
            if c['section'] not in ('SERVO','FEEDBACK') and ref not in ('J20','JP1'):continue
            for i,n in enumerate(c['nets']):
                x,y=c['x'],c['y']
                if ref=='JP1':
                    assert c['a']==270
                    y+=1.27*(2*i-1)
                    g=Point(x,y).buffer(.90,32) if i else box(x-.9,y-.9,x+.9,y+.9)
                elif ref=='J20':
                    y+=3.6*(1-2*i)
                    g=Point(x,y).buffer(3.125,32) if i else box(x-3.125,y-3.125,x+3.125,y+3.125)
                elif c['section']=='SERVO':
                    y+=(2.5*i-3.75)*(1 if c['a']==90 else -1)
                    g=Point(x,y).buffer(.85,32) if i else box(x-.85,y-.85,x+.85,y+.85)
                else:
                    y+=.754*(1-2*i)*(1 if c['a']==90 else -1)
                    g=box(x-.432,y-.404,x+.432,y+.404)
                key=ref+'.'+str(i+1);l=3 if ref.startswith('J') else 1
                self.pins[key]=(n,x,y,l)
                self.copper.append((key,n,l,g))
        self.nets=sorted(set(v[0] for v in self.pins.values())-{''})
        self.ids={n:i+1 for i,n in enumerate(self.nets)}
    def pad(self,ref,num):
        return self.pins[ref+'.'+str(num)][1:3]
    def line(self,n,l,w,pts):
        assert n in self.ids and len(pts)>=2
        self.lines.append((n,l,w,pts))
        self.copper.append(('line',n,l,LineString(pts).buffer(w/2,24)))
    def via(self,n,x,y,diameter=.6,hole=.3):
        assert n in self.ids
        self.vias.append((n,x,y,diameter,hole))
        self.copper.append(('via',n,3,Point(x,y).buffer(diameter/2,32)))
    def fill(self,n,l,pts):
        g=Polygon(pts)
        assert n in self.ids and g.is_valid,(n,pts)
        self.fills.append((n,l,pts))
        self.copper.append(('fill',n,l,g.buffer(.1*MM,16)))
    def fixed(self):
        for cell in CELLS:cell.route(self)
        # Keep BOOT0 behind the ground plane as it crosses the oscillator.
        # Short layer changes clear the existing PWM fanout and the 5 V trunk.
        boot='BOOT0'
        self.line(boot,1,.18,[(41.7,42.8),(41.7,43.6),(41.7,44.7)])
        self.line(boot,1,.18,[(41.7,43.6),(39.2,43.6)])
        self.line(boot,2,.18,[(39.2,43.6),(32.4,43.6),(25.9,50.1)])
        self.line(boot,1,.18,[(25.9,50.1),(22.95,50.1)])
        self.line(boot,2,.18,[(22.95,50.1),(21.6,50.1)])
        self.line(boot,1,.18,[(21.6,50.1),(19.7,50.1)])
        # Append these vias after the fixed power nets (signal path IDs refer to via indices).
        self.done.update({'JP1.1','R3.2','U1.44'})
        # Each potentiometer signal gets its own 56k:47k divider. Keep
        # the divided node on L1 next to its U4 pin and bypass the GND pad.
        for i in range(12):
            a,b='R'+str(140+i),'R'+str(152+i)
            x,y=self.pad(a,2);sx,sy=self.pad(b,1)
            sign=1 if i<8 else -1
            px,py=self.pad('U4',9-i if i<8 else 31-i)
            net=f'FB_{i:02}'
            ex=x+.93
            self.line(net,1,.20,[(x,y),(ex-.28,y),(ex,y+sign*.28),
                  (ex,sy-sign*.28),(ex-.28,sy),(x,sy)])
            self.line(net,1,.20,[(x,sy),(x,sy+sign*.16),
                   (px,sy+sign*(.16+abs(px-x))),(px,py)])
            vg=round((y+self.pad(b,2)[1])/2,3)
            self.line('GND',1,.28,[self.pad(b,2),(x,vg)])
            self.via('GND',x,vg)
            self.done.update([a+'.2',b+'.1',b+'.2','U4.'+str(9-i if i<8 else 31-i)])
        # The main 5 V run stays on the back and passes to the left of
        # both posts. Branch to U2 below the M3 fastener keepout.
        v='LOGIC_5V'
        self.line(v,2,1.8,[(22.1,92.1),(24.1,90.1),(24.1,74.8)])
        self.line(v,2,1.25,[(24.1,74.8),(24.1,12.9),(26.7,10.3),(27.6,10.3)])
        self.line(v,2,1.25,[(24.1,74.8),(35.2,74.8),(39.1,70.9),(40.4,70.9)])
        for x in (39.1,40.4):self.via(v,x,70.9)
        self.line(v,1,.66,[(39.1,70.9),(39.1,69.8),(40.75,69.8),(40.75,70.55),(40.4,70.9)])
        self.line(v,1,.32,[(40.4,70.9),(41.05,71.55),(45.45,71.55),(46,71),(46,69.8)])
        self.line('MAIN_3V3',1,.62,[(39.1,67.2),(40.75,67.2),(40.75,65.35),(41,65.1)])
        self.via('MAIN_3V3',39.1,66.1);self.via('MAIN_3V3',39.95,66.1)
        self.line('MAIN_3V3',1,.64,[(39.1,67.2),(39.1,66.1),(40.75,66.1)])
        self.done.update(['U2.5','C2.2','C3.2'])
        for y in (10.3,11.35):self.via(v,27.65,y)
        self.line(v,2,.65,[(27.65,10.3),(27.65,11.35)])
        self.line(v,1,.58,[(26.8,10.3),(28.55,10.3)])
        self.line(v,1,.48,[(27.65,10.3),(27.65,11.35),(30.45,11.35),(30.45,10.25),
                           (31.65,9.05),(31.65,5),(31.15,4.5)])
        self.line('HEAD_3V3',1,.55,[(26.8,7.7),(28.55,7.7)])
        # Stitch exposed GND under IMU to GND lead, escape outside paste.
        self.line('GND',1,.25,[(50.75,61.9),(50.75,63.15),(54,63.15)])
        self.done.add('U5.25')
        self.line('OSC_IN',1,.16,[(38.25,48.25),(37.45,48.25),(37.2,48),(37.2,44.2),
                                  (36.55,43.55),(35.9,43.55),(34.9,42.55)])
        self.done.add('U1.5')
        self.line('STATUS_N',1,.18,[(38.25,46.75),(39.55,46.75)])
        self.via('STATUS_N',39.55,46.75)
        self.done.add('U1.2')
        self.done.update(k for k,vv in self.pins.items() if vv[0]=='LOGIC_5V' and vv[2]<80)
        for x,y in [(39.2,43.6),(25.9,50.1),(22.95,50.1),(21.6,50.1)]:
            self.via(boot,x,y)

    def checks(self):
        geo=[v[3] for v in self.copper]
        ii,jj=STRtree(geo).query(geo,predicate='dwithin',distance=.3)
        errors=[]
        for i,j in zip(ii,jj):
            if j<=i:continue
            k,n,l,g=self.copper[i];t,m,r,f=self.copper[j]
            if l&r==0:continue
            d=g.distance(f)
            if (n!=m or not m) and d<.19999 or t==k=='via' and d<.05 or ('via' in (k,t) and ('.' in k or '.' in t) and d<.05):
                errors.append((k,n,t,m,round(d,4),[round(x,2) for x in f.bounds]))
        inner=board.buffer(-.5)
        for k,n,l,g in self.copper:
            if not inner.covers(g):errors.append(('edge',k,n))
            for x,y,r in (keepouts if l==1 else bottom_keepouts):
                if g.distance(Point(x,y))<r:errors.append(('post',k,n,x,y))
        print('geometric flags',len(errors),errors[:12])
        return errors

def paint(mat,g,num):
    x,y,r,b=g.bounds
    x,y=max(0,int(x*10)),max(0,int(y*10))
    r,b=min(W,int(r*10+1)),min(H,int(b*10+1))
    if r<=x or b<=y:return
    a=mat[y:b,x:r]
    sel=contains_xy(g,np.arange(x,r)[None,:]/10,np.arange(y,b)[:,None]/10)
    if a.dtype==np.int16:
        a[sel]=np.where((a[sel]==num)|(a[sel]==0),num,-1)
    else:a[sel]|=num

def masks(b,folder):
    m=np.zeros((7,H,W),dtype=np.int16)
    zone=np.zeros((H,W),dtype=np.uint8);cost=np.zeros((2,H,W),dtype=np.uint8)
    for i,a in enumerate(m):
        w=WIDTHS[i//2]
        safe=board.buffer(-.52-w/2)
        paint(a,box(-1,-1,91,169).difference(safe),-1)
        for x,y,r in (keepouts if i%2==0 and i<6 else bottom_keepouts):
            paint(a,Point(x,y).buffer(r+w/2+.02),-1)
        for y in (28.825,35.175):paint(a,Point(65,y).buffer(.51+.26+w/2),-1)
    for n,g in planes.items():paint(zone,g.buffer(-.55),plane_id[n])
    for kind,n,l,g in b.copper:
        for i,w in enumerate(WIDTHS):
            geom=g.buffer(.208+w/2,12)
            if i==3:
                paint(m[6],geom,b.ids.get(n,-1))
                if kind=='via' or '.' in kind:paint(m[6],g.buffer(.43 if kind!='via' else .48),-1)
            else:
                for f in range(2):
                    if l&(1<<f):paint(m[2*i+f],geom,b.ids.get(n,-1))
        if n.endswith('_SW'):
            paint(cost[1],g.buffer(1.2),25)
            paint(m[6],g.buffer(.65),-1)
    with (folder/'masks.bin').open('wb') as f:
        for a in (m,zone,cost):a.tofile(f)

def tasks(b):
    nodes=defaultdict(list)
    tasks=[]
    omit={'U20','Q20','D20','J20','C100','C101','U25','L5','U23.3','U23.4'}
    for p,lo,hi in [('U',26,29),('L',1,4),('F',1,4),('C',120,151),
                    ('R',120,131),('R',107,110),('C',109,113),('R',115,117)]:
        omit.update(p+str(i) for i in range(lo,hi+1))
    for key,(n,x,y,l) in b.pins.items():
        if n.startswith('SERVO_6V_'):continue  # hard-routed after the fuses
        if not n or key in omit or key.split('.')[0] in omit or key in b.done:continue
        pt=(round(x*10),round(y*10),l)
        if n in plane_id:
            if l==3 and planes[n].covers(Point(x,y)):continue
            priority=5 if key.startswith(('U1.','U5.')) else 14
            if y>80 and n=='MAIN_3V3':priority=29
            tasks.append((key,n,2 if l==3 else 1,pt,(0,0,0),plane_id[n],priority))
        else:nodes[n].append((key,pt))
    for i,(n,x,y,d,h) in enumerate(b.vias):
        if n in ('PWR_FAULT_N','BUCK_EN','STATUS_N') or (n=='LOGIC_5V' and y==94.5):
            nodes[n].append(('via'+str(i),(round(x*10),round(y*10),2)))
    for n,pins in nodes.items():
        linked=[pins.pop(0)]
        while pins:
            length,(k,p),(s,q)=min((math.dist(a[:2],c[:2])/10,(i,a),(j,c))
                      for i,a in linked for j,c in pins)
            width=2 if n=='XIAO_5V' else 1 if n in ('VDDA','LOGIC_5V','POWER_3V3') else 0
            pr=10+.5*length
            if n in ('OSC_IN','OSC_OUT','IMU_CPOUT','IMU_REGOUT','VDDA'):pr=1
            if n in ('SWDIO','SWCLK','MAIN_I2C_SCL','MAIN_I2C_SDA'):pr=17
            if n in ('VBAT_SENSE','CURRENT_SENSE'):pr=25
            if n in ('FB_ADC','VBAT_ADC','CURRENT_ADC'):pr=8
            tasks.append((k+'-'+s,n,width,p,q,0,pr))
            pins.remove((s,q));linked.append((s,q))
    return tasks

def solve(b,folder,jobs,max_passes=16):
    exe=folder/'signals.exe'
    subprocess.run([os.environ.get('CSC',r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'),
                    '/nologo','/optimize+','/out:'+str(exe),str(ROOT/'signals.cs')],check=True)
    priority={j[0]:j[-1] for j in jobs}
    old=ROOT/'signal-paths.json'
    # Reuse only paths whose endpoints and plane assignment are unchanged.
    if old.exists():
        for i,(j,line) in enumerate(json.loads(old.read_bytes())):
            if j[0] in priority:priority[j[0]]=i/10.
    cache={}
    if old.exists():
        for j,line in json.loads(old.read_text()):
            cache[json.dumps(j[:6])]=line
    best=len(jobs)
    for cycle in range(max_passes):
        jobs=sorted(jobs,key=lambda j:(priority[j[0]],j[0]))
        rows=[]
        for key,n,w,p,q,plane,pr in jobs:
            bot=10 if n in ('OSC_IN','OSC_OUT','IMU_CPOUT','IMU_REGOUT') else int(n in
                   ('SWDIO','SWCLK','MAIN_I2C_SCL','MAIN_I2C_SDA','HEAD_SDA','HEAD_SCL','VDDA'))
            rows.append(' '.join(map(str,[b.ids[n],w,*p,*q,plane,bot])))
        rows=[row+'|'+cache.get(json.dumps(j[:6]),'-') for j,row in zip(jobs,rows)]
        (folder/'jobs.txt').write_text('\n'.join(rows))
        subprocess.run([str(exe)],cwd=folder,check=True)
        paths=(folder/'result.txt').read_text().splitlines()
        cache={json.dumps(j[:6]):s for j,s in zip(jobs,paths)}
        failures=[j for j,line in zip(jobs,paths) if line=='-']
        print(cycle,'unrouted',len(failures),[f[0]+':'+f[1] for f in failures][:18],flush=True)
        if len(failures)<best:
            best=len(failures)
            (folder/'solution.json').write_text(json.dumps(list(zip(jobs,paths))))
        if not failures:break
        for j in failures:
            priority[j[0]]=max(1.1,priority[j[0]]*.79)
    return best

def traces(b,folder):
    for (key,n,wi,s,t,plane,pr),line in json.loads((folder/'solution.json').read_text()):
        if line=='-':continue
        idx,*path=map(int,line.split())
        pts=[]
        for k in path:
            l=1+k//(H*W)
            x=(k%W)/10;y=((k//W)%H)/10
            if pts and l!=old:
                if len(pts)>1:b.line(n,old,WIDTHS[idx],pts)
                b.via(n,x,y)
                pts=[]
            old=l;pts.append((x,y))
        if len(pts)>1:b.line(n,l,WIDTHS[idx],pts)
        if plane:b.via(n,x,y)

def run(folder,reuse=False):
    folder.mkdir(parents=True,exist_ok=True)
    b=Board();b.fixed();b.checks()
    jobs=tasks(b)
    print('jobs',len(jobs),'fixed',len(b.vias),'vias',flush=True)
    if reuse:
        (folder/'solution.json').write_bytes((ROOT/'signal-paths.json').read_bytes())
    else:
        masks(b,folder)
        if solve(b,folder,jobs):raise ValueError('Open nets')
    paths=json.loads((folder/'solution.json').read_bytes())
    if sorted(json.dumps(t[:6]) for t in jobs)!=sorted(json.dumps(j[:6]) for j,s in paths if s!='-'):
        raise ValueError('Changed endpoints or missing paths')
    traces(b,folder)
    if b.checks():raise ValueError('Geometry check failed')
    print('vias',len(b.vias),'tracks',sum(len(pts)-1 for n,l,w,pts in b.lines),'fills',len(b.fills))
    return b

def export(b,folder,source=ROOT):
    base=folder/'RobotDog_Main'
    import shutil
    shutil.copytree(source/'RobotDog_Main',base)
    f=base/'pcb/PCB1.epcb2'
    docs=read(f);d=docs[-1]
    copper=('LINE','VIA','POUR','POURED','FILL')
    if source==ROOT:
        # In the work copy only, replace the routed copper. Keep all silkscreen and holes.
        d[:]=[(h,e) for h,e in d if h['type'] not in copper]
    elif any(collect(d,k) for k in copper):
        raise ValueError('Expected an unrouted synchronized placement')
    for h,v in collect(d,'RULE'):
        if any(name in h['id'] for name in ['"COPPER"','"PLANE"']):
            for key,q in v['ruleContext'].items():
                if key in ('sglPad','mulPad'):
                    for setting in q['content']:setting['connType']='DIRECT'
    def mil(x):return round(x/MM,5)
    def poly(points):
        pts=list(points)
        if pts[-1]!=pts[0]:pts.append(pts[0])
        numbers=[a for x,y in pts for a in (mil(x),mil(-y))]
        return [numbers[:2]+['L']+numbers[2:]]
    def emit(kind,n,**obj):
        d.append(rec(kind,uid('trace-'+str(len(d))),dict(partitionId='',groupId=0,netName=n,locked=False,**obj)))
    seen=set()
    for n,l,w,pts in b.lines:
        for (x,y),(a,c) in zip(pts,pts[1:]):
            sig=(n,l,w,tuple(sorted([(x,y),(a,c)])))
            if sig in seen or math.hypot(x-a,y-c)<1e-4:continue
            seen.add(sig)
            emit('LINE',n,layerId=l,width=mil(w),startX=mil(x),startY=mil(-y),endX=mil(a),endY=mil(-c),zIndex=-1)
    for n,x,y,dia,hole in b.vias:
        emit('VIA',n,ruleName='',centerX=mil(x),centerY=mil(-y),holeDiameter=mil(hole),
             viaDiameter=mil(dia),viaType='NORMAL',topSolderExpansion=None,bottomSolderExpansion=None,
             unusedInnerLayers=[],propagationDelay=0)
    for n,l,pts in b.fills:
        emit('FILL',n,layerId=l,width=.2,fillStyle='SOLID',path=poly(pts),zIndex=-1,
             isBridgingCopper=False,networkList=[],refs=[])
    rear=Polygon([(.6,104.1),(89.4,104.1),(89.4,153.5),(80.1,153.5),(80.1,167.4),
                  (9.9,167.4),(9.9,153.5),(.6,153.5)])
    pours=[(n,15 if n=='GND' else 16,board.buffer(-.56).intersection(g)) for n,g in planes.items()]
    pours.extend([('GND',l,rear) for l in (1,2)])
    for i,(n,l,g) in enumerate(pours):
        emit('POUR',n,layerId=l,width=.2,name=n+'_'+str(l),order=i,path=poly(g.simplify(.008).exterior.coords),
             pourType=dict(pourType='SOLID',fineness=8),keepIsland=False,zIndex=-1)
    update(d);tick(d);write(f,docs)
    proj=base/'RobotDog_Main.eprj3'
    meta=json.loads(proj.read_text(encoding='utf8'))
    meta['profile']['pcbs'][docid(d)].update(version=str(stamp),updateTime=stamp)
    proj.write_bytes(json.dumps(meta,ensure_ascii=False,indent=2).encode())

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target',help='new directory under pcb/automation')
    parser.add_argument('placement',nargs='?',help='optional placement directory under pcb/automation')
    parser.add_argument('--reroute',action='store_true',help='solve signal routes again')
    args=parser.parse_args()
    source=ROOT
    if args.placement:
        source=ROOT/'automation'/args.placement
        if source.resolve().parent!=(ROOT/'automation').resolve():
            raise ValueError('Invalid placement directory')
    dest=ROOT/'automation'/args.target
    if dest.resolve().parent!=(ROOT/'automation').resolve() or dest.exists():
        raise ValueError('Use a new work folder under pcb/automation')
    b=run(dest,not args.reroute)
    export(b,dest,source)
