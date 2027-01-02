"""Keep both L4 analog traces clear of the U5 die pad (MPU-6050 §11.4.3)."""
from pathlib import Path

from integrate import MM, collect, read, rec, tick, uid, update, write


# Board coordinates in mm, +Y up. The two vias flanking the NW corner
# constrain FB07. Keep U5's ground shield and all existing vias intact.
_ROUTES = {
    'SERVO_FB_07': [(49, -65), (49.8, -64.2), (49.8, -63.3),
                    (49.3, -62.8), (49.3, -61.8), (50.2, -60.9),
                    (53.1, -60.9), (72.8, -41.2)],
    'MUX_COM': [(51.5, -67.2), (53.0, -67.2), (54.2, -66.0),
                (54.2, -64.5), (70.5, -48.2)],
}


def _point(line, end):
    return tuple(round(line[end + a] * MM, 4) for a in 'XY')


def apply(proj):
    """Replace two straight spans with 45-degree runs of the same width."""
    path = Path(proj) / 'pcb/PCB1.epcb2'
    docs = read(path)
    board, = [d for d in docs if d[0][1]['docType'] == 'PCB']
    additions = []
    for net, points in _ROUTES.items():
        line, = [v for _, v in collect(board, 'LINE')
                 if v['netName'] == net and v['layerId'] == 2 and not v['locked']
                 and _point(v, 'start') == points[0] and _point(v, 'end') == points[-1]
                 and round(v['width'] * MM, 4) == .18]
        last = line.copy()
        for index, (x, y) in enumerate(points[1:], start=1):
            if index == 1:
                seg = line
            else:
                seg = dict(last, startX=seg['endX'], startY=seg['endY'])
                additions.append(rec('LINE', uid(f'U5-avoid-{net}-{index}'), seg))
            if index != len(points) - 1:
                seg.update(endX=round(x / MM, 5), endY=round(y / MM, 5))
    board.extend(additions)
    tick(board)
    update(board)
    write(path, docs)
