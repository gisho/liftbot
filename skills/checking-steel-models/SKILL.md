---
name: checking-steel-models
description: Use when verifying a steel frame model against its drawing set, before declaring a model version done, after merging a new reading into the model, or when a check's count changes between versions.
---

# Checking steel models

## Overview

Each check asks one question in a different way from how the model was built, and prefers a witness the build did not use: a second drawing view, the drawn strokes, a count a reader supplied. A check that passes says only what its predicate tests. A check that was changed to pass must say so in the handoff.

## The standing checks

| Check | Question | Passes when |
|---|---|---|
| Support graph | Is every member reached from the column bases through connections, and is every beam and joist end supported? | 0 members listed |
| Column starts | Does each column stack start on a base, on a member that runs under it, or on neither, and do the anchor rod and foundation plate counts equal the stacks on a base? | Counts by start (`data/supports.json`); stacks on neither listed as unreached and explained |
| Load path | Is every column, beam, brace and joist held all the way down to a base, each end on something that is itself held (`tools/load_path.py`, last)? | No first cause without a reason; every accepted class (cantilever marks, bearing on walls, bearing on misc steel) answered for. It proves a complete gravity path in the model, not that the structure is adequate |
| Both ends on one support | Was a back-span or an overhang cut off? | 0, leaving out pieces that sit on one host by design |
| Joint gaps | Does each connected end touch its support in plan and in level? | Residuals listed by joint class and each class explained |
| Piece clash | Do two assumed pieces at one joint overlap (a splice and a gusset on one column)? | 0 overlaps |
| Work points against elevations | Does each brace work point lie on a beam line the elevations draw? | Every measured end matched within tolerance |
| Stroke coverage | Does every drawn stroke of the sheet's member width have a member on it? (`tools/callout_sweep.py`) | 0 uncovered strokes per sheet; a sheet note saying most strokes are on no member means member_w is wrong there (or the level is not modelled), not a list to work through |
| Callout sweep | Does every size designation printed on a plan (anywhere in a text line) have a member of that size within reach? | Only notes and legends left, each named |
| End tags on plan beams | Does every plan beam carry a force tag at one end at least? (`tools/callout_sweep.py`) | Each untagged beam named; a sheet where no beam is tagged is a question for the end-tag reader, not a list |
| Tops against slopes | Does each column and elevation-only top under a sloped plane stop on it? (`tools/elevations.py`; frame braces end at work points, so they are not listed) | `check/elevations.json` tops_off_plane: each row explained or a question; no plane without a note |
| Levels against elevations | Does each level rule agree with the elevations (scaled beam centreline + d/2 against the T/steel rule)? | Within scale tolerance, or a question |
| Workbook totals | Does the recalculated workbook show 0 formula errors, and does every Summary row equal totals computed straight from the model? | 0 errors, 0 mismatches, and 0 sized members without a weight (counted with a parser other than the estimate's) |
| One connection per end | Does every supported beam end have exactly one connection, or a recorded reason (non-scheduled shape, guard rail, unsized)? | 0 ends with two; reasons listed |
| Brace ends in gussets | Is every frame brace end in exactly one gusset joint? | 0 loose, 0 twice |
| Brace trims | Is any brace drawn cut back to the display trim limit, and is any gusset several times the typical weight? | 0 at the limit (`tools/conn_check.py`); the heaviest gussets explained |
| Gate | Has every check count and flag group a written reason at its present count (`tools/gate.py`)? | No reopened group; open groups listed in the report with what was and was not looked at |
| Replay | After a tool change, do the set's files still come out of its script steps (`tools/regress.py`)? | Every replayed file identical, or the stale step re-run and the difference reported |
| Connection pass gate | Did placing connections change the member or support files? | Byte-identical |
| Tag assignment | Do sampled ends carry the tag printed beside them? (`tools/tag_check.py` renders a dozen) | Each mismatch named; force-driven counts called unchecked until done |
| Piece overlaps | Do plates of different parents overlap (two plates at one brace node, a stiffener where a beam frames in)? | Counted by kind pair (`tools/conn_check.py`); each remaining class explained |
| Small parts in their parents | Is every bolt inside its plate, every weld on a plate edge? | Checked numerically: a depth-sorted render can hide a bolt behind its plate |
| Labels claimed once | Is each mark label on an elevation claimed by exactly one member, and does each member lie on a stroke? | Every label once, 0 members off strokes |
| Merge gate | Did every region come back and answer every id exactly once? | All regions of the sheet |
| Additive layer gate | Did adding a layer change the frame? | Frame outputs byte-identical with and without it |
| Misc overlap | Does a misc piece lie on a frame member in plan (size and height ignored), or does a misc flag ask for a deduction? | Each height-near-zero or same-shape hit and each flag settled, or listed with its weight (`taking-off-misc-steel`) |
| Reader checksum | Do piece counts per floor equal what the readers counted? | Equal on every floor |
| Ownership drops | Does every member dropped as outside its view's region have a kept twin (same size, same line, same height, whatever the level label)? | 0 without a twin |
| Near-duplicates across sheets | Are there same-size parallel members from different sheets 0.5 to 3 ft apart? | Each class explained (an expansion joint's double line is one) |
| Counts across like floors | Do typical floors agree on pieces per size, braces and joists? | Differences named (a heavier frame on one floor is in the elevations) |
| Joist count | Do joists per bay agree with the printed equal-spacing strings, and joists per sheet with the joist labels where each joist is labelled? | Equal, or the difference explained (openings; labels in a strip the next sheet owns) |
| Joist ends | Does every placed joist and girder end sit on a model member or a joist girder at its height (`off_support` in `data/joists.json`, after Assemble and Elevations)? | A few percent at most, each group explained (a bearing wall, an edge the model does not hold) |
| Self-check asserts | Does each geometry helper give known answers on small cases? | Module runs clean |

## Rules

- **Use an independent witness.** The frame elevations confirm levels the plans only tag. Drawn strokes confirm members the callouts miss. A check that re-reads the model's own input cannot fail.
- **A zero needs its own debugging pass.** Break the model on purpose (restore the earlier pieces, drop a member) and confirm the check finds it. A clash check that reports 0 on the new model and finds the known clashes on the old one has earned its zero.
- **A check exits non-zero on failure**, so a chained run stops.
- **Redefining a check is a change to report.** If the old predicate was wrong (it compared against lines the drawings draw eccentric), write what it tested before, what it tests now, and where the dropped comparison went (a question for the engineer).
- **Explain every changed count.** Between versions, account for elements, weight and each residual class by class. "One more than before" is finished only when the one is named.
- **Compare the same line across floors.** Tips per level, pieces of each class per level and length of each class per level are quick tables that expose a floor treated differently.
- **Estimating flags are not design.** Utilisation over 1.0 from unverified formulas is a list for the engineer, with the basis stated beside the numbers.
- **Check the deliverable, not only the data it is made from.** Every check here read the model files; none opened the IFC. Read the file back with a second reader and compare names and bounding boxes with the data, and put its counts (no body by reason, stand-ins, pieces the estimate counts and the file does not draw) in the gate.
- **A check that did not run is a finding.** A step that crashes writes nothing, so its old output stands in and the replay compares as identical; a step that refuses deletes its files, and the groups built from them vanish with their counts. Fail the replay on a Python error or a deleted file, open a gate group for a file that should exist, and reopen an explanation whose group no check reports any more.
- **Look once.** Draw the new layer over the frame in plan and in elevation. A script confirms grid marks and bounding boxes; only a picture shows a facade mirrored or a storey shifted.

## Failure signature table

| Symptom | Likely cause |
|---|---|
| A member unreached from the bases after elevations changed | A support search with a level window narrower than the new offsets |
| Pieces vanish when a slope is applied | A host search that reads one end of a sloping member |
| Joists report free ends after a slope | The slope was applied to beams and not to the joists on them |
| A beam with both ends on the same girder | First-found support at a doubled or skewed girder |
| Element count drops with no member removed | Connection pieces replaced by another joint type; name the joints |
| A check newly passes after an edit to the check | Predicate redefined; report it |
| Stroke coverage fails only at short host stubs | Strokes drawn past the host's end; widen the extent, do not drop the stroke |
| Most member-width strokes on a sheet lie on no member | member_w is a hatch or hairline width on that sheet; take the width the modelled members are drawn in (check a crop) and re-run the ledger and read check |
| A member drawn skewed on a plan has no ledger row, or the uncovered strokes on a sheet are all skewed | The ledger offers readers only horizontal and vertical strokes; the brief must ask readers to list skewed and curved members as added members with both ends |
| A hanger counted as grounded, or reported unreached with its beam right above it | The support graph takes a plumb hanger as a column standing on its foot (a root when the foot is low); see the hanger flag |
| Elevation-only steel missing from the model although the region lacks it | The row was skipped as already in the model; its not-counted reason gives the overlap in ft of the row's length |
| A sloped-roof beam end lands on the post above its column, or a frame brace or roof post reports free after a slope | The support search compared a nominal end with steel drawn at true z; compare at the plane z |
| A reader gate passes with fewer labels than members | Unlabelled pieces; list them as questions |
| A strip of members missing along a sheet edge | The ledger extent clipped it; stroke coverage and the callout sweep both catch it |
| Ramp members unreached although drawn on their girders | Support search compared heights across a slope; compare level labels |
| A member rests on a beam a few inches above or below instead of its own posts | Its printed T.O.S. is only in a reader note; the answer needs `tos` |
| Column pieces vanish after tops were moved to a roof plane | Roof posts trimmed to the plane they stand on; trim full-height columns only |
| Uncovered member-weight strokes along the building edge with no reader ruling | Wall outline the ledger tied a callout to; the reader moved the row to the beam |
| The stroke check calls a sheet's member width a hatch width | The check included a light width shared with joists; check the heavy widths |
| Joists on one area about double the count next to it | Each joist drawn as two overlapping strokes, counted per stroke |
| More joists than joist labels on sheets either side of a match line | Joists drawn on both sheets counted on both |
| A row of joist ends on no member a few feet either side of a sheet edge, the two pieces overlapping | One joist crossing the match line, drawn on both sheets and counted twice with two wrong lengths |
| A ring of framing where each member is on another and none reaches a column | A corner where beam ends meet with nothing under it, a cantilever the reading did not mark, or framing whose posts or walls are not in the model: open one joint on the drawing before calling it |
| Every member reached from the bases, yet a knocked-out column changes nothing in the check | The check walks adjacency: two beams on each other reach each other. Work up from the bases instead, and accept an overhang only on the reader's mark |
| Many beam ends recorded on the beam beside them at a column line | The column tops out under the beam, more than the tolerance below top of steel: the end sits on the column |
| A whole roof or platform whose members only hold each other in the load path review, with no column under it in the model | Its posts are marked on the plans (post above / below) and are not in the column schedule, so no reader listed them |
| Pairs of joists end to end in one bay (21 ft and 33 ft in a 55 ft bay), the ends where they meet on no member | One joist whose line is broken by a symbol or a crossing line: counted twice |
| Rows of short joists with both ends on no member, at right angles to the joists round them | The outline of an opening or pop-up, or a framing line inside it, read as joists |
| Fewer joists on a wall line than the misc takeoff's seat angles there | Joists on column grid lines dropped by the ledger-row filter |
| A brace in the viewer stops near mid-length although its ends are on members in the model file | The viewer draws the trimmed copy: the gusset rule found nothing for the brace to clear (a column joint above the base taken as a base), so the trim ran to its limit; the gusset there is oversized too |
| Joists in the viewer end in the open along whole grid lines, yet `off_support` is near zero | The supports are joist girders in the frame with no rolled section to draw; the viewer and IFC draw them as two chords from the model |
| Most joist ends stop a few feet short of their girders, or run a few feet past them | The end pieces of the drawn line were not followed to the support, or the next bay's pieces were added; the drawn length is wrong by the same amount |
| Girder ends sit several feet from their columns | The girder is drawn twice on one line and the shorter line was taken |

## Closing honestly

State what was verified by script, what was looked at, and what was neither. Separate gaps that are closed from gaps closed only as a flagged value with a question. List the classes of steel that were not counted at all.

## Provenance

Distilled from a pilot takeoff of a multi-storey braced steel frame in which the support, clash, work-point, stroke-coverage and label checks were written alongside the model and re-run after every merge. The pilot's drawings and data are private and are not part of this repository. See also `reading-steel-drawing-sets` and `building-steel-frame-models`.
