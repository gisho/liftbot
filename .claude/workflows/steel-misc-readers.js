export const meta = {
  name: 'steel-misc-readers',
  description: 'Steel drawing set: one misc reader per pre-list group (stairs, rails, elevations, plan, notes) writing misc/<label>.json in the fixed misc schema, every pre-list id claimed once; the notes sweep then covers every category no reader listed',
  whenToUse: 'After tools/misc_prelist.py wrote misc/prelist.json and misc/groups.json, the skeleton read and the frame assembly. args: {dir: "<absolute set folder>", groups: <the contents of misc/groups.json, [{label, topic, pages, note}]>}: a workflow cannot read files, so pass groups.json in args (groups may be split or relabelled, but every topic and page of the pre-list must stay in exactly one group). Run steel-stairs-read before this workflow or not at all (run after, it lists the stairs again). Then run tools/misc_steel.py on the set.',
  phases: [{ title: 'Read', detail: 'one reader per group' }, { title: 'Gate', detail: 're-ask groups with unclaimed ids' }, { title: 'Sweep', detail: 'notes groups, and every category no reader listed' }],
}
// The schema is tools/misc_steel.py's fixed misc reader schema, so any set builds its misc steel with no per-set code.
const DIR = args.dir
if (!Array.isArray(args.groups)) throw new Error('args.groups: pass the contents of misc/groups.json (a workflow cannot read files)')
const ALL = ['stair', 'rail', 'grating', 'ladder', 'canopy', 'screenwall', 'girt', 'embed', 'lintel', 'deck', 'bent_plate', 'edge_angle', 'other']
const OWNS = {stairs: 'stair, and rail on a stair', rails: 'rail (not on a stair)', elevations: 'girt, screenwall, canopy',
  plan: 'grating, deck, bent_plate, edge_angle, embed, lintel, ladder, other', notes: 'what the notes give that no other reader lists (by others, misc. metals), any category'}
const ITEM = `ITEM FIELDS (every item): id (unique in the set: start it with your label), category (one of ${ALL.join(', ')}), part (what it is: "stringer", "bent plate", "girt", "knee brace", "embed plate" ...), size (as printed; null when not printed: never guess), shape ("line" one straight piece, "polyline" a run, "outline" an area by its corners, "point" one located piece, "hatch" a measured grating area, "none" a count with no position), space ("plan_pt" with page and view: points in that sheet's displayed page pt, the builder maps them through skel/grids.json; "elev_pt" with view: see ELEVATIONS; "ft": [X, Y, Z] in the FRAME), pts, levels (names from skel/levels.json, every level the row stands on, written out: never "as L2"; count applies per level), dz_ft (plan_pt only: height above each level's T/steel, one value or one per point), count (1, or identical pieces per level), dims {} (only these keys: girth_in, t_in, w_in, len_in, height_in, lines, infill, going_in, rise_in, treads, bar, cross_bar, post_in, picket_in, picket, wall, cage), supply ("SSE" | "by others" | "sub" | "not stated"), design ("drawn" | "delegated"), scope_note (the quote that decides supply / design, with sheet), basis ("printed" | "scaled" | "inferred", the weakest of the item's values), source (sheet, tile, detail), flags []. A value the set does not print but the piece needs (an edge plate girth, a facade offset, a rail post spacing) is an assumed constant: list it in "assumed" [{name (UPPER_CASE), value, unit, basis}] and put its name where the value goes.
INCLINED pieces (knee braces, kickers, sloped struts and hangers): category = what the piece braces or carries (screenwall, canopy, girt, stair; "other" for anything else, a rail post's brace included: a rail item takes only the four rail parts), part "knee brace" | "kicker" | ..., shape "line", space "ft", pts [[X, Y, Z], [X, Y, Z]] with each end's own Z at its work point, one item per level (ft points with Z stand on one level). Never a point, none or one-height row: those are counted but not placed.
ELEVATIONS: a piece drawn only on an elevation (girts, wind posts, screen posts, sag rods) is space "elev_pt" in sheet pt of a view listed in your "elevations" block: [{view, page, facade (grid label of the facade line), inside (a grid on the building side at every marked grid), pt_per_ft (the printed scale), offset (ft from the facade grid line out to the piece centreline, or an assumed constant name), grid_marks [{label, x_pt}] (2+ grids at their sheet x), datums [{name, y_pt, z_ft as printed}]}]. No dz_ft (Z comes from the datums; levels only group the row). A piece seen end-on is listed only in the view where it is a line.
RAILS (category "rail"): part "guard" | "handrail" | "wall handrail" | "guard+handrail" only; shape "line" or "polyline" along the walking surface; size = the rail pipe as printed or an assumed constant name; dims height_in, post_in (post spacing, or wall brackets), picket_in and picket (solid bar, e.g. "1/2 sq") when there are pickets, wall ("left" | "right" walking from the first point) on a wall handrail.
GRATING: an H row of the pre-list is a hatch family (line width, colour, pitch, box). A family the legend or a note calls grating is one item: shape "hatch", hatch_ids [its H ids], levels, size = the grating type, dims bar (the printed bar size and spacing) and cross_bar; claim each of those H ids with that item. Claim the other families with item null and what they are (concrete, insulation, existing). Grating drawn as an outline with no H family: shape "outline" with the same size and dims bar and cross_bar (tools/misc_steel.py weighs it from them; without both it is SF only).
OTHER CATEGORIES: bent plate and edge angles as runs (polyline per level, plan_pt, girth_in or the leg sizes in dims or size); deck one item per deck type and level (shape "outline" when its area is drawn, else "none"), size the deck type as printed; embeds and lintels as point items at each location, or "none" with count when the set gives no locations; a ladder as a line from its foot to its top at each location (space "ft" with Z, or plan_pt with dz_ft per point), or "none" with count and dims height_in when the set gives no locations (tools/misc_steel.py prices ladders by height), with dims cage "yes" when it is caged. A by-others piece keeps its quantity with supply "by others".`
const COMMON = `Read ${DIR}/BRIEF.md, /Users/erastus/app/liftbot2/skills/reading-steel-drawing-sets/SKILL.md and the module docstring of /Users/erastus/app/liftbot2/tools/misc_steel.py (the reader schema) first and follow them (local files only, no web, scratch only in ${DIR}/agents/misc_<label>/, cite sheet + tile + printed/scaled/inferred for every value, unknowns become questions, nothing the set does not give is filled in).
FRAME: the set's frame from ${DIR}/skel/grids.json (X_ft along the NUMBERED grids, Y_ft along the LETTERED grids, its origin and handedness as that file states); a sheet point maps with that sheet's transform there (sheets[].transform: X = a*x_pt + b*y_pt + c, Y = d*x_pt + e*y_pt + f on the displayed page); Z_ft on the datum of ${DIR}/skel/levels.json (tos_steel_ft). Misc pieces the frame already holds (${DIR}/data/model_members.json) are still listed: tools/misc_steel.py marks them in_model and counts them once.
${ITEM}`
// ids claimed by earlier reader files (not this run's groups) are theirs: left out of unclaimed, and a second claim of one is "twice"
const check = (g, labels) => `python3 -c "import glob, json, os; D='${DIR}/misc/'; P={p['id'] for p in json.load(open(D+'prelist.json')) if p['topic']=='${g.topic}' and p['page'] in ${JSON.stringify(g.pages)}}; O={c['id'] for f in glob.glob(D+'*.json') if os.path.basename(f)[:-5] not in [${labels.map(l => `'${l}'`).join(', ')}, 'prelist', 'groups'] for c in json.load(open(f)).get('claims', [])}; R=json.load(open(D+'${g.label}.json')); C=[c['id'] for c in R['claims']]; print('unclaimed', sorted(P-O-set(C))); print('twice', sorted({i for i in C if C.count(i)>1} | (set(C) & O))); print('not yours', sorted(set(C)-P)); print('categories', sorted({i['category'] for i in R['items']}))"`
const task = (g, missing, labels) => `${COMMON.replaceAll('<label>', g.label)}

YOUR GROUP: ${g.label}, topic ${g.topic}, pages ${JSON.stringify(g.pages)}. ${g.note || ''}
YOUR PRE-LIST ROWS: the rows of ${DIR}/misc/prelist.json whose topic is "${g.topic}" and whose page is in ${JSON.stringify(g.pages)} ({id, page, box [x0, y0, x1, y1] in displayed page pt, text, topic, tile}: K ids are text lines, H ids hatch families). Read each in place (its tile in ${DIR}/tiles/, or crop the PDF at its box with PyMuPDF) and follow its references (sections, details, schedules) wherever they are in the set. Claim EVERY one of them exactly once in "claims": {id, item: <the id of the item it shows>} or {id, item: null, why} (a general note, a frame member on a plan, a dimension, a title, a hatch that is not grating, or a piece listed under another item you name). One item may consume several ids. Claim no other ids.
YOU LIST: ${OWNS[g.topic]}: every piece of these on your pages and in the details they cite, with or without a pre-list row; and any piece one of your ids shows, whatever its category (you own the id). Leave other categories with no id of yours to their own readers. One exception: a rail on a stair is the stairs group's (it lists the stair with its rails); a rails group whose id shows a stair rail claims that id with item null and a why naming the stair, and does not list the rail.
EARLIER READERS: files in ${DIR}/misc/ other than prelist.json, groups.json and this run's groups (${labels.join(', ')}) are earlier readers (steel-stairs-read, a grating reader, ...). An id one of them claims is theirs (the check leaves it out: do not claim it again), and a piece one of them lists is not listed again (claim your id against their item id).${g.topic === 'stairs' ? `
STAIRS: a stair no earlier reader lists is listed by the ITEM and STAIR PARTS text of /Users/erastus/app/liftbot2/.claude/workflows/steel-stairs-read.js, with its rails.` : ''}${missing && missing.length ? `
SWEEP: no other reader listed any ${missing.join(', ')}. Look for each across the whole set (the BRIEF's sheet map, general notes, schedules, plans, sections, elevations, and the leftovers in ${DIR}/data/not_counted.json and ${DIR}/check/callout_sweep.json where they exist): list its items, or write one not_present row {category, where_looked}. A category an earlier reader file lists items or a not_present row for needs nothing from you.` : ''}
Write your full result as JSON to ${DIR}/misc/${g.label}.json: {"reader": "${g.label}", "claims": [...], "elevations": [...], "assumed": [...], "items": [...], "not_present": [...], "questions": [{question, where_looked}]}. Then run this check and fix the file until unclaimed, twice and not yours are empty:
${check(g, labels)}
Return reader, categories (the check's categories, plus those of items you claimed in another reader's file), unclaimed (the check's unclaimed ids), items (how many) and questions.`
const OUT = {type: 'object', properties: {reader: {type: 'string'}, categories: {type: 'array', items: {type: 'string', enum: ALL}},
  unclaimed: {type: 'array', items: {type: 'string'}}, items: {type: 'integer'},
  questions: {type: 'array', items: {type: 'object', properties: {question: {type: 'string'}, where_looked: {type: 'string'}}, required: ['question', 'where_looked']}}},
  required: ['reader', 'categories', 'unclaimed', 'items', 'questions']}
const retried = []
async function read(gs, ph, missing) {
  const first = await parallel(gs.map((g, i) => () => agent(task(g, i === 0 && missing, labels), {label: g.label, phase: ph, schema: OUT})))
  phase('Gate')
  return parallel(gs.map((g, i) => async () => {
    const r = first[i]
    if (r && !r.unclaimed.length) return r
    retried.push(g.label)
    return agent(`${task(g, i === 0 && missing, labels)}

SECOND PASS: ${DIR}/misc/${g.label}.json may exist from a first pass: keep what is right and finish it. ${r ? `Unclaimed: ${r.unclaimed.join(', ')}` : 'The first pass returned nothing.'}`,
      {label: `retry ${g.label}`, phase: 'Gate', schema: OUT})
  }))
}
const notes = args.groups.filter(g => g.topic === 'notes')
if (!notes.length) notes.push({label: 'notes-1', topic: 'notes', pages: [], note: 'Added by the workflow: the pre-list has no notes rows.'})
const others = args.groups.filter(g => g.topic !== 'notes')
const labels = [...others, ...notes].map(g => g.label)
phase('Read')
const res = await read(others, 'Read')
const have = new Set(res.filter(Boolean).flatMap(r => r.categories))
const missing = ALL.filter(c => !have.has(c))
log(`categories no reader listed: ${missing.join(', ') || 'none'}`)
phase('Sweep')
const swept = await read(notes, 'Sweep', missing)
const results = Object.fromEntries([...others, ...notes].map((g, i) => [g.label, [...res, ...swept][i]]))
return {results, retried, missing, failed: Object.keys(results).filter(k => !results[k] || results[k].unclaimed.length)}
