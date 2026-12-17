"""Replay a set's script steps on a work copy and list the set's files that the tools no longer reproduce.

A set's readings (skel/, verify/, misc/, the frozen ledgers) are fixed; every file after them is rebuilt by scripts. After a
tool change those files are stale until the scripts run again, and a change can move a number nobody expected to move.
This copies the set's inputs to a new folder (the set itself is never written), runs the steps there in order, and after
each step compares the files it wrote with the set's files.

Recipe: <set>/regress.json {"steps": [[script, arg, ...], ...]}; "{tools}" is this folder, "{set}" the work copy (a set's
own scripts are copied with it: "{set}/agents/x.py"; where they find tools/ and manuals/ by a relative path, give a work dir
at the set's depth, experiments/<run>/<set>). Without it: STEPS below. Not replayed: the once-only steps (stage,
misc_prelist), the reader workflows and the viewer (it writes the shared index). The IFC step is replayed through its
check/ifc.json (what it wrote, by class, and what has no body).
Each differing file carries a hint from dates: the step's script (or a module it imports) is newer than the set's file =
probably stale, run the step on the set; older = a step missing from the recipe, another input, or a hand edit. On a set
older than every tool the hint says stale for everything: look at what differs. Files no step wrote are listed (they are
not covered). A replay of a replay (regress.py <work_dir> <second work_dir>) must come back identical before any difference
is believed. The estimate's totals are compared through check/estimate.json (tools/estimate.py writes it).
usage: python3 tools/regress.py <set_dir> <new work_dir>      (the work dir must not exist; exit 1 when a file differs)
"""
import collections
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
STEPS = [["{tools}/" + t + ".py", "{set}"] for t in ("assemble", "column_webs", "assemble", "supports", "elevations", "end_tags", "joists", "conn_plan", "connections",
                                                       "conn_check", "callout_sweep", "misc_steel", "estimate", "walls", "load_path", "ifc_export")]
WATCH = ("data", "check", "verify")                                    # where steps write what is compared (out/*.xlsx is not: binary)


def state(root):
    out = {}
    for d in WATCH:
        for f in glob.glob(os.path.join(root, d, "*.json")) + glob.glob(os.path.join(root, d, "*.csv")):
            out[os.path.relpath(f, root)] = os.stat(f).st_mtime_ns
    return out


def digest(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()


def changed_at(script, seen=None):
    """Latest change (epoch s) of a script and the tools modules it imports: its last commit, or its file time when not committed as it stands."""
    seen = set() if seen is None else seen
    if script in seen or not os.path.exists(script):
        return 0
    seen.add(script)
    git = lambda *a: subprocess.run(["git", "-C", os.path.dirname(script), *a, "--", script], capture_output=True, text=True).stdout.strip()
    t = int(git("log", "-1", "--format=%ct") or 0) if not git("status", "--porcelain") else 0
    t = t or os.stat(script).st_mtime
    for name in re.findall(r"^\s*(?:import|from)\s+(\w+)", open(script).read(), re.M):
        beside = os.path.join(os.path.dirname(script), name + ".py")       # a set's own module shadows the tools one
        t = max(t, changed_at(beside if os.path.exists(beside) else os.path.join(TOOLS, name + ".py"), seen))
    return t


def walk(x, y, path=""):
    """Where two JSON values differ: [path: what], to the first list or scalar on each branch."""
    if x == y:
        return []
    if isinstance(x, dict) and isinstance(y, dict):
        return [d for k in sorted(x.keys() | y.keys(), key=str) for d in walk(x.get(k), y.get(k), f"{path}/{k}")]
    if isinstance(x, list) and isinstance(y, list):
        key = next((k for k in ("name", "id") if all(isinstance(r, dict) and k in r for r in x + y)), None)
        if key:
            X, Y = {r[key]: r for r in x}, {r[key]: r for r in y}
            return [f"{path}: {len(x)} -> {len(y)} rows, {sum(1 for k in X if k in Y and X[k] != Y[k])} changed, {len(Y.keys() - X.keys())} added, "
                    f"{len(X.keys() - Y.keys())} removed"]
        return [f"{path}: {len(x)} -> {len(y)} rows" + ("" if len(x) != len(y) else f", {sum(1 for a, b in zip(x, y) if a != b)} differ")]
    return [f"{path}: {json.dumps(x)[:60]} -> {json.dumps(y)[:60]}"]


def describe(a, b):
    """How two JSON files differ, in a line; None when only the writing differs."""
    try:
        d = walk(json.load(open(a)), json.load(open(b)))
    except ValueError:
        return "differs"
    return ("; ".join(d[:6]) + (f"; and {len(d) - 6} more places" if len(d) > 6 else "")) if d else None


def main(sd, work):
    sd, work = os.path.abspath(sd), os.path.abspath(work)
    if os.path.exists(work):
        sys.exit(f"{work} is an existing folder: give a new one (nothing is deleted here)")
    os.makedirs(work)
    for name in ["config.json", "regress.json"] + [os.path.relpath(f, sd) for f in glob.glob(os.path.join(sd, "*.py")) + glob.glob(os.path.join(sd, "agents", "*.py"))]:
        if os.path.exists(os.path.join(sd, name)):
            os.makedirs(os.path.dirname(os.path.join(work, name)), exist_ok=True)
            shutil.copy2(os.path.join(sd, name), os.path.join(work, name))
    for d in ("skel", "verify", "misc", "data", "check"):
        if os.path.isdir(os.path.join(sd, d)):
            shutil.copytree(os.path.join(sd, d), os.path.join(work, d), ignore=shutil.ignore_patterns("*.png"))
    for d in ("tiles", "png"):                                           # read-only pictures some checks open
        if os.path.isdir(os.path.join(sd, d)):
            os.symlink(os.path.join(sd, d), os.path.join(work, d))
    os.makedirs(os.path.join(work, "out"), exist_ok=True)
    recipe = os.path.join(sd, "regress.json")
    steps = json.load(open(recipe))["steps"] if os.path.exists(recipe) else STEPS
    report, differs, writer = [], 0, {}
    for step in steps:
        cmd = [a.replace("{tools}", TOOLS).replace("{set}", work) for a in step]
        before, t0 = state(work), time.time()
        run = subprocess.run([sys.executable] + cmd, capture_output=True, text=True, cwd=work)
        after = state(work)
        wrote = sorted(f for f, t in after.items() if before.get(f) != t)
        row = {"step": " ".join(os.path.basename(a) for a in cmd[:1]), "script": cmd[0], "exit": run.returncode, "seconds": round(time.time() - t0, 1),
               "wrote": wrote, "differs": [], "new": [], "last_line": (run.stdout.strip().splitlines() or [""])[-1][:400]}
        if run.returncode:
            row["error"] = (run.stderr.strip().splitlines() or [""])[-1][:300]
        row["crashed"] = bool(run.returncode and "Traceback" in run.stderr)     # exit 1 with no traceback is a check's own verdict
        row["deleted"] = sorted(f for f in before if f not in after)            # the old file would otherwise stand in, unjudged
        writer.update({f: row for f in wrote})                           # a file several steps rewrite is judged as its last writer left it
        report.append(row)
    for f, row in sorted(writer.items()):
        live = os.path.join(sd, f)
        if not os.path.exists(live):
            row["new"].append(f)
        elif digest(live) != digest(os.path.join(work, f)):
            how = describe(live, os.path.join(work, f)) if f.endswith(".json") else "differs"
            if how:
                stale = changed_at(row["script"]) > os.stat(live).st_mtime
                row["differs"].append({"file": f, "how": how, "hint": "the script is newer than the set's file: probably stale, run the step on the set" if stale
                                       else "the script is older than the set's file: a step missing from the recipe, another input, or a hand edit"})
    for row in report:
        differs += len(row["differs"])
        print(f"{row['step']:22} exit {row['exit']} {row['seconds']:6.1f} s  wrote {len(row['wrote']):3d}  differs {len(row['differs'])}  new {len(row['new'])}"
              + ("" if not row["exit"] else f"  ERROR {row['error']}" if row["error"] else f"  (its own verdict: {row['last_line'][:90]})"))
        for d in row["differs"]:
            print(f"    {d['file']}: {d['how']}\n      {d['hint']}")
        for f in row["deleted"]:
            print(f"    {f}: deleted by this step")
        del row["script"]
    idle = collections.Counter(re.sub(r"\d+", "N", f) for f in state(work) if f not in writer)
    print("not replayed (no step wrote them): " + ", ".join(f"{k} x{n}" if n > 1 else k for k, n in sorted(idle.items())))
    json.dump(report, open(os.path.join(work, "regress_report.json"), "w"), indent=1)
    crashed, deleted = [r["step"] for r in report if r["crashed"]], sum(len(r["deleted"]) for r in report)
    if crashed or deleted:
        print(f"NOT a clean replay: {len(crashed)} steps crashed {crashed}, {deleted} files deleted; what they would have written was not compared")
    print(f"{differs} files differ from {sd}" if differs else f"every replayed file is identical to {sd}" if not (crashed or deleted)
          else f"no written file differs from {sd}")
    sys.exit(1 if differs or crashed or deleted else 0)


if __name__ == "__main__":
    main(*sys.argv[1:3])
