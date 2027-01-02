"""Cross-check hardware quantities, geometry, motion and presentation as a single J revision."""
from pathlib import Path
from collections import Counter
import csv,hashlib,json,re,sys
D=Path(__file__).resolve().parents[1]
E=D/'evidence'
H=D.parent/'old/PA4-L-MG125-H'/'evidence'
def r(k,base=E):return json.loads((base/(k+'.json')).read_bytes())
def save(k,v):(E/(k+'.json')).write_text(json.dumps(v,indent=2,ensure_ascii=False),encoding='utf8')
def csvdata(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.reader(f))
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
HEAD_CARRIERS={'F20_Eye_R','F21_Centre','F20_Eye_L'}
HEAD_SCREWS={f'B_Optic{i}' for i in range(1,7)}

def hardware():
 stages=r('assembly-steps')
 seq={n:i for i,s in enumerate(stages,1)for n in s['parts']}
 assert len(stages)==31 and len(seq)==sum(len(s['parts'])for s in stages)==965
 all_parts={}
 bolts={}
 for prefix in ['FR_','FL_','RR_','RL_','']:
  unit='leg' if prefix else 'frame'
  doc=r(unit+'-fasteners')
  assert not doc['nuts']
  all_parts.update({prefix+n:v for n,v in r(unit+'-meta').items()})
  for b in doc['bolts']:
   assert b['head_type']=='ISO 7380-1' and b['head_height']==1.65
   bolts[prefix+b['id']]=b
 assert all_parts.keys()==seq.keys()
 assert seq['PCB_Unified']==26 and len([n for n in seq if n.startswith('B_PCB')])==8
 assert not ({'PCB_Head','PCB_Main','PCB_Power'} & seq.keys())
 assert not any(n.startswith('B_PCBPower') for n in seq)
 assert all(seq[k]==24 for k in HEAD_CARRIERS|HEAD_SCREWS)
 assert {k for k in bolts if k.startswith('B_Optic')}==HEAD_SCREWS
 assert all(bolts[k]['length']==8 and bolts[k]['receiver']=='F07_Bow'
            and bolts[k]['axis']==[1,0,0] for k in HEAD_SCREWS)
 inserts={k:v for k,v in all_parts.items() if v['category']=='insert'}
 assert len(inserts)==40 and all(v['g']==.29 and v['diameter']==4.2 and v['length']==5 and v['thread']=='M3'for v in inserts.values())
 counts=Counter(b['length'] for b in bolts.values())
 assert counts=={8:186,14:44,16:28,20:20}
 for i,s in enumerate(stages,1):
  actual=Counter(bolts[n]['length']for n in s['parts']if n in bolts)
  if i==20:
   assert actual==Counter({8:99,14:27,16:21,20:15})
   continue
  listed=Counter()
  for k,x in re.findall(r'M3×(8|14|16|20)(?: (\d+)개)?',s.get('hardware','')):listed[int(k)]+=int(x or 1)
  assert listed==actual,(i,actual,listed)
 table=csvdata(D/'BOM.csv')
 assert {int(x[2].split('×')[-1]):int(x[5]) for x in table if x[1]=='둥근머리 볼트'}==counts
 taps=csvdata(D/'Taps.csv')[1:]
 assert len(taps)==len({a[5]for a in taps})==230
 assert {a[34]for a in taps if a[34]}==inserts.keys()
 assert Counter(a[33]for a in taps)=={'직접 손탭':190,'인서트':40}
 assert {a[5]for a in taps if a[2]=='F07_Bow' and a[33]=='직접 손탭'}==HEAD_SCREWS
 assert all(a[18]==a[19]=='+X' for a in taps if a[5] in HEAD_SCREWS)
 horn=set(bolts)-{a[5]for a in taps}
 assert len(horn)==48 and all('금속 혼' in bolts[k]['receiver']for k in horn)
 assert sum(k.endswith('_OEM')for k in seq)==12
 for a in taps:
  b=bolts[a[5]]
  assert b['length']==int(a[9]) and a[6]=='M3' and float(a[7])==.5
  assert abs(float(a[10])-b['grip'])<.001 and float(a[12])>=5.
  if a[34]:
   assert a[34]==b['insert_id'] and float(a[8])==4 and list(map(float,a[35:39]))==[6,3.4,5,4.2]
   assert seq[a[34]]<=seq[a[5]] and float(a[12])==5
  else:assert float(a[8])==2.50
 discs=[a for a in taps if 'Disc' in a[4]]
 assert len(discs)==32 and all(a[33]=='직접 손탭'and (int(a[9]),float(a[12]))==((20,7.5) if a[4].startswith('H') else (14,8)) for a in discs)
 report=dict(bolt_count=len(bolts),M3=counts,inserts=40,hand_taps=190,metal_horn_taps=len(horn),separate_OEM_center_screws=12,gear_disc_screws=32,assembly_groups=len(stages),assembly_bodies=len(seq),inserts_g=11.6,
  locations={a[5]:dict(step=seq[a[5]],process=a[33],length=int(a[9]),part=a[2],insert=a[34],engagement_mm=float(a[12]))for a in taps})
 save('fastener-audit',report)
 print('M3',counts,'230 sites, 48 horn threads, 12 OEM')

def check_frame_mass(data):
    meta=r('frame-meta')
    weights=r('frame-grams')
    info=r('mass-method')
    parts={p['id']:p for p in r('loads-mass')['parts'] if p['group']=='Chassis'}
    assert parts.keys()==meta.keys()
    assert weights.keys()==info['report']['frame'].keys()
    assert weights.keys()-r('frame-grams',H).keys()==HEAD_CARRIERS
    for name,p in parts.items():
        expected=weights[name] if name in weights else meta[name]['g']
        assert abs(p['g']-expected)<1.e-8,name
    delta=r('frame-delta')
    for k,p in {'J':E/'frame-inspect.json','H':H/'frame-inspect.json',
                'J_pilot':E/'frame-pilot-inspect.json','J_meta':E/'frame-meta.json',
                'H_meta':H/'frame-meta.json'}.items():
        assert sha(p)==delta['sources'][k]
    pilots={x['name']:x for x in r('frame-pilot-inspect')['bodies']}
    for n in HEAD_CARRIERS:
        pilot=pilots[n]
        row=info['report']['frame'][n]
        assert row['H_g']==0 and row['new_mm3']==pilot['volume_mm3']
        assert abs(row['estimated_g']-pilot['volume_mm3']*.00124)<=.00000051
        assert parts[n]['center_mm']==pilot['center_of_mass']
    assert abs(sum(p['g'] for p in parts.values())-data['frameG'])<1.e-6
    assert abs(sum(weights.values())-data['framePrintG'])<1.e-6
    head=r('assembly-steps')[23]['parts']
    return sum(parts[n]['g'] for n in head)

def checks():
    nframe=len(r('frame-meta'))
    nleg=len(r('leg-meta'))
    assert nleg==189 and nframe==209
    ntotal=nframe+4*nleg
    assert ntotal==r('fastener-audit')['assembly_bodies']
    native=r('native/full-build')
    assert native['bodies']==native['step_breps']==native['step_closed_shells']==ntotal
    assert native['closed'] and native['joints']==48 and not native['errors'] and not native['warnings']
    cross=r('native/cross-check')
    assert len(cross['module_pairs'])==10 and cross['overlapping_pairs']==0 and cross['keyframes_inc_neutral']==2135 and cross['per_mode']['levelWalk']==97
    sweep=r('native/spring-sweep')
    assert not sweep['findings'] and sweep['leg_intervals']==8448 and sweep['modes']['levelWalk']==96
    clear=r('level-clearance')
    assert clear['motion']=='levelWalk' and clear['station_placements']==388 and clear['frames']==97
    assert not clear['intersections'] and clear['max_mesh_overlap_mm3']<clear['threshold_mm3']
    assert all(sha(E/n)==v for n,v in clear['sha256'].items())
    for k in ('left','right','turnleft','turnright'):
        probe=r(k+'-clearance')
        assert probe['motion']==k and probe['station_placements']==388
        assert not probe['intersections'] and probe['max_mesh_overlap_mm3']<probe['threshold_mm3']
        assert probe['sha256']==clear['sha256']
    assert not r('frame-pcb-gap')['hits']
    access=r('frame-access')
    assert set(access['board_entry'])=={'Unified'} and len(access['board_screws'])==8
    assert set(access['board_entry']['Unified']['component_ids'])=={'PCB_Unified',*r('assembly-steps')[26]['parts']}
    assert all(v['travel_probe_diameter']==7 and not v['interference'] for v in access['board_screws'].values())
    assert set(access['optics_on_detached_bow'])==set(r('assembly-steps')[23]['parts'])
    optics=r('head-clearance')
    assert not optics['failed'] and len(optics['probes'])==27 and len(optics['ear_pin_radial_gaps_mm'])==6
    assert all(not e['obstructions_mm3'] for e in optics['probes'].values())
    assert len(optics['rear_allowance_mm'])==6 and set(optics['rear_allowance_mm'].values())=={.25}
    assert all(sha(E/f)==v for f,v in optics['sha256'].items())
    approach=access['head_entry']
    assert approach['travel_mm']==45 and approach['approach']=='+X' and not approach['interference']
    assert set(approach['plates'])==HEAD_CARRIERS
    assert set(approach['modules'])=={'XIAO','OLED_R','OLED_L','ToF_R','ToF_F','ToF_L'}
    assert access['head_screws'].keys()==HEAD_SCREWS
    assert all(not v['interference'] and v['approach']=='+X' and v['engagement_mm']==6.4
               for v in access['head_screws'].values())
    assert access['snapshot']==sha(E/'frame.json') and access['taps_sha256']==sha(E/'frame-tap.json')
    for doc in ['native/full-build','native/cross-check','native/spring-sweep','frame-pcb-gap','frame-audit','disc-check-j/report','tap-access-leg']:
        for n,h in r(doc)['sha256'].items():
            p=next(p for p in [D/n,E/n,D/'source'/n] if p.is_file())
            if doc=='native/full-build' and n=='poses.json':p=E/'native'/n
            assert sha(p)==h,(doc,p)
    frame=r('frame-audit')
    assert frame['direct_taps']==22 and frame['inserts']==24
    assert frame['count']==nframe and not (frame['issues'] or frame['split'] or frame['hits'])
    assert all(t['min_gap_mm']>0 and not t['missed_flank_probes'] and not t['penetration_mm2'] for t in r('tooth').values())
    sites=r('disc-check-j/report')['sites']
    assert len(sites)==8 and all(x['cover_gap_mm']>=.3499 and max(x['gauge_error_mm3'].values())<.001 for x in sites)
    for k in ['leg','frame']:
        m=r(k+'-meta')
        native_parts=r(k+'-pilot-inspect')
        assert all(v['closed'] and v['volume_mm3']>0 for v in native_parts['bodies'])
        assert {x['name']for x in native_parts['bodies']}=={n for n,v in m.items()if v['category']=='print'}
    assert r('native/poses')==r('poses')
    assert native['motion_samples']['LevelWalk']==97 and len(native['motion_samples'])==22
    from pcb_outline import verify
    verify(True)
    trim=r('gait-report')['footAdvance_mm']
    assert trim==dict.fromkeys(['left','right','turnleft','turnright','levelWalk'],7.1)
    for n in ['poses','qFR','routines','torque-paths']:
        v=r(n); base=r(n,H)
        if n!='torque-paths':del v['levelWalk']
        assert v.keys()==base.keys()
        assert {k for k in v if v[k]!=base[k]}==set(v).intersection(trim),n
        if n in ('routines','torque-paths'):
            for k in set(v).intersection(trim):
                before,after=base[k],v[k]
                if n=='routines':before,after=before['frames'],after['frames']
                for a,b in zip(before,after,strict=True):
                    for key in ['shift','rotation','contacts']:assert a[key]==b[key],(k,key)
    a=r('audit-all')
    prior=r('audit-all',H)
    def pairs(q):return {tuple(sorted(k.split(' / '))):v[0]for k,v in q['intersections'].items()}
    assert not a['split'] and pairs(a).keys()==pairs(prior).keys()
    assert max(pairs(a).values())<.01 and len(a['poses'])==len(prior['poses'])
    now=r('loads-validation')
    assert now['modes']==34 and now['invalid']==now['edgeInvalid']==0
    w=r('loads')
    head_g=check_frame_mass(w)
    assert abs(sum(w['grams'].values())-w['kg']*1000)<.0001
    increase=1000*(w['kg']-r('loads',H)['kg'])
    data=csvdata(E/'torque.csv')
    assert len(data)==35 and len(set(len(s) for s in data))==1
    assert {s[0] for s in data[1:]}==set(w['modes'])
    assert abs(min(float(x[-1]) for x in data[1:] if x[-1])-now['minExtreme110MarginNm'])<.000001
    lvl=w['modes']['levelWalk']
    assert lvl['count']==97 and not (lvl['dynamic'] or lvl['fixture'] or lvl['invalid'] or lvl['edge']['invalid'])
    assert lvl['edge']['extreme110']<w['target'] and lvl['edge']['minSupport']>0
    dense=r('straight-check')
    assert dense['samples']==769 and dense['contactSets']==777 and abs(w['kg']-dense['kg'])<1.e-8
    assert dense['minEdgeSupportMm']>0 and min(dense['minMarginsNm'])>0
    assert all(sha(E/n)==v for n,v in dense['source'].items())
    verified=r('mass-torque-j')
    assert now['kg']==verified['kg']==w['kg']
    for k in ('inputs','results','geometry'):
        assert all(sha(D/n)==h for n,h in verified[k].items())
    if '--viewer' in sys.argv:
        qa=r('qa',D/'viewer')
        assert qa['sha256']==sha(D/'Robot.html')
        assert len(qa['motions'])==34 and all(sha(E/n)==h for n,h in qa['sources'].items())
        assert qa['assemblyKg']==now['kg'] and qa['solids']==ntotal
        for surface in ['gaitControls','mobileGaits']:
            original=qa[surface]['walk']
            level=qa[surface]['levelWalk']
            assert level['selected'] and level['period']==original['period']=='52 mm / 4.0 s'
            body=level['body']
            assert body['roll']==body['pitch']==body['yaw']==[0,0] and body['height']==[168,168]
            assert body['lateral']==[0,0] and max(original['body']['lateral'])>16.9
            assert max(abs(x-3.5) for x in body['trackingX'])<1.e-5
            assert min(original['body']['roll']) < -5 and max(original['body']['roll']) > 5
        assert qa['assembly']==qa['mobileAssembly'] and qa['assembly']['steps']==31
        assert qa['assembly']['inserts']==40 and qa['assembly']['totalTaps']==190
        for tag in ['playback','mobilePlayback']:
            state=qa[tag]
            assert state['started'] and state['repeat'] and not state['traces'] and state['mode']=='walk' and state['advancedMm']>0
        assert len(qa['reactionMarginsNm'])==19 and 'levelWalk' in qa['reactionMarginsNm']
        for k,values in qa['reactionMarginsNm'].items():
            edge=w['modes'][k]['edge']
            assert all(abs(x-w['target']+edge[m])<.000051 for x,m in zip(values,('extreme','extreme105','extreme110'),strict=True))
        for doc in [D.parent/'README.md',D/'PROJECT.md',D/'HEAD.md',D/'ASSEMBLY.md',D/'TORQUE.md',D/'Spring-Check.md',D/'viewer/README.md']:
            for link in re.findall(r'\]\(([^)]+)\)',doc.read_text(encoding='utf-8-sig')):
                if '://'not in link:assert (doc.parent/link.split('#')[0]).exists(),(doc,link)
    results=dict(kg=w['kg'],head_stage_24_g=head_g,increase_from_H_g=increase,solid_count=native['bodies'],poses=cross['keyframes_inc_neutral'],
      frame_pairs=frame['pairs'],spring_intervals=sweep['leg_intervals'],leg_poses=len(a['poses']),leg_pairs=a['pairs'],
      unchanged_contact_pairs=len(pairs(a)),max_contact_volume_mm3=max(pairs(a).values()),
      new_overlap_pairs=0,min_ground_margin_Nm={k:v for k,v in now.items()if k.startswith('minExtreme')},
      native_joint_paths=list(r('native/poses')),foot_advance_mm=trim,added_paths=['levelWalk'],levelWalk=dict(minTransitionSupportMm=dense['minEdgeSupportMm'],legPlacements=clear['station_placements'],support_mm=lvl['edge']['minSupport'],extremeMarginNm=w['target']-lvl['edge']['extreme'],extreme110MarginNm=w['target']-lvl['edge']['extreme110']),files={n:sha(D/n)for n in ['Robot.html','PCB-168x90.dxf','PCB-168x90.svg','HEAD.md','Head-Mount.svg','Head-Fit.svg','evidence/head-clearance.json','BOM.csv','Taps.csv','Taps.html','TORQUE.md','ASSEMBLY.md','leg-pilot.sc','frame-pilot.sc','PA4-L-MG125-J.sc','PA4-L-MG125-J.step']})
    save('checked-j',results)
    print('J CAD, assembly, torque and motion checks passed',w['kg'],increase)
if __name__=='__main__':
    hardware()
    if '--hardware' not in sys.argv:checks()
