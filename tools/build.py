"""Build a set's deliverables from its frozen readings with one command: every script step in order, on the set itself.

The steps are the set's recipe (regress.json "steps", else tools/regress.py STEPS): the list the replay runs on a copy.
The recipe ends with the IFC (tools/ifc_export.py); after it this runs tools/ifc_check.py (the file read back against the
data) and tools/gate.py. Until now the steps were chained by hand after every change, and two sets never got an IFC.
Before anything runs, the readings the steps need are checked; a missing one stops the build and names the step that
makes it (a reader workflow is launched by the agent, not from here). A step that ends with a Python error stops the
build; a step that exits 1 as its verdict (open check groups) does not.
Not run here: Prep, Ledger and Freeze (once, before the readers: tools/new_set.py and the README), Misc list (once), the
estimate's recalculation, and the viewer model (versioned: tools/steel_viewer.py <set> vNN).
The IFC a build replaces is kept beside it as model_before_<date>.ifc when the new file differs.
usage: python3 tools/build.py <set_dir> [--from <step name, e.g. conn_plan>]
"""
import datetime
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import regress  # noqa: E402

NEEDS = [("config.json", "tools/new_set.py <pdf> <name>"), ("data/p*.json", "Prep: tools/pdf_prep.py <pdf> <set>"),
         ("skel/grids.json", "Skeleton: workflow steel-skeleton-read {dir}"), ("skel/columns.json", "Skeleton: workflow steel-skeleton-read {dir}"),
         ("verify/*.json", "Regions: workflow steel-region-readers, then tools/reader_gate.py <set> <result.json>")]


def digest(path):
    """Content of an IFC file without its header lines (they carry the time of writing)."""
    return hashlib.md5(b"".join(l for l in open(path, "rb") if not l.startswith((b"FILE_NAME", b"FILE_DESCRIPTION")))).hexdigest()


def steps_of(sd):
    recipe = os.path.join(sd, "regress.json")
    steps = json.load(open(recipe))["steps"] if os.path.exists(recipe) else regress.STEPS
    return [[a.replace("{tools}", TOOLS).replace("{set}", sd) for a in step] for step in steps]


def main(sd, start=None):
    sd = os.path.abspath(sd)
    missing = [(need, how) for need, how in NEEDS if not glob.glob(os.path.join(sd, need))]
    if missing:
        sys.exit(f"{os.path.basename(sd)}: not ready to build\n" + "\n".join(f"  missing {need}: {how}" for need, how in missing))
    steps = steps_of(sd)
    names = [os.path.splitext(os.path.basename(s[0]))[0] for s in steps]
    if start and start not in names:
        sys.exit(f"no step named {start}: {names}")
    ifc = os.path.join(sd, "out", "model.ifc")
    held = None
    if os.path.exists(ifc):                                  # the delivered file: kept when the build changes it
        held = os.path.join(sd, "out", ".model_before_build.ifc")
        shutil.copy2(ifc, held)
    for name, cmd in list(zip(names, steps))[names.index(start) if start else 0:] + \
            [("ifc_check", [os.path.join(TOOLS, "ifc_check.py"), sd]), ("gate", [os.path.join(TOOLS, "gate.py"), sd])]:
        if name == "ifc_check" and "ifc_export" not in names:
            print("ifc_check              skipped: the recipe has no ifc_export step")
            continue
        t0 = time.time()
        run = subprocess.run([sys.executable] + cmd, capture_output=True, text=True, cwd=sd)
        last = (run.stdout.strip().splitlines() or [""])[0 if name in ("ifc_check", "gate", "load_path") else -1]
        crashed = run.returncode and "Traceback" in run.stderr
        print(f"{name:22} exit {run.returncode} {time.time() - t0:6.1f} s  " + ((run.stderr.strip().splitlines() or [""])[-1][:200] if crashed else last[:230]))
        if crashed:
            sys.exit(f"stopped at {name}: fix it, then python3 tools/build.py {sd} --from {name}")
    if held:
        if os.path.exists(ifc) and digest(ifc) != digest(held):
            kept = os.path.join(sd, "out", f"model_before_{datetime.date.today():%Y%m%d}.ifc")
            if not os.path.exists(kept):
                os.replace(held, kept)
                held = None
                print(f"the IFC changed: the previous file is kept as {os.path.basename(kept)}")
        if held:
            os.remove(held)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    main(args[0], sys.argv[sys.argv.index("--from") + 1] if "--from" in sys.argv else None)
