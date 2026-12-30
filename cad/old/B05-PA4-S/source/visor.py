"""A nose module. All optical boards are packaging references pending supplier drawings.
Developable R225.15 tinted PVC screen. White pixels in the CAD are virtual lit areas.
"""
from leg import *
from frame import DECK, SOLE, ROOF, endholes

CX, R = 28., 225.
VISOR_Z = 20.
INK = '#0a0f17'
GLASS = '#132743'
PIXEL = '#e0f6ff'

def arc_panel(m,n,prof,r0,r1):
    # Parallel circular surfaces yield a one-axis bend from flat stock.
    m.shape(n,'X',214,260,prof)
    m.cyl(n,'Z',-40,64,(CX,0),r1,'intersect')
    m.cyl(n,'Z',-42,61,(CX,0),r0,'cut')

def front(self):
    self.stage=1
    n='F07_Bow'
    self.plan(n,'A형 전면 일체형 곡면 범퍼',C,'X',1,(67,0,0))
    self.shape(n,'X',211.4,258,rect((0,11.45),199,66,15.5))
    self.cyl(n,'Z',-37,65,(CX,0),R,'intersect')
    # Open rear. The steps behind the windows provide flat seating lands.
    for x,w,h,r in [(225,192,60,12),(231,177,60,8),(235,152,60,5),(245,66,60,5)]:
        self.shape(n,'X',205,x,rect((0,11.45),w,h,r),mode='cut')
    for s in (-1,1):
        self.shape(n,'X',209,218.8,rect((s*77,11.45),70,72,2),mode='cut')
    for i,p in enumerate(endholes(1)):
        # Two rear posts tie the brow and chin directly to the original deck and lid.
        self.shape(n,'X',207,217,rect((p[1],11.45),10.6,66,1.8),mode='join')
        key='EndF'+str(i+1)
        self.hs(n,key,'Z',p,DECK,1)
        self.pan_screw(key,'범퍼 하부','Z',p)
        self.hs(n,'PostF'+str(i+5),'Z',p,ROOF,-1)
    # Recesses with a flat perimeter behind each opening for tape or shims.
    for s in (-1,1):
        self.shape(n,'X',230,259,rect((s*53,VISOR_Z),24,14,2),mode='cut')
    self.cyl(n,'X',242,258,(0,VISOR_Z),10.9,'cut')
    for y in (-63,0,63):
        self.shape(n,'X',229,258,rect((y,-5.1),17.5,10,2.1),mode='cut')
    # The chin's adhesive strip follows the same constant-radius tooling.
    chin='F18_Chin'
    self.plan(chin,'전면 레드 립 · 접착식',O,'Z',1,(100,0,-23))
    arc_panel(self,chin,rect((0,-12.45),179,3.6,1.3),R+.2,R+2.6)
    self.stage=8
    def part(name,label,color,explode=100):
        self.register(name,label,color,'pcb',(explode,0,0))
        return name
    # Nominal module envelopes. Back access remains open for the wiring loom.
    for s,side in [(-1,'R'),(1,'L')]:
        b=part('PCB_OLED_'+side,'OLED '+side+' · 28×27 장착 가정','#175452',41)
        self.shape(b,'X',233.1,234.7,rect((s*53,VISOR_Z),28,27,1))
        screen=part('PCB_OLEDglass_'+side,'OLED '+side+' · 표시 영역',INK,56)
        self.shape(screen,'X',234.7,236.4,rect((s*53,VISOR_Z),23,13,1))
    for y,key in [(-63,'R'),(0,'F'),(63,'L')]:
        x=235 if y else 245
        b=part('PCB_ToF_'+key,'VL53L1X '+key+' · 모듈 외곽 가정','#165870',36)
        self.shape(b,'X',x-1.9,x-.3,rect((y,-5.1),20,14,1))
        lens=part('PCB_Range_'+key,'거리 센서 '+key+' · 차광창',INK,60)
        self.shape(lens,'X',x-.3,x+1.1,rect((y,-5.1),16.8,9.2,1.8))
    b=part('PCB_Camera','카메라 마운트 · 25×25 가정','#153338',34)
    self.shape(b,'X',243.1,244.7,rect((0,VISOR_Z),25,25,1))
    barrel=part('PCB_Barrel','카메라 · 렌즈 경통',BK,73)
    self.cyl(barrel,'X',244.7,254.1,(0,VISOR_Z),10.45)
    self.rim(barrel,'X',254.1,(10.45,VISOR_Z),.65)
    self.cyl(barrel,'X',252.5,256,(0,VISOR_Z),8.3,'cut')
    rim=part('PCB_Rim','카메라 · 렌즈 링',AL,77)
    self.sleeve(rim,'X',252.5,253.9,(0,VISOR_Z),8.25,7.4)
    lens=part('PCB_Lens','카메라 · 광학부',GLASS,82)
    self.cyl(lens,'X',252.5,253.7,(0,VISOR_Z),7.35)
    pupil=part('PCB_Pupil','카메라 · 렌즈 중앙',INK,86)
    self.cyl(pupil,'X',253.7,253.85,(0,VISOR_Z),4.9)
    # Black mask is shown optically opaque in CAD. Pixel marks depict the lit display.
    screen=part('F09_Optic','흑투명 PVC 0.30T · 카메라 구멍 Ø22.8',INK,120)
    arc_panel(self,screen,rect((0,VISOR_Z),194,31,7),R+.15,R+.45)
    self.cyl(screen,'X',240,259,(0,VISOR_Z),11.4,'cut')
    for s,side in [(-1,'R'),(1,'L')]:
        eye=part('PCB_Pixels_'+side,'OLED '+side+' · 점등 표현',PIXEL,122)
        arc_panel(self,eye,arcslot((s*43.5,18.1),(s*62.5,21.9),3.6),R+.47,R+.57)
    self.stage=1


def write_template(path):
    """Develop the visor at the film mid-plane. Print landscape A4 at actual size."""
    radius=R+.30
    def developed(y,z):
        return f'{148.5+radius*math.asin(y/radius):.4f},{90-z:.4f}'
    outline=[]
    for y,z,angle in [(90,8.5,0),(-90,8.5,90),(-90,-8.5,180),(90,-8.5,270)]:
        for a in range(angle,angle+91,3):
            outline.append(developed(y+7*cos(radians(a)),z+7*sin(radians(a))))
    camera=[developed(11.4*cos(radians(a)),11.4*sin(radians(a))) for a in range(0,360,2)]
    width=2*radius*math.asin(97/radius)
    svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210">
<rect width="297" height="210" fill="#fff"/>
<g font-family="Malgun Gothic, Noto Sans KR, sans-serif" fill="#24282e">
<text x="20" y="23" font-size="4" font-weight="700" fill="#ae2528">KANGAL  /  B05-PA4-S   +     F09</text>
<text x="20" y="36" font-size="8" font-weight="700">전면 OLED 보호창 전개도</text>
<text x="20" y="46" font-size="4.1">흑투명 PVC 0.30 mm · 폭 {width:.2f} mm × 높이 31 mm · 카메라 구멍 Ø22.8 mm</text>
<text x="148.5" y="66" font-size="4" text-anchor="middle">위쪽</text>
<g stroke="#111" stroke-width=".18" fill="none">
<polygon points="{' '.join(outline)}"/>
<polygon points="{' '.join(camera)}"/>
</g>
<text x="20" y="127" font-size="4.4" font-weight="700">A4 가로 · 실제 크기 100% · 페이지 맞춤 해제</text>
<text x="20" y="137" font-size="3.9">1. 아래 기준선이 100 mm인지 확인합니다. 종이로 먼저 잘라 범퍼와 카메라에 맞춰 봅니다.</text>
<text x="20" y="146" font-size="3.9">2. 필름에 고정한 뒤 외곽선과 가운데 렌즈 구멍만 자릅니다. 양쪽 눈은 표시 영역이므로 뚫지 않습니다.</text>
<text x="20" y="155" font-size="3.9">3. 카메라 중심을 맞춘 뒤 양쪽으로 부드럽게 휘어 붙입니다. 접착층은 0.15 mm를 가정했습니다.</text>
<path stroke="#252b30" stroke-width=".2" d="M20 176h100 M20 173v6 M120 173v6"/>
<text x="70" y="184" font-size="4" text-anchor="middle">100 mm</text>
</g></svg>'''
    Path(path).write_text(svg,encoding='utf8')
