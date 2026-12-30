"""Build the complete PA4-L HTD-S design from its right-front module and the PA4-L chassis.
Use 'python -B source/full_rear.py', then 'python -B source/full.py' after rebuilding FR.sc, unit.json and meta.json.
--prepare only writes the design and analytical geometry, --replay only rechecks it.
The full build replay runs the actual native file in SolidCraft, without thumbnail caches.
The four native coils are fixed in the installed pose. The linkage motion
studies check joint poses, not spring deformation or in-motion clearances.
"""
import os
os.environ.setdefault('RAYON_NUM_THREADS','1')
os.environ['OPENBLAS_NUM_THREADS']='1'
import gc, hashlib, json, math, re, sys, time
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import numpy as np
from cad import D, OUT, CAD, sc, read, dump
from join import shifted
from kin import sample, fk, state, aff

PA=D.parent/'B05-PA4-L'
CADNAME='PA4-L-HTD-S3'
assert D.name == CADNAME, 'Rebuild only in the spring revision directory.'
NATIVE=D/(CADNAME+'.sc')
STEP=D/(CADNAME+'.step')
ORIGINAL=PA/'B05-PA4-L.sc'
STATIONS={k:(np.array((124. if k[0]=='F' else -124., -18. if k[1]=='R' else 18.,0.)),
             np.array((1., 1. if k[1]=='R' else -1.,1.))) for k in ('FR','RR','FL','RL')}
AXES=['HAA','HFE','KFE']
SUPPORT=['R_Coil','P27_Guide','P28_Shoe','R_Stud','R_Stop','R_Nut']
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def design(p):
    with ZipFile(p) as z:return json.loads(z.read('document.json'))
def spring_name(prototype,meta):
    """Refuse stale copies of the unassisted HTD right-front module."""
    feature,=[v for v in prototype['features'] if v['type']=='coil' and 'R_Coil' in v['body_names']]
    name,=feature['body_names']
    assert name==SUPPORT[0] and all(meta[key]['group']=='Base' for key in SUPPORT)
    assert feature['section']=='circular' and not feature.get('suppressed')
    return name
def group(k,name):
    return name if name=='Base' else k+'_'+name
def at_station(k,t):
    off,s=STATIONS[k]
    r=s[:,None]*t[:,:3]*s[None,:]
    return aff(r,s*t[:,3]+off-r@off)
def geometry(v,k):
    off,s=STATIONS[k]
    bounds=np.asarray([v['box']['min'],v['box']['max']])*s+off
    return dict(v,box={'min':bounds.min(axis=0).tolist(),'max':bounds.max(axis=0).tolist()})
def prefix(x,names):
    if isinstance(x,dict):return {k:prefix(v,names) for k,v in x.items()}
    if isinstance(x,list):return [prefix(v,names) for v in x]
    return 'FR_'+x if isinstance(x,str) and x in names else x
def paths():
    motions=read(D/'evidence/torque-paths.json')
    return {'Lift':[{k:sample(i) for k in STATIONS} for i in range(33)],
            **{kind.title():[f['q'] for f in motions[kind]] for kind in ('sit','walk')}}
def hinges(s,prototype):
    """Reuse chassis occurrence ids. Check and place all 36 native revolutes."""
    parts={item['id']:item['name'] for item in s['components']}
    occ={row['id']:parts[row['component']] for row in s['occurrences']}
    joints={j['name']:j for j in prototype['assembly']['joints']}
    drives={}
    assert len(joints)==9 and len(s['assembly']['joints'])==36
    for j in s['assembly']['joints']:
        k,sub=j['name'].split('_',1)
        local=joints[sub]
        off,sig=STATIONS[k]
        assert j['kind']==local['kind']=='revolute'
        for endpoint in ('a','b'):
            p=local[endpoint]['snap']
            q=j[endpoint]['snap']
            q['point']=(off+sig*p['point']).tolist()
            q['z']=(sig*sig[1]*p['z']).tolist()
        if sub in AXES:
            j['limits']=local['limits']
            drives[j['id']]=(k,AXES.index(sub))
            assert occ[j['b']['occurrence']]==group(k,{'HAA':'Hip','HFE':'Thigh','KFE':'Crank'}[sub])
    assert len(drives)==12
    motions=paths()
    for study in s['assembly']['studies']:
        qs=motions[study['name']]
        assert len(study['keys'])==12 and study['steps']==len(qs)-1
        for curve in study['keys']:
            k,i=drives[curve['joint']]
            a=np.array([p[k][i] for p in qs])
            curve['points']=[[float(t),float(q)] for t,q in enumerate(np.radians(a))]
            points=np.asarray(curve['points'])
            assert np.allclose(np.interp(np.arange(len(qs)),*points.T),np.radians(a),atol=1e-8)
    assert {x['name'] for x in s['assembly']['studies']}==motions.keys()
def construct(src=D):
    f=design(ORIGINAL)
    prototype=design(src/'FR.sc')
    mod=read(src/'evidence/meta.json')
    unit=read(src/'evidence/unit.json')
    coil=spring_name(prototype,mod)
    assert mod.keys()==unit.keys() and f['format']==prototype['format']=='solidcraft/102'
    frame=read(PA/'evidence/frame.json')
    rear=design(OUT/'full-rear.sc')
    frame.update(read('evidence/rear-unit.json'))
    front={name:x for name,x in f['appearances']['bodies'].items() if name in frame}
    assert frame.keys()==front.keys() and len(front)==236
    meta={x['id']:x for x in read(PA/'model.json')['bodies'] if x['id'] in frame}
    assert meta.keys()==frame.keys()
    saved={x['id']:x['name'] for x in f['components']}
    # The original history places the single chassis between two patterned leg operations.
    history=[v for v in f['features'] if 3201<=v['id']<=4152]
    assert len(history)==952 and history[0]['name']=='S0_F01_Front' and history[-1]['name']=='PCB_Y1'
    cuts=shifted(rear['features'][77:],5000)
    assert [x['name']for x in cuts]==['ClearanceSketch_Right','RearRelief_Right','ClearanceSketch_Left','RearRelief_Left']
    assert all(x['targets']==['F02_Rear'] and x['operation']=='cut' for x in cuts[1::2])
    assert len(rear['params'])==22
    history+=cuts
    params=[v for v in f['params'] if 3200<int(v['name'][1:])<6820]
    assert len(params)==123
    material=prototype['appearances']['bodies']
    assert set(material)==set(mod)
    expected=dict(frame)
    for k,(off,sig) in STATIONS.items():
        for name,x in mod.items():
            key=k+'_'+name
            meta[key]=dict(x,id=key,group=group(k,x['group']),explode=(sig*x['explode']).tolist())
            if 'axis' in x and x['axis'][0]=='Y':
                meta[key]['axis']=['Y',int(sig[1])*x['axis'][1]]
            front[key]=material[name]
            expected[key]=geometry(unit[name],k)
    assert meta.keys()==front.keys()==expected.keys()
    assert len(meta)==len(frame)+4*len(mod)
    assert all(meta[k+'_'+coil]['group']=='Base' for k in STATIONS)
    assert {x['group'] for x in meta.values()}==set(saved.values()) and len(saved)==29
    assert len([n for n,x in meta.items() if n.endswith('_Servo') and 'HTD-45H' in x['name']])==12
    f['appearances']['bodies']=front
    # Input dimensions and feature references use a private range above all chassis ids.
    source=[x for x in prototype['features'] if x['type']!='body_transfer']
    leg=shifted(prefix(source,set(mod)),10000)
    params=shifted(prototype['params'],10000)+params
    assert len(params)==len({x['name'] for x in params})
    place=[v for v in f['features'] if v['name'] in ['Starboard_fore','Starboard_aft','Port_pair']]
    assert len(place)==3 and place[0]['translate']==['124','-18','0'] and place[1]['translate']==['-248','0','0']
    names=lambda k:[k+'_'+n for n in sorted(mod)]
    place[0]['bodies']=names('FR')
    place[1]['bodies']=names('FR')
    place[1]['body_names']=place[1]['requested_body_names']=names('RR')
    place[1]['copy_frames']=[place[1]['copy_frames'][0]]*len(mod)
    place[2]['bodies']=names('FR')+names('RR')
    place[2]['body_names']=place[2]['requested_body_names']=names('FL')+names('RL')
    assert place[2]['plane']['name']=='XZ'
    assignments=[v for v in f['features'] if v['type']=='body_transfer']
    for v in assignments:
        assert v['from']==0 and v['to']==v['component']
        v['bodies']=[name for name,x in meta.items() if x['group']==saved[v['component']]]
        assert v['bodies']
    assert len(assignments)==29 and sum(len(v['bodies']) for v in assignments)==len(meta)
    f['features']=leg+history+place+assignments
    for v in f['features']:v.pop('edge_names',None)
    f['params']=params
    hinges(f,prototype)
    allids=[v['id'] for rows in (f['features'],f['components'],f['occurrences'],f['assembly']['joints'],f['assembly']['studies']) for v in rows]
    assert len(set(allids))==len(allids)
    f['next_id']=max(allids)+1
    f['name']=CADNAME
    return f,meta,expected
def prepare():
    f,meta,expected=construct()
    dump('evidence/full-meta.json',meta)
    dump('evidence/full-expected.json',expected)
    with ZipFile(NATIVE,'w',compression=ZIP_DEFLATED) as z:
        z.writestr('document.json',json.dumps(f,ensure_ascii=False,separators=(',',':')))
        z.writestr('container.json','{"format":"solidcraft-container/1"}')
    assert design(NATIVE)==f
    print('Native history written',NATIVE,len(f['features']),'features',len(meta),'solids',flush=True)
def pose_errors(motions,results):
    checked={}
    for (name,qs),motion in zip(motions.items(),results,strict=True):
        assert len(motion['samples'])==len(qs)
        error=0.
        for q,s in zip(qs,motion['samples']):
            actual=state({item['occurrence'].split(':')[0]:item['pose'] for item in s['positions']})
            assert len(actual)==29
            for k in STATIONS:
                for n,v in fk(q[k]).items():
                    error=max(error,float(np.max(abs(actual[group(k,n)]-at_station(k,v)))))
        print('Study',name,len(qs),'samples','max transform residual',error,flush=True)
        assert error<.002
        checked[name]=dict(samples=len(qs),max_FK_delta=error)
    return checked
def inspect_step(expected):
    """Check that every named B-rep maps to its own closed shell of declared faces."""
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
                m=re.search(rb"MANIFOLD_SOLID_BREP\('([^']+)',#([0-9]+)\);",line)
                assert m,line[:100]
                name=m.group(1).decode('ascii')
                assert name not in names,name
                names[name]=int(m.group(2))
        assert line.strip()==b'END-ISO-10303-21;'
    assert names.keys()==expected.keys(),list(names.keys()^expected.keys())[:10]
    assert len(names)==len(shells) and set(names.values())==set(shells)
    assert faces=={i for row in shells.values() for i in row}
    return dict(step_breps=len(names),step_closed_shells=len(shells),step_advanced_faces=len(faces))
def replay():
    expected=read('evidence/full-expected.json')
    coil=spring_name(design(D/'FR.sc'),read('evidence/meta.json'))
    coils=[k+'_'+coil for k in STATIONS]
    assert set(coils)<=expected.keys() and len(expected)==236+4*len(read('evidence/unit.json'))
    v=CAD()
    v.c('document.inspect',measure=True)
    v.c('joint.list')
    studies=paths()
    for study,qs in studies.items():v.c('motion.export',study=study,samples=len(qs))
    sig=digest(NATIVE);gc.collect()
    print('Replaying SolidCraft assembly',time.ctime(),flush=True)
    r=sc(v.cmds,'--in',NATIVE,'--out',STEP)
    doc,joint,*moves=r
    problems=[x for x in doc['timeline'] if x.get('error') or x.get('warning')]
    badsketch=[x['name'] for x in doc['sketches'] if not x['wires_ok'] or x['dof'] or x['status']!='solved']
    print('Replay',len(doc['bodies']),'bodies',len(problems),'warnings/errors',len(badsketch),'bad sketches',flush=True)
    assert not problems and not badsketch,(problems[:1],badsketch[:2])
    assert len(joint['joints'])==36 and not any(joint[k] for k in ('errors','conflicts','floating')),str(joint)[:200]
    dump('evidence/full-joints.json',joint)
    b={x['name']:dict(box=x['bbox'],volume=x['volume_mm3'],closed=x['closed']) for x in doc['bodies']}
    assert b.keys()==expected.keys() and len(b)==len(doc['bodies']),list(b.keys()^expected.keys())[:10]
    assert all(x['closed'] and x['volume']>0 for x in b.values())
    assert all(abs(b[n]['volume']-b[coils[0]]['volume'])<.012 for n in coils)
    dump('evidence/full-native.json',b)
    vd=max(abs(x['volume']-expected[k]['volume']) for k,x in b.items())
    bd=max(float(np.max(abs(np.array(x['box'][side])-expected[k]['box'][side]))) for side in ['min','max'] for k,x in b.items())
    assert vd<.012 and bd<.002,(vd,bd)
    checked=pose_errors(studies,moves)
    step_report=inspect_step(b)
    assert sig==digest(NATIVE) and step_report['step_breps']==len(b),step_report
    dimensions=np.max([x['box']['max'] for x in b.values()],axis=0)-np.min([x['box']['min'] for x in b.values()],axis=0)
    dump('evidence/full-build.json',dict(features=len(doc['timeline']),sketches=len(doc['sketches']),bodies=len(b),
         closed=True,warnings=0,errors=0,groups=29,joints=36,drive_axes=12,**step_report,
         unposed_dimensions_mm=dimensions.tolist(),volume_delta_mm3=vd,bounds_delta_mm=bd,
         motion_samples={k:v['samples'] for k,v in checked.items()},motion_checks=checked,
         max_FK_delta=max(v['max_FK_delta']for v in checked.values()),
         installed_coils=coils+[k+'_HK_Coil' for k in STATIONS],neutral_spring_references_per_leg=SUPPORT,
         spring_motion='1143 and shoe on Base at neutral length. 2167 and its eyes are neutral references assigned to Thigh. Native studies verify linkage poses only. No spring deflection or clearance assertion.',
         sha256={p.name:digest(p) for p in (NATIVE,STEP,D/'FR.sc',ORIGINAL,OUT/'full-rear.sc',
                                            OUT/'meta.json',OUT/'unit.json',OUT/'rear-unit.json')}))
    print('Native model and STEP verified',time.ctime(),flush=True)
if __name__=='__main__':
    if '--replay' not in sys.argv:prepare()
    if '--prepare' not in sys.argv:replay()
