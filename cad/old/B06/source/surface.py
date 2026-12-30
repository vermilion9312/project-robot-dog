"""B06. Continuous, concentric roof and wedge profile. Dimensions in mm."""
from leg import *
from forms import Forms, test
from frame import DECK, SOLE, ROOF, TOP, sizes, midholes, endholes, lidholes, xform, rails
RHO=3600
PEAK=67.4
CY=PEAK-RHO
W=126.
T=3.6
BOSS=54.45
def arch(x,t=0):return CY+sqrt((RHO-t)**2-x*x)
def crown(self,n,t,op):
    self.cyl(n,'Y',-150,150,(0,CY),RHO-t,op)
def hull(self,n,a,t):
    # From the center split to the return at the lower chin. All joins tangent.
    outer=not t
    c=(0,CY);r=RHO-t
    A=degrees(math.acos(217/RHO));B=25;C0=-27
    def ray(c,r,u):return (c[0]+r*cos(radians(u)),c[1]+r*sin(radians(u)))
    b=ray(c,RHO-20,A)
    e=ray(b,20-13,B)
    d=ray(e,33,B-90)
    g=ray(d,13-14,C0)
    f=ray(g,(g[1]-(SOLE+14))/cos(radians(C0)),C0-90)
    p=lambda q:[q[0]*a,-q[1]]
    self.c('sketch.create',plane='XZ',name=n+'Profile'+str(len(self.cmds)),offset=t-W)
    def arc3(q,r,m,o):
        self.c('sketch.arc.three_point',start=p(ray(q,r,m)),through=p(ray(q,r,(m+o)*.5)),end=p(ray(q,r,o)))
    def line(*pts):self.c('sketch.line',points=list(map(p,pts)),infer=False)
    start=.22 if outer else -.6
    arc3(c,r,degrees(math.acos(start/r)),A)
    arc3(b,20-t,A,B)
    line(ray(b,20-t,B),ray(d,13-t,B))
    arc3(d,13-t,B,C0)
    u=ray(d,13-t,C0);v=ray(f,14-t,C0)
    z=SOLE if outer else -32
    line(u,(u[0]+(u[1]-z)*math.tan(radians(C0)),z),(start,z),(start,arch(start,t)))
    self.c('sketch.constraint.fix',entities=['a'+str(i) for i in range(1,4)]+['l1','l2','l3','l4'],fixed=True)
    self.c('sketch.finish')
    self.c('solid.extrude',distance=2*(W-t),**self.style(n,'new'))
    self.soften(n,[(a*129,s*(W-t),arch(129,t)) for s in (-1,1)],13.5-t)
def shell(self,a):
    n='F11_Hood' if a==1 else 'F12_Trunk'
    self.plan(n,('전방' if a==1 else '후방')+' 일체형 바디 · 범퍼 / 좌우 어깨',C,'X',a,(a*25,0,96))
    hull(self,n,a,0);hull(self,n+'_die',a,T)
    self.c('solid.combine',target=n,tools=[n+'_die'],operation='cut')
    return n
if __name__=='__main__':
    for what in sys.argv[1:]:
        m=Forms();globals()[what](m,*([1] if what!='service' else []));test(m,'test_'+what)
