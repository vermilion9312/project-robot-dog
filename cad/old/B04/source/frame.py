"""B04 split-keel hull, service spine and end panels. Millimetres."""
from leg import *
from electronics import BOARDS, mounts, add_electronics
DECK=-21.55;SOLE=DECK-4;ROOF=44.45;TOP=48.45
def xform(path,u=1,v=1):return [(x*u,y*v) for x,y in path]
def corners(xa,xb,y0,y1,c):
    return [(xa+c,y0),(xb-c,y0),(xb,y0+c),(xb,y1-c),(xb-c,y1),(xa+c,y1),(xa,y1-c),(xa,y0+c)]
rails=[(x,s*y) for s in (-1,1) for x,y in [(-51,82),(-17,102),(17,102),(51,82)]]
def endholes(a):return [(a*211.5,y) for y in [-32,32]]
def lidholes(a):return [((a*x if a>0 or x>80 else -71.65),y) for x in [78,211.5] for y in ([-37,37] if x==78 else [-32,32])]
def midholes(a):return [(a*49,y) for y in [-53,53]]
def sizes(x):return 'F' if x>0 else 'R'
class Frame(CAD):
    def pad(self,n,p,h,r=4.8):
        self.cyl(n,'Z',DECK-.4,h,p,r,'join')
        self.cyl(n,'Z',DECK-.6,DECK+4,p,r+1.1,'join')
    def floor(self,a):
        self.stage=1
        n='F01_Front' if a==1 else 'F02_Rear';lbl='전방' if a==1 else '후방'
        self.plan(n,lbl+' 벌크헤드 바닥 · 4T',C,'Z',1,(24*a,0,-65))
        edge=[(.22,-117),(61,-117),(66,-112),(66,-48),(70,-44),(211,-44),(216,-39),(216,39),(211,44),(70,44),(66,48),(66,112),(61,117),(.22,117)]
        bolts=[(a*140+u,y) for u in [4.2,24.6] for y in [-27,-9,9,27]]+[p for p in rails if p[0]*a>0]+endholes(a)
        # Edge slots provide a reusable strain-relief anchor for each branch.
        cuts=[arcslot((a*x,s*y-3),(a*x,s*y+3),3.4) for s in [-1,1] for x,y in [(17,58),(23,58),(90,35),(96,35)]]
        self.shape(n,'Z',SOLE,DECK,xform(edge,a),*[ring(p,1.76) for p in bolts],*cuts)
        self.bevel(n,'Z',SOLE,xform(edge,a),.72)
        for b in BOARDS:
            for i,p in enumerate(mounts(b),1):
                if p[0]*a<0:continue
                self.pad(n,p,b[5],4.55 if b[0]=='Main' else 4.8)
                self.hs(n,b[0]+str(i),'Z',p,b[5]-(.4 if b[0]=='Main' else 0),-1)
        for j,p in enumerate(midholes(a)+lidholes(a)[:2],1):
            self.pad(n,p,ROOF,4.7 if p[0]==-71.65 else 5.35)
            self.hs(n,'Post'+sizes(a)+str(j),'Z',p,ROOF,-1)
        for s in [-1,1]:
            self.shape(n,'Z',DECK-.45,DECK+7,arcslot((a*6,s*46.8),(a*54,s*46.8),3.5),mode='join')
            # Longitudinal stiffeners stop short of the rotating support cheeks.
            self.shape(n,'Z',DECK-.45,DECK+7,arcslot((a*60,s*36.5),(a*(123 if a==1 else 74),s*36.5),3.5),mode='join')
    def rail(self,s):
        self.stage=1
        right=s<0;n='F03_Right' if right else 'F04_Left'
        self.plan(n,('우측' if right else '좌측')+' 일체형 연결 프레임',C,'Y',-s,(0,s*67,0))
        outline=corners(-66,66,DECK,TOP,4.5)
        self.shape(n,'Y',s*111,s*118,outline)
        self.bevel(n,'Y',s*118,outline,1.65)
        for z0,z1,d in [(DECK,DECK+9,71),(ROOF-.3,TOP,60.5)]:
            self.shape(n,'Z',z0,z1,rect((0,s*(d+114)/2),121,114-d,3),mode='join')
        for x in (-57,57):
            self.shape(n,'X',x-2,x+2,xform([(72,-15),(78,-9),(102,6),(102,21),(76,40),(67,45),(113,45),(113,-15)],s),mode='join')
        for i,p in enumerate(rails,1):
            if p[1]*s>0:
                key='Splice'+str(i)
                self.hs(n,key,'Z',p,DECK,1);self.screw(key,'좌우 프레임 결합','Z',p,SOLE,1,10)
        window=[(-58,-10),(-54,-14),(30,-14),(34,-12),(55,32),(55,36),(51,40),(-31,40),(-36,37),(-58,-6)]
        self.shape(n,'Y',s*114,s*119,window,mode='cut')
        for x,z in [(-54,26),(53,0)]:
            self.shape(n,'Y',s*114.4,s*119,arcslot((x-4,z-8),(x+4,z+8),8),mode='cut')
        n='F05_FasciaR' if right else 'F06_FasciaL'
        self.plan(n,'사선 매립 패널 · 0.25 mm 접착층',BK,'Y',s,(0,s*94,0))
        pane=[(x*.985,13+(z-13)*.982) for x,z in window]
        self.shape(n,'Y',s*114.25,s*117.45,pane)
        self.bevel(n,'Y',s*117.45,pane,.72)
    def bumper(self,a):
        self.stage=1;front=a==1
        n='F07_Bow' if front else 'F08_Stern'
        self.plan(n,'전방 센서 프레임' if front else '후방 서비스 프레임',C,'X',-a,(67*a,0,0))
        pts=[(-112,7),(-102,-12),(-48,-17),(-39,DECK),(39,DECK),(48,-17),(102,-12),(112,7),(112,23),(100,39),(45,42),(39,ROOF),(-39,ROOF),(-45,42),(-100,39),(-112,23)]
        self.shape(n,'X',a*211.4,a*216,pts)
        self.bevel(n,'X',a*216,pts,1.8)
        self.shape(n,'X',a*207,a*213,rect((0,(ROOF+DECK)/2),77,66,2.5),mode='join')
        for side in [-1,1]:
            self.shape(n,'X',a*211,a*217,arcslot((side*87,1),(side*97,25),7.5),mode='cut')
            self.shape(n,'X',a*213.9,a*217,xform([(49,-5),(75,-3),(87,29),(49,31)],side),mode='cut')
        self.shape(n,'X',a*213,a*217,rect((0,12),86,31,6),mode='cut')
        # Accessible aperture behind the blanking panel.
        self.shape(n,'X',a*205,a*217,rect((0,12),67,18,4),mode='cut')
        for i,p in enumerate(endholes(a)):
            key='End'+sizes(a)+str(i+1)
            self.hs(n,key,'Z',p,DECK,1);self.screw(key,'범퍼 하부','Z',p,SOLE,1,10)
            self.hs(n,'Post'+sizes(a)+str(i+5),'Z',p,ROOF,-1)
        n='F09_Optic' if front else 'F10_Service'
        self.plan(n,'센서창 가림판' if front else '전원부 교환 패널',BK,'X',a,(95*a,0,0))
        self.shape(n,'X',a*213.25,a*215.75,rect((0,12),85.1,30.1,5.6))
        if front:
            self.shape(n,'X',a*214.7,a*217,arcslot((-25,12),(25,12),10),mode='cut')
        else:
            for y in range(-24,25,8):
                self.shape(n,'X',a*212,a*217,arcslot((y,7),(y,17),3.4),mode='cut')
    def lid(self,a):
        self.stage=11;front=a==1
        n='F11_Hood' if front else 'F12_Trunk'
        self.plan(n,'전방 덮개' if front else '전원부 덮개',C,'Z',1,(a*40,0,86))
        outline=xform([(65.5,-59.9),(196,-59.9),(216,-38),(216,38),(196,59.9),(65.5,59.9)],a)
        holes=lidholes(a)
        self.shape(n,'Z',ROOF,TOP,outline,*[ring(p,1.76) for p in holes])
        self.bevel(n,'Z',TOP,outline,1.2)
        for i,p in enumerate(holes,3):
            self.screw('Post'+sizes(a)+str(i),'트러스와 분리식 덮개','Z',p,TOP+4,-1,14)
        self.shape(n,'Z',TOP-1.7,TOP+.4,rect((a*142,0),108,88,10),mode='cut')
        # Lateral louvers through the spine above two vertical roll servos.
        for u in range(-3,4):
            self.shape(n,'Z',ROOF-1,TOP+1,arcslot((a*(142+u*10-6),-29),(a*(142+u*10+6),29),3.8),mode='cut')
        n='F14_TrussF' if front else 'F15_TrussR'
        self.plan(n,'앞쪽 상판 트러스' if front else '뒤쪽 상판 트러스',O,'Z',1,(a*40,0,110))
        u=72 if front else 66.4
        pts=xform([(u,-40),(u+13,-54),(191,-54),(215.8,-35),(215.8,35),(191,54),(u+13,54),(u,40),(u,32),(u+6,19),(u+6,-19),(u,-32)],a)
        void=xform([(88,-29),(102,-44.7),(184,-44.7),(203,-29),(203,29),(184,44.7),(102,44.7),(88,29)],a)
        self.shape(n,'Z',TOP,TOP+4,pts,void,*[ring(p,1.76) for p in holes])
        self.bevel(n,'Z',TOP+4,pts,1.05)
        self.bevel(n,'Z',TOP+4,void,1.05)
    def service(self):
        n='F13_Spine';self.stage=11
        self.plan(n,'중앙 기판 점검 덮개',BK,'Z',1,(0,0,124))
        self.shape(n,'Z',ROOF,TOP,rect((0,0),130,119.8,9),*[ring(p,1.76) for a in [-1,1] for p in midholes(a)])
        self.rim(n,'Z',TOP,(0,59.9),1.3)
        for a in [-1,1]:
            for i,p in enumerate(midholes(a),1):
                self.screw('Post'+sizes(a)+str(i),'점검 덮개','Z',p,TOP,-1,10)
    def make(self):
        for a in [1,-1]:
            self.floor(a);self.rail(a);self.bumper(a);self.lid(a)
        self.service();add_electronics(self)
        return self


