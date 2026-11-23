"""Load-path check: every structural member reaches the ground through
real face contacts, and carries its ends on something.

check_contacts only asks whether a member touches *anything*. Experiment
17 passed it with 261 slab ends unseated and 30 facade panels hanging
off their slab. This check builds a contact graph from opposed coplanar
face patches of finite area, then searches it from the roots:

  roots      members whose `role` is in ROOT_ROLES (footings, piers...)
             or with a piece in the viewer's foundations `layer`;
             if the model has none, the steel base plates (`conn` =
             "base_plate"), for a steel-only takeoff without foundations
  load path  members whose role is in LOAD_ROLES, and connection pieces
             (any piece with a `conn` property). Only these carry load,
             so a beam touching nothing but deck is unreached.
  ends       beams, girders, joists, braces, girts and purlins need a
             contact near both ends, columns near their bottom end (a
             column hung from the beams above it is reached, yet fails
             here). The member axis is its `axis` property (unit vector).
  others     anything else (deck, cladding) must touch a reached
             member.

Pieces are grouped into members by their `member` property (the plates
of one section), else by name. Every piece must be a convex polyhedron
with outward-wound faces; an inward face raises ValueError rather than
reading as "no contact".

Units: vertices in any unit; `unit` is model units per metre (1 for a
Blender scene, 1000 for members.json in mm at 1:1). TOL, MIN_AREA and
END_ZONE are in metres. MIN_AREA (1 cm2) only drops numerical slivers:
the smallest real contact, a 3/8 in x 9 in shear tab edge welded to a
column, is about 22 cm2; line and point contacts have no area at all.

Pure-Python core `check_load_path(records)`; records are dicts with
`name`, `verts` [[x, y, z], ...], `faces` [[i, ...], ...], `props` and
optionally `layer` (members.json records have all of these).
Blender adapter `scene_records()`; on a saved model:

    blender --background model.blend --python-exit-code 1 --python tools/check_connections.py

Provenance: experiment 17 Astra's one-off check_brackets_v07.py (opposed
face cover) and check_connections_v06.py (search from primary
structure), promoted for the steel spike.
"""
import itertools
import math
import sys
from collections import deque

sys.path.insert(0, __file__.rsplit("check_connections.py", 1)[0] or ".")
from geometry2d import area, clip  # noqa: E402

ROOT_ROLES = {"footing", "pier", "foundation", "grade_beam", "pile_cap"}
LOAD_ROLES = {"column", "beam", "girder", "joist", "brace", "girt", "purlin", "connection"}
BOTH_ENDS = {"beam", "girder", "joist", "brace", "girt", "purlin"}
TOL, MIN_AREA, END_ZONE = 0.002, 1e-4, 0.3


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unit(a):
    n = math.sqrt(_dot(a, a))
    return (a[0] / n, a[1] / n, a[2] / n)


def _mean(pts):
    return tuple(sum(p[i] for p in pts) / len(pts) for i in range(3))


def _faces(name, verts, faces):
    """[(normal, plane offset, points)] of a convex piece; inward faces raise."""
    centre = _mean(verts)
    out = []
    for f in faces:
        pts = [tuple(verts[i]) for i in f]
        n = (0.0, 0.0, 0.0)
        for p, q in zip(pts, pts[1:] + pts[:1]):  # Newell normal
            n = (n[0] + (p[1] - q[1]) * (p[2] + q[2]), n[1] + (p[2] - q[2]) * (p[0] + q[0]),
                 n[2] + (p[0] - q[0]) * (p[1] + q[1]))
        if _dot(n, n) < 1e-24:
            continue
        n = _unit(n)
        if _dot(n, _sub(_mean(pts), centre)) <= 0:
            raise ValueError(f"{name}: face {f} is wound inwards")
        out.append((n, _dot(n, pts[0]), pts))
    return out


def _patch(fa, fb, tol, min_area):
    """Centroid of the contact patch of two opposed coplanar faces, or None."""
    (na, da, pa), (nb, db, pb) = fa, fb
    if _dot(na, nb) > -0.9999 or abs(da + db) > tol:
        return None
    u = _unit(_cross(na, (1.0, 0.0, 0.0) if abs(na[0]) < 0.9 else (0.0, 1.0, 0.0)))
    v = _cross(na, u)
    a2 = [(_dot(p, u), _dot(p, v)) for p in pa]
    b2 = [(_dot(p, u), _dot(p, v)) for p in pb]
    cb = (sum(p[0] for p in b2) / len(b2), sum(p[1] for p in b2) / len(b2))
    poly = a2
    for p, q in zip(b2, b2[1:] + b2[:1]):
        n = (p[1] - q[1], q[0] - p[0])
        if n[0] * (cb[0] - p[0]) + n[1] * (cb[1] - p[1]) < 0:
            n = (-n[0], -n[1])
        poly = clip(poly, p, n)
        if len(poly) < 3:
            return None
    if area(poly) < min_area:
        return None
    x = sum(p[0] for p in poly) / len(poly)
    y = sum(p[1] for p in poly) / len(poly)
    return tuple(u[i] * x + v[i] * y + na[i] * da for i in range(3))


def check_load_path(records, unit=1.0):
    """Report dict: roots, root_kind, unreached, open_ends, unsupported, members, ok."""
    tol, min_area, zone = TOL * unit, MIN_AREA * unit ** 2, END_ZONE * unit
    members = {}
    pieces = []
    for r in records:
        props = r.get("props") or {}
        key = props.get("member") or r["name"]
        m = members.setdefault(key, {"role": None, "conn": None, "axis": None, "found": False, "verts": []})
        m["found"] = m["found"] or r.get("layer") == "foundations"
        m["role"] = m["role"] or props.get("role")
        m["conn"] = m["conn"] or props.get("conn")
        m["axis"] = m["axis"] or props.get("axis")
        m["verts"] += [tuple(v) for v in r["verts"]]
        lo = [min(v[i] for v in r["verts"]) - tol for i in range(3)]
        hi = [max(v[i] for v in r["verts"]) + tol for i in range(3)]
        pieces.append((key, _faces(r["name"], r["verts"], r["faces"]), lo, hi))
    for m in members.values():
        if m["conn"] and not m["role"]:
            m["role"] = "connection"

    contacts = {k: [] for k in members}  # member -> [(other, centroid)]
    for (ka, fa, loa, hia), (kb, fb, lob, hib) in itertools.combinations(pieces, 2):
        if ka == kb or any(loa[i] > hib[i] or lob[i] > hia[i] for i in range(3)):
            continue
        for x in fa:
            for y in fb:
                c = _patch(x, y, tol, min_area)
                if c:
                    contacts[ka].append((kb, c))
                    contacts[kb].append((ka, c))

    roots = [k for k, m in members.items() if m["role"] in ROOT_ROLES or m["found"]]
    root_kind = "footings"
    if not roots:
        roots = [k for k, m in members.items() if m["conn"] == "base_plate"]
        root_kind = "base plates" if roots else "none"
    structural = {k for k, m in members.items() if m["role"] in LOAD_ROLES or k in roots}
    reached, queue = set(roots), deque(roots)
    while queue:
        k = queue.popleft()
        for other, _ in contacts[k]:
            if other in structural and other not in reached:
                reached.add(other)
                queue.append(other)

    open_ends = []
    for k, m in members.items():
        if m["axis"] is None or m["role"] not in BOTH_ENDS | {"column"}:
            continue
        ax = _unit(m["axis"])
        ts = [_dot(v, ax) for v in m["verts"]]
        t0, t1 = min(ts), max(ts)
        z = min(zone, (t1 - t0) / 3)
        hits = [_dot(c, ax) for other, c in contacts[k] if other in structural]
        ends = {"end 0": any(t <= t0 + z for t in hits), "end 1": any(t >= t1 - z for t in hits)}
        if m["role"] == "column":
            bottom = "end 0" if ax[2] >= 0 else "end 1"
            ends = {"bottom": ends[bottom]}
        open_ends += [(k, e) for e, ok in ends.items() if not ok]

    unsupported = [k for k in members if k not in structural and not any(o in reached for o, _ in contacts[k])]
    unreached = sorted(structural - reached)
    return {"members": len(members), "roots": roots, "root_kind": root_kind, "unreached": unreached,
            "open_ends": open_ends, "unsupported": unsupported,
            "ok": bool(roots) and not (unreached or open_ends or unsupported)}


def report(result, limit=80):
    r = result
    print(f"LOAD PATH: {r['members']} members, {len(r['roots'])} roots ({r['root_kind']}), "
          f"{len(r['unreached'])} unreached, {len(r['open_ends'])} open ends, "
          f"{len(r['unsupported'])} unsupported")
    lines = ([f"  unreached    {k}" for k in r["unreached"]] + [f"  open {e:6s}  {k}" for k, e in r["open_ends"]]
             + [f"  unsupported  {k}" for k in r["unsupported"]])
    for line in lines[:limit]:
        print(line)
    if len(lines) > limit:
        print(f"  ... {len(lines) - limit} more")


def scene_records(meshes=None):
    """Records of the mesh objects of the current Blender scene, in metres."""
    import bpy
    from export_members import custom_props, group_path
    from layers import classify
    if meshes is None:
        meshes = [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.vertices) >= 4]
    return [{"name": o.name, "verts": [tuple(o.matrix_world @ v.co) for v in o.data.vertices],
             "faces": [list(p.vertices) for p in o.data.polygons], "props": custom_props(o),
             "layer": classify("", group_path(o.users_collection[0]), o.name)}
            for o in meshes]


if __name__ == "__main__":
    result = check_load_path(scene_records())
    report(result)
    if not result["ok"]:
        raise RuntimeError("load path check failed")
