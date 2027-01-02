import re
from collections import Counter

from core import (
    board,
    draw,
    load,
    loc,
    metric,
    mm,
    names,
    nearest,
    objs,
    pairs,
    pins,
    pts,
    pttree,
    save,
)
from shapely import Point, STRtree, union_all

silk = list(objs('GTO'))
st = STRtree(silk)
ns = load('GTO').objects
masks = list(objs('GTS'))
mt = STRtree(masks)
pads = {}
dist = []
m_dist = []
edge = []
for o in load('GTL').objects:
    if type(o).__name__ != 'Flash':
        continue
    pt = Point(o.x, o.y)
    if (
        pt.distance(pts[pttree.nearest(pt)]) > 0.30
        or nearest(pt)[-2:] != '_8'
        and pt.distance(pts[pttree.nearest(pt)]) > 0.005
    ):
        continue
    k = nearest(pt)
    assert k not in pads
    g = union_all([draw(p) for p in o.to_primitives(unit=mm)])
    pads[k] = g
    m = masks[mt.nearest(pt)]
    assert m.covers(pt) == (k != 'U5_25'), k
    for a, t in [(g, dist), (m, m_dist)]:
        if t is m_dist and k == 'U5_25':
            continue
        idx = st.nearest(a)
        b = silk[idx]
        t.append((metric(a, b), k, loc(b, a), int(idx)))
        if metric(a, b) == 0:
            print(k, 'area', a.intersection(b).area, 'obj', str(ns[idx])[:185])
    edge.append((metric(g, board.boundary), k))
print('top pad count', len(pads))
for t in [dist, m_dist]:
    t.sort()
    print(
        len(t),
        sum(m[0] < 0.14999 for m in t),
        sum(m[0] < 0.09999 for m in t),
        sum(m[0] < 0.00001 for m in t),
        t[:5],
    )
    print(Counter(re.match('[A-Z]+', m[1])[0] for m in t if m[0] < 0.14999))
    print([m for m in t if m[1].startswith('JP1_')])
web = sorted(
    (metric(pads[names[i]], pads[names[j]]), names[i], names[j])
    for i, j in pairs(list(pads[n] for n in names), 0.45)
    if pins[names[i]][6] != pins[names[j]][6]
)
print('pad gap', web[:3])
save('silk_gap', {'pad': dist, 'mask': m_dist, 'pad_clearance': web[:6]})
