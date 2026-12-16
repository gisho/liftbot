import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import conn_plan


class Sizes(unittest.TestCase):
    def test_lengths(self):
        self.assertEqual([conn_plan.inch(s) for s in ('1-1/2"', "2'-8\"", '9"', "3/4", "1 1/4", "1'-0\"")], [1.5, 32, 9, 0.75, 1.25, 12])
        self.assertIsNone(conn_plan.inch("see plan"))

    def test_printed_plates_with_notes(self):
        self.assertEqual(conn_plan.plate_dims('PL 3/4" x 9" x 1\'-2"'), (0.75, 9, 14))
        self.assertEqual(conn_plan.plate_dims("PL1-1/2x20x2'-8\" base plate · 4 x 1-1/4\" anchor rods"), (1.5, 20, 32))
        self.assertEqual(conn_plan.plate_dims('PL 1" x 9 1/2" x 9 1/2" (L-shaped, notched 3")'), (1, 9.5, 9.5))
        self.assertEqual(conn_plan.plate_dims('PL 1/2" x 1\'-0" x 1\'-0", 4-3/4" bolts'), (0.5, 12, 12))
        self.assertIsNone(conn_plan.plate_dims("BPXX"))

    def test_order_and_notes_in_printed_sizes(self):
        self.assertEqual(conn_plan.plate_dims('BASE PL 14" x 14" x 3/4"'), (0.75, 14, 14))   # the thickness is the smallest
        self.assertEqual(conn_plan.plate_dims("PL25x350x400", metric=True), (25 / 25.4, 350 / 25.4, 400 / 25.4))
        self.assertEqual(conn_plan.inch("15/16"), 0.9375)

    def test_a_thickness_printed_without_a_plan_size(self):
        self.assertEqual([conn_plan.plate_t(s) for s in ('PL 2-1/2" x 17" x VARIES', 'PL 2" A572 (plan size not printed)', "BASE PL 3/4")], [2.5, 2, 0.75])
        self.assertEqual([conn_plan.plate_t(s) for s in ('PL 14" x 14"', 'PL 12"', "see detail", None)], [None] * 4)   # a plan size is not a thickness
        self.assertAlmostEqual(conn_plan.plate_t("PL25 x 350 x VARIES", metric=True), 25 / 25.4)

    def test_anchor_text(self):
        self.assertEqual(conn_plan.anchors_of('4-3/4"Ø (STD)'), (4, 0.75))
        self.assertEqual(conn_plan.anchors_of('(8) 1-1/4"Ø'), (8, 1.25))
        self.assertEqual(conn_plan.anchors_of('4 x 1-1/4" anchor rods'), (4, 1.25))
        self.assertEqual(conn_plan.anchors_of('1-1/4" DIA A.R.'), (None, 1.25))
        self.assertEqual(conn_plan.anchors_of("see detail"), (None, None))

    def test_family(self):
        self.assertEqual([conn_plan.family(s) for s in ("W14X22", "HSS6X6X3/8", "C8X11.5", "MC12X10.6", "L4X4X1/4", None)],
                         ["W", "HSS", "C", "C", None, None])


if __name__ == "__main__":
    unittest.main()
