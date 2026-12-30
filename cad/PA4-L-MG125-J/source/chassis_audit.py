"""Check the SolidCraft frame, CAD geometry and rigid battery removal path."""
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
        overlap = sweep ^ other.real()
        assert overlap.status().name == 'NoError', (name, overlap.status())
        if overlap.volume() > .001:
            blocks[name] = overlap.volume()
    lifted = Manifold.hull_points(np.vstack((xyz+[0.,0.,30.], xyz+[0.,0.,50.])))
    gap = lifted.min_gap(shapes['F13_Spine'].real(), 10.)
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
    assert np.allclose(span, [405.1, 224., 86.3], atol=.001), span
    shapes = load('frame')
    assert shapes.keys() == db.keys() == {b['name'] for b in doc['bodies']}
    taps = read('evidence/frame-tap.json')
    inserts = [r for r in taps if r['kind']=='insert']
    assert len(shapes)==198 and len(taps)==44 and len(inserts)==24
    assert {r['insert_id'] for r in inserts}=={n for n,m in db.items() if m['category']=='insert'}
    assert all(db[r['insert_id']]['receiver']==r['part'] for r in inserts)
    split = [n for n, m in shapes.items() if len(m.decompose()) != 1]
    hits, pairs = [], 0
    boxes = np.array([m.bounding_box() for m in shapes.values()])
    depth = (np.minimum(boxes[None,:,3:], boxes[:,None,3:])
             - np.maximum(boxes[None,:,:3], boxes[:,None,:3]))
    names = list(shapes)
    for i, j in zip(*np.where(np.triu(depth.min(2) > 1.e-5, 1))):
        a, b = names[i], names[j]
        pairs += 1
        cross = shapes[a].real() ^ shapes[b].real()
        assert cross.status().name == 'NoError', (a, b, cross.status())
        if cross.volume() > .001:
            hits.append([a,b,round(cross.volume(),4),[round(v,3) for v in cross.bounding_box()]])
            print(hits[-1], flush=True)
    pack = check_pack(shapes)
    report = dict(pairs=pairs, count=len(shapes), hits=hits, issues=issues, split=split,
                  dimensions_mm=span.round(4).tolist(), features=len(doc['timeline']),
                  sketches=len(doc['sketches']), battery_removal=pack, inserts=len(inserts),
                  direct_taps=len(taps)-len(inserts))
    from full_native import FRAME, digest
    report['sha256']={str(p.relative_to(FRAME.parent)).replace(chr(92),'/'):digest(p) for p in (FRAME,OUT/'frame-inspect.json',OUT/'frame.json',OUT/'frame-meta.json')}
    dump('evidence/frame-audit.json', report)
    print(report)
    assert not (issues or hits or split or pack['blocking_volumes_mm3'])



def build_sections(folder, rear_only=False, selected=None):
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
    dump('evidence/frame-tap.json', model.tap_record())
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
        if selected is not None and i not in selected:
            continue
        if rear_only and i>=2:
            parts.append(read(file))
            continue
        print('Building', file, flush=True)
        measurements = sc(section.cmds, '--save', file, '--out', folder / f'{i}.step')[-1]
        dump(folder / f'{i}-inspect.json', measurements)
        assert {b['name'] for b in measurements['bodies']} == section.meta.keys()
        assert all(not f.get('error') and not f.get('warning') for f in measurements['timeline'])
        if selected is not None:
            print('Complete',i,len(measurements['bodies']),'bodies',flush=True)
            continue
        parts.append(read(file))
    if selected is not None:return
    assemble_modules(parts)
    if rear_only:verify_frame_sections(folder)
    else:replay_sections(folder)

def rear_snapshot(folder):
    # Re-run the two revised modules at the same surface tolerance and replace
    # their bodies. The other 3 section histories must be unchanged.
    import json, subprocess
    from crosscheck import bodies
    from full_native import write_native, digest
    from pathlib import Path
    from tempfile import TemporaryDirectory
    old=OUT/'frame.json'
    revised=OUT/'frame-update.json'
    seen=set()
    manifest=[]
    with TemporaryDirectory(prefix='PA4E_rear_') as temp, revised.open('w',encoding='utf8') as dest:
        dest.write('{"schema":1,"unit":"mm","design":"frame","parameters":[],"bodies":[')
        for i in range(3):
            if i<2:
                cad=Path(temp)/f'{i}.sc';snap=Path(temp)/f'{i}.json'
                design=read(folder/f'{i}-design.json')
                names=set(design['appearances']['bodies'])
                write_native(cad,design)
                subprocess.run(['solidcraft-cli','export-snapshot',str(cad),'--tolerance','.028','--out',str(snap)],check=True)
            else:
                names=set(read(OUT/'frame-meta.json'))-seen
                snap=old
            here=set()
            for b in bodies(snap):
                n=b['name']
                if n not in names:continue
                assert n not in seen and b['closed']
                if seen:dest.write(',')
                dest.write(json.dumps(b,separators=(',',':')))
                seen.add(n);here.add(n)
            assert here==names
            manifest.append(dict(section=[i] if i<2 else [2,3,4],source_digest=digest(snap),count=len(here)))
        assert seen==set(read(OUT/'frame-meta.json')) and len(seen)==198
        dest.write('],"edits":[],"failures":[]}')
    revised.replace(old)
    dump(OUT/'frame-snapshot-history.json',dict(sources=manifest,snapshot=digest(old)))
    print('Rebuilt rear frame sections and assembled all 198 bodies',flush=True)


def verify_frame_sections(folder):
    # Verify exact merged features and changed parameter identities against the
    # five compact native jobs. IDs in section measurements are local.
    from full_native import FRAME, digest, design, geometry
    docs=[read(folder / f'{i}-inspect.json') for i in range(5)]
    merged=design(FRAME)
    feats,params,segments=[],[],[]
    for i,d in enumerate(docs):
        src=folder / f'{i}-design.json'
        native=read(src)
        assert set(native['appearances']['bodies'])=={v['name'] for v in d['bodies']}
        f,p=geometry(native,{},i*1800)
        feats.extend(f);params.extend(p)
        segments.append(dict(section=i,body_count=len(d['bodies']),sha256_inspect=digest(folder/f'{i}-inspect.json'),sha256_design=digest(src)))
    assert merged['features'][:-1]==feats and merged['params']==params
    assert merged['features'][-1]['type']=='body_transfer'
    inspection=dict(docs[0])
    for k in ('bodies','sketches','timeline'):
        inspection[k]=[item for d in docs for item in d[k]]
    inspection.update(name='frame',marker=len(inspection['timeline']),frame_sha256=digest(FRAME),section_history=segments,
                      source='Verified 5 section histories against merged frame.sc. Measurements use section-local IDs including their individual body transfer features.')
    dump('evidence/frame-inspect.json',inspection)

def replay_sections(folder):
    import subprocess
    from full_native import FRAME
    verify_frame_sections(folder)
    dst=OUT/'frame.json'
    # Keep the merged source authoritative for the print mesh and bulk check.
    subprocess.run(['solidcraft-cli','export-snapshot',str(FRAME),'--tolerance','.028','--out',str(dst)],check=True,stdout=subprocess.DEVNULL)
    print('Native merged frame snapshot',flush=True)

def assemble_modules(parts):
    """Consolidate one grounded Base while retaining each body's feature history."""
    from full_native import geometry, write_native, design, FRAME, I4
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
    # Keep the history's digest stable when a later audit repeats this merge.
    if not FRAME.exists() or design(FRAME)!=combined:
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
    cli.add_argument('--refresh-rear', action='store_true',
                     help='Update changed aft deck and aft shell on an existing five-section assembly')
    args = cli.parse_args()
    if args.refresh_rear:
        folder = OUT/'frame-sections'
        build_sections(folder, rear_only=True)
        rear_snapshot(folder)
    elif args.build_sections:
        build_sections(args.build_sections.resolve())
    verify()
