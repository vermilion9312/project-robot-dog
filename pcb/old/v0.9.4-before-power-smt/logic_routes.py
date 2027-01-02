"""TPS54302 5 V supply, top-view millimetres. Board coordinates are fixed."""

flips = ['C112']  # Bring the SW side of the bootstrap capacitor inwards.
output_vias = [(22.1, y) for y in (92.1, 93.3, 94.5)]
enable_via = (17.4, 86.1)


def route(b):
    top, bottom = 1, 2
    p = b.pad
    vin, out, gnd = 'VBAT_PROTECTED', 'LOGIC_5V', 'GND'

    # C109 is fed from the protected battery plane. Return vias go at its
    # inner edge, next to VIN. Leave uninterrupted ground beneath the IC.
    b.line(vin, top, 0.8, [(18.44, 89.75), (19.35, 89.75)])
    b.line(vin, top, 1.5, [(19.1, 89.75), (20.0, 89.75), p('C109', 1)])
    b.line(vin, top, 1.15, [(19.4, 89.75), (19.4, 91.3), (20.5, 91.3), (20.5, 89.35)])
    for x in (19.4, 20.5):
        b.via(vin, x, 91.3)
    b.line(gnd, top, 1.0, [(23.4, 88.85), (21.92, 88.85),
                           (21.92, 89.85), (23.4, 89.85)])
    for y in (88.85, 89.85):
        b.via(gnd, 21.92, y)
    b.line(gnd, top, 0.8, [(16.36, 89.75), (16.36, 88.5)])
    b.line(gnd, top, 0.68, [(15.82, 88.5), (16.68, 88.5)])
    for x in (15.82, 16.68):
        b.via(gnd, x, 88.5)

    # Full load current goes directly from SW to L5. Only the bootstrap
    # charging branch crosses between the two rows of leads.
    b.line('V5_SW', top, 0.8, [p('U25', 2), (17.4, 91.1)])
    b.line('V5_SW', top, 1.5, [(17.4, 91.1), (17.4, 91.65),
                               (16.19, 92.86), (16.19, 94.0)])
    b.line('V5_SW', top, 0.32, [p('U25', 2), (17.4, 88.95), (17.85, 88.5),
                                (18.74, 88.5), (19.14, 88.1), (19.14, 87.51), p('C112', 2)])
    b.line('V5_BOOT', top, 0.3, [p('U25', 6), (16.45, 86.05), (17.2, 85.3),
                                 (20.6, 85.3), (21.4, 86.1), p('C112', 1)])
    b.line('BUCK_EN', top, 0.2, [p('U25', 5), enable_via])
    b.via('BUCK_EN', *enable_via)

    # Solid bridge between the L5 output and both output capacitors. The
    # bottom launch serves both the front controller and the rear regulator.
    b.fill(out, top, [(19.95, 93.0), (20.9, 92.05), (21.35, 92.05),
                      (22.25, 91.15), (24.3, 91.15), (24.3, 96.8), (19.95, 96.8)])
    for via in output_vias:
        b.via(out, *via)
    b.line(out, bottom, 1.8, output_vias)
    for y in (92.35, 95.45):
        b.line(gnd, top, 1.0, [(26.55, y - 0.5), (25.1, y - 0.5),
                               (25.1, y + 0.5), (26.55, y + 0.5)])
        for offset in (-0.5, 0.5):
            b.via(gnd, 25.1, y + offset)

    # Dedicated output sense lead around L5. FB crosses on the back,
    # separated from the bootstrap branch by the inner ground plane.
    b.line(out, top, 0.2, [p('C111', 1), (23.55, 98.75), (21.7, 100.6),
                           (14.65, 100.6), (12.3, 98.25), (12.3, 88.7),
                           p('R115', 1), p('C113', 1)])
    b.line('V5_FB', top, 0.2, [p('U25', 4), (18.35, 86.1)])
    b.via('V5_FB', 18.35, 86.1)
    b.line('V5_FB', bottom, 0.2, [(18.35, 86.1), (18.35, 86.5),
                                  (17.7, 87.15), (15.59, 87.15), (15.0, 86.56)])
    b.via('V5_FB', 15.0, 86.56)
    b.line('V5_FB', top, 0.2, [p('C113', 2), (15.0, 86.56), p('R115', 2),
                               (15.0, 87.85), p('R116', 1)])
    b.line('V5_TRIM', top, 0.2, [p('R116', 2), (15.0, 89.7), p('R117', 1)])
    # Kelvin return goes straight to the IC ground lead.
    b.line(gnd, top, 0.2, [p('R117', 2), p('U25', 1)])
