import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

import fitz

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import misc_prelist
import misc_steel

L = lambda text, x, y: {"text": text, "box": [x, y, x + 60, y + 8], "dir": [1, 0]}
P1 = [L("STAIR 1 SECTION", 50, 50), L("EDGE ANGLE", 50, 100), L("L3X3X1/4", 50, 112), L("W12X26", 50, 124),
      L("L4X4X1/4", 300, 300), L("TOP OF DECK", 50, 200), L("GUARDRAIL", 200, 50), L("GUARDRAIL", 200, 50),
      L("RAILS BY OTHERS", 200, 80), L("NOTES BY OTHERS", 200, 150)]
P2 = [L("EDGE ANGLE", 50, 100), L("L3X3X1/4", 50, 112)]          # page 2 is a framing plan: no size lines


def write_set(d):
    """Pages 1 and 2; page 1 also draws a regular grey hatch (20 lines, 3 pt apart)."""
    os.makedirs(os.path.join(d, "data"))
    doc = fitz.open()
    pg = doc.new_page(width=400, height=400)
    for k in range(20):
        pg.draw_line((60, 250 + 3 * k), (180, 250 + 3 * k), color=(0.5, 0.5, 0.5), width=0.3)
    doc.new_page(width=400, height=400)
    doc.save(os.path.join(d, "set.pdf"))
    json.dump({"pdf": os.path.join(d, "set.pdf"), "plans": {"2": {}}}, open(os.path.join(d, "config.json"), "w"))
    for p, lines in ((1, P1), (2, P2)):
        json.dump({"page": p, "lines": lines}, open(os.path.join(d, "data", f"p{p:02d}.json"), "w"))


def run(d):
    with contextlib.redirect_stdout(io.StringIO()):
        misc_prelist.main(d)
    return [json.load(open(os.path.join(d, "misc", f))) for f in ("prelist.json", "groups.json")]


class T(unittest.TestCase):
    def test_lists_misc_lines_and_hatch_families(self):
        with tempfile.TemporaryDirectory() as d:
            write_set(d)
            rows, _ = run(d)
            got = [(r["id"], r.get("text"), r["topic"]) for r in rows if r["id"][0] == "K"]
            self.assertEqual(got, [("K1-000", "STAIR 1 SECTION", "stairs"), ("K1-001", "EDGE ANGLE", "plan"),
                                   ("K1-002", "L3X3X1/4", "plan"), ("K1-003", "GUARDRAIL", "rails"),
                                   ("K1-004", "RAILS BY OTHERS", "rails"), ("K1-005", "NOTES BY OTHERS", "notes"),
                                   ("K2-000", "EDGE ANGLE", "plan")])
            hatch = [r for r in rows if r["id"][0] == "H"]
            self.assertEqual([(r["id"], r["page"], r["topic"]) for r in hatch], [("H1-0", 1, "plan")])
            self.assertEqual(hatch[0]["box"], [60.0, 250.0, 180.0, 307.0])

    def test_groups_partition_the_ids_and_feed_the_gate(self):
        with tempfile.TemporaryDirectory() as d:
            write_set(d)
            rows, groups = run(d)
            owners = {r["id"]: [g["label"] for g in groups if g["topic"] == r["topic"] and r["page"] in g["pages"]] for r in rows}
            self.assertTrue(all(len(v) == 1 for v in owners.values()), owners)
            claims = [{"id": r["id"], "item": None, "why": "test"} for r in rows]
            gate = lambda cl: [p for p in misc_steel.prelist_gates(d, [{"reader": "r", "claims": cl}]) if "category" not in p]
            self.assertEqual(gate(claims[1:]), [f"pre-list id {rows[0]['id']} claimed 0 times"])
            self.assertEqual(gate(claims), [])

    def test_size_pattern_takes_fractional_angle_legs(self):
        hits = [bool(misc_prelist.SIZE.search(t)) for t in ("L3-1/2X3-1/2X1/4", "L 3 1/2 X 3 1/2", "2L4X4X1/4", "PL3/8", "MC12X10.6", "LEVEL 2")]
        self.assertEqual(hits, [True, True, True, True, True, False])

    def test_refuses_a_frozen_prelist(self):
        with tempfile.TemporaryDirectory() as d:
            write_set(d)
            run(d)
            with self.assertRaises(SystemExit):
                misc_prelist.main(d)


if __name__ == "__main__":
    unittest.main()
