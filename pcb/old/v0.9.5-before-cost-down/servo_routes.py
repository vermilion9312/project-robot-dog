"""Four TPS56837 power stages. Board coordinates are in mm, top view, Y down.

The short top copper connects the power parts. GND returns to L2 and
VBAT_PROTECTED comes from L3. BUCK_EN and PWR_FAULT_N leave on L4.
"""
# Align each lower feedback resistor's FB end with the upper resistor.
flips = ['R121', 'R124', 'R127', 'R130']


def route(b):
    for i, leg in enumerate(('FL', 'FR', 'RL', 'RR')):
        _leg(b, i, leg)


def _leg(b, i, leg):
    """Repeat the regulator cell, adapting the output to its fuse and lead."""
    x = 61 if i % 2 else 26
    y = 132.5 if i >= 2 else 109
    gnd, vin = 'GND', 'VBAT_PROTECTED'
    vout, sw, fb = (f'{leg}_{suffix}' for suffix in ('VREG', 'SW', 'VFB'))

    def absolute(points):
        return [(round(x + u, 4), round(y + v, 4)) for u, v in points]

    def wire(net, w, *points):
        b.line(net, 1, w, absolute(points))

    def copper(net, *points):
        b.fill(net, 1, absolute(points))

    def vias(net, *points):
        for u, v in absolute(points):
            b.via(net, u, v, diameter=.6, hole=.3)

    # Escape PG and EN on opposite sides of the short feedback trace.
    for net, sign in [('BUCK_EN', -1), ('PWR_FAULT_N', 1)]:
        tap = (-2.50, sign * 1.05)
        wire(net, .20, (-1.40, sign * .75), (-2.20, sign * .75), tap)
        vias(net, tap)
    wire(fb, .20, (-1.40, -.25), (-3.15, -.25), (-3.70, .30))
    wire(fb, .20, (-3.70, -1.60), (-3.70, 1.85), (-3.95, 2.10))
    # Separate VOUT sense connection at the first output capacitor.
    wire(vout, .25, (-5.20, .30), (-5.20, 1.95), (-7.10, 3.85), (-7.10, 5.10))
    wire(gnd, .40, (-5.20, -1.60), (-5.20, -2.60))
    vias(gnd, (-5.20, -2.60))
    wire(leg + '_MODE', .20, (-.93, -1.40), (-.93, -2.43),
         (-1.75, -3.25), (-1.75, -3.65))
    wire(leg + '_SS', .20, (-.93, 1.40), (-.93, 1.53), (-2.05, 2.65))

    # Pin 3 to pin 9, then two closely spaced PGND vias immediately
    # above the ground land. Keep SS return out of the SW copper.
    wire(gnd, .24, (-1.40, .25), (-.21, .25))
    copper(gnd, (-.55, -4.10), (.12, -4.10), (.12, -3.32), (.90, -2.54),
           (.90, -2.10), (.41, -2.10), (.41, -.52), (-.01, -.10),
           (-.01, .40), (-.55, .40))
    vias(gnd, (-.22, -2.47), (.60, -2.60))
    wire(gnd, .45, (-.65, 2.65), (-.65, 3.00), (-1.25, 3.60), (-2.40, 4.75))

    # Wide input feed adjoining the entire VIN comb and the 2 x 10 uF
    # local input bank. Vias land on copper outside the stencil openings.
    copper(vin, (.75, -1.70), (1.10, -1.70), (1.38, -1.98), (1.38, -4.85),
           (1.78, -5.25), (4.60, -5.25), (4.60, .98), (2.51, .98),
           (1.93, .40), (.75, .40))
    vias(vin, *((u, v) for u in (1.94, 4.56) for v in (-4.45, -3.20, -1.95)),
         (2.12, -.65), (4.56, -.65))
    copper(gnd, (5.12, -5.25), (7.95, -5.25), (8.30, -4.90), (8.30, .63),
           (7.95, .98), (5.12, .98))
    vias(gnd, *((u, v) for u in (5.22, 7.75) for v in (-3.82, -2.57, -1.32, -.02)))

    # The switch node has no layer change. Flare immediately past the
    # package land and share the short diagonal to the bootstrap capacitor.
    wire(leg + '_BOOT', .26, (.87, 1.40), (4.50, 1.40), (4.50, 2.25))
    copper(sw, (.245, .00), (.495, .00), (.495, 1.95), (2.55, 1.95),
           (2.70, 1.80), (3.50, 1.80), (3.50, 2.70), (2.88, 2.70),
           (.53, 5.05), (.53, 10.75), (-1.25, 10.75), (-1.25, 4.25),
           (-.70, 4.25), (.04, 3.51), (.04, 2.12), (-.50, 1.58),
           (-.50, .68), (.245, .68))

    # Broad return at all three output capacitors. The via row is on
    # the IC side, directly over the L2 ground plane.
    copper(gnd, (-5.34, 3.60), (-2.49, 3.60), (-1.97, 4.12),
           (-1.97, 12.46), (-2.49, 12.98), (-5.34, 12.98))
    pitch = 1.05 if leg == 'RL' else 1.32
    vias(gnd, *((-2.47, 4.45 + j * pitch) for j in range(7)))

    # L -> output bank. Wrap around the switch node with a 3.85 mm or
    # wider band. Only RL must turn early to clear the shunt below it.
    lower_edge = [(6.98, 14.35), (4.18, 17.15)]
    if leg == 'RL':
        lower_edge = [(6.98, 12.30), (4.18, 15.10), (-2.60, 15.10), (-4.65, 17.15)]
    copper(vout, (2.38, 4.22), (6.98, 4.22), *lower_edge,
           (-7.67, 17.15), (-9.80, 15.02), (-9.80, 7.42), (-8.90, 6.52),
           (-8.90, 3.60), (-5.66, 3.60), (-5.66, 13.30), (-2.36, 13.30),
           (-1.64, 12.58), (-1.64, 11.11), (1.40, 11.11), (2.38, 10.13))
    if leg == 'RL':
        # Bypass the 1.80 mm top section with 3.60 mm of uninterrupted
        # bottom copper. Six vias per end, away from the solder lands.
        b.fill(vout, 2, absolute([(-8.50, 11.40), (1.00, 11.40),
                                  (1.00, 15.00), (-8.50, 15.00)]))
        vias(vout, *((u, v) for u in (-8.12, -7.00, -5.88) for v in (13.55, 14.60)))
        vias(vout, *((u, v) for u in (-.60, .55) for v in (11.95, 13.25, 14.55)))
    if i % 2:
        # Right fuses are directly adjacent to the inductor's VOUT end.
        copper(vout, (4.36, 7.32), (15.83, 7.32), (16.52, 8.01), (16.52, 11.50),
               (15.83, 12.19), (4.36, 12.19))
    else:
        copper(vout, (-13.34, 7.96), (-12.70, 7.32), (-7.10, 7.32),
               (-7.10, 12.19), (-12.70, 12.19), (-13.34, 11.55))

    _feed(b, i, leg)


# Each fuse feeds three individual pin-2 connections. Pin 1 is plated
# directly into the solid L2 ground plane. PWM and FB leave on the top.
HEADERS = (('J1', 'J31', 'J32'), ('J2', 'J33', 'J34'),
           ('J3', 'J35', 'J36'), ('J4', 'J37', 'J38'))


def _feed(b, i, leg):
    from shapely.geometry import LineString

    post = f'SERVO_6V_{leg}'
    fx, fy = b.pad(f'F{1 + i}', 2)
    # Mirror the entire run, including the short via landing at each fuse.
    def x(u):
        return 90-u if i % 2 else u

    for layer, end in [(1, 1.32), (2, -1.42)]:
        b.fill(post, layer, [(x(u), fy+v) for u, v in [
            (13.14, -3.52), (16.86, -3.52), (16.86, end), (13.14, end)]])
    for dx in (-1.44, -.48, .48, 1.44):
        for dy in (-3.05, -1.90):
            b.via(post, fx+dx, fy+dy)

    taps = [b.pad(ref, 2) for ref in HEADERS[i]]
    if i < 2:
        # L4 clears the edge slots and side-steps the U25 via bank.
        width, rail = 4., 8.3
        path = [(15, 111.05), (11.9, 107.95), (11.9, 84.10),
                (13.80, 82.20), (18.70, 82.20), (20.80, 80.10),
                (20.80, 71.90), (rail, 59.40), (rail, taps[0][1]-1)]
    else:
        width, rail = 3.5, 7.45
        path = [(15, 134.55), (11.30, 134.55),
                (rail, 130.70), (rail, taps[0][1]-1)]
    stripe = LineString([(x(u), v) for u, v in path]).buffer(
        width/2, cap_style='flat', join_style='mitre')
    b.fill(post, 2, list(stripe.exterior.coords)[:-1])
    for px, py in taps:
        b.line(post, 2, 1.55, [(px, py), (x(rail), py)])
