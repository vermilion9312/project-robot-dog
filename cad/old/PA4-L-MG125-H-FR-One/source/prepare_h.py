"""Build print-space H solids from the native right-leg pilot snapshot, never the assembly envelope."""
import sys, os, json
from pathlib import Path
D=Path(__file__).resolve().parents[1]
E=D.parent/'PA4-L-MG125-H'/'evidence'
FR=D.parent/'old'/'PA4-L-MG125-G-FR'
sys.path.insert(0,str(FR/'source'))
from platecore import read,store,sha,np,tm
from hashlib import sha256
from zipfile import ZipFile

def build():
    inputs=['leg-pilot.json','leg-meta.json','leg-tap.json']
    records={s:sha(E/s) for s in inputs}
    meta=read(E/'leg-meta.json')
    prev=read(FR/'checks/parts.json')['parts']
    parts={k:q for k,q in meta.items() if q.get('category')=='print' and k!='P19_Sole'}
    assert set(parts)==set(prev)-{'P19_Sole'} and len(parts)==24
    native=read(E/'leg-pilot.json')
    solids=native['bodies']
    assert len({m['name']for m in solids})==len(solids)
    assert set(parts)=={m['name'] for m in solids if m['name']!='P19_Sole'}
    output={}
    shapes={}
    for b in solids:
        n=b['name']
        if n not in parts:continue
        assert b['closed'],n
        m=meta[n]
        axis,d=m['axis']
        if n=='G_HSector':axis,d='Y',1
        assert [axis,d]==prev[n]['axis'],(n,axis,d,prev[n]['axis'])
        k='XYZ'.index(axis)
        mat=np.roll(np.eye(3),-k-1,axis=0)
        mat[1:]*=d
        assert abs(np.linalg.det(mat)-1)<1e-9
        v=np.asarray(b['positions'],dtype=float).reshape(-1,3)
        f=np.concatenate([np.asarray(row['triangles'],dtype=int).reshape(-1,3) for row in b['faces']])
        points=v@mat.T
        offset=-points.min(axis=0)
        model=tm.Trimesh(points+offset,f,process=False)
        model.merge_vertices()
        model.remove_unreferenced_vertices()
        if model.volume<0:model.invert()
        assert model.is_volume and model.body_count==1,(n,model.is_watertight,model.body_count)
        assert min(model.extents)>.19 and max(abs(model.bounds[0]))<1e-6
        contact=(model.triangles[:,:,2].max(axis=1)<.0001)&(model.face_normals[:,2]<-.999)
        area=float(model.area_faces[contact].sum())
        assert area>0,n
        vertex=shapes[n+'_v']=np.asarray(model.vertices,dtype='<f8')
        faces=shapes[n+'_f']=np.asarray(model.faces,dtype='<i4')
        h=sha256(vertex.tobytes()+faces.tobytes()).hexdigest()
        output[n]=dict(id=n,name=m.get('name',n),kind=prev[n]['kind'],plate=prev[n]['plate'],material='Hyper PLA',
            axis=[axis,d],size_mm=model.extents.tolist(),volume_mm3=float(model.volume),color=m['color'],
            print_matrix=mat.tolist(),translation=offset.tolist(),contact_mm2=area,sha256=h)
        print(n, [axis,d],model.extents.round(4).tolist(),round(area,3),round(model.volume,3),flush=True)
    assert set(output)==set(parts)
    store(D/'checks/parts.json',dict(source=records,parts=output))
    np.savez_compressed(D/'checks/solids.npz',**shapes)
if __name__=='__main__':build()
