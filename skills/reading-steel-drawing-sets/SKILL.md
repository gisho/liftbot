---
name: reading-steel-drawing-sets
description: Use when extracting members, sizes, forces or levels from a structural steel drawing set (vector PDF plans, elevations, schedules and details), when splitting that reading between scripts and reader agents, or when a new reading has to be merged into an existing model.
---

# Reading steel drawing sets

## Overview

A drawing set is read twice. Scripts read everything the vector and text layers settle, and they make the list. Reader agents look at crops and answer that list row by row. A reading is finished when every row has exactly one answer, every drawn stroke of a member class is claimed, and everything the set does not give is written down as a question. Nothing the set does not give is filled in.

## Deterministic extraction first

- **Prepare each sheet once**: tiles for the readers, text with positions, and vector segments with their stroke width. Stroke width is a class (main members, light members and accessories, underlay), and the widths in use change between sheet types, so measure them per sheet before filtering on them.
- **Build a ledger: one row per callout tied to one drawn line, with an id.** Drawn lines with no callout get their own ids. Freeze the ledger before any reader sees it. The ids are row numbers, so re-running the extraction after readers have answered orphans every answer.
- **Set the ledger's plan extent to the drawing area before freezing.** An extent estimated from where member strokes cluster cuts off a thinly drawn strip at the sheet edge, and its callouts reach neither a ledger row nor a reader region. Compare the ledger against one run over the whole sheet: every extra row is a callout the readers will never see.
- **Read rotated and tagged text as whole lines from the PDF library, not from a plain text dump.** A plain dump clips rotated digits (a force tag loses its first digit) and splits a rotated callout into fragments, so members on a skewed grid line never reach the ledger.
- **A tag belongs to a member only by a stated geometric rule**: parallel to it, within a set distance of its line, nearer one end than the other. Write the rule in the script, count the unclaimed tags per sheet, and look at them.
- **Read force tags as text spans, and require the drawn box where tags are boxed numbers.** A tag can share a text line with a callout ("100 W410x39 (11)"); a bare number is a tag only inside its box, since stud counts and dimensions are numbers too.
- **Typical notes outrank tag counts.** "Typical along this line" means more pieces than tags. Count the drawn strokes, and report tags and strokes side by side when they differ.
- **One transform from sheet points to model coordinates per plan**, checked against every dimension string on the grid before anything is built on it.
- **Fix the frame and the output schema in the skeleton prompts, not after.** State the axes (X along the numbered grids, Y along the lettered grids, origin, units), one transform form for every sheet and view (affine: X = a·x + b·y + c, Y = d·x + e·y + f), and that every reader returns positions in that frame. Readers left to choose will differ (one swapped X and Y), and each difference costs per-set assembly code. Assert one known column against the grid table before assembling.
- **On a rotated page, crops and drawing use different coordinates.** A pixmap clip takes displayed-page points; drawing on the page (marks, overlays) takes unrotated points, so multiply by the derotation matrix only when drawing. Put the right form in the brief, since readers copy it.
- **Read column orientation from the plan symbol, by script.** The I drawn at each column gives the web direction (two flange strokes about bf long at +/- d/2; the web between them). Find the stroke width the symbol uses on each set before reading it: on one set it was the member weight, and the thin strokes around it were an encasement outline. A reader's value that is nearly all one direction may still be right; check it against the symbols before calling it a default.
- **Normalise designations before parsing**: spaces, lower-case x, and symbols such as a diameter sign (HSS324ØX13). Then assert that every sized member resolves to a weight.

## Reader agents

- **Give a reader one small region, its ledger rows and the marked tile, and ask for a verdict per id**: keep, fix (with the corrected value) or remove, plus the members it sees that have no id.
- **Validate the output against a schema and put the gate in a script.** A region counts only when every id is answered exactly once. A sheet switches to its own reading only when all of its regions pass.
- **Every value carries its source**: sheet, tile, and whether it is printed, scaled off the linework, or inferred. Scaled and inferred values keep that flag all the way into the model.
- **Readers return what is not given as questions**, with the place they looked. These seed the RFI log.
- **Do not copy one floor's verdicts onto floors that look the same.** In the pilot, floors that inherited the first floor's reading were missing almost all of one light member class. The strokes were drawn on every floor; no callout pointed at them, so no copied verdict ever asked.
- **Compare verdicts across floors once all are read.** The same plan line read as a cantilever tip on one floor and as a drafting overrun on another is a finding. Settle it with one geometric rule for all floors and send the underlying question to the engineer.
- **A second reader of the same sheet is worth its cost only where no script can check the first.** For elevation sheets a script gate (every mark label claimed by exactly one member, every member lying on a drawn stroke) replaced the duplicate reader.
- **Readers of a private drawing set get no web access.** Search queries leak project details.
- **Grey or screened framing is not automatically existing.** Plans can draw new steel from another package or phase in halftone with no sizes. Before removing it as existing, check the sections and 3D views: if they colour it as new, keep the geometry as screened members with an assumed size and a flag, and ask about scope. One set had 872 such lines removed by readers while its sections showed them red.
- **Bracing markers and stacked members are not corrections.** Readers add plan bracing markers (VXB and the like) and members stacked on one plan line at another height (HI over LO). A marker is not a member, since the braces come from the elevations. A stacked member is a second member. Neither replaces the ledger row on that line.

## Elevations and details

- **Map each elevation view through its own grid marks and level datums.** Assert that every grid mark lands on that grid in plan and that the datums are a constant scale apart. Views are drawn from outside the building, so some run right to left, and a skewed facade is stationed along the skew.
- **Plans and elevations are independent witnesses.** Where both draw the same thing (the level of a beam, a brace work point, the slope of a roof), compare them. Agreement confirms a rule; disagreement is a question, and the model records which one it followed.
- **Read the detail, not only its number.** A reference bubble on a plan can point at the wrong detail. When the cited detail shows a different condition from the one at the bubble, report both.
- **What a detail leaves open stays open**: "varies, see architectural", "to suit", a length with no dimension. Model it only as a named, flagged estimate.

## Sorting what the readers return

| Row | Where it goes |
|---|---|
| One piece, both ends given, level known | Placed in 3D |
| Stands for several pieces, is a point item, or its pieces are not drawn | Quantity table only: count, size, source |
| Size or level not given | RFI list |
| A piece of that size already lies on that line in the model | Listed as already present, not added again |

- **A reader's "missing from the model" list goes stale.** It was computed against the model the reader was given. Re-difference every such row against the current model before using it.
- **Two readers will list the same piece.** Remove duplicates by size and line before counting.
- **No silent drops.** A size that does not resolve in the shape table is an error for a placed piece, not a skipped mesh.

## Failure signature table

| Symptom | Likely cause |
|---|---|
| One member class far lighter on the upper floors than on the first | Verdicts copied between floors; the class is drawn as light strokes without callouts |
| Tag values look truncated | Rotated text clipped by a plain text dump |
| Edge members on a skewed grid line missing on every floor | Rotated callouts fragmented in the text layer, so no ledger row |
| A strip of members along a sheet edge missing on both sheets that draw it | Ledger extent taken from the stroke cluster clipped the strip; no ledger row, no reader region |
| A ledger member vanishes where a reader added an unsized item on its line | A bracing marker or stacked member treated as a correction of the row |
| A whole member class weighs nothing | A designation with a symbol or odd spacing did not parse, and the check shared the estimate's parser |
| Reader answers no longer match the rows | Ledger re-run after it was frozen |
| Two members on one line | A callout tied to the wrong line; the reader added the right member and the ledger row was kept |
| A reader's delta lists things the model has | Delta computed against an older model |
| Same line treated differently from floor to floor | Per-floor verdicts never compared |
| Tips or ends half a foot too long | Extraction padded an unsupported end and the pad was never removed |

## Cost

- **Agent reading is the cost.** One skeleton reader per concern ran at roughly 0.3-0.5M tokens. Region readers ran at about 80k tokens per region of about 40 ledger rows. Anything a script can settle (tag ties, plan extent, unlabeled strokes, sheet transforms from drawn grid lines) should be settled before a reader sees the region, and the reader asked only the rest.
- **Reuse the saved workflow scripts** (`.claude/workflows/steel-skeleton-read.js`, `steel-region-readers.js`) and a brief with the set's sheet map; pass the set folder as an argument. Rewritten prompts drift in schema, and schema drift costs assembly code.

## Provenance

Distilled from a pilot takeoff of a multi-storey braced steel frame read from a vector PDF bid set: one deterministic extraction pass, region readers for every framing plan, and separate readers for elevations, edge steel, embedded steel and a completeness sweep. The pilot's drawings and data are private and are not part of this repository. See also `building-steel-frame-models` and `checking-steel-models`.
