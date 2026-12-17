"""Steel model -> viewer JSON, shared by every drawing set (true sections from tools/build3d.py).

Members go on the "frame" layer, connection plates (data/conn_meshes.json from tools/connections.py) on "connections",
misc steel (data/misc_meshes.json from tools/misc_steel.py, when present) on "misc", joists (data/joist_meshes.json from
tools/joists.py, when present) on "joists", so the viewer can switch them separately. With connections the members come from data/model_members_display.json (trimmed to the support faces);
without, from model_members.json (work point to work point). The section drawn is build3d.drawn_size's (the set's config
"draw_as" map, a pair of channels as one, the nearest table section on a metric set), the same as the IFC step's.
usage: python3 tools/steel_viewer.py <set_dir> [version]   (config "viewer": {"id", "title", "folder"}; a set may still call
write() from its own launcher).
Concrete under the column bases goes on "foundations" (concrete_bases): a block under each column stack the support
check takes as standing on a base, where the set gives evidence of one. It is a symbol for the picture: no reading
holds a pier or footing size, nothing is written to data/, and the estimate and the checks never see it. The IFC step
writes the same blocks as IfcFooting, each saying it is a symbol and not in the estimate. Walls that carry steel
(data/wall_meshes.json from tools/walls.py, when present) go on the same layer, and into the IFC as IfcWall.
"""
import json
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
VIEWER = os.path.join(TOOLS, "..", "experiments", "18_Steel_Takeoff", "_ss", "viewer3d")

LAYERS = ["frame", "cladding ext", "cladding int", "stairs", "roof", "floors", "foundations", "connections", "welds", "other", "misc", "joists"]


def left_handed(set_dir):
    """True when the set's frame is left-handed seen from above (X right and Y down the page): the plan transform's
    determinant is positive. The viewer then shows Y mirrored so the building is not drawn as its mirror image."""
    path = os.path.join(set_dir, "skel", "grids.json")
    for s in (json.load(open(path))["sheets"] if os.path.exists(path) else []):
        t = (s or {}).get("transform") or {}
        ax, ay = (t.get("X_ft"), t.get("Y_ft")) if "X_ft" in t else ((t.get("affine") or {}).get("X_ft"), (t.get("affine") or {}).get("Y_ft"))
        if ax and ay:
            return ax[0] * ay[1] - ax[1] * ay[0] > 0
        if "kx" in t:
            return False
    return False


MARGIN_IN, DEPTH_IN = 6.0, 24.0                                  # the symbol: this far past the base plate all round, this deep


def concrete_bases(members, plan, supports, given):
    """Concrete under column bases, for display only -> (viewer records on "foundations", [(column, why)] not drawn).
    A block goes under the lowest piece of a column stack that tools/supports.py roots (no entry in supports), has a base
    plate in the connection plan that is not a bearing plate on a beam, and has evidence of a base: the plate's size is
    printed (not the database's), or the column reading gives that column a plate or rods (given: plan points rounded to
    0.1 ft). The rest are listed, not drawn: a block under a foot that only its height calls a base would show the
    assumption as if it were read. The block follows the plate: MARGIN_IN wider all round, DEPTH_IN deep, top under the plate."""
    import connections as C
    low = {}
    for c in (m for m in members if m["kind"] == "column"):
        key = (round(c["p0"][0], 1), round(c["p0"][1], 1))
        if key not in low or c["p0"][2] < low[key]["p0"][2]:
            low[key] = c
    plates = {b["column"]: b for b in plan.get("base_plates", []) if not b.get("axis")}
    records, listed = [], []
    for key, c in sorted(low.items()):
        if c["name"] in supports:                                    # starts on steel, or on neither: not a base
            continue
        b = plates.get(c["name"])
        if not b:
            listed.append((c["name"], "no base plate in the connection plan"))
            continue
        if any("database Column B" in f for f in b.get("flags", [])) and not given.get(key):
            listed.append((c["name"], "base plate from the database and the column reading names no plate or rods"))
            continue
        u, v = ([1.0, 0, 0], [0, 1.0, 0]) if c.get("web") == "x" else ([0, 1.0, 0], [1.0, 0, 0])   # as the plate: N along the column depth
        top = c["p0"][2] - b["t_in"] / 12
        vs, fs = C.box([c["p0"][0], c["p0"][1], top - DEPTH_IN / 24], u, v, [0, 0, 1.0], b["N_in"] + 2 * MARGIN_IN, b["B_in"] + 2 * MARGIN_IN, DEPTH_IN)
        records.append({"name": f"concrete base under {c['name']} (symbol: size not read, not in the estimate)", "collection": "Concrete (display only)",
                        "kind": "mesh", "layer": "foundations", "verts": [x for q in vs for x in q], "faces": fs})
    return records, listed


def column_bases(set_dir, members):
    """concrete_bases for a set, from its files (members as read, not mirrored) -> (records, listed); none without a
    connection plan and a support check."""
    J = lambda rel: json.load(open(os.path.join(set_dir, rel))) if os.path.exists(os.path.join(set_dir, rel)) else None
    plan, held, sched = J("data/conn_plan.json"), J("data/supports.json"), J("skel/columns.json") or {}
    given = {}
    for x in sched.get("columns") or []:                          # as tools/supports.py reads it: a base in any record at the point
        if isinstance(x.get("X_ft"), (int, float)) and isinstance(x.get("Y_ft"), (int, float)):
            key = (round(x["X_ft"], 1), round(x["Y_ft"], 1))
            given[key] = given.get(key, False) or bool(x.get("base_plate") or x.get("anchor_rods"))
    return concrete_bases(members, plan, held, given) if plan and held is not None else ([], [])


def write(set_dir, version, exp_id, title, folder, draw_as=lambda s: s, connections=False):
    import build3d
    import joists
    name = "model_members_display.json" if connections else "model_members.json"
    members = json.load(open(os.path.join(set_dir, "data", name)))
    bases, no_base = column_bases(set_dir, members) if connections else ([], [])
    mirror = left_handed(set_dir)                                 # page y down with X right: show it as seen from above
    if mirror:
        members = [dict(m, p0=[m["p0"][0], -m["p0"][1], m["p0"][2]], p1=[m["p1"][0], -m["p1"][1], m["p1"][2]]) for m in members]
    shapes = build3d.load_shapes()
    cfg = os.path.join(set_dir, "config.json")                    # "draw_as" and "units": build3d.drawn_size, as the IFC step draws
    config = json.load(open(cfg)) if os.path.exists(cfg) else {}
    records, skipped = [], []
    for m in members:
        size = build3d.drawn_size(draw_as(m["size"]), shapes, config)[0] if m["size"] else None
        if not size:
            chords = joists.member_mesh(m)                           # a joist girder in the frame: on "joists", the app weighs "frame"
            if chords:
                records.append(({k: chords[k] for k in ("name", "collection", "kind", "verts", "faces")}, "joists"))
            else:
                skipped.append(m["size"])
            continue
        v, f = build3d.member_mesh(dict(m, size=size), shapes)
        records.append(({"name": m["name"], "collection": m["collection"], "kind": "mesh",
                         "verts": [c for p in v for c in p], "faces": f}, "frame"))
    misc = os.path.join(set_dir, "data", "misc_meshes.json")      # tools/misc_steel.py, layer misc
    joists = os.path.join(set_dir, "data", "joist_meshes.json")   # tools/joists.py, layer joists
    walls = os.path.join(set_dir, "data", "wall_meshes.json")     # tools/walls.py, layer foundations: display only
    paths = ([os.path.join(set_dir, "data", "conn_meshes.json")] if connections else []) + [p for p in (misc, joists, walls) if os.path.exists(p)]
    for rows in [json.load(open(path)) for path in paths] + [bases]:
        for r in rows:
            layer = r.pop("layer", "connections")                    # plates and bolts: connections; weld beads: welds
            if mirror:
                v = r["verts"]
                r["verts"] = [-c if i % 3 == 1 else c for i, c in enumerate(v)]
                r["faces"] = [f[::-1] for f in r["faces"]]
            records.append((r, layer))
    model = build3d.build_model_dict(f"18_Steel_Takeoff/{folder}/{version}", [r for r, _ in records])
    model["layers"] = LAYERS
    for mesh, (_, layer) in zip(model["meshes"], records):
        mesh["layer"] = LAYERS.index(layer)
    out = os.path.join(VIEWER, "models", folder)
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, f"{version}.json")
    json.dump(model, open(path, "w"), separators=(",", ":"))
    idx = os.path.join(VIEWER, "models", "index.json")
    index = json.load(open(idx))
    exp = next((e for e in index["experiments"] if e["id"] == exp_id), None)
    if exp is None:
        exp = {"id": exp_id, "title": title, "runs": [{"agent": "LiftBot", "versions": []}]}
        index["experiments"].append(exp)
    exp["runs"][0]["versions"] = sorted([v for v in exp["runs"][0]["versions"] if v["v"] != version] + [
        {"v": version, "file": f"{folder}/{version}.json", "elements": len(records), "bytes": os.path.getsize(path)}],
        key=lambda v: v["v"])
    json.dump(index, open(idx, "w"), indent=1)
    from collections import Counter
    print(f"{len(records)} elements ({sum(1 for _, l in records if l == 'connections')} connection plates, "
          f"{sum(1 for _, l in records if l == 'joists')} joists) -> {path} "
          f"({os.path.getsize(path) // 1024} KB); not drawn {len(skipped)}: {Counter(skipped).most_common(5)}")
    if bases or no_base:
        print(f"concrete bases drawn {len(bases)} (symbols on the foundations layer: display only) | column feet taken as on a base with none drawn "
              f"{len(no_base)}: {dict(Counter(w for _, w in no_base))} {[n for n, _ in no_base][:8]}")
    return path


if __name__ == "__main__":                                        # python3 tools/steel_viewer.py <set_dir> [version]
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sd = os.path.abspath(sys.argv[1])
    v = (json.load(open(os.path.join(sd, "config.json"))).get("viewer") or {}) if os.path.exists(os.path.join(sd, "config.json")) else {}
    if not {"id", "title", "folder"} <= set(v):
        sys.exit('config.json needs "viewer": {"id": "18_NAME", "title": "...", "folder": "name"}')
    sys.path.insert(0, TOOLS)
    write(sd, sys.argv[2] if len(sys.argv) > 2 else "v01", v["id"], v["title"], v["folder"], connections=os.path.exists(os.path.join(sd, "data", "conn_meshes.json")))
