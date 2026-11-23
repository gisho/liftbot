# How commercial steel detailing platforms automate shop drawings, and what their APIs allow

Scope: Tekla Structures (Trimble), Advance Steel (Autodesk), SDS2 (ALLPLAN), plus the status of older or similar tools (bocad, ProSteel, StruCad). Sources are mostly vendor documentation for the 2024-2026 releases. Each older source is marked with its year. Research date: 2026-11-20.

Source-quality note: help.trimble.com returned 403 for several Tekla release-note pages. Where that happened, the claim rests on search-result snippets of the same official page, and that is flagged. Forum and blog material is anecdotal and is labelled as such.

## 1. How the platforms generate drawings: templates, views, dimensioning, marks, cloning, numbering and revisions

### Takeaway
All three platforms number the model by geometric identity, create one drawing per mark from a stored style or template, dimension it by rule view by view, and track whether each drawing is still up to date. Tekla has gone furthest toward matching new drawings against templates, and since 2025 against an organisation's own finished drawings with AI; SDS2 is the closest to "one click auto-details each piecemark".

### Cited Findings

**Tekla Structures: drawing creation and templates**
- Tekla has five drawing types, each with its own API class: `GADrawing` (general arrangement), `AssemblyDrawing`, `CastUnitDrawing`, `SinglePartDrawing` and `MultiDrawing` — [Tekla.Structures.Drawing namespace, 2025](https://developer.tekla.com/doc/tekla-structures/2025/tekla-structures-drawing-47902).
- **Smart create** (fabrication drawings, introduced in 2022) creates drawings from the best-matching drawing template in the current model. If no template matches, it uses the settings applied in the drawing properties dialog. In 2022 it did not search templates for single-part or rebar-assembly objects — [Tekla 2022 release notes: fabrication drawings](https://support.tekla.com/doc/tekla-structures/2022/rel_dra_fabrication_drawings); [Create fabrication drawings, 2025](https://support.tekla.com/doc/tekla-structures/2025/dra_create_fabrication_drawings). These are search-snippet level.
- **Smart create in 2025** can pick the best-matching template or saved settings file for any fabrication drawing type, single-part included. The default "template suggestion" mode matches "based on product geometry and properties". A "Smart create overrides" dialog decides which drawing objects are rebuilt from the template and which come from the applied settings, and admins can ship a standard overrides file — [Fabrication drawings: better, more extensive Smart create results (2025)](https://support.tekla.com/doc/tekla-structures/2025/rel_more_extensive_smart_create_for_fabrication_drawings). This is search-snippet level, because the full page returned 403.
- An optional **Creation review** switch opens a dialog before drawings are created. Without it, drawings are created immediately — [Create fabrication drawings, 2025](https://support.tekla.com/doc/tekla-structures/2025/dra_create_fabrication_drawings).

**Tekla Structures: cloning and the Master Drawing Catalog**
- Cloning makes a new drawing from an existing finished drawing, the "cloning template". The Master Drawing Catalog offers single-part, assembly and cast-unit cloning templates added from Document manager, read from folders set by `XS_CLONING_TEMPLATE_DIRECTORY` — [Clone drawings, 2025](https://support.tekla.com/doc/tekla-structures/2025/dra_cloning_drawings). This is search-snippet level.
- The created drawing takes the template's properties plus the manual edits made on it — [How Tekla Structures applies drawing properties](https://support.tekla.com/cs/node/119303).
- Templates can come from the local model, other models or the cloud — [Clone drawings, 2026](https://support.tekla.com/doc/tekla-structures/2026/dra_cloning_drawings).
- **2024 release:** a "core improvement" to cloning for Smart create and classic cloning gives better section views and better placement of views and dimensions for parts and bolts. "When the model changes, your drawings stay up to date better", and "less adjusting is needed" — [Tekla 2024: more reliable drawing cloning](https://help.trimble.com/doc/tekla-structures/2024/rel_improvements_in_drawing_automation).

**Tekla Structures: AI Cloud Fabrication drawings (Preview in 2025, reworked in 2026)**
- The feature creates new fabrication drawings by cloning from finalized drawings of previous projects, uploaded to a cloud collection owned by the company account. "AI helps you create your cloud collections and picks the best-matching template to clone a new drawing from." It needs an internet connection and a suitable licence — [Create fabrication drawings using AI and cloud collections (Preview)](https://support.tekla.com/doc/tekla-structures/2025/dra_create_fabrication_drawings_cloud_ai); [AI Cloud Fabrication drawings release note 2025](https://support.tekla.com/doc/tekla-structures/2025/rel_dra_create_ai_cloud_fabrication_drawings). This is search-snippet level.
- **2025 limitations:** no GA drawings or multidrawings, and single-part drawings cannot use the AI or cloud collections — [same 2025 page](https://support.tekla.com/doc/tekla-structures/2025/dra_create_fabrication_drawings_cloud_ai).
- **2026:** a new AI model with a "human-in-the-loop" step, a template preview showing the top three AI-suggested matches, and section views that can be associated with objects so they survive cloning and model updates — [New in AI Cloud Fabrication drawings (2026)](https://support.tekla.com/doc/tekla-structures/2026/rel_dra_new_in_ai_cloud_fabrication_drawings).
- The feature was also announced in Trimble's 2025 release press release — [Trimble press release, 12 Mar 2025](https://news.trimble.com/2025-03-12-Trimble-Expands-Connected-Workflows-in-Tekla-Structures-2025).

**Tekla Structures: automatic dimensioning**
- "In single-part, assembly and cast unit drawings automatic dimensions are set view by view." In GA drawings they are set for the whole drawing — [Define dimensioning, 2026](https://help.trimble.com/doc/tekla-structures/2026/dra_dimensions).
- Two mechanisms coexist. The traditional **Integrated dimensioning** is set in the Dimensioning dialog. **Dimensioning rule properties** drive rule-based creation, with view-level "Filter dimensions" types that need a view filter — [Define dimensioning, 2026](https://help.trimble.com/doc/tekla-structures/2026/dra_dimensions); [Add automatic view-level dimensions, 2025](https://support.tekla.com/doc/tekla-structures/2025/dra_add_automatice_view_level_dimensions).
- Dimensioning has object-specific settings for plates, profiles (a "dimension planes" table), unfolded parts and bolts. Minimum and maximum bolt-position dimensions are off by default and need an advanced option. Dual dimensions can be created automatically — [Define dimensioning, 2026](https://help.trimble.com/doc/tekla-structures/2026/dra_dimensions).

**Tekla Structures: numbering (marks) and compare rules**
- Numbering settings live under Drawings & reports > Numbering settings. Changes "should be done early in the project, before creating any drawings or reports". The user defines which part properties affect numbering, and "default settings work in most cases" — [Adjust the numbering settings, 2025](https://help.trimble.com/doc/tekla-structures/2025/mod_adjusting_numbering_settings).
- Optional compare criteria are: holes (only if created with the Bolt command), part name, beam orientation, column orientation and assembly name — [Define what affects numbering, 2025](https://support.tekla.com/doc/tekla-structures/2025/mod_what_affects_numbering).
- Orientation is a common reason identical parts get split into different marks, because vertical parts are treated as columns. `XS_EXCLUDED_PARTS_IN_ORIENTATIONAL_NUMBERING` exempts named parts — [Why identical parts get different part position](https://support.tekla.com/cs/node/135546); [XS_EXCLUDED_PARTS_IN_ORIENTATIONAL_NUMBERING, 2026](https://support.tekla.com/fi/doc/tekla-structures/2026/xs_excluded_parts_in_orientational_numbering).
- **Numbering preview (2025)** lets the user accept or reject proposed numbers before they apply — [Numbering preview and other numbering improvements, 2025](https://support.tekla.com/doc/tekla-structures/2025/rel_numbering_improvements).
- To follow model changes, the docs advise setting new and modified parts to **"Compare to old"** in the Numbering settings. A numbering history log shows what was renumbered — [Update drawings when the model changes, 2025](https://support.tekla.com/doc/tekla-structures/2025/dra_updating_drawings_when_the_model_changes).
- If numbering is out of date when a drawing is created, Tekla asks the user to number first. `XS_USE_NUMBER_SELECTED_FOR_DRAWING_CREATION_AND_UPDATE` limits that to the selected objects' series — [XS_USE_NUMBER_SELECTED..., 2025](https://support.tekla.com/doc/tekla-structures/2025/xs_use_number_selected_for_drawing_creation_and_update).

**Tekla Structures: drawing up-to-date states**
- The `DrawingUpToDateStatus` enumeration has 15 states:
  - DrawingIsUpToDate
  - PartsWereModified
  - DrawingIsUpToDateButMayNeedChecking
  - IncludedDrawingModified
  - OriginalPartDeleted
  - AllPartsDeleted
  - NumberOfPartsInNumberingSeriesIncreased
  - NumberOfPartsInNumberingSeriesDecreased
  - DrawingWasCloned
  - DrawingWasUpdated
  - CopiedViewChanged
  - DrawingWasSplitted ("cloned during numbering")
  - MovedViewDeleted
  - MovedViewLabelChanged
  - DrawingWasClonedFromCloud

  Source: [DrawingUpToDateStatus Enumeration, 2024](https://developer.tekla.com/doc/tekla-structures/2024/drawing-date-status-enumeration-23505).
- Document manager shows these flags. "Select objects" highlights the affected parts, and flagged drawings can be updated — [Update drawings when the model changes, 2025](https://support.tekla.com/doc/tekla-structures/2025/dra_updating_drawings_when_the_model_changes).

**Advance Steel: drawing styles**
- Drawing styles are the templates that control a drawing's layout. They are stored in database libraries and edited in the Drawing Style Manager. Editing a shared sub-style changes every style that uses it — [About the Drawing Style Manager, 2026](https://help.autodesk.com/cloudhelp/2026/ENU/AdvSteel-Drawings/files/GUID-F76C2725-A748-4425-97E6-3CB68A77AE66.htm).
- The predefined styles differ by installation and country — [Drawing Styles, 2022](https://help.autodesk.com/cloudhelp/2022/ENU/AdvSteel-Intro/files/GUID-19855597-A7C0-497A-94B0-7C3FD4B1DD6D.htm).

**Advance Steel: drawing processes**
- A drawing process is "an advanced rule that selects objects from the model and details them using pre-configured drawing styles". It covers part selection, sorting (by element-property tokens), the drawing styles, detail arrangement on the sheet and rules for attaching new sheets. It can batch-create drawings and "automatically number and scale the drawings to fit" — [Drawing Processes, 2021](https://help.autodesk.com/cloudhelp/2021/ENU/AdvSteel-Drawings/files/GUID-56DE7871-F31D-4C59-9758-0F3E4708CAAC.htm).
- Scale fitting prefers the style's scale if the process allows it. Otherwise it tries alternative scales, smaller each time, "until the view fits the page" — [Example: Create and Customize a Drawing Process, 2026](https://help.autodesk.com/cloudhelp/2026/ENU/AdvSteel-Drawings/files/GUID-D04E0358-FEF2-48BF-B197-CED9987AB2C3.htm). This is search-snippet level.
- A **camera** object sets the location, angle and depth of a view, so automatic detail drawings of an arbitrary region (for example a connection) can be created — [Create a Camera in the Model, 2022](https://help.autodesk.com/cloudhelp/2022/ENU/AdvSteel-3Dmodeling/files/GUID-AF62BE76-A6D1-42D0-AC82-FC334C5A1590.htm).

**Advance Steel: numbering**
- Numbering is purely geometric. "Advance Steel checks each element from a purely geometric point of view, and groups them to result in groups of identical parts" — [About Numbering, 2022](https://help.autodesk.com/cloudhelp/2022/ENU/AdvSteel-Numbering/files/GUID-AA460BE5-11DA-4E18-B878-3E878F880787.htm).
- Each object has two marks, a single-part mark and an assembly mark. The biggest part of an assembly is the main part and carries the assembly mark. Prefixes are configurable separately for single and main parts — [About Numbering, 2022](https://help.autodesk.com/cloudhelp/2022/ENU/AdvSteel-Numbering/files/GUID-AA460BE5-11DA-4E18-B878-3E878F880787.htm); [About Numbering Methods, 2022](https://help.autodesk.com/cloudhelp/2022/ENU/AdvSteel-Numbering/files/GUID-FFB2719F-56F0-4A48-AE5C-003BC65123F0.htm).

**Advance Steel: Document Manager and revisions**
- Advance Steel "is able to track all changes in a model since document creation and knows when a drawing ... is out of date". Outdated documents go into a separate folder of the Document Manager — [Keep Track of Changes, 2026](https://help.autodesk.com/cloudhelp/2026/ENU/AdvSteel-Drawings/files/GUID-401481AF-1B35-448C-B4E1-2D4DEE8D1297.htm).
- **Force update** refreshes the drawing without recording a revision. **Update revision** records it in the revision table, and the previous revision is moved to a Backup folder under Project\Details — [Update drawings using the Document Manager, 2026](https://help.autodesk.com/cloudhelp/2026/ENU/AdvSteel-Drawings/files/GUID-131878A4-2202-4B95-8A51-EAF6DADB00E1.htm).
- **Known gap:** if only page-header tokens such as material or quantity are out of date, the drawing can wrongly stay "Up to date". The workaround is Force update — [Autodesk support article](https://autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/Advance-Steel-Update-drawings-status-in-DM-not-good-when-only-page-header-is-not-up-to-date.html).
- A forum user reports that a batch revision update sometimes updated only one of the selected drawings — [Autodesk forum thread](https://forums.autodesk.com/t5/advance-steel-forum/new-revision-in-the-document-manager/td-p/12533416).

**SDS2: automatic detailing**
- "Automatic detailing" draws member details, submaterial details and erection views without manual line work. *Detail Members* auto-details the selected members, and each member detail represents all members with the same piecemark. Members must pass *Process and Create Solids* first. Joists are not auto-detailed — [SDS2 Automatic Detailing](https://techsupport.sds2.com/main/Topics/ov_adetl.htm); [Detail Members](https://techsupport.sds2.com/main/Utilities/dtl_mems.htm).
- **Templates:** detailing templates are "Python-based text files called templates" in the job's `fabs` folder. There is a default set plus a set per fabricator, and the fabricator's template wins on name collisions. Templates exist for beams, columns, vertical and horizontal braces, group members and submaterials. Templated detailing "takes longer but can save cleanup time" — [SDS2 Automatic Detailing](https://techsupport.sds2.com/main/Topics/ov_adetl.htm).
- **Piecemarks:** new members get "the lowest available number" for their type prefix. Alike submaterials share a minor mark. "Break submaterial marks apart by sequence" forces different marks per erection sequence — [SDS2 Automatic Detailing](https://techsupport.sds2.com/main/Topics/ov_adetl.htm).
- **Change tracking:**
  - New members, or quantity changes on a shared piecemark, are "marked for detailing".
  - If one member of a shared-mark group changes, it gets a new piecemark and the others are re-marked for detailing.
  - A "Detail Complete" flag locks a detail against regeneration.
  - User annotations are kept when a detail is regenerated.
  - Erection views update labels and outlines automatically.

  Source: [SDS2 Automatic Detailing](https://techsupport.sds2.com/main/Topics/ov_adetl.htm).
- **SDS2 2026** adds batch editing of revision charts across sheets. It also adds connection "grouping" that consolidates similar connections and flags a representative controlling example — [AECbytes sponsored article on SDS2 2026 (promotional)](https://aecbytes.com/sponsored/2025/SDS2-2026.html).

**Other and older platforms: current status**
- **SDS2 ownership:** SDS2 is now sold as "SDS2 by ALLPLAN", in the Nemetschek group — [Nemetschek: SDS2 by ALLPLAN](https://relaunch.nemetschek.com/products/sds2); [ALLPLAN steel detailing and fabrication](https://www.allplan.com/industry-solutions/steel-detailing-fabrication/).
- **bocad:** AVEVA bought the bocad group in May 2012 and planned to keep developing it from offices in Bochum, Germany and Ocquier, Belgium — [AECCafe: AVEVA acquires Bocad](https://aeccafe.com/nbc/articles/1/1092037/AVEVA-acquires-Bocad). This is search-snippet level. AVEVA has since retired "AVEVA E3D Structural Design (formerly AVEVA Bocad)". The page gives no end-of-sale or end-of-life dates and no migration path — [AVEVA retirement notice](https://engage.aveva.com/e3d-structural-design-product-retirement.html). AVEVA has also retired FabTrol, a fabrication MIS — [AVEVA FabTrol retirement](https://engage.aveva.com/fabtrol-product-retirement.html).
- **StruCad:** an article dated 28 Dec 2011 reports that Trimble signed a definitive agreement to buy the StruCad and StruEngineer business from AceCad, with closing expected in Q1 2012 — [Digital Engineering 24/7](https://digitalengineering247.com/article/trimble-to-acquire-strucad-business-from-acecad-software). Tekla has published material encouraging StruCad users to switch — [Tekla: switching from StruCad](https://tekla.com/resources/news/taking-advantage-on-switching-from-strucad-to-tekla-software).
- **ProSteel:** a Bentley product. In 2008 Bentley bought Struc-Soft, its North American reseller since 2000 — [Digital Engineering 24/7: Bentley acquires Struc-Soft (2008)](https://www.digitalengineering247.com/article/bentley-acquires-struc-soft-inc/news). Bentley still has a ProSteel product page — [Bentley ProSteel](https://www.bentley.com/en/products/prosteel/). How it relates to Bentley's ProStructures was not checked.

### Inferences
- **The core loop is the same everywhere and is worth imitating directly:**
  1. Geometric identity numbering with configurable criteria such as holes, name and orientation.
  2. One drawing per mark.
  3. Drawing build = (selection rule) x (style or template) x (sheet layout and scale-fit rule).
  4. A per-drawing status enum computed by diffing the current numbered model against the snapshot taken at the last update.

  Tekla's 15-state enum is a ready-made spec for that status field.
- **Industry practice is "clone from a good drawing", not "generate from scratch".** Tekla's whole roadmap is cloning: master drawing catalog, then Smart create template suggestion, then AI cloud template matching. A Python pipeline could store "golden" drawings per product archetype and retarget them, rather than rely only on rule-based dimensioning.
- **SDS2's Python-based detailing templates show that scripted per-member-type layout is commercially viable.** It is the closest analogue to a Python pipeline.

### Gaps
- I could not read Tekla's full "dimensioning rules" documentation: the rule types, how rules are prioritised, and when rule-based dimensioning arrived relative to Integrated dimensioning. Only the 2026 overview page was accessible.
- No source found on mark placement algorithms (collision avoidance, merging marks, leader placement) in any of the three tools beyond API class names.
- The AI Cloud Fabrication drawings licence tier is not confirmed. A search snippet said Diamond, but I could not verify it on an official page.
- Advance Steel's full list of numbering compare criteria, and its "standard part" handling, were not retrieved.
- No current details on ProSteel/ProStructures drawing automation or its API were retrieved.
- Tekla's revision marks, change clouds and change symbols on drawings were not covered.

## 2. What share of drawings come out ready without manual cleanup, and how much cleanup is typical

### Takeaway
I found no reliable figure for the share of drawings that come out ready: no vendor percentage, survey or benchmark, only qualitative claims such as Tekla's "less adjusting is needed". User reports say tuned settings reduce editing but never remove it, and most manual work remains on GA and erection drawings and on cleaning up again after model changes.

### Cited Findings
- **Tekla (vendor, 2024):** improved cloning means "less adjusting is needed" and users "automatically get more correct results". No figure is given — [Tekla 2024 release note](https://help.trimble.com/doc/tekla-structures/2024/rel_improvements_in_drawing_automation).
- **SDS2 (vendor documentation):** templated detailing "takes longer but can save cleanup time". No figure is given — [SDS2 Automatic Detailing](https://techsupport.sds2.com/main/Topics/ov_adetl.htm).
- **SDS2 2026 (sponsored article):** claims connection reports and submittal documentation "in minutes". It makes no claim about the share of drawings that need no editing — [AECbytes sponsored](https://aecbytes.com/sponsored/2025/SDS2-2026.html).
- **User report, Autodesk forum (older thread, undated in snippet):**
  - Advance Steel drawings are good once a detailer sets up custom drawing styles.
  - SDS2 gave the best drawings out of the box.
  - Manual work is still expected on GA and erection drawings.

  Source: [Autodesk forum: Moving From Tekla to Advance Steel, p.3](https://forums.autodesk.com/t5/advance-steel-forum/moving-from-tekla-to-advance-steel/td-p/6228244/page/3). This is search-snippet level and anecdotal.
- **User report, Steel-Detail mailing list:** tweaking settings cuts editing time but won't eliminate it. Cleaning up and redoing drawings after changes is the most tedious part of the job — [Steel-Detail@groups.io thread](https://groups.io/g/Steel-Detail/topic/steel_detail_x_steel/44778017). This is search-snippet level and anecdotal.
- **User report, Eng-Tips (old thread):** one commenter says Tekla can be programmed, via custom components, to generate complete drawings from basic input. No hour figures are given — [Eng-Tips thread](https://www.eng-tips.com/threads/is-it-common-for-american-steel-fabricators-not-to-draw-to-scale.286807/page-2).
- **Marketing pages:** detailing-service blogs describe Tekla as automating drawing creation, while noting that drawings "must still be reviewed carefully before issuance" — [Simsona guide](https://www.simsona.com/tekla-structures-for-steel-detailers-a-complete-guide/). These are not measured data.
- **Advance Steel status bug:** drawings whose page header alone is stale can show "Up to date". This is a concrete example of a manual check still being needed — [Autodesk support article](https://autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/Advance-Steel-Update-drawings-status-in-DM-not-good-when-only-page-header-is-not-up-to-date.html).

### Inferences
- **The commercial state of the art is "auto-generate, then a human reviews and cleans every sheet".** Tekla's 2026 AI feature explicitly adds a "human-in-the-loop" step, which supports this ([2026 release note](https://support.tekla.com/doc/tekla-structures/2026/rel_dra_new_in_ai_cloud_fabrication_drawings)).
- **A Python pipeline's realistic target is to reduce cleanup, not to reach zero touch.** It should measure cleanup itself, for example edits per sheet, because no industry baseline exists to compare against.
- **GA and erection drawings are the least automatable.** This rests on the forum reports above. No source ranked single-part against assembly drawings.

### Gaps
- No vendor percentage, survey or benchmark of "drawings issued without edits" or "minutes of cleanup per drawing" was found for Tekla, Advance Steel or SDS2.
- No Modern Steel Construction or The Fabricator article quantifying cleanup was found in searches.
- The Tekla discussion forum, likely the richest source, was not searched because it is probably login-gated.

## 3. APIs and exchange formats: what can be automated from outside, and limits of importing a foreign model

### Takeaway
Tekla has the richest documented drawing API (.NET, creating drawings, views, dimensions and marks), but it needs a running desktop session. In the sources checked, Advance Steel's drawing hooks were thin, and SDS2's API documents detailing templates and reports but no detailing call. SDS2's import of IFC, CIS/2 or SDNF as editable members that then get connection design is the most direct documented route from a foreign model to drawings (cost unknown), while Tekla's IFC conversion drops bolts and welds.

### Cited Findings

**Tekla Open API (.NET)**
- `DrawingHandler` "initializes the interface from a .NET application to Tekla Structures". It gets the active drawing, enumerates drawings and creates new ones. The namespace also contains:
  - **Drawing types:** `GADrawing`, `AssemblyDrawing`, `SinglePartDrawing`, `CastUnitDrawing`, `MultiDrawing`.
  - **Views and dimensions:** `View`/`ContainerView`, `StraightDimensionSet`, `AngleDimension`, `RadiusDimension`, curved dimensions.
  - **Marks and annotation:** `Mark`/`MarkSet`, `SectionMark`, `DetailMark`, `LevelMark`, `Text`, `LeaderLine`.
  - **Graphics and inserts:** `Line`, `Polygon`, `Cloud`, `DwgObject`, `Image`.
  - **Model-linked representations:** `Part`, `Bolt`, `Weld`, `WeldMark`, `Connection`, `Grid`.
  - **Plug-in support:** drawing `Plugin` and `PluginPickerInput`, for running drawing plug-ins without user picks.
  - **Events:** inserted, deleted, updated and status changed.

  Source: [Tekla.Structures.Drawing namespace, 2025](https://developer.tekla.com/doc/tekla-structures/2025/tekla-structures-drawing-47902).
- `AssemblyDrawing(Identifier)` makes "a new assembly drawing with standard attributes", and `Insert()` returns true on success — [AssemblyDrawing class, 2025](https://developer.tekla.com/doc/tekla-structures/2025/assembly-drawing-class-47989); [AssemblyDrawing.Insert, 2025](https://developer.tekla.com/doc/tekla-structures/2025/insert-method-47999).
- The documented pattern is: create a drawing, `Insert()`, `SetActiveDrawing`, add views. The API connection needs Tekla Structures running with a model open — [DrawingHandler class, 2026](https://developer.tekla.com/doc/tekla-structures/2026/drawing-handler-class-67403). This is search-snippet level.
- `StraightDimensionSetHandler.CreateDimensionSet(view, points, upDirection, distance)` places the dimension line at a distance in paper millimetres and returns null on failure — [CreateDimensionSet, 2026](https://developer.tekla.com/doc/tekla-structures/2026/create-dimension-set-method-view-base-point-list-vector-double-69095).
- Official samples (the TSOpenAPIExamples package) create angle, radius, straight, curved-radial and curved-orthogonal dimensions — [Code example: create different dimensions](https://developer.tekla.com/documentation/code-example-create-different-dimensions); [Drawing code examples](https://developer.tekla.com/documentation/drawing-code-examples).
- Drawing status is readable through the `DrawingUpToDateStatus` enum — [DrawingUpToDateStatus, 2024](https://developer.tekla.com/doc/tekla-structures/2024/drawing-date-status-enumeration-23505).

**Tekla exchange formats and IFC conversion**
- Tekla lists IFC, DSTV, SDNF, DGN, DXF, DWG, IGES and STEP among its principal formats, with CIS/2 and SDNF entries in its compatibility tables — [Tekla data exchange formats, 2024](https://support.tekla.com/doc/tekla-structures/2024/int_compatible_software).
- MIS lists can be exported in DSTV format — [Export MIS list, 2025](https://support.tekla.com/doc/tekla-structures/2025/int_exporting_mis_list).
- **IFC to native conversion (2026):**
  - It converts "most linear IFC reference objects such as beams, columns, braces, plates, slabs, footings, and walls", covering IfcBeam, IfcColumn, IfcMember, IfcPlate, IfcDiscreteAccessory and others.
  - "Bolts, reinforcement, or welds cannot be converted to native Tekla Structures objects."
  - IFC2x3 needs the Coordination View 2.0 base to get native profiles; otherwise the result is "items". IFC4 is supported from 2026.
  - Profiles are mapped by name or by dimensions, with fallback. Arbitrary profiles are shape-matched or created as new. B-rep becomes items.
  - Objects are converted through the conversion change list, not automatically.
  - Other limits: no profile offset; special profiles such as WQ or Deltabeam convert incorrectly; chamfers may be wrong; parts may rotate wrongly without parametric profile data.

  Source: [Convert IFC objects into native Tekla Structures objects, 2026](https://help.trimble.com/doc/tekla-structures/2026/int_conversion_management); [Enhanced IFC interoperability, 2026](https://support.tekla.com/doc/tekla-structures/2026/rel_int_enhanced_ifc_interoperability).
- STEP and IGES reference models cannot be converted at all — [Convert IFC objects, 2025](https://support.tekla.com/doc/tekla-structures/2025/int_conversion_management). This is search-snippet level.
- Users report that conversion adds duplicate profiles to the catalog — [Tekla support article](https://support.tekla.com/article/when-converting-ifc-objects-to-native-tekla-structures-objects-a-new-profile-is-added-to-the).

**Advance Steel .NET/COM API and Dynamo**
- The 2022 API added detailing hooks:
  - `Camera.SetObjectsFilteredForDetailing`, which "sets the camera objects to be detailed".
  - `ModelViewObject` methods for model views with the "Create Automatic drawings" flag set.
  - `DwgManager.IsCurrentDWGDerived`, which tells whether the current DWG is a detail drawing.
  - A changed signature for `KernelServices.RunBOMProcess`.
  - No API items for drawing styles, drawing processes or numbering were listed.

  Source: [Advance Steel 2022 .NET and COM API Changes](https://help.autodesk.com/cloudhelp/2022/ESP/AdvSteel-Developers/files/GUID-309B2ACB-5CD4-4B91-98B7-D00F2026BBD7.htm).
- An Autodesk forum answer says there is no Advance Steel API for processing drawing objects and suggests the AutoCAD API instead, since output drawings are DWGs — [Autodesk forum thread](https://forums.autodesk.com/t5/advance-steel-forum/is-it-possible-to-change-output-drawings-througth-advance-steel/m-p/10060679). The thread is older and the snippet is undated.
- The API supports creating joints programmatically — [Walkthrough: Joints (2016)](https://help.autodesk.com/cloudhelp/2016/ENU/AdvSteel-API/files/GUID-5CA79054-7065-40E8-8DC7-7187B5E1A643.htm).
- **Dynamo for Advance Steel** is open source (`DynamoDS/Dynamo-AdvanceSteel`). Its current prerequisites are Advance Steel 2025, Dynamo Core 3.0.3 and .NET 8 — [ecosyste.ms listing of the repo](https://awesome.ecosyste.ms/projects/github.com%2Fdynamods%2Fdynamo-advance-steel). Autodesk added about 40 nodes in 2023 — [New Nodes, Advance Steel 2023](https://help.autodesk.com/cloudhelp/2023/ENU/AdvSteel-WhatsNew/files/GUID-D206C892-FE82-4E95-9B29-AFB59574A9CF.htm).
- The Dynamo documentation found covers modelling, not drawing creation — [Create a Straight Beam (2017)](https://help.autodesk.com/cloudhelp/2017/ENU/AdvSteel-3Dmodeling/files/GUID-93E0372A-4E57-47C7-A135-3754B0A98D0A.htm). I could not check the repo's node list for drawing or camera nodes, because the fetch returned 404.

**SDS2 Python API and imports**
- SDS2's API "provides an interface for different applications to interact with the model in SDS2". It "supports Python applications and plugins for":
  - parametric modeling, parametrics and commands;
  - custom members, components and materials;
  - "Automated reports for IFC, CNC, KISS, RFIs, Drawing, Design Calcs, and more";
  - detailing templates.

  The page does not mention annotation, piecemark numbering, triggering detailing, or running without the GUI — [SDS2 Open API page](https://sds2.com/open-api/).
- **There are two SDS2 APIs.** The same page links a versioned .NET API reference for every release from 2021 to 2027 (for example [SDS2 .NET API 2026](https://developer.sds2.com/2026/net/api/index.html)) and NuGet packages ([SDS2-ALLPLAN on NuGet](https://www.nuget.org/profiles/SDS2-ALLPLAN)). The online Python API reference is only listed for 2016 and 2017 ([SDS2 Parametric API 2017](https://developer.sds2.com/2017/index.html)). The .NET reference itself was not read.
- Python plugins are packages placed in specific directories — [plugins folder](https://techsupport.sds2.com/sds2_2023/Topics/plugins.htm).
- Parametrics are mainly a modelling API. A parametric that adds or modifies materials cannot run in a review station — [Python and Parametrics Q&A](https://techsupport.sds2.com/main/Topics/prm_intro.htm).
- In the sources checked, member detailing is started from the GUI through *Detail Members*. I found no API call that triggers it — [SDS2 Automatic Detailing](https://techsupport.sds2.com/main/Topics/ov_adetl.htm).
- **Import Model:**
  - CIS/2, IFC2x3 and SDNF 2.0/3.0 create editable members. "Import Model creates editable members when the neutral file format is IFC or CIS/2 or SDNF."
  - DGN, DWG, IGES and STEP come in as reference only.
  - Imported members "can receive connection design".
  - Unrecognised IFC materials can be mapped interactively or imported as "legacy miscellaneous members", which cannot get connection design.
  - Options control whether IFC connection material and fasteners are imported. With them off, connection design must create the connections.

  Source: [SDS2 Import Model](https://techsupport.sds2.com/main/Import/dsgnmain.htm).
- SDS2 exports KISS (with a KISS licence) and has documented data exchange with Tekla PowerFab — [SDS2 KISS Export](https://techsupport.sds2.com/main/Export/kiss_exp.htm); [SDS2 and Tekla PowerFab best practices](https://techsupport.sds2.com/main/Export/teklabestprac.htm).
- **Do not confuse the two Python APIs.** ALLPLAN's PythonParts API is separate from the SDS2 Python API — [Allplan forum: SDS2 python](https://campus.allplan.com/ch_de/forum/themen/topic/topics/pythonparts/sds2-python.html).

**Trimble Connect / Tekla Model Sharing**
- Tekla Model Sharing and Trimble Connect Business Premium are bundled even in the cheapest (Carbon) Tekla tier — [Tekla Structures product page](https://www.tekla.com/ae/products/tekla-structures).
- A Tekla Warehouse extension publishes drawing annotations to the Trimble Connect 3D web viewer (2021) — [Tekla: Drawing annotations in Trimble Connect](https://tekla.com/resources/steel/drawing-annotations-in-trimble-connect-3d-web-viewer).

### Inferences
- **Integration option A (SDS2), the most direct documented route:** a Python pipeline that already has member-level geometry (profiles, work points, sections) could export IFC2x3, CIS/2 or SDNF into SDS2. SDS2 would then design the connections and auto-detail per piecemark, using its own connection logic and drawing engine. The cost is an SDS2 seat (price not public) and, as far as the sources checked show, an operator who starts detailing from the GUI. The 2021-2027 .NET API reference, which I did not read, may change that.
- **Option B (Tekla):** import IFC, convert to native parts, run AutoConnection, then run the Open API or Smart create. This works for members and plates. Bolts and welds from the source model are lost and must be regenerated by Tekla components.
- **Both routes appear to need a desktop app running.** Tekla documents that its API needs a running session and model. No headless or cloud drawing-generation API was found for any of the three tools in the sources checked. If that holds, a fully server-side pipeline cannot hand drawing generation to these tools without automating a desktop.
- **Advance Steel looked like the weakest drawing-automation target from outside.** In the sources checked, which date from 2022 or earlier, drawing control goes through cameras, processes and styles inside the product, and post-editing goes through the AutoCAD DWG API.
- **What to imitate from the APIs:** Tekla's object model (Drawing to View to DimensionSet, Mark, LeaderLine; a placing strategy per object; status events) is a reasonable schema for a Python drawing layer.

### Gaps
- Licensing for the Tekla Open API was not confirmed: whether it is free, and which tier it needs. Production drawings need the Diamond tier according to the product page.
- No documentation found for a REST or cloud API that creates Tekla drawings. The capabilities of the Trimble Connect APIs for drawings were not researched.
- KSS file support in Tekla and Advance Steel, and CIS/2 and SDNF in Advance Steel, were not confirmed by a retrieved source.
- Whether IFC-converted Tekla parts number and draw exactly like natively modelled ones is not stated in the documentation.
- I did not read the SDS2 .NET API reference (2021-2027), so whether it covers detailing, drawing or annotation objects is unknown. The online Python reference stops at 2017.
- The Advance Steel API evidence is from 2022 and older. The 2024-2026 developer docs and the Dynamo node list were not checked.
- Advance Steel's IFC import, and whether it converts IFC to native steel objects, was not researched.

## 4. Third-party drawing-automation add-ons, services, newer players and pricing

### Takeaway
Drawing-automation add-ons are few and mostly vendor-adjacent (Tekla Warehouse extensions, GRAITEC STEEL), and newer players target mechanical 2D-from-3D or AI-assisted detailing services rather than a steel shop-drawing SaaS. One regional Tekla page lists $1,150, $3,806 or $7,365 a year by tier, with production drawings only in the top tier; Advance Steel figures conflict between $1,690 and $2,450 a year; no SDS2 price was found.

### Cited Findings
- **Tekla subscription tiers (UAE regional page, USD, plus VAT):**
  - Carbon, $1,150 per year: viewing and collaboration, including Trimble Connect Business Premium and Tekla Model Sharing.
  - Graphite, $3,806 per year: modelling, plus GA, rebar and anchor-bolt drawings.
  - Diamond, $7,365 per year: adds components and "steel and concrete production drawings (part, assembly, cast units)".

  Source: [Tekla Structures product page](https://www.tekla.com/ae/products/tekla-structures). Third-party price aggregators give different and inconsistent ranges, so they are not used here.
- **Advance Steel: the sources conflict, and this is unresolved.**
  - Autodesk's international page: $1,690 per year, or $4,565 for three years — [Autodesk Advance Steel buy panel](https://www-int.autodesk.com/products/advance-steel?panel=buy). The region of that page is unknown.
  - TrustRadius: $2,450 per year, or $7,350 for three years — [TrustRadius](https://www.trustradius.com/products/autodesk-advance-steel/pricing).
  - A reseller listing: $8,165.53 for a three-year single-seat 2025 subscription, nearly double Autodesk's three-year figure — [CDW-G listing](https://cdwg.com/product/autodesk-advance-steel-2025-new-subscription-3-years-1-seat/8327791).

  All three are search-snippet level.
- **Tekla Warehouse extensions (vendor-made):**
  - Wraparound dimensioning (last updated 2016) — [Wraparound dimensioning](https://support.tekla.com/fr/node/107935).
  - Edge preparation details — [Edge preparation details](https://support.tekla.com/help/tekla-structures/not-version-specific/edge_preparation_details).
  - Publishing drawing annotations to Trimble Connect — [Drawing annotations in Trimble Connect](https://tekla.com/resources/steel/drawing-annotations-in-trimble-connect-3d-web-viewer).
- **GRAITEC PowerPack for Advance Steel** has been folded into **GRAITEC STEEL**. Its tools include drawing checks, batch plotting and export workflows — [GRAITEC PowerPack for Advance Steel (US)](https://graitec.com/us/products/powerpack-for-advance-steel/). GRAITEC STEEL bundles the PowerPacks and plans staged AI features, starting with contextual guidance and then automation of repetitive tasks — [Engineering.com](https://www.engineering.com/?p=149355).
- **SDS2 Toolbox** lists third-party plugins, such as a Tekla PowerFab data-exchange plugin and a pipe-profiling plugin. No drawing-automation add-on was seen in the snippet — [SDS2 Toolbox](https://sds2.com/sds2-toolbox).
- **A YouTube demo** of a third-party "Drawing Automation System (DAS) with Tekla Structures" exists. Only the title was seen, and the vendor and capabilities were not verified — [YouTube](https://www.youtube.com/watch?v=_Pb3XbvC7KU).
- **Newer players:**
  - **DraftAid** (Toronto, seed funding Feb 2024) converts 3D CAD to 2D drawings for mechanical engineering teams. It reports roughly 210,000 drawings by end-2025. It is mechanical, not steel-specific — [The Fabricator](https://www.thefabricator.com/thefabricator/article/cadcamsoftware/ai-powered-tool-automates-2d-drawing-creation-from-3d-cad-models). This is search-snippet level, and the figures are the company's own.
  - **Parabuild**, a steel detailing CAD, claims dimensions are added automatically with "AI technology" for readable placement — [Parabuild](https://www.parabuild.com/).
  - **Quantum Steel Design** offers "human-directed, AI-assisted" structural steel detailing that produces SDS2 models, shop and erection drawings — [Quantum Steel Design](https://www.quantumsteeldesign.com/).
- **Tekla's first-party AI Cloud Fabrication drawings** (2025 Preview, reworked in 2026) is the most significant "AI drawing" offering from an incumbent — [Tekla 2026 release note](https://support.tekla.com/doc/tekla-structures/2026/rel_dra_new_in_ai_cloud_fabrication_drawings).

### Inferences
- **The incumbent's direction (Tekla) is AI template retrieval over a customer's own past drawings, not generative drawing synthesis.** A new entrant can match that with an embedding or nearest-neighbour search over a library of approved drawings plus rule-based retargeting.
- **Producing steel shop drawings in Tekla needs a Diamond seat,** listed at about $7.4k per year on one UAE regional page, plus detailer time. Other regions may differ. This is the rough baseline an in-house pipeline competes against.

### Gaps
- No public SDS2 price was found.
- The bocad and ProSteel price and availability for new customers were not found.
- I found no independent steel-specific SaaS that generates shop drawings end to end from a model. If one exists, it was not surfaced by my searches.
- Automation consultancies that write Tekla Open API tools exist anecdotally, but none was verified with a citable source. The search was kept generic, per the constraints.

## 5. Connections as parametric components, and how they drive holes, welds and fittings on drawings

### Takeaway
In all three tools a connection is a parametric object placed by rule or design (Tekla AutoConnection, Advance Steel's Connection Vault with propagation, SDS2 automatic connection design). In Tekla, which is the only tool where the drawing side was sourced, it generates the cuts, fittings, plates, bolts and welds, Bolt-command holes count toward part marks, and bolts get their own automatic dimension settings.

### Cited Findings

**Tekla**
- "Connections create all the required objects such as cuts, fittings, parts, bolts, and welds" — [Define AutoConnection settings and rules, 2025](https://support.tekla.com/doc/tekla-structures/2025/sys_autoconnections_ac_setup).
- **AutoConnection** places connections automatically from predefined rules, organised as rule groups (by standard, project, manufacturer or model) and prioritised rule sets under framing conditions. It ignores dialog properties and leaves existing connections unchanged — [Create a connection using AutoConnection, 2025](https://support.tekla.com/doc/tekla-structures/2025/det_getting_started_using_autoconnection); [Define AutoConnection settings and rules, 2025](https://support.tekla.com/doc/tekla-structures/2025/sys_autoconnections_ac_setup).
- **AutoDefaults** set connection parts, bolts and welds by rule, but cannot change beam profiles — [Define AutoDefaults settings and rules (2021)](https://support.tekla.com/doc/tekla-structures/2021/sys_autoconnections_ad_setup).
- **Numbering link:** holes count in numbering comparison only if created with the Bolt command — [Define what affects numbering, 2025](https://support.tekla.com/doc/tekla-structures/2025/mod_what_affects_numbering).
- **Drawing link:** the API exposes drawing-side representations of `Connection`, `Bolt`, `Weld` and `WeldMark` linked to model objects — [Tekla.Structures.Drawing namespace, 2025](https://developer.tekla.com/doc/tekla-structures/2025/tekla-structures-drawing-47902). Bolt dimensioning has dedicated automatic settings — [Define dimensioning, 2026](https://help.trimble.com/doc/tekla-structures/2026/dra_dimensions).

**Advance Steel**
- Preset parametric connections are reached through the **Connection Vault** — [About the Connection Vault (2017)](https://help.autodesk.com/cloudhelp/2017/ENU/AdvSteel-UsrGuide/files/GUID-E6DB9C5B-36C3-49C5-820F-5499A3998F25.htm); [About Connections, 2021](https://help.autodesk.com/cloudhelp/2021/ENU/AdvSteel-3Dmodeling/files/GUID-292C7D6D-9C66-41C1-85EF-C85568655BF8.htm).
- Connections are configured with a "Bolts and holes" tab and then propagated or copied — [Autodesk Learn: add connections and propagate](https://www.autodesk.com/learn/ondemand/course/detailing-structural-models-steel/unit/1a7DI6NNrCLjoLoIKto89N).
- "Changes in the bolt pattern will also automatically update the holes", and hole patterns can be placed without bolts — [About Bolt Patterns, 2021](https://help.autodesk.com/cloudhelp/2021/ENU/AdvSteel-3Dmodeling/files/GUID-DDB06C12-3A47-42BE-B708-FE6067AC023A.htm).
- Cameras can be used to create automatic detail drawings of connections — [Create a Camera, 2022](https://help.autodesk.com/cloudhelp/2022/ENU/AdvSteel-3Dmodeling/files/GUID-AF62BE76-A6D1-42D0-AC82-FC334C5A1590.htm); [GRAITEC KB: reference connections created by camera](https://advantage.graitec.com/en-ca/knowledgebase/article/KA-02406).

**SDS2**
- SDS2 markets automated, code-based connection design tied to modelling and fabrication output — [SDS2 for structural engineers](https://sds2.com/structural-engineers/); [SDS2 software](https://sds2.nemetschek.in/wp/sds2-software).
- Imported IFC, CIS/2 or SDNF members can get SDS2 connection design. If IFC connection material and fasteners are not imported, "connection design must create the connections" — [SDS2 Import Model](https://techsupport.sds2.com/main/Import/dsgnmain.htm).
- SDS2 2026 adds grouping of similar connections with a controlling example, support for more complex or custom connections, and automated weld and hole validation — [AECbytes sponsored](https://aecbytes.com/sponsored/2025/SDS2-2026.html).
- A 2025 comparison blog characterises SDS2 as strongest at code-based automatic connection design, and Tekla as needing more manual engineering input in some cases. This is a low-authority source — [structural-drafting.com blog](https://www.structural-drafting.com/blog/tekla-vs-sds2-vs-advance-steel-which-software-is-best-for-steel-detailing/).

### Inferences
- **The connection component is what makes drawings automatable.** Because holes, plates and welds are generated deterministically, the drawing engine can dimension bolt groups and weld symbols by rule, and numbering can treat a hole pattern as part identity. This is sourced for Tekla only. It is assumed, not documented here, that Advance Steel and SDS2 behave the same way, and that a changed connection parameter puts the affected drawings out of date.
- **A Python pipeline should model connections the same way:** a connection function emits child parts, hole groups and welds with semantic tags. Dimensioning, marking and numbering should not try to infer them later from raw solids.
- **A foreign IFC's connections probably do not arrive as parametric components.** No source states how holes come through. Tekla cannot convert bolts or welds, and SDS2 can drop imported connection material and design new connections. So importing a fully connected foreign model is likely to give worse drawings than letting the host tool regenerate connections from members.
- **The cheapest integration is therefore to hand over members only and let the host tool redo connections.** This inference comes from the Tekla and SDS2 import limits cited in section 3.

### Gaps
- No documentation retrieved on exactly how Tekla or Advance Steel drawing settings auto-annotate connection-generated objects, for example weld-mark placement rules or bolt-mark content.
- Custom connection authoring (Tekla custom components, Advance Steel joint design, SDS2 custom components via Python) was not researched in depth.
- The SDS2 connection-design API (whether Python can call or configure connection design) was not confirmed.
