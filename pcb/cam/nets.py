import json
from collections import defaultdict

import numpy as np
import shapely as sh
from core import (
    D,
    board,
    key,
    layers,
    load,
    loc,
    metric,
    names,
    nearest,
    npth,
    objs,
    pins,
    pth,
    pts,
    pttree,
    save,
    toxy,
    via,
)
from shapely import LineString, Point, STRtree, get_parts

metals = {k: list(get_parts(sh.from_wkb((D / (k + '.wkb')).read_bytes()))) for k in layers}
trees = {k: STRtree(v) for k, v in metals.items()}


def at(k, p):
    ids = trees[k].query(p, predicate='intersects')
    if len(ids) != 1:
        raise ValueError((k, p, ids))
    return k, int(ids[0])


parents = {(k, i): (k, i) for k in layers for i in range(len(metals[k]))}


def find(m):
    while parents[m] != m:
        parents[m] = parents[parents[m]]
        m = parents[m]
    return m


for x, y, d in pth:
    t = at('GTL', Point(x, y))
    for k in layers[1:]:
        parents[find(at(k, Point(x, y)))] = find(t)
nets = defaultdict(set)
groups = defaultdict(set)
native = {
    part['ref'] + '_' + pad['num']: pad['net']
    for part in json.loads((D / 'geometry.json').read_bytes())['parts']
    for pad in part['pads']
}
assert set(native) == set(pins)
for k, p in zip(names, pts):
    group = find(at('GTL', p))
    net = native[k] or 'NC_' + k
    nets[net].add(group)
    groups[group].add(net)
opens = {net: sorted(gs) for net, gs in nets.items() if len(gs) > 1}
shorts = {str(g): sorted(ns) for g, ns in groups.items() if len(ns) > 1}
leftovers = set(find(i) for i in parents) - groups.keys()
unnamed = [(k, i, round(metals[k][i].area, 5), key(metals[k][i])) for k, i in leftovers]
print(
    'net check',
    len(nets),
    len(groups),
    len(opens),
    str(opens)[:260],
    len(shorts),
    str(shorts)[:270],
    len(leftovers),
    str(unnamed)[:145],
    flush=True,
)


def label(m):
    group = find(m)
    return ','.join(sorted(groups[group])) or str(group)


def pieces(gs):
    lines = []
    owners = []
    for idx, g in enumerate(gs):
        for ring in sh.get_rings(g):
            xy = sh.get_coordinates(ring)
            for x in range(0, len(xy) - 1, 65):
                lines.append(LineString(xy[x : x + 66]))
                owners.append(idx)
    return np.array(lines), np.array(owners)


def details(k):
    gs = metals[k]
    seg, owner = pieces(gs)
    tree = STRtree(seg)
    labels = np.array([label((k, i)) for i in range(len(gs))])
    assigned = labels[owner]
    outside = [toxy(g.centroid) for g in gs if not board.covers(g)]
    i, j = tree.query(seg, predicate='dwithin', distance=0.40)
    valid = (i < j) & (assigned[i] != assigned[j])
    i = i[valid]
    j = j[valid]
    ds = sh.distance(seg[i], seg[j])

    def best(ix, items):
        if not len(ix):
            return None
        a = ix[ds[ix].argmin()]
        return [
            round(float(ds[a]), 5),
            str(assigned[i[a]]),
            str(assigned[j[a]]),
            loc(seg[i[a]], seg[j[a]]),
        ]

    near = best(np.arange(len(ds)), None)
    e = tree.nearest(board.boundary)
    res = {
        'nearest_different_net': near,
        'edge': [metric(seg[e], board.boundary), str(assigned[e]), loc(seg[e], board.boundary)],
        'outside': outside,
    }
    for name, src in [('via', via), ('PTH', list(set(pth) - set(via))), ('NPTH', npth)]:
        out = []
        for x, y, d in src:
            p = Point(x, y)
            own = label(at(k, p)) if name != 'NPTH' else '-'
            ids = tree.query(p, predicate='dwithin', distance=d / 2 + 1.5)
            ids = ids[assigned[ids] != own]
            if not len(ids):
                continue
            m = ids[sh.distance(p, seg[ids]).argmin()]
            out.append((round(p.distance(seg[m]) - d / 2, 5), toxy(p), own, str(assigned[m])))
        res[name] = min(out) if out else None
    if k in ['GTL', 'GBL']:
        maskfile = 'GTS' if k == 'GTL' else 'GBS'
        out = []
        for g in objs(maskfile):
            centers = pttree.query(g, predicate='covers')
            assert len(centers), g.bounds
            pt = pts[centers[0]]
            own = label(at(k, pt))
            assert all(label(at(k, pts[i])) == own for i in centers)
            if len(centers) > 1:
                assert {names[i] for i in centers} in (
                    {'Q20_1', 'Q20_2', 'Q20_3'}, {f'Q20_{i}' for i in range(5, 10)}
                )
                # Verify the whole common mask opening lies on connected copper.
                assert metals[k][at(k, pt)[1]].buffer(.00001).covers(g)
            ids = tree.query(g, predicate='dwithin', distance=0.6)
            ids = ids[assigned[ids] != own]
            if not len(ids):
                continue
            m = ids[sh.distance(g, seg[ids]).argmin()]
            out.append((metric(g, seg[m]), nearest(pt), own, str(assigned[m]), loc(g, seg[m])))
        res['mask_foreign_copper'] = min(out) if out else None
        res['under_0.09'] = sum(t[0] < 0.08999 for t in out)
    print(k, res, flush=True)
    return res


save(
    'nets',
    dict(
        opens=opens,
        shorts=shorts,
        nets=len(nets),
        nc=sum(not n for n in native.values()),
        orphan_groups=sorted(unnamed),
        layers={k: details(k) for k in layers},
    ),
)
