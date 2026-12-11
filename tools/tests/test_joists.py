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


def make_set(sd, segments, lines, config, rows=(), unlabeled=(), answers=(), region=None):
    """One sheet at 0.1 ft/pt, X = x/10, Y = (500 - y)/10; the view owns X < 30 ft."""
    for d in ("data", "skel", "verify"):
        os.makedirs(os.path.join(sd, d))
    W = lambda n, o: json.dump(o, open(os.path.join(sd, n), "w"))
    W("config.json", {"plans": {"1": {"ft_per_pt": 0.1, "member_w": [0.84], "level": "L2"}}, "joists": config})
    W("skel/grids.json", {"sheets": [{"page": 1, "view": None, "transform": {"X_ft": [0.1, 0, 0], "Y_ft": [0, -0.1, 50]},
                                      "owned_region_ft": region or {"X": [None, 30], "Y": [None, None]}}]})
    W("skel/levels.json", {"sheet_levels": [{"page": 1, "view": None, "level": "ROOF"}]})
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


class Girders(unittest.TestCase):
    def test_one_per_label_only_when_configured(self):
        kw = dict(segments=[[0.84, 20, 100, 220, 100]], lines=[label("RG6", 100, 95), label("44G8N8.5K", 100, 215)])
        self.assertEqual(run(config={"readers": False}, **kw)[0], [])
        rows, _ = run(config={"readers": False, "girders": {"label": "^(RG\\d+)"}}, **kw)
        self.assertEqual([(j["designation"], j["kind"], j["drawn_ft"]) for j in rows], [("RG6", "joist girder", 20.0)])


if __name__ == "__main__":
    unittest.main()
