"""Column web direction read from the plan symbols (an I drawn at each column): the flanges are a pair of parallel strokes
about bf long, symmetric about the column centre at about +/- d/2; the web runs between them. Shared by every set.

For each W column (by plan position), the configured pages are tried in order; each page projects the column through
its view transforms (skel/grids.json, via tools/end_tags.py) and looks at strokes of the symbol width within reach.
The sheet direction of the web is turned into the building frame by the transform. Writes data/column_webs.json
{column name: {"web": "x"|"y", "angle_deg": building angle of the web line, "page": n, "skew": bool} or null}.
config.json "column_symbols": {"pages": [11, 12, ...], "stroke": 1.8, "tol": 0.06, "mode": "strokes" (flange strokes) | "outline" (I drawn as an outline)}
usage: python3 tools/column_webs.py <set_dir>
"""
import json
import math
import os
import sys

import build3d
import end_tags as ET


def read_symbol(segs, x, y, d_pt, bf_pt, tol_len=0.45, tol_off=0.4):
    """Sheet direction (unit) of the web line, or None: a flange pair is two parallel strokes of length ~bf, centred on
    the column across the web at +/- d/2 (relative tolerances)."""
    best = None
    near = [s for s in segs if max(abs((s[1] + s[3]) / 2 - x), abs((s[2] + s[4]) / 2 - y)) < d_pt]
    for i, a in enumerate(near):
        La = math.hypot(a[3] - a[1], a[4] - a[2])
        if abs(La - bf_pt) > tol_len * bf_pt:
            continue
        ua = ((a[3] - a[1]) / La, (a[4] - a[2]) / La)
        na = (-ua[1], ua[0])
        oa = ((a[1] + a[3]) / 2 - x) * na[0] + ((a[2] + a[4]) / 2 - y) * na[1]
        for b in near[i + 1:]:
            Lb = math.hypot(b[3] - b[1], b[4] - b[2])
            if abs(Lb - bf_pt) > tol_len * bf_pt or abs(ua[0] * (b[3] - b[1]) / Lb + ua[1] * (b[4] - b[2]) / Lb) < 0.98:
                continue
            ob = ((b[1] + b[3]) / 2 - x) * na[0] + ((b[2] + b[4]) / 2 - y) * na[1]
            if oa * ob >= 0 or abs(abs(oa - ob) - d_pt) > tol_off * d_pt or abs(oa + ob) > 0.3 * d_pt:
                continue
            score = abs(abs(oa - ob) - d_pt) + abs(oa + ob)
            if best is None or score < best[0]:
                best = (score, na)
    return best[1] if best else None


def read_outline(segs, x, y, d_pt, bf_pt):
    """Web direction of an I drawn as an outline of short strokes: the centre line across the web cuts only the two web
    edges (a span of tw); the centre line along the web cuts both flanges (a span of about d). Strokes longer than the
    symbol (grid and beam lines) and those outside half the symbol's size are ignored."""
    half = 0.55 * max(d_pt, bf_pt)
    near = [s for s in segs if math.hypot(s[3] - s[1], s[4] - s[2]) < 1.2 * max(d_pt, bf_pt)
            and max(abs((s[1] + s[3]) / 2 - x), abs((s[2] + s[4]) / 2 - y)) < half + 1]
    def span(horizontal):
        hits = []
        for _, x0, y0, x1, y1 in near:
            a0, a1, b0, b1 = (y0, y1, x0, x1) if horizontal else (x0, x1, y0, y1)
            c = y if horizontal else x
            if (a0 - c) * (a1 - c) <= 0 and abs(a1 - a0) > 1e-6:
                t = b0 + (b1 - b0) * (c - a0) / (a1 - a0)
                if abs(t - (x if horizontal else y)) <= half:
                    hits.append(t)
        return max(hits) - min(hits) if len(hits) >= 2 else 0.0
    h, v = span(True), span(False)
    if max(h, v) < 0.5 * min(d_pt, bf_pt) or abs(h - v) < 0.3 * min(d_pt, bf_pt):
        return None
    return (0.0, 1.0) if v > h else (1.0, 0.0)          # the wide span runs along the web


def main(sd):
    conf = json.load(open(os.path.join(sd, "config.json")))
    cfg = conf.get("column_symbols")
    if not cfg:
        print("no column_symbols in config.json: web directions stay as the column reading gives them")
        return
    views = ET.load_views(sd)
    shapes = build3d.load_shapes()
    plan_path = os.path.join(sd, "data", "conn_plan.json")
    sections = json.load(open(plan_path)).get("sections", {}) if os.path.exists(plan_path) else {}
    M = json.load(open(os.path.join(sd, "data", "model_members.json")))
    pages = {p: [s for s in json.load(open(os.path.join(sd, "data", f"p{p:02d}.json")))["segments"]
                 if abs(s[0] - cfg["stroke"]) <= cfg.get("tol", 0.06)] for p in cfg["pages"]}
    out, found, skew = {}, 0, 0
    for c in M:
        if c["kind"] != "column" or not (c["size"] or "").startswith("W"):
            continue
        s = shapes.get(sections.get(c["size"], c["size"]))
        if not s:
            out[c["name"]] = None
            continue
        res = None
        for p in cfg["pages"]:
            for v in views[p]:
                x, y = ET.to_pt(v, *c["p0"][:2])
                k = 1 / math.hypot(v["ax"][0], v["ax"][1]) / 12          # sheet pt per inch
                w = (read_outline if cfg.get("mode") == "outline" else read_symbol)(pages[p], x, y, s["d"] * k, s["bf"] * k)
                if w:
                    bx, by = v["ax"][0] * w[0] + v["ax"][1] * w[1], v["ay"][0] * w[0] + v["ay"][1] * w[1]
                    ang = math.degrees(math.atan2(by, bx)) % 180
                    res = {"web": "x" if min(ang, 180 - ang) < 45 else "y", "angle_deg": round(ang, 1), "page": p,
                           "skew": min(ang % 90, 90 - ang % 90) > 3}
                    break
            if res:
                break
        out[c["name"]] = res
        found += bool(res)
        skew += bool(res and res["skew"])
    json.dump(out, open(os.path.join(sd, "data", "column_webs.json"), "w"), indent=0)
    from collections import Counter
    print(f"W columns {len(out)}: web read for {found} ({skew} skewed), not read {len(out) - found}; "
          f"{dict(Counter(r['web'] for r in out.values() if r))}")


if __name__ == "__main__":
    # an I at (100, 100): flanges horizontal at y +/- 5 (bf 8), web vertical -> web line along sheet y
    segs = [[1.8, 96, 95, 104, 95], [1.8, 96, 105, 104, 105], [1.8, 100, 95, 100, 105]]
    w = read_symbol(segs, 100, 100, 10, 8)
    assert w and abs(abs(w[1]) - 1) < 1e-9, w
    i_outline = [[0.48, 95, 94, 105, 94], [0.48, 95, 106, 105, 106], [0.48, 95, 96, 99, 96], [0.48, 101, 96, 105, 96],
                 [0.48, 95, 104, 99, 104], [0.48, 101, 104, 105, 104], [0.48, 99, 96, 99, 104], [0.48, 101, 96, 101, 104],
                 [0.48, 95, 94, 95, 96], [0.48, 105, 94, 105, 96], [0.48, 95, 104, 95, 106], [0.48, 105, 104, 105, 106]]
    assert read_outline(i_outline, 100, 100, 12, 10) == (0.0, 1.0)        # web vertical: along sheet y
    main(os.path.abspath(sys.argv[1]))
