"""Read-only consistency and scope checks for the G CAD and offline review pages."""
from pathlib import Path
import hashlib,sys,json,re
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/'viewer'))
from assemble import get,arrangement,js
E=D/'evidence'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verify(items):
    for path,digest in items.items():
        f=next(root/path for root in (D,E,D/'source') if (root/path).is_file())
        assert sha(f)==digest,f
for f in ['native/full-build','frame-audit','native/cross-check','inboard']:
    verify(get(E/(f+'.json'))['sha256'])
verify(get(E/'link-loads.json')['source'])
verify(get(E/'mass-method.json')['geometry'])
v=D/'viewer'
key=[sha(E/f) for f in ('leg.json','leg-meta.json','frame.json','frame-meta.json')]
expected=hashlib.sha256(js(key+[sha(v/'pack.py'),sha(v/'mobile.py'),arrangement()]).encode()).hexdigest()
pack=get(v/'.cache/geometry.json')
assert expected==pack['key']
qa=get(v/'qa.json')
assert qa['sha256']==sha(D/'Robot.html')
assert qa['mobileUnderbody']==qa['underbody']
assert qa['playback']['mode']=='walk' and qa['playback']['repeat'] and not qa['playback']['traces']
for viewport in (390,1150):
    gl=get(v/('webgl-%d.json'%viewport))
    assert not gl['errors'] and gl['sha256']==qa['sha256']
    assert set(gl['samples'])=={'underbody','splice','motorMounts'}
    for key,row in gl['samples'].items():
        assert row['ok'] and not row['overflow'] and row['count']==qa['underbody'][key]['caption']
assert len(qa['motions'])==33 and len(qa['sections'])==15
assert qa['solids']==1114==len(get(E/'native/full-native.json'))
assert len(get(E/'audit-all.json')['poses'])==231
audit=get(E/'audit-all.json')
kinds=get(E/'leg-meta.json')
assert len(audit['intersections'])==15 and not audit['split']
assert not [p for p in audit['intersections'] if any(kinds[n]['category']=='print' for n in p.split(' / '))]
for part in ('leg','frame'):
    geo=get(E/(part+'-inspect.json'))
    assert all(body['closed'] for body in geo['bodies'])
    assert not any(f.get('error') or f.get('warning') for f in geo['timeline'])
for p in list(D.glob('*.md'))+[v/'README.md']:
    for a in re.findall(r'\]\((.*?)\)',p.read_text('utf8')):
        if not a.startswith('http'):assert (p.parent/a.split('#')[0]).exists(),(p,a)
tooth=get(E/'tooth.json')
assert [tooth[k]['signed_motor_per_output']for k in 'RHK']==[-3.,3.6,-2.4]
assert all(item['missed_flank_probes']==0 and item['penetration_mm2']==0 for item in tooth.values())
strength=get(E/'leg-match.json')
assert all(strength['same_files'].values()) and all(k['identical_sampled_vertices'] for k in strength['parts'].values())
leg=get(E/'leg-inspect.json')
frame=get(E/'frame-inspect.json')
f={t['name']:t['center_of_mass']for t in frame['bodies']}
for i,y in enumerate((-15,15,-17.5,17.5),1):assert abs(f['Spacer_PCBPower'+str(i)][1]-y)<.001
j=get(E/'native/full-build.json')
assert j['step_breps']==j['step_closed_shells']==1114
assert get(E/'native/cross-check.json')['overlapping_pairs']==0
assert not get(E/'native/spring-sweep.json')['findings']
assert not get(E/'frame-audit.json')['hits']
comparison=get(E/'compare.json')[-1]
assert abs(comparison['case_gap']-15.)<1e-6 and abs(comparison['deltaZ'])<1e-7
measures=get(E/'native/motor-alignment.json')
assert measures['source']==sha(E/'native/full-native.json') and not measures['frame_unchanged']
assert set(measures['stations'])=={'FR','FL','RR','RL'}
for leg in measures['stations'].values():
    assert max(leg['delta_mm'].values())<.00001 and abs(leg['pillar_side_gap_mm']-.95)<.00001
assert all(abs(measures['module_mm'][t]-tooth[t]['module_mm'])<.000001 for t in 'RHK')
assert set(get(E/'command-diff.json')['recheck'])=={'P01_Dock','P02_Cradle'}|{f'N_{k}Ear{i}'for k in 'HK'for i in range(1,5)}
layouts=get(E/'layout-qa.json')
assert {a['width'] for a in layouts}=={390,1420} and not any(a['errors'] for a in layouts)
assert get(E/'force-qa.json')['reset']
assert abs(get(E/'loads.json')['kg']-get(E/'loads-validation.json')['kg'])<.000001
prior=D.parent/'old/PA4-L-MG125-F'/'evidence'
mass=get(E/'mass-method.json')
oldkg=get(prior/'loads-validation.json')['kg']
assert abs((get(E/'loads-validation.json')['kg']-oldkg)*1000-mass['total_added_g'])<.001
assert 0 < mass['total_added_g'] <= 25.
assert all(sha(prior/name)==h for name,h in mass['baseline'].items())
for path in ('poses.json','torque-paths.json','routines.json','leg-fasteners.json','frame-fasteners.json'):
    assert get(prior/path)==get(E/path),path
assert len(get(E/'frame-access.json')['bottom_hardware'])==44
assert len(get(E/'frame-access.json')['splice_nuts'])==8
verify(get(E/'native/spring-sweep.json')['sha256'])
assert get(E/'native/cross-check.json')['keyframes_inc_neutral']==2038==get(E/'inboard.json')['frames']
w=get(E/'window-rays.json')
assert w['count']==len(w['samples'])==72 and w['thickness_mm']==1.2
assert all(x['F']==[] and len(x['G'])==2 and abs(x['G'][1]-x['G'][0]-1.2)<1.e-6 for x in w['samples'])
sec=get(E/'mount-sections.json')
assert sec['column_area_ratio']>1.47
assert abs(sec['G']['splice_thickness_mm']-3.4)<1.e-6
assert len(sec['G']['ear_wall_minimums_mm'])==8 and min(sec['G']['ear_wall_minimums_mm'].values())>.80
nuts=get(E/'nut-loading.json')
assert len(nuts)==42 and max(x['overlap']for x in nuts)<.001
assert all(s['bays']==36 and not any(s['uncovered_mm2_at_z'].values()) for s in get(E/'frame-access.json')['skin'].values())
assert get(E/'frame-audit.json')['battery_removal']['aperture_gap_mm']>=1.09
assert get(E/'frame-delta.json')['sources']=={'F':sha(prior/'frame-inspect.json'),'G':sha(E/'frame-inspect.json')}
assert abs(mass['delta_by_unit']['frame']-get(E/'frame-delta.json')['total_added_g'])<.001
for f in ['robust-m','force-m']:
 assert abs(get(E/(f+'.json'))['kg']-get(E/'loads-validation.json')['kg'])<1.e-6
assert len(get(E/'native/replay-g.json')['redo'])==12
assert get(E/'audit-all.json')['resumed_after']==-1
forbidden=('.stl','.amf','.3mf','.gcode','.gx','.gco','.bgcode','.obj','.gcode.gz')
assert not [p for p in D.rglob('*') if p.name.lower().endswith(forbidden)]
print('Verified CAD, HTML, measured data, internal links and scope.')
