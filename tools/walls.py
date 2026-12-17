"""Walls that carry steel, read off the foundation plans by script, for display only.

A wall is drawn on a foundation plan as two long parallel thin lines its thickness apart. This finds every such pair on
the pages config names, puts them in the model frame through the sheet transforms of skel/grids.json, joins the pieces
of one wall drawn on several sheets, and keeps a run only where steel bears on it: a joist end data/joists.json lists on
no model member, or a beam end data/supports.json leaves free, lying on the run. A pair of lines no steel bears on is
not drawn: a match line, a slab step and a trench are drawn the same way, and nothing here tells them from a wall.
Each kept run is a block from the bottom (config, else the lowest column foot) to the highest end that bears on it,
over the part of the run that carries steel: a symbol. No reading holds a wall's height, its openings or its panel joints, and none of it is in the estimate.
config.json "walls": {"pages": [16, 17], "w_max": 0.45 (heaviest outline stroke, pt), "thick_ft": [0.5, 1.7],
                      "min_ft": 20 (shortest line that can be a wall), "tol_ft": 1.0 (an end this far off the wall still
                      bears on it), "bottom_ft": -1.5 (optional), "reach_ft": 30 (a foundation plan shows that a wall
                      starts, not how high it goes: an end more than this above the bottom is listed, not held)}
Writes data/walls.json {basis, candidates, walls [{axis, at_ft, from_ft, to_ft, thick_ft, drawn_from_ft, drawn_to_ft, bottom_ft,
top_ft, pages, bears: {joist ends, member ends}}]} and data/wall_meshes.json (layer "foundations"; tools/steel_viewer.py and
tools/ifc_export.py draw it). Without the config section it writes nothing.
usage: python3 tools/walls.py <set_dir>
"""
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import connections as C  # noqa: E402

JOIN_PT, SAME_FT, END_FT = 1.0, 0.5, 2.0          # strokes of one line; two sheets' drawings of one wall; reach past a run's end
DRAW_PAST_FT = 5.0                                # a wall is drawn this far past the outermost end that bears on it, within its run


def candidates(page, t, w_max, thick, min_ft):
    """Pairs of long parallel thin lines `thick` apart on one sheet -> [(axis, at_ft, from_ft, to_ft, thick_ft)] in the
    model frame (axis "X": the wall runs along X at Y = at_ft). Sheets are axis-aligned here: a rotated sheet gives none."""
    (kx, bx, cx), (dy, ky, cy) = t["X_ft"], t["Y_ft"]
    if abs(bx) > 1e-6 or abs(dy) > 1e-6:
        return []
    out = []
    for axis, i, j, a, b in (("X", 2, 4, 1, 3), ("Y", 1, 3, 2, 4)):       # constant coordinate (i, j), running coordinate (a, b)
        lines = collections.defaultdict(list)
        for s in page["segments"]:
            if s[0] <= w_max and abs(s[i] - s[j]) < 0.3:
                lines[round(s[i], 1)].append((min(s[a], s[b]), max(s[a], s[b])))
        runs, k = [], abs(kx)
        for c, segs in lines.items():
            segs.sort()
            cur = list(segs[0])
            for lo, hi in segs[1:]:
                if lo <= cur[1] + JOIN_PT:
                    cur[1] = max(cur[1], hi)
                else:
                    runs.append((c, cur[0], cur[1]))
                    cur = [lo, hi]
            runs.append((c, cur[0], cur[1]))
        long_ = sorted(r for r in runs if (r[2] - r[1]) * k >= min_ft)
        for n, p in enumerate(long_):
            for q in long_[n + 1:]:
                gap = (q[0] - p[0]) * k
                if gap > thick[1]:
                    break
                lo, hi = max(p[1], q[1]), min(p[2], q[2])
                if gap >= thick[0] and (hi - lo) * k >= min_ft:
                    c = (p[0] + q[0]) / 2
                    at = cy + ky * c if axis == "X" else cx + kx * c
                    ends = sorted((cx + kx * v) if axis == "X" else (cy + ky * v) for v in (lo, hi))
                    out.append((axis, round(at, 2), round(ends[0], 2), round(ends[1], 2), round(gap, 2)))
    return out


def joined(found):
    """One run per wall: candidates on the same line (SAME_FT) that overlap or touch, from any sheet."""
    out, lines = [], []
    for c in sorted(found):                                  # lines: candidates whose `at` lie within SAME_FT of the line's first
        if lines and lines[-1][0][0] == c[0] and c[1] - lines[-1][0][1] <= SAME_FT:
            lines[-1].append(c)
        else:
            lines.append([c])
    for line in lines:
        last = None
        for axis, at, lo, hi, th, page in sorted(line, key=lambda c: c[2]):
            if last and lo <= last["to_ft"] + END_FT:
                last["to_ft"], last["pages"] = max(last["to_ft"], hi), sorted(set(last["pages"]) | {page})
            else:
                last = {"axis": axis, "at_ft": at, "from_ft": lo, "to_ft": hi, "thick_ft": th, "pages": [page]}
                out.append(last)
    return out


def on(wall, p, tol):
    along, across = (p[0], p[1]) if wall["axis"] == "X" else (p[1], p[0])
    return abs(across - wall["at_ft"]) <= wall["thick_ft"] / 2 + tol and wall["from_ft"] - END_FT <= along <= wall["to_ft"] + END_FT


def main(sd):
    sd = os.path.abspath(sd)
    J = lambda rel: json.load(open(os.path.join(sd, rel))) if os.path.exists(os.path.join(sd, rel)) else None
    conf = (J("config.json") or {}).get("walls")
    if not conf:
        print("no walls in config.json: no wall is read")
        return
    sheets = {s["page"]: s["transform"] for s in J("skel/grids.json")["sheets"] if s.get("transform") and "X_ft" in s["transform"]}
    found = []
    for p in conf["pages"]:
        page = J(f"data/p{int(p):02d}.json")
        if page and int(p) in sheets:
            found += [c + (int(p),) for c in candidates(page, sheets[int(p)], conf.get("w_max", 0.45), conf.get("thick_ft", [0.5, 1.7]), conf.get("min_ft", 20))]
    runs, tol = joined(found), conf.get("tol_ft", 1.0)
    members = J("data/model_members.json") or []
    ends = [("joist " + o["id"], o["end"]) for o in (J("data/joists.json") or {}).get("off_support") or []]
    by = {m["name"]: m for m in members}
    for name, rec in (J("data/supports.json") or {}).items():
        m = by.get(name)
        if m and m["kind"] == "beam":
            ends += [(f"{name} end {e}", m["p0"] if e == "a" else m["p1"]) for e in "ab" if (rec.get(e) or {}).get("kind") == "free"]
    bottom = conf.get("bottom_ft", min((m["p0"][2] for m in members if m["kind"] == "column"), default=0.0))
    reach, walls, meshes, high = conf.get("reach_ft", 30.0), [], [], []
    for w in runs:
        near = [(n, p) for n, p in ends if on(w, p, tol)]
        held = [(n, p) for n, p in near if p[2] - bottom <= reach]
        if len(near) > len(held):
            high.append({"axis": w["axis"], "at_ft": w["at_ft"], "ends": len(near) - len(held), "heights_ft": sorted({round(p[2], 1) for n, p in near if p[2] - bottom > reach}),
                         "why": f"on a wall line of the foundation plan but more than {reach:g} ft above its bottom: the plan does not show the wall that high"})
        if not held:
            continue
        along = [p[0] if w["axis"] == "X" else p[1] for _, p in held]        # drawn only where it carries steel, DRAW_PAST_FT past the outer ends
        w.update(drawn_from_ft=round(max(w["from_ft"], min(along) - DRAW_PAST_FT), 2), drawn_to_ft=round(min(w["to_ft"], max(along) + DRAW_PAST_FT), 2),
                 bottom_ft=round(bottom, 2), top_ft=round(max(p[2] for _, p in held), 2),
                 bears={"joist ends": sum(1 for n, _ in held if n.startswith("joist ")), "member ends": sum(1 for n, _ in held if not n.startswith("joist "))})
        walls.append(w)
        mid, L = (w["drawn_from_ft"] + w["drawn_to_ft"]) / 2, max(w["drawn_to_ft"] - w["drawn_from_ft"], w["thick_ft"])
        centre = [mid, w["at_ft"], (w["bottom_ft"] + w["top_ft"]) / 2] if w["axis"] == "X" else [w["at_ft"], mid, (w["bottom_ft"] + w["top_ft"]) / 2]
        ax, uw = ([1.0, 0, 0], [0, 1.0, 0]) if w["axis"] == "X" else ([0, 1.0, 0], [-1.0, 0, 0])
        v, f = C.box(centre, ax, uw, [0, 0, 1.0], L * 12, w["thick_ft"] * 12, (w["top_ft"] - w["bottom_ft"]) * 12)
        meshes.append({"name": f"concrete wall {len(walls):02d} along {w['axis']} at {w['at_ft']:g} ft (symbol: height to the steel it carries, not in the estimate)",
                       "collection": "Concrete (display only)", "kind": "mesh", "layer": "foundations", "verts": [c for q in v for c in q], "faces": f})
    basis = (f"tools/walls.py: pairs of lines up to {conf.get('w_max', 0.45)} pt, {conf.get('thick_ft', [0.5, 1.7])} ft apart and at least {conf.get('min_ft', 20)} ft long on pages "
             f"{conf['pages']}; kept where a joist end on no model member or a free beam end lies on the run within {tol} ft; "
             "height from the lowest column foot to the highest such end: symbols for display, not in the estimate")
    json.dump({"basis": basis, "candidates": len(runs), "tol_ft": tol, "walls": walls, "above_reach": high}, open(os.path.join(sd, "data", "walls.json"), "w"), indent=1)
    json.dump(meshes, open(os.path.join(sd, "data", "wall_meshes.json"), "w"), separators=(",", ":"))
    n_j, n_m = (sum(w["bears"][k] for w in walls) for k in ("joist ends", "member ends"))
    print(f"{len(runs)} pairs of wall lines on pages {conf['pages']}; {len(walls)} carry steel ({sum(w['drawn_to_ft'] - w['drawn_from_ft'] for w in walls):.0f} ft drawn): "
          f"{n_j} joist ends and {n_m} beam ends bear on them; {len(runs) - len(walls)} pairs with no steel on them are not drawn"
          + (f"; {sum(h['ends'] for h in high)} ends on a wall line more than {reach:g} ft up are listed, not held" if high else ""))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1])
