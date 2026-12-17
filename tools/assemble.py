"""Assemble a set's member list from the fixed reader schema (pass 1 of building-steel-frame-models), so a new set needs no
assembly code. Members stay on nominal levels; sloped areas, if any, are a later pass.

Reads:
  config.json   plans {page: {level}}
  skel/grids.json    sheets [{page, view, sheet_box_pt, transform {X_ft: [a,b,c], Y_ft: [d,e,f]}, owned_region_ft}]
  skel/levels.json   levels [{name, tos_steel_ft}], sheet_levels [{page, view, level}]
  skel/columns.json  columns [{id, mark, X_ft, Y_ft, pieces [{size, z0_ft, z1_ft}], web_along}]
  skel/braced_frames.json  braces [{id, size, ends [{end, ft {X, Y, Z}}]}],
                     elevation_only [{id, kind girt|post|hanger|beam|brace|other, size|null, ends [{end, ft {X, Y, Z}}] x2,
                     sheet, view, basis printed|scaled|inferred, note}] (members drawn only on elevations)
  data/frozen_pNN.csv, data/frozen_unlabeled_pNN.json, verify/pNN_*.json (gated reader answers)
Writes data/model_members.json and data/not_counted.json (with every elevation_only row not used
and why: unsized, an end without X, Y or Z, or a same-size member already on its line). Frame: X along numbered grids,
Y along lettered, Z up, feet.
usage: python3 tools/assemble.py <set_dir>
"""
import collections
import csv
import glob
import json
import math
import os
import re
import sys

NO_SIZE = ("", "NOT GIVEN", "UNKNOWN", "?", "NONE", "NOT PRINTED")
TOS_TAG = re.compile(r"\[\s*([+-])\s*(?=\d)(?:(\d+)\s*'\s*-?\s*)?(\d+(?:[\s-]+\d+/\d+)?|\d+/\d+)?\s*\"?\s*\]")   # no foot mark: inches


def reader_tag(a):
    """A region reader's own printed T.O.S. (answer field tos, signed ft-in from the level's T/steel) as a plan tag; it wins
    over the ledger callout's. "" when there is none or TOS_TAG cannot read it (tos_unread flags that)."""
    t = f"[{str(a.get('tos') or '').strip('[] ')}]"
    return t + " " if TOS_TAG.fullmatch(t) else ""


def tos_unread(a, st):
    """Flag for a reader tos that TOS_TAG cannot read (left out of the callout, not guessed), counted in st."""
    if not a.get("tos") or reader_tag(a):
        return []
    st["tos not read"] += 1
    return [f"reader tos {a['tos']!r} not read (not a signed ft-in offset): check its top of steel"]


def ft_in(sign, feet, inches):
    v = int(feet or 0) + (sum(float(eval(p)) for p in inches.replace("-", " ").split()) / 12 if inches else 0)   # "6 1/2", "6-1/2" -> 6.5 in
    return -v if sign == "-" else v


class Set:
    def __init__(self, sd):
        self.sd = sd
        J = lambda n: json.load(open(os.path.join(sd, n)))
        self.J = J
        self.conf = J("config.json")
        self.views = collections.defaultdict(list)
        for s in J("skel/grids.json")["sheets"]:
            t = (s or {}).get("transform") or {}
            if "X_ft" in t and "Y_ft" in t:
                self.views[s["page"]].append({"view": s.get("view"), "box": s.get("sheet_box_pt"), "ax": t["X_ft"], "ay": t["Y_ft"],
                                              "region": s.get("owned_region_ft"), "sheet": s.get("sheet", "")})
        lv = J("skel/levels.json")
        self.tos = {l["name"]: l.get("tos_steel_ft") for l in lv["levels"]}
        self.sheet_levels = collections.defaultdict(list)       # page -> [(view label as the levels reader wrote it, level)]
        for s in lv.get("sheet_levels", []):
            self.sheet_levels[s["page"]].append((str(s.get("view") or ""), s["level"]))

    def size(self, s):
        s = re.sub(r"\s*\(.*|\s*\[.*", "", (s or "").strip().upper()).replace("×", "X")
        return None if s in NO_SIZE or "NOT " in s else s

    def view_of(self, page, x, y):
        vs = self.views[page]
        if len(vs) == 1:
            return vs[0]
        inside = [v for v in vs if v["box"] and v["box"][0] <= x <= v["box"][2] and v["box"][1] <= y <= v["box"][3]]
        return inside[0] if inside else min(vs, key=lambda v: 0 if not v["box"] else
                                           max(v["box"][0] - x, x - v["box"][2], v["box"][1] - y, y - v["box"][3]))

    @staticmethod
    def to_ft(v, x, y):
        return (v["ax"][0] * x + v["ax"][1] * y + v["ax"][2], v["ay"][0] * x + v["ay"][1] * y + v["ay"][2])

    def levels_for(self, page, view):
        """Levels a plan view stands for: the reader's sheet levels, else the config level."""
        rows = self.sheet_levels.get(page, [])
        if view not in (None, ""):                              # readers may label a view "3" or "3 PARTIAL PLAN ..."
            mine = [lv for v, lv in rows if v == str(view) or v.startswith(f"{view} ") or v.startswith(f"{view}/")]
            if mine:
                return mine
        if rows and len({v for v, _ in rows}) == 1:             # one view on the sheet: all its levels (one plan, several levels)
            return [lv for _, lv in rows]
        if rows:
            return [rows[0][1]]
        return [self.conf["plans"][str(page)]["level"]]

    def owns(self, v, x, y, pad=0.05):
        r = v["region"]
        if not r:
            return True
        ok = lambda lo_hi, val: lo_hi is None or ((lo_hi[0] is None or val >= lo_hi[0] - pad) and (lo_hi[1] is None or val < lo_hi[1] + pad))
        return ok(r.get("X"), x) and ok(r.get("Y"), y)


def plan_members(S):
    out, not_counted, stats = [], [], {}
    for p in sorted(map(int, S.conf["plans"])):
        rows = {r["id"]: r for r in csv.DictReader(open(os.path.join(S.sd, "data", f"frozen_p{p:02d}.csv")))}
        unl = {u["id"]: u for u in S.J(f"data/frozen_unlabeled_p{p:02d}.json")}
        ans, added = {}, []
        for f in sorted(glob.glob(os.path.join(S.sd, "verify", f"p{p:02d}_*.json"))):
            v = json.load(open(f))
            ans.update({a["id"]: a for a in v["answers"]})
            added += [(v["region"], k, a) for k, a in enumerate(v["added"])]
        st, items = collections.Counter(), []
        for i in list(rows) + list(unl):
            a = ans[i]
            if a["verdict"] == "remove":
                st["remove"] += 1
                continue
            st[a["verdict"]] += 1
            r = rows.get(i)
            flags = tos_unread(a, st)
            if a["verdict"] == "fix" or r is None:
                e, size = a.get("ends_pt"), a.get("size") or (r["size"] if r else None)
                if r is None and size:
                    flags.append("size from the reader: no callout on this line")
            else:
                lo, hi = map(float, r["ends"].split(".."))
                f_ = float(r["line_pt"])
                e, size = ([lo, f_, hi, f_] if r["orient"] == "h" else [f_, lo, f_, hi]), r["size"]
            items.append({"id": i, "size": size, "e": e, "callout": reader_tag(a) + (r["callout"] if r else ""), "verdict": a["verdict"],
                          "note": a.get("reason", ""), "flags": flags, "kind": "member"})
        for reg, k, a in added:
            st["added"] += 1
            items.append({"id": f"{reg}+{k}", "size": a.get("size"), "e": a.get("ends_pt"), "callout": reader_tag(a), "verdict": "added",
                          "note": a.get("note", ""), "kind": a.get("kind", "member"),
                          "flags": tos_unread(a, st) + ([] if a.get("label_printed") else ["size inferred: not printed at the member"])})
        for it in items:
            size = S.size(it["size"])
            e = it["e"]
            if it["kind"] == "bracing marker" or it["kind"] == "other":
                st[it["kind"]] += 1
                not_counted.append({"page": p, "id": it["id"], "size": size, "why": it["kind"], "note": it["note"][:200]})
                continue
            if not e or len(e) != 4 or math.hypot(e[2] - e[0], e[3] - e[1]) < 1.0:
                st["point"] += 1
                not_counted.append({"page": p, "id": it["id"], "size": size, "why": "point item on the plan", "note": it["note"][:200]})
                continue
            v = S.view_of(p, (e[0] + e[2]) / 2, (e[1] + e[3]) / 2)
            (x0, y0), (x1, y1) = S.to_ft(v, e[0], e[1]), S.to_ft(v, e[2], e[3])
            tag = TOS_TAG.search(it["callout"] or "")
            dz = ft_in(*tag.groups()) if tag else 0.0
            if not tag and re.search(r"\[\s*[+-]", it["callout"] or ""):   # a signed bracket the pattern cannot read: flagged, not guessed
                st["tag not read"] += 1
                it["flags"] = it["flags"] + [f"T.O.S. tag in {it['callout']!r} not read: check its top of steel"]
            for lvl in S.levels_for(p, v["view"]):
                z = S.tos.get(lvl)
                flags = list(it["flags"]) + ([] if size else ["size not given"])
                if z is None:
                    flags.append(f"no T/steel for level {lvl}: placed at 0")
                    z = 0.0
                if dz:
                    flags.append(f"T.O.S. offset {dz:+.3f} ft (printed tag)")
                out.append({"name": f"{size or 'UNSIZED'} {lvl} {it['id']}", "kind": "beam", "size": size, "level": lvl,
                            "collection": f"Beams/{lvl}", "p0": [round(x0, 3), round(y0, 3), round(z + dz, 3)],
                            "p1": [round(x1, 3), round(y1, 3), round(z + dz, 3)], "page": p, "view": v["view"],
                            "src": {"page": p, "sheet": v["sheet"], "id": it["id"], "verdict": it["verdict"], "callout": it["callout"],
                                    "note": it["note"][:240], "kind": it["kind"]}, "flags": flags})
        stats[p] = st
    return out, not_counted, stats


def overlap(a, b, tol=0.5):
    ax, ay, bx, by = a["p0"][0], a["p0"][1], a["p1"][0], a["p1"][1]
    L = math.hypot(bx - ax, by - ay)
    if L < 0.1:
        return 0.0
    ux, uy = (bx - ax) / L, (by - ay) / L
    q = [(c[0] - ax, c[1] - ay) for c in (b["p0"], b["p1"])]
    if any(abs(dx * uy - dy * ux) > tol for dx, dy in q):
        return 0.0
    t = sorted(dx * ux + dy * uy for dx, dy in q)
    return max(0.0, min(L, t[1]) - max(0.0, t[0]))


def covered_ft(row, pieces):
    """Length of row's plan line covered by the union of pieces projected on it (overlapping pieces count once)."""
    (ax, ay), L = row["p0"][:2], math.dist(row["p0"][:2], row["p1"][:2])
    ux, uy = (row["p1"][0] - ax) / L, (row["p1"][1] - ay) / L
    total, reach = 0.0, 0.0
    for lo, hi in sorted(sorted(max(0.0, min(L, (q[0] - ax) * ux + (q[1] - ay) * uy)) for q in (p["p0"], p["p1"])) for p in pieces):
        total += max(0.0, hi - max(lo, reach))
        reach = max(reach, hi)
    return total


def resolve(S, members):
    """Same level, same line, overlapping. First, on one sheet, reader-added members replace the ledger row when together
    they cover half of it (a short kicker on a girder's line is not a correction), unless the reader marked them stacked.
    Then copies on two sheets or views keep the owner's, and members outside their view's region go."""
    drop, n_dup, replaced, cover = set(), 0, [], collections.defaultdict(list)
    by_level = collections.defaultdict(list)
    for m in members:
        by_level[m["level"]].append(m)

    def pairs():                                       # overlapping pairs, skipping members dropped so far
        for group in by_level.values():
            for i, a in enumerate(group):
                for b in group[i + 1:]:
                    if id(a) in drop or id(b) in drop or abs(a["p0"][2] - b["p0"][2]) > 0.5:
                        continue
                    short = min(math.dist(a["p0"][:2], a["p1"][:2]), math.dist(b["p0"][:2], b["p1"][:2]))
                    if overlap(a, b) >= max(1.0, 0.5 * short):
                        yield a, b
    for a, b in pairs():
        if (a["page"], a["view"]) == (b["page"], b["view"]) and (a["src"]["verdict"] == "added") != (b["src"]["verdict"] == "added"):
            add_m, row_m = (a, b) if a["src"]["verdict"] == "added" else (b, a)
            if add_m["src"]["kind"] != "stacked member":
                cover[id(row_m)].append((row_m, add_m))
    for pieces in cover.values():
        row_m = pieces[0][0]
        if covered_ft(row_m, [p for _, p in pieces]) >= 0.5 * math.dist(row_m["p0"][:2], row_m["p1"][:2]):
            drop.add(id(row_m))
            replaced += [(row_m["name"], add_m["name"]) for _, add_m in pieces]
    def other_label():                                 # the same size on the same line at the same height under two level names
        cells = collections.defaultdict(list)
        for m in members:
            cells[round(m["p0"][2] * 2)].append(m)
        for k in sorted(cells):
            for i, a in enumerate(cells[k]):
                for b in cells[k][i + 1:] + cells.get(k + 1, []):
                    if (a["level"] == b["level"] or a["size"] != b["size"] or not a["size"] or (a["page"], a["view"]) == (b["page"], b["view"])
                            or id(a) in drop or id(b) in drop or abs(a["p0"][2] - b["p0"][2]) > 0.5):
                        continue
                    short = min(math.dist(a["p0"][:2], a["p1"][:2]), math.dist(b["p0"][:2], b["p1"][:2]))
                    if overlap(a, b) >= max(1.0, 0.5 * short):
                        yield a, b
    for a, b in list(pairs()) + list(other_label()):
        if id(a) in drop or id(b) in drop:
            continue
        if (a["page"], a["view"]) != (b["page"], b["view"]):
            mid = [(a["p0"][k] + a["p1"][k]) / 2 for k in (0, 1)]
            va = next(v for v in S.views[a["page"]] if v["view"] == a["view"])
            drop.add(id(b) if S.owns(va, *mid) else id(a))
            n_dup += 1
    unowned = [m for m in members if id(m) not in drop and not S.owns(next(v for v in S.views[m["page"]] if v["view"] == m["view"]),
                                                                       (m["p0"][0] + m["p1"][0]) / 2, (m["p0"][1] + m["p1"][1]) / 2)]
    drop |= {id(m) for m in unowned}
    members[:] = [m for m in members if id(m) not in drop]
    return n_dup, replaced, unowned


def columns(S):
    """(column pieces, not_counted rows for columns without pieces and pieces without X_ft, Y_ft, z0_ft and z1_ft:
    older columns.json forms)."""
    out, skipped = [], []
    webs_path = os.path.join(S.sd, "data", "column_webs.json")
    webs = json.load(open(webs_path)) if os.path.exists(webs_path) else {}
    cs = S.J("skel/columns.json").get("columns")
    if cs is None:
        print("WARNING: skel/columns.json has no 'columns' key (not the fixed schema?): no columns modelled")
    for c in cs or []:
        if not c.get("pieces"):
            skipped.append({"page": None, "sheet": "column schedule", "id": c.get("id") or c.get("mark"), "size": None,
                            "why": "column: no pieces list (not the fixed schema)", "note": ""})
        for k, pc in enumerate(c.get("pieces") or []):
            size = S.size(pc.get("size"))
            name = f"{size or 'UNSIZED'} column {c.get('mark') or c.get('id')} #{k}"
            miss = [a for a, v in (("X_ft", c.get("X_ft")), ("Y_ft", c.get("Y_ft")), ("z0_ft", pc.get("z0_ft")), ("z1_ft", pc.get("z1_ft")))
                    if not isinstance(v, (int, float))]
            if miss:
                skipped.append({"page": None, "sheet": "column schedule", "id": c.get("id") or c.get("mark"), "size": size,
                                "why": f"column piece #{k}: no {', '.join(miss)}", "note": ""})
                continue
            web = (webs.get(name) or {}).get("web") or {"X": "x", "Y": "y"}.get((c.get("web_along") or "").upper())
            flags = [] if size else ["size not given"]
            if not web:
                flags.append("web direction not read: shown along Y")
            if pc.get("z_basis") and "base" in str(pc.get("z_basis")).lower():
                flags.append(f"base: {pc['z_basis']}")
            z0 = pc.get("z0_ft")
            if k == 0 and "base" not in " ".join(flags):
                flags.append(f"base at {z0} ft ({pc.get('z_basis') or 'reader'})")
            out.append({"name": name, "kind": "column", "size": size, "level": None, "collection": "Columns", "web": web or "y",
                        "p0": [round(c["X_ft"], 3), round(c["Y_ft"], 3), round(z0, 3)], "p1": [round(c["X_ft"], 3), round(c["Y_ft"], 3), round(pc["z1_ft"], 3)],
                        "mark": c.get("mark"), "src": {"sheet": "column schedule", "id": c.get("id"), "mark": c.get("mark")}, "flags": flags})
    return out, skipped


def braces(S):
    """Frame braces of skel/braced_frames.json -> (members, rows not used and why)."""
    out, skipped = [], []
    path = os.path.join(S.sd, "skel", "braced_frames.json")
    if not os.path.exists(path):
        print(f"WARNING: no {path}: no frame braces modelled")
    frames = json.load(open(path)) if os.path.exists(path) else {"braces": []}
    num = lambda q: isinstance(q, dict) and all(isinstance(q.get(k), (int, float)) and not isinstance(q.get(k), bool) for k in "XYZ")
    if "braces" not in frames:
        print(f"WARNING: {path} has no 'braces' key (not the fixed schema?): no frame braces modelled")
    for b in frames.get("braces") or []:
        e = {x["end"]: x["ft"] for x in b.get("ends", [])}
        if not (num(e.get("bot")) and num(e.get("top"))):     # a brace read with one end, or with a coordinate left empty
            skipped.append({"page": None, "sheet": b.get("frame"), "id": b.get("id"), "size": b.get("size"),
                            "why": "brace: needs a bot and a top end with numeric X, Y, Z", "note": ""})
            continue
        size = S.size(b.get("size"))
        basis = [str(x.get("basis") or "").lower() for x in b["ends"]]          # readers may write a sentence
        how = ("inferred" if any("infer" in t for t in basis) else "printed" if all(t.startswith("printed") for t in basis)
               else "scaled" if any(basis) else "of unstated basis")
        out.append({"name": f"{size or 'UNSIZED'} brace {b.get('id')}", "kind": "brace", "size": size, "level": None, "collection": "Braces",
                    "p0": [e["bot"]["X"], e["bot"]["Y"], e["bot"]["Z"]], "p1": [e["top"]["X"], e["top"]["Y"], e["top"]["Z"]],
                    "src": {"sheet": b.get("frame", ""), "id": b.get("id")}, "flags": [f"work points {how} from the elevation"] + ([] if size else ["size not given"])})
    return out, skipped


EO_KIND = {"girt": "beam", "beam": "beam", "brace": "brace"}


def overlap_ft(a0, a1, b0, b1, tol):
    """Length (ft) over which segments a and b run together: both ends of the shorter within tol of the longer's line."""
    if math.dist(a0, a1) < math.dist(b0, b1):
        a0, a1, b0, b1 = b0, b1, a0, a1
    L = math.dist(a0, a1)
    u = [(q - p) / L for p, q in zip(a0, a1)]
    t = [sum((q[i] - a0[i]) * u[i] for i in range(3)) for q in (b0, b1)]
    off = max(math.dist(q, [a0[i] + s * u[i] for i in range(3)]) for q, s in zip((b0, b1), t))
    return max(0.0, min(max(t), L) - max(min(t), 0.0)) if off <= tol else 0.0


def elevation_only(S, members, tol=0.5):
    """Members drawn only on elevations: a row with a size and two ends in X, Y and Z becomes a member, unless a member
    of the same size already has both ends within tol ft or runs along its line for more than half the shorter of the two
    (a longer or split reading of the same steel: skipped, not counted twice; a short lap at a continuation is not).
    A row is a column only when plumb; another post, hanger or other row is a beam when level and a brace when sloped.
    Returns (members, not_counted rows with the reason)."""
    path = os.path.join(S.sd, "skel", "braced_frames.json")
    rows = (json.load(open(path)).get("elevation_only") or []) if os.path.exists(path) else []
    out, skipped = [], []
    for r in rows:
        size, ends, note = S.size(r.get("size")), r.get("ends") or [], str(r.get("note") or r.get("what") or "")
        why = ([] if size else ["size not given"]) + ([] if len(ends) == 2 else [f"{len(ends)} ends, needs 2"])
        why += [f"end {e.get('end')} has no {a}" for e in ends for a in "XYZ" if not isinstance((e.get("ft") or {}).get(a), (int, float))]
        if not why:
            p0, p1 = sorted(([e["ft"][a] for a in "XYZ"] for e in ends), key=lambda p: p[2])   # low end first, as columns and braces
            L = math.dist(p0, p1)
            same = lambda m: S.size(m["size"]) == size and (
                min(max(math.dist(p0, m["p0"]), math.dist(p1, m["p1"])), max(math.dist(p0, m["p1"]), math.dist(p1, m["p0"]))) <= tol
                or overlap_ft(p0, p1, m["p0"], m["p1"], tol) > max(tol, min(L, math.dist(m["p0"], m["p1"])) / 2))
            dups = [] if L < 0.1 else [m for m in members + out if same(m)]
            run = min(L, sum(overlap_ft(p0, p1, m["p0"], m["p1"], tol) for m in dups))
            why = (["zero length"] if L < 0.1 else
                   [f"already in the model as {', '.join(m['name'] for m in dups)} ({run:.1f} of {L:.1f} ft)"] if dups else [])
        if why:
            skipped.append({"page": None, "sheet": r.get("sheet"), "id": r.get("id"), "size": size, "why": "elevation only: " + "; ".join(why),
                            "note": note[:200]})
            continue
        kind = "column" if math.dist(p0[:2], p1[:2]) < 0.1 else EO_KIND.get(r.get("kind")) or ("beam" if abs(p1[2] - p0[2]) < 0.1 else "brace")
        where = " ".join(str(v) for v in (r.get("sheet"), r.get("view")) if v)
        out.append({"name": f"{size} {r.get('kind') or 'other'} {r.get('id')}", "kind": kind, "size": size, "level": None,
                    "collection": "Elevation only", "p0": [round(v, 3) for v in p0], "p1": [round(v, 3) for v in p1],
                    "src": dict({k: r.get(k) for k in ("sheet", "view", "id", "kind", "basis")}, note=note),   # supports.py reads note as text
                    "flags": [f"drawn only on elevation {where}: ends {r.get('basis')}"]
                    + (["web direction not read: shown along Y"] if kind == "column" else [])
                    # no "base" in this text: tools/supports.py roots a column whose flags say base
                    + (["hanger: hangs from the member above, but tools/supports.py takes it as a column standing on its foot: "
                        "check its support"] if kind == "column" and r.get("kind") == "hanger" else [])})
    return out, skipped


def main(sd):
    S = Set(sd)
    members, not_counted, stats = plan_members(S)
    n_dup, replaced, unowned = resolve(S, members)
    cols, col_skipped = columns(S)
    if col_skipped:
        print(f"WARNING: {len(col_skipped)} columns or column pieces not modelled (no pieces, or no X_ft, Y_ft, z0_ft or z1_ft: "
              "skel/columns.json not in the fixed schema?); listed in data/not_counted.json")
    brs, br_skipped = braces(S)
    members += cols + brs
    eo, eo_skipped = elevation_only(S, members)
    members += eo
    not_counted += eo_skipped + col_skipped + br_skipped
    not_counted += [{"page": m.get("page"), "id": (m.get("src") or {}).get("id"), "size": m.get("size"), "why": "outside its view's owned region",
                     "note": f"{m['name']}: dropped as another sheet's member; check that the owning sheet draws it"} for m in unowned]
    cols += [m for m in eo if m["kind"] == "column"]
    seen = collections.Counter()
    for m in members:
        seen[m["name"]] += 1
        if seen[m["name"]] > 1:
            m["name"] = f"{m['name']} ({seen[m['name']]})"
    zero = [m["name"] for m in members if math.dist(m["p0"], m["p1"]) < 0.1]
    members[:] = [m for m in members if m["name"] not in zero]
    json.dump(members, open(os.path.join(sd, "data", "model_members.json"), "w"), indent=0)
    json.dump(not_counted, open(os.path.join(sd, "data", "not_counted.json"), "w"), indent=1)
    for p, st in stats.items():
        print(f"p{p:02d}", dict(st))
    n_tos, n_tag = (sum(st[k] for st in stats.values()) for k in ("tos not read", "tag not read"))
    if n_tos or n_tag:
        print(f"WARNING: {n_tos} reader tos values and {n_tag} signed callout tags not read: flagged, members left at their callout tag or level")
    print(f"copies resolved across sheets/views {n_dup}; rows replaced by reader-added members {len({r for r, _ in replaced})}; "
          f"outside their view's region {len(unowned)}; zero-length dropped {len(zero)}")
    n_dup_eo = sum("already in the model" in r["why"] for r in eo_skipped)
    print(f"elevation-only rows: {len(eo)} added, {n_dup_eo} duplicates skipped, {len(eo_skipped) - n_dup_eo} not usable")
    cxy = [c["p0"][:2] for c in cols]
    d = [min((math.dist(q[:2], xy) for xy in cxy), default=9) for m in members if m.get("page") for q in (m["p0"], m["p1"])]
    near = [x for x in d if x < 1.0]
    print(f"plan ends within 1 ft of a column: {len(near)}; within 0.15 ft: {sum(x <= 0.15 for x in near)}")
    print(len(members), "members", dict(collections.Counter(m["kind"] for m in members)), dict(collections.Counter(m.get("level") for m in members)),
          "| unsized", sum(1 for m in members if not m["size"]), "| not counted", len(not_counted))


if __name__ == "__main__":
    assert abs(overlap_ft([0, 0, 0], [30, 0, 0], [0, 0.2, 0], [40, 0, 0], 0.5) - 30) < 0.01   # longer reading of the same line
    assert overlap_ft([0, 0, 0], [25, 0, 0], [25, 0, 0], [50, 0, 0], 0.5) == 0.0      # continues end to end
    assert overlap_ft([0, 0, 0], [25, 0, 0], [0, 0, 2], [25, 0, 2], 0.5) == 0.0       # same plan line, another level
    assert ft_in("-", "1", "6") == -1.5 and abs(ft_in("+", "0", "4 1/2") - 0.375) < 1e-9
    assert TOS_TAG.search('W12x19 [-1\'-6"]').groups() == ("-", "1", "6")
    main(os.path.abspath(sys.argv[1]))
