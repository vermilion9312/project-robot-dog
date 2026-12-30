from leg import *
from forms import Forms, test
from frame import DECK, SOLE, ROOF, TOP, sizes, midholes, endholes, lidholes, xform, rails
def rail(self,s):
    self.stage=1;right=s<0
    n='F03_Right' if right else 'F04_Left'
    self.plan(n,('우측' if right else '좌측')+' 라운드 일체형 프레임',C,'X',1,(0,s*67,0))
    # Cross-section in YZ; a continuous arch over the top rolls into the side.
    p=lambda x,z:[x*s,z]
    self.c('sketch.create',plane='YZ',name=n+'Arc',offset=-50)
    def line(v,*qs):self.c('sketch.line',points=[p(*pt) for pt in (v,*qs)],infer=False)
    def via(u,v,w):self.c('sketch.arc.three_point',start=p(*u),through=p(*v),end=p(*w))
    via((60.5,46.7),(84,49.7),(103,48.1))
    via((103,48.1),(114.5,42),(119,30))
    via((119,30),(121,8),(119,-14))
    via((119,-14),(116.4,-18.9),(110,DECK))
    line((110,DECK),(71,DECK),(71,-13.55),(105,-13.55))
    via((105,-13.55),(110,-10.5),(112.5,-5.55))
    line((112.5,-5.55),(112.5,30))
    via((112.5,30),(109,39),(99,43))
    via((99,43),(80,44.3),(60.5,42.3))
    line((60.5,42.3),(60.5,46.7))
    self.c('sketch.constraint.fix',entities=['a'+str(i) for i in range(1,8)]+['l'+str(i) for i in range(1,6)],fixed=True)
    self.c('sketch.finish')
    self.c('solid.extrude',distance=100,**self.style(n,'new'))
    for x in (-43.5,43.5):
        self.shape(n,'X',x-2,x+2,xform([(73,-14),(79,-9),(103,4),(103,22),(76,40),(66,43.6),(112,39),(112,-14)],s),mode='join')
    for i,pt in enumerate(rails,1):
        if pt[1]*s>0:
            key='Splice'+str(i)
            self.hs(n,key,'Z',pt,DECK,1);self.pan_screw(key,'좌우 프레임 결합','Z',pt)
    from shapely.geometry import Polygon
    opening=[(-46,-14),(25,-14),(46,35.5),(-25,35.5)]
    def panel(r):return list(Polygon(opening).buffer(-9,quad_segs=5).buffer(r,quad_segs=5).exterior.coords)[:-1]
    self.shape(n,'Y',s*114,s*125,panel(9),mode='cut')
    for x,z in [(-38,27),(38,0)]:
        self.shape(n,'Y',s*114.35,s*125,arcslot((x-3,z-7),(x+3,z+7),6.5),mode='cut')
    n='F05_FasciaR' if right else 'F06_FasciaL'
    self.plan(n,'볼록 매립 패널 · 0.25 mm 접착층',BK,'Y',s,(0,s*94,0))
    self.shape(n,'Y',s*114.25,s*123,panel(8.52))
    self.cyl(n,'X',-70,70,(-s*13,10),132.8,'intersect')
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

def curved(self,n,a):
    def f(y):return 52.2-320+sqrt(320**2-y*y)
    self.crown(n,52.2,320,'intersect')
    self.soften(n,[a*140,59.9,f(59.9)],1.45)
    self.crown(n,49.8,320,'cut',min(84*a,198*a),max(84*a,198*a))
def lid(self,a):
    self.stage=11;front=a==1
    n='F11_Hood' if front else 'F12_Trunk'
    self.plan(n,'아치형 전방 커버' if front else '아치형 전원부 커버',C,'Z',1,(a*40,0,86))
    outline=xform([(65.5,-59.9),(198,-59.9),(218.6,-40),(218.6,40),(198,59.9),(65.5,59.9)],a)
    holes=lidholes(a)
    self.rounded(n,'Z',ROOF,56,outline,5.3)
    curved(self,n,a)
    for i,p in enumerate(holes,3):
        self.cyl(n,'Z',42,59,p,1.76,'cut')
        self.button('Post'+sizes(a)+str(i),'아치 프레임과 상판','Z',p,bridge_seat(p),-1,12)
    # A broad, shallow recessed well, vents tucked into the two ends.
    for u in [108,176]:
        self.shape(n,'Z',42,60,arcslot((a*u,-25),(a*u,25),4.3),mode='cut')
    n='F14_TrussF' if front else 'F15_TrussR'
    self.plan(n,'전면 곡면 브리지' if front else '후면 곡면 브리지',O,'Z',1,(a*40,0,110))
    u=71 if front else 65.8
    pts=xform([(u,-45),(u+17,-54),(185,-54),(217.5,-37),(217.5,37),(185,54),(u+17,54),(u,45),(u+1.2,0)],a)
    void=xform([(90,-26),(118,-43),(175,-43),(201,-26),(201,26),(175,43),(118,43),(90,26)],a)
    self.rounded(n,'Z',45.8,61,pts,9)
    self.rounded(n,'Z',44,62,void,15,'cut')
    self.crown(n,56.85,320,'intersect')
    self.crown(n,52.2,320,'cut')
    r=lambda y:56.85-320+sqrt(320**2-y*y)
    self.soften(n,[[a*140,54,r(54)],[a*140,43,r(43)]],1.25)
    for p in holes:
        # Cut entirely into the R320 crown. The outer face is never built up.
        self.cyl(n,'Z',44,60,p,1.76,'cut')
        self.cyl(n,'Z',bridge_seat(p),60,p,4.05,'cut')
def bridge_seat(p):
    return 51.55 if abs(p[1])>35 else 51.90
def service(self):
    n='F13_Spine';self.stage=11
    self.plan(n,'중앙 아치 해치',BK,'Z',1,(0,0,124))
    self.shape(n,'Z',ROOF,56,rect((0,0),130,119.8,8))
    self.crown(n,52.2,320,'intersect')
    self.soften(n,[0,59.9,52.2-320+sqrt(320**2-59.9**2)],1.45)
    self.crown(n,48.6,320,'cut',-59,59)
    for a in [-1,1]:
        for i,p in enumerate(midholes(a),1):
            self.cyl(n,'Z',45.3,48.45,p,4.48,'join')
            self.cyl(n,'Z',42,56,p,1.76,'cut')
            self.screw('Post'+sizes(a)+str(i),'점검 덮개','Z',p,TOP,-1,10)
if __name__=='__main__':
    for what in sys.argv[1:]:
        m=Forms();globals()[what](m,*([1] if what!='service' else []));test(m,'test_'+what)



