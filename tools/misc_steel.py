"""Misc steel from the fixed misc reader schema (misc/<label>.json), so a set needs no per-set misc code.
Built: grating (area re-measured from the plan hatch the reader cites, weight from the printed bar sizes) and the core:
line, polyline, outline, point and none items, in plan, frame ft or on an elevation; rails (category rail, part guard |
handrail | wall handrail | guard+handrail) through tools/rails.py; stairs (treads, landings, flights and a delegated item
with no size each on the Stairs tab, by others on Note Only with the same count; stringers and beams are members, a
delegated one with a size weighed and flagged); ladders; deck and outlines by area. Only a hatch row of a category other
than grating is listed in not_built (hatch is measured for grating only).
Stair treads: one line per flight from the lower walking surface (floor or landing) to the upper landing's walking surface,
so risers = treads + 1: checked as treads x going = plan run within half a going and (treads + 1) x rise = height within
half a riser; treads not given are inferred, ceil(height / MAX_RISER_IN) - 1 (flagged; none inferred is RFI); a dims
value that is not a number is RFI.
Sloped pieces (knee braces, kickers): a line in ft with Z at each end, or plan_pt with dz_ft per point, is drawn and weighed
at its true length; a steep piece that leans is kind brace (beam when no steeper than 45 deg, column when plumb).
Ladders (category ladder): a line bottom to top (Z from ft, or the level + dz_ft) or a none row with dims height_in; one
Ladders row priced by height (unit ft, qty the total, height_ft each), else each (unit ea, flagged); a cage (dims cage, or
the part's words) is flagged, never drawn; a line with Z, dims w_in and count 1 is drawn as side rails and rungs.
Areas: deck is Note Only SF (outline area, or dims w_in x len_in, x count; size the deck type; never weighed); an outline
of any other category is a plate when its size is PL or it has dims t_in (Plate tab, t x SF x 144 x 0.2836 lb, drawn as a
slab on the outline when one piece with Z); a grating outline with dims bar and cross_bar is a Grating row (SF x lb_sf,
no areas); anything else is a Note Only SF row listed in not_given. SF is the true area when the
outline's Z is known (a sloped level's planes, ft with Z, an elevation), else plan. A stair landing outline is priced
each and drawn as a 1 in slab.
Rails: size is the pipe (lb/ft from Shapes.csv); dims height_in and post_in (posts, or wall brackets, in plan), picket_in
and picket ('1/2 sq', '5/8 rd') when there are pickets, wall 'left' | 'right' (walking from the first point) on a wall
handrail; any of them, and any item's size, may name an assumed constant. A drawn rail missing one is RFI; a
by-others or count > 1 rail missing one keeps its LF and is listed in not_given. Rails are not member rows: a drawn
rail is one mesh per run; a by-others or count > 1 rail is measured the same way, not drawn.

Reads:
  config.json         pdf (hatch items only); optional misc_assumed {name: value} (the user's decision; overrides the
                      reader's assumed value)
  skel/grids.json     sheets [{page, view, sheet_box_pt, transform {X_ft, Y_ft}, owned_region_ft (null owns nothing)}];
                      grid_x / grid_y [{label, ft} or skewed {label, line {X_ft: [a, c]}} (X = a*Y + c)] for elevations
  skel/levels.json    levels [{name, tos_steel_ft}]
  misc/*.json         reader files: {reader, claims, elevations, assumed, items, not_present, questions}; items in the
                      fixed schema (count missing or null = 1; count applies per level); a hatch id is measured for one
                      item only; elevations [{view, page, facade (grid label), inside (a grid on the building side at
                      every marked grid: on a skewed facade the next grid in may cross it), pt_per_ft (printed scale),
                      offset (ft out of the facade line, or an assumed name), grid_marks [{label, x_pt}] (2+ stations),
                      datums [{name, y_pt, z_ft printed}]}]; an elev_pt row takes no dz_ft, and a piece seen end-on is
                      not a line (zero length stops the run)
  misc/prelist.json   optional: [{id, ...}]; when present every id must be claimed exactly once, a claim names an item
                      that exists (or null), an item's hatch ids are claimed by it, and every category must have rows or
                      a not_present row
  data/model_members.json  the frame, read only: a piece of the same size lying on a frame member is in_model
  Shapes.csv          sections and lb/ft (build3d), only when core items exist
Points: plan_pt [x, y] page pt through the page's sheet transform (the item's view, else the view whose sheet box holds
the first point); ft [X, Y, Z] as given, or [X, Y] with Z from the level; elev_pt [x, y] sheet pt of the item's view in
its reader's elevations (elev_map: one piece, Z from the datums, levels only group it). Z from a level = its T/steel +
dz_ft (one value or one per point); a level with null T/steel, or no level, is "level not given". An ft row with Z stands
on one level. On a level with planes in skel/levels.json (a sloped roof or ramp) the T/steel is the plane's at each
point (tools/elevations.py plane_for: a point on a shared edge takes the plane holding the item's middle), flagged
"true z"; a point inside no plane keeps the nominal T/steel and is flagged, as tools/elevations.py leaves a frame end
there (perimeter steel past a plane's area_ft stays nominal: the plane should reach the roof edge); a segment whose
ends sit on two planes across a ridge is flagged to be split there. Grating on a sloped level is drawn level
and flagged (sf is plan area).
Bins (each core item in one; asserted items = bins + duplicates + not_built; grating counts as quantities):
  duplicates  every piece has the same category, size and line (ends within NEAR_FT; Z, else the level; two outlines from
              any corner, either way round) as a piece of
              another reader; a piece of a multi-level item that does is dropped and flagged. Readers that disagree on
              supply, design or count are a problem ('not stated' on the repeating row loses nothing)
  quantities  by others, point, none, or count > 1 (a count > 1 line on a same-size frame member: that one is not added);
              stairs, ladders, deck and outlines (a drawn plate outline is in members)
  rfi         size not given or not weighable, or level not given
  in_model    every piece lies on a same-size frame member (parallel within PARALLEL_DEG, ends within
              NEAR_FT of its line and inside its span); a piece of a multi-level item that does is dropped
              and flagged, the rest are members
  members     the rest: drawn, weighed (rails: drawn runs)
Writes (never a frame file):
  data/misc_estimate.json   guide-tab rows {tab, id, category, size, unit, qty, length_ft, description, source, flag,
                            estimated, basis, consumes, supply, design} + Grating: type, lb_sf, sf, total_lb, areas
                            [{hatch_id, page, view, sf_rows, sf_cols}] (a view whose owned region is null or elsewhere adds
                            0); Manual Entry: lb_ft, total_lb; Rail: unit lf, pipe_size, lines, lf, posts, pickets, lb;
                            Plate: t_in, w_in, len_in, total_lb (an outline: unit SF, qty = sf, w_in and len_in null);
                            Bent Plate: t_in, w_in (girth), len_in, lbs_each, total_lbs; Bolts & Studs: dia_len, grade;
                            Stairs: unit ea, part; Ladders: unit ft | ea, qty, height_ft; Note Only: supply "by others"
                            (quantity kept, not priced, not drawn; a rail or ladder keeps its own fields), deck and
                            unweighed outlines (unit SF, sf) and one not_present row per category with no items
  data/misc_meshes.json     viewer records {name, collection, kind, layer "misc", verts (m), faces}
  data/misc_members.json    member rows {name, kind, size, p0, p1, level, collection "Misc/<category>", category, part,
                            supply, design, basis, src, flags, length_ft, weight_lb, plate {t_in, w_in} or null}
  data/misc_questions.json  {not_given, rfi, assumed [{name, value, source, users}], questions, not_built [{id, category}],
                            in_model [{id, model_member}], duplicates [{id, same_as}], bins {name: count}}
Hatch families: hatch_families(page) groups stroked lines by (width, colour) and keeps the classes with a regular pitch
in their axis-aligned lines; ids H<page>-<n> in (width, colour) order. A future pre-list cites the same ids. Skewed lines
and lines off the pitch are not measured; a view where they pass LEFT_SHARE of the counted length is flagged.
usage: python3 tools/misc_steel.py <set_dir>     (the four outputs are removed first; exit 1 with the list of problems)
"""
import bisect
import collections
import csv
import functools
import glob
import json
import math
import os
import re
import sys
from fractions import Fraction

import fitz

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assemble  # noqa: E402
import build3d  # noqa: E402
import connections  # noqa: E402
import elevations  # noqa: E402
import rails  # noqa: E402

CATEGORIES = ("stair", "rail", "grating", "ladder", "canopy", "screenwall", "girt", "embed", "lintel", "deck", "bent_plate",
              "edge_angle", "other")
SHAPES = ("line", "polyline", "outline", "point", "hatch", "none")
SPACES = ("plan_pt", "elev_pt", "ft")
ENUMS = {"supply": ("SSE", "by others", "sub", "not stated"), "design": ("drawn", "delegated"),
         "basis": ("printed", "scaled", "inferred")}
DIMS = {"girth_in", "t_in", "w_in", "len_in", "height_in", "lines", "infill", "going_in", "rise_in", "treads", "bar", "cross_bar",
        "post_in", "picket_in", "picket", "wall", "cage"}
REQUIRED = ("id", "category", "shape", "supply", "design", "basis", "source")
LB_IN3 = 0.2836          # steel, as the guide's plate weight
MIN_LINES, NEIGHBOUR_SHARE, PITCH_TOL = 10, 0.9, 0.03   # a hatch: 10+ lines, 90 % with a line one pitch away (3 % of it)
ROWS_VS_COLS = 0.01
LEFT_SHARE = 0.002       # same-pen line length a view leaves out of the hatch, as a share of what it counted
OUTPUTS = ("misc_estimate.json", "misc_meshes.json", "misc_members.json", "misc_questions.json")
MAX_RISER_IN = 7.0       # tread count inferred from a flight's height when the set does not print it (flagged estimate)
STAIR_EA = ("tread", "landing", "flight")       # stair parts priced each on the Stairs tab (stringers, beams, posts are members)
NEAR_FT = 1.0            # one line: a duplicate across readers, or a piece already in the frame
PARALLEL_DEG = 10.0      # a piece square across a frame member is not that member
RAIL_DIMS = ("height_in", "post_in", "picket_in", "picket")
RESOLVED = ("girth_in", "t_in", "w_in", "len_in", "bar", "cross_bar", "treads", "going_in", "rise_in") + RAIL_DIMS
# dims the builder reads; a name there must be a declared assumed constant (the rail ones on rail rows only, and
# height_in on ladders: no other category reads them)
RAIL_PARTS = ("guard", "handrail", "wall handrail", "guard+handrail")
NPTS = {"line": (2, 2), "polyline": (2, 10 ** 6), "point": (1, 1), "outline": (3, 10 ** 6)}
ELEV_TOL = 0.15          # ft: an elevation's grid mark or datum off its fit
RIDGE_FT = 0.05          # a segment whose ends sit on two planes and whose middle is this far off the planes crosses a ridge
# ponytail: Bolts & Studs is routed by the part's words; a dims key (dia_len, grade) is firmer once a reader gives studs.
STUDS = re.compile(r"(?i)\bstuds?\b|\bDBA\b|\banchor (rod|bolt)s?\b")


# ---------- reader files and gates ----------

def load(sd, level_names):
    """(readers, problems): every misc/*.json reader file checked against the fixed schema."""
    readers, problems, seen, used = [], [], {}, {}
    for f in sorted(glob.glob(os.path.join(sd, "misc", "*.json"))):
        if os.path.basename(f) in ("prelist.json", "groups.json"):
            continue
        r = json.load(open(f))
        r.setdefault("reader", os.path.basename(f)[:-5])
        if r["reader"] in {x["reader"] for x in readers}:              # duplicates collapse across reader names only
            problems.append(f"{os.path.basename(f)}: reader name {r['reader']!r} used by another file")
        readers.append(r)
        problems += [f"{os.path.basename(f)} assumed {a}: needs name and value" for a in r.get("assumed", [])
                     if a.get("name") in (None, "") or a.get("value") is None]
        isnum = lambda c: isinstance(c, (int, float)) and not isinstance(c, bool)
        views = collections.Counter(str(ev.get("view")) for ev in r.get("elevations", []))
        for ev in r.get("elevations", []):
            where = f"{os.path.basename(f)} elevation {ev.get('view')}"
            problems += [f"{where}: missing {k}" for k in ("view", "facade", "inside", "offset") if ev.get(k) in (None, "")]
            if views[str(ev.get("view"))] > 1:
                problems.append(f"{where}: view listed twice")
            if not isnum(ev.get("pt_per_ft")) or ev["pt_per_ft"] <= 0:
                problems.append(f"{where}: pt_per_ft (the printed scale) must be a number > 0")
            if len(ev.get("grid_marks") or []) < 2 or not all(m.get("label") not in (None, "") and isnum(m.get("x_pt"))
                                                              for m in ev["grid_marks"]):
                problems.append(f"{where}: grid_marks needs 2+ {{label, x_pt}}")
            if not ev.get("datums") or not all(isnum(d.get("y_pt")) and isnum(d.get("z_ft")) for d in ev["datums"]):
                problems.append(f"{where}: datums needs 1+ {{y_pt, z_ft}} (z_ft the printed height)")
        for it in r.get("items", []):
            where = f"{os.path.basename(f)} item {it.get('id')}"
            problems += [f"{where}: missing {k}" for k in REQUIRED if it.get(k) in (None, "")]
            if it.get("id") in seen:
                problems.append(f"{where}: duplicate id (also in {seen[it['id']]})")
            seen.setdefault(it.get("id"), os.path.basename(f))
            c = it.get("count")
            if c is not None and (type(c) is not int or c < 1):              # type(): True is an int too
                problems.append(f"{where}: count {c!r} not a whole number >= 1")
            if it.get("category") not in CATEGORIES:
                problems.append(f"{where}: unknown category {it.get('category')!r}")
            if it.get("shape") not in SHAPES:
                problems.append(f"{where}: unknown shape {it.get('shape')!r}")
            problems += [f"{where}: {k} {it.get(k)!r} not one of {v}" for k, v in ENUMS.items() if it.get(k) not in v]
            if it.get("category") == "rail" and it.get("part") not in RAIL_PARTS:
                problems.append(f"{where}: rail part {it.get('part')!r} not one of {RAIL_PARTS}")
            problems += [f"{where}: unknown dims key {k}" for k in set(it.get("dims") or {}) - DIMS]
            problems += [f"{where}: unknown level {lv}" for lv in it.get("levels") or [] if lv not in level_names]
            if len(set(it.get("levels") or [])) != len(it.get("levels") or []):
                problems.append(f"{where}: a level listed twice")
            if it.get("shape") == "hatch":
                ids = it.get("hatch_ids") or []
                if not ids or not all(re.fullmatch(r"H\d+-\d+", str(h)) for h in ids):
                    problems.append(f"{where}: hatch needs hatch_ids like H12-0")
                # ponytail: an item measures every view of the page, so one family cannot be split between two grating
                # types; that needs a per-item view or region filter in the schema.
                for h in ids:
                    if h in used:
                        problems.append(f"{where}: {h} already measured for item {used[h]}")
                    used.setdefault(h, it.get("id"))
                if not it.get("levels"):
                    problems.append(f"{where}: hatch needs levels")
            elif it.get("shape") in SHAPES and it["shape"] != "none":
                sp, pts, dz = it.get("space"), it.get("pts") or [], it.get("dz_ft")
                lo, hi = NPTS[it["shape"]]
                if sp not in SPACES:
                    problems.append(f"{where}: space {sp!r} not one of {SPACES}")
                if not lo <= len(pts) <= hi or not all(isinstance(p, list) and len(p) in ((2, 3) if sp == "ft" else (2,)) and
                                                       all(isinstance(c, (int, float)) for c in p[:2]) for p in pts):
                    problems.append(f"{where}: pts needs {lo}{'+' if hi > lo else ''} points of 2 numbers (ft: 2 or 3)")
                if sp == "plan_pt" and type(it.get("page")) is not int:
                    problems.append(f"{where}: plan_pt needs page as a whole number")
                if sp == "elev_pt" and str(it.get("view")) not in views:
                    problems.append(f"{where}: elev_pt view {it.get('view')!r} not in the reader's elevations")
                if sp == "elev_pt" and dz is not None:
                    problems.append(f"{where}: elev_pt takes Z from its view's datums, not dz_ft")
                if sp == "ft" and len(it.get("levels") or []) > 1 and any(len(p) == 3 for p in pts if isinstance(p, list)):
                    problems.append(f"{where}: ft points with Z stand on one level, not {len(it['levels'])}")
                if isinstance(dz, list) and len(dz) != len(pts):
                    problems.append(f"{where}: dz_ft needs one value per point")
                if dz is not None and not all(map(isnum, dz if isinstance(dz, list) else [dz])) or \
                        not all(isnum(p[2]) for p in pts if isinstance(p, list) and len(p) == 3):
                    problems.append(f"{where}: dz_ft and a third coordinate must be numbers")
        for n in r.get("not_present", []):
            if n.get("category") not in CATEGORIES or not n.get("where_looked"):
                problems.append(f"{os.path.basename(f)} not_present {n}: needs a known category and where_looked")
    return readers, problems


def prelist_gates(sd, readers):
    """Problems from the pre-list gates, or None when misc/prelist.json does not exist (gates skipped)."""
    path = os.path.join(sd, "misc", "prelist.json")
    if not os.path.exists(path):
        return None
    ids = {p["id"] for p in json.load(open(path))}
    claimed = collections.Counter(c["id"] for r in readers for c in r.get("claims", []))
    out = [f"pre-list id {i} claimed {claimed[i]} times" for i in sorted(ids) if claimed[i] != 1]
    out += [f"claim {i} is not a pre-list id" for i in sorted(set(claimed) - ids)]
    items = {it.get("id"): it for r in readers for it in r.get("items", [])}
    claims = [c for r in readers for c in r.get("claims", [])]
    by = {c["id"]: c.get("item") for c in claims}
    out += [f"claim {c['id']} names item {c['item']!r}, which no reader lists" for c in claims
            if c.get("item") is not None and c["item"] not in items]
    out += [f"item {i} uses {h}, which is claimed by {by.get(h)!r}" for i, it in items.items() for h in it.get("hatch_ids") or []
            if by.get(h) != i]
    have = {it.get("category") for r in readers for it in r.get("items", [])} | \
           {n.get("category") for r in readers for n in r.get("not_present", [])}
    return out + [f"category {c}: no rows and no not_present row" for c in CATEGORIES if c not in have]


def dim(it, k, K, flags):
    """dims[k], an assumed constant's name replaced by its value; the item becomes one of its users and is flagged."""
    return assumed(it["id"], (it.get("dims") or {}).get(k), K, flags)


def assumed(iid, val, K, flags):
    if isinstance(val, str) and val in K:
        K[val]["users"].append(iid)
        flags.append(f"assumed {val} = {K[val]['value']} ({K[val]['source']})")
        val = K[val]["value"]
    return val


def constants(readers, conf):
    """(name -> {value, unit, basis, source, users}, problems): readers' assumed values; config misc_assumed overrides."""
    out, problems = {}, []
    for r in readers:
        for a in r.get("assumed", []):
            if a.get("name") in out and out[a["name"]]["value"] != a.get("value"):
                problems.append(f"assumed {a['name']}: {out[a['name']]['value']!r} vs {a.get('value')!r} ({r['reader']})")
            out[a.get("name")] = dict(a, source=f"reader {r['reader']}", users=[])
    for k, v in (conf.get("misc_assumed") or {}).items():
        out[k] = dict(out.get(k, {"name": k}), value=v, source="config misc_assumed", users=[])
    return out, problems


# ---------- elevations ----------

def grid_lines(sd):
    """{label: (point, unit direction)} in frame ft from skel/grids.json grid_x and grid_y rows: {label, ft}, or a skewed
    {label, line {X_ft: [a, c]}} (X = a*Y + c)."""
    path = os.path.join(sd, "skel", "grids.json")
    g = json.load(open(path)) if os.path.exists(path) else {}
    out = {}
    for k in ("grid_x", "grid_y"):
        for q in g.get(k) or []:
            ln = (q.get("line") or {}).get("X_ft")
            if ln:
                n = math.hypot(ln[0], 1)
                out[str(q["label"])] = ((ln[1], 0.0), (ln[0] / n, 1 / n))
            elif isinstance(q.get("ft"), (int, float)):
                out[str(q["label"])] = ((q["ft"], 0.0), (0.0, 1.0)) if k == "grid_x" else ((0.0, q["ft"]), (1.0, 0.0))
    return out


def cross(l, m):
    """Where lines l and m (point, unit direction) cross; None when parallel."""
    (p, u), (q, v) = l, m
    det = u[0] * v[1] - u[1] * v[0]
    if abs(det) < 1e-9:
        return None
    t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / det
    return p[0] + t * u[0], p[1] + t * u[1]


def elev_map(ev, lines, K):
    """(fn (x_pt, y_pt) -> [X, Y, Z], problems) for one reader elevations[] entry. Station along the facade grid line:
    each marked grid crosses it in plan (skewed lines too) and sheet x runs at pt_per_ft, its sign from the marks; Z from
    the printed datum heights. Every mark and datum must sit within ELEV_TOL ft of the fit. The point moves out of the
    facade line by offset (ft, or an assumed constant's name), away from the inside grid, which must lie on one side of
    the facade at every marked grid (else the mark order would pick the side)."""
    where, ppf, problems = f"elevation {ev['view']}", ev["pt_per_ft"], []
    F, I = lines.get(str(ev["facade"])), lines.get(str(ev["inside"]))
    if F is None or I is None:
        return None, [f"{where}: grid {ev['facade'] if F is None else ev['inside']} not in skel/grids.json"]
    marks = []
    for m in ev["grid_marks"]:
        G = lines.get(str(m["label"]))
        P = G and cross(F, G)
        if P is None:
            problems.append(f"{where}: grid {m['label']} {'not in skel/grids.json' if G is None else 'parallel to the facade'}")
        else:
            marks.append((m["x_pt"], P, G))
    off = ev["offset"] if not isinstance(ev["offset"], str) else (K.get(ev["offset"]) or {}).get("value")
    if not isinstance(off, (int, float)) or isinstance(off, bool):
        problems.append(f"{where}: offset {ev['offset']!r} is not a number or a declared assumed constant")
    if problems or len(marks) < 2:
        return None, problems or [f"{where}: needs 2 marked grids that cross the facade"]
    (o, u) = F
    st = [((P[0] - o[0]) * u[0] + (P[1] - o[1]) * u[1], x) for x, P, _ in marks]
    if max(s for s, _ in st) - min(s for s, _ in st) <= ELEV_TOL:
        return None, [f"{where}: the grid marks sit at one station, so the sheet direction is unknown"]
    xm, sm = sum(x for _, x in st) / len(st), sum(s for s, _ in st) / len(st)
    sign = math.copysign(1.0, sum((x - xm) * (s - sm) for s, x in st))      # sheet x may run against the facade line
    a = sm - sign * xm / ppf
    problems += [f"{where}: grid {m['label']} mark {a + sign * x / ppf - s:+.2f} ft off the station fit"
                 for m, (s, x) in zip(ev["grid_marks"], st) if abs(a + sign * x / ppf - s) > ELEV_TOL]
    zc = sum(d["z_ft"] + d["y_pt"] / ppf for d in ev["datums"]) / len(ev["datums"])
    problems += [f"{where}: datum {d.get('name', d['z_ft'])} {zc - d['y_pt'] / ppf - d['z_ft']:+.2f} ft off the height fit"
                 for d in ev["datums"] if abs(zc - d["y_pt"] / ppf - d["z_ft"]) > ELEV_TOL]
    n = (-u[1], u[0])
    # the building side at every marked grid: an inside grid that meets the facade within the marks has no one side
    sides = [q and (q[0] - P[0]) * n[0] + (q[1] - P[1]) * n[1] for _, P, G in marks for q in [cross(I, G)]]
    if not all(s and abs(s) >= 0.01 for s in sides) or min(sides) < 0 < max(sides):
        problems.append(f"{where}: inside grid {ev['inside']} is not on one side of the facade at every marked grid")
    n = (-n[0], -n[1]) if (sides[0] or 0) > 0 else n

    def fn(x, y):
        s = a + sign * x / ppf
        return [o[0] + u[0] * s + n[0] * off, o[1] + u[1] * s + n[1] * off, zc - y / ppf]
    return fn, problems


# ---------- hatch ----------

def page_lines(page):
    """{(width, colour): {"h": [(y, x0, x1)], "v": [(x, y0, y1)], "d": [((x, y), (x, y))]}} stroked lines in displayed
    page pt (pdf_prep's rotation, so the sheet transforms apply), "d" the skewed ones; pNN.json segments drop the colour,
    hence the PDF."""
    M, out = page.rotation_matrix, collections.defaultdict(lambda: {"h": [], "v": [], "d": []})
    for d in page.get_drawings():
        if "s" not in (d.get("type") or "") or not d.get("color"):
            continue
        key = (round(d.get("width") or 0.0, 2), tuple(round(c, 3) for c in d["color"]))
        for it in d["items"]:
            if it[0] == "l":
                p, q = it[1] * M, it[2] * M
                if abs(p.y - q.y) < 0.05:
                    out[key]["h"].append(((p.y + q.y) / 2, p.x, q.x))
                elif abs(p.x - q.x) < 0.05:
                    out[key]["v"].append(((p.x + q.x) / 2, p.y, q.y))
                else:
                    out[key]["d"].append(((p.x, p.y), (q.x, q.y)))
    return out


def near(keys, c, p, tol):
    """Keys one pitch p from c (either side), keys sorted."""
    return [k for s in (-p, p) for k in keys[bisect.bisect_left(keys, c + s - tol):bisect.bisect_right(keys, c + s + tol)]]


def distinct(coords, width):
    """Sorted line coordinates, one per line: a line closer than the stroke width to the previous one is the same line."""
    u = []
    for c in sorted(coords):
        if not u or c - u[-1] > width:
            u.append(c)
    return u


def pitch(coords, width):
    """Hatch pitch: the mode of the gaps between distinct lines, or None when the class is not a regular hatch. The
    neighbour share, not the mode's share, decides: stacked views interleave."""
    u = distinct(coords, width)
    if len(u) < MIN_LINES:
        return None
    p = collections.Counter(round(b - a, 2) for a, b in zip(u, u[1:])).most_common(1)[0][0]
    tol = PITCH_TOL * p
    return p if sum(bool(near(u, c, p, tol)) for c in u) >= NEIGHBOUR_SHARE * len(u) else None


def hatch_families(page):
    """[{id H<page>-<n>, width, color, pitch {h, v}, lines}] for every (width, colour) class whose axis-aligned lines
    have a regular pitch."""
    out = []
    for (w, col), lines in sorted(page_lines(page).items()):
        p = {o: pitch([c for c, _, _ in lines[o]], w) for o in "hv"}
        if p["h"] or p["v"]:
            out.append({"id": f"H{page.number + 1}-{len(out)}", "width": w, "color": list(col), "pitch": p, "lines": lines})
    return out


def clip(v, a, b):
    """(t0, t1) of the page segment a-b inside view v's sheet box and owned region (lo <= X < hi), or None.
    Affine transforms keep t, so the ft limits are linear in t too. A null region owns nothing."""
    if v["region"] is None:
        return None
    d = (b[0] - a[0], b[1] - a[1])
    cons = []
    if v["box"]:
        x0, y0, x1, y1 = v["box"]
        cons += [(a[0], d[0], x0, x1), (a[1], d[1], y0, y1)]
    for key, A in (("X", v["ax"]), ("Y", v["ay"])):
        lo, hi = v["region"].get(key) or (None, None)
        cons.append((A[0] * a[0] + A[1] * a[1] + A[2], A[0] * d[0] + A[1] * d[1], lo, hi))
    t0, t1 = 0.0, 1.0
    for f0, df, lo, hi in cons:
        for bound, s in ((lo, 1), (hi, -1)):
            if bound is None:
                continue
            g0, dg = s * (f0 - bound), s * df            # inside where g0 + dg t >= 0
            if abs(dg) < 1e-12:
                if g0 < 0:
                    return None
            elif dg > 0:
                t0 = max(t0, -g0 / dg)
            else:
                t1 = min(t1, -g0 / dg)
    return (t0, t1) if t1 > t0 else None


def overlap(r, s):
    """True when two owned regions (ft; a null bound or a missing axis is open) share an area; touching is not."""
    def span(q, k):
        lo, hi = q.get(k) or (None, None)
        return (-math.inf if lo is None else lo, math.inf if hi is None else hi)
    return all(max(span(r, k)[0], span(s, k)[0]) < min(span(r, k)[1], span(s, k)[1]) for k in "XY")


def union(spans):
    """Length covered by spans [(a, b)], overlaps once."""
    n, end = 0.0, -math.inf
    for a, b in sorted(spans):
        n += max(0.0, b - max(a, end))
        end = max(end, b)
    return n


def rows_of(lines, o, v, width):
    """{coordinate: [(a, b)]} the family's lines of orientation o clipped to view v; a line drawn twice within the stroke
    width is one row, so its spans merge instead of counting twice."""
    rows, u = collections.defaultdict(list), distinct([c for c, _, _ in lines], width)
    for c, a, b in lines:
        pa, pb = ((a, c), (b, c)) if o == "h" else ((c, a), (c, b))
        t = clip(v, pa, pb)
        if t:
            rows[round(u[bisect.bisect_right(u, c) - 1], 2)].append(tuple(sorted((a + t[0] * (b - a), a + t[1] * (b - a)))))
    return rows


def strips(rows, p):
    """{coordinate: merged spans}: a span counts where a row one pitch away overlaps half of it (a lone line of the
    family is an edge or a leader, not hatch)."""
    keys, tol, out = sorted(rows), PITCH_TOL * p, {}
    for c in keys:
        nb = [s for k in near(keys, c, p, tol) for s in rows[k]]
        merged = []
        for a, b in sorted(s for s in rows[c] if any(min(s[1], y) - max(s[0], x) > 0.5 * (s[1] - s[0]) for x, y in nb)):
            if merged and a <= merged[-1][1] + 0.01:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        if merged:
            out[c] = merged
    return out


def rects(strip, p):
    """Rows one pitch apart with matching spans merged into rectangles (a, b, c0, c1); row c covers c +- p/2."""
    tol, done, live = PITCH_TOL * p, [], []
    for c in sorted(strip):
        nxt = []
        for a, b in strip[c]:
            r = next((r for r in live if abs(r[0] - a) <= tol and abs(r[1] - b) <= tol and abs(c - r[3] - p) <= tol), None)
            if r:
                live.remove(r)
            nxt.append([a, b, r[2] if r else c, c])
        done += live
        live = nxt
    return [(a, b, c0 - p / 2, c1 + p / 2) for a, b, c0, c1 in done + live]


def measure(fam, v):
    """{sf_rows, sf_cols, rects, hatch_pt, left_pt}: hatch area in view v by rows (the first regular orientation) and by
    the other as a check; rects (page pt, in the row orientation) for the 3D boxes; left_pt the family's line length in
    the view that is not hatch (skewed, off the pitch, an orientation with no pitch, edges), hatch_pt what was counted."""
    det = abs(v["ax"][0] * v["ay"][1] - v["ax"][1] * v["ay"][0])     # sf per pt2
    os_ = [o for o in "hv" if fam["pitch"][o]]
    res = {"orient": os_[0], "sf_rows": None, "sf_cols": None, "hatch_pt": 0.0,
           "left_pt": sum((t[1] - t[0]) * math.dist(a, b) for a, b in fam["lines"].get("d", []) for t in [clip(v, a, b)] if t)}
    for o in "hv":
        rows, p = rows_of(fam["lines"][o], o, v, fam["width"]), fam["pitch"][o]
        res["left_pt"] += sum(union(s) for s in rows.values())
        if not p:
            continue
        st = strips(rows, p)
        n = sum(b - a for spans in st.values() for a, b in spans)
        res["hatch_pt"] += n
        res["left_pt"] -= n
        res["sf_rows" if o == os_[0] else "sf_cols"] = n * p * det
        if o == os_[0]:
            res["rects"] = rects(st, p)
    return res


# ---------- grating ----------

def inches(s):
    return float(sum(Fraction(x) for x in s.split()))


def bar(s):
    """'1 1/2 x 3/16 @ 1 3/16' or '1-1/2 x 3/16 @ 1-3/16' -> (1.5, 0.1875, 1.1875); '1/4 sq @ 4' -> (0.25, 0.25, 4.0):
    depth, thickness, spacing in. ValueError unless two sizes (one for sq), one spacing, all above 0."""
    size, at = re.sub(r"(\d)\s*-\s*(\d+/\d+)", r"\1 \2", s.lower()).split("@")
    num = r"\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?"
    n, sp, sq = [inches(x) for x in re.findall(num, size)], [inches(x) for x in re.findall(num, at)], "sq" in size
    if len(n) != (1 if sq else 2) or len(sp) != 1 or min(n + sp) <= 0:
        raise ValueError(s)
    return (n[0], n[0] if sq else n[1], sp[0])


def lb_sf(bearing, cross):
    """Grating weight from its bars: bars per ft x lb/ft of one bar (bearing + cross)."""
    return sum(12 / s * d * t * LB_IN3 * 12 for d, t, s in (bar(bearing), bar(cross)))


def grating_bars(it, K, flags):
    """({bar, cross_bar}: the ones given that read as bars, assumed names resolved, problems): a stated value that is not
    a bar is a problem."""
    dims, problems = {}, []
    for k in ("bar", "cross_bar"):
        val = dim(it, k, K, flags)
        if val:
            try:
                bar(val)
                dims[k] = val
            except (ValueError, IndexError, ZeroDivisionError, AttributeError, TypeError):
                problems.append(f"item {it['id']}: dims {k} {val!r} not like '1 1/2 x 3/16 @ 1 3/16' or '1/4 sq @ 4'")
    return dims, problems


def grating(S, it, K, fams):
    """(Grating-tab row, meshes, rfi rows, problems, {(page, view): owned region} of the views that measured hatch)."""
    flags, meshes, areas, rfi = list(it.get("flags") or []), [], [], []
    others, n_ = it.get("supply") == "by others", it.get("count") or 1
    dims, problems = grating_bars(it, K, flags)
    owned = {}
    if len(dims) < 2 and not others:
        rfi.append({"id": it["id"], "question": f"grating {', '.join(k for k in ('bar', 'cross_bar') if k not in dims)} not given",
                    "source": it.get("source")})
        flags.append("lb/SF not computed: bar sizes not given")
    if others:
        flags.append("by others: SF kept, not priced, not drawn")
    if n_ > 1:
        flags.append(f"count {n_}: drawn once")
    sf = 0.0
    for h in it["hatch_ids"]:
        page = int(h[1:].split("-")[0])
        fam = next((f for f in fams(page) if f["id"] == h), None)
        if fam is None or not S.views[page]:
            problems.append(f"item {it['id']}: {h} " + ("is not a hatch family on that page (only axis-aligned lines at a regular "
                                                        "pitch are; a hatch in a rotated view is not found)" if fam is None else
                                                        "page has no transform"))
            continue
        if sum((s or {}).get("page") == page for s in S.J("skel/grids.json")["sheets"]) > len(S.views[page]):
            problems.append(f"item {it['id']}: page {page} has a view without a transform; its hatch would be lost")
            continue
        if len(S.views[page]) > 1 and not all(v["box"] for v in S.views[page]):
            problems.append(f"item {it['id']}: page {page} has several views and one lacks sheet_box_pt")
            continue
        for v in S.views[page]:
            m = measure(fam, v)
            r, c = m["sf_rows"], m["sf_cols"]
            areas.append({"hatch_id": h, "page": page, "view": v["view"], "sf_rows": round(r), "sf_cols": None if c is None else round(c)})
            if c is None:
                flags.append(f"{h}: one orientation only, no rows vs columns check")
            elif max(r, c) > 0 and abs(r - c) > ROWS_VS_COLS * max(r, c):
                flags.append(f"{h} p{page} view {v['view']}: rows {r:,.0f} vs columns {c:,.0f} sf")
            if m["left_pt"] > max(LEFT_SHARE * m["hatch_pt"], 1.0):
                flags.append(f"{h} p{page} view {v['view']}: {m['left_pt']:,.0f} pt of its lines not counted as hatch vs "
                             f"{m['hatch_pt']:,.0f} pt counted (skewed, another pitch, or edges)")
            if r > 0:
                owned[(page, v["view"])] = v["region"]
            sf += r
            for lv in [] if others else it["levels"]:
                z = S.tos.get(lv)
                if z is None:
                    flags.append(f"no T/steel for level {lv}: not drawn")
                    continue
                slope_flag = f"{lv} is sloped: grating drawn level at its nominal T/steel; sf is plan area"
                if getattr(S, "planes", {}).get(lv) and slope_flag not in flags:
                    flags.append(slope_flag)
                d_ft = bar(dims["bar"])[0] / 12 if "bar" in dims else 1 / 12      # 1 in slab when the bars are not given
                for k, (a, b, c0, c1) in enumerate(m["rects"]):
                    corners = [(a, c0), (b, c0), (b, c1), (a, c1)] if m["orient"] == "h" else [(c0, a), (c0, b), (c1, b), (c1, a)]
                    pts = [list(S.to_ft(v, x, y)) + [z + d_ft / 2] for x, y in corners]
                    vs, fs = connections.slab(pts, [0, 0, 1], d_ft * 12)
                    meshes.append({"name": f"{it['id']} {h} {v['view'] or ''} {lv} {k}".replace("  ", " "), "collection": "Misc/grating",
                                   "kind": "mesh", "layer": "misc", "verts": [round(x, 4) for p in vs for x in p], "faces": fs})
    sf *= len(it["levels"]) * n_
    if round(sf) == 0 and not problems:
        problems.append(f"item {it['id']}: 0 sf measured (owned regions null or elsewhere?)")
    sf, w = round(sf), round(lb_sf(dims["bar"], dims["cross_bar"]), 2) if len(dims) == 2 else None   # total from the row's own columns
    row = {"tab": "Note Only" if others else "Grating", "id": it["id"], "category": "grating", "size": it.get("size"), "unit": "SF", "qty": sf,
           "length_ft": None, "description": ", ".join(x for x in (it.get("part"), dims.get("bar") and f"bearing bars {dims['bar']}",
                                                                   dims.get("cross_bar") and f"cross bars {dims['cross_bar']}",
                                                                   "at " + ", ".join(it["levels"])) if x),
           "source": it.get("source"), "flag": "; ".join(dict.fromkeys(flags)), "estimated": any(f.startswith("assumed ") for f in flags),
           "basis": it.get("basis"), "consumes": list(it["hatch_ids"]), "supply": it.get("supply"), "design": it.get("design"),
           "type": it.get("size") or it.get("part"), "lb_sf": w, "sf": sf, "total_lb": None if w is None else round(w * sf),
           "areas": areas}
    if others:
        del row["lb_sf"], row["total_lb"]
    return row, meshes, rfi, problems, owned


# ---------- core: line, polyline, point and none items ----------

def tables():
    """(sections, lb/ft) from Shapes.csv: build3d's sections and the table's weight column."""
    plf = {r[1].upper(): float(r[5]) for r in list(csv.reader(open(build3d.SHAPES, encoding="utf-8")))[3:]
           if r[1] and r[5] not in ("", "-", "–")}
    return build3d.load_shapes(), plf


def num(v):
    """A dims value in inches: a number or a string like '1 3/4' or '1/4"'."""
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else inches(str(v).replace('"', "").strip())


def pieces(S, it, flags=None):
    """[(level, [[X, Y, Z or None], ...])], one per level (level None when none is named). ValueError when a plan_pt
    page or view has no transform."""
    pts, dz = it["pts"], it.get("dz_ft")
    dz = [0.0] * len(pts) if dz is None else dz if isinstance(dz, list) else [dz] * len(pts)
    if it["space"] == "elev_pt":                 # one piece, Z from the view's datums; its levels only group it
        return [(None, [S.elev[(it["reader"], str(it["view"]))][0](*p) for p in pts])]
    if it["space"] == "plan_pt":
        vs = S.views.get(it["page"]) or []
        if not vs:
            raise ValueError(f"page {it['page']} has no sheet transform")
        if it.get("view") in (None, ""):
            v = vs[0] if len(vs) == 1 else S.view_of(it["page"], *pts[0])
        else:                                    # a page's only view with no label takes any label
            v = next((v for v in vs if str(v["view"]) == str(it["view"])), vs[0] if len(vs) == 1 and vs[0]["view"] in (None, "") else None)
        if v is None:
            raise ValueError(f"page {it['page']} has no view {it['view']!r}")
        xy = [S.to_ft(v, *p) for p in pts]
    else:
        xy = [p[:2] for p in pts]
    out, mid = [], [sum(c) / len(xy) for c in zip(*xy)]
    for lv in it.get("levels") or [None]:
        tos, pls, used, missed = S.tos.get(lv), getattr(S, "planes", {}).get(lv), [], 0
        zs, on = [], []
        for (x, y), p, d in zip(xy, pts, dz):
            pl = None if len(p) == 3 and it["space"] == "ft" or not pls else elevations.plane_for(pls, (x, y), mid)
            if pl:                               # a sloped level: the plane's T/steel here (the end shared with a ridge
                used += [pl["name"]] if pl["name"] not in used else []       # takes the plane holding the item's middle)
            # outside every plane: nominal, as tools/elevations.py leaves a frame end there (so in_model still matches)
            missed += bool(pls) and not pl and not (len(p) == 3 and it["space"] == "ft")
            on.append(pl)
            zs.append(p[2] if len(p) == 3 and it["space"] == "ft" else elevations.plane_z(pl, x, y) + d if pl
                      else None if tos is None else tos + d)
        ridge = [k for k in range(len(xy) - 1) if on[k] and on[k + 1] and on[k] is not on[k + 1] and
                 (m := elevations.plane_for(pls, [(xy[k][i] + xy[k + 1][i]) / 2 for i in (0, 1)], mid)) and
                 abs(elevations.plane_z(m, *[(xy[k][i] + xy[k + 1][i]) / 2 for i in (0, 1)]) + (dz[k] + dz[k + 1]) / 2
                     - (zs[k] + zs[k + 1]) / 2) > RIDGE_FT]
        if flags is not None and used:
            flags.append(f"true z: {lv} slope ({', '.join(used)})")
        if flags is not None and ridge:
            flags.append(f"true z: segment {', '.join(map(str, ridge))} crosses a {lv} ridge: a straight line between its ends; "
                         "split it at the ridge")
        if flags is not None and missed:
            flags.append(f"true z: {missed} point(s) inside no {lv} plane: nominal z kept (a plane's area_ft should reach "
                         "the roof edge)")
        out.append((lv, [[x, y, z] for (x, y), z in zip(xy, zs)]))
    return out


def same_line(a, b, closed=False):
    """Two pieces (level, points) are one line: every point within NEAR_FT in plan (either direction), Z within NEAR_FT
    when both are known, the same level when not. Two closed outlines also match from any start corner."""
    (la, p), (lb, q) = a, b
    close = lambda u, v: math.dist(u[:2], v[:2]) <= NEAR_FT and (abs(u[2] - v[2]) <= NEAR_FT if None not in (u[2], v[2]) else la == lb)
    rs = [r[k:] + r[:k] for r in (q, q[::-1]) for k in range(len(q) if closed else 1)]
    return len(p) == len(q) and any(all(map(close, p, r)) for r in rs)


def on_member(a, b, m):
    """True when segment a-b lies on frame member m: parallel to it (within PARALLEL_DEG) and both ends within NEAR_FT of
    its line and inside its span (NEAR_FT past an end too: a frame piece trimmed at its supports is still that piece)."""
    d = [m["p1"][i] - m["p0"][i] for i in range(3)]
    s = [b[i] - a[i] for i in range(3)]
    L, ls = math.sqrt(sum(c * c for c in d)), math.sqrt(sum(c * c for c in s))
    if L < 1e-6 or abs(sum(s[i] * d[i] for i in range(3))) < math.cos(math.radians(PARALLEL_DEG)) * ls * L:
        return False
    for x in (a, b):
        w = [x[i] - m["p0"][i] for i in range(3)]
        t = sum(w[i] * d[i] for i in range(3)) / L
        if not -NEAR_FT <= t <= L + NEAR_FT or math.sqrt(max(0.0, sum(c * c for c in w) - t * t)) > NEAR_FT:
            return False
    return True


def plate_tw(it, K, flags):
    """(t, w) in of a plate item: a bent plate's thickness and girth, a flat plate's thickness and width; t from dims t_in,
    else the PL size. None when either is not given."""
    w = dim(it, "girth_in" if it["category"] == "bent_plate" else "w_in", K, flags)
    t = plate_t(it, K, flags)
    try:
        return (t, num(w)) if t and w is not None and num(w) > 0 else None
    except (ValueError, ZeroDivisionError):
        return None


def plate_t(it, K, flags):
    """A plate's thickness, in: dims t_in, else the PL size; None when not given."""
    t = dim(it, "t_in", K, flags)
    if t is None:
        s = re.sub(r"(\d)\s*-\s*(\d+/\d+)", r"\1 \2", (it.get("size") or "").upper())     # PL1-1/4 as bar() reads it
        m = re.match(r"PL\s*(\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?)", s)   # PL1/4, PL 1 3/4X14
        t = m and m.group(1)
    try:
        return num(t) if t is not None and num(t) > 0 else None
    except (ValueError, ZeroDivisionError):
        return None


def stair_ea(it, size):
    """A stair item priced each: a tread run, landing or flight, or a delegated item with no size (a sized one is weighed)."""
    return it["category"] == "stair" and (it.get("part") in STAIR_EA or it.get("design") == "delegated" and not size)


def tab_of(it, size):
    if it.get("supply") == "by others":
        return "Note Only"
    if it["category"] == "bent_plate":
        return "Bent Plate"
    if it["category"] == "rail":
        return "Rail"
    if stair_ea(it, size):
        return "Stairs"
    if it["category"] == "ladder":
        return "Ladders"
    if (it.get("size") or "").upper().startswith("PL"):     # a plate on anchor rods is still a plate
        return "Plate"
    return "Bolts & Studs" if STUDS.search(it.get("part") or "") else "Manual Entry"


def plen(pts):
    """Length of a point list, ft: 3D when every Z is known, else in plan."""
    return sum(math.dist(p, q) if None not in (p[2], q[2]) else math.dist(p[:2], q[:2]) for p, q in zip(pts, pts[1:]))


def row(it, tab, size, n, total_ft, tw, lb_ft, flags, consumes):
    """(estimate row, what is missing or None): weights stay None (and flagged) when the size, the length, the lb/ft or a
    plate dimension is not given."""
    each = total_ft / n if total_ft else None
    miss = None
    if tab not in ("Note Only", "Bolts & Studs", "Ladders"):
        miss = "size" if size is None else "length" if not each else f"lb/ft of {size}" if tab == "Manual Entry" and not lb_ft \
            else "plate width or thickness" if tab in ("Plate", "Bent Plate") and not tw else None
    r = {"tab": tab, "id": it["id"], "category": it["category"], "size": it.get("size"), "unit": "ea", "qty": n,
         "length_ft": None if each is None else round(each, 2),
         "description": ", ".join(x for x in (it.get("part"), it.get("levels") and "at " + ", ".join(it["levels"])) if x),
         "source": it.get("source"), "flag": "; ".join(dict.fromkeys(flags + ([f"lb not computed: {miss} not given"] if miss else []))),
         "estimated": it.get("basis") != "printed" or any(f.startswith("assumed ") for f in flags), "basis": it.get("basis"),
         "consumes": consumes.get(it["id"], []), "supply": it.get("supply"), "design": it.get("design")}
    if tab == "Manual Entry":
        r.update(lb_ft=lb_ft, total_lb=None if miss else round(lb_ft * total_ft, 1))
    elif tab == "Plate":
        r.update(t_in=tw and tw[0], w_in=tw and tw[1], len_in=each and round(each * 12, 2),
                 total_lb=None if miss else round(tw[0] * tw[1] * total_ft * 12 * LB_IN3, 1))
    elif tab == "Bent Plate":
        r.update(t_in=tw and tw[0], w_in=tw and tw[1], len_in=each and round(each * 12, 2),
                 lbs_each=None if miss else round(tw[0] * tw[1] * each * 12 * LB_IN3, 1),
                 total_lbs=None if miss else round(tw[0] * tw[1] * total_ft * 12 * LB_IN3, 1))
    elif tab == "Bolts & Studs":
        r.update(dia_len=it.get("size"), grade=None)
    return r, miss


def stair_out(out, it, tab, size, ps, count, K, flags, consumes):
    """A Stairs-tab row (each; by others: Note Only, same count): a tread run (dims treads, going_in, rise_in, w_in; its
    line from the lower walking surface to the upper landing's, so treads + 1 risers), a landing (w_in across its line), or
    a delegated flight or landing (an assembly each, [CRITICAL]). A tread run's line is checked against treads x going
    (plan) within half a going and (treads + 1) x rise (height) within half a riser; a treads value that is not a number
    ('see arch.') is inferred as if not given, any other dims value that is not a number is RFI; drawn treads and landings are thin boxes on the misc layer."""
    part, vals, bad = it.get("part") or "flight", [], []
    for k in ("treads", "going_in", "rise_in", "w_in"):
        v = dim(it, k, K, flags)
        try:
            vals.append(None if v is None else num(v))
        except (ValueError, ZeroDivisionError):
            if k == "treads":                                   # "see arch.": not printed here, so inferred below
                flags.append(f"tread count printed as {v!r}")
                vals.append(None)
            else:
                bad.append(f"dims {k} {v!r}")
    if bad:                                                     # as inch_dim and rail_dims: named, never a crash
        out["rfi"].append({"id": it["id"], "question": f"stair {part}: {', '.join(bad)} not a number", "source": it.get("source")})
        out["bins"]["rfi"].append(it["id"])
        return
    treads, going, rise, w = vals
    runs = [pts for _, pts in ps if all(p[2] is not None for p in pts)] or [None]
    if part == "tread" and not treads:                          # count not given: infer from the flight height
        h_in = round(abs(runs[0][-1][2] - runs[0][0][2]) * 12, 2) if runs[0] else 0  # float noise adds no tread; 98.5 in stays over 14 x 7
        treads = math.ceil(h_in / MAX_RISER_IN) - 1
        if treads < 1:
            out["rfi"].append({"id": it["id"], "question": "stair tread run: tread count not given and " +
                               (f"a {h_in:g} in flight height gives no tread" if h_in else "no flight height to infer it from"),
                               "source": it.get("source")})
            out["bins"]["rfi"].append(it["id"])
            return
        flags.append(f"[estimate] {treads} treads ({treads + 1} risers) inferred from the {h_in:g} in height, walking surface to "
                     f"walking surface, at a {MAX_RISER_IN:g} in maximum riser (count not printed): question")
    each = int(treads) if part == "tread" and treads else 1
    qty = each * count * max(1, len(ps) or len(it.get("levels") or []) or 1)
    if it.get("design") == "delegated" and tab != "Note Only":
        flags.append("[CRITICAL] delegated stair: priced as an assembly each" + ("" if size else " (no sizes on the drawings)"))
    if part == "tread" and treads and going and rise and runs[0]:
        p, q = runs[0][0], runs[0][-1]
        run_ft, h_ft = math.dist(p[:2], q[:2]), abs(q[2] - p[2])
        if abs(run_ft - treads * going / 12) > going / 24 or abs(h_ft - (treads + 1) * rise / 12) > rise / 24:
            flags.append(f"tread arithmetic off: {treads:g} x {going:g} in = {treads * going / 12:.2f} ft run vs {run_ft:.2f} drawn; "
                         f"{treads + 1:g} risers x {rise:g} in = {(treads + 1) * rise / 12:.2f} ft vs {h_ft:.2f} drawn")
    desc = ", ".join(x for x in (part, it.get("size"), f"{w:g} in wide" if w else None, f"{treads:g} treads @ {going:g} in going, {rise:g} in rise"
                                 if part == "tread" and treads and going and rise else None) if x)
    out["est"].append({"tab": tab, "id": it["id"], "category": "stair", "size": it.get("size"), "unit": "ea", "qty": qty, "length_ft": None,
                       "description": desc, "source": it.get("source"), "flag": "; ".join(dict.fromkeys(flags)),
                       "estimated": it.get("basis") != "printed" or any(f.startswith("assumed ") for f in flags), "basis": it.get("basis"),
                       "consumes": consumes.get(it["id"], []), "supply": it.get("supply"), "design": it.get("design"), "part": part})
    out["bins"]["quantities"].append(it["id"])
    if it["shape"] == "outline" and it.get("supply") != "by others":   # a landing given as its outline: a 1 in plate on it
        out["meshes"] += [slab_mesh(it["id"] + (f" #{k}" if len(runs) > 1 else ""), "Misc/stair", pts, 1.0)
                          for k, pts in enumerate(r for r in runs if r)]
        return
    if it.get("supply") == "by others" or not w:
        return
    for k, pts in enumerate(r for r in runs if r):                 # draw: one box per tread, or the landing slab
        p, q = pts[0], pts[-1]
        ax = [q[i] - p[i] for i in range(2)] + [0.0]
        L = math.hypot(*ax[:2])
        if L < 0.1:
            continue
        ax = [a / L for a in ax]
        uw, n = [-ax[1], ax[0], 0.0], int(treads) if part == "tread" and treads else 1
        vs_all, fs_all = [], []
        for j in range(n):
            s = (j + 0.5) / n
            c = [p[i] + (q[i] - p[i]) * s for i in range(3)]
            vs, fs = connections.box(c, ax, uw, [0.0, 0.0, 1.0], (L / n) * 12 if part == "tread" else L * 12, w, 1.0)
            fs_all += [[x + len(vs_all) for x in f] for f in fs]
            vs_all += vs
        out["meshes"].append({"name": it["id"] + (f" #{k}" if len(runs) > 1 else ""), "collection": "Misc/stair", "kind": "mesh",
                              "layer": "misc", "verts": [round(c, 4) for v in vs_all for c in v], "faces": fs_all})


def inch_dim(it, k, K, flags):
    """dims[k] in inches (assumed names resolved), None when not given; a stated value that is not a length is flagged."""
    v = dim(it, k, K, flags)
    try:
        return None if v is None else num(v)
    except (ValueError, ZeroDivisionError):
        flags.append(f"dims {k} {v!r} not a length in inches")
        return None


def ladder_out(out, it, tab, ps, count, K, flags, consumes):
    """Ladders row priced by height (unit ft, qty the total, height_ft each) from each line's Z, bottom to top, else dims
    height_in, else each (unit ea). A cage (dims cage, or the part's words) is flagged, not drawn or weighed. A drawn
    ladder (a line with Z, dims w_in, count 1, not by others) is two side rails and rungs at 12 in on the misc layer; a
    plumb one has no facing in the schema, so its rungs run along X (flagged)."""
    hd, w = (inch_dim(it, k, K, flags) for k in ("height_in", "w_in"))
    hd = hd and hd / 12
    zs = [abs(pts[-1][2] - pts[0][2]) if it["shape"] == "line" and None not in (pts[0][2], pts[-1][2]) else None for _, pts in ps]
    if hd and any(z and abs(z - hd) > 0.5 for z in zs):
        flags.append(f"reader states height_in {hd * 12:g}; drawn {', '.join(f'{z:.2f}' for z in zs if z)} ft")
    hs = [z if z and z > 0.01 else hd for z in zs] or [hd] * max(1, len(it.get("levels") or []))
    n, total = count * len(hs), None if None in hs else count * sum(hs)
    flags += [] if total else ["height not given: priced each"]
    if (it.get("dims") or {}).get("cage") or re.search(r"(?i)\bcage", it.get("part") or ""):
        flags.append("cage: not drawn or weighed (price it with the ladder)")
    lines = [pts for _, pts in ps if it["shape"] == "line" and None not in (pts[0][2], pts[-1][2]) and math.dist(pts[0], pts[-1]) > 0.1]
    drawn = lines if tab == "Ladders" and count == 1 and w else []
    if any(math.dist(p[:2], q[:2]) < 0.1 for p, q in drawn):
        flags.append("plumb ladder: rungs drawn along X (the schema gives no facing)")
    r, _ = row(it, tab, it.get("size"), n, total, None, None, flags, consumes)
    r.update(unit="ft" if total else "ea", qty=round(total, 1) if total else n, height_ft=r["length_ft"])
    out["est"].append(r)
    out["bins"]["quantities"].append(it["id"])
    for k, (p, q) in enumerate(drawn):
        L = math.dist(p, q)
        ax, run = [(q[i] - p[i]) / L for i in range(3)], math.dist(p[:2], q[:2])
        uw = [-(q[1] - p[1]) / run, (q[0] - p[0]) / run, 0.0] if run >= 0.1 else [1.0, 0.0, 0.0]   # across the climb, level
        uh = connections.unit(connections.cross(ax, uw))
        at = lambda s, off: [p[i] + (q[i] - p[i]) * s + uw[i] * off / 12 for i in range(3)]
        # ponytail: 3/8 x 2 1/2 rails and 3/4 rungs are for the picture only; the ladder is priced, not weighed
        parts = [connections.box(at(0.5, s * w / 2), ax, uw, uh, L * 12, 0.375, 2.5) for s in (-1, 1)]
        parts += [connections.box(at((j + 0.5) / max(1, round(L)), 0), uw, ax, uh, w, 0.75, 0.75) for j in range(max(1, round(L)))]
        vs_all, fs_all = [], []
        for vs, fs in parts:
            fs_all += [[x + len(vs_all) for x in f] for f in fs]
            vs_all += vs
        out["meshes"].append({"name": it["id"] + (f" #{k}" if len(drawn) > 1 else ""), "collection": "Misc/ladder", "kind": "mesh",
                              "layer": "misc", "verts": [round(c, 4) for v in vs_all for c in v], "faces": fs_all})


def varea(pts):
    """Vector area of a closed outline, ft2: its length is the area (true when every Z is known, else in plan), its
    direction the normal (right hand round the points)."""
    q = pts if all(p[2] is not None for p in pts) else [[p[0], p[1], 0.0] for p in pts]
    return [sum(a[i] * b[j] - a[j] * b[i] for a, b in zip(q, q[1:] + q[:1])) / 2 for i, j in ((1, 2), (2, 0), (0, 1))]


def slab_mesh(name, coll, pts, t_in):
    """Mesh record of a plate t_in thick lying on its outline (ft, Z known), lifted t/2 along its normal (the upward one)."""
    n = varea(pts)
    n = connections.unit([-c for c in n] if n[2] < 0 else n)
    # ponytail: connections.slab caps a convex outline; an L or U outline draws its caps wrong (area and weight are right)
    vs, fs = connections.slab([[p[i] + n[i] * t_in / 24 for i in range(3)] for p in pts], n, t_in)
    return {"name": name, "collection": coll, "kind": "mesh", "layer": "misc", "verts": [round(c, 4) for v in vs for c in v], "faces": fs}


def area_out(out, it, tab, ps, count, K, flags, consumes):
    """Deck and outlines, priced by area: SF from each outline (true area when its Z is known, else plan) x count, or a
    deck's dims w_in x len_in per piece. A plate (PL size or dims t_in) is weighed, t x SF x 144 x LB_IN3, on the Plate
    tab and drawn as a slab when it is one piece with Z (count 1, not by others); deck is Note Only, never weighed;
    grating with dims bar and cross_bar is SF x lb_sf on the Grating tab; anything else is an SF row on Note Only and
    listed in not_given."""
    deck, grate = it["category"] == "deck", it["category"] == "grating"
    plate = not deck and not grate and ((it.get("size") or "").upper().startswith("PL") or
                                        (it.get("dims") or {}).get("t_in") is not None)
    t = plate_t(it, K, flags) if plate else None
    bars, pr = grating_bars(it, K, flags) if grate else ({}, [])
    out["problems"] += pr
    lbsf = round(lb_sf(bars["bar"], bars["cross_bar"]), 2) if len(bars) == 2 else None
    tab = "Note Only" if tab == "Note Only" else "Plate" if plate else "Grating" if lbsf else "Note Only"
    if it["shape"] == "outline":
        areas = [math.hypot(*varea(pts)) for _, pts in ps]
        if any(a < 0.01 for a in areas):
            out["problems"].append(f"item {it['id']}: an outline of zero area")
            return
        sf = count * sum(areas)
    else:
        w, ln = (inch_dim(it, k, K, flags) for k in ("w_in", "len_in"))
        sf = w and ln and count * (len(ps) or max(1, len(it.get("levels") or []))) * w * ln / 144
    miss = "area (an outline, or dims w_in and len_in)" if not sf else "plate thickness" if plate and not t else None
    others = it.get("supply") == "by others"
    if deck:
        flags.append("deck: SF only, not weighed (supplier's quote)")
    elif grate and not lbsf and not others:
        flags.append("SF only: grating bar sizes not given, so not weighed")
        miss = miss or "grating " + ", ".join(k for k in ("bar", "cross_bar") if k not in bars)
    elif not plate and not grate and not others:
        flags.append("SF only: not a plate, so not weighed (no guide tab prices it by area)")
        miss = miss or "a way to price it by area"
    miss = None if others else miss                  # by others: not priced here, as the core Note Only rows
    r, _ = row(it, "Note Only", it.get("size"), count, None, None, None, flags + ([f"lb not computed: {miss} not given"] if miss and plate else []),
               consumes)
    r.update(tab=tab, unit="SF", qty=sf and round(sf, 1), sf=sf and round(sf, 1))
    if tab == "Plate":
        r.update(t_in=t, w_in=None, len_in=None, total_lb=round(t * sf * 144 * LB_IN3, 1) if t and sf else None)
    elif tab == "Grating":                           # a hatch grating row's fields, less the measured areas
        r.update(type=it.get("size") or it.get("part"), lb_sf=lbsf, total_lb=round(lbsf * r["sf"]),
                 description=", ".join(x for x in (r["description"], f"bearing bars {bars['bar']}",
                                                   f"cross bars {bars['cross_bar']}") if x))
    out["est"].append(r)
    if miss:
        out["not_given"].append({"id": it["id"], "missing": miss, "source": it.get("source")})
    drawn = tab == "Plate" and t and count == 1 and it["shape"] == "outline" and all(p[2] is not None for _, pts in ps for p in pts)
    out["bins"]["members" if drawn else "quantities"].append(it["id"])
    for k, (lv, pts) in enumerate(ps if drawn else []):
        out["meshes"].append(slab_mesh(it["id"] + (f" {lv}" if lv and len(ps) > 1 else ""), f"Misc/{it['category']}", pts, t))


def rail_dims(it, K, flags):
    """A rail's dims (assumed names resolved): height_in, post_in, picket_in (none: no pickets; numbers or '42"'),
    picket_lbft from a solid picket bar ('1/2 sq', '1-1/4 square', '5/8 rd'; a tube or pipe picket is not weighed), wall
    (a wall handrail: 'left' or 'right' walking from the first point), and why: what stops it being weighed, or None."""
    d = {k: dim(it, k, K, flags) for k in ("height_in", "post_in", "picket_in", "picket", "wall")}
    for k in ("height_in", "post_in", "picket_in"):
        try:
            d[k] = None if d[k] is None else num(d[k]) if num(d[k]) > 0 else 0
        except (ValueError, ZeroDivisionError):
            d[k] = 0                                     # stated but not a length: listed as not given
    miss = [k for k in ("height_in", "post_in") if not d[k]] + (["picket_in"] if d["picket_in"] == 0 else [])
    s = re.sub(r"(\d)\s*-\s*(\d+/\d+)", r"\1 \2", str(d["picket"] or "").lower())
    m = re.fullmatch(r"\s*(\d+\s+\d+/\d+|\d+/\d+|\d*\.?\d+)\s*(?:in\.?|\")?\s*(sq|square|rd|round)\.?(?:\s+(?:solid\s+)?bars?)?\s*", s)
    try:
        side = m and inches(m.group(1))
    except ZeroDivisionError:
        side = None
    d["picket_lbft"] = 0.0 if not d["picket_in"] else side and side ** 2 * (1 if m.group(2).startswith("sq") else math.pi / 4) * 12 * LB_IN3
    miss += ["picket bar size (solid sq or rd)"] if d["picket_lbft"] is None else []
    miss += ["wall side (left or right)"] if it.get("part") == "wall handrail" and d["wall"] not in ("left", "right") else []
    d["why"] = ", ".join(miss) + " not given" if miss else None
    return d


def rail_out(out, it, tab, size, drawn, ps, hit, count, rs, pipe_lbft, flags, consumes):
    """Rail row (LF, lines, posts, pickets, lb from rails.rail_run) and, for a drawn rail, one mesh per run. A by-others
    or count > 1 rail is measured the same way (count x each piece not already in the frame; with no level, in plan) and
    not drawn; one missing its dims gets LF only."""
    runs = [(pts, 1) for _, pts in drawn] if drawn else [(pts, count - bool(h)) for (_, pts), h in zip(ps, hit)]
    tot, lines = collections.Counter(), None
    for k, (pts, mult) in enumerate(runs):
        if any(p[2] is None for p in pts):               # a not-drawn rail with no level: measured in plan, as plen()
            pts = [[p[0], p[1], 0.0] for p in pts]
        tot["length_ft"] += mult * rails.run_length(pts)
        if rs["why"] or not pipe_lbft:
            continue
        v, f, q = rails.rail_run({"polyline": pts, "kind": it["part"], "height_in": rs["height_in"], "post_in": rs["post_in"],
                                  "picket_in": rs["picket_in"], "wall": rs["wall"]}, pipe_lbft, rs["picket_lbft"])
        for x in ("posts", "pickets", "lb"):
            tot[x] += mult * q[x]
        lines = q["lines"]
        if drawn and v:
            out["meshes"].append({"name": it["id"] + (f" #{k}" if len(runs) > 1 else ""), "collection": "Misc/rail", "kind": "mesh",
                                  "layer": "misc", "verts": [round(c, 4) for p in v for c in p], "faces": f})
    if runs and not lines:
        flags.append(f"lb not computed: {rs['why'] or f'lb/ft of {size}'}")
    stated = (it.get("dims") or {}).get("lines")
    if lines and stated is not None and stated != lines:
        flags.append(f"reader states {stated} lines; built {lines} ({it['part']})")
    lf = round(tot["length_ft"], 1) or None
    r, miss = row(it, tab, size, len(runs) or count, lf, None, None, flags, consumes)
    ok = lines and not miss
    r.update(size=size, unit="lf", qty=lf, length_ft=lf, pipe_size=size, lines=lines, lf=lf, posts=tot["posts"] if ok else None,
             pickets=tot["pickets"] if ok else None, lb=round(tot["lb"], 1) if ok else None,
             description=", ".join(x for x in (r["description"], (it.get("dims") or {}).get("infill")) if x))
    out["est"].append(r)
    out["bins"]["members" if drawn else "quantities"].append(it["id"])
    if miss or (runs and not lines):
        out["not_given"].append({"id": it["id"], "missing": miss or rs["why"] or f"lb/ft of {size}", "source": it.get("source")})


def build(S, items, K, frame, shapes, plf, consumes):
    """Core items (each carrying its reader's name in "reader") into bins, estimate rows, members and meshes."""
    bins = {b: [] for b in ("members", "quantities", "rfi", "in_model")}
    out = {"bins": bins, "duplicates": [], "members": [], "meshes": [], "est": [], "rfi": [], "not_given": [], "in_model": [],
           "problems": []}
    model = collections.defaultdict(list)
    for m in frame:
        if S.size(m.get("size")):
            model[build3d.norm(S.size(m["size"]))].append(m)
    kept = []                                    # (reader, category, size key, piece, item) of every piece kept so far
    rv = lambda v: K[v]["value"] if isinstance(v, str) and v in K else v
    # a rail repeated by another reader must also agree on what it is: part and the dims that shape it
    sig = lambda x: (x["supply"], x["design"], x.get("count") or 1) + (
        (x.get("part"),) + tuple(rv((x.get("dims") or {}).get(k)) for k in ("height_in", "post_in", "picket_in", "picket", "wall"))
        if x["category"] == "rail" else ())
    # stated supplies first (stable): a repeat that leaves supply unstated loses to the stated row, whatever the file order
    for it in sorted(items, key=lambda it: it["supply"] == "not stated"):
        flags = list(it.get("flags") or [])
        sz = assumed(it["id"], it.get("size"), K, flags)                    # a size may name an assumed constant
        it = dict(it, size=None if sz is None else str(sz))
        size = S.size(it["size"])
        tab = tab_of(it, size)
        try:
            ps = [] if it["shape"] == "none" else pieces(S, it, flags)
        except ValueError as e:
            out["problems"].append(f"item {it['id']}: {e}")
            continue
        if ps and it.get("space") == "elev_pt":
            assumed(it["id"], S.elev[(it["reader"], str(it["view"]))][1], K, flags)
        count, key = it.get("count") or 1, build3d.norm(size or "")
        if it["shape"] in ("line", "polyline") and it["category"] != "ladder" and \
                any(plen(pts[i:i + 2]) < 0.01 for _, pts in ps for i in range(len(pts) - 1)):     # a plumb ladder with no Z is priced
            out["problems"].append(f"item {it['id']}: a segment of zero length (a point item is shape point)")
            continue
        same = [next((k[4] for k in kept if k[0] != it["reader"] and k[1:3] == (it["category"], key) and
                      same_line(p, k[3], it["shape"] == k[4]["shape"] == "outline")), None) for p in ps]
        for o in {o["id"]: o for o in same if o}.values():
            a, b = sig(o), sig(it)
            if a != b and not (a[1:] == b[1:] and b[0] == "not stated"):        # this row's 'not stated' loses nothing
                out["problems"].append(f"item {it['id']} ({it['reader']}) repeats {o['id']} ({o['reader']}) but disagrees: "
                                       f"supply, design, count {b} vs {a}")
        kept += [(it["reader"], it["category"], key, p, it) for p, o in zip(ps, same) if not o]
        if ps and all(same):
            ids = list(dict.fromkeys(o["id"] for o in same))
            out["duplicates"].append({"id": it["id"], "same_as": ids[0] if len(ids) == 1 else ids})
            continue
        flags += [f"{lv} already listed as {o['id']} ({o['reader']}): not added" for (lv, _), o in zip(ps, same) if o]
        ps = [p for p, o in zip(ps, same) if not o]
        if stair_ea(it, size):                   # by others too: its count is kept on Note Only
            stair_out(out, it, tab, size, ps, count, K, flags, consumes)
            continue
        if it["category"] == "stair" and it["design"] == "delegated" and tab != "Note Only":
            flags.append("delegated design: weighed at the printed size (the stair designer may change it)")
        if it["category"] == "ladder":
            ladder_out(out, it, tab, ps, count, K, flags, consumes)
            continue
        if it["category"] == "deck" or it["shape"] == "outline":
            area_out(out, it, tab, ps, count, K, flags, consumes)
            continue
        tw = plate_tw(it, K, flags) if it["category"] == "bent_plate" or (size or "").startswith("PL") else None
        rs = rail_dims(it, K, flags) if it["category"] == "rail" else None
        quantity = it["supply"] == "by others" or it["shape"] in ("point", "none") or count > 1
        nolv = [lv for lv, pts in ps if any(p[2] is None for p in pts)]
        why = None
        if quantity:                             # not drawn: needs no position, level or weighable size
            pass
        elif size is None:
            why = "size not given"
        elif it["category"] == "bent_plate" or size.startswith("PL"):
            why = None if tw else f"{'girth' if it['category'] == 'bent_plate' else 'width'} or thickness not given"
        elif key not in shapes:
            why = f"size {size} not in the shapes table"
        elif rs and rs["why"]:
            why = rs["why"]
        if not quantity and not why and nolv:
            why = "level not given" + ("" if nolv == [None] else f" ({', '.join(nolv)}: no T/steel)")
        if why:
            bins["rfi"].append(it["id"])
            out["rfi"].append({"id": it["id"], "question": f"{it.get('part') or it['category']} {it.get('size') or ''}: {why}",
                               "source": it.get("source")})
            continue
        # a count > 1 line is tested too: the frame member is one of its count
        lines = it["shape"] in ("line", "polyline") and it["supply"] != "by others" and not nolv
        hit = [next((m["name"] for m in model[key] if all(on_member(p, q, m) for p, q in zip(pts, pts[1:]))), None)
               if lines else None for _, pts in ps]
        drawn = []
        if not quantity:
            drawn = [p for p, h in zip(ps, hit) if not h]
            if not drawn:
                bins["in_model"].append(it["id"])
                out["in_model"].append({"id": it["id"], "model_member": hit[0] if len(hit) == 1 else hit})
                continue
        flags += [f"{lv or 'piece'} already in the model ({h}): {f'1 of {count} ' if quantity else ''}not added"
                  for (lv, _), h in zip(ps, hit) if h]
        if quantity and not lines and it["supply"] != "by others" and model.get(key):    # the frame has this size
            flags.append("count from the reader, not checked against the frame")
        if rs:
            rail_out(out, it, tab, size, drawn, ps, hit, count, rs, plf.get(key), flags, consumes)
            continue
        if drawn:
            n, total = len(drawn), sum(plen(pts) for _, pts in drawn)
        else:
            n = count * (len(ps) or max(1, len(it.get("levels") or []))) - sum(map(bool, hit))
            total = sum((count - bool(h)) * plen(pts) for (_, pts), h in zip(ps, hit)) if it["shape"] in ("line", "polyline") else None
        if not total and (it.get("dims") or {}).get("len_in") is not None:
            try:
                total = n * num(dim(it, "len_in", K, flags)) / 12
            except (ValueError, ZeroDivisionError):
                out["problems"].append(f"item {it['id']}: dims len_in {it['dims']['len_in']!r} not a length in inches")
        bins["members" if drawn else "quantities"].append(it["id"])
        r, miss = row(it, tab, size, n, total, tw, plf.get(key), flags, consumes)
        out["est"].append(r)
        if miss:
            out["not_given"].append({"id": it["id"], "missing": miss, "source": it.get("source")})
        for lv, pts in drawn:
            for k, (p, q) in enumerate(zip(pts, pts[1:])):
                name = it["id"] + (f" {lv}" if lv and len(it.get("levels") or []) > 1 else "") + (f" #{k}" if len(pts) > 2 else "")
                L, run, rise = math.dist(p, q), math.dist(p[:2], q[:2]), abs(q[2] - p[2])
                # a steep piece that leans is a brace: build3d's column frame keeps the section on X, which shears it
                m = {"name": name, "kind": "beam" if rise <= run else "column" if run <= 0.02 * rise else "brace", "size": size,
                     "p0": [round(c, 3) for c in p], "p1": [round(c, 3) for c in q], "level": lv, "collection": f"Misc/{it['category']}",
                     "category": it["category"], "part": it.get("part"), "supply": it["supply"], "design": it["design"],
                     "basis": it["basis"], "src": it.get("source"), "flags": flags, "length_ft": round(L, 2),
                     "weight_lb": round(L * (tw[0] * tw[1] * 12 * LB_IN3 if tw else plf.get(key) or 0), 1),
                     "plate": {"t_in": tw[0], "w_in": tw[1]} if tw else None}
                out["members"].append(m)
                if tw:                                    # plate standing on the line: thickness across, girth or width up
                    ax, uw, uh, _ = build3d.frame(p, q, "beam", None)
                    vs, fs = connections.box([(p[i] + q[i]) / 2 for i in range(3)], ax, uw, uh, L * 12, tw[0], tw[1])
                else:
                    vs, fs = build3d.member_mesh(dict(m, web="x"), shapes)
                out["meshes"].append({"name": name, "collection": m["collection"], "kind": "mesh", "layer": "misc",
                                      "verts": [round(c, 4) for v in vs for c in v], "faces": fs})
    return out


def main(sd):
    for n in OUTPUTS:                           # first: after a refused or crashed run the last good run's files would read as its
        if os.path.exists(os.path.join(sd, "data", n)):
            os.remove(os.path.join(sd, "data", n))
    S = assemble.Set(sd)
    S.planes, bad = collections.defaultdict(list), []    # sloped levels: tools/elevations.py planes, named as it names them
    num2 = lambda v: isinstance(v, list) and len(v) == 2 and all(isinstance(c, (int, float)) for c in v)
    for k, pl in enumerate(json.load(open(os.path.join(sd, "skel", "levels.json"))).get("planes") or []):
        ok = isinstance(pl, dict) and pl.get("level") and isinstance(pl.get("area_ft"), dict) and num2(pl["area_ft"].get("X")) \
            and num2(pl["area_ft"].get("Y")) and isinstance(pl.get("z"), list) and len(pl["z"]) == 3 \
            and all(isinstance(c, (int, float)) for c in pl["z"])
        if ok:
            S.planes[pl["level"]].append(dict(pl, name=f"{pl['level']}#{k}"))
        else:
            bad.append(f"skel/levels.json plane {k}: needs level, area_ft {{X: [lo, hi], Y: [lo, hi]}} and z [a, b, c]")
    readers, problems = load(sd, set(S.tos))
    problems += bad
    if not readers and not problems:
        print(f"no misc/*.json reader files in {sd}: nothing built (misc steel not read yet)")
        return
    gates = prelist_gates(sd, readers)
    if gates is None:
        print("pre-list gates skipped: no misc/prelist.json (claimed-once and every-category checks not run)")
    problems += gates or []
    K, kp = constants(readers, S.conf)
    problems += kp
    text = lambda v: ", ".join(str(x) for x in v.values()) if isinstance(v, dict) else "; ".join(map(str, v)) if isinstance(v, list) else v
    items = [dict(it, reader=r["reader"], **{k: text(it[k]) for k in ("source", "scope_note") if isinstance(it.get(k), (dict, list))})
             for r in readers for it in r.get("items", [])]          # a reader that wrote source as {sheet, tile, detail}: one text
    problems += [f"item {it['id']}: dims {k} {v!r} names no assumed constant" for it in items for k, v in (it.get("dims") or {}).items()
                 if k in RESOLVED and (k not in RAIL_DIMS or it.get("category") == "rail" or (k, it.get("category")) == ("height_in", "ladder"))
                 and isinstance(v, str)
                 and re.fullmatch(r"[A-Z][A-Z0-9_]*", v) and v not in K]
    S.elev, lines = {}, grid_lines(sd) if any(r.get("elevations") for r in readers) else {}
    for r in readers if not problems else []:
        for ev in r.get("elevations", []):
            fn, pr = elev_map(ev, lines, K)
            S.elev[(r["reader"], str(ev["view"]))] = (fn, ev["offset"])
            problems += [f"{r['reader']}: {p}" for p in pr]
    consumes = collections.defaultdict(list)
    for r in readers:
        for c in r.get("claims", []):
            if c.get("item") is not None:
                consumes[c["item"]].append(c["id"])

    @functools.lru_cache(None)
    def fams(page):
        pdf = fitz.open(S.conf["pdf"])                   # only hatch items need the PDF
        return hatch_families(pdf[page - 1]) if 1 <= page <= len(pdf) else []
    grat = [it for it in items if it.get("category") == "grating" and it.get("shape") == "hatch"]
    later = [it for it in items if it not in grat and it.get("shape") == "hatch"]     # only grating hatch is measured
    core = [it for it in items if it not in grat and it not in later]
    est, meshes, rfi, res = [], [], [], None
    if not problems:
        owned = []                               # (item, levels, (page, view), region) of every view that measured hatch
        for it in grat:
            row_, ms, rq, pr, own = grating(S, it, K, fams)
            est.append(row_)
            meshes += ms
            rfi += rq
            problems += pr
            owned += [(it["id"], set(it["levels"]), k, reg) for k, reg in own.items()]
        # two views owning one area count it twice, in one item or across items on a shared level; one view twice is fine
        # (its families are different lines, and a hatch id is measured for one item only)
        problems += [f"p{a[2][0]} view {a[2][1]} ({a[0]}) and p{b[2][0]} view {b[2][1]} ({b[0]}) own overlapping areas on "
                     f"{', '.join(sorted(a[1] & b[1]))}, which would count twice"
                     for i, a in enumerate(owned) for b in owned[i + 1:] if a[2] != b[2] and a[1] & b[1] and overlap(a[3], b[3])]
        if core:
            path = os.path.join(sd, "data", "model_members.json")
            frame = json.load(open(path)) if os.path.exists(path) else []
            if not frame:
                print("no data/model_members.json: nothing can be in_model")
            res = build(S, core, K, frame, *tables(), consumes)
            problems += res["problems"]
    if problems:
        print(f"{len(problems)} problems:\n  " + "\n  ".join(problems))
        sys.exit(1)
    res = res or build(S, [], K, [], {}, {}, consumes)
    bins = dict(res["bins"], quantities=[it["id"] for it in grat] + res["bins"]["quantities"])
    assert len(items) == sum(map(len, bins.values())) + len(res["duplicates"]) + len(later), "an item left every bin"
    if later:
        print("not built this round (rows kept in the reader files):", dict(collections.Counter(x["category"] for x in later)))
    nps, have = collections.defaultdict(list), {it["category"] for it in items}
    for r in readers:
        for n in r.get("not_present", []):
            nps[n["category"]].append((r["reader"], n["where_looked"]))
    if set(nps) & have:                          # one reader's sheets lacked it, another's had it
        print("not_present dropped, the category has rows:", ", ".join(sorted(set(nps) & have)))
    est += res["est"] + [{"tab": "Note Only", "id": f"not present: {c}", "category": c, "size": None, "unit": None, "qty": 0,
                          "length_ft": None, "description": f"Not present ({'; '.join(str(w) for _, w in v)})",
                          "source": ", ".join(r for r, _ in v), "flag": "", "estimated": False, "basis": None, "consumes": [],
                          "supply": None, "design": None} for c, v in nps.items() if c not in have]
    meshes += res["meshes"]
    qs = [dict(q, reader=r["reader"]) for r in readers for q in r.get("questions", [])]
    qs += [{"question": f, "item": e["id"]} for e in est if e["category"] == "grating" for f in e["flag"].split("; ")
           if f.split(" ")[0].rstrip(":") in e["consumes"]]
    out = {"misc_estimate.json": est, "misc_meshes.json": meshes, "misc_members.json": res["members"],
           "misc_questions.json": {"not_given": res["not_given"], "rfi": rfi + res["rfi"], "assumed": [K[k] for k in sorted(K)],
                                   "questions": qs, "not_built": [{"id": it["id"], "category": it["category"]} for it in later],
                                   "in_model": res["in_model"], "duplicates": res["duplicates"],
                                   "bins": dict({k: len(v) for k, v in bins.items()}, duplicates=len(res["duplicates"]),
                                                not_built=len(later), items=len(items))}}
    for name, data in out.items():
        json.dump(data, open(os.path.join(sd, "data", name), "w"), **({"separators": (",", ":")} if name == "misc_meshes.json" else {"indent": 1}))
    for e in est:
        if e["category"] != "grating" or "areas" not in e:
            continue
        print(f"{e['id']} ({e['tab']}): {e['sf']:,} sf" + (f" x {e['lb_sf']} lb/sf = {e['total_lb']:,} lb" if e.get("lb_sf") else
                                                         "" if e["tab"] == "Note Only" else ", lb/sf not computed")
              + f"  ({e['flag'] or 'no flags'})")
        for a in e["areas"]:
            print(f"   {a['hatch_id']} p{a['page']} view {a['view']}: rows {a['sf_rows']:,} sf, columns {a['sf_cols']} sf")
    if core:
        print(f"core: {len(core)} items -> members {len(bins['members'])} ({len(res['members'])} pieces, "
              f"{sum(m['weight_lb'] for m in res['members']):,.0f} lb), quantities {len(res['bins']['quantities'])} "
              f"({sum(e['qty'] for e in res['est'] if e['id'] in set(res['bins']['quantities']) and e['unit'] == 'ea'):,} pieces), "
              f"rfi {len(res['rfi'])}, in_model {len(res['in_model'])}, duplicates {len(res['duplicates'])}, not given {len(res['not_given'])}")
        rr = [e for e in res["est"] if e["category"] == "rail"]
        if rr:
            print(f"rails: {len(rr)} rows, {sum(e['lf'] or 0 for e in rr):,.0f} LF, {sum(e['lb'] or 0 for e in rr):,.0f} lb "
                  f"({sum(e['id'] in set(res['bins']['members']) for e in rr)} drawn; by others and count > 1 measured, not drawn)")
    idle = sorted(set(S.conf.get("misc_assumed") or {}) - {a.get("name") for r in readers for a in r.get("assumed", [])})
    if idle:
        print("config misc_assumed names a constant no reader declares (a typo?):", ", ".join(idle))
    size = os.path.getsize(os.path.join(sd, "data", "misc_meshes.json"))
    print(f"{len(est)} estimate rows, {len(meshes)} meshes (misc_meshes.json {size // 1024} KB), {len(rfi) + len(res['rfi'])} RFI rows, "
          f"{sum(len(k['users']) > 0 for k in K.values())} assumed constants in use")


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
