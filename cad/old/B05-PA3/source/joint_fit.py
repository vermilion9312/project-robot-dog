"""Small real sections from the right knee and front arch. No scaled proxy holes."""
import numpy as np, trimesh as tm
from manifold3d import Manifold,Mesh64
from delivery import D,meshdata,dump

def coupons():
    rows=[]
    for src,specs in [('unit',{
        'P05_Thigh':(-57,-99,15.5,-125,-113,92,148),
        'P06_Shin':(-57,-99,15.5,-135,-121,135,148),
        'P12_Bezel':(-57,-99,15.5,-135,-121,178,148)}),
        ('frame',{'F01_Front':(78,37,5.5,35.05,45.0,101,120),
                  'F11_Hood':(78,37,5.5,43.5,53.,144,120),
                  'F14_TrussF':(78,37,5.5,48.,58.,187,120)})]:
        pieces={}
        for n,v,f in meshdata(D/(src+'.json')):
            if n not in specs:continue
            x,y,r,lo,hi,bx,by=specs[n]
            # Print thigh, shin and trim from the same flat inboard datum as production.
            if src=='unit':
                v=v[:,[2,0,1]]*np.array([1.,-1.,-1.])
                x,y,lo,hi=y,-x,-hi,-lo
            m=Mesh64(vert_properties=np.ascontiguousarray(v),tri_verts=np.ascontiguousarray(f,dtype=np.uint64))
            m.merge()
            clip=Manifold.cube((2*r,2*r,hi-lo)).translate((x-r,y-r,lo))
            out=Manifold(m)^clip
            assert out.status().name=='NoError'
            q=out.to_mesh64()
            geo=tm.Trimesh(q.vert_properties[:,:3],q.tri_verts)
            print(n,geo.is_volume,geo.body_count,geo.extents.round(3),flush=True)
            assert geo.is_volume and geo.body_count==1
            geo.apply_translation([bx,by,0]-geo.bounds[0])
            pieces[n]=geo
            rows.append(dict(name=n,origin_mm=[bx,by],dimensions_mm=geo.extents.round(4).tolist(),volume_mm3=round(float(geo.volume),3)))
            if len(pieces)==3:break
        assert pieces.keys()==specs.keys()
        solid=tm.util.concatenate(list(pieces.values()));solid.units='mm'
        path=D/'print'/('Knee-Fit.3mf' if src=='unit' else 'Bridge-Fit.3mf')
        solid.export(path)
        check=tm.load_scene(path).to_geometry()
        assert check.is_volume and len(check.split())==3 and abs(check.volume/solid.volume-1)<.0001
        assert all(abs(a.bounds[0,2])<.01 for a in check.split())
    dump('evidence/joint-fit.json',dict(crops=rows,checked=True))
if __name__=='__main__':coupons()
