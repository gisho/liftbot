---
name: reading-steel-drawing-sets
description: Use when extracting members, sizes, forces or levels from a structural steel drawing set (vector PDF plans, elevations, schedules and details), when splitting that reading between scripts and reader agents, or when a new reading has to be merged into an existing model.
---

# Reading steel drawing sets

## Overview

A drawing set is read twice. Scripts read everything the vector and text layers settle, and they make the list. Reader agents look at crops and answer that list row by row. A reading is finished when every row has exactly one answer, every drawn stroke of a member class is claimed, and everything the set does not give is written down as a question. Nothing the set does not give is filled in.

## Deterministic extraction first

- **Start a set with the starter, then check every proposal it makes.** `tools/new_set.py <pdf> <name>` makes the folder, runs the page prep and writes a first config and brief from the sheets themselves: the sheet map from the title blocks, the scale printed on each plan, the stroke widths the size callouts sit on (the heaviest line beside each callout, because a leader lies nearer than the member), and whether the set names joists or force tags at all. It replaces copying an earlier set's folder. It proposes and does not decide: on the sets read so far its widths and scale match the hand-set values on about half of the plan sheets, it cannot see a light member weight that carries no callouts, and a legend left inside the drawing area gives rows that are not members. Open each plan's page image against its config entry before the ledger runs.

- **Prepare each sheet once**: tiles for the readers, text with positions, and vector segments with their stroke width. Stroke width is a class (main members, light members and accessories, underlay), and the widths in use change between sheet types, so measure them per sheet before filtering on them.
- **Build a ledger: one row per callout tied to one drawn line, with an id.** Drawn lines with no callout get their own ids. Freeze the ledger before any reader sees it. The ids are row numbers, so re-running the extraction after readers have answered orphans every answer.
- **Set the ledger's plan extent to the drawing area before freezing.** An extent estimated from where member strokes cluster cuts off a thinly drawn strip at the sheet edge, and its callouts reach neither a ledger row nor a reader region. Compare the ledger against one run over the whole sheet: every extra row is a callout the readers will never see.
- **Column sizes printed beside the columns are not ledger rows.** One set printed every column's size at 45 degrees beside it, about a hundred per sheet. Send them to their own file (`angled_column_labels`) as a check on the column schedule. Labels printed at a shallow angle or upright still reach the ledger: tell readers that a size with no stud count beside a column symbol is a label.
- **A light stroke width that secondary beams share with joists and dimension lines takes callouts but is not listed.** Tie callouts on it, and list unlabeled lines only in the heavy widths (`unlabeled_w`), so every floor gets the same list.
- **A wall outline drawn in the member weight beside a row of labelled beams takes their callouts.** One long line that is the nearest for several callouts gives each of them up to its own shorter segment. An outline drawn in panel-length pieces still takes one callout each: readers move those rows to the beam, and the outline then shows as uncovered strokes with no reader ruling.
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
- **State the datum of every per-member height in the brief before the first reader runs.** Region readers measured low roof and bump-out roof heights from the main level's top of steel, while the levels reader gave those views levels of their own; the two together would have set that steel 6 ft low. One datum per view, written down, and the level table made to match it.
- **A reader's answers exist only in its final return.** Stopping a batch loses every reader still working. Launch by level, save and gate each batch, and keep each reader to one region where regions are large.
- **Settle the readers' rules on a pilot and write them into the brief** (ends to support centrelines, what is a column label, wall outline, braces drawn as stubs, where an unsized piece takes its size from) before the bulk: every floor then gets the same treatment.
- **Grey framing is not automatically existing.** One set drew new platform framing in grey at the member stroke width with its sizes printed, and on other sheets an existing building in grey under a printed note naming it. Decide each grey line by what is printed at it (a size callout, an existing-building note, the legend's text style for existing work), not by its tone, and say which decided.
- **Bracing markers and stacked members are not corrections.** Readers add plan bracing markers (VXB and the like) and members stacked on one plan line at another height (HI over LO). A marker is not a member, since the braces come from the elevations. A stacked member is a second member. Neither replaces the ledger row on that line.

## Joists

Joists and joist girders are counted by designation and drawn length, not weighed: the joist supplier prices them. `tools/joists.py` counts them from two sources and writes each joist once.

- **Drawn lines, by config.** Where joists have their own look (a thin width, tick marks at the panel points), a line spec per sheet group counts them by script: page, view, stroke width, ticks or not, direction. A sheet that draws some joists without ticks (a low roof beside a floor) needs its own spec.
- **Reader rows.** Where joists share a member stroke width, they are ledger or unlabeled rows: the region reader removes each one and names its designation in the reason ("joist 24K5 bay 4-5"). A removed row that says joist with no designation is not counted, so put that rule in the brief.
- **Count joists, not strokes.** A joist is often two strokes on one line (a full line and a shorter one, or a line with two end pieces), and a joist that crosses a match line is drawn on both sheets. Counting rows gave about twice the low-roof joists on one set and 72 joists twice on another. Merge strokes that overlap on a line, and give each joist to the sheet that owns its midpoint.
- **Labels.** A label printed on a joist is that joist's. A label with a typical note ("typ this bay") stands for its bay. Where a mark stands for a zone with no typical note printed (roof marks on one set), the tool takes the nearest label in the bay and flags it as assumed: say so in the report. A trailing letter on a mark proves nothing: one set labelled single joists with an unlettered mark and whole corner bays with a lettered one. The count and length do not depend on the label.
- **Lines that look like joists.** A grid-line dash that crosses two tick marks reads as a short joist, and a wall, joint or zone line with ticks as a very long one. Set the minimum length above the longest dash (the first dash of a grid line can be longer than the rest) and keep the maximum; comparing joists per level across like floors found about 30 false joists per level this way.
- **Where a drawn joist ends.** A joist line is often a main piece plus short end pieces that carry it to the support, and the next bay's joist starts on the same line. The tool runs each end through its end pieces as far as the middle of the gap to the next joist on that line (the support they share); an end with no next joist runs no further than the other end did, so a stub of the next bay clipped at a match line is not added. Taking only the first touching piece left floor joists 8 ft short on one set, and taking every touching piece made roof joists 7 ft long: check the commonest lengths against the bay sizes.
- **Joist girders** are one per label, tied to the line the label sits on, counted once where two sheets label the same girder. Where a girder is drawn twice on one line (a full line and a shorter one inside end pieces) the longer is its length. Where they are ledger rows they are already in the model: do not count them again.
- **A joist that crosses a match line** is drawn on both sheets, each up to its own edge, and each sheet owns the middle of its own piece, so sheet ownership keeps both. Two joists on one line meet at a support and do not overlap: pieces of one level on one line, read on different sheets, that overlap by more than 2 ft are one joist with the whole length (the tool merges them, id `a+b`). Unmerged they show as a row of joist ends on no member either side of the sheet edge.
- **A joist line broken mid-span is one joist.** A symbol on the joist (a filled dot on the joists at column lines of one set) or a line crossing it cuts the stroke in two, and each piece reads as a joist with a loose end where they meet. Two pieces on one line a few feet apart are one joist when the joist beside them runs on through that gap, since no support is there; a line longer than a joist beside them proves nothing. This took 48 false joists off one roof and halved its loose ends.
- **Joists do not cross joists.** The outline of a roof pop-up or opening, a framing line inside it and a zone or bracing line across an edge bay are drawn in the joist width and pick up tick-like strokes. A line that two or more joists at least as long cross is not a joist; after those are gone, neither is a line that still crosses two or more.
- **A joist on a column grid line shares its line with the girders drawn further along it.** A filter that drops joist lines lying on a ledger row must test that the row covers the joist, not only that it is on the same line: the position-only test dropped the joist at each column line of one low roof.
- **Witnesses for the joist count.** Sort each bay's joists across the bay and look at the spacings: a gap of twice the usual one with no frame member on the line is a missed joist, or a joist in two pieces that the bay grouping split. Where joists bear on a wall, the misc takeoff counts their seat angles from the same drawing: the two counts must agree (80 against 77 found the grid-line joists).
- **The schedule reader** (`skel/joists.json`) gives what each mark means: type, depth, seat, bridging, and who supplies what at the joist ends. A weight is taken only when the set prints it.

## Elevations and details

- **Map each elevation view through its own grid marks and level datums.** Assert that every grid mark lands on that grid in plan and that the datums are a constant scale apart. Views are drawn from outside the building, so some run right to left, and a skewed facade is stationed along the skew.
- **Wall girts printed as a spacing note are counted from the drawn rows, bay by bay.** An elevation that prints one size and "at N ft max" for a whole wall still draws each row between its posts: count those, and record each girt with its view. A heavy line at a framing level is that level's beam seen on edge, not a girt: confirm it by finding the beam on that wall line in the model. Where the drawn rows break the printed spacing, or a bay has none, list it as a question; do not fill rows in. Open every view as a picture before the number goes out (a segment list does not show an opening or a second wall behind), and search every sheet's text for the same note first: the building elevations can carry the same girts on other walls, and a guess of rows times perimeter was more than twice the counted weight.
- **Check an elevation reading by drawing it back on the sheet.** Project the members you added through the view's own grid marks and datums and draw them a few points beside the sheet's lines: every heavy line should have its member and no member should lack a line. It costs one picture and catches a missed row or a wrong bay. It does not catch a wrong datum, because it projects back through the datum the reading used: put members already in the model in the same picture for that.
- **A view square to the grids foreshortens a skewed face.** Take the position along the face from the view's grid marks, the other coordinate from the edge line on plan, and lengths from the model, not from the view. Where no plan draws a post the elevation shows, place it on the edge line, flag the position as inferred and ask; a post line broken at a floor is one piece per lift (check what the connection plan places between lifts and on their tops), and a lift that ends on steel the model does not hold is flagged, because a low foot with nothing under it reads as a base. Where only a typical detail for another wall gives the plane's offset, apply it as a flagged assumption and move every piece by one vector, so no length changes.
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
| A row of perimeter beams each several bays long | Their callouts tied to the wall outline drawn in the member weight |
| Low roof or canopy steel a storey off, or twice offset | Member heights measured from one datum and the view given a level with another |
| Hundreds of ledger rows that are one size with no stud count | Column labels printed beside the columns |

## Cost

- **Agent reading is the cost.** One skeleton reader per concern ran at roughly 0.3-0.5M tokens. Region readers ran at about 80k tokens per region of about 40 ledger rows, and at about 3,000 tokens per id on dense small-scale plans where most rows needed their ends moved to the support centrelines. Anything a script can settle (tag ties, plan extent, unlabeled strokes, sheet transforms from drawn grid lines) should be settled before a reader sees the region, and the reader asked only the rest.
- **Reuse the saved workflow scripts** (`.claude/workflows/steel-skeleton-read.js`, `steel-region-readers.js`) and a brief with the set's sheet map; pass the set folder as an argument. Rewritten prompts drift in schema, and schema drift costs assembly code. To add one reader to a set already read, or to redo a failed one, pass `only` to the skeleton workflow instead of running all of them.
- **After editing a workflow file, launch it by its script path and read the launch summary.** A launch by name ran the copy from before the edit, which started every reader on a finished set; it was stopped before it overwrote the skeleton files.

## Provenance

Distilled from a pilot takeoff of a multi-storey braced steel frame read from a vector PDF bid set: one deterministic extraction pass, region readers for every framing plan, and separate readers for elevations, edge steel, embedded steel and a completeness sweep. The pilot's drawings and data are private and are not part of this repository. See also `building-steel-frame-models` and `checking-steel-models`.
