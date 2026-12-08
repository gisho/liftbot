import contextlib
import io
import json
import math
import os
import re
import sys
import tempfile
import unittest
import unittest.mock

import fitz

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import misc_steel as M

# Synthetic plan at 12 pt/ft: a 10 x 5 ft hatch with its corner at (60, 60) pt, rows every 3 pt, columns every 6 pt.
X0, Y0, K, PR, PC = 60.0, 60.0, 12.0, 3.0, 6.0
AX, AY = [1 / K, 0, -X0 / K], [0, -1 / K, (Y0 + 5 * K) / K]          # X = (x - 60) / 12, Y = (120 - y) / 12
OPEN = {"X": [None, None], "Y": [None, None]}
ITEM = {"id": "G1", "category": "grating", "part": "bar grating", "size": "test", "shape": "hatch", "hatch_ids": ["H1-0"],
        "levels": ["L1"], "count": 1, "dims": {"bar": "1 x 1/4 @ 1", "cross_bar": "CROSS"}, "supply": "sub",
        "design": "drawn", "basis": "printed", "source": "synthetic"}


def page():
    doc = fitz.open()
    pg = doc.new_page(width=400, height=400)
    for k in range(20):
        pg.draw_line((X0, Y0 + PR / 2 + k * PR), (X0 + 10 * K, Y0 + PR / 2 + k * PR), color=(0.5, 0.5, 0.5), width=0.3)
        pg.draw_line((X0 + PC / 2 + k * PC, Y0), (X0 + PC / 2 + k * PC, Y0 + 5 * K), color=(0.5, 0.5, 0.5), width=0.3)
    for y in (200, 203, 211, 219.5, 232, 241, 260, 262, 281, 300, 317, 333):      # irregular: not a hatch
        pg.draw_line((60, y), (300, y), color=(0, 0, 0), width=1.0)
    return doc, pg


def view(region, box=None):
    return {"view": None, "box": box, "ax": AX, "ay": AY, "region": region, "sheet": ""}


def write_set(d, items, misc_assumed=None, sheets=None, draw=None):
    doc, pg = page()
    if draw:
        draw(pg)
    doc.save(os.path.join(d, "plan.pdf"))
    for sub in ("skel", "misc", "data"):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    json.dump({"pdf": os.path.join(d, "plan.pdf"), "plans": {}, "misc_assumed": misc_assumed or {}}, open(os.path.join(d, "config.json"), "w"))
    json.dump({"sheets": sheets or [{"page": 1, "view": None, "transform": {"X_ft": AX, "Y_ft": AY}, "owned_region_ft": OPEN}]},
              open(os.path.join(d, "skel", "grids.json"), "w"))
    json.dump({"levels": [{"name": "L1", "tos_steel_ft": 10.0}]}, open(os.path.join(d, "skel", "levels.json"), "w"))
    json.dump({"reader": "g", "assumed": [{"name": "CROSS", "value": "1/4 sq @ 4", "unit": "in", "basis": "test"}], "items": items},
              open(os.path.join(d, "misc", "g.json"), "w"))


class Hatch(unittest.TestCase):
    def test_finder_keeps_only_the_periodic_family(self):
        _, pg = page()
        fams = M.hatch_families(pg)
        self.assertEqual([f["id"] for f in fams], ["H1-0"])
        self.assertEqual((fams[0]["pitch"]["h"], fams[0]["pitch"]["v"]), (PR, PC))

    def test_area_rows_columns_and_ownership(self):
        _, pg = page()
        fam = M.hatch_families(pg)[0]
        m = M.measure(fam, view(OPEN))
        self.assertAlmostEqual(m["sf_rows"], 50, delta=0.5)
        self.assertAlmostEqual(m["sf_cols"], 50, delta=0.5)
        self.assertAlmostEqual(m["left_pt"], 0, delta=0.5)          # every line of the family is hatch
        self.assertEqual(len(m["rects"]), 1)                       # 20 equal rows merge into one box
        west, east = M.measure(fam, view({"X": [None, 6.0]})), M.measure(fam, view({"X": [6.0, None]}))
        self.assertAlmostEqual(west["sf_rows"], 30, delta=0.3)
        self.assertAlmostEqual(east["sf_rows"], 20, delta=0.3)
        self.assertAlmostEqual(east["sf_cols"], 20, delta=0.6)
        self.assertEqual(M.measure(fam, view(None))["sf_rows"], 0)  # null owned region owns nothing
        top = M.measure(fam, view(OPEN, box=[0, 0, 400, Y0 + 2.5 * K]))
        self.assertAlmostEqual(top["sf_rows"], 25, delta=0.3)       # clipped to the view's sheet box

    def test_opening_stray_line_and_rectangles(self):
        rows = {round(1.5 + 3 * k, 2): [(0.0, 40.0), (80.0, 120.0)] if 5 <= k < 10 else [(0.0, 120.0)] for k in range(20)}
        rows[300.0] = [(0.0, 120.0)]                                 # same style, no row a pitch away: not hatch
        st = M.strips(rows, 3.0)
        self.assertNotIn(300.0, st)
        self.assertAlmostEqual(sum(b - a for s in st.values() for a, b in s) * 3.0, (20 * 120 - 5 * 40) * 3.0)
        r = M.rects(st, 3.0)
        self.assertEqual(len(r), 4)                                  # full rows, two beside the opening, full rows
        self.assertAlmostEqual(sum((b - a) * (c1 - c0) for a, b, c0, c1 in r), (20 * 120 - 5 * 40) * 3.0)

    def test_lines_left_out_of_the_hatch(self):
        _, pg = page()
        pg.draw_line((200, 200), (260, 260), color=(0.5, 0.5, 0.5), width=0.3)      # skewed, same pen
        pg.draw_line((60, 300), (180, 300), color=(0.5, 0.5, 0.5), width=0.3)       # lone line, no row a pitch away
        m = M.measure(M.hatch_families(pg)[0], view(OPEN))
        self.assertAlmostEqual(m["sf_rows"], 50, delta=0.5)
        self.assertAlmostEqual(m["left_pt"], 60 * 2 ** 0.5 + 120, delta=0.5)

    def test_line_drawn_twice_is_one_row(self):
        _, pg = page()
        for k in range(20):                                          # every row again, 0.006 pt and 0.2 pt off (stroke 0.3)
            for off in (0.006, 0.2):
                pg.draw_line((X0, Y0 + PR / 2 + k * PR + off), (X0 + 10 * K, Y0 + PR / 2 + k * PR + off), color=(0.5, 0.5, 0.5), width=0.3)
        m = M.measure(M.hatch_families(pg)[0], view(OPEN))
        self.assertAlmostEqual(m["sf_rows"], 50, delta=0.5)

    def test_overlap_and_union(self):
        self.assertFalse(M.overlap({"X": [None, 5.0]}, {"X": [5.0, None]}))         # touching is not overlapping
        self.assertTrue(M.overlap({"X": [None, 8.0]}, {"X": [2.0, None], "Y": [None, None]}))
        self.assertFalse(M.overlap({"Y": [0.0, 1.0]}, {"Y": [2.0, 3.0]}))
        self.assertEqual(M.union([(0, 4), (2, 6), (8, 9)]), 7)

    def test_one_orientation_family(self):
        lines = [(X0 + PC / 2 + k * PC, Y0, Y0 + 5 * K) for k in range(20)]
        m = M.measure({"width": 0.3, "pitch": {"h": None, "v": PC}, "lines": {"h": [], "v": lines}}, view(OPEN))
        self.assertEqual((m["orient"], m["sf_cols"]), ("v", None))
        self.assertAlmostEqual(m["sf_rows"], 50, delta=0.5)


class Gates(unittest.TestCase):
    def test_duplicate_id_and_unknown_category(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "misc"))
            json.dump({"items": [ITEM]}, open(os.path.join(d, "misc", "a.json"), "w"))
            json.dump({"items": [ITEM, dict(ITEM, id="G2", category="widget")]}, open(os.path.join(d, "misc", "b.json"), "w"))
            _, problems = M.load(d, {"L1"})
            self.assertTrue(any("G1: duplicate id" in p for p in problems), problems)
            self.assertTrue(any("G2: unknown category 'widget'" in p for p in problems), problems)
            os.remove(os.path.join(d, "misc", "b.json"))
            self.assertEqual(M.load(d, {"L1"})[1], [])

    def test_prelist_gates(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "misc"))
            readers = [{"reader": "g", "claims": [{"id": "H1-0", "item": "G1"}], "items": [ITEM],
                        "not_present": [{"category": c, "where_looked": "all"} for c in M.CATEGORIES if c != "ladder"]}]
            self.assertIsNone(M.prelist_gates(d, readers))           # skipped without misc/prelist.json
            json.dump([{"id": "H1-0"}, {"id": "K2-0"}], open(os.path.join(d, "misc", "prelist.json"), "w"))
            self.assertEqual(M.prelist_gates(d, readers), ["pre-list id K2-0 claimed 0 times", "category ladder: no rows and no not_present row"])
            readers[0]["claims"] = [{"id": "H1-0", "item": "G9"}, {"id": "K2-0", "item": None}]
            self.assertEqual(M.prelist_gates(d, readers)[:2], ["claim H1-0 names item 'G9', which no reader lists",
                                                               "item G1 uses H1-0, which is claimed by 'G9'"])

    def test_count_hatch_reuse_and_assumed_rows(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "misc"))
            json.dump({"assumed": [{"value": 1}], "items": [dict(ITEM, count=0), dict(ITEM, id="G2", count="3"), dict(ITEM, id="G3", count=True)]},
                      open(os.path.join(d, "misc", "a.json"), "w"))
            p = M.load(d, {"L1"})[1]
            self.assertTrue(any("needs name and value" in x for x in p), p)
            self.assertEqual(sum("not a whole number" in x for x in p), 3, p)
            self.assertEqual(sum("H1-0 already measured for item G1" in x for x in p), 2, p)


class Grating(unittest.TestCase):
    def test_lb_sf_from_bars(self):
        self.assertEqual(M.bar("1 1/2 x 3/16 @ 1 3/16"), (1.5, 0.1875, 1.1875))
        self.assertEqual(M.bar('1-1/2" x 3/16" @ 1-3/16" o.c.'), (1.5, 0.1875, 1.1875))
        for bad in ("1 x 1/4", "1 x 1/4 x 2 @ 1", "1 x 1/4 @ 0", "1/4 x 1 sq @ 4"):
            self.assertRaises(ValueError, M.bar, bad)
        self.assertAlmostEqual(M.lb_sf("1 x 1/4 @ 1", "1/4 sq @ 4"), 12 * 0.25 * 3.4032 + 3 * 0.0625 * 3.4032, places=6)

    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            write_set(d, [ITEM], misc_assumed={"CROSS": "1/4 sq @ 2"})
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                M.main(d)
            self.assertIn("pre-list gates skipped", out.getvalue())
            J = lambda n: json.load(open(os.path.join(d, "data", n)))
            row = J("misc_estimate.json")[0]
            self.assertEqual((row["tab"], row["sf"], row["supply"]), ("Grating", 50, "sub"))
            self.assertAlmostEqual(row["lb_sf"], round(M.lb_sf("1 x 1/4 @ 1", "1/4 sq @ 2"), 2))
            self.assertIn("assumed CROSS = 1/4 sq @ 2 (config misc_assumed)", row["flag"])
            self.assertEqual(J("misc_members.json"), [])
            self.assertEqual(J("misc_questions.json")["assumed"][0]["users"], ["G1"])
            mesh = J("misc_meshes.json")
            self.assertEqual((len(mesh), mesh[0]["layer"]), (1, "misc"))
            z = {round(c / 0.3048, 3) for c in mesh[0]["verts"][2::3]}
            self.assertEqual(z, {10.0, round(10 + 1 / 12, 3)})       # T/steel up by the 1 in bar depth

    def test_build_flags_questions_and_every_item_problem(self):
        embed = {"id": "E1", "category": "other", "shape": "hatch", "hatch_ids": ["H1-9"], "levels": ["L1"], "supply": "SSE",
                 "design": "drawn", "basis": "printed", "source": "s"}
        skew = lambda pg: pg.draw_line((200, 200), (260, 260), color=(0.5, 0.5, 0.5), width=0.3)
        with tempfile.TemporaryDirectory() as d:
            write_set(d, [dict(ITEM, count=3), embed], draw=skew)
            with contextlib.redirect_stdout(io.StringIO()):
                M.main(d)
            J = lambda n: json.load(open(os.path.join(d, "data", n)))
            row, q = J("misc_estimate.json")[0], J("misc_questions.json")
            self.assertEqual((row["sf"], len(J("misc_meshes.json"))), (150, 1))
            self.assertIn("count 3: drawn once", row["flag"])
            self.assertEqual([(x["item"], "not counted as hatch" in x["question"]) for x in q["questions"]], [("G1", True)])
            self.assertEqual(q["not_built"], [{"id": "E1", "category": "other"}])         # only grating hatch is measured
            write_set(d, [dict(ITEM, hatch_ids=["H1-5"]), dict(ITEM, id="G2", hatch_ids=["H1-6"])])
            out = io.StringIO()
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
                M.main(d)
            self.assertIn("G1: H1-5 is not a hatch family", out.getvalue())
            self.assertIn("G2: H1-6 is not a hatch family", out.getvalue())

    def test_by_others_is_note_only_and_not_drawn(self):
        with tempfile.TemporaryDirectory() as d:
            write_set(d, [dict(ITEM, supply="by others")])
            with contextlib.redirect_stdout(io.StringIO()):
                M.main(d)
            row = json.load(open(os.path.join(d, "data", "misc_estimate.json")))[0]
            self.assertEqual((row["tab"], row["unit"], row["qty"], "lb_sf" in row), ("Note Only", "SF", 50, False))
            self.assertEqual(json.load(open(os.path.join(d, "data", "misc_meshes.json"))), [])

    def test_build_refuses_bad_readers_and_removes_old_outputs(self):
        sheet = lambda view, region, box: {"page": 1, "view": view, "sheet_box_pt": box, "transform": {"X_ft": AX, "Y_ft": AY},
                                           "owned_region_ft": region}
        cases = {"widget": ([ITEM, dict(ITEM, id="G2", category="widget")], None),
                 "overlapping areas": ([ITEM], [sheet("a", {"X": [None, 8.0]}, [0, 0, 400, 400]), sheet("b", {"X": [2.0, None]}, [0, 0, 400, 400])]),
                 "0 sf measured": ([ITEM], [sheet(None, None, None)]),
                 "without a transform": ([ITEM], [sheet("1", OPEN, [0, 0, 400, 200]), {"page": 1, "view": "2", "sheet_box_pt": [0, 200, 400, 400]}])}
        for why, (items, sheets) in cases.items():
            with tempfile.TemporaryDirectory() as d:
                write_set(d, [ITEM])
                with contextlib.redirect_stdout(io.StringIO()):
                    M.main(d)                                            # a good run first: its outputs must not survive
                write_set(d, items, sheets=sheets)
                out = io.StringIO()
                with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as e:
                    M.main(d)
                self.assertEqual(e.exception.code, 1)
                self.assertIn(why, out.getvalue())
                self.assertEqual(os.listdir(os.path.join(d, "data")), [])
        with tempfile.TemporaryDirectory() as d:                         # a crash too: outputs go before anything is read
            write_set(d, [ITEM])
            with contextlib.redirect_stdout(io.StringIO()):
                M.main(d)
            open(os.path.join(d, "misc", "z.json"), "w").write("{not json")
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
                M.main(d)
            self.assertEqual(os.listdir(os.path.join(d, "data")), [])

    def test_two_pages_owning_one_area_on_one_level(self):
        with tempfile.TemporaryDirectory() as d:
            sheets = [{"page": p, "view": None, "transform": {"X_ft": AX, "Y_ft": AY}, "owned_region_ft": OPEN} for p in (1, 2)]
            items = [ITEM, dict(ITEM, id="G2", hatch_ids=["H2-0"])]
            write_set(d, items, sheets=sheets)
            doc = fitz.open(os.path.join(d, "plan.pdf"))
            doc.fullcopy_page(0)                                         # page 2 draws the same hatch at the same place
            doc.save(os.path.join(d, "plan2.pdf"))
            conf = json.load(open(os.path.join(d, "config.json")))
            json.dump(dict(conf, pdf=os.path.join(d, "plan2.pdf")), open(os.path.join(d, "config.json"), "w"))
            out = io.StringIO()
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
                M.main(d)
            self.assertIn("p1 view None (G1) and p2 view None (G2) own overlapping areas on L1", out.getvalue())
            json.dump({"levels": [{"name": "L1", "tos_steel_ft": 10.0}, {"name": "L2", "tos_steel_ft": 20.0}]},
                      open(os.path.join(d, "skel", "levels.json"), "w"))
            r = json.load(open(os.path.join(d, "misc", "g.json")))
            r["items"][1]["levels"] = ["L2"]                             # another level may overlap in plan
            json.dump(r, open(os.path.join(d, "misc", "g.json"), "w"))
            with contextlib.redirect_stdout(io.StringIO()):
                M.main(d)
            self.assertEqual([e["sf"] for e in json.load(open(os.path.join(d, "data", "misc_estimate.json")))], [50, 50])


# ---------- core ----------
SHAPES = {"W8X10": {"type": "W", "kind": "I", "d": 7.89, "bf": 3.94, "tw": 0.17, "tf": 0.205},
          "L3X3X1/4": {"type": "L", "kind": "L", "d": 3.0, "bf": 3.0, "tw": 0.25, "tf": 0.25},
          "PIPE1-1/2STD": {"type": "PIPE", "kind": "round", "d": 1.9, "bf": 1.9, "tw": 0.145, "tf": 0.145}}
PLF = {"W8X10": 10.0, "L3X3X1/4": 4.9, "PIPE1-1/2STD": 2.72}
CORE = {"category": "other", "part": "beam", "size": "W8X10", "shape": "line", "space": "ft", "levels": ["L1"], "count": 1,
        "supply": "SSE", "design": "drawn", "basis": "printed", "source": "synthetic"}


def core_set(d, readers, frame=()):
    """A set with levels L1 (10 ft) and L2 (20 ft), the synthetic plan transform and the given reader files."""
    write_set(d, [])
    os.remove(os.path.join(d, "misc", "g.json"))
    json.dump({"levels": [{"name": "L1", "tos_steel_ft": 10.0}, {"name": "L2", "tos_steel_ft": 20.0}, {"name": "UPPER", "tos_steel_ft": None}]},
              open(os.path.join(d, "skel", "levels.json"), "w"))
    json.dump(list(frame), open(os.path.join(d, "data", "model_members.json"), "w"))
    for name, items in readers.items():
        json.dump({"reader": name, "items": items, "assumed": [{"name": "GIRTH", "value": 8.0, "unit": "in", "basis": "test"}],
                   "not_present": [{"category": "ladder", "where_looked": "all sheets"}]}, open(os.path.join(d, "misc", f"{name}.json"), "w"))


def run(d):
    orig = M.tables
    M.tables = lambda: (SHAPES, PLF)                      # manuals/ is not in the repo: sections inline
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            M.main(d)
    finally:
        M.tables = orig
    return {n: json.load(open(os.path.join(d, "data", f"misc_{n}.json"))) for n in ("estimate", "members", "meshes", "questions")}


class Core(unittest.TestCase):
    def test_plan_pt_to_ft_per_level_with_dz(self):
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {})
            S = M.assemble.Set(d)
            it = dict(CORE, space="plan_pt", page=1, pts=[[X0, Y0 + 5 * K], [X0 + 10 * K, Y0]], levels=["L1", "L2"], dz_ft=[0.0, -0.5])
            ps = M.pieces(S, it)
            self.assertEqual([lv for lv, _ in ps], ["L1", "L2"])
            for (lv, pts), z in zip(ps, (10.0, 20.0)):       # plan (60, 120) -> (0, 0); (180, 60) -> (10, 5)
                self.assertEqual([[round(c, 6) for c in p] for p in pts], [[0.0, 0.0, z], [10.0, 5.0, z - 0.5]])
            self.assertEqual(M.pieces(S, dict(it, levels=["UPPER"]))[0][1][0][2], None)     # null T/steel: level not given
            self.assertRaises(ValueError, M.pieces, S, dict(it, page=2))                      # no transform on that page
            self.assertEqual(len(M.pieces(S, dict(it, view="7"))), 2)                         # the only view has no label
            S.views[1][0]["view"] = "1"
            self.assertRaises(ValueError, M.pieces, S, dict(it, view="7"))                    # it has another label

    def test_bins_checksum_and_routing(self):
        frame = [{"name": "F1", "size": "W8X10", "p0": [0, 20, 10], "p1": [30, 20, 10]}]
        a = [dict(CORE, id="M1", pts=[[0, 0, 10], [10, 0, 10]]),                             # member
             dict(CORE, id="Q1", shape="none", count=4, dims={"len_in": 24}),                 # quantity, 4 x 2 ft
             dict(CORE, id="Q2", count=3, pts=[[0, 40, 10], [6, 40, 10]]),                   # 3 pieces of a 6 ft line
             dict(CORE, id="R1", size="not given", pts=[[0, 5, 10], [10, 5, 10]]),            # rfi: size
             dict(CORE, id="R2", levels=["UPPER"], pts=[[0, 8], [10, 8]]),                    # rfi: level
             dict(CORE, id="I1", pts=[[5, 20.4, 10.2], [12, 20, 10]]),                        # on F1
             dict(CORE, id="B1", supply="by others", pts=[[0, 30, 10], [10, 30, 10]]),        # Note Only, not drawn
             dict(CORE, id="S1", category="embed", part="headed studs", size='3/4" x 6"', shape="none", count=12),
             dict(CORE, id="P1", category="embed", part="washer plate on anchor rods", size="PL1/2", shape="point", pts=[[3, 3, 0]],
                  dims={"t_in": 0.5, "w_in": 8, "len_in": 12}),
             dict(CORE, id="T1", shape="hatch", hatch_ids=["H1-0"])]                         # not built: hatch is grating only
        b = [dict(CORE, id="D1", pts=[[10.3, 0.2, 10.4], [0, 0, 10]])]                        # M1 again, other reader
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"a": a, "b": b}, frame)
            out = run(d)
        q, est = out["questions"], {e["id"]: e for e in out["estimate"]}
        self.assertEqual(q["bins"], {"members": 1, "quantities": 5, "rfi": 2, "in_model": 1, "duplicates": 1, "not_built": 1, "items": 11})
        self.assertEqual((q["duplicates"], q["in_model"]), ([{"id": "D1", "same_as": "M1"}], [{"id": "I1", "model_member": "F1"}]))
        self.assertEqual([r["id"] for r in q["rfi"]], ["R1", "R2"])
        self.assertIn("UPPER: no T/steel", q["rfi"][1]["question"])
        self.assertEqual((est["M1"]["tab"], est["M1"]["lb_ft"], est["M1"]["total_lb"]), ("Manual Entry", 10.0, 100.0))
        self.assertEqual((est["Q1"]["qty"], est["Q1"]["length_ft"], est["Q1"]["total_lb"]), (4, 2.0, 80.0))
        self.assertIn("count from the reader, not checked against the frame", est["Q1"]["flag"])     # the frame has W8X10
        self.assertNotIn("not checked against the frame", est["S1"]["flag"] or "")                   # no stud in the frame
        self.assertEqual((est["Q2"]["qty"], est["Q2"]["length_ft"], est["Q2"]["total_lb"]), (3, 6.0, 180.0))
        self.assertEqual((est["B1"]["tab"], est["B1"]["qty"], "total_lb" in est["B1"]), ("Note Only", 1, False))
        self.assertEqual((est["S1"]["tab"], est["S1"]["dia_len"], est["S1"]["qty"]), ("Bolts & Studs", '3/4" x 6"', 12))
        self.assertEqual((est["P1"]["tab"], est["P1"]["total_lb"]), ("Plate", round(0.5 * 8 * 12 * 0.2836, 1)))
        self.assertEqual(est["not present: ladder"]["tab"], "Note Only")
        self.assertEqual([m["name"] for m in out["members"]], ["M1"])                         # by others, rfi, in_model: not drawn
        self.assertEqual([(m["name"], m["layer"]) for m in out["meshes"]], [("M1", "misc")])

    def test_bent_plate_weight_from_assumed_girth(self):
        it = dict(CORE, id="BP1", category="bent_plate", part="edge plate", size="PL1/4", pts=[[0, 0, 10], [20, 0, 10]],
                  dims={"girth_in": "GIRTH"})
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"a": [it, dict(it, id="BP2", dims={}, pts=[[0, 9, 10], [20, 9, 10]])]})
            out = run(d)
        e, m = out["estimate"][0], out["members"][0]
        each = 0.25 * 8.0 * 240 * 0.2836                                                      # t x girth x len x 0.2836
        self.assertEqual((e["tab"], e["t_in"], e["w_in"], e["len_in"]), ("Bent Plate", 0.25, 8.0, 240.0))
        self.assertEqual((e["lbs_each"], e["total_lbs"], m["weight_lb"]), (round(each, 1), round(each, 1), round(each, 1)))
        self.assertIn("assumed GIRTH = 8.0", e["flag"])
        self.assertTrue(e["estimated"])
        self.assertEqual(out["questions"]["assumed"][0]["users"], ["BP1"])
        self.assertEqual(out["questions"]["rfi"][0]["id"], "BP2")                              # no girth: not guessed
        self.assertEqual(len(out["meshes"][0]["faces"]), 6)                                    # one plate box

    def test_in_model_collinear_inside_a_longer_member(self):
        col = {"name": "C1", "size": "W8X10", "p0": [0, 0, 0], "p1": [0, 0, 40]}
        self.assertTrue(M.on_member([0.3, 0, 10], [0, 0.2, 20], col))                         # a storey post inside
        self.assertTrue(M.on_member([0, 0, -0.8], [0, 0, 5], col))                             # ends within 1 ft past
        self.assertFalse(M.on_member([1.5, 0, 10], [1.5, 0, 20], col))                         # 1.5 ft off the line
        self.assertFalse(M.on_member([0, 0, 35], [0, 0, 45], col))                             # runs past the span
        self.assertFalse(M.on_member([0.9, 0, 10], [-0.9, 0, 10], col))                        # square across it
        frame = [{"name": "F1", "size": "W8X10", "p0": [0, 0, 10], "p1": [30, 0, 10]}]
        it = dict(CORE, id="X1", space="plan_pt", page=1, levels=["L1", "L2"], pts=[[X0 + 5 * K, Y0 + 5 * K], [X0 + 10 * K, Y0 + 5 * K]])
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"a": [it]}, frame)
            out = run(d)
        self.assertEqual([m["name"] for m in out["members"]], ["X1 L2"])                       # L1 is in the frame
        self.assertEqual(out["estimate"][0]["qty"], 1)
        self.assertIn("L1 already in the model (F1): not added", out["estimate"][0]["flag"])
        with tempfile.TemporaryDirectory() as d:                                                # count 2: F1 is one of them
            core_set(d, {"a": [dict(CORE, id="K1", count=2, pts=[[5, 0, 10], [15, 0, 10]])]}, frame)
            e = run(d)["estimate"][0]
        self.assertEqual((e["qty"], e["total_lb"], e["flag"]), (1, 100.0, "L1 already in the model (F1): 1 of 2 not added"))

    def test_duplicates_collapse_across_readers_only(self):
        it = dict(CORE, id="A1", pts=[[0, 0, 10], [10, 0, 10]])
        b = [dict(it, id="B1", size="w8x10", pts=[[10.5, 0, 10], [0.4, 0.3, 10.5]]),           # reversed, within 1 ft
             dict(it, id="B2", pts=[[0, 0, 12], [10, 0, 12]]),                                  # 2 ft higher: another piece
             dict(it, id="B3", size="L3X3X1/4")]                                                # another size
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"a": [it, dict(it, id="A2")], "b": b})
            q = run(d)["questions"]
        self.assertEqual(q["duplicates"], [{"id": "B1", "same_as": "A1"}])                     # A2: same reader, kept
        self.assertEqual(q["bins"]["members"], 4)
        for bad, why in ((dict(it, pts=[[0, 0, 10], [0, 0, 10]]), "A1: a segment of zero length"),
                         (dict(it, dz_ft="1"), "A1: dz_ft and a third coordinate must be numbers"),
                         (dict(it, levels=["L1", "L1"], pts=[[0, 0], [10, 0]]), "A1: a level listed twice"),
                         (dict(it, space="plan_pt", page="1"), "A1: plan_pt needs page as a whole number"),
                         (dict(it, category="bent_plate", size="PL1/4", dims={"girth_in": "GIRTH_IN"}),
                          "A1: dims girth_in 'GIRTH_IN' names no assumed constant"),
                         (dict(it, category="ladder", dims={"height_in": "LADDER_H"}), "A1: dims height_in 'LADDER_H' names no assumed constant")):
            with tempfile.TemporaryDirectory() as d:
                core_set(d, {"a": [bad]})
                with self.assertRaises(SystemExit), unittest.mock.patch.object(M, "tables", lambda: (SHAPES, PLF)), \
                        contextlib.redirect_stdout(io.StringIO()) as out:
                    M.main(d)
                self.assertIn(why, out.getvalue())

    def test_duplicates_per_piece_and_disagreement(self):
        a = [dict(CORE, id="A1", levels=["L1", "L2"], pts=[[0, 0], [10, 0]]),
             dict(CORE, id="A2", pts=[[0, 20], [10, 20]]),
             dict(CORE, id="L9", category="ladder", shape="none")]
        b = [dict(CORE, id="B1", supply="not stated", pts=[[0, 0], [10, 0]]),                 # A1 at L1: not stated loses nothing
             dict(CORE, id="B2", levels=["L1", "L2"], pts=[[0, 20], [10, 20]])]                # A2 at L1, new at L2
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"a": a, "b": b})
            out = run(d)
        self.assertEqual(out["questions"]["duplicates"], [{"id": "B1", "same_as": "A1"}])
        self.assertEqual([m["name"] for m in out["members"]], ["A1 L1", "A1 L2", "A2", "B2 L2"])
        self.assertIn("L1 already listed as A2 (a): not added", {e["id"]: e for e in out["estimate"]}["B2"]["flag"])
        self.assertFalse(any(e["id"] == "not present: ladder" for e in out["estimate"]))      # a reader lists a ladder
        for mine, other, why in (("SSE", {"supply": "by others"}, "('by others', 'drawn', 1) vs ('SSE', 'drawn', 1)"),
                                 ("SSE", {"count": 3}, "('SSE', 'drawn', 3) vs ('SSE', 'drawn', 1)"),
                                 ("SSE", {"design": "delegated"}, "('SSE', 'delegated', 1) vs ('SSE', 'drawn', 1)")):
            with tempfile.TemporaryDirectory() as d:
                core_set(d, {"a": [dict(CORE, id="A1", supply=mine, pts=[[0, 0, 10], [10, 0, 10]])],
                             "b": [dict(CORE, id="B1", pts=[[0, 0, 10], [10, 0, 10]], **other)]})
                with self.assertRaises(SystemExit), unittest.mock.patch.object(M, "tables", lambda: (SHAPES, PLF)), \
                        contextlib.redirect_stdout(io.StringIO()) as o:
                    M.main(d)
                self.assertIn(f"B1 (b) repeats A1 (a) but disagrees: supply, design, count {why}", o.getvalue())
        with tempfile.TemporaryDirectory() as d:                                                # file order does not matter:
            core_set(d, {"a": [dict(CORE, id="A1", supply="not stated", pts=[[0, 0, 10], [10, 0, 10]])],   # the stated row is kept
                         "b": [dict(CORE, id="B1", pts=[[0, 0, 10], [10, 0, 10]])]})
            out = run(d)
        self.assertEqual((out["questions"]["duplicates"], [m["supply"] for m in out["members"]]), ([{"id": "A1", "same_as": "B1"}], ["SSE"]))

    def test_an_outline_from_another_corner_is_a_duplicate(self):
        box = [[0, 0, 10], [8, 0, 10], [8, 6, 10], [0, 6, 10]]
        pl = dict(CORE, part="cover plate", size="PL3/8", shape="outline")
        pa = [[0, 30, 10], [8, 30, 10], [8, 36, 10]]                                            # an open run
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"a": [dict(pl, id="PA", pts=box), dict(CORE, id="RA", shape="polyline", pts=pa)],
                         "b": [dict(pl, id="PB", pts=box[2:] + box[:2]),                        # another start corner
                               dict(pl, id="PC", pts=(box[1:] + box[:1])[::-1]),                # and reversed
                               dict(CORE, id="RB", shape="polyline", pts=pa[1:] + pa[:1])]})     # a rotated run is another line
            out = run(d)
        self.assertEqual(out["questions"]["duplicates"], [{"id": "PB", "same_as": "PA"}, {"id": "PC", "same_as": "PA"}])
        self.assertEqual([e["id"] for e in out["estimate"] if e["tab"] == "Plate"], ["PA"])

    def test_plate_thickness_reads_hyphenated_fractions(self):
        for size in ("PL1-1/4", "PL 1-1/4X14", "PL1 1/4"):
            self.assertEqual(M.plate_t({"id": "X", "size": size}, {}, []), 1.25)

    def test_sloped_pieces_take_their_true_length(self):
        brace = dict(CORE, id="KB", part="knee brace", pts=[[0, 0, 10], [3, 0, 7]])                       # 45 deg, ft with Z
        plan = dict(CORE, id="KP", part="kicker", space="plan_pt", page=1, pts=[[X0, Y0 + 5 * K], [X0 + 3 * K, Y0 + 5 * K]],
                    dz_ft=[0.0, -3.0], levels=["L2"])                                                     # plan_pt + dz per point
        steep = dict(CORE, id="ST", part="strut", pts=[[0, 9, 10], [1, 9, 4]])                            # steeper than 45 deg
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"a": [brace, plan, steep]})
            out = run(d)
        mem, est = {m["name"]: m for m in out["members"]}, {e["id"]: e for e in out["estimate"]}
        for iid in ("KB", "KP"):
            self.assertEqual((mem[iid]["length_ft"], mem[iid]["weight_lb"]), (round(18 ** 0.5, 2), round(18 ** 0.5 * 10, 1)))
            self.assertEqual((est[iid]["length_ft"], est[iid]["total_lb"]), (round(18 ** 0.5, 2), round(18 ** 0.5 * 10, 1)))
        self.assertEqual((mem["KP"]["p0"][2], mem["KP"]["p1"][2]), (20.0, 17.0))
        p, q = [[c * 0.3048 for c in mem["ST"][k]] for k in ("p0", "p1")]
        L = math.dist(p, q)
        mesh = next(m for m in out["meshes"] if m["name"] == "ST")["verts"]
        along = [sum((v[i] - p[i]) * (q[i] - p[i]) / L for i in range(3)) for v in zip(mesh[::3], mesh[1::3], mesh[2::3])]
        self.assertAlmostEqual(min(along), 0, places=3)                                    # section square to the axis
        self.assertAlmostEqual(max(along), L, places=3)
        self.assertEqual((mem["KB"]["kind"], mem["ST"]["kind"]), ("beam", "brace"))

    def test_ladders_priced_by_height_or_each(self):
        lad = dict(CORE, category="ladder", part="fixed ladder", size=None, dims={"w_in": 18})
        a = [dict(lad, id="LD", pts=[[0, 0, 10], [0, 0, 22]]),                                          # drawn, plumb
             dict(lad, id="LH", shape="none", count=2, levels=["L1", "L2"], dims={"height_in": 120}),     # 2 per level x 10 ft
             dict(lad, id="LC", part="ladder with cage", shape="none", dims={}),                         # no height: each
             dict(lad, id="LK", shape="none", dims={"height_in": 120, "cage": True}),                    # a cage in dims
             dict(lad, id="LB", supply="by others", pts=[[5, 0, 10], [5, 0, 20]]),
             dict(lad, id="LU", space="plan_pt", page=1, levels=["UPPER"], pts=[[X0, Y0], [X0, Y0]], dz_ft=[0, 12],
                  dims={"height_in": 144})]                                                              # plumb, no T/steel: dims
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"a": a})
            out = run(d)
        est = {e["id"]: e for e in out["estimate"]}
        self.assertEqual({i: (e["tab"], e["unit"], e["qty"], e["height_ft"]) for i, e in est.items()},
                         {"LD": ("Ladders", "ft", 12.0, 12.0), "LH": ("Ladders", "ft", 40.0, 10.0), "LC": ("Ladders", "ea", 1, None),
                          "LK": ("Ladders", "ft", 10.0, 10.0),
                          "LB": ("Note Only", "ft", 10.0, 10.0), "LU": ("Ladders", "ft", 12.0, 12.0)})
        for i in ("LC", "LK"):
            self.assertIn("cage: not drawn or weighed", est[i]["flag"])
        self.assertIn("height not given: priced each", est["LC"]["flag"])
        self.assertIn("plumb ladder: rungs drawn along X", est["LD"]["flag"])
        self.assertEqual(([m["name"] for m in out["meshes"]], out["members"]), (["LD"], []))         # by others, count only: not drawn
        z = [c / 0.3048 for c in out["meshes"][0]["verts"][2::3]]
        self.assertEqual((round(min(z), 3), round(max(z), 3)), (10.0, 22.0))

    def test_deck_and_outlines_priced_by_area(self):
        box = [[0, 0], [10, 0], [10, 5], [0, 5]]                                                         # 50 sf in plan
        a = [dict(CORE, id="DK", category="deck", part="roof deck", size="1.5B20", shape="outline", pts=box),
             dict(CORE, id="DD", category="deck", size="3VLI", shape="none", count=2, dims={"w_in": 120, "len_in": 60}),
             dict(CORE, id="CP", part="checker plate", size="PL1/4", shape="outline", pts=[p + [10] for p in box]),
             dict(CORE, id="PN", category="canopy", part="pan", size="18 GA", shape="outline", pts=box),
             dict(CORE, id="SP", part="checker plate", size="PL1/4", shape="outline", pts=box, levels=["L2"]),   # on a slope
             dict(CORE, id="LA", category="stair", part="landing", size=None, shape="outline", pts=box),
             dict(CORE, id="GO", category="grating", part="grating", size="test", shape="outline", pts=box),    # not a hatch
             dict(CORE, id="GB", category="grating", part="grating", size="test", shape="outline", pts=box,     # bars given
                  dims={"bar": "1-1/2 x 3/16 @ 1 3/16", "cross_bar": "XBAR"}),
             dict(CORE, id="BO", category="canopy", part="pan", size="18 GA", supply="by others", shape="outline", pts=box)]
        plane = {"level": "L2", "area_ft": {"X": [-1, 11], "Y": [-1, 6]}, "z": [20.0, 0.75, 0.0]}         # rises 3 in 4 along X
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"a": a})
            lv = json.load(open(os.path.join(d, "skel", "levels.json")))
            json.dump(dict(lv, planes=[plane]), open(os.path.join(d, "skel", "levels.json"), "w"))
            r = json.load(open(os.path.join(d, "misc", "a.json")))
            r["assumed"].append({"name": "XBAR", "value": "1/4 sq @ 4", "unit": "in", "basis": "test"})
            json.dump(r, open(os.path.join(d, "misc", "a.json"), "w"))
            out = run(d)
        est, q = {e["id"]: e for e in out["estimate"]}, out["questions"]
        lbsf = round(M.lb_sf("1 1/2 x 3/16 @ 1 3/16", "1/4 sq @ 4"), 2)
        self.assertEqual({i: (e["tab"], e["unit"], e["qty"], e.get("total_lb")) for i, e in est.items() if i[:3] != "not"},
                         {"DK": ("Note Only", "SF", 50.0, None), "DD": ("Note Only", "SF", 100.0, None),
                          "CP": ("Plate", "SF", 50.0, round(0.25 * 50 * 144 * M.LB_IN3, 1)), "PN": ("Note Only", "SF", 50.0, None),
                          "SP": ("Plate", "SF", 62.5, round(0.25 * 62.5 * 144 * M.LB_IN3, 1)), "LA": ("Stairs", "ea", 1, None),
                          "GO": ("Note Only", "SF", 50.0, None), "GB": ("Grating", "SF", 50.0, round(lbsf * 50.0)),
                          "BO": ("Note Only", "SF", 50.0, None)})
        self.assertEqual((est["DK"]["size"], est["CP"]["t_in"]), ("1.5B20", 0.25))
        self.assertEqual((est["GB"]["type"], est["GB"]["lb_sf"], est["GB"]["sf"]), ("test", lbsf, 50.0))
        self.assertIn("assumed XBAR = 1/4 sq @ 4", est["GB"]["flag"])
        self.assertEqual(est["GB"]["description"], "grating, at L1, bearing bars 1-1/2 x 3/16 @ 1 3/16, cross bars 1/4 sq @ 4")
        self.assertNotIn("no guide tab", est["GO"]["flag"])                                             # the Grating tab does
        self.assertIn("deck: SF only, not weighed", est["DK"]["flag"])
        self.assertEqual([(g["id"], g["missing"]) for g in q["not_given"]],
                         [("PN", "a way to price it by area"), ("GO", "grating bar, cross_bar")])
        self.assertEqual((q["bins"]["members"], q["bins"]["quantities"], q["bins"]["not_built"]), (2, 7, 0))
        mesh = {m["name"]: m for m in out["meshes"]}
        self.assertEqual(sorted(mesh), ["CP", "LA", "SP"])
        self.assertEqual({round(c / 0.3048, 3) for c in mesh["CP"]["verts"][2::3]}, {10.0, round(10 + 0.25 / 12, 3)})   # on its outline
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"a": [dict(CORE, id="Z1", shape="outline", size="PL1/4", pts=[[0, 0], [5, 0], [10, 0]])]})
            with self.assertRaises(SystemExit), unittest.mock.patch.object(M, "tables", lambda: (SHAPES, PLF)), \
                    contextlib.redirect_stdout(io.StringIO()) as o:
                M.main(d)
            self.assertIn("item Z1: an outline of zero area", o.getvalue())

    def test_reader_names_are_unique(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "misc"))
            for f in ("a", "b"):
                json.dump({"reader": "edges", "items": []}, open(os.path.join(d, "misc", f"{f}.json"), "w"))
            self.assertEqual(M.load(d, {"L1"})[1], ["b.json: reader name 'edges' used by another file"])


# Invented elevation of a skewed facade Q (Y = 0.5 X - 40, written X = 2 Y + 80) seen at 6 pt/ft with sheet x running
# against the line; grid P (Y = 0) is on the building side, so out is (1, -2) / sqrt(5).
R5 = 5 ** 0.5
GRIDS = {"grid_x": [{"label": "1", "ft": 0.0}, {"label": "2", "ft": 30.0}, {"label": "3", "ft": 60.0}],
         "grid_y": [{"label": "P", "ft": 0.0}, {"label": "Q", "line": {"X_ft": [2.0, 80.0]}}]}
STATION = {"1": -200 / R5, "2": -125 / R5, "3": -50 / R5}                       # along Q from (80, 0)
EV = {"view": "E1", "facade": "Q", "inside": "P", "pt_per_ft": 6.0, "offset": "OFF",
      "grid_marks": [{"label": g, "x_pt": 600 - 6 * (s - STATION["1"])} for g, s in STATION.items()],
      "datums": [{"name": "T", "y_pt": 100.0, "z_ft": 30.0}, {"name": "B", "y_pt": 160.0, "z_ft": 20.0}]}


class Elevations(unittest.TestCase):
    def lines(self, d):
        json.dump(dict(GRIDS, sheets=[]), open(os.path.join(d, "skel", "grids.json"), "w"))
        return M.grid_lines(d)

    def test_skewed_facade_station_height_and_offset(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "skel"))
            fn, pr = M.elev_map(EV, self.lines(d), {"OFF": {"value": 0.75}})
            self.assertEqual(pr, [])
            got = fn(EV["grid_marks"][1]["x_pt"], 130.0)                       # grid 2 crosses Q at (30, -25); z 25
            for c, want in zip(got, (30 + 0.75 / R5, -25 - 1.5 / R5, 25.0)):
                self.assertAlmostEqual(c, want, places=6)

    def test_marks_and_datums_off_their_fit_and_unknown_grids(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "skel"))
            L = self.lines(d)
            ev = json.loads(json.dumps(EV))
            ev["grid_marks"][2]["x_pt"] += 1.8                                   # 0.3 ft: the fit leaves 0.2 ft on it
            ev["datums"][1]["z_ft"] = 19.5
            pr = M.elev_map(ev, L, {"OFF": {"value": 0.75}})[1]
            self.assertEqual([re.sub(r"[+-]\d+\.\d+", "#", p) for p in pr], ["elevation E1: grid 3 mark # ft off the station fit",
                             "elevation E1: datum T # ft off the height fit", "elevation E1: datum B # ft off the height fit"])
            self.assertEqual(M.elev_map(dict(EV, inside="Z"), L, {"OFF": {"value": 0.75}})[1], ["elevation E1: grid Z not in skel/grids.json"])
            self.assertIn("offset 'OFF' is not a number", M.elev_map(EV, L, {})[1][0])
            one = dict(EV, grid_marks=[EV["grid_marks"][0]] * 2)
            self.assertEqual(M.elev_map(one, L, {"OFF": {"value": 0.75}})[1], ["elevation E1: the grid marks sit at one station, so the sheet direction is unknown"])

    def test_sheet_x_along_the_line(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "skel"))
            ev = dict(EV, grid_marks=[{"label": g, "x_pt": 6 * (s - STATION["1"])} for g, s in STATION.items()])
            fn, pr = M.elev_map(ev, self.lines(d), {"OFF": {"value": 0.75}})
            self.assertEqual(pr, [])
            for c, want in zip(fn(ev["grid_marks"][2]["x_pt"], 100.0), (60 + 0.75 / R5, -10 - 1.5 / R5, 30.0)):
                self.assertAlmostEqual(c, want, places=6)

    def test_inside_grid_on_one_side_at_every_mark_in_any_order(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "skel"))
            L = dict(self.lines(d), **{"4": ((100.0, 0.0), (0.0, 1.0))})          # P meets Q at X 80, between grids 3 and 4
            s4 = 50 / R5                                                           # grid 4 crosses Q at (100, 10)
            marks = EV["grid_marks"] + [{"label": "4", "x_pt": 600 - 6 * (s4 - STATION["1"])}]
            for ms in (marks, marks[::-1]):
                self.assertEqual(M.elev_map(dict(EV, grid_marks=ms), L, {"OFF": {"value": 0.75}})[1],
                                 ["elevation E1: inside grid P is not on one side of the facade at every marked grid"])
            for a, b in zip(M.elev_map(dict(EV, grid_marks=EV["grid_marks"][::-1]), L, {"OFF": {"value": 0.75}})[0](300, 100),
                            M.elev_map(EV, L, {"OFF": {"value": 0.75}})[0](300, 100)):    # P beyond the marks: order-free
                self.assertAlmostEqual(a, b, places=6)

    def test_one_member_per_item_whatever_its_levels(self):
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {})
            self.lines(d)
            json.dump(dict(GRIDS, sheets=[{"page": 1, "view": None, "transform": {"X_ft": AX, "Y_ft": AY}, "owned_region_ft": OPEN}]),
                      open(os.path.join(d, "skel", "grids.json"), "w"))
            x2, x3 = EV["grid_marks"][1]["x_pt"], EV["grid_marks"][2]["x_pt"]
            json.dump({"reader": "e", "elevations": [EV], "assumed": [{"name": "OFF", "value": 0.75, "unit": "ft", "basis": "test"}],
                       "items": [dict(CORE, id="E1", category="girt", part="girt", space="elev_pt", view="E1",
                                      pts=[[x2, 130.0], [x3, 130.0]], levels=["L1", "L2"]),
                                 dict(CORE, id="E2", category="girt", part="clip", shape="none", space="elev_pt", count=4)]},
                      open(os.path.join(d, "misc", "e.json"), "w"))
            out = run(d)
            (m,) = out["members"]
            self.assertEqual((m["name"], m["level"], m["p0"][2], m["p1"][2]), ("E1", None, 25.0, 25.0))
            self.assertAlmostEqual(m["length_ft"], 30 * R5 / 2, places=2)
            self.assertIn("assumed OFF = 0.75 (reader e)", m["flags"])
            self.assertEqual(out["questions"]["bins"]["quantities"], 1)                    # E2: a count-only row needs no view

    def test_gate_elevation_rows(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "misc"))
            json.dump({"reader": "e", "elevations": [dict(EV, pt_per_ft=None), dict(EV, view="E2", grid_marks=EV["grid_marks"][:1]),
                                                     dict(EV, view="E2", inside="", datums=[])],
                       "items": [dict(CORE, id="E1", space="elev_pt", view="E9", pts=[[0, 0], [1, 1]], dz_ft=0.5)]},
                      open(os.path.join(d, "misc", "e.json"), "w"))
            self.assertEqual(M.load(d, {"L1"})[1], ["e.json elevation E1: pt_per_ft (the printed scale) must be a number > 0",
                                                    "e.json elevation E2: view listed twice",
                                                    "e.json elevation E2: grid_marks needs 2+ {label, x_pt}",
                                                    "e.json elevation E2: missing inside", "e.json elevation E2: view listed twice",
                                                    "e.json elevation E2: datums needs 1+ {y_pt, z_ft} (z_ft the printed height)",
                                                    "e.json item E1: elev_pt view 'E9' not in the reader's elevations",
                                                    "e.json item E1: elev_pt takes Z from its view's datums, not dz_ft"])


class Slopes(unittest.TestCase):
    def test_plan_rows_on_a_sloped_level_take_the_plane(self):
        plane = {"level": "L1", "area_ft": {"X": [0, 20], "Y": [-1, 30]}, "z": [10.0, 0.25, 0.0], "basis": "test"}   # 10 + X/4
        frame = [{"name": "F1", "size": "W8X10", "p0": [0, 20, 10], "p1": [20, 20, 15]}]           # on the plane
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"a": [dict(CORE, id="I1", pts=[[2, 20], [18, 20]]),                       # [X, Y]: z from the level
                               dict(CORE, id="M1", pts=[[0, 0], [8, 0]], dz_ft=-0.5),
                               dict(CORE, id="E1", pts=[[21.5, 2], [21.5, 28]]),                    # on edge beam F2, 1.5 ft out
                               dict(CORE, id="O1", pts=[[24, 5], [30, 5]])]}, frame + [               # off the plane's area
                {"name": "F2", "size": "W8X10", "p0": [21.5, 0, 10], "p1": [21.5, 30, 10]}])                # frame end in no plane: nominal
            lv = json.load(open(os.path.join(d, "skel", "levels.json")))
            json.dump(dict(lv, planes=[plane]), open(os.path.join(d, "skel", "levels.json"), "w"))
            out = run(d)
        mem = {m["name"]: m for m in out["members"]}
        self.assertEqual(out["questions"]["in_model"], [{"id": "I1", "model_member": "F1"}, {"id": "E1", "model_member": "F2"}])
        self.assertEqual((mem["M1"]["p0"][2], mem["M1"]["p1"][2]), (9.5, 11.5))
        self.assertIn("true z: L1 slope (L1#0)", mem["M1"]["flags"])
        self.assertEqual(mem["O1"]["p0"][2], 10.0)
        self.assertIn("true z: 2 point(s) inside no L1 plane: nominal z kept (a plane's area_ft should reach the roof edge)",
                      mem["O1"]["flags"])

    def test_a_line_across_a_ridge_is_flagged(self):
        ridge = [{"level": "L1", "area_ft": {"X": [0, 10], "Y": [0, 30]}, "z": [10.0, 0.25, 0.0]},          # up to X 10
                 {"level": "L1", "area_ft": {"X": [10, 20], "Y": [0, 30]}, "z": [15.0, -0.25, 0.0]},         # and down again
                 "not a plane"]
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"a": [dict(CORE, id="R1", pts=[[2, 5], [18, 5]]), dict(CORE, id="R2", shape="polyline", pts=[[2, 8], [10, 8], [18, 8]])]})
            lv = json.load(open(os.path.join(d, "skel", "levels.json")))
            json.dump(dict(lv, planes=ridge), open(os.path.join(d, "skel", "levels.json"), "w"))
            out = io.StringIO()
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
                M.main(d)
            self.assertIn("skel/levels.json plane 2: needs level", out.getvalue())
            json.dump(dict(lv, planes=ridge[:2]), open(os.path.join(d, "skel", "levels.json"), "w"))
            mem = {m["name"]: m for m in run(d)["members"]}
        self.assertIn("true z: segment 0 crosses a L1 ridge: a straight line between its ends; split it at the ridge", mem["R1"]["flags"])
        self.assertFalse(any("ridge" in f for f in mem["R2 #0"]["flags"]))                         # split at the ridge: no flag


STAIR = {"category": "stair", "part": "tread", "shape": "line", "space": "ft", "count": 1, "supply": "SSE", "design": "drawn",
         "basis": "scaled", "source": "synthetic", "size": "PL3/16 pan", "pts": [[0, 0, 0], [11, 0, 6]]}


class Stairs(unittest.TestCase):
    def test_tread_count_from_dims_or_inferred_from_the_flight_height(self):
        # the tread line runs walking surface to walking surface: treads + 1 risers
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"s": [dict(STAIR, id="T1", dims={"treads": 11, "going_in": 12, "rise_in": 6, "w_in": 44}),      # 12 risers
                               dict(STAIR, id="T2", pts=[[0, 5, 0], [10, 5, 6.9167]], dims={}),          # 83 in, count not printed
                               dict(STAIR, id="T3", shape="none", dims={}),                              # nothing to infer from
                               dict(STAIR, id="T4", pts=[[0, 9, 0.9], [8, 9, 4.4]], dims={}),            # 42 in plus float noise
                               dict(STAIR, id="T9", pts=[[0, 10, 0], [8, 10, 98.5 / 12]], dims={}),     # 98.5 in: 15 risers, not 14 at 7.04 in
                               dict(STAIR, id="T5", pts=[[0, 12, 0], [1, 12, 0.5]], dims={}),            # 6 in: no tread
                               dict(STAIR, id="T6", pts=[[0, 15, 0], [12, 15, 6]], dims={"treads": 12, "going_in": 12, "rise_in": 6}),
                               dict(STAIR, id="T7", pts=[[0, 18, 0], [11.7, 18, 6]], dims={"treads": 11, "going_in": 12, "rise_in": 6}),
                               dict(STAIR, id="T8", pts=[[0, 21, 0], [11.2, 21, 6.2]], dims={"treads": 11, "going_in": 12, "rise_in": 6}),
                               dict(STAIR, id="F1", part="flight", size=None, shape="none", design="delegated", count=2)]})
            out = run(d)
        est = {e["id"]: e for e in out["estimate"]}
        self.assertEqual((est["T1"]["tab"], est["T1"]["qty"]), ("Stairs", 11))
        self.assertNotIn("tread arithmetic off", est["T1"]["flag"])
        self.assertEqual(est["T2"]["qty"], 11)                                                  # 12 risers at 7 in max
        self.assertIn("[estimate] 11 treads (12 risers) inferred from the 83 in height, walking surface to walking surface",
                      est["T2"]["flag"])
        self.assertEqual(est["T4"]["qty"], 5)                                                   # not 6: 42.00000000000001 in
        self.assertEqual(est["T9"]["qty"], 14)                                                  # a riser never over MAX_RISER_IN
        self.assertEqual([r["id"] for r in out["questions"]["rfi"]], ["T3", "T5"])
        self.assertIn("a 6 in flight height gives no tread", out["questions"]["rfi"][1]["question"])
        self.assertIn("tread arithmetic off: 12 x 12 in = 12.00 ft run vs 12.00 drawn; 13 risers x 6 in = 6.50 ft vs 6.00 drawn",
                      est["T6"]["flag"])                                                        # nosing to nosing: a riser short
        self.assertIn("tread arithmetic off", est["T7"]["flag"])                                # run 0.7 ft over: more than half a going
        self.assertNotIn("tread arithmetic off", est["T8"]["flag"])                             # within half a step
        self.assertEqual(est["F1"]["qty"], 2)
        self.assertIn("[CRITICAL] delegated stair: priced as an assembly each (no sizes on the drawings)", est["F1"]["flag"])

    def test_bad_values_by_others_and_delegated_members(self):
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"s": [dict(STAIR, id="V1", dims={"treads": "by arch", "going_in": 12, "rise_in": 6}),
                               dict(STAIR, id="V2", dims={"treads": 11, "going_in": "12 in", "rise_in": "6-1/2", "w_in": "40 in"}),
                               dict(STAIR, id="O1", supply="by others", dims={"treads": 11}),
                               dict(STAIR, id="O2", part="flight", size=None, shape="none", design="delegated", supply="by others"),
                               dict(STAIR, id="O3", part="stringer", size="W8X10", design="delegated", supply="by others",
                                    pts=[[0, 25, 10], [8, 25, 16]]),
                               dict(STAIR, id="D1", part="stringer", size="W8X10", design="delegated", pts=[[0, 20, 10], [8, 20, 16]]),
                               dict(STAIR, id="D2", part="stringer", size=None, design="delegated", shape="none"),
                               dict(STAIR, id="D3", design="delegated", dims={"treads": 11}),
                               dict(STAIR, id="D4", part="stringer", size="not given", design="delegated", shape="none")]})
            out = run(d)
        est, q = {e["id"]: e for e in out["estimate"]}, out["questions"]
        self.assertEqual({r["id"]: r["question"] for r in q["rfi"]},
                         {"V2": "stair tread: dims going_in '12 in', dims rise_in '6-1/2', dims w_in '40 in' not a number"})
        self.assertEqual(est["V1"]["qty"], 10)                                                   # 'by arch': inferred from the 72 in height
        self.assertIn("tread count printed as 'by arch'", est["V1"]["flag"])
        self.assertEqual((est["O1"]["tab"], est["O1"]["unit"], est["O1"]["qty"], est["O1"]["part"]), ("Note Only", "ea", 11, "tread"))
        self.assertEqual((est["D1"]["tab"], est["D1"]["total_lb"]), ("Manual Entry", 100.0))         # a sized member is weighed
        self.assertIn("delegated design", est["D1"]["flag"])
        self.assertEqual([m["name"] for m in out["members"]], ["D1"])
        self.assertEqual((est["D2"]["tab"], est["D2"]["qty"]), ("Stairs", 1))
        self.assertEqual((est["D3"]["tab"], est["D3"]["qty"]), ("Stairs", 11))
        self.assertNotIn("no sizes", est["D3"]["flag"])                                          # it has a size
        self.assertEqual((est["D4"]["tab"], est["D4"]["qty"]), ("Stairs", 1))                       # a placeholder is no size
        self.assertIn("(no sizes on the drawings)", est["D4"]["flag"])
        self.assertEqual([(est[i]["tab"], est[i]["flag"]) for i in ("O2", "O3")], [("Note Only", ""), ("Note Only", "")])   # not priced
        for k, v in (("treads", "N_TREADS"), ("going_in", "STEP_GOING"), ("rise_in", "STEP_RISE")):
            with tempfile.TemporaryDirectory() as d:
                core_set(d, {"s": [dict(STAIR, id="U1", dims={k: v})]})
                with self.assertRaises(SystemExit), unittest.mock.patch.object(M, "tables", lambda: (SHAPES, PLF)), \
                        contextlib.redirect_stdout(io.StringIO()) as o:
                    M.main(d)
                self.assertIn(f"item U1: dims {k} {v!r} names no assumed constant", o.getvalue())


RAIL = {"category": "rail", "part": "guard", "size": "PIPE", "shape": "polyline", "space": "ft", "count": 1, "supply": "SSE",
        "design": "drawn", "basis": "scaled", "source": "synthetic", "dims": {"height_in": 42, "post_in": 48}}


class Rails(unittest.TestCase):
    def rails_run(self, items):
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {})
            json.dump({"reader": "r", "items": items, "assumed": [{"name": "PIPE", "value": "PIPE1-1/2STD", "unit": "size", "basis": "test"},
                                                                  {"name": "BAR", "value": "1/2 sq", "unit": "in", "basis": "test"}]},
                      open(os.path.join(d, "misc", "r.json"), "w"))
            return run(d)

    def test_plan_rail_on_two_levels_by_others_and_rfi(self):
        out = self.rails_run([dict(RAIL, id="R1", space="plan_pt", page=1, pts=[[X0, Y0 + 5 * K], [X0 + 10 * K, Y0 + 5 * K]],
                                   levels=["L1", "L2"], dz_ft=0.0, dims=dict(RAIL["dims"], picket_in=4, picket="BAR")),
                              dict(RAIL, id="B1", supply="by others", pts=[[0, 20, 10], [10, 20, 10]]),
                              dict(RAIL, id="N1", pts=[[0, 30, 10], [10, 30, 10]], dims={"post_in": 48})])
        est, q = {e["id"]: e for e in out["estimate"]}, out["questions"]
        r1 = est["R1"]
        self.assertEqual((r1["tab"], r1["pipe_size"], r1["unit"], r1["lf"], r1["lines"], r1["posts"], r1["pickets"]),
                         ("Rail", "PIPE1-1/2STD", "lf", 20.0, 2, 8, 58))            # two 10 ft runs at L1 and L2
        self.assertEqual(r1["lb"], 2 * round((20 + 4 * 3.5) * 2.72 + 29 * 36.5 / 12 * 0.25 * 12 * M.LB_IN3, 1))   # rounded per run
        self.assertIn("assumed PIPE = PIPE1-1/2STD (reader r)", r1["flag"])
        self.assertEqual(sorted(m["name"] for m in out["meshes"]), ["R1 #0", "R1 #1"])  # by others: measured, not drawn
        self.assertEqual((est["B1"]["tab"], est["B1"]["lf"], est["B1"]["lb"] > 0), ("Note Only", 10.0, True))
        self.assertEqual([(r["id"], r["question"]) for r in q["rfi"]], [("N1", "guard PIPE1-1/2STD: height_in not given")])
        self.assertEqual(out["members"], [])                                         # rails are assemblies, not members

    def test_wall_handrail_brackets_go_to_the_named_side(self):
        for side, sign in (("left", 1), ("right", -1)):
            out = self.rails_run([dict(RAIL, id="W1", part="wall handrail", pts=[[0, 0, 10], [10, 0, 10]],
                                       dims={"height_in": 36, "post_in": 48, "wall": side})])
            ys = [c / 0.3048 for c in out["meshes"][0]["verts"][1::3]]
            self.assertGreater(max(sign * y for y in ys), 0.1)                       # brackets reach back to the wall
            self.assertGreater(min(sign * y for y in ys), -0.1)                      # nothing past the rail on the open side
        out = self.rails_run([dict(RAIL, id="W2", part="wall handrail", pts=[[0, 0, 10], [10, 0, 10]], dims={"height_in": 36, "post_in": 48})])
        self.assertEqual(out["questions"]["rfi"][0]["question"], "wall handrail PIPE1-1/2STD: wall side (left or right) not given")

    def test_quantity_rails_with_no_level_count_and_stated_lines(self):
        out = self.rails_run([dict(RAIL, id="B2", supply="by others", pts=[[0, 0], [10, 0]]),            # no level: in plan, no crash
                              dict(RAIL, id="C3", count=3, levels=["UPPER"], pts=[[0, 40], [10, 40]]),
                              dict(RAIL, id="S1", pts=[[0, 50, 10], [10, 50, 10]], dims={"height_in": '42"', "post_in": "48", "lines": 3})])
        est = {e["id"]: e for e in out["estimate"]}
        self.assertEqual((est["B2"]["lf"], est["C3"]["lf"], est["C3"]["posts"], est["C3"]["lb"]), (10.0, 30.0, 12, 3 * est["S1"]["lb"]))
        self.assertEqual([m["name"] for m in out["meshes"]], ["S1"])                                    # only the drawn one
        self.assertIn("reader states 3 lines; built 2 (guard)", est["S1"]["flag"])                      # strings parse as inches

    def test_rail_gates_and_disagreeing_repeats(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "misc"))
            json.dump({"reader": "r", "items": [dict(RAIL, id="W", part="Wall Handrail", pts=[[0, 0, 10], [1, 0, 10]])]},
                      open(os.path.join(d, "misc", "r.json"), "w"))
            self.assertEqual(M.load(d, {"L1"})[1], ["r.json item W: rail part 'Wall Handrail' not one of " + str(M.RAIL_PARTS)])
        with tempfile.TemporaryDirectory() as d:                      # a not-built row may say VARIES for a rail-only dim
            core_set(d, {"a": [dict(CORE, id="T1", shape="hatch", hatch_ids=["H1-0"], dims={"height_in": "VARIES"})]})
            self.assertEqual(run(d)["questions"]["not_built"], [{"id": "T1", "category": "other"}])
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"a": [dict(RAIL, id="A1", size="PIPE1-1/2STD", pts=[[0, 0, 10], [10, 0, 10]])],
                         "b": [dict(RAIL, id="B1", size="PIPE1-1/2STD", part="handrail", pts=[[0, 0, 10], [10, 0, 10]])]})
            out = io.StringIO()
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
                M.main(d)
            self.assertIn("repeats A1 (a) but disagrees", out.getvalue())

    def test_a_size_may_name_an_assumed_constant(self):
        with tempfile.TemporaryDirectory() as d:
            core_set(d, {"a": [dict(CORE, id="P1", category="embed", part="plate", size="EMB_PL", shape="point", pts=[[0, 0, 10]],
                                    dims={"w_in": 8, "len_in": 12})]})
            with open(os.path.join(d, "misc", "a.json")) as f:
                r = json.load(f)
            r["assumed"].append({"name": "EMB_PL", "value": "PL1/2", "unit": "size", "basis": "test"})
            json.dump(r, open(os.path.join(d, "misc", "a.json"), "w"))
            (e,) = [x for x in run(d)["estimate"] if x["id"] == "P1"]
        self.assertEqual((e["tab"], e["size"], e["t_in"], e["total_lb"] > 0), ("Plate", "PL1/2", 0.5, True))
        self.assertIn("assumed EMB_PL = PL1/2 (reader a)", e["flag"])

    def test_picket_bar_weights(self):
        f = []
        self.assertAlmostEqual(M.rail_dims({"id": "x", "dims": {"picket_in": 4, "picket": "1/2 sq"}}, {}, f)["picket_lbft"], 0.8508, places=4)
        self.assertAlmostEqual(M.rail_dims({"id": "x", "dims": {"picket_in": 4, "picket": '5/8" rd'}}, {}, f)["picket_lbft"], 1.0441, places=4)
        self.assertEqual(M.rail_dims({"id": "x", "dims": {"height_in": 42, "post_in": 48, "picket_in": 4, "picket": "flat bar"}}, {}, f)["why"],
                         "picket bar size (solid sq or rd) not given")
        for s, want in (("1-1/4 square", 1.25 ** 2 * 12 * M.LB_IN3), ("1/2 sq tube", None), ("1/0 sq", None), ('.5" SQ BAR', 0.8508)):
            got = M.rail_dims({"id": "x", "dims": {"picket_in": 4, "picket": s}}, {}, f)["picket_lbft"]
            self.assertEqual(None if got is None else round(got, 4), None if want is None else round(want, 4), s)


if __name__ == "__main__":
    unittest.main()
