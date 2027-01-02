"""Rebuild v0.9.8 from the archived v0.9.7 project, keeping native U25 at 0°."""
import csv
import hashlib
import json
import sys
import zipfile

from integrate import MM, ROOT, collect, read, rec, tick, uid, update, write
from jlc_update import revise

SOURCE = ROOT / 'old/v0.9.7-before-dfm-fixes'
SOURCE_SHA = 'fdcc72f22ff953154a1308ea7740a89d8eaf9910297a174bcb072c0ebf9d8a25'


def adjust(board):
    """Patch docs[-1] in memory. Caller applies tick(board), update(board)."""
    def point(obj, prefix, old, new):
        x, y = prefix + 'X', prefix + 'Y'
        assert (round(obj[x] * MM, 5), round(-obj[y] * MM, 5)) == old
        if old[0] != new[0]:
            obj[x] = round(new[0] / MM, 6)
        if old[1] != new[1]:
            obj[y] = round(-new[1] / MM, 6)

    vias = {h['id']: obj for h, obj in collect(board, 'VIA')}
    lines = {h['id']: obj for h, obj in collect(board, 'LINE')}

    # Move the LOGIC_5V tap away from L5.2 along the existing top diagonal.
    # A short 45° bottom jog preserves the rest of the 0.25 mm run.
    via = vias['1d1689029b3d282c']
    front, back = lines['d8c1075ad849d4de'], lines['a7ec18570d05f38e']
    assert via['netName'] == front['netName'] == back['netName'] == 'LOGIC_5V'
    assert (front['layerId'], back['layerId']) == (1, 2)
    old, new = (18.70, 98.60), (18.45, 98.85)
    point(via, 'center', old, new)
    point(front, 'start', old, new)
    point(back, 'end', old, (18.70, 99.10))
    jog = dict(back, startX=back['endX'], startY=back['endY'],
               endX=via['centerX'], endY=via['centerY'])
    board.append(rec('LINE', uid('L5-logic-5V-tap-jog'), jog))

    # Continue the existing C19 GND diagonal, keeping both IMU taps level.
    via, wire = vias['776d4cacaef4bf36'], lines['59dd9c87905d8f9f']
    assert via['netName'] == wire['netName'] == 'GND' and wire['layerId'] == 1
    point(via, 'center', (51, 59), (51.10, 58.90))
    point(wire, 'end', (51, 59), (51.10, 58.90))

    # Shift just the printed reference away from the MUX_EN_N drill.
    (text,) = [obj for _, obj in collect(board, 'ATTR')
               if obj['key'] == 'Designator' and obj['value'] == 'C16']
    assert text['layerId'] == 3 and round(-text['y'] * MM, 5) == 60.55
    text['y'] = round(-60.75 / MM, 6)


def tables(folder):
    def table(path):
        with (SOURCE / 'exports' / path).open(encoding='utf-8-sig', newline='') as f:
            return list(csv.reader(f))

    def emit(name, rows):
        with (folder / name).open('w', encoding='utf-8-sig', newline='') as f:
            csv.writer(f, lineterminator='\n').writerows(rows)

    # Both BOMs use the same U25 model and thus a single set of coordinates.
    cpl = table('smt-dfm/JLCDFM_quote_CPL_v0.9.7.csv')
    assert [r for r in cpl if r[0] == 'U25'] == [['U25', '17.4000mm', '-88.5000mm', 'Top', '0']]
    assert len(set(r[0] for r in cpl[1:])) == len(cpl) - 1 == 221
    emit('JLCDFM_CPL_v0.9.8.csv', cpl)
    for prefix in ('smt-dfm/RobotDog_BOM', 'quote/JLCPCB_quote_BOM'):
        bom = table(prefix + '_v0.9.7.csv')
        (u25,) = [r for r in bom if r[1] == 'U25']
        assert u25[0] == 'TPS54302DDCR' and u25[3] in ('C316459', 'C311983')
        u25[3] = 'C311983'
        assert sorted(d for r in bom[1:] for d in r[1].split(',')) == sorted(r[0] for r in cpl[1:])
        emit(prefix.split('/')[1] + '_v0.9.8.csv', bom)


def build(folder):
    if folder.resolve().parent != (ROOT / 'automation').resolve():
        raise ValueError('Choose a new pcb/automation work folder')
    src = SOURCE / 'RobotDog_Main_EasyEDA_Pro.zip'
    assert hashlib.sha256(src.read_bytes()).hexdigest() == SOURCE_SHA
    folder.mkdir()
    with zipfile.ZipFile(src) as archive:
        archive.extractall(folder)

    proj = folder / 'RobotDog_Main'
    pcb = proj / 'pcb/PCB1.epcb2'
    for path in (pcb, proj / 'sch/Main/07_Logic_Supply.esch2'):
        docs = read(path)
        (device,) = [d for d in docs if d[0][1]['uuid'] == 'e8e174910271fe92']
        attrs = device[1][1]['attributes']
        assert attrs['Manufacturer Part'] == 'TPS54302DDCR'
        attrs.update({'LCSC Part #': 'C311983', 'Supplier': 'LCSC'})
        update(device)
        tick(device)
        if path == pcb:
            board = docs[-1]
            adjust(board)
            (label,) = [v for _, v in collect(board, 'STRING') if v['text'] == 'J V0.9.7 4L']
            label['text'] = 'J V0.9.8 4L'
        write(path, docs)
    revise(proj, '0.9.8')
    silk = json.loads((SOURCE / 'exports/pcb/silk.json').read_bytes())
    silk.pop('outlines', None)
    for obj in silk['labels']:
        obj.pop('path', None)
        if obj['text'] == 'C16':
            obj['y'] = 60.75
        if obj['text'] == 'J V0.9.7 4L':
            obj['text'] = 'J V0.9.8 4L'
    (folder / 'silk.json').write_bytes((json.dumps(silk, indent=2) + '\n').encode())
    tables(folder)


if __name__ == '__main__':
    build(ROOT / 'automation' / sys.argv[1])
