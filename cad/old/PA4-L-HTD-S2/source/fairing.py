"""Guard around the short K return yoke. Inboard arm follows both horns."""
from kin import *
def relief(self,n,y0,y1):
    arc=[(43+20.20*cos(radians(d)),20.20*sin(radians(d))) for d in range(197,345,3)]
    loop=[(8,-44),(8,-23),(19,-6.1)]+arc+[(69,-4.25),(69,-44)]
    self.shape(n,'Y',y0,y1,loop,mode='cut')
def lower_guard(self):
    from leg import C, BK, roundEdge, spline, cubic, chain
    self.stage=5;self.group='Hip'
    n='P22_Liner'
    # The existing H wire tray grows into an open-ended K cradle. The
    # cutaway lower face leaves room to install the yoke through the front.
    inside=[(-14,-21.9),(8,-21.9),(12,-22),(17,-23),(22,-26.8),(27,-29.6),(32,-31.7),(37,-33.1),(43,-33.7),(49,-33.05),(55,-31.45),(60,-29.05),(64.4,-26.35)]
    outside=[(x,z-2.75) for x,z in inside[::-1]]
    self.shape(n,'Y',-109.4,-55.8,inside+outside,mode='join')
    # Broad attachment to the H tray, stiffened between its free end lands.
    self.shape(n,'Y',-97.60,-93.45,rect((-3,-20.8),20,7,1.4),mode='join')
    for x in (21.,42.8):
        self.shape(n,'Z',-44,-18,arcslot((x,-91),(x,-70),12),mode='cut')
    pins=[(9.8,-25.5),(63.,-30.95)]
    for i,q in enumerate(pins):
        self.cyl(n,'Y',-109.4,-97.9,q,4.65,'join')
        self.hs(n,'Apron'+str(i+1),'Y',q,-109.4,1)
    n='P26_Fairing'
    self.plan(n,'어깨 하부 곡면 가드',C,'Y',-1,(5,-83,-13))
    # Rounded lower return joins the PA4-L shoulder at the outer edge.
    # The region above the journal stays open for the A coupler pivot.
    outline=[(5,-24.4),(7,-21.8),(13.8,-20),(19.8,-14.5),(24,-7.4),(30,-4.9),(40,-6.5),(48,-6.3),
             (56,-4.4),(61.4,-4.7),(65.2,-8.4),(67.4,-17.6),(68,-27.6),(67,-33.2),
             (63.8,-35.7),(58.8,-35.9),(49.5,-37.5),(42,-38.1),(33,-37.2),(22,-35.0),(11,-31.4),(6.5,-29.3)]
    spline(self,n,-113.05,-109.4,outline)
    roundEdge(self,n,-113.05,outline[0],1.65)
    self.cyl(n,'Y',-114,-108.8,K0,14.65,'cut')
    # A shallow crescent relieves the front face following the crank journal.
    groove=chain(cubic((24,-19.4),(34,-23.8),(46.5,-27.6),(57.5,-16.9),16),
                 cubic((57.5,-16.9),(59.1,-15.6),(60,-16.4),(59.5,-17.9),6),
                 cubic((59.5,-17.9),(54.1,-27.5),(39.3,-32.9),(23,-21.5),20),
                 cubic((23,-21.5),(21.8,-20.2),(22.3,-18.95),(24,-19.4),6))
    spline(self,n,-114,-111.95,groove,mode='cut')
    for i,q in enumerate(pins):
        self.cyl(n,'Y',-114,-108.6,q,1.78,'cut')
        self.cyl(n,'Y',-114,-111.04,q,3.34,'cut')
        self.button('Apron'+str(i+1),'어깨 하부 곡면 가드','Y',q,-111.04,1,8,False)


