from surface import *
def panel(self,n,a,op=False):
    # The inlay follows the 25 degree bumper ramp. A lip behind the window supports tape.
    def onface(z,depth):return (a*(233.92060018518+(49.34264194565-z)*math.tan(radians(25))-depth/cos(radians(25))),z)
    if op:
        # Double cut, constrained by an inclined stop, produces a constant-depth ledge.
        t=n+'_rebate'
        self.shape(t,'X',a*222,a*258,rect((0,34.3),164,24.6,8))
        self.shape(t,'Y',-100,100,[onface(z,d) for z,d in [(18,1.8),(52,1.8),(52,-5),(18,-5)]],mode='intersect')
        self.c('solid.combine',target=n,tools=[t],operation='cut')
        self.shape(n,'X',a*222,a*260,rect((0,34.3),145,16.5,6.7),mode='cut')
        for s in (-1,1):
            self.shape(n,'X',a*218,a*260,arcslot((s*96,27),(s*101,42),7.6),mode='cut')
    else:
        self.shape(n,'X',a*222,a*258,rect((0,34.3),163.1,23.7,7.55))
        self.shape(n,'Y',-100,100,[onface(z,d) for z,d in [(17,1.55),(53,1.55),(53,-1.25),(17,-1.25)]],mode='intersect')
        self.soften(n,[*onface(46.15,-1.25)[:1],0,46.15],.85)
        if a<0:
            for i in range(-5,6):
                self.shape(n,'X',a*219,a*260,arcslot((i*9-2,30),(i*9+2,38.6),4.25),mode='cut')
        else:
            self.shape(n,'X',a*221,a*259,arcslot((-40,34.3),(40,34.3),10.5),mode='cut')
def bumper(self,a):
    self.stage=1;front=a==1
    n='F07_Bow' if front else 'F08_Stern'
    self.plan(n,('전방' if front else '후방')+' 범퍼 고정대',BK,'X',a,(67*a,0,0))
    self.shape(n,'X',a*(206.25 if front else 207.5),a*216.75,rect((0,(DECK+BOSS)/2),77,BOSS-DECK,5),rect((0,16.45),48,52,9))
    for i,p in enumerate(endholes(a)):
        key='End'+sizes(a)+str(i+1)
        self.hs(n,key,'Z',p,DECK,1);self.screw(key,'범퍼 하부','Z',p,SOLE,1,10)
        self.hs(n,'Post'+sizes(a)+str(i+5),'Z',p,BOSS,-1)
    n='F09_Optic' if front else 'F10_Service'
    self.stage=11
    self.plan(n,'경사형 센서창' if front else '경사형 후면 그릴',BK,'X',a,(95*a,0,0))
    panel(self,n,a)
def rail(self,s):
    self.stage=1;right=s<0
    n='F03_Right' if right else 'F04_Left'
    self.plan(n,('우측' if right else '좌측')+' 내부 스플라이스 프레임',BK,'X',1,(0,s*67,0))
    self.shape(n,'X',-66,66,xform([(71,DECK),(119.5,DECK),(119.5,48),(115.5,48),(115.5,-7.55),(110.5,-12.55),(71,-12.55)],s))
    for x in (-57,57):
        self.shape(n,'X',x-2,x+2,xform([(73,-14),(79,-9),(116.9,39),(116.9,-14)],s),mode='join')
    for i,pt in enumerate(rails,1):
        if pt[1]*s>0:
            key='Splice'+str(i)
            self.hs(n,key,'Z',pt,DECK,1);self.screw(key,'좌우 프레임 결합','Z',pt,SOLE,1,10)
    n='F05_FasciaR' if right else 'F06_FasciaL'
    self.plan(n,'측면 매립 패널 · 접착층 0.25 mm',BK,'Y',s,(0,s*94,0))
    self.rounded(n,'Y',s*119.75,s*121.9,[(-63,-18),(42,-18),(62,44),(-43,44)],9)
    self.soften(n,[0,s*121.9,44],.75)
def service(self):
    n='F13_Spine';self.stage=11
    self.plan(n,'중앙 아치 해치',BK,'Z',1,(0,0,124))
    self.shape(n,'Z',58,72,rect((0,0),123,173,12))
    crown(self,n,-.35,'intersect')
    self.soften(n,[0,86.5,PEAK+.35],1.4)
    crown(self,n,3.25,'cut')
    for a in [-1,1]:
        for i,p in enumerate(midholes(a),1):
            self.cyl(n,'Z',ROOF,65.8,p,6.3,'join')
            self.cyl(n,'Z',57,72,p,1.76,'cut')
            self.cyl(n,'Z',TOP,72,p,4.35,'cut')
            self.screw('Post'+sizes(a)+str(i),'점검 덮개','Z',p,TOP,-1,10)
if __name__=='__main__':
    for what in sys.argv[1:]:
        m=Forms();globals()[what](m,*([1] if what!='service' else []));test(m,'test_'+what)
