import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

from openpyxl import load_workbook

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import build3d
import estimate


class Sizes(unittest.TestCase):
    def test_decimal_rectangular_hss_becomes_the_aisc_spelling(self):
        self.assertEqual(build3d.norm("HSS5.5X5.5X3/8"), "HSS5-1/2X5-1/2X3/8")
        self.assertEqual(build3d.norm("HSS5.5X5.5X0.375"), "HSS5-1/2X5-1/2X3/8")
        self.assertEqual(build3d.norm("HSS6X6X1/2"), "HSS6X6X1/2")
        self.assertEqual(build3d.norm("HSS12.750X0.375"), "HSS12.750X0.375")        # round HSS in the table's form
        self.assertEqual(build3d.norm("HSS12.75X.375"), "HSS12.750X0.375")
        self.assertEqual(build3d.norm("HSS4.000X4.000X0.250"), "HSS4X4X1/4")
        self.assertEqual(build3d.norm("HSS5.50X5.50X3/8"), "HSS5-1/2X5-1/2X3/8")
        self.assertEqual(build3d.norm("L3.5X3.5X.25"), "L3-1/2X3-1/2X1/4")
        self.assertEqual(build3d.norm("HSS324X13"), "HSS324X13")                    # metric names untouched

    def test_weights_from_a_table(self):
        t = {"C8X11.5": 11.5, "L5X5X1/2": 16.2, "HSS5-1/2X5-1/2X3/8": 24.93, "W14X22": 22.0}   # no manuals in the repo
        self.assertEqual(estimate.lbft("2-C8X11.5 WBB", t), (23.0, "AISC table (2 x C8X11.5)"))
        self.assertEqual(estimate.lbft("2L5X5X1/2", t)[0], 32.4)
        self.assertEqual(estimate.lbft("HSS5.5X5.5X3/8", t)[0], 24.93)
        self.assertEqual(estimate.lbft("W14X99", t), (99.0, "nominal lb/ft from the designation: not in the AISC table (question)"))
        self.assertIsNone(estimate.lbft("44G8N8.5K", t)[0])
        self.assertIsNone(estimate.lbft("60VG12N8.4K", t)[0])
        self.assertEqual(estimate.lbft("2L5X5X1/2 LLBB 3/8", t)[0], 32.4)            # spacing after the pair
        self.assertEqual(estimate.lbft("2L5X5X1/2X3/8", t)[0], 32.4)
        self.assertEqual(estimate.lbft("W460X52", t, "metric")[0], 34.942)             # kg/m, not lb/ft
        self.assertEqual(estimate.lbft("W460X52", t, "metric", {"W460X52": "W14X22"}), (22.0, "AISC table via sections map (W460X52 -> W14X22)"))
        self.assertEqual(estimate.category({"kind": "beam", "size": "52G10N12K", "level": "ROOF"}, {}), "Joist girders (supplier: counted, not weighed)")
        self.assertEqual(estimate.category({"kind": "beam", "size": "W14X22", "level": "ROOF"}, {"ROOF": "roof"}), "Beams: roof")



class Misc(unittest.TestCase):
    def test_misc_rows_reach_the_workbook_and_note_only_is_not_counted(self):
        row = lambda tab, i, **k: dict({"tab": tab, "id": i, "category": "c", "unit": "ea", "qty": 1, "supply": "not stated"}, **k)
        misc = [row("Manual Entry", "m1", total_lb=100.0), row("Manual Entry", "m2", total_lb=None),
                row("Bent Plate", "b1", total_lbs=40.0, lbs_each=20.0, qty=2), row("Rail", "r1", unit="lf", qty=10.0, lb=30.0),
                row("Stairs", "s1", part="tread", qty=12), row("Stairs", "s2", part="landing"),
                row("Note Only", "n1", unit="lf", qty=5.0, lb=1000.0, supply="by others"), row("Note Only", "not present: deck", unit=None, qty=0)]
        self.assertEqual([estimate.misc_lb(r) for r in misc], [100.0, None, 40.0, 30.0, None, None, 1000.0, None])
        self.assertEqual([s[:4] for s in estimate.misc_summary(misc, 9)],
                         [("Misc: Manual Entry (qty ea)", 2, 2, 100.0), ("Misc: Bent Plate (qty ea)", 1, 2, 40.0), ("Misc: Rail (qty lf)", 1, 10.0, 30.0),
                          ("Misc: Stairs: tread (qty ea)", 1, 12, None), ("Misc: Stairs: landing (qty ea)", 1, 1, None),
                          ("Misc: Note Only (not counted)", 2, None, None)])
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "data"))
            json.dump({}, open(os.path.join(d, "config.json"), "w"))
            json.dump([{"name": "B1", "kind": "beam", "size": "W14X22", "level": "L2", "p0": [0, 0, 10], "p1": [10, 0, 10]}],
                      open(os.path.join(d, "data", "model_members.json"), "w"))
            json.dump(misc, open(os.path.join(d, "data", "misc_estimate.json"), "w"))
            json.dump({"rfi": [{"id": "m2", "question": "c: size not given"}], "questions": [{"question": "q?", "where_looked": "x"}],
                       "not_given": [{"id": "r1", "missing": "height_in"}], "assumed": [{"name": "BAR", "value": "1 x 1/8", "users": ["g"]}]},
                      open(os.path.join(d, "data", "misc_questions.json"), "w"))
            out = io.StringIO()
            with mock.patch.object(estimate, "shapes", lambda: {"W14X22": 22.0}), contextlib.redirect_stdout(out):
                estimate.main(d)
            wb = load_workbook(os.path.join(d, "out", os.path.basename(d).strip("_") + "_estimate.xlsx"))
            self.assertEqual(wb["Misc"].max_row, 9)
            self.assertEqual([wb["Misc"].cell(1, c).value for c in (1, 4, 8, 10)], ["Tab", "Part", "Qty", "Weight lb"])   # columns the formulas read
            labels = [r[0] for r in wb["Summary"].iter_rows(values_only=True)]
            i = labels.index("Misc steel taken off (explicit)")
            self.assertIn('NOT(EXACT(Misc!$A$2:$A$9,"Note Only"))*Misc!$J$2:$J$9', wb["Summary"].cell(i + 1, 4).value)
            self.assertEqual(labels[i + 1], "Total counted (frame + connections + misc)")
            self.assertTrue(labels[i + 2].startswith("Misc allowance (misc_add x frame, only when misc_add_on = 1)"))
            self.assertIn("Assumptions!$B$3", wb["Summary"].cell(i + 3, 4).value)                  # the 0/1 toggle multiplies it
            self.assertIn('IF(Assumptions!$B$3=1,"ON","OFF")', labels[i + 3])                    # the note follows the toggle cell
            self.assertEqual(wb["Assumptions"].cell(3, 1).value, "misc_add_on")
            self.assertIn("misc allowance OFF", out.getvalue())
            q = [r[0] for r in wb["Questions"].iter_rows(values_only=True)]
            self.assertTrue({"misc rfi", "misc", "misc not given", "misc assumed"} <= set(q))      # misc questions reach the RFI log
            self.assertIn("frame 0.1 t + connections 0.0 t + misc 0.1 t = 0.2 t", out.getvalue())     # 220 + 170 lb


if __name__ == "__main__":
    unittest.main()
