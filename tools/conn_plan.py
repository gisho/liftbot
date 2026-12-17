"""Connection plan for any set: data/conn_plan.json for tools/connections.py. Decides what each connection is from the
set's printed values where it gives them, else the AISC connection database defaults (manuals/Connection_Database-AISC,
Connections_Defaults.csv and Parameters.csv), every assumed size flagged on the piece. Estimating geometry, not a
connection design: bolt rows are the database default for the beam (the rows that fit the web), not sized to the end
force, so light ends are priced heavy (flagged).

Places: a shear tab (code S1) at every beam end supported by a column or member; a gusset (code BR) at every brace
work point that frames into a beam or column (connections.brace_joints), with the brace bolts counted; a base plate under
every column stack that starts on a base (printed size from skel/columns.json, else the database's Column B plate for that
shape), with its column weld and anchor rods; the same plate with no anchor rods under a stack that starts on a steel member
(a bearing plate, flagged), and nothing under a stack that starts on neither (tools/supports.py); a closure cap on HSS column tops when config gives cap_t_in. Every supported end, stack
bottom or brace joint with nothing placed is listed with the reason in data/conn_reasons.json; splices are counted there
as a question, not placed, and stiffeners are placed only where a config key below says the set prints them.

config.json "connections": {"bolt_d_in": 0.75 (printed, else the database's), "tab_t_in": 0.375 (printed minimum plate),
"gusset_bolts": 4 (bolts per brace end, assumed; 2 to 8, the database table), "cap_t_in": 0.25 (HSS caps; none when
absent), "printed": [notes the plan follows, shown on every piece]}; config "units" and "sections" (metric sets: metric
size -> AISC size, as tools/connections.py and tools/estimate.py read it).
What the set prints goes in these optional keys of "connections" (a set without a key gets today's piece):
  "tab_rows": {"W16": 4, ...}  bolts by the supported beam's nominal depth (a printed table); a beam it does not list keeps
      the database rows, flagged. "tab_w_in": printed plate width. "tab_weld_in": printed fillet, both sides.
  "web_tab": {"stiffener_t_in": 0.5, "t_in": optional, "basis": "the detail"}  a beam end framing into the web of a W
      column whose web direction was read: the tab is extended from the web past the flange tips (tab width + (bf - tw)/2
      of the column) with a stiffener between the column flanges at its top and at its bottom.
  "gusset_by_brace": {"<brace size>": {"t_in": 0.75, "bolt_d_in": 1.0, "min_edges_in": {"lower": [on the beam or base
      plate, on the column], "upper": [..]}}}  printed gusset thickness per brace (a plate shared by two braces takes
      the thicker); the shape stays the database's, and an edge shorter than the printed minimum is flagged.
      "gusset_note": a line shown on every gusset (who supplies it, who designs it).
  "post_bearing": {"t_in": 0.5, "wider_in": 1.0, "stiffener_t_in": 0.25, "bolts": {"n": 2, "d_in": 0.75}, "basis": ..}
      the plate under a post that starts on a steel member: printed thickness, width = the wider of post and beam flange +
      wider_in, length along the beam from the database plate; a fitted stiffener pair in an I-shaped beam under the post
      (only on the side no beam frames in on).
  "flange_plates": [{"at": [[X_ft, Y_ft, Z_ft], ...], "into": "flange" | "web", "add_t_in": 0.125, "reach_ft": 8,
      "basis": ..}]  plates in the column at the flanges of the beam ends named by plan points (the nearest W column within
      reach of each point, its beam ends at that height framing into the flange or the web): thickness = the beam flange +
      add_t_in rounded up to 1/8 in, between the column flanges (both sides of the web for a beam into the flange); a plate
      level already there serves the next beam, and a point tied to no beam end is listed.
      A rule may add "past_tips_in": 1.5 and "taper": 2 (a plate at a web runs on past the flange tips and tapers to the beam
      flange: counted as that rectangle) and "perp_gap_in": 4 (a beam into the web beside the rule's continuity plates:
      its extended plate's stiffeners within that clear distance of one are not placed, the plates stand in).
  "moment_ends": {"marks": [[X_ft, Y_ft, Z_ft], ...], "add_t_in": 0.125, "reach_ft": 2, "basis": {"flange": .., "web": ..,
      "member": ..}, and the three rule keys above}  moment marks read off the plans. A mark ties to the one beam end it
      sits on (on the beam's line, ahead of the end by no more than reach_ft); a mark on no end or on two is listed. The
      end's support gives the case: into a column flange (continuity plates), into a column web (flange plates), onto a
      member (no plate). Each takes the plates of "flange_plates" by the same rule; every flange end, of both keys, is
      placed before any web end. The welded flanges are flagged on the tab and counted in one question, not in the welds.
A beam into the web of a brace joint's column, in the frame or square to it, keeps the extended plate without the stiffeners
(the joint's own plates govern; listed). A printed base plate text with a thickness but no full plan size keeps its
thickness on the database's plan size, flagged.
Reads data/model_members.json, data/supports.json, skel/columns.json. usage: python3 tools/conn_plan.py <set_dir>
"""
import collections
import csv
import json
import math
import os
import re
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build3d  # noqa: E402
import connections as C  # noqa: E402

DB = os.path.join(os.path.dirname(build3d.SHAPES))
PITCH, EDGE, FACE, TAB_W = 3.0, 1.5, 3.0, 4.5          # Parameters.csv: pitch, edges, bolt line to weld, tab width (in)
WELD = {0.25: 0.1875, 0.3125: 0.25, 0.375: 0.25, 0.4375: 0.3125, 0.5: 0.3125, 0.5625: 0.375, 0.625: 0.4375, 0.75: 0.5, 1.0: 0.625}
GUSSET = {2: (0.375, 12, 8), 3: (0.375, 12, 11), 4: (0.375, 12, 14), 5: (0.5, 14, 17), 6: (0.5, 14, 20), 7: (0.625, 16, 23),
          8: (0.625, 16, 26)}                           # Parameters.csv 'Gusset by bolts in the brace': t, width, length (in)
FAMILY = {"W": "W", "M": "W", "S": "W", "HP": "W", "HSS": "HSS", "C": "C", "MC": "C"}
XY = lambda x, y: (round(x, 1), round(y, 1))           # plan key, as tools/supports.py groups column stacks


def inch(s):
    """'1-1/2"' -> 1.5, '2\'-8"' -> 32, '9"' -> 9, '15/16' -> 0.9375, '0.75' -> 0.75; None when not a length."""
    s = (s or "").replace("”", '"').replace("’", "'").replace("″", '"').strip().rstrip('"').strip()
    ft, _, rest = s.rpartition("'") if "'" in s else ("", "", s)
    rest = rest.strip().lstrip("-").strip()
    m = re.fullmatch(r"(?:(\d+(?:\.\d+)?)(?:[\s-]+(\d+/\d+))?|(\d+/\d+))?", rest)
    if not m or not (ft.strip() or any(m.groups())) or (ft.strip() and not ft.strip().isdigit()):
        return None
    return int(ft.strip() or 0) * 12 + float(m.group(1) or 0) + float(Fraction(m.group(2) or m.group(3) or "0"))


def plate_dims(text, metric=False):
    """'PL 3/4" x 9" x 1\'-2"', 'PL1-1/2x20x2\'-8"', 'BASE PL 14" x 14" x 3/4"' -> (t, B, N) in: the smallest value is the
    thickness, the others keep their printed order; notes after a comma or '(' are dropped; metric mm -> in. None when it
    does not read as three lengths."""
    body = re.split(r"[,(·]", text or "")[0]
    body = re.sub(r"(?i)\b(?:base|cap)\s+pl(?:ate)?\b", "", body)
    body = re.sub(r"(?i)^\s*PL\s*", "", body.strip())
    parts = [inch(p) for p in re.split(r"\s*[xX×]\s*", body.strip())]
    if len(parts) != 3 or None in parts or min(parts) <= 0:
        return None
    if metric:
        parts = [p / 25.4 for p in parts]
    i = parts.index(min(parts))
    return tuple([parts[i]] + parts[:i] + parts[i + 1:])


def plate_t(text, metric=False):
    """Thickness (in) of a plate text that gives no full plan size: 'PL 2-1/2" x 17" x VARIES', 'PL 2" (plan size not
    printed)' -> 2.5, 2. None when the text does not start with a thickness, or a later length is not larger than it."""
    body = re.sub(r"(?i)^\s*(?:(?:base|cap)\s+)?PL(?:ATE)?\s*", "", re.split(r"[,(·]", text or "")[0])
    parts = re.split(r"\s*[xX×]\s*", body.strip())
    m = re.match(r"\d+/\d+|\d+(?:\.\d+)?(?:[\s-]+\d+/\d+)?", parts[0])
    t = inch(m.group(0)) if m else None
    t = t / 25.4 if t and metric else t
    rest = [v / 25.4 if metric else v for v in map(inch, parts[1:]) if v]
    if not t or t > 4 or any(v <= t for v in rest):        # ponytail: over 4 in is read as a plan size, not a thickness
        return None
    return t


def anchors_of(text):
    """(count, diameter in) from anchor text: '4-3/4"Ø', '(8) 1-1/4"Ø', '4 x 1" anchor rods', '1-1/4" DIA A.R.'; (None, None)."""
    t = (text or "").replace("”", '"').replace("″", '"')
    num = r"\d+\s*-\s*\d+/\d+|\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?"
    m = re.search(rf"(?:\((\d+)\)|(\d+)\s*[xX×]|(\d+)\s*-)?\s*({num})\s*\"?\s*(?:Ø|DIA\b|ANCHOR|ROD|A\.?R\.?|A\.?B\.?)", t, re.I)
    n = d = None
    if m:
        n, d = m.group(1) or m.group(2) or m.group(3), m.group(4)
        if m.group(3) and int(m.group(3)) < 4:         # '1-1/4"' read as count 1 and 1/4: a mixed number, not a count
            d, n = f"{m.group(3)}-{d}", None
        n, d = (int(n) if n else None), inch(d.replace(" ", "-") if re.fullmatch(r"\d+\s+\d+/\d+", d) else d)
    lead = re.match(r"\s*\(?(\d+)\)?\s*(?:-\s*[A-Z]|ANCHORS?\b|RODS?\b)", t, re.I)     # '2 ANCHORS HAS Ø3/4"', '4-HAS-V-36 3/4"Ø': the count leads
    if lead:
        n = int(lead.group(1))
        if m and m.start(4) == lead.start(1):          # the count is not also the diameter
            d = None
    if d is None or d > 4:                             # 'Ø3/4"' has the symbol first; in 'V-36 3/4"Ø' the 36 is a grade, not inches
        sym = re.search(rf"Ø\s*({num})", t) or re.search(r"(\d+/\d+|\d+(?:\.\d+)?)\s*\"?\s*(?:Ø|DIA\b)", t, re.I)
        d = inch(sym.group(1).replace(" ", "-")) if sym else None
    return n, d


def embed_of(text):
    """Printed embedment in inches from anchor text ('33" embed', "embed 1'-0\"", '4" MIN. EMBED', 'embed 7" min'), or None."""
    t = (text or "").replace("\u201d", '"').replace("\u2033", '"')
    length = r"(\d+)\s*'\s*-?\s*(\d+(?:\.\d+)?)?\s*\"?|(\d+(?:\.\d+)?)\s*\""
    m = re.search(rf"(?:{length})\s*(?:MIN\.?\s*)?EMBED", t, re.I) or re.search(rf"EMBED\w*\.?\s*(?:{length})", t, re.I)
    if not m:
        return None
    ft, inches, only_in = m.groups()[:3]
    return float(only_in) if only_in else int(ft) * 12 + float(inches or 0)


def defaults():
    """{(shape as build3d.norm writes it, code): row} from Connections_Defaults.csv."""
    rows = list(csv.reader(open(os.path.join(DB, "Connections_Defaults.csv"), encoding="utf-8")))
    head = rows[3]
    return {(build3d.norm(r[1]), r[4]): dict(zip(head, r)) for r in rows[4:] if len(r) > 4}


def ends_at(beams, X, Y, Z, reach=2.0, off=0.25, dz=1.5):
    """Beam ends a plan mark sits on: the mark lies on the beam's line (within off ft), ahead of the end by no more than reach ft
    (a mark is a paper size, drawn beside the joint on the member it marks), at that height (within dz ft).
    [(member name, "a" | "b")]: exactly one is a tie."""
    out = []
    for m in beams:
        for e, (p, q) in (("a", (m["p0"], m["p1"])), ("b", (m["p1"], m["p0"]))):
            run = math.hypot(q[0] - p[0], q[1] - p[1])
            if run < 1e-6 or abs(p[2] - Z) > dz:
                continue
            ux, uy = (q[0] - p[0]) / run, (q[1] - p[1]) / run
            if 0 < (X - p[0]) * ux + (Y - p[1]) * uy <= min(reach, run) and abs((Y - p[1]) * ux - (X - p[0]) * uy) <= off:
                out.append((m["name"], e))
    return out


def family(size):
    m = re.match(r"(HSS|MC|HP|W|M|S|C)\d", size or "")
    return FAMILY.get(m.group(1)) if m else None


def main(sd):
    J = lambda n: json.load(open(os.path.join(sd, n)))
    conf = J("config.json")
    cfg = conf.get("connections") or {}
    printed = cfg.get("printed") or []
    metric = conf.get("units") == "metric"
    old = os.path.join(sd, "data", "conn_plan.json")
    sections = conf.get("sections") or (json.load(open(old)).get("sections") if os.path.exists(old) else None) or {}
    aisc = lambda sz: build3d.norm(sections.get(sz) or sections.get(build3d.norm(sz)) or sz) if sz else None
    db, dims = defaults(), build3d.load_shapes()
    M, S = J("data/model_members.json"), J("data/supports.json")
    plan = {"gap_in": 0.5, "density_lb_ft3": 490, "sections": sections, "tabs": [], "joints": [], "base_plates": [], "splices": [],
            "end_plates": [], "caps": []}
    reasons, why = [], collections.Counter()

    def reason(member, end, text, key):
        reasons.append({"member": member, "end": end, "reason": text})
        why[key] += 1

    by_name = {m["name"]: m for m in M}
    rows_by, web_tab, tab_w = cfg.get("tab_rows") or {}, cfg.get("web_tab"), cfg.get("tab_w_in") or TAB_W
    col_ends = []                                                  # (tab, "flange" | "web", end height, column section, beam section)
    for m in (m for m in M if m["kind"] == "beam"):
        size = aisc(m.get("size"))
        fam = family(size)
        row = db.get((size, f"{fam}-S1")) if fam else None
        for e in "ab":
            sup = (S.get(m["name"]) or {}).get(e) or {}
            if sup.get("kind") not in ("column", "member"):
                reason(m["name"], e, f"end not on a support ({sup.get('kind') or 'no support found'})", f"end not on a support ({sup.get('kind') or 'none'})")
                continue
            if not row:
                reason(m["name"], e, "unsized" if not size else f"{size}: not a W, HSS or channel beam in the connection database (no shear tab)",
                       "unsized" if not size else "shape not in the database's S1 rows")
                continue
            n = int(float(row["Rows n"] or 2))
            rflag = f"database {fam}-S1 default: {n} rows (the rows that fit the web, not sized to the end force)"
            nom = size.split("X")[0]
            if nom in rows_by:
                n, rflag = int(rows_by[nom]), f"printed table: {int(rows_by[nom])} bolts for a {nom} (config tab_rows)"
            elif rows_by:
                rflag += f"; {nom} is not in the printed table"
            t = max(inch(row["Plate / angle t"]) or 0.375, cfg.get("tab_t_in") or 0)
            col = by_name.get(sup["support"]) if sup.get("kind") == "column" else None
            cs = dims.get(aisc(col.get("size")) or "") if col else None
            reach, into = 0.0, None                                   # a W column, its web direction read: into its flange or its web
            p, q = (m["p0"], m["p1"]) if e == "a" else (m["p1"], m["p0"])
            if cs and cs["type"] == "W" and not any("web direction not read" in f for f in col.get("flags") or []):
                run = math.hypot(q[0] - p[0], q[1] - p[1]) or 1e-9
                into = "flange" if abs(q[0] - p[0] if col.get("web") == "x" else q[1] - p[1]) / run > 0.7 else "web"      # as connections.face_offset
            if into == "web" and web_tab is not None:                 # the tab starts at the web
                reach, t = round((cs["bf"] - cs["tw"]) / 2, 3), web_tab.get("t_in") or t
            bolt = cfg.get("bolt_d_in") or inch(row["Bolt dia"]) or 0.75
            weld = cfg.get("tab_weld_in") or WELD.get(t)
            tab = {"member": m["name"], "end": e, "support": sup["support"], "t_in": t, "w_in": tab_w + reach, "L_in": PITCH * n,
                   "bolts": n, "bolt_d_in": bolt, "rows": n, "lines": 1, "pitch_in": PITCH, "bolt_from_face_in": FACE,
                   "weld_in": weld or 0.25, "weld_basis": f"printed: {weld} in fillet both sides (config tab_weld_in)" if cfg.get("tab_weld_in")
                   else f"database: {weld} in fillet both sides for a {t} in plate" if weld
                   else f"assumed 1/4 in fillet: {t} in plate not in the database weld table",
                   "flags": [rflag] + printed}
            if reach:
                why_ = web_tab.get("basis") or "config web_tab"
                tab.update(reach_in=reach, flags=[rflag, f"extended shear plate at a column web: the tab width {tab_w:g} in + {reach:g} in from "
                                                  f"the web to the flange tips of {aisc(col.get('size'))} ({why_})"] + printed)
                st = web_tab.get("stiffener_t_in")
                if st:
                    z = round(PITCH * n / 2 + st / 2, 3)
                    tab["column_plates"] = {"kind": "stiffeners", "into": "web", "t_in": st, "w_in": reach, "L_in": round(cs["d"] - 2 * cs["tf"], 3),
                                            "z_in": [z, -z], "flags": [f"stiffener at the top and at the bottom of the extended shear plate, "
                                                                       f"between the column flanges ({why_}); clips not deducted"] + printed}
            plan["tabs"].append(tab)
            if into and size in dims:
                col_ends.append((tab, into, p[2], cs, dims[size]))

    hits = []                                                      # plates at the beam flanges, in the column: (column end, rule, basis, tie)
    for rule in sorted(cfg.get("flange_plates") or [], key=lambda r: r["into"] != "flange"):     # a plan point names the column
        why_ = rule.get("basis") or "config flange_plates"
        for X, Y, Z in rule["at"]:
            d, name = min(((math.dist(by_name[t["support"]]["p0"][:2], (X, Y)), t["support"]) for t, _, z, _, _ in col_ends if abs(z - Z) < 1.5),
                          default=(9e9, None))
            got = [h for h in col_ends if h[0]["support"] == name and h[1] == rule["into"] and abs(h[2] - Z) < 1.5 and d <= (rule.get("reach_ft") or 8)]
            if not got:
                reason(f"point {X:g}, {Y:g}, {Z:g}", "", f"flange plates ({why_}): no beam end into a column {rule['into']} within reach of the point",
                       "flange plates: a plan point tied to no beam end")
            hits += [(h, rule, why_, f"tied to the column nearest the plan point {X:g}, {Y:g}") for h in got]
    me, marked, welded = cfg.get("moment_ends") or {}, collections.defaultdict(list), []     # a plan mark names the beam end it sits on
    for X, Y, Z in me.get("marks") or []:
        got = ends_at([m for m in M if m["kind"] == "beam"], X, Y, Z, me.get("reach_ft") or 2.0)
        if len(got) == 1:
            marked[got[0]].append(f"{X:g}, {Y:g}")
        else:
            reason(f"point {X:g}, {Y:g}, {Z:g}", "", f"moment mark on {len(got) or 'no'} beam end{'' if len(got) == 1 else 's'}: not tied, nothing placed",
                   "moment mark tied to no single beam end")
    for (name, e), pts in marked.items():                          # the case is where the end frames: a column flange, a column web, a member
        tab = next((t for t in plan["tabs"] if t["member"] == name and t["end"] == e), None)
        h = next((h for h in col_ends if h[0] is tab), None)
        case = h[1] if h else "member" if tab and ((S.get(name) or {}).get(e) or {}).get("kind") == "member" else None
        if not case:
            reason(name, e, "moment mark on an end with no shear tab, or on a column that is not a W with its web direction read: nothing placed",
                   "moment mark on an end that takes no plate")
            continue
        why_, where = (me.get("basis") or {}).get(case) or "config moment_ends", f"moment mark at {' and '.join(pts)}"
        tab["flags"] = tab["flags"] + [f"moment connection, beam into a {'column ' if h else ''}{case} ({why_}; {where}): flanges welded full penetration "
                                       "top and bottom, not in the fillet weld count"]
        welded.append((dims.get(aisc(by_name[name].get("size")) or "") or {}).get("bf", 0))
        if h:
            hits.append((h, me, why_, where))
    taken = []                                                     # (column, beam or None = both sides of the web, height, printed gap, thickness)
    for (tab, into, z, cs, bs), rule, why_, where in sorted(hits, key=lambda x: x[0][1] != "flange"):       # every flange end before any web end
        name, add = tab["support"], rule.get("add_t_in", 0)
        tp = math.ceil((bs["tf"] + add - 1 / 64) * 8) / 8          # up to 1/8 in; a 0.63 flange is 5/8
        zs, who = [], tab["member"] if into == "web" else None
        for zz in (bs["d"] / 2 - bs["tf"] / 2, bs["tf"] / 2 - bs["d"] / 2):      # a plate already at this height serves this beam too
            zp = z + (zz - bs["d"] / 2) / 12
            if not any(c == name and abs(zp - z2) < 0.125 and (w is None or who is None or w == who) for c, w, z2, _, _ in taken):
                taken.append((name, who, zp, rule.get("perp_gap_in"), tp))
                zs.append(round(zz, 3))
        if not zs and into == "web" and (tab.get("column_plates") or {}).get("kind") == "stiffeners" and tab.pop("column_plates", None):
            tab["flags"] = tab["flags"] + ["the column's continuity plates at the beam flanges stand in for the extended plate's stiffeners"]
        if zs:
            w, past = round((cs["bf"] - cs["tw"]) / 2, 3), "; the part past the flange tips and its taper are not counted" if into == "web" else ""
            if past and rule.get("past_tips_in") is not None:     # printed: on past the flange tips, then tapered to the beam flange
                w = round(w + rule["past_tips_in"] + (rule.get("taper") or 0) * max(0.0, (cs["d"] - 2 * cs["tf"] - bs["bf"]) / 2), 3)
                past = f"; {rule['past_tips_in']:g} in past the flange tips and a {rule.get('taper') or 0:g} to 1 taper to the beam flange (printed), counted as a rectangle"
            tab["column_plates"] = {
                "kind": "flange plates" if into == "web" else "continuity plates", "into": into, "t_in": tp, "w_in": w,
                "L_in": round(cs["d"] - 2 * cs["tf"], 3), "z_in": zs,
                "flags": [f"plate at each beam flange between the column flanges, t = the beam flange {bs['tf']:g} + {add:g} in "
                          f"rounded up to 1/8 in ({why_}); {where}" + past] + printed}
    for tab, into, z, cs, bs in col_ends:                          # a web end beside continuity plates: within the printed gap they stand in
        cp = tab.get("column_plates") or {}
        near = [(z2, g, t2) for c, w, z2, g, t2 in taken if c == tab["support"] and w is None and g] if cp.get("kind") == "stiffeners" else []
        keep = [zz for zz in cp.get("z_in") or []                  # the gap runs from the extended plate's edge to the face of the plate
                if all(abs(z + (zz - bs["d"] / 2) / 12 - z2) * 12 - (t2 - cp["t_in"]) / 2 > g for z2, g, t2 in near)]
        if near and len(keep) < len(cp["z_in"]):
            tab["flags"] = tab["flags"] + [f"beside the column's continuity plates: {len(cp['z_in']) - len(keep)} of the extended plate's stiffeners lie within "
                                           f"{near[0][1]:g} in of one and are not placed, {len(keep)} kept (printed rule)"]
            reason(tab["member"], tab["end"], f"web end beside continuity plates: {len(cp['z_in']) - len(keep)} stiffeners within the printed gap, not placed",
                   "web end beside continuity plates: stiffeners within the printed gap not placed")
            if keep:
                cp["z_in"] = keep
            else:
                del tab["column_plates"]

    braces = [m for m in M if m["kind"] == "brace"]
    beams, cols = [m for m in M if m["kind"] == "beam"], [m for m in M if m["kind"] == "column"]
    depth = lambda sz: (dims.get(aisc(sz) or "", {}).get("d") or 10) / 12
    nb = int(cfg.get("gusset_bolts") or 4)
    use = min(max(nb, 2), 8)
    gt, gw, gl = GUSSET[use]
    gflag = f"gusset per database 'Gusset by bolts in the brace': {use} bolts per brace end assumed (PL{gt} x {gw} x {gl} in)" + \
        ("" if use == nb else f"; {nb} configured is outside the table (2 to 8)")
    bolt_d = cfg.get("bolt_d_in") or 0.75
    gmap, gnote = cfg.get("gusset_by_brace") or {}, [cfg["gusset_note"]] if cfg.get("gusset_note") else []
    for k, j in enumerate(C.brace_joints(braces, beams, cols, depth)):
        if not j.get("beam") and not j.get("column"):
            for b in j["braces"]:
                reason(b["member"], b["end"], "brace end frames into no beam or column: no gusset", "brace end frames into nothing")
            continue
        got, jd = {}, bolt_d                                          # printed thickness by brace size (config gusset_by_brace)
        for b in j["braces"]:
            bm = by_name[b["member"]]
            g = gmap.get(bm.get("size")) or {}
            if g.get("t_in"):
                b["t_in"], got[bm["size"]], jd = g["t_in"], g["t_in"], g.get("bolt_d_in") or jd
                low = (bm["p0"][2] <= bm["p1"][2]) == (b["end"] == "a")          # this end is the brace's lower end
                if (g.get("min_edges_in") or {}).get("lower" if low else "upper"):
                    b["min_edges_in"] = g["min_edges_in"]["lower" if low else "upper"]
        gflags = [gflag] + [f"gusset thickness printed for {sz}: {t:g} in (config gusset_by_brace), in place of the database's {gt:g} in; "
                            "shape and bolt count stay the database's" for sz, t in sorted(got.items())] + gnote
        plan["joints"].append(dict(j, id=f"K{k:03d}", t_in=gt, lap_in=gl, edge_in=EDGE, weld_in=WELD.get(max(got.values(), default=gt), 0.25),
                                   brace_bolts=use, bolt_d_in=jd, weld_basis="database weld for the gusset thickness", flags=gflags + printed))

    for in_frame, j in ((f, j) for f in (True, False) for j in plan["joints"]):      # a beam into the web of a brace joint's column: the
        cj, b0 = by_name.get(j.get("column")), by_name[j["braces"][0]["member"]]      # joint's own detail, not the gravity stiffeners (a
        fx, fy = b0["p1"][0] - b0["p0"][0], b0["p1"][1] - b0["p0"][1]                 # corner column: in one frame, square to the other)
        for tab, into, z, _, _ in col_ends if cj else []:
            m = by_name[tab["member"]]
            mx, my = m["p1"][0] - m["p0"][0], m["p1"][1] - m["p0"][1]
            if (tab.get("column_plates") or {}).get("kind") == "stiffeners" and math.dist(by_name[tab["support"]]["p0"][:2], cj["p0"][:2]) < 0.75 \
                    and abs(z - j["wp"][2]) < 2.5 and (abs(mx * fx + my * fy) > 0.9 * math.hypot(mx, my) * math.hypot(fx, fy)) == in_frame:
                del tab["column_plates"]
                if in_frame:
                    tab["flags"] = tab["flags"] + ["at a brace joint, in the frame: the frame's own detail governs, the extended plate's stiffeners are not placed"]
                    reason(tab["member"], tab["end"], "frame beam into the web of its brace joint's column: stiffeners per the frame's own detail, not placed",
                           "frame beam at a brace joint: stiffeners not placed")
                else:                                               # the joint's stiffener plates, top and bottom, take the beam square to the frame
                    tab["flags"] = tab["flags"] + ["at a brace joint, square to the frame: the joint's own plates stand in, the extended plate's stiffeners are not placed"]
                    reason(tab["member"], tab["end"], "beam square to the frame into the web of a brace joint's column: the joint's plates stand in, stiffeners not placed",
                           "beam square to the frame at a brace joint: stiffeners not placed")

    sched, pb = J("skel/columns.json"), cfg.get("post_bearing") or {}
    marks = {b["mark"]: b for b in sched.get("base_plates") or [] if b.get("mark")}
    bottom, top = {}, {}
    for c in cols:
        lo, hi = (c["p0"], c["p1"]) if c["p0"][2] <= c["p1"][2] else (c["p1"], c["p0"])
        key = XY(*lo[:2])
        if key not in bottom or lo[2] < bottom[key][1][2]:
            bottom[key] = (c, lo)
        if key not in top or hi[2] > top[key][1][2]:
            top[key] = (c, hi)
    by_xy = {}                                                     # per plan point, the record of the lowest piece
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    for x in sched.get("columns") or []:
        if not (num(x.get("X_ft")) and num(x.get("Y_ft"))):
            continue
        z = min((p.get("z0_ft") for p in x.get("pieces") or [] if num(p.get("z0_ft"))), default=math.inf)
        key = XY(round(x["X_ft"], 3), round(x["Y_ft"], 3))
        if key not in by_xy or z < by_xy[key][0]:
            by_xy[key] = (z, x)
    for key, (c, lo) in bottom.items():
        sa = (S.get(c["name"]) or {}).get("a") or {}                 # tools/supports.py: where the stack starts
        on_steel = sa.get("kind") in ("member", "column")
        if sa.get("kind") == "free":
            reason(c["name"], "base", "column starts up in the framing with no member under it and no base plate in the set: nothing placed",
                   "column start on neither a base nor a member: nothing placed")
            continue
        rec = (by_xy.get(key) or (None, {}))[1]
        bp = rec.get("base_plate") or {}
        mrow = marks.get(bp.get("mark")) or {}
        txt = next((t for t in (bp.get("size_printed"), mrow.get("size_printed")) if plate_dims(t, metric)), None)
        size = aisc(c.get("size")) or ""
        rod_txt = rec.get("anchor_rods") or mrow.get("anchors") or ""
        if txt:
            t, b_, n_ = plate_dims(txt, metric)
            basis = f"{bp.get('mark') or 'base plate'} {txt} (printed)"
            row = db.get((size, "Column B"))
        else:
            row = db.get((size, "Column B"))
            got = row and plate_dims(row["Material (per end / per piece)"])
            if not got:
                reason(c["name"], "base", f"no printed base plate and {size or 'unsized'} not in the database", "base plate: none printed, shape not in the database")
                continue
            t, b_, n_ = got
            basis = f"database Column B for {size}: {row['Options used']} (no printed size{', mark ' + bp['mark'] if bp.get('mark') else ''})"
            rod_txt = rod_txt or row["Material (per end / per piece)"]
            loose = next((x for x in (bp.get("size_printed"), mrow.get("size_printed")) if plate_t(x, metric)), None)
            if loose:                                                # a thickness printed with no full plan size
                t = plate_t(loose, metric)
                basis = (f"{bp.get('mark') or 'base plate'} {loose}: printed thickness {t:g} in on the database's plan size for {size} "
                         f"({b_:g} x {n_:g} in; the print gives no full plan size)")
        n_rod, d_rod = anchors_of(rod_txt)
        s = dims.get(size) or {}
        more = {}
        if on_steel and pb.get("t_in") and not txt:                 # the set's printed bearing plate under a post on steel
            sm = by_name.get(sa.get("support")) or {}
            ss = dims.get(aisc(sm.get("size")) or "") or {}
            t, wide = pb["t_in"], ""
            if pb.get("wider_in") and s and ss:
                b_ = max(s["d"], s["bf"], ss["bf"]) + pb["wider_in"]
                wide = f", width = the wider of post and beam flange + {pb['wider_in']:g} in"
            basis = (f"bearing plate {t:g} in printed ({pb.get('basis') or 'config post_bearing'}){wide}; length along the beam {n_:g} in "
                     f"from the database plate for {size}")
            run = math.hypot(sm["p1"][0] - sm["p0"][0], sm["p1"][1] - sm["p0"][1]) if sm.get("kind") == "beam" else 0
            if run > 1e-6:
                more["axis"] = [round((sm["p1"][0] - sm["p0"][0]) / run, 6), round((sm["p1"][1] - sm["p0"][1]) / run, 6), 0.0]
                if pb.get("stiffener_t_in") and ss.get("kind") == "I":       # a pair fits an I-shaped beam only
                    more.update(support=sm["name"], stiffener_t_in=pb["stiffener_t_in"],
                                stiffener_flags=[f"stiffener each side of the web under the post ({pb.get('basis') or 'config post_bearing'})"] + printed)
            if pb.get("bolts"):
                more["bolts"] = pb["bolts"]
        sm = by_name.get(sa.get("support")) or {}                   # a plate under a post on a beam lies on the flange, along the beam
        run = math.hypot(sm["p1"][0] - sm["p0"][0], sm["p1"][1] - sm["p0"][1]) if on_steel and sm.get("kind") == "beam" else 0
        if run > 1e-6 and "axis" not in more:
            more["axis"] = [round((sm["p1"][0] - sm["p0"][0]) / run, 6), round((sm["p1"][1] - sm["p0"][1]) / run, 6), 0.0]
        if on_steel:                                                # a bearing plate on the member: its bolts are not anchor rods
            basis += f"; bearing plate on {sa.get('support')}: no anchor rods, its bolts to the member are " + \
                (f"counted as printed ({more['bolts']['n']} of {more['bolts']['d_in']:g} in)" if more.get("bolts") else "not counted")
        wl = 2 * (s.get("d", 0) + s.get("bf", 0)) if s else 0.0           # all around the column outline
        weld = (inch(row["Weld size"]) if row and row.get("Weld size") else None) or WELD.get(t, 0.375)
        plan["base_plates"].append({"column": c["name"], "N_in": n_, "B_in": b_, "t_in": t,
                                    "anchors": None if on_steel else {
                                        "n": n_rod or 4, "d_in": d_rod or 0.75, "embed_in": embed_of(rod_txt) or 12.0, "edge_in": 1.5,
                                        "basis": basis + ("" if n_rod and d_rod else "; rod count or size assumed")
                                        + ("; embedment printed" if embed_of(rod_txt) else "; embedment assumed")},
                                    "weld_in": weld, "weld_L_in": round(wl, 1), "weld_basis": "column to base plate all around (database weld size)",
                                    "flags": [basis] + printed, **more})
    if cfg.get("cap_t_in"):
        for key, (c, hi) in top.items():
            s = dims.get(aisc(c.get("size")) or "")
            if s and (aisc(c.get("size")) or "").startswith("HSS"):
                plan["caps"].append({"column": c["name"], "w_in": s["bf"], "L_in": s["d"], "t_in": cfg["cap_t_in"],
                                     "flags": [f"HSS closure plate {cfg['cap_t_in']} in (config, printed note)"] + printed})

    stacks = collections.Counter(XY(*min((c["p0"], c["p1"]), key=lambda q: q[2])[:2]) for c in cols)
    questions = [f"column splices: {sum(n - 1 for n in stacks.values() if n > 1)} piece joints in stacks (not placed: splice details)",
                 "beam stiffeners and other typical parts are not placed (count them from the typical details)"
                 if not any(cfg.get(k) is not None for k in ("web_tab", "post_bearing", "flange_plates")) else
                 "stiffeners are placed only where a printed detail is configured (web_tab, post_bearing, flange_plates); other typical parts "
                 "are not placed (count them from the typical details)"] + \
        [f"{n} {k}" for k, n in sorted(why.items())] + \
        ([f"moment connections: {len(welded)} beam ends with flanges welded full penetration top and bottom ({sum(welded) * 2 / 12:.0f} ft of "
          "flange width), not in the fillet weld count"] if welded else [])
    json.dump(plan, open(old, "w"), indent=0)
    json.dump({"no_tab": reasons, "counts": dict(why), "questions": questions}, open(os.path.join(sd, "data", "conn_reasons.json"), "w"), indent=0)
    print({k: len(v) for k, v in plan.items() if isinstance(v, list)}, "| nothing placed, by reason:", dict(why))
    print("printed base plates:", sum("(printed)" in b["flags"][0] for b in plan["base_plates"]), "of", len(plan["base_plates"]))
    return plan


if __name__ == "__main__":
    assert inch('1-1/2"') == 1.5 and inch("2'-8\"") == 32 and inch('9"') == 9 and inch("3/4") == 0.75 and inch("1 1/4") == 1.25
    assert inch("15/16") == 0.9375 and inch("0.75") == 0.75 and inch("see plan") is None
    assert plate_dims('PL 3/4" x 9" x 1\'-2"') == (0.75, 9, 14) and plate_dims("PL1-1/2x20x2'-8\" base plate") == (1.5, 20, 32)
    assert plate_dims('BASE PL 14" x 14" x 3/4"') == (0.75, 14, 14) and plate_dims("PL25x350x350", metric=True)[0] == 25 / 25.4
    assert anchors_of('4-3/4"Ø (STD)') == (4, 0.75) and anchors_of('(8) 1-1/4"Ø') == (8, 1.25) and anchors_of('4 x 1" anchor rods') == (4, 1.0)
    assert anchors_of('1-1/4" DIA A.R.') == (None, 1.25)
    main(os.path.abspath(sys.argv[1]))
