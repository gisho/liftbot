import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ifc_check  # noqa: E402
import ifc_export  # noqa: E402

# AISC rows inline: manuals/ is not in the repo
S = lambda t, k, d, bf, tw, tf, w: {"type": t, "kind": k, "d": d, "bf": bf, "tw": tw, "tf": tf, "lb_ft": w}
SHAPES = {"W12X19": S("W", "I", 12.2, 4.01, 0.235, 0.35, 19.0), "HSS6X6X3/8": S("HSS", "box", 6.0, 6.0, 0.349, 0.349, 27.48)}
M = lambda name, kind, size, p0, p1, **kw: dict(name=name, kind=kind, size=size, p0=p0, p1=p1, level="L1", collection="c", src={}, flags=[], **kw)
MEMBERS = [M("B1", "beam", "W12X19", [0, 0, 10], [20, 0, 10], cope={"a": [2, 0]}), M("B2", "beam", "W12X19", [0, 5, 10], [15, 8, 11]),
           M("C1", "column", "HSS6X6X3/8", [0, 0, 0], [0, 0, 10], web="x"), M("B3", "beam", None, [0, 20, 10], [20, 20, 10])]


class ReadBack(unittest.TestCase):
    def setUp(self):
        self.sd = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.sd, "data"))
        self.write(MEMBERS)
        ifc_export.export(self.sd, shapes=dict(SHAPES))

    def write(self, members):
        json.dump(members, open(os.path.join(self.sd, "data", "model_members.json"), "w"))

    def test_a_file_that_is_the_model_passes_and_lists_what_has_no_body(self):
        out = ifc_check.check(self.sd, shapes=dict(SHAPES))
        self.assertFalse(ifc_check.failed(out), out)
        self.assertEqual((out["no_body"], out["geometry"]["checked"], out["names"]["missing_n"]), ({"unsized": 1}, 3, 0))

    def test_a_member_added_removed_or_moved_since_the_export_fails(self):
        self.write(MEMBERS[1:] + [M("B9", "beam", "W12X19", [0, 9, 10], [9, 9, 10])])
        out = ifc_check.check(self.sd, shapes=dict(SHAPES))
        self.assertEqual((out["names"]["missing"], out["names"]["extra"]), (["B9"], ["B1"]))
        self.write([dict(MEMBERS[0], p0=[0, 1, 10], p1=[20, 1, 10])] + MEMBERS[1:])
        out = ifc_check.check(self.sd, shapes=dict(SHAPES))
        self.assertEqual([r["name"] for r in out["geometry"]["off"]], ["B1"])
        self.assertTrue(ifc_check.failed(out))

    def test_no_file_fails(self):
        os.remove(os.path.join(self.sd, "out", "model.ifc"))
        self.assertTrue(ifc_check.failed(ifc_check.check(self.sd, shapes=dict(SHAPES))))


if __name__ == "__main__":
    unittest.main()
