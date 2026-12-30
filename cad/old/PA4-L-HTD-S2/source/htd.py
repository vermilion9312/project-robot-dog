"""HTD-45H. Local depth t=0 at support horn outside flat, +51.8 at main horn.
The purchase models are interface envelopes. See reference/HTD-45H.stp.
+u is the long side of the case, v is the transverse direction.
"""
from kin import *
from math import pi
SPAN=51.8
BACK=46.1-SPAN
SIDE='#33383e'
PLASTIC='#252a30'
IN='M2'
def face(a,t):
    return a.h(BACK+t)
def ears(a):
    return [a.p(z,x) for x in (-14.3,14.3) for z in (-3.7,22)]
def nod(a,q):
    return [(q[0]+7*math.cos(i*pi/4),q[1]+7*math.sin(i*pi/4)) for i in range(8)]
def servo(self,a):
    axis=a.ax;p=a.p(0,0);g=a.id
    h=lambda t:face(a,t)
    self.group=a.parent;self.stage=2 if a.roll else 4
    def part(tag,title,col=BK,kind='servo',w=1):
        n=g+'_'+tag
        self.register(n,a.name+' · '+title,col,kind,self.axisex(axis,w*a.sign*38))
        return n
    n=part('Servo','HTD-45H 외함')
    self.shape(n,axis,h(5.79),h(45.60),a.box(10.035,0,40.07,20.14,1.45))
    self.rim(n,axis,h(45.60),a.p(10.035,10.07),.68)
    self.rim(n,axis,h(5.79),a.p(10.035,10.07),.60)
    # Orange name band on the two lateral faces. Recessed PH ports at the
    # short end and on both sides; keep actual three connector cavities clear.
    for i,d in enumerate((-1,1)):
        tag=part('Band'+str(i+1),'외함 띠','#f98a26')
        self.shape(tag,axis,h(17.4),h(33.4),a.box(10,10.11*d,36.5,.08))
        self.shape(n,axis,h(11.85),h(16.95),a.box(4.55,8.50*d,8.25,4.5),mode='cut')
    self.shape(n,axis,h(11.85),h(16.95),a.box(-8.15,0,5.,8.25),mode='cut')
    for t1,t2,ra,rb,tag in [(4.,5.79,3.75,1.5,'Bearing'),(.1,4,2.945,1.49,'Tail'),(45.6,47.8,4.3,1.5,'Gear')]:
        self.sleeve(part(tag,'보조 지지축' if t1<10 else '출력 보스',SIDE,'servo',-1 if t1<10 else 1),axis,h(t1),h(t2),p,ra,rb)
    self.group=a.child
    self.sleeve(part('Spline','25T 구동축',AU,'horn'),axis,h(47.8),h(51),p,2.93,1.5)
    for rear in [False,True]:
        d=1 if rear else -1;t=0 if rear else SPAN
        tag=part('Idler' if rear else 'Horn','Ø19.5 보조 혼' if rear else 'Ø19.5 구동 혼',PLASTIC,'horn',-d)
        self.shape(tag,axis,h(t),h(t+4*d),ring(p,9.75),ring(p,3.015 if rear else 2.98),
                   *[ring(q,1.) for q in nod(a,p)])
        self.cyl(tag,axis,h(t+.25*d),h(t-.4*d),p,3.8,'join')
        self.cyl(tag,axis,h(t+.36*d),h(t-.7*d),p,3.015 if rear else 1.52,'cut')
        # Washer head retains the idler with 0.15 axial float, no clamp on moving plastic.
        self.group=a.parent if rear else a.child
        tag=part('Retainer' if rear else 'OEM','보조 혼 와셔머리 태핑나사' if rear else '구동 혼 중앙나사',MET,'oem',-d)
        seat=-.55 if rear else SPAN+.4
        self.cyl(tag,axis,h(seat),h(seat-d*1.75),p,3.5 if rear else 2.8)
        self.rim(tag,axis,h(seat-d*1.75),shift(p,3.5 if rear else 2.8),.4)
        self.cyl(tag,axis,h(seat-d*.2),h(seat+(5 if rear else 6)*d),p,1.475,'join')
        for w,l in [(3.2,.68),(.68,3.2)]:
            self.shape(tag,axis,h(seat-d*2),h(seat-d*.83),a.box(0,0,w,l),mode='cut')
        self.group=a.child

def hornfit(self,n,a,rear=False):
    """Four reverse M2x8 pan/button screws per face. Hole IDs at PCD14.
    Mount before fitting horn on shaft, leaving center accessible."""
    ax=a.ax;p=a.p(0,0);s=-a.sign if rear else a.sign
    f=face(a,0 if rear else SPAN)
    self.cyl(n,ax,f-s*.65,f+s*23,p,4.13,'cut')
    for i,q in enumerate(plus(p)):
        key=a.id+('Seat' if rear else 'Disc')+str(i+1)
        self.cyl(n,ax,f-.25*s,f+4.6*s,q,1.60,'cut')
        self.tube('I_'+key,'M2 열압입 인서트 · '+key,'insert',AU,ax,q,f,f+4*s,1.59,1.01,self.axisex(ax,-s*22))
        self.inserts.append(dict(id='I_'+key,part=n,p=pos(ax,f,q),s=unit(ax,s)))
        b='B_'+key
        self.register(b,'M2×8 둥근머리 · '+a.name+(' 지지' if rear else ' 구동'),MET,'bolt',self.axisex(ax,-s*62),length=8)
        top=f-5.05*s;seat=f-4*s
        self.cyl(b,ax,seat,top,q,1.9)
        self.c('solid.fillet',body=b,edges=[pos(ax,top,shift(q,1.9))],radius=.72,name='Button_'+b)
        self.cyl(b,ax,seat-.15*s,f+4*s,q,.97,'join')
        self.shape(b,ax,top-.2*s,top+.68*s,hexagon(q,1.30),mode='cut')
        self.bolts.append(dict(id=b,axis=unit(ax,s),top=pos(ax,top,q),length=8,head_height=1.05,
                              head_type='M2 low button',receiver='I_'+key,grip=4))
def shelf(self,a):
    # Axial insertion, with the lid and both horns off. Capture the motor
    # on all four edges and its back. The front keeper closes after insertion.
    ax=a.ax;h=lambda t:face(a,t)
    self.group=a.parent;self.stage=1 if a.roll else 3
    n='P01_Dock' if a.roll else 'P02_Cradle'
    if a.id!='K':
        self.plan(n,'벌림축 모터 포켓' if a.roll else '어깨 2축 모터 포켓',SIDE,ax,a.sign,(-45,8,0) if a.roll else (0,29,0))
    # Connect the pair before the second bay is formed.
    if a.id=='K':
        self.shape(n,ax,h(1.4),h(37.7),rect((21.5,35.4),21,9.7,1.7),mode='join')
    height=64 if a.roll else 59.45
    fg=42.30
    self.shape(n,ax,h(1.1),h(fg),a.box(42.45-height*.5,0,height,35.5 if a.roll else 36.6,3.9),mode='join' if a.id=='K' else 'new')
    self.shape(n,ax,h(5.50),h(45),a.box(10,0,40.64,20.8,.95),mode='cut')
    # rear center relief. Aperture below Z=10 follows the flange.
    self.cyl(n,ax,h(-1),h(6.25),a.p(0,0),10.6,'cut')
    # axial lightening tunnel above the servo body
    for d in [-1,1]:
        self.shape(n,ax,h(-.1),h(43),a.box(35.9,d*10.2,5.5,8.5,2.),mode='cut')
    if a.roll:
        # Keep bottom mounting feet and fasteners identical to PA4-L.
        self.shape(n,ax,h(-2.8),h(36),a.box(-18.15,0,6.8,29.7,1.9),mode='join')
        for j,(x,t) in enumerate([(4.2,-9),(4.2,9),(24.6,-9),(24.6,9)]):
            self.hs(n,'Foot'+str(j+1),'Y',(x,t),-21.55,1)
            self.pan_screw('Foot'+str(j+1),'몸통과 벌림 베이스','Y',(x,t))
    else:
        self.hs(n,'Roof'+a.id,'Z',(a.cx,-64),42.45,-1)
    for i,q in enumerate(ears(a)):
        self.hs(n,'Clamp'+a.id+str(i+1),ax,q,h(fg),-a.sign)
    # Locate the plug from outside the cage. Mirrored route R exits inboard,
    # H towards -X and K through the gap at x=21.5.
    d=1 if a.roll else -1
    self.shape(n,ax,h(9.4),h(19.4),a.box(4.55,d*14,11.2,14,1.15),mode='cut')
    if a.id=='K':
        # The support tongues sweep behind both pods. Keep the fixed
        # shoulder spine between their axes, above the lower sector.
        self.shape(n,'Y',-42.75,-56.4,rect((21.5,15.5),22.1,30,3),mode='join')
        self.cyl(n,'Y',-93.4,-88.4,(58.5,7.9),5.55,'cut')
        from fairing import relief
        relief(self,n,-94,-50)
        for q in (H0,K0):self.cyl(n,'Y',-42,-56.5,q,13.4,'cut')
        for j,q in enumerate(BACK_PINS):self.hs(n,'Back'+str(j+1),'Y',q,-42.75,-1)
    if a.roll:
        n='P25_Lock'
        self.plan(n,'벌림 모터 전면 고정판',SIDE,ax,1,(41,0,4))
        self.shape(n,ax,h(fg),h(47.18),a.box(10,0,53.8,35.5,3.9))
        self.shape(n,ax,h(40),h(45.84),a.box(10,0,40.64,20.8,.95),mode='cut')
        self.cyl(n,ax,h(41),h(48),a.p(0,0),10.85,'cut')
        for i,q in enumerate(ears(a)):
            self.cyl(n,ax,h(41),h(49),q,1.75,'cut')
            self.cyl(n,ax,h(45.15),h(49),q,3.25,'cut')
            self.button('ClampR'+str(i+1),'벌림 고정판',ax,q,h(45.15),-1,8,False)
BACK_PINS=[(x,z) for x in (15,28) for z in (5.6,16.6)]
def saddle(self):
    self.stage=3;self.group='Hip';n='P10_Saddle'
    self.plan(n,'벌림축 안쪽 브리지',SIDE,'Y',1,(0,16,0))
    self.shape(n,'Y',-42.75,-35.5,rect((26,1.75),55.1,39.5,4))
    for i,p in enumerate(BACK_PINS):
        self.cyl(n,'Y',-44,-35,p,1.75,'cut')
        self.cyl(n,'Y',-39.65,-35,p,3.93,'cut')
        self.button('Back'+str(i+1),'어깨 연결 블록','Y',p,-39.65,-1,8)
    for side,x,d in [('D',53.55,-1),('S',-1.55,1)]:
        for j in [-1,1]:self.hs(n,'R'+side+str(1 if j<0 else 2),'X',(-39.1,j*10),x,d)

