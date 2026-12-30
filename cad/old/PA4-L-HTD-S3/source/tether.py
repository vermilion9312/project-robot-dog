"""KSSC 2167 via the inboard H and K return beams, mm. Hardware stack under existing button seats."""
from cad import *
from spring_coil import add_coil
from math import hypot,atan2,degrees
A=(-23.,-46.); B=(48.5,-26.1); YC=-37.35
EXTRA=['HK_'+a+b for a in ['H','K'] for b in ['Base','Lower','Pin','Upper']]+['HK_Coil','HK_EyeH','HK_EyeK']
def anchor(self,key,p):
    label=key[0];prefix='HK_'+label
    self.tube('W_'+key,'M3 평와셔 · 인장축','washer',AL,'Y',p,-46.35,-45.85,3.5,1.6,(0,34,0))
    for name,y,l,r in [('Base',-45.85,6.,3.),('Lower',-39.85,1.,5.),('Pin',-38.85,3.,3.),('Upper',-35.85,1.,5.)]:
        title=('M3 대형 와셔 3.2×10×1' if r==5. else f'금속 부싱 3.2×6×{l:.0f}')
        self.tube(prefix+name,title+' · '+label,'washer',AL,'Y',p,y,y+l,r,1.6,(0,49+y+46,0))
    self.button(key,'인장축과 리턴 암','Y',p,-34.85,-1,20,washer=False)
def spring(self,a=A,b=B):
    self.group='Thigh';self.stage=6
    dx=b[0]-a[0];dz=b[1]-a[1];ln=hypot(dx,dz);u=dx/ln;w=dz/ln
    n='HK_Coil'
    self.register(n,'KSSC 2167 · 허벅지와 무릎 구동 보조',AU,'elastic',(0,50,-29))
    start=[a[0]+u*5.72,YC,a[1]+w*5.72]
    add_coil(self,n,start[:2],start[2],ln-11.44,10.,1.2,39.5)
    self.c('solid.move',bodies=[n],axis=[0,1,0],angle=degrees(atan2(dx,dz)),origin=start,name='HK_tangent')
    for c,p,sign in [('H',a,1),('K',b,-1)]:
        ctr=(p[0]+sign*.72*u,p[1]+sign*.72*w)
        self.tube('HK_Eye'+c,c+' 스프링 고리 · 단순화','elastic',AU,'Y',ctr,YC-.6,YC+.6,5.,3.8,(0,50,-29))
if __name__=='__main__':
    from modules import emit
    from leg import Machine
    emit(Machine().blanks(),EXTRA+['B_HTie0','B_KTie1','W_HTie0','W_KTie1'],'Tether')

