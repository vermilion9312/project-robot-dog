from leg import *
from forms import Forms, test
from frame import DECK, SOLE, ROOF, TOP, sizes, midholes, endholes, lidholes, xform, rails
def rail(self,s):
    self.stage=1;right=s<0
    n='F03_Right' if right else 'F04_Left'
    self.plan(n,('우측' if right else '좌측')+' 라운드 일체형 프레임',C,'X',1,(0,s*67,0))
    # Cross-section in YZ; a continuous arch over the top rolls into the side.
    p=lambda x,z:[x*s,z]
    self.c('sketch.create',plane='YZ',name=n+'Arc',offset=-42)
    def line(v,*qs):self.c('sketch.line',points=[p(*pt) for pt in (v,*qs)],infer=False)
    def via(u,v,w):self.c('sketch.arc.three_point',start=p(*u),through=p(*v),end=p(*w))
    via((60.5,46.7),(72,49.7),(85,48.1))
    via((85,48.1),(96.5,42),(101,30))
    via((101,30),(103,8),(101,-14))
    via((101,-14),(98.4,-18.9),(92,DECK))
    line((92,DECK),(60,DECK),(60,-13.55),(88,-13.55))
    via((88,-13.55),(93.9,-10.5),(95.5,-5.55))
    line((95.5,-5.55),(95.5,30))
    via((95.5,30),(92,40.5),(82,45.2))
    via((82,45.2),(71,46.7),(60.5,43.9))
    line((60.5,43.9),(60.5,46.7))
    self.c('sketch.constraint.fix',entities=['a'+str(i) for i in range(1,8)]+['l'+str(i) for i in range(1,6)],fixed=True)
    self.c('sketch.finish')
    self.c('solid.extrude',distance=92,**self.style(n,'new'))
    for x in (-37.5,45.5):
        self.shape(n,'X',x-1.35,x+1.35,xform([(63,-14),(68,-11.5),(93.5,2),(93.5,24),(70,42),(64,45.9),(97,40),(97,-14)],s),mode='join')
    for i,pt in enumerate(rails,1):
        if pt[1]*s>0:
            key='Splice'+str(i)
            self.hs(n,key,'Z',pt,DECK,1);self.pan_screw(key,'좌우 프레임 결합','Z',pt)
    # Open the inside of the lower flange while preserving the four insert seats.
    for x in (-19.5,1.5,25.5):
        self.shape(n,'Z',-19.58,-12.5,rect((x,s*76.5),11,29,2),mode='cut')
    from shapely.geometry import Polygon
    opening=[(-38,-14),(26,-14),(46,35.5),(-18,35.5)]
    def panel(r):return list(Polygon(opening).buffer(-9,quad_segs=5).buffer(r,quad_segs=5).exterior.coords)[:-1]
    self.shape(n,'Y',s*97.6,s*107,panel(9),mode='cut')
    for x,z in [(-29,27),(40,0)]:
        self.shape(n,'Y',s*97.9,s*107,arcslot((x-3,z-7),(x+3,z+7),6.5),mode='cut')
    n='F05_FasciaR' if right else 'F06_FasciaL'
    self.plan(n,'볼록 매립 패널 · 0.25 mm 접착층',BK,'Y',s,(0,s*94,0))
    self.shape(n,'Y',s*97.85,s*105,panel(8.52))
    self.cyl(n,'X',-70,70,(-s*31,10),132.8,'intersect')
def bumper(self,a):
    self.stage=1;front=a==1
    n='F07_Bow' if front else 'F08_Stern'
    self.plan(n,'유선형 앞 범퍼' if front else '유선형 뒤 범퍼',C,'X',a,(67*a,0,0))
    self.bow(n,a)
    for i,p in enumerate(endholes(a)):
        key='End'+sizes(a)+str(i+1)
        self.hs(n,key,'Z',p,DECK,1);self.pan_screw(key,'범퍼 하부','Z',p)
        self.hs(n,'Post'+sizes(a)+str(i+5),'Z',p,ROOF,-1)
    n='F09_Optic' if front else 'F10_Service'
    self.plan(n,'센서창 패널' if front else '서비스 패널',BK,'X',a,(95*a,0,0))
    self.shape(n,'X',a*226.25,a*228.7,rect((0,11.5),107.1,24.1,9.55))
    self.soften(n,[a*228.7,0,23.55],1.15)
    if front:self.shape(n,'X',a*227.35,a*230,arcslot((-26,11.5),(26,11.5),10),mode='cut')
    else:
        for y in range(-24,25,8):self.shape(n,'X',a*225,a*230,arcslot((y-1.7,6.9),(y+1.7,16.1),3.4),mode='cut')

def lid(self,a):
    # Single-piece R320 shell. The underside is concentric except for full
    # anchor lands at each end. The inside relief keeps the existing XY seats.
    self.stage=11;front=a==1
    n='F11_Hood' if front else 'F12_Trunk'
    self.plan(n,'전면 일체형 레드 커버' if front else '후면 일체형 레드 커버',O,'Z',1,(a*40,0,86))
    outline=xform([(65.5,-43),(198,-43),(218.6,-32),(218.6,32),(198,43),(65.5,43)],a)
    holes=lidholes(a)
    self.rounded(n,'Z',ROOF,56,outline,5.3)
    self.crown(n,52.2,320,'intersect')
    f=52.2-320+sqrt(320**2-43**2)
    self.soften(n,[a*140,43,f],1.7)
    # 2.05 mm nominal skin. Shallow return ribs behind both anchor edges.
    self.crown(n,50.15,320,'cut',min(84*a,204*a),max(84*a,204*a))
    for u,x in [(75.5,16),(211.8,15.1)]:
        self.shape(n,'Z',44,49.7,rect((a*u,0),x,31,2.7),mode='cut')
    for i,p in enumerate(holes,3):
        self.cyl(n,'Z',42,59,p,1.76,'cut')
        self.cyl(n,'Z',47.25,58,p,4.05,'cut')
        self.button('Post'+sizes(a)+str(i),'일체형 커버와 몸통','Z',p,47.25,-1,8)
    # Opposed pairs of rounded swept vents follow the taper of the nose.
    for u in [101,188]:
        for j in [-1,1]:
            self.shape(n,'Z',44,56,arcslot((a*u,j*6),(a*(u-7 if front else u+7),j*31),3.2),mode='cut')
