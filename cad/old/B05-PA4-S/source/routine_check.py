"""Ground, foot tracking and drive limits for the sampled HTML routines.

Run python -B source/routine_check.py from cad/B05-PA4-S. The viewer's contact
XY is the axis of the foot, not the edge of its faceted cylindrical tread.
Frame numbers are zero based. Units are millimetres and degrees.
"""
import hashlib
import json
import mmap
import os
for key in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np
from leg import Machine
from kin import D, LIMITS, fk

from delivery import stations
E = D/'evidence'

FLOOR = -125.
SOLE_CENTER = np.array([0., -96.1, -112.])
TOL = dict(penetration_mm=.0001, contact_gap_mm=.03,
           tracking_mm=.001, angle_deg=.00001)


def sha(path):
    with path.open('rb') as fp:
        return hashlib.file_digest(fp, 'sha256').hexdigest()


def vertices(path):
    """Read one SolidCraft position array at a time, excluding face data."""
    with path.open('rb') as fp, mmap.mmap(fp.fileno(), 0, access=mmap.ACCESS_READ) as mm:
        start = mm.find(b'"bodies":[')
        assert start >= 0
        key = b'"positions":[['
        while (p := mm.find(key, start)) >= 0:
            a = mm.rfind(b'"name":"', start, p)
            end = mm.find(b']]', p)
            assert a >= 0 and end > p
            name = mm[a+8:mm.find(b'"', a+8)].decode()
            v = np.fromstring(mm[p+len(key):end].replace(b'],[', b','), sep=',').reshape(-1, 3)
            assert np.isfinite(v).all()
            yield name, v
            start = end + 2


def matrices(frames, labels):
    body = np.array([f['rotation'] for f in frames], float)
    shift = np.array([f['shift'] for f in frames], float)
    assert np.isfinite(shift).all() and shift.shape == (len(frames), 3)
    assert body.shape == (len(frames), 3, 3)
    assert np.max(abs(body @ body.transpose(0, 2, 1) - np.eye(3))) < 2e-5
    assert np.min(np.linalg.det(body)) > 0
    out = {'body': (body, shift)}
    for key, (o, s) in stations.items():
        seq = []
        for f, label in zip(frames, labels):
            try:
                seq.append(fk(f['q'][key]))
            except (ValueError, AssertionError) as err:
                raise ValueError((label, key, f['q'][key])) from err
        for g in seq[0]:
            v = np.array([m[g] for m in seq])
            cols = body @ (s[None, :, None] * v[:, :, :3])
            base = np.einsum('nij,nj->ni', body, o + s*v[:, :, 3]) + shift
            out[key, g] = cols, base
    return out


def lowest(axis, v):
    """Exact linear support on tessellated solids, in bounded-memory blocks."""
    value = np.full(len(axis), np.inf)
    point = np.zeros(len(axis), dtype=int)
    for b in range(0, len(axis), 384):
        sl = slice(b, b + 384)
        for a in range(0, len(v), 4096):
            z = axis[sl] @ v[a:a+4096].T
            ii = z.argmin(axis=1)
            zz = z[np.arange(len(ii)), ii]
            take = zz < value[sl]
            value[sl][take] = zz[take]
            point[sl][take] = a + ii[take]
    return value, point


def scan(transforms):
    module = Machine().blanks().meta
    n = len(transforms['body'][0])
    stat, rigid, soles = {}, {}, {}
    for src in ('unit', 'frame'):
        file = D/(src + '.json')
        names = json.loads((E/file.name).read_text('utf8'))
        seen = set()
        best = np.full(n, np.inf)
        who = np.full(n, '', dtype=object)
        for name, v in vertices(file):
            assert name not in seen and name in names
            seen.add(name)
            lo, hi = v.min(0), v.max(0)
            center, half = (lo + hi)*.5, (hi - lo)*.5
            for leg in (stations if src == 'unit' else ['']):
                r, t = transforms[(leg, module[name]['group']) if leg else 'body']
                axis = r[:, 2]
                if name == 'P19_Sole':
                    z, index = lowest(axis, v)
                    origin = r @ SOLE_CENTER + t
                    # Track the same local material point in both poses, then
                    # average both endpoint estimates as the contact edge rolls.
                    dr = np.diff(r[:, :2, :], axis=0)
                    local = .5 * (v[index[:-1]] + v[index[1:]])
                    d = np.einsum('nij,nj->ni', dr, local) + np.diff(t[:, :2], axis=0)
                    soles[leg] = origin, z + t[:, 2] - FLOOR, d
                    continue
                # Cull only if the entire oriented box clears the known minimum.
                bound = axis @ center - np.abs(axis) @ half + t[:, 2] - FLOOR
                idx = np.where(bound <= best + 1.e-6)[0]
                if not len(idx):
                    continue
                z = lowest(axis[idx], v)[0] + t[idx, 2] - FLOOR
                take = z < best[idx]
                best[idx[take]] = z[take]
                who[idx[take]] = (leg + '_' if leg else '') + name
        assert seen == set(names) and np.isfinite(best).all()
        if src == 'unit':
            assert seen == set(module) and set(soles) == set(stations)
        stat[src] = dict(bodies=len(seen), sha256=sha(file))
        rigid[src] = best, who
    return stat, rigid, soles


def sequence(seq, start, rigid, soles):
    n = len(seq)
    sl = slice(start, start+n)
    out = dict(samples=n, support_count_min=min(len(f['contacts']) for f in seq),
               support_count_max=max(len(f['contacts']) for f in seq), legs={})
    for tag, (dist, who) in rigid.items():
        i = int(dist[sl].argmin())
        out[tag+'_rigid_min'] = dict(clearance_mm=float(dist[sl][i]), body=who[sl][i], frame=i)
    limits = np.asarray(LIMITS)
    for key, (origin, high, d) in soles.items():
        q = np.array([f['q'][key] for f in seq], float)
        assert np.isfinite(q).all() and q.shape == (n, 3)
        margin = np.minimum(q-limits[:, 0], limits[:, 1]-q)
        i, axis = map(int, np.unravel_index(margin.argmin(), q.shape))
        planted = np.array([key in f['contacts'] for f in seq])
        pairs = planted[:-1] & planted[1:]
        target = np.array([np.array(f['feet'][key])+f['shift'] for f in seq])
        assert np.isfinite(target).all() and target.shape == (n, 3)
        tracking = origin[sl,:2]
        if 'reference_mm' in seq[0]:
            # Cylindrical contact rolls. Its centre moves by r*phi as the leg pitches.
            from kin import solution
            phi=np.radians([solution(row)[1] for row in q])
            tracking=tracking.copy()
            tracking[:,0]-=13*phi
            roll=np.radians(q[:,0])
            tracking[:,1]+=stations[key][1][1]*(np.where(roll>=0,7.,-6.4)*(1-np.cos(roll))+13*np.sin(roll))
            commanded=np.array([np.array(f['reference_mm'][key][:2])+f['shift'][:2] for f in seq])
            assert np.max(abs(tracking-commanded))<1.e-5
        step = np.linalg.norm(np.diff(tracking, axis=0), axis=1)
        step[~pairs] = 0
        drift = np.zeros(n)
        for j in range(n):
            if j == 0 or not pairs[j-1]:
                anchor = tracking[j]
            drift[j] = np.linalg.norm(tracking[j]-anchor)
        material = np.linalg.norm(d[start:start+n-1][pairs], axis=1)
        gap = high[sl]
        contact = gap[planted]
        out['legs'][key] = dict(
            q_range_deg=np.column_stack((q.min(0), q.max(0))).tolist(),
            limit_margin_deg=float(margin[i, axis]), limit_axis='RHK'[axis], limit_frame=i,
            planted_samples=int(planted.sum()), continuous_support_pairs=int(pairs.sum()),
            min_z_above_ground_mm=float(gap.min()), min_frame=int(gap.argmin()),
            planted_gap_mm=[float(contact.min()), float(contact.max())] if len(contact) else None,
            peak_swing_mm=float(gap[~planted].max(initial=0)),
            ideal_z_error_mm=float(np.max(abs(target[planted, 2]-FLOOR), initial=0)),
            nominal_xy_error_mm=float(np.linalg.norm(target[:, :2]-origin[sl, :2], axis=1).max()),
            planted_center_step_max_mm=float(step.max(initial=0)),
            planted_center_step_end_frame=int(step.argmax()+1) if step.any() else None,
            planted_center_drift_max_mm=float(drift.max()),
            tread_motion_step_max_mm=float(material.max(initial=0)),
            tread_motion_sum_mm=float(material.sum()),
            sole_gap_by_frame_mm=np.round(gap, 6).tolist())
    feet = list(out['legs'].values())
    out['sole_min_mm'] = min(x['min_z_above_ground_mm'] for x in feet)
    out['min_clearance_mm'] = min(out['sole_min_mm'], out['unit_rigid_min']['clearance_mm'],
                                  out['frame_rigid_min']['clearance_mm'])
    out['max_contact_gap_mm'] = max(x['planted_gap_mm'][1] for x in feet if x['planted_gap_mm'])
    out['max_planted_center_step_mm'] = max(x['planted_center_step_max_mm'] for x in feet)
    out['limit_margin_deg'] = min(x['limit_margin_deg'] for x in feet)
    out['ground_clear'] = out['min_clearance_mm'] >= -TOL['penetration_mm']
    out['contact_ok'] = (out['max_contact_gap_mm'] <= TOL['contact_gap_mm']
                         and all(max(x['ideal_z_error_mm'], x['nominal_xy_error_mm'],
                                     x['planted_center_step_max_mm'], x['planted_center_drift_max_mm'])
                                 <= TOL['tracking_mm'] for x in feet))
    out['limits_ok'] = out['limit_margin_deg'] >= -TOL['angle_deg']
    out['clear'] = out['ground_clear'] and out['contact_ok'] and out['limits_ok']
    return out


def audit(data):
    frames, labels, starts = [], [], {}
    for mode, routine in data.items():
        starts[mode] = len(frames)
        assert routine['frames']
        for i, f in enumerate(routine['frames']):
            assert set(f['feet']) == set(f['q']) == set(stations), (mode, i)
            assert 3 <= len(f['contacts']) == len(set(f['contacts'])) <= 4, (mode, i)
            assert set(f['contacts']) <= set(stations), (mode, i)
            frames.append(f)
            labels.append((mode, i))
    stat, rigid, soles = scan(matrices(frames, labels))
    results = {}
    for mode, routine in data.items():
        r = sequence(routine['frames'], starts[mode], rigid, soles)
        results[mode] = r
        print(mode, r['samples'], r['clear'],
              'sole, max gap, step, margin, leg, body:',
              *(round(v, 7) for v in (r['sole_min_mm'], r['max_contact_gap_mm'],
                r['max_planted_center_step_mm'], r['limit_margin_deg'],
                r['unit_rigid_min']['clearance_mm'], r['frame_rigid_min']['clearance_mm'])),
              flush=True)
    return dict(ground_z_mm=FLOOR, meshes=stat, sample_count=len(frames),
                body_count=4*stat['unit']['bodies']+stat['frame']['bodies'],
                clear=all(r['clear'] for r in results.values()), tolerances=TOL,
                drive_limits_RHK_deg=LIMITS,
                scope='Sampled world-space ground clearance of all exported mesh bodies, '
                      'continuous support centre XY tracking and commanded angle limits. '
                      'Frame indices are zero based. No inter-part or between-frame test.',
                tread_definition='Estimated tangential travel demand of material at the '
                      'lowest tread vertices, averaged over each supported frame pair. '
                      'Sum is path length. Actual slip depends on compliance and friction.',
                sequence=results)


if __name__ == '__main__':
    src = E/'routines.json'
    digest = sha(src)
    report = audit(json.loads(src.read_text('utf8')))
    assert digest == sha(src), 'Motion input changed during test. Run again.'
    report['motion_sha256'] = digest
    (E/'routine-check.json').write_text(json.dumps(report, indent=1, allow_nan=False,
                                                   ensure_ascii=False), 'utf8')
    if not report['clear']:
        raise SystemExit('See evidence/routine-check.json for failed checks.')
