"""Positive top solder mask expansion for the JLCPCB LDI process, in mm."""

from pathlib import Path

from integrate import MM, collect, read, tick, title, update, write

# Keep each small land completely exposed, with room for a 0.16 mm dam.
# JLCPCB permits 1:1 masks. TI RPA0010A drawing 4224047/A shows a larger
# 0.07 mm margin in its layout example. The 0.50 mm pitch and 0.25 mm
# lands would then leave a 0.11 mm dam. This is a site-specific change
# (drawing note 4) requiring CAM registration confirmation before ordering.
# Do not reduce stencil apertures or change the footprint's copper.
EXPANSION = {
    'QFN-24_L4.0-W4.0-P0.50-BL-EP2.7': (25, 0.025),
    'LQFP-48_L7.0-W7.0-P0.50-LS9.0-BL': (48, 0.033),
    'TSSOP-28_L9.7-W4.4-P0.65-LS6.4-TL': (28, 0.039),
    'RD_C1210': (2, 0.042),
    'C0603': (2, 0.042),
    'R0603': (2, 0.036),
    'RD_RPA10': (10, 0.040),
}


def _top_smd(pad):
    # Some library parts encode the absence of a drill as a zero-size hole.
    hole = pad['hole'] or {}
    return pad['layerId'] == 1 and not (hole.get('width') or hole.get('height'))


def _patch(path, board=False):
    docs = read(path)
    seen = set()
    for fp in docs:
        if fp[0][1]['docType'] != 'FOOTPRINT':
            continue
        name = title(fp)
        if name not in EXPANSION:
            continue
        count, expansion = EXPANSION[name]
        pads = [pad for _, pad in collect(fp, 'PAD')]
        if sorted(int(p['num']) for p in pads) != list(range(1, count + 1)) or not all(
            _top_smd(p) for p in pads
        ):
            raise ValueError(f'Unexpected land pattern for {name} in {path}')
        for pad in pads:
            # Offset the exporter chord error at the VIN comb's outer corners.
            vin = name == 'RD_RPA10' and int(pad['num']) == 8
            pad['topSolderExpansion'] = round((0.042 if vin else expansion) / MM, 6)
        update(fp)
        tick(fp)
        seen.add(name)
    if board and seen != EXPANSION.keys():
        raise ValueError(f'Missing board footprints: {sorted(EXPANSION.keys() - seen)}')
    if seen:
        write(path, docs)


def apply(proj):
    """Apply the same openings in the board and embedded sheet footprints."""
    proj = Path(proj)
    _patch(proj / 'pcb/PCB1.epcb2', board=True)
    for path in (proj / 'sch').rglob('*.esch2'):
        _patch(path)
