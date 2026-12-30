"""Produce a rigid XY layout for the 24 right front parts, centered on 300 square bed."""
import numpy as np, shapely as sh, json, math, random, itertools, sys
from pathlib import Path
from shapely import affinity
D=Path(__file__).resolve().parents[1]
SRC=D.parent/'PA4-L-MG125-G-FR'/'STL'
def shapes():
    out={}
    for p in sorted(SRC.glob('*.stl')):
        n=p.stem
        if 'P19_' in n:continue
        a=np.fromfile(p,offset=84,dtype='(12,)f4,u2')['f0'].astype(float)
        t=a[a[:,2]>1.e-8,3:].reshape(-1,3,3)[:,:,:2].copy()
        # Exact conservative convex footprint. Use raw triangulated mesh for the final width and height.
        h=sh.MultiPoint(np.unique(t.reshape(-1,2),axis=0)).convex_hull
        out[n]=h
    return out
polys=shapes()
def angle(g):
    xy=np.array(g.minimum_rotated_rectangle.exterior.coords)
    v=xy[1]-xy[0]
    a=-math.degrees(math.atan2(v[1],v[0])) % 90.
    return a if 1.<a<89. else 0.
if '--dims' in sys.argv:
    su=0;sb=0
    for n,g in polys.items():
        a=angle(g)
        m=affinity.rotate(g,a)
        x,y,X,Y=m.bounds
        su+=g.buffer(3).area;sb+=(X-x+6)*(Y-y+6)
        print(n,round(a,2),round(g.area),round(X-x,1),round(Y-y,1))
    print(su,sb);quit()
from functools import lru_cache
from scipy.spatial import ConvexHull
class Rot:
    def __init__(self,n,a):
        self.id=n
        self.angle=round(a,5)
        m=affinity.rotate(polys[n],self.angle,origin=(0,0))
        x,y,X,Y=m.bounds
        self.p=affinity.translate(m,-x,-y)
        self.pxy=np.array(self.p.simplify(0.075,preserve_topology=False).exterior.coords)[:-1]
        self.W=X-x;self.H=Y-y
        self.w=math.ceil(self.W*U);self.h=math.ceil(self.H*U)
        self.r=GAP/2+0.105+(.58 if n[:3] in ('P01','P02','P03') else 0)
@lru_cache(None)
def pair(a,b):
    # a placed already, b moves.
    pts=(a.pxy[:,None,:]-b.pxy[None,:,:]).reshape(-1,2)
    hull=sh.Polygon(pts[ConvexHull(pts).vertices]).buffer(a.r+b.r,quad_segs=8)
    xy=np.array(hull.exterior.coords)[:-1]*U
    xy=np.roll(xy,-xy[:,1].argmin(),axis=0);xy=np.vstack([xy,xy[0]])
    hi=xy[:,1].argmax()
    ys=np.arange(math.ceil(xy[0,1]+1.e-7),math.floor(xy[hi,1]-1.e-7)+1)
    q=xy[hi:][::-1]
    l=np.interp(ys,xy[:hi+1,1],xy[:hi+1,0]);r=np.interp(ys,q[:,1],q[:,0])
    st=np.ceil(np.minimum(l,r)).astype('i')
    en=np.floor(np.maximum(l,r)).astype('i')
    return ys,st,en
def tryone(ids,method):
    done=[];costs=[]
    for index,n in enumerate(ids):
        best=1.e20;choice=None
        W=H=S
        order=shapes4[n].copy();random.shuffle(order)
        if index==0:order=order[:1]
        for b in order:
            w=W-b.w+1;h=H-b.h+1
            # Mark colliding horizontal intervals with a 2D interval difference array.
            occ=np.zeros((h,w+1),dtype=np.int8)
            for a,i,j in done:
                ys,l,r=pair(a,b)
                lo=max(0,-j-ys[0]);hi=min(len(ys),h-j-ys[0])
                if hi<=lo:continue
                y=ys[lo:hi]+j
                occ[y,(l[lo:hi]+i).clip(0,w)]+=1
                occ[y,(r[lo:hi]+i+1).clip(0,w)]-=1
            z=occ[:,:w].cumsum(axis=1,dtype='i1')==0
            if not z.any():continue
            xx=z.argmax(axis=1);yy=np.where(z.any(axis=1))[0]
            xx=xx[yy]
            if method=='bottom':cost=yy+.01*xx+.005*b.w
            elif method=='left':cost=xx+.01*yy+.005*b.h
            elif method=='rect':cost=np.maximum(xx+b.w,yy+b.h)+.05*(xx+yy)
            elif method=='diag':cost=xx+yy+.01*np.maximum(xx+b.w,yy+b.h)
            elif method=='circle':cost=(xx+b.w/2)**2+(yy+b.h/2)**2
            elif method=='bottom2':cost=yy+b.h+.03*xx
            elif method=='left2':cost=xx+b.w+.03*yy
            idx=cost.argmin()
            if cost[idx]<best:
                best=cost[idx];choice=(b,int(xx[idx]),int(yy[idx]))
        if choice is None:break
        done.append(choice)
    return done
def improve(done):
    from scipy.optimize import linprog
    count=len(done)
    pos=np.array([[x/U,y/U]for _,x,y in done])
    geos=[a.p for a,_,_ in done]
    bounds=[]
    for a,_,_ in done:
        bounds.extend([(0.,S/U-a.W),(0.,S/U-a.H)])
    for iter_ in range(10):
        hulls=[affinity.translate(p,*xy)for p,xy in zip(geos,pos)]
        A=[];b=[]
        for i,j in itertools.combinations(range(count),2):
            seg=sh.shortest_line(hulls[i],hulls[j]);v=np.diff(seg.coords,axis=0)[0]
            unit=v/np.linalg.norm(v)
            row=np.zeros(count*2+1)
            row[2*i:2*i+2]=unit;row[2*j:2*j+2]=-unit;row[-1]=1.
            margin=done[i][0].r+done[j][0].r-GAP-.21
            A.append(row);b.append(unit@(v+pos[i]-pos[j])-margin)
        cost=np.zeros(count*2+1);cost[-1]=-1.
        sol=linprog(cost,A,b,bounds=bounds+[(0,None)],method='highs')
        assert sol.success
        pos=sol.x[:-1].reshape(count,2)
        if iter_ and -sol.fun-prev<1.e-5:break
        prev=-sol.fun
    return [(item[0],float(px*U),float(py*U))for item,(px,py) in zip(done,pos)]
def save(done):
    if '--lp' in sys.argv:done=improve(done)
    usedx=max(x/U+a.W for a,x,y in done);usedy=max(y/U+a.H for a,x,y in done)
    dx=(300-usedx)/2;dy=(300-usedy)/2
    pos={a.id:affinity.translate(a.p,dx+x/U,dy+y/U) for a,x,y in done}
    nearest=min((pos[n].distance(pos[m]),n,m)for n,m in itertools.combinations(pos,2))
    print('used, closest',usedx,usedy,nearest,flush=True)
    if nearest[0]<GAP:return False
    out=[dict(id=a.id,rotation=a.angle,x=dx+x/U,y=dy+y/U) for a,x,y in done]
    if '--dry' in sys.argv:
        print(json.dumps(out))
    else:
        (D/'checks/alternate_pack.json').write_text(json.dumps(out,indent=2))
    return True
if __name__=='__main__':
    U=int(sys.argv[1]);GAP=float(sys.argv[2]);S=int(float(sys.argv[3])*U)
    random.seed(56)
    shapes4={}
    for n,g in polys.items():
        a=angle(g)
        if n[:3] in ('P01','P02','P03'):a=0
        shapes4[n]=[Rot(n,a+90*k) for k in range(1 if n in ('P14_Hub','P20_HCover','P21_KCover') else 4)]
    high=0;left=10000
    print('initialized',flush=True)
    for rep in range(int(sys.argv[4]) if len(sys.argv)>4 else 500):
        weight=random.uniform(0.0,.4)
        def cost(n):
            b=shapes4[n][0]
            return ((b.W+GAP)*(b.H+GAP))**(1-weight)*max(b.W,b.H)**(2*weight)*random.uniform(.85,1.18)
        ids=sorted(polys,key=cost,reverse=True)
        method=random.choice(['bottom','left','diag','circle','rect','bottom2','left2'])
        sol=tryone(ids,method)
        remain=sum(polys[n].area for n in ids[len(sol):])
        if remain<left:
            left=remain
            print(rep,method,len(sol),remain,ids[len(sol):],flush=True)
        if not remain and save(sol):break
