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
bottom or brace joint with nothing placed is listed with the reason in data/conn_reasons.json; splices and stiffeners
are counted there as questions, not placed.

config.json "connections": {"bolt_d_in": 0.75 (printed, else the database's), "tab_t_in": 0.375 (printed minimum plate),
"gusset_bolts": 4 (bolts per brace end, assumed; 2 to 8, the database table), "cap_t_in": 0.25 (HSS caps; none when
absent), "printed": [notes the plan follows, shown on every piece]}; config "units" and "sections" (metric sets: metric
size -> AISC size, as tools/connections.py and tools/estimate.py read it).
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


def anchors_of(text):
    """(count, diameter in) from anchor text: '4-3/4"Ø', '(8) 1-1/4"Ø', '4 x 1" anchor rods', '1-1/4" DIA A.R.'; (None, None)."""
    t = (text or "").replace("”", '"').replace("″", '"')
    num = r"\d+\s*-\s*\d+/\d+|\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?"
    m = re.search(rf"(?:\((\d+)\)|(\d+)\s*[xX×]|(\d+)\s*-)?\s*({num})\s*\"?\s*(?:Ø|DIA\b|ANCHOR|ROD|A\.?R\.?|A\.?B\.?)", t, re.I)
    if not m:
        return None, None
    n = m.group(1) or m.group(2) or m.group(3)
    d = m.group(4)
    if m.group(3) and int(m.group(3)) < 4:             # '1-1/4"' read as count 1 and 1/4: a mixed number, not a count
        d, n = f"{m.group(3)}-{d}", None
    return (int(n) if n else None), inch(d.replace(" ", "-") if re.fullmatch(r"\d+\s+\d+/\d+", d) else d)


def defaults():
    """{(shape as build3d.norm writes it, code): row} from Connections_Defaults.csv."""
    rows = list(csv.reader(open(os.path.join(DB, "Connections_Defaults.csv"), encoding="utf-8")))
    head = rows[3]
    return {(build3d.norm(r[1]), r[4]): dict(zip(head, r)) for r in rows[4:] if len(r) > 4}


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
            t = max(inch(row["Plate / angle t"]) or 0.375, cfg.get("tab_t_in") or 0)
            bolt = cfg.get("bolt_d_in") or inch(row["Bolt dia"]) or 0.75
            weld = WELD.get(t)
            plan["tabs"].append({"member": m["name"], "end": e, "support": sup["support"], "t_in": t, "w_in": TAB_W, "L_in": PITCH * n,
                                 "bolts": n, "bolt_d_in": bolt, "rows": n, "lines": 1, "pitch_in": PITCH, "bolt_from_face_in": FACE,
                                 "weld_in": weld or 0.25, "weld_basis": f"database: {weld} in fillet both sides for a {t} in plate" if weld
                                 else f"assumed 1/4 in fillet: {t} in plate not in the database weld table",
                                 "flags": [f"database {fam}-S1 default: {n} rows (the rows that fit the web, not sized to the end force)"] + printed})

    braces = [m for m in M if m["kind"] == "brace"]
    beams, cols = [m for m in M if m["kind"] == "beam"], [m for m in M if m["kind"] == "column"]
    depth = lambda sz: (dims.get(aisc(sz) or "", {}).get("d") or 10) / 12
    nb = int(cfg.get("gusset_bolts") or 4)
    use = min(max(nb, 2), 8)
    gt, gw, gl = GUSSET[use]
    gflag = f"gusset per database 'Gusset by bolts in the brace': {use} bolts per brace end assumed (PL{gt} x {gw} x {gl} in)" + \
        ("" if use == nb else f"; {nb} configured is outside the table (2 to 8)")
    bolt_d = cfg.get("bolt_d_in") or 0.75
    for k, j in enumerate(C.brace_joints(braces, beams, cols, depth)):
        if not j.get("beam") and not j.get("column"):
            for b in j["braces"]:
                reason(b["member"], b["end"], "brace end frames into no beam or column: no gusset", "brace end frames into nothing")
            continue
        plan["joints"].append(dict(j, id=f"K{k:03d}", t_in=gt, lap_in=gl, edge_in=EDGE, weld_in=WELD.get(gt, 0.25), brace_bolts=use,
                                   bolt_d_in=bolt_d, weld_basis="database weld for the gusset thickness", flags=[gflag] + printed))

    sched = J("skel/columns.json")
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
        n_rod, d_rod = anchors_of(rod_txt)
        if on_steel:                                                # a bearing plate on the member: its bolts are not anchor rods
            basis += f"; bearing plate on {sa.get('support')}: no anchor rods, its bolts to the member are not counted"
        s = dims.get(size) or {}
        wl = 2 * (s.get("d", 0) + s.get("bf", 0)) if s else 0.0           # all around the column outline
        weld = (inch(row["Weld size"]) if row and row.get("Weld size") else None) or WELD.get(t, 0.375)
        plan["base_plates"].append({"column": c["name"], "N_in": n_, "B_in": b_, "t_in": t,
                                    "anchors": None if on_steel else {
                                        "n": n_rod or 4, "d_in": d_rod or 0.75, "embed_in": 12.0, "edge_in": 1.5,
                                        "basis": basis + ("" if n_rod and d_rod else "; rod count or size assumed") + "; embedment assumed"},
                                    "weld_in": weld, "weld_L_in": round(wl, 1), "weld_basis": "column to base plate all around (database weld size)",
                                    "flags": [basis] + printed})
    if cfg.get("cap_t_in"):
        for key, (c, hi) in top.items():
            s = dims.get(aisc(c.get("size")) or "")
            if s and (aisc(c.get("size")) or "").startswith("HSS"):
                plan["caps"].append({"column": c["name"], "w_in": s["bf"], "L_in": s["d"], "t_in": cfg["cap_t_in"],
                                     "flags": [f"HSS closure plate {cfg['cap_t_in']} in (config, printed note)"] + printed})

    stacks = collections.Counter(XY(*min((c["p0"], c["p1"]), key=lambda q: q[2])[:2]) for c in cols)
    questions = [f"column splices: {sum(n - 1 for n in stacks.values() if n > 1)} piece joints in stacks (not placed: splice details)",
                 "beam stiffeners and other typical parts are not placed (count them from the typical details)"] + \
        [f"{n} {k}" for k, n in sorted(why.items())]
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
