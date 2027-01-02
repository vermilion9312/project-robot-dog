"""MG125-J read-only DXF import and assembly checks. Top view in mm, head up."""
import argparse
import hashlib
import json
from math import atan, atan2, cos, degrees, hypot, pi, radians, sin
from pathlib import Path

import ezdxf
import numpy as np
from shapely.geometry import Point, Polygon, box


cad = Path(__file__).resolve().parents[1] / 'cad/PA4-L-MG125-J'
source = cad / 'PCB-168x90.dxf'
source_sha256 = hashlib.sha256(source.read_bytes()).hexdigest()
thickness = 1.6


def xy(X, Y):
    """DXF X forward, Y left -> PCB from top-left, x right and y rearward."""
    return [45.0 - float(Y), 168.0 - float(X)]


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_dxf(path):
    doc = ezdxf.readfile(path)
    audit = doc.audit()
    check(not audit.has_errors and not audit.has_fixes and doc.units == 4, 'Invalid mm DXF')
    model = doc.modelspace()
    edge, = model.query('LWPOLYLINE[layer=="BOARD_OUTLINE"]')
    check(edge.closed and len(model) == 11, 'Unexpected DXF entities')
    # Reflection reverses the signed DXF bulge. For a Y-up EDA file negate it again.
    points = [[*xy(u, v), -float(b)] for u, v, b in edge.get_points('xyb')]
    circles = []
    for layer, count, dia in [('M3_NPTH', 8, 3.56), ('POST_NPTH', 2, 13.)]:
        items = model.query(f'CIRCLE[layer=="{layer}"]')
        check(len(items) == count, layer)
        for c in items:
            x, y, z = c.dxf.center
            check(z == 0 and abs(c.dxf.radius * 2 - dia) < 1e-6, layer)
            circles.append([*xy(x, y), c.dxf.radius * 2])
    check(len(points) == 16 and sum(b != 0 for _, _, b in points) == 4, 'Notch geometry')
    return points, circles


def flatten(points, steps=12):
    """Linear display outline. Use vertices (including bulges) for exact arcs."""
    result = []
    for (x, y, bulge), (u, v, _) in zip(points, points[1:] + points[:1]):
        result.append([x, y])
        if not bulge:
            continue
        angle = 4 * atan(bulge)
        s = (1 - bulge**2) / (4 * bulge)
        cx, cy = (x + u) / 2 - s * (v - y), (y + v) / 2 + s * (u - x)
        r, start = hypot(x - cx, y - cy), atan2(y - cy, x - cx)
        check(abs(r - 1) < 1e-8 and abs(degrees(angle) - 90) < 1e-8, 'Expected R1')
        check(r * (1 - cos(angle / (2 * steps))) < .005, 'Arc resolution')
        for i in range(1, steps):
            a = start + angle * i / steps
            result.append([round(cx + r * cos(a), 8), round(cy + r * sin(a), 8)])
    return result


vertices, holes = read_dxf(source)
outline = flatten(vertices)
board = Polygon(outline)
check(board.is_valid and board.bounds == (0., 0., 90., 168.), 'DXF outer bounds')
area = 168 * 90 - 2 * 18 * 6 + 4 - pi - sum(pi * (d / 2)**2 for x, y, d in holes)
check(abs(board.area - (168 * 90 - 216 + 4 - pi)) < .01, 'DXF arc direction')
front = box(0, 0, 90, 73)
neck = board.intersection(box(0, 73, 90, 79))
rear = box(0, 79, 90, 168)
# M3: Ø8 top / Ø9 bottom access from the drawing. Posts: 0.5 mm added margin.
keepouts = [[x, y, 4. if d == 3.56 else 7.] for x, y, d in holes]
bottom_keepouts = [[x, y, 4.5 if d == 3.56 else 7.] for x, y, d in holes]


def frame_mesh(raw, name):
    """Read one body at a time from the CAD team's exported frame snapshot."""
    i = raw.index(('{"name":"' + name + '","material":').encode())
    j = raw.find(b'{"name":"', i + 1)
    obj = json.JSONDecoder().raw_decode(raw[i:j if j >= 0 else None].decode('utf8'))[0]
    p = np.asarray(obj['positions'], dtype=float).reshape(-1, 3)
    p[:, [0, 1]] = [45., 134.] - p[:, [1, 0]]
    p[:, 2] -= 5.6
    indices = [t for face in obj['faces'] for t in face['triangles']]
    return p[np.asarray(indices).reshape(-1, 3)]


def verify_frame(raw, bodies):
    board_body, = [b for b in bodies if b['name'] == 'PCB_Unified']
    check(board_body['closed'] and abs(board_body['volume_mm3'] - area * thickness) < .001,
          'PCB solid volume')
    bolts = json.loads((cad/'evidence/frame-fasteners.json').read_bytes())['bolts']
    axes = [xy(b['top'][0]+34, b['top'][1]) for b in bolts if b['id'].startswith('B_PCB')]
    check(sorted(axes) == sorted(p[:2] for p in holes[:8]), 'PCB screw axes')
    tris = frame_mesh(raw, 'PCB_Unified')
    walls = np.unique(tris[np.ptp(tris[:, :, 2], axis=1) > 1e-6].reshape(-1, 3), axis=0)
    for z in (-thickness, 0):
        rim = walls[np.isclose(walls[:, 2], z, atol=1e-5), :2]
        for x, y, d in holes:
            hit = np.abs(np.linalg.norm(rim - [x, y], axis=1) - d / 2) < .002
            check(np.count_nonzero(hit) >= 8, f'CAD hole at {x},{y}')
            rim = rim[~hit]
        check(max(board.boundary.distance(Point(p)) for p in rim) < .005, 'CAD vs DXF outline')


def touches(triangles, lo, hi):
    """Triangle vs box, after filtering on the three Cartesian axes."""
    if not len(triangles):
        return False
    tri = triangles - (hi + lo) / 2
    edges = np.roll(tri, -1, axis=1) - tri
    axes = np.concatenate([np.cross(edges[:, :1], edges[:, 1:2])] +
                          [np.cross(edges, axis) for axis in np.eye(3)], axis=1)
    proj = tri @ axes.transpose(0, 2, 1)
    radii = np.abs(axes) @ ((hi - lo) / 2)
    separated = (proj.min(axis=1) > radii + 1e-9) | (proj.max(axis=1) < -radii - 1e-9)
    return bool((~separated.any(axis=1)).any())


def check_boxes(raw, bodies, envelopes):
    """Check AABBs (x0,y0,z0,x1,y1,z1) relative to the PCB top against frame triangles."""
    result = []
    bounds = {k: (np.asarray(v[:3]), np.asarray(v[3:])) for k, v in envelopes.items()}
    if not bounds:
        return result
    lower = np.min([lo for lo, _ in bounds.values()], axis=0)
    upper = np.max([hi for _, hi in bounds.values()], axis=0)
    for b in bodies:
        name = b['name']
        # The mech model uses boxes as examples for components on this PCB.
        if name.startswith('PCB_'):
            continue
        x, y, z = b['bbox']['min']
        u, v, w = b['bbox']['max']
        if np.any([45-y, 134-x, w-5.6] < lower) or np.any([45-v, 134-u, z-5.6] > upper):
            continue
        tris = frame_mesh(raw, name)
        t0, t1 = tris.min(axis=1), tris.max(axis=1)
        pick = (t1 >= lower).all(axis=1) & (t0 <= upper).all(axis=1)
        tris, t0, t1 = tris[pick], t0[pick], t1[pick]
        for ref, (lo, hi) in bounds.items():
            mask = (t1 >= lo).all(axis=1) & (t0 <= hi).all(axis=1)
            if touches(tris[mask], lo, hi):
                result.append([ref, name])
    return result


def extent(part):
    """Return top housing rectangle, allowing for 5267 offset from the pad row."""
    x, y, w, h = (float(part[k]) for k in ('x', 'y', 'w', 'h'))
    a = float(part['a']) % 360
    check(a in (0, 90, 180, 270), f"Non-orthogonal component {part['ref']}")
    code = str(part['pkg']) + ' ' + str(part['mpn'])
    molex = part['ref'].startswith('J') and ('5267' in code or '220350' in code)
    if molex:
        x += .65 * sin(radians(a))
        y += .65 * cos(radians(a))
        w = max(w, (len(part['nets']) - 1) * 2.5 + 4.9)
        h = max(h, 4.9)
    if a % 180:
        w, h = h, w
    return box(x-w/2, y-h/2, x+w/2, y+h/2), molex


def check_parts(raw, bodies, parts):
    errors, rear_tall, boxes, housings = [], [], {}, {}
    for p in parts:
        ref = p['ref']
        shape, molex = extent(p)
        x0, y0, x1, y1 = shape.bounds
        z = float(p['z'])
        if not board.covers(shape):
            errors.append([ref, 'outside board'])
        for x, y, r in keepouts:
            if shape.distance(Point(x, y)) < r - 1e-6:
                errors.append([ref, f'keepout {x} {y}'])
        if shape.intersection(neck).area > 1e-6:
            errors.append([ref, 'neck zone'])
        if y1 > 79 and z > 6.5:
            rear_tall.append(ref)
        for other, rect in housings.items():
            if rect.intersects(shape) and rect.intersection(shape).area > 1e-6:
                errors.append([ref, other, 'body overlap'])
        housings[ref] = shape
        if z > 0:
            boxes[ref] = (x0, y0, 0, x1, y1, z)
        if molex:
            # Reserve space for the mated harness above the connector.
            boxes[ref + '_plug'] = (x0-1, y0-1, 0, x1+1, y1+1, max(z, 35.))
        if p['pkg']=='XT60PB-M':
            import pack_connector
            check(ref=='J20' and (p['x'],p['y'],p['a'])==(pack_connector.X,pack_connector.Y,pack_connector.ANGLE),'Pack pose')
            boxes.update(pack_connector.envelopes())
            x0,y0,_,x1,y1,_=boxes['J20_tail']
            if any(box(x0,y0,x1,y1).distance(Point(u,v))<r for u,v,r in bottom_keepouts):
                errors.append([ref,'underside keepout'])
        if ref == 'JP1':
            # 2.54 mm shunt incl. pull tab and installation clearance.
            check(p['a']==270 and (p['x'],p['y'])==(19.7,51.4),'JP1 pose')
            x, y = p['x'], p['y']
            boxes['JP1_plug'] = (x-2.0,y-3.5,0,x+2.0,y+3.5,16.)
            boxes['JP1_tail'] = (x-1.3,y-2.6,-thickness-3,x+1.3,y+2.6,-thickness)
            if any(box(x-1.3,y-2.6,x+1.3,y+2.6).distance(Point(u,v))<r for u,v,r in bottom_keepouts):
                errors.append([ref, 'underside keepout'])
        if molex or p['pkg'] == 'POWER2':
            # Underside solder tails. POWER2 has 2.6 mm holes, 6 mm pitch.
            dx, dy = ((len(p['nets']) - 1) * 1.25 + 1.35, 1.3) if molex else (5.45, 2.55)
            if p['a'] % 180:
                dx, dy = dy, dx
            x, y = p['x'], p['y']
            tail = box(x-dx, y-dy, x+dx, y+dy)
            if any(tail.distance(Point(u, v)) < r for u, v, r in bottom_keepouts):
                errors.append([ref, 'underside keepout'])
            boxes[ref + '_tail'] = (x-dx, y-dy, -thickness-3, x+dx, y+dy, -thickness)
    if 'JP1_plug' in boxes:
        left,top,_,right,bottom,_=boxes['JP1_plug']
        for ref, shape in housings.items():
            if ref!='JP1' and box(left,top,right,bottom).intersects(shape):
                errors.append([ref,'JP1 cap clearance'])
    contacts=check_boxes(raw,bodies,boxes)
    stowed=[]
    if 'J20_plug' in boxes:
        # BAT_XT60 is the same cable connector shown loose in the CAD.
        # Record its parked position explicitly, then check the mated pose.
        stowed=[c for c in contacts if c[1]=='BAT_XT60']
        contacts=[c for c in contacts if c not in stowed]
        plugs={r:box(v[0],v[1],v[3],v[4]) for r,v in boxes.items() if r.endswith('_plug')}
        from itertools import combinations
        pairs=[(a,b,round(u.distance(v),3)) for (a,u),(b,v) in combinations(plugs.items(),2)]
        for a,b,gap in pairs:
            if gap<=0:errors.append([a,b,'plug clearance'])
    else:pairs=[]
    return dict(parts=len(parts), envelope_errors=errors, rear_over_6_5_mm=rear_tall,
                stowed_plug_intersections=stowed, closest_plugs_mm=min(pairs,key=lambda t:t[2],default=None),
                mating_checks=sum(k.endswith('_plug') for k in boxes),
                solder_tail_checks=sum(k.endswith('_tail') for k in boxes),
                frame_contacts=contacts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parts', type=Path, help='component placement JSON')
    args = parser.parse_args()
    evidence = cad/'evidence'
    raw = (evidence/'frame.json').read_bytes()
    bodies = json.loads((evidence/'frame-inspect.json').read_bytes())['bodies']
    verify_frame(raw, bodies)
    report = dict(dxf_sha256=source_sha256, frame_sha256=hashlib.sha256(raw).hexdigest(),
                  area_mm2=round(area, 5), mount_holes=8, post_holes=2, r1_arcs=4)
    if args.parts:
        data = json.loads(args.parts.read_text(encoding='utf-8-sig'))
        parts = data.get('parts', data) if isinstance(data, dict) else data
        if isinstance(parts, dict):
            parts = [dict(p, ref=k) for k, p in parts.items()]
        report.update(check_parts(raw, bodies, parts))
    print(json.dumps(report, indent=2))
    if report.get('envelope_errors') or report.get('frame_contacts'):
        raise SystemExit(1)
