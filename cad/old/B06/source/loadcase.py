"""Gravity and dynamic screens for a free-foot bench lift, SI except CAD lengths (mm) and listed mass (g)."""
from delivery import *
import trimesh,csv
from itertools import product
def grams(n,meta,v):
    c=meta['category'];suffix=n.split('_')[-1]
    if suffix=='Servo':return 55
    if c in ['wire','servo'] or suffix=='Spline':return 0
    if suffix in ['Outer','Inner']:return (1.3 if suffix=='Outer' else .5) if n[0] in 'AB' else 4.3 if suffix=='Outer' else 1.2
    if c=='insert':return .43
    rho=(1.2 if n.startswith('P19') else 1034/(1248.9576821-16.91)) if c=='print' else 2.7 if suffix in ['Horn','Neck','AlTube'] else 8.5 if suffix in ['Spacer','Sleeve','Mini1','Mini2'] else 1.2 if n=='Grip' else 7.85
    return rho*v*.001

def physical():
    m=Machine().blanks();geo=read('evidence/unit.json')
    a={k:[] for k in groups}
    for n,p,f in meshdata(D/'unit.json'):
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
def loads(b,q,qd,qdd,contact=FOOT):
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
         perN=(-jac('Shin',contact)[:,2]).tolist(),foot=move(t['Shin'],contact).tolist(),lever=[la,lb])

def cases():
    from frame import Frame
    b=physical();z=np.zeros(3)
    g=read('evidence/frame.json')
    m=Frame().make()
    hardware=[(grams(n,t,g[n]['volume']),sum(g[n]['box'][s][0] for s in ['max','min'])/2) for n,t in m.meta.items() if t['category'] in ['washer','bolt','insert']]
    shell=756.80*sum(t['volume'] for n,t in g.items() if n in m.axes)/907200.793
    cx=sum(t['volume']*sum(t['box'][s][0] for s in ['max','min'])/2 for n,t in g.items() if n in m.axes)/sum(t['volume'] for n,t in g.items() if n in m.axes)
    frame=shell+sum(w for w,x in hardware)
    count=sum(v['mass_g'] for v in b.values())
    arm=sum(v['mass_g']*v['c_mm'][0] for v in b.values())
    moments=(shell*cx+sum(w*x for w,x in hardware)+4*arm)
    robot=frame+count*4
    home=loads(b,z,z,z);loadcases=[]
    for extra in [0,300,600]:
        kg=(robot+extra)*.001
        xbar=moments/(kg*1000)
        front=(xbar+140-FOOT[0])/280
        nf=kg*9.80665*front/2;nr=kg*9.80665*(1-front)/2
        f=lambda n:(np.array(home['G'])+np.array(home['perN'])*n).tolist()
        loadcases.append(dict(added_g=extra,kg=kg,cgX=xbar,front_N=nf,rear_N=nr,F_Nm=f(nf),R_Nm=f(nr)))
    tr=[loads(b,np.array(sample(i)),z,z) for i in range(33)]
    result=dict(leg=count,frame=frame,home=home,est=loadcases,free_peak_Nm=np.max(abs(np.array([x['G'] for x in tr])),axis=0).tolist())
    # Separate trade study. Contact at the geometrically lowest region of each rigid sole.
    q=np.array([5.,12.,8.])
    fwd=fk(q);T=fwd['Shin']
    V=next(v for n,v,f in meshdata(D/'unit.json') if n=='P19_Sole')
    Z=V@T[2,:3]+T[2,3];point=V[Z<=Z.min()+.025].mean(0)
    base=loads(b,q,z,z,point)
    altM=(moments-4*arm)+4*sum(v['mass_g']*move(fwd[g],v['c_mm'])[0] for g,v in b.items())
    trim=[]
    for extra in (0,300,600):
        kg=(robot+extra)*.001;xbar=altM/(1000*kg)
        front=(xbar+140-base['foot'][0])/280
        nf=kg*9.80665*front/2;nr=kg*9.80665*(1-front)/2
        force=lambda n:(np.array(base['G'])+np.array(base['perN'])*n).tolist()
        trim.append(dict(added_g=extra,kg=kg,cgX=xbar,front_N=nf,rear_N=nr,F_Nm=force(nf),R_Nm=force(nr)))
    result.update(alt=base,trim=trim)
    print(base,trim)
    dump('evidence/loadcase.json',result)
    out=[]
    for i,v in enumerate(tr):
        out.append([i,*v['q'],v['phi'],*v['foot'],*v['G']])
    with (D/'evidence/track.csv').open('w',encoding='utf-8-sig',newline='') as fh:
        w=csv.writer(fh);w.writerow(['프레임','R °','H °','K °','종아리 °','발 X','Y','Z','자중 R Nm','H Nm','K Nm']);w.writerows(out)
if __name__=='__main__':cases()


