export const meta = {
  name: 'steel-region-readers',
  description: 'Steel drawing set: verify every frozen ledger row per plan region (keep/fix/remove) and list members without callouts; retry empty groups',
  whenToUse: 'After tools/stage.py froze the ledgers. args: {dir: "<absolute set folder>", member_strokes: "<e.g. 1.8 pt (framing), 0.24 pt (dunnage)>", groups: [{label, regions: ["p12_x0y0", ...]}]} with 2-3 regions per group. Then run tools/reader_gate.py on the saved result.',
  phases: [{ title: 'Read', detail: 'one reader per group' }, { title: 'Gate', detail: 're-ask groups that came back empty' }],
}
const DIR = args.dir
const ANS = {type: 'object', properties: {
  regions: {type: 'array', items: {type: 'object', properties: {
    region: {type: 'string', description: 'region file name, e.g. p12_x1y1'},
    answers: {type: 'array', items: {type: 'object', properties: {
      id: {type: 'string'}, verdict: {type: 'string', enum: ['keep', 'fix', 'remove']},
      size: {type: 'string', description: 'size as printed; same as the ledger when unchanged; "" if not given'},
      ends_pt: {type: 'array', items: {type: 'number'}, description: 'fix only: [x0, y0, x1, y1] sheet pt, support centreline to support centreline'},
      tos: {type: 'string', description: 'only when this member has its own printed T.O.S. / T/O STEEL that differs from its level: the signed offset from the level T/steel in skel/levels.json, feet-inches with the foot mark, e.g. "-2\'-3\"" (printed 17\'-9" on a 20\'-0" level)'},
      reason: {type: 'string'}}, required: ['id', 'verdict', 'size', 'reason']}},
    added: {type: 'array', items: {type: 'object', properties: {
      size: {type: 'string'}, ends_pt: {type: 'array', items: {type: 'number'}}, label_printed: {type: 'boolean'},
      kind: {type: 'string', enum: ['member', 'stacked member', 'post (point)', 'bracing marker', 'other']},
      tos: {type: 'string', description: 'only when this member has its own printed T.O.S. / T/O STEEL that differs from its level: the signed offset from the level T/steel in skel/levels.json, feet-inches with the foot mark, e.g. "-2\'-3\"" (printed 17\'-9" on a 20\'-0" level)'},
      note: {type: 'string'}, tile: {type: 'string'}}, required: ['size', 'ends_pt', 'label_printed', 'kind', 'note', 'tile']}},
    questions: {type: 'array', items: {type: 'string'}}}, required: ['region', 'answers', 'added', 'questions']}}},
  required: ['regions']}
const task = (g) => `Read ${DIR}/BRIEF.md and /Users/erastus/app/liftbot2/skills/reading-steel-drawing-sets/SKILL.md first and follow them (local files only, no web; scratch only in ${DIR}/agents/regions_${g.label}/).
Verify the frozen plan ledger for regions ${g.regions.join(', ')}. Each region file is ${DIR}/data/regions/<region>.json: page, pt_box, tiles, 'ledger' rows (id, callout, size, orient, x_pt/y_pt of the callout, ends 'a..b' along the line, line_pt, length_ft, flag) and 'unlabeled' rows (U ids: member-weight lines with no callout). Marked tiles in ${DIR}/tiles_marked/ show ids in blue and unlabeled lines in magenta; plain tiles in ${DIR}/tiles/. Zoom with PyMuPDF when needed.
For EVERY ledger id and unlabeled id answer exactly once: keep, fix (right size and/or ends_pt, support centreline to support centreline) or remove (not a member of this plan: legend, note, duplicate on the same line, another sheet's or view's member, by others, or a U line that is not steel). Then list in 'added' every steel item with no id whose callout or midpoint is inside your pt_box, with its kind: a member; a 'stacked member' (a second member on the same plan line at another height: it does not replace the row); a 'post (point)'; a 'bracing marker' (plan symbol for bracing drawn on the elevations: not a member). Members are drawn at ${args.member_strokes}; check every end against what it frames into. A member with its own printed top of steel (T.O.S., T/O STEEL EL=, a bracketed deviation) gets tos (signed offset from its level's T/steel, as the schema says), not only a note: tools/assemble.py places it from tos. Keep force tags out of this task. What the set does not give goes in 'questions'.`
phase('Read')
const first = await parallel(args.groups.map(g => () => agent(task(g), {label: g.label, phase: 'Read', schema: ANS})))
phase('Gate')
const retry = args.groups.filter((g, i) => !first[i] || !first[i].regions || first[i].regions.length < g.regions.length)
const second = await parallel(retry.map(g => () => agent(task(g), {label: `retry ${g.label}`, phase: 'Gate', schema: ANS})))
return {first, retried: retry.map(g => g.label), second}
