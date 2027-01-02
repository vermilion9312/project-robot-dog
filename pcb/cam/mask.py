from collections import Counter

from core import (
    board,
    gp,
    key,
    load,
    loc,
    metric,
    mm,
    nearest,
    objs,
    pairs,
    pins,
    pts,
    save,
    toxy,
    via,
)
from shapely import Point, STRtree

silk = list(objs('GTO'))
st = STRtree(silk)
smd = [pt for pt, p in zip(pts, pins.values()) if p[5] == 'SMD']
paste = list(objs('GTP'))
paste_tree = STRtree(paste)
print('paste', len(paste), Counter(len(paste_tree.query(p, predicate='intersects')) for p in smd))
for i in paste:
    if nearest(i.centroid).split('_')[0] in ['U26', 'Q20']:
        print(key(i), [round(x, 4) for x in i.bounds], round(i.area, 5))
info = {}
for ext in ('GTS', 'GBS'):
    masks = list(objs(ext))
    tree = STRtree(masks)
    maskweb = sorted(
        (metric(masks[i], masks[j]), key(masks[i]), key(masks[j])) for i, j in pairs(masks, 0.8)
    )
    via_gap = []
    for x, y, d in via:
        p = Point(x, y)
        g = masks[tree.nearest(p)]
        via_gap.append((round(p.distance(g) - d / 2, 5), toxy(p), key(g)))
    via_gap.sort()
    print(
        ext,
        len(masks),
        'web',
        maskweb[:2],
        sum(i[0] < 0.1 - 1e-5 for i in maskweb),
        'via',
        via_gap[:2],
        sum(i[0] < 0 for i in via_gap),
        flush=True,
    )
    data = {
        'openings': len(masks),
        'mask_dams_under_0.1': [k for k in maskweb if k[0] < 0.09999],
        'mask_dam_min': maskweb[:1],
        'via_to_mask_opening_min': via_gap[:1],
        'via_overlaps': [k for k in via_gap if k[0] < 0],
    }
    for k in ('Q20', 'U26', 'U1'):
        print(
            k,
            [
                [nearest(g.centroid), round(g.area, 4), [round(t, 3) for t in g.bounds]]
                for g in masks
                if nearest(g.centroid).startswith(k + '_')
            ][:2],
        )
    if ext == 'GTS':
        silk_gap = []
        for i, g in enumerate(masks):
            u = silk[st.nearest(g)]
            silk_gap.append((metric(u, g), key(g), loc(u, g)))
        silk_gap.sort()
        print('silk below .15', sum(k[0] < 0.14999 for k in silk_gap), silk_gap[:5], flush=True)
        data['silk_mask_under_0.15'] = [k for k in silk_gap if k[0] < 0.14999]
        data['silk_mask_min'] = silk_gap[:1]
        data['silk_outside_outline'] = sum(not board.contains(g) for g in silk)
        data['paste_apertures'] = len(paste)
        data['paste_valid_centers'] = sum(
            len(paste_tree.query(p, predicate='intersects')) == 1 for p in smd
        )
        data['mask_valid_centers'] = sum(len(tree.query(p, predicate='intersects')) == 1 for p in pts)
        data['silk_apertures_mm'] = dict(
            Counter(
                round(p.width, 6)
                for o in load('GTO').objects
                for p in o.to_primitives(unit=mm)
                if isinstance(p, (gp.Line, gp.Arc))
            )
        )
        print('silk outside', data['silk_outside_outline'])
    info[ext] = data
save('mask', info)
