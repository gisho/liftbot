"""Steel model -> viewer JSON, shared by every drawing set (true sections from tools/build3d.py).

Members go on the "frame" layer, connection plates (data/conn_meshes.json from tools/connections.py) on "connections",
so the viewer can switch them separately. With connections the members come from data/model_members_display.json
(trimmed to the support faces); without, from model_members.json (work point to work point). Display only: the set
passes draw_as(size) -> an AISC designation for the section shape (metric sets, sizes missing from the table).
"""
import json
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
VIEWER = os.path.join(TOOLS, "..", "experiments", "18_Steel_Takeoff", "_ss", "viewer3d")

LAYERS = ["frame", "cladding ext", "cladding int", "stairs", "roof", "floors", "foundations", "connections", "welds", "other"]


def write(set_dir, version, exp_id, title, folder, draw_as=lambda s: s, connections=False):
    import build3d
    name = "model_members_display.json" if connections else "model_members.json"
    members = json.load(open(os.path.join(set_dir, "data", name)))
    shapes = build3d.load_shapes()
    records, skipped = [], []
    for m in members:
        size = draw_as(m["size"]) if m["size"] else None
        if not size or build3d.norm(size) not in shapes:
            skipped.append(m["size"])
            continue
        v, f = build3d.member_mesh(dict(m, size=size), shapes)
        records.append(({"name": m["name"], "collection": m["collection"], "kind": "mesh",
                         "verts": [c for p in v for c in p], "faces": f}, "frame"))
    if connections:
        for r in json.load(open(os.path.join(set_dir, "data", "conn_meshes.json"))):
            layer = r.pop("layer", "connections")                    # plates and bolts: connections; weld beads: welds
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
    print(f"{len(records)} elements ({sum(1 for _, l in records if l == 'connections')} connection plates) -> {path} "
          f"({os.path.getsize(path) // 1024} KB); not drawn {len(skipped)}: {Counter(skipped).most_common(5)}")
    return path
