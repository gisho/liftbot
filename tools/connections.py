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
   "crossings": [{id, members [a, b], point [x,y,z] ft, size_in, t_in, flags}]}
Frame: feet, X/Y plan, Z up (as model_members.json). Plates are estimating geometry, not a connection design.
usage: python3 tools/connections.py <set_dir>
"""
import csv
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gusset_geom as gg  # noqa: E402

FT, IN = 0.3048, 0.0254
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


class Builder:
    def __init__(self, plan, members, dims):
        self.plan, self.dims = plan, dims
        self.by = {m["name"]: m for m in members}
        self.plates, self.bolts, self.meshes, self.trim, self.cope = [], [], [], {}, {}
        self.rho = plan.get("density_lb_ft3", 490.0)

    def sec(self, size):
        return self.dims.get((self.plan.get("sections") or {}).get(size, size) or "")

    def record(self, name, kind, member, end, t_in, area_in2, dims, flags, mesh):
        self.plates.append({"name": name, "kind": kind, "member": member, "end": end, "t_in": round(t_in, 4),
                            "area_in2": round(area_in2, 2), "weight_lb": round(t_in * area_in2 * self.rho / 1728, 2),
                            "dims": dims, "flags": flags})
        v, f = mesh
        self.meshes.append({"name": name, "collection": f"Connections/{kind}", "kind": "mesh",
                            "verts": [c for p in v for c in p], "faces": f})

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
            self.trim.setdefault(m["name"], {})[t["end"]] = (back + gap) / 12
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
            pts, trims, flags = [], [], list(j.get("flags", []))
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
                if beam:
                    bd = self.sec(beam["size"])
                    bx, by_ = beam["p1"][0] - beam["p0"][0], beam["p1"][1] - beam["p0"][1]
                    tt = max(0.0, min(1.0, ((wp[0] - beam["p0"][0]) * bx + (wp[1] - beam["p0"][1]) * by_) / (bx * bx + by_ * by_ or 1e-9)))
                    tos = beam["p0"][2] + (beam["p1"][2] - beam["p0"][2]) * tt     # T/steel at the work point (sloped beams)
                    z_fl = (tos - wp[2]) if uz > 0 else (tos - (bd["d"] if bd else 24) / 12 - wp[2])
                elif col:
                    z_fl = col["p0"][2] - wp[2]                      # base: top of the base plate
                else:
                    z_fl, flags = 0.0, flags + ["no beam or base found: flange line at the work point"]
                x_face = None
                if col:
                    c = sgn * dot(sub(col["p0"], wp), e)
                    x_face = c + self.face_offset(col, e) / 12
                poly, s_end, _ = gg.gusset(ux, uz, half_w, z_fl, x_face, j["lap_in"] / 12, 2 * half_w + 2 * j["edge_in"] / 12)
                vert = 1 if uz >= 0 else -1                           # plate above or below the beam flange
                pts += [(sgn * x, z, vert) for x, z in poly]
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
                self.record(f"gusset {j['id']}{'' if not sd_ else ' +' if sd_ > 0 else ' -'}{' up' if vert > 0 else ' down'}", "gussets", j["braces"][0]["member"],
                            j["braces"][0]["end"], j["t_in"], gg.area(hull) * 144,
                            {"vertices_ft": [[round(c, 3) for c in p] for p in pts3], "braces": len(j["braces"])}, flags,
                            slab(pts3, cross(e, up), j["t_in"]))
        return seen

    def base_plates(self):
        for b in self.plan.get("base_plates", []):
            c = self.by[b["column"]]
            centre = add(c["p0"], [0, 0, -b["t_in"] / 2 / 12])
            self.record(f"base plate {c['name']}", "base plates", c["name"], "a", b["t_in"], b["N_in"] * b["B_in"],
                        {"N_in": b["N_in"], "B_in": b["B_in"]}, b.get("flags", []),
                        box(centre, [1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0], b["N_in"], b["B_in"], b["t_in"]))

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
    braces = [m for m in members if m["kind"] == "brace" and not m.get("page")]
    loose = [(m["name"], e) for m in braces for e in "ab" if (m["name"], e) not in seen and plan.get("joints")]
    summary = {}
    for p in b.plates:
        s = summary.setdefault(p["kind"], {"n": 0, "lb": 0.0})
        s["n"] += 1
        s["lb"] += p["weight_lb"]
    json.dump({"plates": b.plates, "bolts": b.bolts, "summary": summary, "frame_brace_ends_without_joint": loose},
              open(os.path.join(sd, "data", "connections.json"), "w"), indent=0)
    json.dump(trimmed(members, b.trim, b.cope), open(os.path.join(sd, "data", "model_members_display.json"), "w"), indent=0)
    json.dump(b.meshes, open(os.path.join(sd, "data", "conn_meshes.json"), "w"), separators=(",", ":"))
    for k, s in summary.items():
        print(f"  {k:16} {s['n']:5d} plates {s['lb'] / 2000:7.2f} t")
    print(f"  bolts {sum(x['n'] for x in b.bolts)} | frame brace ends without a joint: {len(loose)} | "
          f"flagged plates: {sum(1 for p in b.plates if p['flags'])}")


if __name__ == "__main__":
    v, f = box([0, 0, 0], [1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0], 12, 12, 12)
    assert len(v) == 8 and len(f) == 6
    v, f = slab([[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]], [0, 1.0, 0], 1.0)
    assert len(v) == 8 and len(f) == 6
    main(os.path.abspath(sys.argv[1]))
