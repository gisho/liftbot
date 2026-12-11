import csv
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ledger


class AngledColumnLabels(unittest.TestCase):
    def run_page(self, **cfg):
        lines = [{"text": "W16X26 [14]", "box": [40, 94, 90, 99], "dir": [1, 0]},
                 {"text": "W14X90", "box": [100, 60, 120, 80], "dir": [0.707, -0.707]}]
        with tempfile.TemporaryDirectory() as sd:
            os.makedirs(os.path.join(sd, "data"))
            json.dump({"lines": lines, "segments": [[0.84, 10, 100, 200, 100]]}, open(os.path.join(sd, "data", "p01.json"), "w"))
            rows = ledger.ledger(sd, 1, {"ft_per_pt": 0.1, "member_w": 0.84, "plan_box": [0, 0, 300, 300], **cfg})
            path = os.path.join(sd, "data", "column_labels_p01.csv")
            labels = list(csv.reader(open(path)))[1:] if os.path.exists(path) else None
        return [r["size"] for r in rows], labels

    def test_angled_callout_is_a_reader_row_by_default(self):
        self.assertEqual(self.run_page(), (["W16X26", "W14X90"], None))

    def test_angled_column_labels_leave_the_ledger(self):
        self.assertEqual(self.run_page(angled_column_labels=True), (["W16X26"], [["1", "W14X90", "110.0", "70.0"]]))


class SharedLine(unittest.TestCase):
    def test_callouts_nearest_one_long_line_take_their_own_segments(self):
        seg = lambda w, x0, x1, y: [w, x0, y, x1, y]
        members = [seg(0.84, 0, 300, 100), seg(0.84, 10, 90, 91), seg(0.84, 110, 190, 91), seg(0.84, 210, 290, 91), seg(0.84, 10, 90, 60),
                   seg(0.84, 0, 300, 97)]                       # a second outline line, nearer than the beams
        c = lambda x, y: {"box": [x - 20, y - 2, x + 20, y + 2], "dir": [1, 0]}
        self.assertEqual(ledger.tie_lines([c(50, 99), c(150, 99), c(250, 99)], members), [1, 2, 3])      # wall outline at y 100
        self.assertEqual(ledger.tie_lines([c(50, 99), c(250, 99)], [members[0]]), [0, 0])               # one beam labelled twice
        self.assertEqual(ledger.tie_lines([c(50, 99), c(150, 99), c(50, 62)], members[:1] + members[4:5]), [0, 0, 1])  # the other line is taken
        self.assertEqual(ledger.tie_lines([c(50, 20)], members), [None])
        stub, twin = seg(0.84, 40, 60, 91), seg(0.84, 0, 300, 91)                                         # shorter than the text; an equal twin line
        self.assertEqual(ledger.tie_lines([c(50, 99), c(150, 99)], [members[0], stub]), [0, 0])
        self.assertEqual(ledger.tie_lines([c(50, 99), c(150, 99)], [members[0], twin]), [0, 0])


class UnlabeledWidths(unittest.TestCase):
    def test_a_light_width_takes_callouts_but_is_not_listed(self):
        lines = [{"text": "W10X12", "box": [40, 94, 90, 99], "dir": [1, 0]}]
        segs = [[0.36, 10, 100, 200, 100], [0.36, 10, 150, 200, 150], [0.84, 10, 200, 200, 200]]
        with tempfile.TemporaryDirectory() as sd:
            os.makedirs(os.path.join(sd, "data"))
            json.dump({"lines": lines, "segments": segs}, open(os.path.join(sd, "data", "p01.json"), "w"))
            cfg = {"ft_per_pt": 0.1, "member_w": [0.84, 0.36], "plan_box": [0, 0, 300, 300]}
            listed = lambda: [r["stroke_pt"] for r in csv.DictReader(open(os.path.join(sd, "data", "unlabeled_p01.csv")))]
            self.assertEqual((ledger.ledger(sd, 1, cfg)[0]["line_pt"], listed()), (100, ["0.36", "0.84"]))
            self.assertEqual((ledger.ledger(sd, 1, {**cfg, "unlabeled_w": [0.84]})[0]["line_pt"], listed()), (100, ["0.84"]))


if __name__ == "__main__":
    unittest.main()
