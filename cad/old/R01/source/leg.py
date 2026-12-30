"""R01 · three direct-drive modules. Each swivel has one horn and one coaxial idler."""
from cad import *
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
    def h(self,h):return h-18.55 if self.roll else -50-h
    def xyz(self,s,t,h):return pos(self.ax,self.h(h),self.p(s,t))
    def box(self,s,t,ds,dt,r=0):return rect(self.p(s,t),ds if self.roll else dt,dt if self.roll else ds,r)
    def poly(self,ps):return [self.p(*p) for p in ps]
    def ears(self):return [self.p(10.45+i*24.6,j*5) for i in (-1,1) for j in (-1,1)]
R=Axis('R','벌림','Base','Hip',0,0)
H=Axis('H','허벅지','Hip','Thigh',0,0)
K=Axis('K','무릎','Thigh','Shin',-33,-114)
F=(28,-202)
FACE=46.1
MOTOR=28
DIAM=16.08
SIDE=27.55
ARMBASE=-9
def back(a):return -9 if a==K else -8.5
def anchors(a):
    if a.roll:return [(-64,-5),(-64,15)]
    if a==H:return [K.p(52,j*10.5) for j in (-1,1)]
    return [shift(F,x,16) for x in (-10.5,10.5)]
def ends(a):return ['D','S']
def footkey(a,d,i):return a.id+d+str(i+1)
def gripkey(a,i):return a.id+'Ear'+str(i+1)
def seatkey(a):return a.id+'Axle'
def hornkey(a,i):return a.id+'Disc'+str(i+1)
baseids={'R':'P01_Dock','H':'P02_Hip','K':'P03_Knee'}
armids={'R':('P04_RollDrive','P05_RollSupport'),'H':('P06_ThighDrive','P07_ThighSupport'),'K':('P08_ShinDrive','P09_ShinSupport')}
def grip(n):return n.split('_')[0]
class Machine(CAD):
    def housing(self,a):
        self.stage={'R':1,'H':3,'K':6}[a.id]
        self.group=a.parent
        n=baseids[a.id];s=a.sign;ax=a.ax;p=a.p;h=a.h;box=a.box
        self.plan(n,a.name+'축 모터 하우징',C,ax,s,self.axisex(ax,-36*s))
        lower=back(a)
        self.shape(n,ax,h(lower),h(.0),box(10.45,0,64,30,5))
        for i in [-1,1]:
            # Load ribs, continuous side rails and tall ear towers.
            u=10.45+i*26.35
            self.shape(n,ax,h(-.7),h(28),box(u,0,11.3,29.8,2.4),mode='join')
            self.shape(n,ax,h(-.5),h(10.8),box(10.45,12.83*i,50.3,4.46,1.4),mode='join')
        # Reinforcement enters the central back web. Keep the cup above the print datum.
        self.shape(n,ax,h(-.65),h(.6),box(10.45,0,42.8,23.4,3.4),mode='join')
        self.shape(n,ax,h(.85),h(29),box(-16.2,0,12.6,2.2),mode='cut')
        self.cyl(n,ax,h(lower-1),h(2),p(22.2,0),5,'cut')
        self.hs(n,seatkey(a),ax,p(0,0),h(lower),s)
        for i,q in enumerate(a.ears()):self.hs(n,gripkey(a,i),ax,q,h(28),-s)
        if a==R:
            self.shape(n,'Y',40.7,50.7,rect((-9,0),31,83,6),mode='join')
            for j in (-1,1):
                self.cyl(n,'Y',39,52,(-9,32*j),3.4,'cut')
                self.shape(n,'X',-23.8,-15.5,[(13,j*13),(43,j*13),(43,j*34)],mode='join')
        if a==H:
            # The two transverse saddles run from the floor of the cartridge up to the fork seats.
            for j,k in [(1,'D'),(-1,'S')]:
                self.shape(n,'X',j*13.2,j*SIDE,rect((-58.5,5),27.4,33.4,5.1),mode='join')
                for i,q in enumerate(anchors(R)):self.hs(n,footkey(R,k,i),'X',q,j*SIDE,-j)
                self.shape(n,'Z',-13,24,rect((20.35*j,-55.6),4.4,9,1.95),mode='cut')
        if a==K:
            self.shape(n,ax,h(-9),h(46.1),box(51,0,19.1,35.2,3.6),mode='join')
            for i,q in enumerate(anchors(H)):
                self.hs(n,footkey(H,'D',i),ax,q,h(46.1),1)
                self.hs(n,footkey(H,'S',i),ax,q,h(-9),-1)
            self.shape(n,'X',a.cx-20,a.cx+20,rect((h(15),a.cz+52),29,9,3.6),mode='cut')
    def servo(self,a):
        self.stage={'R':2,'H':4,'K':7}[a.id];self.group=a.parent
        g=a.id;ax=a.ax;h=a.h;p=a.p;s=a.sign;end=p(0,0)
        exp=self.axisex(ax,38*s)
        def case(part,label,color=BK):
            key=g+'_'+part;self.register(key,a.name+' '+label,color,'servo',exp);return key
        n=case('Servo','MG996R')
        self.shape(n,ax,h(1.2),h(38.2),a.box(10.45,0,40.9,20,1.45))
        self.rim(n,ax,h(38.2),a.p(10.45,10),.72)
        self.rim(n,ax,h(1.2),a.p(10.45,10),.62)
        for i,j in enumerate([-1,1]):
            name=case('Ear'+str(i+1),'장착 귀',C)
            self.shape(name,ax,h(28),h(30.6),a.box(10.45+j*23.725,0,6.55,20,.9),
                       *[ring(v,1.74) for v in a.ears()[i*2:i*2+2]])
        for i,q in enumerate(a.ears()):self.screw(gripkey(a,i),a.name+' 서보 귀',ax,q,h(30.6),-s,8)
        self.sleeve(case('Gear','출력 보스',C),ax,h(38.2),h(41.1),end,7.7,1.54)
        self.group=a.child
        def piece(part,label,color,kind='horn'):
            key=g+'_'+part;self.register(key,a.name+' '+label,color,kind,self.axisex(ax,s*50));return key
        self.sleeve(piece('Spline','25T 축',AU),ax,h(41.1),h(43.6),end,2.74,1.52)
        self.sleeve(piece('Neck','혼 목',AL),ax,h(41.6),h(43.6),end,4.7,2.75)
        self.shape(piece('Horn','25T 금속 혼',MET),ax,h(43.6),h(FACE),ring(end,10),ring(end,1.53),*[ring(q,1.51) for q in plus(end)])
        n=piece('OEM','동봉 중앙 나사',AL)
        self.cyl(n,ax,h(FACE),h(48.7),end,3.35)
        self.rim(n,ax,h(48.7),shift(end,3.35),.42)
        self.cyl(n,ax,h(39.4),h(46.35),end,1.47,'join')
        self.shape(n,ax,h(47.45),h(49.4),[shift(end,*v) for v in
           [(-.5,-2.2),(.5,-2.2),(.5,-.5),(2.2,-.5),(2.2,.5),(.5,.5),(.5,2.2),(-.5,2.2),(-.5,.5),(-2.2,.5),(-2.2,-.5),(-.5,-.5)]],mode='cut')

    def arm(self,a,drive):
        self.group=a.child;self.stage={'R':5,'H':8,'K':10}[a.id]
        ax=a.ax;h=a.h;sgn=a.sign*(1 if drive else -1)
        n=armids[a.id][0 if drive else 1];key='D' if drive else 'S'
        start=a.p(0,0);q0,q1=anchors(a);end=tuple((x+y)/2 for x,y in zip(q0,q1))
        dx,dy=vec(start,end);l=hypot(dx,dy)
        def u(x,y):return shift(start,(dx*x-dy*y)/l,(dy*x+dx*y)/l)
        def line(pts):return [u(*q) for q in pts]
        ht=FACE if drive else back(a)-.5
        k=lambda off:h(ht+(1 if drive else -1)*off)
        self.plan(n,a.name+(' 구동 암' if drive else ' 지지 암'),IV if drive else C,ax,sgn,self.axisex(ax,sgn*43))
        # Cup, flared mounting cleat, swept web, aerofoil ridge.
        self.shape(n,ax,k(0),k(6),ring(start,15.5))
        edge=[(4,-12),(23,-14.6),(l-13,-10.8),(l+1,-7),(l+1,7),(l-12,11.3),(25,14.5),(4,11.5)]
        self.shape(n,ax,k(0),k(6),line(edge),mode='join')
        self.shape(n,ax,k(0),k(6),arcslot(q0,q1,16),mode='join')
        if drive:
            # Central boss is stepped down for a two-millimetre locator ring.
            self.cyl(n,ax,k(4),k(7),start,13.85,'cut')
            self.cyl(n,ax,k(-1),k(8),start,4.20,'cut')
            for pt in plus(start):self.cyl(n,ax,k(-1),k(8),pt,1.75,'cut')
            ridge=line([(14.9,-6.8),(24,-12.5),(l-18,-9.2),(l-11,-4),(l-13,5.3),(l-26,10.2),(25,12.5),(16,7.4)])
            self.shape(n,ax,k(5.75),k(12.8),ridge,mode='join')
            self.bevel(n,ax,k(12.8),ridge,4.3)
            for j in range(2 if a==R else 3):
                t=22.8+(l-49)*j/(1 if a==R else 2)
                self.shape(n,ax,k(-1),k(14),arcslot(u(t,-5.3),u(t+5.4,5.1),3.6),mode='cut')
            rim='P'+{'R':'10','H':'11','K':'12'}[a.id]+'_'+a.id+'Ring'
            self.plan(rim,a.name+' 혼 클램프 링',O,ax,sgn,self.axisex(ax,sgn*65))
            self.shape(rim,ax,k(4),k(6),ring(start,13.53),ring(start,4.2),*[ring(q,1.75) for q in plus(start)])
            self.rim(rim,ax,k(6),shift(start,13.53),.7)
            for i,pt in enumerate(plus(start)):
                self.screw(hornkey(a,i),a.name+' 금속 혼',ax,pt,k(6),-sgn,8,False,a.id+'_Horn')
        else:
            self.cyl(n,ax,k(-1),k(7),start,6.5,'cut')
            self.cyl(n,ax,k(1),k(7),start,DIAM/2,'cut')
            self.shape(n,ax,k(-1),k(7),arcslot(u(22,0),u(l-18,0),9),mode='cut')
            for i in [-1,1]:
                self.shape(n,ax,k(5.5),k(10.2),arcslot(u(12,i*8.1),u(l-(20 if a==K else 12),i*7.05),4.8),mode='join')
            if a==R:
                # Sweep clearance for P07 at positive hip pitch.
                self.shape(n,ax,k(-1),k(11),arcslot((-43,-16),(-28,-16),20),mode='cut')
            self.tube(a.id+'_Outer','625ZZ 외륜 · '+a.name,'bearing',AL,ax,start,k(6),k(1),8,3.86,self.axisex(ax,sgn*55))
            self.group=a.parent
            self.tube(a.id+'_Inner','625ZZ 내륜 · '+a.name,'bearing',MET,ax,start,k(6),k(1),3.78,2.5,self.axisex(ax,sgn*55))
            self.tube(a.id+'_Sleeve','금속 슬리브 Ø4.98 × 4.9','bearing',AU,ax,start,k(5.95),k(1.05),2.49,1.58,self.axisex(ax,sgn*63))
            self.tube(a.id+'_Spacer','내륜 스페이서 1.5','bearing',AU,ax,start,k(1),h(back(a)),3,1.6,self.axisex(ax,sgn*32))
            self.screw(seatkey(a),a.name+' 베어링 축',ax,start,k(6),a.sign,12)
            self.group=a.child
        for i,q in enumerate(anchors(a)):
            self.cyl(n,ax,k(-1),k(7),q,1.78,'cut')
            self.screw(footkey(a,key,i),a.name+' 암 고정',ax,q,k(6),-sgn,12)
    def paw(self):
        self.group='Shin';self.stage=9
        n='P13_Paw'
        self.plan(n,'곡면 발목 블록',O,'Z',1,(0,0,-31))
        x,z=F;mid=-68.55
        shape=[(x-20,z),(x+20,z),(x+20,z+9),(x+17.5,z+20),(x+10,z+25),
                (x-11,z+25),(x-18.5,z+19),(x-20,z+7)]
        self.shape(n,'Y',-96.1,-40.5,shape)
        self.shape(n,'Z',z+3.2,z+27,rect((x,mid),28,32.5,5.5),mode='cut')
        for i,q in enumerate(anchors(K)):
            self.hs(n,footkey(K,'D',i),'Y',q,-96.1,1)
            self.hs(n,footkey(K,'S',i),'Y',q,-40.5,-1)
        self.register('Grip','점착 고무 패드 40 × 55 × 2',RUB,'other',(0,0,-50))
        self.shape('Grip','Z',z-2,z,rect((x,mid),40,55,3.2))
    def frame(self):
        for a in [R,H,K]:self.housing(a);self.servo(a)
        self.paw()
        for a in [R,H,K]:
            self.arm(a,True);self.arm(a,False)
    def assembly(self):
        self.frame();self.cables();self.finish()
        for a,tag,lim in [(R,'HAA',[-6,6]),(H,'HFE',[-8,13]),(K,'KFE',[-27,8])]:
            pin=dict(point=a.xyz(0,0,0),z=unit(a.ax,1))
            self.c('joint.create',name=tag,type='revolute',flip=True,limits=[lim],
                a=dict(occurrence=a.parent,**pin),b=dict(occurrence=a.child,**pin))
        self.c('motion.study',name='Lift',steps=32,keys=[dict(joint=n,points=[[i*4,r[j]] for i,r in enumerate(TRACK)]) for j,n in enumerate(('HAA','HFE','KFE'))])
        return self
    def cables(self):
        for a in [R,H,K]:
            self.group=a.parent;self.stage={R:2,H:4,K:7}[a]
            # Nominal flat cable bends, loose leads and board ends reserved off the mechanism.
            # Two quarter turns, centre-line radii 7.4, 8 mm.
            def arc(c,r,l,h):return [(c[0]+r*cos(radians(l+(h-l)*i/6)),c[1]+r*sin(radians(l+(h-l)*i/6))) for i in range(7)]
            def wall(e):
                b=[(-10,e)]+arc((-22.1,7.4),7.4-e,-90,-180)
                if a.roll:return b+[(-29.5+e,31)]
                return b+arc((-21.5,12.35),8-e,180,90)+[(26,20.35-e)]
            ribbon=a.poly(wall(.85)+wall(-.85)[::-1])
            h=a.h
            ex=(12,7,25);n=a.id+'_Lead'
            self.register(n,a.name+' 케이블 통과 영역','#d87536','wire',ex)
            self.shape(n,a.ax,h(4.1),h(9.1),ribbon)
            n=a.id+'_Plug'
            self.register(n,a.name+' 커넥터 통과 영역',BK,'wire',ex)
            profile=a.box(-29.5,38,3,14,.6) if a.roll else a.box(33,20.35,14,3,.6)
            self.shape(n,a.ax,h(2.6),h(10.6),profile)

TRACK=[(0,0,0),(0,2,-6),(-1,5,-12),(-2,8,-18),(-3,10,-22),(-2,6,-17),(-1,2,-11),(0,0,-5),(0,0,0)]


