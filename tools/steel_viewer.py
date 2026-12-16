"""Steel model -> viewer JSON, shared by every drawing set (true sections from tools/build3d.py).

Members go on the "frame" layer, connection plates (data/conn_meshes.json from tools/connections.py) on "connections",
misc steel (data/misc_meshes.json from tools/misc_steel.py, when present) on "misc", joists (data/joist_meshes.json from
tools/joists.py, when present) on "joists", so the viewer can switch them separately. With connections the members come from data/model_members_display.json (trimmed to the support faces);
without, from model_members.json (work point to work point). Display only: the set passes draw_as(size) -> an AISC
designation for the section shape (metric sets, sizes missing from the table).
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


def write(set_dir, version, exp_id, title, folder, draw_as=lambda s: s, connections=False):
    import build3d
    import joists
    name = "model_members_display.json" if connections else "model_members.json"
    members = json.load(open(os.path.join(set_dir, "data", name)))
    mirror = left_handed(set_dir)                                 # page y down with X right: show it as seen from above
    if mirror:
        members = [dict(m, p0=[m["p0"][0], -m["p0"][1], m["p0"][2]], p1=[m["p1"][0], -m["p1"][1], m["p1"][2]]) for m in members]
    shapes = build3d.load_shapes()
    cfg = os.path.join(set_dir, "config.json")                    # "draw_as": {size: rolled size}, as tools/ifc_export.py reads it
    stand_in = (json.load(open(cfg)).get("draw_as") or {}) if os.path.exists(cfg) else {}
    records, skipped = [], []
    for m in members:
        size = draw_as(stand_in.get(m["size"], m["size"])) if m["size"] else None
        if not size or build3d.norm(size) not in shapes:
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
    for path in ([os.path.join(set_dir, "data", "conn_meshes.json")] if connections else []) + [p for p in (misc, joists) if os.path.exists(p)]:
        for r in json.load(open(path)):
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
    return path
