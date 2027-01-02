"""Emit unambiguous positive and negative plane contours for the G1 and G2 Gerbers.

EasyEDA emits holes connected by pairs of coincident opposite strokes inside
a G36 polygon. Retain every boundary, the file's exact grid and all the
subsequent outline strokes, vias and pads. Reparse the result before use.
"""

import re
from collections import Counter

from gerbonara.rs274x import GerberFile
from gerbonara.utils import MM
from shapely import Polygon


def contour(ring):
    # Coordinates in this EasyEDA metric 4.6 file are integer nanometres.
    commands = ['G36*']
    for index, (x, y) in enumerate(ring.coords):
        u, v = round(1e6 * x), round(1e6 * y)
        if (u / 1e6, v / 1e6) != (x, y):
            raise ValueError('Plane split requires a new coordinate')
        commands.append(f'G01X{u}Y{v}D0{1 if index else 2}*')
    commands.append('G37*')
    return '\n'.join(commands)


def region(obj):
    if type(obj).__name__ != 'Region':
        raise ValueError('Expected initial plane regions')
    (poly,) = obj.to_primitives(unit=MM)
    if any(poly.arc_centers):
        raise ValueError('Curved contours require a different export')
    return Polygon(poly.outline), poly.polarity_dark


def verify_edges(raw, plane):
    """Keep every boundary segment exactly, excluding retraced and zero-length edges."""

    def edges(ring):
        xy = list(ring.coords)
        return [(a, b) for a, b in zip(xy, xy[1:]) if a != b]

    source = Counter(edges(raw.exterior))
    if any(n != 1 for n in source.values()):
        raise ValueError('Repeated directed plane edge')
    expected = Counter(tuple(sorted((a, b))) for a, b in source if (b, a) not in source)
    actual = Counter(
        tuple(sorted(edge))
        for ring in (plane.exterior, *plane.interiors)
        for edge in edges(ring)
    )
    if expected != actual:
        raise ValueError('Plane split introduced or lost a boundary segment')


def separate(raw):
    src = raw.decode('ascii')
    if '%FSLAX46Y46*%' not in src or '%MOMM*%' not in src:
        raise ValueError('Unexpected Gerber format')
    objs = GerberFile.from_string(src).objects
    n = sum(type(o).__name__ == 'Region' for o in objs)
    expected = {'G04 Layer: InnerLayer1*': 1, 'G04 Layer: InnerLayer2*': 3}
    if n != expected.get(src.splitlines()[0]) or src.count('G36*') != n or src.count('G37*') != n:
        raise ValueError('Unexpected layer or plane zone count')
    start, end = src.index('G36*'), src.rindex('G37*') + 4
    if not re.fullmatch(rf'(?:G36\*\s*(?:G01X-?\d+Y-?\d+D0[12]\*\s*)+G37\*\s*){{{n}}}', src[start:end]):
        raise ValueError('Unrecognized plane commands')
    commands = []
    copper = Polygon()
    for o in objs[:n]:
        shape, dark = region(o)
        if not dark:
            raise ValueError('Expected positive copper')
        plane = shape.buffer(0)
        if plane.geom_type != 'Polygon' or not plane.is_valid or plane.is_empty:
            raise ValueError('Invalid pour')
        verify_edges(shape, plane)
        # Do not remove any copper from a previously written plane.
        if not copper.disjoint(Polygon(plane.exterior)):
            raise ValueError('Nested planes')
        copper = copper.union(plane)
        commands.append(contour(plane.exterior))
        if plane.interiors:
            commands.append('%LPC*%')
            commands.extend(contour(r) for r in plane.interiors)
            commands.append('%LPD*%')
    result = src[:start] + '\n'.join(commands) + src[end:]
    plotted = GerberFile.from_string(result).objects
    rebuilt = Polygon()
    count = result.count('G36*')
    for obj in plotted[:count]:
        ring, dark = region(obj)
        if not ring.is_valid:
            raise ValueError('Invalid output ring')
        rebuilt = rebuilt.union(ring) if dark else rebuilt.difference(ring)
    if not copper.equals(rebuilt) or not copper.symmetric_difference(rebuilt).is_empty:
        raise ValueError('Plane copper mismatch')
    if len(objs) - n != len(plotted) - count or any(
        not o.polarity_dark or str(o) != str(p) for o, p in zip(plotted[count:], objs[n:])
    ):
        raise ValueError('Plane stroke or land changed')
    return result.encode('ascii')
