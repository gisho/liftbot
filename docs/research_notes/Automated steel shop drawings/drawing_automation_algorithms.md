# Algorithms for Automatic Steel Fabrication Drawing Generation from 3D Models

Scope note: findings come from web searches and page fetches in this session (2026-11-20). Only four pages were fetched and read directly:
- Google Patents US11954820B2;
- the Advance Steel "About Numbering Methods" help page;
- the Trimble "Identical parts" help page;
- the arXiv 1810.01175 abstract page.

**Every other cited finding comes from search-result summaries**, not from reading the page, and should be weighed accordingly. "(snippet)" tags are kept where I added them, but untagged bullets are summary-based too unless their source is one of the four pages above. Vendor help pages (Tekla, Advance Steel) are cited only as descriptions of **behaviour** that is publicly documented. They are not evidence of how those products work internally. Python complexity and implementation notes are my own engineering inferences unless a source is attached, and they appear under "Inferences".

---

## 1. View selection, orientation, scaling and sheet layout

### Takeaway
I found no academic algorithm for choosing views in steel shop drawings. The documented practice in one commercial steel tool (Tekla) is rule-based. A front view is always created, view orientation follows a per-member-type coordinate-system setting, and end views and section views can be created **only when they are needed to show dimensions**. My inference is that in Python this maps to a small set-cover problem over features. Sheet layout for a few views per sheet is a constrained rectangle-packing problem that simple heuristics solve; `rectpack` is a ready Python library.

### Cited Findings
- Tekla Structures sets each view type (the four main views, end views, section views) to on, off or auto. With "Off" the view is not created and parts are dimensioned in the available views. With "Auto" the view is created "if it is necessary in order to show the dimensions". If all four main views are off, a front view is still created — [Tekla: Define the views to create (2025)](https://support.tekla.com/doc/tekla-structures/2025/dra_selecting_the_views_to_create) (snippet)
- For end views, Tekla also creates an end view from the other end of the main part if there are dimensions at that end. For section views, it "creates the necessary number of views to show all the dimensions" — [Tekla: Define the views to create (2025)](https://support.tekla.com/doc/tekla-structures/2025/dra_selecting_the_views_to_create) (snippet); automatic section view properties are set in two places — [Tekla: automatic section view properties](https://support.tekla.com/doc/tekla-structures/2025/dra_define_automatic_section_view_properties) (snippet)
- View orientation is set by a "Coordinate System" attribute with the options local, model, oriented, horizontal brace, vertical brace and fixed. So orientation is a per-member-type rule, not one global rule — [Tekla: View properties in drawings](https://support.tekla.com/doc/tekla-structures/2021/dra_view_properties) (snippet)
- Layout: "Align end views with main view = Yes" places end and section views next to the main view (projection-aligned). "No" places them "in any available location" (free packing) — [Tekla: location of end views and section views (2018)](https://support.tekla.com/sv/doc/tekla-structures/2018/dra_setting_the_location_of_end_views_and_section_views) (snippet)
- A patent on dimension generation names choosing a suitable drafting view as one of the main difficulties in generative drafting — [US 6918095 "Dimension generation filter and analysis"](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6918095) (snippet)
- One patent describes choosing a drawing rule from the part's feature classification and the drawing's intended use, then applying that rule to set the views (a rule-base keyed on part class) — [US 5692115](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/5692115) (snippet; assignee and date not verified)
- In a drafting system that generates drawings from a 3D model, "dimensions, part reference to parts lists, and weld symbology are automatically created and inserted in the drawing views" while the views are generated, with the views controlled by user-set preferences — [US 7050960 B2](https://patents.google.com/patent/US7050960B2/en) (snippet)
- Manual drafting doctrine, which is what an automatic selector should reproduce: put the object in its best position, choose a front view that shows the longest dimension as its width, then add adjacent views. A view can be dropped when it repeats information or adds no significant contours — [UTM course notes, Orthographic writing](https://mech.utm.my/ardi/wp-content/uploads/sites/74/2018/03/Chapter-04-Orthographic-writing.pdf) (snippet). Three views is the engineering standard because the other views mirror these and add little — [McGill engineering design](https://mcgill.ca/engineeringdesign/node/637) (snippet)
- General CAD tools generate associative orthographic and isometric views from a solid: BricsCAD VIEWBASE ([BricsCAD help](https://help.bricsys.com/en-us/document/bricscad/viewing-your-drawing/generated-drawing-views)) and FreeCAD Orthoviews ([FreeCAD wiki](https://wiki.freecad.org/Drawing_Orthoviews)).
- Rectangle bin packing is intractable, so practical algorithms are heuristic approximations. Jylänki's public-domain C++ reference code accompanies his survey "A Thousand Ways to Pack the Bin". Using it from Python requires Boost.Python bindings; there is no native Python port in that repo — [juj/RectangleBinPack](https://github.com/juj/RectangleBinPack)
- `rectpack` (pip) is a Python collection of heuristic 2D bin-packing algorithms (Skyline, MaxRects, Guillotine) that minimises the number of bins — [secnot/rectpack](https://github.com/secnot/rectpack). I could not confirm that it cites Jylänki. `rectangle-packer` packs rectangles into a minimum-area bounding box — [PyPI rectangle-packer](https://pypi.org/project/rectangle-packer)
- Academic surveys of 2D packing: ["Two-dimensional packing problems: A survey", EJOR 2002](https://unpaywall.org/10.1016%2FS0377-2217%2802%2900123-6) and [2D survey PDF (Univ. Bologna)](https://cris.unibo.it/retrieve/3b6e27f0-0c69-45bd-ba4c-bcb7da43596e/2D-Survey-Rev2.pdf)

### Inferences
- The general CAD view generators (BricsCAD, FreeCAD) generate the views a user asks for. Nothing in their summaries says they decide which views are needed.
- **Main-axis choice for steel:** a beam, column or brace already carries a reference line (start and end points), so its local x-axis is known exactly. Use that axis, not PCA. PCA or an oriented bounding box is a fallback only for plates and loose parts with no reference line, and PCA is unstable when two principal moments are nearly equal, for example square plates.
- **Front view convention:** look along the member's local axis that is normal to the web (strong-axis elevation), with the reference end on the left. The top view looks along the flange normal. Fix the "up" vector by profile type so identical members always draw the same way. This also helps piece-mark stability (section 5).
- **View need as set cover:** list every feature to dimension (hole group, cope, stiffener, end plate, cut). For each feature, record the set of candidate views where it can be dimensioned, meaning its defining plane is parallel to the view plane and it is not fully hidden. Pick the minimum set of views that covers every feature. Greedy set cover is a good-enough approximation and trivial at this size (fewer than 10 candidate views, fewer than 100 features). Always force the front view, add end views when end-plate or cope features appear only there, and add a section only for a feature cluster that no main view covers. This reproduces Tekla's documented "Auto" behaviour.
- **Scaling long members:** a 12 m beam on an A3 sheet at a legible scale cannot fit. Tools address this with "shortened" or broken views, where unfeatured spans are cut out and true dimension values are kept. Implement it by finding x-intervals along the member with no features (gaps between feature x-positions above a threshold) and collapsing them with a break symbol. Dimension values must come from model coordinates, not drawing coordinates.
- **Sheet layout is constrained, not free packing:** end views and sections must stay projection-aligned with the front view, which fixes one coordinate each. A practical approach puts the front view first and then places aligned views in their projection band. Only free detail views go through `rectpack`, MaxRects with best-short-side-fit, inside the remaining space. Then choose the largest standard scale (1:10, 1:15, 1:20 and so on) at which everything fits, by testing each candidate scale in descending order. Each try costs microseconds.
- **Pitfall:** compute view extents including the dimension-tier space (section 3) before packing, or the dimensions will overlap neighbouring views.

### Gaps
- I found no peer-reviewed algorithm for automatic **view selection** for engineering or shop drawings: no scoring of candidate views by feature visibility, and no learned selection. Two searches returned only course notes, vendor docs and patents. The computer-graphics "best viewpoint" literature (viewpoint entropy and similar) was not searched in this session and is aimed at perspective images, not orthographic drawings.
- No source was found on how Tekla or Advance Steel choose the main part of an assembly, or on their exact rules for section placement.
- No source was found on algorithms for shortened (broken) views.

---

## 2. Hidden-line removal and silhouette or crease extraction

### Takeaway
There are two families. **Exact B-rep HLR** (OpenCASCADE `HLRBRep_Algo`, reachable from Python via build123d) gives exact curves split into visible and hidden parts, at higher compute cost. **Polygonal HLR** (`HLRBRep_PolyAlgo`, or mesh-based contour extraction with ray-cast or depth-buffer visibility) is faster but gives faceted output and tessellation artifacts. For steel shop drawings of prismatic members, exact HLR through build123d is the lowest-effort route that produces correct output.

### Cited Findings
- `HLRBRep_Algo` works on the exact B-rep and gives an exact result. `HLRBRep_PolyAlgo` works with a polyhedral simplification of the shape, which cuts computation time but yields polygonal segments. PolyAlgo "compares each edge of the shape to be visualized with each of the triangles produced by the triangulation of the shape, and calculates the visible and the hidden parts of each edge". The shape must already be triangulated. PolyAlgo results are extracted with `HLRBRep_PolyHLRToShape` — [OCCT reference: HLRBRep_PolyAlgo](https://dev.opencascade.org/doc/refman/html/class_h_l_r_b_rep___poly_algo.html); [OCCT 7.8 HLRAlgo](https://dev.opencascade.org/doc/occt-7.8.0/refman/html/classHLRAlgo.html) (snippets)
- The OCCT site navigation lists a separate "Advanced HLR" component — [OCCT modeling algorithms user guide](https://occt3d.com/dev/doc/overview/html/occt_user_guides__modeling_algos.html) (navigation link only; component details and licence not read)
- build123d exposes HLR in Python: `Shape.project_to_viewport(...)` returns lists of visible and hidden edges, and `ExportSVG` writes them to separate layers with different line styles. The technical-drawing tutorial builds a complete dimensioned sheet this way — [build123d Technical Drawing Tutorial](https://build123d.readthedocs.io/en/latest/tech_drawing_tutorial.html); [build123d import/export docs](https://build123d.readthedocs.io/en/v0.11.1/_sources/import_export.rst.txt)
- Internally, build123d's exporter uses `HLRBRep_Algo` with a projector and collects visible and hidden edges from both the sharp-edge and the contour (outline) outputs of the HLR result — [build123d exporters source](https://build123d.readthedocs.io/en/latest/_modules/exporters.html) (snippet)
- Bénard and Hertzmann, *Line Drawings from 3D Models: A Tutorial* (Foundations and Trends in CG and Vision 11(1-2), 2019, 159 pp.), describe in detail the geometry of occluding contours on meshes and smooth surfaces, the algorithms for extracting contours and computing their visibility, and "the trade-offs between different methods" for exact and hardware-accelerated approaches, with implementation tips — [arXiv:1810.01175](https://arxiv.org/abs/1810.01175); [now publishers](https://nowpublishers.com/article/Details/CGV-075)
- Perception research: a 2008 study had artists draw lines from 3D models and evaluated which line types (contours, creases and so on) best predict where artists draw — cited in [The Role of Edges in Line Drawing Perception (arXiv 2101.09376)](https://arxiv.org/pdf/2101.09376) (snippet)

### Inferences
- The separate "Advanced HLR" component may mean the open-source HLR has performance or quality limits, but I did not read what it offers. CadQuery and pythonocc-core also wrap OCCT and probably expose the same HLR classes; this was not checked.
- **Recommended path (B-rep available, for example STEP or IFC with swept solids):** build solids with build123d or OCCT, then call `project_to_viewport` per view. Output is OCCT edges. Polyline-sample them, or keep lines and arcs, for SVG, DXF or PDF output. Classify edge types from the HLR outputs: sharp (visible outline of faces), outline (silhouettes of curved faces such as round HSS and bolt shanks), smooth/sewn (usually suppress these) and isoparameters (suppress).
- **Performance:** exact HLR cost grows superlinearly with edge count, because each edge is tested against the faces that could hide it. A single member with tens of holes is fine. A full assembly with hundreds of modelled bolts, nuts and threads is where it hurts. Standard mitigations:
  1. Do not run HLR on bolts. Draw them symbolically from their axis and diameter, the way shop drawings do anyway.
  2. Strip cosmetic detail (fillets, threads) before HLR.
  3. Run HLR per part with bounding-box culling, so a part can only be hidden by parts in front of it in the view.
  4. Cache HLR results per (part signature, view direction), so identical parts (section 5) reuse projections.
  5. Run views in parallel with `multiprocessing`; OCCT is not safe for shared-state multithreading from Python.
  I did not find benchmark numbers in this session.
- **Mesh-only input (for example triangulated IFC):**
  - Crease edges: edges where adjacent face normals differ by more than a threshold angle, for example `trimesh` `face_adjacency_angles`.
  - Silhouettes: edges shared by one front-facing and one back-facing triangle.
  - Boundary edges: edges with only one face.
  - Visibility: sample points along each edge and test each by ray cast toward the viewer (`trimesh.ray` with Embree), or by a depth buffer rendered offscreen, comparing projected depth plus epsilon.
  - Pitfalls: coplanar triangulation diagonals produce false edges (merge faces by normal first). Tessellated cylinders and holes give either many false creases or none, depending on the threshold. Exact silhouettes on meshes are view-dependent and jagged. Visibility splits edges at sample resolution, not at exact intersection points, and that is the core trade-off Bénard and Hertzmann discuss.
- **Raster-only shortcut:** render an ID buffer and a normal buffer, then extract lines by image edge detection and vectorise. This is robust and fast on GPU, but the vectorised output is not CAD-precise and dimension attachment points must come from the model anyway. It suits previews, not fabrication sheets.
- **Steel-specific shortcut:** most members are extrusions of a known profile along a straight axis. Viewed perpendicular to the axis, the projection is analytic: profile extents become horizontal lines, flange or web edges become hidden lines, and cuts and holes are 2D outlines in the face plane. A hand-written projector per profile family (I, C, L, HSS, plate) is O(features), exact, and avoids general HLR entirely. Dedicated steel detailers probably exploit this, but that is unverified.

### Gaps
- I found no published benchmark comparing `HLRBRep_Algo`, `HLRBRep_PolyAlgo` and mesh or raster HLR on CAD assemblies (time against edge count). The OCCT user-guide HLR section did not load (the page is over 250 kB and was truncated before the HLR section).
- The full Bénard and Hertzmann text (specific crease and visibility pitfalls) was not read; only the abstract was.
- No source covered pythonocc-core HLR usage or Blender Freestyle (mesh line rendering) for engineering output.

---

## 3. Automatic dimensioning

### Takeaway
Academic automatic dimensioning (mechanical CAD) splits into feature or CSG-derived dimension sets, 2D curve-chain methods, knowledge or rule bases, and recent learning or retrieval methods that copy dimension schemes from similar drawings. One patent criticises rules-based auto-dimensioning tools for **over-dimensioning, which causes overlap**. Steel fabrication dimensioning is much more constrained and rule-shaped:
- running (ordinate) dimensions along the member axis from a reference end;
- hole-group chains and gauges;
- secondary-part positions;
- overall length;
- end-cut and cope geometry.
My inference is that a deterministic rule engine in member-local coordinates is the obvious approach. Tekla's documented dimensioning options are a good specification of the rule set.

### Cited Findings
**Steel-practice rule sets (documented tool behaviour)**
- A Tekla dimensioning rule of type "Holes" dimensions the holes of the selected objects. Hole dimensions are merged according to "Combine on one line". The Holes type does not dimension bolts; bolts need integrated dimensioning. Round holes can be dimensioned by centre point or by diameter (diameter is the default). "Do not dimension holes smaller than" defaults to 0, so all holes are dimensioned — [Tekla: Dimensioning rule properties (2026)](https://support.tekla.com/doc/tekla-structures/2026/dra_dimensioning_rule_properties) (snippet)
- Position dimensions in integrated dimensioning: none, from the main part reference line, to bolt holes, or to secondary-part edges. Bolt dimensions locate holes in secondary parts, part dimensions locate secondary-part edges, and "both" covers both. A "Main part bolt position" option dimensions hole locations in the main part — [Tekla: Position dimensions tab (2021)](https://support.tekla.com/doc/tekla-structures/2021/dra_position_dimension_properties_for_singlepart_assembly_and_castunit_drawings) (snippet)
- The Part dimensions tab's "Internal" option shows the main-part shape. Radius dimensions for curved chamfers and round holes in the main part are available only when main-part shape dimensions are on — [Tekla: Part dimensions tab (2021)](https://support.tekla.com/doc/tekla-structures/2021/dra_part_dimensioning_properties_for_singlepart_assembly_and_castunit) (snippet)
- Advanced option `XS_POSITION_DIMENSIONS_FOR_HOLES_IN_SINGLE_SECONDARY_PARTS_IN_ASSEMBLY_DRAWING` defaults to TRUE. In assembly drawings, holes in single secondary parts get position dimensions by default — [Tekla advanced option](https://support.tekla.com/doc/tekla-structures/2022/xs_position_dimensions_for_holes_in_single_secondary_parts_in_assembly_drawing) (snippet)
- A steel detailing vendor markets automatic part and assembly drawings in which an "AI engine" finds the best location for dimensions, alongside a rule-based dimension control system — [Parabuild: automatic shop drawings](https://www.parabuild.com/steel-detailing-results/automatic-shop-drawings/) (vendor claim, no method disclosed)
- A Chinese patent describes a Revit plug-in that computes bolt-hole positions on a 3D steel model and produces dimensioned detail drawings, and claims a whole project's 2D processing drawings in under a minute — [CN116226978B](https://patents.google.com/patent/CN116226978B/en) (snippet; claim, not independently verified)

**Academic and patent methods (general mechanical CAD)**
- Autodesk patent US 11954820 B2, "Graph alignment techniques for dimensioning drawings automatically" (priority 2021-04-01, granted 2024-04-09). The drawing is turned into a graph (nodes are lines, arcs and circles; edges are spatial or semantic relations), and a GNN produces node, view and graph embeddings. The most similar previously dimensioned source drawings are retrieved, and target nodes are aligned to source nodes by bipartite matching (Hungarian). Source dimensions are then copied, with their spacing, orientation and format, onto mapped entities above a similarity threshold. When several source dimensions map to one target entity, the system picks the one with the highest node similarity, or the user chooses — [Google Patents US11954820B2](https://patents.google.com/patent/US11954820B2/en)
- The same patent's critique of existing tools (paraphrased): rules-based auto-dimensioning usually adds all dimensions in a model rather than only those needed for manufacturing, and this over-dimensioning makes extension lines and text overlap — [Google Patents US11954820B2](https://patents.google.com/patent/US11954820B2/en)
- "Intelligent Dimension Annotation in Engineering Drawings" (Applied Sciences, 2025) uses case-based reasoning: retrieve a similar dimensioned case with a KD-tree, align it with an enhanced ICP (MKD-ICP), then transfer the dimensions. Tested on refrigerated-van design drawings, with improved precision and fewer errors reported. The paper says designers still verify completeness manually — [DOAJ record](https://doaj.org/article/de62846fed7a45e0bed16bc963db4e7d); [MDPI full text](https://www.mdpi.com/2076-3417/15/11/5992) (fetch returned 403; findings from search summary)
- Curve-chain method: dimensioning built on 2D contour curve chains linked back to 3D model features, with good robustness reported on examples — [Automated Dimensioning Method of Engineering Drawings for Mechanical Products Based on Curve Chain (TechScience PDF)](https://file.techscience.com/uploads/attached/file/20200723/20200723013201_73553.pdf) (snippet)
- Pro/E-based auto-dimensioning pulls dimension data from part features, **separates dimensioning zones to avoid overlaps** and uses a hash function to place each layer. Applied to CNC gantry milling machine parts — [Scientific.net AMM 610:615](https://www.scientific.net/AMM.610.615) (snippet)
- CSG-derived dimensioning: a theory linking a solid's CSG definition to the dimensions on its drawing — [PolyU: Scheme for automatic dimensioning of CSG defined parts](https://research.polyu.edu.hk/en/publications/scheme-for-automatic-dimensioning-of-csg-defined-parts/) (snippet)
- Knowledge-based: an AI knowledge base plus inference engine for multi-view dimensioning — [OSTI 163237](https://www.osti.gov/biblio/163237) (snippet; affiliation not verified)
- Sheet metal: a bend-model system automatically shows critical dimensions (flange lengths, bend lines) depending on the current viewing angle — [WO1997042608A1](https://patents.google.com/patent/WO1997042608A1/en) (snippet)

### Inferences
- **Coordinate frame:** compute every steel dimension in member-local coordinates: x along the reference line from the reference end, y and z across the section. Choose the reference end by a deterministic rule, for example the lower or left end in the GA, or the end with the most fittings. Fabricators measure from one end with a tape, so running dimensions are measured from that end.
- **Dimension-set generation per view:**
  1. Collect "dimension points" per axis: member ends after cuts, hole centres, secondary-part edges and centrelines, work points, cope corners.
  2. Snap points within a tolerance, for example 0.5 mm, and deduplicate.
  3. Emit, in order:
     - one **running (ordinate) line** of all main-part x positions from the reference end;
     - **chain dimensions** within each hole group (pitch), plus **gauge** across the section;
     - **overall length**;
     - **cope and cut dimensions** (depth and length of cope, cut angle, or bevel as rise and run) in end or section views;
     - **work-point dimensions** for braces: the slope triangle and the distance from the work point to the first hole.
  Each item is a tiny deterministic function (O(n log n) sort of points).
- **Redundancy is intended in steel practice:** running plus chain plus overall closes dimension loops. That is acceptable on shop drawings because all values come from the same model and the redundancy helps the shop. The checker (section 7) should therefore test completeness, meaning every feature is located, not minimality. Mechanical-CAD "no redundant dimensions" rules (GD&T) do not transfer directly.
- **Placement:** stack dimension lines in tiers outside the view outline: short chains nearest, running dimensions next, overall outermost. Assigning chains to tiers without overlap is interval-graph colouring: sort by left end and greedily put each interval in the first tier where it fits, which is optimal for interval graphs and O(n log n). Inside a chain, when a gap's text is wider than the gap, alternate text above and below or move it outside with a leader. For running dimensions, rotate text to vertical at each ordinate, which avoids most collisions.
- **Learning-based methods** (the Autodesk patent, the MDPI CBR paper) assume a corpus of already-dimensioned drawings. They are a later optimisation for house-style matching, not a first implementation.

### Gaps
- No published academic paper was found specifically on automatic dimensioning of **structural steel** shop drawings. The steel-specific sources are vendor documentation, a vendor marketing page and one Chinese patent.
- The MDPI 2025 paper's related-work list and its numerical accuracy figures could not be retrieved (403).
- Exact author lists and years for the curve-chain, Pro/E and OSTI papers were not verified.
- I found no source on how commercial steel tools decide the dimension reference end or format work-point dimensions for braces.

---

## 4. Annotation and label placement and leader routing

### Takeaway
Point-feature label placement is NP-hard in its basic form. The classic empirical study (Christensen, Marks and Shieber) compares greedy, local-search and simulated-annealing methods over discrete candidate positions, proposes two new methods (discrete gradient descent and simulated annealing), and finds that the best choice depends on the available computation time. Which method wins at which budget was not read. For drawings, where part marks sit around a view with leaders, the **boundary (external) labelling** literature has polynomial algorithms for crossing-free leaders.

### Cited Findings
- Christensen, Marks and Shieber, "An Empirical Study of Algorithms for Point-Feature Label Placement" (ACM TOG 14(3), 1995). Point-feature label placement (PFLP) is a combinatorial optimisation problem, and "the basic problem and most interesting variants are NP-hard". Previously reported algorithms either had exponential time or were incomplete. They compare six algorithms (random, greedy, discrete gradient descent, Hirsch, Zoraster, simulated annealing), propose discrete gradient descent and simulated annealing, and identify the best approach as a function of available computation time — [Harvard DASH PDF](https://dash.harvard.edu/bitstream/1/2032678/2/AnEmpiricalStudy.pdf); [MERL TR94-12](https://www.merl.com/publications/docs/TR94-12.pdf) (abstract-level)
- Boundary labelling, by Bekos, Kaufmann, Symvonis and Wolff: labels sit outside an axis-parallel rectangle that contains the point sites, each label connects to its site by a polygonal leader, and leaders must not cross. The algorithms minimise total leader length or, for rectilinear leaders, the number of bends — [Boundary labelling: models and efficient algorithms for rectangular maps (KIT)](https://publikationen.bibliothek.kit.edu/1000001841/1074); [Springer version](https://link.springer.com/content/pdf/10.1007/978-3-540-31843-9_7.pdf)
- Kaufmann's survey "On Map Labeling with Leaders" (LNCS 5760, 2009) presents the boundary-labelling models studied in the literature — [reference via Unpaywall](https://unpaywall.org/10.1007%2F978-3-642-03456-5_20) (citation only)
- Bekos, Niedermann and Nöllenburg (2019) give a survey of external labelling that unifies the taxonomy and reviews more than 50 papers on external labelling — [arXiv 1902.01454](https://arxiv.org/pdf/1902.01454)
- Dimension placement in a CAD context: separating dimensioning zones to avoid overlaps and hash-based layer placement — [Scientific.net AMM 610:615](https://www.scientific.net/AMM.610.615) (snippet)

### Inferences
- **Practical Python recipe:**
  - Give each part mark or annotation 4 to 8 candidate positions around its anchor (Christensen's discrete model).
  - Score each candidate by overlap area with view geometry, dimension lines, other labels and the sheet border; use a `shapely` STRtree for fast intersection queries.
  - Run a greedy pass (highest-priority labels first: main-part mark, then secondary marks, then bolt notes), then a few thousand simulated-annealing moves.
  - Labels that cannot be placed fall back to boundary labels with leaders. Assign them to the nearest free slot on the view's top or bottom margin, sorting sites by x to keep leaders from crossing (the one-sided boundary-labelling case is solvable by ordering).
  For fewer than 100 labels per view this runs in well under a second.
- **Clutter control:**
  - Merge identical labels: "4 x PL10" with one leader and a multi-leader or "TYP" notation.
  - Suppress marks on hidden parts.
  - Drop labels for features already identified by a section view.
  - Put long text (bolt specs, weld notes) in a note block rather than on the view.
- Leaders must also avoid crossing dimension extension lines. Treat placed dimensions (section 3) as fixed obstacles, so dimensions are placed before labels.

### Gaps
- No source was found on label or leader placement **specific to engineering or shop drawings**, or on what commercial steel tools do internally. The Parabuild "AI engine" claim is unexplained.
- I did not verify any Python label-placement library in this session.

---

## 5. Piece-mark numbering (identical part and assembly detection)

### Takeaway
Commercial tools detect identical parts by comparing a **canonical property tuple plus geometry within a length tolerance**, scoped by object type and numbering series, with options to include user attributes and to keep old numbers. Mirrored parts need explicit handling, because volume, area and principal-moment invariants cannot tell mirror pairs apart. A Python implementation should build a canonical, rounded signature in member-local coordinates and hash it, with a tolerance-aware fallback.

### Cited Findings
- Tekla Structures treats parts as identical (same number) when these basic properties match: part geometry, casting direction, numbering series, profile, material, finish and shortening. "You can set the degree of tolerance for part geometry in the Numbering Setup dialog". Parts whose geometry differs within that tolerance are identical "for numbering purposes". Class does not affect numbering. Pop marks and contour marking affect numbering if enabled in the NC export settings. User-defined attributes affect numbering if configured in `objects.inp` — [Trimble help: Identical parts (2025)](https://help.trimble.com/doc/tekla-structures/2025/mod_identical_parts)
- Reasons identical-looking parts get different Tekla numbers: different user-defined attributes, part orientation, contour marking or pop marks, **different vertex counts**, and the "Keep number if possible" setting preserving an old number after modification. The suggested remedy is "Compare to old" — [Tekla: Why identical parts get different part position](https://support.tekla.com/cs/node/135546) (snippet)
- In a Tekla standard-part model, any part prefixes found there are applied to all identical parts found in the project model (a reference library of marks) — [Tekla: Create a standard-part model (2026)](https://support.tekla.com/doc/tekla-structures/2026/mod_creating_a_standard_part_model) (snippet)
- Advance Steel numbering runs in two stages: identical-part detection, then numbering methods. Elements are "individually taken, compared geometrically and then grouped into identical part buckets". Assemblies match if their component elements are geometrically identical and "their position along the main element of the assembly is the same". Objects are compared only with objects of the same type (beams are never compared with plates). Generic properties (plate thickness, section type) are compared first. A configurable length-based tolerance applies: "A very small tolerance will trigger Advance Steel to find apparently identical assemblies as different", and a large one can merge different assemblies. Per-attribute checkboxes (for example Lot or Phase) can make attributes distinguish otherwise identical objects. Numbering can start from any number, and post-numbering methods are optional — [Autodesk: About Numbering Methods (Advance Steel 2022)](https://help.autodesk.com/cloudhelp/2022/ENU/AdvSteel-Numbering/files/GUID-FFB2719F-56F0-4A48-AE5C-003BC65123F0.htm)
- Mirror pairs: a part-comparison patent states that volume, surface area and principal moments of inertia "are incapable of differentiating mirror image parts". It adds cross-sectional centroid locations, which flip sign for mirror pairs; identical parts match on all eleven values — [US 6625607 "Method of comparing parts"](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6625607) (snippet)
- Hash-based grouping of similar shapes: locality-sensitive hashing with random hyperplane projection bins similar shape components into buckets — [US 10890540 "Object identification and comparison"](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10890540) (snippet)
- Learned pose canonicalisation (for scans and partial shapes, not exact CAD identity): ShapeMatcher canonicalises an object in arbitrary pose using affine-invariant features before retrieval — [ShapeMatcher, CVPR 2024](https://openaccess.thecvf.com/content/CVPR2024/papers/Di_ShapeMatcher_Self-Supervised_Joint_Shape_Canonicalization_Segmentation_Retrieval_and_Deformation_CVPR_2024_paper.pdf)
- Shape-signature families used in similarity retrieval: feature-based, spatial-function, shape-histogram, section-image and topological-graph — [Zehtaban thesis, Univ. Stuttgart](https://elib.uni-stuttgart.de/bitstream/11682/12456/1/A%20Framework%20for%20Similarity%20Recognition%20of%20Similarity%20Recognition%20in%20Respect%20to%20PLM%20Optimization_Leila_Zehtaban.pdf) (snippet, headings only)

### Inferences
- **Canonical part signature (exact CAD, not learned):**
  - Fields: (object type, profile designation, material grade, finish, numbering series, cut length, end-cut descriptors at each end, sorted list of features in member-local coordinates).
  - Each feature is (type, x, y, z, size, normal), with lengths rounded to a grid of, for example, 1 mm.
  - Hash the tuple (SHA-1 of a canonical JSON) to get the group key. Grouping is then O(n) with a dict.
- **Orientation canonicalisation:** an extruded member can be flipped end-for-end (x reversed) or rolled 180 degrees about its axis (y and z reversed) and still be the same fabricated piece. Compute the signature under each allowed symmetry of the profile (4 for doubly symmetric I-sections, 2 for channels and angles depending on the axis) and keep the lexicographically smallest. That minimum is the canonical form.
- **Mirror detection:** reflect one transverse axis (z becomes -z) and recompute the canonical signature. If it equals another group's signature and not its own, the two groups are a mirror pair. Shops usually give them distinct marks, often with a related suffix. A self-mirror part (its reflection canonicalises to itself) needs no special mark. Without explicit reflection checks, purely invariant-based hashing will merge mirror pairs, which is the patent's point.
- **Tolerance pitfall:** rounding to a grid splits values that straddle a bin boundary (2999.6 and 3000.4 mm), so they hash differently. Hash on coarse bins, then confirm or merge within each bin's neighbourhood with an explicit tolerance compare (union-find over candidate pairs from adjacent bins). Tolerance merges are not transitive, so chains of near-equal parts can drift. Cap merges by comparing every member to the group's representative, not pairwise. Tekla's "different vertex counts" cause shows that topology-level comparison (raw vertices) is brittle. Compare at feature level, not B-rep vertex level.
- **Assembly marks:** take the main-part signature plus the sorted multiset of (secondary-part mark, pose in main-part local frame rounded) entries. This mirrors Advance Steel's "position along the main element is the same" rule. Apply the same flip and mirror canonicalisation at assembly level.
- **Numbering series and stability:** keep a persistent table from signature to mark. On renumber:
  1. An existing signature keeps its mark ("compare to old").
  2. A new signature gets the next free number in its series (prefix by type: B, C, BR, PL and so on).
  3. Never reuse retired numbers within a job.
  4. When a part changes, either issue a new mark or keep the mark and bump its revision, per shop policy. Tekla's "Keep number if possible" is the second option.
  Sort new parts deterministically, for example by grid location then signature, so a full renumber from scratch is reproducible.

### Gaps
- I found no academic paper on **steel piece-mark numbering** specifically, and no Tekla or Trimble numbering patent surfaced in the searches.
- Tekla's assembly-comparison rules (secondary-part order or pose) and mirrored-part handling were not on the fetched page. Advance Steel's page does not cover mirrors, prefixes or stability across revisions.
- I found no source quantifying typical geometry tolerances used in practice.

---

## 6. Revision tracking: diffing model versions and revision clouds

### Takeaway
Model diffing in open tooling is identifier-based. IfcOpenShell's IfcDiff matches elements by GlobalId and compares attributes and geometry, with relationships optional. Commercial steel tools track per-drawing "out of date" status from model changes and treat revision-table entries and clouds as a separate, configurable step. For a Python pipeline, the robust approach is to make each drawing a pure function of hashed inputs (the piece-mark signatures and settings in section 5). Then "which drawings change" is a hash comparison, and clouds come from a 2D diff of old and new drawing primitives.

### Cited Findings
- IfcDiff (IfcOpenShell, CLI and Python, also a GUI panel in Bonsai, formerly BlenderBIM) compares attributes, type assignments, properties, spatial containers, aggregations and classifications, with IFC-selector filtering and shallow or deep comparison. It writes JSON — [PyPI ifcdiff](https://pypi.org/project/ifcdiff/)
- IfcDiff "assume[s] that the GlobalId of an element in one model is consistent with the same element in another model". By default only attributes and geometry are compared, and relationships must be requested. Geometry is compared by its IFC definition with the new model's precision as tolerance, so the same shape encoded as an extrusion in one file and a mesh in the other counts as a change. It can compare across IFC schema versions — [IfcOpenShell ifcdiff docs (mirror of repo)](https://dev.glassvision.dedyn.io/Glassvision/IfcOpenShell/raw/commit/d24d7816742e77a69d0aa9cf66c3c60c07707827/src/ifcopenshell-python/docs/ifcdiff.rst) (unofficial mirror; check against the official repo)
- Different authoring tools can serialise the same model differently, which makes cross-tool diffs hard. Versions from the same tool are easier to compare — [buildingSMART forum: command-line IFC diff](https://forums.buildingsmart.org/t/is-there-any-command-line-tool-to-diff-two-ifc-models/1252) (snippet)
- Research on IFC version control: "A Parallel IFC Normalization Algorithm for Incremental Storage and Version Control" — [arXiv 2312.14931](https://arxiv.org/pdf/2312.14931) (title only; content not read)
- Advance Steel tracks all model changes since each document was created, knows when a drawing is out of date and moves outdated drawings to a separate Document Manager folder. It can check automatically whether drawings need updating — [Autodesk: Update drawings using the Document Manager](https://help.autodesk.com/cloudhelp/2026/ENU/AdvSteel-Drawings/files/GUID-131878A4-2202-4B95-8A51-EAF6DADB00E1.htm) (snippet)
- A plain update makes the drawing match the model "but the modification will not be indexed in the revision table". Revision indexing is a separate, explicit step — [Autodesk: Keep Track of Changes](https://help.autodesk.com/cloudhelp/2026/ENU/AdvSteel-Drawings/files/GUID-401481AF-1B35-448C-B4E1-2D4DEE8D1297.htm) (snippet)
- Revision clouds are controlled by several options in Management Tools, and defaults vary by installation. Advance Steel 2022 added drawing a revision cloud around objects from which a feature cut or hole pattern was **removed** — [Autodesk: Keep Track of Changes](https://help.autodesk.com/cloudhelp/2026/ENU/AdvSteel-Drawings/files/GUID-401481AF-1B35-448C-B4E1-2D4DEE8D1297.htm); [Advance Steel 2022 what's new (blog)](https://www.autodesk.com/blogs/aec/2021/04/29/whats-new-in-advance-steel-2022-and-public-roadmap-update/) (snippets; exact page for the 2022 feature not confirmed)
- A failure mode of status tracking: Advance Steel's up-to-date status is based on the details and BOM-list status, not on page-header tokens. A material or quantity change visible only in header tokens leaves the drawing "Up to date" until a "Force update" — [Autodesk support article](https://autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/Advance-Steel-Update-drawings-status-in-DM-not-good-when-only-page-header-is-not-up-to-date.html) (snippet)
- Tekla has a "Keep number if possible" numbering setting, which preserves an old number after a part is modified, and a "Compare to old" setting — [Tekla: Why identical parts get different part position](https://support.tekla.com/cs/node/135546) (snippet)

### Inferences
- **Drawing staleness as a hash:** define `drawing_key = hash(mark signature(s), drawing template version, view and dimension settings, title-block data incl. quantity and BOM)`. A drawing changes if and only if its key changes. Including quantity and BOM data in the key avoids the Advance Steel header-token bug above. Computing it is O(parts).
- **Element matching across versions:** GlobalId matching (IfcDiff) works only if the authoring tool keeps GUIDs stable, which is often not true across re-exports or tool changes. Fall back to signature matching (section 5), plus nearest work-point position for parts whose signature changed (to tell "modified" from "deleted and added").
- **Revision clouds:**
  1. Render old and new drawings to the same 2D primitive list (lines, arcs, text), normalised to sheet coordinates.
  2. Symmetric-difference the two sets with a tolerance, via snapped coordinates in a hash set.
  3. Cluster changed primitives (bounding-box union with a gap threshold, or DBSCAN).
  4. Draw a cloud: a scalloped polyline of arcs around each cluster's padded bounding box or convex hull, with a revision triangle tag.
  Include removed primitives, which is the case Advance Steel added in 2022. Pitfall: a layout change (view moved by re-packing) clouds everything. So freeze view positions across revisions unless the view's extent changes, and diff in view-local coordinates.

### Gaps
- No academic paper on automatic revision-cloud placement was found.
- Tekla's mechanism for drawing "modified" status and its cloud automation were not searched in detail.
- The IFC-normalisation paper (arXiv 2312.14931) was not read.

---

## 7. Automated drawing checking

### Takeaway
Academic work checks dimension completeness and redundancy with graph theory, for single views and for multiple views (closed dimension loops are a noted failure case). The concrete formulation I propose below, where a feature is located when a chain of dimensions connects it to a datum in each axis, is my own reading and is not taken from those papers. When drawings are generated from the model, the stronger check is **model-to-drawing reconciliation**: every hole and part in the model has a dimension path or a mark on the drawing, and the BOM table matches a BOM recomputed from the model.

### Cited Findings
- Graph-theory-based checking of missing and redundant dimensions on mechanical drawings, using a geometric and a topological model; the system tests one view at a time — [KoreaScience 1996 (JAKO199611920957341)](https://koreascience.kr/article/JAKO199611920957341.pdf); [IEEE record](https://search.isc.ac/inventory/49/2734649.htm) (snippets)
- "A Method for Completeness Testing of Dimensioning in 2D Drawing" proposes automatic detection of deficient and redundant dimensions across **multiple views**, and notes that earlier completeness tests could fail with multiple closed dimension loops — [Applied Mechanics and Materials 319:351](https://www.sciencegate.app/document/10.4028/www.scientific.net/amm.319.351) (snippet)
- 3D model-based-definition completeness: model dimensions are converted into matrices and dimension chains are extracted to verify the completeness and accuracy of manufacturing information — [Journal of Graphics (sciengine)](https://www.sciengine.com/doi/pdfView/2D77A047D9344567856B42447EC46D4A) (snippet)
- A patent checks whether dimension values exist between straight lines in a drawing, because manual checking of large drawings is hard — [US 5566286 "Method and apparatus for verifying dimensional values of a drawing"](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/5566286) (snippet)
- Further patents, titles only: [US 8087004 "Drawing validation tool"](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8087004); [US 8423325 "Systems, methods, and tools for proofing a computer-aided design object"](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8423325) (content not read)
- Commercial AI drawing checkers scan for missing dimensions, tolerance inconsistencies and standards violations — [Develop3D: NexCAD AI checker](https://develop3d.com/cad/nexcad-launches-ai-checker-to-eliminate-drawing-errors/) (news, vendor claim)
- In a 2025 dimensioning paper, designers still verify completeness manually — [MDPI Applied Sciences 15(11):5992](https://www.mdpi.com/2076-3417/15/11/5992) (snippet)
- Tekla's view logic ties checking to view creation: with a view set to "Off", parts are dimensioned in the remaining views, and "Auto" creates a view if it is needed to show the dimensions — [Tekla: Define the views to create (2025)](https://support.tekla.com/doc/tekla-structures/2025/dra_selecting_the_views_to_create) (snippet)

### Inferences
- Tekla's view logic suggests that completeness is enforced while the drawing is generated, rather than checked afterwards.
- **"Every hole located" check (graph formulation):**
  - For each view and axis (x along the member, y across), build a graph whose nodes are dimension points (snapped coordinates) and whose edges are dimensions (a chain segment or ordinate links two points; an ordinate links a point to the datum).
  - A hole is located in an axis when its centre node connects to the datum node (`networkx.has_path`, or union-find, O(n alpha(n))).
  - A hole is fully located when both of its in-plane axes are satisfied in some view, plus the hole diameter or a bolt callout.
  - Run the same check for secondary-part positions, cope corners and work points.
  - Because the generator (section 3) emits the dimensions, the checker should run on the **emitted drawing objects**, not the generator's intent, to catch placement drops (dimensions removed for overlap).
- **Redundancy check (optional for steel):** cycles in the per-axis graph are closed loops. Flag them as "reference" or allow them by policy rather than treating them as errors (see section 3).
- **BOM-to-model consistency:**
  - Recompute the BOM from the model per drawing: mark, quantity, profile, length, grade, weight.
  - Compare it row by row with the BOM table parsed back from the drawing output.
  - Assert that the sum of quantities over all drawings equals the model part count per mark, that every mark on a view has a BOM row and every BOM row has at least one mark on a view, and that drawing weight totals equal model weight within rounding.
  All of these are set and dictionary comparisons, O(n).
- **Other cheap automatic checks:**
  - No two annotation bounding boxes overlap (shapely).
  - No dimension text overlaps geometry.
  - Every view fits inside the sheet frame.
  - Every hole size matches a bolt or hole spec.
  - Every part on a drawing has a mark.
  - The title-block revision equals the latest revision-table entry.

### Gaps
- No source was found on automated checking **specific to steel shop drawings** (hole location against model, BOM reconciliation), academic or commercial.
- The full texts of the graph-theory and multi-view completeness papers were not read, so their exact algorithms (how they handle loops and multiple views) are unverified.
- The drawing-validation patents (US 8087004, US 8423325) were seen by title only.
