import json
import os
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import build3d  # noqa: E402
import connections  # noqa: E402
import ifc_export  # noqa: E402
import ifcopenshell  # noqa: E402
import ifcopenshell.geom  # noqa: E402
import ifcopenshell.util.element  # noqa: E402
import ifcopenshell.util.shape  # noqa: E402
import ifcopenshell.validate  # noqa: E402

FT = build3d.FT
# AISC rows inline: manuals/ is not in the repo
S = lambda t, k, d, bf, tw, tf, w: {"type": t, "kind": k, "d": d, "bf": bf, "tw": tw, "tf": tf, "lb_ft": w}
SHAPES = {"W12X19": S("W", "I", 12.2, 4.01, 0.235, 0.35, 19.0), "HSS6X6X3/8": S("HSS", "box", 6.0, 6.0, 0.349, 0.349, 27.48),
          "C10X15.3": S("C", "I", 10.0, 2.6, 0.24, 0.436, 15.3), "L4X4X1/2": S("L", "angle", 4.0, 4.0, 0.5, 0.5, 12.8),
          "WT6X20": S("WT", "tee", 5.97, 8.01, 0.295, 0.515, 20.0), "L5X3X1/2": S("L", "angle", 5.0, 3.0, 0.5, 0.5, 12.8),
          "2L5X3X1/2X3/8LLBB": S("2L", "angle", 5.0, 3.0, 0.5, 0.5, 25.6),
          "HSS6.625X0.280": S("HSS", "round", 6.63, 6.63, 0.26, 0.26, 19.0), "HSS8X2X1/2": S("HSS", "box", 8.0, 2.0, 0.465, 0.465, 28.43)}
M = lambda name, kind, size, p0, p1, level=None, **kw: dict(name=name, kind=kind, size=size, p0=p0, p1=p1, level=level,
                                                            collection="c", src={"sheet": "S1", "id": name}, flags=[], **kw)
MEMBERS = [M("B1", "beam", "W12X19", [0, 0, 10], [20, 0, 10], "L1", cope={"a": [2, 0]}),
           M("C1", "column", "HSS6X6X3/8", [0, 0, 0], [0, 0, 10], web="x", mark="A-1"),
           M("B2", "beam", "C10X15.3", [0, 5, 10], [15, 8, 10], "L1", roll=True),
           M("K1", "brace", "L4X4X1/2", [0, 0, 0], [10, 5, 10]),
           M("B3", "beam", "WT6X20", [5, 0, 10], [5, 20, 10], "L1"),
           M("K2", "brace", "2L5X3X1/2X3/8LLBB", [20, 0, 0], [10, 2, 10]),
           M("C2", "column", "HSS6.625X.280", [20, 0, 0], [20, 0, 10], web="y"),
           M("B4", "beam", None, [0, 20, 10], [20, 20, 10], "L1"),
           M("B5", "beam", "W14X72", [0, 25, 10], [20, 25, 10], "L1"),
           M("B6", "beam", "W12X19", [0, 30, 10], [4, 30, 10], "L1", cope={"a": [12, 0], "b": [0, 6]}),
           M("B7", "beam", "W12X19", [0, 32, 10], [4, 32, 10], "L1"),
           M("B8", "beam", "W12X19", [0, 34, 10], [4, 34, 10], "L1", roll=True, cope={"a": [12, 0]}),
           M("Z1", "beam", "W12X19", [5, 5, 10], [5, 5, 10], "L1"),
           M("H1", "column", "HSS6X6X3/8", [0, 40, 10], [10, 40, 10], web="x"),
           M("C3", "column", "HSS8X2X1/2", [30, 0, 0], [30, 0, 10], "L0", web="x")]


def bbox(v):
    v = np.asarray(v).reshape(-1, 3)
    return np.concatenate([v.min(0), v.max(0)])


def volume(v, faces):
    v = np.asarray(v).reshape(-1, 3)
    tris = np.array([(g[0], g[k], g[k + 1]) for g in faces for k in range(1, len(g) - 1)])
    return abs(np.einsum("ij,ij->i", v[tris[:, 0]], np.cross(v[tris[:, 1]], v[tris[:, 2]])).sum()) / 6


def centroid(v, faces):
    v = np.asarray(v).reshape(-1, 3)
    tris = [(g[0], g[k], g[k + 1]) for g in faces for k in range(1, len(g) - 1)]
    a, b, c = (v[[t[i] for t in tris]] for i in range(3))
    vol = np.einsum("ij,ij->i", a, np.cross(b, c))
    return (vol[:, None] * (a + b + c)).sum(0) / 4 / vol.sum()


class IfcExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        sd = cls.sd = os.path.join(cls.tmp.name, "synthetic")
        os.makedirs(os.path.join(sd, "data"))
        plate = connections.box([0.5, 0, 9.5], [1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0], 4.5, 0.375, 9)
        bolt = connections.box([0.5, 0, 9.5], [0, 1.0, 0], [1.0, 0, 0], [0, 0, 1.0], 1.375, 0.75, 0.75)
        cap = connections.box([30, 0, 5], [1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0], 10, 4, 1)
        sbolt = connections.box([30.3, 0, 5.2], [0, 1.0, 0], [1.0, 0, 0], [0, 0, 1.0], 2, 0.875, 0.875)
        weld = connections.fillet([0.5, 0, 9], [0, 0, 1.0], 9, [1.0, 0, 0], [0, 1.0, 0], 0.25)
        rec = lambda n, c, layer, m: {"name": n, "collection": c, "kind": "mesh", "layer": layer,
                                      "verts": [x for p in m[0] for x in p], "faces": m[1]}
        data = {"model_members.json": MEMBERS, "model_members_display.json": MEMBERS,
                "connections.json": {"plates": [{"name": "tab B1 a", "kind": "shear tabs", "member": "B1", "end": "a",
                                                 "t_in": 0.375, "area_in2": 40.5, "weight_lb": 4.31,
                                                 "dims": {"w_in": 4.5, "L_in": 9.0}, "flags": ["assumed"]},
                                                {"name": "splice S1 C3 cap 0", "kind": "column splices", "member": "C3", "end": "b",
                                                 "t_in": 1, "area_in2": 40, "weight_lb": 11.3, "dims": {"w_in": 4, "L_in": 10}}],
                                     "bolts": [{"name": "tab B1 a", "n": 1, "d_in": 0.75}], "anchors": [],
                                     "welds": [{"name": "weld tab B1 a o", "kind": "tab to support", "size_in": 0.25,
                                                "length_in": 9.0, "basis": ""}]},
                "conn_meshes.json": [rec("tab B1 a", "Connections/shear tabs", "connections", plate),
                                     rec("bolt tab B1 a 0-0", "Connections/bolts", "connections", bolt),
                                     rec("splice S1 C3 cap 0", "Connections/column splices", "connections", cap),
                                     rec("bolt splice S1 C3 0 1 0 1", "Connections/bolts", "connections", sbolt),
                                     rec("weld tab B1 a o", "Welds/tab to support", "welds", weld)]}
        for n, d in data.items():
            json.dump(d, open(os.path.join(sd, "data", n), "w"))
        cls.out = ifc_export.export(sd, os.path.join(sd, "out", "a.ifc"), SHAPES)
        cls.f = ifcopenshell.open(cls.out)
        cls.settings = ifcopenshell.geom.settings()
        cls.settings.set("use-world-coords", True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def geom(self, name):
        e = next(e for e in self.f.by_type("IfcProduct") if e.Name == name)
        self.shape = ifcopenshell.geom.create_shape(self.settings, e)       # keep the shape: its geometry dies with it
        return self.shape.geometry

    def test_counts_storeys_and_psets(self):
        f = self.f
        self.assertEqual([len(f.by_type(c)) for c in ("IfcBeam", "IfcColumn", "IfcMember", "IfcPlate", "IfcMechanicalFastener")],
                         [9, 4, 2, 2, 2])
        self.assertTrue(all(e.PredefinedType == "BRACE" for e in f.by_type("IfcMember")))
        nobody = {e.Name: ifcopenshell.util.element.get_pset(e, "SteelTakeoff")["no_body"]
                  for e in f.by_type("IfcBuildingElement") if not e.Representation}
        self.assertEqual(nobody, {"B4": "unsized", "B5": "size not in the AISC table", "Z1": "zero length",
                                  "H1": "column along its web direction"})
        where = {e.Name: s.Name for s in f.by_type("IfcBuildingStorey") for r in s.ContainsElements for e in r.RelatedElements}
        self.assertEqual((where["B1"], where["C1"], where["tab B1 a"], where["bolt tab B1 a 0-0"]), ("L1", "Frame", "L1", "L1"))
        sb = next(e for e in f.by_type("IfcMechanicalFastener") if e.Name.startswith("bolt splice"))
        self.assertEqual((ifcopenshell.util.element.get_pset(sb, "SteelTakeoff")["member"], where[sb.Name]), ("C3", "L0"))
        self.assertEqual(ifcopenshell.util.element.get_pset(f.by_type("IfcPlate")[0], "SteelTakeoff")["weight_lb"], 4.31)
        self.assertEqual(ifcopenshell.util.element.get_pset(f.by_type("IfcBuilding")[0], "SteelTakeoff")["welds_n"], 1)
        bolt = f.by_type("IfcMechanicalFastener")[0]
        self.assertEqual(bolt.PredefinedType, "BOLT")
        self.assertAlmostEqual(bolt.NominalDiameter, 0.75 * 0.0254, 6)
        self.assertAlmostEqual(bolt.NominalLength, 1.375 * 0.0254, 6)

    def test_members_match_build3d(self):
        for m in MEMBERS:
            size = m["size"] and build3d.norm(m["size"])
            if size not in SHAPES or m["name"] in ("Z1", "H1"):     # no body: build3d can't mesh them either
                continue
            g = self.geom(m["name"])
            got_bb, got_c = bbox(g.verts), centroid(g.verts, np.asarray(g.faces).reshape(-1, 3))
            if size.startswith("2L"):          # build3d has no 2L: one angle and its mirror about the web plane
                v, fc = build3d.member_mesh(dict(m, size="L5X3X1/2"), SHAPES)
                p0 = np.array(m["p0"]) * FT
                uw = np.array(build3d.frame(list(p0), list(np.array(m["p1"]) * FT), m["kind"], None)[1])
                mir = lambda q: q - 2 * ((q - p0) @ uw)[..., None] * uw
                want_bb = bbox(np.vstack([np.asarray(v), mir(np.asarray(v))]))
                c = centroid(v, fc)
                want_c = (c + mir(c[None])[0]) / 2
            else:
                v, fc = build3d.member_mesh(m, SHAPES)
                want_bb, want_c = bbox(v), centroid(v, fc)
            np.testing.assert_allclose(got_bb, want_bb, atol=0.01, err_msg=m["name"])
            np.testing.assert_allclose(got_c, want_c, atol=0.002, err_msg=m["name"])   # catches a flipped or mirrored section

    def test_weight_from_volume(self):
        for name, size, length in (("B1", "W12X19", 20.0), ("C1", "HSS6X6X3/8", 10.0)):
            lb = ifcopenshell.util.shape.get_volume(self.geom(name)) / FT ** 3 * 490
            self.assertAlmostEqual(lb / (SHAPES[size]["lb_ft"] * length), 1, delta=0.02)

    def test_cope_removes_build3d_flange(self):
        vol = lambda n: ifcopenshell.util.shape.get_volume(self.geom(n))
        b6, b7 = (next(m for m in MEMBERS if m["name"] == n) for n in ("B6", "B7"))
        want = volume(*build3d.member_mesh(b7, SHAPES)) - volume(*build3d.member_mesh(b6, SHAPES))   # the IFC has fillets, so compare cuts
        self.assertAlmostEqual((vol("B7") - vol("B6")) / want, 1, delta=0.02)
        self.assertAlmostEqual(want / ((12 + 6) * 4.01 * 0.35 * 0.0254 ** 3), 1, delta=0.01)

    def test_plate_is_the_mesh(self):
        mesh = json.load(open(os.path.join(self.sd, "data", "conn_meshes.json")))[0]
        np.testing.assert_allclose(bbox(self.geom("tab B1 a").verts), bbox(mesh["verts"]), atol=1e-5)

    def test_schema_and_stable_ids(self):
        logger = ifcopenshell.validate.json_logger()
        ifcopenshell.validate.validate(self.f, logger, express_rules=True)
        self.assertEqual(logger.statements, [])
        self.geom("C3")                         # HSS8X2X1/2: corner radii capped so the body builds
        again = ifcopenshell.open(ifc_export.export(self.sd, os.path.join(self.sd, "out", "b.ifc"), SHAPES))
        ids = lambda f: sorted((e.is_a(), e.Name or "", e.GlobalId) for e in f.by_type("IfcRoot"))
        self.assertEqual(ids(self.f), ids(again))
        self.assertEqual(len({g for _, _, g in ids(self.f)}), len(self.f.by_type("IfcRoot")))


class MiscExportTests(unittest.TestCase):
    """data/misc_members.json and misc_meshes.json (tools/misc_steel.py) on top of a small frame."""

    def test_misc_members_and_pieces(self):
        frame = [M("B1", "beam", "W12X19", [0, 0, 10], [20, 0, 10], "L1"), M("C1", "column", "HSS6X6X3/8", [0, 0, 0], [0, 0, 10], "L1")]
        R = lambda name, kind, size, p0, p1, level, plate=None: dict(
            name=name, kind=kind, size=size, p0=p0, p1=p1, level=level, collection="Misc/girt", category="girt", part="girt",
            supply="SSE", design="drawn", basis="printed", src="reader: note", flags=[], length_ft=1, weight_lb=1, plate=plate)
        misc = [R("B1", "beam", "L4X4X1/2", [0, 1, 8], [20, 1, 8], "L1"),           # a frame name: ids and storeys stay apart
                R("G1", "column", "C10X15.3", [5, 1, 0], [5, 1, 10], None),
                R("P1", "beam", "PL1/4", [0, 2, 9], [10, 2, 9], "midway", {"t_in": 0.25, "w_in": 9.0}),
                R("X1", "beam", "W99X1", [0, 3, 9], [10, 3, 9], "L1")]
        rec = lambda n, c, m: {"name": n, "collection": c, "kind": "mesh", "layer": "misc", "verts": [x for p in m[0] for x in p],
                               "faces": m[1]}
        ax, uw, uh, _ = build3d.frame([0, 2, 9], [10, 2, 9], "beam", None)
        meshes = [rec(m["name"], m["collection"], build3d.member_mesh(dict(m, web="x"), SHAPES)) for m in misc[:2]] + [
            rec("P1", "Misc/girt", connections.box([5, 2, 9], ax, uw, uh, 120, 0.25, 9.0)),
            rec("RAIL1", "Misc/rail", connections.box([5, 6, 11], [1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0], 120, 1.9, 1.9)),
            rec("ST-tread-1", "Misc/stair", connections.box([5, 8, 5], [1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0], 48, 11, 1.5))]
        with tempfile.TemporaryDirectory() as tmp:
            sd = os.path.join(tmp, "misc")
            os.makedirs(os.path.join(sd, "data"))
            for n, d in {"model_members.json": frame, "misc_members.json": misc, "misc_meshes.json": meshes}.items():
                json.dump(d, open(os.path.join(sd, "data", n), "w"))
            f = ifcopenshell.open(ifc_export.export(sd, os.path.join(sd, "a.ifc"), SHAPES))
            logger = ifcopenshell.validate.json_logger()
            ifcopenshell.validate.validate(f, logger, express_rules=True)
            self.assertEqual(logger.statements, [])
            self.assertEqual([len(f.by_type(c)) for c in ("IfcBeam", "IfcColumn", "IfcMember", "IfcRailing", "IfcBuildingElementProxy")],
                             [1, 1, 4, 1, 1])
            el = {(e.is_a(), e.Name): e for e in f.by_type("IfcElement")}
            ps = ifcopenshell.util.element.get_pset(el["IfcMember", "G1"], "SteelTakeoff")
            self.assertEqual((el["IfcMember", "G1"].ObjectType, ps["category"], ps["part"], ps["supply"], ps["design"], ps["source"]),
                             ("girt", "girt", "girt", "SSE", "drawn", "reader: note"))
            self.assertEqual(ifcopenshell.util.element.get_pset(el["IfcMember", "X1"], "SteelTakeoff")["no_body"],
                             "size not in the AISC table")
            self.assertIsNone(el["IfcMember", "X1"].Representation)
            where = {e.Name + " " + e.is_a(): s.Name for s in f.by_type("IfcBuildingStorey") for r in s.ContainsElements
                     for e in r.RelatedElements}
            self.assertEqual([where[k] for k in ("B1 IfcBeam", "B1 IfcMember", "G1 IfcMember", "P1 IfcMember", "RAIL1 IfcRailing")],
                             ["L1", "L1", "Frame", "Frame", "Frame"])
            settings = ifcopenshell.geom.settings()
            settings.set("use-world-coords", True)
            os.makedirs(os.path.join(sd, "skel"))
            for flip in (1, -1):                # each misc piece where the viewer draws it: web, plate, mesh pieces; then mirrored
                if flip < 0:                    # a left-handed plan frame: the viewer mirrors the misc meshes in Y
                    json.dump({"sheets": [{"transform": {"X_ft": [1, 0, 0], "Y_ft": [0, 1, 0]}}]},
                              open(os.path.join(sd, "skel", "grids.json"), "w"))
                    f = ifcopenshell.open(ifc_export.export(sd, os.path.join(sd, "b.ifc"), SHAPES))
                for r in meshes:
                    e = next(e for e in f.by_type("IfcElement") if e.Name == r["name"] and not e.is_a("IfcBeam"))
                    sh = ifcopenshell.geom.create_shape(settings, e)
                    np.testing.assert_allclose(bbox(sh.geometry.verts), bbox(np.asarray(r["verts"]).reshape(-1, 3) * [1, flip, 1]),
                                               atol=1e-4, err_msg=f"{r['name']} flip {flip}")

    def test_joists_are_beams_of_type_joist_in_their_storey(self):
        import joists
        row = {"id": "J1-0000", "designation": "24K5", "kind": "joist", "level": "L1", "drawn_ft": 20.0, "page": 1, "source": "lines",
               "p0": [0, 5, 10], "p1": [20, 5, 10], "depth_in": 24.0}
        with tempfile.TemporaryDirectory() as sd:
            os.makedirs(os.path.join(sd, "data"))
            for n, d in {"model_members.json": MEMBERS[:2], "joists.json": {"joists": [row]}, "joist_meshes.json": [joists.joist_mesh(row)]}.items():
                json.dump(d, open(os.path.join(sd, "data", n), "w"))
            f = ifcopenshell.open(ifc_export.export(sd, os.path.join(sd, "a.ifc"), SHAPES))
            logger = ifcopenshell.validate.json_logger()
            ifcopenshell.validate.validate(f, logger, express_rules=True)
            self.assertEqual(logger.statements, [])
            j = next(e for e in f.by_type("IfcBeam") if e.PredefinedType == "JOIST")
            ps = ifcopenshell.util.element.get_pset(j, "SteelTakeoff")
            self.assertEqual((j.Name, j.Description, ps["designation"], ps["depth_in"], ps["length_ft"], ifcopenshell.util.element.get_container(j).Name),
                             ("joist J1-0000 24K5", "24K5", "24K5", 24.0, 20.0, "L1"))
            shape = ifcopenshell.geom.create_shape(ifcopenshell.geom.settings(), j)                      # keep the shape: its geometry dies with it
            v = ifcopenshell.util.shape.get_vertices(shape.geometry)
            self.assertAlmostEqual(float(v[:, 2].max() - v[:, 2].min()), 24 * 0.0254, 3)

    def test_a_size_with_no_rolled_section_is_drawn_as_the_stand_in_the_set_names(self):
        brace = dict(MEMBERS[3], name="K9", size="BRB-1")
        with tempfile.TemporaryDirectory() as sd:
            os.makedirs(os.path.join(sd, "data"))
            json.dump(MEMBERS[:2] + [brace], open(os.path.join(sd, "data", "model_members.json"), "w"))
            f = ifcopenshell.open(ifc_export.export(sd, os.path.join(sd, "a.ifc"), SHAPES))
            self.assertIsNone(next(e for e in f.by_type("IfcMember") if e.Name == "K9").Representation)          # no map: no body, as before
            json.dump({"draw_as": {"BRB-1": "HSS6X6X3/8"}}, open(os.path.join(sd, "config.json"), "w"))
            f = ifcopenshell.open(ifc_export.export(sd, os.path.join(sd, "b.ifc"), SHAPES))
            logger = ifcopenshell.validate.json_logger()
            ifcopenshell.validate.validate(f, logger, express_rules=True)
            self.assertEqual(logger.statements, [])
            k = next(e for e in f.by_type("IfcMember") if e.Name == "K9")
            ps = ifcopenshell.util.element.get_pset(k, "SteelTakeoff")
            self.assertEqual((k.Description, ps["size"], ps["body"], k.Representation is not None),
                             ("BRB-1", "BRB-1", "drawn as HSS6X6X3/8 for display: its own section is not a rolled shape", True))

    def test_a_frame_member_sized_as_a_joist_girder_takes_two_chords_as_its_body(self):
        girder = dict(MEMBERS[0], name="G1", kind="beam", size="44G8N8.5K", p0=[0, 0, 20], p1=[0, 30, 20])
        with tempfile.TemporaryDirectory() as sd:
            os.makedirs(os.path.join(sd, "data"))
            json.dump(MEMBERS[:2] + [girder], open(os.path.join(sd, "data", "model_members.json"), "w"))
            f = ifcopenshell.open(ifc_export.export(sd, os.path.join(sd, "a.ifc"), SHAPES))
            logger = ifcopenshell.validate.json_logger()
            ifcopenshell.validate.validate(f, logger, express_rules=True)
            self.assertEqual(logger.statements, [])
            g = next(e for e in f.by_type("IfcBeam") if e.Name == "G1")
            ps = ifcopenshell.util.element.get_pset(g, "SteelTakeoff")
            self.assertEqual((g.PredefinedType, ps["size"], ps.get("no_body"), ps["body"]), ("JOIST", "44G8N8.5K", None, "two chords for display: counted, not weighed"))
            shape = ifcopenshell.geom.create_shape(ifcopenshell.geom.settings(), g)
            v = ifcopenshell.util.shape.get_vertices(shape.geometry)
            self.assertAlmostEqual(float(v[:, 2].max() - v[:, 2].min()), 44 * 0.0254, 3)


if __name__ == "__main__":
    unittest.main()
