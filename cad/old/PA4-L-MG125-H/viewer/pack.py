"""PA4-L offline mesh decoder and packer."""
from pathlib import Path
from base64 import b64encode
import hashlib,json,math,re,zlib
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent

ID=dict(x=[1,0,0],y=[0,1,0],z=[0,0,1],origin=[0,0,0])
def decode(path):
    with path.open('r',encoding='utf-8-sig') as f:
        s=''; decoder=json.JSONDecoder()
        while not re.search(r'"bodies"\s*:\s*\[',s):
            t=f.read(262144)
            if not t: raise ValueError('Missing CAD bodies')
            s+=t
        # Combined meshes from source/delivery.py are already in mm.
        unit=re.search(r'"unit"\s*:\s*"([^"]+)"',s)
        if unit and unit[1]!='mm':raise ValueError('Expected millimetres')
        assert not re.search(r'"failures"\s*:\s*\[\s*[^\s\]]',s)
        s=s[s.index('[',s.index('"bodies"'))+1:]
        while True:
            s=s.lstrip(' \r\n\t,')
            if s.startswith(']'):return
            try:body,n=decoder.raw_decode(s)
            except json.JSONDecodeError:
                t=f.read(max(524288,len(s)))
                if not t:raise
                s+=t
                continue
            yield body
            s=s[n:]

def normalize(model):
    bodies=model['bodies']
    groups={b['group'] for b in bodies}
    assert len(set(p['id'] for p in bodies))==len(bodies)
    frames=model.get('samples',[])
    if not frames:frames=model['samples']=[{k:ID for k in groups}]
    for i,f in enumerate(frames):
        if 'Base' in groups and 'Base' not in f:f['Base']=ID
        assert groups<=set(f),(i,groups-set(f))
        for pose in f.values():
            basis=np.array([pose[k] for k in 'xyz'])
            assert np.isfinite(pose['origin']).all()
            assert np.allclose(basis.T@basis,np.eye(3),atol=1e-5),pose
            assert abs(np.linalg.det(basis)-1)<1e-5
    for b in bodies:
        b.setdefault('name',b['id']);b.setdefault('explode',[0,0,0]);b.setdefault('color','#515455')
        assert len(b['explode'])==3

def pack(design,shapes,*,geometry_only=False):
    if not geometry_only:normalize(design)
    seen={};geos=[];out=bytearray()
    targets={b['id']:b for b in design['bodies']}
    compressor=zlib.compressobj(3,zlib.DEFLATED,31)
    size=total=0
    for part in shapes:
        k=part['name'];item=targets.pop(k)
        pts=np.array(part['positions'],dtype=np.float64)
        tris=np.array([t for face in part['faces'] for t in face['triangles']],dtype=np.int64)
        if part.get('closed') is False:raise ValueError('Not a solid '+k)
        if len(pts)<4 or not np.isfinite(pts).all() or len(tris)<4 or tris.min()<0 or tris.max()>=len(pts):
            raise ValueError('Invalid mesh '+k)
        # Integer grid makes equal geometry at separate stations share a
        # buffer even when their CAD coordinates straddle a rounding edge.
        q=(pts*1e7).round()
        center=(q.max(0)+q.min(0))*.5
        offset=center*1e-7
        xyz=((q-center)*1e-7).astype('<f4')
        assert np.abs(xyz+offset-pts).max()<.00005
        if k.startswith(('FL_','RL_')):
            xyz[:,1]*=-1
            tris=tris[:,::-1]
            item['mirror']=True
        xyz[xyz==0]=0
        idx=tris.astype('<u4' if len(pts)>65535 else '<u2')
        code=(hashlib.sha256(xyz).digest(),hashlib.sha256(idx).digest())
        item['center']=offset.tolist()
        if code not in seen:
            seen[code]=len(geos)
            geos.append([size,len(xyz),idx.size])
            data=xyz.tobytes()+idx.tobytes()
            data+=b'\0'*(-len(data)%4)
            out.extend(compressor.compress(data));size+=len(data)
        item['mesh']=seen[code];total+=len(tris)
    if targets:raise ValueError('Missing mesh '+repr(tuple(targets)[:5]))
    out.extend(compressor.flush())
    design.update(geometry=geos,bytes=size,triangles=total)
    print(len(design['bodies']),'bodies',len(geos),'unique meshes',total,'triangles',len(design.get('samples',[])),'poses')
    return b64encode(out).decode('ascii')

