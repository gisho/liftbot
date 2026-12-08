export const meta = {
  name: 'steel-stairs-read',
  description: 'Steel drawing set: one reader per stair writing misc/stairs_<label>.json in the fixed misc schema (stringers, landing beams, posts, hangers, braces, treads, landings, the stair rails)',
  whenToUse: 'After the skeleton read (skel/grids.json, levels.json, columns.json) and the frame assembly. args: {dir: "<absolute set folder>", stairs: [{label, sheets, where, note}]}. Then run tools/misc_steel.py on the set.',
  phases: [{ title: 'Read', detail: 'one reader per stair' }],
}
// The schema is tools/misc_steel.py's fixed misc reader schema, so any set builds its stairs with no per-set code.
const DIR = args.dir
const ITEM = `ITEM FIELDS (every item): id (unique, e.g. "<label>-F1-stringer-W"), category ("stair" or "rail"), part, size (as printed, "PL3/16" etc.; null when not printed: never guess), shape ("line" for a piece or a tread run or a landing; "none" for a count with no position), space "ft", pts [[X, Y, Z], [X, Y, Z]] in the FRAME (two points for a line), count 1 (or the number of identical pieces when shape is "none"), dims {} (keys below only), supply ("SSE" | "by others" | "sub" | "not stated"), design ("drawn" | "delegated"), scope_note (the quote that decides supply/design, with sheet), basis ("printed" | "scaled" | "inferred", the weakest of the item's values), source (sheet, tile, detail), flags [].
STAIR PARTS (category "stair"):
- members, one item per straight piece, ends at work points: "stringer" (bottom to top of its flight, Z along the nosing line less nothing: give the stringer's top edge centreline), "landing beam", "post" (vertical: both points at one XY, Z bottom and top), "hanger", "brace", "angle", "channel" (grating supports etc.). size required for a weighed piece.
- "tread": ONE item per flight: pts = from the lower walking surface (floor or landing, at the first riser) to the upper landing's walking surface (at its nosing), centre of the flight width, Z from the printed floor / landing elevations; dims {treads: N, going_in, rise_in, w_in (flight width)} as plain inch numbers ("7 1/4", not "7-1/4\"") or an assumed constant name; size = the tread type (e.g. "PL3/16 pan", "grating"). Risers = treads + 1: the builder checks treads x going = plan run and (treads + 1) x rise = height within half a step, and infers treads from the height at a 7 in maximum riser when they are not printed.
- "landing": one item per landing: pts = a line along its length at its T/steel, dims {w_in (width across the line)}; size = the deck type.
- "flight" with design "delegated" and shape "none": a stair the set leaves to a delegated engineer with no member sizes (count = flights); a delegated landing is part "landing" with shape "none".
RAILS of the stair (category "rail"): part "guard" | "handrail" | "wall handrail" | "guard+handrail" only; shape "line" or "polyline" along the nosing / walking surface (frame ft with Z); size = rail pipe as printed or an assumed constant name; dims height_in, post_in, picket_in and picket (solid bar "1/2 sq") when pickets, wall ("left" | "right" walking from the first point) on a wall handrail. A value the set does not print is an assumed constant: list it in "assumed" [{name (UPPER_CASE), value, unit, basis}] and put the name in dims.`
const COMMON = `Read ${DIR}/BRIEF.md and /Users/erastus/app/liftbot2/skills/reading-steel-drawing-sets/SKILL.md first and follow them (local files only, no web, scratch only in ${DIR}/agents/stairs_<label>/, cite sheet + tile + printed/scaled/inferred for every value, unknowns become questions, nothing the set does not give is filled in).
FRAME: the set's frame from ${DIR}/skel/grids.json (X_ft along the NUMBERED grids, Y_ft along the LETTERED grids, its origin and handedness as that file states). Convert stair part-plan points with that sheet's transform in skel/grids.json (sheets[].transform, X = a*x_pt + b*y_pt + c, Y = d*x_pt + e*y_pt + f on the displayed page); Z_ft from the printed landing / floor elevations on the same datum as skel/levels.json (tos_steel_ft), and rises between them.
CHECK before trusting your other points: one post or column of this stair that skel/columns.json also lists must land within 0.5 ft of that record's X_ft, Y_ft; report it in checks.post_xy (or say why there is none).
Members of this stair that the frame already holds (data/model_members.json: posts listed as columns, a landing beam on a plan) are still listed: tools/misc_steel.py marks them in_model and does not count them twice.
${ITEM}
Write your full result as JSON to ${DIR}/misc/stairs_<label>.json (create the folder): {"reader": "stairs_<label>", "claims": [], "assumed": [...], "items": [...], "not_present": [], "questions": [{question, where_looked}]} and return it.`
const OUT = {type: 'object', properties: {reader: {type: 'string'}, assumed: {type: 'array', items: {type: 'object'}}, items: {type: 'array', items: {type: 'object'}},
  questions: {type: 'array', items: {type: 'object', properties: {question: {type: 'string'}, where_looked: {type: 'string'}}, required: ['question', 'where_looked']}},
  checks: {type: 'object'}}, required: ['reader', 'items', 'questions', 'checks']}
phase('Read')
const res = await parallel(args.stairs.map(s => () => agent(
  `${COMMON.replaceAll('<label>', s.label)}\n\nYour stair: ${s.label}. Sheets: ${s.sheets}. Where: ${s.where}. ${s.note || ''}`,
  {label: `stairs:${s.label}`, phase: 'Read', schema: OUT})))
return Object.fromEntries(args.stairs.map((s, i) => [s.label, res[i]]))
