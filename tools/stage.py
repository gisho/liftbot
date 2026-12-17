"""Freeze plan ledgers (stable ids), cut reader region packages and draw marked tiles. Shared by every drawing set
(generalised from the pilot stage.py). Re-running it after readers have answered orphans their answers: freeze once.

Ids: L<page>-<n> ledger rows, U<page>-<n> unlabeled member lines. Regions: blocks of the plan extent sized so each
holds about TARGET ledger rows. Sheets whose unlabeled count is noise (thin member class shared with other line
work) skip the unlabeled list (UNLABELED_CAP); their readers find unlabeled members on the tiles themselves.
usage: python3 tools/stage.py <set_dir> [page ...]   (pdf path from config.json "pdf")
"""
import csv
import json
import math
import os
import sys

import fitz

TARGET, UNLABELED_CAP = 40, 400


def tile_of(tiles, x, y):
    t = max(tiles, key=lambda t: min(x - t["pt_box"][0], t["pt_box"][2] - x, y - t["pt_box"][1], t["pt_box"][3] - y))
    return t["tile"], round((x - t["pt_box"][0]) * 150 / 72), round((y - t["pt_box"][1]) * 150 / 72)


def stage(sd, pdf, p):
    data = json.load(open(os.path.join(sd, "data", f"p{p:02d}.json")))
    tiles = data["tiles"]
    if os.path.exists(os.path.join(sd, "data", f"frozen_p{p:02d}.csv")):
        print(f"p{p:02d} is already frozen: readers' answers refer to its ids (left as it is)")
        return
    reader = csv.DictReader(open(os.path.join(sd, "data", f"ledger_p{p:02d}.csv")))
    led, fields = list(reader), list(reader.fieldnames or [])
    unl = list(csv.DictReader(open(os.path.join(sd, "data", f"unlabeled_p{p:02d}.csv"))))
    noisy = len(unl) > UNLABELED_CAP
    rows = []
    for n, r in enumerate(led):
        t, px, py = tile_of(tiles, float(r["x_pt"]), float(r["y_pt"]))
        rows.append({"id": f"L{p}-{n:03d}", **r, "tile": t, "px": px, "py": py})
    un = []
    for n, s in enumerate([] if noisy else unl):
        x, y = (float(s["x0"]) + float(s["x1"])) / 2, (float(s["y0"]) + float(s["y1"])) / 2
        t, px, py = tile_of(tiles, x, y)
        un.append({"id": f"U{p}-{n:03d}", **s, "tile": t, "px": px, "py": py})
    if not rows and not un:                                   # nothing is written: the page can be frozen once its config is right
        print(f"p{p:02d}: nothing to freeze (no callout tied to a line, no unlabeled member line): check plan_box, member_w and how sizes are printed")
        return
    with open(os.path.join(sd, "data", f"frozen_p{p:02d}.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id"] + fields + ["tile", "px", "py"])
        w.writeheader()
        w.writerows(rows)
    json.dump(un, open(os.path.join(sd, "data", f"frozen_unlabeled_p{p:02d}.json"), "w"), indent=0)
    page = fitz.open(pdf)[p - 1]
    M = page.derotation_matrix                                # marks are drawn in unrotated page space
    for r in rows:
        page.insert_text(fitz.Point(float(r["x_pt"]) - 8, float(r["y_pt"]) - 6) * M, r["id"], fontsize=4.5, color=(0, 0.25, 1),
                         rotate=page.rotation)
    for u in un:
        a, b = fitz.Point(float(u["x0"]), float(u["y0"])) * M, fitz.Point(float(u["x1"]), float(u["y1"])) * M
        page.draw_line(a, b, color=(0.9, 0, 0.7), width=2.2)
        page.insert_text((a + b) / 2 + (2, -2), u["id"], fontsize=5, color=(0.9, 0, 0.7), rotate=page.rotation)
    os.makedirs(os.path.join(sd, "tiles_marked"), exist_ok=True)
    for t in tiles:
        page.get_pixmap(dpi=150, clip=fitz.Rect(*t["pt_box"])).save(os.path.join(sd, "tiles_marked", os.path.basename(t["tile"])))
    xs = [float(r["x_pt"]) for r in rows] or [(float(u["x0"]) + float(u["x1"])) / 2 for u in un]     # a sheet with marks, not sizes: its unlabeled lines
    ys = [float(r["y_pt"]) for r in rows] or [(float(u["y0"]) + float(u["y1"])) / 2 for u in un]
    x0, x1, y0, y1 = min(xs) - 30, max(xs) + 30, min(ys) - 30, max(ys) + 30
    n = max(1, round((len(rows) or len(un)) / TARGET))
    nx = max(1, round(math.sqrt(n * (x1 - x0) / (y1 - y0))))
    ny = max(1, math.ceil(n / nx))
    dx, dy = (x1 - x0) / nx, (y1 - y0) / ny
    regs = {}
    key = lambda x, y: (min(max(int((x - x0) // dx), 0), nx - 1), min(max(int((y - y0) // dy), 0), ny - 1))
    for r in rows:
        regs.setdefault(key(float(r["x_pt"]), float(r["y_pt"])), {"ledger": [], "unlabeled": []})["ledger"].append(r)
    for u in un:
        regs.setdefault(key((float(u["x0"]) + float(u["x1"])) / 2, (float(u["y0"]) + float(u["y1"])) / 2),
                        {"ledger": [], "unlabeled": []})["unlabeled"].append(u)
    os.makedirs(os.path.join(sd, "data", "regions"), exist_ok=True)
    for (i, j), reg in sorted(regs.items()):
        box = [round(x0 + i * dx, 1), round(y0 + j * dy, 1), round(x0 + (i + 1) * dx, 1), round(y0 + (j + 1) * dy, 1)]
        reg["tiles"] = [t["tile"] for t in tiles if t["pt_box"][0] < box[2] and t["pt_box"][2] > box[0]
                        and t["pt_box"][1] < box[3] and t["pt_box"][3] > box[1]]
        reg.update(page=p, region=f"x{i}y{j}", pt_box=box, unlabeled_listed=not noisy)
        json.dump(reg, open(os.path.join(sd, "data", "regions", f"p{p:02d}_x{i}y{j}.json"), "w"), indent=0)
    print(f"p{p:02d}: {len(rows)} rows, {len(un)} unlabeled{' (noisy: not listed)' if noisy else ''}, {len(regs)} regions")


if __name__ == "__main__":
    sd = sys.argv[1]
    conf = json.load(open(os.path.join(sd, "config.json")))
    for p in (sys.argv[2:] or sorted(conf["plans"], key=int)):
        stage(sd, conf["pdf"], int(p))
