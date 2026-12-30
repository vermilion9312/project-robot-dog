"""Coaxial supported output. The radial slot is in the arm, not the servo horn."""
from leg import *
def base(self):
    self.group='Base';self.stage=1
    n='P01_Dock';ax='X'
    self.plan(n,'벌림축 양단 지지대',C,'X',1,(-45,8,0))
    def box(a,b,u,v,y=0,w=30,mode='join'):
        self.shape(n,ax,a,b,rect((y,.5*(u+v)),w,v-u),mode=mode)
    box(-1.05,42.8,-21.55,-13.45,mode='new')
    box(-1.05,7.45,-15,43.55)
    box(7,35.45,-15,-5.95)
    box(7,35.45,35.85,43.55)
    box(6.8,23.,-10,38,12.85,4.3)
    box(9.5,19.1,35,45,-7,19,'cut')
    box(42.6,44.65,-19.6,-15.4,0,6)
    self.cyl(n,ax,-2,9,(0,13.2),9.3,'cut')
    self.hs(n,'RAxle',ax,(0,R_ZERO),-1.05,1)
    feet=[(-8.4,-17.45),(8.4,-17.45)]
    for i,q in enumerate(feet):self.hs(n,'Post'+str(i+1),ax,q,42.8,-1)
    for i,(s,t) in enumerate(R.ears()):self.hs(n,gripkey(R,i),ax,(t,D_ZERO-s),35.45,-1)
    for j,q in enumerate([(4.2,-9),(4.2,9),(24.6,-9),(24.6,9)]):
        k='Foot'+str(j+1)
        self.hs(n,k,'Z',q,-21.55,1)
        self.pan_screw(k,'몸통과 벌림 베이스','Z',q)

    # Install after all four MG996R ears are secured. The register takes transverse shear.
    self.stage=3
    n='P23_Carrier'
    self.plan(n,'탈착식 앞축 받침',C,'X',-1,(38,0,0))
    box(42.8,53.05,-21.55,-12.55,mode='new')
    box(45.98,53.05,-14,1.85,0,24.4)
    box(42.45,44.95,-19.8,-15.2,0,6.4,'cut')
    self.hs(n,'VAxle',ax,(0,R_ZERO),53.05,-1)
    for i,q in enumerate(feet):
        self.cyl(n,ax,42,54,q,1.75,'cut')
        self.cyl(n,ax,49.15,54,q,3.8,'cut')
        self.button('Post'+str(i+1),'앞축 받침',ax,q,49.15,-1,12)

def arms(self):
    self.stage=10;ax='X';pivot=(0,R_ZERO);pin=(0,D_ZERO+ECC)
    for drive in (True,False):
        self.group='Hip'
        n='P03_Drive' if drive else 'P04_Idler'
        face=53.55 if drive else -1.55;s=1 if drive else -1;tag='D' if drive else 'S'
        self.plan(n,'벌림축 '+('슬롯 암' if drive else '지지 암'),C,ax,s,(55*s,0,0))
        self.shape(n,ax,face,face+s*8.6,ring(pivot,11.15))
        self.shape(n,ax,face,face+s*8.6,[(-43,-15.15),(-32,-15.15),(0,-20.3),(3,0),(-32,15.15),(-43,15.15)],mode='join')
        self.shape(n,ax,face,face+s*8.6,arcslot((-41.5,-10),(-41.5,10),10.8),mode='join')
        for j in [-1,1]:
            q=(-41.5,10*j)
            self.cyl(n,ax,face-s,face+10*s,q,1.76,'cut')
            self.cyl(n,ax,face+s*2.3,face+s*10,q,3.95,'cut')
            self.button('R'+tag+str(1 if j<0 else 2),'벌림 브래킷',ax,q,face+s*2.3,-s,8)
        self.shape(n,ax,face-s,face+10*s,arcslot((-19,-5),(-33,-1),8.2),mode='cut')
        if drive:
            self.shape(n,ax,53.55,65.65,rect((0,17),25,52,4.7),mode='join')
            self.shape(n,ax,53,56.9,rect((0,29),30,41),mode='cut')
            self.shape(n,ax,56,67,rect((0,30.8),14.30,18.6,1.25),mode='cut')
        v=face-.5*s
        self.bearing(n,'V' if drive else 'R','벌림',ax,pivot,v,s,'Base')
        self.cyl(n,ax,v+6.5*s,v+14*s,pivot,8.38,'cut')
    self.group='Slider'
    n='P18_Slider'
    self.plan(n,'편심핀 슬라이더',IV,ax,1,(77,0,0))
    self.shape(n,ax,57.25,65.65,rect(pin,14,12.5,1.65),ring(pin,2.6))
    self.cyl(n,ax,62.90,67,pin,3.8,'cut')
    self.group='Driver'
    for i in range(2):
        self.tube('D_Thin'+str(i+1),'편심핀 간격재 3×6×1.5','washer',AL,ax,pin,53.55+1.5*i,55.05+1.5*i,3,1.55,(42+6*i,0,0))
    self.tube('D_Shim1','편심핀 평와셔 Ø7','washer',AL,ax,pin,56.55,57.05,3.5,1.6,(54,0,0))
    self.tube('D_Sleeve','편심핀 부싱 3×5×6','bearing',AU,ax,pin,57.05,63.05,2.475,1.525,(60,0,0))
    self.button('DPin','감속 편심핀',ax,pin,63.05,-1,12,True,'R_Horn')
