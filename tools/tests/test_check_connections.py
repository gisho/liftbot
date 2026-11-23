import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from check_connections import check_load_path

FACES = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]


def box(name, x0, x1, y0, y1, z0, z1, **props):
    verts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    return {"name": name, "verts": verts, "faces": FACES, "props": props}


def column(member, x, z0=0.025, z1=3.0):
    """Three plates, flanges facing +-y, web faces +-x."""
    p = dict(member=member, role="column", axis=(0, 0, 1))
    return [box(member + "_FlangeA", x - .1, x + .1, .115, .125, z0, z1, **p),
            box(member + "_FlangeB", x - .1, x + .1, -.125, -.115, z0, z1, **p),
            box(member + "_Web", x - .004, x + .004, -.115, .115, z0, z1, **p)]


def beam(member, x0, x1, y=0.0, top=3.0):
    p = dict(member=member, role="beam", axis=(1, 0, 0))
    return [box(member + "_TopFlange", x0, x1, y - .065, y + .065, top - .01, top, **p),
            box(member + "_BotFlange", x0, x1, y - .065, y + .065, top - .3, top - .29, **p),
            box(member + "_Web", x0, x1, y - .003, y + .003, top - .29, top - .01, **p)]


def base(n, x, footing=True):
    parts = [box(f"Column_{n}_BasePlate", x - .2, x + .2, -.2, .2, 0, .025, member=f"BP{n}", conn="base_plate")]
    if footing:
        parts.append(box(f"Footing_{n}", x - .5, x + .5, -.5, .5, -.6, 0, role="footing"))
    return parts


def frame(beam_parts, footings=True, c2_base=0.025):
    return (base(1, 0, footings) + base(2, 6, footings) + column("C1", 0)
            + column("C2", 6, z0=c2_base) + beam_parts)


def tab(name, x0, x1):
    """3/8 in shear tab on the +y face of a beam web, welded to a column web face."""
    return box(name, x0, x1, .003, .0125, 2.75, 2.95, member=name, conn="shear_tab")


class LoadPathTests(unittest.TestCase):
    def test_grounded_frame_passes(self):
        r = check_load_path(frame(beam("B1", .004, 5.996)))
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["root_kind"], "footings")

    def test_beam_touching_only_its_own_plates_is_unreached(self):
        r = check_load_path(frame(beam("B1", .1, 5.9)))
        self.assertFalse(r["ok"])
        self.assertEqual(r["unreached"], ["B1"])
        self.assertIn(("B1", "end 0"), r["open_ends"])

    def test_beam_resting_only_on_deck_is_unreached(self):
        deck = box("FloorDeck_1", .004, 5.996, -.1, 1.1, 3.0, 3.05, member="D1", role="deck")
        r = check_load_path(frame(beam("B1", .004, 5.996) + beam("B2", .1, 5.9, y=1.0) + [deck]))
        self.assertEqual(r["unreached"], ["B2"])
        self.assertEqual(r["unsupported"], [])

    def test_tabs_carry_a_set_back_beam(self):
        parts = beam("B3", .017, 5.983) + [tab("T1", .004, .1), tab("T2", 5.9, 5.996)]
        self.assertTrue(check_load_path(frame(parts))["ok"])
        one = check_load_path(frame(parts[:-1]))
        self.assertEqual(one["unreached"], [])
        self.assertEqual(one["open_ends"], [("B3", "end 1")])
        none = check_load_path(frame(parts[:-2]))
        self.assertEqual(none["unreached"], ["B3"])

    def test_column_hung_from_its_beam_has_an_open_bottom(self):
        r = check_load_path(frame(beam("B1", .004, 5.996), c2_base=.035))
        self.assertEqual(r["unreached"], [])
        self.assertEqual(r["open_ends"], [("C2", "bottom")])

    def test_base_plates_are_roots_without_footings(self):
        r = check_load_path(frame(beam("B1", .004, 5.996), footings=False))
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["root_kind"], "base plates")

    def test_foundation_layer_is_a_root_without_a_role(self):
        recs = frame(beam("B1", .004, 5.996))
        for rec in recs:
            if rec["name"].startswith("Footing_"):
                rec["props"], rec["layer"] = {}, "foundations"
        r = check_load_path(recs)
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["root_kind"], "footings")

    def test_millimetres(self):
        recs = frame(beam("B1", .004, 5.996))
        mm = [dict(r, verts=[tuple(c * 1000 for c in v) for v in r["verts"]]) for r in recs]
        self.assertTrue(check_load_path(mm, unit=1000)["ok"])

    def test_inward_face_raises(self):
        bad = box("Bad", 0, 1, 0, 1, 0, 1)
        bad["faces"] = [list(reversed(f)) for f in FACES]
        with self.assertRaises(ValueError):
            check_load_path([bad])


if __name__ == "__main__":
    unittest.main()
