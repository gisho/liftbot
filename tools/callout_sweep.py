"""Drawing -> model: every size designation printed on a plan (any text span, even inside a longer line) must have a model
member of that size within REACH pt, and every force tag left unplaced by tools/end_tags.py must have some member within
FAR pt (a tag beside no member is what a missed member looks like). Also every drawn stroke of the sheet's member width
(config "plans" unlabeled_w, else member_w, +-0.05 pt, at least MIN_FT long, midpoint inside plan_box and left of notes_x) must lie within
ON pt of a member, and every plan beam read on the sheet should carry an end tag at one end at least. Lists that would
be noise are replaced by a sheet note: most member-width strokes on no member (member_w is a hatch or hairline width
there), no beam on the sheet tagged (end_tags read none), no plans member_w (stroke check skipped).
Pages and levels from config.json "end_tags"; needs data/end_tags.json and end_tags_orphans.json (tools/end_tags.py).
Writes check/callout_sweep.json. usage: python3 tools/callout_sweep.py <set_dir>
"""
import json
import math
import os
import re
import sys

import end_tags as ET
import ledger

REACH, FAR, ON, MIN_FT = 60.0, 30.0, 3.0, 3.0
SHAPE = re.compile(r"^(2?L\d+(?:\.\d+)?X\d+(?:\.\d+)?X[\d./]+|W\d+X[\d.]+|HSS[\d.]+X[\d.]+(?:X[\d./]+)?|C\d+X[\d.]+|MC\d+X[\d.]+|WT\d+X[\d.]+)",
                   re.I)
norm = lambda s: re.sub(r"\s", "", s.upper().replace("Ø", "").replace("×", "X"))


def seg_dist(px, py, a, b):
    L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 or 1e-9
    t = max(0.0, min(1.0, ((px - a[0]) * (b[0] - a[0]) + (py - a[1]) * (b[1] - a[1])) / L2))
    return math.hypot(a[0] + t * (b[0] - a[0]) - px, a[1] + t * (b[1] - a[1]) - py)


def main(sd):
    conf = json.load(open(os.path.join(sd, "config.json")))
    cfg = conf.get("end_tags") or {"pages": {p: [v["level"]] for p, v in conf["plans"].items()}}   # no end force tags on this set
    views, split = ET.load_views(sd), cfg.get("view_split_y", {})
    M = json.load(open(os.path.join(sd, "data", "model_members.json")))
    J = lambda n, none: json.load(open(os.path.join(sd, "data", n))) if os.path.exists(os.path.join(sd, "data", n)) else none
    orphans, T = J("end_tags_orphans.json", []), J("end_tags.json", {})
    out = {}
    for p, levels in cfg["pages"].items():
        p = int(p)
        mine = [m for m in M if m.get("level") in levels or m.get("page") == p]
        cols = [m for m in M if m["kind"] == "column"]              # a size printed beside a column is that column's label
        # ponytail: this also hides a missing beam whose size equals a column within REACH; split by stud count if that bites
        unclaimed, far = [], []
        for text, box, _ in ET.spans(conf["pdf"], p):
            mt = SHAPE.match(norm(text))
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            if not mt or cx > cfg.get("notes_x", 1e9):
                continue
            v = ET.view_of(views, p, cx, cy, split)
            size = mt.group(1).upper()
            d = [seg_dist(cx, cy, ET.to_pt(v, *m["p0"][:2]), ET.to_pt(v, *m["p1"][:2])) for m in mine + cols if norm(m["size"] or "") == size]
            if not d or min(d) > REACH:
                unclaimed.append({"text": text, "pt": [round(cx), round(cy)], "nearest_same_size_pt": round(min(d)) if d else None})
        for o in (o for o in orphans if o["page"] == p):
            v = ET.view_of(views, p, *o["pt"], split)
            d = min((seg_dist(*o["pt"], ET.to_pt(v, *m["p0"][:2]), ET.to_pt(v, *m["p1"][:2])) for m in mine), default=1e9)
            if d > FAR:
                far.append(dict(o, nearest_pt=round(d)))
        pc, tested, strokes, notes = conf.get("plans", {}).get(str(p)) or {}, 0, [], []
        if "member_w" not in pc:
            notes.append("stroke check skipped: no plans member_w for this sheet")
        else:
            pb = pc.get("plan_box") or [-1e9, -1e9, 1e9, 1e9]
            proj = {id(v): [(ET.to_pt(v, *m["p0"][:2]), ET.to_pt(v, *m["p1"][:2])) for m in mine] for v in views[p]}
            for w, x0, y0, x1, y1 in json.load(open(os.path.join(sd, "data", f"p{p:02d}.json")))["segments"]:
                mx, my, ft = (x0 + x1) / 2, (y0 + y1) / 2, math.hypot(x1 - x0, y1 - y0) * pc["ft_per_pt"]
                if all(abs(w - mw) > 0.05 for mw in ledger.widths(pc.get("unlabeled_w", pc["member_w"]))) or ft < MIN_FT or mx > cfg.get("notes_x", 1e9) or \
                        not (pb[0] <= mx <= pb[2] and pb[1] <= my <= pb[3]):
                    continue
                tested += 1
                if all(seg_dist(mx, my, a, b) > ON for a, b in proj[id(ET.view_of(views, p, mx, my, split))]):
                    strokes.append([round(c, 1) for c in (x0, y0, x1, y1, ft)])
        beams = [m["name"] for m in mine if m["kind"] == "beam" and m.get("page") == p and m.get("level") in levels]
        untagged = [b for b in beams if not any(T.get(b, {}).get(e) for e in "ab")]
        print(f"p{p:02d}: {len(unclaimed)} callouts with no same-size member within {REACH:.0f} pt; "
              f"{len(far)} unplaced tags beside no member {[o['text'] for o in far][:6]}; "
              f"{len(strokes)} of {tested} {pc.get('unlabeled_w', pc.get('member_w'))} pt strokes on no member ({sum(s[4] for s in strokes):.0f} ft); "
              f"{len(untagged)} of {len(beams)} plan beams with no end tag")
        if tested and len(strokes) > tested / 2:
            notes.append(f"{len(strokes)} of {tested} strokes on no member: {pc['member_w']} pt is likely a hatch or hairline "
                         "width here (or the level is not modelled), stroke list not written; check plans member_w")
            strokes = []
        if beams and len(untagged) == len(beams):
            notes.append("no end tags read on this sheet (check end_tags regex), beam list not written")
            untagged = []
        out[p] = {"unclaimed_callouts": unclaimed, "tags_beside_no_member": far, "uncovered_strokes": strokes,
                  "untagged_beams": untagged, "notes": notes}
        for n in notes:
            print(" - " + n)
    os.makedirs(os.path.join(sd, "check"), exist_ok=True)
    json.dump(out, open(os.path.join(sd, "check", "callout_sweep.json"), "w"), indent=1)


if __name__ == "__main__":
    assert SHAPE.match(norm("W460x52 (12)")) and SHAPE.match(norm("HSS324ØX13")).group(1) == "HSS324X13" and SHAPE.match(norm("2L6X6X1/2"))
    main(os.path.abspath(sys.argv[1]))
