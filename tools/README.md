# Steel tools: run order for a drawing set

Each set lives in `experiments/18_Steel_Takeoff/<set>/` (ignored by git) with a `config.json` (pdf, plan pages with
level, member stroke width, `plan_box`, `end_tags`) and a `BRIEF.md` (rules for readers and the sheet map).
Skills: `skills/reading-steel-drawing-sets`, `building-steel-frame-models`, `checking-steel-models`, `sizing-steel-connections`.

| Step | Command | Writes |
|---|---|---|
| Prep | `tools/pdf_prep.py <pdf> <set>` | text lines, stroked segments, tiles (rotation-aware) |
| Ledger | `tools/ledger.py <set>` | callouts tied to drawn lines (set `plan_box` to the drawing area first) |
| Freeze | `tools/stage.py <set>` | frozen ids, reader regions, marked tiles (once only) |
| Skeleton | workflow `.claude/workflows/steel-skeleton-read.js` `{dir}` | `skel/*.json` in one frame and schema |
| Regions | workflow `.claude/workflows/steel-region-readers.js` `{dir, member_strokes, groups}` | reader answers |
| Gate | `tools/reader_gate.py <set> <result.json>` | `verify/*.json`; every id answered once |
| Read check | `tools/check_reads.py <set>` | reader geometry against drawn strokes |
| Assemble | `tools/assemble.py <set>` (fixed reader schema; optional `data/extra_members.json` for set-specific additions; `elevation_only` rows of `skel/braced_frames.json` that have a size and six coordinates become members in collection "Elevation only", as a column only when plumb) | `data/model_members.json`; `data/not_counted.json` lists every row not used and why (unsized, missing coordinate, already in the model) |
| Overlay | `tools/overlay.py <set>` | members drawn back on each plan sheet |
| Column webs | `tools/column_webs.py <set>` (config `column_symbols`: pages, stroke) | web direction per column from the plan I symbols (assemble reads it) |
| Supports | `tools/supports.py <set>` | support topology on nominal levels; on a level with `planes`, an end meets columns and frame braces at its plane z first |
| Elevations | `tools/elevations.py <set>` (`skel/levels.json` "planes") | true z on sloped levels in `data/model_members.json` (`z_nominal` kept; re-runs start from it); `check/elevations.json`: ends in no plane, column and level-None tops off the plane, planes that moved nothing |
| End tags | `tools/end_tags.py <set>` | force tags at member ends |
| Connections | `tools/conn_plan.py <set>` (config `connections`: printed bolt and plate minimums, gusset bolts, HSS cap thickness; printed base plate sizes from skel/columns.json, else the AISC connection database defaults), then `tools/connections.py <set>` | `data/conn_plan.json` and `data/conn_reasons.json` (every supported end with no tab, and why), then plates, weights, display copy, meshes |
| Check pieces | `tools/conn_check.py <set>` | bolts in plates, rods under base plates, weld lengths, plate overlaps by kind |
| Callouts | `tools/callout_sweep.py <set>` (after End tags; config `plans` member_w and plan_box, `end_tags` notes_x) | `check/callout_sweep.json` per sheet: printed sizes with no member, unplaced tags beside no member, member-width strokes on no member, plan beams with no end tag; a sheet note replaces a list that would be noise (member_w not the member width there, no tags read, no member_w) |
| Tags | `tools/tag_check.py <set> <png>` | a dozen ends with their assigned tag, to compare by eye |
| Estimate | `tools/estimate.py <set>` (config `estimate`: name, title, level labels, misc_add, assumptions, questions; metric sets use config `units` and the `sections` map), then `tools/recalc39.py <xlsx skill>/scripts/recalc.py <xlsx>` | `out/<name>_estimate.xlsx`: frame tonnage on work-point lengths by category, connection plates (when data/connections.json exists), bolts, anchor rods and weld length, misc add on the frame, joists and joist girders counted (not weighed), unsized and unweighed members with length, not counted, questions; formulas recalculated |
| Misc build | `tools/misc_steel.py <set>` (after Callouts, once the frame is final; reads `misc/<label>.json` in the fixed misc schema) | `data/misc_members.json`, `misc_meshes.json` (layer misc), `misc_estimate.json` (guide-tab rows), `misc_questions.json`; grating area re-measured from the cited plan hatch; elevation rows (girts, wind posts) placed from each view's grid marks and datums; rails (LF, posts, pickets, lb; one mesh per run) via `tools/rails.py`; exit 1 with the problems, leaving no outputs |
| Viewer | set `viewer.py [version]` (wraps `tools/steel_viewer.py`) | viewer model (frame, connections and misc layers) |
| IFC | `tools/ifc_export.py <set> [out.ifc]` (after Viewer) | `out/model.ifc`: IFC4 members (copes cut), plates, bolts, anchor rods; welds counted in a property set; prints the no-body list with reasons |
| Look | `tools/detail_png.py <set> <png> X Y Z [r] [view]` | close-up of a joint |

Shared helpers: `gusset_geom.py` (gusset outlines), `geometry2d.py`, `model_export_core.py`, `layers.py`, `cutlist.py`.
