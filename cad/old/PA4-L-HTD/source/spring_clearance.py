"""Read-only PA4-L-HTD spring packaging study. Run with the same dependencies as check.py.

Writes evidence/spring-clearance.json. The shapes below are analytical probes.
They are not parts in the SolidCraft design, STEP, print files, or BOM.
"""
from collections import defaultdict
import json
from math import atan2, cos, degrees, radians, sin
from pathlib import Path

import numpy as np
from manifold3d import Manifold

from check import D, OUT, digest, fk, make, read, snapshot


SOURCE = {
    'leg': OUT / 'mesh.json', 'unit': OUT / 'unit.json', 'meta': OUT / 'meta.json',
    'assembly': OUT / 'full-native.json', 'frame': D.parent / 'B05-PA4-L' / 'frame.json',
    'rear': OUT / 'rear.json',
}
OUTPUT = OUT / 'spring-clearance.json'
Q = list(range(-6, 7))
STATIONS = {'FR': [124, -18, 0], 'FL': [124, 18, 0],
            'RR': [-124, -18, 0], 'RL': [-124, 18, 0]}
A = [36, -26, 37]
B0 = [36, -26, -4]
UPPER = [[29, -33, 37], [43, -16, 42]]
LOWER = [[29, -36.5, -9.5], [43, -20.25, -4]]
OD, ID, GUIDE = 10.8, 8.4, 5
RATE, PRELOAD = 79000 * 1.2**4 / (8 * 9.6**3 * 24), 32
SEGMENTS = 64
SEARCH = 10.
# All tested shapes stay inside the broadphase box with at least a 2 mm margin.
QUERY = np.array([[27., -40., -16.], [45., -14., 46.]])
# Clipping a large mesh beyond the search radius keeps all measured gaps intact.
WINDOW = np.array([[18., -49., -25.], [54., -5., 53.]])


def cuboid(bounds):
    a, b = np.array(bounds)
    return Manifold.cube(tuple(b-a)).translate(tuple(a))


def cylinder(h, d, point):
    return Manifold.cylinder(h, d/2, quality=SEGMENTS).translate(tuple(point))


def pair(a, b):
    gap = a.min_gap(b, SEARCH)
    volume = 0.
    if gap < 1.e-7:
        overlap = a ^ b
        assert overlap.status().name == 'NoError'
        volume = abs(overlap.volume())
    return [float(gap), float(volume)]


def probes(q):
    """Use exact end centres and a circular annulus as a bound on coil material."""
    hip = fk([q, 0, 0])['Hip']
    B = hip @ np.r_[B0, 1.]
    v = A - B
    L = float(np.linalg.norm(v))
    angle = degrees(atan2(-v[1], v[2]))
    rot = (angle, 0., 0.)
    outer = cylinder(L, OD, [0, 0, 0]).rotate(rot).translate(tuple(B))
    inner = cylinder(L + 2., ID, [0, 0, -1]).rotate(rot).translate(tuple(B))
    ring = outer - inner
    top = cuboid(UPPER)
    base = cuboid(LOWER)
    bottom = base.transform(hip)
    pin = cylinder(49, GUIDE, [36, -26, -12])
    # Test a possible relief in the lower tab. The uncut tab is also tested.
    slot = Manifold.batch_hull([cylinder(9, 6.3, [36, y, -11]) for y in (-27.3, -25.)])
    slotted = (base - slot).transform(hip)
    shape = {'spring_OD': outer, 'top': top, 'bottom': bottom, 'guide': pin}
    for body in shape.values():
        bounds = np.reshape(body.bounding_box(), (2, 3))
        assert min(*(bounds[0]-QUERY[0]), *(QUERY[1]-bounds[1])) >= 2.-1.e-7
        assert min(*(bounds[0]-WINDOW[0]), *(WINDOW[1]-bounds[1])) > SEARCH
    # With rigid flat faces the tilted end rings embed in the tabs. Quantify
    # the mismatch separately from collisions with the unmodified robot.
    pairs = {
        'annulus_top': pair(ring, top),
        'annulus_bottom': pair(ring, bottom),
        'annulus_guide': pair(ring, pin),
        'guide_uncut_bottom': pair(pin, bottom),
        'guide_slotted_bottom': pair(pin, slotted),
        'top_bottom': pair(top, bottom),
    }
    force = PRELOAD + RATE * (41 - L)
    arm = float(np.cross(B, -v/L)[0])
    return shape, dict(
        q_deg=q, B_mm=B.tolist(), length_mm=L, axis_rotation_deg=angle,
        ideal_spring_force_N=force, ideal_assist_Nm=force*arm/1000,
        end_face_penetration_mm={
            'upper': OD/2 * abs(sin(radians(angle))),
            'lower': OD/2 * abs(sin(radians(angle-q))),
        }, internal=pairs, existing={},
    )


def selected_leg(meta):
    unit = read(SOURCE['unit'])
    selected = set()
    for q in Q:
        transforms = fk([q, 0, 0])
        for n, row in unit.items():
            lo, hi = (np.array(row['box'][k]) for k in ('min', 'max'))
            t = transforms[meta[n]['group']]
            c = t[:, :3] @ ((lo+hi)*.5) + t[:, 3]
            e = np.abs(t[:, :3]) @ ((hi-lo)*.5)
            if np.all(c-e <= QUERY[1]) and np.all(c+e >= QUERY[0]):
                selected.add(n)
    return selected


def selected_frame():
    """All non-leg bodies whose full assembly bounds touch the local query box."""
    selected = defaultdict(list)
    for n, row in read(SOURCE['assembly']).items():
        if n[:2] in STATIONS and n[2:3] == '_':
            continue
        lo, hi = (np.array(row['box'][k]) for k in ('min', 'max'))
        for key, xyz in STATIONS.items():
            mirror = np.array([1, -1 if key[1] == 'L' else 1, 1])
            a, b = np.sort((QUERY*mirror) + xyz, axis=0)
            if np.all(lo <= b) and np.all(hi >= a):
                selected[n].append(key)
    return dict(selected)


def enumerate_meshes(path, targets):
    pending = set(targets)
    for n, points, faces in snapshot(path):
        if n not in pending:
            continue
        pending.remove(n)
        yield n, make(points, faces)
        if not pending:
            break
    assert not pending, pending


def measure(frames, name, obj, group='Base'):
    print('Checking', name, group, flush=True)
    for shapes, row in frames:
        t = fk([row['q_deg'], 0, 0])[group]
        o = obj if group == 'Base' else obj.transform(t)
        row['existing'][name] = {k: pair(x, o) for k, x in shapes.items()}


def frame_checks(frames, selected):
    # F02 is the revised HTD pocket mesh. Never test the original MG996R rear.
    rear = 'F02_Rear'
    assert selected[rear] == ['RR', 'RL'] and selected['F01_Front'] == ['FR', 'FL']
    assert selected['F11_Hood'] == ['FR', 'FL'] and selected['F12_Trunk'] == ['RR', 'RL']
    for src, names in [('frame', set(selected)-{rear}), ('rear', {rear})]:
        for name, body in enumerate_meshes(SOURCE[src], names):
            for key in selected[name]:
                local = body.translate(tuple(-np.array(STATIONS[key])))
                if key[1] == 'L':
                    local = local.mirror((0., 1., 0.))
                clipped = local ^ cuboid(WINDOW)
                assert clipped.status().name == 'NoError'
                assert not clipped.is_empty(), (name, key)
                measure(frames, key + '/' + name, clipped)


def summarize(rows):
    table = defaultdict(list)
    for row in rows:
        for n, record in row['existing'].items():
            for k, pair_result in record.items():
                table[n+'/'+k].append([row['q_deg'], *pair_result])
        for k, pair_result in row['internal'].items():
            table['internal/'+k].append([row['q_deg'], *pair_result])
    summary = {}
    hits = []
    for key, data in sorted(table.items()):
        q_gap, gap, _ = min(data, key=lambda row: row[1])
        q_hit, _, volume = max(data, key=lambda row: row[2])
        if key.startswith('internal/'):
            kind = 'probe_to_probe'
        elif key in ('P01_Dock/top', 'P10_Saddle/bottom'):
            kind = 'intentional_union'
        else:
            kind = 'existing_clearance'
            if volume > 1.e-6:
                hits.append(key)
        summary[key] = dict(kind=kind, min_gap_mm=gap, at_deg=q_gap,
                            max_overlap_mm3=volume, peak_at_deg=q_hit if volume > 1.e-6 else None)
    lengths = [r['length_mm'] for r in rows]
    return dict(
        unexpected_existing_intersections=hits,
        length_mm=[min(lengths), max(lengths)], stroke_mm=max(lengths)-min(lengths),
        max_flat_tab_penetration_mm={k: max(r['end_face_penetration_mm'][k] for r in rows)
                                     for k in ('upper', 'lower')},
        by_pair=summary,
    )


def main():
    hashes = {key: digest(path) for key, path in SOURCE.items()}
    frames = [probes(q) for q in Q]
    meta = read(SOURCE['meta'])
    leg = selected_leg(meta)
    frame = selected_frame()
    for n, o in enumerate_meshes(SOURCE['leg'], leg):
        measure(frames, n, o, meta[n]['group'])
    frame_checks(frames, frame)
    rows = [row for _, row in frames]
    summary = summarize(rows)
    record = dict(
        status='Feasibility study only. Flat end seats and a solid lower tab are NOT buildable as drawn.',
        sources={key: dict(file=path.relative_to(D.parent.parent).as_posix(),
                           sha256=hashes[key]) for key, path in SOURCE.items()},
        script_sha256=digest(Path(__file__)),
        coordinates='Local right leg in mm. World = station origin + local * [1, side, 1], side=-1 for FL, RL. Positive q rotates about local +X.',
        station_origins_mm=STATIONS, sampled_R_deg=Q, H_K_deg=[0, 0],
        geometry=dict(upper_tab=UPPER, lower_tab_neutral=LOWER, A_mm=A, B_neutral_mm=B0,
                      spring_OD_mm=OD, spring_ID_mm=ID, spring_rate_N_per_mm=RATE,
                      preload_N=PRELOAD, free_length_mm=41+PRELOAD/RATE,
                      guide_OD_mm=GUIDE, guide_axis_xy=[36, -26], guide_z_range=[-12, 37],
                      trial_slot='Through capsule, ends XY (36,-27.3) and (36,-25), diameter 6.3 mm.',
                      segments=SEGMENTS, outer_polygon_radial_deficit_mm=OD/2*(1-cos(np.pi/SEGMENTS))),
        method=dict(
            screened_box_mm=QUERY.tolist(), screened_leg=sorted(leg), screened_chassis=frame,
            frame_crop_mm=WINDOW.tolist(), search_limit_mm=SEARCH,
            pair_values='Each frame pair is [gap_mm limited to 10, overlap_volume_mm3]. Volume threshold 1e-6 mm3.',
            description='Reuse one local leg for the four identical or mirrored stations. For the frame test actual front, revised rear and covers on both sides separately. Candidates from transformed body bounds within at least 2 mm of all probes. Frame crops maintain more than 10 mm around probes.',
        ),
        limitations=[
            'Only 13 discrete roll angles, H and K at zero. No swept-volume, gait, harness flex or cross-leg proof.',
            'Outer cylinder bounds the installed spring. Annular shell approximates end coils and bore. No actual helical windings, ends or spring bow modelled.',
            'Rigid square-cut end rings pierce the flat brackets when tilted. Pivoting seats or equivalent angular relief must be designed, sized and checked again.',
            'Guide intersects the uncut tab. Slotted-tab values test only one geometric relief. Bushings, guide retention, seating washers, uncompressed assembly travel and service access not modelled.',
            'Ideal forces ignore friction, printing tolerance, creep, strength, fatigue, heat, cable movement and buckling. No manufacturing approval. No CAD or BOM changes.',
        ],
        summary=summary, frames=rows,
    )
    assert all(digest(path) == hashes[key] for key, path in SOURCE.items())
    OUTPUT.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False)+'\n', 'utf8')
    print(OUTPUT, summary['unexpected_existing_intersections'], summary['max_flat_tab_penetration_mm'])


if __name__ == '__main__':
    main()

