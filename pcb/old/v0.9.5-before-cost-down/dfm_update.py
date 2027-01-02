"""Build v0.9.2 from the archived routed project. Work only on a new copy."""
import json
import sys
import zipfile
from shapely.geometry import Point, box
from shapely.strtree import STRtree
from integrate import ROOT, MM, collect, docid, read, stamp, tick, update, write
from board_dxf import board, keepouts, neck
from layout import parts, bodies
import dfm_drill, dfm_stencil, dfm_outline

SOURCE = ROOT / 'old/v0.9.1-before-dfm'


def legends():
    old = json.loads((SOURCE / 'exports/pcb/silk.json').read_bytes())
    labels = [l.copy() for l in old['labels'] if l['role'] != 'ref']
    for l in labels:
        ref, pin, role = l['ref'], l['pin'], l['role']
        l.update(h=1.56, stroke=.18)
        if l['text'] == 'J V0.9.1 4L':
            l['text'] = 'J V0.9.2 4L'
        if ref and ref.startswith('J'):
            x, y = parts[ref]['x'], parts[ref]['y']
            if ref == 'JP1':
                if pin:
                    l['x'] = 14.72 if pin == 1 else 15.60
            elif ref == 'J20':
                if pin == 2:
                    l['x'] = 70.20
                if role == 'group':
                    l['x'] = 73.65
            elif ref == 'J11':
                if pin:
                    l['x'] = 57.40 if pin % 2 else 72.60
                else:
                    l['y'] = 25.50
            elif ref in ('J9', 'J12', 'J13', 'J14', 'J15', 'J16'):
                if role == 'group':
                    l['y'] = 1.28 if y < 10 else 13.35
                elif ref in ('J12', 'J13'):
                    # Compact the four OLED pin legends between the two housings.
                    l.update(text=l['text'].replace(' ', ''), y=21.12, h=1.50, stroke=.20)
                else:
                    l['y'] = 9.93 if y < 10 else 21.68
            elif pin:
                l.update(x=10.16 if x < 45 else 79.84, h=1.51, stroke=.19)
            else:
                l.update(x=5.95 if ref == "J31" else 7.65 if x < 45 else 82.35, y=round(y+7.32, 3))
        elif l['text'] == 'ROBOTDOG':
            l['h'] = 1.92
        elif l['text'] in ('HAA  ABDUCTION', 'HFE  HIP FLEX', 'KFE  KNEE FLEX'):
            l['x'] = 69.40
    # Allow for the built-in stroke font's baseline offset and descenders.
    def bound(l):
        w = l['h'] * .70 * len(l['text']) + .22
        h = .57*l['h'] + l['stroke'] + .08
        if l['a']:
            w, h = h, w
        x, y = l['x'], l['y']
        return box(x-w/2, y-h/2-.07, x+w/2, y+h/2+.03)
    reserved = [bound(l).buffer(.25) for l in labels]
    free = board.buffer(-.52).difference(neck)
    obs = [*reserved, *(p.buffer(.34) for p in bodies.values()),
           *(Point(x,y).buffer(rad) for x,y,rad in keepouts)]
    for ref, p in parts.items():
        # Leave the polarity marks clear, including when sitting off the body.
        if ref.startswith(('U', 'Q', 'D', 'F')):
            obs.append(bodies[ref].buffer(.80))
    tree = STRtree(obs)
    used, hidden = [], []
    for r in sorted(parts, key=lambda k:(k[0] not in 'UQFLDYS', k[0]!='U', len(k), k)):
        if r.startswith('J'):
            continue
        x, y = parts[r]['x'], parts[r]['y']
        left, top, right, bottom = bodies[r].bounds
        l = dict(text=r, h=1.56, stroke=.18, role='ref', ref=r, pin=None)
        gap = 1.55 if r[0] in 'UQFLDYS' else 1.10
        opts = []
        for off in (0,.55,-.55,1.10,-1.10):
            opts.extend([(x+off, top-gap, 0), (x+off, bottom+gap, 0),
                         (left-gap, y+off, 90), (right+gap, y+off, 90)])
        for a,b,rot in opts:
            l.update(x=round(a,3), y=round(b,3), a=rot)
            rect = bound(l)
            if free.covers(rect) and not tree.query(rect,predicate='intersects').size and not any(
                    u.intersects(rect) for u in used):
                labels.append(l)
                used.append(rect.buffer(.26))
                break
        else:
            hidden.append(r)
    return dict(labels=labels, lines=[], hidden_refs=hidden)


def mark_revision(proj):
    from integrate import attr
    project = proj/'RobotDog_Main.eprj3'
    meta = json.loads(project.read_bytes())
    for path in (proj/'sch/Main').glob('*.esch2'):
        docs = read(path)
        attr(docs[-1], 'Version')['value'] = 'v0.9.2'
        update(docs[-1])
        write(path,docs)
        meta['profile']['sheets'][docid(docs[-1])].update(version=str(stamp),updateTime=stamp)
    project.write_bytes(json.dumps(meta,ensure_ascii=False,indent=2).encode())


def apply(proj):
    mark_revision(proj)
    dfm_drill.apply(proj)
    dfm_stencil.apply(proj)
    dfm_outline.apply(proj)
    silk = legends()
    pcb = proj / 'pcb/PCB1.epcb2'
    docs = read(pcb)
    d = docs[-1]
    refs = {l['ref']:l for l in silk['labels'] if l['role']=='ref'}
    def place(v,l):
        v.update(x=l['x']/MM, y=-l['y']/MM, angle=l['a'], fontSize=l['h']/MM,
                 strokeWidth=l['stroke']/MM, origin='CENTER_MIDDLE', layerId=3)
    for _, v in collect(d, 'ATTR'):
        if v['key']=='Designator':
            v['valueVisible'] = v['value'] in refs
            if v['valueVisible']:
                place(v,refs[v['value']])
    by_pos = {(round(v['x']*MM,3),round(-v['y']*MM,3)):v for _,v in collect(d,'STRING')}
    previous = json.loads((SOURCE/'exports/pcb/silk.json').read_bytes())
    for prev,l in zip((l for l in previous['labels'] if l['role']!='ref'),
                      (l for l in silk['labels'] if l['role']!='ref'),strict=True):
        v = by_pos.pop((prev['x'],prev['y']))
        assert prev['text'] == v['text']
        place(v,l)
        v['text'] = l['text']
    assert not by_pos
    update(d)
    tick(d)
    write(pcb,docs)
    project = proj/'RobotDog_Main.eprj3'
    meta = json.loads(project.read_bytes())
    meta['profile']['pcbs'][docid(d)].update(version=str(stamp),updateTime=stamp)
    project.write_bytes(json.dumps(meta,ensure_ascii=False,indent=2).encode())
    (proj.parent/'silk.json').write_bytes((json.dumps(silk,indent=2)+'\n').encode())
    print(len(silk['labels']), 'labels;',len(silk['hidden_refs']),'component numbers in assembly view only')


def build(folder):
    if folder.resolve().parent!=(ROOT/'automation').resolve():
        raise ValueError('Use a new work folder under pcb/automation')
    folder.mkdir()
    with zipfile.ZipFile(SOURCE/'RobotDog_Main_EasyEDA_Pro.zip') as z:
        z.extractall(folder)
    apply(folder/'RobotDog_Main')


if __name__=='__main__':
    build(ROOT/'automation'/sys.argv[1])
