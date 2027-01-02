"""Overlay nominal library contacts with actual exposed GTL and combined paste.

Run in a CAM working copy after copper.py. This calculation is independent
of JLCDFM and has no ability to waive or reclassify an online finding.
"""

import csv

import shapely as sh
from shapely.affinity import rotate, translate

from core import D, MM, objs, pins, pth, root

# Local bounds in mil, measured on the library footprint's contact layer 50.
# Origin and rotation refer to the inspection CPL, not the EDA body centre.
Q20 = {
    '1': (-108.545, -85.719, -91.223, -54.617),
    '2': (-58.545, -85.719, -41.223, -54.617),
    '3': (-8.545, -85.719, 8.777, -54.617),
    '4': (41.455, -85.719, 58.777, -54.617),
    '5': (41.455, 134.755, 58.777, 156.409),
    '6': (-8.545, 134.755, 8.777, 156.409),
    '7': (-58.545, 134.755, -41.223, 156.409),
    '8': (-108.545, 134.755, -91.223, 156.409),
    '9': (-104.608, -7.521, 54.84, 134.211),
    '1-3': (-112.405, -75.468, 13.579, -54.602),
}
RPA = {
    '1': (-34.464, -56.598, -24.622, -40.85),
    '2': (-14.764, -56.598, -4.922, -40.85),
    '3': (4.916, -56.598, 14.758, -40.85),
    '4': (24.586, -56.598, 34.428, -40.85),
    '5': (43.308, -39.077, 59.056, -29.235),
    '6': (.002, 12.107, 59.057, 21.949),
    '7': (43.308, 31.789, 59.056, 41.631),
    '8': (19.687, 47.714, 19.687, 31.967, -59.053, 31.967, -59.053, 47.714,
          -34.25, 47.714, -34.25, 61.494, -24.801, 61.494, -24.801, 47.714,
          -14.565, 47.714, -14.565, 61.494, -5.116, 61.494, -5.116, 47.714,
          5.12, 47.714, 5.12, 61.494, 14.569, 61.494, 14.569, 47.714),
    '9': (-59.051, -13.684, 19.689, 2.064),
    '10': (-59.052, -39.077, -43.304, -29.235),
}


def overlay():
    copper = sh.from_wkb((D / 'GTL.wkb').read_bytes())
    exposed = copper.intersection(sh.union_all(list(objs('GTS'))))
    apertures = list(objs('GTP'))
    paste_tree = sh.STRtree(apertures)
    drills = sh.union_all([sh.Point(x, y).buffer(d / 2) for x, y, d in pth])
    cpl = D / 'JLCDFM_CPL_v0.9.7.csv'
    if not cpl.is_file():
        cpl = root / 'exports/smt-dfm' / cpl.name
    seen = set()
    with cpl.open(encoding='utf-8-sig') as handle:
        for rec in csv.DictReader(handle):
            ref = rec['Designator']
            if ref not in ('Q20', 'U26', 'U27', 'U28', 'U29'):
                continue
            assert rec['Layer'] == 'Top' and ref not in seen
            seen.add(ref)
            dx, dy = [float(rec[field].removesuffix('mm')) for field in ('Mid X', 'Mid Y')]
            for pin, bounds in (Q20 if ref == 'Q20' else RPA).items():
                v = [x * MM for x in bounds]
                model = sh.box(*v) if len(v) == 4 else sh.Polygon(zip(v[::2], v[1::2]))
                g = translate(rotate(model, float(rec['Rotation']), origin=(0, 0)), dx, dy)
                actual = pins[ref + '_' + pin.split('-')[0]]
                assert g.distance(sh.Point(actual[2] * MM, actual[3] * MM)) < .4, (ref, pin)
                # Compare the nine combinations of ±50 um or zero relative
                # translation. This is a sensitivity check, not a yield model.
                ids = paste_tree.query(g, predicate='dwithin', distance=.075)
                windows = [apertures[i] for i in ids]
                paste = sh.union_all(windows)
                ratios = [p.area / (p.length * .10) for p in windows]
                overlaps = [
                    paste.intersection(translate(g, x, y)).area / g.area
                    for x in (-.05, 0, .05) for y in (-.05, 0, .05)
                ]
                yield dict(
                    ref=ref, model_contact=pin,
                    x_mm=round(g.centroid.x, 4), y_mm=round(g.centroid.y, 4),
                    lead_area_mm2=round(g.area, 4),
                    exposed_copper_pct=round(100 * exposed.intersection(g).area / g.area, 2),
                    total_stencil_pct=round(100 * paste.intersection(g).area / g.area, 2),
                    min_stencil_pct_9_offsets=round(100 * min(overlaps), 2),
                    min_aperture_area_ratio_100um=round(min(ratios), 4),
                    nearest_drill_mm=round(g.distance(drills), 4),
                )


if __name__ == '__main__':
    contacts = list(overlay())
    assert len(contacts) == 50
    with (D / 'contact-check.csv').open('w', encoding='utf-8-sig', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(contacts[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(contacts)
