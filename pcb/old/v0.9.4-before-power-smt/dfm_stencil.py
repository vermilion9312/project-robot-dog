"""Paste apertures for the power converters and input FET, in native footprints."""
from pathlib import Path
from math import sin, cos, radians

from integrate import MM, collect, read, rec, tick, title, update, write


def _window(x, y, width, height):
    """Add top paste in mm, looking at the board top, +y towards the rear."""
    def mil(v):
        return round(v / MM, 6)
    x1, x2 = mil(x - width / 2), mil(x + width / 2)
    y1, y2 = mil(-y - height / 2), mil(-y + height / 2)
    return [x1, y1, 'L', x1, y2, x2, y2, x2, y1, x1, y1]


def _rounded(pad):
    """Match R0.05 lands. EasyEDA otherwise plots square paste corners."""
    shape = pad['defaultPad']
    x, y = pad['centerX'], pad['centerY']
    r = .05 / MM
    a = shape['width']/2 - r
    b = shape['height']/2 - r
    assert pad['padAngle'] == 0 and not pad['padOffsetX'] and not pad['padOffsetY']
    points = []
    for dx, dy, deg in ((a,b,0),(-a,b,90),(-a,-b,180),(a,-b,270)):
        for i in range(7):
            angle = radians(deg + i * 15)
            points.extend((round(x+dx+r*cos(angle),6),round(y+dy+r*sin(angle),6)))
    return [*points[:2], 'L', *points[2:], *points[:2]]


def _paste(fp, index, polygon):
    fp.append(rec('FILL', f'e{700 + index}', dict(
        groupId=0, netName='', layerId=7, width=0, fillStyle='SOLID',
        path=[polygon], locked=False, zIndex=700 + index,
        isBridgingCopper=False, networkList=[], refs=[])))


def _rpa():
    # TI TPS56837 RPA0010A drawing 4224047/A, 0.10 mm stencil.
    # 0.20 mm web on both pins, 89.7% combined nominal paste area.
    for y in (.375, 1.325):
        yield .37, y, .25, .75
    for y in (-1.225, -.075):
        yield -.21, y, .4, .95


def _tdson():
    # Infineon BSC010N04LS6, Rev. 2.3 Fig. 2. The three source lands
    # on this PCB are separate. Keep both openings on their own copper
    # with 0.15 mm between the two rows. Centre the drain pin openings
    # 0.05 mm farther out than Fig. 2 to stay on the split drain lands.
    for x in (-1.905, -.635, .635):
        yield x, 2.55, .68, .45
        yield x, 3.10, .4, .35
    yield 1.905, 2.875, .4, .8
    for x in (-1.905, -.635, .635, 1.905):
        yield x, -2.925, .4, .8
    for x in (-.965, .965):
        for y in (-1.42, .18):
            yield x, y, 1.7, 1.4


def _patch(path, board=False):
    docs = read(path)
    changed = False
    for fp in docs:
        if fp[0][1]['docType'] != 'FOOTPRINT' or title(fp) != 'R0603':
            continue
        # The library windows protrude onto mask. Use the two copper lands
        # themselves as paste apertures, with no expansion on either side.
        fp[:] = [(h,v) for h,v in fp if not (h['type']=='FILL' and v['layerId']==7)]
        for _, pad in collect(fp, 'PAD'):
            pad['topPasteExpansion'] = pad['bottomPasteExpansion'] = 0
        update(fp)
        tick(fp)
        changed = True
    for name, apertures, count in (('RD_RPA10', _rpa, 10), ('RD_TDSON8', _tdson, 9)):
        matches = [f for f in docs if f[0][1]['docType'] == 'FOOTPRINT' and title(f) == name]
        if not matches and not board:
            continue
        fp, = matches
        pads = {int(p['num']): p for _, p in collect(fp, 'PAD')}
        if set(pads) != set(range(1, count + 1)):
            raise ValueError(f'Unexpected pad numbering on {name}')
        windows = [_window(*a) for a in apertures()]
        if name == 'RD_RPA10':
            # TI R0.05 on 0.25 mm lands. The EasyEDA radius field is a
            # percentage of half the short side. Square corners leave <0.10 mm
            # of mask diagonally between pin pairs 1/10 and 4/5.
            for pin in (1, 2, 3, 4, 5, 7, 10):
                pads[pin]['defaultPad']['radius'] = 40
                windows.append(_rounded(pads[pin]))
            for pin, pad in pads.items():
                # Cover chord error on the expanded polygon at VIN corners.
                pad['topSolderExpansion'] = round((.073 if pin == 8 else .071) / MM, 6)
            # With manual mask expansion Pro can omit the automatic
            # polygon aperture. Keep the full VIN comb explicitly.
            windows.append(pads[8]['defaultPad']['path'].copy())
            selected = tuple(pads)
        else:
            selected = tuple(pads)
        for pin in selected:
            pad = pads[pin]
            # Native EasyEDA library convention (-100 mm). Both values are
            # required for the exporter to suppress the default pad flash.
            pad['topPasteExpansion'] = pad['bottomPasteExpansion'] = -3937
        ids = {f'e{700 + index}' for index, _ in enumerate(windows)}
        for h, v in fp:
            if h.get('id') in ids and (h['type'] != 'FILL' or v['layerId'] != 7):
                raise ValueError(f'Paste ID collision on {name}')
        fp[:] = [(h, v) for h, v in fp if h.get('id') not in ids]
        for index, polygon in enumerate(windows):
            _paste(fp, index, polygon)
        update(fp)
        tick(fp)
        changed = True
    if changed:
        write(path, docs)


def apply(proj):
    """Update the three footprints, including their embedded copies."""
    proj = Path(proj)
    _patch(proj / 'pcb/PCB1.epcb2', board=True)
    for path in (proj / 'sch').rglob('*.esch2'):
        _patch(path)
