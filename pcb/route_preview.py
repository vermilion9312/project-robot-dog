"""Draw released PCB copper by default, or a router trial given its work folder."""
from functools import lru_cache
from pathlib import Path
import json
import os
import sys

from PIL import Image, ImageColor, ImageDraw, ImageFont
from shapely.geometry import LineString, Point, Polygon

from board_dxf import holes, outline
from direct_schematic import LEGS, servos
from inspect_board import OUT, routing
from route_board import Board, ROOT, MM, pad_shape, traces


# The two panels use PCB coordinates directly. Bottom copper is seen through
# the board, so that all terminal and via locations line up across the page.
SCALE = 20
PANEL_W, PANEL_H = 90 * SCALE, 168 * SCALE
EDGE, GUTTER, Y0 = 204, 890, 360
X1, X4 = EDGE, EDGE + PANEL_W + GUTTER
W, H = X4 + PANEL_W + EDGE, Y0 + PANEL_H + 166
BG, PCB, BORDER = '#080f1a', '#112336', '#44647d'
INK, SUB, RULE = '#f0f6ff', '#a7bed4', '#324961'
COLORS = {
    'signal': '#a5b8cf', 'PWM': '#46d7dd', 'FB': '#e8a1eb', 'BOOT0': '#ffcd4d',
    'GND': '#6487a6', '3V3': '#629fff', '5V': '#ad8afa',
    'VBAT_RAW': '#f06863', 'SHUNT_HI': '#ff9459', 'VBAT_PROTECTED': '#ebc96b',
    'SW': '#cb814d', 'FL': '#35dca6', 'FR': '#44bde6',
    'RL': '#abd75c', 'RR': '#ef80ab', 'NC': '#6a7382',
}


def category(net):
    if not net:
        return 'NC'
    if net in COLORS:
        return net
    if net.startswith('PWM_'):
        return 'PWM'
    if net.startswith(('FB_', 'SERVO_FB_')):
        return 'FB'
    if net.endswith('_SW'):
        return 'SW'
    if net.endswith(('_5V', '_3V3')):
        return net.rsplit('_', 1)[1]
    for leg in LEGS:
        if net in (f'{leg}_VREG', f'SERVO_6V_{leg}'):
            return leg
    return 'signal'


@lru_cache(None)
def tint(color, amount):
    return tuple(round(v + (255 - v) * amount) for v in ImageColor.getrgb(color))


@lru_cache(None)
def font(size, weight):
    directory = Path(os.getenv('WINDIR', 'C:/Windows')) / 'Fonts'
    for path in (directory / 'NotoSansKR-VF.ttf',
                 directory / ('malgunbd.ttf' if weight >= 600 else 'malgun.ttf'),
                 Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')):
        if path.is_file():
            f = ImageFont.truetype(str(path), size, index=1 if path.suffix == '.ttc' else 0)
            if path.name.endswith('-VF.ttf'):
                f.set_variation_by_axes([weight])
            return f
    raise RuntimeError('Install Noto Sans KR or Malgun Gothic to render Korean labels.')


class NativeBoard:
    """Use saved outer copper and the editor's pad and plated-hole readback."""
    def __init__(self):
        geometry = json.loads((OUT / 'geometry.json').read_bytes())
        self.pending = geometry['ratlines']['total']
        self.pins, self.plated, self.copper, self.vias = {}, {}, [], []
        for item in geometry['parts']:
            for p in item['pads']:
                key = item['ref'] + '.' + p['num']
                x, y = p['x'] * MM, -p['y'] * MM
                side = 3 if p['layer'] == 12 else p['layer']
                self.pins[key] = (p['net'], x, y, side)
                self.copper.append((key, p['net'], side, pad_shape(p, x, y)))
                if side == 3:
                    self.plated[key] = p['hole'][1] * MM
        nets = routing(ROOT / 'RobotDog_Main/pcb/PCB1.epcb2')
        for net, data in nets.items():
            for layer, side in (('top', 1), ('bottom', 2)):
                for width, *xy in data[layer]:
                    points = list(zip(xy[::2], xy[1::2]))
                    if len(points) == 2:
                        kind, path = 'line', LineString(points)
                    else:
                        kind, path = 'fill', Polygon(points)
                    self.copper.append((kind, net, side, path.buffer(width/2, 24)))
            for x, y, dia, bore in data['vias']:
                self.vias.append((net, x, y, dia, bore))
                self.copper.append(('via', net, 3, Point(x, y).buffer(dia/2, 32)))

    def pad(self, ref, num):
        return self.pins[f'{ref}.{num}'][1:3]


def drills(b):
    """Plated header pins, the two J11 alignment holes and routing vias."""
    for key, (_, x, y, layer) in b.pins.items():
        if layer == 3:
            if isinstance(b, NativeBoard):
                diameter = b.plated[key]
            else:
                diameter = {'J20': 4.6, 'JP1': 1.10}.get(key.split('.')[0], .85)
            yield x, y, diameter
    for y in (28.825, 35.175):
        yield 65, y, 1.02
    for _, x, y, _, diameter in b.vias:
        yield x, y, diameter


def panel(b, side, bores):
    # Supersample individual layers to keep the fine traces and small holes
    # legible without making the full composition four times as large.
    aa = 2
    scale = SCALE * aa
    image = Image.new('RGB', (PANEL_W * aa, PANEL_H * aa), BG)
    draw = ImageDraw.Draw(image)

    def pixels(points):
        return [(round(x * scale), round(y * scale)) for x, y in points]

    def hole(x, y, d, rim=None):
        draw.ellipse(pixels([(x - d/2, y - d/2), (x + d/2, y + d/2)]),
                     fill=BG, outline=rim, width=2 * aa)

    boundary = pixels(outline)
    draw.polygon(boundary, fill=PCB)
    draw.line(boundary + boundary[:1], BORDER, 4 * aa)
    priority = {'fill': 0, 'line': 1, 'via': 2}
    for kind, net, layer, shape in sorted(b.copper, key=lambda row: priority.get(row[0], 3)):
        if not layer & side:
            continue
        color = COLORS[category(net)]
        copper = pixels(shape.exterior.coords)
        if kind in ('fill', 'line'):
            draw.polygon(copper, fill=color)
        else:
            # Brighten only the pad or annulus, preserving its true footprint.
            draw.polygon(copper, fill=tint(color, .36 if kind == 'via' else .30),
                         outline=tint(color, .64))
        for ring in shape.interiors:
            draw.polygon(pixels(ring.coords), fill=PCB)
    for x, y, d in bores:
        hole(x, y, d)
    for x, y, d in holes:
        hole(x, y, d, BORDER)
    return image.resize((PANEL_W, PANEL_H), Image.Resampling.LANCZOS)


def render(b, pending):
    page = Image.new('RGB', (W, H), BG)
    pen = ImageDraw.Draw(page)

    def label(x, y, string, size=40, color=INK, weight=500, anchor='lm'):
        pen.text((x, y), string, font=font(size, weight), fill=color, anchor=anchor)

    def rule(x, y, end):
        pen.line((x, y, end, y), RULE, 3)

    label(EDGE, 105, '로봇견 통합 기판   /   외층 배선도', 84, weight=800)
    label(W - EDGE, 105, 'MG125-J     /     v0.9.5     ·     4층     ·     90 × 168 mm', 55, SUB, 600, 'rm')
    label(EDGE, 212, '두 면 모두 부품면에서 본 방향입니다.  L2 접지면, L3 전원면과 외층의 접지 보강면은 생략했습니다.', 44, SUB)
    if pending:
        label(W - EDGE, 212, f'검토 중   ·   미배선 경로 {pending}개', 42, COLORS['SHUNT_HI'], 700, 'rm')

    bores = list(drills(b))
    for side, origin, title in ((1, X1, 'L1    부품면'), (2, X4, 'L4    뒷면')):
        label(origin, 299, title, 55, weight=700)
        rule(origin + 340, 305, origin + PANEL_W)
        page.paste(panel(b, side, bores), (origin, Y0))
        # Keep the callout outside the board. The exact centre and side
        # follow the pins, including connectors rotated through 180 degrees.
        def callout(ref, last_pin, name, color):
            px, py = b.pad(ref, 1)
            _, end_y = b.pad(ref, last_pin)
            y = Y0 + SCALE * (py + end_y) / 2
            x, sign, anchor = ((origin, -1, 'rm') if px < 45 else
                               (origin + PANEL_W, 1, 'lm'))
            pen.line((x + 10 * sign, y, x + 40 * sign, y), color, 4)
            label(x + 51 * sign, y - 25, ref, 43, color, 750, anchor)
            label(x + 51 * sign, y + 25, name, 34, SUB, 550, anchor)

        for port in servos:
            leg, axis = port['value'].split()
            callout(port['ref'], 4, axis, COLORS[leg])
        callout('JP1', 2, 'BOOT', COLORS['BOOT0'])
        callout('J20', 2, 'XT60', COLORS['VBAT_RAW'])
        label(origin, Y0 + PANEL_H + 67, 'MG996R    ·    4핀 서보 단자 12개', 44, SUB, 600)
        label(origin + PANEL_W, Y0 + PANEL_H + 67, 'J20    XT60    ·    배터리 입력', 44,
              COLORS['VBAT_RAW'], 700, 'rm')

    mid, a, z = W // 2, W // 2 - 244, W // 2 + 244
    pen.polygon([(mid, 322), (mid - 27, 377), (mid, 367), (mid + 27, 377)], INK)
    label(mid, 436, '헤드 방향', 47, weight=700, anchor='mm')

    def group(y, heading, rows):
        label(a, y, heading, 46, weight=700)
        rule(a, y + 53, z)
        for i, (key, name) in enumerate(rows):
            center = y + 117 + i * 85
            pen.rounded_rectangle((a, center - 13, a + 54, center + 13), 5, COLORS[key])
            label(a + 84, center, name, 41)

    group(536, '신호 배선', [('PWM', '서보 PWM'), ('FB', '위치 피드백'),
                            ('BOOT0', 'JP1    BOOT0'), ('signal', '기타 신호')])
    group(1020, '전원과 접지', [('3V3', '3.3 V'), ('5V', '5 V'), ('GND', 'GND'),
                             ('SW', '강압기 SW')])
    group(1535, '배터리 경로', [('VBAT_RAW', '입력 양극'), ('SHUNT_HI', '션트 전단'),
                              ('VBAT_PROTECTED', '션트 후단')])
    group(1965, '다리별 6.06 V', [
        (leg, f'{leg}    {name}    F{i + 1}')
        for i, (leg, name) in enumerate(zip(LEGS, ('왼쪽 앞', '오른쪽 앞', '왼쪽 뒤', '오른쪽 뒤')))
    ])
    label(a, 2440, '각 퓨즈의 앞뒤 배선은', 36, SUB)
    label(a, 2494, '같은 색으로 표시했습니다.', 36, SUB)
    label(a, 2635, 'Molex 5267  4핀', 46, weight=700)
    rule(a, 2688, z)
    for i, (key, name) in enumerate([('GND', 'GND'), ('signal', '6 V 전원'),
                                    ('PWM', 'PWM'), ('FB', '아날로그 피드백')]):
        y = 2752 + 85*i
        label(a + 27, y, str(i+1), 43, COLORS[key], 750, 'mm')
        label(a + 84, y, name, 41)
    rule(a, 3100, z)
    pad_color = tint(COLORS['signal'], .48)
    pen.rectangle((a + 4, 3158, a + 48, 3192), pad_color)
    label(a + 84, 3175, '패드', 41)
    pen.ellipse((a + 4, 3251, a + 48, 3295), outline=pad_color, width=11)
    label(a + 84, 3273, '비아 · 도금홀', 41)

    label(a, 3410, 'JP1    부팅 점퍼', 46, COLORS['BOOT0'], 700)
    rule(a, 3463, z)
    label(a, 3530, 'OPEN     펌웨어 실행', 39)
    label(a, 3600, 'SHORT   부트로더', 39)

    # Measured scale bar at the same pixel pitch as the boards.
    bar = 10 * SCALE
    x, y = mid - bar, 3800
    label(mid, y - 66, '20 mm', 41, SUB, 600, 'mm')
    pen.rectangle((x, y, x + 2 * bar, y + 17), outline=SUB, width=3)
    pen.rectangle((x, y, x + bar, y + 17), SUB)
    return page


if __name__ == '__main__':
    target = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'exports/pcb/routing.png'
    if target.is_dir():
        target = target / 'routing.png'
    target.parent.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 1:
        work = ROOT / 'automation' / sys.argv[1]
        board = Board()
        board.fixed()
        traces(board, work)
        jobs = json.loads((work / 'solution.json').read_bytes())
        pending = sum(path == '-' for _, path in jobs)
    else:
        board = NativeBoard()
        pending = board.pending
    render(board, pending).save(target)
    print(target)
