"""B05 split-keel hull, service spine and end panels. Millimetres."""
from leg import *
from electronics import BOARDS, mounts, add_electronics
DECK=BASE_DECK;SOLE=DECK-PAN_T;ROOF=44.45;TOP=48.45
def xform(path,u=1,v=1):return [(x*u,y*v) for x,y in path]
def corners(xa,xb,y0,y1,c):
    return [(xa+c,y0),(xb-c,y0),(xb,y0+c),(xb,y1-c),(xb-c,y1),(xa+c,y1),(xa,y1-c),(xa,y0+c)]
rails=[(x,s*y) for s in (-1,1) for x,y in [(-31,68),(-8,86),(12,86),(37,68)]]
def endholes(a):return [(a*211.5,y) for y in [-24,24]]
def lidholes(a):return [(a*x,y) for x in [78,211.5] for y in [-24,24]]
def midholes(a):return [(a*33.5,y) for y in [-53,53]]
def sizes(x):return 'F' if x>0 else 'R'
from forms import Forms
class Frame(Forms):
    def pad(self,n,p,h,r=4.8):
        self.cyl(n,'Z',DECK-.4,h,p,r,'join')
        self.cyl(n,'Z',DECK-.6,DECK+4,p,r+1.1,'join')
    def floor(self,a):
        self.stage=1
        n='F01_Front' if a==1 else 'F02_Rear';lbl='전방' if a==1 else '후방'
        self.plan(n,lbl+' 평바닥 · 5T · 둥근머리 매립',C,'Z',1,(24*a,0,-65))
        # Narrow I-shaped floor. Local outriggers beneath the two fixed MG996R seats.
        # Keep a running gap between these edges and the rotating pitch cradle.
        x0=62 if a==1 else -182
        half=[(.22,98),(37,98),(41.5,93.5)]
        if a==1:half=[(.22,98),(96,98),(102,92),(102,48),(108,42)]
        else:half+=[(41.5,46),(45.5,42),(133,42),(139,48),(139,92),(145,98),(184,98),(190,92),(190,48),(196,42)]
        half+=[(198,42),(202.5,37.5)]
        edge=half+[(x,-y) for x,y in half[::-1]]
        bolts=[(x0+u,y) for u in [4.2,24.6] for y in [-85,-67,67,85]]+[p for p in rails if p[0]*a>0]+[(x-a*16,y) for x,y in endholes(a)]
        cuts=[arcslot((a*x,s*y-3),(a*x,s*y+3),3.4) for s in [-1,1] for x,y in [(17,55),(23,55),(74,34),(80,34)]]
        self.shape(n,'Z',SOLE,DECK,xform(edge,a),*[ring(p,1.76) for p in bolts],*cuts)
        self.bevel(n,'Z',SOLE,xform(edge,a),.72)
        # True counterbores from one uninterrupted base datum. No external rings.
        # 2.4 mm load-bearing web and 5.1 mm insert engagement with washer.
        for p in bolts:
            self.cyl(n,'Z',SOLE-.30,PAN_SEAT,p,PAN_D/2,'cut')
        # Closed underside. Relieve only the inner face and leave continuous longitudinal ribs.
        cells=[]
        def bay(left,right,bottom,top):
            for j in (-1,1):
                cells.append(rect((a*(left+right)/2,j*(bottom+top)/2),right-left,top-bottom,2.4))
        bay(5,24,2.4,42);bay(28,50,2.4,24)
        bay(5,23.5,63,79);bay(20,36,82.5,93)
        bay(54,81,2.4,14);bay(69,80,17.5,26)
        bay(85,103,2.4,14);bay(107,130,2.4,14)
        bay(134,162,2.4,14);bay(166,189,2.4,14)
        if a==1:
            bay(46,60,46,92);bay(63.5,93,43,60)
            bay(73,80,63.5,93);bay(95,130,17.5,37.5)
            bay(145,185,17.5,37.5)
        else:
            bay(86,103,17.5,37.5);bay(117,152,17.5,37.5)
            bay(168,188,17.5,37.5);bay(145,184,46,60)
            bay(164,171,63.5,93)
        self.shape(n,'Z',SOLE+1.85,DECK+.3,*cells,mode='cut')
        for b in BOARDS:
            for i,p in enumerate(mounts(b),1):
                if p[0]*a<0:continue
                self.pad(n,p,b[5],4.55 if b[0]=='Main' else 4.8)
                self.hs(n,b[0]+str(i),'Z',p,b[5]-(.4 if b[0]=='Main' else 0),-1)
        for j,p in enumerate(midholes(a)+[(x-16*a,y) for x,y in lidholes(a)[:2]],1):
            self.pad(n,p,ROOF,4.75)
            self.hs(n,'Post'+sizes(a)+str(j),'Z',p,ROOF,-1)
        # Shallow torsion ribs inside the rotating saddles. Keep the ends of
        # each outrigger free for the servo harness at Y=44..76 mm.
        for s in [-1,1]:
            self.shape(n,'Z',DECK-.4,DECK+5,arcslot((a*5,s*45),(a*38,s*45),3.2),mode='join')
            self.shape(n,'Z',DECK-.4,DECK+5,arcslot((a*67,s*28.5),(a*176,s*28.5),3.2),mode='join')
        self.shape(n,'Z',DECK-.4,DECK+4.5,arcslot((x0+14.4,-39.5),(x0+14.4,39.5),3.2),mode='join')
    def make(self):
        from surface import rail,bumper,lid
        from visor import front
        from pack import service
        for a in [1,-1]:
            self.floor(a);rail(self,a)
            before=set(self.meta)
            if a==1: front(self)
            else: bumper(self,a)
            lid(self,a)
            moved=[k for k in self.meta if k not in before]
            self.c('solid.move',bodies=moved,translate=[-16*a,0,0],name='Station_'+sizes(a))
            for r in self.inserts:
                if r['id'] in moved:r['p'][0]-=16*a
            for r in self.bolts:
                if r['id'] in moved:r['top'][0]-=16*a
        service(self);add_electronics(self)
        return self


