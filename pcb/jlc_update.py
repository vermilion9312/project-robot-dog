"""Build the JLCDFM revision from a byte-verified v0.9.2 work copy."""

import hashlib
import json
import sys
import zipfile

from integrate import MM, ROOT, attr, collect, docid, read, stamp, tick, update, write

SOURCE = ROOT / 'old/v0.9.2-before-jlcdfm'
BASE_SHA = '1fb125b7994713d478bff735ebf800ea81816a9df57b8dc5b87dce5814750dec'


def holes_and_copper(proj):
    path = proj / 'pcb/PCB1.epcb2'
    docs = read(path)
    board = docs[-1]
    # Native multilayer drill-only circular fills, like J11's two alignment holes.
    # Non-plated PAD objects emit flashes on all four layers, even with zero ring.
    holes = collect(board, 'PAD')
    assert {p['num'] for _, p in holes} == {f'H{i}' for i in range(1, 11)}
    for key, pad in holes:
        assert not pad['plated'] and pad['layerId'] == 12 and not pad['netName']
        assert pad['hole']['holeType'] == 'ROUND' and pad['hole']['width'] == pad['hole']['height']
        circle = ['CIRCLE', pad['centerX'], pad['centerY'], pad['hole']['width'] / 2]
        key['type'] = 'FILL'
        pad.clear()
        pad.update(
            partitionId='',
            groupId=0,
            netName='',
            layerId=12,
            width=0.2,
            fillStyle='SOLID',
            path=circle,
            locked=False,
            zIndex=-1,
            isBridgingCopper=False,
            networkList=[],
            refs=[],
        )
    for _, via in collect(board, 'VIA'):
        drill = round(via['holeDiameter'] * MM, 3)
        if drill == 0.30:
            via['viaDiameter'] = round(0.615 / MM, 6)
        else:
            assert drill == 0.40 and round(via['viaDiameter'] * MM, 3) == 0.75
    for _, pour in collect(board, 'POUR'):
        if pour['layerId'] == 16:
            pour['pourType']['fineness'] = 7
    update(board)
    tick(board)
    write(path, docs)


def revise(proj, revision='0.9.3'):
    meta_path = proj / 'RobotDog_Main.eprj3'
    meta = json.loads(meta_path.read_bytes())
    for path in (proj / 'sch/Main').glob('*.esch2'):
        docs = read(path)
        attr(docs[-1], 'Version')['value'] = 'v' + revision
        update(docs[-1])
        write(path, docs)
        meta['profile']['sheets'][docid(docs[-1])].update(version=str(stamp), updateTime=stamp)
    pcb = proj / 'pcb/PCB1.epcb2'
    docs = read(pcb)
    update(docs[-1])
    tick(docs[-1])
    write(pcb, docs)
    meta['profile']['pcbs'][docid(docs[-1])].update(version=str(stamp), updateTime=stamp)
    meta_path.write_bytes(json.dumps(meta, ensure_ascii=False, indent=2).encode())


def build(folder):
    import jlc_lines
    import jlc_mask
    import jlc_silk

    if folder.resolve().parent != (ROOT / 'automation').resolve():
        raise ValueError('Choose a new pcb/automation subfolder')
    folder.mkdir()
    with zipfile.ZipFile(SOURCE / 'RobotDog_Main_EasyEDA_Pro.zip') as archive:
        archive.extractall(folder)
    proj = folder / 'RobotDog_Main'
    assert hashlib.sha256((proj / 'pcb/PCB1.epcb2').read_bytes()).hexdigest() == BASE_SHA
    jlc_lines.apply(proj)
    holes_and_copper(proj)
    jlc_mask.apply(proj)
    jlc_silk.apply(proj)
    revise(proj)


if __name__ == '__main__':
    build(ROOT / 'automation' / sys.argv[1])
