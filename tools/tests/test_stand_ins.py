import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import build3d  # noqa: E402
import ifc_check  # noqa: E402
import ifc_export  # noqa: E402
import ifcopenshell  # noqa: E402
import ifcopenshell.util.element  # noqa: E402

GATE = os.path.join(os.path.dirname(__file__), "..", "gate.py")
# AISC rows inline: manuals/ is not in the repo
S = lambda t, k, d, bf, tw, tf, w: {"type": t, "kind": k, "d": d, "bf": bf, "tw": tw, "tf": tf, "lb_ft": w}
SHAPES = {"W18X35": S("W", "I", 17.7, 6.0, 0.3, 0.425, 35.0), "W18X40": S("W", "I", 17.9, 6.02, 0.315, 0.525, 40.0), "W16X26": S("W", "I", 15.7, 5.5, 0.25, 0.345, 26.0),
          "C8X11.5": S("C", "I", 8.0, 2.26, 0.22, 0.39, 11.5), "HSS8X6X3/8": S("HSS", "box", 8.0, 6.0, 0.349, 0.349, 32.58),
          "HSS8X8X1/2": S("HSS", "box", 8.0, 8.0, 0.465, 0.465, 48.85), "2L5X3X1/2X3/8LLBB": S("2L", "angle", 5.0, 3.0, 0.5, 0.5, 25.6)}
M = lambda name, kind, size, p0, p1, **kw: dict(name=name, kind=kind, size=size, p0=p0, p1=p1, level="L1", collection="c", src={}, flags=[], **kw)


class DrawnSize(unittest.TestCase):
    def test_own_size_config_stand_in_channel_pair_and_metric(self):
        d = lambda size, **config: build3d.drawn_size(size, SHAPES, config)
        self.assertEqual(d("w18x35"), ("W18X35", None))
        self.assertEqual(d("BRB-1", draw_as={"BRB-1": "HSS8X8X1/2"})[0], "HSS8X8X1/2")
        self.assertIn("not a rolled shape", d("BRB-1", draw_as={"BRB-1": "HSS8X8X1/2"})[1])
        self.assertEqual(d("2-C8X11.5 WBB")[0], "C8X11.5")
        self.assertEqual(d("W460X52"), (None, None))                              # an imperial set does not guess
        self.assertEqual(d("W460X52", units="metric")[0], "W18X35")               # 18.1 in deep, 34.9 lb/ft
        self.assertEqual(d("W410X39", units="metric")[0], "W16X26")
        self.assertEqual(d("HSS203X152X9.5", units="metric")[0], "HSS8X6X3/8")
        self.assertEqual(d("PL10X200", units="metric"), (None, None))
        self.assertEqual(d(None), (None, None))


class SameBodyInViewerAndFile(unittest.TestCase):
    def test_stand_ins_and_double_angles_have_the_viewer_s_body_and_say_so(self):
        sd = tempfile.mkdtemp()
        os.makedirs(os.path.join(sd, "data"))
        json.dump({"units": "metric", "draw_as": {"BRB-1": "HSS8X8X1/2"}}, open(os.path.join(sd, "config.json"), "w"))
        members = [M("B1", "beam", "W460X52", [0, 0, 10], [20, 0, 10]), M("K1", "brace", "BRB-1", [0, 0, 0], [10, 0, 10]),
                   M("K2", "brace", "2L5X3X1/2X3/8LLBB", [20, 0, 0], [10, 2, 10]), M("B2", "beam", "2-C8X11.5", [0, 5, 10], [15, 5, 10]),
                   M("B3", "beam", "PL10X200", [0, 9, 10], [15, 9, 10]), M("B4", "beam", None, [0, 12, 10], [15, 12, 10])]
        json.dump(members, open(os.path.join(sd, "data", "model_members.json"), "w"))
        ifc_export.export(sd, shapes=dict(SHAPES))
        summary = json.load(open(os.path.join(sd, "check", "ifc.json")))
        self.assertEqual(summary["no_body"], {"size not in the AISC table PL10X200": 1, "unsized": 1})
        self.assertEqual(summary["stand_ins"], {"config stand-in": 1, "nearest AISC section (metric set)": 1, "one channel of a pair": 1})
        f = ifcopenshell.open(os.path.join(sd, "out", "model.ifc"))
        P = {e.Name: ifcopenshell.util.element.get_psets(e)["SteelTakeoff"] for e in f.by_type("IfcElement")}
        self.assertEqual(P["B1"]["size"], "W460X52")                              # the member keeps its own designation
        self.assertIn("W18X35, the nearest AISC section", P["B1"]["body"])
        self.assertNotIn("body", P["K2"])                                         # a double angle is drawn as itself
        out = ifc_check.check(sd, shapes=dict(SHAPES))                            # every body is the box the viewer's mesh has
        self.assertFalse(ifc_check.failed(out), out)
        self.assertEqual((out["geometry"]["checked"], out["geometry"]["off_n"]), (4, 0))
        os.makedirs(os.path.join(sd, "check"), exist_ok=True)
        json.dump(out, open(os.path.join(sd, "check", "ifc_check.json"), "w"))
        subprocess.run([sys.executable, GATE, sd], capture_output=True, text=True)
        groups = {k: v["count"] for k, v in json.load(open(os.path.join(sd, "check", "gate.json")))["groups"].items() if k.startswith("ifc")}
        self.assertEqual(groups, {"ifc: no body: size not in the AISC table PLNXN": 1, "ifc: no body: unsized": 1, "ifc: body is a stand-in: config stand-in": 1,
                                  "ifc: body is a stand-in: nearest AISC section (metric set)": 1, "ifc: body is a stand-in: one channel of a pair": 1})

    def test_a_model_with_no_file_is_a_gate_group(self):
        sd = tempfile.mkdtemp()
        os.makedirs(os.path.join(sd, "data"))
        json.dump([M("B1", "beam", "W18X35", [0, 0, 10], [20, 0, 10])], open(os.path.join(sd, "data", "model_members.json"), "w"))
        subprocess.run([sys.executable, GATE, sd], capture_output=True, text=True)
        self.assertEqual(json.load(open(os.path.join(sd, "check", "gate.json")))["groups"]["ifc: not written"]["count"], 1)


if __name__ == "__main__":
    unittest.main()
