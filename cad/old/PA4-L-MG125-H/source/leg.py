"""B05 actuated coupled rocker. Common servo envelopes match the fit gauges."""
from kin import *
from dataclasses import dataclass
@dataclass(frozen=True)
class Axis:
    id:str;name:str;parent:str;child:str;cx:float;cz:float
    @property
    def roll(self):return self.id=='R'
    @property
    def sign(self):return 1 if self.roll else -1
    @property
    def ax(self):return 'X' if self.roll else 'Y'
    def p(self,s,t):return (s,t) if self.roll else (self.cx+t,self.cz+s)
    def h(self,h):return h+7.45 if self.roll else -55.5-h
    def xyz(self,s,t,h):return pos(self.ax,self.h(h),self.p(s,t))
    def box(self,s,t,ds,dt,r=0):return rect(self.p(s,t),ds if self.roll else dt,dt if self.roll else ds,r)
    def poly(self,ps):return [self.p(*p) for p in ps]
    def ears(self):return [self.p(10.45+i*24.6,j*5) for i in (-1,1) for j in (-1,1)]

R=Axis('R','벌림','Base','Hip',0,0)
H=Axis('H','허벅지','Hip','Thigh',*H0)
K=Axis('K','크랭크','Hip','Crank',*K0)
FACE=46.1
BORE=16.08
C='#48484b'; O='#d71d23'
def gripkey(a,i):return a.id+'Ear'+str(i+1)
def hornkey(a,i):return a.id+'Disc'+str(i+1)
def lin(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))
def uframe(a,b):
    x,y=vec(a,b);l=hypot(x,y)
    return lambda s,t=0:shift(a,(s*x-t*y)/l,(s*y+t*x)/l)
def cubic(a,b,c,d,n=8):
    return [tuple(round((1-t)**3*i+3*t*(1-t)**2*j+3*(1-t)*t*t*k+t**3*h,6) for i,j,k,h in zip(a,b,c,d)) for t in [p/n for p in range(n+1)]]
def chain(*curves):
    l=[]
    for seq in curves:
        for p in seq:
            if not l or norm(vec(l[-1],p))>.0001:l.append(p)
    if norm(vec(l[-1],l[0]))<.0001:l.pop()
    return l
def arc(c,r,a,b,n=12):return [shift(c,r*cos(radians(a+(b-a)*i/n)),r*sin(radians(a+(b-a)*i/n))) for i in range(n+1)]
def spline(self,n,h,d,*loops,mode='new'):
    self.c('sketch.create',plane='XZ',name='L'+str(len(self.cmds))+'_'+n,offset=min(h,d))
    for pts in loops:self.c('sketch.spline.fit_point',points=[[x,-z] for x,z in pts],periodic=True)
    self.c('sketch.constraint.fix',entities=['s'+str(i+1) for i in range(len(loops))],fixed=True)
    self.c('sketch.finish')
    self.c('solid.extrude',distance=abs(d-h),**self.style(n,mode))
def roundEdge(self,n,h,p,r):
    self.c('solid.fillet',body=n,edges=[pos('Y',h,p)],radius=r)
    self.known.pop(n,None)
class Machine(CAD):
    def bearing(self,n,key,name,axis,p,face,s,station):
        # face is the fixed housing. moving arm starts 0.5 outward.
        def h(t):return face+s*t
        def ex(t):return self.axisex(axis,s*t)
        self.cyl(n,axis,h(-1),h(14),p,7.0,'cut')
        self.cyl(n,axis,h(1.5),h(14),p,BORE/2,'cut')
        self.tube(key+'_Outer',name+' 외륜','bearing',AL,axis,p,h(1.5),h(6.5),8,3.86,ex(40))
        moving=self.group;self.group=station
        self.tube(key+'_Inner',name+' 내륜','bearing',MET,axis,p,h(1.5),h(6.5),3.78,2.5,ex(40))
        self.tube(key+'_Sleeve',name+' 기성 부싱 d3 D5 L4','bearing',AU,axis,p,h(2),h(6),2.475,1.525,ex(46))
        for i in range(3):
            self.tube(key+'_Shim'+str(i+1),name+' 평와셔 Ø7 '+str(i+1)+'/3','washer',AL,axis,p,h(i*.5),h((i+1)*.5),3.5,1.6,ex(13+6*i))
        if key=='N':
            self.tube('W_NAxle','무릎 외측 심 Ø3×6×0.2','washer',AL,axis,p,h(6.5),h(6.7),3,1.5,ex(52))
            self.button('NAxle',name+' 피벗',axis,p,h(6.7),-s,12,False)
        else:self.button(key+'Axle',name+' 피벗',axis,p,h(6.5),-s,12)
        self.group=moving
