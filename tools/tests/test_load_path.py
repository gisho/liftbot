import json
import os
import subprocess
import sys
import tempfile
import unittest

TOOLS = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, TOOLS)
import load_path

Z = 12.0
M = lambda name, kind, p0, p1, note="", level="L2", size="W16X26": dict(name=name, kind=kind, size=size, p0=p0, p1=p1, level=None if kind == "column" else level,
                                                                     flags=["base at -1 ft"] if kind == "column" else [], src={"note": note})
GRID = (0, 20, 40)


def frame(skip=()):
    """Two bays by two: nine columns, girders along X on each line, three beams along Y in each bay."""
    out = [M(f"C{x}/{y}", "column", [x, y, -1], [x, y, Z]) for x in GRID for y in GRID]
    out += [M(f"G{x}/{y}", "beam", [x, y, Z], [x + 20, y, Z]) for x in GRID[:2] for y in GRID]
    out += [M(f"B{x}/{y}", "beam", [x, y, Z], [x, y + 20, Z]) for x in (0, 10, 20, 30, 40) for y in GRID[:2]]
    return [m for m in out if m["name"] not in skip]


def solve(members, joists=(), misc=()):
    sd = tempfile.mkdtemp()
    os.makedirs(os.path.join(sd, "data"))
    json.dump(members, open(os.path.join(sd, "data", "model_members.json"), "w"))
    subprocess.run([sys.executable, os.path.join(TOOLS, "supports.py"), sd], check=True, capture_output=True)
    status, accepted, _ = load_path.solve(members, json.load(open(os.path.join(sd, "data", "supports.json"))), joists, misc)
    return {n: st[0] + (": " + st[1] if st[1] else "") for n, st in status.items()}, dict(accepted)


class LoadPath(unittest.TestCase):
    def test_a_whole_frame_is_held_and_a_missing_column_or_girder_is_not_papered_over(self):
        st, accepted = solve(frame())
        self.assertEqual((set(st.values()), accepted), ({"held"}, {}))
        st, accepted = solve(frame(skip=("C20/20",)))                 # the centre column: its four girders meet on nothing
        loose = {n for n, v in st.items() if v != "held"}
        self.assertTrue({"G0/20", "G20/20", "B20/0", "B20/20"} <= loose and "G0/0" not in loose and accepted == {})
        self.assertEqual(st["G0/20"], "first cause: members that only hold each other")
        self.assertNotEqual(st["B10/0"], "held")                     # a beam on one of them goes with it
        st, _ = solve(frame(skip=("G0/20",)))                         # a girder: the beams either side now only meet end to end
        self.assertEqual((st["B10/0"], st["B10/20"], st["B30/0"]), ("first cause: members that only hold each other",) * 2 + ("held",))

    def test_an_end_on_nothing_its_dependents_and_what_is_accepted_in_its_place(self):
        tip = M("T", "beam", [40, 10, Z], [50, 10, Z])                # off the east girder line into the open
        on_tip = M("U", "beam", [45, 10, Z], [45, 20, Z])
        st, _ = solve(frame() + [tip, on_tip])
        self.assertEqual((st["T"], st["U"]), ("first cause: beam end on nothing", "first cause: beam end on nothing"))
        post = M("P", "column", [45, 10, Z], [45, 10, Z + 8])
        post["flags"] = ["base at 12 ft"]
        st, _ = solve(frame() + [tip, post, M("V", "beam", [45, 10, Z + 8], [40, 10, Z + 8], level="L3")])
        self.assertEqual(st["P"], "dependent: T")                    # a post on a beam that is not held
        for note, why in (("cantilever tip, moment connection at the girder", "cantilever marked by the reader"), ("east end bears on the precast wall", "bears outside the model: a word in the reader's note")):
            st, accepted = solve(frame() + [dict(tip, src={"note": note})])
            self.assertEqual((st["T"], accepted.get(why), accepted.get("members held with no end on a held member")), ("held", 1, None))
        strut = M("K", "brace", [40, 10, 2], [50, 10, Z], level=None, size="HSS4X4X1/4")       # from the column line up to the tip: no column at (40, 10)
        st, _ = solve(frame() + [tip, strut])
        self.assertNotEqual(st["T"], "held")                         # a strut that stands on nothing props nothing
        st, _ = solve(frame() + [M("T2", "beam", [40, 20, Z], [50, 20, Z]), M("K2", "brace", [40, 20, 2], [50, 20, Z], level=None, size="HSS4X4X1/4")])
        self.assertEqual((st["T2"], st["K2"]), ("held", "held"))      # beam, strut and column: a triangle

    def test_beams_that_only_hold_each_other_and_the_readers_mark(self):
        ring = [M("A", "beam", [40, 0, Z], [50, 0, Z]), M("B", "beam", [50, 0, Z], [50, 20, Z]), M("C", "beam", [40, 20, Z], [50, 20, Z])]
        joist = {"id": "j", "kind": "joist", "level": "L2", "depth_in": 18.0, "p0": [40, 10, Z], "p1": [50, 10, Z]}
        st, _ = solve(frame() + ring, [joist])
        self.assertEqual({st[n] for n in "ABC"}, {"first cause: members that only hold each other"})
        self.assertIn(st["joist j"], {"dependent: " + n for n in "ABC"})                              # it hangs from the ring, it is not part of it
        st, accepted = solve(frame() + [dict(m, src={"note": "cantilever from the column"}) if m["name"] in "AC" else m for m in ring])
        self.assertEqual(({st[n] for n in "ABC"}, accepted), ({"held"}, {"cantilever marked by the reader": 2}))

    def test_joists_need_a_held_member_or_a_bearing_at_each_end(self):
        J = lambda i, x, y0, y1: {"id": i, "kind": "joist", "level": "L2", "depth_in": 18.0, "p0": [x, y0, Z], "p1": [x, y1, Z]}
        tip = M("T", "beam", [40, 30, Z], [60, 30, Z])
        joists = [J("a", 5, 0, 20), J("b", 45, 30, 40), J("c", 55, 30, 52), J("d", 5, 40, 50), J("e", 15, 40, 50), {"id": "f", "kind": "joist", "level": "L2"}]
        misc = [{"name": "angle", "category": "edge_angle", "part": "continuous joist bearing angle on the wall embeds", "p0": [0, 50, Z], "p1": [10, 50, Z]},
                {"name": "stop", "category": "bent_plate", "part": "slab edge bent plate", "p0": [10, 50, Z], "p1": [20, 50, Z]}]
        st, accepted = solve(frame() + [tip], joists, misc)
        self.assertEqual([st["joist " + i] for i in "abcde"], ["held", "first cause: joist end on nothing", "first cause: joist end on nothing", "held",
                                                               "first cause: joist end on nothing"])      # b: its other end is on the unheld tip
        self.assertEqual((accepted, "joist f" in st), ({"on miscellaneous steel": 1}, False))

    def test_the_step_fails_until_every_class_is_explained_at_its_count(self):
        sd = tempfile.mkdtemp()
        for d in ("data", "check"):
            os.makedirs(os.path.join(sd, d))
        json.dump(frame() + [M("T", "beam", [40, 10, Z], [50, 10, Z])], open(os.path.join(sd, "data", "model_members.json"), "w"))
        subprocess.run([sys.executable, os.path.join(TOOLS, "supports.py"), sd], check=True, capture_output=True)
        run = lambda: subprocess.run([sys.executable, os.path.join(TOOLS, "load_path.py"), sd], capture_output=True, text=True)
        r = run()
        out = json.load(open(os.path.join(sd, "check", "load_path.json")))
        self.assertEqual((r.returncode, out["held"], out["members"], [(c["name"], c["why"]) for c in out["first_causes"]]), (1, len(frame()), len(frame()) + 1, [("T", "beam end on nothing")]))
        self.assertIn("not explained      1  load path: beam end on nothing", r.stdout)
        json.dump({"load path: beam end on nothing": {"count": 1, "why": "a stub to a wall the set does not draw", "looked_at": "the plan"}}, open(os.path.join(sd, "check", "explained.json"), "w"))
        self.assertEqual(run().returncode, 0)


if __name__ == "__main__":
    unittest.main()
