"""PA4-L HTD-S, KSSC 1143 cartridge integrated into the two roll supports."""
from cad import *
from spring_coil import add_coil
XY=(36.,-26.)
NAMES=['P01_Dock','P10_Saddle','P27_Guide','P28_Shoe','R_Coil','R_Stud','R_Stop','R_Nut']
def balancer(self):
    # P01 and P10 are already on their final axes.
    self.stage=3;self.group='Base'
    p=XY;n='P01_Dock'
    self.shape(n,'Z',37.5,44.4,rect((36,-24.7),15.2,17.8,1.6),mode='join')
    # Localized webs keep the spring land flat and transfer reaction to the wall.
    for x in [28.50,42.5]:
        self.shape(n,'X',x,x+1.0,[(-16.9,30.6),(-16.9,38.7),(-26.6,38.7),(-26.6,37.45)],mode='join')
    # Recess the fixed spring seat by 3 mm, keeping the central guide boss at Z=37.5.
    self.cyl(n,'Z',37.,40.5,p,6.85,'cut')
    self.cyl(n,'Z',37.5,41.,p,4.15,'join')
    self.cyl(n,'Z',36.3,45,p,1.75,'cut')
    self.cyl(n,'Z',41.,45,p,3.32,'cut')
    self.rim(n,'Z',44.4,(39.32,-26.),.25)
    # Circular cam about an axis parallel to the abduction shaft. Shoe underside
    # is tangent to the true R6 crown at every roll angle. The through-slot
    # clears the stationary sleeve under rotation and lets the guide slide in.
    self.group='Hip';n='P10_Saddle'
    self.shape(n,'X',28.4,43.6,[(-36.7,-9.7),(-20.25,-9.7),(-20.25,-7.85),(-31.9,-7.85),(-34.35,-5.85),(-36.7,-4.65)],mode='join')
    self.cyl(n,'X',28.4,43.6,(-26.,-13.),6.,'join')
    self.shape(n,'X',27.5,44.5,[(-34.4,-22.),(-17.,-22.),(-17.,-3.),(-20.25,-3.),(-20.25,-9.7),(-34.4,-9.7)],mode='cut')
    self.shape(n,'Z',-12,-3,arcslot((36.,-27.35),(36.,-24.65),7.8),mode='cut')
    # Head-down guide print orientation. A through M3 tension member keeps
    # the assembly captured even if a spring is unloaded during maintenance.
    self.group='Base'
    n='P27_Guide'
    self.plan(n,'벌림 스프링 고정 가이드 · Ø6 통과부',C,'Z',-1,(0,0,62))
    self.cyl(n,'Z',-13.5,37.5,p,3.)
    self.cyl(n,'Z',26.5,37.5,p,4.15,'join')
    self.rim(n,'Z',26.5,(40.15,-26),.65)
    self.rim(n,'Z',-13.5,(39.,-26),.35)
    self.cyl(n,'Z',-14,38,p,1.73,'cut')
    n='P28_Shoe'
    self.plan(n,'벌림 스프링 수평 슬라이드 슈',C,'Z',1,(0,0,-42))
    self.cyl(n,'Z',-7.,-5.,p,7.1)
    self.cyl(n,'Z',-5.5,2.5,p,4.15,'join')
    self.rim(n,'Z',2.5,(40.15,-26.),.35)
    self.rim(n,'Z',-7.,(43.1,-26.),.32)
    self.cyl(n,'Z',-8.,4.,p,3.30,'cut')
    self.rim(n,'Z',-7.,(39.3,-26.),.20)
    self.register('R_Coil','KSSC 1143 · 벌림 보조 압축 스프링',AU,'spring',(0,-34,36))
    add_coil(self,'R_Coil',p,-5.,45.5,12.,1.4,18)
    n='R_Stud'
    self.register(n,'M3×60 육각 소켓 볼트 · 가이드 심재',MET,'guide',(0,0,102))
    self.cyl(n,'Z',41.,44.,p,2.75)
    self.rim(n,'Z',44.,(38.75,-26.),.2)
    self.cyl(n,'Z',-19.,41.5,p,1.49,'join')
    self.rim(n,'Z',-19.,(37.49,-26.),.24)
    self.shape(n,'Z',42.55,44.5,hexagon(p,2.52,pi/6),mode='cut')
    self.tube('R_Stop','M3 대형 평와셔 · 3.2×10×1','guide',MET,'Z',p,-14.5,-13.5,5.,1.6,(0,0,-54))
    n='R_Nut'
    self.register(n,'M3 나일론 풀림방지 너트 · 대변 5.5',AL,'guide',(0,0,-72))
    self.shape(n,'Z',-17.3,-14.5,hexagon(p,5.5,pi/6))
    self.cyl(n,'Z',-18.5,-17.1,p,2.67,'join')
    self.rim(n,'Z',-18.5,(38.67,-26.),.32)
    self.cyl(n,'Z',-19.,-14.,p,1.51,'cut')
if __name__=='__main__':
    from modules import emit
    from leg import Machine
    emit(Machine().blanks(),NAMES,'Balance')

