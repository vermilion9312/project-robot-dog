"""Low-profile carrier for an enclosed shoulder. Unit in mm."""
from leg import *
def roof(self):
    self.group='Hip';self.stage=5;n='P17_Cowl'
    self.plan(n,'어깨 내부 가드',BK,'Y',1,(0,-35,28))
    from shapely.geometry import Polygon
    def rounded(ps,r):return list(Polygon(ps).buffer(-r,quad_segs=4).buffer(r,quad_segs=4).exterior.coords)[:-1]
    # Thin inner surround. External silhouette now comes from the fixed shell.
    outline=[(-66,42),(-62,44.45),(42,44.45),(53,39),(59,26),(66.5,-9),(65,-19),(61,-22),(43,-22),(27,-18.5),(-50,-18.5),(-57,-16),(-61,-6),(-66,28)]
    window=[(-60,31),(-55,38),(39,38),(47,34),(51,26),(54,2),(48,-9),(36,-12),(-39,-12),(-46,-6)]
    out=rounded(outline,3);inn=rounded(window,5)
    self.shape(n,'Y',-100.6,-96.6,out,inn)
    self.bevel(n,'Y',-100.6,inn,.75)
    self.cyl(n,'Y',-102,-96,K0,11.55,'cut')
    # Taper outside face away from the inner radius of the fixed upper rim.
    self.shape(n,'X',-72,72,[(-107,-3),(-100.6,-3),(-98.65,44.45),(-98.35,50),(-107,50)],mode='cut')
    self.shape(n,'Z',42.45,44.45,rect((-4.5,-74.5),116,48.2,6),mode='join')
    self.shape(n,'Z',41,46,rect((-6,-76),87,17,7),mode='cut')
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
        self.sleeve(item,'Y',-100.6,-104.2,q,5.04,1.75)
        self.rim(item,'Y',-104.2,shift(q,-5.04),.42)
        self.cyl(item,'Y',-102.6,-105,q,3.7,'cut')
        self.screw('Shield'+tag,'외곽 가드와 내피','Y',q,-102.6,1,12)
    n='P11_Bridge';self.plan(n,'내부 고정 브리지',BK,'Z',1,(0,0,45))
    self.shape(n,'Z',44.45,46.45,arcslot((0,-64),(43,-64),12.4),arcslot((10,-64),(33,-64),5.0))
    self.rim(n,'Z',46.45,(21.5,-57.8),.55)
    for a in [H,K]:
        self.cyl(n,'Z',43,49,(a.cx,-64),1.75,'cut')
        self.screw('Roof'+a.id,'내부 고정 브리지','Z',(a.cx,-64),46.45,-1,10)
