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
            # Keep the same print faces as the PA4 production parts.
            if src=='unit':
                if n=='P05_Thigh':
                    v=v[:,[2,0,1]]
                    x,y=y,x
                else:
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
    # Keep the full right rocker, journal and cap. The thigh retains its male
    # pilot, deep button seats, OEM access and the complete clamping annulus.
    cut=None
    for n,v,f in meshdata(D/'unit.json'):
        if n!='P05_Thigh':continue
        m=Mesh64(vert_properties=np.ascontiguousarray(v[:,[2,0,1]]),tri_verts=np.ascontiguousarray(f,dtype=np.uint64))
        m.merge()
        crop=Manifold(m)^Manifold.cube([44,44,19]).translate((-22.,-22.,-124.))
        assert crop.status().name=='NoError'
        t=crop.to_mesh64()
        cut=tm.Trimesh(t.vert_properties[:,:3],t.tri_verts)
        break
    scene=tm.Scene();scene.units='mm'
    models={'P05_Hip_fit':cut}
    for part in ('P07_Rocker','P14_Hub','P20_HCover'):
        models[part]=tm.load_mesh(D/'print'/'parts'/('R_'+part+'.stl'))
    cursor=43
    for name,mesh in models.items():
        assert mesh.is_volume and mesh.body_count==1
        mesh.apply_translation(np.array([cursor,150-mesh.extents[1]/2,0])-mesh.bounds[0])
        scene.add_geometry(mesh,node_name=name,geom_name=name)
        cursor+=mesh.extents[0]+10
    assert cursor<295
    target=D/'print'/'Hip-Fit.3mf'
    scene.export(target)
    reload=tm.load_scene(target).to_geometry()
    assert reload.is_volume and len(reload.split())==4 and abs(reload.volume/sum(z.volume for z in models.values())-1)<.0001
    assert all(abs(z.bounds[0,2])<.01 for z in reload.split())
    print('Hip 3MF test',reload.bounds.round(2))
    dump('evidence/joint-fit.json',dict(crops=rows,hip_fit={k:v.extents.round(4).tolist() for k,v in models.items()},checked=True))
if __name__=='__main__':coupons()
