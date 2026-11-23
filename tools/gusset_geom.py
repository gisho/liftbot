"""Shaped gusset plates for brace ends (promoted from the pilot, used by tools/connections.py): a convex plate in the frame plane that reaches from the supports
(beam flange, and the column flange face at a beam-column joint or base) out past the brace end by the bolt overlap.
The brace end stops `gap` clear of every support. Plane coordinates: X along the frame (away from the joint, toward
the brace's other end), Z up, both in feet relative to the brace work point."""
import math


def hull(pts):
    """Convex hull (monotone chain), counter-clockwise, of 2D points."""
    pts = sorted(set((round(x, 6), round(z, 6)) for x, z in pts))
    if len(pts) < 3:
        return pts
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def area(poly):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))) / 2


def brace_end(ux, uz, half_w, z_flange, x_face, gap):
    """Distance s (ft) along the brace axis (ux, uz unit, ux > 0) from the work point to the brace end so that the
    square-cut end clears the flange line Z = z_flange (on the brace's side) and the column face X = x_face (None
    when there is no column) by `gap` ft."""
    nx, nz = -uz, ux
    side = 1 if uz > 0 else -1                                  # brace leaves the flange upward (+1) or downward (-1)
    s = 0.0
    while s < 15:
        corners = [(s * ux + k * half_w * nx, s * uz + k * half_w * nz) for k in (1, -1)]
        ok = all(side * (z - z_flange) >= gap for _, z in corners) and \
            (x_face is None or all(x >= x_face + gap for x, _ in corners))
        if ok:
            return s
        s += 0.02
    return s


def gusset(ux, uz, half_w, z_flange, x_face, overlap, width, gap=1 / 12, z_clear=None, x_flange_max=None):
    """Plate outline (plane coords, ft) and the weld lines on the supports. Returns (poly, s_end, welds) with welds
    = [('flange', length_ft), ('column', length_ft)]. z_clear: the level the brace end must clear when it differs
    from the plate's welded edge (base: top of concrete above the base plate). x_flange_max: end of the support along X
    (base: the base plate end, 7/S108) - beyond it the plate edge slopes up to the brace region."""
    s = brace_end(ux, uz, half_w, z_flange if z_clear is None else z_clear, x_face, gap)
    nx, nz = -uz, ux
    pts = []
    for d in (s, s + overlap):
        for k in (1, -1):
            pts.append((d * ux + k * width / 2 * nx, d * uz + k * width / 2 * nz))
    xs = [p[0] for p in pts]
    x0 = x_face if x_face is not None else min(xs)
    pts += [(x0, z_flange), (max(xs) if x_flange_max is None else min(max(xs), x_flange_max), z_flange)]   # along the flange
    if x_face is not None:
        zs = [p[1] for p in pts]
        pts += [(x_face, max(zs, key=lambda z: abs(z - z_flange)))]   # up the column face
    side = 1 if uz > 0 else -1                                  # keep the plate on the brace side of both supports
    pts = [(max(x, x_face) if x_face is not None else x, z_flange + side * max(0.0, side * (z - z_flange))) for x, z in pts]
    poly = hull(pts)
    on = lambda cond: [p for p in poly if cond(p)]
    fl = on(lambda p: abs(p[1] - z_flange) < 1e-4)
    welds = [("flange", max(p[0] for p in fl) - min(p[0] for p in fl) if len(fl) >= 2 else 0.0)]
    if x_face is not None:
        co = on(lambda p: abs(p[0] - x_face) < 1e-4)
        welds.append(("column", max(p[1] for p in co) - min(p[1] for p in co) if len(co) >= 2 else 0.0))
    return poly, s, welds


def inside(poly, pt, tol=1e-6):
    """Is pt inside the convex polygon (either winding)?"""
    sides = [(b[0] - a[0]) * (pt[1] - a[1]) - (b[1] - a[1]) * (pt[0] - a[0]) for a, b in zip(poly, poly[1:] + poly[:1])]
    return all(s >= -tol for s in sides) or all(s <= tol for s in sides)


def buckling_length(ux, uz, s_w, ww, z_flange, x_face):
    """Thornton length (ft): mean of the three distances from the Whitmore section (at s_w along the brace axis, width
    ww) straight back along the axis to the first support line (flange Z = z_flange, column face X = x_face)."""
    nx, nz = -uz, ux
    total = 0.0
    for k in (-1, 0, 1):
        x, z = s_w * ux + k * ww / 2 * nx, s_w * uz + k * ww / 2 * nz
        hits = [(z - z_flange) / uz] if abs(uz) > 1e-6 else []
        if x_face is not None and ux > 1e-6:
            hits.append((x - x_face) / ux)
        total += max(0.0, min([h for h in hits if h >= 0], default=0.0))
    return total / 3


if __name__ == "__main__":
    # axis at 45 deg from a flange at Z = 0 and a column face at X = 0: the centre line is s_w from both supports
    r2 = math.sqrt(0.5)
    sq = [(0, 0), (2, 0), (2, 2), (0, 2)]
    assert inside(sq, (1, 1)) and inside(sq[::-1], (1, 1)) and not inside(sq, (2.1, 1)) and inside(sq, (2, 1))
    assert abs(buckling_length(r2, r2, 2.0, 0.0, 0.0, 0.0) - 2.0) < 1e-9
    assert abs(buckling_length(r2, r2, 2.0, 1.0, 0.0, 0.0) - (2.0 + 1.5 + 1.5) / 3) < 1e-9   # side lines 0.5 nearer
    assert buckling_length(r2, -r2, 2.0, 1.0, 0.0, None) > 1.9                                # under a bottom flange
    # brace rising at ~55 deg from a beam-column joint: WP 4" above T.O.S., column face 6" off the WP, HSS10 brace
    a = math.radians(55)
    poly, s, w = gusset(math.cos(a), math.sin(a), 5 / 12, -4 / 12, 0.5, 26 / 12, 16 / 12)
    assert all(x >= 0.5 - 1e-6 for x, _ in poly) and all(z >= -4 / 12 - 1e-6 for _, z in poly), poly
    assert w[0][1] > 0.5 and w[1][1] > 0.5, w
    # end corners clear the face and flange by 1"
    nx, nz = -math.sin(a), math.cos(a)
    for k in (1, -1):
        x, z = s * math.cos(a) + k * 5 / 12 * nx, s * math.sin(a) + k * 5 / 12 * nz
        assert x >= 0.5 + 1 / 12 - 1e-3 and z >= -4 / 12 + 1 / 12 - 1e-3
    # upper end: brace leaves a bottom flange downward, no column
    poly, s, w = gusset(math.cos(a), -math.sin(a), 5 / 12, -1.9, None, 26 / 12, 16 / 12)
    assert all(z <= -1.9 + 1e-6 for _, z in poly) and len(w) == 1 and w[0][1] > 0.5
    print("gusset_geom self-check ok", round(area(poly) * 144), "in2")
