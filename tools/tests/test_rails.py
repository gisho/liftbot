import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import rails

GUARD = {"polyline": [[0, 0, 0], [10, 0, 0]], "kind": "guard", "height_in": 42, "post_in": 48, "picket_in": 4.0}


class RailRun(unittest.TestCase):
    def test_level_guard_posts_pickets_and_weight(self):
        v, f, q = rails.rail_run(GUARD, 2.0, 1.0)
        self.assertEqual((q["posts"], q["pickets"], q["rail_ft"], q["lines"]), (4, 29, 20.0, 2))   # 3 bays + end post; top + bottom
        self.assertEqual(q["lb"], round((20 + 4 * 3.5) * 2.0 + 29 * (42 - 5.5) / 12 * 1.0, 1))
        self.assertEqual((len(v), len(f)), (8 * (2 + 4 + 29), 6 * (2 + 4 + 29)))

    def test_riser_step_adds_nothing(self):
        stepped = dict(GUARD, polyline=[[0, 0, 0], [0, 0, 0.59], [10, 0, 0.59]])
        self.assertEqual(rails.rail_run(stepped, 2.0, 1.0)[2]["length_ft"], 10.0)
        self.assertEqual(rails.run_length(stepped["polyline"]), 10.0)

    def test_guard_with_handrail_and_no_pickets(self):
        q = rails.rail_run(dict(GUARD, kind="guard+handrail", picket_in=None), 2.0, 1.0)[2]
        self.assertEqual((q["lines"], q["pickets"], q["rail_ft"]), (3, 0, 30.0))

    def test_plain_handrail_is_one_rail_on_posts(self):
        q = rails.rail_run(dict(GUARD, kind="handrail", height_in=36, picket_in=None), 2.0, 1.0)[2]
        self.assertEqual((q["lines"], q["rail_ft"], q["posts"]), (1, 10.0, 4))

    def test_end_post_kept_when_the_run_ends_on_a_riser(self):
        up = dict(GUARD, polyline=[[0, 0, 0], [10, 0, 0], [10, 0, 0.59]])
        down = dict(GUARD, polyline=up["polyline"][::-1])
        self.assertEqual([rails.rail_run(r, 2.0, 1.0)[2]["posts"] for r in (GUARD, up, down)], [4, 4, 4])

    def test_wall_brackets_follow_each_leg_of_a_turning_run(self):
        run = {"polyline": [[0, 0, 0], [10, 0, 0], [10, 10, 0]], "kind": "wall handrail", "height_in": 36, "post_in": 48, "wall": "left"}
        v = rails.rail_run(run, 2.0, 1.0)[0]
        leg2 = [p[0] / 0.3048 for p in v if p[1] / 0.3048 > 0.5]               # walking +Y with the wall on the left: wall at -X
        self.assertLess(min(leg2), 9.86)                                       # brackets 1.5 in back toward the wall
        self.assertLess(max(leg2), 10.07)                                      # nothing on the open side


if __name__ == "__main__":
    unittest.main()
