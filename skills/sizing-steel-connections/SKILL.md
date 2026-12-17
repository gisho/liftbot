---
name: sizing-steel-connections
description: Use when adding connections (shear tabs, brace gussets, base plates, caps, bolts, welds) to a steel frame model for an estimate or a 3D model, when a drawing set prints forces but no connection hardware, or when connection weight has to reach the estimate workbook.
---

# Sizing steel connections

## Overview

Connections come after the frame is final (members, supports, true elevations, end tags). They are estimating geometry, not a connection design: the delegated engineer designs them, and the output says so. Every piece records where its size came from: printed by the set, taken from the AISC connection database, or assumed. The member and support files never change; a trimmed copy is for display only.

## Two steps

1. **Decide what each connection is**: `tools/conn_plan.py <set>` writes `data/conn_plan.json` and `data/conn_reasons.json` from config `connections` and the database (`manuals/Connection_Database-AISC`: `Connections_Defaults.csv` per shape and code, `Parameters.csv` for pitch, edges, weld by plate thickness, gussets by bolts, base and cap plates by column depth). A set with a schedule that the plan tool does not read yet gets a small per-set plan script in the same schema.
2. **Place it**: `tools/connections.py <set>` turns the plan into plates, bolts, anchor rods and welds (`data/connections.json`, `conn_meshes.json`, `model_members_display.json`). Then `tools/conn_check.py <set>`, the viewer with connections, `tools/estimate.py` (adds the Plates sheet and counts) and `tools/ifc_export.py`.

## Where sizes come from, in order

| Piece | First | Then | Last |
|---|---|---|---|
| Bolt diameter, minimum plate | the set's general notes (config `bolt_d_in`, `tab_t_in`) | | database default (3/4 in, 3/8 in) |
| Shear tab rows, width, weld | the set's table of bolts by beam depth (config `tab_rows`, `tab_w_in`, `tab_weld_in`); a schedule by tag or force still needs a per-set plan | | database `<family>-S1` default: the rows that fit the web, flagged as possibly heavy; a beam the printed table does not list keeps it, flagged |
| Brace gusset | printed thickness per brace (config `gusset_by_brace`, keyed by the brace size the frame reader gives) | the shape stays the database's; a built edge shorter than the printed minimum weld length is flagged, not resized | database gusset by bolts per brace end (`gusset_bolts`, assumed) |
| Base plate | printed size on the column or its schedule mark | a thickness printed with no full plan size ("PL 2 x 14 x VARIES"): that thickness on the database's plan size, flagged | database `Column B` by column depth |
| Beam end into a column web | the printed extended plate and its stiffeners (config `web_tab`): tab width + (bf - tw)/2 of the column, a stiffener between the flanges at its top and bottom | | a plain tab at the web |
| Plate under a post on steel | the printed bearing plate (config `post_bearing`): thickness, a printed width rule on the shape table, bolts, the stiffener pair in the beam | length along the beam from the database plate, flagged | database `Column B` plate, flagged |
| Plates in the column at a collector or moment end | a printed rule (thickness = beam flange + a printed add; at a web the printed run past the flange tips and taper) at the ends that plan callouts name (config `flange_plates`) or that moment marks sit on (config `moment_ends`) | | not placed |
| Welded beam flanges at a moment end | flagged on the tab and counted in one question (ends and feet of flange width) | | never in the weld list: the estimate sums that list as fillet length |
| Cap plate | printed note (HSS closure, config `cap_t_in`) | | not placed |

- **Never resize a piece from a remembered formula.** A set that prints forces but no hardware still gets database rows. A bolt-capacity check from memory is an estimating flag with the clause cited and the formula marked unverified; it never changes a piece. Say in the output that light ends are priced heavy.
- **Read the set's connection rule in full before choosing.** One set printed its own rule for untagged ends (a default force on some sheets, a uniform-load rule on others); another printed only forces and pointed at schedules not in the set. Record which rule each end used.
- **Printed plate sizes carry notes.** "PL 1" x 9 1/2" x 9 1/2" (L-shaped, notched 3")" and "PL 1/2" x 1'-0" x 1'-0", 4-3/4" bolts" must still parse; a size that does not read falls to the database silently unless the count per mark is checked.

## What gets a connection

- **A shear tab at every beam end supported by a column or a member**, for W, rectangular HSS and channel beams.
- **Every supported end with no tab has a reason** in `conn_reasons.json`: unsized, angle bracing (bolted to gussets or clips, not tabs), back-to-back channel pairs, joist girders (supplier), free or continuation ends. Count the reasons; a large unexplained class is a finding.
- **One gusset per brace work point, split at the column** (`connections.brace_joints`): braces either side of a column get a plate each; a chevron apex without a column shares one plate.
- **A gusset bears on what is at the work point.** With a beam there it is the beam flange and the column face; at a column base it is the base plate; on a column above its base with no beam (a canopy post, a strut level framed by misc steel) it is the column face only. Treating that last case as a base stretched the plate down to the base plate and stopped the brace where it could never clear it: on one set 40 such joints carried 40% of the gusset weight (8 times what they should weigh), and the braces were drawn cut near mid-length. The plates already carried the flag "brace end ... ft from the work point": read the flag counts after `tools/connections.py`, and sort gussets by weight, since a plate several times the typical one is a wrong joint, not a big connection.
- **What goes under a column stack depends on where it starts** (`tools/supports.py` decides, `tools/conn_plan.py` places). On a base: the printed plate, else the database's, with its anchor rods. On steel, where a frame member runs on under the post, or ends under it from below when the post is up in the framing (a frame corner, the tip of a stub): the same plate as a bearing plate, flagged, with no anchor rods, since its bolts go into the member. A member that ends at the foot of a column on its base frames into the column, and a rail that frames into a post above its foot hangs on the post. On neither, a post up in the framing with nothing under it and no base plate or rods in the column reading (fixed to the side of a member): nothing, listed. Giving every stack a foundation plate with four rods overstated the anchor rods by a third on two sets.
- **A printed plate goes in through a config key filled from the connections reading, never through set code.** Each key is off when absent, so a set that prints nothing gets nothing new, and removing a key must bring that kind back to the database piece (run it: that is the test that the key does what it says and nothing else).
- **The extended plate at a column web needs a web direction that was read.** The model writes a default direction with the flag "web direction not read"; those columns are skipped. A set whose columns all point one way is not proof of a default: look for the flag, and read the plan symbols by script (`tools/column_webs.py`) as a second source. Knock it out both ways: turn the webs on a copy (the other ends must take the plates) and strip both sources (none may).
- **A plan mark sits beside the joint, on the member it marks.** Callout bubbles sit a few feet from their column and member-end marks a foot or two along the beam from its end. Tie a bubble to the nearest column that has beam ends at that height and let the rule say flange or web. Tie an end mark by direction (`conn_plan.ends_at`): on the beam's line, ahead of its end, within a mark's reach. The nearest end picks the wrong beam wherever two ends share a work point, and a mark with no candidate or two is listed, never picked by margin. Tabulate every mark's offset and distance along before fixing the tolerances: a clean reading sits within a few hundredths of a foot of its line, so a quarter foot is ample and a foot lets the crossing beam in. Marks repeated on an enlarged view tie to the same end: one set of plates, both marks on the flag.
- **The case of a moment end comes from its support, not from the legend.** Into a column flange: continuity plates both sides of the web. Into a column web: flange plates on the beam's side. Onto a member: the detail is welds only, so no plate. A legend that says "pairs either side of a column" describes the drawing, not the axis.
- **One plate level serves every beam that meets it.** Beams on opposite flanges share the continuity plates at a flange height; a beam into the web at a column that already has them takes no plates of its own and drops its stiffeners. Without this the same plate was counted twice and the piece check listed the overlap. Every flange end, from whichever key, is placed before any web end, so a column marked on both axes gets one set of plates.
- **Beside continuity plates the gravity stiffeners give way by the printed gap.** Strong-axis details send the beam framing square to them to an adjacent-connection web detail: the continuity plates are its stiffeners, and a separate one is printed only beyond a gap (config `perp_gap_in`, measured from the extended plate's edge to the face of the plate). The top stiffener goes; the bottom one stays under a shallow beam beside a deep one.
- **A stiffener under a post goes only where it fits and no beam frames in.** A beam tied to the foot of the post takes that side with its own connection; a tube under the post takes none.
- **The gravity detail stops at the lateral frame.** A beam into the web of a brace joint's column keeps the extended plate but not the gravity stiffeners, whether it runs in the frame or square to it: the joint's own plates, top and bottom, take both (the joint detail prints a full-depth shear plate between them for the square beam). Both classes are listed as not placed. Read the joint detail's note on the square beam before deciding; the first version kept the gravity pair there and overstated the stiffeners by a fifth. The piece check cannot see this error (the stiffeners sit inside the beam depth, the gusset outside it): class every web end (gravity, in a frame, square to a frame, beside continuity plates, flange-plated) and compare the gravity class with an independent count.
- **Read the anchor text as it is printed, and look at what a default made.** The count may lead the text ("2 ANCHORS ..."), the symbol may come before the diameter, and a product or grade number may sit beside the fraction. A parser that missed these gave one set four rods where two are printed on 198 plates, and rods 36 in thick on 92 more: nothing failed, because a missed count becomes the default of four. Tally the parsed (count, diameter) pairs against the distinct printed texts before the count goes out, and take the embedment from the text where it is printed.
- **A plate under a post on a beam lies on the flange.** Placed like a foundation plate it sinks one thickness into the beam's top flange, where no plate check sees it. On the flange it takes up its own thickness under the post, and the post's foot and a gusset standing at the same joint are not cut back by that thickness in the model: each overlaps the plate by it (seen in a joint close-up), and the plate / gusset pairs are counted in the piece check instead of hidden in the beam.
- **Look sizes up the way the plan did.** The builder and the planner must normalise a designation the same way; a brace spelled with decimals was found by one and not the other, and 429 gussets were cut for a default width without a flag.
- **Counted, not placed**: splices, braced-frame joint stiffeners, full-depth shear plates, knee-brace parts, the welded flanges of moment ends (one question), backing bars and other parts a detail draws without calling out, moment or drag connections without printed sizes or without marks in the reading, special details on sheets missing from the set. They go to the question list with their count.

## Checks before the numbers leave

| Check | Passes when |
|---|---|
| Member and support files | byte-identical before and after the connection pass (hash them first) |
| Printed base plates | placed count per schedule mark equals the schedule quantity |
| `conn_check.py` | bolts inside their tabs, anchor rods inside base plates, welds no longer than their plate edge |
| Plate overlaps | listed by kind pair and explained (base plate against a low tab is common); not hidden |
| Mirror buildings or repeated areas | plate weight agrees within a few percent |
| Four joints per set | braced beam-column, beam to girder, braced base, apex or cap: viewed with `tools/detail_png.py`, from two directions when one looks wrong |
| Estimate | connection rows by kind, bolts and anchor rods counted from the groups (`n` per group, not the number of groups) |

## Failure signatures

| Symptom | Likely cause |
|---|---|
| Almost no beam ends carry a force | the tag regex does not match how the set prints tags (bars as text: `|15|`; boxed numbers; prefixes V, A, T, C) |
| False axial or compression tags of 1 to 6 | detail bubble labels (A1 to E6) matched the tag pattern |
| A schedule mark placed fewer times than its quantity | its printed size has a trailing note and did not parse |
| A braced-frame base plate far thinner than its detail under a heavy column | its printed text gave a thickness but no full plan size and fell to the database whole, thickness included |
| Web stiffeners well above twice the gravity web ends | the gravity pair was placed at brace-joint columns, at moment ends or beside continuity plates, where another detail's plates stand in |
| A moment mark tied to the beam across the joint | tied by nearest end, or with a side tolerance wide enough for the crossing beam: tie by direction, on the line |
| Gussets a fraction of the weight the brace schedule implies | the database gusset is thin plate by bolt count; a schedule that prints a thickness per brace was not wired to `gusset_by_brace` |
| Hundreds of base plates with no mark | posts standing on steel, or the column reader missed the marks |
| Far more anchor rods than the foundation plan has column bases | posts that stand on steel or hang beside it were given foundation plates with rods: count the stacks by where they start |
| Base plates overlap at paired columns (an expansion joint) | a rectangular plate drawn with its long side across the column depth: the long side runs along the web |
| A large no-tab class of one shape | a member type the database has no S1 row for (angles, pairs): decide its connection or count it |
| Bolt count equal to the number of tabs | groups counted instead of bolts |

## Provenance

Distilled from connections on six drawing sets, three of them through the shared plan tool: one whose column schedule prints every base plate by column size (each mark placed in its scheduled quantity), and two at once: one with printed minimums, a base plate schedule and delegated design, and one whose connection, detail and schedule sheets were missing so every size came from the database. The optional config keys for printed plates came from a later set through the shared tool, one that prints a shear plate table by beam depth, a column-web detail, a brace gusset schedule and collector details.
