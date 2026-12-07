"""Check the region readers' geometry before assembly: the gate only counted ids, while reader ends_pt now carry the
geometry of every fix and added member. Per page: cover of each fix / added line by drawn member strokes (low cover is
listed for a second look), fixes whose size differs from the printed ledger size, keeps without ledger geometry, and
keeps whose ends carry the 4.5 pt extraction pad ("end support not found").
usage: python3 tools/check_reads.py <set_dir>   (writes verify/_read_check.json)
"""
import collections
import csv
import glob
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger  # noqa: E402

HERE = None                                          # the set folder, from the command line
CELL = 60.0


def bucket(segs):
    grid = collections.defaultdict(list)
    for s in segs:
        for i in range(int(min(s[1], s[3]) // CELL), int(max(s[1], s[3]) // CELL) + 1):
            for j in range(int(min(s[2], s[4]) // CELL), int(max(s[2], s[4]) // CELL) + 1):
                grid[(i, j)].append(s)
    return grid


def cover(grid, ax, ay, bx, by, tol=2.5):
    """Fraction of a-b covered by strokes lying on it (within tol pt), any direction."""
    L = math.hypot(bx - ax, by - ay)
    if L < 1:
        return None
    ux, uy = (bx - ax) / L, (by - ay) / L
    seen, spans = set(), []
    n = int(L // (CELL / 2)) + 1
    for k in range(n + 1):
        x, y = ax + ux * L * k / n, ay + uy * L * k / n
        for s in grid.get((int(x // CELL), int(y // CELL)), []):
            if id(s) in seen:
                continue
            seen.add(id(s))
            _, x0, y0, x1, y1 = s
            if abs((x0 - ax) * uy - (y0 - ay) * ux) > tol or abs((x1 - ax) * uy - (y1 - ay) * ux) > tol:
                continue
            t0, t1 = sorted(((x0 - ax) * ux + (y0 - ay) * uy, (x1 - ax) * ux + (y1 - ay) * uy))
            lo, hi = max(t0, 0.0), min(t1, L)
            if hi > lo:
                spans.append((lo, hi))
    spans.sort()
    tot, cur = 0.0, None
    for lo, hi in spans:
        if cur and lo <= cur[1]:
            cur = (cur[0], max(cur[1], hi))
        else:
            tot += (cur[1] - cur[0]) if cur else 0.0
            cur = (lo, hi)
    tot += (cur[1] - cur[0]) if cur else 0.0
    return round(tot / L, 2)


def main():
    conf = json.load(open(os.path.join(HERE, "config.json")))
    out, summary = {}, {}
    for p in sorted(conf["plans"], key=int):
        p = int(p)
        mws = ledger.widths(conf["plans"][str(p)]["member_w"])
        segs = json.load(open(os.path.join(HERE, "data", f"p{p:02d}.json")))["segments"]
        member = bucket([s for s in segs if any(abs(s[0] - mw) <= 0.05 for mw in mws)])
        anyline = bucket([s for s in segs if s[0] >= 0.2])
        rows = {r["id"]: r for r in csv.DictReader(open(os.path.join(HERE, "data", f"frozen_p{p:02d}.csv")))}
        low, size_diff, no_geo, padded, n = [], [], [], [], collections.Counter()
        for f in sorted(glob.glob(os.path.join(HERE, "verify", f"p{p:02d}_*.json"))):
            v = json.load(open(f))
            items = [("fix", a["id"], a.get("size"), a.get("ends_pt")) for a in v["answers"] if a["verdict"] == "fix"]
            items += [("added", f"{v['region']}+{k}", a.get("size"), a.get("ends_pt")) for k, a in enumerate(v["added"])]
            for kind, i, size, e in items:
                n[kind] += 1
                if not e or len(e) != 4:
                    low.append({"id": i, "kind": kind, "size": size, "why": "no ends_pt"})
                    continue
                c = cover(member, *e)
                if c is None:
                    n["point"] += 1
                    continue
                if c < 0.6:
                    low.append({"id": i, "kind": kind, "size": size, "ends_pt": e, "cover_member": c, "cover_any": cover(anyline, *e)})
            for a in v["answers"]:
                r = rows.get(a["id"])
                if not r:
                    continue
                if a["verdict"] == "fix" and a.get("size") and a["size"].upper() != r["size"].upper():
                    size_diff.append({"id": a["id"], "ledger": r["size"], "reader": a["size"], "why": a.get("reason", "")[:160]})
                if a["verdict"] == "keep":
                    if not r["ends"]:
                        no_geo.append(a["id"])
                    elif "end support not found" in r["flag"]:
                        padded.append(a["id"])
        out[p] = {"low_cover": low, "size_diff": size_diff, "keep_no_geometry": no_geo, "keep_padded_ends": padded}
        bins = collections.Counter("none" if x.get("cover_any") is None else "<0.3" if x["cover_any"] < 0.3 else "0.3-0.6" if x["cover_any"] < 0.6 else ">=0.6"
                                   for x in low if "cover_member" in x)
        summary[p] = {**n, "low_cover_member": len(low), "low_by_cover_any": dict(bins), "size_diff": len(size_diff),
                      "keep_no_geometry": len(no_geo), "keep_padded_ends": len(padded)}
        print(f"p{p:02d}", summary[p], flush=True)
    json.dump({"summary": summary, "pages": out}, open(os.path.join(HERE, "verify", "_read_check.json"), "w"), indent=1)


if __name__ == "__main__":
    g = bucket([[1.8, 0, 0, 100, 0], [1.8, 150, 0, 200, 0], [1.8, 0, 10, 200, 10]])
    assert cover(g, 0, 0, 200, 0) == 0.75 and cover(g, 0, 5, 200, 5) == 0.0, cover(g, 0, 0, 200, 0)
    HERE = os.path.abspath(sys.argv[1])
    main()
