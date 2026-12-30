from drive import *
from shapely.geometry import box
def section(m,n,ax,a,b,shape,mode='new'):
 poly=shape.simplify(.34,preserve_topology=True)
 m.shape(n,ax,a,b,*outline(poly),mode=mode)
# G keeps the F bolt datums, body mating faces and both cable bays.
R_COLUMN_W=3.10
R_COLUMN_D=4.10
EAR_LAND=7.44
EAR_END_WEB=0.55  # added reach at each end relative to F (8.65 -> 9.20)
EAR_PAD_R=2.30
def model_frame(m):
 m.stage=1
 # structural undertray with 4 inserted feet. Front cross-tie doubles as ear carrier
 n='P01_Dock'
 m.plan1(n,'차체 하부 레일과 양단 피벗','Z',1,(0,35,-25),'Base')
 m.shape(n,'Z',-21.55,-19.65,rect((5.2,-27.8),129.4,30,3),rect((2,-27.8),92,23.3,3))
 for x in [-48,34]:
  for y in [-37,-18]:
   m.cyl(n,'Z',-23.4,-13.5,(x,y),4.56,'join')
   m.hs(n,('MountL' if x<0 else 'MountR')+str(1 if y<-25 else 2),'Z',(x,y),-23.4,1)
 for k,(xf,s) in enumerate([(68.5,-1),(-60.5,1)]):
  # hollow end walls
  tri=unary_union([bar((-72,0),(-32,4),12),bar((-72,0),(-36,-16.5),8),
        bar((-38,-16.5),(-34,4),9),bar((-38,-16.5),(-17,-16.5),8),bar((-17,-16.5),(-25,4),8),bar((-34,4),(-25,4),9)])
  if k==0:
   # detach front wall for axial installation of R servo and horn
   for i,y in enumerate([-37.4,-18.2]):
    m.cyl(n,'Z',-22,-19,(62.5,y),1.73,'cut')
    m.cyl(n,'Z',-22,-21.34,(62.5,y),3.25,'cut')
   n='P03_Flank'
   m.plan1(n,'분리형 벌림 전방 지지대','Z',1,(34,0,4),'Base')
   m.shape(n,'Z',-19.65,-17.35,rect((62.5,-27.8),11.8,29,1.3))
   for i,y in enumerate([-37.4,-18.2]):
    m.cyl(n,'Z',-19.65,-11.82,(62.5,y),4.08,'join')
   tri=unary_union([tri,disc(RC,12.45),bar((-28,-15),(-28,-6),21)]).intersection(box(-80,-18.4,-10,19))
   section(m,n,'X',62,64.55,tri,'join')
   m.cyl(n,'X',61,66,RC,8.7,'cut')
   for i,y in enumerate([-37.4,-18.2]):
    m.hs(n,'Flank'+str(i+1),'Z',(62.5,y),-19.65,1)
    m.button('Flank'+str(i+1),'R 전방 지지대','Z',(62.5,y),-21.34,1,8,False)
  else:section(m,n,'X',xf+s*5.45,xf+s*7.55,tri,'join')
  m.cyl(n,'X',xf,xf+s*7.65,R0,6,'join')
  m.hs(n,('RD' if k==0 else 'RS')+'Pivot','X',R0,xf,s)
  n='P01_Dock'

  if k:
   m.shape(n,'X',-60.5,-53,arcslot((-18,-16),(-14,-12),9),mode='join')
   m.hs(n,'RTie','X',(-14,-12),-60.5,1)
   # 3.3 mm axial entry for the spring eye nut alongside rear mounting foot.
   m.shape(n,'Z',-15.18,-12.6,rect((-51.43,-13.9),3.6,6.85),mode='cut')
 # saddle, insert bosses and ear grips
 for j in [-1,1]:
  z=10.45+24.6*j
  if j==-1:
   for y in [-40.2,-15.4]:
    m.shape(n,'X',50.9-R_COLUMN_D,50.9,rect((y,8.2),R_COLUMN_W,56,1.0),mode='join')
  m.shape(n,'X',43.4,50.9,rect((-27.8,z),27.6,7.4,1.3),mode='join')
  for i,dy in enumerate([-5,5]):
   m.hs(n,'REar'+str(i+j+2),'X',(-27.8+dy,z),50.9,-1)
 with m.arm():cradle(m)
def cradle(m):
 # Upright H/K motor cage. The two vertical servo bays keep the long end
 # below each input shaft. +Y is towards the centre of the chassis.
 n='P02_Cradle'
 m.plan1(n,'세로형 이중 서보 케이지','Y',-1,(0,25,20),'Hip')
 h,k=HC[0],KC[0]
 grips=[[(x+y,z-10.45-24.6*j) for y in [-5,5]] for x,z in (HC,KC) for j in (-1,1)]
 towers=[(-34,44.5),(48,44.5)]
 g=[bar(*v,7.45) for v in grips]
 # Leave the holes clear to load hex nuts from the inboard side.
 lines=[
 [(-56.5,9),(h-13.25,16),(h-13.25,HC[1]+13.6),(h+13.25,HC[1]+13.6),(-34,40.5),(k-13.25,KC[1]+13.6),(k+13.25,KC[1]+13.6),(48,40.5),(64.5,9)],
 [(-56.5,-9),(h-13.25,HC[1]-34.6),(h+13.25,HC[1]-34.6),H0,(k-13.25,KC[1]-34.6),(k+13.25,KC[1]-34.6),K0,(64.5,-14)],
 [(-56.5,9),(-56.5,-9),(h-13.25,16)],
 [(h-13.25,HC[1]-34.6),(h-13.25,16)],
 [(h+13.25,HC[1]-34.6),(h+13.25,HC[1]+13.6)],
 [(h+13.25,HC[1]-34.6),(k-13.25,KC[1]+13.6)],
 [(h+13.25,HC[1]+13.6),H0,(k-13.25,19),(k-13.25,KC[1]+13.6)],
 [(-34,44.5),(-35,15),(-56.5,9)],
 [(k+13.25,KC[1]-34.6),(k+13.25,KC[1]+13.6)],
 [K0,(48,40.5)],[(k+13.25,KC[1]+13.6),K0,(64.5,9),(64.5,-14)],
 [(k+13.25,KC[1]-34.6),(64.5,9)]]
 for l in lines:g.append(LineString(l).buffer(2.7,quad_segs=4))
 for p in [H0,K0]:g.append(disc(p,7.8))
 for p in [(-56.5,-9),(-56.5,9),(64.5,-14),(64.5,9)]:g.append(disc(p,4.2))
 for p in towers:g.append(bar((p[0],38.3),p,7.6))
 a1=unary_union(g).difference(unary_union([box(x-10.45,z-31.35,x+10.45,z+10.45) for x,z in (HC,KC)]))
 section(m,n,'Y',-75.5,-73.32,a1)
 for j,line in enumerate(grips):
  # A flat-sided land, with rounded corners outside the hex pocket vertices.
  pad=rect(shift(line[0],5,0),17.30+2*EAR_END_WEB,EAR_LAND,EAR_PAD_R)
  m.shape(n,'Y',-74.5,-68,pad,mode='join')
  for i,q in enumerate(line):
   m.hs(n,('H' if j<2 else 'K')+'Ear'+str(1+j%2*2+i),'Y',q,-75.5,1)
 for i,p in enumerate(towers):
  m.shape(n,'Y',-77.9,-70.2,rect((p[0],43.685),7.9,10.37,1),mode='join')
  m.hs(n,'Roof'+str(i+1),'Z',(p[0],-74.05),48.87,-1)
 for (x,s,key) in [(-61,1,'RS'),(69,-1,'RD')]:
  for i,z in enumerate([-9,9]):
   y=-87.-INSET
   if key=='RD' and i==0:y,z=-76.7,-14.
   m.shape(n,'Y',y-4.4,(-72.3 if y>-80 else -73.5),rect((x+s*4.25,z),8.5,7.8,1.1),mode='join')
   m.hs(n,key+str(i+1),'X',(y,z),x,s)
   if key=='RD' and not i:
    m.shape(n,'X',60.4,56.6,hexagon((y,z),5.95,pi/6),mode='cut')
  m.cyl(n,'X',x-s,x+s*10.4,(-72.-INSET,0.),6.70,'cut')
  m.shape(n,'X',x-s,x+s*10.4,rect((-73.55,0),8.9,16.7),mode='cut')
 for id,p in [('H',H0),('K',K0)]:
  m.cyl(n,'Y',-73.5,-92.6,p,6.55,'join')
  m.hs(n,id+'Pivot','Y',p,-92.6,1)
  m.cyl(n,'Y',-71,-84.25,p,4.2,'cut')
def cover(m):
 # Thin U-shell. Radiused top rolls off into the PA4-L shoulder end caps.
 n='P17_Cowl';m.stage=8
 m.plan1(n,'어깨 아치와 기어 가드','Y',1,(0,-55,26),'Hip',COL,'shell')
 a=chain([(-63,-12),(-63,33)],arc((-46,33),17,180,90,14),[(53,50)],arc((53,33),17,90,0,14),[(70,-12),(68.87,-12)],arc((53,33),15.87,0,90,14),[(-46,48.87)],arc((-46,33),15.87,90,180,14),[(-61.87,-12)])
 m.shape(n,'Y',-103.95,-69.0,a)
 # end relief at roll fork
 for x in [-59,67]:
  m.shape(n,'Y',-102.7,-58,rect((x,1),12,32,1.),mode='cut')
 # Face, clear the moving crank and hub. Mid-plane gap at -101.60
 a=chain([(-63,-12),(-63,33)],arc((-46,33),17,180,90,14),[(53,50)],arc((53,33),17,90,0,14),[(70,-12),(62,-20),(32,-20),(19,-11),(-21,-11),(-37,-19),(-52,-19)])
 profile=Polygon(a).difference(unary_union([disc(H0,16.6),bar((32.2,13),(50.7,16),20.2),disc(K0,15.)]))
 section(m,n,'Y',-104.05,-103.05,profile,'join')
 for a,b in [((-53,6),(-45,32)),((-46,35),(-28,42)),((-26,42),(45,42)),((48,41),(60,32))]:
  m.shape(n,'Y',-104.45,-103.66,arcslot(a,b,1.4),mode='cut')
 for i,x in enumerate([-34,48]):
  m.cyl(n,'Z',48,52,(x,-74.05),1.72,'cut')
 n='P11_Bridge'
 m.plan1(n,'적색 상부 브리지','Z',1,(0,0,48),'Hip',RED,'shell')
 p=[(-45,-74),(-38,-81),(-15,-90),(18,-90),(26,-86),(54,-82),(60,-74),(55,-69),(34,-68),(22,-71),(-23,-68),(-39,-68)]
 # continuous stripe with split inside edge
 poly=Polygon(p).buffer(-2).buffer(2,quad_segs=5).difference(Polygon([(-18,-77),(-10,-84),(14,-84),(33,-79),(23,-77)]).buffer(1.,quad_segs=5))
 section(m,n,'Z',50,52.88,poly)
 for i,x in enumerate([-34,48]):
  q=(x,-74.05);m.cyl(n,'Z',49,54,q,1.76,'cut')
  m.cyl(n,'Z',51.02,54,q,3.35,'cut')
  m.button('Roof'+str(i+1),'상부 브리지','Z',q,51.02,-1,8,False)

