"""B04 actuated coupled rocker. Common servo envelopes match the fit gauges."""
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
class Machine(CAD):
    def servo(self,a):
        self.stage={'R':2,'H':4,'K':4}[a.id];self.group=a.parent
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

    # Cable routes in assembled position. The two leads share the rear exit above P10.
    def cables(self):
        a=R;self.group='Base';self.stage=2
        def corner(e):
            return [(-10,e)]+arc((-10.75,6.5),6.5-e,-90,-180,9)+[(-17.25+e,18)]
        self.register('R_Lead','벌림 케이블 통과 영역',BK,'wire',(12,7,25))
        self.shape('R_Lead','X',a.h(4.1),a.h(9.1),a.poly(corner(.85)+corner(-.85)[::-1]))
        self.register('R_Plug','벌림 커넥터 통과 영역',BK,'wire',(12,7,25))
        self.shape('R_Plug','X',a.h(2.6),a.h(10.6),a.box(-17.25,25,3,14,.6))
        self.stage=4;self.group='Hip'
        for a,sgn in [(H,1),(K,-1)]:
            ex=(0,22,20);x=a.cx+sgn*19.5
            def wall(e):
                path=[(-e,-10)]+arc((6.5,-10.75),6.5+e,180,270,9)
                path+=arc((13,-10.75),6.5+e,270,360,9)+[(19.5+e,21.8)]
                return [(a.cx+sgn*u,v) for u,v in path]
            self.register(a.id+'_Lead',a.name+' 내부 U자 경로',BK,'wire',ex)
            self.shape(a.id+'_Lead','Y',-64.6,-59.6,wall(.85)+wall(-.85)[::-1])
            self.register(a.id+'_Elbow',a.name+' 후방 출구',BK,'wire',ex)
            elbow=arc((-51.1,21.8),13.5,180,90,13)+arc((-51.1,21.8),8.5,90,180,13)
            self.shape(a.id+'_Elbow','X',x-.85,x+.85,elbow)
            self.register(a.id+'_Plug',a.name+' 안쪽 커넥터',BK,'wire',ex)
            self.shape(a.id+'_Plug','Y',-51.1,-37.1,rect((x,32.8),3,8,.55))
    def basket(self,a):
        self.stage=1 if a.roll else 3;self.group=a.parent
        ax=a.ax;h=a.h;box=a.box
        n='P01_Dock' if a.roll else 'P02_Cradle'
        if a.roll:
            self.plan(n,'벌림 서보 고정대',C,'X',1,(-45,8,0))
            self.shape(n,ax,h(-8.5),h(0),box(10.45,0,64,30,5))
            self.hs(n,'RAxle',ax,(0,0),h(-8.5),1)
        elif a==H:
            self.plan(n,'두 서보용 어깨 프레임',C,'Y',-1,(0,29,0))
            self.shape(n,ax,-47.5,-55.5,rect((21.5,10.45),73,64,5))
            # Lightening windows between servos and at the upper web.
            self.shape(n,ax,-46,-57,arcslot((21.5,-12),(21.5,30),8),mode='cut')
            for i,x in enumerate([15,37]):
                for j,z in enumerate([-10,10]):
                    self.hs(n,'Back'+str(i*2+j+1),'Y',(x,z),-47.5,-1)
            self.shape(n,ax,h(-.4),h(19),rect((21.5,10.45),15,63.9,3),mode='join')
            self.shape(n,ax,-51,-78,arcslot((21.5,-10),(21.5,29),7),mode='cut')
        for i in [-1,1]:
            u=10.45+i*26.35
            self.shape(n,ax,h(-.7),h(28),box(u,0,11.3,29.8,2.4),mode='join')
            self.shape(n,ax,h(-.5),h(10.8),box(10.45,12.83*i,50.3,4.46,1.4),mode='join')
        self.shape(n,ax,h(-.65),h(.6),box(10.45,0,42.8,23.4,3.4),mode='join')
        self.shape(n,ax,h(.85),h(11.15 if a.roll else 29),box(-16.2,0,12.6,2.2),mode='cut')
        self.cyl(n,ax,h(-10),h(2),a.p(22.2,0),5,'cut')
        for i,q in enumerate(a.ears()):self.hs(n,gripkey(a,i),ax,q,h(28),-a.sign)
        if a.roll:
            self.shape(n,'X',9.8,18.85,rect((-16.55,8.1),13.25,19,1),mode='cut')
            for j,(x,t) in enumerate([(4.2,-9),(4.2,9),(24.6,-9),(24.6,9)]):
                self.hs(n,'Foot'+str(j+1),'Y',(x,t),-21.55,1)
                self.screw('Foot'+str(j+1),'몸통과 벌림 베이스','Y',(x,t),-25.55,1,10)
        else:
            if a==K:
                # Accessible from below until the rear tray closes the cable run.
                self.shape(n,'Y',-57.75,-66.8,rect((21.5,-16.55),47,15.9,1.3),mode='cut')
                self.shape(n,'Y',-57.75,-66.8,rect((21.5,-5.8),11,24,2),mode='cut')
                self.shape(n,'Y',-46,-76,rect((21.5,27.3),11,22.6,2),mode='cut')
            # Rounded rails on the outboard cheeks house the wiring.
            x=55.8 if a==K else -12.8
            self.shape(n,ax,h(8),h(25),rect((x,10.5),4.2,52,1.8),mode='join')
            self.shape(n,'X',x-4,x+4,rect((-72,11),9.4,28,4.4),mode='cut')
            # Gap to the ear bolts. Insert enters from the red bridge.
            self.hs(n,'Roof'+a.id,'Z',(a.cx,-64),42.45,-1)
    def saddle(self):
        self.stage=3;self.group='Hip';n='P10_Saddle'
        self.plan(n,'벌림축 어깨 연결 블록',C,'Y',1,(0,16,0))
        self.shape(n,'Y',-47.5,-35.5,rect((26,0),55.1,36,5))
        self.shape(n,'Y',-50,-33,arcslot((26,-9),(26,9),9),mode='cut')
        for i,x in enumerate([15,37]):
            for j,z in enumerate([-10,10]):
                p=x,z
                self.cyl(n,'Y',-48,-35,p,1.75,'cut')
                self.cyl(n,'Y',-37.5,-35,p,4.3,'cut')
                self.screw('Back'+str(i*2+j+1),'어깨 연결 블록','Y',p,-37.5,-1,16)
        for side,x,d in [('D',53.55,-1),('S',-1.55,1)]:
            for j in [-1,1]:self.hs(n,'R'+side+str(1 if j<0 else 2),'X',(-41.5,j*10),x,d)
    def hornfit(self,n,a):
        ax=a.ax;h=a.h;p=a.p(0,0)
        if a!=R:self.cyl(n,ax,h(FACE+6),h(FACE+23),p,11.45,'cut')
        self.cyl(n,ax,h(FACE-1),h(FACE+10),p,4.2,'cut')
        for i,q in enumerate(plus(p)):
            self.cyl(n,ax,h(FACE-1),h(FACE+10),q,1.75,'cut')
            self.screw(hornkey(a,i),a.name+' 금속 혼',ax,q,h(FACE+6),-a.sign,8,False,a.id+'_Horn')
    def bearing(self,n,key,name,axis,p,face,s,station):
        # face is the fixed housing. moving arm starts 0.5 outward.
        def h(t):return face+s*t
        def ex(t):return self.axisex(axis,s*t)
        self.cyl(n,axis,h(-1),h(14),p,6.5,'cut')
        self.cyl(n,axis,h(1.5),h(14),p,BORE/2,'cut')
        self.tube(key+'_Outer',name+' 외륜','bearing',AL,axis,p,h(1.5),h(6.5),8,3.86,ex(40))
        moving=self.group;self.group=station
        self.tube(key+'_Inner',name+' 내륜','bearing',MET,axis,p,h(1.5),h(6.5),3.78,2.5,ex(40))
        self.tube(key+'_Sleeve',name+' 황동 슬리브','bearing',AU,axis,p,h(1.55),h(6.45),2.49,1.6,ex(46))
        self.tube(key+'_Spacer',name+' 내륜 칼라','bearing',AU,axis,p,h(0),h(1.5),3.5,1.6,ex(25))
        self.screw(key+'Axle',name+' 피벗',axis,p,h(6.5),-s,12)
        self.group=moving
    def rollarm(self,drive):
        self.stage=10;self.group='Hip'
        n='P03_Drive' if drive else 'P04_Idler'
        axis='X';face=53.55 if drive else -1.55;s=1 if drive else -1;tag='D' if drive else 'S'
        self.plan(n,'벌림축 '+('구동 브래킷' if drive else '지지 브래킷'),C,axis,s,(55*s,0,0))
        self.shape(n,axis,face,face+s*6,ring((0,0),15))
        self.shape(n,axis,face,face+s*6,[(-44,-16),(-32,-16),(2,-14),(2,14),(-32,16),(-44,16)],mode='join')
        self.shape(n,axis,face,face+s*6,arcslot((-41.5,-10),(-41.5,10),10.8),mode='join')
        for j in [-1,1]:
            self.shape(n,axis,face+s*5.7,face+s*9.4,arcslot((-15,8*j),(-32,10*j),4.6),mode='join')
            q=(-41.5,10*j)
            self.cyl(n,axis,face-s,face+7*s,q,1.76,'cut')
            self.screw('R'+tag+str(1 if j<0 else 2),'벌림 브래킷',axis,q,face+s*6,-s,12)
        self.shape(n,axis,face-s,face+10*s,arcslot((-19,0),(-37,0),9),mode='cut')
        if drive:self.hornfit(n,R)
        else:self.bearing(n,'R','벌림','X',(0,0),-1.05,-1,'Base')
    # P17 is the graphite bezel. P22 carries its two inserts and the bottom return.
    def roof(self):
        self.group='Hip';self.stage=5;n='P17_Cowl'
        self.plan(n,'어깨 외곽 가드',C,'Y',1,(0,-35,28))
        from shapely.geometry import Polygon
        def rounded(ps,r):return list(Polygon(ps).buffer(-r,quad_segs=4).buffer(r,quad_segs=4).exterior.coords)[:-1]
        outline=[(-69.75,42.8),(-66,46.45),(40,46.45),(55,44.5),(61,39),(69.75,15),(69.75,8),(64,-17),(59,-20.5),(44,-20.5),(28,-18),(-46,-18),(-55,-17),(-60,-9),(-69.75,25)]
        window=[(-63,32),(-61,36),(-55,39),(37,39),(48,36.5),(54,29),(54,0),(49,-9),(36,-12),(-39,-12),(-46,-7)]
        out=rounded(outline,4);inn=rounded(window,5)
        self.shape(n,'Y',-100.6,-96.6,out,inn)
        self.bevel(n,'Y',-100.6,out,1.35)
        self.bevel(n,'Y',-100.6,inn,1.15)
        for p,q,w in [((58.9,29),(64.4,12.2),4.6)]:
            self.shape(n,'Y',-102,-96,arcslot(p,q,w),mode='cut')
        self.cyl(n,'Y',-102,-96,K0,11.55,'cut')
        self.shape(n,'Z',42.45,46.45,rect((-8,-74.6),117,48.6,5),mode='join')
        for x in [-45,-22,21.5]:
            self.shape(n,'Z',41,48,arcslot((x-3,-61),(x+4,-84),13.5),mode='cut')
        for a in [H,K]:self.cyl(n,'Z',41,48,(a.cx,-64),1.75,'cut')
        # Two overhanging lips retain the upper liner edge. Slot width 2.65.
        for x in [-5,37]:
            self.shape(n,'X',x-6,x+6,rect((-92.65,41.8),2.6,4.6,.48),mode='join')
        pins=[('H',(-51,-10)),('K',(58.5,-13.25))]
        for tag,q in pins:self.cyl(n,'Y',-102,-96,q,1.75,'cut')
        n='P22_Liner'
        self.plan(n,'케이블 받침 일체형 검정 내피',BK,'Y',1,(0,-16,14))
        contour=rounded([(-65.5,33),(-64,37),(-59,41.85),(40,41.85),(51,38.5),(56,30),(56,2),(61,-4),(64,-13),(62,-18.5),(50,-19),(46,-17),(-48,-16.5),(-56,-15),(-57,-6),(-59,9)],3)
        self.shape(n,'Y',-96.6,-94.6,contour)
        # Closed bottom trough, printed on the outward face. Cable bend has 4.5 mm of free space below.
        self.shape(n,'Y',-96.6,-94.6,rect((21.5,-19.1),73,10.5,2),mode='join')
        self.shape(n,'Z',-24.35,-22.05,rect((21.5,-75.25),73,42.7,2.4),mode='join')
        for q in (H0,K0):self.cyl(n,'Y',-98,-94,q,11.55,'cut')
        # Recessed seams visually separate the two service panels from the actual servo cases.
        for i,(x,z,w,h) in enumerate([(-46,18.7,16.4,31.4),(-26.6,13.6,19.4,35.6),(20.8,22.9,16.4,29.7),(42.1,24,17.7,26.6)]):
            self.shape(n,'Y',-97.2,-95.8,rect((x,z),w,h,2.55),rect((x,z),w-2.6,h-2.6,1.25),mode='cut')
        for x in [-50.3,-41.6,-31.8,-21.4]:
            self.cyl(n,'Y',-97,-95.92,(x,36.8 if x<-35 else 34),1.45,'cut')
        for tag,q in pins:
            self.cyl(n,'Y',-95.6,-87.6,q,5.05,'join')
            self.hs(n,'Shield'+tag,'Y',q,-96.6,1)
            item='P23_RimH' if tag=='H' else 'P24_RimK'
            self.plan(item,'가드 빨간 컵 와셔 '+tag,O,'Y',-1,(0,-50,0))
            self.sleeve(item,'Y',-100.6,-104.2,q,5.04,1.75)
            self.rim(item,'Y',-104.2,shift(q,-5.04),.42)
            self.cyl(item,'Y',-102.6,-105,q,3.7,'cut')
            self.screw('Shield'+tag,'외곽 가드와 내피','Y',q,-102.6,1,12)
        n='P11_Bridge';self.plan(n,'트러스형 빨간 상부 브리지',O,'Z',1,(0,0,45))
        top=[(-63,-56),(44,-56),(49,-60),(49,-70),(31,-94),(-62,-94),(-65,-91),(-65,-62)]
        top=rounded(top,3)
        self.shape(n,'Z',46.45,50.45,top)
        self.bevel(n,'Z',50.45,top,1.1)
        for x in [-55,-26.5,10]:
            pts=[(x,-62),(x+22,-62),(x+15,-87),(x-3,-87)]
            self.shape(n,'Z',45,51,rounded(pts,2.5),mode='cut')
        for a in [H,K]:
            self.cyl(n,'Z',45,51,(a.cx,-64),1.75,'cut')
            self.screw('Roof'+a.id,'상부 브리지','Z',(a.cx,-64),50.45,-1,14)
    def thigh(self):
        self.group='Thigh';self.stage=6
        n='P14_Hub'
        self.plan(n,'아이보리 동축 저널',IV,'Y',-1,(0,-25,0))
        self.cyl(n,'Y',-101.6,-104.6,H0,18)
        self.cyl(n,'Y',-104,-113.6,H0,15,'join')
        for q in plus(H0):self.cyl(n,'Y',-101,-114,q,1.75,'cut')
        self.cyl(n,'Y',-101,-114,H0,4.2,'cut')
        n='P05_Thigh'
        self.plan(n,'물방울형 개방 허벅지',C,'Y',-1,(0,-49,0))
        u=uframe(H0,N);L=hypot(*N)
        out=chain(arc((0,0),16,90,270,18),
           cubic((0,-16),(32,-17),(86,-11.5),(L,-11.5),13),
           arc((L,0),11.5,-90,90,16),
           cubic((L,11.5),(84,11.5),(45,23),(18,18.5),13),
           cubic((18,18.5),(12,17.5),(7,16),(0,16),6))
        inner=chain(cubic((28,-8.3),(52,-9.2),(72,-7),(91,-5.3),11),
           cubic((91,-5.3),(103,-4.5),(103,4.7),(90,6.3),9),
           cubic((90,6.3),(70,9),(42,13.8),(28,11),11),
           cubic((28,11),(15,8.4),(15,-7.8),(28,-8.3),10))
        a=[u(*q) for q in out];b=[u(*q) for q in inner]
        self.shape(n,'Y',-113.6,-123.6,a,b)
        self.bevel(n,'Y',-123.6,a,2.25)
        self.bevel(n,'Y',-123.6,b,1.65)
        self.cyl(n,'Y',-119.6,-125,H0,11.45,'cut')
        self.cyl(n,'Y',-113,-125,H0,4.2,'cut')
        for i,q in enumerate(plus(H0)):
            self.cyl(n,'Y',-113,-125,q,1.75,'cut')
            self.screw(hornkey(H,i),'허벅지와 저널','Y',q,-119.6,1,20,False,'H_Horn')
        self.hs(n,'NAxle','Y',N,-123.6,1)
    def rocker(self):
        self.group='Crank';self.stage=6;n='P15_Crank'
        self.plan(n,'K 구동 크랭크',BK,'Y',-1,(28,-32,10))
        self.shape(n,'Y',-101.6,-113.1,ring(K0,13.7))
        self.shape(n,'Y',-101.6,-113.1,arcslot(K0,A,15),mode='join')
        self.hornfit(n,K)
        self.hs(n,'AAxle','Y',A,-113.1,1)
        self.group='Rocker';n='P07_Rocker'
        self.plan(n,'초승달형 동축 로커',O,'Y',-1,(-12,-37,20))
        out=chain(arc((0,0),21,155,380,34),
            cubic(arc(H0,21,380,380)[0],(23,15),(31,26),(21,33),9),
            cubic((21,33),(4,44),(-21,40),(-33,27),14),
            cubic((-33,27),(-40,19),(-34,9),(-26,10),8),
            cubic((-26,10),(-22,11),(-20,10),arc(H0,21,155,155)[0],5))
        self.shape(n,'Y',-105.1,-113.1,out,ring(H0,15.25))
        self.bevel(n,'Y',-113.1,out,1.5)
        recess=chain(cubic((-18,28),(-12,35),(3,36),(11,32),12),
                     cubic((11,32),(8,31),(7,28),(7,25),6),
                     cubic((7,25),(1,26),(-8,26),(-16,22),10),
                     cubic((-16,22),(-16,24),(-17,26),(-18,28),5))
        self.shape(n,'Y',-111.7,-115,recess,mode='cut')
        self.cyl(n,'Y',-112,-132.1,P,9.6,'join')
        self.rim(n,'Y',-132.1,shift(P,-9.6),1.4)
        self.hs(n,'UAxle','Y',P,-132.1,1);self.hs(n,'BAxle','Y',B,-113.1,1)
        self.group='Coupler';self.stage=7;n='P16_Coupler'
        self.plan(n,'검은 연결 링크',BK,'Y',-1,(23,-65,19))
        self.shape(n,'Y',-113.6,-118.6,arcslot(A,B,15))
        self.rim(n,'Y',-118.6,shift(A,7.5),.75)
        self.shape(n,'Y',-117.7,-120,arcslot(lin(A,B,.38),lin(A,B,.62),6),mode='cut')
        for q,key,station in [(A,'A','Crank'),(B,'B','Rocker')]:
            self.group='Coupler'
            self.cyl(n,'Y',-113,-119,q,4.15,'cut')
            self.cyl(n,'Y',-114.6,-119,q,5.04,'cut')
            self.tube(key+'_Outer','623ZZ 외륜','bearing',AL,'Y',q,-114.6,-118.6,5,2.35,(0,-70,0))
            self.group=station
            self.tube(key+'_Inner','623ZZ 내륜','bearing',MET,'Y',q,-114.6,-118.6,2.27,1.5,(0,-70,0))
            for i,x in enumerate([-113.1,-118.6]):
                self.tube(key+'_Mini'+str(i+1),'소형 황동 칼라','bearing',AU,'Y',q,x,x-1.5,2.1,1.6,(0,-60-20*i,0))
            self.screw(key+'Axle','짧은 링크 축','Y',q,-120.1,1,12,False)
    def blade(self):
        self.group='Shin';self.stage=7;n='P06_Shin'
        self.plan(n,'곡선 종아리와 발판',C,'Y',-1,(0,-54,-24))
        tip=(50,-155);phi=degrees(atan2(5,12))
        blade=chain(cubic((-62,-86),(-46,-80),(-47,-94),(-33,-99),11),
           cubic((-33,-99),(-8,-108),(43,-110),(62,-150),18),
           [(62,-150),(38,-160)],
           cubic((38,-160),(22,-127),(-28,-120),(-55,-113),16),
           cubic((-55,-113),(-74,-109),(-77,-91),(-62,-86),12))
        self.shape(n,'Y',-124.1,-132.1,blade)
        self.bevel(n,'Y',-132.1,blade,1.45)
        self.cyl(n,'Y',-124.1,-132.1,N,14.65,'join')
        self.shape(n,'Y',-124.1,-132.1,arcslot(N,Q,20),mode='join')
        self.hs(n,'LAxle','Y',Q,-132.1,1)
        self.cyl(n,'Y',-130.1,-133,N,12.45,'cut')
        self.shape(n,'Y',-130.1,-133,arcslot(N,Q,16.8),mode='cut')
        self.bearing(n,'N','무릎','Y',N,-123.6,-1,'Thigh')
        # Restore the raised land at Q so the collar sits at the same plane as U.
        # A dedicated clearance annulus in the bonded bezel fits around it.
        self.shape(n,'Y',-129.8,-132.1,ring(Q,5),ring(Q,2),mode='join')
        stripe=chain(cubic((-39,-104),(-18,-111),(30,-117),(47,-144),19),
            cubic((47,-144),(50,-149),(42,-151),(40,-148),7),
            cubic((40,-148),(20,-122),(-15,-119),(-41,-110),18),
            cubic((-41,-110),(-45,-109),(-44,-102),(-39,-104),7))
        from shapely.geometry import Polygon
        groove=list(Polygon(stripe).buffer(.32,join_style='mitre').exterior.coords)[:-1]
        self.shape(n,'Y',-130.7,-133,groove,mode='cut')
        self.stage=8
        b='P12_Bezel'
        self.plan(b,'무릎과 레버의 빨간 베젤',O,'Y',-1,(-15,-68,-20))
        self.cyl(b,'Y',-130.3,-132.3,N,12.14)
        self.shape(b,'Y',-130.3,-132.3,arcslot(N,Q,16.16),mode='join')
        self.cyl(b,'Y',-130,-133,N,8.6,'cut')
        self.cyl(b,'Y',-130,-133,Q,5.35,'cut')
        self.plan('P13_Inlay','종아리 빨간 인레이',O,'Y',-1,(8,-68,-16))
        self.shape('P13_Inlay','Y',-130.9,-132.3,stripe)
        # Toe strap integrated in TPU, through screw into the blade.
        ex=[12/13,5/13];up=[-5/13,12/13]
        def plane(d,k):return tuple(tip[i]+ex[i]*d+up[i]*k for i in range(2))
        bolt=plane(5.1,5.8)
        self.hs(n,'Toe','Y',bolt,-132.1,1)
        shoe='P19_Sole'
        self.plan(shoe,'둥근 탄성 패드와 고정 탭',RUB,'Y',1,(0,0,-30))
        foot=arc(tip,13,phi-180,phi,28)
        self.shape(shoe,'Y',-124.1,-138.1,foot)
        self.bevel(shoe,'Y',-124.1,foot,.6)
        self.shape(shoe,'Y',-132.4,-138.1,arcslot(plane(5.1,-2.8),bolt,10.4),mode='join')
        self.cyl(shoe,'Y',-131,-139,bolt,1.77,'cut')
        self.screw('Toe','발 패드 탭','Y',bolt,-138.1,1,12)
    def caps(self):
        # Removable friction shims/tape in the skirt clearance. Never touch the bolt heads.
        self.stage=10
        for name,group,col,q,d in [('P20_HCover','Thigh',IV,H0,123.6),('P21_KCover','Crank',BK,K0,113.1)]:
            self.group=group
            self.plan(name,'탈착용 혼 캡 '+group,col,'Y',1,(0,-94,0))
            if q==H0:
                self.cyl(name,'Y',-d-.2,-d-3.6,q,15.1)
                self.rim(name,'Y',-d-3.6,shift(q,-15.1),1.9)
                self.cyl(name,'Y',-d+.62,-d-.4,q,11.15,'join')
                self.cyl(name,'Y',-d-1.8,-d-4,q,5.5,'cut')
            else:
                self.cyl(name,'Y',-d+2.1,-d-.15,q,11.16)
                self.rim(name,'Y',-d-.15,shift(q,11.16),.6)
            self.cyl(name,'Y',-d+3,-d-5,q,4.25,'cut')
    def linkage(self):
        self.group='Link';self.stage=9
        u=uframe(P,Q)
        def v(t):return pos('Y',-136.85,u(t))
        for name,key,c,j,s,holder in [('P08_EyeA','U',P,0,1,'Rocker'),('P09_EyeB','L',Q,109,-1,'Shin')]:
            self.plan(name,('상단' if s>0 else '하단')+' 로드 엔드',C,'Y',-1,(-28,-52,0))
            self.shape(name,'Y',-132.6,-138.6,ring(c,10.1))
            stem=[u(j+t*s,z) for t,z in [(8,-7),(15,-5.5),(21,-5.5),(21,5.5),(15,5.5),(8,7)]]
            self.shape(name,'Y',-132.6,-141.1,stem,mode='join')
            self.bearing(name,key,'연결봉 '+key,'Y',c,-132.1,-1,holder)
            # Open a concentric tool counterbore through the raised portion of the neck.
            self.cyl(name,'Y',-138.6,-142,c,9.1,'cut')
            self.rod(name,v(j+s*21.6),v(j+s*13.8),2,'cut')
            ini='I_End'+key
            self.register(ini,'로드 엔드 M3 인서트',AU,'insert',(-18,-56,0))
            self.rod(ini,v(j+s*21),v(j+s*15.3),1.988)
            self.rod(ini,v(j+s*22),v(j+s*15.0),1.52,'cut')
            self.inserts.append(dict(id=ini,part=name,p=v(j+s*21),s=[a/5.7 for a in vec(v(j+s*21),v(j+s*15.3))]))
            # Jam nut represented by its swept corner diameter (AF 5.5).
            nd='Jam'+key
            self.register(nd,'M3 잠금용 육각너트',AL,'other',(-28,-61,4*s))
            self.rod(nd,v(j+s*21),v(j+s*23.4),5.5/sqrt(3))
            self.rod(nd,v(j+s*20),v(j+s*24),1.54,'cut')
        self.register('M3Rod','M3 전산볼트 77',MET,'other',(-25,-65,0))
        self.rod('M3Rod',v(16),v(93),1.485)
        self.register('AlTube','보호관 Ø6 × Ø4 × 61',AL,'other',(-31,-78,0))
        self.rod('AlTube',v(24),v(85),3)
        self.rod('AlTube',v(23),v(86),2,'cut')
        n='P18_Barrel';self.plan(n,'연결봉 육각 슬리브',MET,'Z',1,(-28,-77,12))
        mid=v(54.5)
        self.shape(n,'Z',mid[2]-15,mid[2]+15,hexagon(mid[:2],9),ring(mid[:2],3.25))
        self.c('solid.move',bodies=[n],axis=[0,1,0],origin=mid,angle=degrees(atan2(51,P[1]-Q[1])))
    def blanks(self):
        self.basket(R);self.servo(R)
        rotate=list(self.meta)
        for a in [H,K]:self.basket(a);self.servo(a)
        self.cables();rotate+=['R_Lead','R_Plug']
        self.c('solid.move',bodies=rotate,axis=[1,0,0],origin=[0,0,0],angle=90,name='Vertical_roll_drive')
        self.rotated=set(rotate)
        def turn(a):return [a[0],-a[2],a[1]]
        for r in self.inserts:
            if r['id'] in rotate:r.update(p=turn(r['p']),s=turn(r['s']))
        for r in self.bolts:
            if r['id'] in rotate:r.update(top=turn(r['top']),axis=turn(r['axis']))
        self.saddle();self.roof();self.rollarm(True);self.rollarm(False)
        self.thigh();self.rocker();self.blade();self.linkage();self.caps()
        return self
    def assembly(self):
        self.blanks()
        self.finish();joints(self)
        return self

