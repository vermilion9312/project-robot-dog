"""Attach EasyEDA Pro library models to local devices without replacing their lands."""
import json
from integrate import ROOT, docid, title, update, read, write, stamp, collect

CATALOG = json.loads((ROOT / 'models-3d.json').read_bytes())
FIELDS = ('3D Model', '3D Model Title', '3D Model Transform')


def model_attrs(device, footprint):
    # Use the stock package for passives and headers. The custom lands use
    # manufacturer part numbers and transforms aligned to local pad 1.
    a = device[1][1]['attributes']
    key = title(footprint)
    if key not in CATALOG:
        key = a.get('Manufacturer Part')
    model = CATALOG.get(key)
    if model:
        return dict(zip(FIELDS, (model['uuid'], model['title'], model['transform'])))


def bind_models(project):
    """Apply the same metadata to the PCB and the schematic's embedded libraries."""
    profile = project / 'RobotDog_Main.eprj3'
    meta = json.loads(profile.read_bytes())
    files = [project / 'pcb/PCB1.epcb2', *sorted((project / 'sch/Main').glob('*.esch2'))]
    count = 0
    for path in files:
        docs = read(path)
        footprints = {docid(d): d for d in docs if d[0][1]['docType'] == 'FOOTPRINT'}
        changed = False
        for doc in docs:
            if doc[0][1]['docType'] != 'DEVICE':
                continue
            attr = doc[1][1]['attributes']
            fp = footprints.get(attr.get('Footprint'))
            if not fp:
                continue
            model = model_attrs(doc, fp)
            if model and not attr.get('3D Model'):
                attr.update(model)
                update(doc)
                count += 1
                changed = True
        if changed:
            page = docs[-1]
            update(page)
            write(path, docs)
            section = 'pcbs' if path.suffix == '.epcb2' else 'sheets'
            meta['profile'][section][docid(page)].update(version=str(stamp), updateTime=stamp)
    if count:
        profile.write_bytes(json.dumps(meta, ensure_ascii=False, indent=2).encode())
    return count


def check_models(project, docs, parts, readback, step=None):
    """Check fitted references against the editor, libraries, and optional STEP export."""
    import re
    libraries = {docid(doc): doc for doc in docs[:-1]}
    board = {k: doc for k, doc in libraries.items() if doc[0][1]['docType'] == 'DEVICE'}
    seen = set()
    for file in sorted((project / 'sch/Main').glob('*.esch2')):
        for doc in read(file)[:-1]:
            key = docid(doc)
            if key not in board:
                continue
            seen.add(key)
            a = doc[1][1]['attributes']
            b = board[key][1][1]['attributes']
            if any(a.get(k) != b.get(k) for k in FIELDS):
                raise ValueError('Schematic/board 3D model mismatch: ' + title(doc))
    if seen != board.keys():
        raise ValueError('Missing schematic 3D model definitions')
    ids = {}
    for _, v in collect(docs[-1], 'ATTR'):
        ids.setdefault(v['parentId'], {})[v['key']] = v['value']
    models = {}
    for h, _ in collect(docs[-1], 'COMPONENT'):
        item = ids[h['id']]
        ref = item['Designator']
        dev = board[item['Device']]
        fp = libraries[item['Footprint']]
        a = dev[1][1]['attributes']
        expected = model_attrs(dev, fp)
        if expected and any(a.get(k) != v for k, v in expected.items()):
            raise ValueError('Unexpected model or transform for ' + ref)
        uuid = a.get('3D Model')
        live = readback.get(ref) or {}
        if not uuid or live.get('uuid') != uuid or not a.get('3D Model Title'):
            raise ValueError('Missing 3D model in editor: ' + ref)
        size = [float(x) for x in a['3D Model Transform'].split(',')]
        if len(size) != 9 or min(size[:2]) <= 0:
            raise ValueError('Malformed 3D model placement: ' + ref)
        models[ref] = uuid
    if models.keys() != parts.keys() or models.keys() != readback.keys():
        raise ValueError('3D model count mismatch')
    dnp = sorted(r for r, p in parts.items() if p.get('populate') == 'DNP')
    result = dict(fitted=len(parts)-len(dnp), dnp=dnp, linked=len(models),
                  unique_models=len(set(models.values())), missing=[])
    if step:
        records = re.findall(rb"=\s*PRODUCT\s*\(\s*'([^']+)'", step.read_bytes())
        refs = {s.split(b'~')[0].decode() for s in records if s.count(b'~') >= 3}
        missing = set(parts) - set(dnp) - refs
        if missing:
            raise ValueError('Missing components in STEP: ' + str(sorted(missing)))
        result.update(step_fitted=len(refs.intersection(parts.keys() - set(dnp))),
                      step_dnp=sorted(refs.intersection(dnp)))
    return result
