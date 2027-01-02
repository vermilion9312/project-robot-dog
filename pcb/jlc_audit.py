"""Summarize a v0.9.5 CAM work folder without touching the released design.

Run after the Gerber-specific copper, nets, mask, paste, silk and dfm_plot
checks in the same work folder.  Pass the folder path or its basename.
"""

import csv
import hashlib
import importlib.util
import json
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

from integrate import MM, ROOT, collect, read


@dataclass(frozen=True)
class Hole:
    xy: tuple
    drill: float
    kind: str
    ref: str
    net: str = ''
    pad: float = 0
    square: bool = False

    def describe(self):
        return f'{self.ref} {self.net} ({self.xy[0]}, {-self.xy[1]})'

    def gap(self, other):
        """Edge gap between two lands or between a land and a mechanical hole."""
        dx, dy = (abs(a - b) for a, b in zip(self.xy, other.xy))
        a = (self.pad or self.drill) / 2
        b = (other.pad or other.drill) / 2
        if not self.square and not other.square:
            return math.hypot(dx, dy) - a - b
        edge = (a if self.square else 0) + (b if other.square else 0)
        return math.hypot(max(dx - edge, 0), max(dy - edge, 0)) - (a + b - edge)


def drill_geometry(cam, board, nets):
    """Verify an actual concentric flash on each layer of every plated hole."""
    drills = {(x, y): d for x, y, d in cam.pth}
    assert len(drills) == len(cam.pth) == 684
    lands = {}
    for layer in cam.layers:
        current = {}
        for o in cam.load(layer).objects:
            if type(o).__name__ != 'Flash' or (o.x, o.y) not in drills:
                continue
            xy, ap = (o.x, o.y), o.aperture
            assert xy not in current
            if type(ap).__name__ == 'CircleAperture':
                current[xy] = ap.diameter, False
            else:
                assert ap.w == ap.h and type(ap).__name__ == 'RectangleAperture'
                current[xy] = ap.w, True
        assert current.keys() == drills.keys() and (not lands or lands == current), layer
        lands = current
    holes = []
    via_xy = {(x, y) for x, y, _ in cam.via}
    actual = {tuple(round(v, 5) for v in p): p for p in via_xy}
    for n, (_, v) in enumerate(collect(board, 'VIA'), 1):
        pt = tuple(round(v[k] * MM, 5) for k in ('centerX', 'centerY'))
        xy = actual.pop(pt)
        assert abs(drills[xy] - v['holeDiameter'] * MM) < 0.00001
        assert abs(lands[xy][0] - v['viaDiameter'] * MM) < 0.00001
        holes.append(Hole(xy, drills[xy], 'VIA', f'via{n}', v['netName'], *lands[xy]))
    assert not actual and len(via_xy) == len(cam.via) == 600
    for xy in sorted(drills.keys() - via_xy):
        key = cam.nearest(cam.Point(xy))
        assert cam.pins[key][5] == 'DIP'
        assert cam.Point(xy).distance(cam.pts[cam.names.index(key)]) < 0.001
        holes.append(Hole(xy, drills[xy], 'PTH', key.replace('_', '.'), nets[key], *lands[xy]))
    # Source order preserves mechanical identifiers even when the drill file is sorted.
    mounting = [
        v['path'] for _, v in collect(board, 'FILL') if v['layerId'] == 12 and v['path'][0] == 'CIRCLE'
    ]
    ids = {
        (round(x * MM, 5), round(y * MM, 5), round(2 * r * MM, 5)): f'H{i}'
        for i, (_, x, y, r) in enumerate(mounting, 1)
    }
    assert len(ids) == 10
    peg = 0
    for x, y, d in sorted(cam.npth, key=lambda p: -p[1]):
        if d == 1.02:
            peg += 1
            name = f'J11.peg{peg}'
        else:
            name = ids.pop((round(x, 5), round(y, 5), round(d, 5)))
        kind = 'CUTOUT' if (x, y, d) in cam.cutouts else 'NPTH'
        holes.append(Hole((x, y), d, kind, name))
    assert len(holes) == 696 and not ids and peg == 2
    return holes


def drill_minima(cam, holes):
    result = {}

    def record(key, gap, *objects):
        gap = round(gap, 7)
        if key not in result or gap < result[key]['value']:
            result[key] = dict(value=gap, at=[h.describe() for h in objects])

    for h in holes:
        pt = cam.Point(h.xy)
        edge = pt.distance(cam.board.boundary)
        record(h.kind + '_hole_to_outline', edge - h.drill / 2, h)
        if h.pad:
            record(h.kind + '_annular_ring', (h.pad - h.drill) / 2, h)
            gap = (
                pt.buffer(h.pad / 2).envelope.distance(cam.board.boundary)
                if h.square
                else edge - h.pad / 2
            )
            record(h.kind + '_pad_to_outline', gap, h)
    for a, b in combinations(holes, 2):
        tag = '_'.join(sorted([a.kind, b.kind]))
        record(tag + '_drill_gap', math.dist(a.xy, b.xy) - (a.drill + b.drill) / 2, a, b)
        if a.pad and b.pad:
            suffix = '_same_net' if a.net and a.net == b.net else '_other_net'
            record(tag + '_pad_gap' + suffix, a.gap(b), a, b)
        elif a.pad or b.pad:
            suffix = '_pad_to_cutout' if 'CUTOUT' in tag else '_pad_to_npth'
            record(tag + suffix, a.gap(b), a, b)
    return result


def silk_checks(cam, holes, silk, nets, labels):
    gaps = {k: m for m, k, *_ in silk['mask']}
    assert set(gaps) == set(nets) - {'U5_25'}
    assert set(nets) == {k for _, k, *_ in silk['pad']} == set(cam.names)
    centers = dict(zip(cam.names, cam.pts))
    with (cam.D / 'dfm-silk.csv').open('w', encoding='utf-8-sig', newline='') as out:
        w = csv.writer(out, lineterminator='\n')
        w.writerow(
            [
                'reference',
                'pin',
                'net',
                'pad_x_mm',
                'pad_y_mm',
                'silk_to_pad_mm',
                'silk_to_mask_opening_mm',
                'silk_nearest_x_mm',
                'silk_nearest_y_mm',
                'overlap',
                'pad_gap_below_0.15',
            ]
        )
        for d, key, where, _ in silk['pad']:
            w.writerow(
                [
                    *key.rsplit('_', 1),
                    nets[key] or 'NC',
                    *cam.toxy(centers[key]),
                    f'{d:.5f}',
                    f'{gaps[key]:.5f}' if key in gaps else '',
                    *where[0],
                    int(d == 0),
                    int(d < 0.15),
                ]
            )
    ink = list(cam.objs('GTO'))
    tree = cam.STRtree(ink)
    holes_at_risk = {}
    for h in holes:
        pt = cam.Point(h.xy)
        gap = round(pt.distance(ink[tree.nearest(pt)]) - h.drill / 2, 5)
        holes_at_risk.setdefault(h.kind, []).append((gap, h.describe()))
    return dict(
        labels=len(labels),
        pin_labels=sum(l['role'] == 'pin' for l in labels),
        min_text_ink_height=min(float(l['gerber_ink_height_mm']) for l in labels),
        min_stroke=min(float(l['stroke_mm']) for l in labels),
        min_pad_clearance=min(d for d, *_ in silk['pad']),
        pad_clearance_failures=sum(d < 0.15 for d, *_ in silk['pad']),
        min_mask_clearance=min(gaps.values()),
        drill_clearances={
            kind: dict(
                minimum=min(rows),
                overlaps=sum(d < 0 for d, _ in rows),
                under_0_15=sum(d < 0.15 for d, _ in rows),
            )
            for kind, rows in holes_at_risk.items()
        },
    )


def audit(folder):
    work = Path(folder)
    if work.parent == Path('.'):
        work = ROOT / 'automation' / work
    work = work.resolve()
    if not work.is_relative_to((ROOT / 'automation').resolve()):
        raise ValueError('Choose a PCB automation work folder')
    spec = importlib.util.spec_from_file_location('cam', work / 'core.py')
    cam = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cam)
    archive = work / 'Gerber.zip'

    def source(name):
        path = work / name
        if path.stat().st_mtime_ns < archive.stat().st_mtime_ns:
            raise ValueError(f'Regenerate {name} for this Gerber export')
        return path.read_bytes()

    pcb = work / 'RobotDog_Main/pcb/PCB1.epcb2'
    board = read(pcb)[-1]
    nets = {
        part['ref'] + '_' + pad['num']: pad['net']
        for part in json.loads((work / 'geometry.json').read_bytes())['parts']
        for pad in part['pads']
    }
    holes = drill_geometry(cam, board, nets)
    copper = json.loads(source('nets.json'))
    silk = json.loads(source('silk_gap.json'))
    mask = json.loads(source('mask.json'))
    power = json.loads(source('coverage.json'))
    labels = list(csv.DictReader(source('dfm-text.csv').decode('utf-8-sig').splitlines()))
    pasted = list(cam.objs('GTP'))
    tree = cam.STRtree(pasted)
    smd = {k for k, v in cam.pins.items() if v[5] == 'SMD'}
    pad_shapes = {}
    for o in cam.load('GTL').objects:
        if type(o).__name__ != 'Flash':
            continue
        pt = cam.Point(o.x, o.y)
        name = cam.nearest(pt)
        if cam.pins[name][5] != 'SMD' or pt.distance(cam.pts[cam.pttree.nearest(pt)]) > 0.30:
            continue
        assert name not in pad_shapes
        pad_shapes[name] = cam.union_all([cam.draw(p) for p in o.to_primitives(unit=cam.mm)])
    assert smd == pad_shapes.keys() and len(pasted) == mask['GTS']['paste_apertures']
    windows = {
        k: [i for i in tree.query(g, predicate='intersects') if g.intersection(pasted[i]).area > 0.00001]
        for k, g in pad_shapes.items()
    }
    used = Counter(i for indexes in windows.values() for i in indexes)
    assert len(used) == len(pasted) and max(used.values()) == 1
    dry = {k for k, indexes in windows.items() if not indexes}
    assert dry == {'U5_25'}, dry
    mask_tree = cam.STRtree(list(cam.objs('GTS')))
    for k, g in pad_shapes.items():
        assert bool(len(mask_tree.query(g, predicate='intersects'))) == (k not in dry), k
    for k, item in power.items():
        assert item['windows'] == len(windows[k])
        assert item['cu'] == round(pad_shapes[k].area, 5)
        assert item['paste'] == round(sum(pasted[i].area for i in windows[k]), 5)
    stencil = dict(
        smd_pads=len(smd),
        openings=len(pasted),
        min_web=min(cam.metric(pasted[i], pasted[j]) for i, j in cam.pairs(pasted, 0.5)),
        deliberately_masked=sorted(dry),
        paste_pads=len(smd) - len(dry),
        missing=len(dry - {'U5_25'}),
        power_pads=power,
    )
    (revision,) = [
        m.group(1) for row in labels if (m := re.fullmatch(r'J V(\d+\.\d+\.\d+) 4L', row['label']))
    ]
    assert any(v['text'] == f'J V{revision} 4L' for _, v in collect(board, 'STRING'))
    report = dict(
        revision=revision,
        board_sha256=hashlib.sha256(pcb.read_bytes()).hexdigest(),
        gerber_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
        scope='Local Gerber and drill checks. Excludes manufacturer approval and physical testing.',
        units='mm',
        mask_color='blue or green',
        copper_oz=[1] * 4,
        drills=Counter(f'{h.kind} {h.drill}' for h in holes if h.kind != 'CUTOUT'),
        routed_cutouts=Counter(f'GKO {h.drill}' for h in holes if h.kind == 'CUTOUT'),
        drill_minima=drill_minima(cam, holes),
        copper=copper,
        silkscreen=silk_checks(cam, holes, silk, nets, labels),
        different_net_pad_min=silk['pad_clearance'][0],
        mask=mask,
        stencil=stencil,
    )
    (work / 'dfm-audit.json').write_bytes(
        (json.dumps(report, indent=2, ensure_ascii=False) + '\n').encode()
    )
    print(report['drills'], report['routed_cutouts'], report['silkscreen'])
    return report


if __name__ == '__main__':
    audit(sys.argv[1])
