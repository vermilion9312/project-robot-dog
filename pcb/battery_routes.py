"""3S pack input, reverse polarity protection and shunt bank, top-view mm."""

flips = ['C100', 'C101']


def route(b):
    raw, high, protected = 'VBAT_RAW', 'SHUNT_HI', 'VBAT_PROTECTED'
    top, bottom = 1, 2

    def stitch(net, points):
        for x, y in points:
            b.via(net, x, y, .75, .40)

    # J20.1 to Q20 sources. Keep the gate and the ANODE pickup separate
    # from the high-current fanout. J20's plated barrel joins both faces.
    source = [(36, 158.30), (37.80, 156.50)]
    pack = [(45.10, 166.45), (44.30, 167.25), (36.80, 167.25), (36, 166.45)]
    b.fill(raw, top, source + [(43.20, 156.50), (43.20, 157.90),
                               (44.48, 159.18), (45.10, 159.18)] + pack)
    b.fill(raw, bottom, source + [(44.10, 156.50), (45.10, 157.50)] + pack)
    stitch(raw, [(38.05, 157.15)] +
           [(37.15 + 1.6*i, 158.55) for i in range(4)] +
           [(36.50 + 1.6*i, 159.95) for i in range(6)] +
           [(37.15 + 1.6*i, 161.35) for i in range(5)])

    # Parallel return paths from the battery negative lug to the GND plane.
    for layer in (top, bottom):
        b.fill('GND', layer, [(45.55, 159.20), (51.40, 159.20), (52.20, 160),
                              (52.20, 166.45), (51.40, 167.25), (45.55, 167.25)])
    stitch('GND', [(47.00 + 1.6*i, 159.90) for i in range(3)] +
           [(46.20 + 1.6*i, 161.30) for i in range(4)] +
           [(51.25, y) for y in (162.70, 164.30, 165.90)])

    # Q20 exposed drain and pins 5..8 to D20.K and all four shunts.
    # The deeper cutout on top clears D20.A. Bottom stays wide under it.
    for layer, cutout in ((top, 151.75), (bottom, 149.35)):
        # Keep the IN+ via and the bottom trace clear of the current-
        # carrying bottom bus so they pick up the top-pad voltage only.
        sense_relief = [] if layer == top else [
            (29, 158.04), (30.30, 156.74), (30.30, 156.30), (29, 155)]
        b.fill(high, layer, [
            (29, 148.65), (29.65, 148), (33.75, 148), (34.75, 147),
            (36.30, 147), (36.30, cutout), (38.80, cutout), (38.80, 147),
            (44.25, 147), (44.80, 147.55), (44.80, 155.35), (44.05, 156.10),
            (37.60, 156.10), (35.50, 158.20), (35.50, 164.45),
            (34.75, 165.20), (29.75, 165.20), (29, 164.45)] + sense_relief)
    b.fill('GND', top, [(36.70, 148), (38.40, 148), (38.40, 151.35),
                        (36.70, 151.35)])
    stitch('GND', [(36.98, 148.55), (38.12, 148.55)])
    stitch(high, [(39.40 + 1.60*i, y) for i in range(4) for y in (147.55, 150.40)] +
           [(40.20 + 1.60*i, 148.98) for i in range(3)] +
           [(x, y) for x in (37.40, 39) for y in (152.30, 153.90, 155.50)])
    stitch(high, [(32.50, 148.55)] +
           [(32.50, 152.10 + 1.65*i) for i in range(8)] +
           [(34.35, 152.85 + 1.65*i) for i in range(8)])

    # R107..110 low side. Both edges inject into the L3 VBAT plane.
    # Leave the middle of the bank free for the U23 sense connections.
    b.fill(protected, top, [
        (23.90, 148), (27, 148), (27.65, 148.65), (27.65, 164.45),
        (26.90, 165.20), (23.60, 165.20), (22.85, 164.45),
        (22.85, 157.40), (23.70, 156.55), (23.70, 155.55),
        (22.85, 154.70), (22.85, 150.90), (23.70, 150.05), (23.70, 148.20)])
    stitch(protected, [(26.40, 148.95 + 1.68*i) for i in range(10)] +
           [(23.25, 151.10 + 1.62*i) for i in range(3)] +
           [(23.25, 157.95 + 1.62*i) for i in range(5)])

    # Kelvin pickup at the center of each shunt bus, midway
    # between R108 and R109. Only IN+ crosses the low-side bus, on bottom.
    plus, near = (29.45, 156.52), (22.30, 156.52)
    for point in (plus, near):
        b.via(high, *point)
    b.line(high, bottom, .24, [plus, near])
    b.line(high, top, .24, [b.pad('U23', 3), (22.03, 156.25), near])
    b.line(protected, top, .24, [b.pad('U23', 4), (21.45, 154.55),
                                (23.42, 156.52), (24.80, 156.52)])

    # LM74700-Q1: sample directly at Q20 source/drain, route gate between
    # them and keep the VCAP charge pump loop on the component side.
    def u(n):
        return b.pad('U20', n)

    b.line('RB_GATE', top, .32, [b.pad('Q20', 4), (45.35, 155.80),
                                 (45.35, 152.90), (46.05, 152.20),
                                 (50.30, 152.20), (51, 152.90), u(5)])
    b.line(high, top, .32, [b.pad('Q20', 5), (51.25, 151.53), (51.95, 152.23), u(4)])
    b.line(raw, top, .36, [b.pad('Q20', 3), (42.63, 157.50), (43.64, 158.51),
                           (45.50, 158.51), (46.80, 157.21), b.pad('C100', 2)])
    b.line(raw, top, .40, [b.pad('C100', 2), (46.80, 155.90),
                           (48.20, 154.50), b.pad('C101', 1), u(6)])
    b.line(raw, top, .30, [u(6), (50.05, 154.60), (50.65, 155.20),
                           (51.35, 155.20), (51.95, 155.80), u(3)])
    b.line('RB_VCAP', top, .40, [u(1), b.pad('C100', 1)])
    for pin, point in ((u(2), (51, 157.85)), (b.pad('C101', 2), (46.80, 153.00))):
        b.line('GND', top, .4, [pin, point])
        b.via('GND', *point)
