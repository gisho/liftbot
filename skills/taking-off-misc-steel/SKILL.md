---
name: taking-off-misc-steel
description: Use when taking off miscellaneous steel (stairs, rails, grating, girts and wind posts, lintels, bent plates, edge angles, ladders, deck, embeds, canopies, knee braces) from a steel drawing set into the estimate and 3D model after the frame is built, or when misc weight, a double count or the misc allowance is in question.
---

# Taking off miscellaneous steel

## Overview

Misc steel is an additive layer over a finished frame. Readers write one fixed schema (`misc/<label>.json`). `tools/misc_steel.py` builds it with no per-set code, never writes a frame file, and puts every reader row in exactly one bin: members, quantities, RFI, already in the model, or duplicate. The estimate counts misc explicitly. The share-of-frame misc allowance is a 0/1 toggle, off by default, because explicit misc plus an allowance counts misc twice.

## Steps

1. **Frame first**: assemble, supports, elevations, end tags, connections. Misc reads `data/model_members.json` to find pieces the frame already holds.
2. **Pre-list**: `tools/misc_prelist.py <set>` lists every misc callout, note and hatch into `misc/prelist.json` and `misc/groups.json`. Freeze it once.
3. **Stairs before the other readers**: the `steel-stairs-read` workflow runs one reader per stair (args `stairs: [{label, sheets, where, note}]`). The misc readers then claim the stair ids instead of listing them again. Run after them, it lists every stair twice.
4. **Misc readers**: the `steel-misc-readers` workflow takes the contents of `groups.json` in args, because a workflow cannot read files. It runs one reader per group, a gate (every pre-list id claimed once) and a notes sweep for categories no reader listed.
5. **Leftovers**: the frame readers set aside point posts and quantity notes (`data/not_counted.json`). After the misc readers, a leftovers reader settles every such row: covered by a misc item, in the frame, or a new item. On one set 472 of 560 rows were already covered.
6. **Build**: `tools/misc_steel.py <set>` exits 1 with the problem list until the gate passes.
7. **Check for double counts** (below), then run the estimate (Misc sheet), the viewer (misc layer) and the IFC (misc members, railings, stair and grating pieces).

## Categories

| Category | Priced as | The reader gives | Watch for |
|---|---|---|---|
| Stair members (stringer, landing beam, post, hanger) | weight | ends at work points, size | posts are often frame columns already: in the model, not added |
| Tread | each, one item per flight | a line from the lower walking surface to the upper landing's, dims treads, going_in, rise_in, w_in | risers = treads + 1; count not printed: inferred at a 7 in maximum riser from the height and flagged; no height, or a flight one riser high: RFI |
| Landing | each | a line at its T/steel, w_in | a grating hatch often covers it too |
| Delegated flight | each, critical flag | count of flights, shape none | no sizes in the set: never invent them; a delegated member with a printed size is still weighed |
| Rail | LF | polyline along the nosing, part, height, post and picket dims | see `building-steel-frame-models` |
| Grating | SF x lb/SF from the bars | the hatch id (or an outline), the printed bar | unprinted bars are a named assumed value; compare with the printed design dead load |
| Girts, wind posts, jambs, headers | weight | the elevation map: grid marks, datums, scale, facade, inside grid, offset | a size printed once per elevation as typical is carried with an RFI; a piece seen end-on belongs to the next elevation |
| Bent plate | girth x thickness x run | girth from the printed legs, run from where it is called | a typical detail with no length is a profile only: the called runs carry the weight |
| Lintel, edge angle | weight | size, run | one angle can be called twice: as the continuous deck-edge note on a plan and as the opening-head label on an elevation |
| Ladder | by height | a line bottom to top, or height_in | none in the set: a not_present row saying where each reader looked |
| Deck | SF, not counted | outline or dims | never weighed |
| Plate outline | plate weight when PL or t_in is given | outline, thickness | anything else is SF, not counted |
| Knee brace, kicker | weight at true length | Z at each end, or dz_ft per point | a steep leaning piece is a brace, not a beam |

## Double counts: where they hide

- **Frame against misc.** "In the model" needs the same size and a line within 1 ft in plan and in height. It misses a frame copy at the wrong height, which happens when a member's printed T.O.S. reaches only a reader's note. Fix the frame (the region readers' `tos` field), never the tolerance. Stacked girts share a plan line and a size at other heights, so a looser height test drops real girts.
- **Two misc readers.** The duplicate test catches the same category, size and line. The same steel read under two categories (an opening-head lintel and a continuous edge angle) gets past it. Settle it from the sections with independent readers, and send the question to the engineer if the set does not decide it.
- **A misc copy of a frame member drawn a foot or two off it.** A reader placed flat channels at the beam line while the frame held them on their own drawn line 1.3 to 2 ft away, so "in the model" missed all of them. Put the misc piece on the frame member's line; do not widen the tolerance.
- **Count rows.** A count by typical detail (door headers per level) has no line for the builder to compare. Match the frame's pieces of that size by position and reduce the count.
- **Grating over stair landings.** Landings are priced each with no weight, so the tonnage has the grating once. It is a pricing overlap, not a weight double count: say so in the report and do not deduct it from the weight.
- **The overlap report.** List every misc line that lies on a frame member in plan, ignoring size and height, grouped by category, size, frame size and height difference. Wall steel over an edge beam at another height is expected. A height difference near zero, or a frame member of the same shape family, needs a reason. Then search the misc flags for "count once", "double count", "deduct", "do not price" and "already", and settle each.

## Reader output the builder tolerates

- A source written as a dict or list is flattened when the files load, and the workbook writes such cells as JSON. Readers should still write a string.
- Decimal sizes (HSS5.5X5.5X3/8, L3.5X3.5X.25) map to the AISC spelling (`build3d.norm`).
- Bar-size angles (L1X1X1/4) are not in the AISC table. They are an RFI, not a weight from memory.
- A not_present row for a category that has rows is dropped and printed.

## The estimate

- Misc taken off goes into the counted total, by guide tab. Note Only rows are listed but not counted. Stair parts and bolts are counted each, and ladders by height (each when no height is given), all with no weight.
- `misc_add_on` is 0 by default. The report states which way it is set and the total both ways.
- The Questions sheet carries the misc RFIs, the reader questions, the values not given and every assumed value (from `data/misc_questions.json`). A question the adjudicating readers raise goes in as a reader file with questions only (`misc/<label>.json`, no claims or items), so it reaches the workbook with the rest.
- Lead the report with the largest weight that rests on an assumed value (grating bars are typical), and with every open double count and its size in tons. A quantity built from a spacing rule over an assumed extent (wall girts where the set has no wall elevations, an edge plate on a scaled girth) is such a value, however carefully it was measured.

## Checks before the numbers leave

| Check | Passes when |
|---|---|
| Pre-list gate | every id claimed exactly once |
| Bins | items = bins + duplicates + not built |
| Overlap report and flag search | every suspect settled or listed with its weight |
| Assumed values | each one named, listed with its users, and the heavy ones in the report |
| Grating | lb/SF compared with the printed design dead load |
| Absent categories | not_present from more than one reader, with where each looked |

## Failure signatures

| Symptom | Likely cause |
|---|---|
| Hundreds of girts of one size | a size printed once per elevation as typical |
| A reader flags a double count but in_model misses it | the frame copy sits at another height: the printed T.O.S. never reached the frame |
| Frame members resting on a beam a few inches away instead of their own posts | a printed T.O.S. in a reader note only |
| Grating far from the design dead load | assumed bars |
| Treads one per flight more or fewer than the stair has | the tread line drawn nosing to nosing instead of walking surface to walking surface |
| A delegated stair with stringer sizes and no stringer weight | an older build priced every delegated stair row each |

## Provenance

Distilled from misc takeoffs on five drawing sets. The sets and their data are private and are not part of this repository. See also `reading-steel-drawing-sets`, `building-steel-frame-models` and `checking-steel-models`.
