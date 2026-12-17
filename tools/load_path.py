"""Gravity load path of the model, the last review: is every column, beam, brace and joist held all the way down to a base?

Reachability is not enough: two beams that frame into each other reach each other, and a beam held at one end is reached.
Here a member is held only when every end rests on something already held, worked out from the bases up until nothing
changes:
  column   a stack on a base is held; a piece above is held by the piece below; a stack that starts on steel is held by
           that member; a stack that starts on neither is a first cause (tools/supports.py decides the start)
  beam,    an end is held by any held member at that joint: the support in data/supports.json, a column that passes the
  brace    end or tops out within the member's depth under it, a beam that crosses or ends there (supports.json names
           one member per end, and at a joint of three it may name the one that only ends there), and for a beam a
           sloping brace that ends there and whose other end is held (a strut or kicker: a triangle). Two beams that
           only meet end to end hold nothing. An end with no member at all is looked up in this order: a placed joist or
           joist girder under it (held by that joist); a miscellaneous steel member that bears (a seat or bearing angle,
           a post, a beam; not a pour stop or closure plate); for a brace, another brace end at the same work point; the
           reader's note calling the member a cantilever or its support a moment connection; a word in the reader's
           note for what it may bear on outside the model (wall, precast, masonry, concrete, embed, pier, slab); the
           reason tools/supports.py records for a free member (posts not modelled and the like). These are keyword
           hits on the whole note, not a reading of that end: each is a class to answer for, not a finding.
           A beam held at one end whose other end has only unheld members on it (an edge beam on cantilever tips)
           is accepted only with the reader's cantilever or moment mark. A beam that continues past its support with no
           mark is not: without the mark the check cannot tell an overhang from a missing column.
  joist    each end on a held model member or joist girder within reach (data/joists.json, as joists.off_support),
           else on a miscellaneous steel member that bears
Every end accepted on anything but a held member is counted by class, because it is an assumption someone has to answer
for. A member never held is a first cause (an end on nothing, a stack on neither, members that only hold each other: a
corner where beam ends meet with nothing under it, an unmarked cantilever carrying an edge beam, framing with no column
or wall in the model) or a dependent of one, named with the first cause it hangs on.
This shows the model has a complete gravity load path. It does not check strength, connections or lateral stability, and
miscellaneous steel is taken as a support without being checked itself.
Writes check/load_path.json {members, held, accepted, first_causes, dependents, rings, by_level} and prints the counts.
Exit 1 while a class has no explanation at its present count in check/explained.json (the groups of tools/gate.py).
usage: python3 tools/load_path.py <set_dir>
"""
import collections
import json
import math
import os
import re
import sys

REACH, Z_BAND, NODE = 2.0, 1.5, 0.5            # ft: plan reach to a joist or misc member, height band, brace work point
COL_TOL, BEAM_TOL, Z_TOL, DEPTH = 0.75, 0.6, 1.0, 1.5      # as tools/supports.py; DEPTH: a member whose size is not in the table
BRACE_TOL, BRACE_Z, RISE = 1.0, 3.0, 1.0       # as tools/supports.py: a brace ends at a work point off the member; a prop rises
WALL = "bears on a wall read off the foundation plan (tools/walls.py)"
OUTSIDE = re.compile(r"\b(walls?|precast|masonry|cmu|concrete|embeds?|piers?|slab|foundation|grade beam)\b", re.I)
MARKED = re.compile(r"cantilever|\bcant\b|moment conn", re.I)    # the reader's words for a member fixed at its support
BEARS = re.compile(r"bearing|seat|embed|post|beam|column|hanger|stringer|girder|frame", re.I)      # a misc part that carries a member end


def cells_of(items):
    """Plan grid (10 ft cells) over segments [(name, a, b, depth_ft, level)]."""
    cells = collections.defaultdict(list)
    for it in items:
        a, b = it[1], it[2]
        n = max(1, int(math.dist(a[:2], b[:2]) / 5))
        for k in range(n + 1):
            cells[(round((a[0] + (b[0] - a[0]) * k / n) / 10), round((a[1] + (b[1] - a[1]) * k / n) / 10))].append(it)
    return cells


def around(cells, p):
    return {id(s): s for i in (-1, 0, 1) for k in (-1, 0, 1) for s in cells.get((round(p[0] / 10) + i, round(p[1] / 10) + k), ())}.values()


def under(cells, p, lo, hi, skip=()):
    """Names of the segments within REACH of p in plan whose top there is between p.z - lo and p.z + hi (a plumb one:
    any part of it in that band), nearest first."""
    out = []
    for name, a, b, depth, _ in around(cells, p):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dy * dy
        t = min(1.0, max(0.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2)) if L2 > 0.01 else 0.0
        d = math.hypot(a[0] + t * dx - p[0], a[1] + t * dy - p[1])
        zlo, zhi = (min(a[2], b[2]), max(a[2], b[2])) if L2 <= 0.01 else (a[2] + t * (b[2] - a[2]),) * 2
        if name not in skip and d <= REACH and zlo <= p[2] + hi and zhi >= p[2] - lo - depth:
            out.append((d, name))
    return [n for _, n in sorted(out)]


def solve(members, recs, joists=(), misc=(), depth_ft=lambda size: DEPTH, recorded=lambda m: None, trace=None, walls=None):
    """({name: ("held", None) | ("first cause", why) | ("dependent", the first cause it hangs on)}, {accepted class: ends},
    (ends found on a column that data/supports.json does not record, recorded supports dropped as too far off in
    height)). recorded(member): the reason on record for a free
    end, or None. Inside, an end is ("on", holders), ("ok", accepted class) or ("none", why); trace, when given, is filled
    with them. A member in a ring carries the ring's name as a third item."""
    wall_runs, wall_tol = (walls or {}).get("walls") or [], (walls or {}).get("tol_ft", 1.0)

    def on_wall(p):                                                 # an end on a wall line of the foundation plan that carries steel
        import walls as W
        return any(W.on(w, p, wall_tol) and p[2] <= w["top_ft"] + 1.0 for w in wall_runs)       # not an end far above what the wall is drawn to
    by = {m["name"]: m for m in members}
    placed = [j for j in joists if "p0" in j]
    depth = lambda j: max(j["depth_in"] if isinstance(j["depth_in"], list) else [j["depth_in"]]) / 12
    note = lambda m: (m.get("src") or {}).get("note", "") if isinstance(m.get("src"), dict) else ""
    bcells = cells_of([(m["name"], m["p0"], m["p1"], 0.0, m.get("level")) for m in members if m["kind"] == "beam"])
    jcells = cells_of([("joist " + j["id"], j["p0"], j["p1"], depth(j), None) for j in placed])
    gcells = cells_of([(m["name"], m["p0"], m["p1"], 0.0, None) for m in members] + [("joist " + j["id"], j["p0"], j["p1"], 0.0, None) for j in placed if j["kind"] == "joist girder"])
    mcells = cells_of([(x["name"], x["p0"], x["p1"], 0.0, None) for x in misc if x.get("category") != "bent_plate" and BEARS.search(str(x.get("part") or ""))])
    cols = collections.defaultdict(list)                            # plan cell -> columns
    for c in (m for m in members if m["kind"] == "column"):
        cols[(round(c["p0"][0]), round(c["p0"][1]))].append(c)
    tips, pcells = collections.defaultdict(set), collections.defaultdict(list)       # brace work points; brace ends that prop
    for m in (m for m in members if m["kind"] == "brace"):
        for e, p in (("a", m["p0"]), ("b", m["p1"])):
            tips[tuple(round(c / NODE) for c in p)].add(m["name"])
            if abs(m["p0"][2] - m["p1"][2]) >= RISE:                # a level brace is plan bracing: it props nothing
                pcells[(round(p[0] / 10), round(p[1] / 10))].append((p, f"prop {m['name']} {e}"))

    def column_under(m, p):
        """A column that passes the end or tops out within the member's depth under it. data/supports.json wants the
        top within 0.6 ft of the top of steel, so a beam that sits on its column records the beam beside it instead."""
        near = [c for i in (-1, 0, 1) for k in (-1, 0, 1) for c in cols.get((round(p[0]) + i, round(p[1]) + k), ())
                if math.dist(c["p0"][:2], p[:2]) <= COL_TOL and c["p0"][2] - 0.6 <= p[2] and c["p1"][2] >= p[2] - depth_ft(m.get("size")) - 0.6]
        return {min(near, key=lambda c: math.dist(c["p0"][:2], p[:2]))["name"]} if near else set()

    def beams_at(m, p):
        """(every beam that crosses or ends at p, those of them on m's own line). The reach of tools/supports.py; in
        height, within Z_TOL, or on the same level label and no further off than the deeper of the two plus 1.5 ft
        (supports.py takes a level label at any height: a beam well above another does not rest on it)."""
        ux, uy = m["p1"][0] - m["p0"][0], m["p1"][1] - m["p0"][1]
        out, lap = set(), set()
        for name, a, b, _, level in around(bcells, p):
            dx, dy = b[0] - a[0], b[1] - a[1]
            L2 = dx * dx + dy * dy
            if name == m["name"] or L2 < 0.01:
                continue
            t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2
            dz = abs(a[2] + t * (b[2] - a[2]) - p[2])
            if (-0.02 <= t <= 1.02 and math.hypot(a[0] + t * dx - p[0], a[1] + t * dy - p[1]) <= BEAM_TOL
                    and (dz <= Z_TOL or m.get("level") is not None and m.get("level") == level and dz <= max(depth_ft(m.get("size")), depth_ft(by[name].get("size"))) + 1.5)):
                out.add(name)
                if abs(ux * dx + uy * dy) > 0.995 * math.hypot(ux, uy) * math.sqrt(L2):
                    lap.add(name)
        return out, lap

    def props_at(m, p):
        """Sloping braces that end at p: each props the joint when its other end is held (beam, strut and column: a triangle)."""
        return {name for q, name in around_points(p) if math.dist(q[:2], p[:2]) <= BRACE_TOL and abs(q[2] - p[2]) <= BRACE_Z and name[5:-2] != m["name"]}
    around_points = lambda p: [x for i in (-1, 0, 1) for k in (-1, 0, 1) for x in pcells.get((round(p[0] / 10) + i, round(p[1] / 10) + k), ())]

    ends, seated, sides, laps, far = {}, 0, {}, {}, 0
    for m in (m for m in members if m["kind"] != "column"):
        out = []
        for e, p in (("a", m["p0"]), ("b", m["p1"])):
            v = (recs.get(m["name"]) or {}).get(e) or {}
            under_it = column_under(m, p)
            seated += bool(under_it) and v.get("kind") != "column"
            at, lap = beams_at(m, p)
            rec = {v["support"]} if v.get("kind") == "column" or v.get("kind") == "member" and (m["kind"] == "brace" or v["support"] in at) else set()
            far += v.get("kind") == "member" and not rec
            on = rec | under_it | at
            sides[(m["name"], e)] = set(on)
            laps[(m["name"], len(out))] = lap if m["kind"] == "beam" else set()    # a brace is in plan on the line of its own beam
            on |= props_at(m, p) if m["kind"] == "beam" else set()
            why = recorded(m) or ""
            j = [] if on else under(jcells, p, Z_BAND, Z_BAND)
            out.append(("on", tuple(sorted(on) or j)) if on or j else ("ok", "on miscellaneous steel") if under(mcells, p, Z_BAND, Z_BAND)
                       else ("ok", "brace end at a work point with other braces") if len(tips[tuple(round(c / NODE) for c in p)]) > 1
                       else ("ok", "cantilever marked by the reader") if MARKED.search(note(m)) or MARKED.search(why)
                       else ("ok", "bears outside the model: a word in the reader's note") if OUTSIDE.search(note(m))
                       else ("ok", "bears outside the model: the reason tools/supports.py records") if why
                       else ("ok", WALL) if on_wall(p)
                       else ("none", f"{m['kind']} end on nothing"))
        ends[m["name"]] = out
    for q, name in (x for v in pcells.values() for x in v):         # a prop is as good as what the brace's other end stands on
        other = sides.get((name[5:-2], "b" if name[-1] == "a" else "a")) or set()
        ends[name] = [("on", tuple(sorted(other)))] if other else [("none", "brace end on nothing")]
    stacks = collections.defaultdict(list)
    for c in (m for m in members if m["kind"] == "column"):
        stacks[(round(c["p0"][0], 1), round(c["p0"][1], 1))].append(c)
    for stack in stacks.values():
        stack.sort(key=lambda c: c["p0"][2])
        start = (recs.get(stack[0]["name"]) or {}).get("a")
        ends[stack[0]["name"]] = ([] if not start else [("on", (start["support"],))] if start.get("support")
                                  else [("ok", "bears outside the model: the reason tools/supports.py records")] if recorded(stack[0])
                                  else [("none", "column start on neither a base nor a member")])
        for lo, hi in zip(stack, stack[1:]):
            ends[hi["name"]] = [("on", (lo["name"],))]
    for j in placed:
        own, out = "joist " + j["id"], []
        for p in (j["p0"], j["p1"]):
            h = under(gcells, p, depth(j) + 1, 1, skip=(own,))
            out.append(("on", tuple(h)) if h else ("ok", "on miscellaneous steel") if under(mcells, p, depth(j) + 1, 1)
                       else ("ok", WALL) if on_wall(p) else ("none", f"{j['kind']} end on nothing"))
        ends[own] = out
    if trace is not None:
        trace.update(ends)
    holds = lambda e, held: e[0] == "on" and any(k in held for k in e[1])
    held, grew = set(), True

    def marked_tip():
        """A beam held at one end whose other end has only unheld members on it carries them as a cantilever when the
        reader marked it: that end is accepted, one beam at a time."""
        for n in sorted(ends):
            m, es = by.get(n), ends[n]
            if n not in held and m and m["kind"] == "beam" and MARKED.search(note(m) + " " + (recorded(m) or "")):
                bad = [i for i, e in enumerate(es) if not (e[0] == "ok" or holds(e, held))]
                if len(bad) == 1 and es[bad[0]][0] == "on" and holds(es[1 - bad[0]], held):
                    es[bad[0]] = ("ok", "cantilever marked by the reader")
                    return True
        return False
    while grew:
        grew = False
        for n, es in ends.items():
            if n not in held and all(e[0] == "ok" or holds(e, held) for e in es) and (not es or any(holds(e, held) or e[0] == "ok" and not e[1].startswith("cantilever") for e in es)):
                held.add(n)
                grew = True
        grew = grew or marked_tip()
    accepted = collections.Counter(e[1] for n in held for e in ends[n] if e[0] == "ok")
    for (n, i), lap in laps.items():                                # an end that only a beam on its own line holds: lapped, or drawn twice
        if n in held and ends[n][i][0] == "on" and lap and not any(k in held and k not in lap for k in ends[n][i][1]):
            accepted["lies along a held beam on the same line (lapped or drawn twice)"] += 1
    accepted["members held with no end on a held member"] = sum(1 for n in held if ends[n] and not any(holds(e, held) for e in ends[n]) and not n.startswith("prop "))
    first, deps, above = {}, {}, collections.defaultdict(list)       # above: unheld holder -> the unheld members on it
    loose = [n for n in ends if n not in held]
    for n in loose:
        none = [e[1] for e in ends[n] if e[0] == "none"]
        waits = [k for e in ends[n] if e[0] == "on" and not holds(e, held) for k in e[1]]
        for k in waits:
            above[k].append(n)
        if none or not waits:                                       # an end on nothing, or no unheld member to blame
            first[n] = none[0] if none else "cantilever at both ends"
    todo = [(c, c) for c in sorted(first)]
    while todo:                                                     # each dependent takes the first cause that reaches it
        n, c = todo.pop()
        for k in above[n]:
            if k not in first and k not in deps:
                deps[k] = c
                todo.append((k, c))
    ring = {n: n for n in loose if n not in first and n not in deps}   # no first cause below: every path comes back round
    hung, grew = [], True
    while grew:                                                     # a member nothing in the ring waits on only hangs from it
        leaf = [n for n in ring if not any(k in ring for k in above[n])]
        grew = bool(leaf)
        for n in leaf:
            del ring[n]
            hung.append(n)

    def top(n):
        while ring[n] != n:
            n = ring[n]
        return n
    for n in sorted(ring):
        for k in above[n]:
            if k in ring:
                ring[top(k)] = top(n)
    for n in reversed(hung):                                        # nearest the ring first
        deps[n] = next(top(k) if k in ring else deps[k] for e in ends[n] if e[0] == "on" and not holds(e, held) for k in e[1] if k in ring or k in deps)
    status = {}
    for n in ends:
        if not n.startswith("prop "):                               # a prop is a brace seen from one end, not a member
            status[n] = (("held", None) if n in held else ("first cause", first[n]) if n in first else ("dependent", deps[n]) if n in deps
                         else ("first cause", "members that only hold each other", top(n)))
    return status, {k: v for k, v in accepted.items() if v}, (seated, far)


def main(sd):
    import gate
    import supports
    sd = os.path.abspath(sd)
    J = lambda n, none=None: json.load(open(os.path.join(sd, n))) if os.path.exists(os.path.join(sd, n)) else none
    members, joists = J("data/model_members.json"), (J("data/joists.json") or {}).get("joists") or []
    try:                                                            # section depths; without the table every member is DEPTH deep
        import build3d
        shapes = build3d.load_shapes()
        depth = lambda size: (shapes.get(build3d.norm(size)) or {}).get("d", DEPTH * 12) / 12 if size else DEPTH
    except (ImportError, OSError):
        depth = lambda size: DEPTH
    recorded = lambda m: (lambda w: None if w == "open: check" else w)(supports.why_free(m))     # the reason supports.py records for a free member
    status, accepted, seated = solve(members, J("data/supports.json"), joists, J("data/misc_members.json", []), depth, recorded, walls=J("data/walls.json"))
    info = {m["name"]: (m["kind"], str(m.get("level") or m["kind"])) for m in members}
    info.update({"joist " + j["id"]: (j["kind"], str(j["level"])) for j in joists})
    by_level, rings = collections.defaultdict(collections.Counter), collections.defaultdict(list)
    for n, st in status.items():
        by_level[info[n][1]][st[0]] += 1
        if len(st) == 3:
            rings[st[2]].append(n)
    row = lambda n, key, v: {"name": n, "kind": info[n][0], "level": info[n][1], key: v}
    out = {"members": len(status), "held": sum(1 for st in status.values() if st[0] == "held"),
           "joists_not_placed": sum(1 for j in joists if "p0" not in j), "ends_on_a_column_not_in_supports": seated[0], "recorded_supports_too_far_in_height": seated[1], "accepted": dict(accepted),
           "first_causes": [row(n, "why", st[1]) for n, st in sorted(status.items()) if st[0] == "first cause"],
           "dependents": [row(n, "hangs_on", st[1]) for n, st in sorted(status.items()) if st[0] == "dependent"],
           "rings": sorted(({"members": len(v), "levels": dict(collections.Counter(info[n][1] for n in v)), "one": sorted(v)[0]} for v in rings.values()),
                           key=lambda r: (-r["members"], r["one"])),
           "by_level": {k: dict(v) for k, v in sorted(by_level.items())}}
    os.makedirs(os.path.join(sd, "check"), exist_ok=True)
    json.dump(out, open(os.path.join(sd, "check", "load_path.json"), "w"), indent=1)
    told = J("check/explained.json", {})
    todo = {k: v for k, v in gate.groups(sd).items() if k.startswith("load path") and (told.get(k) or {}).get("count") != v}
    print(f"{os.path.basename(sd)}: {out['held']} of {out['members']} members held down to a base; first causes {len(out['first_causes'])} "
          f"{dict(collections.Counter(r['why'] for r in out['first_causes']))} ({len(out['rings'])} rings); dependents {len(out['dependents'])}; "
          f"ends accepted on an assumption {dict(accepted)}")
    for k, v in sorted(todo.items(), key=lambda kv: -kv[1]):
        print(f"  not explained {v:6d}  {k}")
    sys.exit(1 if todo else 0)


if __name__ == "__main__":
    main(sys.argv[1])
