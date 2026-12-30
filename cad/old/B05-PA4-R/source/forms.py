from cad import *
class Forms(CAD):
    def soften(self,n,p,r,g2=False):
        self.c('solid.fillet',body=n,edges=p if isinstance(p,list) and isinstance(p[0],(tuple,list)) else [p],radius=r,name='Blend_'+n+str(len(self.cmds)),**({'type':'g2'} if g2 else {}))
    def rounded(self,n,axis,h1,h2,poly,r,op='new'):
        self.shape(n,axis,h1,h2,poly,mode=op)
        self.soften(n,[pos(axis,(h1+h2)*.5,p) for p in poly],r)
    def loftx(self,n,a,values,op):
        profiles=[]
        for i,(u,w,h,r) in enumerate(values):
            sn=n+'Frame'+str(len(self.cmds))
            self.c('sketch.create',plane='YZ',name=sn,offset=a*u)
            self.c('sketch.rectangle.rounded',p0=[-w/2,11.5-h/2],p1=[w/2,11.5+h/2],radius=r,connect=False)
            self.c('sketch.constraint.fix',entities=['l1','l2','l3','l4','l5','a1','a2','a3','a4'],fixed=True)
            self.c('sketch.finish');profiles.append(dict(sketch=sn))
        self.c('solid.loft',sections=profiles,**self.style(n,op))
    def bow(self,n,a):
        self.loftx(n,a,[(211.4,201,63,21),(215.5,200,62,20.5),(220,191,56,19),(225,177,45,17),(229,141,31,13)],'new')
        self.loftx(n,a,[(210,195,57,17),(214.5,194,56,17),(219,184,49,15),(222,168,41,14),(225,141,27,11)],'cut')
        self.shape(n,'X',a*207,a*213.5,rect((0,11.45),66,66,5),mode='join')
        for y in [-24,24]:
            self.shape(n,'Y',y-5,y+5,[(a*x,z) for x,z in [(212,-21.55),(215,-21.55),(223,-6),(223,29),(215,44.45),(212,44.45)]],mode='join')
        self.shape(n,'X',a*226,a*231,rect((0,11.5),108,25,10),mode='cut')
        self.shape(n,'X',a*205,a*231,rect((0,11.5),55,15,6),mode='cut')
        # Open webs behind the vent panel, leave 5 mm at both insert lines.
        for z in [-5.5,28.5]:
            self.shape(n,'X',a*204,a*214,rect((0,z),35,14,3.8),mode='cut')
        for side in [-1,1]:
            self.shape(n,'X',a*209,a*232,arcslot((side*72,4),(side*79,19),7.5),mode='cut')
    def crown(self,n,z0,R,op,a=-225,b=225):
        self.cyl(n,'X',a,b,(0,z0-R),R,op)
def test(m,key):
    m.c('document.inspect',measure=True)
    try:d=sc(m.cmds,'--save',D/(key+'.sc'))[-1]
    except Exception as e:
        print(str(e));return
    print(key,[(f['name'],f['error'],f['warning']) for f in d['timeline'] if f['warning'] or f['error']])
    print([(b['name'],round(b['volume_mm3']),b['closed']) for b in d['bodies'] if b['name'].startswith('F')])

