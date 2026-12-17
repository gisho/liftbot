"""Start a new drawing set from its PDF: the set folder, the page data, a first config.json and BRIEF.md, and the next steps.

usage: python3 tools/new_set.py <set.pdf> <name> [sets_root]      (default root: experiments/18_Steel_Takeoff; folder _<name>)
What it does:
  1. makes <root>/_<name>/ (refuses an existing folder) and runs tools/pdf_prep.py into it;
  2. surveys every page from the text and the strokes: the sheet number and title in the title block, the scale printed
     on the sheet, how many member size callouts it carries, and for the framing plans the stroke widths the callouts
     sit on (each callout -> the heaviest long parallel line beside it; light weights dropped), a plan_box
     that is the sheet left of the title block, and a level name from the title; over the whole set: metric or imperial designations, joist designations, end force tags;
  3. writes config.json (pdf, units, plans, estimate, viewer) and BRIEF.md (sheet map, what the survey found, the reader
     rules every set shares) with every guessed value marked "check";
  4. prints the survey and the steps that follow, in order.
The survey proposes, it does not decide: a legend inside the plan_box gives rows that are not members, a wall can share
the member weight, a sheet with several views has one scale here. Open each framing plan page image (png/p-NN.png) against its config entry before
the ledger runs.
"""
import collections
import json
import os
import re
import subprocess
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import ledger  # noqa: E402

SHEET = re.compile(r"^[A-Z]{1,3}-?\d{1,4}(?:\.\d{1,2})?[A-Z]?$")
SCALE_IN = re.compile(r"(\d+)\s*/\s*(\d+)\s*\"?\s*=\s*1\s*'\s*-?\s*0")
SCALE_M = re.compile(r"\b1\s*:\s*(\d{2,3})\b")
JOIST = re.compile(r"\b\d{1,2}(?:K|LH|DLH)\d{1,2}\b|\b\d{2,3}G\d+N[\d.]+K?\b")
TAG = re.compile(r"^(V|P|H|M|R)\s?=?\s?\d+(\.\d+)?\s?[kK]?$")
METRIC = re.compile(r"\bW\d{3}\s*[Xx]\s*\d{2,3}\b")
LEVELS = [(r"ROOF", "ROOF"), (r"MEZZ", "MEZZ"), (r"(LEVEL|FLOOR)\s*0?(\d+)", None), (r"SECOND", "L2"), (r"THIRD", "L3"), (r"FOURTH", "L4"), (r"FIFTH", "L5")]
MIN_CALLOUTS, LONG_PT, SHARE, HEAVY = 15, 40.0, 0.10, 0.45     # a member width: this share of the callouts, and at least HEAVY of the heaviest such width


def title_block(page):
    """(sheet number, title, left edge of the title block) from the bottom right of the page: the tallest sheet-number-like
    text, the lines above it, and where that column of text starts."""
    W, H = page["size_pt"]
    cands = [l for l in page["lines"] if SHEET.match(l["text"].strip()) and l["box"][0] > 0.75 * W and l["box"][1] > 0.6 * H]
    if not cands:
        return None, "", 0.9 * W
    s = max(cands, key=lambda l: l["box"][3] - l["box"][1])
    x0 = min(s["box"][0], 0.85 * W) - 40
    above = [l for l in page["lines"] if l["box"][0] >= x0 and 0.55 * H < l["box"][1] < s["box"][1] and re.search(r"[A-Z]{3,}", l["text"])
             and not re.search(r"SCALE|DATE|DRAWN|CHECKED|PROJECT|JOB|REVISION|ISSUE|SHEET|STAGE|DWG", l["text"].upper())]
    words = [l["text"].strip() for l in sorted(above, key=lambda l: -l["box"][1])[:3]][::-1]
    return s["text"].strip(), re.sub(r"^.*\bTITLE\b[:\s]*", "", " ".join(words))[:90], x0


def survey(page):
    """What one page shows: callout count, the stroke widths the callouts sit on, their box, the printed scales."""
    calls = [l for l in page["lines"] if ledger.SHAPE.search(l["text"])]
    long_ = [s for s in page["segments"] if max(abs(s[3] - s[1]), abs(s[4] - s[2])) >= LONG_PT and ledger.axis_of(s)]
    widths = collections.Counter()
    for l in calls:
        x0, y0, x1, y1 = l["box"]
        horiz = (x1 - x0) >= (y1 - y0)
        cx, cy, best = (x0 + x1) / 2, (y0 + y1) / 2, None
        for s in long_:
            if (ledger.axis_of(s) == "h") != horiz:
                continue
            d = abs(s[2] - cy) if horiz else abs(s[1] - cx)
            lo, hi = (min(s[1], s[3]), max(s[1], s[3])) if horiz else (min(s[2], s[4]), max(s[2], s[4]))
            # the heaviest line beside the callout: a leader or an underline lies nearer than the member it labels
            if d <= ledger.NEAR and lo - 5 <= (cx if horiz else cy) <= hi + 5 and (best is None or (s[0], -d) > (best[1][0], -best[0])):
                best = (d, s)
        if best:
            widths[round(best[1][0], 2)] += 1
    scales = collections.Counter()
    for l in page["lines"]:
        m, k = SCALE_IN.search(l["text"]), SCALE_M.search(l["text"]) if "SCALE" in l["text"].upper() or l["text"].strip().startswith("1:") else None
        if m and int(m.group(2)):
            scales[round(1 / (72.0 * int(m.group(1)) / int(m.group(2))), 6)] += 1
        elif k:
            scales[round(25.4 / 72 * int(k.group(1)) / 304.8, 6)] += 1
    total = sum(widths.values())
    common = [w for w, n in widths.items() if total and n / total >= SHARE]       # thin lines near a callout are leaders and dimensions
    member_w = sorted(w for w in common if w >= HEAVY * max(common))
    return {"callouts": len(calls), "tied": total, "widths": dict(widths.most_common(5)), "member_w": member_w, "scales": dict(scales.most_common(3))}


def level_of(title, used):
    t = title.upper()
    for pat, name in LEVELS:
        m = re.search(pat, t)
        if m:
            return name or f"L{int(m.group(2))}"
    return f"LEVEL{len(used) + 1}"


BRIEF = """# {name}: brief for every reader agent (local only, never commit)

Goal: a detailed 3D model and estimate of the structural steel read from `{pdf}` ({pages} pages). What the set does not
give is a question, never a guess.

Work only from local files. **No web search or fetch, no installs, no network.** Write scratch files only in your own
subfolder `agents/<your task>/`. Return results through the structured output. Paths below are relative to
`{folder}/`. Do not open any other set's folder.

Method: read `{skills}/reading-steel-drawing-sets/SKILL.md` first.

## Files
- `data/pNN.json` (tools/pdf_prep.py): `size_pt`, `lines`, `segments`, `tiles`. PDF points, origin top-left.
- `tiles/pNN_rRcC.png` (150 dpi, pt = pt_box origin + px * 0.48), `png/p-NN.png`; zoom with fitz on the PDF as needed.
- `data/ledger_pNN.csv`, `data/unlabeled_pNN.csv` (framing plans, after tools/ledger.py).

## Sheet map (page -> sheet), from the title blocks by script: CHECK each line against the page
{sheet_map}

## Known so far (by script: CHECK before the readers start, then add what the plan legends print)
{known}
- TODO: how callouts read on this set (studs, camber, top-of-steel offsets), what the plan symbols mean (column types,
  moment and lateral marks, braced frame markers), the top of steel of each level, and what is not steel.

## Rules for region readers
- Give each member's ends at the centrelines of its supports (the girder or column it frames into), not where the drawn
  line stops short of them.
- A size printed beside a column symbol with no stud count is that column's label: remove the row and say so.
- A removed row that is a joist names its designation in the reason.
- A callout the ledger tied to a leader or another stray line goes back to the member it labels (fix, with the member's
  ends). Where a row and an unlabeled line are one member, keep one and remove the other, saying which.
- Members you see with no id (skewed members, short stubs, members the ledger missed) are added with both ends and their
  size, or with the size marked not given.
- Every value carries its source (sheet, tile, printed / scaled / inferred). What is not given is a question with the
  place you looked.
"""

NEXT = """
Next, in order (tools/README.md has each step's detail):
  1. Open png/p-NN.png for each framing plan and correct config.json "plans" (member_w, plan_box, level, ft_per_pt) and
     BRIEF.md (sheet map, Known so far).
  2. python3 tools/ledger.py {set}                 callouts tied to lines
  3. python3 tools/stage.py {set}                  freeze ids and reader regions (once only)
  4. workflow steel-skeleton-read {{dir: "{set}"}}{joists}
  5. workflow steel-region-readers {{dir, member_strokes, groups}}, then tools/reader_gate.py and tools/check_reads.py
  6. python3 tools/build.py {set}                  every script step, the IFC, its read-back check and the gate
  7. python3 tools/misc_prelist.py {set} (once only), the misc and stairs workflows, then tools/build.py again
  8. python3 tools/steel_viewer.py {set} v01       the viewer model
"""


def main(pdf, name, root=None):
    pdf = os.path.abspath(pdf)
    root = os.path.abspath(root or os.path.join(TOOLS, "..", "experiments", "18_Steel_Takeoff"))
    sd = os.path.join(root, "_" + name.lstrip("_"))
    if os.path.exists(sd):
        sys.exit(f"{sd} exists: choose another name (nothing is overwritten here)")
    if not os.path.exists(pdf):
        sys.exit(f"no such file: {pdf}")
    os.makedirs(sd)
    run = subprocess.run([sys.executable, os.path.join(TOOLS, "pdf_prep.py"), pdf, sd], capture_output=True, text=True)
    if run.returncode:
        sys.exit(f"pdf_prep failed: {run.stderr.strip().splitlines()[-1] if run.stderr.strip() else run.stdout[-300:]}")
    pages = sorted(f for f in os.listdir(os.path.join(sd, "data")) if re.fullmatch(r"p\d+\.json", f))
    plans, sheet_map, text, tags, rows = {}, [], [], 0, []
    for f in pages:
        page = json.load(open(os.path.join(sd, "data", f)))
        n = int(f[1:-5])
        sheet, title, tb_x = title_block(page)
        s = survey(page)
        text += [l["text"] for l in page["lines"]]
        tags += sum(1 for l in page["lines"] if TAG.match(l["text"].strip()))
        framing = "FRAMING" in title.upper() or any("FRAMING PLAN" in l["text"].upper() for l in page["lines"])
        is_plan = s["tied"] >= MIN_CALLOUTS and framing and s["member_w"] and "STAIR" not in title.upper()     # stairs are read as misc steel
        sheet_map.append(f"- p{n:02d} {sheet or '?'} {title or '(title not found)'}" + (" | framing plan" if is_plan else ""))
        rows.append((n, sheet, title, s, is_plan))
        if is_plan:
            plans[str(n)] = {"ft_per_pt": next(iter(s["scales"]), None), "member_w": s["member_w"] if len(s["member_w"]) > 1 else s["member_w"][0],
                             "level": level_of(title, plans), "area": "",
                             "plan_box": [0, 0, round(tb_x), round(page["size_pt"][1])],      # the sheet left of the title block: cut a legend out by hand
                             "check": f"by script: {s['tied']} of {s['callouts']} callouts sit on a long line; widths {s['widths']}; scales printed {s['scales']}"}
    blob = " ".join(text)
    metric = len(METRIC.findall(blob)) > len(re.findall(r"\bW\d{1,2}\s*[Xx]\s*\d{2,3}\b", blob))
    joists = collections.Counter(JOIST.findall(blob.upper()))
    config = {"pdf": pdf, "units": "metric" if metric else "imperial", "plans": plans,
              "note": "written by tools/new_set.py: every value under plans is a proposal until checked against the page image",
              "estimate": {"name": name.lstrip("_"), "title": name.lstrip("_"), "misc_add": 0, "levels": {p["level"]: p["level"] for p in plans.values()}, "questions": []},
              "viewer": {"id": "18_" + name.lstrip("_").upper(), "title": name.lstrip("_"), "folder": name.lstrip("_")}}
    json.dump(config, open(os.path.join(sd, "config.json"), "w"), indent=1)
    known = [f"- Units: {config['units']} designations (by count of size callouts).",
             "- Framing plans: " + (", ".join("p%02d (%s, %s ft per pt, member strokes %s pt)" % (int(p), v["level"], v["ft_per_pt"], v["member_w"])
                                              for p, v in plans.items()) or "none found by script") + ".",
             f"- Joist designations in the text: {dict(joists.most_common(6)) if joists else 'none'}"
             + (" (run the joist schedule reader)." if joists else " (the joist schedule reader is not needed unless a sheet shows joists as pictures only)."),
             f"- End force tags (V / P / H / M with a number): {tags} found" + ("." if tags else ": no end_tags section is needed.")]
    open(os.path.join(sd, "BRIEF.md"), "w").write(BRIEF.format(name=name.lstrip("_"), pdf=pdf, pages=len(pages), folder=sd, skills=os.path.abspath(os.path.join(TOOLS, "..", "skills")),
                                                               sheet_map="\n".join(sheet_map), known="\n".join(known)))
    print(f"{sd}: {len(pages)} pages, {config['units']}, {len(plans)} framing plans proposed, joist designations {sum(joists.values())}, end tags {tags}")
    for n, sheet, title, s, is_plan in rows:
        if s["callouts"] >= MIN_CALLOUTS or is_plan:
            print(f"  p{n:02d} {sheet or '?':8} {title[:44]:44} callouts {s['callouts']:4d} on a line {s['tied']:4d} widths {s['widths']} scales {s['scales']}" + ("  <- plan" if is_plan else ""))
    print(NEXT.format(set=sd, joists="" if joists else '   (only: all but "joists")'))
    return sd


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(*sys.argv[1:4])
