"""Migrate the archived v0.9.5 design to v0.9.6 without reimporting unrelated devices."""
import hashlib
import json
import sys
import zipfile

from component_models import CATALOG, FIELDS
from integrate import ROOT, MM, collect, read, tick, title, update, write
from jlc_update import revise
from layout import parts

SOURCE = ROOT / 'old/v0.9.5-before-cost-down'
SOURCE_SHA = '38a352104c60343c63c8ed14708e785449057fef473ac96f1f6085511b037601'
NAMES = {
    'XAL7030-103MEC': parts['L5']['mpn'], 'XAL7030-332MEC': parts['L1']['mpn'],
    'RD_XAL7030_10uH': 'RD_FEXU0660S_10uH', 'RD_XAL7030': 'RD_FEXU0660S',
    'MPU-6050': 'MPU-6000', 'MPU6050': 'MPU6000', 'C24112': 'C92401',
    'AD0 = 0 -> address 0x68. CLKIN + FSYNC = GND.': '/CS = VDD, AD0 = 0 (0x68). CLKIN, FSYNC = GND.',
    'J V0.9.5 4L': 'J V0.9.6 4L',
}


def mil(mm):
    return round(mm / MM, 6)


def inductor(doc):
    # Manufacturer-recommended lands in mm. Keep 1 on the SW side (left).
    dx, w, h, body_x, body_y = 2.125, 2.25, 6.30, 6.2, 6.0
    for _, pad in collect(doc, 'PAD'):
        pad['centerX'] = mil(-dx if pad['num'] == '1' else dx)
        pad['defaultPad'].update(width=mil(w), height=mil(h))
    outline, = [p for _, p in collect(doc, 'POLY') if p['layerId'] == 48]
    x, y = mil(body_x / 2), mil(body_y / 2)
    outline['path'] = [-x, -y, 'L', x, -y, x, y, -x, y, -x, -y]


def library(doc):
    meta = doc[1][1]
    name = title(doc)
    if name == 'MPU-6000_C92401':
        meta['source'] = ''
        names = {'VLOGIC': '/CS', 'AD0': 'AD0/SDO', 'SCL': 'SCL/SCLK', 'SDA': 'SDA/SDI'}
        for _, v in collect(doc, 'ATTR'):
            if v['key'] == 'Pin Name':
                v['value'] = names.get(v['value'], v['value'])
    if name == 'MPU-6000':
        meta.pop('images', None)
        meta['source'] = 'b0a1dcba0d21465c804290cfa2dacee2|0819f05c4eef4c71ace90d822a990e87'
        meta['attributes'].update(Interface='I2C；SPI', Datasheet='https://item.szlcsc.com/datasheet/MPU-6000/93594.html')
    if name in ('RD_FEXU0660S', 'RD_FEXU0660S_10uH'):
        inductor(doc)
    for ref in ('L1', 'L5'):
        item = parts[ref]
        if name == item['mpn']:
            a = meta['attributes']
            m = CATALOG[name]
            a.update(Manufacturer='cjiang(长江微电)', Supplier='LCSC', Datasheet='https://jlcpcb.com/partdetail/' + item['lcsc'])
            # Local power footprints use our BOM's LCSC key. The stock
            # device has a different footprint and 3D library identity.
            a['LCSC Part #'] = item['lcsc']
            a['Supplier Footprint'] = 'SMD,6.2x6mm'
            a.update(dict(zip(FIELDS, (m['uuid'], m['title'], m['transform']))))
    update(doc)
    tick(doc)


def move(board):
    lookup = {h['id']: v for h, v in collect(board, 'COMPONENT')}
    for _, v in collect(board, 'ATTR'):
        if v['key'] == 'Designator' and v['value'] in ['L1', 'L2', 'L3', 'L4', 'L5']:
            ref = v['value']
            item = parts[ref]
            lookup[v['parentId']].update(x=mil(item['x']), y=mil(-item['y']))
            if ref == 'L5':
                v['x'] = mil(item['x'])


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
    for path in [board, *sorted((proj / 'sch').rglob('*.esch2'))]:
        docs = read(path)
        for i, doc in enumerate(docs):
            raw = json.dumps(doc, ensure_ascii=False)
            new = raw
            for old, name in NAMES.items():
                new = new.replace(old, name)
            if raw != new:
                docs[i] = json.loads(new)
                if i < len(docs) - 1:
                    library(docs[i])
        if path == board:
            move(docs[-1])
        write(path, docs)
    silk = json.loads((SOURCE / 'exports/pcb/silk.json').read_bytes())
    silk.pop('outlines', None)
    for label in silk['labels']:
        label.pop('path', None)
        if label['text'] == 'L5':
            label['x'] = parts['L5']['x']
        if label['text'] == 'J V0.9.5 4L':
            label['text'] = 'J V0.9.6 4L'
    (folder / 'silk.json').write_bytes((json.dumps(silk, indent=2) + '\n').encode())
    revise(proj, '0.9.6')


if __name__ == '__main__':
    build(ROOT / 'automation' / sys.argv[1])
