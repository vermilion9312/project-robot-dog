from outlines import *
from scipy.optimize import linprog
from itertools import combinations
S=get()
def solve(f,margin=10):
 items=read(f)
 geom=[place(S[p['id']],p['rotation'],p['x'],p['y']).simplify(.045)for p in items]
 n=len(items)
 bonus=np.array([.6 if q['id'].startswith(('P01','P02','P03','P07','P17')) else .15 for q in items])
 c=np.zeros(n*2+1);c[-1]=-1
 bounds=[(margin-t.bounds[k],300-margin-t.bounds[k+2])for t in geom for k in [0,1]]+[(0,14)]
 use=geom[:];u=np.zeros(2*n+1);best=None
 for k in range(14):
    a=[];b=[];gap=1e4
    for i,j in combinations(range(n),2):
        pi,pj=use[i],use[j]
        if pi.distance(pj)>35:continue
        d=np.diff(sh.shortest_line(pi,pj).coords,axis=0)[0]
        mag=np.linalg.norm(d)
        if mag<1e-5:break
        g=mag-bonus[i]-bonus[j]
        gap=min(gap,g)
        row=np.zeros(n*2+1)
        row[2*i:2*i+2]=d/mag;row[2*j:2*j+2]=-d/mag
        b.append(g+np.dot(row,u))
        row[-1]=1
        a.append(row)
    else:
        if not best or gap>best[0]:best=(gap,u.copy())
        travel=min(4.0,1.7 if k<6 else .55)
        result=linprog(c,A_ub=a,b_ub=b,bounds=[(max(lo,x-travel),min(hi,x+travel))for x,(lo,hi) in zip(u[:-1],bounds[:-1])]+[bounds[-1]],method='highs')
        if not result.success:break
        u=result.x
        use=[af.translate(g,*u[2*i:2*i+2]) for i,g in enumerate(geom)]
        continue
    break
 _,u=best
 for i,p in enumerate(items):
    p['x']+=u[2*i];p['y']+=u[2*i+1]
 geom=[place(S[p['id']],p['rotation'],p['x'],p['y']) for p in items]
 span=sh.total_bounds(geom);dx,dy=(300-span[:2]-span[2:])/2
 for p in items:p['x']+=dx;p['y']+=dy
 distances=[(geom[i].distance(geom[j]),items[i]['id'],items[j]['id'])for i,j in combinations(range(n),2)]
 print(f.name,min(distances),span,flush=True)
 return min(d[0]for d in distances),items
if __name__=='__main__':
 candidates=[solve(D/'checks'/(f+'.json'))for f in ('pack6','pack9','pack12','alternate_pack')]
 g,t=max(candidates,key=lambda p:p[0]);print('final',g)
 store(D/'checks/chosen.json',sorted(t,key=lambda r:r['id']))
