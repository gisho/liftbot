"""Support topology on nominal levels (pass 2): every beam and brace end finds a column, a crossing member or a reason
to be free; then a walk from the column bases finds members the frame never reaches.

Nearest support wins (a column within COL_TOL of the end beats a crossing member). A collinear neighbour is a
continuation, not a support. Columns stack by position. A stack starts on steel (a frame member runs under its bottom,
or ends under it when the stack is up in the framing: recorded as its support), on a base, or on neither. On a base needs
evidence: skel/columns.json gives the column a base plate or anchor rods, the member carries a printed plate, or, where
the reading says nothing either way, the model's own flag says base. Nothing under it and no evidence is "neither" at any
height: listed as unreached, with no plate or rods. Only a stack on a base is a starting point of the load path.
Columns, frame braces and elevation-only members carry true z, so on a level with planes (skel/levels.json, see
tools/elevations.py) an end meets columns at its plane z first, then at nominal (within elevations.COL_WINDOW), and
meets members on true z. z_nominal is restored first, so the topology is the same before and after that pass.
Reads data/model_members.json. Writes data/supports.json {name: {"a": {...}, "b": {...}}} and data/hanging.json.
usage: python3 tools/supports.py <set_dir>
"""
import collections
import json
import math
import os
import sys

import elevations

HERE = None                                          # the set folder, from the command line
PLANES = {}                                          # level: [plane] from skel/levels.json, read by main()
DEPTH = {}                                           # table designation: depth in ft, read by main() (empty: no depth allowance)
LABEL_REACH = 1.5                                    # on one level label a support may be this far off in height past the deeper member's depth
COL_TOL, BEAM_TOL, Z_TOL = 0.75, 0.6, 1.0
BRACE_TOL, BRACE_Z = 1.0, 3.0           # frame braces end at scaled work points below the beam (gusset)


def at(m, t):
    return [m["p0"][i] + (m["p1"][i] - m["p0"][i]) * t for i in range(3)]


def true_z(m, p):
    """z of point p on member m once tools/elevations.py has run: the plane's on a planed level, else p's own."""
    z = elevations.end_z(PLANES.get(m.get("level"), []), m, p)[1] if m["kind"] in ("beam", "brace") else None    # as elevations moves them
    return p[2] if z is None else z


def project(m, p):
    """(t along m, perpendicular distance in plan) of point p on member m."""
    vx, vy = m["p1"][0] - m["p0"][0], m["p1"][1] - m["p0"][1]
    L2 = vx * vx + vy * vy or 1e-9
    t = ((p[0] - m["p0"][0]) * vx + (p[1] - m["p0"][1]) * vy) / L2
    return t, math.hypot(m["p0"][0] + t * vx - p[0], m["p0"][1] + t * vy - p[1])


def parallel(a, b):
    ax, ay = a["p1"][0] - a["p0"][0], a["p1"][1] - a["p0"][1]
    bx, by = b["p1"][0] - b["p0"][0], b["p1"][1] - b["p0"][1]
    la, lb = math.hypot(ax, ay), math.hypot(bx, by)
    return la > 0 and lb > 0 and abs(ax * bx + ay * by) / (la * lb) > 0.995      # 5.7 deg: the grid 1.5 skew (10.8 deg) is a crossing


def find_support(m, p, cols, beams, xy_tol=COL_TOL, b_tol=BEAM_TOL, z_tol=Z_TOL):
    best, tz = None, true_z(m, p)
    for z in (tz, p[2]) if abs(tz - p[2]) <= elevations.COL_WINDOW else (tz,):   # true z first, then nominal
        hit = [c for c in cols if math.dist(c["p0"][:2], p[:2]) <= xy_tol and c["p0"][2] - 0.6 <= z <= c["p1"][2] + 0.6]
        if hit:                             # nearest stack; in it the piece z stands in, and at a splice the piece below
            near = min(hit, key=lambda c: math.dist(c["p0"][:2], p[:2]))
            c = min((c for c in hit if math.dist(c["p0"][:2], near["p0"][:2]) <= 0.1),
                    key=lambda c: (c["p0"][2] >= z - elevations.COL_TOL, abs(z - c["p0"][2]), math.dist(c["p0"][:2], p[:2])))
            return math.dist(c["p0"][:2], p[:2]), c, "column"
    cont = None
    for b in beams:
        if b is m:
            continue
        t, d = project(b, p)
        same_level = m.get("level") is not None and m.get("level") == b.get("level")    # topology on nominal levels
        if not (-0.02 <= t <= 1.02 and d <= b_tol):
            continue
        tt = min(max(t, 0), 1)                           # true z with true z (equal to nominal off the planes)
        z0, z1 = true_z(b, b["p0"]), true_z(b, b["p1"])  # the support's height here is on the line between its own moved ends:
        dz = abs(z0 + (z1 - z0) * tt - tz)               # a point of it outside every plane is not back at the nominal level
        deep = max(DEPTH.get(str(m.get("size") or "").upper(), 0.0), DEPTH.get(str(b.get("size") or "").upper(), 0.0))
        if dz <= z_tol or (same_level and dz <= deep + LABEL_REACH):
            if parallel(m, b) and m["kind"] != "brace":
                cont = cont or (d, b, "collinear continuation")
                continue
            if best is None or d < best[0]:
                best = (d, b, "member")
    return best or cont


def why_free(m):
    """Recorded reason for a free or unreached member, from its level and the reader's note."""
    note = m.get("src", {}).get("note", "").lower()
    if "cantilever" in note:
        return "cantilever tip (moment connection at the support)"
    if m.get("level") == "FACADE_GIRTS":
        return "on girt posts (PB symbols, size not given): posts not modelled"
    if "pa post" in note or "hss posts" in note:
        return "on posts not in the column schedule: posts not modelled"
    if "guard" in note:
        return "vehicle guard system: posts and rails bear on the slab-edge member (offsets scaled)"
    if "corner" in note:
        return "opening corner piece: ends on header plates (not modelled)"
    return "open: check"


def main():
    M = json.load(open(os.path.join(HERE, "data", "model_members.json")))
    PLANES.clear()
    DEPTH.clear()
    try:                                                  # member depths for the height test on one level label
        import build3d
        DEPTH.update({k: v["d"] / 12 for k, v in build3d.load_shapes().items() if v.get("d")})
    except OSError:
        pass
    lv = os.path.join(HERE, "skel", "levels.json")
    for pl in (json.load(open(lv)).get("planes") or []) if os.path.exists(lv) else []:
        PLANES.setdefault(pl["level"], []).append(pl)
    for m in (m for m in M if "z_nominal" in m):        # topology on nominal levels, also after tools/elevations.py
        m["p0"][2], m["p1"][2] = m["z_nominal"]
    cols = [m for m in M if m["kind"] == "column"]
    beams = [m for m in M if m["kind"] == "beam"]
    plan_like = [m for m in M if m["kind"] in ("beam", "brace")]
    adj = collections.defaultdict(set)
    out, reasons = {}, collections.Counter()
    for m in plan_like:
        frame_brace = m["kind"] == "brace" and not m.get("page")
        rec = {}
        for e, p in (("a", m["p0"]), ("b", m["p1"])):
            s = (find_support(m, p, cols, beams, BRACE_TOL, BRACE_TOL, BRACE_Z) if frame_brace or "knee brace" in " ".join(m["flags"])
                 else find_support(m, p, cols, beams))
            if s and s[2] != "collinear continuation":
                rec[e] = {"support": s[1]["name"], "kind": s[2], "support_size": s[1]["size"], "d_ft": round(s[0], 3)}
                adj[m["name"]].add(s[1]["name"])
                adj[s[1]["name"]].add(m["name"])
            else:
                rec[e] = {"support": s[1]["name"] if s else None, "kind": s[2] if s else "free", "d_ft": round(s[0], 3) if s else None}
            reasons[(m["kind"], rec[e]["kind"])] += 1
        out[m["name"]] = rec
    by_xy = collections.defaultdict(list)
    for c in cols:
        by_xy[(round(c["p0"][0], 1), round(c["p0"][1], 1))].append(c)
    roots, transfer = [], []
    zb = sorted(min(b["p0"][2], b["p1"][2]) for b in beams)
    floor = zb[len(zb) // 10] - 1.5 if zb else math.inf                 # the lowest framing (grade beams and stray low members aside)
    sk = os.path.join(HERE, "skel", "columns.json")
    given = {}
    for x in (json.load(open(sk)).get("columns") or [] if os.path.exists(sk) else []):
        if (isinstance(x.get("X_ft"), (int, float)) and isinstance(x.get("Y_ft"), (int, float))
                and ("base_plate" in x or "anchor_rods" in x)):               # a reading with no such fields says nothing either way
            key = (round(x["X_ft"], 1), round(x["Y_ft"], 1))                 # a roof post read at a column's plan point is a second record there:
            given[key] = given.get(key, False) or bool(x.get("base_plate") or x.get("anchor_rods"))   # a base in any of them is the stack's
    for key, stack in by_xy.items():
        stack.sort(key=lambda c: c["p0"][2])
        for lo, hi in zip(stack, stack[1:]):
            adj[lo["name"]].add(hi["name"])
            adj[hi["name"]].add(lo["name"])
        low = stack[0]
        # Where a stack starts. On steel: a frame member runs on under its bottom; up in the framing a member that ends
        # there at or below its foot holds it too (a post on a frame corner or on the tip of a stub; a rail that frames
        # into a post above its foot does not), while at the foot of a column on its
        # base a member that only ends there frames into the column. On a base: every other stack the reading calls a
        # base. On neither: up in the framing, nothing under it, and the column reading gives it no base plate or rods
        # (a post fixed to the side of a member, or to steel the model does not hold).
        up = low["p0"][2] >= floor

        def carries(b):                                             # runs on under the foot, or ends under it from below
            t, L = project(b, low["p0"])[0], math.dist(b["p0"][:2], b["p1"][:2])
            return 0.75 <= t * L <= L - 0.75 or (up and at(b, min(max(t, 0), 1))[2] <= low["p0"][2] + 0.25)
        under = [b for b in beams if carries(b)]
        s = find_support(low, low["p0"], [], under, b_tol=0.75, z_tol=1.5)
        s = s if s and s[2] == "member" else None
        # On a base only where the set gives evidence of one: the column reading gives this column a base plate or rods,
        # the member carries a printed plate (a set's own model), or, where the reading says nothing either way, the
        # model's own word that it starts on a base. A foot with nothing under it and none of these is listed, at any
        # height: a low foot used to be taken as a base, and got a plate and rods nobody printed.
        known = given.get(key)
        based = known or bool((low.get("src") or {}).get("base_plate")) or (known is None and "base" in " ".join(low["flags"]))
        if not s and based:
            roots.append(low["name"])
            continue
        out[low["name"]] = {"a": {"support": s[1]["name"] if s else None, "kind": s[2] if s else "free"}}
        if s:
            adj[low["name"]].add(s[1]["name"])
            adj[s[1]["name"]].add(low["name"])
        transfer.append((low["name"], s[1]["name"] if s else None))
    seen, todo = set(roots), list(roots)
    while todo:
        n = todo.pop()
        for k in adj[n] - seen:
            seen.add(k)
            todo.append(k)
    hanging = []
    for m in M:
        r = out.get(m["name"], {})
        free = [e for e, v in r.items() if v["kind"] not in ("column", "member")]
        if m["name"] not in seen or free:
            hanging.append({"name": m["name"], "kind": m["kind"], "size": m["size"], "level": m.get("level"),
                            "state": "unreached" if m["name"] not in seen else "one end free" if len(free) == 1 else "both ends free",
                            "ends": {e: r[e]["kind"] for e in free}, "p0": m["p0"], "p1": m["p1"],
                            "why": why_free(m), "note": m.get("src", {}).get("note", "")[:200]})
    json.dump(out, open(os.path.join(HERE, "data", "supports.json"), "w"), indent=0)
    json.dump(hanging, open(os.path.join(HERE, "data", "hanging.json"), "w"), indent=0)
    print("end supports by member kind:", dict(reasons))
    print(f"columns: {len(roots)} stacks on bases, {len(transfer)} starting above the base: {transfer}")
    st = collections.Counter((h["kind"], h["level"], h["state"], h["why"]) for h in hanging)
    print(len(hanging), "members not fully supported or not reached:")
    for k, n in st.most_common():
        print(f"  {n:4d}", k)


if __name__ == "__main__":
    a = {"name": "a", "kind": "beam", "size": "W", "p0": [0, 0, 10], "p1": [10, 0, 10], "flags": []}
    g = {"name": "g", "kind": "beam", "size": "W", "p0": [10, -5, 10], "p1": [10, 5, 10], "flags": []}
    c = {"name": "c", "kind": "column", "size": "W", "p0": [0, 0, -1], "p1": [0, 0, 10], "flags": []}
    n = {"name": "n", "kind": "beam", "size": "W", "p0": [10, 0, 10], "p1": [20, 0, 10], "flags": []}
    assert find_support(a, a["p0"], [c], [a, g])[2] == "column" and find_support(a, a["p1"], [c], [a, g, n])[1] is g
    assert find_support(n, n["p1"], [c], [a, g, n]) is None and find_support(a, a["p1"], [], [a, n])[2] == "collinear continuation"
    HERE = os.path.abspath(sys.argv[1])
    main()
