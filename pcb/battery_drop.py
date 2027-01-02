"""Estimate the positive battery path from J20 to the L3 injection vias.

From the project root run python -B pcb/battery_drop.py with NumPy and
Shapely 2. The only output is pcb/exports/pcb/battery-drop.json. This is
an isothermal DC estimate for the local copper, not an ampacity rating.
"""

from collections import defaultdict
from hashlib import sha256
import json
from math import pi
from pathlib import Path

import numpy as np
from shapely import LineString, Point, Polygon, box, intersects_xy, union_all

import battery_routes
from pack_connector import LAND, board_pads


ROOT = Path(__file__).resolve().parent
PADS = ROOT / 'exports/pcb/geometry.json'
REPORT = ROOT / 'exports/pcb/battery-drop.json'
SHUNTS = ('R107', 'R108', 'R109', 'R110')
SHUNT_OHM = .010
RHO = 1.724e-8
FOIL = 35e-6
# Average through-hole plating from https://jlcpcb.com/capabilities/pcb-capabilities
PLATING = 18e-6
LENGTH = 1.6e-3
SHEET = RHO / FOIL


class Battery:
    """Collect only the local pads and the same route primitives as route_board."""

    def __init__(self):
        self.pads = {}
        self.copper = defaultdict(list)
        self.vias = []
        for c in json.loads(PADS.read_bytes())['parts']:
            ref = c['ref']
            if ref not in (*SHUNTS, 'Q20', 'U20', 'U23', 'D20', 'C100', 'C101'):
                continue
            for p in c['pads']:
                x, y = p['x'], p['y']
                x, y = x*.0254, -y*.0254
                kind, w, h, radius = p['shape']
                if kind != 'RECT' or radius or p['rotation'] % 180:
                    raise ValueError(f'Check new pad geometry for {ref}')
                a, b = w*.0127, h*.0127
                land = box(x-a, y-b, x+a, y+b)
                name = ref + '.' + p['num']
                layers = (0, 1) if p['layer'] == 12 else (0,)
                self.pads[name] = p['net'], layers, land, (x, y)
                for layer in layers:
                    self.copper[p['net'], layer].append(land)
        # Model the full source and drain mask openings as contacts, including
        # the common bus area between the individually numbered copper flashes.
        for number, coords in [
            ('2', (39.695, 156.720, 42.885, 157.225)),
            ('9', (39.795, 151.925, 44.205, 155.580)),
        ]:
            key = 'Q20.' + number
            net, layers, g, center = self.pads[key]
            shoulder = box(*coords)
            self.pads[key] = net, layers, g.union(shoulder), center
        # The through connector terminates both sides at an ideal contact.
        for num, net, x, y, shape in board_pads():
            disk = Point(x, y).buffer(LAND/2, 32)
            land = disk.envelope if shape == 'RECT' else disk
            self.pads['J20.'+num] = net, (0, 1), land, (x, y)
            for layer in (0, 1):
                self.copper[net, layer].append(land)
        battery_routes.route(self)

    def pad(self, ref, num):
        return self.pads[f'{ref}.{num}'][3]

    def fill(self, net, layer, pts):
        self.copper[net, layer-1].append(Polygon(pts))

    def line(self, net, layer, width, pts):
        self.copper[net, layer-1].append(LineString(pts).buffer(width/2))

    def via(self, net, x, y, diameter=.6, hole=.3):
        center = Point(x, y)
        self.vias.append((net, center, hole))
        # Protected output vias end at ideal L3. The unused bottom rings
        # have no load and are omitted to avoid floating grid nodes.
        layers = (0,) if net == 'VBAT_PROTECTED' else (0, 1)
        for layer in layers:
            self.copper[net, layer].append(center.buffer(diameter/2))


def potentials(edges, source, sink):
    """Solve the conductance graph at 1 A using Jacobi-preconditioned CG.

    Conductances are in multiples of one square of copper. The grounded
    sink is held at zero. Return node potentials in volts for a 1 A load.
    """
    labels, inverse = np.unique(edges[:2].astype(int).ravel(), return_inverse=True)
    a, b = inverse.reshape(2, -1)
    weight = edges[2]
    ref = np.searchsorted(labels, sink)

    def scatter(i, z):
        return np.bincount(i, z, minlength=len(labels))

    def apply(v):
        current = weight * (v[a] - v[b])
        result = scatter(a, current) - scatter(b, current)
        result[ref] = 0
        return result

    diag = scatter(a, weight) + scatter(b, weight)
    v = np.zeros(len(labels))
    rhs = np.zeros_like(v)
    rhs[np.searchsorted(labels, source)] = 1
    r = rhs.copy()
    p = r / diag
    norm = (p*r).sum()
    for _ in range(5000):
        q = apply(p)
        denom = (p*q).sum()
        if denom <= 0:
            raise ValueError('Open path or singular copper grid')
        step = norm / denom
        v += step*p
        r -= step*q
        z = r / diag
        new = (z*r).sum()
        if new < 1e-17:
            if np.max(np.abs(rhs - apply(v))) > 1e-7:
                raise ValueError('DC current balance failed')
            return dict(zip(labels[labels < 0], v[labels < 0] * SHEET))
        p = z + (new/norm)*p
        norm = new
    raise ValueError('DC solution did not converge')


def solve(board, pitch, raw):
    """Mesh each outer face and add discrete vertical and shunt resistors."""
    nets = ('VBAT_RAW',) if raw else ('SHUNT_HI', 'VBAT_PROTECTED')
    source, sink = ('J20.1', 'Q20') if raw else ('Q20', 'L3')
    shapes = [union_all([g for net in nets for g in board.copper[net, k]])
              for k in (0, 1)]
    x0, y0, x1, y1 = union_all(shapes).bounds
    x, y = np.meshgrid(np.arange(int(x0), x1+pitch, pitch),
                       np.arange(int(y0), y1+pitch, pitch))
    nodes = np.array([intersects_xy(g, x, y) for g in shapes], dtype=int)
    nodes[nodes > 0] = np.arange(1, nodes.sum()+1)
    # Grid cells are positive IDs. Negative IDs are ideal contacts,
    # shared by every cell on a land or a via barrel at the same depth.
    contacts = {sink: -1}
    links = []
    barrels = []

    def contact(name, layers, land):
        node = contacts.setdefault(name, -1-len(contacts))
        mask = intersects_xy(land, x, y)
        for k in layers:
            # Adjacent fingers overlap the common shoulder of the same terminal.
            cells = nodes[k, mask]
            if not cells.size or not ((cells > 0) | (cells == node)).all():
                raise ValueError(f'Invalid grid contact {name}')
            nodes[k, mask] = node
        return node

    for name, (net, layers, land, _) in board.pads.items():
        if net in nets:
            contact('Q20' if name.startswith('Q20.') else name, layers, land)
    for i, (net, point, hole) in enumerate(board.vias):
        if net not in nets:
            continue
        ring = point.buffer(hole/2 + .05)
        a = contact(f'top{i}', [0], ring)
        b = contacts[sink] if net == 'VBAT_PROTECTED' else contact(f'bot{i}', [1], ring)
        resistance = RHO*LENGTH / (pi * hole*1e-3 * PLATING)
        links.append((a, b, SHEET/resistance))
        barrels.append((net, a, b, resistance))
    if not raw:
        for ref in SHUNTS:
            links.append((contacts[ref+'.1'], contacts[ref+'.2'], SHEET/SHUNT_OHM))

    def neighbors(a, b):
        sel = (a != b) & (a != 0) & (b != 0)
        return np.array([a[sel], b[sel], np.ones(sel.sum())])

    edges = np.concatenate([neighbors(nodes[:, 1:], nodes[:, :-1]),
                            neighbors(nodes[:, :, 1:], nodes[:, :, :-1]),
                            np.array(links).T], axis=1)
    v = potentials(edges, contacts[source], contacts[sink])
    pins = {name: v[node] for name, node in contacts.items()}
    peak = {net: max(abs(v[a]-v[b])/r for n, a, b, r in barrels if n == net)
            for net in nets}
    return pins, peak


def estimate(board, pitch):
    inp, first = solve(board, pitch, raw=True)
    out, second = solve(board, pitch, raw=False)
    fractions = {r: (out[r+'.1'] - out[r+'.2'])/SHUNT_OHM for r in SHUNTS}
    if abs(sum(fractions.values())-1) > 1e-6:
        raise ValueError('Shunt bank current does not sum to the input')
    shunt_loss = sum(f*f * SHUNT_OHM for f in fractions.values())
    copper = inp['J20.1'] + out['Q20'] - shunt_loss
    sense = out['U23.3'] - out['U23.4']
    cases = []
    for current in (12.2, 15.0):
        cases.append(dict(
            input_A=current,
            copper_drop_mV=round(1000*current*copper, 3),
            copper_loss_W=round(current**2*copper, 4),
            shunt_loss_W=round(current**2*shunt_loss, 4),
            sense_mV=round(1000*current*sense, 3),
            shunt_A={r: round(f*current, 4) for r, f in fractions.items()},
            peak_via_A={n: round(f*current, 4) for n, f in (first | second).items()}))
    return dict(grid_mm=pitch,
                J20_to_Q20_mOhm=round(1000*inp['J20.1'], 5),
                Q20_to_L3_with_shunts_mOhm=round(1000*out['Q20'], 5),
                copper_and_vias_only_mOhm=round(1000*copper, 5),
                U23_sensed_mOhm=round(1000*sense, 5), cases=cases)


def main():
    board = Battery()
    fine, coarse = (estimate(board, pitch) for pitch in (.1, .125))
    key = 'copper_and_vias_only_mOhm'
    report = dict(
        reproduce='python -B pcb/battery_drop.py',
        dependencies=['Python >=3.9', 'NumPy', 'Shapely >=2'],
        inputs_sha256={p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest()
                       for p in (PADS, ROOT/'pack_connector.py', ROOT/'battery_routes.py', ROOT/'battery_drop.py')},
        assumptions=dict(copper_ohm_m=RHO, outer_copper_um=35, via_plating_um=18,
                         via_length_mm=1.6, each_shunt_mOhm=10, temperature_C=20),
        scope=[
            '오른쪽 뒤의 XT60PB-M 양극부터 Q20 소스까지, Q20 드레인부터 션트를 거쳐 L3 주입 비아까지 계산한다.',
            '두 외층의 동박을 정사각형 저항망으로 근사한다. 비아 홀 지름은 배선 원본을 따르고 L3까지의 길이도 기판 전체 두께로 잡는다.',
            '각 패드와 Q20의 소스끼리, 드레인끼리, L3는 각각 등전위로 본다. 제어 회로와 검출 입력의 소비 전류는 무시한다.',
            'Q20 내부, L3 분배, 접지 귀환, 접촉부와 배선 하네스의 손실은 제외한다. 동박 손실에는 션트 저항의 발열이 포함되지 않는다.',
            '회로 설계 원본의 직류 추정치다. 제작 공차, 과도 응답, 온도 상승과 연속 허용 전류는 시제품으로 확인한다.'
        ],
        result=fine,
        mesh_check=dict(grid_mm=coarse['grid_mm'], copper_and_vias_only_mOhm=coarse[key],
                        difference_percent=round(abs(coarse[key]/fine[key]-1)*100, 3)))
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())


if __name__ == '__main__':
    main()
