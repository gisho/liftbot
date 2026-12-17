"""Joists and joist girders of a set, counted by designation and drawn length for tools/estimate.py (the joist supplier
prices them: counted, not weighed). Shared by every drawing set; each joist is counted once.

Sources (config.json "joists"):
  "lines": [{"pages": [..], "views": ["LR"] (optional view labels of skel/grids.json), "w": [0.24] (stroke widths,
            +-0.05 pt), "ticks": true (the line carries two or more tick marks: panel points drawn on the joist),
            "axis": "h" | "v" (optional), "min_pt": 30 (set it above the sheet's grid-line dash: a dash that crosses two
            ticks reads as a short joist), "max_ft": 120 (a longer line is a wall, joint or zone line, listed, not
            counted), "skip_ledger": true (a line that a frozen ledger row covers is a beam; a row further along the
            same line, a girder on a grid line, leaves a joist on that line counted)}]
            drawn joist lines, one piece per bay; a line broken mid-span (a short gap that the joist beside it runs
            through) is one joist (joined); a line that two or more longer joists cross is an opening outline or a
            framing line, listed, not counted (crossing); a ticked line runs on through the short end pieces that touch it, as
            far as the middle of the gap to the next joist on its line (the support they share); an end with no next
            joist runs on no further than the other end did.
  "readers": true (default) rows of the frozen ledgers that the region readers removed with a joist designation in their
            reason (verify/pNN_*.json). Strokes of one joist (rows that overlap on one line) are one joist, and so are the two
            pieces of a joist drawn on two sheets across a match line (one_joist); a removed row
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
Placement (display only, for the viewer and the IFC): each joist gets p0, p1 [X, Y, Z] at its top: ends from its drawn
length about its midpoint (a girder: the line its label sits on), Z from the planes of its level at each end
(skel/levels.json, as tools/elevations.py) or the level's T/steel; an end between the planes of a level (a hip bay)
takes the lower of the nearest planes there. config "joists" "plane_levels": {"LOW ROOF": ["L2"]} names levels whose
planes claim a joist read on the listed levels' views when its midpoint lies inside one of them (a low roof drawn on a
floor sheet); a joist of such a level outside every plane is not drawn. Depth: skel/joists.json, else the leading number of
a standard designation; none: not drawn. A girder the schedule gives two depths (type 33G/46G) has a level bottom chord,
the shallow end at the lower bearing. data/joist_meshes.json holds one mesh per placed joist (two chords at that depth,
layer "joists"): tools/steel_viewer.py and tools/ifc_export.py read it. When data/model_members.json exists (run again
after tools/assemble.py), "off_support" lists the ends no model member or joist girder holds: a bearing wall, or a line
that is not a joist.
Writes data/joists.json {"basis", "joists": [{id, designation, kind, drawn_ft, page, level, X_ft, Y_ft, axis, source,
flag, p0, p1, depth_in (a number, or [at p0, at p1])}], "not_counted": [{id, page, why}], "not_drawn": [{id, why}],
"off_support": [{id, level, end}]} and data/joist_meshes.json.
usage: python3 tools/joists.py <set_dir> [out.json]
"""
import collections
import csv
import glob
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import connections as C  # noqa: E402
import elevations  # noqa: E402

LABEL = r"^(\d+CJ\d+[A-Z]?|J-?\d+[A-Z]?|\d+(?:KCS|K|DLH|LH)\d+[A-Z]?)\b"
GIRDER = r"^(\d+[VB]?G\d+N[\d.]+[KF]?)(?![\w.])"          # 48G8N13.2K, 60VG12N8.4K, 48BG8N13.2K, 48G8N13.2F
W_TOL, ON_PT, TICK, END_PT, MIN_FT, MAX_FT, TYP_PT = 0.05, 8.0, (2.0, 9.5), 30.0, 5.0, 120.0, 45.0
BREAK_FT, CLEAR_FT = 4.0, 3.0                      # a break in a joist line: this short, and this far inside the joist beside it
CROSS_FT = 2.0                                     # a crossing counts when it is this far inside both lines
LAP_FT = 2.0                                       # two joists on one line meet at a support: more overlap is one joist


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
        ends = lambda r: tuple(map(float, r["ends"].split(".."))) if r["ends"] else (-1e9, 1e9)
        return [(r["orient"], float(r["line_pt"]), *ends(r)) for r in csv.DictReader(open(path)) if r["line_pt"]] if os.path.exists(path) else []


def reach(pieces, at, limit, up):
    """The far end of the chain of short pieces that runs on from `at` (sheet pt), not past limit."""
    grew = True
    while grew:
        grew = False
        for a, b in pieces:
            if up and at + 0.3 < b <= limit and a <= at + 0.6:
                at, grew = b, True
            elif not up and limit <= a < at - 0.3 and b >= at - 0.6:
                at, grew = a, True
    return at


def drawn_lines(data, spec):
    """Joist pieces of one line spec on a page: (axis, fixed coordinate, lo, hi) in sheet pt."""
    ws, out = spec["w"], []
    segs = [s for s in data["segments"] if any(abs(s[0] - w) <= W_TOL for w in ws)]
    for axis in ([spec["axis"]] if spec.get("axis") else ["h", "v"]):
        a0, a1, f0 = (1, 3, 2) if axis == "h" else (2, 4, 1)
        lines, short, ticks = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
        for s in segs:
            along, across = abs(s[a1] - s[a0]), abs(s[f0 + 2] - s[f0])
            if across < 0.3 and along >= 1:
                if along >= spec.get("min_pt", END_PT) or along < END_PT:           # between the two: a dash of another line, not an end piece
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
                taken.append((lo, hi))
            taken.sort()
            cap, sh, full = min(spec.get("min_pt", END_PT), END_PT), short.get(f, []), []
            for i, (lo, hi) in enumerate(taken if spec.get("ticks") else []):
                # The short end pieces carry the line on to its support: a chain of them from each end, not past the middle
                # of the gap to the next joist on this line (the support they share). An end with no next joist is drawn
                # like the other end, so it runs on no further than that one did (a clipped stub of the next bay at a
                # match line is not an end piece).
                below, above = taken[i - 1][1] if i else None, taken[i + 1][0] if i + 1 < len(taken) else None
                lo2 = reach(sh, lo, max(lo - cap, (below + lo) / 2 - 0.3), False) if below is not None else None
                hi2 = reach(sh, hi, min(hi + cap, (hi + above) / 2 + 0.3), True) if above is not None else None
                if lo2 is None:
                    lo2 = reach(sh, lo, lo - (cap if hi2 is None else hi2 - hi + 0.3), False)
                if hi2 is None:
                    hi2 = reach(sh, hi, hi + (cap if below is None else lo - lo2 + 0.3), True)
                if below is None and above is None:                                # both ends free: neither runs on further than the other
                    e = min(lo - lo2, hi2 - hi) + 0.3
                    lo2, hi2 = reach(sh, lo, lo - e, False), reach(sh, hi, hi + e, True)
                full.append((lo2, hi2))
            kept = []
            for lo, hi in sorted(full if spec.get("ticks") else taken, key=lambda r: r[0] - r[1]):    # a piece inside a longer joist's end is not another joist
                if not any(min(hi, b) - max(lo, a) > 0.5 * (hi - lo) for a, b in kept):
                    kept.append((lo, hi))
            out += [(axis, f, lo, hi) for lo, hi in kept]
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
    out, skipped, count = [], [], collections.Counter()
    for spec in S.jc.get("lines") or []:
        for p in spec["pages"]:
            data, k = S.page(p), S.conf["plans"][str(p)]["ft_per_pt"]
            labels = S.labels(p, data)[0]
            ledger = S.ledger_lines(p) if spec.get("skip_ledger") else []
            for axis, f, lo, hi in joined(list(drawn_lines(data, spec)), BREAK_FT / k, CLEAR_FT / k, spec.get("max_ft", MAX_FT) / k):
                mid = (lo + hi) / 2
                x, y = (mid, f) if axis == "h" else (f, mid)
                v = S.view_at(p, x, y)
                if not v or (spec.get("views") and str(v.get("view") or "") not in spec["views"]):
                    continue
                X, Y = S.ft(v, x, y)                                                # a ledger row on most of this line is a beam; one further along it is not
                if not owns(v, X, Y) or any(o == axis and abs(lp - f) < 0.8 and min(hi, b) - max(lo, a) > 0.5 * (hi - lo) for o, lp, a, b in ledger):
                    continue
                if (hi - lo) * k > spec.get("max_ft", MAX_FT):
                    skipped.append({"id": f"line p{p} {axis} at {f:.1f} pt", "page": p, "why": f"a line of {(hi - lo) * k:.0f} ft: over max_ft, not a joist"})
                    continue
                mine = [L for L in labels if S.view_at(p, L[1], L[2]) is v and owns(v, *S.ft(v, L[1], L[2]), pad=3.0)]
                name, flag = designation(mine, axis, f, lo, hi)
                out.append({"id": f"J{p}-{count[p]:04d}", "designation": name, "kind": "joist", "drawn_ft": round((hi - lo) * k, 2), "page": p,
                            "level": S.level(p, v), "X_ft": round(X, 1), "Y_ft": round(Y, 1), "axis": axis, "source": "lines",
                            "_line": (axis, f, lo, hi), **({"flag": flag} if flag else {})})
                count[p] += 1                                                      # one run of ids per page: a page may be in two specs
    for j in crossing(out, {p: CROSS_FT / S.conf["plans"][str(p)]["ft_per_pt"] for p in {j["page"] for j in out}}):
        skipped.append({"id": j["id"], "page": j["page"], "why": "crosses two or more longer joists: an opening outline or a framing line, not a joist"})
    return out, skipped


def crossing(rows, inside):
    """Joists do not cross joists, so of two lines that cross one is not a joist. First every line that two or more
    joists at least as long cross (well inside both): the outline of an opening, a member framed between the joists.
    Then, while a line still crosses two or more, the one that crosses the most: a zone or bracing line running across a
    bay of joists. Removed from rows and returned. inside: {page: margin in pt}."""
    length = lambda j: j["_line"][3] - j["_line"][2]
    cross = collections.defaultdict(set)                                           # id(row) -> the rows it crosses
    by = collections.defaultdict(list)
    for j in rows:
        by[(j["page"], j["_line"][0])].append(j)
    for (p, axis), group in by.items():
        if axis == "h":
            for j in group:
                _, f, lo, hi = j["_line"]
                for o in by.get((p, "v"), ()):
                    if lo + inside[p] < o["_line"][1] < hi - inside[p] and o["_line"][2] + inside[p] < f < o["_line"][3] - inside[p]:
                        cross[id(j)].add(id(o))
                        cross[id(o)].add(id(j))
    row = {id(j): j for j in rows}
    gone = {k for k, c in cross.items() if sum(1 for o in c if length(row[o]) >= length(row[k])) >= 2}
    while True:
        left = {k: len(c - gone) for k, c in cross.items() if k not in gone}
        k = max(left, key=lambda k: (left[k], -length(row[k])), default=None)
        if k is None or left[k] < 2:
            break
        gone.add(k)
    out = [j for j in rows if id(j) in gone]                                       # in row order: a set of ids has none
    rows[:] = [j for j in rows if id(j) not in gone]
    return out


def joined(lines, gap, clear, longest):
    """Two pieces on one line a short gap apart are one joist when the joist beside them runs on through that gap: there is
    no support there, the line is only broken (by a symbol or a crossing line). A line longer than a joist beside them
    (a wall or zone line) proves nothing. [(axis, f, lo, hi)], sheet pt."""
    by = collections.defaultdict(list)
    for axis, f, lo, hi in lines:
        by[(axis, f)].append([lo, hi])
    out, typ = [], {}
    for axis in "hv":                                                              # the usual distance between joist lines
        at = sorted(g for a, g in by if a == axis)
        gaps = sorted(b - a for a, b in zip(at, at[1:]))
        typ[axis] = gaps[len(gaps) // 2] if gaps else 0.0
    for (axis, f), pieces in by.items():
        pieces.sort()
        others = sorted((g for a, g in by if a == axis and g != f and abs(g - f) <= 2.5 * typ[axis]), key=lambda g: abs(g - f))
        beside = [next((g for g in others if side * (g - f) > 0), None) for side in (1, -1)]      # the nearest line on each side
        runs = [q for g in beside if g is not None for q in by[(axis, g)] if q[1] - q[0] <= longest]
        kept = [pieces[0]]
        for lo, hi in pieces[1:]:
            g0, g1 = kept[-1][1], lo
            if -1 <= g1 - g0 <= gap and any(c + clear < g0 and g1 < d - clear for c, d in runs):
                kept[-1][1] = max(kept[-1][1], hi)
            else:
                kept.append([lo, hi])
        out += [(axis, f, lo, hi) for lo, hi in kept]
    return out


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
                # the nearest line; of two drawn on one line (a girder drawn again inside its end pieces) the longer
                if d <= 14 and lo - 3 <= along <= hi + 3 and hi - lo > 30 and (best is None or (round(d), lo - hi) < (round(best[0]), -best[1])):
                    best = (d, hi - lo, S.ft(v, *((lo, s[2]) if hz else (s[1], lo))), S.ft(v, *((hi, s[2]) if hz else (s[1], hi))))
            out.append({"id": f"JG{p}-{n:03d}", "designation": name, "kind": "joist girder", "drawn_ft": round(best[1] * plan["ft_per_pt"], 2) if best else 0.0,
                        "page": p, "level": S.level(p, v), "X_ft": round(X, 1), "Y_ft": round(Y, 1), "source": "label",
                        **({"_ends": best[2:]} if best else {"flag": "no drawn line found at the label: counted, length not given"})})
            n += 1
    return out


def depths_of(j):
    """(depth at one end, at the other) in inches: the schedule's, else the leading number of a standard designation. A
    girder the schedule gives two depths (33G/46G: level bottom chord, sloping top chord) returns (shallow, deep)."""
    if isinstance(j.get("depth_in"), (int, float)):
        return j["depth_in"], j["depth_in"]
    two = re.match(r"(\d+)G/(\d+)G", str(j.get("type") or ""))
    if two:
        return tuple(sorted(map(float, two.groups())))
    m = re.match(r"(\d+)(?:KCS|K|DLH|LH|CJ|[VB]?G\d)", j["designation"])
    return (float(m.group(1)),) * 2 if m else None


def place(S, rows):
    """p0, p1 [X, Y, Z at the top of the joist] and depth_in on each row that can be drawn; returns the not-drawn list."""
    lv = json.load(open(os.path.join(S.sd, "skel", "levels.json")))
    tos = {l["name"]: l.get("tos_steel_ft") for l in lv.get("levels") or []}
    planes = collections.defaultdict(list)
    for pl in lv.get("planes") or []:
        planes[pl["level"]].append(pl)
    claim = S.jc.get("plane_levels") or {}
    well_inside = lambda pl, x, y: all(lo + 0.5 <= c <= hi - 0.5 for c, (lo, hi) in ((x, pl["area_ft"]["X"]), (y, pl["area_ft"]["Y"])))
    reach = lambda pl, x, y: math.hypot(*(max(lo - c, 0, c - hi) for c, (lo, hi) in ((x, pl["area_ft"]["X"]), (y, pl["area_ft"]["Y"]))))
    not_drawn = []
    for j in rows:
        ends = j.pop("_ends", None)
        if ends is None and j.get("axis"):
            h = j["drawn_ft"] / 2
            ends = ((j["X_ft"] - h, j["Y_ft"]), (j["X_ft"] + h, j["Y_ft"])) if j["axis"] == "h" else ((j["X_ft"], j["Y_ft"] - h), (j["X_ft"], j["Y_ft"] + h))
        if ends is None:
            not_drawn.append({"id": j["id"], "why": "no drawn line"})
            continue
        mid = ((ends[0][0] + ends[1][0]) / 2, (ends[0][1] + ends[1][1]) / 2)
        j["level"] = next((lvl for lvl, src in claim.items() if j["level"] in src and any(well_inside(pl, *mid) for pl in planes[lvl])), j["level"])
        zs, between = [], False
        for e in ends:
            pl = elevations.plane_for(planes[j["level"]], e, mid)
            if pl:
                zs.append(elevations.plane_z(pl, *e))
            elif j["level"] in claim:
                zs.append(None)                                                    # its nominal is a datum, not a height
            elif planes[j["level"]]:                                               # between planes (a hip bay): the lower of the nearest two
                near = sorted(planes[j["level"]], key=lambda q: reach(q, *e))[:2]
                zs.append(min(elevations.plane_z(q, *e) for q in near if reach(q, *e) <= reach(near[0], *e) + 1.0))
                between = True
            else:
                zs.append(tos.get(j["level"]))
        d = depths_of(j)
        why = ("its level has no height outside its planes" if None in zs and j["level"] in claim else "no T/steel for its level" if None in zs
               else "no depth: not in the joist schedule and not a standard designation" if d is None
               else "two depths in the schedule and level ends" if d[0] != d[1] and abs(zs[0] - zs[1]) < 0.05 else None)
        if why:
            not_drawn.append({"id": j["id"], "why": why})
            continue
        j["p0"], j["p1"] = [round(ends[0][0], 3), round(ends[0][1], 3), round(zs[0], 3)], [round(ends[1][0], 3), round(ends[1][1], 3), round(zs[1], 3)]
        j["depth_in"] = d[0] if d[0] == d[1] else list(d if zs[0] < zs[1] else d[::-1])        # two depths: the shallow end at the lower bearing
        if between:
            j["flag"] = (j.get("flag", "") + "; " if j.get("flag") else "") + "an end between roof planes: height from the nearest planes"
    return not_drawn


def joist_mesh(j):
    """Display mesh of a placed joist (metres): a top and a bottom chord at its depth, the drop vertical; no web."""
    a, b, d = j["p0"], j["p1"], j["depth_in"]
    w, h = (8.0, 4.0) if j["kind"] == "joist girder" else (5.0, 2.5)                # chord size for display, in
    verts, faces = [], []
    for da, db in ((h / 2, h / 2), [x - h / 2 for x in (d if isinstance(d, list) else (d, d))]):
        pa, pb = [a[0], a[1], a[2] - da / 12], [b[0], b[1], b[2] - db / 12]
        L = math.dist(pa, pb)
        ax = [(pb[i] - pa[i]) / L for i in range(3)]
        n = math.hypot(ax[0], ax[1])
        uw = [-ax[1] / n, ax[0] / n, 0.0]
        v, f = C.box([(pa[i] + pb[i]) / 2 for i in range(3)], ax, uw, C.cross(ax, uw), L * 12, w, h)
        faces += [[k + len(verts) for k in face] for face in f]
        verts += v
    return {"name": f"joist {j['id']} {j['designation']}", "collection": f"Joists/{j['level']}", "kind": "mesh", "layer": "joists",
            "verts": [round(c, 4) for p in verts for c in p], "faces": faces}


def one_joist(rows):
    """A joist that crosses a match line is drawn on both sheets, each up to its own edge, and each sheet owns the middle of
    its piece. Placed joists of one level on one line, read on different pages, whose lengths overlap by more than LAP_FT
    become one row with the whole length (id a+b). Returns the rows merged away."""
    by, gone = collections.defaultdict(list), []
    for j in rows:
        if j["kind"] == "joist" and "p0" in j and not isinstance(j["depth_in"], list):
            by[(j["level"], abs(j["p1"][0] - j["p0"][0]) >= abs(j["p1"][1] - j["p0"][1]))].append(j)
    for (_, along_x), group in by.items():
        k = 0 if along_x else 1                                                    # the coordinate along the joist
        group.sort(key=lambda j: j["p0"][1 - k])
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                if b["p0"][1 - k] - a["p0"][1 - k] > 0.5:
                    break
                lap = min(max(a["p0"][k], a["p1"][k]), max(b["p0"][k], b["p1"][k])) - max(min(a["p0"][k], a["p1"][k]), min(b["p0"][k], b["p1"][k]))
                if a["page"] == b["page"] or lap <= LAP_FT or any(b is g for g in gone) or any(a is g for g in gone):
                    continue
                ends = sorted((a["p0"], a["p1"], b["p0"], b["p1"]), key=lambda e: e[k])
                a["p0"], a["p1"], a["id"] = ends[0], ends[-1], a["id"] + "+" + b["id"]
                a["drawn_ft"] = round(math.dist(a["p0"][:2], a["p1"][:2]), 2)
                a["X_ft"], a["Y_ft"] = (round((a["p0"][c] + a["p1"][c]) / 2, 1) for c in (0, 1))
                gone.append(b)
    rows[:] = [j for j in rows if not any(j is g for g in gone)]
    return gone


def member_mesh(m):
    """Display chords for a frame member whose size is a joist or joist girder designation (44G8N8.5K: no rolled section to
    draw), named as the member; None for any other size. The estimate counts it with the frame, not with the joists."""
    size = re.sub(r"\s+", "", (m.get("size") or "").upper())
    d = depths_of({"designation": size})
    if not d or math.dist(m["p0"][:2], m["p1"][:2]) < 0.1:
        return None
    row = {"id": m["name"], "designation": size, "kind": "joist girder" if re.match(r"\d+[VB]?G", size) else "joist", "level": m.get("level"),
           "p0": m["p0"], "p1": m["p1"], "depth_in": d[0]}
    return dict(joist_mesh(row), name=m["name"])


def off_support(rows, members, reach=2.0):
    """Placed joists and girders with an end that no model member or joist girder holds: within reach ft in plan, its top
    between the joist's bottom - 1 ft and its top + 1 ft (a column: any part of it in that band). A bearing wall is not in
    the model, so a wall-bearing end is listed too; an end in the open is a line that is not a joist."""
    cells = collections.defaultdict(list)
    for a, b in [(m["p0"], m["p1"]) for m in members] + [(j["p0"], j["p1"]) for j in rows if j["kind"] == "joist girder" and "p0" in j]:
        n = max(1, int(math.dist(a[:2], b[:2]) / 5))
        for k in range(n + 1):
            cells[(round((a[0] + (b[0] - a[0]) * k / n) / 10), round((a[1] + (b[1] - a[1]) * k / n) / 10))].append((a, b))

    def held(e, depth_ft, own):
        cx, cy = round(e[0] / 10), round(e[1] / 10)
        for a, b in (s for i in (-1, 0, 1) for k in (-1, 0, 1) for s in cells.get((cx + i, cy + k), ())):
            dx, dy = b[0] - a[0], b[1] - a[1]
            L2 = dx * dx + dy * dy
            t = min(1.0, max(0.0, ((e[0] - a[0]) * dx + (e[1] - a[1]) * dy) / L2)) if L2 > 0.01 else 0.0
            if a is own or math.hypot(a[0] + t * dx - e[0], a[1] + t * dy - e[1]) > reach:
                continue
            zlo, zhi = (min(a[2], b[2]), max(a[2], b[2])) if L2 <= 0.01 else (a[2] + t * (b[2] - a[2]),) * 2
            if zlo <= e[2] + 1 and zhi >= e[2] - depth_ft - 1:
                return True
        return False

    out = []
    for j in rows:
        if "p0" in j:
            d = j["depth_in"]
            out += [{"id": j["id"], "level": j["level"], "end": e} for e in (j["p0"], j["p1"]) if not held(e, max(d if isinstance(d, list) else [d]) / 12, j["p0"])]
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
            for key in ("depth_in", "type", "lb_ft", "seat"):
                if (sched.get(spell(j["designation"])) or {}).get(key) is not None:
                    j[key] = sched[spell(j["designation"])][key]
        counted = {spell(j["designation"]) for j in rows}       # a scheduled joist nobody counted: lines not configured, or a label not read
        skipped += [{"id": f"schedule {d}", "page": None, "why": "in the joist schedule, none counted (config joists.lines or girders not set for its sheet?)"}
                    for d in sorted(sched) if d not in counted]
    not_drawn = place(S, rows)
    twice = one_joist(rows)
    meshes = [joist_mesh(j) for j in rows if "p0" in j]
    if not out_path:
        json.dump(meshes, open(os.path.join(sd, "data", "joist_meshes.json"), "w"), separators=(",", ":"))
    model = os.path.join(sd, "data", "model_members.json")                         # tools/assemble.py: run again after it for this check
    loose = off_support(rows, json.load(open(model))) if os.path.exists(model) else None
    kinds = collections.Counter(j["kind"] for j in rows)
    basis = (f"tools/joists.py: {len(lines)} drawn joist lines (config joists.lines), {len(read)} rows the region readers removed as joists, "
             f"{kinds['joist girder']} joist girders by label; {len(twice)} drawn on two sheets counted once; drawn length (bearing seats not added); the split by designation is approximate where "
             "a label is typical for a zone")
    json.dump({"basis": basis, "joists": rows, "not_counted": skipped, "not_drawn": not_drawn, **({} if loose is None else {"off_support": loose})},
              open(out_path or os.path.join(sd, "data", "joists.json"), "w"))
    by = collections.defaultdict(lambda: [0, 0.0])
    for j in rows:
        by[(j["kind"], j["level"])][0] += 1
        by[(j["kind"], j["level"])][1] += j["drawn_ft"]
    for (kind, lvl), (n, ft) in sorted(by.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
        print(f"  {kind:13} {str(lvl):20} {n:6} {ft:10.0f} LF")
    print(f"{len(rows)} rows ({dict(kinds)}), {sum(j['drawn_ft'] for j in rows):.0f} LF; from lines {len(lines)}, from readers {len(read)}; "
          f"flagged {sum('flag' in j for j in rows)}; removed rows naming a joist that were not counted: {len(skipped)} "
          f"{dict(collections.Counter(s['why'].split(':')[0] for s in skipped))}")
    print(f"placed {len(meshes)} of {len(rows)}; drawn on two sheets and counted once: {len(twice)}; not drawn {len(not_drawn)} {dict(collections.Counter(n['why'] for n in not_drawn))}; ends on no model "
          f"member: {'no model yet' if loose is None else dict(collections.Counter(str(e['level']) for e in loose))}")
    return rows, skipped


if __name__ == "__main__":
    main(*sys.argv[1:3])
