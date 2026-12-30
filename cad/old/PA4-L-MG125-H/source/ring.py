"""Internal involute sector in the (X,Z) drawing plane, lengths in mm.

The star-imported cad.ring() builds circle loops for holes, so callers in
drive.py should use 'from ring import ring as internal_gear'.
"""
from math import acos, cos, pi, radians, sin, tan

OUTER_RADIUS = 48.0
FIRST_H = -3
LAST_H = 9


def ring(p, N, clock, low, high, *, module=1.20, outer=OUTER_RADIUS):
    """Boundary loop without a duplicate closing point, as for drive.gear.

    Tooth indices run from low to high inclusive. clock is tooth 0's
    polar angle in degrees. At an internal gear's larger root radius the
    tooth is wider, so its flank uses the reverse involute sign.
    """
    pitch = 2*pi / N
    phase = radians(clock)
    r = module*N/2
    base = r*cos(radians(20))
    tip, root = r-module, r+1.25*module
    if not (0 < base < tip < root < outer and 0 < high-low+1 < N):
        raise ValueError("Invalid internal sector dimensions")

    def inv(radius):
        a = acos(base/radius)
        return tan(a)-a

    def flank(radius):
        # Match the pinion's 0.055 mm thinning per flank at the pitch circle.
        return pitch/4 + inv(radius) - inv(r) - .055/r

    def at(a, radius):
        return p[0] + radius*cos(a), p[1] + radius*sin(a)

    pts = []
    for i in range(low, high+1):
        c = phase+pitch*i
        pts.append(at(c-pitch/2, root))
        pts.append(at(c-flank(root)-.10/r, root))
        for j in range(6):
            v = root+(tip-root)*j/5
            pts.append(at(c-flank(v), v))
        pts.append(at(c, tip))
        for j in range(5, -1, -1):
            v = root+(tip-root)*j/5
            pts.append(at(c+flank(v), v))
        pts.append(at(c+flank(root)+.10/r, root))
    start = phase+pitch*(low-.5)
    end = phase+pitch*(high+.5)
    pts.append(at(end, root))
    n = 3*(high-low+1)
    pts.extend(at(end+(start-end)*i/n, outer) for i in range(n+1))
    return pts
