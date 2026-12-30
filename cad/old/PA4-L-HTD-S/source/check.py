"""Mesh collision audit for the right front module and its original PA4-L mount."""
from leg import *
from collections import Counter
from itertools import combinations, combinations_with_replacement
from pathlib import Path
from manifold3d import Manifold, Mesh64
import numpy as np
import hashlib,sys,json
from kin import fk as rigid_fk, groups as rigid_groups
groups=list(rigid_groups)+['GuideShoe','Compression']
def fk(angles):
    t=rigid_fk(angles)
    q=np.deg2rad(angles[0])
    dz=-26*np.sin(q)+13*(1-np.cos(q))
    t['GuideShoe']=aff(np.eye(3),[0.,0.,dz])
    t['Compression']=aff(np.diag([1.,1.,1.-dz/40]),[0.,0.,37.5*dz/40])
    return t

EPS=1e-6  # mm3 · common coplanar face numerical noise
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
    p=OUT/'mesh.json'
    ref=read('evidence/'+key+'.json')
    assert ref.keys()==meta.keys(), (key,len(ref),len(meta),ref.keys()^meta.keys())
    
    out={};sig=digest(p);vdev=0
    if key in _reusable and _reusable[key][1]==sig:return _reusable[key]
    for n,v,f in snapshot(p):
        assert n in ref and n not in out, (key,n)
        try:o=make(v,f)
        except:print('Bad shape',n,flush=True);raise
        err=abs(o.volume()/ref[n]['volume']-1)
        assert err<.04,(n,err)
        vdev=max(err,vdev);out[n]=o
        if n=='R_Coil':
            # Bounding annulus includes the swept volume between every turn.
            # Check the actual CAD helix separately in cartridge_check.py.
            from cartridge_check import installed
            out[n]=installed(0.)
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
                if v>=.001:print('hit',self.i,family,name1,name2,round(v,9),flush=True)
                self.hits[p]=dict(kind=family,a=name1,b=name2,max_mm3=v,frames=[])
            row=self.hits[p];row['frames'].append(self.i);row['max_mm3']=max(v,row['max_mm3'])
    def progress(self):
        if self.i%8==0:print('frame',self.i,'bool',dict(self.tests),'unique',len(self.hits),flush=True)
    def results(self):
        return dict(broad_candidates=dict(self.candidates),boolean_tests=dict(self.tests),unique_hits=list(self.hits.values()),cache_entries=len(self.cache),separated_group_checks=self.rejects)
def partitions(U,m):
    special={'P28_Shoe':'GuideShoe','R_Coil':'Compression'}
    return {k:pack(U,[n for n,v in m.meta.items() if special.get(n,v['group'])==k]) for k in groups}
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


if __name__=='__main__':
    M=Machine().blanks()
    if 'quick' in sys.argv:
        angles=[sample(i) for i in (0,16)]+[[-6,-7,-32],[6,32,42],[0,32,-32],[0,0,42]]
    else:
        paths=read('evidence/paths.json')
        for name in ['walk','sit']:
            angles+=[z['q']['FR'] for z in paths[name]]
        from itertools import product
        angles+=list(product(*LIMITS))
    fk_states=[fk(a) for a in angles]
    if 'screen' in sys.argv:
        # neutral, peak lift, eight joint-limit corners, extrema of each
        # servo and vertical foot travel during PA4-L walk and sit.
        probe=[angles[0],angles[16]] + angles[-8:]
        for name in ['walk','sit']:
            qs=[x['q']['FR'] for x in paths[name]]
            rows=np.array([list(q)+[move(fk(q)['Shin'],FOOT)[2]] for q in qs])
            for i in np.r_[rows.argmin(axis=0),rows.argmax(axis=0)]:
                if qs[i] not in probe:probe.append(qs[i])
        angles=probe
        fk_states=[fk(a) for a in angles]
    U,usig=bodies('unit',M.meta)
    if 'frame' in sys.argv:
        from mount import check_mount
        check_mount(M,U,usig,angles)
    else:
        z=unit_check(M,U,usig,save=False)
        for row in z['unique_hits']:
            if row['max_mm3']>=.001:print('MAX',row['a'],row['b'],round(row['max_mm3'],6),row['frames'][:2])
        dump('evidence/'+('quick' if 'quick' in sys.argv else 'collision')+'.json',z)
