"""Rework only the five power packages on the verified v0.9.4 project."""
import hashlib
import json
import math
import sys
import zipfile

from dfm_stencil import _window
from integrate import MM, ROOT, collect, read, tick, title, update, write
from jlc_update import revise

SOURCE = ROOT / 'old/v0.9.4-before-power-smt'
SOURCE_SHA = 'bb1dba759d2e1ba9bbbdbf5769839e558009ce4317007f5664cb5b4ddc48321f'


def mil(mm):
    return round(mm / MM, 6)


def rounded(x, y, width, height, radius):
    """Rounded laser apertures in top view, mm, positive Y toward the battery."""
    path = []
    for dx, dy, start in [(1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)]:
        for i in range(7):
            t = math.radians(start + 15 * i)
            path.extend([mil(x + dx * (width / 2 - radius) + radius * math.cos(t)),
                         mil(-y + dy * (height / 2 - radius) + radius * math.sin(t))])
    return [*path[:2], 'L', *path[2:], *path[:2]]


def patch(fp):
    pads = {int(p['num']): p for _, p in collect(fp, 'PAD')}
    paste = {int(k['id'][1:]) - 700: p for k, p in collect(fp, 'FILL') if p['layerId'] == 7}
    if title(fp) == 'RD_RPA10':
        # TI 4224047/A. Adapt the four signal lands for placement error.
        # Preserve their original outer edges and the 0.50 mm pitch.
        assert len(pads) == 10 and set(paste) == set(range(12))
        for i in range(1, 5):
            p = pads[i]
            y = -.75 + .50 * (i - 1)
            assert abs(p['centerY'] * MM + y) < .001
            assert abs(paste[3 + i]['path'][0][1] * MM + y - .075) < .001
            p.update(centerX=mil(-1.345), topSolderExpansion=mil(.025))
            p['defaultPad'].update(width=mil(.71), height=mil(.28), radius=50)
            paste[3 + i]['path'] = [rounded(-1.27, y, .56, .28, .07)]
        # Preserve the diagonal dams at 1/10 and 4/5.
        for i in (5, 10):
            pads[i]['topSolderExpansion'] = mil(.026)
        # Keep the split and the 0.20 mm web. Radius per TI stencil example.
        for i, (x, y, w, h) in enumerate([
            (.37, .375, .25, .75), (.37, 1.325, .25, .75),
            (-.21, -1.225, .4, .95), (-.21, -.075, .4, .95),
        ]):
            assert paste[i]['path'] == [_window(x, y, w, h)]
            paste[i]['path'] = [rounded(x, y, w, h, .05)]
    else:
        # Infineon Fig. 2. Retain every source and drain window. Shift only
        # the gate aperture and size its land to keep print coverage near 60%.
        assert title(fp) == 'RD_TDSON8' and len(pads) == 9 and len(paste) == 15
        assert paste[6]['path'] == [_window(1.905, 2.875, .40, .80)]
        pads[4]['defaultPad']['width'] = mil(.540)
        pads[4]['topSolderExpansion'] = mil(.050)
        paste[6]['path'] = [_window(1.905, 2.730, .43, .79)]
    update(fp)
    tick(fp)


def build(folder):
    if folder.resolve().parent != (ROOT / 'automation').resolve():
        raise ValueError('Choose a new pcb/automation subfolder')
    source = SOURCE / 'RobotDog_Main_EasyEDA_Pro.zip'
    assert hashlib.sha256(source.read_bytes()).hexdigest() == SOURCE_SHA
    folder.mkdir()
    with zipfile.ZipFile(source) as z:
        z.extractall(folder)
    proj = folder / 'RobotDog_Main'
    board = proj / 'pcb/PCB1.epcb2'
    names = {'RD_RPA10', 'RD_TDSON8'}
    for path in [board, *sorted((proj / 'sch').rglob('*.esch2'))]:
        docs = read(path)
        found = [f for f in docs if f[0][1]['docType'] == 'FOOTPRINT' and title(f) in names]
        for fp in found:
            patch(fp)
        if path == board:
            assert len(found) == 2 and {title(f) for f in found} == names
            label, = [v for _, v in collect(docs[-1], 'STRING') if v['text'] == 'J V0.9.4 4L']
            label['text'] = 'J V0.9.5 4L'
        if found:
            write(path, docs)
    silk = json.loads((SOURCE / 'exports/pcb/silk.json').read_bytes())
    silk.pop('outlines', None)
    for label in silk['labels']:
        label.pop('path', None)
        if label['text'] == 'J V0.9.4 4L':
            label['text'] = 'J V0.9.5 4L'
    (folder / 'silk.json').write_bytes((json.dumps(silk, indent=2) + '\n').encode())
    revise(proj, '0.9.5')


if __name__ == '__main__':
    build(ROOT / 'automation' / sys.argv[1])
