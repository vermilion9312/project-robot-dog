from core import draw, key, load, mm, names, nearest, objs, pairs, pins, pts, save
from shapely import STRtree, union_all

ps = list(objs('GTP'))
gts = list(objs('GTS'))
sp = STRtree(ps)
mp = STRtree(gts)
pads = {}
for o in load('GTL').objects:
    if type(o).__name__ != 'Flash':
        continue
    g = union_all([draw(p) for p in o.to_primitives(unit=mm)])
    k = nearest(g.centroid)
    if g.covers(pts[names.index(k)]) and pins[k][5] == 'SMD':
        assert k not in pads
        pads[k] = g
print('components', len(pads), 'apertures', len(ps), 'sum', sum(a.area for a in ps))
seen = set()
coverage = {}
for k, g in pads.items():
    windows = [i for i in sp.query(g, predicate='intersects') if ps[i].intersection(g).area > 0.00001]
    if k == 'U5_25':
        # MPU-6000 section 11.4.2 prohibits solder on the exposed paddle.
        assert not windows and not len(mp.query(g, predicate='intersects'))
        continue
    assert len(windows) > 0 and seen.isdisjoint(windows), (k, windows)
    seen.update(windows)
    stencil = union_all([ps[i] for i in windows])
    mask = gts[mp.nearest(g.centroid)]
    # nets.py checks the entire joined mask against same-net GTL copper.
    land = mask if k.startswith('Q20_') and k != 'Q20_4' else g
    assert stencil.difference(land.buffer(0.001)).area < 0.0001, (
        k,
        stencil.difference(g.buffer(0.001)).area,
    )
    assert stencil.difference(mask).area < 0.0001, k
    if k.split('_')[0] in ['Q20', 'U26', 'U27', 'U28', 'U29']:
        coverage[k] = {
            'windows': len(windows),
            'cu': round(g.area, 5),
            'paste': round(stencil.area, 5),
            'mask': round(mask.boundary.distance(g), 5),
        }
assert len(seen) == len(ps)
save('coverage', coverage)
print(
    'Q20',
    sum(coverage[f'Q20_{i}']['paste'] for i in range(5, 10)),
    [coverage[f'Q20_{i}']['windows'] for i in range(1, 10)],
)
print('RPA', str([coverage[f'U26_{n}'] for n in [6, 8, 9]])[:220])
print('min mask', min(r['mask'] for k, r in coverage.items() if k.startswith('U')))
print(
    'min web', min((round(ps[i].distance(ps[j]), 5), key(ps[i]), key(ps[j])) for i, j in pairs(ps, 0.3))
)
