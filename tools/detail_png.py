"""Close-up check of a joint: members (display copy, true sections) and connection plates around a point, drawn as an
orthographic view with depth-sorted faces. For looking at placed plates without the browser viewer.
usage: python3 tools/detail_png.py <set_dir> <out.png> X Y Z [radius_ft] [view: x|y|z|-x|-y|iso|iso2|iso3|iso4]
       (view x looks along +X, so the picture shows the Y-Z plane; iso looks down a diagonal)
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))

FT = 0.3048
VIEWS = {"x": ((0, 1, 0), (0, 0, 1)), "-x": ((0, -1, 0), (0, 0, 1)), "y": ((-1, 0, 0), (0, 0, 1)), "-y": ((1, 0, 0), (0, 0, 1)),
         "z": ((1, 0, 0), (0, 1, 0)), "iso": ((0.7071, -0.7071, 0), (-0.4082, -0.4082, 0.8165)),
         "iso2": ((-0.7071, 0.7071, 0), (0.4082, 0.4082, 0.8165)), "iso3": ((0.7071, 0.7071, 0), (0.4082, -0.4082, 0.8165)),
         "iso4": ((-0.7071, -0.7071, 0), (-0.4082, 0.4082, 0.8165))}
COLOURS = {"Connections/gussets": (230, 120, 40), "Connections/shear tabs": (40, 160, 70), "Connections/base plates": (120, 60, 160),
           "Connections/column splices": (200, 40, 120), "Connections/brace plates": (200, 160, 30),
           "Connections/brace crossings": (220, 60, 60), "Connections/bolts": (30, 30, 30), "Connections/anchor rods": (60, 60, 60),
           "Connections/stiffeners": (60, 170, 200), "Connections/cap plates": (150, 90, 200)}


def member_meshes(members, sections, centre, r):
    import build3d
    shapes = build3d.load_shapes()
    out = []
    for m in members:
        if not m.get("size"):
            continue
        a, b = m["p0"], m["p1"]
        L2 = sum((b[i] - a[i]) ** 2 for i in range(3)) or 1e-9
        t = max(0, min(1, sum((centre[i] - a[i]) * (b[i] - a[i]) for i in range(3)) / L2))
        if math.dist([a[i] + t * (b[i] - a[i]) for i in range(3)], centre) > r:
            continue
        try:
            v, f = build3d.member_mesh(dict(m, size=sections.get(m["size"], m["size"])), shapes)
        except KeyError:
            continue
        out.append((m["kind"], v, f))
    return out


def main(sd, png, x, y, z, r=6.0, view="iso"):
    centre = [x, y, z]
    J = lambda n: json.load(open(os.path.join(sd, "data", n)))
    plan = J("conn_plan.json")
    members = J("model_members_display.json")
    meshes = [(k, v, f) for k, v, f in member_meshes(members, plan.get("sections") or {}, centre, r)]
    for rec in J("conn_meshes.json"):
        vs = rec["verts"]
        pts = [tuple(vs[i:i + 3]) for i in range(0, len(vs), 3)]
        if min(math.dist([c / FT for c in p], centre) for p in pts) <= r:
            meshes.append((rec["collection"], pts, rec["faces"]))
    u, w = VIEWS[view]
    nrm = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
    import steel_viewer
    if steel_viewer.left_handed(sd):                            # draw left-handed sets as the viewer shows them (Y mirrored)
        u, w, nrm = ((a[0], -a[1], a[2]) for a in (u, w, nrm))
    S, size = 900 / (2 * r * FT), 900
    c = [v * FT for v in centre]
    polys = []
    for kind, v, f in meshes:
        col = (220, 30, 30) if kind.startswith("Welds/") else COLOURS.get(kind, (150, 150, 160) if kind != "brace" else (90, 120, 200))
        for face in f:
            ps = [v[i] for i in face]
            depth = sum(sum((p[k] - c[k]) * nrm[k] for k in range(3)) for p in ps) / len(ps)
            xy = [(size / 2 + S * sum((p[k] - c[k]) * u[k] for k in range(3)),
                   size / 2 - S * sum((p[k] - c[k]) * w[k] for k in range(3))) for p in ps]
            polys.append((depth, xy, col))
    im = Image.new("RGB", (size, size), "white")
    d = ImageDraw.Draw(im)
    for depth, xy, col in sorted(polys, key=lambda t: -t[0]):
        d.polygon(xy, fill=col, outline=(40, 40, 40))
    d.text((8, 8), f"{os.path.basename(png)}  centre {x:.1f},{y:.1f},{z:.1f} ft  r {r} ft  view {view}", fill=(0, 0, 0))
    im.save(png)
    print(png, len(meshes), "meshes")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], float(a[2]), float(a[3]), float(a[4]), float(a[5]) if len(a) > 5 else 6.0, a[6] if len(a) > 6 else "iso")
