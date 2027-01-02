"""Apply the SMT corrections to the verified v0.9.3 project only."""

import hashlib
import sys
import zipfile

import smt_lands
import smt_silk
from dfm_stencil import _paste, _window
from integrate import MM, ROOT, collect, read, tick, title, update, write
from jlc_update import revise

SOURCE = ROOT / 'old/v0.9.3-before-smt'
SOURCE_SHA = 'a5f73093cc04175cbd990fcd95a2378bfa7bc52c5cb8cfe461d807de42d36164'


def via_offsets(board):
    # Mirror battery_routes.route. Neither the Kelvin pickup nor the bus changes.
    moves = {(x, 150.4): (x, 149.96) for x in (39.4, 41, 42.6, 44.2)}
    moves.update({(39, y): (38.60, y) for y in (152.3, 153.9, 155.5)})
    for _, v in collect(board, 'VIA'):
        pt = round(v['centerX'] * MM, 3), round(-v['centerY'] * MM, 3)
        if pt in moves:
            assert v['netName'] == 'SHUNT_HI' and round(v['holeDiameter'] * MM, 3) == .40
            x, y = moves.pop(pt)
            v.update(centerX=round(x / MM, 5), centerY=round(-y / MM, 5))
    assert not moves


def apertures():
    # Infineon BSC010N04LS6 rev 2.3, fig 2, +y toward the battery connector.
    for i in range(3):
        yield -1.815 + 1.1 * i, 2.525, .90, .40
        yield -1.905 + 1.27 * i, 3.1, .40, .35
    yield 1.905, 2.875, .40, .80
    for i in range(4):
        yield -1.905 + 1.27 * i, -2.875, .40, .80
    for x in (-.965, .965):
        for y in (-1.42, .18):
            yield x, y, 1.70, 1.40


def comb(left, right, inner, shoulder, outer, leads):
    # The complete area under each comb is part of one solid power bus.
    points = [(left, inner), (right, inner)]
    for i in reversed(range(leads)):
        x = -1.905 + 1.27 * i
        if i == leads - 1:
            points.append((right, shoulder))
        if abs(right - x - .25) > 1e-6 or i < leads - 1:
            points.append((x + .25, shoulder))
        points.extend([(x + .25, outer), (x - .25, outer), (x - .25, shoulder)])
    points.extend([(left, shoulder), (left, inner)])
    path = [round(a / MM, 6) for x, y in points for a in (x, -y)]
    path.insert(2, 'L')
    return path


def mosfet(fp):
    pads = {int(p['num']): p for _, p in collect(fp, 'PAD')}
    assert set(pads) == set(range(1, 10))
    # Keep the separate logical terminals for ERC. Lands 1..3 and 5..9
    # share the continuous copper of VBAT_RAW and SHUNT_HI respectively.
    for n, pad in pads.items():
        if n != 4:
            pad['topSolderExpansion'] = -3937
        if n < 9:
            pad['defaultPad']['width'] = round(.50 / MM, 6)
    fp[:] = [(k, p) for k, p in fp if not (k['type'] == 'FILL' and p['layerId'] == 7)]
    for i, window in enumerate(apertures()):
        _paste(fp, i, _window(*window))
    for i, region in enumerate((comb(-2.305, .885, 2.27, 2.775, 3.325, 3),
                                comb(-2.205, 2.205, 1.13, -2.525, -3.325, 4)), 15):
        _paste(fp, i, region)
        fp[-1][1]['layerId'] = 5
    update(fp)
    tick(fp)


def build(folder):
    import smt_sensor

    if folder.resolve().parent != (ROOT / 'automation').resolve():
        raise ValueError('Choose a new pcb/automation subfolder')
    source = SOURCE / 'RobotDog_Main_EasyEDA_Pro.zip'
    assert hashlib.sha256(source.read_bytes()).hexdigest() == SOURCE_SHA
    folder.mkdir()
    with zipfile.ZipFile(source) as archive:
        archive.extractall(folder)
    proj = folder / 'RobotDog_Main'
    board = proj / 'pcb/PCB1.epcb2'
    for path in [board, *sorted((proj / 'sch').rglob('*.esch2'))]:
        docs = read(path)
        matches = [f for f in docs if f[0][1]['docType'] == 'FOOTPRINT' and title(f) == 'RD_TDSON8']
        if path == board:
            assert len(matches) == 1
            via_offsets(docs[-1])
        for fp in matches:
            mosfet(fp)
        if matches:
            write(path, docs)
    smt_lands.apply(proj)
    smt_sensor.apply(proj)
    smt_silk.apply(proj)
    revise(proj, '0.9.4')


if __name__ == '__main__':
    build(ROOT / 'automation' / sys.argv[1])
