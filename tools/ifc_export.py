"""Steel model -> IFC4 file, the 3D deliverable: members, connection plates, bolts and anchor rods.

usage: python3 tools/ifc_export.py <set_dir> [out.ifc]        (default <set_dir>/out/model.ifc)
Members come from the file the viewer uses (data/model_members_display.json when data/conn_meshes.json exists, else
model_members.json) and are mirrored in Y when the plan frame is left-handed, as the viewer does. Units: metres.
Members: IfcBeam, IfcColumn, IfcMember (BRACE, else USERDEFINED with the kind) as an extruded AISC profile placed as
build3d.member_mesh draws it (beams hang from p0/p1 as top of steel, columns turn by "web", "roll" turns the section);
W/M/S/HP copes cut the flanges back as build3d does (IfcBooleanResult DIFFERENCE with a block per cut, type CSG).
No body, listed with the reason: unsized, size missing from the AISC table, zero length, column along its own web line.
HSS walls are nominal (design wall / 0.93) with corner radii 2t/t (capped to keep a flat side) and W-shape fillets are
solved from lb/ft, so a solid at 490 lb/ft3 weighs the AISC lb/ft. 2L draws as two angles back to back (spacing from the
designation, else none).
Connection pieces (data/conn_meshes.json, metres) become IfcPlate and IfcMechanicalFastener (BOLT, ANCHORBOLT) as
IfcPolygonalFaceSet; welds are counted in the building's Pset, not drawn.
Misc steel (tools/misc_steel.py, when data/misc_members.json / misc_meshes.json exist): member rows become IfcMember
(USERDEFINED, ObjectType the category) through the same profiles, columns turned web "x" as misc_steel draws them; plate
rows ("plate" {t_in, w_in}) are a t x w rectangle centred on the line (t across, w up); the Pset adds category, part,
supply, design, basis, source, weight_lb. Misc meshes that are not members (rail runs, treads, landings, grating boxes)
become IfcRailing (rails) or IfcBuildingElementProxy (USERDEFINED, ObjectType the category) as IfcPolygonalFaceSet.
Mirrored, misc member ends are swapped so an L or C sits where the viewer draws its mirrored mesh.
Joists (tools/joists.py, when data/joist_meshes.json exists): one IfcBeam JOIST per placed joist or joist girder, its two
chords as an IfcPolygonalFaceSet, in its level's storey; the Pset gives designation, kind, depth, drawn length, seat.
A frame member whose size is a joist or joist girder designation (no rolled section) keeps its member entity and takes
the same two chords as its body (joists.member_mesh), PredefinedType JOIST.
The section a body is drawn with comes from build3d.drawn_size, as the viewer's does: the member's own size; a size the
set's config.json maps in "draw_as" ({"BRB-1": "HSS8X8X1/2"}: a brace sold by its maker, shown at its largest casing); one
channel of a pair (2-C8X11.5); on a metric set (config "units") the nearest table section. Description and size keep
the set's own designation, and the Pset "body" says the body is a stand-in for display.
The set's own file (out/model.ifc) also writes check/ifc.json {elements by class, no_body by reason, stand_ins by kind,
storeys, welds_counted}: tools/gate.py counts it and tools/regress.py replays it. tools/ifc_check.py reads the file back.
Concrete under the column bases the set gives evidence for (steel_viewer.concrete_bases, when the connection files exist)
is written as IfcFooting, ObjectType "column base (symbol)": a block for display, its Pset says no size is read and it is
not in the estimate.
Storeys: one per model level at its lowest frame member end; members without a level go to a "Frame" storey; connection
pieces go to their member's storey; misc members go to their level's storey when the frame has it, else to "Frame";
misc mesh pieces carry no level and go to "Frame".
Every GlobalId hashes the set folder name and the element's name, so re-exporting an unchanged model keeps its ids.
"""
import csv
import hashlib
import json
import math
import os
import sys
import time
from collections import Counter, defaultdict
from fractions import Fraction

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import build3d  # noqa: E402
import ifcopenshell  # noqa: E402
import ifcopenshell.api.context  # noqa: E402
import ifcopenshell.api.unit  # noqa: E402
import ifcopenshell.guid  # noqa: E402

FT, IN = build3d.FT, build3d.IN
PSET = "SteelTakeoff"
I_TYPES = ("W", "M", "S", "HP")


def load_shapes():
    """build3d's AISC dimensions plus lb/ft."""
    shapes = build3d.load_shapes()
    for r in list(csv.reader(open(build3d.SHAPES, encoding="utf-8")))[3:]:
        if r[1] and r[5] not in ("", "-", "–"):
            shapes[r[1].upper()]["lb_ft"] = float(r[5])
    return shapes


def inches(s):
    return float(sum(Fraction(p) for p in s.split("-")))


def profiles(f, sec, size, roll):
    """Profiles placed in build3d's section plane (w across, h up; inches) and the least w of the unrolled section."""
    t, d, bf, tw, tf = sec["type"], sec["d"], sec["bf"], sec["tw"], sec["tf"]
    if t in I_TYPES:
        a0 = 2 * bf * tf + (d - 2 * tf) * tw
        extra = sec.get("lb_ft", 0) * 144 / 490 - a0         # the table has no k: the root fillets carry the rest of lb/ft
        r = min(math.sqrt(extra / (4 - math.pi)), (bf - tw) / 2, d / 2 - tf) if extra > 0 else None
        parts = [("IfcIShapeProfileDef", dict(OverallWidth=bf, OverallDepth=d, WebThickness=tw, FlangeThickness=tf,
                                               FilletRadius=r), 0, (0, 0))]
        wmin = -bf / 2
    elif t in ("C", "MC"):
        parts, wmin = [("IfcUShapeProfileDef", dict(Depth=d, FlangeWidth=bf, WebThickness=tw, FlangeThickness=tf), 0, (bf / 2, 0))], 0
    elif t in ("WT", "ST", "MT"):
        parts, wmin = [("IfcTShapeProfileDef", dict(Depth=d, FlangeWidth=bf, WebThickness=tw, FlangeThickness=tf), 0, (0, 0))], -bf / 2
    elif t in ("L", "2L"):
        leg_v, leg_h, th = d, bf or d, tw or tf
        parts, wmin = [("IfcLShapeProfileDef", dict(Depth=leg_v, Width=leg_h, Thickness=th), 0, (leg_h / 2, 0))], 0
        if t == "2L":                                       # second angle mirrored about the web plane: legs swapped, +90 deg
            x = build3d.norm(size).rstrip("LSB").split("X")
            s = inches(x[3]) if len(x) > 3 else 0.0
            parts = [(c, a, ang, (s / 2 + leg_h / 2, 0)) for c, a, ang, _ in parts] + [
                ("IfcLShapeProfileDef", dict(Depth=leg_h, Width=leg_v, Thickness=th), 90, (-s / 2 - leg_h / 2, 0))]
            wmin = -s / 2 - leg_h
    elif t == "HSS" and sec["kind"] == "box":
        w = tw / 0.93                                       # AISC lb/ft uses the nominal wall (design wall = 0.93 nominal)
        ro = min(2 * w, min(bf, d) / 2 - 0.05)              # HSS8X2X1/2: 2t = B/2 leaves no flat side and the body fails
        parts, wmin = [("IfcRectangleHollowProfileDef", dict(XDim=bf, YDim=d, WallThickness=w, InnerFilletRadius=max(ro - w, 0),
                                                             OuterFilletRadius=ro), 0, (0, 0))], -bf / 2
    elif t in ("HSS", "PIPE"):
        parts, wmin = [("IfcCircleHollowProfileDef", dict(Radius=d / 2, WallThickness=(tw / 0.93) if tw else 0.25), 0, (0, 0))], -d / 2
    else:
        raise KeyError(size)
    out = []
    for cls, dims, ang, (cw, ch) in parts:
        if roll:                                            # build3d's roll: (w, h) -> (h, -w)
            ang, cw, ch = ang - 90, ch, -cw
        pos = f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((cw * IN, ch * IN)),
                                          f.createIfcDirection((math.cos(math.radians(ang)), math.sin(math.radians(ang)))) if ang else None)
        out.append(f.create_entity(cls, ProfileType="AREA", ProfileName=size, Position=pos,
                                   **{k: v * IN for k, v in dims.items() if v is not None}))
    return out, wmin


def export(set_dir, out=None, shapes=None):
    t0 = time.time()
    set_dir = os.path.abspath(set_dir)
    out = out or os.path.join(set_dir, "out", "model.ifc")
    J = lambda n: json.load(open(os.path.join(set_dir, "data", n)))
    has_conn = os.path.exists(os.path.join(set_dir, "data", "conn_meshes.json"))
    members = J("model_members_display.json" if has_conn else "model_members.json")
    conn = J("connections.json") if has_conn else {}
    meshes = J("conn_meshes.json") if has_conn else []
    has = lambda n: os.path.exists(os.path.join(set_dir, "data", n))
    misc = [dict(m, web="x" if m["kind"] == "column" else None, misc=True, src=None, source=m.get("src"))
            for m in (J("misc_members.json") if has("misc_members.json") else [])]
    names = {m["name"] for m in misc}
    misc_meshes = [r for r in J("misc_meshes.json") if r["name"] not in names] if has("misc_meshes.json") else []
    joist_meshes = J("joist_meshes.json") if has("joist_meshes.json") else []    # tools/joists.py: display meshes of the counted joists
    joist_rows = {f"joist {j['id']} {j['designation']}": j for j in (J("joists.json")["joists"] if joist_meshes else [])}
    members, meshes = members + misc, meshes + misc_meshes + joist_meshes
    import joists
    import steel_viewer
    bases = steel_viewer.column_bases(set_dir, [m for m in members if not m.get("misc")])[0] if has_conn else []    # concrete under evidenced bases
    wall_meshes = J("wall_meshes.json") if has("wall_meshes.json") else []       # tools/walls.py: walls that carry steel, symbols
    meshes = meshes + bases + wall_meshes
    mirror = steel_viewer.left_handed(set_dir)
    if mirror:                                              # as the viewer: page y down with X right is seen from above
        members = [dict(m, p0=[m["p0"][0], -m["p0"][1], m["p0"][2]], p1=[m["p1"][0], -m["p1"][1], m["p1"][2]]) for m in members]
        # the viewer mirrors the misc meshes but rebuilds the frame: swapped ends flip uw = ax x uh back to the mirrored mesh
        members = [dict(m, p0=m["p1"], p1=m["p0"]) if m.get("misc") else m for m in members]
        meshes = [dict(r, verts=[-c if i % 3 == 1 else c for i, c in enumerate(r["verts"])], faces=[g[::-1] for g in r["faces"]])
                  for r in meshes]
    shapes = shapes or load_shapes()

    seed = os.path.basename(set_dir)
    gid = lambda key: ifcopenshell.guid.compress(hashlib.md5(f"{seed}|{key}".encode()).hexdigest())
    f = ifcopenshell.file(schema="IFC4")
    project = f.create_entity("IfcProject", GlobalId=gid("project"), Name=seed)
    ifcopenshell.api.unit.assign_unit(f, length={"is_metric": True, "raw": "METERS"})
    model = ifcopenshell.api.context.add_context(f, context_type="Model")
    body = ifcopenshell.api.context.add_context(f, context_type="Model", context_identifier="Body",
                                                target_view="MODEL_VIEW", parent=model)
    P = lambda c: f.createIfcCartesianPoint(tuple(float(x) for x in c))
    D = lambda c: f.createIfcDirection(tuple(float(x) for x in c))
    origin = f.createIfcAxis2Placement3D(P((0, 0, 0)))
    zdir = D((0, 0, 1))
    place = lambda a=origin: f.createIfcLocalPlacement(None, a)      # absolute: storey elevation is an attribute only

    def value(v):
        if isinstance(v, (int, float)):
            return f.createIfcReal(float(v))
        return f.createIfcLabel(str(v)) if len(str(v)) <= 255 else f.createIfcText(str(v))

    def pset(key, obj, props):
        vals = [f.createIfcPropertySingleValue(k, None, value(v), None) for k, v in props.items() if v not in (None, "", [])]
        ps = f.create_entity("IfcPropertySet", GlobalId=gid("pset " + key), Name=PSET, HasProperties=vals)
        f.create_entity("IfcRelDefinesByProperties", GlobalId=gid("props " + key), RelatedObjects=[obj], RelatingPropertyDefinition=ps)

    def shape(items, kind):
        return f.createIfcProductDefinitionShape(None, None, [f.createIfcShapeRepresentation(body, "Body", kind, items)])

    def faceset(r, closed):
        v = [r["verts"][i:i + 3] for i in range(0, len(r["verts"]), 3)]
        return f.createIfcPolygonalFaceSet(f.createIfcCartesianPointList3D([tuple(round(c, 6) for c in p) for p in v]), closed,
                                           [f.createIfcIndexedPolygonalFace([i + 1 for i in g]) for g in r["faces"]], None)

    contained, no_body, cache = defaultdict(list), Counter(), {}
    cfg = os.path.join(set_dir, "config.json")                  # "draw_as" and "units": build3d.drawn_size, as the viewer draws
    config = json.load(open(cfg)) if os.path.exists(cfg) else {}
    stand_ins = Counter()
    elev = {}
    for m in members:
        lv = m.get("level") or "Frame"
        if not m.get("misc"):                               # a misc piece set below its level would lower the storey
            elev[lv] = min(elev.get(lv, 1e9), m["p0"][2], m["p1"][2])
    level_of = {m["name"]: m.get("level") or "Frame" for m in members if not m.get("misc")}

    for m in members:
        p0, p1 = [c * FT for c in m["p0"]], [c * FT for c in m["p1"]]
        L = math.dist(p0, p1)
        size, stand_in = build3d.drawn_size(m.get("size"), shapes, config)                   # the section drawn: its own, else a stand-in
        sec, pl = shapes.get(size) if size else None, m.get("plate")
        size = size or (build3d.norm(m["size"]) if m.get("size") else None)                  # a misc plate keeps its own label
        rep, why = None, ("zero length" if L < 1e-6 else "unsized" if not size else "size not in the AISC table" if not (sec or pl) else None)
        chords = joists.member_mesh(m) if why == "size not in the AISC table" and m["kind"] == "beam" and not m.get("misc") else None
        if not why:
            ax, uw, uh, L = build3d.frame(p0, p1, "beam" if pl else m["kind"], m.get("web"))   # misc plates: beam frame
            if math.hypot(*uw) < 1e-6:                      # build3d's frame has no width direction: its mesh is flat too
                why = "column along its web direction"
        if not why:
            key = (size, bool(m.get("roll")), pl and (pl["t_in"], pl["w_in"]))
            if key not in cache:
                cache[key] = ([f.create_entity("IfcRectangleProfileDef", ProfileType="AREA", ProfileName=size,
                                               Position=f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((0.0, 0.0))),
                                               XDim=pl["t_in"] * IN, YDim=pl["w_in"] * IN)], 0) if pl else profiles(f, sec, size, key[1])
            profs, wmin = cache[key]
            if m["kind"] in ("beam", "link") and m.get("top_of_steel", True) and not pl:   # a misc plate is centred on its line
                top = -wmin if key[1] else sec["d"] / 2
                p0 = [p0[i] - uh[i] * top * IN for i in range(3)]
            # local Z runs from the p1 end back to p0, so local (X, Y) is build3d's (uw, uh) in a right-handed frame
            o = [p0[i] + ax[i] * L for i in range(3)]
            placement = place(f.createIfcAxis2Placement3D(P(o), D([-a for a in ax]), D(uw)))
            items = [f.createIfcExtrudedAreaSolid(p, None, zdir, L) for p in profs]
            cope = m.get("cope") or {}
            if cope and sec["type"] in I_TYPES:
                for j, k in ((0, 0), (1, 2)):               # build3d's flange rects; 0.04 in past the outer faces for a clean cut
                    w0, w1, h0, h1 = build3d.rects(sec, size)[k]
                    w0, w1, h0, h1 = w0 - 0.04, w1 + 0.04, h0 - 0.04 * (k == 2), h1 + 0.04 * (k == 0)
                    if key[1]:
                        w0, w1, h0, h1 = h0, h1, -w1, -w0
                    for end in ("a", "b"):                  # local z=0 is end b (p1), z=L is end a (p0)
                        c = (cope.get(end) or [0, 0])[j] * IN
                        if c:
                            corner = P((w0 * IN, h0 * IN, L - c if end == "a" else -0.001))
                            blk = f.createIfcBlock(f.createIfcAxis2Placement3D(corner), (w1 - w0) * IN, (h1 - h0) * IN, c + 0.001)
                            items = [f.createIfcBooleanResult("DIFFERENCE", items[0], blk)]
            rep = shape(items, "CSG" if items[0].is_a("IfcBooleanResult") else "SweptSolid")
        elif chords:                                        # a joist girder in the frame: two chords, as the counted joists
            placement, why, rep = place(), None, shape([faceset(chords, False)], "Tessellation")
        else:
            placement = place(f.createIfcAxis2Placement3D(P(p0)))
            no_body[("misc " if m.get("misc") else "") + why + (f" {m['size']}" if m.get("size") else "")] += 1
        cls, ptype = {"beam": ("IfcBeam", "JOIST" if chords else "BEAM"), "column": ("IfcColumn", "COLUMN"), "brace": ("IfcMember", "BRACE")}.get(
            m["kind"], ("IfcMember", "USERDEFINED")) if not m.get("misc") else ("IfcMember", "USERDEFINED")
        src, ek = m.get("src") or {}, ("misc " if m.get("misc") else "member ") + m["name"]
        e = f.create_entity(cls, GlobalId=gid(ek), Name=m["name"], Description=m.get("size"),
                            ObjectType=(m.get("category") or m["kind"]) if ptype == "USERDEFINED" else None, ObjectPlacement=placement,
                            Representation=rep, Tag=m.get("mark") or src.get("id"), PredefinedType=ptype)
        pset(ek, e, {"size": m.get("size"), "kind": m["kind"], "level": m.get("level"), "mark": m.get("mark"),
                     "sheet": src.get("sheet"), "source_id": src.get("id"), "callout": src.get("callout"),
                     "web": m.get("web"), "roll": m.get("roll"), "cope": json.dumps(m["cope"]) if m.get("cope") else None,
                     "length_ft": round(L / FT, 3), "flags": "; ".join(m.get("flags") or []), "no_body": why,
                     "body": "two chords for display: counted, not weighed" if chords else stand_in if rep else None,
                     "category": m.get("category"), "part": m.get("part"), "supply": m.get("supply"), "design": m.get("design"),
                     "basis": m.get("basis"), "source": m.get("source"), "weight_lb": m.get("weight_lb"),
                     "plate": json.dumps(pl) if pl else None})
        if rep and stand_in and not chords:
            stand_ins["config stand-in" if "not a rolled shape" in stand_in else "one channel of a pair" if "pair" in stand_in else "nearest AISC section (metric set)"] += 1
        contained[(m.get("level") if m.get("level") in elev else "Frame") if m.get("misc") else level_of[m["name"]]].append(e)

    plates = {p["name"]: p for p in conn.get("plates", [])}
    plates.update({n.rsplit(" ", 2)[0]: p for n, p in list(plates.items()) if n.startswith("splice ")})  # bolts name "splice <id>"

    def owner(name):                                        # "bolt <plate> 0-1", "anchor <column> 2" -> member
        s = name
        while s:
            if s in plates:
                return plates[s]["member"]
            if s in level_of:
                return s
            s = s.rpartition(" ")[0]

    for r in meshes:
        if r.get("layer") == "welds":
            continue
        v = [r["verts"][i:i + 3] for i in range(0, len(r["verts"]), 3)]
        misc_r, joist = r.get("layer") == "misc", joist_rows.get(r["name"]) if r.get("layer") == "joists" else None
        # a misc mesh may be many boxes, a joist is two chords: not one closed shell
        fs = faceset(r, not (misc_r or joist))
        kind = r["collection"].split("/", 1)[-1]
        common = dict(Name=r["name"], ObjectPlacement=place(), Representation=shape([fs], "Tessellation"))
        if joist:                                           # counted, not weighed: the supplier designs and prices it
            e = f.create_entity("IfcBeam", GlobalId=gid("joist " + joist["id"]), Description=joist["designation"], PredefinedType="JOIST", **common)
            d = joist["depth_in"]
            props, mem = {"designation": joist["designation"], "kind": joist["kind"], "level": joist["level"], "length_ft": joist["drawn_ft"],
                          "depth_in": d if not isinstance(d, list) else f"{d[0]:g} to {d[1]:g}", "seat": joist.get("seat"),
                          "sheet_page": joist["page"], "source": joist["source"], "flags": joist.get("flag"),
                          "body": "two chords for display: counted, not weighed"}, None
        elif r.get("layer") == "foundations":                  # steel_viewer.concrete_bases: a symbol, as the viewer draws it
            wall = r["name"].startswith("concrete wall")        # tools/walls.py: a wall line off the foundation plan, to the steel it carries
            mem = None if wall else r["name"][len("concrete base under "):].split(" (symbol", 1)[0]
            e = f.create_entity("IfcWall" if wall else "IfcFooting", GlobalId=gid(("wall " if wall else "footing ") + r["name"]),
                                ObjectType="bearing wall (symbol)" if wall else "column base (symbol)", PredefinedType="USERDEFINED", **common)
            props = {"member": mem, "body": ("symbol for display: a wall line on the foundation plan, drawn to the steel that bears on it; its height, openings and joints are not read; "
                                             "concrete, not in the estimate") if wall else "symbol for display: no pier or footing size is read; concrete, not in the estimate"}
        elif misc_r:
            e = f.create_entity("IfcRailing" if kind == "rail" else "IfcBuildingElementProxy", GlobalId=gid("misc " + r["name"]),
                                ObjectType=kind, PredefinedType="USERDEFINED", **common)
            props, mem = {"category": kind}, None
        elif kind in ("bolts", "anchor rods"):
            edges = sorted(math.dist(v[0], v[k]) for k in (1, 3, 4))  # connections.box: v1, v3, v4 are v0's three edges
            mem = owner(r["name"].split(" ", 1)[1])
            e = f.create_entity("IfcMechanicalFastener", GlobalId=gid("fastener " + r["name"]), NominalDiameter=edges[0],
                                NominalLength=edges[-1], PredefinedType="BOLT" if kind == "bolts" else "ANCHORBOLT", **common)
            props = {"kind": kind, "d_in": round(edges[0] / IN, 4), "length_in": round(edges[-1] / IN, 2), "member": mem}
        else:
            p = plates.get(r["name"], {})
            mem = p.get("member") or owner(r["name"])
            e = f.create_entity("IfcPlate", GlobalId=gid("plate " + r["name"]), ObjectType=kind, PredefinedType="USERDEFINED", **common)
            props = dict({"kind": kind, "member": mem, "end": p.get("end"), "t_in": p.get("t_in"), "weight_lb": p.get("weight_lb"),
                          "flags": "; ".join(p.get("flags") or [])}, **(p.get("dims") or {}))
        pset(e.is_a() + " " + r["name"], e, props)
        contained[joist["level"] if joist and joist["level"] in elev else level_of.get(mem, "Frame")].append(e)

    site = f.create_entity("IfcSite", GlobalId=gid("site"), Name="Site", ObjectPlacement=place(), CompositionType="ELEMENT")
    building = f.create_entity("IfcBuilding", GlobalId=gid("building"), Name=seed, ObjectPlacement=place(), CompositionType="ELEMENT")
    elev.setdefault("Frame", min(elev.values()) if elev else 0.0)
    storeys = []
    for lv in sorted(contained, key=lambda k: elev[k]):
        st = f.create_entity("IfcBuildingStorey", GlobalId=gid("storey " + lv), Name=lv, ObjectPlacement=place(),
                             CompositionType="ELEMENT", Elevation=elev[lv] * FT)
        f.create_entity("IfcRelContainedInSpatialStructure", GlobalId=gid("contains " + lv), RelatingStructure=st,
                        RelatedElements=contained[lv])
        storeys.append(st)
    for key, parent, kids in (("project", project, [site]), ("site", site, [building]), ("building", building, storeys)):
        f.create_entity("IfcRelAggregates", GlobalId=gid("aggregates " + key), RelatingObject=parent, RelatedObjects=kids)
    welds = conn.get("welds", [])
    wsum = Counter((w["kind"], w["size_in"]) for w in welds)
    lsum = Counter()
    for w in welds:
        lsum[(w["kind"], w["size_in"])] += w["length_in"] / 12
    drawn_bolts = sum(1 for r in meshes if r.get("collection", "").endswith("/bolts"))
    not_drawn = {"bolts": sum(b.get("n", 0) for b in conn.get("bolts", [])) - drawn_bolts if conn.get("bolts") else 0,
                 "joists": len(J("joists.json").get("not_drawn") or []) if joist_meshes else 0}
    pset("building welds", building, dict({"welds_n": len(welds), "bolts_counted_not_drawn": not_drawn["bolts"], "joists_counted_not_drawn": not_drawn["joists"]},
                                          **{f"weld {k} {z} in: n": n for (k, z), n in wsum.items()},
                                          **{f"weld {k} {z} in: ft": round(v, 1) for (k, z), v in lsum.items()}))

    ids = [e.GlobalId for e in f.by_type("IfcRoot")]
    dup = [g for g, n in Counter(ids).items() if n > 1]
    assert not dup, f"duplicate names give duplicate GlobalIds: {[f.by_guid(g).Name for g in dup[:5]]}"
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    f.write(out)
    kinds = Counter(e.is_a() + (" " + e.PredefinedType if e.is_a() in ("IfcBeam", "IfcMember", "IfcMechanicalFastener") else "")
                    for e in f.by_type("IfcElement"))
    print(f"{out}: {os.path.getsize(out) // 1024} KB in {time.time() - t0:.1f} s; {dict(kinds)}; "
          f"storeys {len(storeys)}; welds counted {len(welds)}; mirrored Y: {mirror}"
          + (f"; misc {len(misc)} members, {len(misc_meshes)} other pieces" if misc or misc_meshes else ""))
    print(f"  no body ({sum(no_body.values())}): {dict(no_body)}" + (f"; drawn as a stand-in: {dict(stand_ins)}" if stand_ins else ""))
    if os.path.abspath(out) == os.path.join(set_dir, "out", "model.ifc"):     # the set's own file: the gate and the replay read this
        os.makedirs(os.path.join(set_dir, "check"), exist_ok=True)
        json.dump({"file": "out/model.ifc", "elements": dict(sorted(kinds.items())), "no_body": dict(sorted(no_body.items())),
                   "stand_ins": dict(sorted(stand_ins.items())), "counted_not_drawn": {k: v for k, v in not_drawn.items() if v}, "display_only": {k: n for k, n in (("concrete base symbols", len(bases)), ("wall symbols", len(wall_meshes))) if n}, "storeys": len(storeys), "welds_counted": len(welds), "mirrored_y": mirror},
                  open(os.path.join(set_dir, "check", "ifc.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    export(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
