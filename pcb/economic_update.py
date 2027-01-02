"""Migrate the archived v0.9.6 native project, BOM and positions to v0.9.7."""
import csv
import hashlib
import json
import sys
import zipfile

import imu_pcb
import imu_sch
from integrate import ROOT, collect, docid, read, tick, update, write
from jlc_update import revise
from layout import parts

SOURCE = ROOT / 'old/v0.9.6-before-economic'
SOURCE_SHA = '49559e7b44eb791a83d0b3a344c2a9be0952c02a601dd06e8a5f242a2c1d9501'
OBSOLETE = {'15490ed9a81605a6', 'c78671dd1706e5d4', '602fef8c37e70fff', '9f2976532fab920e'}
SUBS = {
    'GRM32ER71H106KA12L': ('CL32B106KBJNNNE', 'C138687', 'Samsung'),
    'GRM32ER71E226KE15L': ('CL32B226KAJNNNE', 'C309062', 'Samsung'),
    '0603WAF1332T5E': ('0603WAF1302T5E', 'C22797', 'UNI-ROYAL'),
    '0603WAF2700T5E': ('0603WAF5600T5E', 'C23204', 'UNI-ROYAL'),
    'CL10B103KB8NNNC': ('0603B103K500NT', 'C57112', 'FH'),
    'BZT52C12-7-F': ('BZT52B12', 'C22395569', 'HJC'),
}
NAMES = {old: new for old, (new, _, _) in SUBS.items()}
NAMES.update({
    'MPU-6000': 'LSM6DSVETR', 'MPU6000 0x68': 'LSM6DSVETR 0x6A', 'C92401': 'C41785564',
    'QFN-24_L4.0-W4.0-P0.50-BL-EP2.7': imu_pcb.FP_NAME, 'J V0.9.6 4L': 'J V0.9.7 4L',
    '"13.3k"': '"13k"', '"270R"': '"560R"',
})


def library(doc):
    meta = doc[1][1]
    attrs = meta.get('attributes', {})
    old = attrs.get('Manufacturer Part')
    if docid(doc) == '69ca71acc7c9a4de':
        imu_sch.symbol(doc)
    if old == 'MPU-6000':
        meta.pop('images', None)
        meta['source'] = '532456c916f74bc9b2435bcb91efd03d|0819f05c4eef4c71ace90d822a990e87'
        attrs.update({
            'LCSC Part Name': 'LSM6DSVETR', 'Manufacturer': 'ST(意法半导体)',
            'Supplier Footprint': 'LGA-14L(2.5x3)',
            '3D Model': 'ba71f3cdab504178a9a45bd067d2295b',
            '3D Model Title': 'LGA-14_L2.5-W3.0-H0.9-P0.50',
            '3D Model Transform': '118.11,98.425,0,0,0,0,-0.005,0.0005,0',
            'Voltage - Supply': '1.71V~3.6V', 'Cache Size': '4.5KB', 'Standby Current': '2.6uA',
            'Gyroscope Measurement Range (MAX)': '±4000dps', 'Interface': 'I3C；I2C；SPI',
            'Features': '-', 'Description': 'LSM6DSVETR 6-axis IMU, Mode 1 (I2C)',
            'Datasheet': 'https://item.szlcsc.com/datasheet/LSM6DSVETR/43655008.html',
        })
    if old in SUBS:
        _, code, maker = SUBS[old]
        attrs.update(Manufacturer=maker, Supplier='LCSC', Datasheet='https://jlcpcb.com/partdetail/' + code)
        attrs['LCSC Part #'] = code


def transform(path, board):
    docs = [d for d in read(path) if docid(d) not in OBSOLETE]
    if path == board:
        imu_pcb.patch(docs)
        for _, v in collect(docs[-1], 'ATTR'):
            if v['key'] == 'Designator' and v['value'] == 'C16':
                v.update(x=imu_pcb.mil(55.9), y=imu_pcb.mil(-60.55))
    elif path.name.startswith('04_'):
        imu_sch.sheet(docs[-1])
    for i, doc in enumerate(docs):
        raw = json.dumps(doc, ensure_ascii=False)
        if i < len(docs) - 1:
            if path != board and docid(doc) == imu_pcb.FP_ID:
                imu_pcb.footprint(doc)
            library(doc)
        new = json.dumps(doc, ensure_ascii=False)
        for old, name in NAMES.items():
            new = new.replace(old, name)
        if raw != new:
            docs[i] = json.loads(new)
            if i < len(docs) - 1:
                update(docs[i])
                tick(docs[i])
    write(path, docs)


def tables(folder):
    def source(path):
        with (SOURCE / 'exports' / path).open(encoding='utf-8-sig', newline='') as src:
            return list(csv.reader(src))

    def save(name, rows):
        with (folder / name).open('w', encoding='utf-8-sig', newline='') as out:
            csv.writer(out, lineterminator='\n').writerows(rows)

    rows = source('smt-dfm/JLCDFM_CPL_v0.9.6.csv')
    cpl = [rows[0]]
    for row in rows[1:]:
        ref = row[0]
        if ref in ('C17', 'C18'):
            continue
        if ref in ('U5', 'C16', 'C19'):
            p = parts[ref]
            row = [ref, f"{p['x']:.4f}mm", f"{-p['y']:.4f}mm", 'Top', str(p['a'])]
        cpl.append(row)
    assert len(cpl) - 1 == len(parts) and {r[0] for r in cpl[1:]} == set(parts)
    save('JLCDFM_CPL_v0.9.7.csv', cpl)
    for file in ('smt-dfm/RobotDog_BOM', 'quote/JLCPCB_quote_BOM'):
        old = source(file + '_v0.9.6.csv')
        bom = [old[0]]
        for mpn, refs, pkg, code in old[1:]:
            if refs == 'C17':
                continue
            if refs == 'C18,C107':
                refs = 'C107'
            if refs == 'U5':
                mpn, pkg, code = 'LSM6DSVETR', imu_pcb.FP_NAME, 'C41785564'
            if refs == 'J11' and file.startswith('quote/'):
                # Same keyed STDC14, pegs and contact length. Removable pickup pad.
                mpn, code = 'FTSH-107-01-L-DV-K-A-P', 'C7423888'
            if mpn in SUBS:
                mpn, code, _ = SUBS[mpn]
            for ref in refs.split(','):
                if ref not in ('J20', 'U25') and mpn in NAMES.values():
                    assert parts[ref]['mpn'] == mpn
            bom.append([mpn, refs, pkg, code])
        assert sorted(r for row in bom[1:] for r in row[1].split(',')) == sorted(parts)
        save(file.split('/')[1] + '_v0.9.7.csv', bom)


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
        transform(path, board)
    silk = json.loads((SOURCE / 'exports/pcb/silk.json').read_bytes())
    silk.pop('outlines', None)
    silk['hidden_refs'].remove('C18')
    silk['labels'] = [l for l in silk['labels'] if l['text'] != 'C17']
    for label in silk['labels']:
        label.pop('path', None)
        if label['text'] == 'C16':
            label.update(x=55.9, y=60.55)
        if label['text'] == 'J V0.9.6 4L':
            label['text'] = 'J V0.9.7 4L'
    (folder / 'silk.json').write_bytes((json.dumps(silk, indent=2) + '\n').encode())
    revise(proj, '0.9.7')
    tables(folder)


if __name__ == '__main__':
    build(ROOT / 'automation' / sys.argv[1])
