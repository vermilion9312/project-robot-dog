"""Low-memory G chassis replay, measurements and access checks.
Run python -B source/frame_g.py MODE from the G directory in the following order.
  build       Build five native sections, STEP exports and display snapshots.
  audit       Merge frame.sc, verify each history and audit the assembly.
  access      Confirm 72 closed bays and 44 underside and 8 nut insertion paths.
  rear        Check the two rear standoffs against the updated leg.json.
  skin        Isolate G skins with original F bosses in two native B-rep probes.
  mass        Compare G against F at solid PLA density for added volumes.
The optional 'build 0 2' form rebuilds only the specified sections before
rerunning 'audit'. To verify existing files directly run source/chassis_audit.py.
"""
from pathlib import Path
import sys,os,json,subprocess,tempfile
from cad import OUT,D,dump,read,sc
from start_safe import wait
from full_native import write_native,digest
from chassis_audit import assemble_modules,verify_frame_sections,verify,build_sections
from crosscheck import bodies

F=D.parent/'old/PA4-L-MG125-F'/'evidence'
folder=OUT/'frame-sections'
os.environ['SOLIDCRAFT_GPU']='cpu'

def snapshot(i):
    doc=read(folder/f'{i}-design.json')
    with tempfile.TemporaryDirectory(prefix='frame_G_') as work:
        cad=Path(work)/'frame.sc'
        write_native(cad,doc)
        snap=folder/f'{i}-snapshot.json'
        subprocess.run(['solidcraft-cli','export-snapshot',str(cad),'--tolerance','.028','--out',str(snap)],
                       check=True,stdout=subprocess.DEVNULL)
    print('Snapshot',i,'ready',flush=True)

def merge():
    assemble_modules([read(folder/f'{i}-design.json') for i in range(5)])
    verify_frame_sections(folder)
    names=set()
    manifest=[]
    path=OUT/'frame.json'
    with path.open('w',encoding='utf8') as dest:
        dest.write('{"schema":1,"unit":"mm","design":"frame","parameters":[],"bodies":[')
        for i in range(5):
            snap=folder/f'{i}-snapshot.json'
            keys=set()
            for body in bodies(snap):
                key=body['name']
                assert body['closed'] and key not in names
                if names:dest.write(',')
                dest.write(json.dumps(body,separators=(',',':')))
                names.add(key); keys.add(key)
            assert keys==set(read(folder/f'{i}-design.json')['appearances']['bodies'])
            manifest.append(dict(section=i,source_digest=digest(snap),count=len(keys)))
        dest.write('],"edits":[],"failures":[]}')
    assert names==set(read(OUT/'frame-meta.json')) and len(names)==206
    dump(OUT/'frame-snapshot-history.json',dict(sources=manifest,snapshot=digest(path)))

def isolated_skin():
    """Native counterfactual: same 1.2 mm skin, original F station bosses."""
    import hull
    from probe_e import subset
    assert hull.BELLY_SKIN==1.2
    hull.DOCK_RADIUS,hull.DOCK_BASE=5.2,-27.65
    for a,name in ((-1,'F02_Rear'),(1,'F01_Front')):
        model=hull.Hull()
        model.floor(a)
        cmds=subset(model,[name])+[dict(command='document.inspect',params=dict(measure=True))]
        wait(770)
        result=sc(cmds)[-1]
        assert all(not x.get('error') and not x.get('warning') for x in result['timeline'])
        assert len(result['bodies'])==1 and result['bodies'][0]['closed']
        dump(folder/(name+'-skin.json'),result['bodies'][0])
        print('Skin measured',name,flush=True)

def mass():
    """Per-part B-rep differences, with unchanged parts checked against F."""
    import numpy as np
    def index(path):return {b['name']:b for b in read(path)['bodies']}
    old=index(F/'frame-inspect.json')
    new=index(OUT/'frame-inspect.json')
    assert old.keys()==new.keys()
    assert read(OUT/'frame-fasteners.json')==read(F/'frame-fasteners.json')
    parts={}
    sums={'web':0.,'dock':0.,'splice':0.}
    rho=.00124
    for name,b in new.items():
        a=old[name]
        delta=b['volume_mm3']-a['volume_mm3']
        if name not in ('F01_Front','F02_Rear','F19_Keel'):
            assert abs(delta)<.001,(name,delta)
            continue
        assert delta>0
        u={}
        if name=='F19_Keel':u['splice']=delta
        else:
            skin=read(folder/(name+'-skin.json'))
            u['web']=skin['volume_mm3']-a['volume_mm3']
            u['dock']=b['volume_mm3']-skin['volume_mm3']
        for k,v in u.items():sums[k]+=v
        p=[np.array(t['center_of_mass'])*t['volume_mm3'] for t in (a,b)]
        parts[name]=dict(F_mm3=a['volume_mm3'],G_mm3=b['volume_mm3'],added_mm3=delta,
                         added_g=delta*rho,added_center_mm=((p[1]-p[0])/delta).tolist(),by_feature_mm3=u)
    total=sum(sums.values())*rho
    report=dict(PLA_g_cm3=rho*1000,unchanged_fasteners=True,parts=parts,volume_changes_mm3=sums,
                added_g={k:v*rho for k,v in sums.items()},total_added_g=total,
                sources={side:digest(folder/'frame-inspect.json') for side,folder in [('F',F),('G',OUT)]})
    dump(OUT/'frame-delta.json',report)
    print(report,flush=True)
    assert 0<total<=21.

def rear():
    """Measure both aft power-board supports against the actual G docks."""
    from full_native import STATIONS
    from crosscheck import CachedMesh
    import numpy as np
    frames={b['name']:CachedMesh(b,'frame') for b in bodies(OUT/'frame.json')
            if b['name'] in ('Spacer_PCBPower1','Spacer_PCBPower2')}
    dock=next(CachedMesh(b,'leg') for b in bodies(OUT/'leg.json') if b['name']=='P01_Dock')
    out={}
    for i,key in enumerate(('RR','RL'),1):
        spacer=frames['Spacer_PCBPower'+str(i)]
        off,sign=STATIONS[key]
        m=dock.transform(np.column_stack((np.diag(sign),off)))
        box=spacer.bounding_box()
        gap=spacer.min_gap(m,10.)
        overlap=(spacer.real()^m).volume()
        out[key]=dict(range_mm=[box[1],box[4]],gap_mm=gap,overlap_mm3=overlap)
        assert gap>0 and overlap<.001,out[key]
    dump(OUT/'frame-rear-gap.json',out)
    print(out)

def access():
    """Travel the full washer/head diameters to their seating planes and
    check straight nut loading before installing boards or joining the legs."""
    from crosscheck import CachedMesh
    from manifold3d import Manifold
    import numpy as np
    parts={b['name']:CachedMesh(b,'frame').real() for b in bodies(OUT/'frame.json')
           if b['name'] in ('F01_Front','F02_Rear','F19_Keel') or b['name'].startswith('N_Splice')}
    from hull import Hull,BELLY_SKIN,deck
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    sealed={}
    for a,name in [(-1,'F02_Rear'),(1,'F01_Front')]:
        model=Hull()
        model.floor(a)
        windows=[]
        for c in model.cmds[2:]:
            if c['command']!='sketch.line':break
            windows.append(Polygon(c['params']['points']))
        assert len(windows)==36
        original=unary_union(windows)
        scans={}
        for z in [deck-1.99,deck-2+BELLY_SKIN/2,deck-2+BELLY_SKIN-.01]:
            profile=Polygon()
            for loop in parts[name].slice(z).to_polygons():
                profile=profile.symmetric_difference(Polygon(loop))
            missed=(original-profile).area
            assert missed<.001,(name,z,missed)
            scans[round(z,3)]=missed
        sealed[name]=dict(bays=len(windows),area_mm2=original.area,uncovered_mm2_at_z=scans)
    through={}
    nuts={}
    for b in read(OUT/'frame-fasteners.json')['bolts']:
        if b['axis']!=[0,0,1]:continue
        k=b['id']
        x,y,z=b['top']
        panel=parts['F01_Front' if x>0 else 'F02_Rear']
        pcb=k.startswith('B_PCB')
        r=2.85 if pcb else 3.5
        zseat=z+b['head_height']+(.0 if pcb else .50)
        # Reserve 0.10 mm additional radial insertion room, 0.01 mm away
        # from intended face contact to avoid classifying the seat as a hit.
        probe=Manifold.cylinder(45.+zseat-.01,r+.1,r+.1,80).translate((x,y,-45.))
        v=(panel^probe).volume()
        assert v<.001,(k,v)
        through[k]=dict(seat_z=zseat,travel_probe_diameter=2*(r+.1),overlap_mm3=v)
        if not k.startswith('B_Splice'):continue
        name=b['receiver']
        nut=parts[name]
        points=np.asarray(nut.to_mesh64().vert_properties)[:,:3]
        sweep=Manifold.hull_points(np.vstack((points+[0,0,.01],points+[0,0,10.])))
        overlap=(parts['F19_Keel']^sweep).volume()
        assert overlap<.001,(name,overlap)
        z1,z2=nut.bounding_box()[2::3]
        grip=z1-z-b['head_height']
        protrusion=z+b['head_height']+b['length']-z2
        assert abs(grip-4.9)<1.e-5 and abs(protrusion-.7)<1.e-5
        nuts[name]=dict(loading_overlap_mm3=overlap,grip_mm=grip,tip_beyond_nut_mm=protrusion)
    assert len(through)==44 and len(nuts)==8
    dump(OUT/'frame-access.json',dict(skin=sealed,bottom_hardware=through,splice_nuts=nuts,snapshot=digest(OUT/'frame.json')))
    print('Verified',len(through),'underside washer and head insertion paths,',len(nuts),'seam nuts')

if __name__=='__main__':
    mode=sys.argv[1]
    if mode in ('build','snapshot'):
        for i in (list(map(int,sys.argv[2:])) or [0,2,4,1,3]):
            if mode=='build':
                wait(820)
                build_sections(folder,selected={i})
            wait(750)
            snapshot(i)
    elif mode=='audit':
        merge()
        verify()
    elif mode=='rear':rear()
    elif mode=='skin':isolated_skin()
    elif mode=='mass':mass()
    elif mode=='access':access()
