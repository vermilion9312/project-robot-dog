"""Reproducible B05 collision audit. Run unit then whole after prepare.py, before removing snapshots."""
from delivery import stations, D, read, dump, Machine, fk, sample, groups
from collections import Counter
from itertools import combinations, combinations_with_replacement
from pathlib import Path
from manifold3d import Manifold, Mesh64
import numpy as np
import hashlib,sys,json

EPS=1e-7  # mm3
BB_EPS=1e-6  # mm
angles=[sample(i) for i in range(33)]
fk_states=[fk(a) for a in angles]
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def make(p,f):
    s=Mesh64(vert_properties=np.ascontiguousarray(p,dtype=np.float64),tri_verts=np.ascontiguousarray(f,dtype=np.uint64))
    s.merge()
    o=Manifold(s)
    assert o.status().name=='NoError' and not o.is_empty() and o.volume()>0, o.status()
    return o
_reusable={}
def snapshot(path):
    # Read one SolidCraft body at a time without retaining the full JSON text.
    with path.open(encoding='utf8') as fp:
        buf=fp.read(131072)
        while '"bodies"' not in buf:
            extra=fp.read(131072)
            assert extra
            buf+=extra
        buf=buf[buf.index('[',buf.index('"bodies"'))+1:]
        decoder=json.JSONDecoder()
        while True:
            buf=buf.lstrip(' \t\r\n,')
            if not buf:
                buf=fp.read(262144)
                assert buf
                continue
            if buf.startswith(']'):return
            try:row,used=decoder.raw_decode(buf)
            except json.JSONDecodeError:
                extra=fp.read(max(524288,len(buf)))
                assert extra
                buf+=extra
                continue
            buf=buf[used:]
            vertices=np.asarray(row['positions'],float)
            faces=np.asarray([t for f in row['faces'] for t in f['triangles']],dtype=np.int32)
            name=row['name'];del row
            yield name,vertices,faces

def bodies(key,meta):
    p=D/(key+'.json')
    ref=read('evidence/'+key+'.json')
    assert ref.keys()==meta.keys(), (key,len(ref),len(meta),ref.keys()^meta.keys())
    if key=='unit':assert len(meta)==201
    out={};sig=digest(p);vdev=0
    if key in _reusable and _reusable[key][1]==sig:return _reusable[key]
    for n,v,f in snapshot(p):
        assert n in ref and n not in out, (key,n)
        try:o=make(v,f)
        except:print('Bad shape',n,flush=True);raise
        err=abs(o.volume()/ref[n]['volume']-1)
        assert err<.04,(n,err)
        vdev=max(err,vdev);out[n]=o
    assert out.keys()==meta.keys() and digest(p)==sig
    print('Validated',key,len(meta),round(vdev,5),flush=True)
    _reusable[key]=(out,sig)
    return out,sig
def mat(T):
    y=np.eye(4);y[:3,:]=T;return y
def bbox(o):return np.asarray(o.bounding_box())
def pack(objects,names):
    bs=np.array([bbox(objects[n]) for n in names])
    return (list(names),bs,bs[:,:3].min(axis=0),bs[:,3:].max(axis=0))
def overlaps(xx,yy,same=False):
    mask=(xx[:,None,:3]<yy[None,:,3:]-BB_EPS).all(axis=-1)&(yy[None,:,:3]<xx[:,None,3:]-BB_EPS).all(axis=-1)
    return zip(*np.where(np.triu(mask,1) if same else mask))
def broad(pa,pb,rel):
    # Express the second group in the first one's frame, reject separated group bounds first.
    M=rel[:3,:3];d=rel[:3,3]
    def bounds(lo,hi):
        c=(lo+hi)*.5@M.T+d
        e=(hi-lo)*.5@np.abs(M).T
        return c-e,c+e
    low,high=bounds(pb[2],pb[3])
    if np.any(pa[2]>=high-BB_EPS) or np.any(pa[3]<=low+BB_EPS):return None
    low,high=bounds(pb[1][:,:3],pb[1][:,3:])
    return np.column_stack((low,high))
class Scan:
    def __init__(self):
        self.cache={};self.tests=Counter();self.candidates=Counter();self.hits={};self.rejects=0
    def scan(self,family,a,b,pa,pb,src,dst,rel,prefix1='',prefix2='',same=False):
        key=(family,a,b,prefix1,prefix2,tuple(np.round(rel[:3,:].ravel(),10)))
        if key not in self.cache:
            xx=pa[1];yy=pb[1] if same else broad(pa,pb,rel)
            rows=[];transformed={}
            if yy is None:self.rejects+=1
            else:
                for j,k in overlaps(xx,yy,same):
                    self.candidates[family]+=1
                    n,m=pa[0][j],pb[0][k];v=src[n]
                    if k not in transformed:
                        q=dst[m] if same else dst[m].transform(rel[:3,:])
                        transformed[k]=q,bbox(q)
                    q,y=transformed[k]
                    if (xx[j,:3]>=y[3:]-BB_EPS).any() or (xx[j,3:]<=y[:3]+BB_EPS).any():continue
                    self.tests[family]+=1
                    overlap=v^q
                    assert overlap.status().name=='NoError', (n,m,overlap.status())
                    volume=overlap.volume()
                    if volume>EPS:rows.append((prefix1+n,prefix2+m,volume))
            self.cache[key]=rows
        for name1,name2,v in self.cache[key]:
            p=(name1,name2)
            if p not in self.hits:
                print('hit',self.i,family,name1,name2,round(v,9),flush=True)
                self.hits[p]=dict(kind=family,a=name1,b=name2,max_mm3=v,frames=[])
            row=self.hits[p];row['frames'].append(self.i);row['max_mm3']=max(v,row['max_mm3'])
    def progress(self):
        if self.i%8==0:print('frame',self.i,'bool',dict(self.tests),'unique',len(self.hits),flush=True)
    def results(self):
        return dict(broad_candidates=dict(self.candidates),boolean_tests=dict(self.tests),unique_hits=list(self.hits.values()),cache_entries=len(self.cache),separated_group_checks=self.rejects)
def partitions(U,m):
    return {k:pack(U,[n for n,v in m.meta.items() if v['group']==k]) for k in groups}
def unit_check(m,U,usig,save=True):
    blocks=partitions(U,m);S=Scan()
    assert sum(len(v[0]) for v in blocks.values())==len(U)
    for i,t in enumerate(fk_states):
        S.i=i
        for a,b in combinations_with_replacement(groups,2):
            rel=np.eye(4) if a==b else np.linalg.inv(mat(t[a]))@mat(t[b])
            S.scan('leg',a,b,blocks[a],blocks[b],U,U,rel,same=a==b)
        S.progress()
    result=dict(bodies=len(U),snapshot_sha256=usig,angles_deg=angles,pairs_per_frame=len(U)*(len(U)-1)//2,**S.results())
    if save:dump('evidence/collisions-leg.json',result)
    return result

def loadUnit():
    m=Machine().blanks()
    U,sig=bodies('unit',m.meta)
    return m,U,sig
if __name__=='__main__' and 'unit' in sys.argv:
    unit_check(*loadUnit())
def joint_bores(m):
    A={frozenset((u['part'],u['id'])):u['part'] for u in m.inserts}
    A[frozenset(('W_NAxle','B_NAxle'))]='W_NAxle'
    for x in 'AB':
        for j in '12':
            name=x+'_Thin'+j
            A[frozenset((name,'B_'+x+'Axle'))]=name
    for x in 'RNULAB':A[frozenset((x+'_Inner',x+'_Sleeve'))]=x+'_Inner'
    for x in 'RHK':A[frozenset((x+'_Neck',x+'_Spline'))]=x+'_Neck'
    return A
def vertices(o):
    return np.asarray(o.to_mesh64().vert_properties,dtype=float)[:,:3].copy()
def axial(frame,dirs,origin):
    u=np.asarray(dirs,dtype=float);u=u/np.linalg.norm(u)
    w=frame-np.asarray(origin,dtype=float);t=w@u
    rho=np.linalg.norm(w-t[:,None]*u,axis=1)
    return t,rho
def bore_specs(model):
    # Read axes and diameters of the concentric rings from the generated sketch commands.
    specs={v['id']:(v['part'],v['p'],v['s'],2.,1.988 if v['id'] in ('I_EndL','I_EndU') else 1.99) for v in model.inserts}
    sk=None;circles=[]
    for cmd in model.cmds:
        op=cmd['command'];p=cmd['params']
        if op=='sketch.create':sk=p;circles=[]
        elif op=='sketch.circle.center':circles.append(p)
        elif op=='solid.extrude' and p.get('body_name','').endswith(('_Inner','_Neck')):
            n=p['body_name'];assert len(circles)==2
            a,b=circles[-1]['center'];rad=circles[-1]['radius']
            if sk['plane']=='XZ':origin=(a,sk['offset'],-b);axis=(0,1,0)
            else:assert sk['plane']=='YZ';origin=(sk['offset'],a,b);axis=(1,0,0)
            if n.endswith('_Neck'):pin=n[0]+'_Spline';r=2.74
            else:pin=n[0]+'_Sleeve';r=2.475
            if pin in ['R_Spline','R_Sleeve']:origin=(origin[0]-78,origin[1]-76,origin[2])
            specs[pin]=n,origin,axis,rad,r
    return specs
def qualify(objs,model,r,name):
    allowed=joint_bores(model);specs=bore_specs(model);residual=[];checks=[];crowns=[]
    for hit in r['unique_hits']:
        p,q=hit['a'],hit['b'];key=frozenset((p,q))
        if key==frozenset(('P17_Cowl','P11_Bridge')):
            Z=46.45
            # The pad is an extrusion starting on the upper floor of the seating pocket.
            pad=vertices(objs['P11_Bridge']);cloud=vertices(objs[p]^objs[q])
            err=float(max(abs(cloud[:,2]-Z)))
            ok=bool(abs(pad[:,2].min()-Z)<1e-5 and err<.0001 and hit['max_mm3']<.00001)
            crowns.append(dict(cap='P17_Cowl',truss='P11_Bridge',common_plane_z=Z,coarse_mm3=hit['max_mm3'],pad_min_z=float(pad[:,2].min()),plane_error_mm=err,passed=ok))
            if not ok:residual.append(hit)
        elif key in {frozenset(('F11_Hood','F14_TrussF')),frozenset(('F12_Trunk','F15_TrussR'))}:
            outer,inner=sorted((p,q))
            # The two operations partition space along one exact cylindrical surface.
            def locate(n,op):
                v=[cmd['params'] for cmd in model.cmds if cmd['command']=='solid.cylinder' and cmd['params'].get('targets')==[n] and cmd['params']['operation']==op and cmd['params']['radius']==320 and abs(cmd['params']['base'][2]+267.8)<1e-7]
                assert len(v)==1;return {k:v[0][k] for k in ('base','height','axis','radius')}
            ref=locate(outer,'intersect');assert ref==locate(inner,'cut') and ref['axis']=='X'
            radii=lambda o:axial(vertices(o),[1,0,0],ref['base'])[1]
            capmax=float(radii(objs[outer]).max());trimmin=float(radii(objs[inner]).min())
            rho=radii(objs[outer]^objs[inner]);loss=float(max(abs(rho-ref['radius'])))
            ok=capmax<=320.00005 and trimmin>=319.99995 and loss<=.0151
            crowns.append(dict(cap=outer,truss=inner,common_cylinder=ref,coarse_mm3=hit['max_mm3'],largest_cap_radius=capmax,smallest_truss_radius=trimmin,intersection_radial_error=loss,passed=bool(ok)))
            if not ok:residual.append(hit)
        elif key in allowed:
            bore=allowed[key];pin=q if p==bore else p
            assert model.meta[bore]['group']==model.meta[pin]['group']
            if '_Thin' in bore or bore=='W_NAxle':
                q=next(x for x in model.cmds if x['command']=='solid.extrude' and x['params'].get('body_name')==bore)
                ix=model.cmds.index(q)
                sk=next(c['params'] for c in reversed(model.cmds[:ix]) if c['command']=='sketch.create')
                holes=[c['params'] for c in model.cmds[ix-5:ix] if c['command']=='sketch.circle.center']
                assert sk['plane']=='XZ' and len(holes)==2
                a,b=holes[-1]['center']
                origin,axis,rad,d=(a,sk['offset'],-b),(0,1,0),holes[-1]['radius'],1.49
            else:
                b,origin,axis,rad,d=specs[pin];assert b==bore
            t,br=axial(vertices(objs[bore]),axis,origin);hh,shaft=axial(vertices(objs[pin]),axis,origin)
            h,span=axial(vertices(objs[bore]^objs[pin]),axis,origin)
            band=(abs(br-rad)<1e-5)
            if pin.startswith('I_'):band&=(t>=-.7)&(t<=7.25)
            # Select the stem where the collar is absent. The M3 head is outside the bearing.
            a0,a1=t[band].min(),t[band].max()
            if pin.startswith('B_'):
                if '_Thin' in bore or bore=='W_NAxle':
                    # Seat contact is at t=0. Ensure every point of the head
                    # stays on the outside and check the actual stem cylinder.
                    head=shaft>d+1e-5
                    assert head.any() and max(hh[head])<=a0+1e-6
                    stem=abs(shaft-d)<1e-5
                    assert min(hh[stem])<=a0+1e-6 and max(hh[stem])>=a1-1e-6
                    assert min(h)>a0+1e-6 and max(h)<a1-1e-6
                    xx=shaft[stem]
                else:xx=shaft[(hh>=a0-1e-5)&(hh<=a1+1e-5)]
                if len(xx)==0:xx=shaft[abs(shaft-d)<1e-5]
            else:xx=shaft
            v=float(max(xx));loss=float(max(abs(span-rad)));delta=rad-v
            ok=(band.sum()>=12 and abs(v-d)<1e-5 and delta>.009 and loss<=.0151 and min(h)>a0-.02 and max(h)<a1+.02)
            row=dict(bore=bore,mate=pin,axis_origin=list(origin),axis=list(axis),coarse_mm3=hit['max_mm3'],radius=rad,observed_bore_axis_range=[float(a0),float(a1)],observed_overlap_range=[float(min(h)),float(max(h))],ring_vertices=int(band.sum()),pin_radius=v,radial_clearance=delta,intersection_radial_error=loss,passed=bool(ok))
            if not ok:print('Nonconforming bore',row,flush=True);residual.append(hit)
            checks.append(row)
        else:residual.append(hit)
    r.update(refined=checks,common_surfaces=crowns,unresolved=residual,clear=not residual)
    print(name,len(checks),'axis checks. Common surfaces',crowns,'Remaining',residual,flush=True)
    return r
if __name__=='__main__' and 'qualify' in sys.argv:
    mm,uu,ss=loadUnit()
    r=read('evidence/collisions-leg.json')
    assert ss==r['snapshot_sha256']
    dump('evidence/collisions-leg.json',qualify(uu,mm,r,'Module'))
def whole(U,um,body):
    # Entire chassis, all covers, boards, supports, washers and feet in a joint coordinate system.
    blocks=partitions(U,um);main=pack(body,list(body));S=Scan()
    stage={k:mat(np.column_stack((np.diag(scale),offset))) for k,(offset,scale) in stations.items()}
    feet=[];windows={};clips=0
    for k in stations:
        for g in groups:
            # The box encloses every transformed member bbox at all requested positions.
            # Trim large, irregular hull meshes only where an entire group may reach.
            bb=blocks[g][1];c=(bb[:,:3]+bb[:,3:])*.5;e=(bb[:,3:]-bb[:,:3])*.5
            lo=[];hi=[]
            for t in fk_states:
                T=stage[k]@mat(t[g]);M=T[:3,:3].T
                mid=c@M+T[:3,3];rad=e@np.abs(M)
                lo.append((mid-rad).min(0));hi.append((mid+rad).max(0))
            mn=np.min(lo,axis=0)-.01;mx=np.max(hi,axis=0)+.01
            zone=Manifold.cube(mx-mn).translate(mn)
            keep={}
            for i,n in enumerate(main[0]):
                z=main[1][i]
                if np.any(z[:3]>mx) or np.any(z[3:]<mn):continue
                v=body[n]
                if n.startswith('F0') and g!='Base':
                    clips+=1
                    v=v^zone
                    assert v.status().name=='NoError'
                    if v.is_empty():continue
                keep[n]=v
            if keep:windows[k,g]=pack(keep,list(keep)),keep
    print('Prepared',len(windows),'chassis windows',clips,'clips',flush=True)
    for i,t in enumerate(fk_states):
        S.i=i
        if not i:S.scan('chassis_internal','Chassis','Chassis',main,main,body,body,np.eye(4),same=True)
        transforms={k:{g:stage[k]@mat(t[g]) for g in groups} for k in stations}
        feet.append({k:(transforms[k]['Shin']@np.array([50.,-131.1,-168,1.]))[:3].tolist() for k in stations})
        for k in stations:
            for g in groups:
                if (k,g) not in windows:continue
                mw,wb=windows[k,g]
                S.scan('chassis_leg','Chassis',g,mw,blocks[g],wb,U,transforms[k][g],'',k+'_')
        for a,b in combinations(stations,2):
            for g in groups:
                inv=np.linalg.inv(transforms[a][g])
                for h in groups:
                    S.scan('leg_leg',g,h,blocks[g],blocks[h],U,U,inv@transforms[b][h],a+'_',b+'_')
        S.progress()
    out=S.results()
    for row in out['unique_hits']:
        if row['kind']=='chassis_internal':row['frames']=list(range(len(fk_states)))
    out['feet_mm']=feet;out['chassis_window_booleans']=clips;out['window_margin_mm']=.01
    for key in ('broad_candidates','boolean_tests'):
        for fam in ('chassis_internal','chassis_leg','leg_leg'):out[key].setdefault(fam,0)
    return out

