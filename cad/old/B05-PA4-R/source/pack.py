"""A · CNHL S220403BK. Centre of the four M3 mounts is (0,0), +X forward.
Dimensions in mm. The XT60 and XH volumes are removable routing proxies.
"""
from cad import rect,ring,arcslot,BK,C,IV,O,AU
from frame import ROOF,midholes,sizes
from leg import O
import math

PACK=(79.,33.,26.)             # seller nominal. Manufacturer 77 x 33 x 26
BED=16.7
SEAM=50.25
TOP=56.7
R=420.
def skin(y):return TOP-R+math.sqrt(R*R-y*y)

def service(self):
    # One-piece suspended ABS/PLA cradle with the same four heatset posts as F13.
    # Put structural load on the keel standoffs only; do not sit on PCB headers.
    self.stage=11
    n='F13_Spine'
    self.plan(n,'상부 배터리 받침 · 기존 네 기둥 체결',C,'Z',1,(0,0,88))
    self.shape(n,'Z',ROOF,60,rect((0,0),98,119.8,6))
    self.crown(n,TOP,R,'intersect')
    self.soften(n,[0,59.9,skin(59.9)],2.35)
    # Clearance for the rear shoulder cover passing the battery tray.
    for s in (-1,1):
        self.shape(n,'Z',42,62,rect((-47,s*55),10,23,1.2),mode='cut')
    self.shape(n,'Z',14.8,46,rect((0,0),90.8,85.8,5),mode='join')
    self.shape(n,'Z',BED,61,rect((0,0),87,82,3.2),mode='cut')
    self.shape(n,'Z',SEAM,60,rect((0,0),92,90,5),mode='cut')
    for a in (-1,1):
        for i,p in enumerate(midholes(a),1):
            self.cyl(n,'Z',43,58,p,1.76,'cut')
            self.cyl(n,'Z',47.25,60,p,4.10,'cut')
            self.button('Post'+sizes(a)+str(i),'배터리 받침 매립','Z',p,47.25,-1,8)
        # A solid mounting pillar beside the pack, keyed to both floor and end wall.
        p=(a*35,-a*29)
        self.cyl(n,'Z',15.8,50.2,p,5.65,'join')
        self.hs(n,'Hatch'+sizes(a),'Z',p,50.2,-1)
        # Short guide cheeks. Keep both ends open for the detachable plugs.
        for x in (-24,24):
            self.shape(n,'Z',16,24.6,rect((x,a*22.3),17,2.6,1),mode='join')
        # Strap openings and one rear harness transfer port per side.
        self.shape(n,'Z',13,18.5,rect((0,a*21.9),18,3.8,1.55),mode='cut')
        self.shape(n,'Z',13,18.5,rect((23,a*31),10,11,2),mode='cut')
    # Pocket the flange between mounts. Keep a continuous web around every bolt.
    for side in (-1,1):
        self.shape(n,'Z',42,50.25,rect((0,51.55*side),52,12.35,3),mode='cut')

        for gy in (-30.7,30.7):
            self.shape(n,'Z',12,33.7,rect((side*44.3,gy),5,11,2),mode='cut')
    # Lift-off curved lid. A bottom relief clears the pack but leaves a solid grip.
    self.stage=12
    n='F16_Hatch'
    self.plan(n,'배터리 교환 덮개 · 전후 M3 두 곳',BK,'Z',1,(0,0,205))
    self.shape(n,'Z',SEAM,60,rect((0,0),91.2,89.2,4.6))
    self.crown(n,TOP,R,'intersect')
    self.soften(n,[0,44.6,skin(44.6)],1.25)
    self.shape(n,'Z',49,53.55,rect((0,0),83,43,4),mode='cut')
    for a in (-1,1):
        p=(a*35,-a*29)
        self.cyl(n,'Z',49,58,p,1.76,'cut')
        self.cyl(n,'Z',52.45,60,p,4.1,'cut')
        self.button('Hatch'+sizes(a),'배터리 덮개 매립','Z',p,52.45,-1,8)
    self.shape(n,'Z',49,52.8,rect((0,33),49,13,4),mode='cut')
    for side in (-1,1):
        self.shape(n,'Z',49,52.8,rect((side*22,-33),10,13,3),mode='cut')
    self.shape(n,'Z',52.25,60,rect((0,-32),29,12,5.4),mode='cut')
    n='F17_Grip'
    self.plan(n,'배터리 덮개 손잡이 테두리 · 접착',O,'Z',1,(0,0,233))
    self.shape(n,'Z',52.45,55.75,rect((0,-32),28.4,11.4,5.1),rect((0,-32),24,7,2.9))
    self.soften(n,[[0,-37.7,55.75],[0,-35.5,55.75]],.6)
    self.stage=11
    tag='BAT_Pack'
    self.register(tag,'CNHL S220403BK 3S 2200 mAh · 79 × 33 × 26',BK,'battery',(0,0,143))
    x,y,z=PACK
    self.shape(tag,'Z',BED,BED+z,rect((0,0),x,y,3))
    self.soften(tag,[[0,y/2,BED],[0,y/2,BED+z]],1.35)
    # 15 mm webbing shown in its closed state, through both slots under the tray.
    # Open the strap before lifting the pack. No terminal is attached to the lid.
    tag='BAT_Strap'
    self.register(tag,'15 mm 배터리 고정띠 · 양쪽 슬롯 관통',O,'strap',(0,-67,127))
    self.shape(tag,'X',-7.5,7.5,rect((0,28.55),44.8,30.7,2.0),rect((0,28.55),42.8,28.7,1.0))
    # Rounded swept wire centre lines are represented by the open routing channels.
    for tag,label,col,cy,l,w,h in [('XT60','XT60 결합부 · 배치용',AU,-32.3,34,16.5,10),
                                   ('XH','JST-XH 4핀 · 배치용',IV,31,12,13,6)]:
        self.register('BAT_'+tag,label,col,'wire',(0,cy*1.9,121))
        self.shape('BAT_'+tag,'Z',BED,BED+h,rect((-10,cy),l,w,1.3))
