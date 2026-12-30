"""B05 actuated coupled rocker. Common servo envelopes match the fit gauges."""
from kin import *
import htd, returns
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
    servo=htd.servo
    basket=htd.shelf
    saddle=htd.saddle
    hornfit=htd.hornfit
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
    def rollarm(self,drive):returns.rolls(self,R,drive)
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
        self.hornfit(n,H)
        self.cyl(n,'Y',-112.1,-114.1,H0,12.22,'cut')
        qs=[(5.45*i,5.45*j) for i in (-1,1) for j in (-1,1)]
        for i,q in enumerate(qs):
            self.hs(n,'HClamp'+str(i),'Y',q,-112.1,1)
        n='P05_Thigh'
        self.plan(n,'일체형 밀폐 허벅지와 혼 결합축',C,'Y',1,(0,-49,0))
        u=uframe(H0,N);L=hypot(*N)

        # The broad face is continuous. The rocker side necks down only in its
        # swept zone. The small red insert has a shallow blind seat.
        a=[u(*p) for p in [(-17.8,0),(-13,-12),(0,-17.2),(20,-15.6),(31,-16.4),(52,-20.7),(73,-19.6),(94,-16),(L,-14),(L+10,-9),(L+14,0),(L+10,9),(L,14),(89,17.5),(65,23.5),(44,26.1),(24,23.5),(0,17.8),(-13,12)]]
        spline(self,n,-123.6,-113.6,a)
        roundEdge(self,n,-123.6,a[0],4.0)
        roundEdge(self,n,-113.6,a[0],2.1)
        self.cyl(n,'Y',-114.2,-112.1,H0,11.96,'join')
        self.cyl(n,'Y',-119.45,-125,H0,11.45,'cut')
        self.cyl(n,'Y',-105,-125,H0,2.6,'cut')
        for i,q in enumerate(qs):
            self.cyl(n,'Y',-111,-125,q,1.75,'cut')
            self.button('HClamp'+str(i),'허벅지와 저널','Y',q,-119.45,1,12,False)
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

        returns.returns(self,H)
        self.plan('P09_ThighInlay','허벅지 매립 라인',O,'Y',-1,(0,-62,0))
        self.shape('P09_ThighInlay','Y',-123.50,-122.25,line)
    def rocker(self):
        self.group='Crank';self.stage=6;n='P15_Crank'
        self.plan(n,'K 구동 크랭크',BK,'Y',-1,(28,-32,10))
        self.shape(n,'Y',-101.6,-113.1,ring(K0,13.7))
        self.shape(n,'Y',-101.6,-113.1,arcslot(K0,A,15),mode='join')
        returns.returns(self,K)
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
        self.plan(n,'곡선 종아리와 안쪽 33 mm 아치 발목',C,'Y',1,(0,-54,-24))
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
        # Integral transverse ankle. The pad's flat diameter remains on the old
        # sagittal tangent. Leave an 8 mm bearing shelf, ribs and a closed root.
        # The inner end carries the insert. No offset load passes through a
        # floating bolt or a glued-on bracket.
        def contour(a):return [plane(d,k) for d,k in a]
        arch=contour([(-12.,0.),(10.7,0.),(11.1,1.1),(10.9,6.6),(10.4,8.6),(9.3,10.2),(7.4,11.5),(4.9,12.1),(1.,12.45),(-5.,12.4),(-8.7,11.6),(-10.5,10.),(-11.5,7.9),(-12.,5.)])
        self.shape(n,'Y',-126.5,-97.1,arch,mode='join')
        # Tangent-sided lightening tunnel with a solid 3.6 mm root and a
        # continuous web around the brass insert. Open at inboard end.
        self.shape(n,'Y',-120.5,-96.9,contour([(-8.9,4.),(-7.7,2.8),(-2.,2.8),(-.6,4.2),(-.6,8.25),(-2.,9.65),(-7.45,9.65),(-8.9,8.2)]),mode='cut')
        self.hs(n,'Toe','Y',bolt,-97.1,-1)
        shoe='P19_Sole'
        self.plan(shoe,'안쪽 체결식 TPU 접지 패드',RUB,'Y',-1,(0,0,-30))
        foot=arc(tip,13,phi-180,phi,28)
        self.shape(shoe,'Y',-91.1,-105.1,foot)
        self.bevel(shoe,'Y',-91.1,foot,.6)
        self.shape(shoe,'Y',-96.8,-91.1,arcslot(plane(5.1,-2.8),bolt,10.4),mode='join')
        self.cyl(shoe,'Y',-97,-90,bolt,1.77,'cut')
        self.cyl(shoe,'Y',-94.8,-90,bolt,3.95,'cut')
        self.button('Toe','발 패드 탭','Y',bolt,-94.8,-1,8)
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
        returns.wiring(self,R,H,K);rotate+=['R_Lead','R_Plug']
        self.shape('P02_Cradle','Y',-41,-69,rect((21.5,29.2),7.,17.,2),mode='cut')
        self.c('solid.move',bodies=rotate,axis=[1,0,0],origin=[0,0,0],angle=90,name='Vertical_roll_drive')
        self.rotated=set(rotate)
        def turn(a):return [a[0],-a[2],a[1]]
        for k in rotate:self.meta[k]['explode']=turn(self.meta[k]['explode'])
        for r in self.inserts:
            if r['id'] in rotate:r.update(p=turn(r['p']),s=turn(r['s']))
        for r in self.bolts:
            if r['id'] in rotate:r.update(top=turn(r['top']),axis=turn(r['axis']))
        self.saddle();self.roof();
        from fairing import lower_guard
        lower_guard(self)
        self.rollarm(True);self.rollarm(False)
        self.thigh();self.rocker();self.blade();self.linkage();self.caps()
        from balancer import balancer
        balancer(self)
        from tether import spring
        spring(self)
        self.axes.update(P01_Dock=('X',-1),P02_Cradle=('Y',1),P15_Crank=('Y',1),P25_Lock=('X',-1),P04_Idler=('X',1),P20_HCover=('Y',-1),P21_KCover=('Y',-1))
        return self
    def assembly(self):
        self.blanks()
        self.finish();joints(self)
        return self


