"""Single curved red shoulder skin and cable liner. Unit in mm."""
from leg import *
def roof(self):
    self.group='Hip';self.stage=5;n='P17_Cowl'
    self.plan(n,'일체형 곡면 어깨 덮개',O,'Y',1,(0,-35,28))
    from shapely.geometry import Polygon
    def rounded(ps,r):return list(Polygon(ps).buffer(-r,quad_segs=4).buffer(r,quad_segs=4).exterior.coords)[:-1]
    outline=[(-69.75,42.8),(-66,46.45),(40,46.45),(52,44.5),(57,39),(60.7,15),(60.7,8),(60.7,-21.5),(55,-23.4),(44,-21.6),(28,-18),(-46,-18),(-55,-17),(-60,-9),(-69.75,25)]
    window=[(-63,32),(-61,36),(-55,39),(37,39),(48,36.5),(54,29),(54,0),(49,-9),(36,-12),(-39,-12),(-46,-7)]
    out=rounded(outline,4);inn=rounded(window,5)
    self.shape(n,'Y',-100.6,-96.6,out,inn)
    self.bevel(n,'Y',-100.6,out,1.35)
    self.bevel(n,'Y',-100.6,inn,1.15)
    for p,q,w in [((56,29),(57.6,12.2),2.3)]:
        self.shape(n,'Y',-102,-96,arcslot(p,q,w),mode='cut')
    self.cyl(n,'Y',-102,-96,K0,11.55,'cut')
    # The top skin is crowned between the wired inboard edge and the front rim.
    self.shape(n,'Z',42.45,50.4,rect((-6.2,-74.6),120.0,48.6,7),mode='join')
    self.cyl(n,'X',-73,73,(-74.8,-33.5),83.0,'intersect')
    # A 2.5 mm curved roof with a continuous end rim. The reduced
    # M3x8 bolt heads and washers sit below the unbroken R83 crown.
    # The lower half of the cylinder is excluded so the side bezel stays intact.
    for left,right in [(-62.8,-10),(-7.4,50.3)]:
        rim=[(-94.5,41),(-54.6,41)]
        for i in range(19):
            y=-54.6-i*39.9/18
            rim.append((y,-33.5+sqrt(80.5**2-(y+74.8)**2)))
        self.shape(n,'X',left,right,rim,mode='cut')
    for a in [H,K]:
        center=(a.cx,-64)
        self.cyl(n,'Z',42.45,47.5,center,6.15,'join')
        self.cyl(n,'Z',41,51,center,1.75,'cut')
        self.cyl(n,'Z',45.15,51,center,4.05,'cut')
        self.button('Roof'+a.id,'어깨 일체형 덮개','Z',center,45.15,-1,8)
    # Two overhanging lips retain the upper liner edge. Slot width 2.65.
    for x in [-5,37]:
        self.shape(n,'X',x-6,x+6,rect((-92.65,42.9),2.6,6.8,.48),mode='join')
    pins=[('H',(-34,-12)),('K',(55.4,-18.15))]
    for tag,q in pins:
        self.cyl(n,'Y',-102,-96,q,1.75,'cut')
        self.cyl(n,'Y',-102,-98.05,q,4.05,'cut')
    n='P22_Liner'
    self.plan(n,'케이블 받침 일체형 검정 내피',BK,'Y',1,(0,-16,14))
    contour=rounded([(-65.5,33),(-64,37),(-59,41.85),(40,41.85),(51,38.5),(56,30),(56,2),(59,-4),(60.6,-15),(60.5,-22.6),(50,-22.6),(46,-17),(-48,-16.5),(-56,-15),(-57,-6),(-59,9)],3)
    self.shape(n,'Y',-96.6,-94.6,contour)
    # Closed bottom trough, printed on the outward face. Cable bend has 4.5 mm of free space below.
    self.shape(n,'Y',-96.6,-94.6,rect((21.5,-19.1),73,10.5,2),mode='join')
    self.shape(n,'Z',-23.95,-22.05,rect((21.5,-75.25),73,42.7,2.4),mode='join')
    for q in (H0,K0):self.cyl(n,'Y',-98,-94,q,11.55,'cut')
    # Recessed seams visually separate the two service panels from the actual servo cases.
    for i,(x,z,w,h) in enumerate([(-46,18.7,16.4,31.4),(-26.6,13.6,19.4,35.6),(20.8,22.9,16.4,29.7),(42.1,24,17.7,26.6)]):
        self.shape(n,'Y',-97.2,-95.8,rect((x,z),w,h,2.55),rect((x,z),w-2.6,h-2.6,1.25),mode='cut')
    for x in [-50.3,-41.6,-31.8,-21.4]:
        self.cyl(n,'Y',-97,-95.92,(x,36.8 if x<-35 else 34),1.45,'cut')
    for tag,q in pins:
        self.cyl(n,'Y',-95.6,-87.6,q,5.05,'join')
        self.hs(n,'Shield'+tag,'Y',q,-96.6,1)
        # Open insert: the screw end clears its far face by 0.35 mm inside the 7.2 mm pocket.
        self.button('Shield'+tag,'외곽 가드와 내피','Y',q,-98.05,1,8)
