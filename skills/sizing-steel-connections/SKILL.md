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
| Shear tab rows | the set's shear connection schedule (per-set plan) | | database `<family>-S1` default: the rows that fit the web, flagged as possibly heavy |
| Brace gusset | printed detail sizes | | database gusset by bolts per brace end (`gusset_bolts`, assumed) |
| Base plate | printed size on the column or its schedule mark | | database `Column B` by column depth |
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
- **Counted, not placed**: splices, stiffeners, knee-brace parts, drag and moment connections without printed sizes, special details on sheets missing from the set. They go to the question list with their count.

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
| Hundreds of base plates with no mark | posts standing on steel, or the column reader missed the marks |
| Far more anchor rods than the foundation plan has column bases | posts that stand on steel or hang beside it were given foundation plates with rods: count the stacks by where they start |
| Base plates overlap at paired columns (an expansion joint) | a rectangular plate drawn with its long side across the column depth: the long side runs along the web |
| A large no-tab class of one shape | a member type the database has no S1 row for (angles, pairs): decide its connection or count it |
| Bolt count equal to the number of tabs | groups counted instead of bolts |

## Provenance

Distilled from connections on six drawing sets, three of them through the shared plan tool: one whose column schedule prints every base plate by column size (each mark placed in its scheduled quantity), and two at once: one with printed minimums, a base plate schedule and delegated design, and one whose connection, detail and schedule sheets were missing so every size came from the database.
