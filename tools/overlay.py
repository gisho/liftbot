"""Draw the assembled members back onto each plan sheet through the inverse of its view transforms (a mirrored axis,
a wrong view or a shifted sheet shows at once). Red = sized members of the sheet's levels, orange = unsized, blue dots =
columns. Pages and levels from config.json "end_tags" pages (or "plans"). Writes check/overlay_pNN.png.
usage: python3 tools/overlay.py <set_dir> [dpi]"""
import json
import os
import sys

import fitz

import end_tags as ET


def main(sd, dpi=45):
    conf = json.load(open(os.path.join(sd, "config.json")))
    pages = (conf.get("end_tags") or {}).get("pages") or {p: [c["level"]] for p, c in conf["plans"].items()}
    views = ET.load_views(sd)
    M = json.load(open(os.path.join(sd, "data", "model_members.json")))
    doc = fitz.open(conf["pdf"])
    os.makedirs(os.path.join(sd, "check"), exist_ok=True)
    for p, levels in pages.items():
        p = int(p)
        page = doc[p - 1]
        D = page.derotation_matrix
        for m in M:
            vs = [v for v in views[p] if v["view"] == m.get("view")] or views[p][:1]
            if m.get("level") in levels or (m.get("level") is None and not levels):
                a, b = (fitz.Point(*ET.to_pt(vs[0], *m[k][:2])) * D for k in ("p0", "p1"))
                page.draw_line(a, b, color=(0.9, 0, 0) if m["size"] else (1, 0.5, 0), width=1.6)
            if m["kind"] == "column":
                page.draw_circle(fitz.Point(*ET.to_pt(views[p][0], *m["p0"][:2])) * D, 3, color=(0, 0.3, 1), fill=(0, 0.3, 1))
        out = os.path.join(sd, "check", f"overlay_p{p:02d}.png")
        page.get_pixmap(dpi=dpi).save(out)
        print(out)


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 45)
