import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import assemble


def end(name, x, y, z):
    return {"end": name, "ft": {"X": x, "Y": y, "Z": z}}


def row(rid, kind, size, ends, **kw):
    return dict({"id": rid, "kind": kind, "size": size, "ends": ends, "sheet": "E-1", "view": "A", "basis": "scaled",
                 "note": f"synthetic {kind}"}, **kw)


def run(braced_frames):
    """Assemble a synthetic set with no plans, one column, and the given braced_frames.json; return (members, not_counted)."""
    with tempfile.TemporaryDirectory() as sd:
        files = {"config.json": {"plans": {}}, "skel/grids.json": {"sheets": []}, "skel/levels.json": {"levels": []},
                 "skel/columns.json": {"columns": [{"id": "C1", "mark": "C1", "X_ft": 0.0, "Y_ft": 0.0,
                                                    "pieces": [{"size": "W10X33", "z0_ft": 0.0, "z1_ft": 30.0}]}]},
                 "skel/braced_frames.json": braced_frames}
        for name, data in files.items():
            os.makedirs(os.path.dirname(os.path.join(sd, name)), exist_ok=True)
            json.dump(data, open(os.path.join(sd, name), "w"))
        os.makedirs(os.path.join(sd, "data"))
        with contextlib.redirect_stdout(io.StringIO()):
            assemble.main(sd)
        return [json.load(open(os.path.join(sd, "data", n))) for n in ("model_members.json", "not_counted.json")]


BRACE = {"id": "B1", "size": "HSS6X6X3/8", "ends": [end("bot", 0.0, 0.0, 0.0), end("top", 25.0, 0.0, 15.0)]}


class ElevationOnly(unittest.TestCase):
    def test_usable_duplicate_and_unusable_rows(self):
        rows = [
            row("G1", "girt", "HSS6x6x1/4", [end("w", 0.0, 10.0, 20.0), end("e", 25.0, 10.0, 20.0)]),
            row("G1b", "girt", "HSS6X6X1/4", [end("e", 25.1, 10.0, 20.0), end("w", 0.0, 10.1, 20.0)]),   # same girt, second elevation
            row("G2", "girt", "HSS6X6X1/4", [end("w", 25.0, 10.0, 20.0), end("e", 50.0, 10.0, 20.0)]),   # continues end to end
            row("G5", "girt", "HSS6X6X1/4", [end("w", -24.4, 10.0, 20.0), end("e", 0.6, 10.0, 20.0)]),   # continues with a 0.6 ft lap
            row("G3", "girt", "HSS6X6X1/4", [end("w", 0.0, 10.0, 22.0), end("e", 25.0, 10.0, 22.0)]),   # same plan line, 2 ft up
            row("G4", "girt", "HSS6X6X1/4", [end("w", 0.0, 11.0, 20.0), end("e", 25.0, 11.0, 20.0)]),   # parallel, 1 ft off
            row("P1", "post", "W8X31", [end("top", 5.0, 10.0, 30.0), end("bot", 5.0, 10.0, 0.0)], view=None, note=None),
            row("SK", "post", "HSS4X4X1/4", [end("bot", 10.0, 0.0, 0.0), end("top", 10.0, 6.0, 12.0)]),   # raked post
            row("HZ", "post", "HSS4X4X1/4", [end("a", 10.0, 0.0, 5.0), end("b", 10.0, 6.0, 5.0)]),        # level "post"
            row("H1", "hanger", "L4X4X1/4", [end("top", 12.0, 3.0, 15.0), end("bot", 12.0, 3.0, 8.0)]),
            row("X1", "brace", "HSS6X6X3/8", [end("top", 25.2, 0.0, 15.0), end("bot", 0.0, 0.2, 0.1)]),  # the frame brace again
            row("CP", "post", "W10X33", [end("top", 0.0, 0.0, 40.0), end("bot", 0.0, 0.0, 0.0)]),        # longer than column C1
            row("U1", "girt", None, [end("w", 0.0, None, 12.0), end("e", 5.0, None, 12.0)]),
            row("U2", "hanger", "L4X4X1/4", [end("top", 3.0, 3.0, 30.0)]),
            row("U3", "other", "W8X10", [end("a", 1.0, 1.0, 9.0), end("b", 1.0, 1.0, 9.0)]),
        ]
        members, not_counted = run({"braces": [BRACE], "elevation_only": rows})
        eo = {m["src"]["id"]: m for m in members if m["collection"] == "Elevation only"}
        self.assertEqual(sorted(eo), ["G1", "G2", "G3", "G4", "G5", "H1", "HZ", "P1", "SK"])
        self.assertEqual((eo["G1"]["kind"], eo["G1"]["size"], eo["G1"]["level"]), ("beam", "HSS6X6X1/4", None))
        self.assertEqual((eo["P1"]["kind"], eo["P1"]["p0"], eo["P1"]["p1"]), ("column", [5.0, 10.0, 0.0], [5.0, 10.0, 30.0]))
        self.assertEqual({k: eo[k]["kind"] for k in ("SK", "HZ", "H1")}, {"SK": "brace", "HZ": "beam", "H1": "column"})
        self.assertIn("drawn only on elevation E-1 A: ends scaled", eo["G1"]["flags"])
        self.assertIn("drawn only on elevation E-1: ends scaled", eo["P1"]["flags"])
        self.assertTrue(any(f.startswith("hanger:") for f in eo["H1"]["flags"]))
        self.assertNotIn("base", " ".join(eo["H1"]["flags"]))      # tools/supports.py would take it as grounded
        self.assertFalse(any(f.startswith("hanger:") for f in eo["P1"]["flags"]))
        self.assertEqual(eo["P1"]["src"]["note"], "")
        why = {r["id"]: r["why"] for r in not_counted}
        self.assertEqual(set(why), {"G1b", "X1", "CP", "U1", "U2", "U3"})
        self.assertIn("already in the model as HSS6X6X1/4 girt G1 (", why["G1b"])
        self.assertIn("already in the model as HSS6X6X3/8 brace B1 (", why["X1"])
        self.assertIn("already in the model as W10X33 column C1 #0 (30.0 of 40.0 ft)", why["CP"])
        self.assertIn("size not given", why["U1"])
        self.assertIn("end w has no Y", why["U1"])
        self.assertIn("1 ends, needs 2", why["U2"])
        self.assertIn("zero length", why["U3"])
        self.assertTrue(all(set(r) >= {"page", "id", "size", "why", "note"} and isinstance(r["note"], str) for r in not_counted))

    def test_no_elevation_only_key(self):
        members, not_counted = run({"braces": [BRACE]})
        self.assertEqual(sorted(m["kind"] for m in members), ["brace", "column"])
        self.assertEqual(not_counted, [])


if __name__ == "__main__":
    unittest.main()
