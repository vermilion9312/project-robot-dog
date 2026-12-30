"""B05 split-keel hull, service spine and end panels. Millimetres."""
from leg import *
from electronics import BOARDS, mounts, add_electronics
DECK=BASE_DECK;SOLE=DECK-PAN_T;ROOF=44.45;TOP=48.45
def xform(path,u=1,v=1):return [(x*u,y*v) for x,y in path]
def corners(xa,xb,y0,y1,c):
    return [(xa+c,y0),(xb-c,y0),(xb,y0+c),(xb,y1-c),(xb-c,y1),(xa+c,y1),(xa,y1-c),(xa,y0+c)]
rails=[(x,s*y) for s in (-1,1) for x,y in [(-38,82),(-13,102),(13,102),(38,82)]]
def endholes(a):return [(a*211.5,y) for y in [-32,32]]
def lidholes(a):return [((a*x if a>0 or x>80 else -71.65),y) for x in [78,211.5] for y in ([-37,37] if x==78 else [-32,32])]
def midholes(a):return [(a*37,y) for y in [-53,53]]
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
        edge=[(.22,-117),(45,-117),(50,-112),(50,-48),(54,-44),(197.5,-44),(202.5,-39),(202.5,39),(197.5,44),(54,44),(50,48),(50,112),(45,117),(.22,117)]
        bolts=[(a*124+u,y) for u in [4.2,24.6] for y in [-27,-9,9,27]]+[p for p in rails if p[0]*a>0]+[(x-a*16,y) for x,y in endholes(a)]
        # Edge slots provide a reusable strain-relief anchor for each branch.
        cuts=[arcslot((a*x,s*y-3),(a*x,s*y+3),3.4) for s in [-1,1] for x,y in [(17,58),(23,58),(74,35),(80,35)]]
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
        bay(5,24,2.4,42);bay(28,50,2.4,25)
        bay(5,29,64,90);bay(33,45,64,74);bay(33,45,91,109)
        bay(54,84,2.4,14.5);bay(65,84,18,29)
        if a==1:
            bay(88,119,2.4,14.5);bay(88,98,18,31)
            bay(158,188,2.4,15.5);bay(158,188,19,38)
            bay(135.5,141.5,3,32)
        else:
            bay(130,156,2.4,20);bay(160,189,2.4,20)
            bay(151,176,24,38);bay(107,113,3,31)
        self.shape(n,'Z',SOLE+1.90,DECK+.3,*cells,mode='cut')
        for b in BOARDS:
            for i,p in enumerate(mounts(b),1):
                if p[0]*a<0:continue
                self.pad(n,p,b[5],4.55 if b[0]=='Main' else 4.8)
                self.hs(n,b[0]+str(i),'Z',p,b[5]-(.4 if b[0]=='Main' else 0),-1)
        for j,p in enumerate(midholes(a)+[(x-16*a,y) for x,y in lidholes(a)[:2]],1):
            self.pad(n,p,ROOF,4.7 if p[0]==-55.65 else 5.35)
            self.hs(n,'Post'+sizes(a)+str(j),'Z',p,ROOF,-1)
        for s in [-1,1]:
            self.shape(n,'Z',DECK-.45,DECK+7,arcslot((a*6,s*46.8),(a*42,s*46.8),3.5),mode='join')
            # Longitudinal stiffeners stop short of the rotating support cheeks.
            self.shape(n,'Z',DECK-.45,DECK+7,arcslot((a*(67 if a==1 else 75),s*36.5),(a*(107 if a==1 else 90),s*36.5),3.5),mode='join')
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


