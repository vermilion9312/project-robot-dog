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
# The two reference pictures specify planar PCB envelopes, lead pitch
# and glass height. Local features without callouts are estimates in HEAD.md.
TOF=-7.10
EAR=10.
TOF_FRONT=194.20
TOF_BACK=TOF_FRONT-1.60
TOF_SMD=1.70
TOF_PINS=TOF-3.50
OLED_PINS=32.35
OLED_GLASS_W=25.70
OLED_GLASS_H=19.10
OLEDPAD=10.50
PIN6=(-2.5,-1.5,-.5,.5,1.5,2.5)
PIN4=(-1.5,-.5,.5,1.5)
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
        pocket(y,VISOR_Z,27.20,28.40,191.8,6.35,5.15)
        m.shape(BOW,'X',191.9,204,rect((y,VISOR_Z),25.6,15.6,1.25),mode='cut')
    for y,_ in TILES:
        # Locators engage only the two projecting ears, with no M2 fasteners.
        # Short round pins leave a 0.45 mm recess inside the nominal PCB.
        for t in (-1,1):
            p=(y+t*EAR,TOF)
            m.cyl(BOW,'X',TOF_FRONT,202.8,p,2.80,'join')
            m.cyl(BOW,'X',TOF_FRONT-1.15,TOF_FRONT+.20,p,1.05,'join')
        m.shape(BOW,'X',194.35,205,rect((y,-5.1),11.4,8.2,1.1),mode='cut')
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
        u,v=(y-EAR,TOF),(y+EAR,TOF)
        if s:
            # Lower crossmember clears the 13.5 wide OLED flex notch.
            i,o=s*43.,s*63.5
            beam([a,(i,31.1),(i,8.9),(s*49.8,5.15),(s*61.,5.15),
                  (o,8.9),(o,31.1)],3.40)
            beam([(s*49.8,5.15),(s*53.,TOF),b],3.30)
            beam([(s*61.,5.15),(s*73.,TOF),(s*70.,-14.9),b],3.30)
        else:
            beam([a,(5,27),(-4,9),u,(-9.,-14.5),b],4.)
            beam([(-4,9),(7.5,3),v,(9.,-14.5),b],3.5)
        poly=unary_union(rails).simplify(.08,preserve_topology=True)
        assert poly.geom_type=='Polygon'
        m.shape(n,'X',CLAMP-PLATE,CLAMP,*outline(poly),*[ring(p,1.76) for p in pp])
        for y0,z in (u,v):
            m.cyl(n,'X',CLAMP-.18,TOF_BACK-.25,(y0,z),2.36,'join')
        # D flats keep the pads off rear chips even at full locating-pin play.
        m.shape(n,'X',189.92,192.60,rect((y,TOF),16.4,6.),mode='cut')
        if s:
            # Round the flex exit past the sloping inner branch as well.
            m.shape(n,'X',187.8,190.3,rect((53.*s,10.25),12.6,5.9,.56),mode='cut')
            for y0 in [i,o]:
                for z in (8.9,31.1):
                    m.shape(n,'X',CLAMP-.2,189.95,rect((y0,z),4.40,3.6,.60),mode='join')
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
        b=part('PCB_OLED_'+side,'OLED '+side+' · 4핀 26.5×27.7 하단 홈형','#145991',27,4.0)
        # The screen PCB has four corner holes and a centered flex relief.
        edge=[(y+dy,VISOR_Z+dz) for dy,dz in
              [(-13.25,-13.85),(-6.75,-13.85),(-6.75,-11.05),
               (6.75,-11.05),(6.75,-13.85),(13.25,-13.85),
               (13.25,13.85),(-13.25,13.85)]]
        self.shape(b,'X',190.2,191.8,edge,
                   *[ring((y+2.54*k,OLED_PINS),.51) for k in PIN4],
                   *[ring((y+j*OLEDPAD,VISOR_Z+k*11.1),1.20)
                     for j in (-1,1) for k in (-1,1)])
        screen=part('PCB_OLEDglass_'+side,'OLED '+side+' · 유리와 하단 FPC',INK,33,1.)
        self.shape(screen,'X',191.8,193.8,rect((y,VISOR_Z),OLED_GLASS_W,OLED_GLASS_H,.3))
        # Bent flex envelope includes the folded return on the back side.
        self.shape(screen,'Y',y-5.35,y+5.35,
                   [(191.85,10.60),(191.85,8.42),(189.60,8.42),
                    (189.60,11.60),(189.2,11.60),(189.2,8.02),
                    (192.25,8.02),(192.25,10.60)],mode='join')
    for y,key in TILES:
        b=part('PCB_ToF_'+key,'VL53L1X '+key+' · V2 6핀 25×10 양쪽 귀형','#24262d',27,1.)
        # Six leads across the bottom. The 25 mm length includes both ears.
        self.shape(b,'X',TOF_BACK,TOF_FRONT,rect((y,TOF),15.60,10.),
                   *[ring((y+2.54*k,TOF_PINS),.51) for k in PIN6])
        self.shape(b,'X',TOF_BACK,TOF_FRONT,arcslot((y-EAR,TOF),(y+EAR,TOF),5.),mode='join')
        for k in (-1,1):
            self.cyl(b,'X',TOF_BACK-.5,TOF_FRONT+.5,(y+k*EAR,TOF),1.50,'cut')
        # Reserve the rear component strip between the pin row and top edge.
        self.shape(b,'X',TOF_BACK-TOF_SMD,TOF_BACK+.1,
                   rect((y,TOF+1.13),14.85,6.9,.45),mode='join')
        lens=part('PCB_Range_'+key,'VL53L1X '+key+' · 송수광 패키지',INK,33)
        self.shape(lens,'X',TOF_FRONT,TOF_FRONT+1.56,rect((y,-5.1),4.9,2.5,.18))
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
