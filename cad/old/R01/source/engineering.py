"""Gravity and dynamic screens for a free-foot bench lift, SI except CAD lengths (mm) and listed mass (g)."""
from verify import *
import trimesh,csv
from itertools import product
def grams(n,meta,v):
    c=meta['category'];suffix=n.split('_')[-1]
    if suffix=='Servo':return 55
    if c in ['wire','servo'] or suffix=='Spline':return 0
    if suffix in ['Outer','Inner']:return 4.3 if suffix=='Outer' else 1.2
    if c=='insert':return .43
    rho=1.24 if c=='print' else 2.7 if suffix in ['Horn','Neck'] else 8.5 if suffix in ['Spacer','Sleeve'] else 1.2 if n=='Grip' else 7.85
    return rho*v*.001
groups=['Base','Hip','Thigh','Shin']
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
def loads(b,ang,qd,qdd):
    trans=fk(ang);knee=np.array([-33,0,-114.])
    R=trans['Hip'][:,:3];U=trans['Thigh'][:,:3]
    axis=np.array([[1.,0.,0.],R[:,1],R[:,1]])
    ax0=np.zeros(3);joint=np.array([ax0,ax0,U@knee])
    w=ax0.copy();alpha=ax0.copy();acc=ax0.copy()
    G=np.zeros(3);DYN=G.copy()
    def moment(i,r,F):return np.sum(axis[:i+1]*np.cross((r-joint[:i+1])*.001,F),axis=1)
    for j,group in enumerate(groups[1:]):
        if j==2:
            acc=np.cross(alpha,joint[2])+np.cross(w,np.cross(w,joint[2]))
        alpha=alpha+qdd[j]*axis[j]+qd[j]*np.cross(w,axis[j])
        w=w+qd[j]*axis[j]
        T=trans[group];p=b[group]
        c=move(T,p['c_mm']);r=c-joint[j]
        a=(acc+np.cross(alpha,r)+np.cross(w,np.cross(w,r)))*.001
        mass=p['mass_g']*.001
        G[:j+1]+=moment(j,c,np.array([0.,0.,mass*9.80665]))
        I=T[:,:3]@np.array(p['I_g_mm2'])@T[:,:3].T*1e-9
        DYN[:j+1]+=moment(j,c,mass*a)+axis[:j+1]@(I@alpha+np.cross(w,I@w))
    foot=move(trans['Shin'],(28,-68.55,-204))
    push=moment(2,foot,np.array([0.,0.,-1.]))
    return dict(G=G.tolist(),A=DYN.tolist(),total=(G+DYN).tolist(),N1=push.tolist(),foot=foot.tolist(),angle=list(ang))
def report(b):
    data=[]
    for l,r in zip(TRACK,TRACK[1:]):
        d=(np.array(r)-l);delta=np.radians(d)
        for u in np.arange(51)/50:
            a=l+d*(1-cos(pi*u))*.5
            data.append(loads(b,a,delta*pi*sin(pi*u),delta*2*pi*pi*cos(pi*u)))
    z=[0.]*3
    corner=[loads(b,v,z,z) for v in product((-6,6),(-8,13),(-27,8))]
    home=data[0];lift=data[203]
    err=[np.linalg.norm(np.array(loads(b,a,z,z)['foot'])-lift['foot']) for a in product((-4,-2),(9,11),(-23,-21))]
    def peaks(rows,k):return np.abs([v[k] for v in rows]).max(0).tolist()
    summary=dict(sum_g=sum(p['mass_g'] for p in b.values()),mass_g={k:p['mass_g'] for k,p in b.items()},peak={k:peaks(data,k) for k in ('G','A','total','N1')},corner_G=peaks(corner,'G'),home=home,lift=lift,angle_err_mm=max(err),foot_min_z=min(q['foot'][2] for q in data))
    print(json.dumps(summary,indent=1))
    dump('evidence/load.json',dict(summary=summary,properties=b,cycles=data,limits=corner))
if __name__=='__main__':report(physical())
