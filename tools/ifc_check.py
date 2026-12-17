"""Read an exported IFC back and compare it with the files it was written from.

The IFC is the 3D deliverable and nothing looked at it after it was written: two sets went without one, and a metric
set's file held no member body. This opens the file with ifcopenshell (not the exporter's own records) and checks:
  names      every frame member, misc piece, plate, fastener and joist in the set's data files is in the file once, and
             the file holds nothing else
  bodies     the elements with no body, by the reason the exporter recorded on them
  geometry   every member, plate, misc piece and joist tessellates, and its bounding box is the box of the mesh the
             viewer draws for the same piece (tools/build3d.member_mesh, data/conn_meshes.json, misc_meshes.json,
             joist_meshes.json, mirrored as the viewer mirrors) within TOL_M; fasteners: every EVERY-th one
  structure  one project, every element in a storey, unique ids
  --validate the schema rules (ifcopenshell.validate): slow on a large file
Writes <set>/check/ifc_check.json {file, bytes, elements, names, no_body, geometry, structure, validation} and prints one
line. Exit 1 when a name is missing or extra, a body does not tessellate or sits off its mesh, an element is in no storey,
or validation fails. Members with no body are reported, not failed: they are the exporter's own list.
usage: python3 tools/ifc_check.py <set_dir> [model.ifc] [--validate]
"""
import collections
import json
import multiprocessing
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build3d  # noqa: E402

TOL_M, EVERY = 0.01, 25


def box(verts):
    """(min xyz, max xyz) of a flat or nested vertex list."""
    flat = [c for p in verts for c in p] if verts and isinstance(verts[0], (list, tuple)) else list(verts)
    return [min(flat[i::3]) for i in range(3)] + [max(flat[i::3]) for i in range(3)]


def expected(set_dir, shapes=None):
    """{name: box or None} of every element the exporter writes, from the set's data files, as the viewer draws them."""
    import joists
    import steel_viewer
    J = lambda n: json.load(open(os.path.join(set_dir, "data", n)))
    has = lambda n: os.path.exists(os.path.join(set_dir, "data", n))
    members = J("model_members_display.json" if has("conn_meshes.json") else "model_members.json")
    misc = J("misc_members.json") if has("misc_members.json") else []
    misc_names = {m["name"] for m in misc}
    meshes = [r for r in (J("conn_meshes.json") if has("conn_meshes.json") else []) if r.get("layer") != "welds"]
    misc_meshes = J("misc_meshes.json") if has("misc_meshes.json") else []
    meshes += [r for r in misc_meshes if r["name"] not in misc_names] + (J("joist_meshes.json") if has("joist_meshes.json") else [])
    mirror = steel_viewer.left_handed(set_dir)
    flip = lambda v: [-c if i % 3 == 1 else c for i, c in enumerate(v)] if mirror else v
    cfg = os.path.join(set_dir, "config.json")
    config = json.load(open(cfg)) if os.path.exists(cfg) else {}
    shapes = shapes or build3d.load_shapes()
    out, twice = {}, []

    def put(name, b):
        if name in out:
            twice.append(name)
        out[name] = b
    for m in members:
        if mirror:
            m = dict(m, p0=[m["p0"][0], -m["p0"][1], m["p0"][2]], p1=[m["p1"][0], -m["p1"][1], m["p1"][2]])
        size = build3d.drawn_size(m.get("size"), shapes, config)[0]
        if size:
            v, _ = build3d.member_mesh(dict(m, size=size), shapes)
            put(m["name"], box(v) if v else None)
        else:
            chords = joists.member_mesh(m) if m["kind"] == "beam" else None
            put(m["name"], box(chords["verts"]) if chords else None)
    drawn = {r["name"]: r for r in misc_meshes}
    for m in misc:                                           # the viewer draws a misc member from its own mesh
        put(m["name"], box(flip(drawn[m["name"]]["verts"])) if m["name"] in drawn else None)
    for r in meshes:
        put(r["name"], box(flip(r["verts"])))
    for r in (J("wall_meshes.json") if has("wall_meshes.json") else []):       # tools/walls.py
        put(r["name"], box(flip(r["verts"])))
    if has("conn_meshes.json"):                              # concrete base symbols, as the exporter and the viewer place them
        for r in steel_viewer.column_bases(set_dir, J("model_members_display.json"))[0]:
            put(r["name"], box(flip(r["verts"])))
    return out, twice


def check(set_dir, path=None, validate=False, shapes=None):
    import ifcopenshell
    import ifcopenshell.geom
    set_dir = os.path.abspath(set_dir)
    path = path or os.path.join(set_dir, "out", "model.ifc")
    if not os.path.exists(path):
        return {"file": path, "missing_file": True}
    want, twice = expected(set_dir, shapes)
    f = ifcopenshell.open(path)
    els = f.by_type("IfcElement")
    names = collections.Counter(e.Name for e in els)
    cls = lambda e: e.is_a() + (" " + e.PredefinedType if e.is_a() in ("IfcBeam", "IfcMember", "IfcMechanicalFastener") else "")
    why = {}
    for rel in f.by_type("IfcRelDefinesByProperties"):
        for p in rel.RelatingPropertyDefinition.HasProperties:
            if p.Name == "no_body":
                for o in rel.RelatedObjects:
                    why[o.id()] = p.NominalValue.wrappedValue
    bare = [e for e in els if not e.Representation]
    housed = {o.id() for rel in f.by_type("IfcRelContainedInSpatialStructure") for o in rel.RelatedElements}
    ids = collections.Counter(e.GlobalId for e in f.by_type("IfcRoot"))
    fasteners = [e for e in els if e.is_a("IfcMechanicalFastener")]
    look = [e for e in els if e.Representation and not e.is_a("IfcMechanicalFastener")] + [e for e in fasteners if e.Representation][::EVERY]
    got, settings = {}, ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    it = ifcopenshell.geom.iterator(settings, f, max(1, multiprocessing.cpu_count() - 2), include=look) if look else None
    if it and it.initialize():
        while True:
            s = it.get()
            if len(s.geometry.verts):
                got[s.id] = box(s.geometry.verts)
            if not it.next():
                break
    off, by_class, unmatched = [], collections.Counter(), 0
    for e in look:
        b, w = got.get(e.id()), want.get(e.Name)
        if b is None:
            continue
        if w is None:
            unmatched += 1
            continue
        d = max(abs(x - y) for x, y in zip(b, w))
        if d > TOL_M:
            off.append({"name": e.Name, "class": cls(e), "size": e.Description, "off_m": round(d, 3)})
            by_class[cls(e)] += 1
    out = {"file": path, "bytes": os.path.getsize(path), "elements": dict(collections.Counter(cls(e) for e in els)),
           "names": {"missing": sorted(n for n in want if n not in names)[:50], "missing_n": sum(1 for n in want if n not in names),
                     "extra": sorted(n for n in names if n not in want)[:50], "extra_n": sum(1 for n in names if n not in want),
                     "twice_in_file": sorted(n for n, k in names.items() if k > 1)[:50], "twice_in_data": sorted(set(twice))[:50]},
           "no_body": dict(collections.Counter(str(why.get(e.id()) or "no reason recorded") for e in bare)),
           "body_in_file_none_in_viewer": unmatched,
           "geometry": {"checked": len(look), "fasteners_sampled": len(fasteners[::EVERY]), "tol_m": TOL_M,
                        "did_not_tessellate": sorted(e.Name for e in look if e.id() not in got)[:50],
                        "did_not_tessellate_n": sum(1 for e in look if e.id() not in got),
                        "off_n": len(off), "off_by_class": dict(by_class), "off": sorted(off, key=lambda r: -r["off_m"])[:50]},
           "structure": {"projects": len(f.by_type("IfcProject")), "storeys": len(f.by_type("IfcBuildingStorey")),
                         "in_no_storey": sum(1 for e in els if e.id() not in housed), "ids_used_twice": sum(1 for n in ids.values() if n > 1),
                         "schema": f.schema}}
    if validate:
        import ifcopenshell.validate
        log = ifcopenshell.validate.json_logger()
        ifcopenshell.validate.validate(f, log)
        out["validation"] = {"errors": len(log.statements), "first": [str(s.get("message"))[:200] for s in log.statements[:5]]}
    return out


def failed(out):
    g, n, s = out.get("geometry", {}), out.get("names", {}), out.get("structure", {})
    return bool(out.get("missing_file") or n.get("missing_n") or n.get("extra_n") or n.get("twice_in_file") or g.get("did_not_tessellate_n")
                or g.get("off_n") or s.get("in_no_storey") or s.get("ids_used_twice") or (out.get("validation") or {}).get("errors"))


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    out = check(args[0], args[1] if len(args) > 1 else None, "--validate" in argv)
    os.makedirs(os.path.join(args[0], "check"), exist_ok=True)
    json.dump(out, open(os.path.join(args[0], "check", "ifc_check.json"), "w"), indent=1)
    if out.get("missing_file"):
        print(f"{os.path.basename(os.path.abspath(args[0]))}: no IFC file at {out['file']}")
    else:
        g, n = out["geometry"], out["names"]
        print(f"{os.path.basename(os.path.abspath(args[0]))}: {sum(out['elements'].values())} elements, {out['bytes'] // 1024} KB | names missing {n['missing_n']} extra {n['extra_n']} "
              f"| no body {sum(out['no_body'].values())} {out['no_body']} | geometry checked {g['checked']}: did not tessellate {g['did_not_tessellate_n']}, "
              f"off the viewer mesh by more than {TOL_M} m {g['off_n']} {g['off_by_class']} | in no storey {out['structure']['in_no_storey']}"
              + (f" | validation errors {out['validation']['errors']} {out['validation']['first'][:2]}" if "validation" in out else ""))
    sys.exit(1 if failed(out) else 0)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
