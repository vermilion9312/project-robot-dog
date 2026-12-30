"""Gravity and dynamic screens for a free-foot bench lift, SI except CAD lengths (mm) and listed mass (g)."""
from export import *
import trimesh,csv
from itertools import product
def grams(n,meta,v):
    c=meta['category'];suffix=n.split('_')[-1]
    if suffix=='Servo':return 55
    if c in ['wire','servo'] or suffix=='Spline':return 0
    if suffix in ['Outer','Inner']:return (1.3 if suffix=='Outer' else .5) if n[0] in 'AB' else 4.3 if suffix=='Outer' else 1.2
    if c=='insert':return .43
    rho=1.24 if c=='print' else 2.7 if suffix in ['Horn','Neck','AlTube'] else 8.5 if suffix in ['Spacer','Sleeve','Mini1','Mini2'] else 1.2 if n=='Grip' else 7.85
    return rho*v*.001

def physical():
    m=Machine().assembly();geo=read('evidence/geometry.json')
    a={k:[] for k in groups}
    for n,p,f in meshdata():
        meta=m.meta[n];g=grams(n,meta,geo[n]['volume'])
        if not g:continue
        mesh=trimesh.Trimesh(p,f,process=False)
        a[meta['group']].append((n,g,mesh.center_mass,mesh.moment_inertia*(g/mesh.volume)))
    b={}
    for k,rows in a.items():
        w=sum(g for n,g,c,i in rows)
        cm=sum(g*c for n,g,c,i in rows)/w
        def par(r):return (r@r)*np.eye(3)-np.outer(r,r)
        I=sum(i+g*par(c-cm) for n,g,c,i in rows)
        b[k]=dict(mass_g=w,c_mm=cm.tolist(),I_g_mm2=I.tolist(),grams={n:g for n,g,c,i in rows})
    return b
def skewvec(X):return (X[2,1]-X[1,2])*.5,(X[0,2]-X[2,0])*.5,(X[1,0]-X[0,1])*.5
def loads(b,q,qd,qdd):
    # Generalized forces from rigid-body virtual work. Spatial derivatives in radians.
    e=1e-5;dt=1e-4
    t,phi,psi,la,lb=solution(q)
    ft=lambda v:fk(np.degrees(v)+q)
    jp=[ft(v) for v in np.eye(3)*e];jm=[ft(-v) for v in np.eye(3)*e]
    t1=ft(dt*qd+.5*dt*dt*qdd);t0=ft(-dt*qd+.5*dt*dt*qdd)
    g=np.zeros(3);a=np.zeros(3)
    def jac(n,p):return np.array([(move(x[n],p)-move(y[n],p))/(2*e*1000) for x,y in zip(jp,jm)])
    for n in groups[1:]:
        c=b[n]['c_mm'];mass=b[n]['mass_g']*.001
        x=t[n];r=x[:,:3];i=r@np.array(b[n]['I_g_mm2'])@r.T*1e-9
        j=jac(n,c)
        wj=np.array([skewvec((p[n][:,:3]-m[n][:,:3])@r.T/(2*e)) for p,m in zip(jp,jm)])
        omega=wj.T@qd
        dd=(t1[n]+t0[n]-2*x)/(dt**2)
        alpha=np.array(skewvec(dd[:,:3]@r.T))
        accel=move(dd,c)*.001
        g+=j[:,2]*mass*9.80665
        a+=j@(mass*accel)+wj@(i@alpha+np.cross(omega,i@omega))
    return dict(q=q.tolist(),phi=phi,psi=psi,G=g.tolist(),acc=a.tolist(),total=(g+a).tolist(),
         perN=(-jac('Shin',FOOT)[:,2]).tolist(),foot=move(t['Shin'],FOOT).tolist(),lever=[la,lb])
def report():
    b=physical();data=[]
    for l,r in zip(TRACK,TRACK[1:]):
        d=(np.array(r)-l);delta=np.radians(d)
        for u in np.arange(51)/50:
            q=l+d*(1-cos(pi*u))*.5
            data.append(loads(b,q,delta*pi*sin(pi*u),delta*2*pi*pi*cos(pi*u)))
    z=np.zeros(3);corners=[loads(b,np.array(v),z,z) for v in product(*LIMITS)]
    home=data[0];lift=data[203]
    def diff(q,L):
        x=solution(q,L)[0]
        return np.linalg.norm(move(x['Shin'],FOOT)-lift['foot'])
    err=[diff(q,LINK) for q in product((-4,-2),(9,11),(-25,-23))]
    rod=[diff(TRACK[4],u) for u in (108.5,109.5)]
    def peaks(rows,k):return np.abs([v[k] for v in rows]).max(0).tolist()
    grid=[solution((0.,h,k))[3:5] for h in range(-7,14) for k in range(-29,10)]
    summary=dict(sum_g=sum(p['mass_g'] for p in b.values()),mass_g={k:p['mass_g'] for k,p in b.items()},
      peak={k:peaks(data,k) for k in ('G','acc','total','perN')},corner_G=peaks(corners,'G'),angle_err_mm=max(err),rod_err_mm=max(rod),
      minimum_arms_grid=np.min(grid,axis=0).tolist(),minimum_arms_path=np.min([x['lever'] for x in data],axis=0).tolist(),
      neutral_to_lift=(np.array(lift['foot'])-home['foot']).tolist(),phi=lift['phi'],foot_min_z=min(q['foot'][2] for q in data))
    print(json.dumps(summary,indent=1))
    dump('evidence/load.json',dict(summary=summary,properties=b,cycles=data,limits=corners))
if __name__=='__main__':report()
