"""Reader gate: a region counts only when every frozen id (ledger L-ids and listed unlabeled U-ids) is answered
exactly once. Merges the region readers' structured results into <set>/verify/<region>.json and prints the gate.
Exits non-zero when any region fails, so a chained run stops.

usage: python3 tools/reader_gate.py <set_dir> <workflow_result.json>
  the result JSON holds {"first": [{"regions": [...]}, ...], "second": [...]} (later answers win per region)
"""
import collections
import json
import os
import sys


def main(sd, result_path):
    res = json.load(open(result_path))
    res = res.get("result", res)
    got = {}
    for batch in (res.get("first") or []) + (res.get("second") or []):
        for reg in (batch or {}).get("regions", []) or []:
            got[reg["region"].replace(".json", "")] = reg            # a retry replaces the first answer
    os.makedirs(os.path.join(sd, "verify"), exist_ok=True)
    fails, totals = [], collections.Counter()
    for f in sorted(os.listdir(os.path.join(sd, "data", "regions"))):
        name = f[:-5]
        reg = json.load(open(os.path.join(sd, "data", "regions", f)))
        want = [r["id"] for r in reg["ledger"]] + [u["id"] for u in reg["unlabeled"]]
        ans = got.get(name)
        if not ans:
            fails.append((name, "no answer"))
            continue
        ids = collections.Counter(a["id"] for a in ans["answers"])
        missing = [i for i in want if ids[i] == 0]
        twice = [i for i, n in ids.items() if n > 1]
        extra = [i for i in ids if i not in want]
        if missing or twice:
            fails.append((name, f"missing {missing[:6]}{'...' if len(missing) > 6 else ''}; twice {twice[:6]}"))
        for a in ans["answers"]:
            totals[a["verdict"]] += 1
        totals["added"] += len(ans["added"])
        totals["questions"] += len(ans["questions"])
        json.dump({**ans, "extra_ids": extra}, open(os.path.join(sd, "verify", f"{name}.json"), "w"), indent=0)
    print("verdicts:", dict(totals))
    print(f"regions passing: {len(os.listdir(os.path.join(sd, 'data', 'regions'))) - len(fails)} / "
          f"{len(os.listdir(os.path.join(sd, 'data', 'regions')))}")
    for name, why in fails:
        print("  FAIL", name, why)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main(*sys.argv[1:3])
