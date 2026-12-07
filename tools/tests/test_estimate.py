import os
import sys
import unittest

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


if __name__ == "__main__":
    unittest.main()
