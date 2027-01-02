"""Fabrication revision of the embedded top silk graphics (all dimensions in mm).

Apply to a *copy* of the project after creating the original footprints.
The footprint-local Y axis points up.  Pin marks stay with their packages
when components are rotated.  The pads and their mask/paste settings are
independent of these graphics.
"""
from pathlib import Path
from integrate import MM, read, rec, tick, title, uid, update, write


def line(*xy, w=0.16):
    coords = [round(c / MM, 6) for c in xy]
    return (w, coords[:2] + ['L'] + coords[2:])


def dot(x, y, size=0.44):
    # A circular stroke with zero inner diameter plots as a solid disc.
    return (size / 2, ['CIRCLE', x / MM, y / MM, size / (4 * MM)])


def box(x, y):
    return line(-x, y, x, y, x, -y, -x, -y, -x, y)


def marks(name, original):
    if name in ('C0603', 'R0603', 'RD_C1210', 'RD_R2512'):
        return []
    if name in ('CONN-TH_22035045', 'CONN-TH_6P-P2.50_22035065'):
        # Keep the contact-1 indicator and the chamfer. Inset the locking
        # wall so the housing edge never prints over the nearby pin labels.
        x = 8.60 if '22035065' in name else 6.10
        px = 6.25 if x > 8 else 3.75
        return [
            line(-x, -2.72, x, -2.72, x, .97, x-.75, 1.72, -x, 1.72, -x, -2.72),
            line(px-.24, -1.89, px+.24, -1.89, px, -1.42, px-.24, -1.89),
            line(-x+.5, -2.28, x-.5, -2.28)
        ]
    if name == 'RD_XT60PB-M':
        return [(.17, v['path']) for _, v in original]
    if name.startswith('HDR-SMD_14P'):
        return [line(-4.55, -1.7, -4.55, 1.7), line(4.55, -1.7, 4.55, 1.7),
                dot(-4.75, -2.50)]
    if name == 'RD_TDSON8':
        return [dot(-2.90, -2.90, .52)]
    if name == 'RD_RPA10':
        return [dot(-2.25, .85)]
    if name.startswith(('RD_SOT23-', 'SOT-25-5_')):
        return [dot(-.95, -2.35, .4)]
    if name.startswith('LQFP-48_'):
        return [box(3.13, 3.13), dot(-3.65, -4.35, .52)]
    if name.startswith('QFN-24_'):
        return [dot(-1.96, -2.40)]
    if name.startswith('TSSOP-28_'):
        return [box(1.87, 4.75), dot(-4.63, 4.25)]
    if name == 'RD_TSSOP24':
        return [box(1.75, 3.90), dot(-4.20, 3.58)]
    if name.startswith('SOIC-24_'):
        return [box(7.7, 3.15), dot(-7.96, -4.75)]
    if name.startswith('SW-SMD_'):
        return [line(-2, s*1.30, -2, s*1.54, 2, s*1.54, 2, s*1.30)
                for s in (-1, 1)] + [(.20, ['CIRCLE', 0, 0, .88/MM])]
    # Bars indicate cathodes (D1 pad 2, D2/D20/D21 pad 1).
    if name == 'RD_SMA':
        return [line(-3.19, -.92, -3.19, .92, w=.18)]
    if name == 'RD_SOD123':
        return [line(-2.56, -.63, -2.56, .63, w=.18)]
    if name.startswith('LED0603-'):
        return [line(-1.65, -.56, -1.65, .56, w=.22)]
    if name in ('RD_XAL7030', 'RD_XAL7030_10uH', 'RD_F2410'):
        x, y = {'RD_XAL7030': (3.65, 3.65), 'RD_XAL7030_10uH': (3.45, 3.65),
                'RD_F2410': (3.83, 1.96)}[name]
        return [line(-x+.6, y, -x, y, -x, y-.6)]
    return None


def change(doc):
    def is_silk(pair):
        h, v = pair
        return h['type'] in ('POLY', 'FILL') and v and v.get('layerId') == 3
    artwork = marks(title(doc), [pair for pair in doc if is_silk(pair)])
    if artwork is None:
        return False
    doc[:] = [pair for pair in doc if not is_silk(pair)]
    z = max(v.get('zIndex', 0) for _, v in doc if v)
    for i, (width, path) in enumerate(artwork, 1):
        doc.append(rec('POLY', uid(f"silk-{title(doc)}-{i}"),
                       dict(groupId=0, netName='', layerId=3, width=width/MM, path=path,
                            locked=False, zIndex=z+i, polyType='NORMAL')))
    update(doc)
    tick(doc)
    return True


def apply(proj):
    """Change only graphic objects in footprint copies embedded on PCB and sheets."""
    proj = Path(proj)
    for path in [proj/'pcb/PCB1.epcb2', *sorted((proj/'sch').rglob('*.esch2'))]:
        docs = read(path)
        changes = [change(d) for d in docs if d[0][1]['docType'] == 'FOOTPRINT']
        if any(changes):
            write(path, docs)
