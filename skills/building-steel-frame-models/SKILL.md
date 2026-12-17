---
name: building-steel-frame-models
description: Use when building or extending a 3D steel frame model from a drawing-set reading, which covers assembling members, applying true elevations, deriving supports and connections, adding miscellaneous steel, and tagging who supplies each piece.
---

# Building steel frame models

## Overview

The model is assembled in passes, and each pass owns one concern: members on nominal levels, support topology, true elevations, connections, then additive layers. A pass reads the output of the one before and never reaches back into it. Values the set does not give are either left out or carried with a flag, so the model never looks more certain than the drawings.

## Pass order

1. **Assemble** members from the frozen reading: beams from the plans, columns from the schedule, braces from the frame elevations; joists are counted, not weighed, by `tools/joists.py` (designation, length, level and plan position). It also places each one for display, as two chords at the schedule depth on their own viewer layer and as joist-type beams in the IFC: ends from the drawn line, heights from the level or its roof planes, a low roof drawn on a floor sheet claimed by its planes (config `plane_levels`), and a girder with two scheduled depths tapered with the shallow end at the lower bearing. A joist with no height or no depth is listed, not drawn at a guess. A frame member sized as a joist girder (a ledger row such as 44G8N8.5K) stays in the frame count and is drawn the same way, as two chords on the joists layer, since it has no rolled section. Assert a checksum the readers supplied (pieces per floor).
   - **Columns come from the schedule and from the plans.** A schedule can stop below the top of the building: on one set it ended at the dunnage platform, and the posts that carry the penthouse roof were only "post above / post below" marks on three plans, with their size printed once as typical and again on the frame elevations. The frame reading had asked about them and nothing modelled them, so a roof and part of a platform stood on nothing (14 posts, about 10 t). Read every post mark on the plans into the column reading, with the level it starts and ends on from the plans that mark it above and below, and check each against the frame elevations.
   - **Show what the steel stands on, without weighing it.** A frame drawn with nothing under its columns hides which feet really have a base. The viewer step draws a concrete block under each column base the set gives evidence for (a printed base plate, or a plate or rods in the column reading) and none under a foot that only its height calls a base; those feet are printed, and in the picture they end in the air. The blocks are symbols (no reading holds a footing size), live only in the viewer model, and the viewer must not weigh their layer. Walls that carry steel are not drawn until a reading or a plan extraction gives their lines: a wall guessed through bearing ends would show an assumption as if it were read.
   - **One rule decides what a member is drawn with, in the viewer and in the file alike.** A stand-in that lives in one set's viewer script never reaches the IFC: a metric set's file held no member body at all, and nobody had opened it. `build3d.drawn_size` is the one place (the size itself, the set's `draw_as` map, one channel of a pair, the nearest table section on a metric set), a double angle is meshed as two angles in both, and the body says it is a stand-in while the member keeps its own designation.
   - **Build with one command and read the result back.** `tools/build.py <set>` runs the recipe on the set, writes the IFC, reads it back (`tools/ifc_check.py`: every piece present once, every body within a centimetre of the viewer's mesh, every element in a storey) and runs the gate. Steps chained by hand were how two sets went without a file and a third kept one older than its connections.
   - **A member with no rolled section still has to be seen.** Buckling-restrained braces carry a schedule mark, a core area and a largest casing size, not a shape, so the viewer and the IFC skipped all of them and the braced bays looked empty. Map each such mark to a stand-in section in the set's config (`draw_as`: the casing size for those braces). The model keeps the mark, the estimate still counts the piece without a weight, and the body is labelled as display only.
2. **Fix supports on nominal levels.** Every beam end finds a column, a crossing beam or a recorded reason for being free.
3. **Apply true elevations** with `tools/elevations.py`, only after the topology is settled. Each plane in `skel/levels.json` (T/steel = a + b*X + c*Y over an X/Y rectangle) moves the beam and brace ends of its level. A plane needs heights: printed spots, or heights scaled from a section; a slope with only an arrow and no height anywhere stays flat with a question. The nominal z stays on the member as `z_nominal`, so the pass re-runs from it. A member's own printed T.O.S. comes from the region reader's `tos` answer (signed ft-in from its level; `tools/assemble.py` applies it as a plan tag, and a bracketed number without a foot mark is inches); a T.O.S. written only in a reader's note never reaches the frame. Seat-depth drops are still set-specific.
4. **Read end forces and size connections** from them.
5. **Add the additive layers** (miscellaneous steel, railings): drawn and scoped, never part of the support graph. `tools/misc_steel.py` builds them from the fixed misc schema and never writes a frame file. Every reader row lands in one bin: drawn, quantity only, RFI, or already in the model. Grating area is measured from the hatch the reader cites, clipped by each view's owned region, never from a hand window. Girts, wind posts and screen steel come from elevations: the reader gives each view's grid marks, printed datum heights and scale, the facade grid, a grid on the building side at every marked grid (on a skewed facade the next grid in can cross it: pick one further in) and the offset out of the facade line (a named assumed value when the drawings say 'see arch.'); the builder fits station and height and stops on a mark or datum more than 0.15 ft off. A piece seen end-on belongs to the adjoining elevation, not this one. Rails are polylines along the nosing or walking surface; part is guard, handrail, wall handrail or guard+handrail (anything else stops the run); dims height_in, post_in, picket_in and a solid picket bar ('1/2 sq', '5/8 rd'), and for a wall handrail the wall side ('left' or 'right' walking from the first point, held leg by leg); the pipe is the size, and any size or dim may name an assumed value. LF follows the slope and leaves out riser steps; two readers' rails on one line must agree on part and those dims.
   Misc steel has its own skill: `taking-off-misc-steel`.
6. **Write** the viewer model, the member and connection files, the scope file and the question list. Then `tools/ifc_export.py` writes the IFC4 model; its "no body" list (unsized, size not in the AISC table, zero length, column along its web direction) is fixed in the model, not in the export.

## Rules that held

- **Topology on nominal levels, elevations last.** Searching for supports after members have moved by a seat depth here and a roof slope there needs a tolerance per case. Searching first needs one.
- **After elevations move, every later elevation test must cover the sum of the offsets**, and must read a sloping member's level at the point being tested, not at one of its ends. Grep for every such test when a new offset is introduced.
- **A sloped area is one nominal level.** A ramp or sloped roof belongs to one level, so the support search compares level labels, not heights; heights are applied afterwards. A member on the boundary between two slope pieces takes the piece of its midpoint, so it is never split across two functions.
- **Curved members: draw the chord, weigh the arc.** Keep the scaled radius on the member.
- **Take the nearest support, not the first within tolerance.** Where two girders meet at a skewed edge, the first one found is a matter of list order.
- **An end drawn well past a support is an overhang; an end short of one is a gap.** Apply one rule to every floor. Remove any padding the extraction added to unsupported ends before measuring the overhang.
- **A reader-added member on the line of a ledger row replaces that row.** The reader was correcting the line; keeping both doubles the steel. The exceptions are a bracing marker, which is not a member, and a member the reader says is stacked above or below; neither replaces the row.
- **When members are renamed by a new reading, follow earlier fixes to them by geometry** (same kind, same level, ends within a tolerance) and print how many were followed and how many lost.
- **Model a sloped surface as one function**, asserted at the spot levels the drawings print. Members take it at each end. Things that sit on a member take the member's level at their own position. Steel whose level is not given stays level and is flagged.
- **Connection forces come from the drawings, in a fixed order of fallbacks**, each recorded on the row. Sized pieces are placed and then asserted inside their parent outline (bolts inside the gusset, the plate inside the column depth).
- **Design checks added from memory are estimating flags.** Cite the clause, mark the formula unverified, report utilisation, and never resize a piece from it. Capacity design stays with the delegated engineer and is said so in the output.
- **When two assumed pieces clash, change the one the drawings say least about**, keep it where it is drawn, and log the question.
- **Connections in two steps.** A step decides what each connection is (the set's schedule, printed sizes, or rules, with every assumed size a named constant) and writes a connection plan: `tools/conn_plan.py` does it from config and the AISC connection database for a set that prints forces but no hardware (database default rows, flagged as possibly heavy: never resized from remembered formulas), and lists every supported end with no tab and why. The shared placement tool then turns the plan into plates, weights and meshes. The member file is not touched (gate: byte-identical); a trimmed copy is for display only.
- **One gusset per brace work point, split at the column.** Braces either side of a column get a plate each (one merged hull runs through the column); a chevron apex without a column shares one plate; an X bay gets a crossing plate. Split at the column centreline, not the work point, since columns sit off the work point.
- **Detail only from what is printed, and flag the rest.** Bolt diameter, the bolt line, weld sizes and splice rows come from the schedules; pitch, edges and weld sizes the set leaves to the fabricator's engineer are named assumptions on every piece. A stiffener at a brace work point belongs on a beam span; at a column joint it would sit inside the column.
- **Shallow beams take their bolts side by side.** When the minimum bolt count does not fit the web flat in one line, use one row of two before flagging.
- **Look at four joints per set** (braced beam-column, apex or crossing, beam-to-girder, braced base) from two directions; an iso view can show a plate on the wrong side that a side view shows is right.
- **Miscellaneous steel never enters the frame lists.** Reader rows often carry the same kind and level words as frame members and would fall into every frame pass. The gate: frame outputs are byte-identical with and without the layer.
- **One named constant per estimated value** (a scaled level, a plan offset the set leaves to another discipline, an assumed plate girth), flagged on every piece that uses it and listed in the question list.
- **A scope tag on every element, with the note it comes from.** "Not stated" is a valid tag and is better than a guessed supplier.
- **Weights come from the shape table and from plate dimensions**, never from mesh volume.
- **Snapshot the data before each merge**, and merge one source at a time with the checks re-run in between.
- **Members drawn only on elevations are reader rows with six coordinates, not guesses.** Assemble models a row only when it has a size and both ends in X, Y and Z: as a column only when plumb, otherwise as a beam when level and a brace when sloped. Every other row goes to not counted with its reason. A same-size row that runs along a member already in the model for more than half the shorter of the two is the same steel read twice: skip it and name the member. A short lap at a continuation is not a duplicate.
- **Columns carry no level label, so the support search reads the planes too.** Columns, frame braces and elevation-only members are drawn at true z. On a sloped level an end meets columns at its plane z first, then at nominal when the plane is within 3 ft of it, and meets members on true z only. At a splice cut at the plane, the piece below carries the end. Comparing a nominal end with a column cut at the slope sends the end to the post above.
- **A reader's short piece on a long row's line is not a correction.** Reader-added members replace a ledger row only when together they cover half of it; a 3 ft kicker projection lying on a 40 ft girder's line once deleted the girder (50 girders on one set).
- **A level's nominal height is the datum its readers measured from.** When a sloped or stepped area has its own level, its planes give the true heights; the nominal value only has to make the readers' per-member offsets land on the printed elevations. Check each such view's member heights against the printed values before going on.
- **A view drawn once for two places is placed once.** Typical plans (two stairs drawn as one) need a second copy through the other place's transform: a small pass after every assembly, with a flag on each copy.
- **Trim column tops to a fitted roof surface only for full-height columns.** Posts that stand on the roof rise above it by design; trimming them to the plane gave them no length.
- **Pricing-only or later-phase steel stays in the model** through supports and connections. Split it for the workbook by the sheets it comes from, and report it as the difference.
- **A dropped end keeps its drop on a slope.** The member's top end goes onto the plane, and the other end keeps its offset below it (knee braces, dropped ends).

## Estimated, inferred, not given

| Situation | In the model | In the output |
|---|---|---|
| Printed on the drawings | Used as is | Source sheet and note |
| Scaled off linework that several views agree on | Used, as a named constant | Flag "estimated" and a question |
| Inferred from a detail that covers a similar joint | Used | Flag "inferred" on each row and a question |
| Left to another discipline or "to suit" | One flagged value per condition, or left out | Question; quantity only where a count exists |
| Not in the set at all | Left out | Listed under "not counted" |

## Closing a version

- State each gap as closed, or as **closed with a flagged value and a question**. The second is not the first.
- Explain every change in element count, weight and check residuals against the previous version, class by class.
- List what was not counted and what was not looked at by eye.
- Keep the question list in a file the next task can load. Notes in the conversation do not survive.

## Provenance

Distilled from a pilot takeoff of a multi-storey braced steel frame, carried through seven model versions from first assembly to connections, welds, railings and miscellaneous steel. The pilot's drawings and data are private and are not part of this repository. See also `reading-steel-drawing-sets` and `checking-steel-models`.
