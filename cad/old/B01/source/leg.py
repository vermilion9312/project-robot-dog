"""B01 actuated five-bar. Common servo envelopes match the fit gauges."""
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
    def h(self,h):return h-35.55 if self.roll else -55.5-h
    def xyz(self,s,t,h):return pos(self.ax,self.h(h),self.p(s,t))
    def box(self,s,t,ds,dt,r=0):return rect(self.p(s,t),ds if self.roll else dt,dt if self.roll else ds,r)
    def poly(self,ps):return [self.p(*p) for p in ps]
    def ears(self):return [self.p(10.45+i*24.6,j*5) for i in (-1,1) for j in (-1,1)]

R=Axis('R','벌림','Base','Hip',0,0)
H=Axis('H','허벅지','Hip','Thigh',*H0)
K=Axis('K','로커','Hip','Rocker',*K0)
FACE=46.1
BORE=16.08
C='#363a41'; O='#ce2227'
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
                return [(x,(-1 if a==K else 1)*y) for x,y in b+arc((-21.5,12.35),8-e,180,90)+[(26,20.35-e)]]
            ribbon=a.poly(wall(.85)+wall(-.85)[::-1])
            h=a.h
            ex=(12,7,25);n=a.id+'_Lead'
            self.register(n,a.name+' 케이블 통과 영역','#d87536','wire',ex)
            self.shape(n,a.ax,h(4.1),h(9.1),ribbon)
            n=a.id+'_Plug'
            self.register(n,a.name+' 커넥터 통과 영역',BK,'wire',ex)
            profile=a.box(-29.5,38,3,14,.6) if a.roll else a.box(33,-20.35 if a==K else 20.35,14,3,.6)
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
            self.shape(n,ax,-47.5,-55.5,rect((-21.5,10.45),73,64,5))
            # Lightening windows between servos and at the upper web.
            self.shape(n,ax,-46,-57,arcslot((-21.5,-12),(-21.5,30),8),mode='cut')
            for i,x in enumerate([-28,-6]):
                for j,z in enumerate([-10,10]):
                    self.hs(n,'Back'+str(i*2+j+1),'Y',(x,z),-47.5,-1)
            self.shape(n,ax,h(-.4),h(19),rect((-21.5,10.45),15,63.9,3),mode='join')
            self.shape(n,ax,-51,-78,arcslot((-21.5,-10),(-21.5,29),7),mode='cut')
        for i in [-1,1]:
            u=10.45+i*26.35
            self.shape(n,ax,h(-.7),h(28),box(u,0,11.3,29.8,2.4),mode='join')
            self.shape(n,ax,h(-.5),h(10.8),box(10.45,12.83*i,50.3,4.46,1.4),mode='join')
        self.shape(n,ax,h(-.65),h(.6),box(10.45,0,42.8,23.4,3.4),mode='join')
        self.shape(n,ax,h(.85),h(29),box(-16.2,0,12.6,2.2),mode='cut')
        self.cyl(n,ax,h(-10),h(2),a.p(22.2,0),5,'cut')
        for i,q in enumerate(a.ears()):self.hs(n,gripkey(a,i),ax,q,h(28),-a.sign)
        if a.roll:
            self.shape(n,'Y',40.7,50.7,rect((-26,0),31,83,6),mode='join')
            for j in (-1,1):
                self.cyl(n,'Y',39,52,(-26,32*j),3.4,'cut')
                self.shape(n,'X',-40.8,-32.5,[(13,j*13),(43,j*13),(43,j*34)],mode='join')
        else:
            # Rounded rails on the outboard cheeks house the wiring.
            x=12.8 if a==H else -55.8
            self.shape(n,ax,h(8),h(25),rect((x,10.5),4.2,52,1.8),mode='join')
            self.shape(n,'X',x-4,x+4,rect((-72,11),9.4,28,4.4),mode='cut')
            # Gap to the ear bolts. Insert enters from the red bridge.
            self.hs(n,'Roof'+a.id,'Z',(a.cx,-64),42.45,-1)
    def roof(self):
        self.group='Hip';self.stage=5;n='P11_Bridge'
        self.plan(n,'벤트형 빨간 상부 브리지',O,'Z',1,(0,0,35))
        self.shape(n,'Z',42.45,46.45,rect((-21.5,-64),67,24,6))
        for i in [-1,1]:
            self.shape(n,'Z',42,48,arcslot((-21.5+10*i,-58.3),(-21.5+6*i,-69.7),8.8),mode='cut')
        self.shape(n,'Z',46.25,48.3,arcslot((-24,-70),(-19,-58),4),mode='join')
        for a in [H,K]:
            self.cyl(n,'Z',41,49,(a.cx,-64),1.75,'cut')
            self.screw('Roof'+a.id,'상부 브리지','Z',(a.cx,-64),46.45,-1,10)
    def saddle(self):
        self.stage=3;self.group='Hip';n='P10_Saddle'
        self.plan(n,'벌림축 어깨 연결 블록',C,'Y',1,(0,16,0))
        self.shape(n,'Y',-47.5,-35.5,rect((-17,0),55.1,36,5))
        self.shape(n,'Y',-50,-33,arcslot((-17,-9),(-17,9),9),mode='cut')
        for i,x in enumerate([-28,-6]):
            for j,z in enumerate([-10,10]):
                p=x,z
                self.cyl(n,'Y',-48,-35,p,1.75,'cut')
                self.cyl(n,'Y',-37.5,-35,p,4.3,'cut')
                self.screw('Back'+str(i*2+j+1),'어깨 연결 블록','Y',p,-37.5,-1,16)
        for side,x,d in [('D',10.55,-1),('S',-44.55,1)]:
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
        self.tube(key+'_Spacer',name+' 내륜 칼라','bearing',AU,axis,p,h(0),h(1.5),3,1.6,ex(25))
        self.screw(key+'Axle',name+' 피벗',axis,p,h(6.5),-s,12)
        self.group=moving
    def rollarm(self,drive):
        self.stage=10;self.group='Hip'
        n='P03_Drive' if drive else 'P04_Idler'
        axis='X';face=10.55 if drive else -44.55;s=1 if drive else -1;tag='D' if drive else 'S'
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
        else:self.bearing(n,'R','벌림','X',(0,0),-44.05,-1,'Base')
    def thigh(self):
        self.group='Thigh';self.stage=6;n='P05_Thigh'
        self.plan(n,'개방형 허벅지',C,'Y',-1,(0,-32,0))
        u=uframe(H0,N);L=hypot(*N)
        out=chain(arc((0,0),15.65,90,270,16),
           cubic((0,-15.65),(37,-15.65),(83,-12),(L,-12),10),
           arc((L,0),12,-90,90,14),
           cubic((L,12),(78,12),(54,32),(18,20),12),
           cubic((18,20),(13,18),(7,15.65),(0,15.65),6))
        inner=chain(cubic((31,-7.8),(50,-8.3),(71,-6),(90,-5),9),
           cubic((90,-5),(101,-4.5),(101,4.4),(90,6.2),8),
           cubic((90,6.2),(70,10),(42,18),(28,12),9),
           cubic((28,12),(16,7),(18,-7),(31,-7.8),9))
        a=[u(*q) for q in out];b=[u(*q) for q in inner]
        self.shape(n,'Y',-101.6,-111.6,a,b)
        self.bevel(n,'Y',-111.6,a,2.15)
        self.bevel(n,'Y',-111.6,b,1.8)
        self.hornfit(n,H)
        self.hs(n,'NAxle','Y',N,-111.6,1)
    def rocker(self):
        self.group='Rocker';self.stage=6;n='P07_Rocker'
        self.plan(n,'상단 벨크랭크',O,'Y',-1,(-14,-40,15))
        self.shape(n,'Y',-101.6,-111.6,ring(K0,14.5))
        self.shape(n,'Y',-101.6,-111.6,arcslot(K0,P,21.6),mode='join')
        self.shape(n,'Y',-111,-120.1,ring(P,10.35),mode='join')
        self.rim(n,'Y',-120.1,shift(P,-10.35),1.4)
        self.hornfit(n,K)
        self.hs(n,'UAxle','Y',P,-120.1,1)
    def blade(self):
        self.group='Shin';self.stage=7;n='P06_Shin'
        self.plan(n,'곡선 종아리 · 링크 레버',C,'Y',-1,(0,-45,-24))
        blade=chain(cubic((-63,-86),(-46,-79),(-40,-110),(4,-129),12),
           cubic((4,-129),(25,-138),(40,-139),(45,-166),9),
           [(45,-166),(45,-172),(23,-172),(23,-168)],
           cubic((23,-168),(22,-157),(13,-154),(-4,-147),7),
           cubic((-4,-147),(-27,-137),(-40,-122),(-61,-113),10),
           cubic((-61,-113),(-80,-104),(-77,-90),(-63,-86),8))
        self.shape(n,'Y',-112.1,-120.1,blade)
        self.bevel(n,'Y',-120.1,blade,1.6)
        self.cyl(n,'Y',-112.1,-120.1,N,14.6,'join')
        self.shape(n,'Y',-112.1,-120.1,arcslot(N,Q,18.8),mode='join')
        self.hs(n,'LAxle','Y',Q,-120.1,1)
        self.cyl(n,'Y',-118.1,-121,N,12.45,'cut')
        self.bearing(n,'N','무릎','Y',N,-111.6,-1,'Thigh')
        # Sculpted outside groove. Red bonded insert leaves glue clearance both sides.
        def stripe(k):
            return chain(cubic((-39,-110+k),(-17,-126+k),(16,-139+k),(25,-150+k),13),
                cubic((25,-150+k),(27+k,-153+k),(23-k,-157-k),(19,-154-k),6),
                cubic((19,-154-k),(-4,-140-k),(-25,-131-k),(-43,-115-k),13),
                cubic((-43,-115-k),(-46-k,-112-k),(-43-k,-107+k),(-39,-110+k),6))
        from shapely.geometry import Polygon
        groove=list(Polygon(stripe(0)).buffer(.32,join_style='mitre').exterior.coords)[:-1]
        self.shape(n,'Y',-118.7,-121,groove,mode='cut')
        self.stage=8
        self.plan('P12_Bezel','무릎 빨간 베젤',O,'Y',-1,(-15,-68,-20))
        self.shape('P12_Bezel','Y',-118.3,-120.7,ring(N,12.14),ring(N,8.6))
        self.rim('P12_Bezel','Y',-120.7,shift(N,-12.14),.55)
        self.plan('P13_Inlay','종아리 빨간 인레이',O,'Y',-1,(8,-68,-16))
        self.shape('P13_Inlay','Y',-118.9,-120.5,stripe(0))
        # Toe widens across the thickness. 45 degree ramp from the flat print face.
        self.shape(n,'X',23,45,[(-112.1,-172),(-112.1,-164),(-119.1,-164),(-126.1,-171),(-126.1,-172)],mode='join')
        self.register('Grip','점착 고무 패드 22×14×3',RUB,'other',(0,0,-30))
        self.shape('Grip','Z',-175,-172,rect((34,-119.1),22,14,3.4))
    def linkage(self):
        self.group='Link';self.stage=9
        u=uframe(P,Q)
        def v(t):return pos('Y',-124.85,u(t))
        for name,key,c,j,s,holder in [('P08_EyeA','U',P,0,1,'Rocker'),('P09_EyeB','L',Q,104,-1,'Shin')]:
            self.plan(name,('상단' if s>0 else '하단')+' 로드 엔드',C,'Y',-1,(-28,-52,0))
            self.shape(name,'Y',-120.6,-126.6,ring(c,11.8))
            stem=[u(j+t*s,z) for t,z in [(8,-7),(15,-5.5),(21,-5.5),(21,5.5),(15,5.5),(8,7)]]
            self.shape(name,'Y',-120.6,-129.1,stem,mode='join')
            self.bearing(name,key,'연결봉 '+key,'Y',c,-120.1,-1,holder)
            # Open a concentric tool counterbore through the raised portion of the neck.
            self.cyl(name,'Y',-126.6,-130,c,9.1,'cut')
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
        self.register('M3Rod','M3 전산볼트 72',MET,'other',(-25,-65,0))
        self.rod('M3Rod',v(16),v(88),1.485)
        self.register('AlTube','보호관 Ø6 × Ø4 × 56',AL,'other',(-31,-78,0))
        self.rod('AlTube',v(24),v(80),3)
        self.rod('AlTube',v(23),v(81),2,'cut')
    def assembly(self):
        for a in [R,H,K]:self.basket(a);self.servo(a)
        self.cables();self.saddle();self.roof();self.rollarm(True);self.rollarm(False)
        self.thigh();self.rocker();self.blade();self.linkage()
        self.finish();joints(self)
        return self
