import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

import fitz

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import callout_sweep


def beam(name, p0, p1, level="L1", page=1):
    return {"name": name, "kind": "beam", "size": "W12X26", "level": level, "page": page, "p0": p0, "p1": p1}


def sweep(segments, tags, plans=True, texts=(), members=()):
    """One synthetic sheet: B1 at Y=0, B2 at Y=10 (X 0..20 ft), B3 at X=0; X9 on another level and page."""
    with tempfile.TemporaryDirectory() as sd:
        for d in ("data", "skel"):
            os.makedirs(os.path.join(sd, d))
        doc = fitz.open()
        page = doc.new_page(width=500, height=400)
        for x, y, text in texts:
            page.insert_text((x, y), text, fontsize=6)
        doc.save(os.path.join(sd, "set.pdf"))
        W = lambda name, obj: json.dump(obj, open(os.path.join(sd, name), "w"))
        conf = {"pdf": os.path.join(sd, "set.pdf"), "end_tags": {"pages": {"1": ["L1"]}, "notes_x": 450}}
        if plans:
            conf["plans"] = {"1": {"ft_per_pt": 0.1, "member_w": 1.0, "level": "L1", "plan_box": [0, 0, 500, 380]}}
        W("config.json", conf)
        # offset transform: x = 50 + 10 X, y = 350 - 10 Y (Y runs up the page)
        W("skel/grids.json", {"sheets": [{"page": 1, "view": 1, "transform": {"ox": 50, "oy": 350, "kx": 10, "ky": 10}}]})
        W("data/model_members.json", [beam("B1", [0, 0, 0], [20, 0, 0]), beam("B2", [0, 10, 0], [20, 10, 0]),
                                      beam("B3", [0, 0, 0], [0, 10, 0]), beam("X9", [0, 5, 0], [20, 5, 0], "L9", 2), *members])
        W("data/end_tags.json", tags)
        W("data/end_tags_orphans.json", [])
        W("data/p01.json", {"segments": segments})
        with contextlib.redirect_stdout(io.StringIO()):
            callout_sweep.main(sd)
        return json.load(open(os.path.join(sd, "check", "callout_sweep.json")))["1"]


SEGS = [[1.0, 60, 350, 240, 350],     # on B1
        [1.02, 60, 250, 240, 250],    # on B2 only if Y is flipped
        [1.0, 60, 300, 240, 300],     # on no member of the sheet (X9 is another level and page): listed
        [0.5, 60, 200, 240, 200],     # other width
        [1.0, 60, 150, 80, 150],      # 2 ft, under MIN_FT
        [1.0, 100, 390, 300, 390],    # below plan_box
        [1.0, 470, 50, 470, 200]]     # right of notes_x


class StrokesAndUntaggedBeams(unittest.TestCase):
    def test_synthetic_sheet(self):
        out = sweep(SEGS, {"B1": {"a": {"V": 10}}})
        self.assertEqual(out["uncovered_strokes"], [[60.0, 300.0, 240.0, 300.0, 18.0]])
        self.assertEqual(out["untagged_beams"], ["B2", "B3"])
        self.assertEqual(out["notes"], [])

    def test_a_size_beside_a_same_size_column_is_its_label(self):
        label = [(150, 290, "W14X90")]                                   # at X 10, Y 6: 4 ft from both beams' size, no W14X90 beam
        col = {"name": "C1", "kind": "column", "size": "W14X90", "level": None, "p0": [11, 6, 0], "p1": [11, 6, 12]}
        self.assertEqual([u["text"] for u in sweep(SEGS, {}, texts=label)["unclaimed_callouts"]], ["W14X90"])
        self.assertEqual(sweep(SEGS, {}, texts=label, members=[col])["unclaimed_callouts"], [])

    def test_noise_lists_become_notes(self):
        hatch = [[1.0, 60, 340 - 7 * i, 240, 340 - 7 * i] for i in range(4)]    # 4 off-member strokes vs 1 on B1
        out = sweep(SEGS[:1] + hatch, {})
        self.assertEqual((out["uncovered_strokes"], out["untagged_beams"]), ([], []))
        self.assertTrue(out["notes"][0].startswith("4 of 5 strokes on no member") and "end tags" in out["notes"][1])

    def test_no_plans_skips_only_the_stroke_check(self):
        out = sweep(SEGS, {"B1": {"a": {"V": 10}}}, plans=False)
        self.assertEqual((out["uncovered_strokes"], out["untagged_beams"]), ([], ["B2", "B3"]))
        self.assertIn("stroke check skipped", out["notes"][0])


if __name__ == "__main__":
    unittest.main()
