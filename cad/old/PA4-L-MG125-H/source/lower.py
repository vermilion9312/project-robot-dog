"""FR PA4-L reduction stage output. Millimetres in the original PA4-L leg frame.
M2 16 mm PCD drives the H and K output gears. The indexed P14 and P05
shoulders capture the concentric bellcrank. Open-backed shells leave the
painted face continuous, with transverse stitches joining the edge flanges.
"""
from leg import *
from shapely.geometry import Polygon, Point, box as clip
from shapely.ops import unary_union

def outline(poly):
    return list(poly.simplify(.125).exterior.coords)[:-1]

class Lower(Machine):
    def lower(self):
        self.thigh(); self.rocker(); self.blade(); self.linkage(); self.caps()
        return self
    def joint_face(self,n,a,seat,L):
        p=a.p(0,0)
        self.cyl(n,'Y',-101.,-126.,p,5.2,'cut')
        for i,q in enumerate(plus(p,8)):
            self.cyl(n,'Y',-101,-125,q,1.125,'cut')
            self.cyl(n,'Y',seat,-125,q,2.25,'cut')
            key=hornkey(a,i)
            b='B_'+key
            self.register(b,f'M2×{L} 둥근머리 · {a.name} 출력 기어',MET,'bolt',(0,-74,0),length=L)
            top=seat-1.05
            self.cyl(b,'Y',seat,top,q,1.9)
            self.c('solid.fillet',body=b,edges=[pos('Y',top,shift(q,1.9))],radius=.65,name='Head_'+key)
            self.cyl(b,'Y',seat-.15,seat+L,q,.97,'join')
            self.shape(b,'Y',top-.2,top+.7,hexagon(q,1.30),mode='cut')
            self.bolts.append(dict(id=b,axis=[0,1,0],top=pos('Y',top,q),length=L,
                                   head_height=1.05,receiver=self.tapped[key],grip=-101.6-seat,head_type='M2 low button'))
    def thigh(self):
        self.group='Thigh';self.stage=6
        n='P14_Hub'
        self.plan(n,'동축 로커 슬리브',IV,'Y',-1,(0,-25,0))
        self.cyl(n,'Y',-101.6,-103.6,H0,14.3)
        self.cyl(n,'Y',-103,-111.7,H0,12,'join')
        self.rim(n,'Y',-103.6,shift(H0,14.3),.6)
        for q in plus(H0,8):self.cyl(n,'Y',-101,-114,q,1.125,'cut')
        self.cyl(n,'Y',-101,-114,H0,5.2,'cut')
        for a in np.arange(4)*pi/2+pi/4:
            self.cyl(n,'Y',-101,-114,(8.5*cos(a),8.5*sin(a)),2.3,'cut')
        n='P05_Thigh'
        self.plan(n,'광폭 3리브 허벅지',C,'Y',1,(0,-49,0))
        u=uframe(H0,N);L=hypot(*N)
        pts=[(-14.5,0),(-10,-11),(0,-15.2),(20,-14.6),(31,-14.4),(52,-16.7),(73,-15.6),(94,-13),(L,-11),(L+8,-7),(L+11,0),(L+8,7),(L,11),(89,14.5),(65,20.5),(44,22.1),(24,19.5),(0,15.8),(-11,11)]
        a=[u(*p) for p in pts]
        spline(self,n,-123.6,-113.6,a)
        roundEdge(self,n,-123.6,a[0],1.24)
        roundEdge(self,n,-113.6,a[0],.65)
        self.cyl(n,'Y',-114.2,-111.7,H0,12,'join')
        self.cyl(n,'Y',-115.9,-125,H0,11.45,'cut')
        self.joint_face(n,H,-114.1,20)
        self.hs(n,'NAxle','Y',N,-123.6,1)
        # 1.2 mm skin, 2.1 mm edge webs and 2.2 mm ribs. Keep both bearing lands.
        pocket=Polygon(pts).buffer(-2.1,join_style='mitre').difference(Point(0,0).buffer(13.5)).difference(Point(L,0).buffer(5.5))
        for lo,hi in [(6,32),(34.2,57),(59.2,83),(85.2,111)]:
            bay=pocket.intersection(clip(lo,-40,hi,40)).buffer(-1.2,join_style='mitre').buffer(1.2,quad_segs=3)
            self.shape(n,'Y',-122.4,-113.,[u(*v) for v in outline(bay)],mode='cut')
        self.shape(n,'Y',-118.7,-110.,rect((-25,-45),150,185),ring(H0,13.35),ring(N,5.25),mode='cut')
        trace=chain(cubic((23,11),(37,19),(60,15),(90,6),18),
                    cubic((90,6),(94,4),(94,1),(89,1),6),
                    cubic((89,1),(61,3),(43,12),(26,6),16),
                    cubic((26,6),(21,5),(19,9),(23,11),6))
        line=[u(*p) for p in trace]
        self.plan('P09_ThighInlay','허벅지 곡선 띠',O,'Y',-1,(0,-62,0))
        self.shape('P09_ThighInlay','Y',-124.1,-123.6,line)
    def rocker(self):
        self.group='Crank';self.stage=6;n='P15_Crank'
        self.plan(n,'K 편심 구동 레버',BK,'Y',-1,(28,-32,10))
        self.shape(n,'Y',-101.6,-109.6,ring(K0,11.45))
        self.shape(n,'Y',-103.5,-109.6,arcslot(K0,A,9.2),mode='join')
        self.cyl(n,'Y',-105,-113.1,A,5.1,'join')
        self.joint_face(n,K,-108.1,14)
        self.hs(n,'AAxle','Y',A,-113.1,1)
        self.group='Rocker';n='P07_Rocker'
        self.plan(n,'Ø11 받침 일체형 삼각 로커',O,'Y',1,(-12,-37,20))
        self.cyl(n,'Y',-113.35,-103.85,H0,14.05)
        # A triangulated web transfers both reversing knee loads.
        for q,r in [(B,4.9),(P,6.65)]:
            self.shape(n,'Y',-113.1,-109.8,arcslot(H0,q,7.0),mode='join')
            self.cyl(n,'Y',-113.1,-105.1,q,r,'join')
        self.shape(n,'Y',-113.1,-109.5,arcslot(B,P,4.2),mode='join')
        self.cyl(n,'Y',-102,-114,H0,12.18,'cut')
        # The U bearing centre sits 22.5 mm outboard of this root. Widen
        # the tapped land and roll the root into the 11 mm post.
        self.cyl(n,'Y',-111,-132.1,P,5.5,'join')
        roundEdge(self,n,-113.1,shift(P,5.5),.95)
        self.hs(n,'UAxle','Y',P,-132.1,1)
        self.hs(n,'BAxle','Y',B,-113.1,1)
        self.group='Coupler';self.stage=7;n='P16_Coupler'
        self.plan(n,'검은 연결 링크',BK,'Y',-1,(23,-65,19))
        self.shape(n,'Y',-113.6,-120.4,arcslot(A,B,14.6))
        roundEdge(self,n,-120.4,shift(A,7.3),.65)
        self.shape(n,'Y',-115.7,-124,arcslot(lin(A,B,.38),lin(A,B,.62),6),mode='cut')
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
        self.plan(n,'광폭 3리브 종아리와 발판',C,'Y',-1,(0,-54,-24))
        tip=(50,-155);phi=degrees(atan2(5,12))

        # The solid curves in plan all the way to a rounded nose past the sole.
        # Trim the contact datum only after crowning the two sides, leaving a flat seat.
        blade=[(-62,-86),(-51,-85),(-41,-90.2),(-33,-93.4),(-4,-99.1),(28,-111.3),(51,-131.2),(62,-150),(60,-156),(46,-164),(38,-160),(24,-148),(-10,-133.2),(-39,-122.6),(-55,-115),(-67,-108),(-71,-100),(-69,-92)]
        spline(self,n,-124.1,-132.1,blade)
        roundEdge(self,n,-132.1,blade[1],1.35)
        roundEdge(self,n,-124.1,blade[1],.7)
        self.shape(n,'Y',-123,-133,[(14,-170),(86,-140),(96,-164),(24,-194)],mode='cut')
        self.cyl(n,'Y',-124.1,-132.1,N,13.15,'join')
        self.shape(n,'Y',-124.1,-132.1,arcslot(N,Q,18.6),mode='join')
        self.hs(n,'LAxle','Y',Q,-132.1,1)
        self.cyl(n,'Y',-130.1,-133,N,12.45,'cut')
        self.shape(n,'Y',-130.1,-133,arcslot(N,Q,15.4),mode='cut')
        self.bearing(n,'N','무릎','Y',N,-123.6,-1,'Thigh')
        # Restore the raised land at Q so the collar sits at the same plane as U.
        # A dedicated clearance annulus in the bonded bezel fits around it.
        self.shape(n,'Y',-129.8,-132.1,ring(Q,4.5),ring(Q,2),mode='join')
        stripe=chain(cubic((-39,-104),(-18,-111),(30,-117),(45,-143),19),
            cubic((45,-143),(48,-147),(42,-150),(40,-148),7),
            cubic((40,-148),(20,-122),(-15,-119),(-41,-110),18),
            cubic((-41,-110),(-45,-109),(-44,-102),(-39,-104),7))
        # Four short bays with 2.2 mm cross-ties under the 1.2 mm outer skin.
        hollow=Polygon(blade).buffer(-2.1,join_style='mitre')
        for lo,hi in [(-45,-23),(-20.8,0),(2.2,22),(24.2,44)]:
            bay=hollow.intersection(clip(lo,-165,hi,-77)).buffer(-1.3,join_style='mitre').buffer(1.3,quad_segs=3)
            self.shape(n,'Y',-130.9,-123.65,outline(bay),mode='cut')
        self.shape(n,'Y',-128.1,-123.0,rect((-5,-117),195,140),
                   ring(N,10.1),ring(Q,4.85),rect((53,-150),24,17),mode='cut')
        self.stage=8
        b='P12_Bezel'
        self.plan(b,'무릎과 레버의 빨간 베젤',O,'Y',-1,(-15,-68,-20))
        self.cyl(b,'Y',-130.3,-131.45,N,11.4)
        self.shape(b,'Y',-130.3,-131.45,arcslot(N,Q,14.8),mode='join')
        self.cyl(b,'Y',-130,-135,N,8.6,'cut')
        self.cyl(b,'Y',-130,-133,Q,4.95,'cut')
        self.plan('P13_Inlay','종아리 빨간 인레이',O,'Y',-1,(8,-68,-16))
        spline(self,'P13_Inlay',-132.1,-132.5,stripe)
        roundEdge(self,'P13_Inlay',-132.5,stripe[2],.22)
        roundEdge(self,b,-131.45,shift(N,8.6),.48)
        roundEdge(self,b,-131.45,shift(Q,4.95),.8)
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
        # Through bores reduce pad mass, leaving elastomer webs under the strap.
        for d in (-4.25,4.25):
            self.cyl(shoe,'Y',-123,-139,plane(d,-5.9),3.2,'cut')
        self.button('Toe','발 패드 탭','Y',bolt,-134.4,1,8)
    def caps(self):
        self.stage=10
        self.group='Thigh'
        self.plan('P20_HCover','허벅지 출력축 캡',IV,'Y',1,(0,-94,0))
        self.sleeve('P20_HCover','Y',-122.6,-123.45,H0,11.3,5.2)
        self.shape('P20_HCover','Y',-122.9,-120.5,ring(H0,11.3),ring(H0,10.4),mode='join')
        self.group='Crank'
        self.plan('P21_KCover','무릎 출력축 캡',BK,'Y',1,(0,-94,0))
        self.sleeve('P21_KCover','Y',-109.6,-110.4,K0,10.98,5.2)
    def linkage(self):
        self.group='Link';self.stage=9
        u=uframe(P,Q)
        n='P08_Link109'
        self.plan(n,'109 mm 무릎 링크 · 8×6 보강형',C,'Y',-1,(-28,-72,0))
        # Solid section centred on the MR105 races at Y=-135.6.
        # Keep the inboard running clearance and the original M3 stack.
        half,eye=4.,8.
        self.shape(n,'Y',-132.6,-138.6,arcslot(P,Q,2*half))
        for p in (P,Q):
            self.cyl(n,'Y',-132.6,-140.9,p,eye,'join')
        root=sqrt(eye**2-half**2)
        self.c('solid.fillet',body=n,radius=4.,
               edges=[pos('Y',-135.6,u(x,y)) for x in (root,109.-root) for y in (-half,half)])
        for q,key,station in [(P,'U','Rocker'),(Q,'L','Shin')]:
            self.group='Link'
            self.cyl(n,'Y',-132,-142,q,4.3,'cut')
            self.cyl(n,'Y',-133.6,-142,q,5.04,'cut')
            self.cyl(n,'Y',-137.6,-142,q,5.35,'cut')
            self.tube(key+'_Outer','MR105ZZ 외륜','bearing',AL,'Y',q,-133.6,-137.6,5,3.12,(0,-70,0))
            self.group=station
            self.tube(key+'_Inner','MR105ZZ 내륜','bearing',MET,'Y',q,-133.6,-137.6,3.04,2.5,(0,-70,0))
            self.tube(key+'_Sleeve','기성 부싱 d3 D5 L3','bearing',AU,'Y',q,-134.1,-137.1,2.475,1.525,(0,-66,0))
            for i,x in enumerate([-132.1,-137.6]):
                self.tube(key+'_Thin'+str(i+1),'ZC-A3615 알루미늄 심 Ø6×1.5','washer',AL,'Y',q,x,x-1.5,3,1.5,(0,-23-29*i,0))
            self.button(key+'Axle','긴 링크 축','Y',q,-139.1,1,12,False)

