import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import steel_viewer  # noqa: E402

COL = lambda name, x, z0, z1: {"name": name, "kind": "column", "size": "HSS6X6X3/8", "web": "y", "p0": [x, 0.0, z0], "p1": [x, 0.0, z1]}
PLATE = lambda col, *flags, **more: {"column": col, "N_in": 14.0, "B_in": 12.0, "t_in": 1.0, "anchors": {"n": 4, "d_in": 0.75}, "flags": list(flags), **more}


class ConcreteBases(unittest.TestCase):
    def test_a_block_only_where_a_base_is_evidenced(self):
        members = [COL("printed", 0.0, 0.0, 12.0), COL("printed upper", 0.0, 12.0, 24.0), COL("database, reading names it", 10.0, 0.0, 12.0),
                   COL("database only", 20.0, 0.0, 12.0), COL("no plate", 30.0, 15.0, 22.0), COL("on a beam", 40.0, 12.0, 20.0),
                   COL("free", 50.0, 12.0, 20.0), {"name": "B1", "kind": "beam", "size": "W12X26", "p0": [35.0, 0.0, 12.0], "p1": [45.0, 0.0, 12.0]}]
        db = 'database Column B for HSS6X6X3/8: 3/4" base plate, 3/4" rods (no printed size)'
        plan = {"base_plates": [PLATE("printed", "PL-1 PL 1 x 12 x 14 (printed)"), PLATE("database, reading names it", db), PLATE("database only", db),
                                PLATE("on a beam", db + "; bearing plate on B1", anchors=None, axis=[1.0, 0, 0])]}
        supports = {"on a beam": {"a": {"support": "B1", "kind": "member"}}, "free": {"a": {"support": None, "kind": "free"}}}
        recs, listed = steel_viewer.concrete_bases(members, plan, supports, {(10.0, 0.0): True, (20.0, 0.0): False})
        self.assertEqual([r["name"].split(" (")[0] for r in recs], ["concrete base under printed", "concrete base under database, reading names it"])
        self.assertEqual(dict(listed), {"database only": "base plate from the database and the column reading names no plate or rods",
                                        "no plate": "no base plate in the connection plan"})
        r = recs[0]
        self.assertEqual((r["layer"], len(r["faces"])), ("foundations", 6))
        zs, xs, ys = r["verts"][2::3], r["verts"][0::3], r["verts"][1::3]
        self.assertAlmostEqual(max(zs), -1.0 / 12 * 0.3048)                       # top under the 1 in plate
        self.assertAlmostEqual(max(zs) - min(zs), 24.0 * 0.0254)
        self.assertAlmostEqual(max(ys) - min(ys), 26.0 * 0.0254)                  # N 14 in along the column depth (web along y) + 6 in each side
        self.assertAlmostEqual(max(xs) - min(xs), 24.0 * 0.0254)


if __name__ == "__main__":
    unittest.main()


class BasesInTheFile(unittest.TestCase):
    def test_the_ifc_holds_the_same_block_as_a_footing_and_the_read_back_expects_it(self):
        import json, tempfile
        import ifc_check, ifc_export, ifcopenshell, ifcopenshell.util.element
        S = lambda t, k, d, bf, tw, tf, w: {"type": t, "kind": k, "d": d, "bf": bf, "tw": tw, "tf": tf, "lb_ft": w}
        shapes = {"HSS6X6X3/8": S("HSS", "box", 6.0, 6.0, 0.349, 0.349, 27.48)}
        sd = tempfile.mkdtemp()
        for d in ("data", "skel"):
            os.makedirs(os.path.join(sd, d))
        col = dict(COL("C1", 0.0, 0.0, 12.0), level=None, collection="Columns", src={}, flags=[])
        for name, obj in (("data/model_members_display.json", [col]), ("data/model_members.json", [col]), ("data/conn_meshes.json", []),
                          ("data/connections.json", {"plates": [], "welds": [], "bolts": []}), ("data/supports.json", {}),
                          ("data/conn_plan.json", {"base_plates": [PLATE("C1", "PL-1 PL 1 x 12 x 14 (printed)")]}), ("skel/columns.json", {"columns": []})):
            with open(os.path.join(sd, name), "w") as f:
                json.dump(obj, f)
        ifc_export.export(sd, shapes=dict(shapes))
        f = ifcopenshell.open(os.path.join(sd, "out", "model.ifc"))
        foot = f.by_type("IfcFooting")
        self.assertEqual([e.Name.split(" (")[0] for e in foot], ["concrete base under C1"])
        self.assertIn("not in the estimate", ifcopenshell.util.element.get_psets(foot[0])["SteelTakeoff"]["body"])
        self.assertEqual(json.load(open(os.path.join(sd, "check", "ifc.json")))["display_only"], {"concrete base symbols": 1})
        out = ifc_check.check(sd, shapes=dict(shapes))
        self.assertFalse(ifc_check.failed(out), out)
        self.assertEqual(out["geometry"]["checked"], 2)                           # the column and its block, each on its mesh
