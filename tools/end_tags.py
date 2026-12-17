"""End force tags printed beside member ends on the plans, tied to model member ends. Shared by every drawing set.

Tags are read as PDF text spans (a tag can sit inside a callout line, e.g. "100 W410x39 (11)"), in the displayed page.
A tag belongs to the nearest end of a member of the sheet's levels whose line it sits beside: text parallel to the member,
at most PERP pt off its line, from OUT pt past the end to IN pt inside it. With "boxed", a bare number counts only inside a
drawn box (stud counts and dimensions are not boxed). Two sheets printing one end: equal values are one tag, different
values keep the larger, flagged. Members are projected through every view transform of the sheet (skel/grids.json:
affine {X_ft: [a, b, c], Y_ft: [d, e, f]} or the offset form {ox, oy, kx, ky}).
config.json "end_tags": {"pages": {"12": ["L2"], ...}, "regex": "^(V|P|H|M|TF|T)(\\d+)$" or "^()(\\d{2,4})$",
  "default_kind": "V", "boxed": false, "notes_x": 2580, "view_split_y": {"13": 1056}}
Writes data/end_tags.json {member: {"a": {"V": 95, ...}}} and data/end_tags_orphans.json.
usage: python3 tools/end_tags.py <set_dir>
"""
import collections
import json
import math
import os
import re
import sys

import fitz

PERP, OUT, IN = 26.0, 6.0, 90.0


def load_views(sd):
    out = collections.defaultdict(list)
    for s in json.load(open(os.path.join(sd, "skel", "grids.json")))["sheets"]:
        t = (s or {}).get("transform") or {}
        if "X_ft" in t and "Y_ft" in t:                 # the fixed form tools/assemble.py reads
            ax, ay = t["X_ft"], t["Y_ft"]
        elif "affine" in t:
            ax, ay = t["affine"]["X_ft"], t["affine"]["Y_ft"]
        elif "ox" in t:
            ax, ay = [1 / t["kx"], 0.0, -t["ox"] / t["kx"]], [0.0, -1 / t["ky"], t["oy"] / t["ky"]]
        else:
            continue
        out[s["page"]].append({"view": s.get("view"), "box": s.get("sheet_box_pt"), "ax": ax, "ay": ay})
    return out


def to_pt(v, X, Y):
    (a, b, c), (d, e, f) = v["ax"], v["ay"]
    det = a * e - b * d
    return ((X - c) * e - b * (Y - f)) / det, (a * (Y - f) - d * (X - c)) / det


def view_of(views, page, x, y, split):
    vs = views[page]
    if len(vs) == 1:
        return vs[0]
    inside = [v for v in vs if v["box"] and v["box"][0] <= x <= v["box"][2] and v["box"][1] <= y <= v["box"][3]]
    if inside:
        return inside[0]
    if str(page) in split:
        return vs[0] if y < split[str(page)] else vs[1]
    return vs[0]


def boxed(segs, box, pad=7.0):
    """A drawn rectangle around the text: horizontal strokes just above and below it that span its centre."""
    x0, y0, x1, y1 = box
    cx = (x0 + x1) / 2
    above = below = False
    for w, a, b, c, d in segs:
        if abs(b - d) > 0.5 or not (min(a, c) - 1 <= cx <= max(a, c) + 1) or abs(c - a) > 80:
            continue
        above |= y0 - pad <= b <= y0 + 1.5
        below |= y1 - 1.5 <= b <= y1 + pad
    return above and below


def spans(pdf, page):
    pg = fitz.open(pdf)[page - 1]
    M, o = pg.rotation_matrix, fitz.Point(0, 0) * pg.rotation_matrix
    for b in pg.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            d = fitz.Point(ln["dir"]) * M - o
            for sp in ln["spans"]:
                for m in re.finditer(r"\S+", sp["text"]):      # a span can hold "100 W410x39": split on spaces
                    r = (fitz.Rect(sp["bbox"]) * M).normalize()
                    n = max(1, len(sp["text"]))
                    f0, f1 = m.start() / n, m.end() / n
                    if abs(d.x) >= abs(d.y):
                        x0, x1 = (r.x0 + (r.x1 - r.x0) * f0, r.x0 + (r.x1 - r.x0) * f1) if d.x > 0 else \
                                 (r.x1 - (r.x1 - r.x0) * f1, r.x1 - (r.x1 - r.x0) * f0)
                        yield m.group(0), [x0, r.y0, x1, r.y1], (d.x, d.y)
                    else:
                        y0, y1 = (r.y0 + (r.y1 - r.y0) * f0, r.y0 + (r.y1 - r.y0) * f1) if d.y > 0 else \
                                 (r.y1 - (r.y1 - r.y0) * f1, r.y1 - (r.y1 - r.y0) * f0)
                        yield m.group(0), [r.x0, y0, r.x1, y1], (d.x, d.y)


def main(sd):
    conf = json.load(open(os.path.join(sd, "config.json")))
    cfg = conf.get("end_tags")
    if not cfg:                                               # a set that prints no force tags: nothing to read, the later steps go on
        json.dump({}, open(os.path.join(sd, "data", "end_tags.json"), "w"), indent=0)
        json.dump([], open(os.path.join(sd, "data", "end_tags_orphans.json"), "w"), indent=0)
        print("no end_tags in config.json: no force tags read")
        return
    tag = re.compile(cfg["regex"])
    views = load_views(sd)
    split = cfg.get("view_split_y", {})
    M = json.load(open(os.path.join(sd, "data", "model_members.json")))
    tags, orphans, conflicts = collections.defaultdict(lambda: collections.defaultdict(dict)), [], 0
    for p, levels in cfg["pages"].items():
        p = int(p)
        segs = [s for s in json.load(open(os.path.join(sd, "data", f"p{p:02d}.json")))["segments"] if abs(s[2] - s[4]) < 0.5]
        mine = [m for m in M if m.get("level") in levels and m["kind"] in ("beam", "brace")]
        for text, box, (dx, dy) in spans(conf["pdf"], p):
            t = tag.match(text)
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            if not t or cx > cfg.get("notes_x", 1e9):
                continue
            if cfg.get("boxed") and not boxed([s for s in segs if abs(s[2] - cy) < 15], box):
                continue
            v = view_of(views, p, cx, cy, split)
            best = None
            for m in mine:
                a, b = to_pt(v, *m["p0"][:2]), to_pt(v, *m["p1"][:2])
                L = math.dist(a, b)
                if L < 1:
                    continue
                ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
                if abs(ux * dx + uy * dy) < 0.9:
                    continue
                s = (cx - a[0]) * ux + (cy - a[1]) * uy
                d = abs((cx - a[0]) * uy - (cy - a[1]) * ux)
                if d > PERP:
                    continue
                for end, along in (("a", s), ("b", L - s)):
                    if -OUT <= along <= min(IN, L / 2):
                        score = math.hypot(max(along, 0) * 0.5, d)
                        if best is None or score < best[0]:
                            best = (score, m["name"], end)
            if not best:
                orphans.append({"page": p, "text": text, "pt": [round(cx, 1), round(cy, 1)]})
                continue
            kind, val = t.group(1) or cfg.get("default_kind", "V"), int(t.group(2))
            have = tags[best[1]][best[2]].get(kind)
            if have is not None and have != val:
                conflicts += 1
                tags[best[1]][best[2]][f"{kind}_conflict"] = sorted({have, val})
            tags[best[1]][best[2]][kind] = max(val, have or 0)
    json.dump(tags, open(os.path.join(sd, "data", "end_tags.json"), "w"), indent=0)
    json.dump(orphans, open(os.path.join(sd, "data", "end_tags_orphans.json"), "w"), indent=0)
    beams = [m for m in M if m["kind"] == "beam" and m.get("page") and m.get("level") in {l for ls in cfg["pages"].values() for l in ls}]
    with_v = sum(1 for m in beams for e in "ab" if "V" in tags.get(m["name"], {}).get(e, {}))
    print(f"{sum(len(v) for v in tags.values())} member ends carry tags; {with_v} of {2 * len(beams)} plan beam ends have a V; "
          f"{conflicts} ends with two values; {len(orphans)} tags not placed "
          f"{dict(collections.Counter(o['page'] for o in orphans))}")


if __name__ == "__main__":
    assert boxed([[0.5, 0, 9, 20, 9], [0.5, 0, 21, 20, 21]], [5, 10, 15, 20]) and not boxed([[0.5, 0, 9, 20, 9]], [5, 10, 15, 20])
    main(os.path.abspath(sys.argv[1]))
