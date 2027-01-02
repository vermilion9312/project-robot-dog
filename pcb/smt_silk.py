"""v0.9.4 top legend for the single-board assembly.

Edit only a staged copy of v0.9.3. Footprint geometry is in local mm, Y up.
The native mechanical outlines and assembly drawings remain intact.
"""

import json
from pathlib import Path

from dfm_outline import dot, line
from integrate import MM, ROOT, collect, read, rec, tick, title, uid, update, write

SOURCE = ROOT / 'old/v0.9.3-before-smt/exports/pcb/silk.json'
OLD_TEXT = 'J V0.9.3 4L'
NEW_TEXT = 'J V0.9.4 4L'


def _marks(name, polys):
    """Return replacement top ink, or None to retain a verified package."""
    if name in ('CONN-TH_22035045', 'CONN-TH_6P-P2.50_22035065'):
        # Housing runs from Y -3.10 to +1.80. The arrow points in toward
        # contact 1. Two short ticks mark the locking wall between the
        # outer pin legends and the ends of the connector.
        x = 7.95 if '22035065' in name else 5.45
        return [
            line(x - .35, 2.88, x + .35, 2.88, x - .26, 2.22, x - .35, 2.88),
            line(-x - .45, -3.48, -x + .45, -3.48),
            line(x - .45, -3.48, x + .45, -3.48),
        ]
    if name == 'RD_XT60PB-M':
        # Pin 1 (+VB) is at negative local X. Keep the square corner
        # on that end, clear of the protection circuit's via field.
        return [
            line(-8.3, -3.6, -8.3, -4.7, -7.2, -4.7),
            line(6.15, -4.7, 7.45, -4.7),
            line(6.15, 4.7, 7.45, 4.7),
        ]
    if name in ('RD_XAL7030', 'RD_XAL7030_10uH'):
        # Allow an 8 mm square including terminals on all five coils.
        return [line(3.2, -4.35, 4.35, -4.35, 4.35, -3.2)]
    if name.startswith(('TSSOP-28_', 'SOIC-24_')) or name == 'RD_TSSOP24':
        # Keep each library's outside pin-one dot. The inset body box
        # disappears beneath the IC and there are vias at the short ends.
        pin1, = [v for v in polys if v['path'][0] == 'CIRCLE']
        return [(pin1['width'] * MM, pin1['path'])]
    if name.startswith('SW-SMD_'):
        return [line(-1.7, y, 1.7, y) for y in (-1.98, 1.98)]
    if name.startswith('HDR-TH_2P-P2.54-'):
        return [dot(-2.98, 0, .48), line(2.98, -.88, 2.98, .88)]
    if name.startswith('HDR-SMD_14P'):
        return [line(-4.82, -1.7, -4.82, 1.7), line(4.82, -1.7, 4.82, .85),
                dot(-4.75, -2.5)]
    if name.startswith('CRYSTAL-SMD_'):
        return [line(-2.0, y, 2.0, y) for y in (-2.8, 2.8)]
    return None


def _refresh(doc):
    silk = [(h, v) for h, v in collect(doc, 'POLY') if v['layerId'] == 3]
    marks = _marks(title(doc), [v for _, v in silk])
    if marks is None:
        return False
    for i, (width, path) in enumerate(marks):
        if i < len(silk):
            v = silk[i][1]
        else:
            v = dict(silk[0][1], zIndex=max(val.get('zIndex', 0) for _, val in doc if val) + 1)
            doc.append(rec('POLY', uid(f'v094-silk-{title(doc)}-{i}'), v))
        v.update(width=max(.18, width) / MM, path=path)
    obsolete = {h['id'] for h, _ in silk[len(marks):]}
    doc[:] = [pair for pair in doc if pair[0].get('id') not in obsolete]
    tick(doc)
    update(doc)
    return True


def apply(proj):
    """Update the PCB and embedded copies, then stage metadata for dfm_plot."""
    proj = Path(proj)
    silk = json.loads(SOURCE.read_bytes())
    silk.pop('outlines', None)
    version, = [label for label in silk['labels'] if label['text'] == OLD_TEXT]
    version['text'] = NEW_TEXT
    for label in silk['labels']:
        label.pop('path', None)  # Re-read the actual strokes from the new GTO.
    for path in [proj / 'pcb/PCB1.epcb2', *sorted((proj / 'sch').rglob('*.esch2'))]:
        docs = read(path)
        changed = False
        for doc in docs:
            if doc[0][1]['docType'] == 'FOOTPRINT':
                changed |= _refresh(doc)
        if path.suffix == '.epcb2':
            board = docs[-1]
            text, = [v for _, v in collect(board, 'STRING') if v['text'] == OLD_TEXT]
            text['text'] = NEW_TEXT
            update(board)
            changed = True
        if changed:
            write(path, docs)
    (proj.parent / 'silk.json').write_bytes((json.dumps(silk, indent=2) + '\n').encode())
