import os
import sys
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


if __name__ == "__main__":
    unittest.main()
