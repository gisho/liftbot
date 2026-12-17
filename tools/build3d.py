"""True steel sections as viewer meshes, shared by every drawing set (promoted from the pilot builder).

member_mesh(member, shapes) builds a member's section (W/M/S/HP, C/MC, WT, L, rectangular and round HSS, from the AISC
dimensions in the connection database's Shapes.csv) as outward-wound plates in one mesh, along p0 -> p1 in FEET
(X/Y plan, Z up). Beams hang from p0/p1 as top of steel; columns take "web" ("x"|"y": direction of the web line);
"roll" turns a section 90 degrees; "cope" {"a"|"b": [top_in, bottom_in]} cuts the flanges back at an end.
Joists (kind "joist") are drawn as chords and web rods. Output vertices are in metres.
"""
import csv
import json
import math
import os
import re
import sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
from model_export_core import build_model_dict  # noqa: E402

FT, IN = 0.3048, 0.0254
SHAPES = os.path.join(REPO, "manuals", "Connection_Database-AISC", "Shapes.csv")
FRAC = {"0.125": "1/8", "0.188": "3/16", "0.1875": "3/16", "0.250": "1/4", "0.25": "1/4", "0.313": "5/16", "0.3125": "5/16",
        "0.375": "3/8", "0.500": "1/2", "0.5": "1/2", "0.625": "5/8", "0.750": "3/4", "0.75": "3/4", "0.875": "7/8"}


def load_shapes():
    out = {}
    for r in list(csv.reader(open(SHAPES, encoding="utf-8")))[3:]:
        if r[1]:
            f = lambda i: float(r[i]) if r[i] not in ("", "-", "–") else 0.0
            out[r[1].upper()] = {"type": r[0], "kind": r[4], "d": f(6), "bf": f(7), "tw": f(8), "tf": f(9)}
    return out


def _mixed(v):
    """A decimal size as the table writes it: '5.5' / '5.50' -> '5-1/2', '4.0' -> '4'; others unchanged."""
    if "." not in v:
        return v
    w, _, f = v.partition(".")
    f = f.rstrip("0")
    if not f:
        return w or "0"
    fr = FRAC.get("0." + f)
    return (f"{w}-{fr}" if w not in ("", "0") else fr) if fr else v


def norm(size):
    """A designation in the AISC table's spelling: no spaces, X for x; decimal outer sizes and walls of rectangular HSS and
    angles as fractions (HSS5.5X5.5X0.375 -> HSS5-1/2X5-1/2X3/8, L4X4X.25 -> L4X4X1/4); round HSS with a decimal part in the
    table's three-decimal form (HSS12.75X.375 -> HSS12.750X0.375). Metric names (HSS324X13) are left as they are."""
    s = re.sub(r"\s+", "", size.upper().replace("×", "X"))
    m = re.match(r"HSS([\d./-]+)X([\d./-]+)X([\d./-]+)$", s)                      # rectangular: B X H X t
    if m:
        return "HSS" + "X".join(_mixed(g) for g in m.groups())
    m = re.match(r"HSS(\d+(?:\.\d+)?)X(\d*\.\d+)$", s)                             # round: D X t, t decimal
    if m:
        return f"HSS{float(m.group(1)):.3f}X{float(m.group(2)):.3f}"
    m = re.match(r"((?:2-?)?L)([\d./-]+)X([\d./-]+)X([\d./-]+)(.*)$", s)              # angles, single or paired
    if m:
        return m.group(1) + "X".join(_mixed(g) for g in m.groups()[1:4]) + m.group(5)
    return s


WALL_MM = {3.2: "1/8", 4.8: "3/16", 6.4: "1/4", 7.9: "5/16", 8.0: "5/16", 9.5: "3/8", 11.0: "7/16", 12.7: "1/2", 13.0: "1/2", 15.9: "5/8"}


def nearest_aisc(size, shapes):
    """Nearest table designation for a metric one, or None: W460X52 (depth mm x kg/m; also C and MC) by depth then weight,
    HSS203X152X9.5 by its sides to the half inch and its wall, HSS168\u00d8X6.4 (round) by diameter then wall."""
    s = re.sub(r"\s+", "", size.upper().replace("\u00d7", "X"))
    m = re.match(r"(W|C|MC)(\d+)X([\d.]+)$", s)
    if m:
        fam, d_in, lb = m.group(1), round(int(m.group(2)) / 25.4), float(m.group(3)) * 0.671969
        for d in (d_in, d_in + 1, d_in - 1):
            cands = [k for k in shapes if re.fullmatch(rf"{fam}{d}X[\d.]+", k)]
            if cands:
                return min(cands, key=lambda k: abs(float(k.split("X")[1]) - lb))
        return None
    m = re.match(r"HSS([\d.]+)\u00d8X([\d.]+)$", s)
    if m:
        od, t = float(m.group(1)) / 25.4, float(m.group(2)) / 25.4
        cands = [(k, float(k[3:].split("X")[0]), float(k.split("X")[1])) for k in shapes if re.fullmatch(r"HSS\d+\.\d+X0\.\d+", k)]
        return min(cands, key=lambda c: (abs(c[1] - od), abs(c[2] - t)))[0] if cands else None
    m = re.match(r"HSS([\d.]+)X([\d.]+)(?:X([\d.]+))?$", s)
    if m:
        b, h = (round(float(v) / 25.4 * 2) / 2 for v in m.groups()[:2])
        wall = WALL_MM.get(float(m.group(3)), "3/8") if m.group(3) else "3/8"
        fmt = lambda v: str(int(v)) if v == int(v) else str(v)
        k = f"HSS{fmt(b)}X{fmt(h)}X{wall}"
        return k if k in shapes else None
    return None


def drawn_size(size, shapes, config=None):
    """The table designation a member's body is drawn with -> (designation or None, note or None). In order: the set's
    config "draw_as" map (a size with no rolled section, drawn as its stand-in), the size itself, a pair of channels as
    one of them, and on a metric set (config "units") the nearest table section. A note means the body is a stand-in for
    display; the member keeps its own size everywhere else. The viewer and the IFC both draw through this, so a member
    has a body in both or in neither."""
    config = config or {}
    if not size:
        return None, None
    mapped = (config.get("draw_as") or {}).get(size)
    n = norm(mapped or size)
    if n in shapes:
        return n, (f"drawn as {mapped} for display: its own section is not a rolled shape" if mapped else None)
    m = re.match(r"2-?((?:MC|C)[\d.]+X[\d.]+)", n)
    if m and m.group(1) in shapes:
        return m.group(1), f"one {m.group(1)} of the pair drawn for display"
    if config.get("units") == "metric":
        k = nearest_aisc(size, shapes)
        if k:
            return k, f"drawn as {k}, the nearest AISC section, for display: the set's designation is metric"
    return None, None


def rects(sec, size):
    """Section as rectangles (w0, w1, h0, h1) in inches: w across the flange, h along the depth."""
    t = sec["type"]
    d, bf, tw, tf = sec["d"], sec["bf"], sec["tw"], sec["tf"]
    if t in ("W", "M", "S", "HP"):
        return [(-bf / 2, bf / 2, d / 2 - tf, d / 2), (-tw / 2, tw / 2, -d / 2 + tf, d / 2 - tf), (-bf / 2, bf / 2, -d / 2, -d / 2 + tf)]
    if t in ("C", "MC"):
        return [(0, bf, d / 2 - tf, d / 2), (0, tw, -d / 2 + tf, d / 2 - tf), (0, bf, -d / 2, -d / 2 + tf)]
    if t in ("WT", "ST", "MT"):
        return [(-bf / 2, bf / 2, d / 2 - tf, d / 2), (-tw / 2, tw / 2, -d / 2, d / 2 - tf)]
    if t in ("L", "2L"):
        leg_v, leg_h, th = d, bf or d, tw or tf
        one = [(0, th, -leg_v / 2, leg_v / 2), (th, leg_h, -leg_v / 2, -leg_v / 2 + th)]
        if t == "L":
            return one
        x = norm(size).rstrip("LSB").split("X")             # 2L4X4X3/8X3/8: the last number is the gap between the backs
        g = (float(sum(Fraction(q) for q in x[3].split("-"))) if len(x) > 3 else 0.0) / 2
        return [(w0 + g, w1 + g, h0, h1) for w0, w1, h0, h1 in one] + [(-w1 - g, -w0 - g, h0, h1) for w0, w1, h0, h1 in one]   # back to back, as the IFC step writes them
    if t == "HSS" and sec["kind"] == "box":
        H, B, w = d, bf, tw
        return [(-B / 2, B / 2, H / 2 - w, H / 2), (-B / 2, B / 2, -H / 2, -H / 2 + w), (-B / 2, -B / 2 + w, -H / 2 + w, H / 2 - w), (B / 2 - w, B / 2, -H / 2 + w, H / 2 - w)]
    if t in ("HSS", "PIPE"):          # round: 12-sided ring of segments
        R, w, n = d / 2, tw or 0.25, 12
        out = []
        for k in range(n):
            a = 2 * math.pi * k / n
            out.append(("seg", R, w, a, 2 * math.pi / n))
        return out
    raise KeyError(size)


def box_mesh(verts, faces, p0, ax, uw, uh, r, length):
    """Append an outward-wound box: rectangle r in the (uw, uh) plane, extruded from p0 along ax for `length` (m)."""
    w0, w1, h0, h1 = (v * IN for v in r)
    base = len(verts)
    for (w, h) in ((w0, h0), (w1, h0), (w1, h1), (w0, h1)):
        for s in (0, length):
            verts.append(tuple(p0[i] + ax[i] * s + uw[i] * w + uh[i] * h for i in range(3)))
    # vertex index: corner c (0..3) at end e (0/1) -> base + 2c + e
    v = lambda c, e: base + 2 * c + e
    quads = [[v(0, 0), v(3, 0), v(2, 0), v(1, 0)], [v(0, 1), v(1, 1), v(2, 1), v(3, 1)]]
    for c in range(4):
        n = (c + 1) % 4
        quads.append([v(c, 0), v(n, 0), v(n, 1), v(c, 1)])
    faces += quads


def frame(p0, p1, kind, web):
    ax = [p1[i] - p0[i] for i in range(3)]
    L = math.sqrt(sum(a * a for a in ax))
    ax = [a / L for a in ax]
    if kind == "column":                       # depth along the web line
        uh = [1.0, 0.0, 0.0] if web == "x" else [0.0, 1.0, 0.0]
    else:                                      # depth vertical-ish, in the plane of the axis and z
        z = [0.0, 0.0, 1.0]
        dot = sum(ax[i] * z[i] for i in range(3))
        uh = [z[i] - dot * ax[i] for i in range(3)]
        n = math.sqrt(sum(a * a for a in uh))
        uh = [a / n for a in uh] if n > 1e-6 else [1.0, 0.0, 0.0]
    uw = [ax[1] * uh[2] - ax[2] * uh[1], ax[2] * uh[0] - ax[0] * uh[2], ax[0] * uh[1] - ax[1] * uh[0]]
    # right-handed (uw, uh, ax) keeps every box outward
    return ax, uw, uh, L


def member_mesh(m, shapes):
    p0 = [c * FT for c in m["p0"]]
    p1 = [c * FT for c in m["p1"]]
    verts, faces = [], []
    if m["kind"] == "joist":
        depth = (m.get("depth_in") or 20) * IN
        ax, uw, uh, L = frame(p0, p1, "beam", None)
        top = [p0[i] - uh[i] * 1.0 * IN for i in range(3)]
        for h in (0, -depth + 2 * IN):   # chords ~ double angles: 2 x 1.5 in2 (about 5 lb/ft each)
            box_mesh(verts, faces, [top[i] + uh[i] * h for i in range(3)], ax, uw, uh, (-1.5, 1.5, -0.5, 0.5), L)
        for s0 in (0.0, L - 4 * IN):              # joist shoes (seats): 4" deep, 5" wide, 4" long at each end
            shoe = [top[i] + ax[i] * s0 - uh[i] * 0 for i in range(3)]
            box_mesh(verts, faces, shoe, ax, uw, uh, (-2.5, 2.5, -4, 1), 4 * IN)
        n = max(2, int(L / (depth * 1.6)))
        for k in range(n):                       # web diagonals as thin boxes
            s0, s1 = L * k / n, L * (k + 1) / n
            a = [top[i] + ax[i] * s0 + (uh[i] * (-depth + 2 * IN) if k % 2 else 0) for i in range(3)]
            b = [top[i] + ax[i] * s1 + (0 if k % 2 else uh[i] * (-depth + 2 * IN)) for i in range(3)]
            dax, duw, duh, dL = frame(a, b, "brace", None)
            box_mesh(verts, faces, a, dax, duw, duh, (-0.375, 0.375, -0.375, 0.375), dL)   # 3/4 in web rods
        return verts, faces
    sec = shapes[norm(m["size"])]
    ax, uw, uh, L = frame(p0, p1, m["kind"], m.get("web"))
    rs = rects(sec, m["size"])
    if m.get("roll"):                   # section turned 90 deg: HSS long side horizontal, channel on the flat (web on top)
        rs = [(h0, h1, -w1, -w0) for (w0, w1, h0, h1) in rs]
    if m["kind"] in ("beam", "link") and m.get("top_of_steel", True):
        top = max(r[3] for r in rs) if m.get("roll") else sec["d"] / 2
        p0 = [p0[i] - uh[i] * top * IN for i in range(3)]             # hang from top of steel
    cope = m.get("cope") or {}          # inches cut back from end a / b: {"a": [top, bottom], "b": [top, bottom]}
    for k, r in enumerate(rs):
        if cope and sec["type"] in ("W", "M", "S", "HP") and k in (0, 2):
            j = 0 if k == 0 else 1
            ca, cb = (cope.get("a") or [0, 0])[j] * IN, (cope.get("b") or [0, 0])[j] * IN
            if ca or cb:
                box_mesh(verts, faces, [p0[i] + ax[i] * ca for i in range(3)], ax, uw, uh, r, max(L - ca - cb, 0.01))
                continue
        if r[0] == "seg":
            _, R, w, a, da = r
            rr = (R * math.cos(a) * 0 - 0, 0, 0, 0)
            c, s = math.cos(a + da / 2), math.sin(a + da / 2)
            seg_w = 2 * R * math.sin(da / 2)
            q0 = [p0[i] + (uw[i] * c + uh[i] * s) * (R - w / 2) * IN for i in range(3)]
            tw_ = [-uw[i] * s + uh[i] * c for i in range(3)]
            rad = [uw[i] * c + uh[i] * s for i in range(3)]
            box_mesh(verts, faces, q0, ax, tw_, rad, (-seg_w / 2, seg_w / 2, -w / 2, w / 2), L)
        else:
            box_mesh(verts, faces, p0, ax, uw, uh, r, L)
    return verts, faces
