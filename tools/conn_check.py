"""Checks on placed connection pieces (data/conn_meshes.json, data/connections.json from tools/connections.py):
containment (each tab bolt inside its tab, each splice bolt inside a flange plate, each anchor rod under its base plate,
no weld longer than the plate edge it runs on, no brace cut back to the display trim limit) and overlaps between plates of different parents, counted by kind pair
(bounding boxes, ignoring touches under 0.1 in; bolts and welds touch plates by design and are left out).
usage: python3 tools/conn_check.py <set_dir>
"""
import collections
import json
import math
import os
import sys

FT = 0.3048
TOUCH = 0.1 / 12                                              # ft


def bounds(r):
    v = r["verts"]
    return [(min(v[i::3]) / FT, max(v[i::3]) / FT) for i in range(3)]


def centre(b):
    return [(lo + hi) / 2 for lo, hi in b]


def within(c, b, pad=0.05):
    return all(lo - pad <= x <= hi + pad for x, (lo, hi) in zip(c, b))


def overlap(a, b):
    return all(min(a[i][1], b[i][1]) - max(a[i][0], b[i][0]) > TOUCH for i in range(3))


def main(sd):
    meshes = json.load(open(os.path.join(sd, "data", "conn_meshes.json")))
    conn = json.load(open(os.path.join(sd, "data", "connections.json")))
    by = {r["name"]: bounds(r) for r in meshes}
    out = {}
    tabs = {n[4:]: b for n, b in by.items() if n.startswith("tab ")}
    tb = [(n, b) for n, b in by.items() if n.startswith("bolt tab ")]
    out["tab bolts outside their tab"] = sum(1 for n, b in tb if not within(centre(b), tabs.get(n[9:].rsplit(" ", 1)[0], [(0, 0)] * 3)))
    flanges = collections.defaultdict(list)
    for n, b in by.items():
        if n.startswith("splice ") and " flange " in n:
            flanges[n.split(" flange ")[0][7:]].append(b)
    sb = [(n, b) for n, b in by.items() if n.startswith("bolt splice ")]
    out["splice bolts outside a flange plate"] = sum(1 for n, b in sb if not any(within(centre(b), f) for f in flanges[" ".join(n.split(" ")[2:4])]))
    bases = {n[len("base plate "):]: b for n, b in by.items() if n.startswith("base plate ")}
    rods = [(n, b) for n, b in by.items() if n.startswith("anchor ")]
    out["anchor rods outside the base plate"] = sum(1 for n, b in rods
                                                    if not within([centre(b)[0], centre(b)[1], bases[n[7:].rsplit(" ", 1)[0]][2][0]],
                                                                  bases[n[7:].rsplit(" ", 1)[0]]))
    plates = {p["name"]: p for p in conn["plates"]}
    long_welds = 0
    for w in conn["welds"]:
        if w["kind"] == "tab to support":
            t = plates.get("tab " + w["name"][len("weld tab "):].rsplit(" ", 1)[0])
            long_welds += bool(t and w["length_in"] > t["dims"]["L_in"] + 0.01)
        elif w["kind"].startswith("gusset to"):
            g = plates.get(w["name"][5:].rsplit(" ", 2)[0])
            if g:
                vs = g["dims"]["vertices_ft"]
                diag = max(((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5 for a in vs for b in vs) * 12
                long_welds += w["length_in"] > diag + 0.01
    out["welds longer than their plate edge"] = long_welds
    # connections.trimmed stops a trim at 0.45 of the member and gusset_geom.brace_end gives up at 15 ft: a brace end at
    # either limit means the gusset rule found nothing to clear
    work = {m["name"]: m for m in json.load(open(os.path.join(sd, "data", "model_members.json"))) if m["kind"] == "brace"}
    cut = [f"{m['name']} {e}" for m in json.load(open(os.path.join(sd, "data", "model_members_display.json"))) if m["name"] in work
           for e, k_ in (("a", "p0"), ("b", "p1"))
           if math.dist(m[k_], work[m["name"]][k_]) >= min(14.9, 0.44 * math.dist(work[m["name"]]["p0"], work[m["name"]]["p1"])) > 0]
    out["brace ends cut back to the trim limit"] = len(cut)
    out["cut brace examples"] = cut[:10]
    kind = {r["name"]: r["collection"].split("/", 1)[1] for r in meshes if r["collection"].startswith("Connections/")
            and r["collection"] not in ("Connections/bolts", "Connections/anchor rods")}
    owner = {p["name"]: p["member"] for p in conn["plates"]}
    names = sorted(kind)
    cells = collections.defaultdict(list)                     # spatial hash on 2 ft cells
    for n in names:
        b = by[n]
        for i in range(int(b[0][0] // 2), int(b[0][1] // 2) + 1):
            for j in range(int(b[1][0] // 2), int(b[1][1] // 2) + 1):
                cells[(i, j)].append(n)
    pairs, seen = collections.Counter(), set()
    examples = {}
    for group in cells.values():
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                key = tuple(sorted((a, b)))
                if key in seen or owner.get(a) == owner.get(b):
                    continue
                seen.add(key)
                if overlap(by[a], by[b]):
                    kp = tuple(sorted((kind[a], kind[b])))
                    pairs[kp] += 1
                    examples.setdefault(kp, key)
    out["plate overlaps by kind pair"] = {f"{a} / {b}": n for (a, b), n in pairs.most_common()}
    out["overlap examples"] = {f"{a} / {b}": list(examples[(a, b)]) for (a, b) in pairs}
    json.dump(out, open(os.path.join(sd, "check", "conn_check.json"), "w"), indent=1)
    for k, v in out.items():
        if not k.endswith("examples"):
            print(f"  {k}: {v}")


if __name__ == "__main__":
    a = [(0, 1), (0, 1), (0, 1)]
    assert overlap(a, [(0.5, 2), (0.5, 2), (0.5, 2)]) and not overlap(a, [(1, 2), (0, 1), (0, 1)]) and within([0.5] * 3, a)
    main(os.path.abspath(sys.argv[1]))
