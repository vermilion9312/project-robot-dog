"""PA4-L MG125-J. Assembly axes +X nose +Y left, Z vertical. Distances in mm."""
from frame125 import section
from drive import *
from nose import optics, CX, R
from shapely.geometry import box
from shapely import affinity
S=(-1,1)
deck=-23.4
BELLY_SKIN = 1.2
SPLICE_T = 3.4
DOCK_RADIUS, DOCK_BASE = 5.65, -28.0
# Both docks face +X. Each foot uses a local 82 x 19 mm screw rectangle.
STATION_X, STATION_Y = 112., 10.
def anchors(a):
 return [(a*STATION_X+dx,(STATION_Y+y)*t) for dx in [-48,34] for t in S for y in (18,37)]
def posts(a):
 return [(a*x,s*y) for x,y in [(51.5,10),(183,10) if a>0 else (182.5,12.5)] for s in S]
def seam(a):return [(a*15,s*y) for y in (14,38) for s in S]
def wings(a):return [(a*14,s*54) for s in S]
def ends(a):
 # Lateral front sockets clear the central camera. Paired rear sockets fit inside the spring returns.
 x,y = (192,20) if a>0 else (191.35,6.5)
 return [(a*x,s*y) for s in S]
from pcb_outline import OUTLINE, MOUNTS, POSTS, THICKNESS, RADIUS, POST_D, MOUNT_D, AREA
PCB_X, PCB_Z = -34., 4.
def on_frame(p):return (PCB_X+p[0],p[1])
def pads(a):
 # Preserve the four rear pedestals for drop-in retrofits. No threads or fasteners there.
 if a==-1:return [(x,s*y) for x,y in [(-171.5,15),(-110.5,17.5)] for s in S]
 return [on_frame(p) for p in MOUNTS[4*a:4*a+4]]
def pcb_mass():
 # Preserve the existing fitted component budget and charge only the bare-area change.
 rho=.00185
 def bare(w,h):return (w*h-(4-pi)*3**2-4*pi*(MOUNT_D/2)**2)*THICKNESS*rho
 return dict(substrate=AREA*THICKNESS*rho,logic=32-bare(75,90),
             interface=22-bare(60,56),power=75-bare(70,60))
def rounded(points,r=4):
 return Polygon(points).buffer(-r).buffer(r,quad_segs=6)
def uni(lst):return unary_union(lst)
def label(a):return 'F' if a>0 else 'R'
class Hull(CAD):
 def __init__(self,pilot_radius=1.52):
  super().__init__()
  assert pilot_radius in (1.52,1.25)
  self.pilot_radius=pilot_radius
  self.frame_taps=[]
 def pilot(self,n,p,z,s,key,L=7,through=False):
  assert key not in self.tapped
  insert=key.startswith(('Splice','Wing','End','Crown'))
  if insert:
   self.insert_socket(n,key,'Z',p,z,s,L,through,pilots=self.pilot_radius==1.25)
  else:
   # Nominal post-tap thread envelope. Machining geometry uses Ø2.50.
   self.cyl(n,'Z',z-.23*s,z+(L+(.25 if through else 0))*s,p,self.pilot_radius,'cut')
  self.tapped[key]=n
  self.frame_taps.append(dict(key=key,part=n,p=pos('Z',z,p),s=unit('Z',s),metric='M3',depth=L,through=through,
                             kind='insert' if insert else 'tap',socket_depth=6. if insert else None))
 def tap_record(self):
  db={b['id'][2:]:b for b in self.bolts}
  assert len(self.frame_taps)==46 and len(db)==62 and not self.seats
  assert sum(r['kind']=='insert' for r in self.frame_taps)==24
  assert Counter(b['length'] for b in self.bolts)=={8:54,14:8}
  assert not any(v.get('category')=='nut' for v in self.meta.values())
  records=[]
  for row in self.frame_taps:
   b=db[row['key']]
   assert b['receiver']==row['part'] and b['axis']==row['s'],(row,b)
   offset=[x-y for x,y in zip(row['p'],b['top'])]
   assert all(d or abs(v)<1e-6 for d,v in zip(b['axis'],offset))
   grip=round(sum(v*d for v,d in zip(offset,b['axis']))-b['head_height'],6)
   length=b['length']
   penetration=round(length-grip,6)
   assert grip>0 and 5.7<=penetration<=row['depth'],(row,b,penetration)
   insert=row['kind']=='insert'
   drill=4. if insert else 2.5
   if insert:
    assert (grip,penetration)==((6.22,7.78) if row['key'].startswith('Crown') else (2.1,5.9))
    b['insert_id']='I_'+row['key']
   b.update(grip=grip,penetration=penetration,engagement=5. if insert else penetration)
   records.append(dict(**row,grip=grip,length=length,penetration=penetration,
                       bottom_margin=None if row['through'] else round(row['depth']-penetration,6),
                       pitch=.5,pilot_diameter=drill,drill=drill,engagement=b['engagement'],cut_mm=row['depth'],
                       insert_id=b.get('insert_id'),tip_relief_diameter=3.4 if insert else None))
  return records
 def bolt(self,key,desc,p,z,s,L,rec,washer=False):
  self.button(key,desc,'Z',p,z,s,L,washer,rec)
  self.meta['B_'+key]['g']=round(.286+.045*L,3)
  if washer:self.meta['W_'+key]['g']=.12
 def floor(self,a):
  n='F01_Front' if a>0 else 'F02_Rear';side=label(a)
  self.stage=1
  self.plan(n,'전방 평바닥과 내측 리브' if a>0 else '후방 평바닥과 내측 리브',COL,'Z',-1,(a*36,0,-60))
  from belly_h import belly,LOW
  outer,grid=belly(a)
  self.shape(n,'Z',LOW,LOW+BELLY_SKIN,*outline(outer))
  self.shape(n,'Z',LOW+BELLY_SKIN-.1,deck,*outline(grid),mode='join')
  for p in pads(a)+[p for p in pads(0) if p[0]*a>0]:
   self.cyl(n,'Z',deck-.32,deck+1.4,p,4,'join')
  for family,pp in [('Dock',anchors(a)),('Splice',seam(a)),('Wing',wings(a)),('End',ends(a))]:
   for i,p in enumerate(pp):
    key=family+side+str(i+1)
    self.cyl(n,'Z',-31,-22.8,p,1.77,'cut')
    self.cyl(n,'Z',-31,-25,p,3.86,'cut')
    if family=='Dock':
     receiver=side+('R' if p[1]<0 else 'L')+'_P01_Dock'
     self.bolt(key,'어깨 하중점',p,-25,1,8,receiver,True)
     # P01 lives in the leg module. Its mounting face is flush with deck.
     mount=('L' if p[0]<a*STATION_X else 'R')+('1' if abs(p[1])>STATION_Y+25 else '2')
     self.bolts[-1].update(grip=2.1,penetration=5.9,engagement=5.,insert_id=receiver[:2]+'_I_Mount'+mount)
    elif family=='Splice':self.bolt(key,'전후 중앙 연결판',p,-25,1,8,'F19_Keel',True)
    else:
     receiver=('F03_Right' if p[1]<0 else 'F04_Left') if family=='Wing' else ('F07_Bow' if a>0 else 'F08_Stern')
     self.bolt(key,'옆구리' if family=='Wing' else '범퍼',p,-25,1,8,receiver,True)
  # Integral board columns replace both purchased tubes and through-bolts.
  for slot in (a,0):
   z=21. if slot<0 else PCB_Z
   for idx,p in enumerate(pads(slot),1):
    if a*p[0]<0:continue
    self.cyl(n,'Z',deck+.7,z,p,3.15,'join')
    if slot<0:
     self.cyl(n,'Z',z+.23,z-9.,p,1.25,'cut')
    else:self.pilot(n,p,z,-1,('PCBHead' if slot else 'PCBMain')+str(idx),9.)
  for i,p in enumerate(posts(a)):
   self.cyl(n,'Z',deck-.4,47.8,p,4.65,'join')
   # Inboard vent, above the belly, keeps the unthreaded lightening bore
   # connected to air without drilling through the outside surface.
   x,y=p
   self.cyl(n,'Y',y-(5.35 if y>0 else -5.35),y,(x,deck+5.6),1.2,'cut')
   self.cyl(n,'Z',deck-3.4,35,p,3.07,'cut')
   self.pilot(n,p,47.8,-1,'Crown'+side+str(i+1),10.5)
 def splice(self):
  n='F19_Keel'
  self.plan(n,'하부 중앙 연결 보강판',COL,'Z',1,(0,0,22))
  pp=seam(-1)+seam(1)
  a=uni([bar((x,-38),(x,38),11) for x in [-15,15]]+[bar((-15,y),(15,y),9) for y in [-38,-14,14,38]])
  # The through-relieved insert bosses retain the 3.4 mm reinforcing web.
  section(self,n,'Z',deck,deck+SPLICE_T,a)
  for i,p in enumerate(pp):
   key='Splice'+label(p[0])+str(i%4+1)
   self.cyl(n,'Z',-22,deck+6.4,p,5,'join')
   self.pilot(n,p,deck,1,key,6.4,True)

 def crown(self,a):
  self.stage=5
  n='F11_Hood' if a>0 else 'F12_Trunk'
  other='F01_Front' if a>0 else 'F02_Rear'
  def rim(pts,r):
   p=rounded([(a*x,y) for x,y in pts],r)
   return list(p.exterior.coords)[:-1]
  def skin(n,z0,z1):
   for z,op in [(z1,'intersect'),(z0,'cut')]:
    self.cyl(n,'X',a*40,a*214,(0,z-850),850,op)
  self.plan(n,('전방' if a>0 else '후방')+' 곡면 후드',COL,'Z',-1,(a*40,0,72))
  shell=rim([(43.5,-60),(173,-60),(190.45,-55),(190.45,55),(173,60),(43.5,60)],6)
  self.shape(n,'Z',44,57,shell)
  # Keep five 0.2 mm layers at the crown with downturned lips at both spans.
  skin(n,52.05,53.05)
  for x in [82,152]:
   self.shape(n,'Z',43,59,arcslot((x*a,-22),(x*a,22),3.4),mode='cut')
  # Turned-down inner lips and annular locating sleeves carry hood loads.
  for y in [-48,48]:
   self.shape(n,'Z',44.6,50.98,arcslot((51*a,y),(172*a,y),1.55),mode='join')
  self.shape(n,'Z',47.05,52.26,rect((188.95*a,0),1.7,111,.6),mode='join')
  for p in posts(a):
   self.cyl(n,'Z',47.8,52.6,p,5,'join')
   self.cyl(n,'Z',46,55,p,1.74,'cut')
  b='F14_TrussF' if a>0 else 'F15_TrussR'
  self.plan(b,'적색 곡면 브리지 '+label(a),RED,'Z',-1,(a*42,0,95))
  out=rim([(44.5,-34),(62,-46),(154,-46),(189.6,-26),(189.6,26),(154,46),(62,46),(44.5,34)],9.5)
  inn=rim([(62,-17),(84,-36),(146,-36),(173,-18),(173,18),(146,36),(84,36),(62,17)],13.5)
  self.shape(b,'Z',46,60,out,inn)
  skin(b,53.19,56.05)
  self.c('solid.fillet',body=b,edges=[[a*95,46,56.05-850+sqrt(850**2-46**2)],[a*95,36,56.05-850+sqrt(850**2-36**2)]],radius=1.08,name=b+'_rim')
  for i,p in enumerate(posts(a)):
   key='Crown'+label(a)+str(i+1)
   self.cyl(b,'Z',45,59,p,1.75,'cut')
   self.cyl(b,'Z',53.52,59,p,3.77,'cut')
   self.bolt(key,'브리지와 상판',p,53.52,-1,14,other,True)
 def waist(self,s):
  self.stage=3
  n='F03_Right' if s<0 else 'F04_Left'
  self.plan(n,'허리 곡면 프레임 '+('좌' if s>0 else '우'),COL,'X',1,(-10,54*s,0))
  # 1.36 wall on arch. Cut-out surrounds the black inset.
  side=lambda y,z:(y*s,z)
  def bend(r):
   return [side(94+r*cos(i*pi/32),32+r*sin(i*pi/32)) for i in range(17)]
  self.shape(n,'X',-31.2,21.8,[side(49.85,50),*bend(18)[::-1],side(112,-22),side(110.64,-22),*bend(16.64),side(49.85,48.64)])
  # Overhang at the top of the moving-shoulder gap, open at the spring plane.
  self.shape(n,'X',20.4,35.15,[side(55,50),*bend(18)[::-1],side(112,17.5),side(110.64,17.5),*bend(16.64),side(55,48.64)],mode='join')
  self.shape(n,'X',20.34,29.28,[side(110.64,-15.8),side(112,-15.8),side(112,19.2),side(110.64,19.2)],mode='join')
  self.shape(n,'X',20,21.45,[side(54,49),side(94,49),side(106,42),side(111,28),side(111,-6),side(60,-6),side(54,3)],mode='join')
  prof=rounded([(-28,-13),(-14,30),(18,30),(5,-13)],6)
  inner=prof.buffer(-2)
  self.shape(n,'Y',105*s,116*s,list(inner.exterior.coords)[:-1],mode='cut')
  b='F05_FasciaR' if s<0 else 'F06_FasciaL'
  self.plan(b,'탈착식 허리 패널',BK,'Y',s,(0,s*83,0))
  self.shape(b,'Y',109.39*s,110.64*s,list(prof.exterior.coords)[:-1])
  self.shape(b,'Y',110.4*s,111.6*s,list(inner.buffer(-.32).exterior.coords)[:-1],mode='join')
  for x in (-14,14):
   p=(x,s*54)
   # Column and gusset behind each wing.
   self.cyl(n,'Z',deck,49.5,p,5.25,'join')

   self.pilot(n,p,deck,1,'Wing'+label(x)+str(1 if s<0 else 2),9.35,True)
   self.pilot(n,p,50,-1,'Spine'+label(x)+str(1 if s<0 else 2),9.85,True)
   self.cyl(n,'Z',-14.05,40.15,p,3.53,'cut')
   self.shape(n,'X',x-.88,x+.88,[side(57.5,-22.5),side(111.4,-22.5),side(111.4,-19.2),side(59,-15.2),side(59,46),side(91,49),side(57.5,49)],mode='join')
  self.shape(n,'Z',-23.15,-21.65,rect((-4.7,s*108),52.5,7,2),mode='join')
 def fascia(self,a):
  self.stage=2
  n='F07_Bow' if a>0 else 'F08_Stern'
  self.plan(n,'복합 곡면 센서 범퍼' if a>0 else '곡면 후방 범퍼',COL,'X',a,(a*73,0,0))
  cx,r=(CX,R) if a>0 else (499.5,700)
  self.shape(n,'X',a*190.7,a*230,rect((0,12.1),203,69.4,14))
  self.cyl(n,'Z',-29,55,(cx,0),r,'intersect')
  # Open back. Limit the internal cut with a circular segment and a second orthogonal profile.
  def atY(y):return cx+a*sqrt((r-1.35)**2-y*y)
  cut=[(a*187,-100)]+[(atY(y),y) for y in range(-100,101,4)]+[(a*187,100)]
  self.shape(n,'Z',-21.36,45.56,cut,mode='cut')
  for s in S:
   self.shape(n,'X',a*190.7,a*192.97,rect((s*98.65,12),4.2,46,1.35),mode='join')
  # Tie thin floor and upper edge to rails.
  for i,p in enumerate(ends(a)):
   self.cyl(n,'Z',deck,46.4,p,4.7,'join')
   self.cyl(n,'Z',-11,47.5,p,2.97,'cut')
   self.pilot(n,p,deck,1,'End'+label(a)+str(i+1),9.4)
  if a==1:
   optics(self)
  else:
   for t in S:
    self.shape(n,'X',-191.8,-187.5,rect((t*56,-21),78,20,2.8),mode='cut')
   self.shape(n,'X',-207,-191,rect((0,12),97,18,7),mode='cut')
   b='F10_Service'
   self.plan(b,'후방 통풍 그릴',BK,'X',-1,(-96,0,0))
   self.shape(b,'X',-207,-191,rect((0,12),109,26,8))
   self.cyl(b,'Z',-35,60,(cx,0),r-1.67,'intersect')
   self.cyl(b,'Z',-35,60,(cx,0),r-3.15,'cut')
   for i in range(-5,6):self.shape(b,'X',-207,-191,arcslot((i*7-2,7),(i*7+2,17),3.6),mode='cut')
 def electronics(self):
  self.stage=4
  n='PCB_Unified'
  z=PCB_Z+THICKNESS
  masses=pcb_mass()
  self.register(n,'통합 PCB · 168×90×1.6','#126156','pcb',(0,0,64),g=masses['substrate'])
  assert [on_frame(q) for q in POSTS]==posts(1)[:2]
  self.shape(n,'Z',PCB_Z,z,[on_frame(p) for p in OUTLINE],
             *[ring(on_frame(p),MOUNT_D/2) for p in MOUNTS],
             *[ring(on_frame(p),POST_D/2) for p in POSTS])
  self.c('solid.fillet',name='PCB_NotchRoots',body=n,radius=RADIUS,
         edges=[[*on_frame(p),PCB_Z+THICKNESS/2] for p in OUTLINE if abs(p[1])==27])
  for slot,key in enumerate(['PCBMain','PCBHead']):
   for i,p in enumerate(pads(slot),1):
    self.bolt(key+str(i),'통합 기판 받침',p,z,-1,8,'F01_Front' if p[0]>0 else 'F02_Rear')
  def chip(key,u,v,W,H,ht,col=BK,g=0):
   part='PCB_'+key
   self.register(part,key+' · 실장 예시',col,'pcb',(0,0,70),g=g)
   self.shape(part,'Z',z,z+ht,rect((u,v),W,H,.75))
  chip('CPU',-6,3,23,29,3.2,AL,masses['logic']*.6)
  chip('PWM',19,3,12,17,2,BK,masses['logic']*.4)
  chip('Loom',2,-19,42,9,6.5,'#b53929',70)
  chip('Vision',0,31,24,24,5.1,AL,masses['interface']*.8)
  for k in S:
   chip('FFC'+str(2+k),127,k*21,8,34,4.5,LIGHT,masses['interface']*.1)
   for j in range(6):
    chip('Port'+str(k*10+11+j),67+8*j,35*k,6.8,8,6.5,DARK)
    chip('Fin'+str(k*10+11+j),71+6.6*j,k*14,4.7,17,11,AL,masses['power']/15)
  chip('Bus',88,0,28,8,8,'#bb563f',masses['power']*.2)
 def spine(self):
  self.stage=6
  n='F13_Spine'
  self.plan(n,'상부 연결재와 배터리 트레이',C,'Z',-1,(0,0,80))
  self.shape(n,'Z',50,53.7,rect((0,0),85.4,120,6),rect((0,0),81.2,84,5))
  for a in S:
   for i,p in enumerate(wings(a)):
    self.cyl(n,'Z',49,54.3,p,1.72,'cut')
    self.cyl(n,'Z',51.6,54.3,p,3.32,'cut')
    self.bolt('Spine'+label(a)+str(i+1),'중앙 상부 연결재',p,51.6,-1,8,'F03_Right' if i==0 else 'F04_Left')
  for x in (-31,31):
   for y in [-44.8,44.8]:
    self.cyl(n,'Z',15.6,51,(x,y),4.55,'join')

    self.pilot(n,(x,y),53.7,-1,'Hatch'+label(x)+('L' if y>0 else 'R'),9)
  # Build tray via connecting rails, not four isolated skins.
  for x in [-31,31]:
   self.shape(n,'Z',14.9,16.7,arcslot((x,-45),(x,45),9.3),mode='join')
  self.shape(n,'Z',14.9,16.7,rect((0,0),83.8,37.2,4),rect((0,0),42,19,4),mode='join')
  for x in [-31,31]:
   for y in [-44.8,44.8]:self.cyl(n,'Z',13,43,(x,y),2.98,'cut')
  for x in [-40.9,40.9]:
   self.shape(n,'Z',16,22,rect((x,0),1.9,29,.8),mode='join')
  for y in [-17.65,17.65]:
   for x in [-22,22]:
    self.shape(n,'Z',16,21,rect((x,y),25,1.82,.8),mode='join')
  b='F16_Hatch'
  self.plan(b,'배터리 정비 해치',BK,'Z',-1,(0,0,125))
  self.shape(b,'Z',53.7,57.2,rect((0,0),84.8,98.5,7))
  self.shape(b,'Z',53,56.0,rect((0,0),80.6,78,6),mode='cut')
  self.rim(b,'Z',57.2,(0,49.25),.82)
  for x in [-31,31]:
   for y in [-44.8,44.8]:
    key='Hatch'+label(x)+('L' if y>0 else 'R')
    self.cyl(b,'Z',53,58,(x,y),1.75,'cut')
    self.cyl(b,'Z',55.15,58,(x,y),3.42,'cut')
    self.bolt(key,'정비 해치',(x,y),55.15,-1,8,n)
  self.plan('F17_Grip','해치 마커',RED,'Z',1,(0,0,141))
  self.shape('F17_Grip','Z',57.2,58.3,arcslot((-10,-31),(10,-31),7.2),arcslot((-10,-31),(10,-31),4.1))
  def cell(k,tag,color,g):
   self.register('BAT_'+k,tag,color,'battery',(0,0,112),g=g)
   return 'BAT_'+k
  self.shape(cell('Pack','3S 배터리 · 79×33×26', '#39424a',145),'Z',16.7,42.7,rect((0,0),79,33,3.1))
  self.shape(cell('Strap','15 mm 벨크로 스트랩',BK,5),'X',-7.5,7.5,rect((0,29),40.4,31,2.1),rect((0,29),37.8,28.5,.27))
  self.shape(cell('XT60','배터리 연결부',AU,7),'Z',16.7,26.7,rect((-10,-32.3),34,16.4,2))
  self.shape(cell('XH','밸런스 플러그',IV,1),'Z',16.7,22.7,rect((-10,31),12,13,1))
 def geometry(self):
  for a in S:
   self.floor(a);self.crown(a);self.waist(a);self.fascia(a)
  self.splice();self.electronics();self.spine()
  for n,m in self.meta.items():
   if m['category']=='print':
    m['print_class']='structure' if n.startswith(('F01','F02','F19','F13')) else 'shell'
   else:assert 'g' in m,n
  return self
