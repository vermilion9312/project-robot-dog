"""B05 actuated coupled rocker. Common servo envelopes match the fit gauges."""
from kin import *
from dataclasses import dataclass
@dataclass(frozen=True)
class Axis:
    id:str;name:str;parent:str;child:str;cx:float;cz:float
    @property
    def roll(self):return self.id=='R'
    @property
    def sign(self):return 1 if self.roll else -1
    @property
    def ax(self):return 'X' if self.roll else 'Y'
    def p(self,s,t):return (s,t) if self.roll else (self.cx+t,self.cz+s)
    def h(self,h):return h+7.45 if self.roll else -55.5-h
    def xyz(self,s,t,h):return pos(self.ax,self.h(h),self.p(s,t))
    def box(self,s,t,ds,dt,r=0):return rect(self.p(s,t),ds if self.roll else dt,dt if self.roll else ds,r)
    def poly(self,ps):return [self.p(*p) for p in ps]
    def ears(self):return [self.p(10.45+i*24.6,j*5) for i in (-1,1) for j in (-1,1)]

R=Axis('R','벌림','Base','Hip',0,0)
H=Axis('H','허벅지','Hip','Thigh',*H0)
K=Axis('K','크랭크','Hip','Crank',*K0)
FACE=46.1
BORE=16.08
C='#48484b'; O='#d71d23'
def gripkey(a,i):return a.id+'Ear'+str(i+1)
def hornkey(a,i):return a.id+'Disc'+str(i+1)
def lin(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))
def uframe(a,b):
    x,y=vec(a,b);l=hypot(x,y)
    return lambda s,t=0:shift(a,(s*x-t*y)/l,(s*y+t*x)/l)
def cubic(a,b,c,d,n=8):
    return [tuple(round((1-t)**3*i+3*t*(1-t)**2*j+3*(1-t)*t*t*k+t**3*h,6) for i,j,k,h in zip(a,b,c,d)) for t in [p/n for p in range(n+1)]]
def chain(*curves):
    l=[]
    for seq in curves:
        for p in seq:
            if not l or norm(vec(l[-1],p))>.0001:l.append(p)
    if norm(vec(l[-1],l[0]))<.0001:l.pop()
    return l
def arc(c,r,a,b,n=12):return [shift(c,r*cos(radians(a+(b-a)*i/n)),r*sin(radians(a+(b-a)*i/n))) for i in range(n+1)]
def spline(self,n,h,d,*loops,mode='new'):
    self.c('sketch.create',plane='XZ',name='L'+str(len(self.cmds))+'_'+n,offset=min(h,d))
    for pts in loops:self.c('sketch.spline.fit_point',points=[[x,-z] for x,z in pts],periodic=True)
    self.c('sketch.constraint.fix',entities=['s'+str(i+1) for i in range(len(loops))],fixed=True)
    self.c('sketch.finish')
    self.c('solid.extrude',distance=abs(d-h),**self.style(n,mode))
def roundEdge(self,n,h,p,r):
    self.c('solid.fillet',body=n,edges=[pos('Y',h,p)],radius=r)
    self.known.pop(n,None)
class Machine(CAD):
    def servo(self,a):
        self.stage={'R':2,'H':4,'K':4}[a.id];self.group=a.parent
        g=a.id;ax=a.ax;h=a.h;p=a.p;s=a.sign;end=p(0,0)
        exp=self.axisex(ax,38*s)
        def case(part,label,color=BK):
            key=g+'_'+part;self.register(key,a.name+' '+label,color,'servo',exp);return key
        n=case('Servo','MG996R')
        self.shape(n,ax,h(1.2),h(38.2),a.box(10.45,0,40.9,20,1.45))
        self.rim(n,ax,h(38.2),a.p(10.45,10),.72)
        self.rim(n,ax,h(1.2),a.p(10.45,10),.62)
        for i,j in enumerate([-1,1]):
            name=case('Ear'+str(i+1),'장착 귀',C)
            self.shape(name,ax,h(28),h(30.6),a.box(10.45+j*23.725,0,6.55,20,.9),
                       *[ring(v,1.74) for v in a.ears()[i*2:i*2+2]])
        for i,q in enumerate(a.ears()):self.button(gripkey(a,i),a.name+' 서보 귀',ax,q,h(30.6),-s,8)
        self.sleeve(case('Gear','출력 보스',C),ax,h(38.2),h(41.1),end,7.7,1.54)
        self.group=a.child
        def piece(part,label,color,kind='horn'):
            key=g+'_'+part;self.register(key,a.name+' '+label,color,kind,self.axisex(ax,s*50));return key
        self.sleeve(piece('Spline','25T 축',AU),ax,h(41.1),h(43.6),end,2.74,1.52)
        self.sleeve(piece('Neck','혼 목',AL),ax,h(41.6),h(43.6),end,4.7,2.75)
        self.shape(piece('Horn','25T 금속 혼',MET),ax,h(43.6),h(FACE),ring(end,10),ring(end,1.53),*[ring(q,1.51) for q in plus(end)])
        n=piece('OEM','동봉 중앙 나사',AL)
        self.cyl(n,ax,h(FACE),h(48.7),end,3.35)
        self.rim(n,ax,h(48.7),shift(end,3.35),.42)
        self.cyl(n,ax,h(39.4),h(46.35),end,1.47,'join')
        self.shape(n,ax,h(47.45),h(49.4),[shift(end,*v) for v in
           [(-.5,-2.2),(.5,-2.2),(.5,-.5),(2.2,-.5),(2.2,.5),(.5,.5),(.5,2.2),(-.5,2.2),(-.5,.5),(-2.2,.5),(-2.2,-.5),(-.5,-.5)]],mode='cut')

    # Cable routes in assembled position. The two leads share the rear exit above P10.
    def cables(self):
        a=R;self.group='Base';self.stage=2
        def corner(e):
            return [(-10,e)]+arc((-10.75,6.5),6.5-e,-90,-180,9)+[(-17.25+e,18)]
        self.register('R_Lead','벌림 케이블 통과 영역',BK,'wire',(12,7,25))
        self.shape('R_Lead','X',a.h(4.1),a.h(9.1),a.poly([(v,-z) for v,z in corner(.85)+corner(-.85)[::-1]]))
        self.register('R_Plug','벌림 커넥터 통과 영역',BK,'wire',(12,7,25))
        self.shape('R_Plug','X',a.h(2.6),a.h(10.6),a.box(-17.25,-25,3,14,.6))
        self.stage=4;self.group='Hip'
        for a,sgn in [(H,1),(K,-1)]:
            ex=(0,22,20);x=a.cx+sgn*19.5
            def wall(e):
                path=[(-e,-10)]+arc((6.5,-10.75),6.5+e,180,270,9)
                path+=arc((13,-10.75),6.5+e,270,360,9)+[(19.5+e,21.8)]
                return [(a.cx+sgn*u,v) for u,v in path]
            self.register(a.id+'_Lead',a.name+' 내부 U자 경로',BK,'wire',ex)
            self.shape(a.id+'_Lead','Y',-64.6,-59.6,wall(.85)+wall(-.85)[::-1])
            self.register(a.id+'_Elbow',a.name+' 후방 출구',BK,'wire',ex)
            elbow=arc((-51.1,21.8),13.5,180,90,13)+arc((-51.1,21.8),8.5,90,180,13)
            self.shape(a.id+'_Elbow','X',x-.85,x+.85,elbow)
            self.register(a.id+'_Plug',a.name+' 안쪽 커넥터',BK,'wire',ex)
            self.shape(a.id+'_Plug','Y',-51.1,-37.1,rect((x,32.8),3,8,.55))
    def pitch_seat(self,a):
        # One inward-facing structural web and four channels, open at the
        # cable side. Dowels on the back retain the original screw pattern.
        n='P02_Cradle'
        self.stage=3;self.group='Hip'
        if a==H:
            self.plan(n,'두 서보용 중공 어깨 프레임',C,'Y',1,(0,29,0))
            self.shape(n,'Y',-55.5,-51.9,rect((21.5,10.45),71.8,64,4.4),
                       rect((-1,10.45),16.6,36.8,4.9),
                       rect((46.6,10.45),10.6,36.8,3.9),
                       rect((22.2,29),13.4,21,4),rect((24.7,-1),9.6,31,3.6))
            for i,x in enumerate([15,37]):
                for j,z in enumerate([-10,10]):
                    self.cyl(n,'Y',-55.75,-47.5,(x,z),4.65,'join')
                    self.hs(n,'Back'+str(i*2+j+1),'Y',(x,z),-47.5,-1)
        for side in (-1,1):
            z=10.45+side*26.35
            # Keep both threaded ears full-depth, with rounded inspection
            # windows under the free ends and space for the ribbon cable.
            self.shape(n,'Y',-83.5,-54.5,rect((a.cx,z),24.6,11.3,1.8),mode='join')
            if side>0:
                for edge in [-1,1]:
                    self.shape(n,'Z',30,44,rect((a.cx+edge*7.05,-65.25),6.2,16.3,1.4),mode='cut')
            else:
                self.shape(n,'Z',-23,-9,rect((a.cx,-70.65),16.8,6.6,1.5),mode='cut')
                direction=1 if a==H else -1
                self.shape(n,'Y',-57.7,-66.65,rect((a.cx+direction*6.8,-16.25),17.8,14,1.6),mode='cut')
        x=a.cx+(-11.9 if a==H else 11.9)
        self.shape(n,'Y',-79.5,-54.1,rect((x,10),3.1,56,1.34),mode='join')
        self.shape(n,'X',x-3,x+3,rect((-67.1,10.3),15.6,32.8,5.7),mode='cut')
        for i,q in enumerate(a.ears()):self.hs(n,gripkey(a,i),'Y',q,-83.5,1)
        self.hs(n,'Roof'+a.id,'Z',(a.cx,-64),42.45,-1)

    def basket(self,a):
        if not a.roll:return self.pitch_seat(a)
        self.stage=1 if a.roll else 3;self.group=a.parent
        ax=a.ax;h=a.h;box=a.box
        n='P01_Dock' if a.roll else 'P02_Cradle'
        if a.roll:
            self.plan(n,'벌림 서보 고정대',C,'X',1,(-45,8,0))
            self.shape(n,ax,h(-8.5),h(0),box(10.45,0,64,30,5))
            self.hs(n,'RAxle',ax,(0,0),h(-8.5),1)
        for i in [-1,1]:
            u=10.45+i*26.35
            self.shape(n,ax,h(-.7),h(28),box(u,0,11.3,29.8,2.4),mode='join')
            self.shape(n,ax,h(-.5),h(10.8),box(10.45,12.83*i,50.3,4.46,1.4),mode='join')
        self.shape(n,ax,h(-.65),h(.6),box(10.45,0,42.8,23.4,3.4),mode='join')
        self.shape(n,ax,h(.85),h(11.15 if a.roll else 29),box(-16.2,0,12.6,2.2),mode='cut')
        self.cyl(n,ax,h(-10),h(2),a.p(22.2,0),5,'cut')
        for i,q in enumerate(a.ears()):self.hs(n,gripkey(a,i),ax,q,h(28),-a.sign)
        if a.roll:
            self.shape(n,'X',9.8,18.85,rect((-16.55,-8.1),13.25,19,1),mode='cut')
            for j,(x,t) in enumerate([(4.2,-9),(4.2,9),(24.6,-9),(24.6,9)]):
                self.hs(n,'Foot'+str(j+1),'Y',(x,t),-21.55,1)
                self.pan_screw('Foot'+str(j+1),'몸통과 벌림 베이스','Y',(x,t))
        # PA4-L. Core the inside of the servo beds. The exterior stays intact.
        # h=0 is the old rear pad. Keep the servo register rim and a 2.4 mm
        # rear web, with full thickness around the four Back screws and R axle.
        if a.roll:
            self.shape(n,ax,h(-6.1),h(1.2),box(17.2,0,23.6,20.8,2.5),mode='cut')
            for side in [-1,1]:
                self.shape(n,ax,h(-6.1),h(1.2),box(-2.85,side*7.75,10.7,5.3,1.9),mode='cut')
            # The upper ear rail is a U-section. Lower rail carries 4 inserts.
            self.shape(n,'Y',30.4,37.6,rect((17.6,-1.2),16.5,21.2,2.4),mode='cut')
            self.shape(n,'Y',19.5,44,rect((18,16.45),48,8),mode='cut')
            self.shape(n,'Y',39.8,44,rect((17.6,0),47,42),mode='cut')
            # Full-depth relief away from the opposite-side bearing seat.
            self.shape(n,'X',-2,9.6,rect((18,0),19.6,17.5,3.5),mode='cut')
            for sign in [-1,1]:
                self.shape(n,'Z',sign*9.5,sign*16.5,rect((12.9,9.5),5.8,27,2.1),mode='cut')

    def saddle(self):
        self.stage=3;self.group='Hip';n='P10_Saddle'
        self.plan(n,'벌림축과 어깨를 잇는 중공 레일',C,'Y',1,(0,16,0))
        self.shape(n,'Y',-47.5,-41.2,rect((-22,0),132.3,30,3.8))
        # Large apertures preserve continuous upper and lower chords.
        for x,w in [(-52,47),(-2,20),(26,7)]:
            self.shape(n,'Y',-49,-36,rect((x,0),w,17.5,3),mode='cut')
        self.shape(n,'Y',-49,-36,rect((-64,-16.5),13,11.5,1.8),mode='cut')
        for key,x in [('BackL',15),('BackR',37),('RD',-20.4),('RS',-83.85)]:
            for j,z in enumerate([-10,10]):
                p=x,z;short=key.startswith('R')
                tag=key+str(j+1) if short else 'Back'+str((1 if x==15 else 3)+j)
                seat=-44.8
                self.cyl(n,'Y',-48,-35,p,1.75,'cut')
                self.cyl(n,'Y',seat,-35,p,3.84,'cut')
                self.button(tag,'어깨 연결 레일','Y',p,seat,-1,8)

    def hornfit(self,n,a):
        ax=a.ax;h=a.h;p=a.p(0,0)
        self.cyl(n,ax,h(FACE+6),h(FACE+23),p,11.45,'cut')
        self.cyl(n,ax,h(FACE-1),h(FACE+10),p,4.2,'cut')
        for i,q in enumerate(plus(p)):
            self.cyl(n,ax,h(FACE-1),h(FACE+10),q,1.75,'cut')
            self.button(hornkey(a,i),a.name+' 금속 혼',ax,q,h(FACE+6),-a.sign,8,False,a.id+'_Horn')
    def bearing(self,n,key,name,axis,p,face,s,station):
        # face is the fixed housing. moving arm starts 0.5 outward.
        def h(t):return face+s*t
        def ex(t):return self.axisex(axis,s*t)
        self.cyl(n,axis,h(-1),h(14),p,7.0,'cut')
        self.cyl(n,axis,h(1.5),h(14),p,BORE/2,'cut')
        self.tube(key+'_Outer',name+' 외륜','bearing',AL,axis,p,h(1.5),h(6.5),8,3.86,ex(40))
        moving=self.group;self.group=station
        self.tube(key+'_Inner',name+' 내륜','bearing',MET,axis,p,h(1.5),h(6.5),3.78,2.5,ex(40))
        self.tube(key+'_Sleeve',name+' 기성 부싱 d3 D5 L4','bearing',AU,axis,p,h(2),h(6),2.475,1.525,ex(46))
        for i in range(3):
            self.tube(key+'_Shim'+str(i+1),name+' 평와셔 Ø7 '+str(i+1)+'/3','washer',AL,axis,p,h(i*.5),h((i+1)*.5),3.5,1.6,ex(13+6*i))
        if key=='N':
            self.tube('W_NAxle','무릎 외측 심 Ø3×6×0.2','washer',AL,axis,p,h(6.5),h(6.7),3,1.5,ex(52))
            self.button('NAxle',name+' 피벗',axis,p,h(6.7),-s,12,False)
        else:self.button(key+'Axle',name+' 피벗',axis,p,h(6.5),-s,12)
        self.group=moving
    def rollarm(self,drive):
        self.stage=10;self.group='Hip'
        n='P03_Drive' if drive else 'P04_Idler'
        face=53.55 if drive else -1.55;s=1 if drive else -1;tag='D' if drive else 'S'
        self.plan(n,'벌림축 '+('구동 브래킷' if drive else '지지 브래킷'),C,'X',s,(55*s,0,0))
        depth=8.10 if drive else 8.60
        self.shape(n,'X',face,face+s*depth,ring((0,0),15))
        self.shape(n,'X',face,face+s*depth,[(-2,-14),(23,-15),(28.5,-15),(28.5,15),(23,15),(-2,14)],mode='join')
        for j in [-1,1]:
            self.hs(n,'R'+tag+str(1 if j<0 else 2),'Y',(face+s*depth*.5,j*10),28.5,-1)
        self.shape(n,'X',face-s,face+10*s,arcslot((18,-5),(18,5),6.8),mode='cut')
        if drive:self.hornfit(n,R)
        else:
            self.bearing(n,'R','벌림','X',(0,0),-1.05,-1,'Base')
            self.cyl(n,'X',-7.55,-12,(0,0),8.38,'cut')
    # P17 is the graphite bezel. P22 carries its two inserts and the bottom return.
    def roof(self):
        from shoulder import roof
        roof(self)
    def rocker(self):
        self.group='Crank';self.stage=6;n='P15_Crank'
        self.plan(n,'K 구동 크랭크',BK,'Y',-1,(28,-32,10))
        self.shape(n,'Y',-101.6,-113.1,ring(K0,13.7))
        self.shape(n,'Y',-101.6,-113.1,arcslot(K0,A,15),mode='join')
        self.hornfit(n,K)
        self.hs(n,'AAxle','Y',A,-113.1,1)
        self.group='Rocker';n='P07_Rocker'
        self.plan(n,'초승달형 동축 로커',O,'Y',-1,(-12,-37,20))

        out=chain(arc((0,0),21,155,380,16),
            [(21,16),(22,25),(20.5,33),(7,39),(-10,39),(-25,34),(-33,27),(-36,21),(-34,14),(-26,10),(-22,10)])
        spline(self,n,-113.1,-105.1,out)
        roundEdge(self,n,-113.1,out[3],3.6)
        roundEdge(self,n,-105.1,out[3],1.4)
        self.cyl(n,'Y',-104,-114,H0,15.25,'cut')
        recess=[(-17,28),(-10,32.3),(0,33.6),(8,32),(7,28),(-3,28),(-14,24.7)]
        spline(self,n,-111.55,-114,recess,mode='cut')
        roundEdge(self,n,-113.1,recess[3],.72)
        self.cyl(n,'Y',-112,-132.1,P,6.8,'join')
        roundEdge(self,n,-132.1,shift(P,-6.8),1.6)
        self.hs(n,'UAxle','Y',P,-132.1,1);self.hs(n,'BAxle','Y',B,-113.1,1)
        self.group='Coupler';self.stage=7;n='P16_Coupler'
        self.plan(n,'검은 연결 링크',BK,'Y',-1,(23,-65,19))
        self.shape(n,'Y',-113.6,-122.2,arcslot(A,B,15))
        roundEdge(self,n,-122.2,shift(A,7.5),.85)
        self.shape(n,'Y',-117.7,-124,arcslot(lin(A,B,.38),lin(A,B,.62),6),mode='cut')
        for q,key,station in [(A,'A','Crank'),(B,'B','Rocker')]:
            self.group='Coupler'
            # The bearing pockets open directly through the flat coupler face.
            self.cyl(n,'Y',-113,-125,q,4.3,'cut')
            self.cyl(n,'Y',-114.6,-125,q,5.04,'cut')
            self.cyl(n,'Y',-118.6,-125,q,5.35,'cut')
            self.tube(key+'_Outer','MR105ZZ 외륜','bearing',AL,'Y',q,-114.6,-118.6,5,3.12,(0,-70,0))
            self.group=station
            self.tube(key+'_Inner','MR105ZZ 내륜','bearing',MET,'Y',q,-114.6,-118.6,3.04,2.5,(0,-70,0))
            self.tube(key+'_Sleeve','기성 부싱 d3 D5 L3','bearing',AU,'Y',q,-115.1,-118.1,2.475,1.525,(0,-66,0))
            for i,x in enumerate([-113.1,-118.6]):
                self.tube(key+'_Thin'+str(i+1),'ZC-A3615 알루미늄 심 Ø6×1.5','washer',AL,'Y',q,x,x-1.5,3,1.5,(0,-23-29*i,0))
            self.button(key+'Axle','짧은 링크 축','Y',q,-120.1,1,12,False)
    def caps(self):
        # Removable friction shims/tape in the skirt clearance. Never touch the bolt heads.
        self.stage=10
        for name,group,col,q,d in [('P20_HCover','Thigh',IV,H0,123.6),('P21_KCover','Crank',BK,K0,113.1)]:
            self.group=group
            self.plan(name,'탈착용 혼 캡 '+group,col,'Y',1,(0,-94,0))
            self.cyl(name,'Y',-d+1.95,-d+.15,q,11.16)
            roundEdge(self,name,-d+.15,shift(q,11.16),.44)
            self.cyl(name,'Y',-d+3,-d-5,q,4.25,'cut')
    def blanks(self):
        self.basket(R);self.servo(R)
        rotate=list(self.meta)
        for a in [H,K]:self.basket(a);self.servo(a)
        self.cables();rotate+=['R_Lead','R_Plug']
        self.c('solid.move',bodies=rotate,axis=[1,0,0],origin=[0,0,0],angle=90,name='Vertical_roll_drive')
        self.rotated=set(rotate)
        def turn(a):return [a[0],-a[2],a[1]]
        for r in self.inserts:
            if r['id'] in rotate:r.update(p=turn(r['p']),s=turn(r['s']))
        for r in self.bolts:
            if r['id'] in rotate:r.update(top=turn(r['top']),axis=turn(r['axis']))
        before=set(self.meta)
        self.rollarm(True);self.rollarm(False)
        block=set(rotate)|(self.meta.keys()-before)
        self.c('solid.move',bodies=sorted(block),translate=[-78,-76,0],name='Outboard_roll_axis')
        for ds,ref in [(self.inserts,'p'),(self.bolts,'top')]:
            for row in ds:
                if row['id'] in block:row[ref]=[row[ref][0]-78,row[ref][1]-76,row[ref][2]]
        self.saddle();self.roof()
        self.thigh();self.rocker();self.blade();self.linkage();self.caps()
        return self
    def assembly(self):
        self.blanks()
        self.finish();joints(self)
        return self



def _thigh(self):
    from shortleg import thigh
    return thigh(self)
def _blade(self):
    from shortleg import blade
    return blade(self)
def _linkage(self):
    from shortleg import linkage
    return linkage(self)
Machine.thigh=_thigh
Machine.blade=_blade
Machine.linkage=_linkage
