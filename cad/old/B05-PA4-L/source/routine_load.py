"""Quasistatic check of all sampled motions. Run python -B source/routine_load.py.

The assembly's mass model comes from torque.py, with the same local coordinates,
motor derivatives, vertical-only equilibrium and 1 mm support-height tolerance.
Input positions omit the common body translation. Output indices start at zero.
No commands are sent to hardware.
"""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
import json,math,mmap
from collections import Counter
from pathlib import Path
import numpy as np
from kin import rot
import torque as t

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'evidence'
AXES=['R','H','K']
FLOOR_LIMIT=1.

def mass_model():
    """Reuse verified solid centres. Read only the sole mesh for actual contacts."""
    stats=t.read(E/'torque.json')
    if stats['geometry']!=ROOT.name or not all(
            t.digest(ROOT/(s+'.json'))==stats['snapshots_sha256'][s] for s in ('unit','frame')):
        raise ValueError('Geometry changed. Recalculate source/torque.py before this check.')
    rows=stats['parts_per_unit_or_frame']
    for r in rows:r['center_mm']=np.array(r['center_mm'],float)
    model=t.scaled(rows,stats['profiles']['base']['print_and_electric_scale'])
    assert abs(model[0]-stats['profiles']['base']['kg'])<1e-8
    with (ROOT/'unit.json').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
        begin=m.find(b'{"name":"P19_Sole","material":')
        assert begin>=0,'Missing P19_Sole'
        end=m.find(b'{"name":"',begin+1)
        part=json.JSONDecoder().raw_decode(m[begin:end if end>0 else len(m)].decode('utf8'))[0]
        assert part['closed'] and part['name']=='P19_Sole'
        sole=np.unique(np.array(part['positions'],float),axis=0)
    return model,sole

def reference(frame):
    """Undo world yaw simultaneously on the feet and the body.

    The third row of R contains the vertical expressed in body coordinates.
    A common rotation about world Z leaves gravity, torques, CoP distances and
    vertical equilibrium invariant. Deriving pitch and roll from that row also
    works if the source used another order of Euler rotations.
    """
    r=np.asarray(frame.get('rotation',
         rot(frame.get('pitch_deg',0))@rot(frame.get('roll_deg',0),True)),float)
    assert r.shape==(3,3) and np.max(np.abs(r@r.T-np.eye(3)))<2e-5 and np.linalg.det(r)>0
    pitch=math.degrees(math.atan2(-r[2,0],math.hypot(*r[2,1:])))
    roll=math.degrees(math.atan2(r[2,1],r[2,2]))
    plain=rot(pitch)@rot(roll,True)
    unyaw=plain@r.T
    assert np.max(np.abs(unyaw[2]-[0.,0.,1.]))<3e-5
    assert set(frame['q'])==set(t.KEYS)==set(frame['feet'])
    feet={leg:unyaw@np.asarray(xyz,float) for leg,xyz in frame['feet'].items()}
    assert all(np.all(np.isfinite(xyz)) and len(xyz)==3 for xyz in feet.values())
    local=dict(q=frame['q'],contacts=list(frame['contacts']),feet=feet,
               roll_deg=roll,pitch_deg=pitch)
    return local,unyaw

def compact(value,rigid):
    gap=value['mesh_spread_mm' if rigid else 'ideal_spread_mm']
    flat=gap is not None and gap<=FLOOR_LIMIT
    balanced=bool(value['balanced'])
    valid=balanced and flat
    issue=None if valid else ('no-contacts' if not value['contacts'] else
                'floor-mismatch' if not flat else 'no-equilibrium')
    p=float(value['peak_Nm']) if valid else None
    margin=value['support_margin_mm']
    return dict(valid=valid,balanced=balanced,issue=issue,spread_mm=gap,
                margin_mm=margin,support_interior=bool(valid and margin is not None and margin>1e-5),
                peak_Nm=p,peak_leg=value['critical_leg'] if valid else None,
                peak_axis=AXES[value['critical_axis']] if valid else None,
                over_stall=p>=t.STALL if valid else None,ratio=p/t.STALL if valid else None,
                torque_Nm=value['torque_Nm'] if valid else None,
                forces_N=value['forces_N'] if valid else None)

def solve(model,sole,frame):
    local,unyaw=reference(frame)
    main=t.pose(model,sole,local,False)
    mesh=t.pose(model,sole,local,True)
    assert np.max(abs(mesh['cg_mm']-main['cg_mm']))<1e-9
    assert np.max(abs(mesh['gravity_Nm']-main['gravity_Nm']))<1e-9
    matrix=np.asarray(frame.get('rotation',rot(local['pitch_deg'])@rot(local['roll_deg'],True)))
    center=unyaw.T@main['cg_mm']
    assert abs(center[2]-main['cg_mm'][2])<.01
    assert np.max(abs(matrix.T@center-(rot(local['pitch_deg'])@rot(local['roll_deg'],True)).T@main['cg_mm']))<.01
    return dict(contacts=local['contacts'],cg_mm=center,nominal=compact(main,False),
                rigid=compact(mesh,True),gravity_Nm=main['gravity_Nm'],
                max_contact_offset_xy_mm=main['max_sole_xy_difference_mm'],
                moment_check=max(main['roll_moment_residual'],mesh['roll_moment_residual']))

def summary(frames,mode):
    rows=[v[mode] for v in frames]
    good=[i for i,v in enumerate(rows) if v['valid']]
    bad=[i for i,v in enumerate(rows) if not v['valid']]
    stalled=[i for i in good if rows[i]['over_stall']]
    margins=[i for i,v in enumerate(rows) if v['margin_mm'] is not None]
    idx=max(good,key=lambda i:rows[i]['peak_Nm'],default=None)
    m=min(margins,key=lambda i:rows[i]['margin_mm'],default=None)
    worst=rows[idx] if idx is not None else {}
    return dict(count=len(rows),valid_count=len(good),balanced_count=sum(v['balanced'] for v in rows),
                positive_margin_count=sum(v['support_interior'] for v in rows),
                no_equilibrium_frames=[i for i,v in enumerate(rows) if not v['balanced']],
                floor_mismatch_frames=[i for i,v in enumerate(rows)
                    if v['spread_mm'] is not None and v['spread_mm']>FLOOR_LIMIT],
                invalid_frames=bad,over_stall_count=len(stalled),over_stall_frames=stalled,
                min_margin_mm=rows[m]['margin_mm'] if m is not None else None,min_margin_frame=m,
                max_spread_mm=max((v['spread_mm'] for v in rows if v['spread_mm'] is not None),default=None),
                peak_frame=idx,peak_Nm=worst.get('peak_Nm'),peak_leg=worst.get('peak_leg'),
                peak_axis=worst.get('peak_axis'),peak_ratio=worst.get('ratio'),
                max_axis_abs_Nm=np.max([np.abs(rows[i]['torque_Nm']) for i in good],axis=(0,1)) if good else None)

def main():
    model,sole=mass_model()
    inputs=E/'routines.json'
    report=dict(version=1,geometry=ROOT.name,kg=model[0],stall_Nm=t.STALL,stall_voltage_V=6.,
                leg_order=t.KEYS,axis_order=AXES,frame_index_origin=0,
                height_tolerance_mm=FLOOR_LIMIT,sha256={f:t.digest(E/f) for f in ('routines.json','torque.json')},
                friction_model='Vertical reactions only. Gravity and point contacts, static snapshots.',
                contacts='nominal: supplied, rigid: lowest mesh vertices. Common translation omitted.',
                validity='valid requires nonnegative force equilibrium and height fit. No prediction of dynamic balance, continuous rating or field safety.',
                routines={})
    for name,item in t.read(inputs).items():
        if not isinstance(item,dict) or 'frames' not in item:continue
        assert item['frames'],name
        frames=[]
        for i,frame in enumerate(item['frames']):
            try:frames.append(solve(model,sole,frame))
            except Exception as e:raise ValueError(f'{name} frame {i}: {e}') from e
        stats={m:summary(frames,m) for m in ('nominal','rigid')}
        report['routines'][name]=dict(**stats,frames=frames,
            support_counts=dict(Counter(len(f['contacts']) for f in frames)),
            max_contact_offset_xy_mm=max(f['max_contact_offset_xy_mm'] for f in frames),
            max_roll_residual=max(f['moment_check'] for f in frames))
        print(name,len(frames),*[dict(peak=round(a['peak_Nm'],4) if a['peak_Nm'] else None,
              at=(a['peak_leg'],a['peak_axis'],a['peak_frame']),over=a['over_stall_count'],
              invalid=len(a['invalid_frames']),gap=round(a['min_margin_mm'],3) if a['min_margin_mm'] is not None else None)
              for a in stats.values()],flush=True)
    assert report['routines']
    assert report['sha256']['routines.json']==t.digest(inputs),'Input changed mid-run'
    out=E/'routine-load.json'
    out.write_text(json.dumps(report,default=t.serialize,allow_nan=False,separators=(',',':')),'utf8')
    loaded=t.read(out)
    assert sum(len(r['frames']) for r in loaded['routines'].values())==sum(
        v['nominal']['count'] for v in report['routines'].values())
    print('OK',len(report['routines']),out.stat().st_size,flush=True)

if __name__=='__main__':main()
