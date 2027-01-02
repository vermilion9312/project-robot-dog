"""Move the J11 SWDIO via clear of the alignment hole. Refill copper afterwards."""

from integrate import MM, collect, read, update, write


# Millimetres from the top left. Keep the pad end fixed and both diagonals at 45°.
OLD = ((65.8, 32.6), (65.8, 30.5), (65.2, 29.9), (66.6, 29.9), (67.0, 29.5))
NEW = ((65.8, 32.6), (65.8, 30.6), (65.2, 30.0), (66.5, 30.0), (67.0, 29.5))


def _xy(obj, key):
    return round(obj[key+'X']*MM, 5), round(-obj[key+'Y']*MM, 5)


def _path(board, points):
    lines = [v for _, v in collect(board, 'LINE') if v['netName'] == 'SWDIO']
    vias = [v for _, v in collect(board, 'VIA')
            if v['netName'] == 'SWDIO' and _xy(v, 'center') == points[2]]
    if len(vias) != 1:
        return []
    found = [(vias[0], 'center', NEW[2])]
    for i, layer in enumerate((2, 2, 1, 1)):
        pair = points[i:i+2]
        matches = []
        for line in lines:
            if line['layerId'] == layer:
                ends = (_xy(line, 'start'), _xy(line, 'end'))
                if ends == pair or ends == pair[::-1]:
                    matches.append((line, ends == pair))
        if len(matches) != 1:
            return []
        line, forward = matches[0]
        found.extend([(line, 'start', NEW[i if forward else i+1]),
                      (line, 'end', NEW[i+1 if forward else i])])
    return found


def apply(proj):
    """Patch one routed RobotDog_Main copy, leaving pours to the caller."""
    path = proj/'pcb'/'PCB1.epcb2'
    docs = read(path)
    board = docs[-1]
    if _path(board, NEW):
        return False
    edits = _path(board, OLD)
    if not edits:
        raise ValueError('J11 SWDIO via or adjacent track geometry has changed')
    for obj, key, (x, y) in edits:
        if _xy(obj, key) != (x, y):
            if obj.get('locked'):
                raise ValueError('J11 SWDIO via or track is locked')
            obj[key+'X'] = round(x/MM, 5)
            obj[key+'Y'] = round(-y/MM, 5)
    update(board)
    write(path, docs)
    return True
