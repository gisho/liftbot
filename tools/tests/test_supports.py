import json
import os
import subprocess
import sys
import tempfile
import unittest

TOOLS = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, TOOLS)
import conn_plan

M = lambda name, kind, p0, p1, flags=(), size="W10X49", level=None: dict(name=name, kind=kind, size=size, p0=p0, p1=p1, flags=list(flags), level=level)
MEMBERS = [M("C1", "column", [0, 0, -1], [0, 0, 20], ["base at -1 ft"]), M("C2", "column", [30, 0, -1], [30, 0, 20], ["base at -1 ft"]),
           M("C3", "column", [0, 8, -1], [0, 8, 20], ["base at -1 ft"]),
           M("G", "beam", [0, 0, -1], [0, 8, -1], level="L1"),                               # a grade beam that ends at C1's base
           M("B1", "beam", [0, 0, 20], [30, 0, 20], level="L2"), M("B2", "beam", [0, 8, 20], [0, 0, 20], level="L2"),
           *[M(f"F{i}", "beam", [0, 8, 20], [0, 0, 20], level="L2") for i in range(9)],          # the framing: one grade beam in twelve
           M("B3", "beam", [20, 0, 20], [20, 6, 20], level="L2"), M("B4", "beam", [20, 6, 20], [30, 6, 20], level="L2"),
           M("C4", "column", [30, 6, -1], [30, 6, 20], ["base at -1 ft"]),
           M("P4", "column", [20, 6, 20], [20, 6, 30], ["base at 20 ft"], "HSS4X4X1/4"),     # on the corner where B3 and B4 end
           M("P5", "column", [50, 0, 20], [50, 0, 24], [], "HSS4X4X1/4"), M("R1", "beam", [50, 0, 20.6], [58, 0, 20.6], level="L2"),   # a rail into a post above its foot
           M("P1", "column", [15, 0, 20], [15, 0, 30], ["base at 20 ft"], "HSS4X4X1/4"),     # a post on the beam
           M("P2", "column", [15, 1.5, 18.6], [15, 1.5, 24], ["base at 18.6 ft"], "HSS4X4X1/4"),   # fixed beside the beam: the set gives it no base
           M("P3", "column", [40, 5, 19], [40, 5, 30], ["base at 19 ft"]),                   # on a stem wall up at the framing: a base plate is printed
           M("J1", "column", [60, 0, 0], [60, 0, 10], ["base at 0 ft (inferred slab)"], "W8X18")]   # a jamb at grade: the reading gives it no base
READING = {"columns": [{"X_ft": 0, "Y_ft": 0, "base_plate": {"mark": "BP1", "size_printed": 'PL 1" x 12" x 12"'}, "anchor_rods": '(4) 1" dia.'},
                       {"X_ft": 0, "Y_ft": 0, "kind": "post on roof framing", "base_plate": None, "anchor_rods": None},   # a roof post read at C1's plan point: C1 keeps its base
                       {"X_ft": 30, "Y_ft": 0, "base_plate": {"mark": "BP1", "size_printed": 'PL 1" x 12" x 12"'}},
                       {"X_ft": 0, "Y_ft": 8, "base_plate": {"mark": "BP1", "size_printed": 'PL 1" x 12" x 12"'}},
                       {"X_ft": 15, "Y_ft": 0, "base_plate": {"mark": None, "size_printed": 'PL 1/2" x 8" x 8"'}, "anchor_rods": None},
                       {"X_ft": 15, "Y_ft": 1.5, "base_plate": None, "anchor_rods": None},
                       {"X_ft": 40, "Y_ft": 5, "base_plate": {"mark": "BP2", "size_printed": 'PL 3/4" x 10" x 10"'}},
                       {"X_ft": 60, "Y_ft": 0, "base_plate": None, "anchor_rods": None}]}


class WhereAStackStarts(unittest.TestCase):
    def setUp(self):
        self.sd = tempfile.mkdtemp()
        for d in ("data", "skel"):
            os.makedirs(os.path.join(self.sd, d))
        self.W = lambda name, obj: json.dump(obj, open(os.path.join(self.sd, name), "w"))
        self.J = lambda name: json.load(open(os.path.join(self.sd, name)))
        self.W("data/model_members.json", MEMBERS)
        self.W("skel/columns.json", READING)
        subprocess.run([sys.executable, os.path.join(TOOLS, "supports.py"), self.sd], check=True, capture_output=True)

    def test_on_a_base_on_steel_or_on_neither(self):
        S = self.J("data/supports.json")
        self.assertEqual({k: S[k]["a"] for k in ("P1", "P2")}, {"P1": {"support": "B1", "kind": "member"}, "P2": {"support": None, "kind": "free"}})
        self.assertEqual((S["P4"]["a"]["kind"], S["P4"]["a"]["support"] in ("B3", "B4")), ("member", True))   # up in the framing a member end holds a post
        self.assertEqual(S["P5"]["a"], {"support": None, "kind": "free"})                          # the rail hangs on the post, not the post on the rail
        self.assertTrue(all("a" not in S.get(k, {}) for k in ("C1", "C2", "C3", "C4", "P3")))      # on a base: C1 although a beam ends at its foot; C4 by its own flag
        self.assertEqual(S["J1"]["a"], {"support": None, "kind": "free"})                          # low, nothing under it, no base in the reading: listed
        self.assertEqual(sorted((h["name"], h["state"]) for h in self.J("data/hanging.json") if h["kind"] == "column"),
                         [("J1", "unreached"), ("P2", "unreached"), ("P5", "unreached")])

    @unittest.skipUnless(os.path.exists(os.path.join(conn_plan.DB, "Connections_Defaults.csv")), "the connection database is not in this checkout")
    def test_rods_only_on_a_base_and_nothing_on_neither(self):
        self.W("config.json", {"connections": {}})
        conn_plan.main(self.sd)
        plates = {b["column"]: b for b in self.J("data/conn_plan.json")["base_plates"]}
        self.assertEqual(sorted(plates), ["C1", "C2", "C3", "C4", "P1", "P3", "P4"])
        self.assertEqual((plates["C1"]["anchors"]["n"], plates["P3"]["anchors"]["n"], plates["P1"]["anchors"], plates["P1"]["t_in"]), (4, 4, None, 0.5))
        self.assertIn("bearing plate on B1: no anchor rods", plates["P1"]["flags"][0])
        self.assertEqual(self.J("data/conn_reasons.json")["counts"].get("column start on neither a base nor a member: nothing placed"), 3)   # P2, P5 and J1


if __name__ == "__main__":
    unittest.main()
