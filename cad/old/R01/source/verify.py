"""CAD mesh collision and tool screening. Requires manifold3d and numpy."""
from export import *
from itertools import product
from manifold3d import Manifold,Mesh64
import hashlib
def axisrot(ra,which):
    co,si=cos(radians(ra)),sin(radians(ra))
    if which=='x':return np.array([[1,0,0],[0,co,-si],[0,si,co]])
    return np.array([[co,0,si],[0,1,0],[-si,0,co]])
def aff(mat,t=(0,0,0)):return np.column_stack([mat,t])
def fk(ang):
    r,h,k=ang
    hip=axisrot(r,'x');upper=hip@axisrot(h,'y');lower=upper@axisrot(k,'y')
    knee=np.array(K.xyz(0,0,0))
    return {'Base':aff(np.eye(3)),'Hip':aff(hip),'Thigh':aff(upper),'Shin':aff(lower,(upper-lower)@knee)}
def move(t,p):return t[:,:3]@p+t[:,3]
def state(v):return {key:np.array([ps[coord] for coord in ('x','y','z','origin')]).T for key,ps in v.items()}
def obj(p,f):
    mesh=Mesh64(vert_properties=np.ascontiguousarray(p,dtype=np.float64),tri_verts=np.ascontiguousarray(f,dtype=np.uint64))
    mesh.merge()
    m=Manifold(mesh)
    if m.is_empty() or m.volume()<=0:raise ValueError(m.status())
    return m
def meshpack():
    bodies={}; geo=read('evidence/geometry.json');m=Machine().assembly()
    for n,p,f in meshdata():
        try:b=obj(p,f)
        except:print(n);raise
        v=geo[n]['volume']
        if abs(b.volume()-v)>v*.04:raise ValueError((n,b.volume(),v))
        bodies[n]=b
    assert bodies.keys()==m.meta.keys()
    print('Loaded',len(bodies),flush=True)
    return bodies,m
def mat(A):return np.vstack((A,[0,0,0,1]))
def bbox(B):return np.asarray(B.bounding_box())
def pairs(B,groups,evidence):
    r=read('model.json')
    g=['Base','Hip','Thigh','Shin']
    cache={};errors=[];stats=[];raw=[];feet=[];additional=[];record={};tested=0
    states=list(zip(r['angles'],[state(v) for v in r['samples']]))
    extra=[((x,y,z),fk((x,y,z))) for x,y,z in product((-6,6),(-8,13),(-27,8))]
    extra+=[(v,fk(v)) for v in [(x,y,z) for x,y,z in product((-4,-2),(9,11),(-23,-21))]]
    for i,(ang,t) in enumerate(states+extra):
        err=max(abs((fk(ang)[k]-t[k])).max() for k in g);errors.append(err)
        if i<len(states):feet.append(move(t['Shin'],(28,-68.55,-204)).tolist())
        hits=[];checks=0
        for ia,a in enumerate(g):
            for ib,b in enumerate(g[ia:],ia):
                rel=(np.linalg.inv(mat(t[a]))@mat(t[b]))[:3]
                key=(a,b,tuple(np.round(rel.ravel(),8)))
                if key not in cache:
                    aa=groups[a];bb=groups[b];xx=np.array([bbox(B[n]) for n in aa])
                    ys=[B[n] if a==b else B[n].transform(rel) for n in bb]
                    yy=np.array([bbox(w) for w in ys])
                    mask=((xx[:,None,:3]<yy[None,:,3:]-1e-6)&(yy[None,:,:3]<xx[:,None,3:]-1e-6)).all(axis=-1)
                    if a==b:mask=np.triu(mask,1)
                    rows=[]
                    for j,l in zip(*np.where(mask)):
                        v=B[aa[j]];q=ys[l]
                        vol=(v^q).volume()
                        tested+=1
                        if vol>1e-7:
                            rows.append((aa[j],bb[l],vol))
                            if (aa[j],bb[l]) not in record:
                                print('overlap',i,aa[j],bb[l],round(vol,8),flush=True)
                            record[(aa[j],bb[l])]=max(record.get((aa[j],bb[l]),0),vol)
                    cache[key]=rows
                hits.extend(cache[key]);checks+=len(groups[a])*len(groups[b]) if a!=b else len(groups[a])*(len(groups[a])-1)//2
        stats.append(dict(sample=i,angles=ang,pairs=checks,hits=hits))
        if i%8==0:print('frame',i,'intersections',tested,flush=True)
    assert max(errors)<1e-6
    return dict(frames=stats,unique_hits=[(a,b,v) for (a,b),v in record.items()],boolean_tests=tested,
          pose_error=max(errors),foot=feet,sampled=len(states),extra=len(extra),clear=not record)
def refine(B,m,r):
    # Retessellate only the bores whose 0.01 radial allowance is less than
    # the 0.015 mm chord tolerance of the overview. Never suppress by volume.
    import tempfile
    allowed={frozenset([u['part'],u['id']]):u['part'] for u in m.inserts}
    for a in 'RHK':
        for outer,inner in [('Inner','Sleeve'),('Neck','Spline')]:
            allowed[frozenset([a+'_'+outer,a+'_'+inner])]=a+'_'+outer
    candidates={};other=[]
    for x,y,v in r['unique_hits']:
        if frozenset([x,y]) in allowed:
            n=allowed[frozenset([x,y])]
            candidates.setdefault(n,[]).append(x if y==n else y)
        else:other.append([x,y,v])
    check=[]
    if candidates:
        with tempfile.TemporaryDirectory() as tmp:
            name=Path(tmp)/'bores.json'
            subprocess.run(['solidcraft-cli','export-snapshot',str(D/'R01.sc'),'--tolerance','.004','--out',str(name),*[arg for n in candidates for arg in ['--body',n]]],check=True)
            for n,p,f in meshdata(name):
                if n not in candidates:continue
                bore=obj(p,f)
                for k in candidates[n]:
                    assert m.meta[k]['group']==m.meta[n]['group']
                    rem=(bore^B[k]).volume()
                    check.append([n,k,rem])
                    if rem>1e-7:other.append([n,k,rem])
    assert len(check)==sum(map(len,candidates.values()))
    r.update(refined_bores=check,unresolved=other,clear=not other)
    print('Bores rechecked',len(check),'other clashes',other,flush=True)
    gaps=[]
    for h in np.arange(-8,13.01,.5):
        # Manifold returns the search radius for larger gaps. We need only
        # the minimum of the sweep. Confirm that this minimum is below 3.
        g=B['P05_RollSupport'].min_gap(B['P07_ThighSupport'].transform(fk((0,h,0))['Thigh']),3)
        gaps.append([float(h),g])
    rib=B['P09_ShinSupport'].trim_by_plane([0,1,0],K.h(back(K)-6.5)+.01)
    assert min(g for _,g in gaps)<3
    r.update(side_sweep=gaps,side_sweep_upper_clip=3,washer_rib_gap=rib.min_gap(B['W_KS1'],10))
def access(B,m):
    report=[]
    for item in m.bolts:
        n=item['id'];p=np.array(item['top']);v=-np.array(item['axis']);axis=np.eye(3)[(abs(v).argmax()+1)%3]
        probe=Manifold.cylinder(40,1.446,1.446,96).transform(np.column_stack((axis,np.cross(v,axis),v,p)))
        def coll(tool):
            q=bbox(tool)
            res=[]
            for j,obj in B.items():
                if j==n:continue
                x=bbox(obj)
                if (q[:3]<x[3:]-1e-5).all() and (q[3:]>x[:3]+1e-5).all():
                    if (tool^obj).volume()>1e-6:res.append(j)
            return res
        obs=coll(probe)
        # Conservative straight withdrawal (includes head).
        screw=Manifold.cylinder(item['length']+4,2.76,2.76,64).transform(np.column_stack((axis,np.cross(v,axis),v,p-2.99*v)))
        pulls=coll(screw)
        items={x['id']:x['step'] for x in read('model.json')['bodies']}
        unresolved=[x for x in set(obs+pulls) if items[x]<=items[n] and not (n=='B_HAxle' and x in ['P01_Dock','R_Servo'])]
        report.append(dict(id=n,driver=obs,remove=pulls,blocked_in_sequence=unresolved))
    return report
if __name__=='__main__':
    B,m=meshpack()
    groups={k:[n for n,w in m.meta.items() if w['group']==k] for k in ['Base','Hip','Thigh','Shin']}
    a=access(B,m)
    print([row for row in a if row['driver']],flush=True);dump('evidence/service.json',a)
    r=pairs(B,groups,[])
    r['sc']=hashlib.sha256((D/'R01.sc').read_bytes()).hexdigest()
    dump('evidence/contact.json',r)
    refine(B,m,r)
    dump('evidence/contact.json',r)
    assert r['clear'] and not any(x['blocked_in_sequence'] for x in a)
