"""Check the native frame, printable meshes and rigid battery removal path."""
from cad import OUT, read, dump
from crosscheck import load
from manifold3d import Manifold
import numpy as np


def check_pack(shapes):
    # With hatch removed and wiring and strap disconnected, lift the complete
    # pack vertically. Convex hull of the initial and final pack bounds the sweep.
    xyz = np.asarray(shapes['BAT_Pack'].to_mesh64().vert_properties)[:, :3]
    assert np.allclose(np.ptp(xyz, axis=0), [79., 33., 26.])
    sweep = Manifold.hull_points(np.vstack((xyz, xyz + [0., 0., 50.])))
    skip = ('BAT_', 'B_Hatch', 'F16_', 'F17_')
    blocks = {}
    for name, other in shapes.items():
        if name.startswith(skip) or other.bounding_box()[5] < xyz[:, 2].min():
            continue
        overlap = sweep ^ other
        assert overlap.status().name == 'NoError', (name, overlap.status())
        if overlap.volume() > .001:
            blocks[name] = overlap.volume()
    lifted = Manifold.hull_points(np.vstack((xyz+[0.,0.,30.], xyz+[0.,0.,50.])))
    gap = lifted.min_gap(shapes['F13_Spine'], 10.)
    assert abs(gap-1.1) < .01, gap
    return dict(lift_mm=50., excluded=list(skip), aperture_gap_mm=round(gap, 4),
                blocking_volumes_mm3=blocks)


def verify():
    doc = read('evidence/frame-inspect.json')
    db = read('evidence/frame-meta.json')
    issues = [(f['name'], f.get('error'), f.get('warning')) for f in doc['timeline']
              if f.get('error') or f.get('warning')]
    issues += [(s['name'], s['dof']) for s in doc['sketches']
               if s['dof'] or s['status'] != 'solved' or not s['wires_ok']]
    issues += [b['name'] for b in doc['bodies'] if not b['closed'] or b['volume_mm3'] <= 0]
    sizes = np.array([[b['bbox'][k] for k in ('min', 'max')] for b in doc['bodies']])
    span = sizes[:,1].max(axis=0) - sizes[:,0].min(axis=0)
    assert np.allclose(span, [444.6, 224., 88.3], atol=.001), span
    shapes = load('frame')
    assert shapes.keys() == db.keys() == {b['name'] for b in doc['bodies']}
    split = [n for n, m in shapes.items() if len(m.decompose()) != 1]
    hits, pairs = [], 0
    boxes = np.array([m.bounding_box() for m in shapes.values()])
    depth = (np.minimum(boxes[None,:,3:], boxes[:,None,3:])
             - np.maximum(boxes[None,:,:3], boxes[:,None,:3]))
    names = list(shapes)
    for i, j in zip(*np.where(np.triu(depth.min(2) > 1.e-5, 1))):
        a, b = names[i], names[j]
        pairs += 1
        cross = shapes[a] ^ shapes[b]
        assert cross.status().name == 'NoError', (a, b, cross.status())
        if cross.volume() > .001:
            hits.append([a,b,round(cross.volume(),4),[round(v,3) for v in cross.bounding_box()]])
            print(hits[-1], flush=True)
    pack = check_pack(shapes)
    report = dict(pairs=pairs, count=len(shapes), hits=hits, issues=issues, split=split,
                  dimensions_mm=span.round(4).tolist(), features=len(doc['timeline']),
                  sketches=len(doc['sketches']), battery_removal=pack)
    dump('evidence/frame-audit.json', report)
    print(report)
    assert not (issues or hits or split or pack['blocking_volumes_mm3'])



def build_sections(folder):
    """Low-memory build for hosts that cannot cache the entire long timeline.

    Run python -B source/chassis_audit.py --build-sections DIRECTORY.
    DIRECTORY receives five local SolidCraft JSON histories, measurements and
    STEP exports. Each segment starts at a complete body. No target crosses
    a segment boundary. Recombine them into frame.sc without construction caches,
    replay that file, measure it and check the complete assembly.
    """
    import os
    from cad import sc
    from hull import Hull
    os.environ.setdefault('RAYON_NUM_THREADS', '1')
    folder.mkdir(parents=True, exist_ok=True)
    model = Hull().geometry()
    for n, (axis, direction) in model.axes.items():
        model.meta[n]['axis'] = [axis, direction]
    dump('evidence/frame-meta.json', model.meta)
    dump('evidence/frame-fasteners.json', dict(bolts=model.bolts, nuts=model.seats, tapped=model.tapped))
    items = list(model.meta)
    starts = ['F02_Rear', 'F12_Trunk', 'F01_Front', 'F11_Hood', 'F19_Keel']
    boundaries = [(next(j for j, c in enumerate(model.cmds)
                        if c['command'] == 'sketch.create' and c['params']['name'].endswith('_'+name)),
                   items.index(name)) for name in starts]
    boundaries.append((len(model.cmds), len(items)))
    parts = []
    for i, ((start, first), (stop, last)) in enumerate(zip(boundaries, boundaries[1:])):
        section = Hull()
        section.meta = {n: model.meta[n] for n in items[first:last]}
        section.cmds = model.cmds[start:stop]
        section.finish()
        section.c('document.inspect', measure=True)
        file = folder / f'{i}-design.json'
        print('Building', file, flush=True)
        measurements = sc(section.cmds, '--save', file, '--out', folder / f'{i}.step')[-1]
        dump(folder / f'{i}-inspect.json', measurements)
        assert {b['name'] for b in measurements['bodies']} == section.meta.keys()
        assert all(not f.get('error') and not f.get('warning') for f in measurements['timeline'])
        parts.append(read(file))
    assemble_modules(parts)
    replay_frame()

def assemble_modules(parts):
    """Consolidate one grounded Base while retaining each body's feature history."""
    from full_native import geometry, write_native, FRAME, I4
    features, params, colors = [], [], {}
    for i, doc in enumerate(parts):
        assert len(doc['components']) == 1 and doc['components'][0]['name'] == 'Base'
        current = doc['appearances']['bodies']
        assert not (colors.keys() & current.keys())
        colors.update(current)
        subfeatures, subparams = geometry(doc, {}, i*1800)
        features.extend(subfeatures)
        params.extend(subparams)
    assert len({p['name'] for p in params}) == len(params)
    assert colors.keys() == read('evidence/frame-meta.json').keys()
    assert len({f['id'] for f in features}) == len(features)
    first = max(f['id'] for f in features) + 1
    component = dict(parts[0]['components'][0], id=first)
    occurrence = dict(parts[0]['occurrences'][0], id=first+1, component=first)
    features.append(dict(bodies=list(colors), component=first, to=first,
                         id=first+2, name='BodyTransfer1', suppressed=False,
                         transform=I4, type='body_transfer', **{'from':0}))
    combined = dict(parts[0], name='frame', features=features, params=params,
                    components=[component], occurrences=[occurrence], next_id=first+3,
                    appearances=dict(bodies=colors))
    write_native(FRAME, combined)
    print('Uncached native assembly', FRAME, len(features), 'features', flush=True)

def replay_frame():
    """Regenerate the mesh from the merged design, then measure its actual B-reps."""
    from cad import sc
    from full_native import FRAME
    import subprocess
    subprocess.run(['solidcraft-cli','export-snapshot',str(FRAME),'--tolerance','.028',
                    '--out',str(OUT/'frame.json')], check=True, stdout=subprocess.DEVNULL)
    print('Frame snapshot saved',flush=True)
    result = sc([dict(command='document.inspect',params=dict(measure=True))], '--in', FRAME)
    dump('evidence/frame-inspect.json', result[-1])
    print('Frame inspect saved',flush=True)


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--build-sections', type=Path, metavar='DIRECTORY',
                     help='Build and reassemble five smaller STEP and SolidCraft jobs before checking')
    args = cli.parse_args()
    if args.build_sections:
        build_sections(args.build_sections.resolve())
    verify()
