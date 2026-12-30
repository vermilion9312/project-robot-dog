"""SolidCraft generator. All coordinates in world mm. No legacy geometry inputs."""
from __future__ import annotations
import math, json, subprocess, sys, time, os
from collections import defaultdict,Counter
from pathlib import Path
from math import sin,cos,pi,hypot,radians,sqrt
D=Path(__file__).resolve().parents[1]
OUT=D/'evidence';OUT.mkdir(exist_ok=True)
# Single common bottom face and inside seat for all 28 screws. Dimensions in mm.
BASE_DECK=-21.55
PAN_T=5.
PAN_D=8.2
PAN_DEPTH=2.60
PAN_SEAT=BASE_DECK-PAN_T+PAN_DEPTH
BUTTON_H=1.65
BUTTON_R=2.85
BUTTON_L=8
def dump(path,data):
    (D/path).write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf8')
def read(path):return json.loads((D/path).read_text('utf8'))
def sc(cmds,*options):
    a=subprocess.run(['solidcraft-cli','run','-','--validation','off','--param-check','strict','--results',*map(str,options)],input=json.dumps({'commands':cmds}),encoding='utf8',capture_output=True)
    if a.returncode:
        raise RuntimeError(a.stderr[:2000]+a.stderr[-300:]+' '+a.stdout[-640:])
    return json.loads(a.stdout)
def pos(axis,h,q):
    v=list(q);v.insert('XYZ'.index(axis),h);return v
def shift(q,x=0,y=0):return(q[0]+x,q[1]+y)
def hexagon(p,af,rot=0):return [shift(p,af/sqrt(3)*cos(rot+j*pi/3),af/sqrt(3)*sin(rot+j*pi/3)) for j in range(6)]
def plus(p,r=7):return [shift(p,x,y) for x,y in [(r,0),(0,r),(-r,0),(0,-r)]]
def norm(a):return math.sqrt(sum(x*x for x in a))
def vec(a,b):return [y-x for x,y in zip(a,b)]
def arcslot(a,b,width):return ('slot',a,b,width)
def rect(p,w,t,r=0):return ('rect',shift(p,-w/2,-t/2),shift(p,w/2,t/2),r)
def ring(p,r):return ('circle',p,r)
def unit(axis,s):
    v=[0,0,0];v['XYZ'.index(axis)]=s;return v
IV='#e7e8dc';C='#323c48';BK='#181e25';MET='#cfd9df';AL='#829498';AU='#eaa940';O='#ff6426';RUB='#26282d'
class CAD:
    def __init__(self):
        self.cmds=[];self.meta={};self.stage=1;self.group='Base';self.axes={};self.known={};self.seats=[];self.taps=[];self.lengths={};self.tapped={};self.bolts=[]
    def c(self,cmd,**kw): self.cmds.append(dict(command=cmd,params=kw))
    def register(self,n,name,color,category,ex,**kw):
        assert n not in self.meta,n
        self.meta[n]=dict(id=n,group=self.group,name=name,color=color,category=category,explode=ex,step=self.stage,**kw)
    def plan(self,n,label,col,axis,sgn,ex):
        self.register(n,label,col,'print',ex)
        self.axes[n]=(axis,sgn)
    def style(self,n,mode):
        f=n+'_'+str(len(self.cmds))
        if mode=='new':return dict(body_name=n,name=n,operation=mode)
        self.known.pop(n,None)
        return dict(targets=[n],name=f,operation=mode)
    def shape(self,n,axis,h1,h2,prof,*holes,mode='new'):
        xy=lambda p:[round(p[0],8),round(p[1]*(-1 if axis=='Y' else 1),8)]
        self.c('sketch.create',plane={'X':'YZ','Y':'XZ','Z':'XY'}[axis],name='S'+str(len(self.cmds))+'_'+n,offset=min(h1,h2))
        ids=Counter()
        for path in [prof,*holes]:
            if isinstance(path,list):
                self.c('sketch.line',points=[xy(t) for t in path],closed=True,infer=False);ids['l']+=len(path)
            elif path[0]=='circle':
                self.c('sketch.circle.center',center=xy(path[1]),radius=path[2],connect=False);ids['c']+=1
            elif path[0]=='rect':
                p,q,r=path[1:]
                self.c('sketch.rectangle.'+('rounded' if r else 'two_point'),p0=xy(p),p1=xy(q),connect=False,**({'radius':r} if r else {}))
                ids['l']+=5 if r else 4;ids['a']+=4 if r else 0
            elif path[0]=='slot':
                self.c('sketch.slot.center_to_center',p0=xy(path[1]),p1=xy(path[2]),width=path[3],connect=False)
                ids['l']+=3;ids['a']+=2
            else:raise ValueError(path)
        self.c('sketch.constraint.fix',entities=[k+str(i+1) for k,t in ids.items() for i in range(t)],fixed=True)
        self.c('sketch.finish')
        self.c('solid.extrude',distance=abs(h2-h1),**self.style(n,mode))
    def cyl(self,n,axis,a,b,p,r,op='new'):
        self.c('solid.cylinder',base=pos(axis,min(a,b),p),radius=r,height=abs(a-b),axis=axis,**self.style(n,op))
        if op=='new':self.known[n]=pi*r*r*abs(a-b)
    def sleeve(self,n,axis,a,b,p,r,ri):
        self.shape(n,axis,a,b,ring(p,r),ring(p,ri));self.known[n]=pi*(r*r-ri*ri)*abs(a-b)
    def rim(self,n,axis,h,pp,r):
        if isinstance(pp,tuple):pp=[pp]
        self.c('solid.chamfer',name=n+'_c'+str(len(self.cmds)),body=n,edges=[pos(axis,h,p) for p in pp],distance=r);self.known.pop(n,None)
    def bevel(self,n,axis,h,pp,r):
        self.rim(n,axis,h,[((a[0]+b[0])/2,(a[1]+b[1])/2) for a,b in zip(pp,pp[1:]+pp[:1])],r)
    def rod(self,n,a,b,r,mode='new'):
        v=vec(a,b);L=norm(v)
        self.c('solid.cylinder',base=a,radius=r,height=L,axis=[q/L for q in v],**self.style(n,mode))
    def tube(self,n,tag,category,color,axis,p,h,t,ro,ri,ex):
        self.register(n,tag,color,category,ex);self.sleeve(n,axis,h,t,p,ro,ri)
    def axisex(self,axis,d):return [a*d for a in unit(axis,1)]
    def insert_socket(self,n,key,ax,p,z,s,depth,through,pilots=False):
        """5 mm flush M3 brass. Installation master Ø4×6 and screw-tip relief.
        Assembly substitutes an envelope for the polymer displaced by the knurl.
        The length of the Ø3.7 rim is illustrative, pending hardware measurements.
        """
        assert depth>=6 and s in (1,-1)
        self.cyl(n,ax,z-.23*s,z+6.*s,p,2.,'cut')
        self.cyl(n,ax,z+5.75*s,z+(depth+(.25 if through else 0))*s,p,1.70,'cut')
        if pilots:return
        self.cyl(n,ax,z-.23*s,z+5.025*s,p,2.12,'cut')
        name='I_'+key
        self.register(name,'황동 인서트 M3×5×4.2 · '+key,AU,'insert',self.axisex(ax,-36*s),
                      g=.29,receiver=n,thread='M3',length=5,diameter=4.2)
        self.cyl(name,ax,z+.35*s,z+5*s,p,2.10)
        self.cyl(name,ax,z,z+.5*s,p,1.85,'join')
        self.cyl(name,ax,z-.2*s,z+5.2*s,p,1.52,'cut')
    def hs(self,n,key,axis,p,h,s):
        # Post-tap screw envelope in the assembly. Manufacturing masters use the actual tap drills.
        disc='Disc' in key
        depth,L,grip=(
          (9.90,8,2.1) if key.startswith('Mount') else
          (7.5,8,2.6) if 'Ear' in key else
          (8.74,20 if key[0]=='H' else 14,12.5 if key[0]=='H' else 6.) if disc else
          (7.65,14,7.) if key in ('RDPivot','RSPivot') else
          (8.35,16,9.2) if key.endswith('Pivot') else
          (7.5,20,14.) if key=='RTie' else
          (8.5,16,8.1) if key.endswith('Tie') else
          (7.45,14,6.05) if key=='RLever' else
          (10.,16,6.7) if key=='NAxle' else
          (12.,16,7) if key=='UAxle' else
          (9.6,16,7) if key=='AAxle' else
          (8.,14,7) if key.endswith('Axle') else
          (8,8,2.8) if key=='Toe' else
          (7.15,8,1.69 if key.startswith('Flank') else 2.15) if key.startswith(('Roof','Flank')) else
          (8.5,8,2.6))
        self.lengths[key]=L
        through=not key.startswith(('Roof','Flank','UAxle'))
        # RD1 is backed by an intersecting rib. Continue through the rib for tap runout.
        extra=4.0 if key=='RD1' else 0.
        insert=key.startswith('Mount')
        pilot=getattr(self,'pilots',False)
        if insert:
            self.insert_socket(n,key,axis,p,h,s,depth,through,pilot)
        else:
            self.cyl(n,axis,h-.44*s,h+(depth+extra+(.15 if through else 0))*s,p,1.25 if pilot else 1.52,'cut')
        self.tapped[key]=n
        self.taps.append(dict(key=key,part=n,p=pos(axis,h,p),s=unit(axis,s),length=L,grip=grip,depth=depth,through=through,
                       kind='insert' if insert else 'tap',metric='M3',drill=4.0 if insert else 2.5,cut_mm=depth+extra,
                       socket_depth=6.0 if insert else None,engagement=5. if insert else min(depth,L-grip)))
    def screw(self,key,label,axis,p,seat,s,L,washer=True,receiver=None):
        L=self.lengths.get(key,L)
        n='B_'+key
        base=seat-.5*s if washer else seat
        if washer:self.tube('W_'+key,'M3 평와셔 · '+label,'washer',AL,axis,p,seat,base,3.5,1.6,self.axisex(axis,-52*s))
        self.register(n,'M3×'+str(L)+' · '+label,MET,'bolt',self.axisex(axis,-77*s),length=L)
        top=base-3*s
        self.cyl(n,axis,base,top,p,2.75)
        self.rim(n,axis,top,shift(p,2.75),.3)
        self.cyl(n,axis,base-.3*s,base+L*s,p,1.49,'join')
        self.shape(n,axis,top-.3*s,top+1.48*s,hexagon(p,2.54,pi/6),mode='cut')
        self.bolts.append(dict(id=n,axis=unit(axis,s),top=pos(axis,top,p),length=L,receiver=receiver or self.tapped.get(key,key+'-external'),grip=None))
    def pan_screw(self,key,label,axis,p):
        self.button(key,label,axis,p,PAN_SEAT,1,BUTTON_L)
    def button(self,key,label,axis,p,seat,s,L,washer=True,receiver=None):
        # ISO 7380-1 max OD and head height, blended cap and 2 mm socket.
        L=self.lengths.get(key,L)
        n='B_'+key
        base=seat-(.50*s if washer else 0)
        top=base-BUTTON_H*s
        if washer:self.tube('W_'+key,'M3 평와셔 · '+label,'washer',AL,axis,p,seat,base,3.5,1.6,self.axisex(axis,-52*s))
        self.register(n,f'M3×{L} 둥근머리 · '+label,MET,'bolt',self.axisex(axis,-77*s),length=L)
        self.cyl(n,axis,base,top,p,BUTTON_R)
        self.c('solid.fillet',name='Button_'+n,body=n,edges=[pos(axis,top,shift(p,BUTTON_R))],radius=1.29)
        self.cyl(n,axis,base-.25*s,base+L*s,p,1.49,'join')
        self.shape(n,axis,top-.25*s,top+1.04*s,hexagon(p,2.04,pi/6),mode='cut')
        self.bolts.append(dict(id=n,axis=unit(axis,s),top=pos(axis,top,p),length=L,head_height=BUTTON_H,
                               head_type='ISO 7380-1',receiver=receiver or self.tapped.get(key,key+'-external'),grip=None))
    def finish(self):
        bygroup=defaultdict(list);bycolor=defaultdict(list)
        for n,m in self.meta.items():bygroup[m['group']].append(n);bycolor[m['color']].append(n)
        for col,ns in bycolor.items():
            self.c('appearance.assign',bodies=ns,color=col,pbr=dict(metallic=.72 if col in (AL,MET,AU) else .05,roughness=.29 if col in (AL,MET) else .44,dielectric_ior=1.5))
        for g,ns in bygroup.items():
            self.c('component.create',name=g,parent='root',activate=False)
            self.c('component.move_bodies',component=g,bodies=ns)
        self.c('occurrence.ground',occurrence='Base:1',grounded=True)

