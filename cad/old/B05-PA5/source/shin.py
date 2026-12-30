"""PA5 lower leg. XZ profiles referenced to the removable tread seat."""
from leg import *


def blade(self):
    self.group='Shin';self.stage=7;n='P06_Shin'
    self.plan(n,'곡선 종아리와 발판',C,'Y',-1,(0,-54,-24))
    tip=(8,-183);phi=degrees(atan2(5,12))
    ex=(12/13,5/13);up=(-5/13,12/13)
    def plane(d,k):
        return tuple(tip[i]+ex[i]*d+up[i]*k for i in range(2))

    # The spine bows forward between the knee collar and the TPU seat.
    # Round both longitudinal edges first, then trim to a flat bearing face.
    outline=[(7.6,93.3),(16.7,90.4),(22.4,81.2),(25.3,69),
             (26.4,55),(24.6,39),(20.7,24),(16.5,10),
             (14.3,-.5),(11,-6),(1,-8),(-9,-6),(-12.5,-.5),
             (-13.5,10),(-10.3,24),(-7.2,39),(-5.3,55),
             (-6.5,69),(-7.4,80),(-2.1,89.9)]
    side=[plane(*p) for p in outline]
    spline(self,n,-124.1,-132.1,side)
    roundEdge(self,n,-132.1,side[1],3.4)
    roundEdge(self,n,-124.1,side[1],1.65)
    self.shape(n,'Y',-123,-133,[plane(d,h) for d,h in
               [(-39,0),(39,0),(39,-26),(-39,-26)]],mode='cut')

    # Common N/Q sketch datums keep the lever, bezel and 109 mm rod aligned.
    self.cyl(n,'Y',-124.1,-132.1,N,14.65,'join')
    self.shape(n,'Y',-124.1,-132.1,arcslot(N,Q,20),mode='join')
    self.hs(n,'LAxle','Y',Q,-132.1,1)
    self.cyl(n,'Y',-130.1,-133,N,12.45,'cut')
    self.shape(n,'Y',-130.1,-133,arcslot(N,Q,16.8),mode='cut')
    self.bearing(n,'N','무릎','Y',N,-123.6,-1,'Thigh')
    self.shape(n,'Y',-129.8,-132.1,ring(Q,5),ring(Q,2),mode='join')

    # 7 mm inlay with rounded ends, 0.32 mm nominal lateral fit and glue gap.
    trace=chain(cubic((7.4,58),(7.9,44),(4.5,31),(.5,20),18),
                cubic((.5,20),(-1,15.2),(5.7,13.4),(7.1,17.8),9),
                cubic((7.1,17.8),(11.1,29),(14.9,44),(14.4,58),18),
                cubic((14.4,58),(14.2,62.7),(7.2,62.7),(7.4,58),9))
    stripe=[plane(*p) for p in trace]
    from shapely.geometry import Polygon
    groove=list(Polygon(stripe).buffer(.32,join_style='mitre').exterior.coords)[:-1]
    self.shape(n,'Y',-130.7,-133,groove,mode='cut')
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

    # PA4 tread, strap, mounting hole and counterbore translate as one set.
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
