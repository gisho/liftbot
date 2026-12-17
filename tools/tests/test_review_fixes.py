"""One test per defect the pipeline review confirmed and this pass fixed: a crash or a silent loss on a plausible set."""
import csv
import json
import os
import re
import subprocess
import sys
import tempfile
import types
import unittest

TOOLS = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.dirname(__file__))
import assemble  # noqa: E402
import connections  # noqa: E402
import joists  # noqa: E402
import stage  # noqa: E402

RUN = lambda tool, *a: subprocess.run([sys.executable, os.path.join(TOOLS, tool), *a], capture_output=True, text=True)


def set_dir(**files):
    sd = os.path.join(tempfile.mkdtemp(), "set")
    for d in ("data", "check", "skel", "misc"):
        os.makedirs(os.path.join(sd, d))
    for name, obj in files.items():
        with open(os.path.join(sd, name), "w") as f:
            json.dump(obj, f)
    return sd


class Freeze(unittest.TestCase):
    def test_a_page_with_nothing_tied_writes_no_frozen_file_and_can_be_frozen_later(self):
        sd = set_dir(**{"data/p03.json": {"tiles": []}})
        for name, head in (("ledger_p03.csv", ["x_pt", "y_pt", "size"]), ("unlabeled_p03.csv", ["x0", "y0", "x1", "y1"])):
            with open(os.path.join(sd, "data", name), "w", newline="") as f:
                csv.writer(f).writerow(head)
        stage.stage(sd, "no.pdf", 3)                                              # was: IndexError after creating an empty frozen file
        self.assertFalse(os.path.exists(os.path.join(sd, "data", "frozen_p03.csv")))
        open(os.path.join(sd, "data", "frozen_p03.csv"), "w").close()
        stage.stage(sd, "no.pdf", 3)                                              # a frozen page is left alone, and the run goes on


class StepsWithNothingToRead(unittest.TestCase):
    def test_no_force_tags_and_no_column_symbols_do_not_stop_the_chain(self):
        sd = set_dir(**{"config.json": {"plans": {}}, "data/model_members.json": []})
        self.assertEqual(RUN("end_tags.py", sd).returncode, 0)
        self.assertEqual(json.load(open(os.path.join(sd, "data", "end_tags.json"))), {})
        self.assertEqual(RUN("column_webs.py", sd).returncode, 0)


class Braces(unittest.TestCase):
    def test_a_brace_with_one_end_or_an_empty_coordinate_is_listed_not_dropped_or_fatal(self):
        end = lambda e, z: {"end": e, "ft": {"X": 0.0, "Y": 5.0, "Z": z}, "basis": "printed"}
        sd = set_dir(**{"skel/braced_frames.json": {"braces": [
            {"id": "K1", "frame": "F1", "size": "HSS6X6X3/8", "ends": [end("bot", 0.0), end("top", 12.0)]},
            {"id": "K2", "frame": "F1", "size": "HSS6X6X3/8", "ends": [end("bot", 0.0)]},
            {"id": "K3", "frame": "F1", "size": "HSS6X6X3/8", "ends": [end("bot", 0.0), end("top", None)]}]}})
        got, skipped = assemble.braces(types.SimpleNamespace(sd=sd, size=lambda s: s))
        self.assertEqual([m["src"]["id"] for m in got], ["K1"])
        self.assertEqual([(r["id"], r["why"]) for r in skipped], [(k, "brace: needs a bot and a top end with numeric X, Y, Z") for k in ("K2", "K3")])


class Designations(unittest.TestCase):
    def test_girder_labels_with_a_depth_letter_or_a_factored_load(self):
        g = lambda s: (re.match(joists.GIRDER, s) or [None])[0]
        self.assertEqual([g(s) for s in ("48G8N13.2K", "60VG12N8.4K", "48BG8N13.2K", "48G8N13.2F", "W24X55")],
                         ["48G8N13.2K", "60VG12N8.4K", "48BG8N13.2K", "48G8N13.2F", None])

    def test_a_size_spelled_with_decimals_is_the_section_the_plan_sized(self):
        b = types.SimpleNamespace(dims={"HSS5-1/2X5-1/2X3/8": {"bf": 5.5}}, plan={})
        self.assertEqual(connections.Builder.sec(b, "HSS5.5X5.5X3/8"), {"bf": 5.5})   # was None: the gusset fell back to an 8 in brace
        self.assertIsNone(connections.Builder.sec(b, "W99X1"))


class ListedNotLost(unittest.TestCase):
    def test_a_member_outside_its_view_s_region_is_a_not_counted_row(self):
        import test_assemble_resolve as T
        with tempfile.TemporaryDirectory() as sd:
            T.ledger_set(sd, [("1", "W10X12", 0), ("2", "W10X12", 50)], [{"id": i, "verdict": "keep", "size": "W10X12", "reason": ""} for i in "12"], [])
            grids = json.load(open(os.path.join(sd, "skel", "grids.json")))
            grids["sheets"][0]["owned_region_ft"] = {"X": [None, None], "Y": [None, 2.0]}      # row 2 lies at Y 5 ft: another sheet's
            for name, obj in (("skel/grids.json", grids), ("skel/columns.json", {"columns": []})):
                with open(os.path.join(sd, name), "w") as f:
                    json.dump(obj, f)
            import contextlib, io
            with contextlib.redirect_stdout(io.StringIO()):
                assemble.main(sd)
            kept = [m["src"]["id"] for m in json.load(open(os.path.join(sd, "data", "model_members.json")))]
            rows = [(r["id"], r["why"]) for r in json.load(open(os.path.join(sd, "data", "not_counted.json")))]
        self.assertEqual((kept, rows), (["1"], [("2", "outside its view's owned region")]))

    def test_a_scheduled_joist_with_nothing_counted_is_a_not_counted_row(self):
        import test_joists as T
        sched = {"designations": [{"designation": "24K5", "depth_in": 24}, {"designation": "30K9", "depth_in": 30}]}
        out, _ = T.run_files(segments=T.joist(100), lines=[T.label("24K5", 100, 99)], config={"lines": [{"pages": [1], "w": [0.24], "ticks": True}], "readers": False},
                             files={"skel/joists.json": sched})
        self.assertEqual([j["designation"] for j in out["joists"]], ["24K5"])
        self.assertEqual([(r["id"], r["why"][:35]) for r in out["not_counted"]], [("schedule 30K9", "in the joist schedule, none counted")])


class AnchorText(unittest.TestCase):
    def test_count_diameter_and_embedment_from_the_printed_forms(self):
        import conn_plan as C
        cases = {'2 ANCHORS HAS \u00d83/4" + ADHESIVE + 4" MIN. EMBED': ((2, 0.75), 4.0),          # was (None, 2.0): four rods of 2 in
                 '4-HAS-V-36 3/4"\u00d8 GALV. + 6" MIN. EMBED': ((4, 0.75), 6.0),                 # was (None, 36.75): the grade read as inches
                 '4-3/4"\u00d8 (STD)': ((4, 0.75), None), '4-1 1/4"\u00d8 (BRACING)': ((4, 1.25), None), '(8) 2-1/4" DIA. GR. 105, 33" embed': ((8, 2.25), 33.0),
                 '1-1/4" DIA A.R.': ((None, 1.25), None), '4 x 1" anchor rods': ((4, 1.0), None), "(4) 1\"\u00d8 anchor rods; embed 1'-0\" (detail)": ((4, 1.0), 12.0),
                 "(4) 1-1/2\"\u00d8 anchor rods; embed 3'-3\"": ((4, 1.5), 39.0), '(2) 1/2"\u00d8 expansion anchors embed 2"': ((2, 0.5), 2.0),
                 '4 RODS 3/4" DIA': ((4, 0.75), None), "": ((None, None), None)}
        self.assertEqual({t: (C.anchors_of(t), C.embed_of(t)) for t in cases}, cases)


class SameMemberOnce(unittest.TestCase):
    def test_one_size_on_one_line_at_one_height_under_two_level_names_is_one_member(self):
        import test_assemble_resolve as T
        def m(name, level, page, size="W12X30", z=90.0):
            return dict(T.row(name, [0, 0], [20, 0], page=page), level=level, size=size, p0=[0, 0, z], p1=[20, 0, z])
        keep = lambda *ms: sorted(x["name"] for x in (lambda L: (assemble.resolve(T.OneView(), L), L)[1])(list(ms)))
        self.assertEqual(len(keep(m("roof", "ROOF", 1), m("stair", "STAIR ROOF", 2))), 1)                        # read on the main plan and on the enlarged one
        self.assertEqual(len(keep(m("roof", "ROOF", 1), m("tray", "TRAY", 2, size="W8X10"))), 2)                 # another size beside it: another member
        self.assertEqual(len(keep(m("roof", "ROOF", 1), m("low", "LOW", 2, z=88.0))), 2)                         # another height


class SupportInReach(unittest.TestCase):
    def test_a_level_label_is_not_a_height(self):
        import supports
        beam = lambda name, z, p0, p1: {"name": name, "kind": "beam", "size": "W24X55", "level": "L2", "p0": p0 + [z], "p1": p1 + [z]}
        low, girder = beam("low", 14.5, [0, 0], [20, 0]), beam("girder", 22.0, [0, -10], [0, 10])
        supports.DEPTH.clear()
        supports.DEPTH["W24X55"] = 2.0
        self.assertIsNone(supports.find_support(low, low["p0"], [], [girder]))                 # 7.5 ft above it: was recorded as its support
        near = beam("girder", 17.0, [0, -10], [0, 10])                                         # within the girder's depth plus the reach
        self.assertEqual(supports.find_support(low, low["p0"], [], [near])[1]["name"], "girder")
        supports.DEPTH.clear()

    def test_a_support_raised_by_a_plane_at_its_ends_is_not_at_the_nominal_level_in_between(self):
        import supports
        beam = lambda name, p0, p1: {"name": name, "kind": "beam", "size": "W24X55", "level": "L2", "p0": p0 + [14.5], "p1": p1 + [14.5]}
        low, canopy = beam("low", [0, 0], [20, 0]), beam("canopy", [0, -30], [0, 30])      # the canopy's ends lie in planes 8 ft up; the joint does not
        supports.PLANES.clear()
        supports.PLANES["L2"] = [{"level": "L2", "area_ft": {"X": [-5, 5], "Y": [y0, y1]}, "z": [22.5, 0, 0]} for y0, y1 in ((-35, -25), (25, 35))]
        try:
            self.assertIsNone(supports.find_support(low, low["p0"], [], [canopy]))
        finally:
            supports.PLANES.clear()


class Replay(unittest.TestCase):
    def replay(self, step):
        sd = set_dir(**{"data/out.json": {"v": 1}})
        open(os.path.join(sd, "step.py"), "w").write(step)
        json.dump({"steps": [["{set}/step.py", "{set}"]]}, open(os.path.join(sd, "regress.json"), "w"))
        return RUN("regress.py", sd, os.path.join(os.path.dirname(sd), "work"))

    def test_a_step_that_crashes_or_deletes_its_output_is_not_a_clean_replay(self):
        crash = self.replay("raise KeyError('end_tags')\n")
        self.assertEqual(crash.returncode, 1)
        self.assertIn("1 steps crashed", crash.stdout)
        self.assertNotIn("every replayed file is identical", crash.stdout)
        gone = self.replay("import os, sys\nos.remove(sys.argv[1] + '/data/out.json')\n")
        self.assertEqual(gone.returncode, 1)
        self.assertIn("data/out.json: deleted by this step", gone.stdout)
        self.assertEqual(self.replay("import sys\nsys.exit(1)\n").returncode, 0)   # a check's own verdict, nothing written: still clean


class Gate(unittest.TestCase):
    def groups(self, sd):
        RUN("gate.py", sd)
        return {k: (v["count"], v["status"]) for k, v in json.load(open(os.path.join(sd, "check", "gate.json")))["groups"].items()}

    def test_a_step_that_did_not_run_and_an_explanation_with_no_group_are_open(self):
        sd = set_dir(**{"misc/prelist.json": {}, "misc/stairs_a.json": {}, "config.json": {"joists": {"lines": []}}, "check/estimate.json": {"total_t": 1.0},
                        "check/load_path.json": {"ends_on_a_column_not_in_supports": 3, "recorded_supports_too_far_in_height": 2},
                        "check/explained.json": {"pieces: tab bolts outside their tab": {"count": 4, "why": "looked", "looked_at": "x"}}})
        g = self.groups(sd)
        self.assertEqual(g["misc steel: read, not built (tools/misc_steel.py refused or did not run)"], (1, "open"))
        self.assertEqual(g["joists: configured, not built"], (1, "open"))
        self.assertEqual(g["load path: beam ends over a column that the support check puts on another member"], (3, "open"))
        self.assertEqual(g["load path: recorded supports too far away in height"], (2, "open"))
        self.assertEqual(g["pieces: tab bolts outside their tab"], (0, "reopened"))        # explained at 4, and no check reports it now
        os.remove(os.path.join(sd, "misc", "stairs_a.json"))
        self.assertEqual(self.groups(sd)["misc steel: listed, not read"], (1, "open"))


if __name__ == "__main__":
    unittest.main()
