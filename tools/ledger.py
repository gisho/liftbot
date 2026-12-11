"""Callout ledger for framing plans, shared by every drawing set (generalised from the pilot ledgers).

Each member callout in the text layer is tied to the drawn member line it labels (parallel, within NEAR points),
and the line is extended at each end to the nearest perpendicular member or support line (within END_REACH) to give
the length support to support. Lines of the member stroke class with no callout are listed as unlabeled. Angled
callouts and members are left to the reader agents (flagged).

Reads <set>/config.json and <set>/data/pNN.json (tools/pdf_prep.py). Writes <set>/data/ledger_pNN.csv,
unlabeled_pNN.csv, orphan_tags_pNN.csv.
config: {"units": "imperial"|"metric", "plans": {"11": {"ft_per_pt": 0.1111, "member_w": 1.8 (or a list when the
         sheet draws members in two weights, e.g. [1.99, 0.99]), "level": "L2",
         "area": "A", "plan_box": [x0, y0, x1, y1] (required: the drawing area), "angled_column_labels": true (a sheet
         that prints each column's size at an angle beside it: those go to column_labels_pNN.csv, not to ledger rows),
         "unlabeled_w": [0.84] (the member_w widths whose lines without a callout are listed; default all of member_w.
         Leave out a light width that joists or dimension lines share: its lines still take callouts)}}}
usage: python3 tools/ledger.py <set_dir> [page ...]
"""
import csv
import json
import os
import re
import sys

SHAPE = re.compile(r"(W\d+X[\d.]+|HSS[\d./X]+|C\d+X[\d.]+|MC\d+X[\d.]+|WT\d+X[\d.]+|L\d+X[\dX/.]+)", re.I)
STUDS = re.compile(r"<(\d+)>|\((\d+)\)|\[(\d+)\]")                # some sets print stud counts in square brackets
CAMBER = re.compile(r"\(C=([^)]+)\)|\bc=(\S+)", re.I)
NEAR, END_REACH, GAP, W_TOL = 18.0, 20.0, 4.5, 0.05


def widths(member_w):
    """config member_w: one stroke width or a list of them (members drawn in two weights)."""
    return [float(w) for w in (member_w if isinstance(member_w, list) else [member_w])]


def axis_of(s):
    if abs(s[2] - s[4]) < 0.5:
        return "h"
    if abs(s[1] - s[3]) < 0.5:
        return "v"
    return None


def merge_dashes(segs, dash=12.0, gap=6.0):
    """Join collinear short pieces of one stroke (a dashed line) into one segment; long pieces are never joined."""
    groups, out = {}, []
    for s in segs:
        a = axis_of(s)
        fixed = s[2] if a == "h" else s[1]
        groups.setdefault((a, round(fixed * 2) / 2, s[0]), []).append(s)
    for (a, _, w), ss in groups.items():
        spans = sorted(((min(s[1], s[3]), max(s[1], s[3]), s) if a == "h" else (min(s[2], s[4]), max(s[2], s[4]), s)) for s in ss)
        run = None
        for lo, hi, s in spans:
            short = hi - lo <= dash
            if run and short and run[3] and lo - run[1] <= gap:
                run[1] = max(run[1], hi)
                run[4] += 1
                continue
            if run:
                out.append((a, run))
            run = [lo, hi, s, short, 1]
        if run:
            out.append((a, run))
    merged = []
    for a, (lo, hi, s, _, n) in out:
        seg = [s[0], lo, s[2], hi, s[4]] if a == "h" else [s[0], s[1], lo, s[3], hi]
        merged.append(seg + ["dashed" if n > 2 else ""])
    return merged


def callouts(lines):
    """Split a text line holding several shape words into one callout each, boxed by its share of the line."""
    out = []
    for ln in lines:
        t = ln["text"].strip()
        starts = [m.start() for m in SHAPE.finditer(t)]
        if not starts or starts[0] != 0:
            continue
        x0, y0, x1, y1 = ln["box"]
        horiz = abs(ln["dir"][0]) >= abs(ln["dir"][1])
        bounds = starts + [len(t)]
        for a, b in zip(bounds, bounds[1:]):
            f0, f1 = a / len(t), b / len(t)
            box = ([x0 + (x1 - x0) * f0, y0, x0 + (x1 - x0) * f1, y1] if horiz else
                   ([x0, y1 - (y1 - y0) * f1, x1, y1 - (y1 - y0) * f0] if ln["dir"][1] < 0 else [x0, y0 + (y1 - y0) * f0, x1, y0 + (y1 - y0) * f1]))
            out.append({"text": t[a:b].strip(), "box": box, "dir": ln["dir"]})
    return out


def tie_lines(cs, members):
    """Member line index per callout (None: no line): the nearest parallel line within NEAR that the callout sits along.
    A line that is the nearest for several callouts (a wall outline drawn in the member weight beside a row of labelled
    beams) gives each of them up to the shortest of its other lines that is nobody's nearest, when it has one: a line
    at least as long as the callout's text and well shorter than the shared line (a stub or an equal twin line is not it)."""
    cands, text_len = [], []
    span = lambda i: abs(members[i][3] - members[i][1]) + abs(members[i][4] - members[i][2])
    for c in cs:
        x0, y0, x1, y1 = c["box"]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        orient = "h" if abs(c["dir"][0]) >= 0.9 else "v" if abs(c["dir"][1]) >= 0.9 else None
        text_len.append(max(x1 - x0, y1 - y0))
        found = []
        for i, s in enumerate(members):
            if orient is None or axis_of(s) != orient:
                continue
            lo, hi, d, along = ((min(s[1], s[3]), max(s[1], s[3]), abs(s[2] - cy), cx) if orient == "h" else
                                (min(s[2], s[4]), max(s[2], s[4]), abs(s[1] - cx), cy))
            if d <= NEAR and lo - 3 <= along <= hi + 3:
                found.append((d, i))
        cands.append([i for _, i in sorted(found)])
    first = [c[0] for c in cands if c]
    ties, moved = [], set()
    for c, t_len in zip(cands, text_len):
        tie = c[0] if c else None
        if tie is not None and first.count(tie) > 1:
            free = [i for i in c[1:] if i not in first and i not in moved and t_len <= span(i) < 0.8 * span(c[0])]
            if free:
                tie = min(free, key=span)
                moved.add(tie)
        ties.append(tie)
    return ties


def plan_extent(members, pad=20.0):
    xs = sorted(v for s in members for v in (s[1], s[3]))
    ys = sorted(v for s in members for v in (s[2], s[4]))
    q = lambda v, f: v[int(f * (len(v) - 1))]
    return [q(xs, 0.02) - pad, q(ys, 0.02) - pad, q(xs, 0.98) + pad, q(ys, 0.98) + pad]


def ledger(set_dir, page, cfg):
    data = json.load(open(os.path.join(set_dir, "data", f"p{page:02d}.json")))
    k, mws = cfg["ft_per_pt"], widths(cfg["member_w"])
    axis = [s for s in data["segments"] if axis_of(s)]
    members = merge_dashes([s for s in axis if any(abs(s[0] - mw) <= W_TOL for mw in mws)])
    supports = merge_dashes([s for s in axis if s[0] >= min(min(mws), 1.2) - W_TOL])
    if not cfg.get("plan_box"):                           # an extent guessed from stroke clusters clips edge strips
        sys.exit(f"p{page:02d}: set plan_box (the drawing area, sheet pt) in config.json before building the ledger")
    box = cfg["plan_box"]
    inside = lambda x, y: box[0] <= x <= box[2] and box[1] <= y <= box[3]
    tags = [l for l in data["lines"] if re.fullmatch(r"<\d+>|\(\d+\)|\[\d+\]|\(C=[^)]+\)|c=\S+", l["text"].strip(), re.I)]
    rows, used, seg_of, taken, col_labels = [], set(), {}, set(), []
    cs = [c for c in callouts(data["lines"]) if inside((c["box"][0] + c["box"][2]) / 2, (c["box"][1] + c["box"][3]) / 2)]
    ties = tie_lines(cs, members)
    for c_i, c in enumerate(cs):
        x0, y0, x1, y1 = c["box"]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        dx, dy = abs(c["dir"][0]), abs(c["dir"][1])
        orient = "h" if dx >= 0.9 else "v" if dy >= 0.9 else None
        m = SHAPE.match(c["text"])
        rest = c["text"][m.end():]
        studs, camber = STUDS.search(rest), CAMBER.search(rest)
        row = {"page": page, "callout": c["text"], "size": m.group(1).upper(), "studs": "", "camber": "",
               "orient": orient or "angled", "x_pt": round(cx, 1), "y_pt": round(cy, 1), "drawn_ft": "", "length_ft": "",
               "ends": "", "line_pt": "", "flag": "", "level": cfg.get("level", ""), "area": cfg.get("area", "")}
        if not (studs and camber) and orient:              # a stud count / camber printed on its own line beside it
            for t_i, t in enumerate(tags):
                if t_i in taken:
                    continue
                tx0, ty0, tx1, ty1 = t["box"]
                tcx, tcy = (tx0 + tx1) / 2, (ty0 + ty1) / 2
                close = (abs(tcy - cy) <= 16 and tx0 <= x1 + 12 and tx1 >= x0 - 12) if orient == "h" else \
                        (abs(tcx - cx) <= 16 and ty0 <= y1 + 12 and ty1 >= y0 - 12)
                if close:
                    ts, tc = STUDS.search(t["text"]), CAMBER.search(t["text"])
                    if (ts and not studs) or (tc and not camber):
                        taken.add(t_i)
                        studs, camber = studs or ts, camber or tc
        row["studs"] = next((g for g in studs.groups() if g), "") if studs else ""
        row["camber"] = next((g for g in camber.groups() if g), "") if camber else ""
        if not orient and cfg.get("angled_column_labels"):
            col_labels.append([page, row["size"], row["x_pt"], row["y_pt"]])
            continue
        if not orient:
            row["flag"] = "angled callout: left to the readers"
            rows.append(row)
            continue
        best = ties[c_i]
        if best is None:
            row["flag"] = "no member line found near callout"
            rows.append(row)
            continue
        used.add(best)
        s = members[best]
        flags = [f"shares one member line with callout at {seg_of[best]}"] if best in seg_of else []
        seg_of[best] = f"{cx:.1f},{cy:.1f}"
        if s[5]:
            flags.append("dashed line (below / hidden / by others: check the legend)")
        a, b, fixed = ((min(s[1], s[3]), max(s[1], s[3]), s[2]) if orient == "h" else (min(s[2], s[4]), max(s[2], s[4]), s[1]))
        ends = []
        for end, sign in ((a, -1), (b, 1)):
            cands = []
            for t in supports:
                if axis_of(t) == orient:
                    continue
                pos, lo, hi = ((t[1], min(t[2], t[4]), max(t[2], t[4])) if orient == "h" else (t[2], min(t[1], t[3]), max(t[1], t[3])))
                gap = (pos - end) * sign
                if -1.0 <= gap <= END_REACH and lo - 3 <= fixed <= hi + 3:
                    cands.append((gap, pos))
            if cands:
                ends.append(min(cands)[1])
            else:
                ends.append(end + sign * GAP)
                flags.append("end support not found")
        row.update(drawn_ft=round((b - a) * k, 2), length_ft=round(abs(ends[1] - ends[0]) * k, 2),
                   ends=f"{ends[0]:.1f}..{ends[1]:.1f}", line_pt=round(fixed, 1), flag="; ".join(sorted(set(flags))))
        rows.append(row)
    uws = widths(cfg.get("unlabeled_w", cfg["member_w"]))
    unlabeled = [s for i, s in enumerate(members) if i not in used and inside((s[1] + s[3]) / 2, (s[2] + s[4]) / 2)
                 and (abs(s[1] - s[3]) + abs(s[2] - s[4])) * k > 3.0 and any(abs(s[0] - w) <= W_TOL for w in uws)]
    out = os.path.join(set_dir, "data")
    with open(os.path.join(out, f"ledger_p{page:02d}.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["page"])
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(out, f"unlabeled_p{page:02d}.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["page", "stroke_pt", "x0", "y0", "x1", "y1", "style", "drawn_ft"])
        for s in unlabeled:
            w.writerow([page] + s + [round((abs(s[1] - s[3]) + abs(s[2] - s[4])) * k, 2)])
    with open(os.path.join(out, f"orphan_tags_p{page:02d}.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["page", "text", "x_pt", "y_pt"])
        for t_i, t in enumerate(tags):
            if t_i not in taken and inside((t["box"][0] + t["box"][2]) / 2, (t["box"][1] + t["box"][3]) / 2):
                w.writerow([page, t["text"].strip(), round((t["box"][0] + t["box"][2]) / 2, 1), round((t["box"][1] + t["box"][3]) / 2, 1)])
    if col_labels:
        with open(os.path.join(out, f"column_labels_p{page:02d}.csv"), "w", newline="") as f:
            csv.writer(f).writerows([["page", "size", "x_pt", "y_pt"]] + col_labels)
    tied = sum(1 for r in rows if r["length_ft"] != "")
    print(f"p{page:02d} {cfg.get('level', '')} {cfg.get('area', '')}: {len(rows)} callouts, {tied} tied to a line "
          f"({100 * tied / max(1, len(rows)):.0f}%), {sum('end support' in r['flag'] for r in rows)} open ends, "
          f"{sum(r['orient'] == 'angled' for r in rows)} angled, {len(col_labels)} column labels, {len(unlabeled)} unlabeled lines")
    return rows


if __name__ == "__main__":
    sd = sys.argv[1]
    conf = json.load(open(os.path.join(sd, "config.json")))
    for p in (sys.argv[2:] or sorted(conf["plans"], key=int)):
        ledger(sd, int(p), conf["plans"][str(int(p))])
