"""Swept two-anchor bridge and curved upper shoulder. Unit in mm."""
from leg import *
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
    # The top skin is crowned between the wired inboard edge and the front rim.
    self.shape(n,'Z',42.45,50.4,rect((-6.2,-74.6),120.0,48.6,7),mode='join')
    self.cyl(n,'X',-73,73,(-74.8,-33.5),83.0,'intersect')
    # Sink the two feet of the bridge into a single scalloped saddle.
    self.shape(n,'Z',46.45,51,rect((9.5,-61.6),100.2,29.4,5),mode='cut')
    self.shape(n,'Z',44.85,51,arcslot((-50,-63),(-54,-86),11.6),mode='cut')
    self.shape(n,'Z',44.85,51,arcslot((14,-69),(10,-83),10),mode='cut')
    for a in [H,K]:self.cyl(n,'Z',41,51,(a.cx,-64),1.75,'cut')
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
        # Keep the full 2 mm land. A 4.1 mm cup buries the washer and socket.
        self.sleeve(item,'Y',-100.6,-106.7,q,5.04,1.75)
        self.rim(item,'Y',-106.7,shift(q,-5.04),.42)
        self.cyl(item,'Y',-102.6,-107.7,q,3.95,'cut')
        self.screw('Shield'+tag,'외곽 가드와 내피','Y',q,-102.6,1,12)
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
        # Local pads protect the socket even at the low end of the vault.
        # Ø8 counterbore, 4.45 deep, original 4 mm load path below.
        self.cyl(n,'Z',49.2,54.9,(a.cx,-64),5.6,'join')
        self.rim(n,'Z',54.9,(a.cx+5.6,-64),.28)
        self.cyl(n,'Z',50.45,58,(a.cx,-64),4,'cut')
        self.cyl(n,'Z',45,58,(a.cx,-64),1.75,'cut')
        self.screw('Roof'+a.id,'상부 브리지','Z',(a.cx,-64),50.45,-1,14)
