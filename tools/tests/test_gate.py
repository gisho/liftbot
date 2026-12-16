import json
import os
import subprocess
import sys
import tempfile
import unittest

GATE = os.path.join(os.path.dirname(__file__), "..", "gate.py")
PLATE = lambda n, lb, *flags: {"name": f"gusset K{n:03d}", "kind": "gussets", "weight_lb": lb, "flags": list(flags)}


class Gate(unittest.TestCase):
    def test_open_until_explained_and_reopened_when_the_count_changes(self):
        sd = tempfile.mkdtemp()
        for d in ("data", "check"):
            os.makedirs(os.path.join(sd, d))
        W = lambda name, obj: json.dump(obj, open(os.path.join(sd, name), "w"))
        plates = [PLATE(i, 30.0) for i in range(11)] + [PLATE(11, 350.0, "brace end 15.0 ft from the work point (shallow brace): gusset size uncertain")]
        W("data/connections.json", {"plates": plates, "frame_brace_ends_without_joint": []})
        W("check/conn_check.json", {"brace ends cut back to the trim limit": 1, "anchor rods outside the base plate": 0, "cut brace examples": ["K1 b"]})
        W("check/estimate.json", {"total_t": 100.0, "unsized": 0, "sized_not_weighed": 0})
        run = lambda: subprocess.run([sys.executable, GATE, sd], capture_output=True, text=True)
        r = run()
        got = json.load(open(os.path.join(sd, "check", "gate.json")))
        self.assertEqual({k: (v["count"], v["status"]) for k, v in got["groups"].items()},
                         {"pieces: brace ends cut back to the trim limit": (1, "open"), "plate flag: brace end N ft from the work point": (1, "open"),
                          "plates over 4 times the typical gussets": (1, "open")})             # zero counts are not groups
        self.assertEqual((r.returncode, got["totals"]["estimate"]["total_t"]), (1, 100.0))
        W("check/explained.json", {k: {"count": 1, "why": "the one joint on a column above its base", "looked_at": "joint K011"} for k in got["groups"]})
        self.assertEqual(run().returncode, 0)
        plates.append(PLATE(12, 400.0))
        W("data/connections.json", {"plates": plates, "frame_brace_ends_without_joint": []})
        r = run()
        self.assertEqual(r.returncode, 1)
        self.assertIn("reopened      2  plates over 4 times the typical gussets", r.stdout)


if __name__ == "__main__":
    unittest.main()
