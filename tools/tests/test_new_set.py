import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import new_set  # noqa: E402

LINE = lambda text, x, y, w=60, h=8: {"text": text, "box": [x, y, x + w, y + h], "dir": [1, 0]}


class Survey(unittest.TestCase):
    def page(self):
        beams = [[1.8, 100, 100 + 40 * k, 700, 100 + 40 * k] for k in range(8)] + [[2.5, 100 + 200 * k, 80, 100 + 200 * k, 420] for k in range(3)]
        leaders = [[0.24, 300, 95 + 40 * k, 420, 95 + 40 * k] for k in range(8)]
        lines = [LINE("W16X26 <12>", 330, 88 + 40 * k) for k in range(8)]                 # a leader and the beam both lie under the callout
        lines += [{"text": "W24X55", "box": [104 + 200 * k, 200, 112 + 200 * k, 260], "dir": [0, -1]} for k in range(3)]
        lines += [LINE('SCALE: 1/8" = 1\'-0"', 100, 450), LINE("F-12", 900, 760, 50, 24), LINE("LEVEL 02 FRAMING PLAN", 880, 720), LINE("PROJECT NAME", 880, 700)]
        return {"size_pt": [1000, 800], "lines": lines, "segments": beams + leaders}

    def test_widths_scale_and_title_from_the_sheet(self):
        page = self.page()
        self.assertEqual(new_set.title_block(page)[:2], ("F-12", "LEVEL 02 FRAMING PLAN"))
        s = new_set.survey(page)
        self.assertEqual(s["callouts"], 11)
        self.assertEqual(s["member_w"], [1.8, 2.5])                               # the 0.24 pt leaders are nearer and are not members
        self.assertEqual(list(s["scales"]), [round(1 / 9, 6)])
        self.assertEqual(new_set.level_of("LEVEL 02 FRAMING PLAN", {}), "L2")
        self.assertEqual(new_set.level_of("ROOF FRAMING PLAN", {}), "ROOF")


if __name__ == "__main__":
    unittest.main()
