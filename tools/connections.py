"""Connection plates for a steel frame model: geometry, weights and viewer meshes from a set's connection plan.

A set's sizing step writes <set>/data/conn_plan.json (what each connection is: sizes from the set's schedule or rules);
this tool places the plates and writes:
  data/connections.json        plates [{name, kind, member, end, t_in, area_in2, weight_lb, dims, flags}] and bolts
  data/model_members_display.json  members trimmed for display (beams back to the support face + gap, braces stopped by
                                   their gusset); model_members.json (work-point lengths) is never changed
  data/conn_meshes.json        viewer records (metres, collection "Connections/<kind>")
conn_plan.json:
  {"gap_in": 0.75, "density_lb_ft3": 490, "sections": {size: AISC size for dimensions (metric sets)},
   "tabs":   [{member, end "a"|"b", support, t_in, w_in, L_in, bolts, bolt_d_in, flags}],
   "joints": [{id, wp [x,y,z] ft, braces [{member, end}], beam, column, t_in, lap_in, edge_in, flags}],
   "base_plates": [{column, N_in, B_in, t_in, flags}],
   "splices": [{id, column, z_ft, plates [{kind, w_in, t_in, L_in, n}], flags}],
   "end_plates": [{member, end, w_in, L_in, t_in, plane "vertical"|"horizontal", flags}],
   "crossings": [{id, members [a, b], point [x,y,z] ft, size_in, t_in, flags}],
   "caps": [{column, w_in, L_in, t_in, flags}]}
 Optional detail: tabs {lines, rows, pitch_in, bolt_from_face_in, weld_in, weld_basis}; joints {weld_in, brace_weld_in,
 weld_basis, stiffener_t_in, stiffener_flags, brace_bolts, bolt_d_in (bolts per brace end, counted)}; base_plates {anchors:
 {n, d_in, embed_in, edge_in, basis}, weld_in, weld_L_in, weld_basis (column to base plate)}; splice flange
 plates {rows, gage_in, bolt_d_in}. Bolts draw as bars through every ply, welds as fillet beads on the "welds" layer.
 Printed detail (tools/conn_plan.py fills these from the set's config): tabs {reach_in (the tab starts this far behind the
 beam end: an extended plate from a column web to its flange tips), column_plates {kind, into "web"|"flange", t_in, w_in,
 L_in, z_in [heights from the beam's mid-depth], flags} (plates between the support column's flanges: on the beam's side of
 the web, or both sides for a beam into the flange)}; joints braces [{t_in (that brace's plate), min_edges_in [on the beam
 or base plate, on the column] (a shorter built edge is flagged)}]; base_plates {axis (N along it), bolts {n, d_in},
 support + stiffener_t_in + stiffener_flags (a fitted pair in that beam under the post)}.
Frame: feet, X/Y plan, Z up (as model_members.json). Plates are estimating geometry, not a connection design.
usage: python3 tools/connections.py <set_dir>
"""
import csv
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build3d  # noqa: E402
import gusset_geom as gg  # noqa: E402

FT, IN = 0.3048, 0.0254
BASE_FT = 4.0                                      # a brace work point this far above its column's bottom is not at the base
SHAPES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "manuals", "Connection_Database-AISC", "Shapes.csv")
sub = lambda a, b: [a[i] - b[i] for i in range(3)]
add = lambda a, b: [a[i] + b[i] for i in range(3)]
mul = lambda a, k: [x * k for x in a]
dot = lambda a, b: sum(a[i] * b[i] for i in range(3))
cross = lambda a, b: [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def unit(v):
    n = math.sqrt(dot(v, v)) or 1e-12
    return [x / n for x in v]


def load_dims():
    out = {}
    for r in list(csv.reader(open(SHAPES, encoding="utf-8")))[3:]:
        if r[1]:
            f = lambda i: float(r[i]) if r[i] not in ("", "-", "–") else 0.0
            out[r[1].upper()] = {"type": r[0], "d": f(6), "bf": f(7), "tw": f(8), "tf": f(9)}
    return out


def box(center, ax, uw, uh, l_in, w_in, h_in):
    """Outward-wound box (metres) centred at center (ft): l along ax, w along uw, h along uh (inches)."""
    c = [x * FT for x in center]
    verts = []
    for sa in (-1, 1):
        for sw, sh in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            verts.append(tuple(c[i] + (sa * l_in * ax[i] + sw * w_in * uw[i] + sh * h_in * uh[i]) / 2 * IN for i in range(3)))
    faces = [[0, 3, 2, 1], [4, 5, 6, 7]] + [[k, (k + 1) % 4, (k + 1) % 4 + 4, k + 4] for k in range(4)]
    if dot(cross(ax, uw), uh) < 0:                      # left-handed axes: flip every face
        faces = [f[::-1] for f in faces]
    return verts, faces


def slab(points_ft, normal, t_in):
    """Planar convex polygon (3D points, ft) extruded t along normal, centred on the polygon plane; outward-wound."""
    n = unit(normal)
    a = [add(mul(p, FT), mul(n, -t_in / 2 * IN)) for p in points_ft]
    b = [add(mul(p, FT), mul(n, t_in / 2 * IN)) for p in points_ft]
    k = len(points_ft)
    c = [sum(p[i] for p in points_ft) / k for i in range(3)]
    if dot(cross(sub(points_ft[1], points_ft[0]), sub(points_ft[2], points_ft[0])), n) < 0:   # polygon CCW about n
        a, b = a[::-1], b[::-1]
    verts = [tuple(v) for v in a + b]
    faces = [list(range(k))[::-1], list(range(k, 2 * k))] + [[i, (i + 1) % k, (i + 1) % k + k, i + k] for i in range(k)]
    return verts, faces


def fillet(origin, axis, length_in, leg1, leg2, size_in):
    """Fillet weld bead: right triangle with legs size along leg1 and leg2 at origin (ft), run length along axis (metres)."""
    o = [x * FT for x in origin]
    tri = [o, add(o, mul(leg1, size_in * IN)), add(o, mul(leg2, size_in * IN))]
    far = [add(v, mul(axis, length_in * IN)) for v in tri]
    verts = [tuple(v) for v in tri + far]
    faces = [[0, 2, 1], [3, 4, 5], [0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]]
    if dot(cross(leg1, leg2), axis) < 0:
        faces = [f[::-1] for f in faces]
    return verts, faces


class Builder:
    def __init__(self, plan, members, dims):
        self.plan, self.dims = plan, dims
        self.by = {m["name"]: m for m in members}
        self.plates, self.bolts, self.meshes, self.trim, self.cope = [], [], [], {}, {}
        self.welds, self.anchors, self._stiff = [], [], set()
        self.rho = plan.get("density_lb_ft3", 490.0)

    def sec(self, size):
        raw = (self.plan.get("sections") or {}).get(size, size) or ""
        return self.dims.get(raw) or self.dims.get(build3d.norm(raw))    # as tools/conn_plan.py looks it up

    def record(self, name, kind, member, end, t_in, area_in2, dims, flags, mesh):
        self.plates.append({"name": name, "kind": kind, "member": member, "end": end, "t_in": round(t_in, 4),
                            "area_in2": round(area_in2, 2), "weight_lb": round(t_in * area_in2 * self.rho / 1728, 2),
                            "dims": dims, "flags": flags})
        self.mesh(name, f"Connections/{kind}", "connections", mesh)

    def mesh(self, name, collection, layer, mesh):
        v, f = mesh
        self.meshes.append({"name": name, "collection": collection, "kind": "mesh", "layer": layer,
                            "verts": [c for p in v for c in p], "faces": f})

    def weld(self, name, kind, size_in, length_in, basis, geom=None):
        """A fillet weld: recorded by size and length; geom = (origin_ft, axis, leg1, leg2) draws it on the welds layer."""
        self.welds.append({"name": name, "kind": kind, "size_in": size_in, "length_in": round(length_in, 2), "basis": basis})
        if geom and length_in > 0:
            o, ax, l1, l2 = geom
            self.mesh(name, f"Welds/{kind}", "welds", fillet(o, ax, length_in, l1, l2, size_in))

    def bolt(self, name, centre_ft, axis, grip_in, d_in):
        """A bolt drawn as a square bar of the bolt diameter through every ply (grip + 1 in for head and nut)."""
        a = unit(axis)
        uw = unit(cross(a, [0, 0, 1.0])) if abs(a[2]) < 0.9 else [1.0, 0, 0]
        self.mesh(name, "Connections/bolts", "connections", box(centre_ft, a, uw, unit(cross(a, uw)), grip_in + 1.0, d_in, d_in))

    def end_point(self, m, e):
        return (m["p0"], m["p1"]) if e == "a" else (m["p1"], m["p0"])

    def tabs(self):
        gap = self.plan.get("gap_in", 0.75)
        for t in self.plan.get("tabs", []):
            m = self.by[t["member"]]
            p, q = self.end_point(m, t["end"])
            ax = unit(sub(q, p))                                  # into the beam
            s = self.sec(m["size"])
            if not s:
                continue
            up = [0.0, 0.0, 1.0]
            side = unit(cross(up, ax))
            sup = self.by.get(t["support"])
            back = self.face_offset(sup, ax) if sup else 0.0       # support face from the work point, inches
            reach = t.get("reach_in", 0.0)                         # an extended tab: from the face to the column flange tips
            self.trim.setdefault(m["name"], {})[t["end"]] = (back + reach + gap) / 12
            if sup and sup["kind"] != "column":                     # flush tops into a girder web: cope the flanges (display)
                gs = self.sec(sup["size"])
                if gs:
                    cut = max(0.0, gs["bf"] / 2 - gs["tw"] / 2) + 0.5
                    bottom = cut if s["d"] > gs["d"] - gs["tf"] - 0.5 else 0.0
                    self.cope.setdefault(m["name"], {})[t["end"]] = [cut, bottom]
            mid = add(add(p, mul(ax, (back + t["w_in"] / 2) / 12)), [0, 0, -s["d"] / 2 / 12])
            centre = add(mid, mul(side, (s["tw"] / 2 + t["t_in"] / 2) / 12))
            flags = list(t.get("flags", []))
            if t["L_in"] > s["d"] - 2 * s["tf"] - 1.0:
                flags.append(f"tab {t['L_in']:.1f} in deeper than the web flat ({s['d'] - 2 * s['tf']:.1f} in)")
            self.record(f"tab {m['name']} {t['end']}", "shear tabs", m["name"], t["end"], t["t_in"], t["w_in"] * t["L_in"],
                        {"w_in": t["w_in"], "L_in": t["L_in"]}, flags, box(centre, ax, side, up, t["w_in"], t["t_in"], t["L_in"]))
            self.bolts.append({"name": f"tab {m['name']} {t['end']}", "n": t["bolts"], "d_in": t["bolt_d_in"]})
            lines = t.get("lines", 1)
            rows = t.get("rows") or max(1, t["bolts"] // lines)
            pitch, from_face = t.get("pitch_in", 3.0), t.get("bolt_from_face_in", 3.5)
            for li in range(lines):
                for r in range(rows):
                    z = (r - (rows - 1) / 2) * pitch / 12
                    c = add(add(add(p, mul(ax, (back + reach + from_face + li * pitch) / 12)), [0, 0, -s["d"] / 2 / 12 + z]),
                            mul(side, t["t_in"] / 2 / 12))
                    self.bolt(f"bolt tab {m['name']} {t['end']} {li}-{r}", c, side, s["tw"] + t["t_in"], t["bolt_d_in"])
            if t.get("weld_in"):                                     # tab to support: fillet both sides of the tab
                bot = add(add(p, mul(ax, back / 12)), [0, 0, (-s["d"] / 2 - t["L_in"] / 2) / 12])
                for off, sgn in ((s["tw"] / 2 + t["t_in"], 1), (s["tw"] / 2, -1)):
                    self.weld(f"weld tab {m['name']} {t['end']} {'o' if sgn > 0 else 'i'}", "tab to support", t["weld_in"],
                              t["L_in"], t.get("weld_basis", ""), (add(bot, mul(side, off / 12)), [0, 0, 1.0], ax, mul(side, sgn)))
            cp, cs = t.get("column_plates"), self.sec(sup["size"]) if sup else None
            if cp and cs:                                            # plates between the column flanges at this beam end
                web = cp.get("into") == "web"                        # beam into the web: its side only; into a flange: both sides
                across, depth = (ax, side) if web else (side, ax)
                for i, (z, k) in enumerate((z, k) for z in cp["z_in"] for k in ((1,) if web else (1, -1))):
                    c = add([sup["p0"][0], sup["p0"][1], p[2] + (z - s["d"] / 2) / 12], mul(across, k * (cs["tw"] / 2 + cp["w_in"] / 2) / 12))
                    self.record(f"{cp['kind'].rstrip('s')} {m['name']} {t['end']} {i}", cp["kind"], m["name"], t["end"], cp["t_in"],
                                cp["w_in"] * cp["L_in"], {"w_in": cp["w_in"], "L_in": cp["L_in"]}, cp.get("flags", []),
                                box(c, depth, across, up, cp["L_in"], cp["w_in"], cp["t_in"]))

    def face_offset(self, sup, ax):
        """Inches from a support's centreline to its face, along the beam axis ax (horizontal)."""
        s = self.sec(sup["size"])
        if not s:
            return 0.0
        if sup["kind"] == "column":
            if s["type"] == "HSS":
                return max(s["d"], s["bf"]) / 2
            depth_ax = [1.0, 0.0, 0.0] if sup.get("web") == "x" else [0.0, 1.0, 0.0]
            return s["d"] / 2 if abs(dot(ax, depth_ax)) > 0.7 else s["tw"] / 2
        return s["tw"] / 2

    def joints(self):
        seen = set()
        for j in self.plan.get("joints", []):
            wp = j["wp"]
            beam, col = self.by.get(j.get("beam")), self.by.get(j.get("column"))
            first = self.by[j["braces"][0]["member"]]
            p0, q0 = self.end_point(first, j["braces"][0]["end"])
            e = unit([q0[0] - p0[0], q0[1] - p0[1], 0.0])          # frame axis: horizontal, toward the first brace
            up = [0.0, 0.0, 1.0]
            pts, trims, flags, meta, thick, least = [], [], list(j.get("flags", [])), {}, {}, {}
            for b in j["braces"]:
                key = (b["member"], b["end"])
                assert key not in seen, f"brace end {key} in two joints"
                seen.add(key)
                m = self.by[b["member"]]
                p, q = self.end_point(m, b["end"])
                d = unit(sub(q, p))
                sgn = 1 if dot(d, e) >= 0 else -1                   # gusset_geom wants the brace running toward +X
                ux, uz = abs(dot(d, e)), d[2]
                bs = self.sec(m["size"])
                half_w = (bs["bf"] if bs else 8.0) / 2 / 12
                flange = True                                        # the plate has a flange or base plate to weld to
                if beam:
                    bd = self.sec(beam["size"])
                    bx, by_ = beam["p1"][0] - beam["p0"][0], beam["p1"][1] - beam["p0"][1]
                    tt = max(0.0, min(1.0, ((wp[0] - beam["p0"][0]) * bx + (wp[1] - beam["p0"][1]) * by_) / (bx * bx + by_ * by_ or 1e-9)))
                    tos = beam["p0"][2] + (beam["p1"][2] - beam["p0"][2]) * tt     # T/steel at the work point (sloped beams)
                    z_fl = (tos - wp[2]) if uz > 0 else (tos - (bd["d"] if bd else 24) / 12 - wp[2])
                elif col and wp[2] - min(col["p0"][2], col["p1"][2]) <= BASE_FT:
                    z_fl = col["p0"][2] - wp[2]                      # base: top of the base plate
                elif col:                                            # on a column above its base, no beam there: the column face only
                    z_fl, flange = 0.0, False
                    flags = flags + ["no beam at the work point: plate on the column face, its other edge level with the work point"]
                else:
                    z_fl, flags = 0.0, flags + ["no beam or base found: flange line at the work point"]
                x_face = None
                if col:
                    c = sgn * dot(sub(col["p0"], wp), e)
                    x_face = c + self.face_offset(col, e) / 12
                poly, s_end, _ = gg.gusset(ux, uz, half_w, z_fl, x_face, j["lap_in"] / 12, 2 * half_w + 2 * j["edge_in"] / 12)
                vert = 1 if uz >= 0 else -1                           # plate above or below the beam flange
                pts += [(sgn * x, z, vert) for x, z in poly]
                meta[(sgn if col else 0, vert)] = (z_fl if flange else None, sgn * x_face if x_face is not None else None)   # plate points lie on side sgn
                thick[(sgn if col else 0, vert)] = max(thick.get((sgn if col else 0, vert), 0), b.get("t_in", j["t_in"]))
                if b.get("min_edges_in"):                            # printed minimum weld lengths: on the beam or base plate, on the column
                    least[(sgn if col else 0, vert)] = b["min_edges_in"]
                if j.get("brace_weld_in"):                           # HSS slotted over the gusset: four fillets along the lap
                    self.weld(f"weld brace {m['name']} {b['end']}", "brace to gusset", j["brace_weld_in"], 4 * j["lap_in"],
                              j.get("weld_basis", ""))
                if j.get("brace_bolts"):                             # a bolted brace end: counted, not drawn
                    self.bolts.append({"name": f"brace {m['name']} {b['end']}", "n": j["brace_bolts"], "d_in": j.get("bolt_d_in", 0.75)})
                trims.append((b["member"], b["end"], s_end))
                if s_end > 4.0:
                    flags = flags + [f"brace end {s_end:.1f} ft from the work point (shallow brace or work point off the beam): gusset size uncertain"]
            for name, end, s_end in trims:
                self.trim.setdefault(name, {})[end] = s_end
            # a column splits the joint: one plate each side of it (an apex without a column keeps one plate)
            xc = dot(sub(col["p0"], wp), e) if col else 0.0          # split at the column centreline, not the work point
            sides = {}                                                # and above / below the beam: one plate per quadrant
            for x, z, vert in pts:
                sides.setdefault(((1 if x >= xc else -1) if col else 0, vert), []).append((x, z))
            for (sd_, vert), sp in sides.items():
                hull = gg.hull(sp) if len(sp) >= 3 else []
                if len(hull) < 3:
                    continue
                pts3 = [add(wp, add(mul(e, x), mul(up, z))) for x, z in hull]
                gname = f"gusset {j['id']}{'' if not sd_ else ' +' if sd_ > 0 else ' -'}{' up' if vert > 0 else ' down'}"
                zf, xf = meta.get((sd_, vert), (None, None))
                tp = thick.get((sd_, vert), j["t_in"])               # this plate's thickness: its brace's, else the joint's
                on_f = [x for x, z in hull if zf is not None and abs(z - zf) < 1e-3]      # hull points on the flange line
                on_c = [z for x, z in hull if xf is not None and abs(x - xf) < 1e-3]      # and on the column face
                short = [f"{what} {(max(on) - min(on)) * 12 if len(on) >= 2 else 0:.1f} in (printed minimum {need:g})"
                         for what, on, need in zip(("on the beam or base plate", "on the column"), (on_f, on_c), least.get((sd_, vert), ()))
                         if need and (max(on) - min(on) if len(on) >= 2 else 0) * 12 < need - 0.5]
                self.record(gname, "gussets", j["braces"][0]["member"],
                            j["braces"][0]["end"], tp, gg.area(hull) * 144,
                            {"vertices_ft": [[round(c, 3) for c in p] for p in pts3], "braces": len(j["braces"])},
                            flags + ["gusset edge shorter than the printed minimum weld length, so the plate is larger than placed: "
                                     + ", ".join(short)] if short else flags,
                            slab(pts3, cross(e, up), tp))
                n = unit(cross(e, up))
                if j.get("weld_in") and len(on_f) >= 2:              # gusset to beam flange or base plate, both faces
                    o = add(wp, add(mul(e, min(on_f)), mul(up, zf)))
                    for k in (1, -1):
                        self.weld(f"weld {gname} flange {k}", "gusset to flange", j["weld_in"], (max(on_f) - min(on_f)) * 12,
                                  j.get("weld_basis", ""), (add(o, mul(n, k * tp / 2 / 12)), e, mul(n, k), mul(up, vert)))
                if j.get("weld_in") and len(on_c) >= 2:              # gusset to column face, both faces
                    o = add(wp, add(mul(e, xf), mul(up, min(on_c))))
                    away = 1 if sum(x for x, _ in hull) / len(hull) >= xf else -1
                    for k in (1, -1):
                        self.weld(f"weld {gname} column {k}", "gusset to column", j["weld_in"], (max(on_c) - min(on_c)) * 12,
                                  j.get("weld_basis", ""), (add(o, mul(n, k * tp / 2 / 12)), up, mul(n, k), mul(e, away)))
            if beam and not col and j.get("stiffener_t_in"):        # fitted pair at a work point on the beam span (not at a column)
                self.stiffeners(beam, wp, j["stiffener_t_in"], j.get("stiffener_flags", []))
        return seen

    def stiffeners(self, beam, wp, t_in, flags, post=None):
        s = self.sec(beam["size"])
        if not s:
            return
        bx = [beam["p1"][0] - beam["p0"][0], beam["p1"][1] - beam["p0"][1], 0.0]
        L2 = bx[0] ** 2 + bx[1] ** 2 or 1e-9
        tt = max(0.0, min(1.0, ((wp[0] - beam["p0"][0]) * bx[0] + (wp[1] - beam["p0"][1]) * bx[1]) / L2))
        key = (beam["name"], round(tt, 2))
        if key in self._stiff:
            return
        here = [beam["p0"][0] + bx[0] * tt, beam["p0"][1] + bx[1] * tt]
        ax = unit(bx)
        side = unit(cross([0, 0, 1.0], ax))
        skip = set()
        for t in self.plan.get("tabs", []):                    # a beam framing in here: its connection, not a stiffener
            if t["support"] == beam["name"] or (post and t["support"] == post):
                m = self.by[t["member"]]
                p, q = self.end_point(m, t["end"])
                if math.dist(p[:2], here) < 0.75 and (not post or abs(p[2] - wp[2]) < 1.0):
                    if not post:
                        return
                    across = dot(unit([q[0] - p[0], q[1] - p[1], 0.0]), side)     # under a post: only the side the beam frames in on
                    if abs(across) > 0.5:
                        skip.add(1 if across > 0 else -1)
        self._stiff.add(key)
        tos = beam["p0"][2] + (beam["p1"][2] - beam["p0"][2]) * tt
        c0 = [beam["p0"][0] + bx[0] * tt, beam["p0"][1] + bx[1] * tt, tos - s["d"] / 2 / 12]
        h, w = s["d"] - 2 * s["tf"], max(1.0, (s["bf"] - s["tw"]) / 2 - 0.25)
        for k in (1, -1):
            if k in skip:
                continue
            c = add(c0, mul(side, k * (s["tw"] / 2 + w / 2) / 12))
            self.record(f"stiffener {beam['name']} {tt:.2f} {k}", "stiffeners", beam["name"], "mid", t_in, w * h,
                        {"w_in": round(w, 2), "h_in": round(h, 2)}, flags, box(c, ax, side, [0, 0, 1.0], t_in, w, h))

    def caps(self):
        for cp in self.plan.get("caps", []):
            c = self.by[cp["column"]]
            centre = add(c["p1"], [0, 0, cp["t_in"] / 2 / 12])
            self.record(f"cap plate {c['name']}", "cap plates", c["name"], "b", cp["t_in"], cp["w_in"] * cp["L_in"],
                        {"w_in": cp["w_in"], "L_in": cp["L_in"]}, cp.get("flags", []),
                        box(centre, [1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0], cp["L_in"], cp["w_in"], cp["t_in"]))

    def base_plates(self):
        for b in self.plan.get("base_plates", []):
            c = self.by[b["column"]]
            centre = add(c["p0"], [0, 0, -b["t_in"] / 2 / 12])
            u, v = ([1.0, 0, 0], [0, 1.0, 0]) if c.get("web") == "x" else ([0, 1.0, 0], [1.0, 0, 0])   # N runs along the column depth
            if b.get("axis"):                                      # a bearing plate on a beam: on its top flange, N along the beam
                u, v, centre = b["axis"], cross([0, 0, 1.0], b["axis"]), add(c["p0"], [0, 0, b["t_in"] / 2 / 12])
            self.record(f"base plate {c['name']}", "base plates", c["name"], "a", b["t_in"], b["N_in"] * b["B_in"],
                        {"N_in": b["N_in"], "B_in": b["B_in"]}, b.get("flags", []),
                        box(centre, u, v, [0, 0, 1.0], b["N_in"], b["B_in"], b["t_in"]))
            a = b.get("anchors")
            if a and a.get("n"):                                   # rods at the corners (and mid-sides past four), inset by edge
                ex, ey = b["N_in"] / 2 - a.get("edge_in", 2.0), b["B_in"] / 2 - a.get("edge_in", 2.0)
                spots = [(ex, ey), (-ex, ey), (-ex, -ey), (ex, -ey), (0, ey), (0, -ey), (ex, 0), (-ex, 0)][: a["n"]]
                if a["n"] == 2:                                    # a pair: one each side of the column, not both on one edge
                    spots = [(0, ey), (0, -ey)]
                length = a.get("embed_in", 12.0) + b["t_in"] + 2.0
                for k, (dx, dy) in enumerate(spots):
                    ctr = add(c["p0"], [(u[0] * dx + v[0] * dy) / 12, (u[1] * dx + v[1] * dy) / 12, (2.0 - length / 2) / 12])
                    self.mesh(f"anchor {c['name']} {k}", "Connections/anchor rods", "connections",
                              box(ctr, [0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0], length, a["d_in"], a["d_in"]))
                self.anchors.append({"column": c["name"], "n": a["n"], "d_in": a["d_in"], "embed_in": a.get("embed_in"),
                                     "basis": a.get("basis", "")})
            if b.get("weld_in") and b.get("weld_L_in"):            # column to base plate, all around: counted, not drawn
                self.weld(f"weld base {c['name']}", "column to base plate", b["weld_in"], b["weld_L_in"], b.get("weld_basis", ""))
            if b.get("bolts"):                                     # a bearing plate bolted to its beam: counted, not drawn
                self.bolts.append({"name": f"bearing {c['name']}", "n": b["bolts"]["n"], "d_in": b["bolts"]["d_in"]})
            if b.get("stiffener_t_in") and b.get("support") in self.by:   # fitted pair in the beam under the post
                self.stiffeners(self.by[b["support"]], c["p0"], b["stiffener_t_in"], b.get("stiffener_flags", []), post=c["name"])

    def splices(self):
        for sp in self.plan.get("splices", []):
            c = self.by[sp["column"]]
            s = self.sec(c["size"])
            at = [c["p0"][0], c["p0"][1], sp["z_ft"]]
            depth_ax = [1.0, 0, 0] if c.get("web") == "x" else [0, 1.0, 0]
            across = unit(cross([0, 0, 1.0], depth_ax))
            for pl in sp["plates"]:
                for k in range(pl["n"]):
                    if pl["kind"] == "flange":
                        off = ((s["d"] if s else 14) / 2 + pl["t_in"] / 2) / 12 * (1 if k % 2 == 0 else -1)
                        centre = add(at, mul(depth_ax, off))
                        mesh = box(centre, [0, 0, 1.0], across, depth_ax, pl["L_in"], pl["w_in"], pl["t_in"])
                        nr, gage = pl.get("rows", 0), pl.get("gage_in", 5.5)
                        for side_z in (1, -1):                       # Nr rows of two each side of the joint
                            for r in range(nr):
                                for g in (1, -1):
                                    bc = add(add(centre, [0, 0, side_z * (2 + 3 * r) / 12]), mul(across, g * gage / 2 / 12))
                                    self.bolt(f"bolt splice {sp['id']} {k} {side_z} {r} {g}", bc, depth_ax,
                                              pl["t_in"] + (s["tf"] if s else 1), pl.get("bolt_d_in", 0.875))
                        if nr:
                            self.bolts.append({"name": f"splice {sp['id']} {k}", "n": 4 * nr, "d_in": pl.get("bolt_d_in", 0.875)})
                    else:                                             # web plate, or a cap/base plate pair (horizontal)
                        if pl["kind"] == "web":
                            centre = add(at, mul(across, ((s["tw"] if s else 0.5) / 2 + pl["t_in"] / 2) / 12))
                            mesh = box(centre, [0, 0, 1.0], depth_ax, across, pl["L_in"], pl["w_in"], pl["t_in"])
                        else:
                            centre = add(at, [0, 0, (pl["t_in"] / 2 + k * pl["t_in"]) / 12 * (1 if k else -1)])
                            mesh = box(centre, depth_ax, across, [0, 0, 1.0], pl["L_in"], pl["w_in"], pl["t_in"])
                    self.record(f"splice {sp['id']} {pl['kind']} {k}", "column splices", c["name"], "b", pl["t_in"],
                                pl["w_in"] * pl["L_in"], {"w_in": pl["w_in"], "L_in": pl["L_in"]}, sp.get("flags", []), mesh)

    def crossings(self):
        """Plate at the crossing of two diagonals of an X bay: square, in the plane of both braces."""
        for c in self.plan.get("crossings", []):
            a, b = self.by[c["members"][0]], self.by[c["members"][1]]
            da, db = unit(sub(a["p1"], a["p0"])), unit(sub(b["p1"], b["p0"]))
            n = unit(cross(da, db))
            u = unit(add(da, db))
            w = unit(cross(n, u))
            h = c["size_in"] / 2 / 12
            pts = [add(c["point"], add(mul(u, su * h), mul(w, sw * h))) for su, sw in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
            self.record(f"crossing {c['id']}", "brace crossings", a["name"], "mid", c["t_in"], c["size_in"] ** 2,
                        {"size_in": c["size_in"]}, c.get("flags", []), slab(pts, n, c["t_in"]))

    def end_plates(self):
        for ep in self.plan.get("end_plates", []):
            m = self.by[ep["member"]]
            p, q = self.end_point(m, ep["end"])
            ax = unit(sub(q, p))
            if ep.get("plane") == "horizontal":
                uw, uh = unit(cross([0, 0, 1.0], ax)), [0, 0, 1.0]
                mesh = box(add(p, mul(ax, ep["L_in"] / 2 / 12)), ax, uw, uh, ep["L_in"], ep["w_in"], ep["t_in"])
            else:
                hz = unit([ax[0], ax[1], 0.0]) if abs(ax[2]) < 0.99 else [1.0, 0, 0]
                uw = unit(cross([0, 0, 1.0], hz))
                uh = unit(cross(ax, uw))
                mesh = box(add(p, mul(ax, ep["L_in"] / 2 / 12)), ax, uw, uh, ep["L_in"], ep["t_in"], ep["w_in"])
            self.record(f"plate {m['name']} {ep['end']}", ep.get("kind", "end plates"), m["name"], ep["end"], ep["t_in"],
                        ep["w_in"] * ep["L_in"], {"w_in": ep["w_in"], "L_in": ep["L_in"]}, ep.get("flags", []), mesh)


def brace_joints(braces, beams, cols, depth_ft):
    """Gusset joints for frame braces: brace ends sharing a work point AND a frame plane (horizontal directions parallel
    or opposed) form one joint; a corner column with braces in two frames gets one joint per frame. The joint's beam runs
    along the frame, passes within 1 ft of the work point in plan, with its mid-depth within 2.5 ft of it; its column is
    the piece holding the work point. depth_ft(size) -> member depth. Returns [{wp, braces, beam, column}]."""
    groups = []
    for m in braces:
        for e in "ab":
            p, q = (m["p0"], m["p1"]) if e == "a" else (m["p1"], m["p0"])
            h = unit([q[0] - p[0], q[1] - p[1], 0.0])
            g = next((g for g in groups if math.dist(g["wp"], p) < 0.75 and abs(dot(g["axis"], h)) > 0.9), None)
            if g:
                g["braces"].append({"member": m["name"], "end": e})
            else:
                groups.append({"wp": list(p), "axis": h, "braces": [{"member": m["name"], "end": e}]})
    out = []
    for g in groups:
        wp, ax = g["wp"], g["axis"]
        near = [c for c in cols if math.dist(c["p0"][:2], wp[:2]) < 1.5]
        held = [c for c in near if c["p0"][2] - 1 <= wp[2] <= c["p1"][2] + 1]
        col = min(held or near, key=lambda c: (math.dist(c["p0"][:2], wp[:2]), abs(c["p0"][2] - wp[2]))) if near else None
        beam, best = None, 9e9
        for b in beams:
            bx = [b["p1"][0] - b["p0"][0], b["p1"][1] - b["p0"][1], 0.0]
            L2 = bx[0] ** 2 + bx[1] ** 2 or 1e-9
            if abs(dot(unit(bx), ax)) < 0.9:                        # along the frame only
                continue
            t = ((wp[0] - b["p0"][0]) * bx[0] + (wp[1] - b["p0"][1]) * bx[1]) / L2
            off = math.hypot(b["p0"][0] + t * bx[0] - wp[0], b["p0"][1] + t * bx[1] - wp[1])
            tz = b["p0"][2] + (b["p1"][2] - b["p0"][2]) * max(0.0, min(1.0, t))
            gap = abs(tz - depth_ft(b["size"]) / 2 - wp[2])
            if -0.05 <= t <= 1.05 and off < 1.0 and gap < 2.5 and gap < best:
                beam, best = b, gap
        out.append({"wp": wp, "braces": g["braces"], "beam": beam["name"] if beam else None, "column": col["name"] if col else None})
    return out


def trimmed(members, trim, cope=None):
    out = []
    for m in members:
        t = trim.get(m["name"])
        if not t:
            out.append(m)
            continue
        if cope and m["name"] in cope:
            m = dict(m, cope=cope[m["name"]])
        a, b = list(m["p0"]), list(m["p1"])
        L = math.dist(a, b)
        d = unit(sub(b, a))
        if "a" in t:
            a = add(a, mul(d, min(t["a"], 0.45 * L)))
        if "b" in t:
            b = sub(b, mul(d, min(t["b"], 0.45 * L)))
        out.append(dict(m, p0=[round(v, 4) for v in a], p1=[round(v, 4) for v in b]))
    return out


def main(sd):
    J = lambda n: json.load(open(os.path.join(sd, "data", n)))
    members, plan = J("model_members.json"), J("conn_plan.json")
    b = Builder(plan, members, load_dims())
    b.tabs()
    seen = b.joints()
    b.base_plates()
    b.splices()
    b.end_plates()
    b.crossings()
    b.caps()
    braces = [m for m in members if m["kind"] == "brace" and not m.get("page")]
    loose = [(m["name"], e) for m in braces for e in "ab" if (m["name"], e) not in seen and plan.get("joints")]
    summary = {}
    for p in b.plates:
        s = summary.setdefault(p["kind"], {"n": 0, "lb": 0.0})
        s["n"] += 1
        s["lb"] += p["weight_lb"]
    welds = {}
    for w in b.welds:
        k = (w["kind"], w["size_in"])
        welds[k] = welds.get(k, 0.0) + w["length_in"]
    json.dump({"plates": b.plates, "bolts": b.bolts, "welds": b.welds, "anchors": b.anchors, "summary": summary,
               "weld_totals": [{"kind": k, "size_in": z, "length_ft": round(v / 12, 1)} for (k, z), v in sorted(welds.items())],
               "frame_brace_ends_without_joint": loose},
              open(os.path.join(sd, "data", "connections.json"), "w"), indent=0)
    json.dump(trimmed(members, b.trim, b.cope), open(os.path.join(sd, "data", "model_members_display.json"), "w"), indent=0)
    json.dump(b.meshes, open(os.path.join(sd, "data", "conn_meshes.json"), "w"), separators=(",", ":"))
    for k, s in summary.items():
        print(f"  {k:16} {s['n']:5d} plates {s['lb'] / 2000:7.2f} t")
    for (k, z), v in sorted(welds.items()):
        print(f"  weld {k:18} {z:.4g} in  {v / 12:9.0f} ft")
    print(f"  anchor rods {sum(a['n'] for a in b.anchors)} | drawn bolts "
          f"{sum(1 for m in b.meshes if m['collection'] == 'Connections/bolts')} | weld beads {sum(1 for m in b.meshes if m['layer'] == 'welds')}")
    print(f"  bolts {sum(x['n'] for x in b.bolts)} | frame brace ends without a joint: {len(loose)} | "
          f"flagged plates: {sum(1 for p in b.plates if p['flags'])}")


if __name__ == "__main__":
    v, f = box([0, 0, 0], [1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0], 12, 12, 12)
    assert len(v) == 8 and len(f) == 6
    v, f = slab([[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]], [0, 1.0, 0], 1.0)
    assert len(v) == 8 and len(f) == 6
    v, f = fillet([0, 0, 0], [0, 0, 1.0], 12, [1.0, 0, 0], [0, 1.0, 0], 0.25)
    assert len(v) == 6 and len(f) == 5
    main(os.path.abspath(sys.argv[1]))
