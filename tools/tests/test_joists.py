import contextlib
import csv
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import joists


def make_set(sd, segments, lines, config, rows=(), unlabeled=(), answers=(), region=None, levels=None, files=None):
    """One sheet at 0.1 ft/pt, X = x/10, Y = (500 - y)/10; the view owns X < 30 ft."""
    for d in ("data", "skel", "verify"):
        os.makedirs(os.path.join(sd, d))
    W = lambda n, o: json.dump(o, open(os.path.join(sd, n), "w"))
    W("config.json", {"plans": {"1": {"ft_per_pt": 0.1, "member_w": [0.84], "level": "L2"}}, "joists": config})
    W("skel/grids.json", {"sheets": [{"page": 1, "view": None, "transform": {"X_ft": [0.1, 0, 0], "Y_ft": [0, -0.1, 50]},
                                      "owned_region_ft": region or {"X": [None, 30], "Y": [None, None]}}]})
    W("skel/levels.json", levels or {"levels": [{"name": "ROOF", "tos_steel_ft": 30.0}], "sheet_levels": [{"page": 1, "view": None, "level": "ROOF"}]})
    for n, o in (files or {}).items():
        W(n, o)
    W("data/p01.json", {"segments": segments, "lines": lines})
    W("data/frozen_unlabeled_p01.json", list(unlabeled))
    with open(os.path.join(sd, "data", "frozen_p01.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, ["id", "callout", "orient", "ends", "line_pt"])
        w.writeheader()
        w.writerows(rows)
    W("verify/p01_x0y0.json", {"region": "p01_x0y0", "answers": list(answers), "added": [], "questions": []})


def run(**kw):
    with tempfile.TemporaryDirectory() as sd:
        make_set(sd, **kw)
        with contextlib.redirect_stdout(io.StringIO()):
            return joists.main(sd)


def run_files(**kw):
    """The two files a run writes: data/joists.json and data/joist_meshes.json."""
    with tempfile.TemporaryDirectory() as sd:
        make_set(sd, **kw)
        with contextlib.redirect_stdout(io.StringIO()):
            joists.main(sd)
        return [json.load(open(os.path.join(sd, "data", n))) for n in ("joists.json", "joist_meshes.json")]


def joist(y, x0=20, x1=180, w=0.24, ticks=(60, 100, 140)):
    """A joist line with two short end pieces and tick marks at its panel points."""
    return [[w, x0 + 10, y, x1 - 10, y], [w, x0, y, x0 + 10, y], [w, x1 - 10, y, x1, y]] + [[w, t, y - 2, t, y + 2] for t in ticks]


label = lambda text, x, y, horizontal=True: {"text": text, "box": [x - 10, y - 3, x + 10, y + 3], "dir": [1, 0] if horizontal else [0, -1]}


class Lines(unittest.TestCase):
    def test_ticked_lines_are_joists_with_their_end_pieces(self):
        segs = joist(100) + joist(120) + [[0.24, 20, 140, 180, 140]] + [[0.24, 60, 160, 96, 160]] + joist(100, 320, 480)
        rows, _ = run(segments=segs, lines=[label("36CJ1 (TYP THIS BAY, UNO)", 100, 110)],
                      config={"lines": [{"pages": [1], "w": [0.24], "ticks": True}], "readers": False})
        self.assertEqual([(j["designation"], j["drawn_ft"], j["level"], j["Y_ft"]) for j in rows],        # no ticks, a dash and X 40 ft: not counted
                         [("36CJ1", 16.0, "ROOF", 40.0), ("36CJ1", 16.0, "ROOF", 38.0)])

    def test_labels_on_the_line_typical_in_the_bay_or_assumed_and_a_ledger_line_is_a_beam(self):
        segs = joist(100) + joist(120) + joist(140) + joist(160) + [[0.24, 20, 200, 1500, 200]] + [[0.24, t, 198, t, 202] for t in (60, 100, 140)]
        spec = {"lines": [{"pages": [1], "w": [0.24], "ticks": True, "skip_ledger": True}], "readers": False}
        ledger = [{"id": "L1-000", "callout": "W12X19", "orient": "h", "ends": "20..180", "line_pt": "160.0"}]
        got = lambda labels: sorted((j["Y_ft"], j["designation"], "assumed" in j.get("flag", "")) for j in run(segments=segs, lines=labels, rows=ledger, config=spec)[0])
        typ = [label("36CJ1 (TYP THIS BAY, UNO)", 150, 110), label("36CJ3", 60, 121)]                      # the second sits on one joist
        self.assertEqual(got(typ), [(36.0, "36CJ1", False), (38.0, "36CJ3", False), (40.0, "36CJ1", False)])
        self.assertEqual(got([label("J-1 (SL)", 150, 110), label("J-1A", 60, 121)]),                      # no typical note: the nearest mark, flagged
                         [(36.0, "J-1A", True), (38.0, "J-1A", False), (40.0, "J-1", True)])
        _, skipped = run(segments=segs, lines=typ, rows=ledger, config=spec, region={"X": [None, None], "Y": [None, None]})
        self.assertEqual([s["why"] for s in skipped], ["a line of 148 ft: over max_ft, not a joist"])       # the long ticked line is not a joist

    def test_end_pieces_run_to_the_shared_support_and_a_free_end_is_drawn_like_the_other(self):
        ticks = lambda y, *xs: [[0.24, x, y - 2, x, y + 2] for x in xs]
        P = lambda y, *runs: [[0.24, a, y, b, y] for a, b in runs]
        floor = P(100, (20, 25), (25, 40), (40, 140), (140, 155), (155, 160), (160, 165), (165, 180), (180, 280), (280, 295), (295, 300)) + ticks(100, 60, 100, 200, 240)
        roof = P(200, (20, 160), (160, 300), (300, 320), (150, 162)) + ticks(200, 60, 100, 200, 240)       # 300-320: the next bay, clipped
        dash = P(300, (20, 160), (160, 195)) + ticks(300, 60, 100)                                         # 35 pt: a dash of another line
        rows, _ = run(segments=floor + roof + dash, lines=[label("36CJ1 (TYP)", 100, 110)],
                      config={"lines": [{"pages": [1], "w": [0.24], "ticks": True, "min_pt": 38}], "readers": False})
        self.assertEqual(sorted((j["Y_ft"], j["X_ft"], j["drawn_ft"]) for j in rows),
                         [(20.0, 9.0, 14.0), (30.0, 9.0, 14.0), (30.0, 23.0, 14.0), (40.0, 9.0, 14.0), (40.0, 23.0, 14.0)])

    def test_unticked_lines_need_their_spec(self):
        segs = [[0.42, 50, 100, 50, 300], [0.42, 50, 120, 50, 280], [0.42, 70, 100, 70, 300]]            # the first joist is drawn twice
        rows, _ = run(segments=segs, lines=[label("J-9", 60, 200, False)],
                      config={"lines": [{"pages": [1], "w": [0.42], "ticks": False, "axis": "v", "min_pt": 60}], "readers": False})
        self.assertEqual([(j["designation"], j["drawn_ft"]) for j in rows], [("J-9", 20.0), ("J-9", 20.0)])


class Readers(unittest.TestCase):
    def test_removed_rows_with_a_designation_once_per_joist(self):
        u = lambda i, x0, x1, y: {"id": i, "x0": x0, "y0": y, "x1": x1, "y1": y}
        a = lambda i, reason, verdict="remove": {"id": i, "verdict": verdict, "size": "", "reason": reason}
        rows, skipped = run(segments=joist(100), lines=[label("22K5", 100, 99)], config={"lines": [{"pages": [1], "w": [0.24], "ticks": True}]},
                            unlabeled=[u("U1-000", 20, 180, 100), u("U1-001", 20, 200, 200), u("U1-002", 40, 180, 200), u("U1-003", 20, 60, 240),
                                       u("U1-004", 20, 200, 260), u("U1-005", 320, 480, 280), u("U1-006", 20, 200, 300)],
                            answers=[a("U1-000", "joist 22K5 bay 1-2"), a("U1-001", "joist 24K5 bay 2-3"), a("U1-002", "second stroke of joist 24K5"),
                                     a("U1-003", "joist 20K3 stub"), a("U1-004", "column label tied to a joist line"), a("U1-005", "joist 20K3"),
                                     a("U1-006", "W16X26 beam", "keep")])
        self.assertEqual([(j["id"], j["designation"], j["drawn_ft"], j["source"]) for j in rows],
                         [("J1-0000", "22K5", 16.0, "lines"), ("U1-001+U1-002", "24K5", 18.0, "readers")])
        self.assertEqual(sorted((s["id"], s["why"].split(":")[0]) for s in skipped),
                         [("U1-003", "a stroke under 5 ft"), ("U1-004", "no designation in the reader's reason"),
                          ("U1-005", "outside its view's owned region (another sheet counts it)")])


class Placed(unittest.TestCase):
    def test_heights_depths_ids_meshes_and_ends_without_support(self):
        levels = {"levels": [{"name": "L2", "tos_steel_ft": 20.0}, {"name": "LOW", "tos_steel_ft": 20.0}],
                  "sheet_levels": [{"page": 1, "view": None, "level": "L2"}],
                  "planes": [{"level": "LOW", "area_ft": {"X": [0, 20], "Y": [0, 20]}, "z": [10, 0.1, 0]}]}
        segs = joist(100) + [[0.42, 50, 320, 50, 460], [0.42, 250, 320, 250, 460], [0.84, 20, 400, 180, 400], [0.84, 60, 400, 140, 400]]
        sched = {"designations": [{"designation": "J-9", "depth_in": 16}, {"designation": "RG1", "depth_in": None, "type": "33G/46G 9N"}]}
        conf = {"lines": [{"pages": [1], "w": [0.24], "ticks": True}, {"pages": [1], "w": [0.42], "ticks": False, "axis": "v", "min_pt": 60}],
                "readers": False, "girders": {"label": "^(RG\\d+)", "w": [0.84]}, "plane_levels": {"LOW": ["L2"]}}
        beam = {"name": "B1", "kind": "beam", "size": "W16X26", "p0": [2, 0, 20], "p1": [2, 50, 20]}
        out, meshes = run_files(segments=segs, lines=[label("24K5", 100, 99), label("J-9", 60, 390, False), label("RG1", 100, 395), label("J-7", 260, 390, False)],
                                config=conf, levels=levels, region={"X": [None, None], "Y": [None, None]},
                                files={"skel/joists.json": sched, "data/model_members.json": [beam]})
        got = {j["id"]: (j["designation"], j["level"], j.get("p0"), j.get("p1"), j.get("depth_in")) for j in out["joists"]}
        self.assertEqual(got, {"J1-0000": ("24K5", "L2", [2.0, 40.0, 20.0], [18.0, 40.0, 20.0], 24.0),           # the level's T/steel, depth from the designation
                               "J1-0001": ("J-9", "LOW", [5.0, 4.0, 10.5], [5.0, 18.0, 10.5], 16),               # one run of ids per page; inside the low plane
                               "J1-0002": ("J-7", "L2", None, None, None),                                       # outside it; no depth anywhere
                               "JG1-000": ("RG1", "LOW", [2.0, 10.0, 10.2], [18.0, 10.0, 11.8], [33.0, 46.0])})  # the longer line; shallow at the low end
        self.assertEqual(out["not_drawn"], [{"id": "J1-0002", "why": "no depth: not in the joist schedule and not a standard designation"}])
        self.assertEqual([(m["name"], m["layer"], len(m["verts"]) // 3, len(m["faces"])) for m in meshes][0], ("joist J1-0000 24K5", "joists", 16, 12))
        z = [m for m in meshes if "RG1" in m["name"]][0]["verts"][2::3]
        self.assertAlmostEqual(min(z), (10.2 - 33 / 12) * 0.3048, 3)                                            # bottom chord at the depth
        self.assertEqual([(e["id"], e["end"]) for e in out["off_support"] if e["id"] == "J1-0000"], [("J1-0000", [18.0, 40.0, 20.0])])


class TwoSheets(unittest.TestCase):
    def test_a_joist_drawn_on_two_sheets_is_one_and_a_frame_girder_gets_chords(self):
        row = lambda i, page, x0, x1, y=5.0: {"id": i, "kind": "joist", "level": "R", "page": page, "designation": "24K5", "depth_in": 24.0,
                                              "p0": [x0, y, 80.0], "p1": [x1, y, 81.0], "drawn_ft": x1 - x0, "X_ft": 0, "Y_ft": y}
        rows = [row("a", 1, 100.0, 118.0), row("b", 2, 112.0, 130.0),            # one joist across the match line: 6 ft on both sheets
                row("c", 1, 100.0, 118.0, 10.0), row("d", 1, 112.0, 130.0, 10.0),      # the same on one sheet: not this rule
                row("e", 1, 0.0, 30.5, 15.0), row("f", 2, 29.5, 60.0, 15.0)]           # two joists lapping at their support
        gone = joists.one_joist(rows)
        self.assertEqual([j["id"] for j in gone], ["b"])
        self.assertEqual([j["id"] for j in rows], ["a+b", "c", "d", "e", "f"])
        self.assertEqual((rows[0]["p0"], rows[0]["p1"], rows[0]["drawn_ft"], rows[0]["X_ft"]), ([100.0, 5.0, 80.0], [130.0, 5.0, 81.0], 30.0, 115.0))
        beam = {"name": "G1", "kind": "beam", "level": "R", "p0": [0, 0, 80.0], "p1": [0, 40, 82.0]}
        mesh = joists.member_mesh(dict(beam, size="44G8N8.5K"))
        self.assertEqual((mesh["name"], mesh["layer"], len(mesh["faces"])), ("G1", "joists", 12))
        self.assertAlmostEqual(min(mesh["verts"][2::3]), (80.0 - 44 / 12) * 0.3048, 3)                         # bottom chord at the depth
        self.assertEqual([joists.member_mesh(dict(beam, size=s)) for s in ("W21X44", None, "HSS6X6X1/4")], [None, None, None])


class GridLines(unittest.TestCase):
    def test_a_line_broken_mid_span_is_one_joist(self):
        bays = [("h", 100.0, 0, 200), ("h", 100.0, 205, 400), ("h", 120.0, 0, 200), ("h", 120.0, 205, 400)]
        self.assertEqual(sorted(joists.joined(bays + [("h", 110.0, 0, 80), ("h", 110.0, 85, 200), ("h", 110.0, 205, 400)], 15, 10, 450)),
                         sorted(bays + [("h", 110.0, 0, 200), ("h", 110.0, 205, 400)]))             # joined where the neighbours run through; not at their support
        wall = [("h", 111.0, 0, 3000)]                                                             # a line longer than a joist proves nothing
        self.assertEqual(len(joists.joined(wall + [("h", 110.0, 0, 200), ("h", 110.0, 205, 400)], 15, 10, 450)), 3)
        far = [("h", 100.0, 0, 200), ("h", 100.0, 205, 400), ("h", 120.0, 0, 200), ("h", 120.0, 205, 400), ("h", 140.0, 0, 200), ("h", 140.0, 205, 400), ("h", 600.0, 100, 300)]
        self.assertEqual(len(joists.joined(far, 15, 10, 450)), 7)                                  # a line far off the spacing is not "beside"


class Crossing(unittest.TestCase):
    def test_a_line_that_crosses_joists_is_not_a_joist(self):
        row = lambda i, axis, f, lo, hi: {"id": i, "page": 1, "_line": (axis, f, lo, hi)}
        joists_ = [row(f"j{i}", "h", 100 + 20 * i, 0, 200) for i in range(8)]                      # eight joists, 20 pt apart
        rows = joists_ + [row("edge", "v", 50, 105, 175), row("edge2", "v", 52, 105, 175),         # an opening outline across four of them
                          row("zone", "v", 150, 60, 300),                                           # a line longer than the joists, across all eight
                          row("stub", "v", 210, 100, 240)]                                          # beyond their ends: crosses nothing
        gone = joists.crossing(rows, {1: 5})
        self.assertEqual(sorted(j["id"] for j in gone), ["edge", "edge2", "zone"])
        self.assertEqual([j["id"] for j in rows], [f"j{i}" for i in range(8)] + ["stub"])


class Girders(unittest.TestCase):
    def test_one_per_label_only_when_configured(self):
        kw = dict(segments=[[0.84, 20, 100, 220, 100]], lines=[label("RG6", 100, 95), label("44G8N8.5K", 100, 215)])
        self.assertEqual(run(config={"readers": False}, **kw)[0], [])
        rows, _ = run(config={"readers": False, "girders": {"label": "^(RG\\d+)"}}, **kw)
        self.assertEqual([(j["designation"], j["kind"], j["drawn_ft"]) for j in rows], [("RG6", "joist girder", 20.0)])


if __name__ == "__main__":
    unittest.main()
