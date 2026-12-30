"""Low-height service tray plus the actual front fastener stack, from CAD meshes."""
from pathlib import Path
import numpy as np, trimesh as tm
from manifold3d import Manifold,Mesh64
from delivery import D,meshdata,dump
parts={}
for n,v,f in meshdata(D/'frame.json'):
    if n in ('F13_Spine','F16_Hatch'):
        m=Mesh64(vert_properties=np.ascontiguousarray(v),tri_verts=np.ascontiguousarray(f,dtype=np.uint64))
        m.merge();parts[n]=Manifold(m)
    if len(parts)==2:break
pieces=[]
def cut(n,x,y,z,X,Y,Z,cx,cy):
    roi=Manifold.cube((X-x,Y-y,Z-z)).translate((x,y,z))
    volume=parts[n]^roi
    assert volume.status().name=='NoError'
    mesh=volume.to_mesh64()
    q=tm.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts)
    print(n,q.is_volume,q.body_count,q.bounds.tolist(),q.volume,flush=True)
    assert q.is_volume and q.body_count==1
    q.apply_translation(np.array([cx,cy,0.])-q.bounds[0])
    pieces.append(q)
cut('F13_Spine',-60,-45,14,60,45,24.6,82,107)
cut('F13_Spine',44,-8,40,54.9,8,50.2,199,127)
cut('F16_Hatch',44,-8,49,60,8,60,199,154)
obj=tm.util.concatenate(pieces);obj.units='mm'
dest=D/'print'/'A-Fit.3mf'
obj.export(dest)
test=tm.load_scene(dest).to_geometry()
assert test.is_volume and len(test.split())==3
assert all(abs(m.bounds[0][2])<.01 for m in test.split())
assert abs(test.volume/obj.volume-1)<.001
dump('evidence/fit-a.json',dict(components=3,closed=True,source=['F13_Spine','F16_Hatch'],solid_volume_mm3=test.volume,nominal_slot_XY=[90.7,42],thickness=1.9))
print('3MF OK',dest,flush=True)
