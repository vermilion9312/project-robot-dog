"""Rebuild the connected copper regions in the original EasyEDA export."""

from core import D, Point, gp, layers, load, mm, npth, objs, union_all

for layer in layers:
    raw = list(objs(layer))
    width = min(
        p.width
        for o in load(layer).objects
        for p in o.to_primitives(unit=mm)
        if isinstance(p, (gp.Line, gp.Arc))
    )
    # A drill-only aperture must not have any surviving copper flash.
    for x, y, d in npth:
        assert not any(g.contains(Point(x, y)) for g in raw), (layer, x, y)
    merged = union_all(raw)
    print(layer, 'min plot line', width, 'area', round(merged.area, 3), flush=True)
    (D / (layer + '.wkb')).write_bytes(merged.wkb)
