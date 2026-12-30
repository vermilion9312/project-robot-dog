"""A nose module. All optical boards are packaging references pending supplier drawings.
Developable R600.15 tinted PVC screen. White pixels in the CAD are virtual lit areas.
"""
from drive import *


CX, R = -398., 600.
VISOR_Z = 20.
INK = '#0a0f17'
GLASS = '#132743'
PIXEL = '#e0f6ff'

def arc_panel(m,n,prof,r0,r1):
    # Parallel circular surfaces yield a one-axis bend from flat stock.
    m.shape(n,'X',190,248,prof)
    m.cyl(n,'Z',-40,64,(CX,0),r1,'intersect')
    m.cyl(n,'Z',-42,61,(CX,0),r0,'cut')

def optics(self):
    # The chin's adhesive strip follows the same constant-radius tooling.
    chin='F18_Chin'
    self.plan(chin,'전면 레드 립 · 접착식',RED,'Z',1,(100,0,-23))
    arc_panel(self,chin,rect((0,-12.45),182,3.6,1.3),R+.2,R+2.6)
    self.stage=8
    def part(name,label,color,explode=100):
        g=6 if name.startswith('PCB_OLED_') else 3 if name.startswith('PCB_ToF_') else 12 if name=='PCB_Camera' else 3 if name=='F09_Optic' else 0
        self.register(name,label,color,'pcb',(explode,0,0),g=g)
        return name
    # Nominal module envelopes. Back access remains open for the wiring loom.
    for s,side in [(-1,'R'),(1,'L')]:
        b=part('PCB_OLED_'+side,'OLED '+side+' · 28×27 장착 가정','#175452',41)
        self.shape(b,'X',190.1,191.7,rect((s*53,VISOR_Z),28,27,1))
        screen=part('PCB_OLEDglass_'+side,'OLED '+side+' · 표시 영역',INK,56)
        self.shape(screen,'X',191.7,193.4,rect((s*53,VISOR_Z),23,13,1))
    for y,key in [(-63,'R'),(0,'F'),(63,'L')]:
        x=192 if y else 194
        b=part('PCB_ToF_'+key,'VL53L1X '+key+' · 모듈 외곽 가정','#165870',36)
        self.shape(b,'X',x-1.9,x-.3,rect((y,-5.1),20,14,1))
        lens=part('PCB_Range_'+key,'거리 센서 '+key+' · 차광창',INK,60)
        self.shape(lens,'X',x-.3,x+1.1,rect((y,-5.1),16.8,9.2,1.8))
    b=part('PCB_Camera','카메라 마운트 · 25×25 가정','#153338',34)
    self.shape(b,'X',192.1,193.7,rect((0,VISOR_Z),25,25,1))
    barrel=part('PCB_Barrel','카메라 · 렌즈 경통',BK,73)
    self.cyl(barrel,'X',193.7,203.1,(0,VISOR_Z),10.45)
    self.rim(barrel,'X',203.1,(10.45,VISOR_Z),.65)
    self.cyl(barrel,'X',201.5,205,(0,VISOR_Z),8.3,'cut')
    rim=part('PCB_Rim','카메라 · 렌즈 링',AL,77)
    self.sleeve(rim,'X',201.5,202.9,(0,VISOR_Z),8.25,7.4)
    lens=part('PCB_Lens','카메라 · 광학부',GLASS,82)
    self.cyl(lens,'X',201.5,202.7,(0,VISOR_Z),7.35)
    pupil=part('PCB_Pupil','카메라 · 렌즈 중앙',INK,86)
    self.cyl(pupil,'X',202.7,202.85,(0,VISOR_Z),4.9)
    # Black mask is shown optically opaque in CAD. Pixel marks depict the lit display.
    screen=part('F09_Optic','흑투명 PVC 0.30T · 카메라 구멍 Ø22.8',INK,120)
    arc_panel(self,screen,rect((0,VISOR_Z),200,31,7),R+.15,R+.45)
    self.cyl(screen,'X',189,208,(0,VISOR_Z),11.4,'cut')
    for s,side in [(-1,'R'),(1,'L')]:
        eye=part('PCB_Pixels_'+side,'OLED '+side+' · 점등 표현',PIXEL,122)
        arc_panel(self,eye,arcslot((s*43.5,18.1),(s*62.5,21.9),3.6),R+.47,R+.57)
    self.stage=1


