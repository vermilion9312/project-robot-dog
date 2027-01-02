"""3S pack input, reverse polarity protection and shunt bank, top-view mm."""

from pack_connector import board_pads

flips = ['C100', 'C101']


def route(b):
    raw, high, protected = 'VBAT_RAW', 'SHUNT_HI', 'VBAT_PROTECTED'
    top, bottom = 1, 2

    def stitch(net, points):
        for x, y in points:
            b.via(net, x, y, .75, .40)

    for number, _, x, y, _ in board_pads():
        px, py = b.pad('J20', int(number))
        if abs(px - x) > .005 or abs(py - y) > .005:
            raise ValueError('J20 rotation or contact positions changed')

    # Rear-right XT60PB-M to Q20. Use both faces of the board and turn
    # inside the Ø9 mounting tool envelope. The main back run is 10.50 mm
    # wide below the monitor circuit. Top copper is continuous past U21.
    # J20 is a plated connector, not a wire landing.
    source = [(36, 158.30), (37.80, 156.50)]
    pad = [(80.20, 145.50), (87.90, 145.50), (88.60, 146.20),
           (88.60, 152.90), (87.90, 153.60), (83.70, 153.60),
           (80.50, 156.80), (80.50, 161.00), (74.25, 167.25),
           (36.80, 167.25), (36, 166.45)]
    b.fill(raw, top, source + [
        (43.20, 156.50), (43.20, 157.90), (44.48, 159.18),
        (53.00, 159.18), (56.02, 162.20), (68.00, 162.20),
        (74.80, 155.40), (75.50, 155.40), (75.50, 150.20)] + pad)
    b.fill(raw, bottom, source + [
        (44.10, 156.50), (46.30, 158.70), (52.40, 158.70),
        (54.35, 156.75), (68.95, 156.75)] + pad)
    stitch(raw, [(38.05, 157.15)] +
           [(37.15 + 1.6*i, 158.55) for i in range(4)] +
           [(36.50 + 1.6*i, 159.95) for i in range(6)] +
           [(37.15 + 1.6*i, 161.35) for i in range(5)] +
           [(45.45, 161.35 + 1.6*i) for i in range(4)] +
           [(x, y) for x in (55.0, 70.0) for y in (163.05, 164.60, 166.15)] +
           [(x, y) for x in (77.50, 79.10) for y in (150.0, 151.6, 153.2, 154.8, 156.4)])

    # Plated pin 2 and ten GND stitches distribute the return onto L2.
    for layer in (top, bottom):
        b.fill('GND', layer, [
            (79.00, 138.00), (88.00, 138.00), (88.60, 138.60),
            (88.60, 145.15), (79.00, 145.15), (78.40, 144.55), (78.40, 138.60)])
    stitch('GND', [(x, y) for x in (79.40, 87.60) for y in
                   (138.80, 140.25, 141.70, 143.15, 144.60)])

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
    # Additional standoff from Q20's drain. Keep all 17 barrels on both buses.
    stitch(high, [(39.40 + 1.60*i, y) for i in range(4) for y in (147.55, 149.96)] +
           [(40.20 + 1.60*i, 148.98) for i in range(3)] +
           [(x, y) for x in (37.40, 38.60) for y in (152.30, 153.90, 155.50)])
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
