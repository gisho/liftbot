import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import elevations
import supports

# Synthetic ridge along Y = 10: rises 0.1 ft/ft from Y = 0 (z 10) to the ridge (z 11), falls to Y = 20 (z 10).
RIDGE = [{"level": "R", "area_ft": {"X": [0, 30], "Y": [0, 10]}, "z": [10.0, 0.0, 0.1],
          "points": [[0, 0, 10.0, "spot"], [0, 10, 11.0, "ridge spot"]], "basis": "test south"},
         {"level": "R", "area_ft": {"X": [0, 30], "Y": [10, 20]}, "z": [12.0, 0.0, -0.1],
          "points": [[0, 10, 11.0, "ridge spot"], [0, 20, 10.0, "spot"]], "basis": "test north"}]


def mem(name, kind, level, p0, p1, flags=()):
    return {"name": name, "kind": kind, "size": "W", "level": level, "p0": list(p0), "p1": list(p1), "flags": list(flags)}


def frame():
    return [mem("cross", "beam", "R", (5, 2, 10.5), (5, 18, 10.5)),          # crosses the ridge: each end on its own plane
            mem("ridge", "beam", "R", (0, 10, 10.5), (30, 10, 10.5)),        # on the shared edge
            mem("out", "beam", "R", (5, 25, 10.5), (15, 25, 10.5)),          # inside no plane
            mem("other", "beam", "L2", (5, 2, 5.0), (15, 2, 5.0)),            # level without planes
            mem("tag", "beam", "R", (20, 5, 10.0), (25, 5, 10.0), ["T.O.S. offset -0.500 ft (printed tag)"]),
            mem("flat col", "column", None, (0, 20, 0), (0, 20, 10.5)),       # top at nominal under a plane at 10.0
            mem("on col", "column", None, (0, 0, 0), (0, 0, 10.0)),
            mem("thru col", "column", None, (5, 5, 0), (5, 5, 30.0))]


class Elevations(unittest.TestCase):
    def test_ridge_and_flags(self):
        M, planes = frame(), json.loads(json.dumps(RIDGE))
        ends, missed = elevations.apply(M, planes)
        by = {m["name"]: m for m in M}
        self.assertEqual((by["cross"]["p0"][2], by["cross"]["p1"][2]), (10.2, 10.2))
        self.assertEqual(by["cross"]["z_nominal"], [10.5, 10.5])
        self.assertEqual(len([f for f in by["cross"]["flags"] if f.startswith(elevations.FLAG)]), 2)
        self.assertEqual((by["ridge"]["p0"][2], by["ridge"]["p1"][2]), (11.0, 11.0))
        self.assertEqual(by["out"]["p0"][2], 10.5)
        self.assertEqual([(e["member"], e["end"]) for e in missed], [("out", "a"), ("out", "b")])
        self.assertNotIn("z_nominal", by["other"])
        self.assertEqual(by["other"]["flags"], [])
        self.assertEqual(sorted(len(v) for v in ends.values()), [1, 5])
        tops = elevations.tops_off_plane(M, planes)
        self.assertEqual([(c["member"], c["off_ft"]) for c in tops], [("flat col", 0.5)])

    def test_shared_edge_takes_the_midpoint_plane(self):
        step = [{"level": "R", "area_ft": {"X": [0, 10], "Y": [0, 10]}, "z": [5.0, 0, 0], "basis": "low"},
                {"level": "R", "area_ft": {"X": [10, 20], "Y": [0, 10]}, "z": [6.0, 0, 0], "basis": "high"}]
        M = [mem("lo", "beam", "R", (5, 5, 0), (10, 5, 0)), mem("hi", "beam", "R", (10, 5, 0), (15, 5, 0)),
             mem("edge", "beam", "R", (10, 0, 0), (10, 10, 0)),                           # lies on the edge: first listed
             mem("on hi", "column", None, (10, 2, 0), (10, 2, 6.0)), mem("between", "column", None, (10, 8, 0), (10, 8, 5.5))]
        elevations.apply(M, step)
        self.assertEqual([M[0]["p1"][2], M[1]["p0"][2], M[2]["p0"][2], M[2]["p1"][2]], [5.0, 6.0, 5.0, 5.0])
        self.assertEqual([(c["member"], c["off_ft"]) for c in elevations.tops_off_plane(M, step)], [("between", 0.5)])

    def test_drop_kept_ramp_column_and_brace_tops(self):
        ramp = [{"level": "R", "area_ft": {"X": [0, 30], "Y": [0, 100]}, "z": [20.0, 0.0, -0.1], "basis": "ramp"}]
        M = [mem("knee", "brace", "R", (5, 48, 6.0), (5, 50, 9.0), ["knee brace: 1:1"]),       # top end at the level, 3 ft drop
             mem("girder", "beam", "R", (0, 50, 10.0), (20, 50, 10.0)),
             mem("ramp col", "column", None, (0, 50, 0), (0, 50, 10.0)),                        # top left at nominal, plane 15
             mem("frame brace", "brace", None, (20, 40, 0), (20, 50, 10.0)),                    # work point: not listed
             dict(mem("eo brace", "brace", None, (25, 40, 0), (25, 45, 10.0)), collection="Elevation only",
                  src={"kind": "post"}),                                                        # sloped elevation-only post: listed
             mem("eo beam", "beam", None, (10, 30, 17.0), (20, 30, 17.0)),                      # elevation-only, on the plane
             mem("low col", "column", None, (25, 50, 0), (25, 50, 4.0))]                        # stops well below: not near
        elevations.apply(M, ramp)
        self.assertEqual((M[0]["p0"][2], M[0]["p1"][2]), (12.2, 15.0))        # plane 15.2 at Y 48, less the 3 ft drop
        self.assertEqual(M[0]["z_nominal"], [6.0, 9.0])
        self.assertEqual((M[1]["p0"][2], M[1]["p1"][2]), (15.0, 15.0))
        tops = elevations.tops_off_plane(M, [dict(ramp[0], name="R#0")])
        self.assertEqual([(t["member"], t["kind"], t["off_ft"]) for t in tops], [("ramp col", "column", -5.0), ("eo brace", "brace", -5.5)])

    def test_zero_end_notes(self):
        with tempfile.TemporaryDirectory() as sd:
            for d in ("data", "skel"):
                os.makedirs(os.path.join(sd, d))
            json.dump(frame(), open(os.path.join(sd, "data", "model_members.json"), "w"), indent=0)
            planes = [dict(RIDGE[0], level="Roof"), dict(RIDGE[0], area_ft={"X": [100, 130], "Y": [0, 10]})]
            json.dump({"levels": [], "planes": planes}, open(os.path.join(sd, "skel", "levels.json"), "w"))
            elevations.main(sd)
            rep = json.load(open(os.path.join(sd, "check", "elevations.json")))
            notes = [p["note"] for p in rep["planes"]]
            self.assertEqual(rep["tos_tags_overwritten"], [])                  # the tagged beam is inside no plane: its tag stands
            self.assertEqual(notes, ["level 'Roof' matches no member", "no R beam or brace end inside area_ft "
                                     "(X along the numbered grids, Y along the lettered)"])

    def test_idempotent(self):
        M = frame()
        elevations.apply(M, json.loads(json.dumps(RIDGE)))
        once = json.dumps(M)
        elevations.apply(M, json.loads(json.dumps(RIDGE)))
        self.assertEqual(json.dumps(M), once)
        elevations.apply(M, [])                                              # planes removed: back to nominal
        self.assertEqual(json.dumps(M), json.dumps(frame()))

    def test_set_folder_and_supports_on_nominal(self):
        with tempfile.TemporaryDirectory() as sd:
            for d in ("data", "skel"):
                os.makedirs(os.path.join(sd, d))
            path = os.path.join(sd, "data", "model_members.json")
            json.dump(frame(), open(path, "w"), indent=0)
            json.dump({"levels": []}, open(os.path.join(sd, "skel", "levels.json"), "w"))
            before = open(path, "rb").read()
            elevations.main(sd)
            self.assertEqual(open(path, "rb").read(), before)                # no planes: file untouched
            supports.HERE = sd
            supports.main()
            nominal = [open(os.path.join(sd, "data", f)).read() for f in ("supports.json", "hanging.json")]
            planes = [dict(pl, basis="printed T.O.S. spots") for pl in RIDGE]   # a basis naming T.O.S. is not a printed tag
            json.dump({"levels": [], "planes": planes}, open(os.path.join(sd, "skel", "levels.json"), "w"))
            elevations.main(sd)
            once = open(path, "rb").read()
            self.assertNotEqual(once, before)
            self.assertEqual(json.load(open(os.path.join(sd, "check", "elevations.json")))["tos_tags_overwritten"], ["tag"])
            elevations.main(sd)
            self.assertEqual(open(path, "rb").read(), once)
            supports.main()
            self.assertEqual([open(os.path.join(sd, "data", f)).read() for f in ("supports.json", "hanging.json")], nominal)

    def test_supports_meet_true_z_steel_at_the_plane(self):
        slope = [{"level": "R", "area_ft": {"X": [0, 40], "Y": [-10, 10]}, "z": [22.0, 0.25, 0.0], "basis": "22 at X 0, 32 at X 40"}]
        M = [mem("low end", "beam", "R", (0, 0, 25.0), (20, 0, 25.0)),                    # end a: plane 22.0, 3 ft below nominal
             mem("g", "beam", "R", (20, -5, 25.0), (20, 5, 25.0)),
             mem("hi", "beam", "R", (40, -5, 25.0), (40, 5, 25.0)),                       # plane 32.0, 7 ft above nominal
             mem("c #0", "column", None, (0, 0, 0), (0, 0, 22.0)),                        # cut at the plane, true z
             mem("c #1", "column", None, (0, 0, 22.0), (0, 0, 30.0)),                     # post above it
             mem("post", "column", None, (40, 0, 32.0), (40, 0, 40.0)),                   # transfer column on "hi" at true z
             mem("fb", "brace", None, (35, 2, 0.0), (40, 2, 32.0)),                       # frame brace top on "hi" at true z
             mem("nominal end", "beam", "R", (20, 8, 25.0), (30, 8, 25.0)),               # end a: plane 27.0, 2 ft above the column
             mem("nominal col", "column", None, (20, 8, 0), (20, 8, 25.0))]               # top left at nominal: found on the 2nd try
        with tempfile.TemporaryDirectory() as sd:
            for d in ("data", "skel"):
                os.makedirs(os.path.join(sd, d))
            json.dump(M, open(os.path.join(sd, "data", "model_members.json"), "w"), indent=0)
            json.dump({"levels": [], "planes": slope}, open(os.path.join(sd, "skel", "levels.json"), "w"))
            supports.HERE = sd
            supports.main()
            S = json.load(open(os.path.join(sd, "data", "supports.json")))
            self.assertEqual(S["low end"]["a"]["support"], "c #0")
            self.assertEqual(S["post"]["a"]["support"], "hi")
            self.assertEqual(S["fb"]["b"]["support"], "hi")
            self.assertEqual(S["nominal end"]["a"]["support"], "nominal col")
            first = open(os.path.join(sd, "data", "supports.json")).read()
            elevations.main(sd)
            supports.main()
            self.assertEqual(open(os.path.join(sd, "data", "supports.json")).read(), first)

    def test_support_search_does_not_depend_on_list_order(self):
        supports.PLANES.clear()
        supports.PLANES["R"] = [{"level": "R", "area_ft": {"X": [0, 40], "Y": [-10, 10]}, "z": [22.0, 0.25, 0.0]}]
        try:
            le = mem("low end", "beam", "R", (0, 0, 25.0), (20, 0, 25.0))                     # plane 22 at X 0
            c0, c1 = mem("c #0", "column", None, (0, 0, 0), (0, 0, 22.0)), mem("c #1", "column", None, (0, 0, 22.0), (0, 0, 30.0))
            s0, s1 = mem("s #0", "column", None, (0, 0, 0), (0, 0, 21.7)), mem("s #1", "column", None, (0, 0, 21.7), (0, 0, 30.0))
            for a, b in ((c0, c1), (c1, c0)):
                self.assertEqual(supports.find_support(le, le["p0"], [a, b], [le])[1]["name"], "c #0")   # cut at the plane
            for a, b in ((s0, s1), (s1, s0)):
                self.assertEqual(supports.find_support(le, le["p0"], [a, b], [le])[1]["name"], "s #1")   # z stands in s #1
            f0, f1 = mem("f #0", "column", None, (0, 0, 0), (0, 0, 21.98)), mem("f #1", "column", None, (0, 0, 21.98), (0, 0, 30.0))
            for a, b in ((f0, f1), (f1, f0)):                                                   # plane fit 0.02 above the cut
                self.assertEqual(supports.find_support(le, le["p0"], [a, b], [le])[1]["name"], "f #0")
            post, below = mem("post", "column", None, (0.26, 0, 22.0), (0.26, 0, 30.0)), mem("below", "column", None, (-0.34, 0, 0), (-0.34, 0, 22.0))
            for a, b in ((post, below), (below, post)):                                         # two stacks: the nearer wins
                self.assertEqual(supports.find_support(le, le["p0"], [a, b], [le])[1]["name"], "post")
            far = mem("far end", "beam", "R", (40, 0, 12.0), (30, 0, 12.0))                    # plane 32, 20 ft above nominal
            self.assertIsNone(supports.find_support(far, far["p0"], [mem("col 12", "column", None, (40, 0, 0), (40, 0, 12.0))], [far]))
            m = mem("roof end", "beam", "R", (20, 0, 25.0), (40, 0, 25.0))                     # plane 32 at X 40
            eo = mem("eo beam", "beam", None, (40, -5, 32.0), (40, 5, 32.0))
            l2 = mem("L2 girder", "beam", "L2", (40, -5, 25.0), (40, 5, 25.0))                  # meets only the nominal z
            for beams in ([m, eo, l2], [m, l2, eo]):
                self.assertEqual(supports.find_support(m, m["p1"], [], beams)[1]["name"], "eo beam")
            l2n = mem("L2 near", "beam", "L2", (40.1, -5, 25.0), (40.1, 5, 25.0))
            eof = mem("eo far", "beam", None, (40.3, -5, 32.0), (40.3, 5, 32.0))
            self.assertEqual(supports.find_support(m, m["p1"], [], [m, l2n, eof])[1]["name"], "eo far")
            l2b, rg = mem("L2 beam", "beam", "L2", (30, 0, 25.0), (40, 0, 25.0)), mem("R girder", "beam", "R", (40, -5, 25.0), (40, 5, 25.0))
            self.assertIsNone(supports.find_support(l2b, l2b["p1"], [], [l2b, rg]))         # the girder is truly 7 ft higher
        finally:
            supports.PLANES.clear()


if __name__ == "__main__":
    unittest.main()
