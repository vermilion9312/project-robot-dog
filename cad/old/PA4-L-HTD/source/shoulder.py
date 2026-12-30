"""Swept two-anchor bridge and curved upper shoulder. Unit in mm."""
from leg import *
def roof(self):
    self.group='Hip';self.stage=5;n='P17_Cowl'
    self.plan(n,'어깨 외곽 가드',C,'Y',1,(0,-35,28))
    from shapely.geometry import Polygon
    def rounded(ps,r):return list(Polygon(ps).buffer(-r,quad_segs=4).buffer(r,quad_segs=4).exterior.coords)[:-1]
    outline=[(-69.75,42.8),(-66,46.45),(40,46.45),(55,44.5),(61,39),(69.75,15),(69.75,8),(62,-6),(60,-10),(55,-15),(50,-18),(43,-19.8),(35,-18),(29,-14),(25,-8),(22,-5.2),(19,-6.2),(10,-18),(-46,-18),(-55,-17),(-60,-9),(-69.75,25)]
    window=[(-63,32),(-61,36),(-55,39),(37,39),(48,36.5),(54,29),(54,1),(50,-5),(43,-9),(36,-5),(28,2),(17,2),(6,-12),(-39,-12),(-46,-7)]
    out=rounded(outline,4);inn=rounded(window,5)
    self.shape(n,'Y',-100.6,-97.60,out,inn)
    self.bevel(n,'Y',-100.6,out,1.35)
    self.bevel(n,'Y',-100.6,inn,1.15)
    for p,q,w in [((59.8,29),(64.4,14.4),4.6)]:
        self.shape(n,'Y',-102,-96,arcslot(p,q,w),mode='cut')
    self.cyl(n,'Y',-102,-96,K0,11.55,'cut')
    # The top skin is crowned between the wired inboard edge and the front rim.
    self.shape(n,'Z',42.45,50.4,rect((-6.2,-74.6),120.0,48.6,7),mode='join')
    self.cyl(n,'X',-73,73,(-74.8,-33.5),83.0,'intersect')
    # Sink the two feet of the bridge into a single scalloped saddle.
    self.shape(n,'Z',46.45,51,rect((9.5,-61.6),100.2,29.4,5),mode='cut')
    self.shape(n,'Z',44.85,51,arcslot((-50,-63),(-54,-86),11.6),mode='cut')
    self.shape(n,'Z',44.85,51,arcslot((14,-69),(10,-83),10),mode='cut')
    for a in [H,K]:self.cyl(n,'Z',41,51,(a.cx,-64),1.75,'cut')
    pins=[('H',(-51,-10)),('K',(58.5,7.9))]
    for tag,q in pins:
        self.cyl(n,'Y',-102,-96,q,1.75,'cut')
        self.cyl(n,'Y',-102,-98.80,q,4.05,'cut')
    n='P22_Liner'
    self.plan(n,'케이블 받침 일체형 검정 내피',BK,'Y',1,(0,-16,14))
    contour=rounded([(-65.5,33),(-64,37),(-59,41.85),(40,41.85),(51,38.5),(56,30),(56,2),(61,-4),(64,-13),(62,-18.5),(50,-19),(46,-17),(-48,-16.5),(-56,-15),(-57,-6),(-59,9)],3)
    self.shape(n,'Y',-97.60,-95.65,contour)
    for a in (H,K):
        if a.id=='K':self.shape(n,'Y',-97.60,-95.65,rect((a.cx,9.2),36.6,44,3),mode='join')
        for i,q in enumerate(htd.ears(a)):
            self.cyl(n,'Y',-96.7,-92.1,q,4,'join')
            self.cyl(n,'Y',-98,-91,q,1.76,'cut')
            self.cyl(n,'Y',-98,-95.05,q,3.66,'cut')
            self.button('Clamp'+a.id+str(i+1),'어깨 고정판','Y',q,-95.05,1,8)
    # A narrowed cable tray leaves the K yoke's swept annulus clear.
    self.shape(n,'Y',-97.60,-95.65,rect((-2,-19.1),26,10.5,2),mode='join')
    from fairing import relief
    relief(self,n,-99,-91)
    for q in (H0,K0):self.cyl(n,'Y',-98,-94,q,10.65,'cut')
    # Recessed seams visually separate the two service panels from the actual servo cases.
    for i,(x,z,w,h) in enumerate([(-46,18.7,16.4,31.4),(-26.6,13.6,19.4,35.6),(20.8,22.9,16.4,29.7),(42.1,24,17.7,26.6)]):
        self.shape(n,'Y',-98.2,-96.9,rect((x,z),w,h,2.55),rect((x,z),w-2.6,h-2.6,1.25),mode='cut')
    for x in [-50.3,-41.6,-31.8,-21.4]:
        self.cyl(n,'Y',-98,-96.92,(x,36.8 if x<-35 else 34),1.45,'cut')
    for tag,q in pins:
        self.cyl(n,'Y',-96.6,-89.2,q,5.05,'join')
        self.hs(n,'Shield'+tag,'Y',q,-97.60,1)
        # Open insert: the screw end clears its far face by 0.35 mm inside the 7.2 mm pocket.
        self.button('Shield'+tag,'외곽 가드와 내피','Y',q,-98.80,1,8,False)
    n='P11_Bridge';self.plan(n,'일체형 아치 브리지',O,'Z',1,(0,0,45))
    # Open three-pronged arm with a continuous barrel vault between the mounting pads.
    top=[(-29,-56),(-14.5,-56),(-22,-77),(-17,-82),(-11,-82),
         (-4.8,-56),(9,-56),(3,-77),(5,-82),(21,-82),(32,-73),(37,-56),
         (50,-56),(50,-66),(34,-87),(24,-94),(-29,-94),(-37,-89)]
    top=rounded(top,4)
    self.shape(n,'Z',46.45,59,top)
    self.cyl(n,'X',-70,70,(-87,-19.85),76.2,'intersect')
    self.cyl(n,'X',-70,70,(-87,17.20),34.8,'cut')
    edges=[]
    for a,b in zip(top,top[1:]+top[:1]):
        x,y=lin(a,b,.5)
        edges.append([x,y,-19.85+sqrt(76.2**2-(y+87)**2)])
    self.c('solid.fillet',body=n,edges=edges,radius=1.1,name='P11_cast_radius')
    for a in [H,K]:
        # Preserve the continuous R76.2 arch all the way to the cut edges.
        self.cyl(n,'Z',48.60,58,(a.cx,-64),4.05,'cut')
        self.cyl(n,'Z',45,58,(a.cx,-64),1.75,'cut')
        self.button('Roof'+a.id,'상부 브리지','Z',(a.cx,-64),48.60,-1,12)
