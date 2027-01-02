"""MG125-J frame with 24 flush M3 brass inserts and 22 direct taps.
Run python -B source/frame_h.py with build, audit, access, rear and pcb.
Run mass once frame-pilot-inspect.json includes the new head carriers.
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
HEAD_CARRIERS={'F20_Eye_R','F21_Centre','F20_Eye_L'}
HEAD_SCREWS={f'B_Optic{i}' for i in range(1,7)}
OPTICS=('PCB_OLED','PCB_Pixels','PCB_ToF','PCB_Range','PCB_Cam','PCB_Barrel','PCB_Rim','PCB_Lens','PCB_Pupil','F09_Optic')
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
    assert names==set(read(OUT/'frame-meta.json')) and len(names)==209
    assert HEAD_CARRIERS|HEAD_SCREWS<=names
    dump(OUT/'frame-snapshot-history.json',dict(sources=manifest,snapshot=digest(path)))

def head_entry(nose,obstruction):
    """Rear insertion of six modules, followed by three rear plates on a detached bow."""
    from manifold3d import Manifold
    import numpy as np
    travel=45.
    modules={'OLED_'+k:['PCB_OLED_'+k,'PCB_OLEDglass_'+k] for k in ['R','L']}
    modules.update({'ToF_'+k:['PCB_ToF_'+k,'PCB_Range_'+k] for k in ['R','F','L']})
    modules['XIAO']=sorted(n for n in nose if n.startswith(('PCB_Cam','PCB_Barrel','PCB_Rim','PCB_Lens','PCB_Pupil')))
    assert len(modules['XIAO'])==13
    moving={n for names in modules.values() for n in names}
    fixed={'F07_Bow','F18_Chin','F09_Optic','I_EndF1','I_EndF2','PCB_Pixels_R','PCB_Pixels_L'}
    assert moving|fixed|HEAD_CARRIERS|HEAD_SCREWS==nose.keys()
    planes={}
    def sweep(n):
        # A convex hull would fill the OLED notch, the ToF mounting ears and
        # the open forks of the carriers. Split at the actual faces normal to
        # X, then sweep each slab's full silhouette including the SMD envelope.
        part=nose[n]
        x=part.points.reshape(-1,3)[:,0]
        faces=x[part.tri.reshape(-1,3)]
        levels=np.unique(faces[np.ptp(faces,axis=1)<1.e-6,0].round(6))
        planes[n]=levels.tolist()
        tail=part.real().rotate((0,-90,0))
        layers=[]
        for station in levels:
            if x.min()+1.e-5<station<x.max()-1.e-5:
                tail,slab=tail.split_by_plane((0,0,1),float(station))
                layers.append(slab)
        envelope=Manifold()
        for slab in layers+[tail]:
            lo,hi=slab.bounding_box()[2::3]
            assert slab.status().name=='NoError' and hi>lo,n
            envelope+=slab.project().extrude(hi-lo+travel).translate((0,0,lo-travel))
        probe=envelope.rotate((0,90,0))
        assert probe.status().name=='NoError' and probe.volume()>0,n
        for dx in (0.,-travel):
            missing=part.real().translate((dx,0,0))-probe
            assert missing.status().name=='NoError' and missing.volume()<.001,(n,dx,missing.volume())
        return probe
    for key,names in modules.items():
        # The other five boards are already seated, only the retainers are off.
        avoid=set(names)|HEAD_CARRIERS|HEAD_SCREWS
        for n in names:
            hits=obstruction(sweep(n),avoid,nose)
            assert not hits,(key,n,hits)
    for n in sorted(HEAD_CARRIERS):
        hits=obstruction(sweep(n),{n}|HEAD_SCREWS,nose)
        assert not hits,(n,hits)
    return dict(approach='+X',travel_mm=travel,modules=modules,plates=sorted(HEAD_CARRIERS),
                static=sorted(fixed),sweep_planes_x_mm=planes,interference=[],
                scope='Detached bow. Slab projections swept through the complete translation. No cable or tool flex model.')

def board_sweep(mesh):
    # Project the complete triangulation, including the outermost vertices on
    # rounded edges. The convex hull would fill the post holes and side slots.
    a,b=mesh.bounding_box()[2::3]
    m=mesh.real()
    profile=m.project()
    # Projection may slightly overbound the triangulated cylinder walls.
    swept=profile.extrude(75+b-a).translate((0,0,a))
    assert swept.status().name=='NoError' and swept.volume()>0
    for dz in (0.,75.):
        excess=m.translate((0,0,dz))-swept
        assert excess.status().name=='NoError' and excess.volume()<.001
    return swept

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
    assert len(rows)==46 and {'B_'+a['key'] for a in rows if a['s']==[1,0,0]}==HEAD_SCREWS
    gauges={}
    for a in rows:
        key,n=a['key'],a['part']
        x,y,z=a['p']
        block=parts[n].real()
        if a['s']==[1,0,0]:
            # Express +X in the existing +Z probe frame by a rigid rotation.
            assert (n,a['kind'],a['through'],a['pilot_diameter'])==('F07_Bow','tap',False,2.5)
            assert (a['length'],a['grip'],a['penetration'],a['depth'])==(8,1.6,6.4,7.6)
            block=block.rotate((0,-90,0))
            x,y,z=-z,y,x
            d=1
        else:
            assert a['s'] in ([0,0,1],[0,0,-1])
            d=a['s'][2]
        t=a['depth']
        z0,z1=sorted((z,z+t*d))
        gauge=Manifold.cylinder(t-.02,1.47,1.47,64).translate((x,y,z0+.01))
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
        gauges[key]=dict(kind=a['kind'],axis=a['s'],gauge_blocked_mm3=intrude,
                         min_wall_checked_mm=round(outer-inner,2),missing_annulus_mm3=missing,
                         exit_gauge_overlap_mm3=overlap,shank_volume_blocked_mm3=blocked,
                         approach_diameter_mm=2*radius,**details)
    underside={}; board_screws={}; board_entry={}; topside={}
    # The board and its chips are inserted after the base joins, before F13 and the hoods.
    static={n:m for n,m in parts.items() if not n.startswith(('F11_','F12_','F13_','F14_','F15_','F16_','F17_','BAT_','B_Crown','W_Crown','B_Spine','B_Hatch'))}
    # Attach the optical boards and retainers to the loose bow before installing it.
    nose={n:m for n,m in parts.items() if n in HEAD_CARRIERS|HEAD_SCREWS
          or n.startswith(OPTICS+('F07_Bow','F18_Chin','I_EndF'))}
    head_screws={}
    def obstruction(probe,avoid,installed=static):
        b=np.array(probe.bounding_box())
        touch=[]
        for n,m in installed.items():
            if n in avoid:continue
            a=np.array(m.bounding_box())
            if np.min(np.minimum(a[3:],b[3:])-np.maximum(a[:3],b[:3]))<.00001:continue
            overlap=m.real()^probe
            assert overlap.status().name=='NoError',n
            vol=overlap.volume()
            if vol>.001:touch.append((n,round(vol,6)))
        return touch
    for b in hardware['bolts']:
        k=b['id'];x,y,z=b['top']
        bounds=parts[k].bounding_box()
        assert abs(b['length']-b['grip']-b['penetration'])<1.e-6
        if k in HEAD_SCREWS:
            assert b['axis']==[1,0,0] and b['receiver']=='F07_Bow'
            seat=x+b['head_height']
            assert np.allclose([bounds[0],bounds[3]],[x,seat+b['length']],atol=.0001)
            def axial(start,end,r):
                return Manifold.cylinder(end-start,r,r,80).rotate((0,90,0)).translate((start,y,z))
            # Sweep a screw head and driver from the rear through the loose nose.
            # A smaller gauge also checks the shank through the retaining plate.
            hits=obstruction(axial(seat-85,seat-.01,2.95),{k},nose)
            shank=obstruction(axial(seat+.01,seat+b['grip']-.01,1.55),{k},nose)
            assert not hits and not shank,(k,hits,shank)
            # Verify one load-bearing annulus, not just an empty path to the boss.
            pad=axial(seat+.025,seat+.125,2.40)-axial(seat,seat+.15,1.95)
            carriers=[n for n in sorted(HEAD_CARRIERS) if (pad-parts[n].real()).volume()<.001]
            index=(int(k.removeprefix('B_Optic'))-1)//2
            assert carriers==[('F20_Eye_R','F21_Centre','F20_Eye_L')[index]],(k,carriers)
            head_screws[k]=dict(carrier=carriers[0],seat_x=seat,approach='+X',travel_mm=85.,
                                travel_probe_diameter=5.9,shank_probe_diameter=3.1,
                                engagement_mm=b['penetration'],interference=hits+shank)
            continue
        tip=z+(b['head_height']+b['length'])*b['axis'][2]
        assert np.allclose([bounds[2],bounds[5]],sorted((z,tip)),atol=.0001),(k,bounds)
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
            probe=Manifold.cylinder(92-zseat,3.5,3.5,80).translate((x,y,zseat+.01))
            hits=obstruction(probe,{k})
            assert not hits,(k,hits)
            board_screws[k]=dict(seat_z=zseat,travel_probe_diameter=7.,interference=hits)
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
    assert head_screws.keys()==HEAD_SCREWS and len(nose)==39
    assert sorted(r['carrier'] for r in head_screws.values())==sorted(list(HEAD_CARRIERS)*2)
    assert len(board_screws)==8 and len(underside)==32 and len(topside)==16
    names=sorted(n for n in static if n.startswith('PCB_') and n not in nose)
    assert 'PCB_Unified' in names and len(names)==32
    avoid=set(names)|set(board_screws)
    for n in names:
        hits=obstruction(board_sweep(static[n]),avoid)
        assert not hits,(n,hits)
    board_entry['Unified']=dict(component_ids=names,travel_mm=75,interference=[])
    entry=head_entry(nose,obstruction)
    out=dict(skin=sealed,optics_on_detached_bow=sorted(nose),head_screws=head_screws,head_entry=entry,
             bottom_hardware=underside,top_hardware=topside,board_screws=board_screws,board_entry=board_entry,tap_gauges=gauges,snapshot=digest(OUT/'frame.json'),taps_sha256=digest(OUT/'frame-tap.json'))
    dump(OUT/'frame-access.json',out)
    print('Rechecked',sum(s['bays'] for s in sealed.values()),'closed bays,',len(gauges),'stock envelopes,',len(underside),'underside and',len(board_screws),'top PCB screws,',len(head_screws),'internal head screws, six optical modules, three retaining plates and one integrated PCB insertion path')

def mass():
    import numpy as np
    def index(path):return {b['name']:b for b in read(path)['bodies']}
    old=index(H/'frame-inspect.json')
    new=index(OUT/'frame-inspect.json')
    before=read(H/'frame-meta.json')
    after=read(OUT/'frame-meta.json')
    # Independent regression relative to H. Use the installed envelope here,
    # without any infill, filament or melted-polymer retention assumptions.
    assert old.keys()==before.keys() and new.keys()==after.keys()
    taps=read(OUT/'frame-tap.json')
    sockets=[r for r in taps if r['kind']=='insert']
    added=new.keys()-old.keys()
    removed={'PCB_Main','PCB_Power','PCB_Head'}|{'B_PCBPower'+str(i) for i in range(1,5)}
    assert old.keys()-new.keys()==removed
    from pcb_outline import AREA,THICKNESS
    assert abs(new['PCB_Unified']['volume_mm3']-AREA*THICKNESS)<.001
    added_optics={'PCB_Cam'+tag for tag in ['Shield','USB','Join','Board','FPC','SD','Flex','Seat']}
    assert added=={r['insert_id'] for r in sockets}|HEAD_CARRIERS|HEAD_SCREWS|added_optics|{'PCB_Unified'}
    assert all(after[n]['category']=='pcb' for n in added_optics)
    assert all(after[n]['category']=='print' for n in HEAD_CARRIERS)
    assert all(after[n]['category']=='bolt' and after[n]['length']==8 for n in HEAD_SCREWS)
    for n in HEAD_SCREWS:
        assert abs(new[n]['volume_mm3']-new['B_PCBHead1']['volume_mm3'])<.001,n
        assert after[n]['g']==after['B_PCBHead1']['g']
    expect={}
    brass_mm3=np.pi*((2.10**2-1.52**2)*4.65+(1.85**2-1.52**2)*.35)
    for r in sockets:
        n=r['part']
        i=r['insert_id']
        assert abs(new[i]['volume_mm3']-brass_mm3)<.001 and after[i]['g']==.29
        assert after[i]['group']=='Base' and after[i]['receiver']==n
        loss=np.pi*((2.12**2-1.52**2)*5.025+(2.0**2-1.52**2)*.975+(1.70**2-1.52**2)*(r['depth']-6))
        expect[n]=expect.get(n,0.)-loss
    # The unused rear pads are now left at their pilot Ø2.50 diameter.
    expect['F02_Rear']+=4*np.pi*(1.52**2-1.25**2)*9.
    assert len(expect)==7
    # For the redesigned bow, start with its own pre-tap solid. Only the
    # six horizontal taps and the two insert envelopes remove extra stock.
    pilots=index(OUT/'frame-pilot-inspect.json')
    assert pilots.keys()=={n for n,m in after.items() if m['category']=='print'}
    head_taps=[r for r in taps if r['part']=='F07_Bow' and r['kind']=='tap']
    head_inserts=[r for r in sockets if r['part']=='F07_Bow']
    assert len(head_inserts)==2 and {'B_'+r['key'] for r in head_taps}==HEAD_SCREWS
    allowance=np.pi*((1.52**2-1.25**2)*sum(r['depth'] for r in head_taps)
                     +(2.12**2-2.0**2)*5.025*len(head_inserts))
    expect['F07_Bow']=pilots['F07_Bow']['volume_mm3']-allowance-old['F07_Bow']['volume_mm3']
    rho=.00124
    parts={}
    for n in sorted(HEAD_CARRIERS):
        v=pilots[n]['volume_mm3']
        assert abs(v-new[n]['volume_mm3'])<.001,n
        parts[n]=dict(H_mm3=0,J_mm3=new[n]['volume_mm3'],predicted_mm3=v,added_mm3=v,
                      added_g=rho*v,added_center_mm=new[n]['center_of_mass'])
    hard={n:after[n]['g'] for n in sorted(added-HEAD_CARRIERS)}
    hard.update({n:-before[n]['g'] for n in sorted(removed)})
    for n,b in old.items():
        if n in removed:continue
        a=new[n];delta=a['volume_mm3']-b['volume_mm3']
        if before[n]['category']=='print':
            assert abs(delta-expect.get(n,0))<.001,(n,delta,expect.get(n,0))
            if n not in expect:continue
            x,y=(np.array(v['center_of_mass'])*v['volume_mm3']for v in [a,b])
            parts[n]=dict(H_mm3=b['volume_mm3'],J_mm3=a['volume_mm3'],predicted_mm3=expect[n],
                          added_mm3=delta,added_g=rho*delta,added_center_mm=((x-y)/delta).tolist())
        else:
            if not n.startswith(OPTICS+('PCB_',)):
                shaft_change=after[n]['length']-before[n]['length'] if n.startswith('B_') else 0
                assert abs(delta-np.pi*1.49**2*shaft_change)<.001,(n,delta,shaft_change)
            m=after[n]['g']-before[n]['g']
            if m:hard[n]=m
    print_delta=sum(i['added_g']for i in parts.values())
    hardware_delta=sum(hard.values())
    def totals(doc,meta):
        plastic=sum(b['volume_mm3'] for n,b in doc.items() if meta[n]['category']=='print')
        hardware=sum(m['g'] for m in meta.values() if m['category']!='print')
        return rho*plastic,hardware
    assert np.allclose(np.subtract(totals(new,after),totals(old,before)),
                       [print_delta,hardware_delta],rtol=0,atol=.00001)
    out=dict(head_pilot_allowance_mm3=allowance,scope="Installed CAD envelope, uniform-density estimate. Displaced plastic excluded.",
             PLA_g_cm3=1.24,parts=parts,hardware_changes_g=hard,total_added_g=print_delta,
             delta_hardware_g=hardware_delta,overall_delta_g=print_delta+hardware_delta,
             sources={'H':digest(H/'frame-inspect.json'),'J':digest(OUT/'frame-inspect.json'),
                      'J_pilot':digest(OUT/'frame-pilot-inspect.json'),
                      'J_meta':digest(OUT/'frame-meta.json'),'H_meta':digest(H/'frame-meta.json')})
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
    from hull import pads
    for (x,y),key in zip(pads(-1)[:2],('RR','RL')):
        z=21.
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
        probes[b['name']]=board_sweep(CachedMesh(b,'frame'))
    for b in read(OUT/'frame-fasteners.json')['bolts']:
        if not b['id'].startswith("B_PCB"):continue
        x,y,z=b['top']
        z=z-b['head_height']+.01
        probes[b['id']]=Manifold.cylinder(92-z,3.5,3.5,80).translate((x,y,z))
    assert named.issubset(probes) and len(probes)==len(named)+8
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
    out=dict(scope="J four legs in neutral. 75 mm upward motion of PCB and chips plus screw insertion enveloped within Ø7.00 cylinder through z=92. Upper body removed.",pairs=checks,checks=len(probes),hits=hits,minimums=minimums,sha256={name:digest(OUT/name)for name in ('frame.json','leg.json','frame-access.json')})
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
