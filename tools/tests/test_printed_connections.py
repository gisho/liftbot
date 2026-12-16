"""What a set prints about its connections, driven by config keys: each rule on a small generic frame, and its knock-out
(no key, or no web direction: today's piece)."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import conn_plan
import connections

HAS_DB = os.path.exists(os.path.join(conn_plan.DB, "Connections_Defaults.csv"))
M = lambda name, kind, size, p0, p1, **k: dict(name=name, kind=kind, size=size, p0=p0, p1=p1, flags=[], level=None, **k)


def members(web="y", flags=(), extra=()):
    col = lambda name, x, y: dict(M(name, "column", "W12X65", [x, y, -1], [x, y, 20], web=web), flags=list(flags))
    return [col("C1", 0, 0), col("C2", 30, 0), col("C3", 0, 20),
            M("BX", "beam", "W14X22", [0, 0, 20], [30, 0, 20]),          # along X: into the webs of C1 and C2 when the webs run along Y
            M("BY", "beam", "W18X55", [0, 0, 20], [0, 20, 20]),          # along Y, the frame beam: into the flanges of C1 and C3
            M("P1", "column", "HSS6X6X3/8", [15, 0, 20], [15, 0, 28]),   # a post that starts on BX
            M("K1", "brace", "B-1", [0, 0, -1], [0, 20, 20]), M("K2", "brace", "B-2", [0, 20, -1], [0, 0, 20]), *extra]   # a frame along Y


SUPPORTS = {"BX": {"a": {"support": "C1", "kind": "column"}, "b": {"support": "C2", "kind": "column"}},
            "BY": {"a": {"support": "C1", "kind": "column"}, "b": {"support": "C3", "kind": "column"}},
            "BF": {"a": {"support": "P1", "kind": "column"}}, "P1": {"a": {"support": "BX", "kind": "member"}},
            "P2": {"a": {"support": "BH", "kind": "member"}}}
READING = {"columns": [{"X_ft": 0, "Y_ft": 0, "base_plate": {"mark": "BP1", "size_printed": 'PL 1" x 12" x 12"'}},
                       {"X_ft": 30, "Y_ft": 0, "base_plate": {"mark": "BP2", "size_printed": 'PL 2" x 14" x VARIES'}}]}
BEARING = {"t_in": 0.5, "wider_in": 1.0, "stiffener_t_in": 0.25, "bolts": {"n": 2, "d_in": 0.75}, "basis": "the detail"}
WEB = {"stiffener_t_in": 0.5}
REACH = 5.805                                                           # (bf - tw) / 2 of the column: 12.0 and 0.39 in


@unittest.skipUnless(HAS_DB, "the connection database is not in this checkout")
class PrintedRules(unittest.TestCase):
    def run_plan(self, mem=None, **keys):
        sd = tempfile.mkdtemp()
        for d in ("data", "skel"):
            os.makedirs(os.path.join(sd, d))
        self.mem = mem or members()
        for name, obj in (("data/model_members.json", self.mem), ("data/supports.json", SUPPORTS), ("skel/columns.json", READING),
                          ("config.json", {"connections": keys})):
            json.dump(obj, open(os.path.join(sd, name), "w"))
        conn_plan.main(sd)
        self.reasons = json.load(open(os.path.join(sd, "data", "conn_reasons.json")))["counts"]
        return json.load(open(os.path.join(sd, "data", "conn_plan.json")))

    def build(self, plan):
        b = connections.Builder(plan, self.mem, connections.load_dims())
        b.tabs(), b.joints(), b.base_plates()
        self.assertEqual(len({p["name"] for p in b.plates}), len(b.plates))                      # one name, one piece
        return b

    def test_no_key_is_the_database_piece(self):
        plan = self.run_plan()
        tabs = {(t["member"], t["end"]): t for t in plan["tabs"]}
        self.assertEqual((tabs["BX", "a"]["rows"], tabs["BX", "a"]["w_in"], tabs["BY", "a"]["rows"]), (3, 4.5, 5))
        self.assertFalse(any("reach_in" in t or "column_plates" in t for t in plan["tabs"]))
        self.assertFalse(any("t_in" in b for j in plan["joints"] for b in j["braces"]))
        post = next(b for b in plan["base_plates"] if b["column"] == "P1")
        self.assertEqual((post["t_in"], "axis" in post, "bolts" in post), (0.75, False, False))
        self.assertEqual({p["kind"] for p in self.build(plan).plates}, {"shear tabs", "gussets", "base plates"})

    def test_a_printed_thickness_without_a_plan_size_keeps_its_thickness(self):
        base = {b["column"]: b for b in self.run_plan()["base_plates"]}
        self.assertEqual((base["C2"]["t_in"], base["C2"]["B_in"], base["C2"]["N_in"]), (2.0, 18.0, 19.0))    # the database's plan size
        self.assertIn("printed thickness 2 in on the database's plan size", base["C2"]["flags"][0])
        self.assertEqual((base["C1"]["t_in"], base["C1"]["N_in"], base["C3"]["t_in"]), (1.0, 12.0, 1.25))     # printed in full; nothing printed

    def test_bolt_rows_from_the_printed_table(self):
        plan = self.run_plan(tab_rows={"W14": 2}, tab_w_in=6.0, tab_weld_in=0.375)
        tabs = {(t["member"], t["end"]): t for t in plan["tabs"]}
        self.assertEqual([tabs["BX", "a"][k] for k in ("rows", "bolts", "L_in", "w_in", "weld_in")], [2, 2, 6.0, 6.0, 0.375])
        self.assertEqual(tabs["BY", "a"]["rows"], 5)                                              # not in the table: the database rows
        self.assertIn("W18 is not in the printed table", tabs["BY", "a"]["flags"][0])

    def test_an_end_into_a_column_web_gets_the_extended_plate_and_its_stiffeners(self):
        plan = self.run_plan(web_tab=WEB)
        tabs = {(t["member"], t["end"]): t for t in plan["tabs"]}
        self.assertEqual((tabs["BX", "a"]["reach_in"], tabs["BX", "b"]["w_in"]), (REACH, 4.5 + REACH))
        self.assertEqual(tabs["BX", "a"]["column_plates"]["z_in"], [4.75, -4.75])                 # above and below the 9 in plate
        self.assertNotIn("reach_in", tabs["BY", "a"])                                             # into the flange: a plain tab
        b = self.build(plan)                                                                     # C1 holds a brace joint: BX is square to that frame
        self.assertEqual(sorted(p["name"] for p in b.plates if p["kind"] == "stiffeners"),
                         ["stiffener BX a 0", "stiffener BX a 1", "stiffener BX b 0", "stiffener BX b 1"])
        self.assertAlmostEqual(b.trim["BX"]["a"], (0.39 / 2 + REACH + 0.5) / 12, 4)               # the beam stops past the flange tips
        bolt = next(m for m in b.meshes if m["name"] == "bolt tab BX a 0-0")
        self.assertGreater(sum(bolt["verts"][0::3]) / 8 / connections.FT, 12.0 / 2 / 12)          # bolts outside the column flange

    def test_no_web_direction_no_extended_plate(self):
        unread = self.run_plan(members(flags=["web direction not read: shown along Y"]), web_tab=WEB)
        self.assertFalse(any("reach_in" in t for t in unread["tabs"]))

    def test_a_frame_beam_at_its_brace_joint_keeps_the_plate_without_the_gravity_stiffeners(self):
        turned = self.run_plan(members(web="x"), web_tab=WEB)                                     # webs along X: the frame beam BY frames into them
        ext = [t for t in turned["tabs"] if "reach_in" in t]
        self.assertEqual(sorted((t["member"], t["end"]) for t in ext), [("BY", "a"), ("BY", "b")])
        self.assertFalse(any("column_plates" in t for t in ext))
        self.assertTrue(all(any("at a brace joint" in f for f in t["flags"]) for t in ext))
        self.assertEqual(self.reasons.get("frame beam at a brace joint: stiffeners not placed"), 2)

    def test_gusset_thickness_by_brace(self):
        plan = self.run_plan(gusset_by_brace={"B-1": {"t_in": 0.875, "bolt_d_in": 1.0, "min_edges_in": {"lower": [500, 1], "upper": [1, 1]}}},
                             gusset_note="made here to the brace maker's design")
        ends = {(b["member"], b["end"]): b for j in plan["joints"] for b in j["braces"]}
        self.assertEqual((ends["K1", "a"]["t_in"], ends["K1", "a"]["min_edges_in"], ends["K1", "b"]["min_edges_in"]), (0.875, [500, 1], [1, 1]))
        self.assertNotIn("t_in", ends["K2", "a"])
        b = self.build(plan)
        of = lambda brace: [p for p in b.plates if p["kind"] == "gussets" and p["member"] == brace]
        self.assertEqual(({p["t_in"] for p in of("K1")}, {p["t_in"] for p in of("K2")}), ({0.875}, {0.375}))
        short = [p["end"] for p in of("K1") if any("shorter than the printed minimum" in f for f in p["flags"])]
        self.assertEqual(short, ["a"])                                                            # only the lower end asks for 500 in
        self.assertTrue(all("made here to the brace maker's design" in p["flags"] for p in of("K1") + of("K2")))
        self.assertEqual({x["d_in"] for x in b.bolts if x["name"].startswith("brace K1")}, {1.0})

    def test_the_printed_bearing_plate_under_a_post_on_steel(self):
        plan = self.run_plan(post_bearing=BEARING)
        post = next(b for b in plan["base_plates"] if b["column"] == "P1")                        # 6 in post, 5 in flange: 6 + 1 wide
        self.assertEqual([post[k] for k in ("t_in", "B_in", "N_in", "axis", "support", "anchors")], [0.5, 7.0, 12.0, [1.0, 0.0, 0.0], "BX", None])
        b = self.build(plan)
        self.assertEqual(sorted(p["name"] for p in b.plates if p["kind"] == "stiffeners"), ["stiffener BX 0.50 -1", "stiffener BX 0.50 1"])
        self.assertIn({"name": "bearing P1", "n": 2, "d_in": 0.75}, b.bolts)
        framed = members(extra=[M("BF", "beam", "W14X22", [15, 0, 20], [15, 10, 20])])           # a beam frames in at the post's foot
        b = self.build(self.run_plan(framed, post_bearing=BEARING))
        self.assertEqual([p["name"] for p in b.plates if p["kind"] == "stiffeners"], ["stiffener BX 0.50 -1"])    # the other side only

    def test_no_stiffener_pair_in_a_tube_under_a_post(self):
        tube = members(extra=[M("BH", "beam", "HSS8X8X1/2", [40, 0, 20], [50, 0, 20]), M("P2", "column", "HSS6X6X3/8", [45, 0, 20], [45, 0, 28])])
        post = next(b for b in self.run_plan(tube, post_bearing=BEARING)["base_plates"] if b["column"] == "P2")
        self.assertEqual((post["t_in"], post["B_in"], "stiffener_t_in" in post), (0.5, 9.0, False))

    def test_flange_plates_at_the_ends_a_plan_point_names(self):
        rules = [{"at": [[2, 3, 20]], "into": "flange", "add_t_in": 0.25}, {"at": [[2, 3, 20], [200, 200, 20]], "into": "web", "add_t_in": 0.25}]
        plan = self.run_plan(web_tab=WEB, flange_plates=rules)
        tabs = {(t["member"], t["end"]): t for t in plan["tabs"]}
        cp = tabs["BY", "a"]["column_plates"]                                                     # C1 is the column nearest the point
        self.assertEqual((cp["kind"], cp["t_in"], len(cp["z_in"])), ("continuity plates", 0.875, 2))               # 0.63 + 0.25 is 7/8, not 1
        cp = tabs["BX", "a"]["column_plates"]                                                     # the top level is the continuity plate's
        self.assertEqual((cp["kind"], cp["t_in"], len(cp["z_in"])), ("flange plates", 0.625, 1))                   # 0.335 + 0.25, up to 1/8 in
        self.assertEqual(tabs["BX", "b"]["column_plates"]["kind"], "stiffeners")                  # the other column: untouched
        self.assertEqual(self.reasons.get("flange plates: a plan point tied to no beam end"), 1)
        kinds = [p["kind"] for p in self.build(plan).plates]
        self.assertEqual((kinds.count("continuity plates"), kinds.count("flange plates"), kinds.count("stiffeners")), (4, 1, 2))


DIMS = {"W12X65": {"type": "W", "d": 12.1, "bf": 12.0, "tw": 0.39, "tf": 0.605}, "W14X22": {"type": "W", "d": 13.7, "bf": 5.0, "tw": 0.23, "tf": 0.335}}


class Builder(unittest.TestCase):
    """The plate builder alone, on a hand plan (no database)."""
    def test_column_plates_sit_between_the_column_flanges(self):
        mem = [M("C", "column", "W12X65", [0, 0, 0], [0, 0, 20], web="y"), M("B", "beam", "W14X22", [0, 0, 20], [20, 0, 20])]
        tab = {"member": "B", "end": "a", "support": "C", "t_in": 0.375, "w_in": 4.5 + REACH, "L_in": 9, "bolts": 3, "bolt_d_in": 0.75, "reach_in": REACH,
               "column_plates": {"kind": "stiffeners", "into": "web", "t_in": 0.5, "w_in": REACH, "L_in": 10.89, "z_in": [4.75, -4.75]}}
        b = connections.Builder({"tabs": [tab]}, mem, DIMS)
        b.tabs()
        got = {p["name"]: p for p in b.plates}
        self.assertEqual(sorted(got), ["stiffener B a 0", "stiffener B a 1", "tab B a"])
        self.assertAlmostEqual(got["stiffener B a 0"]["weight_lb"], 0.5 * REACH * 10.89 * 490 / 1728, 1)
        v = next(m for m in b.meshes if m["name"] == "stiffener B a 0")["verts"]
        x, y, z = ([c / connections.FT * 12 for c in v[i::3]] for i in range(3))
        self.assertAlmostEqual(min(x), 0.39 / 2, 2)                                               # from the web face
        self.assertAlmostEqual(max(x), 6.0, 2)                                                    # to the flange tips, on the beam's side
        self.assertAlmostEqual(max(y) - min(y), 10.89, 2)                                         # between the flanges
        self.assertAlmostEqual(min(z), 240 - 13.7 / 2 + 4.5, 2)                                   # on top of the 9 in plate


if __name__ == "__main__":
    unittest.main()
