"""Replaceable optical stack on F07. Local coordinates are (Y,Z) viewed from +X.
The CAD includes the PCB seats, rear plates and tapped screw stock. Vendor
electronics are mechanical proxies, with the assembly datums in HEAD.md.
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


# The two front posts stop at X187.65. The retaining plates start at 188.05.
BOW='F07_Bow'
CLAMP=189.65
PLATE=1.60
DRILL=7.60
CZ=21.5
XC=189.90
YC,ZC=.639,CZ-6.946
TOF=-5.608
SIDES=[(-1,'R'),(1,'L')]
TILES=[(-63.,'R'),(0.,'F'),(63.,'L')]
PLATES=[
    ('F20_Eye_R',-1,[(-43.,39.),(-53.,-16.3)]),
    ('F21_Centre',0,[(0.,36.),(0.,-16.3)]),
    ('F20_Eye_L',1,[(43.,39.),(53.,-16.3)])]

def face(m):
    # Individual corner blocks leave solder pads and wire exits open. The
    # shallow pocket in each set forms a common forward stop and four fences.
    def pad(x,y,z,w,h):
        m.shape(BOW,'X',x,202.8,rect((y,z),w,h),mode='join')
    def pocket(y,z,w,h,seat,arm,rise):
        for j in [-1,1]:
            for k in [-1,1]:
                pad(190.10,y+j*(w/2+1.35-arm/2),z+k*(h/2+1.35-rise/2),arm,rise)
        m.shape(BOW,'X',188.9,seat,rect((y,z),w,h),mode='cut')
    for s,_ in SIDES:
        y=s*53.
        pocket(y,VISOR_Z,27.70,27.70,191.8,6.5,4.9)
        m.shape(BOW,'X',191.9,204,rect((y,VISOR_Z),25.6,15.6,1.25),mode='cut')
    for y,_ in TILES:
        pocket(y,TOF,18.58,13.50,192.30,3.95,4.1)
        m.shape(BOW,'X',192.45,205,rect((y,-5.1),12.6,9.4,1.35),mode='cut')
    # The Sense needs side stops on the forward face of its daughterboard.
    # A lip at the main PCB would block the preassembled expansion board.
    for j in (-1,1):
        pad(190.12,YC+j*9.94,ZC,1.4,13.6)
        pad(XC+5.43,YC+j*7.58,ZC+2.18,1.36,2.20)
        pad(190.12,YC+j*8.47,ZC+11.51,2.45,1.4)
        pad(190.12,YC+j*7.95,ZC-12.18,2.3,1.38)
    for n,s,pp in PLATES:
        for p in pp:
            m.cyl(BOW,'X',CLAMP,202.65,p,3.28,'join')
    m.cyl(BOW,'Z',-34,58,(CX,0),R,'intersect')
    # Black bezel surrounds the real small lens. Film seats around its OD.
    m.cyl(BOW,'X',199.38,203.60,(0,CZ),10.72,'join')
    m.cyl(BOW,'X',198,205,(0,CZ),6.60,'cut')
    for i,p in enumerate([p for n,s,pp in PLATES for p in pp],1):
        key='Optic'+str(i)
        m.cyl(BOW,'X',CLAMP-.30,CLAMP+DRILL,p,m.pilot_radius,'cut')
        m.tapped[key]=BOW
        m.frame_taps.append(dict(key=key,part=BOW,p=pos('X',CLAMP,p),s=unit('X',1),
            metric='M3',depth=DRILL,through=False,kind='tap',socket_depth=None))

def clamps(m):
    # The plates bottom on the posts, never on glass or a lens barrel.
    # Relief under the arms is deliberate, only the small lands face the PCBs.
    for j,(n,s,pp) in enumerate(PLATES):
        m.plan(n,'헤드 후면 고정판 · '+('중앙' if not s else '우' if s<0 else '좌'),
               '#b44032','X',-1,(-54,0,0))
        a,b=pp
        rails=[Point(p).buffer(3.7,quad_segs=8) for p in pp]
        def beam(path,width):
            rails.append(LineString(path).buffer(width/2,quad_segs=4))
        y=s*63.
        u,v=(y-6.85,TOF),(y+6.85,TOF)
        if s:
            # Open top header recess, two edges, fork down either side of ToF.
            i,o=s*44.,s*64.
            beam([a,(i,31),(i,9),(o,9),(o,30.8)],3.4)
            beam([(i,9),(s*56.15,TOF),b],3.3)
            beam([(o,9),(s*69.85,TOF),(s*69.85,-13.7),b],3.3)
        else:
            beam([a,(5,27),(-4,9),u,b],4.0)
            beam([(-4,9),(6.85,3),v,(7,-14),b],3.5)
        poly=unary_union(rails).simplify(.08,preserve_topology=True)
        assert poly.geom_type=='Polygon'
        m.shape(n,'X',CLAMP-PLATE,CLAMP,*outline(poly),*[ring(p,1.76) for p in pp])
        for y0,z in (u,v):
            m.shape(n,'X',CLAMP-.2,191.03,rect((y0,z),2.72,3.15,.45),mode='join')
        if s:
            for y0 in [i,o]:
                for z in (9,31):
                    m.shape(n,'X',CLAMP-.2,189.95,rect((y0,z),3.,3.,.55),mode='join')
        for k,p in enumerate(pp):
            key='Optic'+str(2*j+k+1)
            m.button(key,'헤드 고정판','X',p,CLAMP-PLATE,1,8,False,BOW)
            m.meta['B_'+key]['g']=.646

def optics(self):
    face(self)
    chin='F18_Chin'
    self.plan(chin,'전면 레드 립 · 접착식',RED,'Z',1,(100,0,-23))
    arc_panel(self,chin,rect((0,-12.45),182,3.6,1.3),R+.2,R+2.6)
    self.stage=8
    def part(name,label,color,explode=100,g=0.):
        self.register(name,label,color,'pcb',(explode,0,0),g=g)
        return name
    for s,side in SIDES:
        y=s*53.
        b=part('PCB_OLED_'+side,'SSD1306 '+side+' · 0.96형 4핀 27×27','#175452',27,4.0)
        self.shape(b,'X',190.2,191.8,rect((y,VISOR_Z),27,27,.65),
                   *[ring((y+2.54*k,32.),.51) for k in (-1.5,-.5,.5,1.5)])
        screen=part('PCB_OLEDglass_'+side,'OLED '+side+' · 유리 외곽',INK,33,1.)
        self.shape(screen,'X',191.8,193.8,rect((y,VISOR_Z),24.8,18.,.75))
    for y,key in TILES:
        b=part('PCB_ToF_'+key,'Pololu 3415 · VL53L1X '+key,'#165870',27,.5)
        self.shape(b,'X',191.28,192.30,rect((y,TOF),17.78,12.7,.5),
                   *[ring((y+2.54*k,TOF-5.08),.508) for k in range(-3,4)],
                   *[ring((y+6.35*k,TOF+3.81),1.092) for k in (-1,1)])
        lens=part('PCB_Range_'+key,'VL53L1X '+key+' · 송수광 패키지',INK,33)
        self.shape(lens,'X',192.30,193.86,rect((y,-5.1),4.9,2.5,.18))
    # Seeed 113991115. USB up. Convert vendor datums to the common optical axis.
    def cam(id,label,col,x0,x1,dy,dz,w,h,r=0,g=0.):
        b=part('PCB_'+id,label,col,26,g)
        self.shape(b,'X',XC+x0,XC+x1,rect((YC+dy,ZC+dz),w,h,r))
        return b
    cam('Camera','XIAO ESP32S3 Sense · 113991115 무헤더','#154e48',0,1.25,0,0,17.78,20.955,.45,3.)
    cam('CamShield','ESP32-S3 · 실드',AL,1.25,3.25,0,-1.53,12.6,10.6,.3)
    cam('CamUSB','USB-C · 상향',MET,1.25,4.46,0,8.35,8.94,7.3,.4)
    cam('CamJoin','보드 간 접속부',BK,1.25,4.18,0,-8.3,6.0,2.6,.25)
    cam('CamBoard','Sense 카메라 확장 기판','#184842',4.18,5.43,0,-3.44,17.78,15.367,.3,1.5)
    cam('CamFPC','FPC 커넥터',IV,5.43,7.43,0,-7.275,16.28,5.25,.35)
    cam('CamSD','microSD 장착 여유',AL,5.43,8.50,-.8,6.06,11.2,15.06,.4,1.)
    cam('CamFlex','카메라 플렉스 굴곡 공간','#af7132',8.50,9.01,-YC,2.4,5.96,11.6,.3)
    cam('CamSeat','카메라 패키지 · 8.5각',BK,9.01,10.40,-YC,6.946,8.5,8.5,.5)
    barrel=part('PCB_Barrel','카메라 경통 · 외접 Ø7.85',BK,35,1.)
    self.cyl(barrel,'X',XC+10.40,203.1,(0,CZ),3.925)
    rim=part('PCB_Rim','렌즈 링',MET,36)
    self.sleeve(rim,'X',203.1,203.84,(0,CZ),3.925,3.25)
    lens=part('PCB_Lens','카메라 · 광학부',GLASS,36)
    self.cyl(lens,'X',203.1,203.80,(0,CZ),3.21)
    pupil=part('PCB_Pupil','카메라 · 광축',INK,37)
    self.cyl(pupil,'X',203.80,203.86,(0,CZ),1.7)
    screen=part('F09_Optic','흑투명 PVC 0.30T · 카메라 구멍 Ø22.8',INK,120,3.)
    arc_panel(self,screen,rect((0,VISOR_Z),200,31,7),R+.15,R+.45)
    self.cyl(screen,'X',189,208,(0,CZ),11.4,'cut')
    for s,side in SIDES:
        eye=part('PCB_Pixels_'+side,'OLED '+side+' · 점등 표현',PIXEL,122)
        arc_panel(self,eye,arcslot((s*43.5,18.1),(s*62.5,21.9),3.6),R+.47,R+.57)
    clamps(self)
    self.stage=1
