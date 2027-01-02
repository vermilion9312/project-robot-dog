"""Native v0.9.3 to v0.9.4 land and paste changes. Distances are in mm."""
from pathlib import Path

from dfm_stencil import _rpa, _window
from integrate import MM, collect, read, tick, title, update, write


def _led(fp, pads, paste):
    # JLC C2290, Kento CICADT (0603-0.6DT) p.2. Use the recommended
    # 0.70 length and 0.70 gap. Allow the 0.80 body width plus 0.10
    # tolerance across both leads. Nominal paste area 0.63 mm² per lead.
    if set(pads) != {1, 2} or paste:
        raise ValueError('Unexpected LED land pattern')
    for number, pad in pads.items():
        shape = pad['defaultPad']
        sign = 1 if number == 1 else -1
        if (pad['padAngle'] != 90 or shape['padType'] != 'RECT' or
                round(sign * pad['centerX'] * MM, 3) not in (.8, .7) or pad['centerY']):
            raise ValueError('Check D1 polarity and rotation')
        # When paste is set manually Pro also needs an explicit mask value.
        pad.update(centerX=sign * round(.70 / MM, 6), padOffsetX=0, padOffsetY=0,
                   topPasteExpansion=0, bottomPasteExpansion=0,
                   topSolderExpansion=2, bottomSolderExpansion=2)
        # Local width maps to board Y on both 90-degree pads.
        shape.update(width=round(.90 / MM, 6), height=round(.70 / MM, 6))


def _imu(fp, pads, paste):
    # MPU-6000/6050 PS-MPU-6000A-00 rev.3.4, §§11.4.2–3.
    # Keep the GND shield but insulate it from the unsoldered die pad.
    if set(pads) != set(range(1, 26)):
        raise ValueError('Unexpected IMU pin numbering')
    ep = pads[25]
    if len(paste) == 24 and ep['topSolderExpansion'] == -3937:
        return
    if len(paste) != 25 or any(round(ep['defaultPad'][k] * MM, 3) != 2.7
                               for k in ('width', 'height')):
        raise ValueError('Unexpected U5 die pad or stencil')
    # The library adds an explicit top-paste polygon despite disabling
    # the automatic paste flash. Match its four corners before removing it.
    corners = {(round(ep['centerX'] + x, 2), round(ep['centerY'] + y, 2))
               for x in (-42.52, 42.52) for y in (-42.52, 42.52)}
    window, = [(h, p) for h, p in paste for path in p['path']
               if len(path) == 11 and path[2] == 'L'
               and set(zip(path[3::2], path[4::2])) == corners]
    fp[:] = [(h, p) for h, p in fp if h is not window[0]]
    ep.update(topSolderExpansion=-3937, bottomSolderExpansion=-3937,
              topPasteExpansion=-3937, bottomPasteExpansion=-3937)


def _check_rpa(fp, pads, paste):
    # TI RPA0010A drawing 4224047/A pp.32–33. The two separate
    # apertures on each of pins 6 and 9 are intentional. Never merge
    # them to satisfy a single-window contact-area calculation.
    paths = [p['path'][0] for _, p in paste]
    if (set(pads) != set(range(1, 11)) or len(paths) != 12 or
            any(_window(*w) not in paths for w in _rpa()) or
            pads[8]['defaultPad']['path'] not in paths or
            any(p['topPasteExpansion'] != -3937 for p in pads.values())):
        raise ValueError('Check TI TPS56837 stencil against drawing 4224047/A')


_PATCHES = {
    'LED0603-R-RD_WHITE': _led,
    'QFN-24_L4.0-W4.0-P0.50-BL-EP2.7': _imu,
    'RD_RPA10': _check_rpa,
}


def apply(proj):
    """Update the PCB and the embedded footprint copies in the sheets."""
    proj = Path(proj)
    board = proj / 'pcb/PCB1.epcb2'
    for path in [board, *sorted((proj / 'sch').rglob('*.esch2'))]:
        docs = read(path)
        seen = set()
        for fp in docs:
            if fp[0][1]['docType'] != 'FOOTPRINT' or title(fp) not in _PATCHES:
                continue
            patch = _PATCHES[title(fp)]
            pads = {int(p['num']): p for _, p in collect(fp, 'PAD')}
            paste = [(h, p) for h, p in collect(fp, 'FILL') if p['layerId'] == 7]
            patch(fp, pads, paste)
            if patch is not _check_rpa:
                update(fp)
                tick(fp)
            seen.add(patch)
        if path == board and seen != set(_PATCHES.values()):
            raise ValueError('Missing D1, U5 or TPS56837 footprint')
        if seen & {_led, _imu}:
            write(path, docs)
