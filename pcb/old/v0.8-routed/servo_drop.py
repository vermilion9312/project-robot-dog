"""Check the four 6 V branches. Run python -B pcb/servo_drop.py.

Only the released routing inputs and battery_drop's sheet solver are needed.
Widths are measured on nominal copper polygons, before fabrication tolerances.
"""
from collections import defaultdict
from hashlib import sha256
import json
from math import pi
from pathlib import Path

import numpy as np
from shapely import LineString, Point, Polygon, box, contains_xy, union_all

from battery_drop import FOIL, LENGTH, PADS, PLATING, RHO, SHEET, potentials
import servo_routes

ROOT = Path(__file__).resolve().parent
REPORT = ROOT / 'exports/pcb/servo-drop.json'
LOAD = 4.2
LEGS = ('FL', 'FR', 'RL', 'RR')


class Branches:
    """Replay the route with the actual land geometry and hole positions."""

    def __init__(self):
        self.pads = {}
        self.vias = defaultdict(list)
        self.copper = defaultdict(list)
        for part in json.loads(PADS.read_bytes())['parts']:
            ref = part['ref']
            for p in part['pads']:
                net = p['net']
                if not (net.startswith('SERVO_6V_') or net.endswith(('_VREG', '_SW'))
                        or ref in ('J21', 'J22', 'J23', 'J24')):
                    continue
                x, y = p['x'], p['y']
                if ref in servo_routes.flips:
                    x, y = 2*part['x']-x, 2*part['y']-y
                x, y = x*.0254, -y*.0254
                shape, w, h, radius = p['shape']
                if shape != 'RECT' or radius or abs(p['rotation']/90 - round(p['rotation']/90)) > .001:
                    raise ValueError(f'Review pad shape {ref}')
                if round(p['rotation']/90) % 2:
                    w, h = h, w
                a, b = w*.0127, h*.0127
                land = box(x-a, y-b, x+a, y+b)
                self.pads[ref+'.'+p['num']] = net, land, (x, y)
                self.copper[net, 1].append(land)
        servo_routes.route(self)
        self.metal = {k: union_all(parts) for k, parts in self.copper.items()}

    def pad(self, ref, num):
        return self.pads[f'{ref}.{num}'][2]

    def fill(self, net, layer, pts):
        self.copper[net, layer].append(Polygon(pts))

    def line(self, net, layer, width, pts):
        self.copper[net, layer].append(LineString(pts).buffer(width/2))

    def via(self, net, x, y, diameter=.6, hole=.3):
        point = Point(x, y)
        self.vias[net].append((point, hole))
        for layer in (1, 2):
            self.copper[net, layer].append(point.buffer(diameter/2))


def solve(board, a, b, pitch, include_bottom=False):
    """1 A between two ideal contacts. Every grid edge is one copper square."""
    net, start, _ = board.pads[a]
    end_net, end, _ = board.pads[b]
    if net != end_net:
        raise ValueError(f'{a} and {b} are on different nets')
    sheets = [board.metal[net, 1]]
    if include_bottom:
        sheets.append(board.metal[net, 2])
    x0, y0, x1, y1 = union_all(sheets).bounds
    x = np.arange(x0+.1*pitch, x1, pitch)[None, :]
    y = np.arange(y0+.1*pitch, y1, pitch)[:, None]
    nodes = np.array([contains_xy(s, x, y) for s in sheets], dtype=int)
    nodes[nodes > 0] = np.arange(1, nodes.sum()+1)
    for node, land in ((-1, start), (-2, end)):
        mask = contains_xy(land, x, y)
        if not mask.any() or not (nodes[0, mask] > 0).all():
            raise ValueError(f'Invalid grid contact for {a} to {b}')
        nodes[0, mask] = node
    links = []
    for i, (point, hole) in enumerate(board.vias[net]):
        if not include_bottom:
            nodes[0, contains_xy(point.buffer(hole/2), x, y)] = 0
            continue
        # Each via rim is equipotential on its own side, joined by the barrel.
        rim = contains_xy(point.buffer(hole/2+.05), x, y)
        if not rim.any() or not (nodes[:, rim] > 0).all():
            raise ValueError(f'Invalid via contact on {net}')
        u, v = -3-2*i, -4-2*i
        nodes[0, rim], nodes[1, rim] = u, v
        barrel = RHO*LENGTH / (pi * hole*1e-3 * PLATING)
        links.append((u, v, SHEET/barrel))

    def edges(first, second):
        use = (first != second) & (first != 0) & (second != 0)
        return np.array([first[use], second[use], np.ones(use.sum())])

    grid = [edges(nodes[:, 1:], nodes[:, :-1]), edges(nodes[:, :, 1:], nodes[:, :, :-1])]
    if links:
        grid.append(np.array(links).T)
    voltage = potentials(np.concatenate(grid, axis=1), -1, -2)
    peak = max((abs(voltage[u]-voltage[v])*g/SHEET for u, v, g in links), default=0.)
    return voltage[-1], peak*LOAD


def measure(board, i, leg):
    """Named local cross sections, not a claim of global minimum width."""
    sections = {}
    x, y = board.pad(f'U{25+i}', 6)
    x, y = round(x-.37, 2), round(y-.85, 2)
    sw, reg, post = leg+'_SW', leg+'_VREG', 'SERVO_6V_'+leg

    def section(name, net, cx, cy, dx, dy, layer=1):
        # Pick just the span containing the probe, excluding other arms of a U.
        probe = LineString([(cx-20*dx, cy-20*dy), (cx+20*dx, cy+20*dy)])
        result = board.metal[net, layer].intersection(probe)
        spans = getattr(result, 'geoms', [result])
        span, = [s for s in spans if s.distance(Point(cx, cy)) < 1e-6]
        ends = [span.coords[0], span.coords[-1]]
        if min(Point(p).distance(Point(cx, cy)) for p in ends) >= 19:
            raise ValueError(f'Probe too short for {name}')
        for pt, hole in board.vias[net]:
            if span.distance(pt) <= hole/2:
                raise ValueError(f'Drill in section {name}')
        sections[name] = dict(net=net, layer='Top' if layer == 1 else 'Bottom',
                              width_mm=round(span.length, 3),
                              ends_mm=[[round(t, 4) for t in p] for p in ends])

    section('switch_land', sw, x+.37, y+.35, 1, 0)
    section('switch_escape', sw, x+.2675, y+2.035, .455, -.17)
    section('switch_to_coil', sw, x+.50, y+3.20, 1, 0)
    section('coil_output', reg, x+4.36, y+6.30, 1, 0)
    section('capacitor_bend', reg, x-2.50, y+14, 0, 1)
    if leg == 'RL':
        section('capacitor_bypass', reg, x-2.50, y+14, 0, 1, layer=2)
    if i % 2:
        section('left_fuse_feed', reg, x-7.10, y+12.70, 1, 0)
    else:
        section('right_fuse_feed', reg, x+10.00, y+9.45, 0, 1)
    fx, fy = board.pad(f'F{i}', 2)
    sign = -1 if i % 2 else 1
    section('post_fuse_diagonal', post, fx+sign*2.30, fy-2.30, sign, 1)
    if i <= 2:
        section('lead_straight', post, fx+sign*4.40, fy-7, 1, 0)
    return sections


def estimate(board, i, leg, pitch):
    coil, fuse = f'L{i}', f'F{i}'
    wire = f'J{20+i}.1'
    pre, _ = solve(board, coil+'.2', fuse+'.1', pitch)
    post, _ = solve(board, fuse+'.2', wire, pitch)
    sw, _ = solve(board, f'U{25+i}.6', coil+'.1', pitch)
    result = dict(grid_mm=pitch, top_only_drop_mV=round(1000*LOAD*(pre+post), 3))
    if leg == 'RL':
        pre, peak = solve(board, coil+'.2', fuse+'.1', pitch, include_bottom=True)
        result['peak_bypass_via_A'] = round(peak, 4)
    result.update(coil_to_fuse_mV=round(1000*LOAD*pre, 3),
                  fuse_to_wire_mV=round(1000*LOAD*post, 3),
                  positive_copper_mOhm=round(1000*(pre+post), 5),
                  positive_copper_mV=round(1000*LOAD*(pre+post), 3),
                  positive_copper_mW=round(1000*LOAD**2*(pre+post), 3),
                  separate_switch_copper_mV=round(1000*LOAD*sw, 3))
    return result


def main():
    board = Branches()
    inputs = [PADS, ROOT/'servo_routes.py', ROOT/'battery_drop.py', Path(__file__).resolve()]
    report = dict(
        reproduce='python -B pcb/servo_drop.py', dependencies=['Python >=3.9', 'NumPy', 'Shapely >=2'],
        inputs_sha256={p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in inputs},
        assumptions=dict(temperature_C=20, leg_A=LOAD, copper_ohm_m=RHO,
                         outer_copper_um=round(FOIL*1e6, 2), via_plating_um=round(PLATING*1e6, 2),
                         via_length_mm=LENGTH*1e3),
        scope=[
            '다리당 모터 3개가 각 1.4 A를 요구한다고 가정한다. 4개 출력은 독립 회로다.',
            '양극 동박 전압 강하는 인덕터 2번에서 퓨즈 1번까지와 퓨즈 2번에서 전선 1번까지의 합이다.',
            '실온 동박을 정사각형 저항망으로 근사하고 시작·종료 패드를 각각 등전위로 본다. 두 격자 간격의 결과를 비교한다.',
            '왼쪽 뒷다리(RL)는 하부 보강 동박과 양쪽 비아 6개씩을 포함한다. top_only_drop_mV는 홀을 제외한 상층 동박만의 비교값이다.',
            '스위치 6번에서 인덕터 1번까지는 같은 전류의 직류 근삿값으로 별도 표기한다. 출력 경로 합계에 포함하지 않는다.',
            '입력부, 접지 귀환, 부품 내부, 퓨즈, 접점과 외부 배선의 손실은 제외한다. 스위칭 리플, 발열, 과도 응답과 허용 전류는 실측한다.',
            '단면은 설계 원본에서 선택한 위치의 공칭 구리 폭이다. 전체 경로 최솟값이나 제작 후 실측값을 의미하지 않는다. 좌표는 좌상단 기준 mm다.'
        ], legs={})
    for i, leg in enumerate(LEGS, 1):
        sections = measure(board, i, leg)
        fine, coarse = (estimate(board, i, leg, p) for p in (.05, .10))
        key = 'positive_copper_mOhm'
        coarse['difference_percent'] = round(abs(coarse[key]/fine[key]-1)*100, 3)
        report['legs'][leg] = dict(result=fine, mesh_check=coarse, sections=sections)
        print(leg, fine, flush=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())


if __name__ == '__main__':
    main()
