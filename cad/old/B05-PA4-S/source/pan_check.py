"""Use the broad exterior datum of both actual pan meshes, never the boss rims."""
from delivery import *
from frame import SOLE,DECK
from recess_check import measure
from manifold3d import Mesh64,Manifold
import csv

def solids():
    for key,tag in (('frame','F01_Front'),('unit','P01_Dock')):
        for n,v,f in meshdata(D/(key+'.json')):
            if n==tag:
                if key=='unit': v=v+stations['FR'][0]
                m=Mesh64(vert_properties=np.ascontiguousarray(v),tri_verts=np.ascontiguousarray(f,dtype=np.uint64))
                m.merge()
                yield Manifold(m)
                break

def gauge():
    # Two screw positions 18 mm apart. Preserve each parent component's print axes.
    items=[]
    for part,lo,hi,axis,origin in zip(solids(),[(135,-36,-28),(138.5,-34,DECK-.01)],
                     [(153,-.1,-20),(147.45,-2,-12.4)],[[0,1,2],[1,2,0]],[(121,125,0),(147,138,0)]):
        clip=Manifold.cube(np.subtract(hi,lo)).translate(lo)
        q=(part^clip)
        assert q.status().name=='NoError'
        msh=q.to_mesh64()
        p=trimesh.Trimesh(msh.vert_properties[:,axis],msh.tri_verts)
        assert p.is_volume and p.body_count==1,(p.bounds,p.is_volume,p.body_count)
        p.apply_translation(np.array(origin)-p.bounds[0])
        items.append(p)
    z=trimesh.util.concatenate(items);z.units='mm'
    dest=D/'print/Pan-Fit.3mf';z.export(dest)
    test=trimesh.load_scene(dest).to_geometry()
    assert test.is_volume and len(test.split())==2 and abs(test.volume/z.volume-1)<.001
    assert max(abs(x.bounds[0,2]) for x in test.split())<.0001
    print('Pan-Fit 3MF',test.volume,flush=True)
    dump('evidence/pan-fit.json',dict(closed=True,volume_mm3=test.volume,parts=['F01_Front','FR_P01_Dock'],positions=['FR_B_Foot1','FR_B_Foot2'],sizes=[p.extents.tolist() for p in items]))

def check():
    b=read('evidence/geometry.json')
    bolts=[v for v in read('evidence/fastening.json')['bolts'] if v.get('head_type')=='ISO 7380-1' and any(k in v['id'] for k in ('_Foot','_Splice','_End'))]
    assert len(bolts)==28
    report=[]
    for n,v,f in meshdata(D/'frame.json'):
        if n not in ('F01_Front','F02_Rear'):continue
        datum=float(v[:,2].min())
        assert abs(datum-SOLE)<1e-5 and abs(b[n]['box']['min'][2]-datum)<1e-5
        area=trimesh.triangles.area(v[f[(abs(v[f,2]-datum)<1e-5).all(1)]]).sum()
        assert area>24000,area
        fm=trimesh.load_mesh(D/'print'/ 'parts'/(n+'.stl'))
        a2=trimesh.triangles.area(fm.triangles[(abs(fm.triangles[:,:,2])<1e-5).all(1)]).sum()
        assert abs(area-a2)<.1 and fm.is_volume and abs(fm.bounds[0,2])<1e-6
        for e in bolts:
            x,y,_=e['top']
            if (x>0)!=(n=='F01_Front'):continue
            screw=e['id'];washer=screw.replace('B_','W_',1)
            low,high=[b[screw]['box'][p][2] for p in ('min','max')]
            washer_face,seat=[b[washer]['box'][p][2] for p in ('min','max')]
            assert e['axis']==[0,0,1] and abs(b[e['receiver']]['box']['min'][2]-DECK)<1e-6
            # Scan the annular seat and exterior, including well beyond the old 5.8 radius lips.
            a=np.array([x,y,low])
            for r,target in [(2.05,seat),(3.9,seat),(4.30,datum),(6.,datum)]:
                d=measure(v,f,a,np.array(e['axis']),r,back=3.)
                assert len(d)==24 and max(abs(low-u-target) for u in d)<.0002,(screw,r,d)
            actual=[low-datum,washer_face-datum,seat-datum,DECK-seat,high-DECK]
            assert np.allclose(actual,[.45,2.1,2.6,2.4,5.1],atol=.0001),actual
            report.append([screw,n,round(x,2),round(y,2),round(datum,3),*[round(i,4) for i in actual],round(area,2)])
        print(n,round(area,2),'mm² of flat bottom',flush=True)
    assert len(report)==28 and len({r[0] for r in report})==28
    with (OUT/'flat-bottom.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['볼트','평판','X','Y','바닥면 Z','머리 매립 mm','와셔 매립 mm','자리파기 깊이 mm','잔여 두께 mm','물림 mm','평판 바닥 접촉면적 mm²'])
        w.writerows(report)
    print('28 flush positions, min head depth',min(v[5] for v in report),flush=True)
if __name__=='__main__':
    if 'fit' in sys.argv:gauge()
    if 'check' in sys.argv:check()
