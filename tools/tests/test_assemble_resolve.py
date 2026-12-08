import csv
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import assemble


class OneView:
    views = {1: [{"view": None}], 2: [{"view": None}]}

    def owns(self, v, x, y):
        return True


def row(name, p0, p1, verdict="keep", kind="member", page=1):
    return {"name": name, "level": "L2", "page": page, "view": None, "p0": [*p0, 10.0], "p1": [*p1, 10.0],
            "src": {"verdict": verdict, "kind": kind}}


class Resolve(unittest.TestCase):
    def kept(self, *members):
        members = list(members)
        _, replaced, _ = assemble.resolve(OneView(), members)
        return [m["name"] for m in members], replaced

    def test_short_added_piece_on_the_line_keeps_the_row(self):
        self.assertEqual(self.kept(row("girder", (0, 0), (40, 0)), row("kicker", (10, 0), (13.3, 0), "added")),
                         (["girder", "kicker"], []))

    def test_added_member_over_most_of_the_row_replaces_it(self):
        self.assertEqual(self.kept(row("girder", (0, 0), (40, 0)), row("fix", (0.5, 0), (39.5, 0), "added")),
                         (["fix"], [("girder", "fix")]))

    def test_row_split_in_three_by_the_reader_is_replaced(self):
        names, replaced = self.kept(row("girder", (0, 0), (30, 0)), *[row(f"p{i}", (10 * i, 0), (10 * i + 10, 0), "added") for i in range(3)])
        self.assertEqual((names, len(replaced)), (["p0", "p1", "p2"], 3))

    def test_stacked_member_never_replaces(self):
        self.assertEqual(self.kept(row("girder", (0, 0), (40, 0)), row("stack", (0, 0), (40, 0), "added", "stacked member")),
                         (["girder", "stack"], []))

    def test_two_copies_of_one_short_piece_count_once(self):
        self.assertEqual(self.kept(row("girder", (0, 0), (40, 0)), row("k", (10, 0), (25, 0), "added"), row("k copy", (10, 0), (25, 0), "added"))[0],
                         ["girder", "k", "k copy"])

    def test_replaced_row_does_not_delete_another_views_member(self):
        names, _ = self.kept(row("girder", (0, 0), (40, 0)), row("fix", (0, 0), (20, 0), "added"), row("other view", (20, 0), (40, 0), page=2))
        self.assertEqual(names, ["fix", "other view"])


def tag_ft(t):
    m = assemble.TOS_TAG.search(t)
    return m and round(assemble.ft_in(*m.groups()), 4)


class TosTag(unittest.TestCase):
    def test_forms(self):
        for t, v in (('[-6"]', -0.5), ("[-6]", -0.5), ('[-1-1/2"]', -0.125), ('[-1 1/2"]', -0.125), ('[+1/2"]', 0.0417),
                     ("[-2']", -2.0), ('[-1\'-6"]', -1.5), ('[+2\'-3-1/2"]', 2.2917), ('W10X12 [-] [-6"]', -0.5), ('[+] [+4"]', 0.3333)):
            self.assertEqual(tag_ft(t), v, t)
        for t in ("[-]", "[+]", "[10]", "[-1-6]"):
            self.assertIsNone(tag_ft(t), t)                     # needs a sign and a digit; no foot mark is never feet


def ledger_set(sd, rows, answers, added):
    for d in ("data", "skel", "verify"):
        os.makedirs(os.path.join(sd, d))
    put = lambda n, o: json.dump(o, open(os.path.join(sd, n), "w"))
    put("config.json", {"plans": {"1": {"level": "L2"}}})
    put("skel/grids.json", {"sheets": [{"page": 1, "view": None, "transform": {"X_ft": [0.1, 0, 0], "Y_ft": [0, 0.1, 0]}}]})
    put("skel/levels.json", {"levels": [{"name": "L2", "tos_steel_ft": 20.0}]})
    put("data/frozen_unlabeled_p01.json", [])
    put("verify/p01_x.json", {"region": "x", "answers": answers, "added": added, "questions": []})
    with open(os.path.join(sd, "data", "frozen_p01.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, ["id", "callout", "size", "orient", "ends", "line_pt"])
        w.writeheader()
        w.writerows({"id": i, "callout": c, "size": "W10X12", "orient": "h", "ends": "0..100", "line_pt": y} for i, c, y in rows)


class ReaderTos(unittest.TestCase):
    def test_reader_tos_reaches_the_plan_and_wins_over_the_callout(self):
        rows = [("1", 'W10X12 [-6"]', 0), ("2", "W10X12 [12]", 50), ("3", "W10X12", 100), ("4", 'W10X12 [-6"]', 150), ("5", "W10X12 [-1-6]", 300)]
        answers = [{"id": "1", "verdict": "keep", "size": "W10X12", "tos": "-2'-3\"", "reason": ""},    # printed 17'-9" on a 20'-0" level
                   {"id": "2", "verdict": "keep", "size": "W10X12", "tos": "6", "reason": ""},          # no sign: not read
                   {"id": "3", "verdict": "fix", "size": "W10X12", "ends_pt": [0, 100, 80, 100], "tos": "+1'-0\"", "reason": ""},
                   {"id": "4", "verdict": "keep", "size": "W10X12", "tos": "3'-0\"", "reason": ""},   # no sign: the callout's tag stands
                   {"id": "5", "verdict": "keep", "size": "W10X12", "reason": ""}]                       # a signed callout tag it cannot read
        added = [{"size": "W10X12", "ends_pt": [0, 200, 40, 200], "label_printed": True, "kind": "member", "tos": '-1-1/2"', "note": ""},
                 {"size": "W10X12", "ends_pt": [0, 250, 40, 250], "label_printed": True, "kind": "member", "tos": 'T.O.S. -6"', "note": ""}]
        with tempfile.TemporaryDirectory() as sd:
            ledger_set(sd, rows, answers, added)
            out, _, stats = assemble.plan_members(assemble.Set(sd))
        by = {m["src"]["id"]: m for m in out}
        self.assertEqual({i: m["p0"][2] for i, m in by.items()}, {"1": 17.75, "2": 20.0, "3": 21.0, "4": 19.5, "5": 20.0, "x+0": 19.875, "x+1": 20.0})
        self.assertEqual(by["2"]["src"]["callout"], "W10X12 [12]")      # no bare "[6] " where the estimate reads studs
        self.assertEqual(by["4"]["src"]["callout"], 'W10X12 [-6"]')
        for i, t in (("2", "'6'"), ("4", "'3\\'-0\"'"), ("x+1", "'T.O.S. -6\"'")):
            self.assertIn(t, " ".join(by[i]["flags"]), i)
        self.assertEqual((stats[1]["tos not read"], stats[1]["tag not read"]), (3, 1))
        self.assertIn("T.O.S. tag in 'W10X12 [-1-6]' not read", " ".join(by["5"]["flags"]))
        for t in ("", "\u22121'-6\"", "-1.5'", "-", "-6\" (T/O STEEL)"):
            self.assertEqual(assemble.reader_tag({"tos": t}), "", t)
        self.assertEqual(assemble.reader_tag({"tos": "+2'-3-1/2\""}), "[+2'-3-1/2\"] ")


if __name__ == "__main__":
    unittest.main()
