"""Assemble all four MG125 modules and the frame, then replay and export in SolidCraft.
Run python -B source/full_native.py after building leg.sc, frame.sc and evidence/native/poses.json.
The local pose functions serve as a reference for the native solver.
"""
import os
os.environ.setdefault("RAYON_NUM_THREADS","1")
os.environ.setdefault("OMP_NUM_THREADS","1")
os.environ.setdefault("MKL_NUM_THREADS","1")
os.environ["OPENBLAS_NUM_THREADS"]="1"
import hashlib, itertools, json, math, re, subprocess, sys, time
from tempfile import TemporaryFile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from copy import deepcopy
import numpy as np

D=Path(__file__).resolve().parents[1]
NAME="PA4-L-MG125-J"
assert D.name==NAME
OUT=D/"evidence/native"
OUT.mkdir(parents=True,exist_ok=True)
LEG=D/"leg.sc"
FRAME=D/"frame.sc"
POSES=D/"evidence/native/poses.json"
NATIVE=D/(NAME+".sc")
STEP=D/(NAME+".step")
STATIONS={k:(np.array([112. if k[0]=='F' else -112., -10. if k[1]=='R' else 10.,0.]),
             np.array([1.,1. if k[1]=='R' else -1.,1.])) for k in ('FR','RR','FL','RL')}
AXES=['HAA','HFE','KFE']
I4=np.eye(4).tolist()
def read(path):
    return json.loads(path.read_text(encoding='utf-8'))
def dump(name,x):
    (OUT/name).write_text(json.dumps(x,ensure_ascii=False,indent=1),encoding='utf-8')
def digest(path):
    with path.open("rb") as src:return hashlib.file_digest(src,"sha256").hexdigest()
def design(path):
    with ZipFile(path) as ar:return json.loads(ar.read('document.json'))
def group(k,n):
    return n if n=='Base' else k+'_'+n
def at_station(k,t):
    off,s=STATIONS[k]
    r=s[:,None]*t[:,:3]*s[None,:]
    return np.column_stack((r,s*t[:,3]+off-r@off))
def paths():
    poses=read(POSES)
    names={'turnleft':'TurnLeft','turnright':'TurnRight','pushup':'PushUp',
           'crawl':'LowCrawl','gaitCrawl':'Crawl','gaitTrot':'Trot','gaitPace':'Pace',
           'levelWalk':'LevelWalk','trot':'TrotTest','pace':'PaceTest'}
    modes={names.get(mode,mode.title()):seq for mode,seq in poses.items()}
    assert len(modes)==len(poses)
    gaits=['Crawl','Walk','Trot','Pace','Bound','Gallop','LowCrawl']
    assert all(n in modes and len(modes[n])>1 for n in gaits)
    return {name:modes[name] for name in dict.fromkeys([*gaits,*modes])}
def rename(x,names,shift):
    """Relocate a whole history. Preserve unqualified vendor part feature names."""
    if isinstance(x,dict):return {k:rename(v,names,shift) for k,v in x.items()}
    if isinstance(x,list):return [rename(v,names,shift) for v in x]
    if not isinstance(x,str):return x
    if x in names:return names[x]
    if not shift:return x
    match=re.fullmatch('d([0-9]+)',x)
    if match:return 'd'+str(int(match[1])+shift)
    return re.sub('F([0-9]+):',lambda m:'F'+str(shift+int(m[1]))+':',x)
def geometry(doc,names,shift):
    features=[]
    for original in doc['features']:
        if original['type']=='body_transfer':continue
        feature=dict(original)
        feature.pop('edge_names',None)
        feature=rename(feature,names,shift)
        feature['id']+=shift
        if isinstance(feature.get('sketch'),int):feature['sketch']+=shift
        for section in feature.get('sections',[]):section['sketch']+=shift
        features.append(feature)
    return features,rename(doc['params'],names,shift)
def construct(leg,frame,motions,include_empty=False):
    """One root per vehicle, 10 moving subassemblies per leg and 3 linked gear pairs per station."""
    assert leg['format']==frame['format']=='solidcraft/107' and leg['units']==frame['units']=='mm'
    lmat=leg['appearances']['bodies']
    fmat=frame['appearances']['bodies']
    components={c['id']:c['name'] for c in leg['components']}
    occ={o['id']:components[o['component']] for o in leg['occurrences']}
    local={n:components[f['component']] for f in leg['features'] if f['type']=='body_transfer' for n in f['bodies']}
    assert local.keys()==lmat.keys() and len(components)==11 and 'Base' in components.values()
    materials=dict(fmat)
    assignments={n:'Base' for n in fmat}
    for k in STATIONS:
        for n,g in local.items():
            key=k+'_'+n
            assert key not in materials
            materials[key]=lmat[n]
            assignments[key]=group(k,g)
    a,p=geometry(leg,{n:'FR_'+n for n in local},0)
    b,q=geometry(frame,{},10000)
    feats=a+b
    params=p+q
    assert len(params)==len({v['name'] for v in params})
    assert max(f['id'] for f in a)<10000 and max((f['id'] for f in b),default=0)<30000
    uid=itertools.count(30000).__next__
    names=lambda k:[k+'_'+n for n in sorted(local)]
    port=names('FL')+names('RL')
    feats.extend([
        dict(name='Starboard_fore',id=uid(),type='move',translate=['112','-10','0'],bodies=names('FR'),
             suppressed=False,param_names=['d30000','d30001','d30002']),
        dict(name='Starboard_aft',id=uid(),type='move',translate=['-224','0','0'],bodies=names('FR'),
             copy=True,body_names=names('RR'),requested_body_names=names('RR'),copy_frames=[I4]*len(local),
             suppressed=False,param_names=['d30003','d30004','d30005']),
        dict(name='Port_pair',id=uid(),type='mirror',bodies=names('FR')+names('RR'),body_names=port,
             requested_body_names=port,features=[],name_kept_by=[],plane=dict(name='XZ',type='origin'),suppressed=False)])
    parts=[]
    instances=[]
    occurrence={}
    slots=dict.fromkeys(assignments.values())
    if include_empty:
        for k in STATIONS:
            for tag in components.values():slots[group(k,tag)]=None
    for i,g in enumerate(slots):
        cid=uid()
        occurrence[g]=uid()
        parts.append(dict(id=cid,name=g,parent=0,identification_color_index=i))
        instances.append(dict(component=cid,grounded=g=='Base',id=occurrence[g],name=g+':1',parent=0,transform=I4))
        if g not in assignments.values():continue
        feats.append(dict(bodies=[n for n in assignments if assignments[n]==g],component=cid,to=cid,
                          id=uid(),name=f'BodyTransfer{i+1}',suppressed=False,transform=I4,type='body_transfer',**{'from':0}))
    assert len(parts)==len(instances)==41
    joints=[]
    links=[]
    drives={}
    for k,(off,sig) in STATIONS.items():
        mapping={}
        for old in leg['assembly']['joints']:
            j=deepcopy(old)
            mapping[old['id']]=j['id']=uid()
            j['name']=k+'_'+old['name']
            assert j['kind']=='revolute'
            for side in 'ab':
                row=j[side]
                row['occurrence']=occurrence[group(k,occ[row['occurrence']])]
                snap=row['snap']
                snap['point']=(off+sig*snap['point']).tolist()
                # Angular velocity is an axial vector, so reflection changes its sign.
                snap['z']=(sig*sig[1]*snap['z']).tolist()
            if old['name'] in AXES:drives[j['id']]=(k,AXES.index(old['name']))
            joints.append(j)
        for m in leg['assembly']['links']:
            links.append(dict(m,a=mapping[m['a']],b=mapping[m['b']]))
    assert len(joints)==48 and len(links)==len(drives)==12
    studies=[]
    for name,seq in motions.items():
        keys=[dict(index=0,joint=jid,points=[[float(i),math.radians(q[k][a])] for i,q in enumerate(seq)])
              for jid,(k,a) in drives.items()]
        limits={j['id']:j['limits'][0] for j in joints if j['id'] in drives}
        for series in keys:
            lo,hi=limits[series['joint']]
            assert all(lo-1e-8<=v<=hi+1e-8 for _,v in series['points']),(name,series['joint'],lo,hi)
        studies.append(dict(name=name,id=uid(),steps=len(seq)-1,keys=keys))
    ids=[r['id'] for rows in [feats,parts,instances,joints,studies] for r in rows]
    assert len(ids)==len(set(ids))
    doc=dict(leg,name=NAME,features=feats,params=params,components=parts,occurrences=instances,
             next_component_color_index=len(parts),next_id=uid(),appearances=dict(bodies=materials),
             assembly=dict(joints=joints,links=links,studies=studies))
    return doc,assignments
def write_native(path,doc):
    with ZipFile(path,'w',compression=ZIP_DEFLATED) as ar:
        ar.writestr('document.json',json.dumps(doc,ensure_ascii=False,separators=(',',':')))
        ar.writestr('container.json','{"format":"solidcraft-container/1"}')
    assert design(path)==doc
def prepare():
    doc,assignments=construct(design(LEG),design(FRAME),paths())
    assert sum(n.endswith('_Servo') for n in assignments)==12
    write_native(NATIVE,doc)
    dump('full-groups.json',assignments)
    print('Native history written',NATIVE,len(doc['features']),'features',len(assignments),'solids',flush=True)
def execute(path,motions,step):
    cmds=[dict(command='document.inspect',params=dict(measure=True)),dict(command='joint.list',params={})]
    cmds.extend(dict(command='motion.export',params=dict(study=n,samples=len(qs))) for n,qs in motions.items())
    opts=['--out',str(step)] if step else []
    # Large assemblies can produce tens of MB of motion results. Defer loading
    # this output until the native kernel has released its geometry.
    with TemporaryFile(mode='w+',encoding='utf8',dir=OUT) as log:
        a=subprocess.run(['solidcraft-cli','run','-','--validation','off','--param-check','strict','--results',
                          '--in',str(path),*opts],input=json.dumps({'commands':cmds}),encoding='utf8',
                         stdout=log,stderr=subprocess.PIPE)
        log.seek(0)
        if a.returncode:raise RuntimeError(a.stderr[:2000]+a.stderr[-300:]+' '+log.read()[-640:])
        return json.load(log)
def pose_errors(motions,results):
    from pose import fk125,state,springs,pos
    # Spring graphics in the native assembly are neutral references. Recover
    # the *moving* pin positions directly from the host occurrences instead.
    pins={k:{label:((group(k,g0),np.r_[off+sig*pos(ax,level,a),1.]),
                    (group(k,g1),np.r_[off+sig*pos(ax,level,b),1.]))
             for label,ax,a,b,level,g0,g1 in springs} for k,(off,sig) in STATIONS.items()}
    checked={}
    for (name,qs),motion in zip(motions.items(),results,strict=True):
        assert len(motion['samples'])==len(qs)
        worst=0.
        spans={n:[] for n in pins['FR']}
        for i,(q,s) in enumerate(zip(qs,motion['samples'])):
            actual=state({p['occurrence'].split(':')[0]:p['pose'] for p in s['positions']})
            assert len(actual)==41
            compared=set()
            for k in STATIONS:
                for label,((g,p),(h,r)) in pins[k].items():
                    spans[label].append((float(np.linalg.norm(actual[g]@p-actual[h]@r)),k,i))
                for n,v in fk125(q[k]).items():
                    g=group(k,n)
                    if g not in actual:continue
                    compared.add(g)
                    worst=max(worst,float(np.max(abs(actual[g]-at_station(k,v)))))
            assert compared==actual.keys()
        print('Study',name,len(qs),'samples','max transform residual',worst,flush=True)
        assert worst<.002
        ranges={}
        for label,r in spans.items():
            lo,hi=min(r),max(r)
            # The two loaded eyes bear on the outside of the Ø6 pins.
            ranges[label]=dict(pin_span_mm=[lo[0],hi[0]],inside_hook_mm=[lo[0]+6.,hi[0]+6.],
                               min_leg_step=lo[1:],max_leg_step=hi[1:])
        checked[name]=dict(samples=len(qs),max_FK_delta=worst,spring_keyframe_ranges=ranges)
    return checked
def inspect_step(expected):
    """Confirm that every named B-rep maps to one closed shell and all faces belong to these shells."""
    names={};shells={};faces=set()
    with STEP.open('rb') as f:
        assert f.readline().strip()==b'ISO-10303-21;'
        for line in f:
            if b'=ADVANCED_FACE(' in line:
                faces.add(int(line[1:line.index(b'=')]))
            elif b'=CLOSED_SHELL(' in line:
                entity=int(line[1:line.index(b'=')])
                members=[int(v) for v in re.findall(rb'#(\d+)',line.split(b'=',1)[1])]
                assert entity not in shells and members
                shells[entity]=members
            elif b'=MANIFOLD_SOLID_BREP(' in line:
                match=re.search(rb"MANIFOLD_SOLID_BREP\('([^']+)',#([0-9]+)\);",line)
                assert match,line[:100]
                name=match.group(1).decode('utf-8')
                assert name not in names,name
                names[name]=int(match.group(2))
        assert line.strip()==b'END-ISO-10303-21;'
    assert names.keys()==expected.keys(),list(names.keys()^expected.keys())[:10]
    assert len(names)==len(shells) and set(names.values())==set(shells)
    assert faces=={i for row in shells.values() for i in row}
    return dict(step_breps=len(names),step_closed_shells=len(shells),step_advanced_faces=len(faces))
def expected_geo():
    def source(label):
        return {v['name']:dict(box=v['bbox'],volume=v['volume_mm3']) for v in read(D/('evidence/'+label+'-inspect.json'))['bodies']}
    frame,leg=source('frame'),source('leg')
    for k,(off,sig) in STATIONS.items():
        for n,v in leg.items():
            bounds=np.asarray([v['box']['min'],v['box']['max']])*sig+off
            frame[k+'_'+n]=dict(box=dict(min=bounds.min(axis=0).tolist(),max=bounds.max(axis=0).tolist()),volume=v['volume'])
    return frame
def replay():
    expected=expected_geo()
    assert expected.keys()==read(OUT/'full-groups.json').keys()
    motions=paths()
    sig={p.name:digest(p) for p in (LEG,FRAME,POSES,NATIVE)}
    print('Replaying SolidCraft native assembly',time.ctime(),flush=True)
    doc,joint,*moves=execute(NATIVE,motions,STEP)
    problems=[v for v in doc['timeline'] if v.get('error') or v.get('warning')]
    badsketch=[v['name'] for v in doc['sketches'] if not v['wires_ok'] or v['dof'] or v['status']!='solved']
    print('Replay',len(doc['bodies']),'bodies',len(problems),'warnings/errors',len(badsketch),'bad sketches',flush=True)
    assert not problems and not badsketch,(problems[:1],badsketch[:2])
    dump('full-joints.json',joint)
    assert len(joint['joints'])==48 and len(joint['links'])==12
    assert not any(joint[k] for k in ('errors','conflicts','floating')),str(joint)[:200]
    b={x['name']:dict(box=x['bbox'],volume=x['volume_mm3'],closed=x['closed'],
                     center_of_mass=x['center_of_mass']) for x in doc['bodies']}
    assert b.keys()==expected.keys() and len(b)==len(doc['bodies']),list(b.keys()^expected.keys())[:10]
    assert all(x['closed'] and x['volume']>0 for x in b.values())
    dump('full-native.json',b)
    vd=max(abs(x['volume']-expected[k]['volume']) for k,x in b.items())
    bd=max(float(np.max(abs(np.array(x['box'][side])-expected[k]['box'][side]))) for side in ['min','max'] for k,x in b.items())
    print('Max deltas',vd,'mm3,',bd,'mm',flush=True)
    assert vd<.012 and bd<.002,(vd,bd)
    checked=pose_errors(motions,moves)
    step_report=inspect_step(b)
    assert sig=={p.name:digest(p) for p in (LEG,FRAME,POSES,NATIVE)}
    dimensions=np.max([x['box']['max'] for x in b.values()],axis=0)-np.min([x['box']['min'] for x in b.values()],axis=0)
    sig[STEP.name]=digest(STEP)
    dump('full-build.json',dict(features=len(doc['timeline']),sketches=len(doc['sketches']),bodies=len(b),
         closed=True,warnings=0,errors=0,groups=41,joints=48,motion_links=12,drive_axes=12,**step_report,
         unposed_dimensions_mm=dimensions.tolist(),volume_delta_mm3=vd,bounds_delta_mm=bd,
         motion_samples={k:v['samples'] for k,v in checked.items()},motion_checks=checked,
         max_FK_delta=max(v['max_FK_delta']for v in checked.values()),
         spring_motion='Native springs are installation references in their neutral positions. Native joint studies check rigid-body motion. Spring deformation is modeled in the HTML viewer and mesh checks.',
         sha256=sig))
    print('Native model and STEP verified',time.ctime(),flush=True)
if __name__=='__main__':
    if '--replay' not in sys.argv:prepare()
    if '--prepare' not in sys.argv:replay()

