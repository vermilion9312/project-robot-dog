from outlines import *
from itertools import combinations
from copy import deepcopy
def prepare():
    raw=read(D/'checks/chosen.json')
    assert len(raw)==24 and set(k['id'] for k in raw)==set(keys)
    data=get()
    ext={};geo={}
    scene=tm.Scene()
    for a in raw:
        k=a['id']
        m=load_shape(k)
        assert m.is_volume and m.body_count==1 and abs(m.bounds[0,2])<1e-5
        m.apply_transform(tm.transformations.rotation_matrix(np.deg2rad(a['rotation']),[0,0,1]))
        shift=np.array([a['x']-m.bounds[0,0],a['y']-m.bounds[0,1],0])
        m.apply_translation(shift)
        # Compose CAD to bed transformation, including arbitrary rotations.
        rotation=tm.transformations.rotation_matrix(np.deg2rad(a['rotation']),[0,0,1])[:3,:3]
        a['matrix']=(rotation@np.asarray(src[k]['print_matrix'])).tolist()
        a['translation']=(rotation@np.asarray(src[k]['translation'])+shift).tolist()

        m.units='mm'
        assert abs(m.volume-src[k]['volume_mm3'])<.05
        assert m.bounds[0,:2].min()>=9.9 and m.bounds[1,:2].max()<=290.1
        shape=place(data[k],a['rotation'],a['x'],a['y'])
        assert max(abs(np.asarray(shape.bounds)-m.bounds[:,:2].flatten()))<.003
        ext[k]=shape;geo[k]=m
        a.update(width=m.extents[0],depth=m.extents[1],height=m.extents[2],source=src[k]['sha256'],group=src[k]['plate'])
        scene.add_geometry(m,node_name=k,geom_name=k)
    pairs=sorted((ext[k].distance(ext[j]),k,j) for k,j in combinations(keys,2))
    assert pairs[0][0]>8.8
    print('minimum',pairs[0],scene.bounds,flush=True)
    plateFile=D/'checks/MG125-H-FR-24.3mf'
    scene.export(plateFile)
    reloaded=tm.load_scene(plateFile)
    assert len(reloaded.geometry)==24 and set(reloaded.geometry)==set(geo)
    for k,m in reloaded.geometry.items():
        assert m.is_volume and m.body_count==1 and abs(m.volume-geo[k].volume)<.04 and abs(m.bounds-geo[k].bounds).max()<.0002,k
    whole=reloaded.to_geometry()
    assert whole.is_volume and whole.body_count==24
    print('Readback 24',whole.extents,whole.volume)
    store(D/'checks/bed.json',dict(items=raw, min_mm=pairs[0], nearest_motor=min(p for p in pairs if any(k.startswith(('P01','P02','P03')) for k in p[1:])), bounds=whole.bounds.tolist(),volume=whole.volume,archive_sha256=sha(plateFile)))
if __name__=='__main__': prepare()
