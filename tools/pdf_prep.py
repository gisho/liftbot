"""Prepare a structural PDF set for reading: per page, text lines with boxes and direction, vector line segments with
stroke width, a 150 dpi page PNG and overlapping 1500 x 1200 px tiles. Promoted from the pilot prep.py scripts.

Coordinates: PDF points, origin top-left (PyMuPDF). Tile pixels -> points: pt = pt_box origin + px * 72 / 150.
Output in <out_dir>: data/pNN.json {page, size_pt, lines[{text, box, dir}], segments[[w, x0, y0, x1, y1]], tiles[...]},
png/p-NN.png, tiles/pNN_rRcC.png.
usage: python3 tools/pdf_prep.py <set.pdf> <out_dir> [first last]
"""
import json
import os
import sys

import fitz  # PyMuPDF (AGPL unless licensed: see docs/reports work plan, open decisions)

DPI, TILE_W, TILE_H, STEP_X, STEP_Y = 150, 1500, 1200, 1200, 1100


def offsets(total, tile, step):
    """Tile origins covering [0, total) with the last tile flush to the far edge."""
    if total <= tile:
        return [0]
    xs = list(range(0, total - tile, step))
    return xs + [total - tile]


def page_lines(page):
    """Text lines in displayed (rotated) page coordinates: PyMuPDF returns them unrotated."""
    M, o = page.rotation_matrix, fitz.Point(0, 0) * page.rotation_matrix
    out = []
    for b in page.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            text = "".join(s["text"] for s in ln["spans"]).strip()
            if text:
                r = fitz.Rect(ln["bbox"]) * M
                d = fitz.Point(ln["dir"]) * M - o
                out.append({"text": text, "box": [round(v, 1) for v in r.normalize()], "dir": [round(d.x, 3), round(d.y, 3)]})
    return out


def page_segments(page):
    """Stroked line work only (fills dropped, as the pilot prep did), in displayed page coordinates."""
    M = page.rotation_matrix
    segs = []
    for d in page.get_drawings():
        if "s" not in (d.get("type") or ""):
            continue
        w = round(d.get("width") or 0.0, 2)
        for it in d["items"]:
            if it[0] == "l":
                p, q = it[1] * M, it[2] * M
                if (p.x, p.y) != (q.x, q.y):
                    segs.append([w, round(p.x, 2), round(p.y, 2), round(q.x, 2), round(q.y, 2)])
            elif it[0] == "re":
                r = (it[1] * M).normalize()
                for p, q in (((r.x0, r.y0), (r.x1, r.y0)), ((r.x1, r.y0), (r.x1, r.y1)), ((r.x1, r.y1), (r.x0, r.y1)), ((r.x0, r.y1), (r.x0, r.y0))):
                    if p != q:
                        segs.append([w, round(p[0], 2), round(p[1], 2), round(q[0], 2), round(q[1], 2)])
            elif it[0] == "qu":
                qd = it[1]
                pts = [qd.ul * M, qd.ur * M, qd.lr * M, qd.ll * M, qd.ul * M]
                for p, q in zip(pts, pts[1:]):
                    segs.append([w, round(p.x, 2), round(p.y, 2), round(q.x, 2), round(q.y, 2)])
    return segs


def prep(pdf, out, first=1, last=None):
    for d in ("data", "png", "tiles"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    doc = fitz.open(pdf)
    last = last or doc.page_count
    zoom = fitz.Matrix(DPI / 72, DPI / 72)
    for n in range(first, last + 1):
        page = doc[n - 1]
        png = os.path.join(out, "png", f"p-{n:02d}.png")
        pix = page.get_pixmap(matrix=zoom)
        if not os.path.exists(png):
            pix.save(png)
        tiles = []
        for r, y in enumerate(offsets(pix.height, TILE_H, STEP_Y)):
            for c, x in enumerate(offsets(pix.width, TILE_W, STEP_X)):
                name = f"p{n:02d}_r{r}c{c}.png"
                path = os.path.join(out, "tiles", name)
                box = fitz.Rect(x * 72 / DPI, y * 72 / DPI, (x + TILE_W) * 72 / DPI, (y + TILE_H) * 72 / DPI)
                if not os.path.exists(path):
                    page.get_pixmap(matrix=zoom, clip=box).save(path)
                tiles.append({"tile": f"tiles/{name}", "px_offset": [x, y], "pt_box": [round(v, 1) for v in box]})
        data = {"page": n, "size_pt": [round(page.rect.width, 1), round(page.rect.height, 1)],
                "lines": page_lines(page), "segments": page_segments(page), "tiles": tiles}
        json.dump(data, open(os.path.join(out, "data", f"p{n:02d}.json"), "w"))
        print(f"p{n:02d}: {len(data['lines'])} lines, {len(data['segments'])} segments, {len(tiles)} tiles", flush=True)


if __name__ == "__main__":
    assert offsets(6300, 1500, 1200) == [0, 1200, 2400, 3600, 4800] and offsets(4500, 1200, 1100) == [0, 1100, 2200, 3300]
    a = sys.argv[1:]
    prep(a[0], a[1], *(int(x) for x in a[2:4]))
