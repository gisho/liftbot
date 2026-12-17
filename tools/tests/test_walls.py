import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import load_path  # noqa: E402
import walls  # noqa: E402


class WallsThatCarrySteel(unittest.TestCase):
    def setUp(self):
        self.sd = tempfile.mkdtemp()
        for d in ("data", "skel"):
            os.makedirs(os.path.join(self.sd, d))
        # a sheet at 4 pt per ft: a wall drawn as two thin lines 1 ft apart for 100 ft at Y 50, a second pair at Y 20, and a heavy line
        seg = lambda w, x0, y0, x1, y1: [w, x0, y0, x1, y1]
        page = {"segments": [seg(0.24, 0, 198, 400, 198), seg(0.24, 0, 202, 400, 202), seg(0.24, 0, 318, 400, 318), seg(0.24, 0, 322, 400, 322),
                             seg(1.8, 0, 100, 400, 100), seg(1.8, 0, 104, 400, 104), seg(0.24, 0, 40, 30, 40), seg(0.24, 0, 44, 30, 44)]}
        files = {"config.json": {"walls": {"pages": [3]}}, "data/p03.json": page,
                 "skel/grids.json": {"sheets": [{"page": 3, "transform": {"X_ft": [0.25, 0, 0], "Y_ft": [0, -0.25, 100]}}]},
                 "data/joists.json": {"off_support": [{"id": "J1", "level": "ROOF", "end": [20.0, 50.2, 14.0]}, {"id": "J2", "level": "ROOF", "end": [60.0, 49.9, 15.0]},
                                                      {"id": "J3", "level": "ROOF", "end": [60.0, 70.0, 15.0]},
                                                      {"id": "J4", "level": "HIGH", "end": [80.0, 50.0, 95.0]}]},        # on the line, 96 ft up
                 "data/model_members.json": [{"name": "C1", "kind": "column", "p0": [0, 0, -1.5], "p1": [0, 0, 20]}], "data/supports.json": {}}
        for name, obj in files.items():
            with open(os.path.join(self.sd, name), "w") as f:
                json.dump(obj, f)
        walls.main(self.sd)
        self.out = json.load(open(os.path.join(self.sd, "data", "walls.json")))

    def test_only_the_pair_that_steel_bears_on_is_a_wall_and_only_where_it_carries(self):
        self.assertEqual(self.out["candidates"], 2)                                # the heavy pair and the short pair are not wall lines
        (w,) = self.out["walls"]
        self.assertEqual((w["axis"], w["at_ft"], w["thick_ft"], w["bears"]), ("X", 50.0, 1.0, {"joist ends": 2, "member ends": 0}))
        self.assertEqual((w["from_ft"], w["to_ft"], w["drawn_from_ft"], w["drawn_to_ft"], w["bottom_ft"], w["top_ft"]), (0.0, 100.0, 15.0, 65.0, -1.5, 15.0))
        (mesh,) = json.load(open(os.path.join(self.sd, "data", "wall_meshes.json")))
        xs, zs = mesh["verts"][0::3], mesh["verts"][2::3]
        self.assertAlmostEqual(max(xs) - min(xs), 50 * 0.3048)
        self.assertAlmostEqual(max(zs) - min(zs), 16.5 * 0.3048)
        self.assertEqual(mesh["layer"], "foundations")
        self.assertEqual([(h["ends"], h["heights_ft"]) for h in self.out["above_reach"]], [(1, [95.0])])      # listed: the plan does not show the wall that high

    def test_the_load_path_takes_an_end_on_such_a_wall_as_held_there(self):
        joist = lambda i, y: {"id": i, "kind": "joist", "designation": "24K5", "level": "ROOF", "p0": [20.0, y, 14.0], "p1": [20.0, y - 30, 14.0], "depth_in": 24}
        col = {"name": "C1", "kind": "column", "size": "W10X49", "p0": [20, 20, 0], "p1": [20, 20, 14], "flags": ["base at 0 ft"]}
        beam = {"name": "B1", "kind": "beam", "size": "W16X26", "level": "ROOF", "p0": [10, 20, 14], "p1": [30, 20, 14], "flags": [], "src": {}}
        recs = {"B1": {"a": {"support": None, "kind": "free"}, "b": {"support": None, "kind": "free"}}}
        status, accepted, _ = load_path.solve([col, beam], recs, [joist("J1", 50.0)], walls=self.out)
        self.assertEqual(accepted.get(load_path.WALL), 1)
        status, accepted, _ = load_path.solve([col, beam], recs, [joist("J1", 50.0)])
        self.assertNotIn(load_path.WALL, accepted)


if __name__ == "__main__":
    unittest.main()
