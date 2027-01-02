"""Migrate the routed v0.9 project to a two-pin BOOT0 header.

Use migrate(project) with the RobotDog_Main directory of an extracted copy.
This step preserves pad nets, instance IDs, and unrelated project libraries.
Reapply placement, silk and routing to the copy before running the editor audit.
"""
from copy import deepcopy
from pathlib import Path
import json
from integrate import MM, ROOT, attr, collect, docid, dump, read, rec, stamp, tick, title, uid, update, write

SOURCE = ROOT / 'old/v0.9-models/RobotDog_Main_EasyEDA_Pro.zip'
MPN = 'B-2100S02P-A110'
PACKAGE = 'HDR-TH_2P-P2.54-V-M-1'
SYMBOL = 'RD_JP1_BOOT0'
DRILL = 1.10
# EasyEDA Pro system library, LCSC C124375 (Ckmtw), 6 mm mating length.
# https://www.lcsc.com/product-detail/C124375.html
MODEL = '70340d9e381f4936b1a8d2d4f934ccc6'
TRANSFORM = '200,100,0,0,0,0,0,0,-118.11'
VERSION = 'v0.9.1'
STOCK_FIELDS = ('Supplier Part', 'Supplier', 'JLCPCB Part Class', 'LCSC Part Name')


def clone(template, name):
    doc = deepcopy(template)
    doc[0][1]['uuid'] = uid('BOOT0-' + doc[0][1]['docType'] + '-' + name)
    doc[1][1] = dict(title=name, source='', tags=[], description='BOOT0 jumper, 1x2 vertical male header')
    update(doc)
    return doc


def link(doc):
    return dump(dict(name=title(doc), uuid=docid(doc), source=''))


def library(board, page):
    # Reuse the pin endpoints at ±20 so the existing schematic wires stay on grid.
    proto = next(d for d in board if title(d) == '0603WAF0000T5E' and d[0][1]['docType'] == 'DEVICE')
    old = proto[1][1]['attributes']
    symbol = clone(next(d for d in board if docid(d) == old['Symbol']), SYMBOL)
    symbol[1][1]['docType'] = 2
    part = SYMBOL + '.1'
    symbol[:] = [(h, v) for h, v in symbol if h['type'] not in ('RECT', 'ELE_PLACEHOLDER')]
    for h, v in symbol:
        if h['type'] == 'PART':
            h['id'] = v['title'] = part
            v['BBOX'] = [-8, -4, 8, 4]
        if 'partId' in v:
            v['partId'] = part
        if h['type'] == 'PIN':
            v['length'] = 12
        if h['type'] == 'ATTR':
            if v['key'] == 'Pin Type':
                v['value'] = 'Undefined'
            elif v['key'] == 'Designator':
                v['value'] = 'JP?'
            elif v['key'] == 'Symbol':
                v['value'] = SYMBOL
    circle = next(v for d in page for h, v in collect(d, 'CIRCLE'))
    for i, x in enumerate((-5, 5)):
        symbol.append(rec('CIRCLE', 'contact' + str(i), dict(circle, centerX=x, centerY=0,
                          radius=3, partId=part, zIndex=12+i, fillColor=None, strokeWidth=1)))
    tick(symbol)

    # Match the catalog pad geometry and keep R4's original pad IDs. The 0-ohm
    # resistor library is shared with R9 and must not itself be changed.
    template = next(d for d in board if title(d) == 'CONN-TH_22035045' and d[0][1]['docType'] == 'FOOTPRINT')
    fp = clone(template, PACKAGE)
    fp[:] = [(h, v) for h, v in fp if h['type'] not in ('POLY', 'PAD')]
    attr(fp, 'Footprint')['value'] = PACKAGE
    attr(fp, 'Designator')['value'] = 'JP?'
    pad_ids = {'1': 'e8', '2': 'e7'}
    for h, v in collect(template, 'PAD'):
        num = v['num']
        if num not in pad_ids:
            continue
        p = deepcopy(v)
        p.update(centerX=-50 if num == '1' else 50, centerY=0)
        for item, size in ((p['defaultPad'], 1.80), (p['hole'], DRILL)):
            item.update(width=round(size/MM, 5), height=round(size/MM, 5))
        fp.append(rec('PAD', pad_ids[num], p))
    box = [-100, -50, 'L', 100, -50, 100, 50, -100, 50, -100, -50]
    for i, layer in enumerate((48, 3)):
        v = next(v for h, v in collect(template, 'POLY') if v['layerId'] == layer)
        fp.append(rec('POLY', 'outline'+str(i), dict(v, path=box)))
    tick(fp)

    device = clone(proto, MPN)
    device[1][1]['attributes'] = {
        'Manufacturer': 'Ckmtw', 'Manufacturer Part': MPN, 'Supplier Footprint': 'Through Hole,P=2.54mm',
        'Datasheet': 'https://www.lcsc.com/product-detail/C124375.html',
        'Add into BOM': 'yes', 'Convert to PCB': 'yes',
        'Symbol': docid(symbol), 'Footprint': docid(fp), 'Designator': 'JP?',
        '3D Model': MODEL, '3D Model Title': PACKAGE, '3D Model Transform': TRANSFORM,
        'Value': 'BOOT0', 'Name': '={Value}', 'Description': 'BOOT0 jumper, open for normal execution',
        'SymbolName': link(symbol), 'FootprintName': link(fp)}
    return [symbol, fp, tick(device)]


def replace(docs, libs):
    symbol, fp, device = libs
    page = docs[-1]
    pcb = page[0][1]['docType'] == 'PCB'
    parent, = [v['parentId'] for h, v in collect(page, 'ATTR')
               if v['key'] == 'Designator' and v['value'] == 'R4']
    c = next(v for h, v in collect(page, 'COMPONENT') if h['id'] == parent)
    props = device[1][1]['attributes']
    if pcb:
        c['attrs'].pop('DNP', None)
        c['attrs'].update({'Add into BOM': 'yes', 'DeviceName': link(device)})
        nets = {json.loads(h['id'])[2]: v['padNet'] for h, v in collect(page, 'PAD_NET')
                if json.loads(h['id'])[1] == parent}
        if nets != {'1': 'BOOT0', '2': 'MAIN_3V3'}:
            raise ValueError(nets)
    else:
        c['partId'] = SYMBOL + '.1'
        page[:] = [(h, v) for h, v in page if not (
            h['type'] == 'ATTR' and v and v['parentId'] == parent and
            v['key'] in ('Tolerance', 'Power(Watts)', 'Temperature Coefficient',
                         'Voltage-Supply(Max)', 'Operating Temperature', 'Type', 'DNP'))]
        note, = [v for h, v in collect(page, 'TEXT') if v['value'].startswith('R4 = 0R, DNP')]
        note['value'] = 'JP1 BOOT0    OPEN: RUN    SHORT: BOOT'
    for h, v in collect(page, 'ATTR'):
        if v['parentId'] != parent:
            continue
        key = v['key']
        if key == 'Designator':
            v['value'] = 'JP1'
        elif key == 'Device':
            v['value'] = docid(device)
        elif key in STOCK_FIELDS:
            # A local two-contact symbol is not a stock LCSC library device.
            # Keep the original ordering code in the datasheet URL and BOM.
            v['value'] = ''
        elif key == 'Footprint' and not pcb:
            v['value'] = None
        elif key in props:
            v['value'] = props[key]
    for lib in libs:
        kind = lib[0][1]['docType']
        i = next(i for i, d in enumerate(docs) if d[0][1]['docType'] == kind)
        docs.insert(i, deepcopy(lib))
    tick(page)


def migrate(project):
    project = Path(project)
    profile = project/'RobotDog_Main.eprj3'
    meta = json.loads(profile.read_bytes())
    pcb = project/'pcb/PCB1.epcb2'
    paths = sorted((project/'sch/Main').glob('*.esch2'))
    board = read(pcb)
    first = read(paths[0])
    libs = library(board, first)
    for path in [*paths, pcb]:
        if path == pcb:
            docs = board
            section = 'pcbs'
        else:
            docs = first if path == paths[0] else read(path)
            section = 'sheets'
            attr(docs[-1], 'Version')['value'] = VERSION
        if path in (paths[0], pcb):
            replace(docs, libs)
        update(docs[-1])
        write(path, docs)
        meta['profile'][section][docid(docs[-1])].update(version=str(stamp), updateTime=stamp)
    profile.write_bytes(json.dumps(meta, ensure_ascii=False, indent=2).encode())
    return project


def build(name):
    """Prepare new copies under automation. Refill copper with check_editor --rebuild."""
    import zipfile
    from place_integrated import export as place
    from route_board import run, export
    work = ROOT/'automation'
    source, placed, routed = (work/(name+suffix) for suffix in ('-source','-placed',''))
    if any(folder.resolve().parent != work.resolve() or folder.exists()
           for folder in (source, placed, routed)):
        raise ValueError('Choose a new name below pcb/automation')
    with zipfile.ZipFile(SOURCE) as z:
        z.extractall(source)
    proj = migrate(source/'RobotDog_Main')
    pcb = proj/'pcb/PCB1.epcb2'
    docs = read(pcb)
    board = docs[-1]
    replaced = {'STRING','VIA','LINE','FILL','POUR','POURED'}
    board[:] = [(h,v) for h,v in board if h['type'] not in replaced]
    tick(board)
    update(board)
    write(pcb, docs)
    place(placed.name, source.name)
    export(run(routed, reuse=True), routed, placed)
    print('python -B pcb/check_editor.py --sync', name)
    print('python -B pcb/check_editor.py --rebuild', name)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', help='new work copy below pcb/automation')
    build(parser.parse_args().target)
