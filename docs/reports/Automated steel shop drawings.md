# Model the holes before drawing steel

**A small Python team can generate assembly, single-part and erection drawings, DSTV NC1 files and BOMs from its own steel model without Tekla Structures, Advance Steel or SDS2**, because every layer of that pipeline already exists in open source under permissive or LGPL licences: OpenCascade exact hidden-line removal through build123d, ezdxf for DXF with real dimension entities, IfcOpenShell for IFC4 assemblies and hole features, and sparrow and OR-Tools for nesting. What is missing is integration (no open project wires these layers together for steel, and repository and PyPI name searches found no open Python NC1 writer) and, more importantly, fabrication semantics in the model. All three commercial platforms run the same loop, numbering parts by geometric identity, creating one drawing per mark from a stored template, dimensioning each view by rule and tracking whether each drawing still matches the model, and every step of it assumes holes, cuts and welds as tagged features, assemblies with a shop/field split and part-local frames, none of which the reader's model has yet. Nor is there evidence that the incumbents deliver touch-free drawings: no vendor publishes the share of drawings issued without edits, Tekla's 2026 AI feature retrieves and clones a firm's past drawings with a human approving the result, and AISC 303-22 leaves the fabricator responsible for detailed dimensions and fit-up whatever the approval stamp says. The build order should therefore run against how visible each deliverable is: fabrication semantics first, then piece marks, lists and IFC, then NC1 and plate DXF as the most deterministic and most directly useful outputs, then single-part, assembly and finally erection drawings. The repo's sheet writers and convex hidden-line code can carry much of the rendering, provided bolts and holes are drawn as symbols rather than projected. AI belongs at the edges, in template retrieval, label placement, RFI drafting and cross-checks, because on real structural drawings the best vision model scores 77.2% against 94.9% for experienced professionals.

## AISC 303-22 sets the package; each fabricator sets the style

The North American deliverable is fixed by contract. ANSI/AISC 303-22 calls it the **approval documents**: "the structural steel shop drawings, erection drawings, and embedment drawings, or where the parties have agreed in the contract documents to provide digital model(s), the fabrication and erection models", or a combination of the two ([AISC 303-22](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)).

Shop drawings are drawings "of the individual structural steel shipping pieces that are to be produced in the fabrication shop". So the unit of a shop drawing is the **shipping piece**, an assembly, not a loose plate. Erection drawings show "the location and attachment of the individual structural steel shipping pieces". Erection bracing drawings are a separate item, prepared by the erector rather than the detailer.

The Commentary names the support products around the drawings. Fabricators may use independent detailers "to produce approval documents and to perform other support services, such as producing advanced bills of material and bolt summaries". Contracts should fix the "standards, format and contents" of the "mill order, field bolts, and numerical control files for fabrication", along with the marking system and the "revision and control of fabrication and erection documents" ([AISC 303-22 §4.2.1, §4.5 Commentary](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)).

Three rules shape the software directly:

| Rule | What the Code says | Consequence for software |
|---|---|---|
| Fixed drawing numbers (§4.2.3) | Numbers stay fixed for the whole project; each drawing carries a revision number and date "with each specific revision clearly identified" | Drawing IDs must be stable across regenerations |
| Approval cycle (§4.4) | Documents come back within **14 calendar days**, marked "approved" or "approved subject to corrections noted"; anything else is revised and resubmitted until approved | The pipeline needs a resubmission loop |
| Payment by weight (§9.2) | On price-per-pound contracts, payment is "the calculation of the gross weight of materials as shown in the fabrication documents" | **BOM weights are commercially binding** |

Project specifications widen the return vocabulary, for example "Approved, Approved as Noted, Revise and Resubmit, Rejected, Reviewed for Information Only" ([AISC Model Review guide 2022](https://www.aisc.org/globalassets/aisc/publications/references/model_reviewapproval_guide_2022.pdf)). The status list therefore has to be configurable.

| Deliverable | What it carries | What forces it |
|---|---|---|
| Erection drawings | Plans and elevations with each shipping mark in its erected position, column orientation, top-of-steel elevations, field welds, non-standard bolts, north arrow | AISC 303-22 Glossary and §4.7; 2005 checker checklist |
| Embedment and anchor-rod drawings | Location of items installed to receive steel; anchor rod details | AISC 303-22 Glossary; §7.5.1 rod tolerances drive base-plate hole sizes |
| Shop (assembly) drawings | One per shipping-piece mark: views, dimensions, welds, holes, BOM | AISC 303-22 Glossary |
| Single-part drawings | Plates and fittings: size, thickness, holes, edge distances, clips, grade, quantity, mark | G1.3-2002 §9 |
| Advance bill and mill order | Material to buy before details are finished | AISC 303-22 §4.2.1 and §4.5 Commentary |
| Shop BOM with weights | Mark, quantity, profile, length, grade, weight | §9.2 payment basis |
| Field bolt list and summary | Per connection: location, plies and grip, bolt count and occurrences, diameter and length, washers; plus a purchasing summary by specification | G1.3-2002 §10.2–10.3; 2005 checklist item 19 |
| DSTV NC1 per part | Sawing, drilling, burning, marking data | §4.5 Commentary ("numerical control files") |
| MIS parts-list export | KISS (`.kss`), XML or Tekla PowerFab PFX | SDS2 and Tekla documentation |
| Fabrication or erection model | Allowed as the approval document itself if the contract says so | AISC 303-22 Glossary |
| RFI log and revision log | RFI number and date, author, reference, response date, suggested solution, cost/schedule impact; fixed drawing numbers with revisions | §4.6, §4.2.3 |

Sources for the table: [AISC 303-22](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf), [G1.3-2002](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/g-1.3-2002-shop-detail-drawing-presentation-guidelines.pdf), [MSC Feb 2005 checklist](https://www.aisc.org/globalassets/modern-steel/archives/2005/02/2005v02_devil.pdf), [SDS2 FabSuite/KISS export](https://techsupport.sds2.com/main/Export/fabsuite.htm), [Tekla on PFX](https://support.tekla.com/article/why-pfx).

Several Code clauses become data requirements ([AISC 303-22 §6.1.3, §6.3.3, §10.3, §1.12](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)):

| Clause | Requirement | Data the model must carry |
|---|---|---|
| §6.1.3 | Members of specially ordered material "shall not be given the same assembling or erection mark as members made of other material, even if they are of identical dimensions and detail" | **Grade and special requirements are part of a part's identity**, not only its geometry |
| §6.3.3 | High-strength bolts on shop-attached connection material are installed in the shop by default | The default shop/field split |
| §10.3 | AESS members carry their category (AESS 1, 2, 3, 4 or C) in the approval documents | AESS category per member |
| §1.12 | Seismic protected zones are permanently marked | Protected-zone flag |
| §6.1.1 | Fallback grades when the contract is silent: A992 for W shapes, A500 Gr C for HSS, A572 Gr 50 for plates, bars and angles | Default grades for the BOM |

Drawing conventions are where open sources run out. The most explicit published presentation standard is a bridge guideline, AASHTO/NSBA G1.3-2002 ([G1.3-2002](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/g-1.3-2002-shop-detail-drawing-presentation-guidelines.pdf)):

| Topic | G1.3-2002 rule |
|---|---|
| Sheet | 24 × 36 in., title block at lower right, room beside it for approval stamps |
| Line weights | Object lines about 0.70 mm, dimension lines about 0.30 mm |
| Text | At least 2.8 mm high so half-size prints stay legible; upper case "except shop assembly piece marks, which are usually shown in lower case" |
| Dimensions | Running dimensions start "from the left end of steel, NOT centerline of bearing"; give the centre-to-centre spacing of every connection plate and stiffener; label the work points that control geometry |
| Erection plans | Show the shipping mark "in the same relative position as it will be when the steel is erected"; do not attempt "to dimension the entire structure" |
| Approval files | TIFF or PDF |

For buildings, the bar comes from a 23-item checklist compiled with AISC's Committee on Steel Detailing ([MSC Feb 2005](https://www.aisc.org/globalassets/modern-steel/archives/2005/02/2005v02_devil.pdf)). It asks for sections and views "projected properly", no ambiguous or redundant dimensions, non-standard holes and slot direction clearly shown, every weld specified, the framing faces of shear tabs marked, and a BOM that matches "the billing on the picture". The volume is large. Reviewing one interior beam-column joint in 2D takes "the erection plan (for the piece numbers) and a total of five piece drawings" ([AISC Model Review guide 2022](https://www.aisc.org/globalassets/aisc/publications/references/model_reviewapproval_guide_2022.pdf)).

Building-side mark prefixes, scales and cope or bevel notation are not in open sources. They live in the paywalled AISC *Detailing for Steel Construction* and in each fabricator's own standards. Fabricators program those standards into their detailers' software as defaults: "all the detailers we work with can program their systems to have the same defaults as ours" ([MSC Feb 2003](https://www.aisc.org/globalassets/modern-steel/archives/2003/02/2003v02_standard_details.pdf)). **House style must therefore be configuration, not code.**

The research is thin on welding and bolting symbols, so treat this part as a purchase list rather than settled knowledge. The notes establish only which editions apply:

| Item | Edition | Source |
|---|---|---|
| Codes AISC 303-22 references | AWS D1.1:2020, D1.8:2021, RCSC 2020 | [AISC 303-22 §1.2](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf) |
| US weld symbol standard | AWS A2.4:2020 (8th edition) | [ANSI blog](https://blog.ansi.org/2020/07/standard-welding-symbol-change-aws-a2-4-2020/) |
| Canadian standards | CSA W59:24, W47.1:19 (reaffirmed 2024), S16:24 | [CSA W59:2024](https://webstore.ansi.org/standards/csa/csaw592024), [CSA S16:24](https://www.csagroup.org/store/product/2430964/) |
| Field bolt lengths | AISC bolt length chart, 1/4 in. increments under 5 in. | [G1.3-2002 §10.2](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/g-1.3-2002-shop-detail-drawing-presentation-guidelines.pdf) |

Four documents were not read: the A2.4 symbol geometry, the RCSC 2020 hole-size table, the CSA W59 symbol annex and the CISC Code text. Every CISC copy found was blocked, but a 10th edition is listed as a complimentary PDF ([CISC Steel Store](https://steelstore.cisc-icca.ca/products/cisc-code-of-standard-practice-for-structural-steel-10th-edition)). **Obtain these four, the AISC detailing manual and one fabricator's standards manual before writing weld-symbol or hole-callout code.**

Checking is part of the deliverable. Traditionally "The checker—a person other than the detailer" reviews each detail and initials the "checked by" block ([MSC Feb 2005](https://www.aisc.org/globalassets/modern-steel/archives/2005/02/2005v02_devil.pdf)). By 2017, "model checking is more the norm rather than a complete check of individual drawings". The same source flags "the inclusion of quality instructions such as welding and other non-model attributes" as a common problem between detailer and fabricator ([MSC Mar 2017](https://www.aisc.org/globalassets/modern-steel/archives/2017/03/qualityproceduresindetailingoffices.pdf)). AISC certification and the NISD Quality Procedure Program both certify a documented process, not individual drawings ([MSC Feb 2003](https://www.aisc.org/globalassets/modern-steel/archives/2003/02/2003v02_standard_details.pdf), [MSC Mar 2017](https://www.aisc.org/globalassets/modern-steel/archives/2017/03/qualityproceduresindetailingoffices.pdf)). An automated pipeline that certified fabricators will accept therefore needs its own written QA procedure, however good the generator.

## Every open layer exists, but nobody has wired them for steel

The open toolchain has a working component at every layer. What is missing is the integration between them.

| Layer | Best open option | Licence | Limit that matters |
|---|---|---|---|
| IFC read/write, geometry | IfcOpenShell 0.9.0 | LGPL-3.0 | IfcConvert has no DXF serializer |
| Headless HLR linework from IFC | `ifcopenshell.draw` / SVG serializer (OCCT HLR) | LGPL-3.0 | Tuned for architecture: storeys, A3, 1:100 |
| Dimensions, sheets, title blocks on IFC | Bonsai drawing module | **GPL-3**, needs Blender | "early development"; DXF only via Inkscape and pstoedit |
| Exact HLR in Python | build123d `Drawing` / `project_to_viewport` on OCCT `HLRBRep_Algo` | Apache-2.0 on LGPL OCCT | Its dimensions are sketch geometry, not DXF dimension entities |
| Full drawing system | FreeCAD TechDraw 1.1.4 | LGPL-2.1 | Heavy runtime; PDF/SVG page export sits in the GUI module |
| DXF with live dimensions | ezdxf 1.4.5 | MIT | No steel semantics: marks, weld symbols, hole tables are yours to write |
| PDF | reportlab (BSD), ezdxf SVG backend | permissive | PyMuPDF is AGPL-3 unless licensed commercially |
| NC1 writing | none found | — | Readers exist in C#, Rust, Python, Go and JS for round-trip tests |
| Plate nesting | sparrow/spyrrow (MIT), Nestbolt (MIT), libnest2d (LGPL) | mixed | sparrow does strip packing, not fixed sheets |
| Bar nesting | OR-Tools / PuLP with MIT cutting-stock examples | Apache-2.0 / MIT | Kerf, end trims and stock catalogues are yours to add |

Sources: [IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell), [serializers v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/tree/v0.9.0/src/serializers), [draw.py](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/ifcopenshell-python/ifcopenshell/draw.py), [Bonsai svgwriter.py](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/bonsai/bonsai/bim/module/drawing/svgwriter.py), [Bonsai docs](https://docs.bonsaibim.org/studio/guides/drawings/index.html), [build123d exporters](https://github.com/gumyr/build123d/blob/dev/src/build123d/exporters.py), [build123d drafting](https://github.com/gumyr/build123d/blob/dev/src/build123d/drafting.py), [FreeCAD TechDraw Gui](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/TechDraw/Gui/AppTechDrawGuiPy.cpp), [ezdxf](https://github.com/mozman/ezdxf), [PyMuPDF](https://pypi.org/project/pymupdf/), [reportlab](https://pypi.org/project/reportlab/), [spyrrow](https://github.com/PaulDL-RS/spyrrow), [Nestbolt](https://github.com/skulitom/Nestbolt), [csp](https://github.com/emadehsan/csp).

### IFC: IfcOpenShell is the base, and IFC4 has the steel vocabulary

| IFC4 element | What it gives a steel model | Source |
|---|---|---|
| `IfcElementAssembly` | Represents "steel construction assemblies, such as trusses and different kinds of frames"; decomposed through `IfcRelAggregates`; its parts "shall not be additionally contained in the project spatial hierarchy" | [IFC4.3 IfcElementAssembly](https://github.com/buildingSMART/IFC4.3.x-development/blob/ifc4.3-main/docs/schemas/core/IfcProductExtension/Entities/IfcElementAssembly.md) |
| `AssemblyPlace` | `SITE` or `FACTORY`, which is exactly the shop/field split | [IfcAssemblyPlaceEnum](https://github.com/buildingSMART/IFC4.3.x-development/blob/ifc4.3-main/docs/schemas/core/IfcProductExtension/Types/IfcAssemblyPlaceEnum.md) |
| `IfcVoidingFeature` (new in IFC4) | `HOLE` ("circular or slotted or threaded hole"), `NOTCH`, `MITER`, `CHAMFER`, `CUTOUT`; a CSG form whose attributes "directly correspond with feature parameters, for example diameter of circular holes" | [IfcVoidingFeature](https://github.com/buildingSMART/IFC4.3.x-development/blob/ifc4.3-main/docs/schemas/domain/IfcStructuralElementsDomain/Entities/IfcVoidingFeature.md) |

IDS 1.0 was approved in June 2024. Run with `ifctester` 0.9.0, it can stop a model that lacks grades, profiles or marks before any drawing is attempted ([MDPI Buildings](https://www.mdpi.com/2075-5309/15/3/378), [PyPI ifctester](https://pypi.org/project/ifctester/)).

For drawings, the IFC route splits along a licence line. The LGPL C++/Python layer produces linework headless: projection, hidden-line removal, section cuts and cut fills. Its SVG serializer holds both OpenCascade's exact `HLRBRep_Algo` and its polygonal `HLRBRep_PolyAlgo` ([svg_serializer.cpp](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/serializers/svg_serializer.cpp)). Everything that turns linework into a drawing lives in Bonsai: dimensions, tags, sheets and title blocks. Bonsai is GPL-3 and takes Blender objects. As recently as 2024 it placed drawings on sheets at a hard-coded 30,30, which a maintainer called "just get it working" code ([IfcOpenShell discussion #4462](https://github.com/IfcOpenShell/IfcOpenShell/discussions/4462)). **Reuse IfcOpenShell and write the annotation layer yourself**; copying Bonsai's code into a closed product brings GPL obligations.

**Which IFC schema to write depends on who reads the file.** `IfcVoidingFeature` is new in IFC4 and absent from IFC2x3, and IFC 4.3 is now the ISO edition ([ISO 16739-1:2024](https://www.iso.org/standard/84123.html)). The incumbent importers lag behind:

| Reader | What it imports | Source |
|---|---|---|
| Tekla | Native profiles from IFC2x3 need the Coordination View 2.0 base, otherwise objects arrive as "items"; IFC4 is supported from 2026; "Bolts, reinforcement, or welds cannot be converted to native Tekla Structures objects" | [Tekla IFC conversion 2026](https://help.trimble.com/doc/tekla-structures/2026/int_conversion_management) |
| SDS2 | Editable members from IFC2x3, CIS/2 or SDNF; imported members "can receive connection design", and without imported connection material "connection design must create the connections" | [SDS2 Import Model](https://techsupport.sds2.com/main/Import/dsgnmain.htm) |
| AISC EM.11 model view | Status and base schema unconfirmed: Advance Steel describes an IFC2x3-based "AISC Steel Detailing MVD", while the current documentation is hosted under an "ifc4steelfabrication" name | [Autodesk help](https://help.autodesk.com/cloudhelp/2016/ENU/AdvSteel-WN/files/GUID-8BE01CB2-C04C-4F17-83C5-D4573962682C.htm), [em11v3 docs](https://bsi-infraroom.github.io/ifc4steelfabrication-documentation/em11v3/schema/ifcsharedcomponentelements/lexical/ifcmechanicalfastener.htm) |

The defensible position is two exports from one model. The primary export is a full IFC4 file with assemblies, voiding features and fasteners. The second is a members-only IFC2x3 file for hand-off, because both incumbent importers drop or rebuild connections anyway.

### Hidden lines: OpenCascade is the only serious open engine

OCCT states the trade-off itself. `HLRBRep_Algo` gives "an exact result", while `HLRBRep_PolyAlgo` reduces "computation time, but obtain[s] polygonal segments" ([OCCT modeling_algos](https://github.com/Open-Cascade-SAS/OCCT/blob/master/dox/user_guides/modeling_algos/modeling_algos.md)). Exact output keeps bolt holes as true arcs.

**build123d** is the cleanest Python wrapper. `Drawing(shape, look_at, look_from, look_up, with_hidden=True)` runs the exact algorithm, returns `.visible_lines` and `.hidden_lines`, and exports DXF through ezdxf ([build123d exporters](https://github.com/gumyr/build123d/blob/dev/src/build123d/exporters.py)). Its `DimensionLine`, `ExtensionLine` and `TechnicalDrawing` title block are sketch geometry, so in DXF they become plain lines and arcs, not editable dimensions ([build123d drafting](https://github.com/gumyr/build123d/blob/dev/src/build123d/drafting.py)).

**FreeCAD TechDraw** has the richest feature set: section and detail views, extent dimensions, balloons and hatching. It needs a large Qt runtime, and its page PDF export sits in the GUI module ([AppTechDrawPy](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/TechDraw/App/AppTechDrawPy.cpp), [AppTechDrawGuiPy](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/TechDraw/Gui/AppTechDrawGuiPy.cpp)).

**trimesh** projects outlines and sections but cannot tell which interior edges are hidden ([trimesh polygons.py](https://github.com/mikedh/trimesh/blob/main/trimesh/path/polygons.py)).

No published benchmark compares exact and polygonal HLR on steel assemblies.

### DXF and PDF: ezdxf is the only real dimension writer

ezdxf is the only Python library found that writes real DXF `DIMENSION` entities: linear, aligned, angular, arc, radius, diameter and ordinate. Each dimension is an `add_*_dim(...)` call followed by `.render()`, which builds the anonymous block AutoCAD needs. ezdxf also writes paper-space layouts with `page_setup` and viewports ([graphicsfactory.py](https://github.com/mozman/ezdxf/blob/master/src/ezdxf/graphicsfactory.py), [ezdxf dimension tutorial](https://ezdxf.mozman.at/docs/tutorials/linear_dimension.html), [layout.py](https://github.com/mozman/ezdxf/blob/master/src/ezdxf/layouts/layout.py)). Its `drawing` add-on renders DXF to SVG, PDF or PNG ([drawing add-on](https://github.com/mozman/ezdxf/tree/master/src/ezdxf/addons/drawing)).

Two licence traps sit nearby. svgwrite, which Bonsai uses, is archived ([svgwrite](https://github.com/mozman/svgwrite)). PyMuPDF is "Dual Licensed - GNU AFFERO GPL 3.0 or Artifex commercial" ([PyPI pymupdf](https://pypi.org/project/pymupdf/)). That AGPL question applies to any PDF-reading front end built on PyMuPDF in a hosted product, whatever produces the drawings.

### NC1: simple to write, but no Python writer found

The widely circulated English specification is the 7th edition of July 1998 ([DSTV spec copy](https://www.slideshare.net/slideshow/nc-dstvinterface/55670472)). It defines these blocks:

| Block | Content |
|---|---|
| `ST` | Header |
| `BO` | Holes |
| `AK` / `IK` | Outer / inner contours |
| `SI` | Marking text |
| `PU` / `KO` | Powder / punch marking |
| `SC` | Saw cuts |
| `KA` | Bending |
| `EN` | End of file |

The `ST` header carries order, drawing, phase and piece IDs; grade and quantity; profile and profile code; length and section dimensions; weight and paint area per metre; and the web and flange end-cut angles. The profile codes are I, L, U, B (plate), RU, RO, M, C, T and SO. The face codes are o (top flange), v (web front), u (bottom flange) and h (behind). Parser code in Rust and C# confirms the core blocks and face codes ([tluijken/dstv](https://github.com/tluijken/dstv), [DSTV.Net](https://github.com/Baseflow/DSTV.Net)).

No PyPI package named `dstv`, `nc1` or `pydstv` exists. The Python `dstvparser` reader calls its NC1 support "incomplete due to the lack of available sample files" ([dstvparser](https://github.com/serg-you-lin/dstvparser)). One converter author warns that "DStV-NC exporters are often buggy and imprecise" ([DStVToSTEP](https://github.com/TheRedJMMonkey/DStVToSTEP)). The field-level `BO` encoding for slots and countersinks was not verified. **Budget a writer of a few hundred lines, validated by round-trip through several independent readers and one vendor viewer.**

### No open steel detailing system to fork

BeamCraft, a Rust "structural steel detailing workbench" created in October 2026, describes itself as "pre-alpha. There is no usable application yet", with IFC and DSTV listed as later milestones ([BeamCraft](https://github.com/Apibim-com/BeamCraft)). Osdag designs connections to Indian Standard IS 800 and exports CAD "to any drafting software" for others to draft from ([Osdag](https://github.com/osdag-admin/Osdag)).

### Commercial APIs: each needs a desktop session and a seat

| Platform | Drawing automation from outside | Constraint |
|---|---|---|
| Tekla | The richest .NET Open API: `AssemblyDrawing`, `SinglePartDrawing`, `GADrawing`, `StraightDimensionSet`, `Mark`, `WeldMark`, `Cloud`, status events ([Tekla.Structures.Drawing](https://developer.tekla.com/doc/tekla-structures/2025/tekla-structures-drawing-47902)) | Needs Tekla running with a model open ([DrawingHandler](https://developer.tekla.com/doc/tekla-structures/2026/drawing-handler-class-67403)); production drawings sit in the Diamond tier, listed at **$7,365 a year** on one regional page ([Tekla product page](https://www.tekla.com/ae/products/tekla-structures)) |
| Advance Steel | 2022 API notes list only camera and model-view drawing hooks ([Advance Steel 2022 API changes](https://help.autodesk.com/cloudhelp/2022/ESP/AdvSteel-Developers/files/GUID-309B2ACB-5CD4-4B91-98B7-D00F2026BBD7.htm)) | A forum answer points to the AutoCAD API for editing output DWGs ([Autodesk forum](https://forums.autodesk.com/t5/advance-steel-forum/is-it-possible-to-change-output-drawings-througth-advance-steel/m-p/10060679)) |
| SDS2 | Python plugins, Python-based detailing templates, and a .NET API reference for 2021–2027 ([SDS2 Open API](https://sds2.com/open-api/)) | Auto-detailing starts from the GUI's *Detail Members* command in the sources checked ([SDS2 Automatic Detailing](https://techsupport.sds2.com/main/Topics/ov_adetl.htm)) |

No headless or cloud drawing API was found for any of the three.

## Incumbents number first, then template, dimension and track each mark

The commercial drawing engine is one loop on all three platforms: number by geometric identity, create one drawing per mark from a stored style, dimension view by view by rule, and track each drawing's freshness against the model. Numbering has to come first. When numbering is out of date at drawing creation, Tekla asks the user to number first ([Tekla numbering option](https://support.tekla.com/doc/tekla-structures/2025/xs_use_number_selected_for_drawing_creation_and_update)), and a search excerpt attributed to its quick-start page states that "Numbering is a prerequisite for creating single-part, assembly, and cast unit drawings" ([Tekla quick start](https://support.tekla.com/pt-pt/node/119289)). A caution on sourcing applies to this whole section: Tekla and Advance Steel block automated fetches, so many of their pages cited here were read as search-engine excerpts, and all of them describe documented behaviour, not verified internals.

### Numbering: a canonical signature with a tolerance

| Platform | How it decides two parts are identical | Source |
|---|---|---|
| Tekla | Part geometry, numbering series, profile, material, finish and shortening must match; geometry differences inside a set tolerance are ignored; holes count only if created with the Bolt command | [Trimble: Identical parts](https://help.trimble.com/doc/tekla-structures/2025/mod_identical_parts), [Tekla: what affects numbering](https://support.tekla.com/doc/tekla-structures/2025/mod_what_affects_numbering) |
| Advance Steel | Compares only objects of the same type, with a length-based tolerance ("A very small tolerance will trigger Advance Steel to find apparently identical assemblies as different"); assemblies match when their parts are identical and "their position along the main element of the assembly is the same" | [Advance Steel numbering methods](https://help.autodesk.com/cloudhelp/2022/ENU/AdvSteel-Numbering/files/GUID-FFB2719F-56F0-4A48-AE5C-003BC65123F0.htm) |
| SDS2 | New members get "the lowest available number" for their prefix; a changed member of a shared mark gets a new piecemark, and the others are re-marked for detailing | [SDS2 Automatic Detailing](https://techsupport.sds2.com/main/Topics/ov_adetl.htm) |

Tekla documents why identical-looking parts end up with different marks: orientation (vertical parts are treated as columns), user attributes, and different vertex counts ([Tekla support](https://support.tekla.com/cs/node/135546)). Mirror pairs need explicit handling, because volume, surface area and principal moments "are incapable of differentiating mirror image parts" ([US 6625607](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6625607)).

The research team's recommended design, which is a recommendation rather than a description of any vendor's internals, hashes a signature built from part type, profile, grade, finish, series, cut length, end cuts and the sorted features in member-local coordinates, rounded to about 1 mm. It computes that signature under every end-for-end flip and roll the profile's symmetry allows and keeps the smallest as the canonical form, detects mirrors by reflecting one transverse axis and recomputing, bins coarsely and then confirms each group within tolerance against its representative part, and keeps a persistent signature-to-mark table so marks survive edits (the "compare to old" behaviour).

### View selection: rules in practice, no academic algorithm

Tekla sets each view type to on, off or auto. In auto mode it creates a view "if it is necessary in order to show the dimensions". It always creates a front view, and adds section views in "the necessary number of views to show all the dimensions" ([Tekla: views to create](https://support.tekla.com/doc/tekla-structures/2025/dra_selecting_the_views_to_create)). Orientation is a per-member-type coordinate-system setting, with local, model, horizontal-brace and vertical-brace options ([Tekla view properties](https://support.tekla.com/doc/tekla-structures/2021/dra_view_properties)).

The research team's suggested equivalent is a greedy set cover: force the front view, list for each feature the views where its plane is parallel to the view plane and it is not fully hidden, and add end views and sections only for features that no chosen view covers. Long members need broken views with the featureless spans collapsed. Dimension values must still come from model coordinates, not from the shortened drawing.

### Dimensioning: rule-shaped, and deliberately redundant

Tekla documents three dimensioning behaviours. Hole dimensions are merged onto one line and dimensioned by diameter by default ([Tekla dimensioning rules](https://support.tekla.com/doc/tekla-structures/2026/dra_dimensioning_rule_properties)). Position dimensions run from the main-part reference line to bolt holes or secondary-part edges ([Tekla position dimensions](https://support.tekla.com/doc/tekla-structures/2021/dra_position_dimension_properties_for_singlepart_assembly_and_castunit_drawings)). Dimensions are set "view by view" in single-part and assembly drawings ([Tekla: define dimensioning](https://help.trimble.com/doc/tekla-structures/2026/dra_dimensions)). An Autodesk patent criticises rules-based auto-dimensioning for adding every dimension rather than only those manufacturing needs, which makes extension lines and text overlap ([US11954820B2](https://patents.google.com/patent/US11954820B2/en)).

The research team's recommended rule set works in member-local coordinates and produces four kinds of dimension:

| Dimension | What it locates |
|---|---|
| Running (ordinate) string | Every feature along the member, from a deterministic reference end |
| Chains and gauges | Hole spacing within each hole group, and gauge lines |
| Overall length | The member end to end |
| Cope, cut and work-point dimensions | End geometry, shown in the end views |

These are stacked in tiers outside the view: chains nearest, then the running string, then the overall length. Assigning chains to tiers is interval-graph colouring, which a greedy left-to-right pass solves optimally. Closed loops are acceptable because every value comes from the same model, so the checker should test that every feature is located rather than that the dimensioning is minimal.

No published paper on automatic dimensioning of structural steel specifically was found. The steel-specific evidence is vendor documentation plus one Chinese patent claiming a whole project's processing drawings in under a minute ([CN116226978B](https://patents.google.com/patent/CN116226978B/en)).

### Annotation placement: mature theory, nothing steel-specific

Point-feature label placement is NP-hard. Christensen, Marks and Shieber compared greedy, gradient-descent and simulated-annealing methods over discrete candidate positions, and found the best choice depends on the computation time available ([Christensen et al.](https://dash.harvard.edu/bitstream/1/2032678/2/AnEmpiricalStudy.pdf)). Boundary labelling places labels outside a rectangle on leaders that do not cross, with polynomial algorithms that minimise leader length or bends ([Bekos et al.](https://publikationen.bibliothek.kit.edu/1000001841/1074), [external labelling survey](https://arxiv.org/pdf/1902.01454)).

The recommended recipe places dimensions first and treats them as fixed obstacles, gives each mark four to eight candidate positions scored by overlap through a `shapely` spatial index, runs a greedy pass refined by annealing, sends the leftovers to boundary labels, and merges repeated marks into one "4 x PL10" callout.

### Sheet layout and scale: a small packing loop

Advance Steel's drawing processes "automatically number and scale the drawings to fit" ([Advance Steel drawing processes](https://help.autodesk.com/cloudhelp/2021/ENU/AdvSteel-Drawings/files/GUID-56DE7871-F31D-4C59-9758-0F3E4708CAAC.htm)). They try smaller scales "until the view fits the page" ([Advance Steel example](https://help.autodesk.com/cloudhelp/2026/ENU/AdvSteel-Drawings/files/GUID-D04E0358-FEF2-48BF-B197-CED9987AB2C3.htm)). Tekla keeps end and section views projection-aligned with the main view, or places them "in any available location" ([Tekla view location](https://support.tekla.com/sv/doc/tekla-structures/2018/dra_setting_the_location_of_end_views_and_section_views)).

In Python the loop fixes the front view, places aligned views in their projection bands, packs free details with `rectpack` ([rectpack](https://github.com/secnot/rectpack)), and tries standard scales in descending order until everything fits, measuring each view's extent including its dimension tiers before packing.

### Revisions: a status per drawing, and a separate revision step

| Tool | Revision handling | Source |
|---|---|---|
| Tekla | Exposes 15 up-to-date states, from `PartsWereModified` to `NumberOfPartsInNumberingSeriesIncreased` | [DrawingUpToDateStatus](https://developer.tekla.com/doc/tekla-structures/2024/drawing-date-status-enumeration-23505) |
| Advance Steel | Separates **Force update** (refreshes without recording a revision) from **Update revision** (records one and backs up the old version) | [Advance Steel Document Manager](https://help.autodesk.com/cloudhelp/2026/ENU/AdvSteel-Drawings/files/GUID-131878A4-2202-4B95-8A51-EAF6DADB00E1.htm) |
| Advance Steel 2022 | Added clouds around features that were *removed* | [Keep Track of Changes](https://help.autodesk.com/cloudhelp/2026/ENU/AdvSteel-Drawings/files/GUID-401481AF-1B35-448C-B4E1-2D4DEE8D1297.htm) |
| Advance Steel (bug) | A drawing whose only stale content is in page-header tokens such as material or quantity still reads "Up to date" | [Autodesk support](https://autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/Advance-Steel-Update-drawings-status-in-DM-not-good-when-only-page-header-is-not-up-to-date.html) |
| SDS2 | Keeps user annotations on regeneration and offers a "Detail Complete" lock | [SDS2 Automatic Detailing](https://techsupport.sds2.com/main/Topics/ov_adetl.htm) |
| IfcDiff (open source) | Matches elements by GlobalId, so it breaks when re-exports do not keep GUIDs stable | [PyPI ifcdiff](https://pypi.org/project/ifcdiff/) |

The recommended Python design has three parts. First, each drawing is a pure function of hashed inputs: mark signatures, template version, settings, and title-block and BOM data. A drawing changes exactly when its key changes, and putting the BOM data in the key avoids the Advance Steel header bug. Second, revision clouds come from a tolerance-snapped symmetric difference of the old and new 2D primitives, including removed ones. Third, view positions are frozen across revisions, so re-packing does not cloud the whole sheet.

### Checking: reconcile the drawing against the model

Academic work checks for missing and redundant dimensions with graph methods, and notes that earlier tests failed on multiple closed loops ([multi-view completeness](https://www.sciencegate.app/document/10.4028/www.scientific.net/amm.319.351), [KoreaScience 1996](https://koreascience.kr/article/JAKO199611920957341.pdf)). For a generated drawing, stronger checks run on the objects actually emitted: every hole centre has a dimension path to the datum on both in-plane axes, every part on a view has a mark and every mark a BOM row, BOM quantities summed over all drawings equal the model count for each mark, and no annotation boxes overlap. Running these on emitted objects catches dimensions that placement dropped to avoid an overlap.

### Nobody has measured how much cleanup remains

No vendor percentage, survey or benchmark of drawings issued without edits was found. Tekla says only that "less adjusting is needed" after its 2024 cloning improvements ([Tekla 2024](https://help.trimble.com/doc/tekla-structures/2024/rel_improvements_in_drawing_automation)). Detailers on a mailing list say tuned settings reduce editing but never remove it, and that cleanup after model changes is the most tedious part of the job ([Steel-Detail list](https://groups.io/g/Steel-Detail/topic/steel_detail_x_steel/44778017)). Forum users still expect manual work on GA and erection drawings ([Autodesk forum](https://forums.autodesk.com/t5/advance-steel-forum/moving-from-tekla-to-advance-steel/td-p/6228244/page/3)). **The realistic target is less cleanup, measured as edits per sheet; no published evidence shows any tool producing drawings that need no hand edits.**

## Incumbent AI retrieves old drawings; rules still own the geometry

AI in shipping steel products sits around a deterministic core, never inside it.

Tekla's AI Cloud Fabrication Drawings was "Launched in 2025 as a preview feature for Diamond licenses". It clones new drawings from a firm's finalised drawings stored in cloud collections. The 2026 version adds a new template-matching model, shows the top three matches, and adds "a human-in-the-loop step". It gives no accuracy or time figures ([Tekla 2026 release notes](https://help.trimble.com/tekla-2026/tekla-structures), [Tekla AI cloud drawings 2026](https://support.tekla.com/doc/tekla-structures/2026/rel_dra_new_in_ai_cloud_fabrication_drawings)). In 2025 it excluded single-part drawings ([Tekla AI cloud drawings 2025](https://support.tekla.com/doc/tekla-structures/2025/dra_create_fabrication_drawings_cloud_ai)). It extends a longer cloning lineage: a Master Drawing Catalog of templates, then Smart create picking the best-matching template "based on product geometry and properties" ([Tekla cloning](https://support.tekla.com/doc/tekla-structures/2025/dra_cloning_drawings), [Smart create 2025](https://support.tekla.com/doc/tekla-structures/2025/rel_more_extensive_smart_create_for_fabrication_drawings)).

Other vendors follow the same pattern:

| Vendor | AI or rule feature | Source |
|---|---|---|
| SDS2 | Beta "AI-driven label placement [that] reads the geometry instead of guessing"; natural-language model queries in 2027 | [SDS2 Beta](https://sds2.com/beta/), [SDS2 2027](https://go.sds2.com/whats-new-in-2027-sds2-steel-genie-manufacton) |
| IDEA StatiCa 26.0 (April 2026) | A machine-learning predictor that estimates connection utilisation in real time before the full CBFEM calculation; bulk workflows that apply one reference connection's template to similar connections | [IDEA StatiCa 26.0](https://www.ideastatica.com/blog/idea-statica-26-0-synchronized-anchoring-bulk-connection-workflows-aashto-for-infrastructure-projects-and-the-new-section-app) |
| Revit 2023 | Matches steel intersections to library connections using analysis results and fixed rules | [Autodesk Revit blog](https://blogs.autodesk.com/revit/2022/04/14/revit-2023-library-based-connection-design-automation) |

**The common pattern: drawings come from retrieval and cloning, labels from learned heuristics, and the engineering answer from rules, libraries or finite-element analysis.**

The AI-first entrants confirm the pattern, but all their evidence is self-reported:

| Company | Claim | Source |
|---|---|---|
| Structomat | Calls itself "an AI engineering agent". "Every step runs in the industry's own software, driven through its API", and "a licensed engineer reviews and signs anything that will be built". Its canopy demo produced 104 shop drawings in 8 min 18 s, excluding the engineer's review | [Structomat](https://structomat.com/) |
| DraftAid | Covered by Engineering.com in April 2024 as a five-person Y Combinator company generating dimensioned 2D drawings of structural steel and aluminium extrusion parts from Inventor or STEP files with "a combination of machine learning and rules". The founder claimed output "80 to 90% complete"; the reviewer estimated 95% after a check far lighter than a real fabrication check. Current status unknown | [Engineering.com](https://www.engineering.com/hey-ai-make-my-drawings/) |
| Parabuild | Markets an "AI engine" that places dimensions, alongside rule-based dimension control; no method disclosed | [Parabuild](https://www.parabuild.com/steel-detailing-results/automatic-shop-drawings/) |

No independent accuracy test of any of them exists.

Research offers two techniques worth tracking and one hard limit.

**Learned dimension transfer.** Autodesk's patent turns a drawing into a graph, embeds it with a GNN, retrieves the most similar dimensioned drawing, aligns entities by bipartite matching, and copies the dimensions across ([US11954820B2](https://patents.google.com/patent/US11954820B2/en)). A 2025 paper does the same with case-based retrieval and ICP alignment, and still has designers verify completeness by hand ([MDPI Applied Sciences 2025](https://www.mdpi.com/2076-3417/15/11/5992)). Both need a corpus of approved drawings, so they are a later tool for matching house style, not a starting point.

**Connection recommendation.** A 2023 KTH thesis framed connection-type selection in Tekla as classification and reached 0.9283 maximum accuracy with XGBoost on attribute data ([KTH thesis](https://www.diva-portal.org/smash/get/diva2:1784233/FULLTEXT01.pdf)). A Tampere thesis used k-NN over connections in 13 Tekla models and found labelling "a time-consuming task" ([Helminen](https://trepo.tuni.fi/bitstream/handle/10024/115724/Helminen.pdf?sequence=2&isAllowed=y)).

**The hard limit is drawing reading.** On DrawingVQA, built from 33 real Issued-for-Construction structural drawing sets, the best model scored 77.2% against 94.9% for experienced professionals. The best quantity-takeoff score was 41.7%, and models misread drafting conventions such as weld symbols and acronyms ([DrawingVQA](https://arxiv.org/html/2607.15418v1)). The benchmark has only 92 questions, so each is worth about a point. AECV-Bench finds OCR-style questions answered at up to 0.95 but symbol questions "often 0.40-0.55" ([AECV-Bench](https://arxiv.org/abs/2601.04819)). The structural LLM-agent papers found build analysis models, not connection details ([arXiv 2510.11004](https://arxiv.org/pdf/2510.11004)). No paper measures an LLM generating or checking steel shop drawings.

Liability and shop-to-shop variation cap what AI can do. AISC 303-22 §3.2.3 makes the design engineer pick one of three options for each connection: a complete design in the design documents; selection or completion "by an experienced steel detailer"; or design by a licensed engineer working for the fabricator ([AISC 303-22 §3.2.3](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)). Approval "shall not relieve the fabricator of the responsibility for either the accuracy of the detailed dimensions… or the general fit-up of parts" (§4.4.1). Fabricators in a 2026 focus group said "connection design preferences were driven by the equipment we had on the shop floor". One shop moved from bolted clip angles to flat plates "because the robotic arm handles flat plates" ([ISARC 2026](https://www.iaarc.org/publications/fulltext/ISARC2026_1067.pdf)). Learned connection or drawing models trained across shops will keep running into that variation. The defensible AI roles in this pipeline are therefore turning natural-language requests into calls on the deterministic API, retrieving a fabricator's approved drawings as style templates, drafting RFIs and notes, and cross-checking generated sheets against the bid PDFs, with a person resolving every flag.

## Seven phases, starting with holes, marks and assemblies in the model

### The model must gain fabrication semantics before any sheet exists

Today the model has members with sizes and work points, connections sized from a parametric database, plates as solids, bolts as plain bars without holes, and weld beads as data and geometry. Every deliverable in the first section needs something it lacks. The table ties each addition to the requirement that forces it.

| Model addition | What it must hold | What forces it |
|---|---|---|
| Holes as features | Type, diameter or slot length and direction, face, position in part-local frame, generating bolt group | NC1 `BO` block, where a hole "can only be described by this block" ([DSTV spec copy](https://www.slideshare.net/slideshow/nc-dstvinterface/55670472)); IFC4 `IfcVoidingFeature` HOLE; Tekla counts holes in identity only when bolt-generated ([Tekla numbering](https://support.tekla.com/doc/tekla-structures/2025/mod_what_affects_numbering)) |
| Cuts as features, not booleans | Cope depth and length, end-cut angles, notches, clips, chamfers | NC1 header end-cut angles; cope dimensions on sheets |
| Part-local frame and reference end | Axis, up vector, reference end chosen by a deterministic rule | Running dimensions; NC1 faces o/v/u/h; identical-part signatures |
| Assemblies | Main part plus shop-attached parts, from a shop/field flag on each side of every connection | Shop drawings are per shipping piece; §6.3.3 shop-bolting default; IFC `AssemblyPlace` FACTORY/SITE |
| Real bolt assemblies | Grade, diameter, grip, length from the bolt length chart, washers, shop or field | Field bolt list plies, grip, length and washers ([G1.3-2002 §10.2](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/g-1.3-2002-shop-detail-drawing-presentation-guidelines.pdf)) |
| Weld records | Type, size, length, side, all-around, shop or field | Every weld present and specified on the sheet ([MSC Feb 2005](https://www.aisc.org/globalassets/modern-steel/archives/2005/02/2005v02_devil.pdf)) |
| Grade, finish, special requirements | Per part | §6.1.3 mark identity; §9.2 weight as payment basis |
| Sequence, drawing numbers, revision state | Per assembly and per drawing | §4.2.3 fixed numbers with revisions |

The connection database should emit most of these. In Tekla, "connections create all the required objects such as cuts, fittings, parts, bolts, and welds" ([Tekla AutoConnection](https://support.tekla.com/doc/tekla-structures/2025/sys_autoconnections_ac_setup)). In Advance Steel, "changes in the bolt pattern will also automatically update the holes" ([Advance Steel bolt patterns](https://help.autodesk.com/cloudhelp/2021/ENU/AdvSteel-3Dmodeling/files/GUID-DDB06C12-3A47-42BE-B708-FE6067AC023A.htm)). **Each connection function should emit its tagged child parts, a hole group in every ply, and its cuts and welds.** Then dimensioning, numbering and NC writing never have to recover features from raw solids.

### One model feeds many deterministic writers

The Python steel model stays the single source of truth, and every output is a pure function of it. A feature layer holds parts, assemblies, holes, cuts, bolts and welds in part-local frames; a numbering pass writes the persistent mark table; and independent writers produce the lists (BOM, advance bill, mill order, field bolt list, an MIS CSV, and KISS if a fabricator asks), an IFC4 file on IfcOpenShell with the members-only IFC2x3 variant gated by IDS, NC1 files, plate DXF on ezdxf, and drawings. The drawing generator does not paint sheets. It emits a drawing specification as plain data: views with linework by layer, dimension sets as point lists with axis and tier, marks with anchors, weld-symbol records, notes and a BOM table. A separate renderer turns that specification into sheets. Keeping the two apart has two payoffs. The checker can test what was actually emitted, so a hole whose dimension was dropped to avoid an overlap fails. And a DXF back end with live `DIMENSION` entities can be added later without touching the generator.

Approval travels as PDF, which G1.3 accepts alongside TIFF ([G1.3-2002](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/g-1.3-2002-shop-detail-drawing-presentation-guidelines.pdf)). So PDF comes first. DXF is needed early only for plate profiles going to burning tables.

### Reuse the in-house drafting code up to the convexity limit

The repo already has much of the renderer:

| Module | What it already does |
|---|---|
| `vector_pdf.Sheet` | Millimetre canvas with SVG and PDF output |
| `drafting.SheetSet` with `min_scale` and `place` | Sheet numbering, title block and placement |
| `title_blocks.py` | Title-block layouts |
| `sheet_png.py` | Rasterises a sheet so an agent or a test can look at it |
| `drafting.annotate`, `add_marks`, `add_tag` | Length labels, tags and leaders. There is no dimension-string engine, so tiered running and chain dimensions are new code |
| `cutlist.pack` | First-fit, longest-first packing with kerf: a working baseline for bar nesting before an OR-Tools model is justified |

The hidden-line module needs care. `hidden_lines.visible_lines` does exact hidden-line removal for **convex, non-intersecting** solids. A face that merely touches an edge hides nothing, so "flush joints keep their lines". That has three consequences:

| Issue | Why it breaks | Fix |
|---|---|---|
| Bolts as bars | They pass through plates without holes, so they intersect those plates | Keep bolts out of the HLR input and draw them as symbols from axis and diameter, which is how shop drawings show them anyway |
| Holes | A hole makes a solid non-convex | Draw holes after HLR as circles or slot outlines in their face plane, solid or dashed depending on whether that face is visible |
| Parts built from convex pieces | An I-section made of two flanges and a web, or a coped beam split into boxes, shows the seams between pieces in some views, end views especially | Merge the coplanar faces of one part before projecting, or use an analytic projector per profile family |

The analytic projector is the cheaper path for most steel. A rolled member is an extrusion of a known profile along a known axis. Viewed square to that axis, it projects to a handful of lines plus the features in its face planes. That projection is exact, linear in the number of features, and needs no general HLR. In-house code stops at sloped braces, skewed end plates, bent plates and round-HSS profile cuts. For those, OpenCascade exact HLR through build123d (Apache-2.0 over LGPL OCCT) is the fallback, and it is a new dependency that needs approval.

### Lists and CNC files ship before the first drawing

| Phase | Adds | Reuses / new dependency | Exit test |
|---|---|---|---|
| 0. Fabrication semantics | Part-local frames and reference ends; assemblies from a shop/field flag per connection side; holes, slots, copes, end cuts and clips emitted by connection functions; bolt assemblies with grip and length; weld records; grade, finish, special requirements | Connection database, existing check scripts | Every bolt passes through a matching hole in every ply; every part belongs to exactly one assembly; model weight equals estimate weight |
| 1. Marks, lists, IFC | Canonical signatures with flip and mirror handling and a persistent mark table; assembly BOM, advance bill and mill order, field bolt list and summary, MIS CSV; IFC4 with `IfcElementAssembly`, `IfcVoidingFeature` and fasteners, plus a members-only IFC2x3 export; IDS gate | IfcOpenShell and ifctester (LGPL, new) | Two renumbers from scratch give identical marks; BOM totals equal the model; IFC re-read reproduces part count and weight |
| 2. CNC | NC1 writer for I, U, L, B, M and RO profiles (`ST`, `BO`, `AK`, `IK`, `SI`, `SC`); plate DXF; bar nesting; plate nesting | `cutlist.pack`; ezdxf (MIT, new); later OR-Tools and spyrrow or Nestbolt | Every file parses in DSTV.Net, the Rust `dstv` crate and `dstvparser`, and loads in a fabricator's machine software |
| 3. Single-part drawings | Plate and fitting sheets: face view plus edge view, holes from a datum, thickness, grade, quantity, mark, title and revision block | `vector_pdf`, `SheetSet`, `title_blocks` | Every hole has a dimension path to the datum on the emitted objects; no annotation overlaps |
| 4. Assembly drawings | View choice by feature cover; broken views; running, chain and overall dimensions in tiers; marks with leaders; AWS A2.4 weld-symbol block library; BOM table | `hidden_lines` for convex fittings plus an analytic profile projector; build123d fallback | Model-to-drawing reconciliation passes; a checker reviews a sample set and edits per sheet are recorded |
| 5. Erection, anchor rods, revisions | Plans and elevations with marks in erected position, top-of-steel elevations, column orientation; anchor rod setting plans; drawing keys, status field, revision clouds from 2D diff, transmittal and return-status log | Existing plan and elevation code in `drafting.Drawing` | Changing one connection changes only the keys of the drawings it touches; clouds appear only around real changes |
| 6. AI assist | Retrieval of approved drawings as style templates; LLM-drafted RFIs and notes; vision cross-check of sheets against bid PDFs | An LLM API | Measured cleanup minutes per sheet fall against the Phase 4 baseline |

The order is deliberate. Phases 0 to 2 give a fabricator something useful before any drawing exists: weights that are the payment basis, bolt lists for purchasing, and NC1 files for saws, drills and burning tables. Those outputs are also the most deterministic, so they are the easiest to test. Single-part drawings come before assembly drawings because they have one view, nothing hidden and no assembly logic. Erection drawings come last because users report they are the least automatable even in commercial tools.

### The hardest problems and how commercial tools solve them

| Problem | Why it is hard | How commercial tools handle it | Python approach |
|---|---|---|---|
| Stable piece marks | Tolerance bins split near-equal parts; mirror pairs look identical to invariants; renumbering after edits reshuffles marks | Tekla: property tuple plus geometry tolerance, "Compare to old", numbering preview ([Tekla numbering preview](https://support.tekla.com/doc/tekla-structures/2025/rel_numbering_improvements)); Advance Steel: same-type buckets with length tolerance; SDS2: lowest free number, changed member re-marked | Canonical signature over allowed symmetries, explicit mirror test, persistent mark table, grade in identity |
| Readable dimensions | Full rule sets over-dimension and collide | Tekla: view-by-view rules plus integrated dimensioning, then cloning from finished drawings; SDS2 and Parabuild: AI placement | Member-local running, chain and overall dimensions; interval-graph tiers; completeness check on emitted objects |
| Each fabricator's house style | Defaults differ shop to shop and are contractual | Advance Steel drawing styles and processes ([Drawing Style Manager](https://help.autodesk.com/cloudhelp/2026/ENU/AdvSteel-Drawings/files/GUID-F76C2725-A748-4425-97E6-3CB68A77AE66.htm)); Tekla templates, Smart create, AI cloud cloning; SDS2 Python templates per fabricator | A style file per fabricator; later, retrieval over approved drawings |
| Model change after issue | Stale sheets, lost hand edits, false "up to date" | Tekla's 15-state status; Advance Steel force update vs update revision; SDS2 keeps user annotations and a Detail Complete lock | Hash keys per drawing; hand edits stored as override data and reapplied on regeneration |
| Connection-generated features | Holes and welds must exist as semantic objects before any drawing | Parametric components create cuts, fittings, bolts and welds | Connection functions emit tagged features (Phase 0) |
| GA and erection drawings | Layout judgement across the whole structure | Still manual cleanup, per user reports | Keep them plain, build them last |

### Use a hand-off to SDS2 or Tekla only as a bridge

The strongest alternative is to export members and let an incumbent detail them. SDS2 imports IFC2x3, CIS/2 or SDNF members as editable objects that can receive its connection design. It then auto-details each piecemark with fabricator-specific Python templates and exports KISS ([SDS2 Import Model](https://techsupport.sds2.com/main/Import/dsgnmain.htm), [SDS2 KISS export](https://techsupport.sds2.com/main/Export/kiss_exp.htm)). One forum user rated SDS2's drawings the best out of the box ([Autodesk forum](https://forums.autodesk.com/t5/advance-steel-forum/moving-from-tekla-to-advance-steel/td-p/6228244/page/3)). Tekla can convert IFC members to native parts and regenerate connections with AutoConnection.

The costs are real. Each hand-off needs a desktop seat and an operator, because no headless detailing call was found. Tekla production drawings need the Diamond tier. And the team's own connection results are discarded or re-derived, since both importers drop or redo bolts and welds.

**The defensible position: use the Phase 1 members-only IFC2x3 export as a cheap bridge for fabricators who already own SDS2 or Tekla, and own NC1, the bolt lists, the BOMs and single-part drawings yourself.** Those are the outputs where the connection database is the differentiator and where automation is most reliable.

## Conclusion

The most valuable early outputs of this pipeline are not drawings. Under AISC 303-22, the weights in the fabrication documents are the payment basis, field bolt lists drive purchasing, and NC1 files drive the machines. All three come out of the same feature and mark layer that drawings need. Unlike a drawing's legibility, all three can be tested for exact correctness.

A second shortcut is easy to miss. AISC 303-22 lets the fabrication model itself serve as the approval document where the contract allows it. The AISC model-review guide tracks review status per assembly, so fabricators can "release assemblies as they are approved while revising and resubmitting only those that need correction" ([AISC Model Review guide 2022](https://www.aisc.org/globalassets/aisc/publications/references/model_reviewapproval_guide_2022.pdf)). A browser viewer that shows piece marks and a review status per assembly is already halfway to that deliverable for clients whose contracts permit it.

The competitive bar is lower, and easier to measure, than "automatic shop drawings" suggests. On the available evidence (vendor wording, forum reports and Tekla's human-in-the-loop step, not any published figure), the incumbents still generate and then have people review and clean up sheets, and their AI clones past drawings rather than reasoning about new ones. The comparison that matters is cleanup minutes per sheet against a detailer's baseline, and the pipeline should record that number from its first sheet. Any lasting advantage sits in the connection layer, for two reasons. Deterministic, tagged holes, cuts and welds are what make drawings automatable. And shop-specific connection preferences are exactly what learned models fail to generalise across.
