"""True elevations on sloped levels (pass 3 of building-steel-frame-models): runs after tools/supports.py, before
tools/end_tags.py and connections. Beam and brace ends on a level with planes take the plane's T/steel at their XY,
less the end's drop below the member's top (a knee brace or dropped end keeps its drop).

skel/levels.json "planes": [{level, area_ft {"X": [lo, hi], "Y": [lo, hi]}, z [a, b, c] (Z_tos = a + b*X + c*Y, ft),
points [[X, Y, Z_tos, "source"], ...] the plane was fitted through, basis}]. A ridge is two planes; a slope with only
an arrow and no height anywhere (printed, or scaled from a section) has none. An end on a shared edge takes the plane that holds the member's midpoint, and the first
listed when the midpoint is on the edge too; an end inside no plane keeps its nominal z and is flagged. The nominal z
stays on the member as "z_nominal" [z_p0, z_p1] and every run starts from it, so the pass is idempotent
(tools/supports.py restores it and meets true-z steel with end_z). Columns and level-None members (frame braces,
elevation-only steel) are not moved: column and elevation-only tops near a plane or its level and off the plane are
listed (report only; frame braces end at work points, not T/steel).
Rewrites data/model_members.json when something changed; writes check/elevations.json.
usage: python3 tools/elevations.py <set_dir>
"""
import collections
import json
import os
import sys

FLAG = "true z: "                       # prefix of this pass's flags, stripped on every run
PAD = 0.05                              # ft past a plane's area edge still on it (as assemble.owns)
COL_WINDOW, COL_TOL = 3.0, 0.05         # a top within the window of a plane or its level stops on it; listed when off by more than tol
PT_TOL = 0.05                           # plane against its own points, ft


def plane_z(pl, x, y):
    a, b, c = pl["z"]
    return a + b * x + c * y


def inside(pl, x, y):
    (x0, x1), (y0, y1) = pl["area_ft"]["X"], pl["area_ft"]["Y"]
    return x0 - PAD <= x <= x1 + PAD and y0 - PAD <= y <= y1 + PAD


def plane_for(planes, p, mid):
    """Plane holding end p; on a shared edge the one also holding the member midpoint, so a member is not split."""
    hits = [pl for pl in planes if inside(pl, p[0], p[1])]
    return next((pl for pl in hits if inside(pl, *mid)), hits[0] if hits else None)


def end_z(pls, m, p):
    """(plane, true z) of end p of member m, both ends on nominal z: the plane's z at p's XY less the end's drop below
    the member's top; (None, None) when no plane holds p. tools/supports.py uses it too."""
    pl = plane_for(pls, p, [(m["p0"][i] + m["p1"][i]) / 2 for i in (0, 1)])
    return (pl, round(plane_z(pl, p[0], p[1]) + p[2] - max(m["p0"][2], m["p1"][2]), 3) + 0.0) if pl else (None, None)   # + 0.0: no "-0.0"


def apply(members, planes):
    """Back to nominal z, then beam and brace ends on planed levels onto their plane.
    Returns ({plane name: [end z]}, [ends inside no plane])."""
    by_level = collections.defaultdict(list)
    for k, pl in enumerate(planes):
        pl["name"] = f"{pl['level']}#{k}"
        by_level[pl["level"]].append(pl)
    ends, missed = collections.defaultdict(list), []
    for m in members:
        zn = m.pop("z_nominal", None)
        if zn:
            m["p0"][2], m["p1"][2] = zn
        m["flags"] = [f for f in m["flags"] if not f.startswith(FLAG)]
        pls = by_level.get(m.get("level"))
        if not pls or m["kind"] not in ("beam", "brace"):
            continue
        m["z_nominal"] = [m["p0"][2], m["p1"][2]]
        used = []
        for e, p, (pl, z) in zip("ab", (m["p0"], m["p1"]), [end_z(pls, m, q) for q in (m["p0"], m["p1"])]):   # both before either moves
            if pl is None:
                m["flags"].append(f"{FLAG}end {e} inside no {m['level']} plane: nominal z kept")
                missed.append({"member": m["name"], "end": e, "at": p})
                continue
            p[2] = z
            ends[pl["name"]].append(z)
            if pl not in used:
                used.append(pl)
        m["flags"] += [f"{FLAG}plane {pl['name']} ({pl.get('basis', 'basis not given')})" for pl in used]
    return ends, missed


def tops_off_plane(members, planes):
    """Tops of columns and of level-None members other than braces (elevation-only steel; never moved) under a plane, near it
    (within COL_WINDOW of the plane z or of a nominal z on its level: a top left at nominal on a ramp) and more than COL_TOL
    off every such plane, listed once against the nearest. A level member's both ends are tops. Frame braces end at
    work points on the beam centreline, not at T/steel, so they are not listed."""
    noms = collections.defaultdict(set)
    for m in (m for m in members if "z_nominal" in m):
        noms[m["level"]].add(max(m["z_nominal"]))                    # the member's top: a knee brace's low end is not the level
    out = []
    # a brace ends at a work point; only a sloped elevation-only post, hanger or other row has a top to check
    frame_brace = lambda m: m["kind"] == "brace" and not (m.get("collection") == "Elevation only" and (m.get("src") or {}).get("kind") != "brace")
    for c in (m for m in members if m["kind"] == "column" or (not m.get("level") and not frame_brace(m))):
        for top in (q for q in (c["p0"], c["p1"]) if q[2] > max(c["p0"][2], c["p1"][2]) - 0.01):
            near = [(pl, plane_z(pl, top[0], top[1])) for pl in planes if inside(pl, top[0], top[1])]
            near = [(pl, z) for pl, z in near if min(abs(top[2] - v) for v in noms[pl["level"]] | {z}) <= COL_WINDOW]
            if near and all(abs(top[2] - z) > COL_TOL for _, z in near):
                pl, z = min(near, key=lambda t: abs(top[2] - t[1]))
                out.append({"member": c["name"], "kind": c["kind"], "top": top, "plane": pl["name"], "plane_z": round(z, 3),
                            "off_ft": round(top[2] - z, 3)})
    return out


def zero_note(pl, members):
    """Why a plane moved nothing: the level label matches no member, or its members lie outside area_ft."""
    if all(m.get("level") != pl["level"] for m in members):
        return f"level {pl['level']!r} matches no member"
    return f"no {pl['level']} beam or brace end inside area_ft (X along the numbered grids, Y along the lettered)"


def main(sd):
    path = os.path.join(sd, "data", "model_members.json")
    text = open(path).read()
    M = json.loads(text)
    planes = json.load(open(os.path.join(sd, "skel", "levels.json"))).get("planes") or []
    ends, missed = apply(M, planes)
    if M != json.loads(text):
        json.dump(M, open(path, "w"), indent=0)
    tops = tops_off_plane(M, planes)
    tags = [m["name"] for m in M if any(f.startswith(FLAG + "plane ") for f in m["flags"]) and any(f.startswith("T.O.S. offset") for f in m["flags"])]   # moved onto a plane
    rep = {"planes": [{"name": pl["name"], "level": pl["level"], "basis": pl.get("basis"), "ends": len(ends[pl["name"]]),
                       "z_range": [min(ends[pl["name"]]), max(ends[pl["name"]])] if ends[pl["name"]] else None,
                       "point_residuals_ft": [[*pt[:2], round(pt[2] - plane_z(pl, pt[0], pt[1]), 3)] for pt in pl.get("points", [])],
                       "note": None if ends[pl["name"]] else zero_note(pl, M)}
                      for pl in planes],
           "ends_in_no_plane": missed, "tops_off_plane": tops, "tos_tags_overwritten": tags}
    os.makedirs(os.path.join(sd, "check"), exist_ok=True)
    json.dump(rep, open(os.path.join(sd, "check", "elevations.json"), "w"), indent=1)
    if not planes:
        print("no planes in skel/levels.json: members stay on nominal levels")
        return
    for r in rep["planes"]:
        worst = max((abs(q[2]) for q in r["point_residuals_ft"]), default=0.0)
        print(f"{r['name']}: {r['ends']} ends, z {r['z_range']}, worst point residual {worst:.3f} ft"
              f"{'  <- check the plane' if worst > PT_TOL else ''}{'  <- ' + r['note'] if r['note'] else ''} | {str(r['basis'])[:80]}")
    print(f"ends on a planed level inside no plane (nominal kept): {len(missed)}", [(e["member"], e["end"]) for e in missed[:8]])
    print(f"column and level-None member tops within {COL_WINDOW} ft of a plane or its level, off the plane by more than {COL_TOL} ft:",
          len(tops), dict(collections.Counter(t["kind"] for t in tops)), [(t["member"], t["off_ft"]) for t in tops[:8]])
    if tags:
        print(f"members with a printed T.O.S. tag now on the plane (tag offset not kept): {len(tags)}", tags[:5])


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
