"""Revise v0.9.2 tracks in a working copy, in millimetres from the top left."""

from integrate import MM, collect, read, rec, tick, uid, update, write


def xy(v, key):
    return round(v[key + 'X'] * MM, 5), round(-v[key + 'Y'] * MM, 5)


def place(v, key, p):
    v[key + 'X'], v[key + 'Y'] = round(p[0] / MM, 5), round(-p[1] / MM, 5)


def reroute(d):
    def route(net, before, after, layer=1):
        records = []
        for a, b in zip(before, before[1:]):
            found = [
                (h, v)
                for h, v in collect(d, 'LINE')
                if v['netName'] == net
                and v['layerId'] == layer
                and xy(v, 'start') == a
                and xy(v, 'end') == b
            ]
            if len(found) != 1 or found[0][1]['locked']:
                raise ValueError((net, a, b))
            records.extend(found)
        if len({v['width'] for _, v in records}) != 1:
            raise ValueError('Mixed line widths on ' + net)
        for h, v in records[len(after) - 1 :]:
            d.remove([h, v])
        for i, (a, b) in enumerate(zip(after, after[1:])):
            if i >= len(records):
                head, data = records[0]
                v = data.copy()
                d.append(rec('LINE', uid('jlc093-' + head['id'] + '-' + str(i)), v))
            else:
                _, v = records[i]
            place(v, 'start', a)
            place(v, 'end', b)

    def via(net, old, new):
        matches = [v for _, v in collect(d, 'VIA') if v['netName'] == net and xy(v, 'center') == old]
        if len(matches) != 1 or matches[0]['locked']:
            raise ValueError((net, old))
        place(matches[0], 'center', new)

    # Replace the duplicated sensor path with a single branch at X=52.6.
    route(
        'TOF_R_SCL',
        [(53.4, 19), (53.4, 32.2), (52.6, 33), (48.9, 33), (48.7, 33.2), (47.9, 33.2)],
        [(53.4, 19), (53.4, 32.2), (52.6, 33)],
    )
    route(
        'TOF_R_SCL',
        [(49.9, 33), (52.5, 33), (53.4, 33.9), (53.4, 37.7)],
        [(49.9, 33), (52.6, 33), (53.4, 33.8), (53.4, 37.7)],
    )
    route('SWDIO', [(65.2, 30), (66.5, 30), (67, 29.5)], [(65.2, 30), (65.7, 29.5), (67, 29.5)])

    # Leave clear space between adjacent ground fan-outs and sensor pull-ups.
    via('GND', (21.6, 31.1), (21.7, 31.05))
    route(
        'GND', [(20.3, 30.8), (21.3, 30.8), (21.6, 31.1)], [(20.3, 30.8), (21.45, 30.8), (21.7, 31.05)]
    )
    via('TOF_C_SDA', (49.6, 34.1), (49.5, 34.1))
    route(
        'TOF_C_SDA', [(49.6, 34.1), (50, 33.7), (50.4, 33.7)], [(49.5, 34.1), (49.9, 33.7), (50.4, 33.7)]
    )
    route(
        'TOF_C_SDA',
        [(46.1, 34.4), (49.3, 34.4), (49.6, 34.1)],
        [(46.1, 34.4), (49.2, 34.4), (49.5, 34.1)],
        2,
    )
    route(
        'GND',
        [(49.7, 46.3), (50.2, 46.3), (50.6, 46.7)],
        [(49.7, 46.3), (50, 46.3), (50.45, 46.75), (50.60, 46.75)],
    )
    route(
        'GND', [(63, 32), (61.4, 32), (61.1, 31.7)], [(63, 32), (61.95, 32), (61.65, 31.7), (61.0, 31.7)]
    )

    # J33 and J37 PWM legends. Make room on both sides of each plated drill.
    via('PWM_04', (79.1, 41.6), (78.25, 40.75))
    route('PWM_04', [(64.9, 27.4), (79.1, 41.6)], [(64.9, 27.4), (78.25, 40.75)], 2)
    route(
        'PWM_04',
        [(79.1, 41.6), (85.3, 41.6), (85.5, 41.8)],
        [(78.25, 40.75), (84.45, 40.75), (85.5, 41.8)],
    )
    via('PWM_10', (80.2, 113.7), (80.10, 114.72))
    route(
        'PWM_10',
        [(72.8, 112.3), (74.2, 113.7), (80.2, 113.7)],
        [(72.8, 112.3), (74.2, 113.7), (79.08, 113.7), (80.10, 114.72)],
        2,
    )
    route(
        'PWM_10',
        [(80.2, 113.7), (85.4, 113.7), (85.5, 113.8)],
        [(80.1, 114.72), (81.02, 113.8), (85.5, 113.8)],
    )
    via('SERVO_FB_09', (78.5, 114.3), (78.55, 114.65))
    route(
        'SERVO_FB_09',
        [(86.7, 85.8), (86.7, 106.1), (78.5, 114.3)],
        [(86.7, 85.8), (86.7, 106.5), (78.55, 114.65)],
    )
    route(
        'SERVO_FB_09',
        [(78.5, 114.3), (78.2, 114.3), (77.3, 115.2)],
        [(78.55, 114.65), (77.85, 114.65), (77.3, 115.2)],
        2,
    )
    via('SERVO_FB_10', (78.7, 115.1), (78.9, 115.55))
    route(
        'SERVO_FB_10',
        [(85.8, 115.1), (78.7, 115.1)],
        [(85.8, 115.1), (81.7, 115.1), (81.25, 115.55), (78.9, 115.55)],
    )
    route(
        'SERVO_FB_10',
        [(78.7, 115.1), (78.3, 115.1), (77.6, 115.8), (75.7, 115.8)],
        [(78.9, 115.55), (78.55, 115.55), (78.3, 115.8), (75.7, 115.8)],
        2,
    )

    # Increase separation from nearby mask openings. The linked pad on the
    # opposite side of each via retains its direct feed and tented drill.
    via('GND', (50.6, 46.7), (50.60, 46.75))
    via('GND', (61.1, 31.7), (61, 31.7))
    via('GND', (62.1, 156.2), (61.38, 156.22))
    route('GND', [(62.1, 157.2), (62.1, 156.2)], [(62.1, 157.2), (62.1, 156.94), (61.38, 156.22)])
    via('MAIN_3V3', (48.2, 45.3), (48.2, 45.25))
    route(
        'MAIN_3V3',
        [(48.3, 46.3), (48.3, 45.4), (48.2, 45.3)],
        [(48.3, 46.3), (48.3, 45.35), (48.2, 45.25)],
    )
    via('MAIN_3V3', (54.9, 64.7), (54.85, 64.7))
    route('MAIN_3V3', [(54, 64.7), (54.9, 64.7)], [(54, 64.7), (54.85, 64.7)])
    for x, pad_y, y0, y1 in [
        (38.1, 27.9, 28.8, 28.735),
        (38.1, 31.5, 32.5, 32.43),
        (38.1, 35.3, 34.3, 34.37),
        (52, 33.7, 34.7, 34.65),
    ]:
        via('HEAD_3V3', (x, y0), (x, y1))
        route('HEAD_3V3', [(x, pad_y), (x, y0)], [(x, pad_y), (x, y1)])
    via('PWM_10', (34.7, 34.8), (34.9, 34.8))
    route(
        'PWM_10', [(34.2, 35.6), (34.7, 35.1), (34.7, 34.8)], [(34.2, 35.6), (34.9, 34.9), (34.9, 34.8)]
    )
    route(
        'PWM_10',
        [(34.7, 34.8), (34.1, 34.8), (31.6, 32.3)],
        [(34.9, 34.8), (34.1, 34.8), (31.6, 32.3)],
        2,
    )

    # Separate C33 and C36 from the square through-hole pads of J9 and J15.
    for ref, x, y, delta in [('C33', 34, 5, -0.45), ('C36', 55.65, 15.7, 0.8)]:
        parts = [
            (h, v)
            for h, v in collect(d, 'COMPONENT')
            if round(v['x'] * MM, 5) == x and round(-v['y'] * MM, 5) == y
        ]
        if len(parts) != 1 or parts[0][1]['locked']:
            raise ValueError(ref)
        h, v = parts[0]
        if not any(
            a['value'] == ref
            for _, a in collect(d, 'ATTR')
            if a.get('parentId') == h['id'] and a.get('key') == 'Designator'
        ):
            raise ValueError('Unexpected footprint at ' + ref)
        v['x'] = round((x + delta) / MM, 5)
        if ref == 'C36':
            v['y'] = round(-14.8 / MM, 5)
    via('GND', (32.4, 5), (32.85, 6))
    route('GND', [(33.3, 5), (32.4, 5)], [(32.85, 5), (32.85, 6)])
    route(
        'XIAO_5V',
        [(34.7, 5), (34.1, 4.4), (34.1, 4.3), (33.2, 3.4), (29, 3.4)],
        [(34.25, 5), (34.25, 4.75), (32.9, 3.4), (29, 3.4)],
    )
    route('XIAO_5V', [(34.7, 5), (36.1, 5)], [(34.25, 5), (36.1, 5)])
    via('GND', (54.1, 15.7), (54.75, 14.8))
    via('HEAD_3V3', (56.3, 14.8), (57.15, 16.2))
    route('GND', [(55, 15.7), (54.1, 15.7)], [(55.75, 14.8), (54.75, 14.8)])
    route('HEAD_3V3', [(56.3, 15.7), (56.3, 14.8)], [(57.15, 14.8), (57.15, 16.2)])

    via('MAIN_I2C_SDA', (35.4, 34.2), (35.4, 34.14))
    route(
        'MAIN_I2C_SDA',
        [(36.3, 34.9), (35.6, 34.2), (35.4, 34.2)],
        [(36.3, 34.9), (35.54, 34.14), (35.4, 34.14)],
    )
    route(
        'MAIN_I2C_SDA',
        [(35.4, 34.2), (35.9, 33.7), (35.9, 29.9)],
        [(35.4, 34.14), (35.9, 33.64), (35.9, 29.9)],
        2,
    )

    # Move diagonal feeds outward to leave room for mask registration.
    via('TOF_L_SCL', (40.5, 34.7), (40.56, 34.64))
    route('TOF_L_SCL', [(40.5, 34.7), (39.9, 35.3)], [(40.56, 34.64), (39.9, 35.3)])
    route('TOF_L_SCL', [(43.3, 31.9), (40.5, 34.7)], [(43.3, 31.9), (40.56, 34.64)], 2)
    via('GND', (35.7, 51.1), (35.745, 51.115))
    route('GND', [(35, 50.2), (35, 50.4), (35.7, 51.1)], [(35, 50.2), (35, 50.37), (35.745, 51.115)])
    via('MAIN_3V3', (35.9, 45.8), (35.79, 45.81))
    route(
        'MAIN_3V3',
        [(36.4, 44.9), (36.4, 45.3), (35.9, 45.8)],
        [(36.4, 44.9), (36.4, 45.20), (35.79, 45.81)],
    )

    via('GND', (64.8, 30.7), (64.755, 30.7))
    route('GND', [(63, 30.7), (64.8, 30.7)], [(63, 30.7), (64.755, 30.7)])

    # Turn inside the R40 land, clear of the R39 supply via.
    route(
        'HEAD_3V3',
        [(52, 35.6), (52, 35.3), (52.8, 34.5)],
        [(52, 35.6), (52.35, 35.6), (52.8, 35.15), (52.8, 34.5)],
    )


def apply(proj):
    path = proj / 'pcb' / 'PCB1.epcb2'
    docs = read(path)
    d = docs[-1]
    reroute(d)
    tick(d)
    update(d)
    write(path, docs)
