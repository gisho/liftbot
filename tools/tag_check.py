"""Spot check of tag-to-end assignment: crops of the plan around N member ends (every k-th tagged end, deterministic), the
model member drawn in red, the end ringed, and the assigned value printed in the corner. Compare the printed tag beside
the ring with the value. usage: python3 tools/tag_check.py <set_dir> <out.png> [n=12]"""
import json
import os
import sys

import fitz
from PIL import Image, ImageDraw

import end_tags as ET


def main(sd, out, n=12):
    conf = json.load(open(os.path.join(sd, "config.json")))
    cfg = conf["end_tags"]
    views, split = ET.load_views(sd), cfg.get("view_split_y", {})
    M = {m["name"]: m for m in json.load(open(os.path.join(sd, "data", "model_members.json")))}
    T = json.load(open(os.path.join(sd, "data", "end_tags.json")))
    ends = sorted((name, e, v) for name, r in T.items() for e, v in r.items() if "V" in v and M[name].get("page"))
    pick = ends[:: max(1, len(ends) // n)][:n]
    doc = fitz.open(conf["pdf"])
    tiles = []
    for name, e, v in pick:
        m = M[name]
        p = m["page"]
        pg = doc[p - 1]
        q = m["p0"] if e == "a" else m["p1"]
        vw = ET.view_of(views, p, 0, 0, split) if len(views[p]) == 1 else None
        if vw is None:                                       # several views: the one whose box holds the projected end
            for cand in views[p]:
                x, y = ET.to_pt(cand, *q[:2])
                if not cand["box"] or (cand["box"][0] <= x <= cand["box"][2] and cand["box"][1] <= y <= cand["box"][3]):
                    vw = cand
                    break
            vw = vw or views[p][0]
        x, y = ET.to_pt(vw, *q[:2])
        a, b = ET.to_pt(vw, *m["p0"][:2]), ET.to_pt(vw, *m["p1"][:2])
        D = pg.derotation_matrix
        pg.draw_line(fitz.Point(*a) * D, fitz.Point(*b) * D, color=(1, 0, 0), width=0.8)
        pg.draw_circle(fitz.Point(x, y) * D, 9, color=(0, 0.5, 1), width=1.2)
        pix = pg.get_pixmap(dpi=150, clip=fitz.Rect(x - 70, y - 70, x + 70, y + 70))   # clip: displayed page coords; drawing: unrotated
        im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).resize((300, 300))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 300, 14], fill=(255, 255, 200))
        d.text((3, 2), f"p{p} {name[-22:]} {e}: {v.get('V')}", fill=(0, 0, 0))
        tiles.append(im)
    sheet = Image.new("RGB", (1200, 300 * ((len(tiles) + 3) // 4)), "white")
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % 4) * 300, (i // 4) * 300))
    sheet.save(out)
    print(out, len(tiles), "ends")


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 12)
