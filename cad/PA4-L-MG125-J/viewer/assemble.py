"""Build the self-contained full-body viewer from SolidCraft snapshots and load analysis."""
from collections import Counter
from math import dist
from pathlib import Path
import hashlib, json, itertools, sys, base64, os, re, subprocess
from pack import decode, pack
from mobile import lightweight

V=Path(__file__).resolve().parent
D=V.parent
E=D/'evidence'
CACHE=V/'.cache'
CACHE.mkdir(exist_ok=True)
regions=['FR','FL','RR','RL']
sys.path.insert(0,str(D/'source'))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return p.read_text(encoding='utf-8-sig')
def js(x):return json.dumps(x,separators=(',',':'),ensure_ascii=False,allow_nan=False).replace('</','<\\/')
def get(p):return json.loads(read(p))
def png(p):return base64.b64encode(p.read_bytes()).decode('ascii')

def arrangement():
    """One shared set of station, pinion, paw and display coordinates (mm)."""
    from full_native import STATIONS
    from pose import CENT, RAT, pos, fk125
    from kin import FOOT
    from drive import INSET, OUTS, MODULES, GAPS
    from nose import CX, R, VISOR_Z
    import numpy as np
    def boxes(module):
        rows=get(E/(module+'-inspect.json'))['bodies']
        return {p['name']:np.array([p['bbox']['min'],p['bbox']['max']]) for p in rows}
    leg,frame=boxes('leg'),boxes('frame')
    # The board view and DXF share the same rear-centre origin and +X heading.
    from pcb_outline import MOUNTS, POSTS, MOUNT_D, POST_D
    board=frame['PCB_Unified']
    assert np.allclose(board,[[-34,-45,4],[134,45,5.6]],atol=.002)
    holes=sorted((round(float(p[:,0].mean()-board[0,0]),3),round(float(p[:,1].mean()),3))
                 for key,p in frame.items() if key.startswith('B_PCB'))
    assert holes==sorted(MOUNTS)
    unified=dict(size=np.ptp(board,axis=0).round(3).tolist(),holes=holes,
             posts=POSTS,holeD=MOUNT_D,postD=POST_D,
             svg=read(D/'PCB-168x90.svg'),
             dxf=base64.b64encode((D/'PCB-168x90.dxf').read_bytes()).decode('ascii'))
    offsets={k:STATIONS[k][0].tolist() for k in regions}
    assert len(STATIONS)==len(regions)
    hx,hy,hz=offsets['FR']
    assert hx>0 and hy<0 and hz==0
    all_boxes=list(frame.values())
    for k in regions:
        t,s=STATIONS[k]
        side=1 if k[1]=='R' else -1
        assert list(s)==[1,side,1] and list(t)==[hx if k[0]=='F' else -hx,side*hy,0]
        all_boxes.extend(t+s*b for b in leg.values())
    span=np.ptp(np.concatenate(all_boxes,axis=0),axis=0)
    pinions={k:pos('X' if k=='R' else 'Y',0,CENT[k]) for k in 'RHK'}
    for k,p in pinions.items():
        for part in (k+'_Spline','G_'+k+'Pinion'):
            center=leg[part].mean(axis=0)
            center[0 if k=='R' else 1]=0
            assert dist(p,center)<.002,(part,p,center)
    # Compute input direction in each servo's own reference frame. H uses an
    # internal sector, so a positive output requires a positive input only on H.
    test=fk125([1.,1.,1.])
    signed=[]
    for axis in 'RHK':
        host=test['Base' if axis=='R' else 'Hip'][:,:3]
        rel=host.T@test[axis+'Input'][:,:3]
        theta=np.degrees(np.arctan2(rel[2,1],rel[1,1]) if axis=='R' else np.arctan2(rel[0,2],rel[0,0]))
        drive=RAT[axis]*(1 if axis=='H' else -1)
        assert abs(theta-drive)<1.e-7,(axis,theta,drive)
        signed.append(drive)
    # Check case orientation and arm inset against the neutral solids. Neither
    # is inferable from the input shaft line alone (the Y component is free).
    cases={}
    for k,p in pinions.items():
        box=leg[k+'_Servo']
        extent=box[1]-box[0]
        assert np.allclose(extent,[37,20,40.9] if k=='R' else [20,37,40.9],atol=.002)
        if k!='R':
            assert abs(box[:,0].mean()-p[0])<.002
            assert abs(box[:,2].mean()-p[2]+10.45)<.002
            assert abs(leg[k+'_Horn'][0,1]+93.6-INSET)<.002
        cases[k]=np.round(box,5).tolist()
    # Gap is the X distance between the flat case faces. Validate the
    # overlap in both remaining directions so this is a real face gap.
    h,k=leg['H_Servo'],leg['K_Servo']
    gap=float(k[0,0]-h[1,0])
    shared=np.minimum(h[1],k[1])-np.maximum(h[0],k[0])
    assert gap>=0 and min(shared[1:])>3.,(gap,shared)
    # Project the actual H output support into the motor spacing view. Its
    # supporting boss is integral with P02 and has no standalone bounding box.
    from full_native import design
    post,=[b for b in design(D/'leg.sc')['features']
            if b.get('type')=='cylinder' and 'P02_Cradle' in b.get('participants',[])
            and b['operation']=='join' and b['axis']==[0,1,0]
            and np.allclose([b['base'][0],b['base'][2]],OUTS['H'])]
    x,y,z=post['base']
    radius=float(post['radius'])
    assert h[0,2]<=z<=h[1,2] and k[0,2]<=z<=k[1,2]
    assert min(h[1,1],k[1,1],y+float(post['height']))>max(y,h[0,1],k[0,1])
    left,right=x-radius-h[1,0],k[0,0]-x-radius
    assert min(left,right)>.0 and abs(left-right)<.001
    support=dict(diameter=2*radius,side=round((left+right)*.5,5))
    pitch={}
    for axis in 'HK':
        shaft=leg[axis+'_Sleeve'].mean(axis=0)[[0,2]]
        assert dist(shaft,OUTS[axis])<.002
        pitch[axis]=dist(shaft,CENT[axis])
    # H and K share height but their mesh types and modules differ.
    assert abs(pinions['H'][2]-pinions['K'][2])<.002
    assert np.allclose(h[:,2],k[:,2],atol=.002)
    ears={a:[float(min(leg[a+e][0,2] for e in ('_Ear1','_Ear2'))),
             float(max(leg[a+e][1,2] for e in ('_Ear1','_Ear2')))] for a in 'HKR'}
    assert np.allclose(ears['H'],ears['K'],atol=.002)
    for a,teeth,spacing in [('H',72,pitch['H']),('K',48,pitch['K']),('R',60,dist(CENT['R'],OUTS['R']))]:
        sign=-1 if a=='H' else 1
        nominal=(teeth+sign*20)*MODULES[a]/2
        assert abs(spacing-(nominal+sign*GAPS))<.002,(a,spacing,nominal)
    assert abs(leg['P19_Sole'][:,1].mean()-FOOT[1])<.002
    # Match the actual display arc and optical boards in the exported head.
    assert abs(frame['F09_Optic'][1,0]-CX-R-.45)<.002
    # The returning FPC is joined to each glass solid. Its bounding box
    # extends below the illuminated face, so recover the glass from its
    # top edge and the front plane of the carrier PCB before locating eyes.
    from nose import OLED_GLASS_H
    for side in 'LR':
        glass=frame['PCB_OLEDglass_'+side]
        face=frame['PCB_OLED_'+side][1,0]
        assert glass[0,0]<face<glass[1,0] and glass[0,2]<glass[1,2]-OLED_GLASS_H
        glass[0,0]=face
        glass[0,2]=glass[1,2]-OLED_GLASS_H
    eye=frame['PCB_OLEDglass_L'].mean(axis=0)
    assert abs(eye[2]-VISOR_Z)<.002
    # Total X includes components and cable clearance on the backs of the
    # photo-matched boards. Use Y and Z to identify the PCB in the viewer.
    head_boards={}
    for pcb,yz in [('Camera',[17.78,20.955]),
                   *((f'OLED_{side}',[26.5,27.7]) for side in 'LR'),
                   *((f'OLEDglass_{side}',[25.7,19.1]) for side in 'LR'),
                   *((f'ToF_{key}',[25.,10.]) for key in 'LFR')]:
        extent=np.ptp(frame['PCB_'+pcb],axis=0)
        assert np.allclose(extent[1:],yz,atol=.002),(pcb,extent)
        if pcb=='Camera':assert abs(extent[0]-1.25)<.002
        elif not pcb.startswith('OLEDglass'):assert extent[0]>=1.60-.002
        head_boards[pcb]=extent.round(5).tolist()
    for side,y in [('L',63.),('F',0.),('R',-63.)]:
        assert dist(frame['PCB_ToF_'+side].mean(axis=0)[1:],[y,-7.1])<.002
    optics={k:frame['PCB_'+k].mean(axis=0).round(5).tolist()
            for k in ('OLEDglass_L','OLEDglass_R','Range_F','Range_L','Range_R','Lens')}
    roof={name:round(frame[name][1,2],4) for name in ('F11_Hood','F12_Trunk','F14_TrussF','F15_TrussR')}
    # Underside callouts are anchored to the actual socket and bolt axes.
    from hull import BELLY_SKIN, SPLICE_T, DOCK_RADIUS, deck, seam, anchors
    from frame125 import R_COLUMN_W, R_COLUMN_D, EAR_END_WEB, EAR_LAND, EAR_PAD_R
    assert min(BELLY_SKIN,SPLICE_T,DOCK_RADIUS,R_COLUMN_W,R_COLUMN_D,EAR_END_WEB)>0
    for a,side in [(-1,'R'),(1,'F')]:
        for family,coords in [('Splice',seam(a)),('Dock',anchors(a))]:
            for i,xy in enumerate(coords,1):
                key='B_'+family+side+str(i)
                assert dist(frame[key].mean(axis=0)[:2],xy)<.005,key
    heads=[b[0,2] for key,b in frame.items() if re.fullmatch(r'B_(?:Dock|Splice|Wing|End)[FR][0-9]+',key)]
    base=float(frame['F01_Front'][0,2])
    assert abs(frame['F02_Rear'][0,2]-base)<.002 and abs(base+28)<.002
    assert len(heads)==32 and np.allclose(heads,base+.85,atol=.002)
    underbody=dict(faceZ=base,recess=round(min(heads)-base,4),bore=7.72,headCount=len(heads),skin=BELLY_SKIN,splice=SPLICE_T,dockRadius=DOCK_RADIUS,deck=deck,
                   columnWidth=R_COLUMN_W,columnDepth=R_COLUMN_D,earWeb=EAR_END_WEB,
                   earWidth=17.30+2*EAR_END_WEB,earLand=EAR_LAND,earRadius=EAR_PAD_R)
    return dict(pcb=unified,underbody=underbody,mounts=offsets,foot=FOOT,pinions=pinions,armInset=INSET,cases=cases,
                hkGap=round(gap,6),hkPost=support,hkPitch=pitch,gearModules=MODULES,earZ=ears,driveRatio=signed,outputs={i:OUTS[i] for i in 'HK'},
                rollPivot=OUTS['R'],optics=optics,headBoards=head_boards,roof=roof,ratios=[RAT[k] for k in 'RHK'],
                dimensions=span.tolist(),visor=dict(cx=CX,radius=R+.57,y=eye[1],z=VISOR_Z))

def cad():
    frame,frame_meta=E/'frame.json',E/'frame-meta.json'
    leg,leg_meta=E/'leg.json',E/'leg-meta.json'
    fingerprint=[digest(f) for f in (leg,leg_meta,frame,frame_meta)]
    layout=arrangement()
    key=hashlib.sha256(js(fingerprint+[digest(V/'pack.py'),digest(V/'mobile.py'),layout]).encode()).hexdigest()
    cache=CACHE/'geometry.json'
    if cache.exists() and (packed:=get(cache))['key']==key:
        return packed
    lmeta=get(leg_meta)
    fmeta=get(frame_meta)
    assert len(lmeta)==189 and len(fmeta)==209
    assert set(fmeta)=={b['name'] for b in get(E/'frame-inspect.json')['bodies']}
    assert {'F07_Bow','F20_Eye_L','F20_Eye_R','F21_Centre','PCB_Camera'}<=fmeta.keys()
    assert not set(fmeta).intersection(lmeta)
    solids=[]
    for i,m in (fmeta|lmeta).items():
        p=dict(m,id=i,group=m.get('anim',m.get('group','Base')) if i in lmeta else 'Base')
        p.setdefault('name',i)
        p.setdefault('color','#36393E')
        p.setdefault('category','other')
        p.setdefault('explode',[0,0,0])
        assert len(p['explode'])==3
        solids.append(p)
    model={'bodies':solids,'layout':layout}
    blob=pack(model,itertools.chain(decode(frame),decode(leg)),geometry_only=True)
    centers={p['id']:p['center'] for p in solids}
    for axis,point in layout['pinions'].items():
        for part in (axis+'_Spline','G_'+axis+'Pinion'):
            # The spline and the pinion must share the same rotation line.
            across=(1,2) if axis=='R' else (0,2)
            assert max(abs(centers[part][i]-point[i]) for i in across)<.002,(part,centers[part],point)
    model['mobile']=lightweight(model,blob)
    model['bodies']=[p for p in solids if p['id'] in fmeta]
    for k in regions:
        sign=1 if k[1]=='R' else -1
        tx,ty,tz=layout['mounts'][k]
        for p in solids:
            if p['id'] not in lmeta: continue
            x,y,z=p['center'];u,v,w=p['explode']
            code=k+'_'+p['id']
            m=dict(p,id=code,group='Base' if p['group']=='Base' else k+'_'+p['group'],
                   center=[tx+x,ty+sign*y,tz+z],
                   explode=[u,v*sign,w],mirror=sign<0)
            model['bodies'].append(m)
    assert sum(bool(re.fullmatch('(?:FR|FL|RR|RL)_[RHK]_Servo',b['id'])) for b in model['bodies'])==12
    for s in (model,model['mobile']):
        s['triangles']=sum(s['geometry'][b['mesh']][2]//3 for b in model['bodies'])
    packed=dict(model=model,key=key,binary=blob,hashes=fingerprint)
    cache.write_text(js(packed),'utf8')
    return packed

def fastening_plan(model):
    """Match machining entries, screws and brass inserts in assembled coordinates."""
    parts={p['id']:p for p in model['bodies']}
    frame=get(E/'frame-meta.json')
    leg=get(E/'leg-meta.json')
    assert len(parts)==len(model['bodies'])==len(frame)+len(regions)*len(leg)
    assert set(parts)==frame.keys()|{side+'_'+item for side in regions for item in leg}
    screws={k:p for k,p in parts.items() if p['category']=='bolt'}
    lengths=Counter(p['length'] for p in screws.values())
    assert lengths=={8:186,14:44,16:28,20:20} and len(screws)==278
    assert all(p['name'].startswith('M3') for p in screws.values())
    assert sum(k.endswith('_OEM') for k in parts)==12
    assert not any(p['category']=='nut' for p in parts.values())
    brass={k:p for k,p in parts.items() if p['category']=='insert'}
    assert len(brass)==40 and all(p['g']==.29 for p in brass.values())
    taps={}
    used=set()
    manual=0
    for unit,expected in [('frame',46),('leg',46)]:
        rows=get(E/(unit+'-tap.json'))
        assert len(rows)==len({h['key'] for h in rows})==expected
        families=Counter()
        for h in rows:
            key=h['key']
            assert h['metric']=='M3' and h['pitch']==.5 and h['depth']>0,key
            assert len(h['p'])==3 and sum(i*i for i in h['s'])==1
            assert abs(h['length']-h['grip']-h['penetration'])<.0001,key
            assert 0<h['engagement']<=h['penetration']+.0001,key
            if h['kind']=='insert':
                families[re.match('Mount|Splice|Wing|End|Crown',key)[0]]+=1
                assert h['pilot_diameter']==4 and h['socket_depth']==6 and h['engagement']==5,key
            else:
                assert h['kind']=='tap' and h['pilot_diameter']==2.5,key
                manual+=4 if unit=='leg' else 1
            for leg in regions if unit=='leg' else ['']:
                prefix=leg+'_' if leg else ''
                assert prefix+h['part'] in parts
                # Dock screws belong to the frame, their receivers to P01 on each leg.
                if key.startswith('Mount'):
                    x,y,_=h['p']
                    tx,ty,_=model['layout']['mounts'][leg]
                    xy=[x+tx,ty+(y if leg[1]=='R' else -y)]
                    screw,=[k for k,p in screws.items() if k.startswith('B_Dock') and dist(p['center'][:2],xy)<.01]
                else:
                    screw=prefix+'B_'+key
                assert screw not in used and screws[screw]['length']==h['length'],(screw,key)
                used.add(screw)
                if h['kind']=='insert':
                    insert=brass.pop(prefix+'I_'+key)
                    assert insert['receiver']==h['part'] and insert['length']==5 and insert['diameter']==4.2
                    assert dist(insert['center'][:2],screws[screw]['center'][:2])<.01,key
                    assert abs(insert['center'][2]-h['p'][2]-2.5*h['s'][2])<.01,key
        assert families==({'Mount':4} if unit=='leg' else {'Splice':8,'Wing':4,'End':4,'Crown':8})
        taps[unit]=rows
    assert not brass and manual==190
    optic=[row for row in taps['frame'] if row['key'].startswith('Optic')]
    assert {h['key'] for h in optic}=={f'Optic{i}' for i in range(1,7)}
    assert all(h['kind']=='tap' and h['part']=='F07_Bow' and h['s']==[1,0,0] and h['length']==8 for h in optic)
    horns=set(screws)-used
    assert len(horns)==48 and all(re.fullmatch(r'[FR][RL]_B_[RHK]Pin[1-4]',k) for k in horns)
    model['tapGuide']=taps
    model['fastening']=dict(inserts=len(used)-manual,manual=manual,horns=len(horns),lengths=dict(sorted(lengths.items())))

def build(preview=False):
    # Fail closed if the CAD-derived mass or load references need refreshing.
    refresh=D/'source'/'refresh_j.py'
    subprocess.run([sys.executable,str(refresh),'--ensure'],cwd=D,check=True)
    packed=cad()
    model=packed['model']
    model.update(paths=get(E/'torque-paths.json'),routines=get(E/'routines.json'),gait=get(E/'gait-report.json'))
    for path,ref in model['gait']['path_sha256'].items():assert digest(E/path)==ref
    assert model['gait']['gaitIds']==['gaitCrawl','walk','levelWalk','gaitTrot','gaitPace','bound','gallop']
    level=model['routines']['levelWalk']
    sequence=level['frames']
    assert len(sequence)==97 and level['seconds']==4
    assert dist([b-a for a,b in zip(sequence[0]['shift'],sequence[-1]['shift'])],(52,0,0))<1.e-6
    for i,pose in enumerate(sequence):
        assert dist(pose['shift'],(3.5+52*i/96,0,0))<1.e-6
        for axle,span in (('F',282),('R',264)):
            width=pose['feet'][axle+'L'][1]-pose['feet'][axle+'R'][1]
            assert abs(width-span)<1.e-5
        assert all(abs(pose['feet'][leg][2]+168)<1.e-5 for leg in pose['contacts'])
        assert max(abs(pose[k]) for k in ('roll_deg','pitch_deg','yaw_deg'))<1.e-7
    # Compare the browser's closed-loop FK, pinion phasing and spring extension with reference transforms.
    from pose import fk125
    from kin import TRACK
    angles=get(E/'poses.json')
    model['angles']=TRACK
    model['checks']=[[q,{name:mx.round(11).tolist() for name,mx in fk125(q).items()}]
                     for mode in ('sit','crawl',*model['gait']['gaitIds'])
                     for pose in angles[mode][::12] for q in [pose['FR']]]
    model['meshHash']=packed['key']
    model['meshSources']=dict(zip(('leg.json','leg-meta.json','frame.json','frame-meta.json'),packed['hashes']))
    for name,ref in model['meshSources'].items():
        assert digest(E/name)==ref,('Mesh input changed during build',name)
    manual=D/'source/torque/manual.js'
    src=E/'loads.json'
    t=get(src)
    for fname,key in t['source'].items():assert digest(E/fname)==key,fname
    assert t['order']==regions and t['axis']==list('RHK')
    assert t['ratios']==model['layout']['ratios']
    mounts=model['layout']['mounts']
    assert abs(model['gait']['stationX_mm']-mounts['FR'][0])<.0001
    assert abs(model['gait']['rollPivot_y_mm']-mounts['FR'][1]-model['layout']['rollPivot'][0])<.0001
    assert abs(model['gait']['contact_y_mm']-mounts['FR'][1]-model['layout']['foot'][1])<.0001
    for k,q in {**model['paths'],**{k:s['frames'] for k,s in model['routines'].items()}}.items():
        assert len(q)==len(t['modes'][k]['frames'])
    left,right=[sum(get(E/f).values()) for f in ['left-grams.json','leg-grams.json']]
    if not preview:
        assert abs(.5*(left+right)-t['legPrintG'])<1.e-5
        assert abs(t['frameG']+4*t['legG']-t['kg']*1000)<.001
    # Keep the printed-mass comparison distinct from the assembled mass
    # (servo, electronics, fasteners, etc.) used in the torque calculation.
    comparison=get(E/'mass-method.json')
    for f,key in comparison['geometry'].items():assert digest(E/f)==key,f
    groups=comparison['report']
    for group,items in groups.items():
        assert get(E/(group+'-grams.json'))=={k:row['estimated_g'] for k,row in items.items()}
    links=('P07_Rocker','P08_Link109','P16_Coupler')
    def print_mass(column):
        values={key:sum(p[column] for p in group.values()) for key,group in groups.items()}
        values['whole']=values['frame']+2*(values['left']+values['leg'])
        values['links']=sum(groups['leg'][k][column] for k in links)
        values['bow']=groups['frame']['F07_Bow'][column]
        values['plates']=sum(groups['frame'][k][column] for k in ('F20_Eye_R','F21_Centre','F20_Eye_L'))
        for group,keys in [('frame',['F01_Front','F02_Rear','F19_Keel']),('leg',['P01_Dock','P02_Cradle'])]:
            for k in keys:
                values[k[:3]]=sum(groups[g][k][column]*n for g,n in (
                    [('frame',1)] if group=='frame' else [('leg',2),('left',2)]))
        return values
    model.update(loadData=t,loadSha256=digest(src),legPairG=[left,right],
                 printMass=dict(H=print_mass('H_g'),J=print_mass('estimated_g')))
    mass=model['printMass']
    extra=mass['J']['whole']-mass['H']['whole']
    assert abs(extra-comparison['J']['total_added_g'])<.0005
    assert abs(mass['J']['whole']-t['framePrintG']-4*t['legPrintG'])<.0005
    fastening_plan(model)
    ids={b['id'] for b in model['bodies']}
    steps=get(E/'assembly-steps.json')
    assert isinstance(steps,list) and len(steps)==31
    seen=set()
    for step in steps:
        added=step['parts']
        assert step['title'] and step['text'] and isinstance(added,list)
        assert set(added)<=ids,(step['title'],set(added)-ids)
        assert not seen.intersection(added) and len(added)==len(set(added)),step['title']
        assert set(step.get('focus',[]))<=ids,(step['title'],step.get('focus'))
        seen.update(added)
    assert seen==ids,sorted(ids-seen)
    head=set(steps[23]['parts'])
    assert all(k in head for k in ('F07_Bow','F09_Optic','PCB_Camera','F20_Eye_L','F20_Eye_R','F21_Centre'))
    assert all(k in head for k in ids if k.startswith(('PCB_ToF_','PCB_OLED','PCB_Cam','B_Optic')))
    assert 'PCB_Unified' in steps[25]['parts']
    assert all(k in steps[25]['parts'] for k in ids if k.startswith('B_PCB'))
    model['assemblySteps']=steps
    page=read(V/'index.in.html')
    for tag,f in dict(STYLE='style.css',SECTION='section.js',FLOOR_CUT='floor.js',FLOOR_STYLE='floor.css',SECTION_STYLE='section.css',LICENSE='vendor/LICENSE',THREE='vendor/three.min.js',
                    RENDER='render.js',TAP='tap.js',TAP_STYLE='tap.css',ASSEMBLY='assembly.js',BUILD_STYLE='assembly.css',BELLY='underbody.js',SOFT='software.js',UI='panel.js',MOTION='motion.js',FACE='face.js',FACE_STYLE='face.css',
                    INPUT='input.js',METRICS_STYLE='loads.css',METRICS_VIEW='loads.html',METRICS='loads.js',
                    GAITS='gaits.js',GAITS_STYLE='gaits.css',INSPECT='inspection.js',SUSPENSION_STYLE='inspection.css').items():
        page=page.replace('@@'+tag+'@@',read(V/f))
    stub={'width':640,'height':480,'matrix':[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],'src':''}
    if preview:
        page=page.replace("Q('loading').hidden=true;", read(V/'capture.js')+"\nQ('loading').hidden=true;")
        cameras={k:stub for k in ['overview','detail']}
    else:
        cameras=get(V/'section-cameras.json')
        assert cameras['meshHash']==packed['key']
        for k in ('overview','detail'):
            pic=V/('section-'+k+'.png')
            assert digest(pic)==cameras[k]['imageHash']
            cameras[k]['src']='data:image/png;base64,'+png(pic)
    page=page.replace('@@MANUAL@@',read(manual))
    page=page.replace('@@CLOSED@@',png(V/'concept-A.png')).replace('@@SECTION_CAMERAS@@',js(cameras))
    # Stream the two large payloads separately. Avoid retaining several
    # Unicode copies of the CAD buffers while another export is running.
    head,body=page.split('@@DATA@@')
    middle,tail=body.split('@@BIN@@')
    assert not re.search('@@[A-Z_]+@@',head+middle+tail)
    dest=CACHE/'Locator.html' if preview else D/'Robot.html'
    tmp=dest.with_suffix('.tmp')
    with tmp.open('w',encoding='utf-8',newline='\n') as f:
        f.write(head)
        f.write(js(model))
        f.write(middle)
        f.write(packed['binary'])
        f.write(tail)
    tmp.replace(dest)
    print(dest,len(model['bodies']),'solids',model['triangles'],'triangles',round(dest.stat().st_size/1e6,2),'MB',flush=True)
    return dest

if __name__=='__main__':
    if '--pack' in sys.argv:cad()
    else:build('--draft' in sys.argv)

