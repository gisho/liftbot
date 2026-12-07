"""Railing runs as boxes and quantities (misc steel, tools/misc_steel.py). Moved from a per-set builder; the caller
gives every value (height, post spacing, picket spacing, lb/ft, wall side), so nothing defaults in here. Changed on the
move: a plain handrail is one rail on posts, a run ending on a riser step keeps its end post, and wall brackets follow
each leg of a turning run.

A run is a polyline [[X, Y, Z] ft] along the nosing or walking surface. Rails sit at the height above it: a wall
handrail is one rail on brackets back to the wall (on its 'left' or 'right' walking from the first point, segment by
segment); a handrail is one rail on posts; a guard is a top rail plus a bottom rail 4 in up (pickets) or a mid rail at
half height (no pickets), and a guard+handrail adds a handrail at 36 in. Posts (brackets) at the post spacing measured
in plan, one more at the end of the last segment with plan length; pickets at the picket spacing between posts.
Segments shorter than RISER_FT in plan (riser steps, newels) add no length, rails or posts.
"""
import math

import connections

UP = [0.0, 0.0, 1.0]
RISER_FT = 0.05
PIPE_IN, PICKET_IN = 1.5, 0.5        # drawn section sizes, in (weights come from the caller's lb/ft)


def _unit(v):
    n = math.sqrt(sum(x * x for x in v)) or 1e-9
    return [x / n for x in v]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def run_length(pts):
    """LF of a run: segments along the slope, riser steps (under RISER_FT in plan) left out."""
    return sum(math.dist(P, Q) for P, Q in zip(pts, pts[1:]) if math.hypot(Q[0] - P[0], Q[1] - P[1]) >= RISER_FT)


def rail_run(run, pipe_lbft, picket_lbft):
    """run: polyline, kind (guard | handrail | wall handrail | guard+handrail), height_in, post_in, picket_in (None: no
    pickets), wall (wall handrail: 'left' | 'right'). Returns (verts in m, faces, quantities)."""
    pts, kind, h, post_in, picket_in = run["polyline"], run["kind"], run["height_in"], run["post_in"], run.get("picket_in")
    side = 1.0 if run.get("wall") == "left" else -1.0
    last_j = max((j for j, (P, Q) in enumerate(zip(pts, pts[1:])) if math.hypot(Q[0] - P[0], Q[1] - P[1]) >= RISER_FT), default=-1)
    v, f = [], []
    q = {"rail_ft": 0.0, "post_ft": 0.0, "picket_ft": 0.0, "posts": 0, "pickets": 0, "length_ft": 0.0}

    def box(c, ax, uw, uh, l_in, w_in, h_in):
        vs, fs = connections.box(c, ax, uw, uh, l_in, w_in, h_in)
        f.extend([[k + len(v) for k in face] for face in fs])
        v.extend(vs)

    rails = [h] if kind in ("wall handrail", "handrail") else [h, 4.0 if picket_in else h / 2] + ([36.0] if kind == "guard+handrail" else [])
    for j, (P, Q) in enumerate(zip(pts, pts[1:])):
        last = j == last_j                                                # a riser step at the end still gets the end post
        L = math.dist(P, Q)
        Lh = math.hypot(Q[0] - P[0], Q[1] - P[1])                      # spacings are scaled horizontally
        if Lh < RISER_FT:                                                 # riser step / newel: the next segment's post covers it
            continue
        a = _unit([Q[i] - P[i] for i in range(3)])
        uw = _unit(_cross(UP, a)) if abs(a[2]) < 0.999 else [1.0, 0.0, 0.0]
        uh = _cross(a, uw)
        hd = _unit([a[0], a[1], 0.0])
        inward = [side * hd[1], -side * hd[0], 0.0]                       # from the wall to the rail, this segment
        q["length_ft"] += L
        for z in rails:
            box([(P[i] + Q[i]) / 2 + UP[i] * z / 12 for i in range(3)], a, uw, uh, L * 12, PIPE_IN, PIPE_IN)
            q["rail_ft"] += L
        n_post = max(1, math.ceil(Lh * 12 / post_in))
        for k in range(n_post + (1 if last else 0)):                       # posts, or brackets back to the wall
            base = [P[i] + (Q[i] - P[i]) * k / n_post for i in range(3)]
            if kind == "wall handrail":
                box([base[i] - inward[i] * 1.5 / 12 + UP[i] * (h - 1.5) / 12 for i in range(3)], UP, hd, _cross(UP, hd), 3.0, 0.5, 0.5)
            else:
                box([base[i] + UP[i] * h / 2 / 12 for i in range(3)], UP, hd, _cross(UP, hd), h, PIPE_IN, PIPE_IN)
                q["post_ft"] += h / 12
            q["posts"] += 1
        if picket_in:
            n_p = int(Lh * 12 // picket_in)
            for k in range(1, n_p):
                base = [P[i] + (Q[i] - P[i]) * k / n_p for i in range(3)]
                hp = h - 4.0 - 1.5
                box([base[i] + UP[i] * (4.0 + hp / 2) / 12 for i in range(3)], UP, hd, _cross(UP, hd), hp, PICKET_IN, PICKET_IN)
                q["picket_ft"] += hp / 12
                q["pickets"] += 1
    q["lines"] = len(rails)
    q["lb"] = round((q["rail_ft"] + q["post_ft"]) * pipe_lbft + q["picket_ft"] * picket_lbft, 1)
    q = {k: round(x, 1) if isinstance(x, float) else x for k, x in q.items()}
    return v, f, q
