"""B02 actuated coupled rocker. Common servo envelopes match the fit gauges."""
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

    def cables(self):
        for a in [R,H,K]:
            self.group=a.parent;self.stage={R:2,H:4,K:4}[a]
            # Nominal flat cable bends, loose leads and board ends reserved off the mechanism.
            # Two quarter turns, centre-line radii 7.4, 8 mm.
            def arc(c,r,l,h):return [(c[0]+r*cos(radians(l+(h-l)*i/6)),c[1]+r*sin(radians(l+(h-l)*i/6))) for i in range(7)]
            def wall(e):
                b=[(-10,e)]+arc((-22.1,7.4),7.4-e,-90,-180)
                if a.roll:return b+[(-29.5+e,31)]
                return [(x,(-1 if a==H else 1)*y) for x,y in b+arc((-21.5,12.35),8-e,180,90)+[(26,20.35-e)]]
            ribbon=a.poly(wall(.85)+wall(-.85)[::-1])
            h=a.h
            ex=(12,7,25);n=a.id+'_Lead'
            self.register(n,a.name+' 케이블 통과 영역',BK,'wire',ex)
            self.shape(n,a.ax,h(4.1),h(9.1),ribbon)
            n=a.id+'_Plug'
            self.register(n,a.name+' 커넥터 통과 영역',BK,'wire',ex)
            profile=a.box(-29.5,38,3,14,.6) if a.roll else a.box(33,-20.35 if a==H else 20.35,14,3,.6)
            self.shape(n,a.ax,h(2.6),h(10.6),profile)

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
        self.shape(n,ax,h(.85),h(29),box(-16.2,0,12.6,2.2),mode='cut')
        self.cyl(n,ax,h(-10),h(2),a.p(22.2,0),5,'cut')
        for i,q in enumerate(a.ears()):self.hs(n,gripkey(a,i),ax,q,h(28),-a.sign)
        if a.roll:
            self.shape(n,'Y',40.7,50.7,rect((17,0),31,83,6),mode='join')
            for j in (-1,1):
                self.cyl(n,'Y',39,52,(17,32*j),3.4,'cut')
                self.shape(n,'X',2.2,10.5,[(13,j*13),(43,j*13),(43,j*34)],mode='join')
        else:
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
    def roof(self):
        self.group='Hip';self.stage=5;n='P17_Cowl'
        self.plan(n,'입체 어깨 가드',C,'Y',1,(0,-35,28))
        outline=[(-80,44.5),(-76,46.45),(43,46.45),(53,43.5),(58,38),(67,16),(67,10),(57,-12),(51,-15),(-53,-15),(-58,-12),(-62,-3),(-79,30)]
        # Relieved opening around motors and two long chamfered sail vents.
        win=[(-68,33),(-64,38),(-58,39),(37,39),(44,36),(49,29),(49,0),(44,-8),(-46,-8),(-51,-5)]
        from shapely.geometry import Polygon
        def rounded(ps,r):return list(Polygon(ps).buffer(-r,quad_segs=3).buffer(r,quad_segs=3).exterior.coords)[:-1]
        out=rounded(outline,3.6);inn=rounded(win,3.5)
        self.shape(n,'Y',-99.5,-95,out,inn)
        self.bevel(n,'Y',-99.5,out,1.25)
        self.bevel(n,'Y',-99.5,inn,1.4)
        for p,q,w in [((55,29),(61,14),5.5),((-73,42),(-64,42),3.2)]:
            self.shape(n,'Y',-101,-94,arcslot(p,q,w),mode='cut')
        for q in (H0,K0):self.cyl(n,'Y',-101,-94,q,11.6,'cut')
        self.shape(n,'Z',42.45,46.45,rect((-8,-74),117,47,5),mode='join')
        for x in [-45,-22,21.5]:
            self.shape(n,'Z',41,48,arcslot((x-3,-61),(x+4,-84),13.5),mode='cut')
        for a in [H,K]:self.cyl(n,'Z',41,48,(a.cx,-64),1.75,'cut')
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
    def assembly(self):
        for a in [R,H,K]:self.basket(a);self.servo(a)
        self.cables();self.saddle();self.roof();self.rollarm(True);self.rollarm(False)
        self.thigh();self.rocker();self.blade();self.linkage();self.caps()
        self.finish();joints(self)
        return self
