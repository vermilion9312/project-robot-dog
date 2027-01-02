"""AMASS XT60PB-M battery inlet, component-side coordinates in mm.

AMASS XT60PB-M.G.Y, product drawings and PCB LAYOUT:
https://www.china-amass.net/xt60pb-m-product/
2 plated holes, finished Ø4.60 +0.10/-0 mm, pitch 7.20 ±0.05 mm.
The 15.50 ±0.30 by 8.10 ±0.30 outline has a 19.00 ±0.30 mm overall
length including tails. The check conservatively applies the full length
above the board and adds a separate underside allowance. Confirm finished
hole tolerance and the actual lead projection with the fabricator and part.

Earlier AMASS V1.2, page 2:
https://www.adelaida.ro/var/attachments/product/45095/XT60PB_SPEC.pdf#page=2
That version has Ø4.30 × 2.10 mm tails, 7.20 mm pitch, 15.30 × 7.90 mm
housing section and 15.60 mm total height. Do not assume a 2.10 mm
tail length for all revisions.

Numbering is local: positive by the flat end, negative by the chamfers.
https://flymod.net/en/txt/power_connector_faq
Verify the moulded signs and battery harness polarity before applying power.
"""

MPN = 'XT60PB-M'
X, Y, ANGLE = 83.5, 145.5, 90
PITCH = 7.2
DRILL = 4.60
LAND = 6.25
HOUSING = (15.80, 8.60, 19.30)
PADS = (('1', 'VBAT_RAW', -PITCH/2, 0, 'RECT'),
        ('2', 'GND', PITCH/2, 0, 'ELLIPSE'))


def board_pads():
    """Pin 1 faces the rear. The chamfered, ground end faces the head."""
    for number, net, x, y, kind in PADS:
        yield number, net, X+y, Y-x, kind


def envelopes():
    """Mated plug and solder inspection volumes, relative to top surface.

    The CAD BAT_XT60 is the loose end of the battery cable. It rotates
    from the stowed pose into this volume, not a second fixed obstacle.
    The loose plug in CAD measures 16.4 × 10.0 mm across its mating
    section. Reserve 17.0 × 11.2 mm (0.30 mm at each longitudinal end,
    0.60 mm at each side). Height 42 mm includes a short cable allowance
    but not bend radius or finger access. No change to CAD is made.
    """
    a, b, h = HOUSING
    return {
        'J20': (X-b/2, Y-a/2, 0., X+b/2, Y+a/2, h),
        'J20_plug': (X-5.60, Y-8.50, 0., X+5.60, Y+8.50, 42.),
        'J20_tail': (X-3.125, Y-6.725, -4.60, X+3.125, Y+6.725, -1.60)
    }


def check_fit():
    import json
    from board_dxf import cad, check_boxes
    raw = (cad/'evidence/frame.json').read_bytes()
    bodies = json.loads((cad/'evidence/frame-inspect.json').read_bytes())['bodies']
    hits = check_boxes(raw, bodies, envelopes())
    assert any(name == 'BAT_XT60' for ref, name in hits), 'Recheck battery plug pose'
    fixed = [(ref, name) for ref, name in hits if name != 'BAT_XT60']
    if fixed:
        raise ValueError(f'J20 collision: {fixed}')
    return dict(mated_envelopes_mm=envelopes(), stowed_plug_intersections=hits,
                fixed_body_intersections=fixed)


if __name__ == '__main__':
    print(check_fit())
