"""One summary of a set's totals and of every check's count, and a gate on the counts nobody has explained.

The checks each print a count and the builders flag what they assumed, but a count is only useful when someone has to
answer for it: twice a wrong number went out with its flag already on it. Every check count and every flag text is a
group here. A group passes when its count is 0, or when <set>/check/explained.json holds it with the same count:
  {"<group>": {"count": 12, "why": "...", "looked_at": "what was opened to know it"}}
A count that changed since it was explained is reopened. Explanations are written one group at a time by whoever looked
(a guess is not one); a group with no entry is open. Writes check/gate.json {totals, groups: {name: {count, status, why}}}
and prints the open and reopened groups.
Groups: unsized and unweighed members, not counted rows by reason, piece checks and plate overlaps (conn_check), brace ends
without a joint, ends with no tab by reason, plate flags by text, plates over HEAVY times the typical weight of their
kind, joist ends on no member, joists not drawn / not counted / flagged, ends in no plane and tops off the plane, hanging
members by state, callout sweep lists, end tags on no member, reader geometry checks, member flags by text, misc rows
with a flag (one group: the readers' own words), misc questions, and the load path's first causes, dependents and accepted ends by class (tools/load_path.py). The IFC: not written, members with no body by reason, bodies that are stand-ins by kind (check/ifc.json), and what tools/ifc_check.py found reading the file back. Flag texts the tools write are grouped up to their first
':' or '(' with numbers replaced by N.
usage: python3 tools/gate.py <set_dir>      (exit 1 when a group is open or reopened)
"""
import collections
import json
import os
import re
import statistics
import sys

HEAVY = 4.0                                        # a plate this many times its kind's median weight is a group to explain


def norm(text):
    return re.sub(r"\d+(\.\d+)?", "N", re.split(r"[:(]", str(text))[0]).strip()[:70]


def groups(sd):
    """{group name: count} from whatever check files the set has."""
    def J(name):
        path = os.path.join(sd, name)
        return json.load(open(path)) if os.path.exists(path) else None
    g = collections.Counter()
    est = J("check/estimate.json") or {}
    g["unsized members"], g["sized, not weighed"] = est.get("unsized", 0), est.get("sized_not_weighed", 0)
    for r in J("data/not_counted.json") or []:
        g["not counted: " + norm(r.get("why"))] += 1
    cc = J("check/conn_check.json") or {}
    for k, v in cc.items():
        if isinstance(v, int):
            g["pieces: " + k] = v
    for k, v in (cc.get("plate overlaps by kind pair") or {}).items():
        g["plate overlap: " + k] = v
    conn = J("data/connections.json") or {}
    g["brace ends without a joint"] = len(conn.get("frame_brace_ends_without_joint") or [])
    by_kind = collections.defaultdict(list)
    for p in conn.get("plates") or []:
        by_kind[p["kind"]].append(p["weight_lb"])
        for f in p.get("flags") or []:
            g["plate flag: " + norm(f)] += 1
    for kind, w in by_kind.items():
        if len(w) >= 10:
            g[f"plates over {HEAVY:g} times the typical {kind}"] = sum(1 for x in w if x > HEAVY * statistics.median(w))
    for k, v in ((J("data/conn_reasons.json") or {}).get("counts") or {}).items():
        g["no tab: " + k] = v
    jo = J("data/joists.json") or {}
    for e in jo.get("off_support") or []:
        g[f"joist ends on no member: {e['level']}"] += 1
    for key, label in (("not_drawn", "joists not drawn"), ("not_counted", "joist rows not counted")):
        for r in jo.get(key) or []:
            g[f"{label}: {norm(r['why'])}"] += 1
    for j in jo.get("joists") or []:
        for f in str(j.get("flag") or "").split("; ") if j.get("flag") else []:
            g["joist flag: " + norm(f)] += 1
    el = J("check/elevations.json") or {}
    for k in ("ends_in_no_plane", "tops_off_plane", "tos_tags_overwritten"):
        g["elevations: " + k.replace("_", " ")] = len(el.get(k) or [])
    g["elevations: planes that moved nothing"] = sum(1 for p in el.get("planes") or [] if not p.get("ends"))
    for m in J("data/hanging.json") or []:
        g["hanging: " + norm(m.get("state"))] += 1
    for page in (J("check/callout_sweep.json") or {}).values():
        for k, v in page.items() if isinstance(page, dict) else []:
            g["sweep: " + k.replace("_", " ")] += len(v) if isinstance(v, list) else 0
    g["end tags on no member"] = len(J("data/end_tags_orphans.json") or [])
    for page in ((J("verify/_read_check.json") or {}).get("summary") or {}).values():
        for k, v in page.items():
            if k not in ("fix", "added") and isinstance(v, int):                  # what the readers did is not a fault
                g["read check: " + k.replace("_", " ")] += v
    for m in J("data/model_members.json") or []:
        for f in m.get("flags") or []:
            g["member flag: " + norm(f)] += 1
    g["misc rows with a flag"] = sum(1 for r in J("data/misc_estimate.json") or [] if r.get("flag"))     # readers' own words: one group
    for k, v in (J("data/misc_questions.json") or {}).items():
        if k != "in_model" and isinstance(v, list):
            g["misc: " + k.replace("_", " ")] = len(v)
    lp = J("check/load_path.json") or {}                                      # tools/load_path.py: the gravity load path
    for r in lp.get("first_causes") or []:
        g["load path: " + r["why"]] += 1
    g["load path: dependents of a first cause"] = len(lp.get("dependents") or [])
    g["load path: beam ends over a column that the support check puts on another member"] = lp.get("ends_on_a_column_not_in_supports") or 0
    g["load path: recorded supports too far away in height"] = lp.get("recorded_supports_too_far_in_height") or 0
    for k, v in (lp.get("accepted") or {}).items():
        g["load path, accepted: " + k] = v
    misc_dir = os.path.join(sd, "misc")                                    # a step that did not run leaves no file, and no group: say so
    read = [f for f in (os.listdir(misc_dir) if os.path.isdir(misc_dir) else []) if f.endswith(".json") and f not in ("prelist.json", "groups.json")]
    built = J("data/misc_estimate.json") is not None
    g["misc steel: read, not built (tools/misc_steel.py refused or did not run)"] = int(bool(read) and not built)
    g["misc steel: listed, not read"] = int(os.path.exists(os.path.join(misc_dir, "prelist.json")) and not read)
    g["joists: configured, not built"] = int(bool((J("config.json") or {}).get("joists")) and J("data/joists.json") is None)
    g["estimate: no summary file (check/estimate.json) for the replay and this gate"] = int(J("data/model_members.json") is not None and not est)
    ifc, chk = J("check/ifc.json"), J("check/ifc_check.json") or {}        # tools/ifc_export.py and tools/ifc_check.py: the 3D deliverable
    g["ifc: not written"] = int(ifc is None and J("data/model_members.json") is not None)
    for k, v in ((ifc or {}).get("no_body") or {}).items():
        g["ifc: no body: " + norm(k)] += v
    for k, v in ((ifc or {}).get("stand_ins") or {}).items():
        g["ifc: body is a stand-in: " + k] = v
    for k, v in ((ifc or {}).get("counted_not_drawn") or {}).items():
        g["ifc: counted in the estimate, not drawn: " + k] = v
    g["ifc check: not run on the file"] = int(ifc is not None and not chk)
    for label, n in (("no file", int(bool(chk.get("missing_file")))), ("names missing from the file", (chk.get("names") or {}).get("missing_n", 0)),
                     ("names in the file and not in the data", (chk.get("names") or {}).get("extra_n", 0)),
                     ("bodies that do not tessellate", (chk.get("geometry") or {}).get("did_not_tessellate_n", 0)),
                     ("bodies off the viewer mesh", (chk.get("geometry") or {}).get("off_n", 0)),
                     ("elements in no storey", (chk.get("structure") or {}).get("in_no_storey", 0)),
                     ("schema errors", (chk.get("validation") or {}).get("errors", 0))):
        g["ifc check: " + label] = n
    return {k: v for k, v in g.items() if v}


def main(sd):
    sd = os.path.abspath(sd)
    path = os.path.join(sd, "check", "explained.json")
    told = json.load(open(path)) if os.path.exists(path) else {}
    out = {}
    for name, n in sorted(groups(sd).items()):
        e = told.get(name)
        out[name] = {"count": n, "status": "open" if not e else "explained" if e.get("count") == n else "reopened",
                     **({"why": e["why"], "explained_count": e.get("count")} if e else {})}
    for name, e in told.items():                                              # explained once, and now no check reports it at all
        if name not in out:
            out[name] = {"count": 0, "status": "reopened", "why": e.get("why", ""), "explained_count": e.get("count")}
    totals = {k: json.load(open(os.path.join(sd, "check", f))) for k, f in (("estimate", "estimate.json"), ("estimate_base", "estimate_base.json"))
              if os.path.exists(os.path.join(sd, "check", f))}
    os.makedirs(os.path.join(sd, "check"), exist_ok=True)
    json.dump({"totals": totals, "groups": out}, open(os.path.join(sd, "check", "gate.json"), "w"), indent=1)
    count = collections.Counter(v["status"] for v in out.values())
    print(f"{os.path.basename(sd)}: " + "; ".join(f"{k} {v.get('total_t')} t" for k, v in totals.items()) + f" | {len(out)} groups: "
          f"{count['explained']} explained, {count['open']} open, {count['reopened']} reopened")
    for name, v in sorted(out.items(), key=lambda kv: (kv[1]["status"] != "reopened", -kv[1]["count"])):
        if v["status"] != "explained":
            print(f"  {v['status']:8} {v['count']:6d}  {name}" + (f"   (explained at {v['explained_count']}: {v['why'][:80]})" if v["status"] == "reopened" else ""))
    sys.exit(1 if count["open"] + count["reopened"] else 0)


if __name__ == "__main__":
    main(sys.argv[1])
