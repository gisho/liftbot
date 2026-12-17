import json
import os
import subprocess
import sys
import tempfile
import unittest

BUILD = os.path.join(os.path.dirname(__file__), "..", "build.py")
STEP = "import json, sys\njson.dump({'rows': [1, 2]}, open(sys.argv[1] + '/data/out.json', 'w'))\nprint('wrote 2 rows')\n"
CRASH = "raise ValueError('no such level')\n"


class Build(unittest.TestCase):
    def set_dir(self, ready=True, steps=("step.py",)):
        sd = os.path.join(tempfile.mkdtemp(), "set")
        for d in ("skel", "data", "check", "verify"):
            os.makedirs(os.path.join(sd, d))
        for f in ["config.json", "data/p01.json", "skel/grids.json", "skel/columns.json"] + (["verify/p01_x0y0.json"] if ready else []):
            json.dump({}, open(os.path.join(sd, f), "w"))
        open(os.path.join(sd, "step.py"), "w").write(STEP)
        open(os.path.join(sd, "crash.py"), "w").write(CRASH)
        json.dump({"steps": [["{set}/" + s, "{set}"] for s in steps]}, open(os.path.join(sd, "regress.json"), "w"))
        return sd, lambda *a: subprocess.run([sys.executable, BUILD, sd, *a], capture_output=True, text=True)

    def test_runs_the_recipe_on_the_set_then_the_gate(self):
        sd, run = self.set_dir()
        r = run()
        self.assertEqual(json.load(open(os.path.join(sd, "data", "out.json"))), {"rows": [1, 2]})
        self.assertIn("wrote 2 rows", r.stdout)
        self.assertIn("ifc_check              skipped", r.stdout)                     # this recipe writes no IFC
        self.assertTrue(os.path.exists(os.path.join(sd, "check", "gate.json")))

    def test_a_missing_reading_stops_it_and_names_the_step_that_makes_it(self):
        sd, run = self.set_dir(ready=False)
        r = run()
        self.assertIn("missing verify/*.json: Regions", r.stderr)
        self.assertFalse(os.path.exists(os.path.join(sd, "data", "out.json")))

    def test_a_step_that_crashes_stops_the_build_and_says_where_to_resume(self):
        sd, run = self.set_dir(steps=("crash.py", "step.py"))
        r = run()
        self.assertIn("--from crash", r.stderr)
        self.assertFalse(os.path.exists(os.path.join(sd, "data", "out.json")))
        self.assertIn("no step named nope", run("--from", "nope").stderr)


if __name__ == "__main__":
    unittest.main()
