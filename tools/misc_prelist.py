"""Misc steel pre-list: every misc callout candidate in a set's text layer and every regular hatch family, with a stable
id, so the misc readers (workflow .claude/workflows/steel-misc-readers.js) claim each one exactly once and
tools/misc_steel.py prelist_gates checks it. Frozen once: re-running after readers have claimed ids orphans their claims,
so it refuses when misc/prelist.json exists (as tools/stage.py refuses a frozen page).
Ids: K<page>-<nnn> a data/pNN.json text line with a misc word (TOPICS), or, off the config "plans" pages, an L / PL / C /
MC size within NEAR_PT of one (on a plan, a misc size with no member is tools/callout_sweep.py's unclaimed callout);
identical lines (same text and box) are listed once. H<page>-<n> every hatch family of tools/misc_steel.py hatch_families
(config "pdf"; the same ids the builder measures), so a grating item can claim the families it cites; the others are
claimed with item null.
Not words: bare STUD (shear studs and light-gauge studs; embed studs sit on the embed detail), EMBED without a plate or
item word unless alone on its line (anchor and rebar embedment depths), DECK without a type, gauge or kind (span and
support notes).
Topic: the first TOPICS class a line matches (stairs, rails, elevations, plan, notes); a size line takes the topic of the
nearest word line; a hatch family is plan. Groups: per topic, pages in order, a new group when the next page would pass
TARGET ids (a page is never split), label <topic>-<n>; a group's ids are the rows of its topic on its pages.
Pages: config "misc_pages", else every data/pNN.json.
Writes misc/groups.json [{label, topic, pages, note}] (the workflow's args.groups), then misc/prelist.json
[{id, page, box, text, topic, tile}] (box in displayed page pt, as pNN.json).
usage: python3 tools/misc_prelist.py <set_dir>
"""
import collections
import glob
import json
import os
import re
import sys

import fitz

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import misc_steel  # noqa: E402
import stage  # noqa: E402

TOPICS = (
    ("stairs", r"\bSTAIRS?\b|\bSTRINGERS?\b|\bTREADS?\b|\bNOSINGS?\b"),
    ("rails", r"\b(HAND|GUARD)?RAILS?\b|\bRAILINGS?\b|\bGUARDS?\b"),
    ("elevations", r"\bGIRTS?\b|\bSCREEN|\bWIND\s*POSTS?\b|\bCANOP(Y|IES)\b"),
    ("plan", r"\bLADDERS?\b|\bGRATING\b|\bCHECKER|\bBENT\s*(PL|PLATE)|\bEDGE\s*(ANGLE|L\s*\d)|\bPOUR\s*STOP|\bLINTEL"
             r"|\bEMBED(DED|S)?\s*(PL|PLATE|ITEM|ANGLE|L\s*\d)|\bEMBEDS\b|^\s*EMBED\s*$|\bDBA\b"
             r"|\bKNEE\s*BRAC|\bKICKER|\b\d+\s*GA(GE|UGE)?\b|\bDECK\s+(TYPE|SCHEDULE)|\b(COMPOSITE|ROOF|FORM|FLOOR|METAL)\s+(STEEL\s+)?DECK\b"),
    ("notes", r"\bBY\s+OTHERS\b|\bMISC(\.|ELLANEOUS)?\s*METALS?\b"),
)
SIZE = re.compile(r"(?<![A-Z0-9])\d*(L\s*\d+(\.\d+|[- ]\d+/\d+)?\s*X\s*\d|PL\s*\d|M?C\s*\d+(\.\d+)?\s*X\s*\d)")   # angle legs may be 3-1/2
NEAR_PT = 30.0      # about three text lines: a size printed under or beside its misc word
TARGET = 60         # ids per reader group; most are notes claimed with item null


def gap(a, b):
    """Distance between two boxes [x0, y0, x1, y1] (0 when they touch or overlap), the larger of the x and y gaps."""
    return max(a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3], 0)


def hits(lines, sizes=True):
    """[(line, topic)] of one page's text lines in pNN.json order: misc word lines, and (sizes) L / PL / C / MC size lines
    within NEAR_PT of a word line, which take its topic."""
    seen, out = set(), []
    for ln in lines:
        k = (ln["text"], tuple(ln["box"]))
        if k not in seen:
            seen.add(k)
            out.append((ln, next((t for t, rx in TOPICS if re.search(rx, ln["text"].upper())), None)))
    words = [(ln, t) for ln, t in out if t]
    if not sizes or not words:
        return words
    near = lambda ln: min(words, key=lambda w: gap(ln["box"], w[0]["box"]))
    return [(ln, t or near(ln)[1]) for ln, t in out
            if t or SIZE.search(ln["text"].upper()) and gap(ln["box"], near(ln)[0]["box"]) <= NEAR_PT]


def main(sd):
    path = os.path.join(sd, "misc", "prelist.json")
    if os.path.exists(path):
        sys.exit("misc/prelist.json is already frozen: readers' claims refer to its ids")
    conf = json.load(open(os.path.join(sd, "config.json")))
    files = {int(re.findall(r"\d+", os.path.basename(f))[0]): f for f in glob.glob(os.path.join(sd, "data", "p[0-9]*.json"))}
    pages = sorted(int(p) for p in conf.get("misc_pages") or files)
    pdf = fitz.open(conf["pdf"]) if conf.get("pdf") else None
    if pdf is None:
        print("no config pdf: hatch families not listed (a grating hatch item cannot pass the pre-list gate)")
    rows = []
    for p in pages:
        d = json.load(open(files[p]))
        tile = lambda b: stage.tile_of(d["tiles"], (b[0] + b[2]) / 2, (b[1] + b[3]) / 2)[0] if d.get("tiles") else None
        for n, (ln, t) in enumerate(hits(d["lines"], str(p) not in (conf.get("plans") or {}))):
            rows.append({"id": f"K{p}-{n:03d}", "page": p, "box": ln["box"], "text": ln["text"], "topic": t, "tile": tile(ln["box"])})
        for f in misc_steel.hatch_families(pdf[p - 1]) if pdf is not None and p <= len(pdf) else []:
            ls = f["lines"]
            xs = [x for y, x0, x1 in ls["h"] for x in (x0, x1)] + [x for x, y0, y1 in ls["v"]]
            ys = [y for y, x0, x1 in ls["h"]] + [y for x, y0, y1 in ls["v"] for y in (y0, y1)]
            box = [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)]
            rows.append({"id": f["id"], "page": p, "box": box, "topic": "plan", "tile": tile(box),
                         "text": f"hatch: {f['width']} pt lines, colour {f['color']}, pitch {f['pitch']}"})
    groups = []
    for topic, _ in TOPICS:
        per = collections.Counter(r["page"] for r in rows if r["topic"] == topic)
        g = None
        for p in sorted(per):
            if g is None or g["n"] + per[p] > TARGET:
                g = {"label": f"{topic}-{sum(x['topic'] == topic for x in groups) + 1}", "topic": topic, "pages": [], "n": 0}
                groups.append(g)
            g["pages"].append(p)
            g["n"] += per[p]
    groups = [{"label": g["label"], "topic": g["topic"], "pages": g["pages"], "note": f"{g['n']} pre-list ids"} for g in groups]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(groups, open(os.path.join(sd, "misc", "groups.json"), "w"), indent=1)     # first: a frozen pre-list always has groups
    json.dump(rows, open(path, "w"), indent=0)
    for g in groups:
        print(f"{g['label']}: pages {g['pages']}, {g['note']}")
    print(f"{len(rows)} pre-list ids in {len(groups)} groups -> misc/prelist.json, misc/groups.json")


if __name__ == "__main__":
    main(sys.argv[1])
