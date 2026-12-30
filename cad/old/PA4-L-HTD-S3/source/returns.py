"""Detachable HTD support plates, return beams and routing envelopes."""
from htd import *
SEATS={'H':(-18.,-46.),'K':(43.5,-26.10)}
def rolls(self,a,drive):
    self.group='Hip';self.stage=5
    n='P03_Drive' if drive else 'P04_Idler'
    s=1 if drive else -1; tag='D' if drive else 'S'
    f=53.55 if drive else -1.55; t=f+s*8.1
    self.plan(n,'벌림축 '+('구동 암' if drive else '보조 혼 지지 암'),SIDE,'X',s,(55*s,0,0))
    self.shape(n,'X',f,t,ring((0,0),15))
    self.shape(n,'X',f,t,[(-41,-16),(-31,-16),(2,-14),(2,14),(-31,16),(-41,16)],mode='join')
    self.shape(n,'X',f,t,arcslot((-39.1,-10),(-39.1,10),10.8),mode='join')
    for j in [-1,1]:
        q=(-39.1,10*j)
        self.cyl(n,'X',f-s,f+10*s,q,1.76,'cut')
        self.cyl(n,'X',f+s*2.45,f+s*10,q,3.95,'cut')
        self.button('R'+tag+str(1 if j<0 else 2),'벌림 암','X',q,f+s*2.45,-s,8)
    self.shape(n,'X',f-s,f+10*s,arcslot((-19,0),(-34,0),9),mode='cut')
    if not drive:
        self.cyl(n,'X',-3.,1.75,(0,0),12.2,'join')
    self.cyl(n,'X',t-1.7*s,t+s,(0,0),10.6,'cut')
    self.shape(n,'X',-18,67,rect((-49,0),11.6,50),mode='cut')
    self.hornfit(n,a,not drive)
def returns(self,a):
    self.group=a.child; self.stage=6
    main='P05_Thigh' if a.id=='H' else 'P15_Crank'
    q=SEATS[a.id];p=a.p(0,0);isH=a.id=='H'
    if not isH:
        # The inward web runs behind the new removable cheek. Only the
        # circular journal and the original A lug cross the cheek plane.
        self.shape(main,'Y',-108.60,-102.10,arcslot(p,(43.45,-22.55),15.8),mode='join')
        self.cyl(main,'Y',-108,-114,p,11.45,'cut')
    # Pocketed return beam, twin wall and radiused end pads. No outer hardware.
    root=-120.65 if isH else -108.60
    shoe=rect(q,19.6,12.6,4.25) if isH else rect(q,19.4,9.5,4.15)
    self.shape(main,'Y',root,-49.8,shoe,mode='join')
    for i in (-1,1):
        self.shape(main,'X',q[0]+i*6.1,q[0]+i*12,arcslot((-62,q[1]),(-99,q[1]),7 if isH else 4.5),mode='cut')
    self.shape(main,'Z',q[1]-7,q[1]+7,arcslot((q[0],-63),(q[0],-99),6.3),mode='cut')
    for j,side in enumerate([-1,1]):
        self.hs(main,a.id+'Tie'+str(j),'Y',shift(q,5*side),-49.8,-1)
    n='P23_HFork' if isH else 'P24_KFork'
    self.plan(n,('허벅지' if isH else '무릎 구동')+' 보조 혼 지지 암',SIDE,'Y',1,(0,54,-9))
    self.shape(n,'Y',-49.8,-43.65,ring(p,12.65))
    self.shape(n,'Y',-49.8,-43.65,arcslot(p,q if isH else (43.45,-22.6),16.0),mode='join')
    self.shape(n,'Y',-49.8,-43.65,shoe,mode='join')
    at=lambda r:tuple(np.array(p)*(1-r)+np.array(q)*r)
    if isH:self.shape(n,'Y',-46.2,-43,arcslot(at(.34),at(.73),7),mode='cut')
    for j,side in enumerate([-1,1]):
        v=shift(q,5*side)
        self.cyl(n,'Y',-51,-43,v,1.75,'cut')
        self.cyl(n,'Y',-46.35,-43,v,3.92,'cut')
        if (a.id,j) in [('H',0),('K',1)]:
            from tether import anchor
            anchor(self,a.id+'Tie'+str(j),v)
        else:self.button(a.id+'Tie'+str(j),'리턴 암','Y',v,-46.35,-1,8)
    self.hornfit(n,a,True)

def wiring(self,R,H,K):
    # 3-wire PH plug and 1.6x4.6 ribbon envelope swept to the loom handoff.
    self.stage=4
    for a in (R,H,K):
        self.group=a.parent
        n=a.id+'_Plug'; d=1 if a.roll else -1
        self.register(n,'PH2.0-3P 플러그 영역',IV,'wire',(0,12,15))
        self.shape(n,a.ax,face(a,12.2),face(a,16.6),a.box(4.55,10.8*d,7.7,8,.55))
        n=a.id+'_Lead'
        self.register(n,'전원·신호선 여유 영역',BK,'wire',(0,12,15))
        if a.roll:
            self.shape(n,'X',face(a,12.1),face(a,16.7),a.box(4.55,22.9,1.65,16.2,.55))
        else:
            def edge(t):
                return [(a.cx-14.8,4.55-t)]+[(a.cx-15-(6.5+t)*sin(v),11.05-(6.5+t)*cos(v)) for v in np.linspace(0,pi/2,13)]+[(a.cx-21.5-t,25)]
            self.shape(n,'Y',-66.5,-61.9,edge(.82)+edge(-.82)[::-1])
            b=a.id+'_Elbow'
            self.register(b,'어깨 안쪽 하네스 출구',BK,'wire',(0,12,15))
            def end(r):
                return [(-55.9-r*cos(v),25+r*sin(v)) for v in np.linspace(0,pi/2,13)]+[(-43.5,25+r)]
            self.shape(b,'X',a.cx-22.32,a.cx-20.68,end(10.6)+end(6)[::-1])

