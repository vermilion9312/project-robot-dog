"""Prepare a reduced display mesh for mobile playback. Full CAD remains authoritative."""
from base64 import b64decode,b64encode
from pathlib import Path
import gzip,json,hashlib
import numpy as np
HERE=Path(__file__).resolve().parent
CACHE=HERE/'.cache'
def lightweight(design,packed):
    from manifold3d import Manifold,Mesh64
    signature=hashlib.sha256(packed.encode('ascii')+Path(__file__).read_bytes()).hexdigest()
    CACHE.mkdir(exist_ok=True)
    path=CACHE/'mobile.json'
    if path.exists():
        r=json.loads(path.read_text('utf8'))
        if r['signature']==signature:return r
    data=gzip.decompress(b64decode(packed))
    out=bytearray();geo=[]
    native=set()
    for i,(base,count,n) in enumerate(design['geometry']):
        v=np.frombuffer(data,dtype='<f4',count=count*3,offset=base).reshape(-1,3)
        f=np.frombuffer(data,dtype='<u4' if count>65535 else '<u2',count=n,offset=base+count*12).reshape(-1,3)
        if len(f)>240 and i not in native:
            m=Mesh64(vert_properties=np.asarray(v,dtype='float64'),tri_verts=np.asarray(f,dtype='uint64'))
            m.merge();solid=Manifold(m)
            if solid.status().name=='NoError' and not solid.is_empty():
                alt=solid.simplify(.155 if np.ptp(v,axis=0).max()>25 else .09)
                if alt.status().name=='NoError' and not alt.is_empty() and alt.num_tri()<len(f):
                    q=alt.to_mesh64()
                    if abs(alt.volume()/solid.volume()-1)<.09:
                        v=q.vert_properties[:,:3];f=q.tri_verts
        geo.append([len(out),len(v),f.size])
        out.extend(v.astype('<f4').tobytes())
        out.extend(f.astype('<u4' if len(v)>65535 else '<u2').tobytes())
        out.extend(bytes((-len(out))%4))
        if i%80==0: print('Reduced meshes',i,flush=True)
    tris=sum(geo[b['mesh']][2]//3 for b in design['bodies'])
    print('Mobile triangles',tris,'of',design['triangles'],flush=True)

    result=dict(signature=signature,geometry=geo,triangles=tris,bytes=len(out),packed=b64encode(gzip.compress(out,compresslevel=3,mtime=0)).decode())
    path.write_text(json.dumps(result,separators=(',',':')),'utf8')
    return result
