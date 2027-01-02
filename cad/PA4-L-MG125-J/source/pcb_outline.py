"""PA4-L MG125-J one-piece PCB. Millimetres, origin at the rear edge midpoint.

Run python -B source/pcb_outline.py to write and re-read the mechanical DXF
and generate the annotated, nonfabrication drawing. +X forward, +Y left.
"""
from math import pi, tan
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEM = ROOT / 'PCB-168x90'
MOUNTS = [(9, -40.5), (9, 40.5), (69, -14), (69, 14),
          (98.5, -15.5), (98.5, 15.5), (149.5, -15.5), (149.5, 15.5)]
POSTS = [(85.5, -10), (85.5, 10)]
OUTLINE = [(0, -45), (89, -45), (89, -27), (95, -27), (95, -45),
           (168, -45), (168, 45), (95, 45), (95, 27), (89, 27),
           (89, 45), (0, 45)]
RADIUS = 1.0
MOUNT_D = 3.56
POST_D = 13.0
THICKNESS = 1.6
AREA = 168*90 - 2*6*18 + (4-pi)*RADIUS**2 - pi*(8*(MOUNT_D/2)**2 + 2*(POST_D/2)**2)


def perimeter():
    """Yield x, y, bulge. Four concave 90° corners have clockwise arcs."""
    for i, (x, y) in enumerate(OUTLINE):
        if i in (2, 3, 8, 9):
            for j, bulge in ((i-1, -tan(pi/8)), (i+1, 0)):
                u, v = OUTLINE[j]
                length = abs(u-x) + abs(v-y)
                yield x + (u-x)*RADIUS/length, y + (v-y)*RADIUS/length, bulge
        else:
            yield x, y, 0


def write_dxf():
    """Write 1:1 mechanical contours only, no drawing decorations."""
    import ezdxf
    ezdxf.options.write_fixed_meta_data_for_testing = True
    doc = ezdxf.new('R2000', units=ezdxf.units.MM)
    doc.header['$MEASUREMENT'] = 1
    doc.set_modelspace_vport(height=112, center=(84, 0))
    msp = doc.modelspace()
    msp.dxf.extmin, msp.dxf.extmax = (0, -45, 0), (168, 45, 0)
    msp.dxf.limmin, msp.dxf.limmax = (0, -45), (168, 45)
    doc.layers.add('BOARD_OUTLINE', color=7)
    msp.add_lwpolyline(perimeter(), format='xyb', close=True,
                       dxfattribs={'layer': 'BOARD_OUTLINE'})
    for layer, color, centers, diameter in [('M3_NPTH', 3, MOUNTS, MOUNT_D),
                                            ('POST_NPTH', 1, POSTS, POST_D)]:
        doc.layers.add(layer, color=color)
        for p in centers:
            msp.add_circle(p, diameter/2, dxfattribs={'layer': layer})
    doc.saveas(STEM.with_suffix('.dxf'))


def verify(check_cad=False):
    """Re-open the DXF and verify its physical geometry, including fillet direction."""
    import ezdxf
    from ezdxf import bbox
    from ezdxf.path import make_path
    from shapely.geometry import Polygon, Point
    doc = ezdxf.readfile(STEM.with_suffix('.dxf'))
    audit = doc.audit()
    assert not audit.has_errors and not audit.has_fixes and doc.units == 4
    msp = doc.modelspace()
    assert len(msp) == 11
    line, = msp.query('LWPOLYLINE')
    assert line.closed and line.dxf.layer == 'BOARD_OUTLINE'
    bounds = bbox.extents(msp)
    assert bounds.extmin.isclose((0, -45, 0)) and bounds.extmax.isclose((168, 45, 0))
    arcs = [a.dxf for a in line.virtual_entities() if a.dxftype() == 'ARC']
    assert len(arcs) == 4
    assert all(abs(a.radius-1) < 1e-8 and abs((a.end_angle-a.start_angle)%360-90) < 1e-8
               for a in arcs)
    assert {(round(a.center.x, 8), round(a.center.y, 8)) for a in arcs} == {
        (90, 28), (94, 28), (90, -28), (94, -28)}
    poly = Polygon([(p.x, p.y) for p in make_path(line).flattening(0.0001)])
    assert poly.is_valid and abs(poly.area - (168*90 - 2*18*6 + 4 - pi)) < .002
    holes = [(c.dxf.center.x, c.dxf.center.y, c.dxf.radius, c.dxf.layer)
             for c in msp.query('CIRCLE')]
    assert sorted(holes) == sorted([(x, y, 1.78, 'M3_NPTH') for x, y in MOUNTS]
                                  + [(x, y, 6.5, 'POST_NPTH') for x, y in POSTS])
    for x, y, r, layer in holes:
        circle = Point(x, y).buffer(r, quad_segs=512)
        assert poly.contains(circle)
        poly = poly.difference(circle)
    assert len(poly.interiors) == 10 and abs(poly.area - AREA) < .002
    print(f'DXF mm | 168 x 90 | 4 R1 arcs | 8 M3 + 2 post NPTH | net {AREA:.5f} mm^2')
    if check_cad:
        import json
        import numpy as np
        evidence = ROOT / 'evidence'
        records = json.loads((evidence/'frame-inspect.json').read_bytes())['bodies']
        board, = [b for b in records if b['name'] == 'PCB_Unified']
        assert board['closed'] and abs(board['volume_mm3'] - AREA*THICKNESS) < .001
        bolts = json.loads((evidence/'frame-fasteners.json').read_bytes())['bolts']
        xy = [(b['top'][0]+34, b['top'][1]) for b in bolts if b['id'].startswith('B_PCB')]
        assert sorted(xy) == sorted(MOUNTS)
        # Read the one snapshot body without loading every triangle of the robot.
        raw = (evidence/'frame.json').read_bytes()
        start = raw.index(b'{"name":"PCB_Unified","material":')
        end = raw.find(b'{"name":"', start+1)
        mesh, _ = json.JSONDecoder().raw_decode(raw[start:end].decode('utf8'))
        xyz = np.asarray(mesh['positions']).reshape(-1, 3) + [34, 0, -4]
        assert np.allclose(xyz.min(axis=0), [0, -45, 0])
        assert np.allclose(xyz.max(axis=0), [168, 45, THICKNESS])
        # Ignore interior vertices of horizontal faces, retaining the side walls.
        triangles = np.asarray([t for face in mesh['faces'] for t in face['triangles']])
        walls = xyz[np.unique(triangles[np.ptp(xyz[triangles, 2], axis=1) > 1e-6])]
        for z in (0, THICKNESS):
            rim = walls[np.isclose(walls[:, 2], z), :2]
            assert max(poly.boundary.distance(Point(p)) for p in rim) < .002
            for x, y, r, layer in holes:
                assert np.count_nonzero(np.isclose(np.linalg.norm(rim-[x, y], axis=1), r)) >= 8
        print('SolidCraft | both PCB faces, 10 hole locations, 8 fastener axes, solid volume OK')


def draw():
    """Generate a top view with hole coordinates measured from the DXF origin."""
    from xml.etree import ElementTree
    buf = ['''<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title desc" viewBox="0 0 1500 1060" lang="ko">
<title id="title">PA4-L MG125-J 통합 PCB 외곽과 체결 위치</title>
<desc id="desc">기판 후단 중심이 원점이고 전방이 양의 X축입니다. 기판 치수는 168 × 90 mm이며 M3 체결홀 8개와 기둥 통과홀 2개, 양쪽 가장자리에 홈이 있습니다.</desc>
<style>
text {font-family:"Malgun Gothic","Apple SD Gothic Neo","Noto Sans KR",sans-serif;
      font-size:21px; font-weight:600; fill:#1c3345; font-variant-numeric:tabular-nums}
.title {font-size:38px;font-weight:700}
.lead {font-size:26px;font-weight:700}
.note {font-size:18px;font-weight:500;fill:#405768}
.dim {font:600 21px Arial,sans-serif;fill:#405768;paint-order:stroke;stroke:#fbfbf8;stroke-width:9px}
.teal {fill:#07645f}
.red {fill:#ad3828}
.code {font:700 19px Arial,sans-serif;letter-spacing:1px}
.guide {stroke:#8d9da4;stroke-width:1.4;fill:none}
.measure {stroke:#455e70;stroke-width:1.5;fill:none;marker-start:url(#arrow);marker-end:url(#arrow)}
</style>
<defs>
  <marker id="arrow" markerWidth="8" markerHeight="8" refX="8" refY="4" orient="auto-start-reverse">
    <path d="M0 1L8 4L0 7Z" fill="#455e70"/>
  </marker>
</defs>
<rect width="1500" height="1060" fill="#fbfbf8"/>
<path d="M50 41H97" stroke="#ad3828" stroke-width="5"/>
<text x="114" y="48" class="red code">PA4-L   /   MG125-J</text>
<text x="50" y="99" class="title">통합 PCB 외곽과 체결 위치</text>
<text x="1450" y="55" class="lead" text-anchor="end">168 × 90 mm　·　두께 1.6 mm</text>
<text x="1450" y="95" class="note" text-anchor="end">위에서 본 모습　/　도면 단위 mm　/　DXF 축척 1:1</text>
<path d="M50 123H1450M50 841H1450" class="guide"/>''']
    out = buf.append
    def label(x, y, msg, css='', anchor='start'):
        out(f'<text x="{x:g}" y="{y:g}" class="{css}" text-anchor="{anchor}">{msg}</text>')

    # Local coordinates are in mm. SVG mirrors Y to put the robot's left on top.
    path = 'M'
    cmd = ''
    for x, y, bulge in perimeter():
        path += f'{cmd}{x:g},{y:g}'
        cmd = f'A{RADIUS:g} {RADIUS:g} 0 0 0 ' if bulge else 'L'
    path += 'Z'
    out(f'''<g transform="translate(100 511) scale(6 -6)">
<clipPath id="board"><path d="{path}"/></clipPath>
<g clip-path="url(#board)">
  <rect x="0" y="-45" width="89" height="90" fill="#def2ec"/>
  <rect x="89" y="-27" width="6" height="54" fill="#e5e9ea"/>
  <rect x="95" y="-45" width="73" height="90" fill="#e3ecf6"/>
  <path d="M89 -27V27M95 -27V27M0 0H168" stroke="#7d98a5" stroke-width=".24" stroke-dasharray="2 1 .4 1"/>
</g>
<path d="{path}" stroke="#233e4f" stroke-width=".48" fill="none"/>''')
    for is_post, centers in [(False, MOUNTS), (True, POSTS)]:
        radius = (POST_D if is_post else MOUNT_D)/2
        color = '#ad3828' if is_post else '#07645f'
        for x, y in centers:
            out(f'<g transform="translate({x:g} {y:g})" fill="none" stroke="{color}">')
            if not is_post:
                out('<circle r="4" stroke-width=".2" stroke-dasharray=".85 .55"/>')
            out(f'<circle r="{radius:g}" fill="#fff" stroke-width=".38"/>')
            out('<path d="M-1.1 0H1.1M0 -1.1V1.1" stroke-width=".19"/></g>')
    out('</g>')
    for i, (x, y) in enumerate(MOUNTS):
        dx = (36, -36, 36, -36)[i//2]
        label(100+x*6+dx, 511-y*6+7, 'ABCD'[i//2], 'code teal', 'start' if dx>0 else 'end')
    for x, y in POSTS:
        label(100+x*6, 511-y*6-14, 'P', 'code red', 'middle')
    out('''<path class="guide" d="M100 233V149M1108 233V149M634 233V194M670 233V194M92 241H31M92 781H31"/>
<path class="measure" d="M100 163H1108"/>
<path class="measure" d="M100 208H634"/>
<path class="measure" d="M634 208H670"/>
<path class="measure" d="M670 208H1108"/>
<path class="measure" d="M44 241V781"/>
<text x="604" y="170" class="dim" text-anchor="middle">168</text>
<text x="367" y="215" class="dim" text-anchor="middle">89</text>
<text x="652" y="202" class="dim" text-anchor="middle">6</text>
<text x="889" y="215" class="dim" text-anchor="middle">73</text>
<text transform="translate(51 511) rotate(-90)" class="dim" text-anchor="middle">90</text>
<path class="guide" d="M680 241H727M678 349H727"/>
<path class="measure" d="M717 241V349"/>
<text x="717" y="302" class="dim" text-anchor="middle">18</text>
<path d="M639 347L582 304H550" stroke="#ad3828" stroke-width="1.6" fill="none"/>
<text x="539" y="311" class="red" text-anchor="end">4 × R1</text>
<g fill="#ad3828">
  <path d="M100 426L95 441H105ZM185 511L170 506V516Z"/>
  <path d="M100 432V511H180" fill="none" stroke="#ad3828" stroke-width="2.6"/>
  <circle cx="100" cy="511" r="5"/>
</g>
<text x="115" y="444" class="red">+Y</text>
<text x="155" y="495" class="red">+X</text>
<text x="115" y="544" class="red">(0, 0)</text>''')
    for x, name, height, caption, css in [
        (343, '배터리 아래', '6.5 mm 이하', '저상 부품', 'teal'),
        (850, '전방 후드 아래', '35~38 mm', '방열판과 커넥터', '')]:
        label(x, 368, name, css, 'middle')
        label(x, 421, height, f'lead {css}', 'middle')
        label(x, 455, caption, 'note', 'middle')
    label(100, 819, '후단 중앙이 원점', 'note')
    label(652, 819, '양쪽 홈 6 × 18', '', 'middle')
    label(1108, 819, '로봇 전방  →', '', 'end')
    # Table order matches the labels on both halves of the mirrored hole pattern.
    label(1160, 181, '홀 중심 좌표', 'lead')
    for x, msg in [(1179, '위치'), (1299, 'X'), (1410, 'Y')]:
        label(x, 231, msg, 'note', 'middle')
    out('<path d="M1155 247H1450M1155 479H1450M1155 537H1450" class="guide"/>')
    for i, (x, y) in enumerate(MOUNTS[::2]+POSTS[::2]):
        row_y = 284 + i*58
        label(1179, row_y, 'ABCDP'[i], 'code teal' if i<4 else 'code red', 'middle')
        label(1299, row_y, f'{x:g}', '', 'middle')
        label(1410, row_y, f'±{abs(y):g}', '', 'middle')
    label(1155, 578, 'A~D　Ø3.56 × 8', 'teal')
    label(1155, 610, 'M3 볼트 통과홀', 'note')
    label(1155, 662, 'P　Ø13 × 2', 'red')
    label(1155, 694, '상판 기둥 통과홀', 'note')
    label(1155, 752, '±는 좌우 한 쌍입니다.', 'note')
    label(1155, 784, '10곳 모두 비도금 홀입니다.', 'note')
    for x, title, notes in [
        (50, '실장 높이', ('표시한 권장 높이는 기판 윗면 기준입니다.', '뒷면 부품은 높이 3 mm 이내로 배치하고', '양쪽 홈 사이는 배선 위주로 사용합니다.')),
        (535, '체결 여유', ('체결홀마다 윗면은 Ø8(녹색 점선),', '뒷면은 Ø9 안에 부품을 두지 않습니다.', '커넥터를 꽂은 상태에서 간격을 확인합니다.')),
        (1030, 'DXF 가져오기', ('BOARD_OUTLINE은 기판 외곽입니다.', 'M3_NPTH와 POST_NPTH 원의 중심과', '지름에 맞춰 비도금 홀을 지정합니다.'))]:
        label(x, 899, title, 'lead')
        for i, note in enumerate(notes):
            label(x, 947+i*32, note, 'note')
    out('</svg>')
    svg = '\n'.join(buf) + '\n'
    ElementTree.fromstring(svg)
    STEM.with_suffix('.svg').write_text(svg, encoding='utf-8')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-cad', action='store_true', help='compare against rebuilt SolidCraft frame')
    parser.add_argument('--verify-only', action='store_true', help='inspect the saved DXF without rewriting')
    args = parser.parse_args()
    if not args.verify_only:
        write_dxf()
        draw()
    verify(args.check_cad)
