"""MG125-GR. New shoulder and all reducers, mm in B05-PA4-L leg coordinates."""
from leg import *
from ring import ring as internal_gear, FIRST_H, LAST_H, OUTER_RADIUS
from shapely.geometry import Polygon,Point,LineString
from shapely.ops import unary_union
MOD=1.1
GAPS=.20
R0=(-72.,0.)
RC=(-27.8,0.)
# Matched pinion centreline. Derive the two pitch modules from fixed output axes.
INSET=5.
LEVEL=sqrt(31.**2-17.5**2)
HC=(-17.5,LEVEL)
KC=(17.5,LEVEL)
MODULES={'H':1.20,'K':(sqrt(25.5**2+LEVEL**2)-GAPS)/34,'R':MOD}
K_TRIM=9.625-8.75*MODULES['K']  # retain the full E pinion ligament at PCD14
HG=math.degrees(math.atan2(HC[1],HC[0]))
KG=math.degrees(math.atan2(KC[1],KC[0]-43))
CENT={'R':RC,'H':HC,'K':KC}
OUTS={'R':R0,'H':H0,'K':K0}
RAT={'R':3.,'H':3.6,'K':2.4}
COL='#36393e';DARK='#212328';LIGHT='#cecfca';RED='#d71924'
DISC_PCD=16.40
SECTOR_HUB_R=11.35
SECTOR_BEARING_R=5.055
def disc_sites(tag):
 # Balance the two M3 ligaments. Clock K clear of the eccentric A post.
 p=OUTS[tag]
 if tag=='H':return plus(p,DISC_PCD/2)
 assert tag=='K'
 return [at(p,radians(a),DISC_PCD/2) for a in (30,120,210,300)]
def at(p,a,r):
 return shift(p,cos(a)*r,sin(a)*r)
def gear(p,N,clock,low=0,high=None,module=MOD):
 # 20-degree involute, controlled tooth thinning. Half tooth gap at cut ends.
 r=module*N/2;rb=r*cos(radians(20));ra=r+module;rf=r-1.25*module
 if module==MODULES['K']:
  if N==20:rf+=K_TRIM
  if N==48:ra-=K_TRIM
 pitch=2*pi/N;phase=radians(clock)
 def inv(v):
  a=math.acos(min(rb/v,1.))
  return math.tan(a)-a
 def flank(v):return pitch/4+inv(r)-inv(v)-.055/r
 pts=[];last=N-1 if high==None else high
 for i in range(low,last+1):
  c=phase+pitch*i
  a0=flank(rf)
  pts.append(at(p,c-pitch/2,rf))
  pts.append(at(p,c-a0-.14/r,rf))
  start=max(rb,rf+.13)
  for j in range(5):
   v=start+(ra-start)*j/4
   pts.append(at(p,c-flank(v),v))
  pts.append(at(p,c,ra))
  for j in range(4,-1,-1):
   v=start+(ra-start)*j/4
   pts.append(at(p,c+flank(v),v))
  pts.append(at(p,c+a0+.14/r,rf))
 if high!=None:
  pts+=[at(p,phase+pitch*(last+.5),rf),p]
 return pts
def disc(c,r):return Point(c).buffer(r,quad_segs=8)
def bar(a,b,w):return LineString([a,b]).buffer(w*.5,quad_segs=5)
def ext(p):return list(p.exterior.coords)[:-1]
def outline(a):
 assert a.geom_type=='Polygon',a.geom_type
 return [ext(a)]+[list(r.coords)[:-1] for r in a.interiors if Polygon(r).area>.05]
class Drive(Machine):
 def plan1(self,n,title,ax,s,off,g,col=COL,style='structure'):
  self.group=g;self.plan(n,title,col,ax,s,off)
  self.meta[n]['print_class']=style
 def bush(self,tag,ax,p,h,s,typ,other):
  # M3 pivot on 3x5 sleeves; retaining washer grips only inner races
  def d(x):return h+x*s
  def t(suf,name,i,j,r,ri,col=AL,cat='bearing'):
   self.tube(tag+suf,name,cat,col,ax,p,d(i),d(j),r,ri,self.axisex(ax,s*33))
  g=self.group
  if typ=='double':
   for k in range(2):
    self.group=g;t('_Outer'+str(k),'MR105ZZ 외륜',1.+4*k,5.+4*k,5,3.12)
    self.group=other;t('_Inner'+str(k),'MR105ZZ 내륜',1.+4*k,5.+4*k,3.06,2.5,MET)
   t('_Sleeve','3×5×8 부싱',1.,9.,2.48,1.52,AU)
   t('_Shim','3×6×1 심',0,1.,3,1.53,MET,'washer')
   t('_Shim2','3×6×0.2 심',9.,9.2,3,1.53,MET,'washer')
   self.button(tag+'Pivot','감속 출력축',ax,p,d(9.2),-s,16,False)
  else:
   t('_Outer','625ZZ 외륜',1.5,6.5,8,3.87)
   self.group=other
   t('_Inner','625ZZ 내륜',1.5,6.5,3.80,2.5,MET)
   t('_Sleeve','3×5×4 부싱',2,6,2.48,1.52,AU)
   for j in range(3):t('_Shim'+str(j),'3×7×0.5 심',.5*j,.5*(j+1),3.5,1.53,MET,'washer')
   self.button(tag+'Pivot','벌림축 피벗',ax,p,d(6.5),-s,14)
  self.group=g
 def motor(self,id):
  self.stage=2
  roll=id=='R';p=CENT[id];s=1 if roll else -1;ax='X' if roll else 'Y'
  # h=46.1 horn mounting face. Input pinions ride directly on aluminium horns.
  def h(t):return (69 if roll else -93.6)+(t-46.1)*s
  def q(u=0,v=0):return shift(p,v,-u) if not roll else shift(p,v,u)
  def box(u,a,b,r):return rect(q(u),b,a,r)
  self.group='Base' if roll else 'Hip'
  def part(n,title,col=BK,cat='servo'):
   key=id+'_'+n;self.register(key,id+' · '+title,col,cat,self.axisex(ax,s*40));return key
  n=part('Servo','MG996R 6V')
  self.shape(n,ax,h(1.2),h(38.2),box(10.45,40.9,20,1.35))
  for t in [1.2,38.2]:self.rim(n,ax,h(t),q(10.45,10),.52)
  for j in [-1,1]:
   pts=[q(10.45+j*24.6,x) for x in [-5,5]]
   self.shape(part('Ear'+str((j+3)//2),'체결 귀',COL),ax,h(28),h(30.6),box(10.45+j*23.725,6.55,20,.8),*[ring(c,1.74) for c in pts])
   for i,c in enumerate(pts):
    key=id+'Ear'+str(i+2+j)
    self.button(key,'서보 장착',ax,c,h(30.6),-s,8,False)
  self.sleeve(part('Boss','보스',COL),ax,h(38.2),h(41.1),p,7.7,1.54)
  self.group=id+'Input'
  def hp(n,title,col=MET):return part(n,title,col,'horn')
  self.sleeve(hp('Spline','25T',AU),ax,h(41.1),h(43.6),p,2.74,1.53)
  self.sleeve(hp('Neck','혼 목',AL),ax,h(41.6),h(43.6),p,4.7,2.75)
  self.shape(hp('Horn','Ø20 PCD14 M3 금속 혼'),ax,h(43.6),h(46.1),ring(p,10),ring(p,1.53),*[ring(v,1.51) for v in plus(p)])
  n=hp('OEM','동봉 중앙 나사',AL)
  self.cyl(n,ax,h(46.1),h(48.6),p,3.25)
  self.cyl(n,ax,h(39.42),h(46.4),p,1.47,'join')
  self.shape(n,ax,h(47.6),h(49),rect(p,4,.94),mode='cut')
  n='G_'+id+'Pinion'
  self.plan1(n,id+f' 20T 모듈 {MODULES[id]:.5g} 피니언',ax,s,self.axisex(ax,s*50),id+'Input',LIGHT,'gear')
  self.shape(n,ax,h(46.1),h(51.7),gear(p,20,{'R':180,'H':HG,'K':KG+180}[id]+9,module=MODULES[id]),ring(p,3.59),*[ring(v,1.64) for v in plus(p)])
  for i,v in enumerate(plus(p)):self.button(id+'Pin'+str(i+1),'피니언 → 금속 혼',ax,v,h(51.7),-s,8,False)
 def output(self,id):
  self.stage=4
  p=OUTS[id];isH=id=='H';tag='Thigh' if isH else 'Crank'
  n='G_'+id+'Sector'
  self.plan1(n,id+' 부채꼴 기어 '+('72T 내접' if isH else '48T 외접')+' 환산','Y',-1,(0,-45,6),tag,RED if isH else COL,'gear')
  # Y rotation positive = negative in (X,Z) drawing. Range −7..32 and −24..39.2
  pts=internal_gear(p,72,HG,FIRST_H,LAST_H,module=MODULES['H']) if isH else gear(p,48,KG,-5,7,module=MODULES['K'])
  tip=(-24,-45) if isH else (57.5,-15)
  def arcband(a,b,r1,r2):
   seq=np.linspace(radians(a),radians(b),max(9,int((b-a)/2)+1))
   return Polygon([at(p,t,r2) for t in seq]+[at(p,t,r1) for t in seq[::-1]])
  basic=[Polygon(pts),disc(p,SECTOR_HUB_R),bar(p,tip,9.5)]
  if isH:
   # Return on the back side of the pinion swept envelope and broad spring lug.
   basic.extend([arcband(HG+46,HG+87,44.85,47.95),
                 arcband(HG+72,HG+88,6.8,47.95),
                 bar(at(p,radians(HG+80),39.8),tip,9.5)])
  a=unary_union(basic).simplify(.005)
  assert a.geom_type=='Polygon'
  self.shape(n,'Y',-93.6,-99.2,*outline(a))
  if isH:
   # Radial gusset and 1.32 mm web clear the four rotating pinion heads.
   rib=arcband(HG+72.5,HG+87.5,15.7,46.9)
   self.shape(n,'Y',-98.5,-102.52,ext(rib),mode='join')
   web=arcband(HG+5*(FIRST_H-.5)+1.,HG+86.8,15.55,47.45)
   self.shape(n,'Y',-101.29,-102.61,ext(web),mode='join')
   lip=arcband(HG+5*(FIRST_H-.5)+2.,HG+82,45.05,47.27)
   self.shape(n,'Y',-98.7,-102.16,ext(lip),mode='join')
  self.cyl(n,'Y',-92.86,-101.6,p,SECTOR_HUB_R,'join')
  self.cyl(n,'Y',-93.1,-101.6,tip,5,'join')
  self.cyl(n,'Y',-92,-103,p,4.1,'cut')
  self.cyl(n,'Y',-93.60,-103,p,SECTOR_BEARING_R,'cut')
  for j,c in enumerate(disc_sites(id)):
   key=id+'Disc'+str(j+1)
   self.hs(n,key,'Y',c,-101.6,1)
  self.hs(n,id+'Tie','Y',tip,-93.1,-1)
  self.bush(id,'Y',p,-92.6,-1,'double','Hip')
 def rplate(self,drive):
  self.stage=3
  tag='RD' if drive else 'RS';s=1 if drive else -1
  face=68.5 if drive else -60.5
  def d(h):return face+s*h
  n='G_RSector' if drive else 'P04_Idler'
  self.plan1(n,'R · '+('60T 환산 부채꼴' if drive else '외측 지지 암'),'X',s,(s*36,0,0),'Hip',RED if drive else COL,'gear' if drive else 'structure')
  rd_a=(-76.7+INSET,-14.) if drive else (-87,-9)
  a=unary_union([disc(R0,11.3),bar(rd_a,(-87,9),10.2),bar(R0,rd_a,10),bar(R0,(-87,9),10),*([Polygon(gear(R0,60,0,-3,3))] if drive else [])])
  self.shape(n,'X',d(.5),d(6.1),ext(a))
  self.cyl(n,'X',d(.55),d(7.1),R0,11.3,'join')
  self.cyl(n,'X',d(0),d(8),R0,7.1,'cut')
  self.cyl(n,'X',d(1.5),d(8),R0,8.045,'cut')
  self.cyl(n,'X',d(6.5),d(8),R0,8.4,'cut')
  if not drive:
   self.shape(n,'X',d(.5),d(7.95),arcslot((-72,-10.8),(-72,-22),10),mode='join')
   self.cyl(n,'X',d(1.5),d(8.1),R0,8.045,'cut')
   self.hs(n,'RLever','X',(-72,-22),d(7.95),1)
  self.bush(tag,'X',R0,face,s,'single','Base')
  for j,c in enumerate([rd_a,(-87,9)]):
   self.cyl(n,'X',d(-1),d(7),c,1.74,'cut')
   self.cyl(n,'X',d(3.1),d(7),c,3.2,'cut')
   self.button(tag+str(j+1),'어깨 양단','X',c,d(3.1),-s,8,False)

