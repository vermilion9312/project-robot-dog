import json
import math
import re
import zipfile
from pathlib import Path

import shapely as sh
from shapely import LineString, Point, Polygon, STRtree, union_all
from shapely.affinity import rotate, translate
from shapely.ops import nearest_points

D = Path(__file__).parent
root = D.parents[1]
MM = 0.0254
import warnings

from gerbonara import graphic_primitives as gp
from gerbonara.rs274x import GerberFile
from gerbonara.utils import MM as mm

warnings.filterwarnings('ignore', category=SyntaxWarning)
z = zipfile.ZipFile(D / 'Gerber.zip')


def load(ext):
    return GerberFile.from_string(
        z.read(next(n for n in z.namelist() if n.endswith('.' + ext))).decode()
    )


Q = 44


def points(p):
    a = (p.x1, p.y1)
    b = (p.x2, p.y2)
    if isinstance(p, gp.Line):
        return [a, b]
    start = math.atan2(p.y1 - p.cy, p.x1 - p.cx)
    end = math.atan2(p.y2 - p.cy, p.x2 - p.cx)
    sign = -1 if p.clockwise else 1
    angle = sign * ((sign * (end - start)) % (math.pi * 2) or 2 * math.pi)
    r = math.dist(a, (p.cx, p.cy))
    assert abs(math.dist(b, (p.cx, p.cy)) - r) < 0.001
    n = max(2, math.ceil(abs(angle) * max(2 * Q / math.pi, math.sqrt(r / 0.0004))))
    return (
        [a]
        + [
            (p.cx + r * math.cos(start + angle * i / n), p.cy + r * math.sin(start + angle * i / n))
            for i in range(1, n)
        ]
        + [b]
    )


def draw(p):
    if isinstance(p, gp.Circle):
        return Point(p.x, p.y).buffer(p.r, quad_segs=Q * 2)
    if isinstance(p, gp.ArcPoly):
        poly = Polygon(
            p.approximate_arcs(max_error=0.00005).outline if any(p.arc_centers) else p.outline
        )
        return poly if poly.is_valid else poly.buffer(0)
    if isinstance(p, gp.Rectangle):
        return translate(
            rotate(
                sh.box(-p.w / 2, -p.h / 2, p.w / 2, p.h / 2), p.rotation, origin=(0, 0), use_radians=True
            ),
            p.x,
            p.y,
        )
    return LineString(points(p)).buffer(p.width / 2, quad_segs=Q)


def objs(ext):
    for o in load(ext).objects:
        ps = list(o.to_primitives(unit=mm))
        assert all(p.polarity_dark for p in ps)
        yield draw(ps[0]) if len(ps) == 1 else union_all([draw(p) for p in ps])


def drills(name):
    src = z.read('Drill_' + name + '.DRL').decode()
    assert 'METRIC' in src and 'G90' in src
    tools = dict(re.findall(r'^(T\d+)C([.0-9]+)', src, re.M))
    for line in src.splitlines():
        if line in tools:
            d = float(tools[line])
        if line.startswith('X'):
            x, y = map(float, line[1:].split('Y'))
            yield (x, y, d)


pth = list(drills('PTH_Through'))
via = list(drills('PTH_Through_Via'))
npth = list(drills('NPTH_Through'))
assert set(via) < set(pth)
pins = {p[1]: p for p in json.loads(z.read('FlyingProbeTesting.json'))['pins']['rows']}
names = list(pins)
pts = [Point(v[2] * MM, v[3] * MM) for v in pins.values()]


def toxy(p):
    return [round(p.x, 4), round(-p.y, 4)]


pttree = STRtree(pts)


def nearest(p):
    return names[pttree.nearest(p)]


def key(g):
    return [nearest(g.centroid), toxy(g.centroid)]


outline = []
cutouts = {}
for o in load('GKO').objects:
    prim = next(iter(o.to_primitives(unit=mm)))
    if isinstance(prim, gp.Arc) and math.hypot(prim.x1 - prim.cx, prim.y1 - prim.cy) > 5:
        center = (
            round(prim.cx, 6),
            round(prim.cy, 6),
            round(2 * math.hypot(prim.x1 - prim.cx, prim.y1 - prim.cy), 6),
        )
        cutouts.setdefault(center, []).append(prim)
        continue
    seg = points(next(iter(o.to_primitives(unit=mm))))
    if outline:
        assert outline[-1] == seg[0]
    outline += seg if not outline else seg[1:]
assert outline[0] == outline[-1]
board = Polygon(outline)
assert board.is_valid
layers = ['GTL', 'G1', 'G2', 'GBL']


def save(name, data):
    (D / (name + '.json')).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')


def pairs(gs, d):
    for i, j in STRtree(gs).query(gs, predicate='dwithin', distance=d).T:
        if i < j:
            yield i, j


def metric(a, b):
    return round(float(a.distance(b)), 5)


def loc(a, b):
    return [toxy(p) for p in nearest_points(a, b)]


assert set(cutouts) == {(35.0, -82.5, 13.0), (55.0, -82.5, 13.0)}
for key0, vv in cutouts.items():
    a, b = vv
    assert a.clockwise == b.clockwise and a.x1 == b.x2 and a.y1 == b.y2 and a.x2 == b.x1 and a.y2 == b.y1
    assert round(math.hypot(a.x1 - a.x2, a.y1 - a.y2), 6) == 13.0
    npth.append(key0)
assert len(npth) == 12
