import json
import os
import subprocess
import sys
import tempfile
import unittest

TOOLS = os.path.join(os.path.dirname(__file__), "..")
STEP = "import json, sys\nv = json.load(open(sys.argv[1] + '/skel/a.json'))['v']\njson.dump({'rows': [{'name': 'm1', 'v': v * %d}]}, open(sys.argv[1] + '/data/out.json', 'w'))\n"


class Replay(unittest.TestCase):
    def run_on(self, factor):
        """A set whose data/out.json was written with factor 2, replayed by a step that uses `factor`."""
        root = tempfile.mkdtemp()
        sd = os.path.join(root, "set")
        for d in ("skel", "data", "check"):
            os.makedirs(os.path.join(sd, d))
        json.dump({"v": 3}, open(os.path.join(sd, "skel", "a.json"), "w"))
        json.dump({"rows": [{"name": "m1", "v": 6}]}, open(os.path.join(sd, "data", "out.json"), "w"))
        json.dump({"kept": 1}, open(os.path.join(sd, "data", "by_hand.json"), "w"))
        open(os.path.join(sd, "step.py"), "w").write(STEP % factor)
        json.dump({"steps": [["{set}/step.py", "{set}"]]}, open(os.path.join(sd, "regress.json"), "w"))
        before = open(os.path.join(sd, "data", "out.json")).read()
        run = subprocess.run([sys.executable, os.path.join(TOOLS, "regress.py"), sd, os.path.join(root, "work")], capture_output=True, text=True)
        self.assertEqual(open(os.path.join(sd, "data", "out.json")).read(), before)               # the set is never written
        return run, json.load(open(os.path.join(root, "work", "regress_report.json")))

    def test_a_set_its_steps_reproduce_passes_and_one_they_do_not_is_named(self):
        run, report = self.run_on(2)
        self.assertEqual((run.returncode, report[0]["differs"], report[0]["wrote"]), (0, [], ["data/out.json"]))
        self.assertIn("not replayed (no step wrote them): data/by_hand.json", run.stdout)
        run, report = self.run_on(5)
        self.assertEqual(run.returncode, 1)
        self.assertEqual((report[0]["differs"][0]["file"], report[0]["differs"][0]["how"]), ("data/out.json", "/rows: 1 -> 1 rows, 1 changed, 0 added, 0 removed"))
        self.assertIn("an existing folder", subprocess.run([sys.executable, os.path.join(TOOLS, "regress.py"), TOOLS, TOOLS], capture_output=True, text=True).stderr)


if __name__ == "__main__":
    unittest.main()
