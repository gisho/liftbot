import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import connections

DIMS = {"W14X90": {"type": "W", "d": 14.0, "bf": 14.5, "tw": 0.44, "tf": 0.71}, "HSS6X6X3/8": {"type": "HSS", "d": 6.0, "bf": 6.0, "tw": 0.349, "tf": 0.349}}
M = lambda name, kind, size, p0, p1, **k: dict(name=name, kind=kind, size=size, p0=p0, p1=p1, **k)
MEMBERS = [M("C1", "column", "W14X90", [0, 0, 0], [0, 0, 30], web="y"),
           M("K1", "brace", "HSS6X6X3/8", [20, 0, 0], [0, 0, 15]),          # up to the column at mid-height: no beam there
           M("K2", "brace", "HSS6X6X3/8", [0, 0, 15], [20, 0, 30]),
           M("K3", "brace", "HSS6X6X3/8", [0, 0, 0], [-20, 0, 15])]         # from the column base
JOINT = dict(beam=None, column="C1", t_in=0.375, lap_in=14, edge_in=1.5, weld_in=0.25)


class ColumnJoints(unittest.TestCase):
    def test_a_brace_on_a_column_above_its_base_stops_at_the_column_not_at_the_base_plate(self):
        plan = {"joints": [dict(JOINT, id="K001", wp=[0, 0, 15], braces=[{"member": "K1", "end": "b"}, {"member": "K2", "end": "a"}]),
                           dict(JOINT, id="K002", wp=[0, 0, 0], braces=[{"member": "K3", "end": "a"}])]}
        b = connections.Builder(plan, MEMBERS, DIMS)
        b.joints()
        self.assertLess(max(b.trim["K1"]["b"], b.trim["K2"]["a"], b.trim["K3"]["a"]), 3.0)       # was 15 ft for K1: the base plate 15 ft below
        shown = {m["name"]: m for m in connections.trimmed(MEMBERS, b.trim)}
        self.assertAlmostEqual(shown["K1"]["p1"][2], 15 - b.trim["K1"]["b"] * 0.6, 3)             # cut by its own trim, not by the 45% limit
        mid = [p for p in b.plates if p["name"].startswith("gusset K001")]
        self.assertEqual(sorted(p["name"] for p in mid), ["gusset K001 + down", "gusset K001 + up"])
        self.assertTrue(all(any("no beam at the work point" in f for f in p["flags"]) and p["weight_lb"] < 120 for p in mid))
        kinds = lambda j: sorted({w["kind"] for w in b.welds if w["name"].startswith(f"weld gusset {j}")})
        self.assertEqual((kinds("K001"), kinds("K002")), (["gusset to column"], ["gusset to column", "gusset to flange"]))


if __name__ == "__main__":
    unittest.main()
