# Steel tools: run order for a drawing set

Each set lives in `experiments/18_Steel_Takeoff/<set>/` (ignored by git) with a `config.json` (pdf, plan pages with
level, member stroke width, `plan_box`, `end_tags`) and a `BRIEF.md` (rules for readers and the sheet map).
Skills: `skills/reading-steel-drawing-sets`, `building-steel-frame-models`, `checking-steel-models`.

| Step | Command | Writes |
|---|---|---|
| Prep | `tools/pdf_prep.py <pdf> <set>` | text lines, stroked segments, tiles (rotation-aware) |
| Ledger | `tools/ledger.py <set>` | callouts tied to drawn lines (set `plan_box` to the drawing area first) |
| Freeze | `tools/stage.py <set>` | frozen ids, reader regions, marked tiles (once only) |
| Skeleton | workflow `.claude/workflows/steel-skeleton-read.js` `{dir}` | `skel/*.json` in one frame and schema |
| Regions | workflow `.claude/workflows/steel-region-readers.js` `{dir, member_strokes, groups}` | reader answers |
| Gate | `tools/reader_gate.py <set> <result.json>` | `verify/*.json`; every id answered once |
| Read check | `tools/check_reads.py <set>` | reader geometry against drawn strokes |
| Assemble | `tools/assemble.py <set>` (fixed reader schema; optional `data/extra_members.json` for set-specific additions) | `data/model_members.json` |
| Overlay | `tools/overlay.py <set>` | members drawn back on each plan sheet |
| Column webs | `tools/column_webs.py <set>` (config `column_symbols`: pages, stroke) | web direction per column from the plan I symbols (assemble reads it) |
| Supports | `tools/supports.py <set>` | support topology on nominal levels |
| End tags | `tools/end_tags.py <set>` | force tags at member ends |
| Connections | set `conn_plan.py`, then `tools/connections.py <set>` | plates, weights, display copy, meshes |
| Check pieces | `tools/conn_check.py <set>` | bolts in plates, rods under base plates, weld lengths, plate overlaps by kind |
| Callouts | `tools/callout_sweep.py <set>` | every printed size has a member; unplaced tags beside no member |
| Tags | `tools/tag_check.py <set> <png>` | a dozen ends with their assigned tag, to compare by eye |
| Estimate | set `estimate.py`, then `tools/recalc39.py <xlsx skill>/scripts/recalc.py <xlsx>` | workbook, recalculated |
| Viewer | set `viewer.py [version]` (wraps `tools/steel_viewer.py`) | viewer model (frame and connections layers) |
| Look | `tools/detail_png.py <set> <png> X Y Z [r] [view]` | close-up of a joint |

Shared helpers: `gusset_geom.py` (gusset outlines), `geometry2d.py`, `model_export_core.py`, `layers.py`, `cutlist.py`.
