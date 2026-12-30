"""Compact PA4-S leg. Reference dimensions in kin.py. Unit mm."""
from kin import *
C='#48484b'
def thigh(self):
    from leg import uframe, spline, roundEdge, hornkey, H, chain, cubic, O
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
    a=[u(*p) for p in [(-17.8,0),(-13,-12),(0,-17.2),(16,-15.5),(31,-17.1),
        (44,-17.5),(61,-15.2),(L,-13.2),(L+9,-9),(L+13.1,0),(L+9,9),
        (L,13.2),(60,16.5),(43,20.1),(30,21.5),(16,20.0),(0,17.8),(-13,12)]]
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
    trace=chain(cubic((21,10),(31,14),(49,12),(63,5.8),16),
                cubic((63,5.8),(67,4),(66,.25),(62,.75),7),
                cubic((62,.75),(41,6),(34,7.4),(23,4.8),15),
                cubic((23,4.8),(18,4.5),(17,8.1),(21,10),7))
    line=[u(*p) for p in trace]
    pocket=list(Polygon(line).buffer(.30,join_style='mitre').exterior.coords)[:-1]
    self.shape(n,'Y',-122.05,-125,pocket,mode='cut')
    # A 3.4 mm web between the open-backed lightening bays. Outer wall
    # below the 1.55 mm inset is 2.20 mm. Leave the entire pivot intact.
    for bay in [
        [(16,-7),(19,-11.7),(31,-13.2),(38.2,-13.5),(38.2,16.5),(26,17.6),(16,15.2)],
        [(41.6,-13.5),(55,-12.1),(64,-10.5),(64,10.6),(57,13.3),(41.6,16.45)]
    ]:
        curve=Polygon(bay).buffer(-1.8,join_style='mitre').buffer(1.8,quad_segs=3)
        self.shape(n,'Y',-119.85,-113.,[u(*v) for v in list(curve.exterior.coords)[:-1]],mode='cut')

    self.plan('P09_ThighInlay','허벅지 매립 라인',O,'Y',-1,(0,-62,0))
    self.shape('P09_ThighInlay','Y',-123.50,-122.25,line)

def blade(self):
    from leg import spline, roundEdge, chain, cubic, arc, O
    self.group='Shin';self.stage=7;n='P06_Shin'
    self.plan(n,'일체형 곡선 종아리와 내향 중공 발판',C,'Y',1,(0,-54,-24))
    tip=(0,-112);phi=degrees(atan2(5,12))
    ex=[12/13,5/13];up=[-5/13,12/13]
    def plane(d,k):return tuple(tip[i]+ex[i]*d+up[i]*k for i in range(2))
    # Toe frame. 'd' runs along the TPU mounting flat, 'k' is its normal.
    # The shoulder-facing side of the main blade stays clear of the thigh.
    blade=[plane(*p) for p in [
        (-24,42),(-26,51),(-22,60),(-16,63),(-8,62),(-1,55),
        (6,45),(12.5,34),(15,23),(14.7,12),(11.6,4),(6,2),(-4,2.3),
        (-11.8,5.7),(-13.7,13),(-15,23),(-19,34)]]
    spline(self,n,-124.1,-132.1,blade)
    roundEdge(self,n,-132.1,blade[1],2.8)
    roundEdge(self,n,-124.1,blade[1],1.55)
    # Box cantilever. Built from outside in. 22 x 15 with 2.9 mm walls
    # around a blind relief. The full depth screw boss is on the inside.
    def profile(x1,x2,y1,y2,c):
        return [plane(*p) for p in [(x1+c,y1),(x2-c,y1),(x2,y1+c),(x2,y2-c),
            (x2-c,y2),(x1+c,y2),(x1,y2-c),(x1,y1+c)]]
    self.shape(n,'Y',-127.6,-95.1,profile(-11,11,0,15,1.51),mode='join')
    self.shape(n,'Y',-127.5,-94.6,profile(-8.1,.8,2.9,12.1,1.3),mode='cut')
    self.cyl(n,'Y',-124.1,-132.1,N,14.65,'join')
    self.shape(n,'Y',-124.1,-132.1,arcslot(N,Q,20),mode='join')
    self.hs(n,'LAxle','Y',Q,-132.1,1)
    self.cyl(n,'Y',-130.1,-133,N,12.45,'cut')
    self.shape(n,'Y',-130.1,-133,arcslot(N,Q,16.8),mode='cut')
    self.bearing(n,'N','무릎','Y',N,-123.6,-1,'Thigh')
    # Restore the raised land at Q so the collar sits at the same plane as U.
    # A dedicated clearance annulus in the bonded bezel fits around it.
    self.shape(n,'Y',-129.8,-132.1,ring(Q,5),ring(Q,2),mode='join')
    stripe=[plane(*v) for v in chain(
        cubic((-2,33.4),(4.2,27),(8.3,20),(7.6,10),13),
        cubic((7.6,10),(7.4,6),(2.1,6.4),(2,10.5),7),
        cubic((2,10.5),(1.5,20.4),(-1.2,24),(-6.6,30),13),
        cubic((-6.6,30),(-9.3,33),(-5.5,36.6),(-2,33.4),7))]
    from shapely.geometry import Polygon
    groove=list(Polygon(stripe).buffer(.32,join_style='mitre').exterior.coords)[:-1]
    self.shape(n,'Y',-130.7,-133,groove,mode='cut')
    # Recess on the interior. Clear of the heel, knee and the red inlay.
    bay=[(-14,21),(-9,18),(10,18),(10,29),(5,39),(0,44),(-6,37),(-14,34)]
    curve=Polygon(bay).buffer(-2,join_style='mitre').buffer(2,quad_segs=4)
    self.shape(n,'Y',-128.6,-123.65,[plane(*p) for p in list(curve.exterior.coords)[:-1]],mode='cut')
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
    # The support and tab face inboard so the socket is unobstructed.
    # Toe centre is brought in 35 mm while preserving the Ø26 contact arc.
    bolt=plane(5.1,5.8)
    self.hs(n,'Toe','Y',bolt,-95.1,-1)
    shoe='P19_Sole'
    self.plan(shoe,'둥근 탄성 패드와 안쪽 고정 탭',RUB,'Y',-1,(0,0,-30))
    foot=arc(tip,13,phi-180,phi,28)
    self.shape(shoe,'Y',-103.1,-89.1,foot)
    self.bevel(shoe,'Y',-89.1,foot,.6)
    self.shape(shoe,'Y',-94.8,-89.1,arcslot(plane(5.1,-2.8),bolt,10.4),mode='join')
    self.cyl(shoe,'Y',-96,-88,bolt,1.77,'cut')
    self.cyl(shoe,'Y',-92.8,-88,bolt,3.95,'cut')
    self.button('Toe','발 패드 탭','Y',bolt,-92.8,-1,8)

def linkage(self):
    from leg import uframe, chain, cubic, arc
    self.group='Link';self.stage=9
    u=uframe(P,Q)
    n='P08_Link109'
    self.plan(n,f'{LINK:.3f} mm 일체형 무릎 링크',C,'Y',-1,(-28,-72,0))
    # Continuous external web, with a negative pocket for weight reduction.
    t=radians(55);r=10.1;x=r*cos(t);y=r*sin(t)
    side=cubic((x,y),(x+4,y-4*cos(t)/sin(t)),(15,5.8),(24,5.8),12)
    upper=side+[(LINK-a,b) for a,b in reversed(side)]
    profile=chain(upper,arc((LINK,0),r,125,-125,64),[(a,-b) for a,b in reversed(upper)],arc((0,0),r,305,55,64))
    self.shape(n,'Y',-132.6,-141.2,[u(a,b) for a,b in profile])
    self.shape(n,'Y',-135.3,-143,arcslot(u(19),u(LINK-19),6.5),mode='cut')
    for c,key,holder in [(P,'U','Rocker'),(Q,'L','Shin')]:
        self.bearing(n,key,'연결 링크 '+key,'Y',c,-132.1,-1,holder)
        self.cyl(n,'Y',-138.6,-143.7,c,8.38,'cut')
