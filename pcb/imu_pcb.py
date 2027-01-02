"""Fit the ST LSM6DSVETR and its two 100 nF bypass capacitors to v0.9.6."""
import json
from copy import deepcopy

from integrate import MM, collect, docid, rec, tick, uid, update

FP_ID = '721d64711e096402'
FP_NAME = 'LGA-14_L3.0-W2.5-P0.50-TL'
G, V = 'GND', 'MAIN_3V3'
CLK, DAT, IRQ = 'MAIN_I2C_SCL', 'MAIN_I2C_SDA', 'IMU_INT'
NETS = [G, G, G, IRQ, V, G, G, V, '', '', '', V, CLK, DAT]
# Top view at zero degrees in the LCSC footprint. On this board U5 is at 180°.
# ST DS13476, fig. 31. Pitch 0.50 mm, 0.10 mm package-edge inset.
PADS = [(-1.1625, -.75 + i*.50) for i in range(4)] + [
    (-.5, .9125), (0, .9125), (.5, .9125),
    (1.1625, .75), (1.1625, .25), (1.1625, -.25), (1.1625, -.75),
    (.5, -.9125), (0, -.9125), (-.5, -.9125)]


def mil(x):
    return round(x / MM, 6)


def rect(x, y, width, height):
    x0, x1 = mil(x-width/2), mil(x+width/2)
    y0, y1 = mil(-y-height/2), mil(-y+height/2)
    return [x0, y0, 'L', x1, y0, x1, y1, x0, y1, x0, y0]


def footprint(fp):
    """Preserve the embedded document ID. Use LCSC e13..e26 for pads 1..14."""
    meta = fp[1][1]
    meta.update(title=FP_NAME, source='', description='LSM6DSVETR, ST DS13476 fig. 31', tags=[])
    pad = collect(fp, 'PAD')[0][1]
    fill = collect(fp, 'FILL')[0][1]
    poly = collect(fp, 'POLY')[0][1]
    attrs = collect(fp, 'ATTR')
    fp[:] = [r for r in fp if r[0]['type'] in ('DOCHEAD', 'META', 'LAYER', 'ACTIVE_LAYER', 'CANVAS')]
    def add(kind, key, template, **kwargs):
        item = deepcopy(template)
        item.update(zIndex=key, **kwargs)
        fp.append(rec(kind, 'e'+str(key), item))
        return item
    add('FILL', 1, fill, layerId=49, path=[['CIRCLE', mil(-1.5), mil(1.25), mil(.06)]])
    add('POLY', 2, poly, layerId=13, width=mil(.15), path=['CIRCLE', mil(-1.36), mil(.75), mil(.075)])
    add('POLY', 3, poly, layerId=48, width=2, path=rect(0, 0, 3.0, 2.5))
    add('POLY', 12, poly, layerId=3, width=mil(.18), path=['CIRCLE', mil(-1.8), mil(1.35), mil(.11)])
    for i, (x, y) in enumerate(PADS, 1):
        # 0.475 x 0.250 contacts, symmetric +0.10 in length; limit width
        # expansion to +0.03 to retain 0.22 mm pad gap and a 0.17 mm mask dam.
        vertical = i in (5, 6, 7, 12, 13, 14)
        w, h = (.28, .575) if vertical else (.575, .28)
        shape = dict(padType='RECT', width=mil(w), height=mil(h), radius=0)
        add('PAD', i+12, pad, num=str(i), centerX=mil(x), centerY=mil(-y), defaultPad=shape,
            padOffsetX=0, padOffsetY=0, padAngle=0, relativeAngle=0, topSolderExpansion=mil(.025),
            topPasteExpansion=0, bottomSolderExpansion=None, bottomPasteExpansion=None)
        a, b = (.25, .475) if vertical else (.475, .25)
        add('FILL', i+26, fill, layerId=50, path=[rect(x, y, a, b)])
    for i, (_, v) in enumerate(attrs, 41):
        add('ATTR', i, v, value=FP_NAME if v['key']=='Footprint' else v['value'])
    update(fp)
    tick(fp)


# Existing top stubs, old capacitors' plane taps and the superseded MPU traces.
REMOVE = set("""
d65b53c21dd891aa d4f86ead6c2ba702 4a19ec10224bea00 160a14588b83b0d2
9bc846c22ee3f48b ecd2e955777af25c 0552bc49659a4b23 856e24039379ac75
47aaf47a94d084ac d479efac609391a2 35a365aaa7bb4224 f0c26a57a71bc6e0
c9eaea3e31bff114 7cfa19a44a216eca 80974eb6ef62b941 bc36c16325b8c00b
a2b5388878955833 ff6d85997970a204 a2d8a65eeb987ce7 44433d0c9a448530
c78ca890d9a9b5d7 d7520d2487779429 c3798f0305436729 0a3eaee3dd975c2f
f831cbf1f01820f3 e5dd618fc8bacfba f9b9aa54827b069f 68896c2199299039
95cc1794681d32e0 187caf1f879b1492 3d428d14a2260148 b8c384638d00f5ab
2547c24998b8fcea 28f80df75a1f316a 0daf0d9c5ecdc2c9 267a1543423a12bf
4d6d0e83a1bfd61b 2ce1ccafe58d4b09 2815351f5511d0a9 6e617f6bfa4ff413
""".split())


def patch(docs):
    fp = next(d for d in docs if docid(d)==FP_ID)
    footprint(fp)
    b = docs[-1]
    ids = {v['value']: v['parentId'] for _, v in collect(b, 'ATTR') if v['key']=='Designator'}
    omit = {ids['C17'], ids['C18']}
    u = ids['U5']
    assert REMOVE <= {h['id'] for h, _ in b if h['type'] in ('LINE', 'VIA')}
    kept = []
    for h, v in b:
        t, ident = h['type'], h.get('id','')
        if ident in REMOVE or ident in omit or t=='ATTR' and v['parentId'] in omit:
            continue
        if t in ('NET','RULE_SELECTOR') and any(net in ident for net in ('IMU_REGOUT','IMU_CPOUT')):
            continue
        if t=='PAD_NET':
            _, cid, pin, pid = json.loads(ident)
            if cid in omit:
                continue
            if cid==u:
                n = int(pin)
                if n>14:
                    continue
                h['id'] = json.dumps(['PAD_NET',u,pin,'e'+str(n+12)], separators=(',',':'))
                v['padNet'] = NETS[n-1]
            if cid in (ids['C16'],ids['C19']):
                v['padNet'] = G if pin=='1' else V
        if t=='COMPONENT' and ident==u:
            v['angle']=180
            v['pinSwapInfo']={u+'e'+str(i):dict(pinClass='',differentialPairClass='') for i in range(13,27)}
        if t=='ATTR' and v['parentId']==u and v['key'] in ('Footprint','Designator'):
            h['id']=u+('e41' if v['key']=='Footprint' else 'e42')
        if t=='COMPONENT' and ident in (ids['C16'],ids['C19']):
            x = 52.8 if ident==ids['C16'] else 50.8
            v.update(x=mil(x),y=mil(-60.55),angle=270)
        kept.append([h,v])
    b[:] = kept
    line = next(v for _,v in collect(b,'LINE') if v['layerId']==1)
    tap = next(v for _,v in collect(b,'VIA') if abs(v['viaDiameter']*MM-.615)<.0001)
    def wire(net, *points):
        for (x,y),(xx,yy) in zip(points,points[1:]):
            seg = dict(line, netName=net, width=mil(.18), startX=mil(x), startY=mil(-y),
                       endX=mil(xx), endY=mil(-yy))
            b.append(rec('LINE',uid(f'LSM6-{net}-{x}-{y}-{xx}-{yy}'),seg))
    def via(net,x,y):
        b.append(rec('VIA',uid(f'LSM6-via-{net}-{x}-{y}'),
                     dict(tap,netName=net,centerX=mil(x),centerY=mil(-y))))

    # Existing I2C vias and MCU interrupt escape are retained.
    wire(IRQ,(54.5,57.2),(54.5,62.65),(54,63.15),(53.1625,63.15))
    wire(CLK,(49.1,64),(49.1,65.25),(49.8,65.95),(51.3,65.95),(52,65.25),(52,64.8125))
    wire(DAT,(48.2,64.1),(48.2,65.15),(49.5,66.45),(51.62,66.45),(52.5,65.57),(52.5,64.8125))
    wire(V,(51.5,64.8125),(51.5,65.15),(51.4,65.25),(50.1,65.25))
    via(V,50.1,65.25)
    # SDx, SCx and SA0 tied low, CS tied high for address 0x6A.
    for y in (63.65,64.15,64.65):
        wire(G,(53.1625,y),(54.02,y))
    wire(G,(54.02,63.65),(54.02,64.65))
    via(G,54.02,63.82)
    for x in (51.5,52):
        wire(G,(x,62.9875),(x,62.35),(51.75,62.1))
    via(G,51.75,62.1)
    # Independent supply feeds with short, direct bypass branches to VDDIO/VDD.
    wire(V,(52.5,62.9875),(52.5,62.15),(52.8,61.85),(52.8,61.25))
    wire(V,(52.8,61.25),(53.35,61.25),(53.8,61.7))
    via(V,53.8,61.7)
    wire(G,(52.8,59.85),(52.8,58.9))
    via(G,52.8,58.9)
    wire(V,(50.8375,63.15),(50.2,63.15),(49.95,62.9),(49.95,62.1),(50.8,61.25))
    via(V,49.95,62.1)
    wire(G,(50.8,59.85),(50.8,59.2),(51,59))
    via(G,51,59)
    tick(b)
    update(b)
