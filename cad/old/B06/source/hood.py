from surface import *
from ends import panel
def cut_window(self,n,k,pts,r):
    die=n+'_'+k
    self.rounded(die,'Y',-150,150,pts,r)
    self.c('solid.combine',target=n,tools=[die],operation='cut')
def window(self,a):
    self.stage=11
    n=shell(self,a)
    cut_window(self,n,'Flank',[(-61,-16.35),(41,-16.35),(60,42.35),(-42,42.35)],8.0)
    for s in (-1,1):
        self.soften(n,[a*27,s*W,42.35],1.35)
    for x,z in ([ (58,0) ] if a==1 else [(-57,26)]):
        self.shape(n,'Y',-144,144,arcslot((x-4,z-11),(x+4,z+11),9),mode='cut')
    # A single aperture extends past the lower edge, leaving a path for top-down installation.
    xa=a*140
    left,right=(-61,67)
    flare=[(left,-52),(left,-9),(-56,36),(-47,46),(-16,51.8),(21,51.8),(53,45),(61,32),(right,-9),(right,-52)]
    flare=[(x+xa,z) for x,z in flare]
    cut_window(self,n,'Shoulder',flare,9.5)
    self.soften(n,[(xa,s*W,51.8) for s in (-1,1)],1.6)
    # Diagonal relief in the outer pillars, clear of the housing.
    for s in (-1,1):
        self.shape(n,'Y',s*123.9,s*137,arcslot((a*216,4),(a*208,28),8),mode='cut')
    # A common hatch bridges the center split. Constant offset to its rim.
    self.shape(n,'Z',51,74,rect((0,0),123.95,173.95,12.475),mode='cut')
    panel(self,n,a,True)
    return n
def skin(self,a):
    n=window(self,a)
    for i,p in enumerate(lidholes(a),3):
        bottom=ROOF if i<5 else BOSS
        self.cyl(n,'Z',bottom,arch(p[0])-1.45,p,6.2,'join')
        self.cyl(n,'Z',bottom-1,79,p,1.76,'cut')
        self.screw('Post'+sizes(a)+str(i),'외피와 상부 브리지','Z',p,bottom+8,-1,14)
    for x in [108,169]:
        for s in [-1,1]:
            self.shape(n,'Z',55,74,arcslot((a*x,s*21),(a*(x+3),s*53),4.3),mode='cut')
def truss(self,a):
    n='F14_TrussF' if a==1 else 'F15_TrussR'
    self.stage=11
    self.plan(n,'전방 아치 브리지' if a==1 else '후방 아치 브리지',O,'Z',1,(a*40,0,119))
    x0=78 if a>0 else 71.65
    # Wide handles, narrowed in the middle of each cross member.
    upper=[(x0-2,0),(x0-9,39),(x0+10,94),(x0+19,100),(174,100),(189,89),(217,36),(216,0)]
    lower=[(x0+10,0),(x0+5,36),(x0+24,88),(168,88),(179,81),(201,36),(204,0)]
    for j,q in enumerate((upper,lower)):
        pts=xform(q+[(x,-y) for x,y in q[-2:0:-1]],a)
        self.rounded(n,'Z',54-j,80+j,pts,9 if j==0 else 10,'new' if not j else 'cut')
    crown(self,n,-5.7,'intersect')
    crown(self,n,0,'cut')
    for i,p in enumerate(lidholes(a)):
        base=(ROOF if i<2 else BOSS)+8
        self.cyl(n,'Z',56,78,p,1.76,'cut')
        self.cyl(n,'Z',base,79,p,4.13,'cut')
    self.soften(n,[(a*143,y,arch(143,-5.7)) for y in (88,100)],1.0)
def lid(self,a):
    skin(self,a);truss(self,a)
if __name__=='__main__':
    for what in sys.argv[1:]:
        m=Forms();globals()[what](m,1);test(m,'test_'+what)
