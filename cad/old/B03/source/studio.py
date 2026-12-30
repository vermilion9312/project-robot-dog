"""Optional offline ray trace of exact exported CAD surfaces, in native millimetres."""
import os,sys,tempfile
os.environ['DRJIT_NUM_THREADS']='4'
from export import *
import trimesh
def trace(spp,w):
    import mitsuba as mi,drjit as dr
    mi.set_variant('scalar_rgb')
    dr.set_thread_count(4)
    T=mi.ScalarTransform4f
    def rgb(v):return dict(type='rgb',value=v)
    bg=dict(type='constant',radiance=rgb([.62,.59,.55]))
    target=np.array([-8.,-105.,-56.])
    c=target+[45,-1600,195]
    scene=dict(type='scene',integrator=dict(type='path',max_depth=4,hide_emitters=True),light=bg,
       sensor=dict(type='orthographic',near_clip=1.,far_clip=50000.,to_world=T.look_at(origin=c.tolist(),target=target.tolist(),up=[0,0,1])@T.scale([-102,102,1]),
       sampler=dict(type='independent',sample_count=spp),
       film=dict(type='hdrfilm',width=w,height=int(w*1.248),rfilter=dict(type='gaussian',stddev=.6))),
       ground=dict(type='rectangle',to_world=T.translate([0,0,-168.05])@T.scale([40000,40000,1]),bsdf=dict(type='diffuse',reflectance=rgb([.83,.762,.675]))))
    for i,(source,col,size) in enumerate([([110,-300,370],[4,3.9,3.6],215),([-220,130,150],[4.5,5.3,6.5],128),([295,95,65],[3.2,3,2.9],120)]):
        scene['area'+str(i)]=dict(type='rectangle',to_world=T.look_at(origin=source,target=target.tolist(),up=[0,0,1])@T.scale([size,size,1]),emitter=dict(type='area',radiance=rgb(col)))
    palette={IV:([.80,.796,.704],.36),BK:([.012,.018,.026],.32),C:([.078,.074,.073],.39),
      O:([.64,.009,.011],.31),RUB:([.021,.022,.028],.62),'#d87536':([.61,.141,.034],.43),
      MET:([.64,.71,.76],.175),AL:([.36,.41,.46],.23),AU:([.88,.52,.18],.25)}
    mats=defaultdict(list);m=Machine().assembly()
    for n,v,f in meshdata():mats[m.meta[n]['color']].append(trimesh.Trimesh(v,f,process=False))
    with tempfile.TemporaryDirectory() as tmp:
        for i,(key,parts) in enumerate(mats.items()):
            mesh=trimesh.util.concatenate(parts)
            path=Path(tmp)/f'group{i}.ply';mesh.export(path,vertex_normal=False)
            val,rough=palette[key]
            bsdf=dict(type='roughconductor',material='Al',alpha=rough,specular_reflectance=rgb(val)) if key in (MET,AL,AU) else dict(type='roughplastic',diffuse_reflectance=rgb(val),alpha=rough)
            scene['obj'+str(i)]=dict(type='ply',filename=str(path),face_normals=True,bsdf=bsdf)
        del mesh,mats
        scene=mi.load_dict(scene)
        print('Scene ready',w,spp,flush=True)
        im=mi.render(scene,seed=725,spp=spp)
        mi.util.write_bitmap(str(D/'Studio.png'),im,write_async=False)
if __name__=='__main__':trace(int(sys.argv[1]),int(sys.argv[2]))
