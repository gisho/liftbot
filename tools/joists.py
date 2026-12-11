"""Joists and joist girders of a set, counted by designation and drawn length for tools/estimate.py (the joist supplier
prices them: counted, not weighed). Shared by every drawing set; each joist is counted once.

Sources (config.json "joists"):
  "lines": [{"pages": [..], "views": ["LR"] (optional view labels of skel/grids.json), "w": [0.24] (stroke widths,
            +-0.05 pt), "ticks": true (the line carries two or more tick marks: panel points drawn on the joist),
            "axis": "h" | "v" (optional), "min_pt": 30 (set it above the sheet's grid-line dash: a dash that crosses two
            ticks reads as a short joist), "max_ft": 120 (a longer line is a wall, joint or zone line, listed, not
            counted), "skip_ledger": true (a line a frozen ledger row sits on is a beam)}]
            drawn joist lines, one piece per bay; the short end pieces that touch a piece are part of it.
  "readers": true (default) rows of the frozen ledgers that the region readers removed with a joist designation in their
            reason (verify/pNN_*.json). Strokes of one joist (rows that overlap on one line) are one joist; a removed row
            that says "joist" with no designation, or a stroke under MIN_FT, is listed, not counted.
  "girders": {"label": "^(RG\\d+)", "w": [0.84]} joist girders, only when this key is set (a set whose joist girders are
            ledger rows already has them in the model): one per label (default: the standard designation, e.g.
            44G8N8.5K), tied to the nearest line of those widths; counted once across sheets by position.
  "label": regex of joist designations (default: K, KCS, LH, DLH series, nnCJn composite joists and J-n marks).
Designation: a label printed on the line; else the nearest label within the joist's span that carries a typical note
("TYP" in its text or in a text line beside it); else the nearest label within the span, flagged as assumed; else the
nearest label of the view, flagged. The count and length do not depend on it; where a mark stands for a zone with no
typical note printed, the split by designation is an assumption and the flag says so. A reader row keeps the designation
its reader gave.
Ownership and level: the view of skel/grids.json that holds the midpoint and owns it (owned_region_ft); the level
skel/levels.json sheet_levels gives that view. skel/joists.json (the skeleton workflow's joist schedule reader, optional)
adds depth_in, lb_ft and seat to a row whose designation it lists.
Writes data/joists.json {"basis", "joists": [{id, designation, kind, drawn_ft, page, level, X_ft, Y_ft, axis, source,
flag}], "not_counted": [{id, page, why}]}. usage: python3 tools/joists.py <set_dir> [out.json]
"""
import collections
import csv
import glob
import json
import os
import re
import sys

LABEL = r"^(\d+CJ\d+[A-Z]?|J-?\d+[A-Z]?|\d+(?:KCS|K|DLH|LH)\d+[A-Z]?)\b"
GIRDER = r"^(\d+G\d+N[\d.]+K?)\b"
W_TOL, ON_PT, TICK, END_PT, MIN_FT, MAX_FT, TYP_PT = 0.05, 8.0, (2.0, 9.5), 30.0, 5.0, 120.0, 45.0


def spell(name):
    """One spelling per mark: J9 and J-9 are the same joist."""
    return re.sub(r"^J-?", "J-", name.upper())


def owns(v, X, Y, pad=0.05):
    r = v.get("owned_region_ft")
    if not r:
        return True
    ok = lambda lh, a: lh is None or ((lh[0] is None or a >= lh[0] - pad) and (lh[1] is None or a < lh[1] + pad))
    return ok(r.get("X"), X) and ok(r.get("Y"), Y)


class Set:
    def __init__(self, sd):
        self.sd = sd
        J = lambda n: json.load(open(os.path.join(sd, n)))
        self.conf = J("config.json")
        self.jc = self.conf.get("joists") or {}
        self.views = collections.defaultdict(list)
        for s in J("skel/grids.json")["sheets"]:
            if (s.get("transform") or {}).get("X_ft"):
                self.views[s["page"]].append(s)
        self.sheet_level = {(s["page"], str(s.get("view") or "")): s["level"] for s in J("skel/levels.json").get("sheet_levels", [])}
        self.label = re.compile(self.jc.get("label") or LABEL, re.I)
        self.girder = re.compile((self.jc.get("girders") or {}).get("label") or GIRDER, re.I)

    def page(self, p):
        return json.load(open(os.path.join(self.sd, "data", f"p{p:02d}.json")))

    def view_at(self, p, x, y):
        vs = self.views[p]
        return next((v for v in vs if len(vs) == 1 or (v.get("sheet_box_pt") and v["sheet_box_pt"][0] <= x <= v["sheet_box_pt"][2]
                                                       and v["sheet_box_pt"][1] <= y <= v["sheet_box_pt"][3])), None)

    def ft(self, v, x, y):
        tx, ty = v["transform"]["X_ft"], v["transform"]["Y_ft"]
        return tx[0] * x + tx[1] * y + tx[2], ty[0] * x + ty[1] * y + ty[2]

    def level(self, p, v):
        plan = self.conf["plans"].get(str(p)) or {}
        return self.sheet_level.get((p, str(v.get("view") or ""))) or self.sheet_level.get((p, "A")) or plan.get("level")

    def labels(self, p, data):
        """(joist labels, girder labels) of a page: (name, x, y, horizontal text, typical note beside it)."""
        js, gs = [], []
        mid = lambda b: ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
        typ = [mid(l["box"]) for l in data["lines"] if re.search(r"\bTYP", l["text"], re.I)]
        for l in data["lines"]:
            t, (x, y) = l["text"].strip(), mid(l["box"])
            g, j = self.girder.match(t), self.label.match(t)
            if g:
                gs.append((g.group(1).upper(), x, y, abs(l.get("dir", [1, 0])[0]) >= 0.9))
            elif j:
                js.append((spell(j.group(1)), x, y, abs(l.get("dir", [1, 0])[0]) >= 0.9, any(abs(tx - x) <= TYP_PT and abs(ty - y) <= TYP_PT for tx, ty in typ)))
        return js, gs

    def ledger_lines(self, p):
        path = os.path.join(self.sd, "data", f"frozen_p{p:02d}.csv")
        return [(r["orient"], float(r["line_pt"])) for r in csv.DictReader(open(path)) if r["line_pt"]] if os.path.exists(path) else []


def drawn_lines(data, spec):
    """Joist pieces of one line spec on a page: (axis, fixed coordinate, lo, hi) in sheet pt."""
    ws, out = spec["w"], []
    segs = [s for s in data["segments"] if any(abs(s[0] - w) <= W_TOL for w in ws)]
    for axis in ([spec["axis"]] if spec.get("axis") else ["h", "v"]):
        a0, a1, f0 = (1, 3, 2) if axis == "h" else (2, 4, 1)
        lines, short, ticks = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
        for s in segs:
            along, across = abs(s[a1] - s[a0]), abs(s[f0 + 2] - s[f0])
            if across < 0.3 and along >= 2:
                (lines if along >= spec.get("min_pt", END_PT) else short)[round(s[f0] * 2) / 2].append((min(s[a0], s[a1]), max(s[a0], s[a1])))
            elif along < 0.3 and TICK[0] <= across <= TICK[1]:
                ticks[round(s[a0])].append((min(s[f0], s[f0 + 2]), max(s[f0], s[f0 + 2])))
        for f, runs in lines.items():
            taken = []
            for lo, hi in sorted(runs, key=lambda r: r[0] - r[1]):                 # longest first: a piece inside one already taken is its dash
                if spec.get("ticks") and sum(1 for x in range(int(lo), int(hi) + 1) for t0, t1 in ticks.get(x, []) if t0 - 0.6 <= f <= t1 + 0.6) < 2:
                    continue
                if any(min(hi, b) - max(lo, a) > 0.5 * (hi - lo) for a, b in taken):
                    continue
                if spec.get("ticks"):
                    for a, b in short.get(f, []):                                  # the short end pieces that touch the main piece
                        if abs(b - lo) < 0.6:
                            lo = a
                        elif abs(a - hi) < 0.6:
                            hi = b
                taken.append((lo, hi))
            out += [(axis, f, lo, hi) for lo, hi in taken]
    return out


def designation(labels, axis, f, lo, hi):
    """(name, flag) for a joist line from the labels of its view: on the line, else typical within its span, else nearest."""
    assumed = "mark assumed from the nearest label in this bay (no typical note printed)"
    along, across = (lambda L: L[1], lambda L: L[2]) if axis == "h" else (lambda L: L[2], lambda L: L[1])
    span = [L for L in labels if lo - 2 <= along(L) <= hi + 2]
    on = [L for L in span if abs(across(L) - f) <= ON_PT and L[3] == (axis == "h")]
    if on:
        return min(on, key=lambda L: abs(across(L) - f))[0], None
    typical = [L for L in span if L[4]]
    if typical or span:
        return min(typical or span, key=lambda L: abs(across(L) - f))[0], None if typical else assumed
    if labels:
        mid = (lo + hi) / 2
        return min(labels, key=lambda L: abs(across(L) - f) + abs(along(L) - mid))[0], "designation from the nearest label outside this bay"
    return "JOIST (no label)", "no joist label in this view"


def from_lines(S):
    out, skipped = [], []
    for spec in S.jc.get("lines") or []:
        for p in spec["pages"]:
            data, k = S.page(p), S.conf["plans"][str(p)]["ft_per_pt"]
            labels = S.labels(p, data)[0]
            ledger = S.ledger_lines(p) if spec.get("skip_ledger") else []
            n = 0
            for axis, f, lo, hi in drawn_lines(data, spec):
                mid = (lo + hi) / 2
                x, y = (mid, f) if axis == "h" else (f, mid)
                v = S.view_at(p, x, y)
                if not v or (spec.get("views") and str(v.get("view") or "") not in spec["views"]):
                    continue
                X, Y = S.ft(v, x, y)
                if not owns(v, X, Y) or any(o == axis and abs(lp - f) < 0.8 for o, lp in ledger):
                    continue
                if (hi - lo) * k > spec.get("max_ft", MAX_FT):
                    skipped.append({"id": f"line p{p} {axis} at {f:.1f} pt", "page": p, "why": f"a line of {(hi - lo) * k:.0f} ft: over max_ft, not a joist"})
                    continue
                mine = [L for L in labels if S.view_at(p, L[1], L[2]) is v and owns(v, *S.ft(v, L[1], L[2]), pad=3.0)]
                name, flag = designation(mine, axis, f, lo, hi)
                out.append({"id": f"J{p}-{n:04d}", "designation": name, "kind": "joist", "drawn_ft": round((hi - lo) * k, 2), "page": p,
                            "level": S.level(p, v), "X_ft": round(X, 1), "Y_ft": round(Y, 1), "axis": axis, "source": "lines",
                            "_line": (axis, f, lo, hi), **({"flag": flag} if flag else {})})
                n += 1
    return out, skipped


def from_readers(S, have):
    """Frozen rows the region readers removed as joists. (rows, not counted)."""
    out, skipped = [], []
    for p in sorted(map(int, S.conf.get("plans") or {})):
        got = []                                                                   # this page's reader joists: [axis, fixed, lo, hi, row]
        fz = os.path.join(S.sd, "data", f"frozen_p{p:02d}.csv")
        if not os.path.exists(fz):
            continue
        rows = {r["id"]: r for r in csv.DictReader(open(fz))}
        unl = {u["id"]: u for u in json.load(open(os.path.join(S.sd, "data", f"frozen_unlabeled_p{p:02d}.json")))}
        k = S.conf["plans"][str(p)]["ft_per_pt"]
        for f in sorted(glob.glob(os.path.join(S.sd, "verify", f"p{p:02d}_*.json"))):
            for a in json.load(open(f))["answers"]:
                if a["verdict"] != "remove" or not re.search(r"\bjoists?\b", a.get("reason", ""), re.I):
                    continue
                m = re.search(S.label.pattern.lstrip("^"), a["reason"], re.I) or re.search(S.label.pattern.lstrip("^"), (rows.get(a["id"]) or {}).get("callout", ""), re.I)
                r, u = rows.get(a["id"]), unl.get(a["id"])
                if u:
                    e = [float(u[c]) for c in ("x0", "y0", "x1", "y1")]
                elif r and r["line_pt"] and r["ends"]:
                    lo, hi = map(float, r["ends"].split(".."))
                    e = [lo, float(r["line_pt"]), hi, float(r["line_pt"])] if r["orient"] == "h" else [float(r["line_pt"]), lo, float(r["line_pt"]), hi]
                else:
                    e = None
                if not m or not e:
                    skipped.append({"id": a["id"], "page": p, "why": ("no designation in the reader's reason" if not m else "no line for this row") + ": " + a["reason"][:120]})
                    continue
                axis = "h" if abs(e[1] - e[3]) < 0.5 else "v"
                fx, lo, hi = (e[1], *sorted((e[0], e[2]))) if axis == "h" else (e[0], *sorted((e[1], e[3])))
                if any(q == p and ax == axis and abs(ff - fx) < 1.0 and min(hi, b) - max(lo, a_) > 0.5 * min(hi - lo, b - a_) for q, (ax, ff, a_, b) in have):
                    continue                                                       # the line source already has this joist
                same = next((g for g in got if g[0] == axis and abs(g[1] - fx) < 1.0 and min(hi, g[3]) - max(lo, g[2]) > 0.5), None)
                if same:                                                           # another stroke of a joist already read on this line
                    same[2], same[3] = min(same[2], lo), max(same[3], hi)
                    same[4]["id"] += "+" + a["id"]
                    continue
                got.append([axis, fx, lo, hi, {"id": a["id"], "designation": spell(m.group(1))}])
        for axis, fx, lo, hi, row in got:
            x, y = ((lo + hi) / 2, fx) if axis == "h" else (fx, (lo + hi) / 2)
            v = S.view_at(p, x, y)
            if (hi - lo) * k < MIN_FT:
                skipped.append({"id": row["id"], "page": p, "why": f"a stroke under {MIN_FT:.0f} ft"})
            elif not v or not owns(v, *S.ft(v, x, y)):
                skipped.append({"id": row["id"], "page": p, "why": "outside its view's owned region (another sheet counts it)"})
            else:
                X, Y = S.ft(v, x, y)
                out.append({**row, "kind": "joist", "drawn_ft": round((hi - lo) * k, 2), "page": p, "level": S.level(p, v),
                            "X_ft": round(X, 1), "Y_ft": round(Y, 1), "axis": axis, "source": "readers"})
    return out, skipped


def girders(S):
    g = S.jc.get("girders")
    if g is None:
        return []
    out, seen = [], set()
    for p in sorted(map(int, S.conf.get("plans") or {})):
        plan = S.conf["plans"][str(p)]
        ws = g.get("w") or plan.get("unlabeled_w") or plan.get("member_w")
        ws = ws if isinstance(ws, list) else [ws]
        data = S.page(p)
        labels = S.labels(p, data)[1]
        if not labels:
            continue
        heavy = [s for s in data["segments"] if any(abs(s[0] - w) <= W_TOL for w in ws)]
        n = 0
        for name, lx, ly, _ in labels:
            v = S.view_at(p, lx, ly)
            if not v:
                continue
            X, Y = S.ft(v, lx, ly)
            if (round(X / 6), round(Y / 6)) in seen:                               # the same girder labelled on the next sheet (a match line)
                continue
            seen.add((round(X / 6), round(Y / 6)))
            best = None
            for s in heavy:
                hz = abs(s[2] - s[4]) < 0.3
                if not hz and abs(s[1] - s[3]) >= 0.3:
                    continue
                lo, hi = (min(s[1], s[3]), max(s[1], s[3])) if hz else (min(s[2], s[4]), max(s[2], s[4]))
                d, along = (abs(s[2] - ly), lx) if hz else (abs(s[1] - lx), ly)
                if d <= 14 and lo - 3 <= along <= hi + 3 and hi - lo > 30 and (best is None or d < best[0]):
                    best = (d, hi - lo)
            out.append({"id": f"JG{p}-{n:03d}", "designation": name, "kind": "joist girder", "drawn_ft": round(best[1] * plan["ft_per_pt"], 2) if best else 0.0,
                        "page": p, "level": S.level(p, v), "X_ft": round(X, 1), "Y_ft": round(Y, 1), "source": "label",
                        **({} if best else {"flag": "no drawn line found at the label: counted, length not given"})})
            n += 1
    return out


def main(sd, out_path=None):
    S = Set(sd)
    lines, too_long = from_lines(S)
    have = [(j["page"], j.pop("_line")) for j in lines]
    read, skipped = from_readers(S, have) if S.jc.get("readers", True) else ([], [])
    skipped = too_long + skipped
    rows = lines + read + girders(S)
    sched_path = os.path.join(sd, "skel", "joists.json")
    if os.path.exists(sched_path):                                                 # the schedule reader's facts per designation
        sched = {spell(d["designation"]): d for d in json.load(open(sched_path)).get("designations") or [] if d.get("designation")}
        for j in rows:
            for key in ("depth_in", "lb_ft", "seat"):
                if (sched.get(spell(j["designation"])) or {}).get(key) is not None:
                    j[key] = sched[spell(j["designation"])][key]
    kinds = collections.Counter(j["kind"] for j in rows)
    basis = (f"tools/joists.py: {len(lines)} drawn joist lines (config joists.lines), {len(read)} rows the region readers removed as joists, "
             f"{kinds['joist girder']} joist girders by label; drawn length (bearing seats not added); the split by designation is approximate where "
             "a label is typical for a zone")
    json.dump({"basis": basis, "joists": rows, "not_counted": skipped}, open(out_path or os.path.join(sd, "data", "joists.json"), "w"))
    by = collections.defaultdict(lambda: [0, 0.0])
    for j in rows:
        by[(j["kind"], j["level"])][0] += 1
        by[(j["kind"], j["level"])][1] += j["drawn_ft"]
    for (kind, lvl), (n, ft) in sorted(by.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
        print(f"  {kind:13} {str(lvl):20} {n:6} {ft:10.0f} LF")
    print(f"{len(rows)} rows ({dict(kinds)}), {sum(j['drawn_ft'] for j in rows):.0f} LF; from lines {len(lines)}, from readers {len(read)}; "
          f"flagged {sum('flag' in j for j in rows)}; removed rows naming a joist that were not counted: {len(skipped)} "
          f"{dict(collections.Counter(s['why'].split(':')[0] for s in skipped))}")
    return rows, skipped


if __name__ == "__main__":
    main(*sys.argv[1:3])
