"""Frame estimate workbook for any set (pass 4 for estimating: tonnage from the model, before connections).

Weights: lb/ft from the AISC shape table (sizes through build3d.norm; 2L = two angles; a W, C, MC, S or HP designation
not in the table takes its nominal lb/ft, flagged; joist girders such as 44G8N8.5K are counted, not weighed) times the
work-point length (member end to member end in the model, not cut length). Unsized
members weigh nothing and are listed with their length. Joists (data/joists.json) are counted by designation and
length, not weighed (priced by the joist supplier). When data/connections.json exists (tools/connections.py), its plates are
added by kind (Plates sheet) with bolt, anchor rod and weld counts; the misc add applies to the frame only. When
data/misc_estimate.json exists (tools/misc_steel.py), every row goes on the Misc sheet and the Summary adds the explicit misc
weight to the counted total, with rows by guide tab (rows, qty in the tab's unit, lb; Stairs qty each by part). Weight per tab:
total_lb (Manual Entry, Plate, Grating), total_lbs (Bent Plate), lb (Rail); Stairs and Bolts & Studs are priced each (no
weight); Note Only rows (by others, or a category not present) are listed, not counted (a by-others rail shows its lb). The
explicit misc and the misc add may overlap: a Summary note says so and the user decides.

Reads data/model_members.json, data/not_counted.json, data/joists.json and data/misc_estimate.json (optional), skel/*.json and verify/*.json
(questions) and config.json "estimate": {"name": "<file stem>", "title": str, "levels": {level: category label},
"misc_add": 0.20 (share of frame tonnage for misc not taken off), "misc_add_on": false (default: the allowance is
not added; a 0/1 cell on Assumptions turns it on), "assumptions": [[name, value, unit, basis]],
"questions": [str]}. Writes out/<name>_estimate.xlsx (formulas; recalc with tools/recalc39.py) and prints the Python
totals the formulas must reproduce (also written to check/estimate.json).
usage: python3 tools/estimate.py <set_dir>
"""
import collections
import csv
import glob
import json
import math
import os
import re
import sys

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build3d  # noqa: E402

FONT, BLUE, BOLD = Font(name="Arial", size=10), Font(name="Arial", size=10, color="0000FF"), Font(name="Arial", size=10, bold=True)
YELLOW = PatternFill("solid", fgColor="FFFF00")
STUDS = re.compile(r"\[(\d+)\]|\((\d+)\)|<(\d+)>")
CAMBER = re.compile(r"\bc\s*=\s*([^\s)]+)", re.I)
JOIST_GIRDER = re.compile(r"^\d+[VB]?G\d+N[\d.]+[KF]?$")     # e.g. 44G8N8.5K, 60VG12N8.4K, 48G8N13.2F: depth G spaces N load
KGM_TO_LBFT = 0.671969
PAIR_TAIL = re.compile(r"(WBB|LLBB|SLBB|LLV|SLV|BB|TT|B-B).*$")     # back-to-back orientation and any spacing after it
MISC_TABS = ("Manual Entry", "Plate", "Bent Plate", "Rail", "Stairs", "Grating", "Ladders", "Bolts & Studs", "Note Only")   # guide order
NO_WEIGHT = ("Stairs", "Ladders", "Bolts & Studs", "Note Only")     # priced each or by height, or not counted
STAIR_PARTS = ("tread", "landing", "flight")


def shapes():
    """{designation: lb/ft} from the AISC shape table."""
    out = {}
    for r in list(csv.reader(open(build3d.SHAPES, encoding="utf-8")))[3:]:
        if r[1] and r[5] not in ("", "-", "–"):
            out[r[1].upper()] = float(r[5])
    return out


def lbft(size, table, units="imperial", sections=None):
    """(lb/ft, basis) for a designation. A metric set's size goes through its sections map (metric -> AISC, as
    tools/connections.py uses it) first; a metric W/C/MC/S/HP not in the map takes its kg/m converted to lb/ft."""
    if not size:
        return None, "size not given"
    raw = re.sub(r"\s+", "", size.upper())
    via = (sections or {}).get(raw) or (sections or {}).get(size)
    s = build3d.norm(via or size)                # decimal HSS, round HSS and angle sizes to the table's spelling
    tag = f" via sections map ({raw} -> {via})" if via else ""
    if JOIST_GIRDER.match(s):
        return None, "joist girder: priced by the joist supplier (counted, not weighed)"
    if s in table:
        return table[s], "AISC table" + tag
    m = re.match(r"2-?((?:L|C|MC)\d.*)$", PAIR_TAIL.sub("", s))      # two angles or channels; spacing written after them
    if m:
        parts = m.group(1).split("X")
        one = next(("X".join(parts[:k]) for k in (3, 2) if "X".join(parts[:k]) in table), None)
        if one:
            return 2 * table[one], f"AISC table (2 x {one})" + tag
    m = re.match(r"(W|C|MC|S|HP)\d+X([\d.]+)$", s)
    if m and units == "metric":
        return round(float(m.group(2)) * KGM_TO_LBFT, 3), "nominal kg/m converted to lb/ft: metric size not in the sections map (question)"
    if m:
        return float(m.group(2)), "nominal lb/ft from the designation: not in the AISC table (question)"
    return None, "not in the AISC table"


def misc_lb(r):
    """Weight, lb, of a misc estimate row (tools/misc_steel.py): each guide tab names it differently (total_lb, total_lbs, lb);
    None when not weighed or priced each. A Note Only rail keeps its lb: callers leave Note Only out of the count."""
    return next((r[k] for k in ("total_lb", "total_lbs", "lb") if r.get(k) is not None), None)


def misc_summary(misc, n):
    """[(label, rows, qty or None, lb or None, formula filter on the Misc sheet with n rows)]: one per guide tab, Stairs by part."""
    out = []
    for t in sorted({x["tab"] for x in misc}, key=lambda t: (MISC_TABS.index(t) if t in MISC_TABS else len(MISC_TABS), t)):
        parts = [None] if t != "Stairs" else sorted({x.get("part") or "" for x in misc if x["tab"] == t},
                                                     key=lambda p: (STAIR_PARTS.index(p) if p in STAIR_PARTS else 9, p))
        for p in parts:
            sel = [x for x in misc if x["tab"] == t and p in (None, x.get("part") or "")]
            units = {x.get("unit") for x in sel}
            unit = units.pop() if len(units) == 1 and None not in units else None
            hit = 'EXACT(Misc!$A$2:$A$%d,"%s")' % (n, t.replace('"', '""')) + \
                ('*EXACT(Misc!$D$2:$D$%d,"%s")' % (n, p.replace('"', '""')) if p is not None else "")
            out.append((f"Misc: {t}" + (f": {p}" if p else "") + (f" (qty {unit})" if unit else "") + (" (not counted)" if t == "Note Only" else ""),
                        len(sel), sum(x.get("qty") or 0 for x in sel) if unit else None,
                        None if t in NO_WEIGHT else sum(misc_lb(x) or 0 for x in sel), hit))
    return out


def category(m, levels):
    if JOIST_GIRDER.match(build3d.norm(m.get("size") or "")):
        return "Joist girders (supplier: counted, not weighed)"
    if m["kind"] == "column":
        return "Columns: HSS" if (m.get("size") or "").startswith("HSS") else "Columns: W and other"
    if m["kind"] == "brace":
        return "Braces: vertical frames" if not m.get("level") else f"Braces: {levels.get(m['level'], m['level'])}"
    lv = m.get("level")
    return f"Beams: {levels.get(lv, lv)}" if lv else "Beams: elevation only"


def write_sheet(ws, header, rows, widths=None):
    ws.append(header)
    for c in ws[1]:
        c.font = BOLD
    for r in rows:
        ws.append([json.dumps(v) if isinstance(v, (dict, list)) else v for v in r])    # a structured value as text
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.font = FONT
    for i, w in enumerate(widths or [], 1):
        ws.column_dimensions[chr(64 + i) if i <= 26 else "A" + chr(64 + i - 26)].width = w


def questions(sd):
    """[(source, question)] from the skeleton readers, the region readers, the connection plan and misc steel."""
    out = []
    for f in sorted(glob.glob(os.path.join(sd, "skel", "*.json"))):
        for q in json.load(open(f)).get("questions") or []:
            out.append((os.path.basename(f)[:-5], q if isinstance(q, str) else q.get("question", json.dumps(q))))
    for f in sorted(glob.glob(os.path.join(sd, "verify", "p*.json"))):
        for q in json.load(open(f)).get("questions") or []:
            out.append((os.path.basename(f)[:-5], q if isinstance(q, str) else q.get("question", json.dumps(q))))
    cr = os.path.join(sd, "data", "conn_reasons.json")             # tools/conn_plan.py: what was not placed, and why
    if os.path.exists(cr):
        out += [("conn_plan", q) for q in json.load(open(cr)).get("questions") or []]
    mq = os.path.join(sd, "data", "misc_questions.json")           # tools/misc_steel.py: RFIs, reader questions, missing values, assumed values
    if os.path.exists(mq):
        q = json.load(open(mq))
        text = lambda r: r if isinstance(r, str) else r.get("question", json.dumps(r))
        out += [("misc rfi", f"{r['id']}: {r['question']}") for r in q.get("rfi") or []]
        out += [("misc", text(r)) for r in q.get("questions") or []]
        out += [("misc not given", f"{r['id']}: {r.get('missing')} not given") for r in q.get("not_given") or []]
        out += [("misc assumed", f"{a['name']} = {a['value']} {a.get('unit') or ''} (assumed, {a.get('source')}; {len(a.get('users') or [])} rows): confirm")
                for a in q.get("assumed") or []]
    return out


def main(sd):
    J = lambda n: json.load(open(os.path.join(sd, n)))
    conf = J("config.json").get("estimate") or {}
    name, levels = conf.get("name") or os.path.basename(sd).strip("_"), conf.get("levels") or {}
    on = 1 if conf.get("misc_add_on") else 0                       # user decision: off by default (the total is the explicit takeoff)
    assume = [["misc_add", conf.get("misc_add", 0.20), "share", "misc steel not taken off, as a share of frame tonnage (guide)"],
              ["misc_add_on", on, "0/1", "1 adds the misc allowance (misc_add x frame) to the total; 0 (default): the total is the explicit takeoff"]] + \
        [list(a) for a in conf.get("assumptions") or []]
    table, M = shapes(), J("data/model_members.json")
    units = J("config.json").get("units") or "imperial"
    plan = os.path.join(sd, "data", "conn_plan.json")              # metric sets: the metric -> AISC map connections use
    sections = J("config.json").get("sections") or (J("data/conn_plan.json").get("sections") if os.path.exists(plan) else None) or {}
    nc = J("data/not_counted.json") if os.path.exists(os.path.join(sd, "data", "not_counted.json")) else []
    nc = nc if isinstance(nc, list) else nc.get("rows") or []
    joists = (J("data/joists.json").get("joists") or []) if os.path.exists(os.path.join(sd, "data", "joists.json")) else []
    misc = J("data/misc_estimate.json") if os.path.exists(os.path.join(sd, "data", "misc_estimate.json")) else []
    wb = Workbook()
    wb.calculation.fullCalcOnLoad = True

    wa = wb.active
    wa.title = "Assumptions"
    write_sheet(wa, ["Name", "Value", "Unit", "Basis"], assume, [18, 14, 8, 100])
    for r in range(2, len(assume) + 2):
        wa.cell(r, 2).font, wa.cell(r, 2).fill = BLUE, YELLOW
    wa.append([])
    wa.append(["Yellow cells are inputs. Weights use work-point length (member end to member end in the model), not cut length."])

    rows, tot = [], collections.defaultdict(lambda: [0, 0.0, 0.0])
    for m in M:
        w, basis = lbft(m.get("size"), table, units, sections)
        L = math.dist(m["p0"], m["p1"])
        src = m.get("src") if isinstance(m.get("src"), dict) else {}
        callout = src.get("callout") or ""
        st, cb = STUDS.search(callout), CAMBER.search(callout)
        cat = category(m, levels)
        flags = list(m.get("flags") or []) + ([basis] if not basis.startswith("AISC table") else [])
        rows.append([m["name"], cat, m["kind"], m.get("level") or "", m.get("size") or "", w, round(L, 3), None,
                     int(next(g for g in st.groups() if g)) if st else None, cb.group(1) if cb else None,
                     src.get("sheet", ""), src.get("id", src.get("mark", "")), src.get("verdict", ""), "; ".join(flags)])
        tot[cat][0] += 1
        tot[cat][1] += L
        tot[cat][2] += (w or 0) * L
    wm = wb.create_sheet("Members")
    write_sheet(wm, ["Member", "Category", "Kind", "Level", "Size", "lb/ft", "Length ft (WP)", "Weight lb", "Studs", "Camber",
                     "Sheet", "Source id", "Reader verdict", "Flags"], rows, [34, 30, 8, 16, 16, 8, 12, 12, 7, 8, 12, 16, 10, 80])
    n_mem = len(rows) + 1
    for r in range(2, n_mem + 1):
        wm.cell(r, 8).value = f'=IF(F{r}="",0,F{r}*G{r})'
        wm.cell(r, 8).number_format, wm.cell(r, 7).number_format, wm.cell(r, 6).font = "#,##0", "0.00", BLUE

    jl = collections.defaultdict(lambda: [0, 0.0])
    for j in joists:
        jl[j["designation"]][0] += 1
        jl[j["designation"]][1] += j["drawn_ft"]
    if joists:
        wj = wb.create_sheet("Joists")
        write_sheet(wj, ["Designation", "Count", "Length ft (drawn)", "Average ft"],
                    [[k, n, round(L, 1), round(L / n, 1)] for k, (n, L) in sorted(jl.items(), key=lambda kv: -kv[1][1])], [14, 8, 16, 12])

    uns = [m for m in M if not m.get("size")]
    wu = wb.create_sheet("Unsized")
    write_sheet(wu, ["Member", "Kind", "Level", "Length ft", "Note"],
                [[m["name"], m["kind"], m.get("level") or "", round(math.dist(m["p0"], m["p1"]), 2),
                  ((m.get("src") or {}).get("note") or "")[:160] if isinstance(m.get("src"), dict) else ""] for m in uns], [36, 8, 14, 10, 120])
    wn = wb.create_sheet("Not counted")
    write_sheet(wn, ["Item", "Why"], [[str(r.get("name") or r.get("id") or r.get("item") or "")[:80], r.get("why") or r.get("reason") or ""]
                                     for r in nc], [50, 100])
    unw = collections.defaultdict(lambda: [0, 0.0, ""])           # sized, not weighed (not joist girders): shown, asked
    for m, row in zip(M, rows):
        if m.get("size") and row[5] is None and not row[1].startswith("Joist girders"):
            u = unw[m["size"]]
            u[0] += 1
            u[1] += row[6]
            u[2] = row[13].split("; ")[-1]
    qrows = questions(sd) + [("estimate", q) for q in conf.get("questions") or []] + \
        [("estimate", f"{k}: {n} members, {L:.0f} ft not weighed ({why}): which section?") for k, (n, L, why) in sorted(unw.items())]
    cpath = os.path.join(sd, "data", "connections.json")          # tools/connections.py: plates, bolts, welds
    cj = json.load(open(cpath)) if os.path.exists(cpath) else None
    kinds = []
    if cj:
        wp = wb.create_sheet("Plates")
        write_sheet(wp, ["Plate", "Kind", "Member", "End", "t in", "Area in2", "Weight lb", "Flags"],
                    [[p["name"], p["kind"], p.get("member") or p.get("column") or "", p.get("end") or "", p.get("t_in"), p.get("area_in2"),
                      p.get("weight_lb"), "; ".join(p.get("flags") or [])[:300]] for p in cj["plates"]], [40, 14, 34, 6, 7, 10, 10, 100])
        kinds = sorted({p["kind"] for p in cj["plates"]})
        n_pl = len(cj["plates"]) + 1
        ww = wb.create_sheet("Welds")
        write_sheet(ww, ["Kind", "Fillet in", "Length ft"], [[w["kind"], w["size_in"], w["length_ft"]] for w in cj.get("weld_totals") or []], [26, 10, 12])
    n_mx = len(misc) + 1
    if misc:
        wx = wb.create_sheet("Misc")
        write_sheet(wx, ["Tab", "Id", "Category", "Part", "Description", "Size", "Unit", "Qty", "Length ft", "Weight lb", "Supply", "Design",
                         "Flag", "Source"],
                    [[x["tab"], x["id"], x.get("category") or "", x.get("part") or "", x.get("description") or "", x.get("size") or "",
                      x.get("unit") or "", x.get("qty"), x.get("length_ft"), misc_lb(x), x.get("supply") or "", x.get("design") or "",
                      x.get("flag") or "", x.get("source") or ""] for x in misc], [14, 22, 12, 9, 50, 18, 6, 9, 9, 10, 10, 10, 80, 80])
    msum = misc_summary(misc, n_mx)
    wq = wb.create_sheet("Questions")
    write_sheet(wq, ["From", "Question"], [list(q) for q in qrows], [16, 160])

    ws = wb.create_sheet("Summary", 0)
    ws.append([f"{conf.get('title') or name} steel estimate (frame model from the S-sheets; weights on work-point lengths)"])
    ws["A1"].font = BOLD
    ws.append([])
    ws.append(["Category", "Pieces", "Length ft", "Weight lb", "Tons"])
    cats = sorted(tot)
    for i, cat in enumerate(cats):
        r = 4 + i
        hit = f"EXACT(Members!$B$2:$B${n_mem},A{r})"                 # exact text: COUNTIF/SUMIF read * ? ~ as patterns
        ws.append([cat, f"=SUMPRODUCT(--{hit})", f"=SUMPRODUCT({hit}*Members!$G$2:$G${n_mem})",
                   f"=SUMPRODUCT({hit}*Members!$H$2:$H${n_mem})", f"=D{r}/2000"])
    r = 4 + len(cats)
    ws.append(["Frame total (counted)"] + ([f"=SUM(B4:B{r - 1})", f"=SUM(C4:C{r - 1})", f"=SUM(D4:D{r - 1})"] if cats else [0, 0, 0]) + [f"=D{r}/2000"])
    for i, k in enumerate(kinds):                                  # connection plates (tools/connections.py), by kind
        rr = r + 1 + i
        hit = 'EXACT(Plates!$B$2:$B$%d,"%s")' % (n_pl, k.replace('"', '""'))
        ws.append([f"Connections: {k}", f"=SUMPRODUCT(--{hit})", None, f"=SUMPRODUCT({hit}*Plates!$G$2:$G${n_pl})", f"=D{rr}/2000"])
    rc = r + len(kinds)                                             # last plate row (= r when there are none)
    if misc:
        ws.append(["Misc steel taken off (explicit)", None, None,
                   f'=SUMPRODUCT(NOT(EXACT(Misc!$A$2:$A${n_mx},"Note Only"))*Misc!$J$2:$J${n_mx})', f"=D{rc + 1}/2000"])
    rt = ws.max_row + 1
    ws.append(["Total counted (frame + connections + misc)" if misc else "Total counted (frame + connections)", None, None,
               f"=SUM(D{r}:D{rc})" + (f"+D{rt - 1}" if misc else ""), f"=D{rt}/2000"])
    ws.append(["Misc allowance (misc_add x frame, only when misc_add_on = 1)", None, None, f"=D{r}*Assumptions!$B$2*Assumptions!$B$3",
               f"=D{rt + 1}/2000"])
    bold = [3, r, rt]
    ws.append(['="Note: the misc allowance is "&IF(Assumptions!$B$3=1,"ON","OFF")&" (Assumptions misc_add_on); with misc taken off '
               'explicitly, turning it on may count misc twice"'])                # follows the toggle cell, not the config
    bold.append(ws.max_row)
    bold.append(ws.max_row + 1)
    ws.append(["Total with the misc allowance (equals the counted total while it is off)", None, None, f"=D{rt}+D{rt + 1}", f"=D{ws.max_row + 1}/2000"])
    ws.append(["Unsized members (not weighed)", len(uns), round(sum(math.dist(m["p0"], m["p1"]) for m in uns), 1), None, None])
    ws.append(["Sized, not weighed (not in the AISC table)", sum(n for n, _, _ in unw.values()), round(sum(L for _, L, _ in unw.values()), 1), None, None])
    if joists:
        ws.append(["Joists (counted, priced by the supplier)", sum(n for n, _ in jl.values()), round(sum(L for _, L in jl.values()), 1), None, None])
    if cj:
        ws.append(["Bolts (connections)", sum(b.get("n", 1) for b in cj.get("bolts") or []), None, None, None])
        ws.append(["Anchor rods", sum(a.get("n", 1) for a in cj.get("anchors") or []), None, None, None])
        ws.append(["Fillet weld length (ft, all sizes)", None, round(sum(w["length_ft"] for w in cj.get("weld_totals") or []), 1), None, None])
    if misc:
        ws.append(["Misc steel by guide tab (Misc sheet)", "Rows", "Qty", "Weight lb", "Tons"])
        bold.append(ws.max_row)
        for label, _, qty, lb, hit in msum:
            rr = ws.max_row + 1
            ws.append([label, f"=SUMPRODUCT(--{hit})", None if qty is None else f"=SUMPRODUCT({hit}*Misc!$H$2:$H${n_mx})",
                       None if lb is None else f"=SUMPRODUCT({hit}*Misc!$J$2:$J${n_mx})", None if lb is None else f"=D{rr}/2000"])
        ws.append(["Misc rows not weighed (lb not computed: see Flag)", sum(1 for x in misc if x["tab"] not in NO_WEIGHT and misc_lb(x) is None)])
    ws.append(["Questions for the RFI log", len(qrows)])
    for row in ws.iter_rows(min_row=4):
        for c in row:
            c.font = FONT
        row[2].number_format, row[3].number_format, row[4].number_format = "#,##0", "#,##0", "#,##0.0"
    for c in (c for b in bold for c in ws[b]):
        c.font = BOLD
    ws.column_dimensions["A"].width = 46
    for col in "BCDE":
        ws.column_dimensions[col].width = 13

    os.makedirs(os.path.join(sd, "out"), exist_ok=True)
    path = os.path.join(sd, "out", f"{name}_estimate.xlsx")
    wb.save(path)
    frame = sum(v[2] for v in tot.values()) / 2000
    conn = sum(p["weight_lb"] for p in cj["plates"]) / 2000 if cj else 0.0
    mx = sum(misc_lb(x) or 0 for x in misc if x["tab"] != "Note Only") / 2000
    print(path)
    for cat in cats:
        n, L, w = tot[cat]
        print(f"  {cat:40} {n:5d} pcs {L:9.0f} ft {w / 2000:8.1f} t")
    if cj:
        print(f"  connections {conn:.1f} t ({len(cj['plates'])} plates, {sum(b.get('n', 1) for b in cj.get('bolts') or [])} bolts, "
              f"{sum(a.get('n', 1) for a in cj.get('anchors') or [])} anchor rods)")
    for label, n, qty, lb, _ in msum:
        print(f"  {label:40} {n:5d} rows" + ("" if qty is None else f" qty {qty:,.1f}") + ("" if lb is None else f" {lb:,.0f} lb"))
    print(f"  frame {frame:.1f} t + connections {conn:.1f} t" + (f" + misc {mx:.1f} t" if misc else "") + f" = {frame + conn + mx:.1f} t; "
          f"misc allowance {'ON' if on else 'OFF'} ({assume[0][1]:g} x frame{f' = {frame * assume[0][1]:.1f} t' if on else ''}): "
          f"total {frame * (1 + assume[0][1] * on) + conn + mx:.1f} t | unsized {len(uns)} "
          f"({sum(math.dist(m['p0'], m['p1']) for m in uns):.0f} ft) | sized, not weighed {sum(n for n, _, _ in unw.values())} "
          f"{dict((k, v[0]) for k, v in unw.items())} | joists {len(joists)} | not counted {len(nc)} | questions {len(qrows)}")
    os.makedirs(os.path.join(sd, "check"), exist_ok=True)                 # the totals as data: tools/regress.py and tools/gate.py compare them
    json.dump({"frame_t": round(frame, 2), "connections_t": round(conn, 2), "misc_t": round(mx, 2), "misc_add_on": bool(on),
               "total_t": round(frame * (1 + assume[0][1] * on) + conn + mx, 2), "unsized": len(uns),
               "sized_not_weighed": sum(n for n, _, _ in unw.values()), "joists": len(joists), "not_counted": len(nc), "questions": len(qrows)},
              open(os.path.join(sd, "check", "estimate.json"), "w"), indent=1)
    return tot


if __name__ == "__main__":
    t = shapes()
    assert lbft("W14X74", t)[0] == 74.0 and lbft("2L5X5X1/2", t)[0] == 32.4 and lbft("HSS14X14X3/4", t)[0] == 130.33
    assert lbft(None, t)[0] is None and lbft("W14X999", t) == (999.0, "nominal lb/ft from the designation: not in the AISC table (question)")
    assert lbft("HSS5.5X5.5X3/8", t)[0] == 24.93 and lbft("44G8N8.5K", t)[0] is None
    assert lbft("2-C8X11.5 WBB", t)[0] == 23.0 and lbft("2-C8X11.5", t)[0] == 23.0 and lbft("2L5X5X1/2", t)[0] == 32.4
    assert lbft("2L5X5X1/2X3/8", t)[0] == 32.4 and lbft("2L5X5X1/2 LLBB 3/8", t)[0] == 32.4 and lbft("HSS12.75X0.375", t)[0] == 49.61
    assert lbft("W460X52", t, "metric") == (34.942, "nominal kg/m converted to lb/ft: metric size not in the sections map (question)")
    assert lbft("W460X52", t, "metric", {"W460X52": "W18X35"})[0] == 35.0 and lbft("60VG12N8.4K", t)[0] is None
    main(os.path.abspath(sys.argv[1]))
