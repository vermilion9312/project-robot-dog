"""MG125-J frame with 24 flush M3 brass inserts and 20 direct taps.
Run python -B source/frame_h.py with build, audit, access, mass, rear, in that order.
Build modes accept optional section numbers. The rear check needs the J leg.json.
"""
from pathlib import Path
import sys,os,json,subprocess,tempfile
from cad import OUT,D,dump,read,sc
from start_safe import wait
from full_native import write_native,digest
from chassis_audit import assemble_modules,verify_frame_sections,verify,build_sections
from crosscheck import bodies

H=D.parent/'old/PA4-L-MG125-H'/'evidence'
if not H.is_dir():H=D.parent/'PA4-L-MG125-H'/'evidence'
folder=OUT/'frame-sections'
os.environ['SOLIDCRAFT_GPU']='cpu'

def snapshot(i):
    doc=read(folder/f'{i}-design.json')
    with tempfile.TemporaryDirectory(prefix='frame_J_') as work:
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
    assert names==set(read(OUT/'frame-meta.json')) and len(names)==198
    dump(OUT/'frame-snapshot-history.json',dict(sources=manifest,snapshot=digest(path)))

def access():
    """Probe closed bays and actual screw paths before closing hoods and F13."""
    from crosscheck import CachedMesh, load
    from manifold3d import Manifold
    import numpy as np
    parts=load("frame")
    from hull import Hull,BELLY_SKIN,deck
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    sealed={}
    for a,name in [(-1,'F02_Rear'),(1,'F01_Front')]:
        from belly_h import belly,LOW
        from shapely.geometry import Point
        from hull import anchors,seam,wings,ends
        outer,grid=belly(a)
        holes=anchors(a)+seam(a)+wings(a)+ends(a)
        assert len(holes)==16
        mesh=parts[name]
        assert abs(mesh.bounding_box()[2]-LOW)<1e-5
        scans={}
        # Confirm one continuous plane with exactly 16 circular recesses per half.
        for z in [LOW+.003,LOW+BELLY_SKIN/2,LOW+BELLY_SKIN-.003]:
            profile=Polygon()
            for loop in mesh.slice(z).to_polygons():
                profile=profile.symmetric_difference(Polygon(loop))
            assert profile.geom_type=='Polygon' and len(profile.interiors)==16
            error=outer.symmetric_difference(Polygon(profile.exterior)).area
            assert error<.4,(z,error)
            gaps=[Polygon(r) for r in profile.interiors]
            for xy in holes:
                void,=[v for v in gaps if v.contains(Point(xy))]
                assert void.contains(Point(xy).buffer(3.8)) and Point(xy).buffer(3.89).contains(void)
            scans[round(z,3)]=dict(solid_mm2=profile.area,counterbores=len(gaps),perimeter_diff_mm2=error)
        sealed[name]=dict(bays=len(grid.interiors),outside_z=LOW,skin_mm=BELLY_SKIN,sections=scans)
    hardware=read(OUT/'frame-fasteners.json')
    rows=read(OUT/'frame-tap.json')
    from hull import Hull
    model=Hull().geometry()
    assert model.tap_record()==rows and model.bolts==hardware['bolts']
    inserts={a['insert_id'] for a in rows if a['kind']=='insert'}
    assert len(inserts)==24 and inserts=={n for n in parts if n.startswith('I_')}
    assert len({b['insert_id'] for b in hardware['bolts'] if 'insert_id' in b})==40
    gauges={}
    for a in rows:
        key,n=a['key'],a['part']
        x,y,z=a['p'];d=a['s'][2]
        t=a['depth']
        z0,z1=sorted((z,z+t*d))
        gauge=Manifold.cylinder(t-.02,1.47,1.47,64).translate((x,y,z0+.01))
        block=parts[n].real()
        intrude=(block^gauge).volume()
        insert=a['kind']=='insert'
        # Verify continuous stock outside the widest installed bore.
        inner,outer=(2.15,3.25) if insert else (1.55,2.34)
        ring=(Manifold.cylinder(t-.04,outer,outer,64)-Manifold.cylinder(t,inner,inner,64).translate((0,0,-.01))).translate((x,y,z0+.02))
        missing=(ring-block).volume()
        assert intrude<.001 and missing<.001,(key,intrude,missing)
        details={}
        if insert:
            brass=parts[a['insert_id']].real()
            stop_z=z+5*d
            assert np.allclose(brass.bounding_box(),(x-2.1,y-2.1,min(z,stop_z),x+2.1,y+2.1,max(z,stop_z)),atol=.02)
            # Check all three bore steps and the insert's full M3 bore.
            assert (brass^gauge).volume()<.001
            for start,end,r in [(0.,5.025,2.08),(5.025,6.,1.96),(6.,t,1.66)]:
                bottom=min(z+start*d,z+end*d)
                void=Manifold.cylinder(end-start-.02,r,r,64).translate((x,y,bottom+.01))
                assert (void^block).volume()<.001,(key,start,end)
            # The screw tip ends past the brass, with remaining relief to the exit or floor.
            assert a['engagement']==5. and a['penetration']>5.
            details=dict(insert_id=a['insert_id'],brass_length_mm=5.,
                         screw_beyond_insert_mm=round(a['penetration']-5.,4),
                         remaining_to_exit_or_floor_mm=round(t-a['penetration'],4))
        offset=z+t*d
        stop=Manifold.cylinder(.08,1.10,1.10,48).translate((x,y,offset+(.01 if d==1 else -.09)))
        overlap=(stop^block).volume()
        if a['through']:assert overlap<.001,(key,overlap)
        else:assert abs(overlap-stop.volume())<.001,(key,overlap)
        # Straight approach to each isolated print before installation.
        # Allow Ø6 for the insert tip and Ø4 for the direct-tap shank.
        sz=z+.02 if d<0 else z-85.02
        radius=3. if insert else 2.
        tool=Manifold.cylinder(85,radius,radius,64).translate((x,y,sz))
        blocked=(tool^block).volume()
        assert blocked<.001,(key,blocked)
        gauges[key]=dict(kind=a['kind'],gauge_blocked_mm3=intrude,
                         min_wall_checked_mm=round(outer-inner,2),missing_annulus_mm3=missing,
                         exit_gauge_overlap_mm3=overlap,shank_volume_blocked_mm3=blocked,
                         approach_diameter_mm=2*radius,**details)
    underside={}; board_screws={}; board_entry={}; topside={}
    # The board and its chips are inserted after the base joins, before F13 and the hoods.
    static={n:m for n,m in parts.items() if not n.startswith(('F11_','F12_','F13_','F14_','F15_','F16_','F17_','BAT_','B_Crown','W_Crown','B_Spine','B_Hatch'))}
    def obstruction(probe,avoid):
        b=np.array(probe.bounding_box())
        touch=[]
        for n,m in static.items():
            if n in avoid:continue
            a=np.array(m.bounding_box())
            if np.min(np.minimum(a[3:],b[3:])-np.maximum(a[:3],b[:3]))<.00001:continue
            vol=(m.real()^probe).volume()
            if vol>.001:touch.append((n,round(vol,6)))
        return touch
    for b in hardware['bolts']:
        k=b['id'];x,y,z=b['top']
        tip=z+(b['head_height']+b['length'])*b['axis'][2]
        bounds=parts[k].bounding_box()
        assert np.allclose([bounds[2],bounds[5]],sorted((z,tip)),atol=.0001),(k,bounds)
        assert abs(b['length']-b['grip']-b['penetration'])<1.e-6
        if b['axis']==[0,0,1]:
            assert not k.startswith('B_PCB')
            panel=parts['F01_Front' if x>0 else 'F02_Rear']
            zseat=z+b['head_height']+.50
            probe=Manifold.cylinder(45.+zseat-.01,3.6,3.6,80).translate((x,y,-45.))
            v=(panel.real()^probe).volume()
            assert v<.001,(k,v)
            assert abs(z-LOW-.85)<1e-6 and abs(parts[k].bounding_box()[2]-z)<1e-4
            underside[k]=dict(seat_z=zseat,head_recess_mm=round(z-LOW,4),travel_probe_diameter=7.2,overlap_mm3=v)
        elif k.startswith('B_PCB'):
            zseat=z-b['head_height']
            probe=Manifold.cylinder(92-zseat,2.95,2.95,80).translate((x,y,zseat+.01))
            hits=obstruction(probe,{k})
            assert not hits,(k,hits)
            board_screws[k]=dict(seat_z=zseat,travel_probe_diameter=5.9,interference=hits)
        else:
            # The curved bridge is lowest at the outboard edge of the recess.
            if k.startswith('B_Crown'):
                name='F14_TrussF' if x>0 else 'F15_TrussR'
                surface=56.05-850+np.sqrt(850**2-(abs(y)+3.77)**2)
                r=3.60
            elif k.startswith('B_Spine'):name,surface,r='F13_Spine',53.7,3.
            else:
                assert k.startswith('B_Hatch')
                name,surface,r='F16_Hatch',57.2,3.
            zseat=z-b['head_height']-(.5 if k.startswith('B_Crown') else 0.)
            probe=Manifold.cylinder(90.-zseat,r,r,64).translate((x,y,zseat+.01))
            v=(parts[name].real()^probe).volume()
            assert surface>z and v<.001,(k,v,surface-z)
            topside[k]=dict(seat_z=zseat,head_recess_mm=round(float(surface-z),4),
                            travel_probe_diameter=2*r,overlap_mm3=v)
    assert len(board_screws)==12 and len(underside)==32 and len(topside)==16
    for group,start in [('Power',('PCB_Fin','PCB_Bus')),('Head',('PCB_Vision','PCB_FFC')),('Main',('PCB_CPU','PCB_PWM','PCB_Port','PCB_Loom'))]:
        names=[n for n in static if n=='PCB_'+group or n.startswith(start)]
        avoid=set(names)|{'B_PCB'+group+str(i)for i in range(1,5)}
        for n in names:
            points=np.asarray(static[n].to_mesh64().vert_properties)[:,:3]
            up=Manifold.hull_points(np.vstack((points+[0,0,.01],points+[0,0,75.])))
            hits=obstruction(up,avoid)
            assert not hits,(n,hits)
        board_entry[group]=dict(component_ids=names,travel_mm=75,interference=[])
    out=dict(skin=sealed,bottom_hardware=underside,top_hardware=topside,board_screws=board_screws,board_entry=board_entry,tap_gauges=gauges,snapshot=digest(OUT/'frame.json'),taps_sha256=digest(OUT/'frame-tap.json'))
    dump(OUT/'frame-access.json',out)
    print('Rechecked',sum(s['bays'] for s in sealed.values()),'closed bays,',len(gauges),'stock envelopes,',len(underside),'underside and',len(board_screws),'top PCB screws, three board insertion paths')

def mass():
    import numpy as np
    def index(path):return {b['name']:b for b in read(path)['bodies']}
    old=index(H/'frame-inspect.json')
    new=index(OUT/'frame-inspect.json')
    before=read(H/'frame-meta.json')
    after=read(OUT/'frame-meta.json')
    # Independent regression relative to H. Use the installed envelope here,
    # without any infill, filament or melted-polymer retention assumptions.
    sockets=[r for r in read(OUT/'frame-tap.json') if r['kind']=='insert']
    assert not set(old)-set(new)
    assert set(new)-set(old)=={r['insert_id'] for r in sockets}
    expect={}
    brass_mm3=np.pi*((2.10**2-1.52**2)*4.65+(1.85**2-1.52**2)*.35)
    for r in sockets:
        n=r['part']
        i=r['insert_id']
        assert abs(new[i]['volume_mm3']-brass_mm3)<.001 and after[i]['g']==.29
        assert after[i]['group']=='Base' and after[i]['receiver']==n
        loss=np.pi*((2.12**2-1.52**2)*5.025+(2.0**2-1.52**2)*.975+(1.70**2-1.52**2)*(r['depth']-6))
        expect[n]=expect.get(n,0.)-loss
    assert len(expect)==7
    rho=.00124
    parts={}
    hard={r['insert_id']:after[r['insert_id']]['g'] for r in sockets}
    for n,b in old.items():
        a=new[n];delta=a['volume_mm3']-b['volume_mm3']
        if before[n]['category']=='print':
            assert abs(delta-expect.get(n,0))<.001,(n,delta,expect.get(n,0))
            if n not in expect:continue
            x,y=(np.array(v['center_of_mass'])*v['volume_mm3']for v in [a,b])
            parts[n]=dict(H_mm3=b['volume_mm3'],J_mm3=a['volume_mm3'],predicted_mm3=expect[n],
                          added_mm3=delta,added_g=rho*delta,added_center_mm=((x-y)/delta).tolist())
        else:
            shaft_change=after[n]['length']-before[n]['length'] if n.startswith('B_') else 0
            assert abs(delta-np.pi*1.49**2*shaft_change)<.001,(n,delta,shaft_change)
            m=after[n]['g']-before[n]['g']
            if m:hard[n]=m
    print_delta=sum(i['added_g']for i in parts.values())
    hardware_delta=sum(hard.values())
    out=dict(scope="Installed CAD envelope, uniform-density estimate. Displaced plastic excluded.",
             PLA_g_cm3=1.24,parts=parts,hardware_changes_g=hard,total_added_g=print_delta,
             delta_hardware_g=hardware_delta,overall_delta_g=print_delta+hardware_delta,
             sources={'H':digest(H/'frame-inspect.json'),'J':digest(OUT/'frame-inspect.json')})
    dump(OUT/'frame-delta.json',out)
    print(out)
def rear():
    # The lowest PCB supports meet the seat datum -22.0. Their effective
    # clearance to the dock is measured at the same 6.3 mm outside diameter as G.
    from full_native import STATIONS
    from crosscheck import CachedMesh
    from manifold3d import Manifold
    import numpy as np
    dock=next(CachedMesh(b,'leg') for b in bodies(OUT/'leg.json') if b['name']=='P01_Dock')
    rear=next(CachedMesh(b,'frame') for b in bodies(OUT/'frame.json') if b['name']=='F02_Rear')
    out={}
    for i,key in enumerate(('RR','RL'),1):
        t=next(q for q in read(OUT/'frame-tap.json') if q['key']=='PCBPower'+str(i))
        x,y,z=t['p']
        clip=Manifold.cylinder(z+22.21,3.20,3.20,64).translate((x,y,-21.999))
        spacer=rear.real()^clip
        off,sign=STATIONS[key]
        m=dock.transform(np.column_stack((np.diag(sign),off)))
        box=spacer.bounding_box()
        gap=spacer.min_gap(m,10.)
        overlap=(spacer^m).volume()
        out[key]=dict(range_mm=[box[1],box[4]],gap_mm=gap,overlap_mm3=overlap)
        assert gap>0 and overlap<.001,out[key]
    dump(OUT/'frame-rear-gap.json',out)
    print(out)
def pcb_legs():
    from full_native import STATIONS
    from crosscheck import CachedMesh
    from manifold3d import Manifold
    import numpy as np
    # The board and its components travel upward 75 mm along +Z in the inverse
    # of the mounting operation. The neutral leg is a fixed independent set.
    records=read(OUT/'frame-access.json')
    probes={}
    named={k for v in records['board_entry'].values() for k in v['component_ids']}
    for b in bodies(OUT/'frame.json'):
        if b['name'] not in named:continue
        v=np.asarray(b['positions'],float).reshape((-1,3))
        probes[b['name']]=Manifold.hull_points(np.vstack((v+[0,0,.01],v+[0,0,75.])))
    for b in read(OUT/'frame-fasteners.json')['bolts']:
        if not b['id'].startswith("B_PCB"):continue
        x,y,z=b['top']
        z=z-b['head_height']+.01
        probes[b['id']]=Manifold.cylinder(92-z,2.95,2.95,80).translate((x,y,z))
    assert named.issubset(probes) and len(probes)==len(named)+12
    names=list(probes)
    boxes=np.array([probes[n].bounding_box() for n in names])
    checks=0
    minimums={}
    hits=[]
    for b in bodies(OUT/'leg.json'):
        xyz=np.asarray(b['positions'],float).reshape((-1,3))
        if xyz[:,2].max()<4:continue
        part=None
        for k,(offset,sign) in STATIONS.items():
            v=xyz*sign+offset
            lo,hi=v.min(axis=0),v.max(axis=0)
            clear=np.maximum(lo-boxes[:,3:],boxes[:,:3]-hi)
            near=np.where(clear.max(axis=1)<6.)[0]
            if len(near)==0:continue
            if part is None:part=CachedMesh(b,'leg')
            obj=part.transform(np.column_stack((np.diag(sign),offset)))
            for j in near:
                p=probes[names[j]]
                gap=p.min_gap(obj,6.)
                checks+=1
                if gap<1e-4:
                    volume=(p^obj).volume()
                    if volume>.001:hits.append([k,b['name'],names[j],volume])
                group=k+'_'+('hardware'if names[j].startswith('B_')else 'board')
                if minimums.get(group,{}).get('gap_mm',float('inf'))>gap:
                    minimums[group]=dict(leg=b['name'],probe=names[j],gap_mm=gap)
    out=dict(scope="J four legs in neutral. 75 mm upward motion of PCB and chips plus screw insertion enveloped within Ø5.90 cylinder through z=92. Upper body removed.",pairs=checks,checks=len(probes),hits=hits,minimums=minimums,sha256={name:digest(OUT/name)for name in ('frame.json','leg.json','frame-access.json')})
    dump(OUT/'frame-pcb-gap.json',out)
    print(out,flush=True)
    assert not hits,hits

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
    elif mode=='pcb':pcb_legs()
    elif mode=='mass':mass()
    elif mode=='access':access()
    else:raise ValueError(mode)
