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
        for i,q in enumerate(a.ears()):self.button(gripkey(a,i),a.name+' 서보 귀',ax,q,h(30.6),-s,8)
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
                self.pan_screw('Foot'+str(j+1),'몸통과 벌림 베이스','Y',(x,t))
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

        # PA4-L. Core the inside of the servo beds. The exterior stays intact.
        # h=0 is the old rear pad. Keep the servo register rim and a 2.4 mm
        # rear web, with full thickness around the four Back screws and R axle.
        if a.roll:
            self.shape(n,ax,h(-6.1),h(1.2),box(17.2,0,23.6,20.8,2.5),mode='cut')
            for side in [-1,1]:
                self.shape(n,ax,h(-6.1),h(1.2),box(-2.85,side*7.75,10.7,5.3,1.9),mode='cut')
            # The upper ear rail is a U-section. Lower rail carries 4 inserts.
            self.shape(n,'Y',30.4,40.05,rect((17.6,0),16.5,24,2.4),mode='cut')
        else:
            if a==H:
                self.shape(n,ax,h(-5.6),h(1.2),box(10.1,0,37.8,20.8,2.5),mode='cut')
            else:
                self.shape(n,ax,h(-5.6),h(1.2),box(22.1,0,13.8,20.8,2.4),mode='cut')
                self.shape(n,ax,h(-5.6),h(1.2),box(1.9,5.6,21.6,9.6,2.4),mode='cut')
            # Retain the central column below each Roof insert and the solid
            # ear pads at h>=19. The cable relief removes the wire side only.
            for side in (-1,1):
                self.shape(n,'Z',30.4,40.05,rect((a.cx+side*8.25,-65.85),7.5,16.7,1.85),mode='cut')
            self.shape(n,'Z',-19.15,-9.45,rect((a.cx,-70.8),23.8,6.8,1.8),mode='cut')

    def saddle(self):
        self.stage=3;self.group='Hip';n='P10_Saddle'
        self.plan(n,'벌림축 어깨 연결 블록',C,'Y',1,(0,16,0))
        self.shape(n,'Y',-47.5,-35.5,rect((26,0),55.1,36,5))
        self.shape(n,'Y',-50,-33,arcslot((26,-9),(26,9),9),mode='cut')
        for i,x in enumerate([15,37]):
            for j,z in enumerate([-10,10]):
                p=x,z
                self.cyl(n,'Y',-48,-35,p,1.75,'cut')
                self.cyl(n,'Y',-40.5,-35,p,4.0,'cut')
                self.button('Back'+str(i*2+j+1),'어깨 연결 블록','Y',p,-40.5,-1,12)
        for side,x,d in [('D',53.55,-1),('S',-1.55,1)]:
            for j in [-1,1]:self.hs(n,'R'+side+str(1 if j<0 else 2),'X',(-41.5,j*10),x,d)
        # Two blind reliefs on the saddle-to-cradle face, between the four screws.
        for x in (9.75,42.25):
            self.shape(n,'Y',-48,-37.95,rect((x,0),17.9,8,2.25),mode='cut')

    def hornfit(self,n,a):
        ax=a.ax;h=a.h;p=a.p(0,0)
        self.cyl(n,ax,h(FACE+6),h(FACE+23),p,11.45,'cut')
        self.cyl(n,ax,h(FACE-1),h(FACE+10),p,4.2,'cut')
        for i,q in enumerate(plus(p)):
            self.cyl(n,ax,h(FACE-1),h(FACE+10),q,1.75,'cut')
            self.button(hornkey(a,i),a.name+' 금속 혼',ax,q,h(FACE+6),-a.sign,8,False,a.id+'_Horn')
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
    def rollarm(self,drive):
        self.stage=10;self.group='Hip'
        n='P03_Drive' if drive else 'P04_Idler'
        axis='X';face=53.55 if drive else -1.55;s=1 if drive else -1;tag='D' if drive else 'S'
        self.plan(n,'벌림축 '+('구동 브래킷' if drive else '지지 브래킷'),C,axis,s,(55*s,0,0))
        # One planar outer web from the hub to the shoulder fasteners.
        depth=8.60 if not drive else 8.10
        self.shape(n,axis,face,face+s*depth,ring((0,0),15))
        self.shape(n,axis,face,face+s*depth,[(-44,-16),(-32,-16),(2,-14),(2,14),(-32,16),(-44,16)],mode='join')
        self.shape(n,axis,face,face+s*depth,arcslot((-41.5,-10),(-41.5,10),10.8),mode='join')
        for j in [-1,1]:
            q=(-41.5,10*j)
            self.cyl(n,axis,face-s,face+10*s,q,1.76,'cut')
            self.cyl(n,axis,face+s*2.3,face+s*10,q,3.95,'cut')
            self.button('R'+tag+str(1 if j<0 else 2),'벌림 브래킷',axis,q,face+s*2.3,-s,8)
        self.shape(n,axis,face-s,face+10*s,arcslot((-19,0),(-37,0),9),mode='cut')
        if drive:self.hornfit(n,R)
        else:
            self.bearing(n,'R','벌림','X',(0,0),-1.05,-1,'Base')
            self.cyl(n,'X',-7.55,-12,(0,0),8.38,'cut')
    # P17 is the graphite bezel. P22 carries its two inserts and the bottom return.
    def roof(self):
        from shoulder import roof
        roof(self)
    def thigh(self):
        self.group='Thigh';self.stage=6
        n='P14_Hub'
        self.plan(n,'아이보리 동축 저널',IV,'Y',-1,(0,-25,0))
        self.cyl(n,'Y',-101.6,-104.6,H0,18)
        self.cyl(n,'Y',-104,-113.6,H0,15,'join')
        roundEdge(self,n,-104.6,shift(H0,18),1.4)
        for q in plus(H0):self.cyl(n,'Y',-101,-114,q,1.75,'cut')
        self.cyl(n,'Y',-101,-114,H0,4.2,'cut')
        # P05 registers in the journal. The shoulder still clamps the outer
        # annulus; the spigot and counterbores shorten the four horn bolts.
        self.cyl(n,'Y',-106.6,-114.1,H0,12.22,'cut')
        n='P05_Thigh'
        self.plan(n,'일체형 밀폐 허벅지와 혼 결합축',C,'Y',1,(0,-49,0))
        u=uframe(H0,N);L=hypot(*N)

        # The broad face is continuous. The rocker side necks down only in its
        # swept zone. The small red insert has a shallow blind seat.
        a=[u(*p) for p in [(-17.8,0),(-13,-12),(0,-17.2),(20,-15.6),(31,-16.4),(52,-20.7),(73,-19.6),(94,-16),(L,-14),(L+10,-9),(L+14,0),(L+10,9),(L,14),(89,17.5),(65,23.5),(44,26.1),(24,23.5),(0,17.8),(-13,12)]]
        spline(self,n,-123.6,-113.6,a)
        roundEdge(self,n,-123.6,a[0],4.0)
        roundEdge(self,n,-113.6,a[0],2.1)
        self.cyl(n,'Y',-114.2,-106.85,H0,11.96,'join')
        self.cyl(n,'Y',-121.15,-125,H0,11.45,'cut')
        self.cyl(n,'Y',-105,-125,H0,2.6,'cut')
        for i,q in enumerate(plus(H0)):
            self.cyl(n,'Y',-105,-125,q,1.75,'cut')
            self.cyl(n,'Y',-111.6,-125,q,3.38,'cut')
            self.button(hornkey(H,i),'허벅지와 저널','Y',q,-111.6,1,12,False,'H_Horn')
        self.hs(n,'NAxle','Y',N,-123.6,1)
        from shapely.geometry import Polygon
        trace=chain(cubic((23,11),(37,19),(60,15),(90,6),18),
                    cubic((90,6),(94,4),(94,1),(89,1),6),
                    cubic((89,1),(61,3),(43,12),(26,6),16),
                    cubic((26,6),(21,5),(19,9),(23,11),6))
        line=[u(*p) for p in trace]
        pocket=list(Polygon(line).buffer(.30,join_style='mitre').exterior.coords)[:-1]
        self.shape(n,'Y',-122.05,-125,pocket,mode='cut')
        # Three closed-face bays in the inner cheek. Two full-depth transverse
        # ribs and two continuous edge webs join the untouched hub lands.
        for bay in [
            [(16,-8),(19,-11.45),(31,-12.1),(40,-14),(40,18.4),(37,21),(24,19.1),(16,15.4)],
            [(43.4,-14.6),(52,-16.5),(69,-15.75),(72,-13.7),(72,17.25),(67,19.1),(43.4,21.9)],
            [(75.4,-14.7),(94,-12),(100,-10.2),(100,9.65),(96,11.8),(86,14.1),(75.4,16.8)]
        ]:
            curve=Polygon(bay).buffer(-1.8,join_style='mitre').buffer(1.8,quad_segs=3)
            self.shape(n,'Y',-119.85,-113.,[u(*v) for v in list(curve.exterior.coords)[:-1]],mode='cut')

        self.plan('P09_ThighInlay','허벅지 매립 라인',O,'Y',-1,(0,-62,0))
        self.shape('P09_ThighInlay','Y',-123.50,-122.25,line)
    def rocker(self):
        self.group='Crank';self.stage=6;n='P15_Crank'
        self.plan(n,'K 구동 크랭크',BK,'Y',-1,(28,-32,10))
        self.shape(n,'Y',-101.6,-113.1,ring(K0,13.7))
        self.shape(n,'Y',-101.6,-113.1,arcslot(K0,A,15),mode='join')
        self.hornfit(n,K)
        self.hs(n,'AAxle','Y',A,-113.1,1)
        self.group='Rocker';n='P07_Rocker'
        self.plan(n,'초승달형 동축 로커',O,'Y',-1,(-12,-37,20))

        out=chain(arc((0,0),21,155,380,16),
            [(21,16),(22,25),(20.5,33),(7,39),(-10,39),(-25,34),(-33,27),(-36,21),(-34,14),(-26,10),(-22,10)])
        spline(self,n,-113.1,-105.1,out)
        roundEdge(self,n,-113.1,out[3],3.6)
        roundEdge(self,n,-105.1,out[3],1.4)
        self.cyl(n,'Y',-104,-114,H0,15.25,'cut')
        recess=[(-17,28),(-10,32.3),(0,33.6),(8,32),(7,28),(-3,28),(-14,24.7)]
        spline(self,n,-111.55,-114,recess,mode='cut')
        roundEdge(self,n,-113.1,recess[3],.72)
        self.cyl(n,'Y',-112,-132.1,P,6.8,'join')
        roundEdge(self,n,-132.1,shift(P,-6.8),1.6)
        self.hs(n,'UAxle','Y',P,-132.1,1);self.hs(n,'BAxle','Y',B,-113.1,1)
        self.group='Coupler';self.stage=7;n='P16_Coupler'
        self.plan(n,'검은 연결 링크',BK,'Y',-1,(23,-65,19))
        self.shape(n,'Y',-113.6,-122.2,arcslot(A,B,15))
        roundEdge(self,n,-122.2,shift(A,7.5),.85)
        self.shape(n,'Y',-117.7,-124,arcslot(lin(A,B,.38),lin(A,B,.62),6),mode='cut')
        for q,key,station in [(A,'A','Crank'),(B,'B','Rocker')]:
            self.group='Coupler'
            # The bearing pockets open directly through the flat coupler face.
            self.cyl(n,'Y',-113,-125,q,4.3,'cut')
            self.cyl(n,'Y',-114.6,-125,q,5.04,'cut')
            self.cyl(n,'Y',-118.6,-125,q,5.35,'cut')
            self.tube(key+'_Outer','MR105ZZ 외륜','bearing',AL,'Y',q,-114.6,-118.6,5,3.12,(0,-70,0))
            self.group=station
            self.tube(key+'_Inner','MR105ZZ 내륜','bearing',MET,'Y',q,-114.6,-118.6,3.04,2.5,(0,-70,0))
            self.tube(key+'_Sleeve','기성 부싱 d3 D5 L3','bearing',AU,'Y',q,-115.1,-118.1,2.475,1.525,(0,-66,0))
            for i,x in enumerate([-113.1,-118.6]):
                self.tube(key+'_Thin'+str(i+1),'ZC-A3615 알루미늄 심 Ø6×1.5','washer',AL,'Y',q,x,x-1.5,3,1.5,(0,-23-29*i,0))
            self.button(key+'Axle','짧은 링크 축','Y',q,-120.1,1,12,False)
    def blade(self):
        self.group='Shin';self.stage=7;n='P06_Shin'
        self.plan(n,'곡선 종아리와 발판',C,'Y',-1,(0,-54,-24))
        tip=(50,-155);phi=degrees(atan2(5,12))

        # The solid curves in plan all the way to a rounded nose past the sole.
        # Trim the contact datum only after crowning the two sides, leaving a flat seat.
        blade=[(-62,-86),(-51,-85),(-41,-91),(-33,-95),(-4,-101),(28,-113),(51,-132),(62,-150),(60,-156),(46,-164),(38,-160),(24,-147),(-10,-131.5),(-39,-121),(-55,-115),(-67,-108),(-71,-100),(-69,-92)]
        spline(self,n,-124.1,-132.1,blade)
        roundEdge(self,n,-132.1,blade[1],3.4)
        roundEdge(self,n,-124.1,blade[1],1.65)
        self.shape(n,'Y',-123,-133,[(14,-170),(86,-140),(96,-164),(24,-194)],mode='cut')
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
        # Blind scallops face the thigh. 2.10 mm of skin remains behind the
        # red inset and the toe strap plus both knee lands remain solid.
        for bay in [
            [(-41,-101),(-38,-100.5),(-10,-104.6),(-5,-107),(-5,-125.5),(-10,-127),(-36,-117.6),(-41,-113)],
            [(-1.5,-106.6),(12,-110.8),(26,-116.7),(36,-125.4),(36,-149.4),(26,-143.3),(10,-134.6),(-1.5,-130)]
        ]:
            curve=Polygon(bay).buffer(-1.8,join_style='mitre').buffer(1.8,quad_segs=3)
            self.shape(n,'Y',-128.6,-123.65,list(curve.exterior.coords)[:-1],mode='cut')

        self.stage=8
        b='P12_Bezel'
        self.plan(b,'무릎과 레버의 빨간 베젤',O,'Y',-1,(-15,-68,-20))
        self.cyl(b,'Y',-130.3,-132.3,N,12.14)
        self.shape(b,'Y',-130.3,-132.3,arcslot(N,Q,16.16),mode='join')
        self.cyl(b,'Y',-130,-135,N,8.6,'cut')
        self.cyl(b,'Y',-130,-133,Q,5.35,'cut')
        self.plan('P13_Inlay','종아리 빨간 인레이',O,'Y',-1,(8,-68,-16))
        spline(self,'P13_Inlay',-130.9,-132.3,stripe)
        roundEdge(self,'P13_Inlay',-132.3,stripe[2],.86)
        roundEdge(self,b,-132.3,shift(N,8.6),.48)
        roundEdge(self,b,-132.3,shift(Q,5.35),.8)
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
        self.cyl(shoe,'Y',-134.4,-139,bolt,3.95,'cut')
        self.button('Toe','발 패드 탭','Y',bolt,-134.4,1,8)
    def caps(self):
        # Removable friction shims/tape in the skirt clearance. Never touch the bolt heads.
        self.stage=10
        for name,group,col,q,d in [('P20_HCover','Thigh',IV,H0,123.6),('P21_KCover','Crank',BK,K0,113.1)]:
            self.group=group
            self.plan(name,'탈착용 혼 캡 '+group,col,'Y',1,(0,-94,0))
            self.cyl(name,'Y',-d+1.95,-d+.15,q,11.16)
            roundEdge(self,name,-d+.15,shift(q,11.16),.44)
            self.cyl(name,'Y',-d+3,-d-5,q,4.25,'cut')
    def linkage(self):
        self.group='Link';self.stage=9
        u=uframe(P,Q)
        n='P08_Link109'
        self.plan(n,'109 mm 일체형 무릎 링크',C,'Y',-1,(-28,-72,0))
        # Continuous external web, with a negative pocket for weight reduction.
        t=radians(55);r=10.1;x=r*cos(t);y=r*sin(t)
        side=cubic((x,y),(x+4,y-4*cos(t)/sin(t)),(15,5.8),(24,5.8),12)
        upper=side+[(109-a,b) for a,b in reversed(side)]
        profile=chain(upper,arc((109,0),r,125,-125,64),[(a,-b) for a,b in reversed(upper)],arc((0,0),r,305,55,64))
        self.shape(n,'Y',-132.6,-141.2,[u(a,b) for a,b in profile])
        self.shape(n,'Y',-135.3,-143,arcslot(u(19),u(90),6.5),mode='cut')
        for c,key,holder in [(P,'U','Rocker'),(Q,'L','Shin')]:
            self.bearing(n,key,'연결 링크 '+key,'Y',c,-132.1,-1,holder)
            self.cyl(n,'Y',-138.6,-143.7,c,8.38,'cut')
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

