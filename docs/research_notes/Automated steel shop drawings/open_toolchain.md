# Open-source / Python-first toolchain for steel shop drawings, CNC files and BOMs

Scope: libraries and tools a small Python team could use to turn a 3D structural steel model into 2D fabrication drawings, DSTV NC1 files, plate DXF, nesting results and BOMs. Version, star, push-date and licence figures were read from GitHub/PyPI metadata **as of 2026-11-20**. Dates taken from GitHub search listings are "last updated", not "last pushed". Where I read source code, the citation links to the file at the tag or branch I read.

---

## 1. IFC route: IfcOpenShell, IfcConvert, Bonsai drawings, IFC steel entities, IFC for fabrication, IDS

### Takeaway
IfcOpenShell (LGPL-3.0, v0.9.0) is the obvious Python base for reading IFC and producing geometry. It also produces hidden-line-removed SVG linework headlessly through `ifcopenshell.draw` and the C++ SVG serializer, which uses OpenCascade HLR. Everything that makes the linework a drawing (dimensions, tags, sheets, title blocks) lives in Bonsai. Bonsai is GPL-3 and depends on Blender (`bpy`), its drafting module is labelled "early development", and it produces DXF only by converting SVG through Inkscape and pstoedit. IFC4/4.3 has the entities steel needs (`IfcElementAssembly` with `AssemblyPlace=FACTORY`, `IfcPlate`, `IfcMember`, `IfcMechanicalFastener`, `IfcVoidingFeature` with HOLE/NOTCH/MITER/CHAMFER). The current status of the fabrication-specific model view (AISC EM.11) is unconfirmed.

### Cited Findings

**IfcOpenShell core (geometry, parsing, Python API)**
- The repo is LGPL-3.0, its default branch is `v0.9.0`, it had about 2,977 stars and was pushed 2026-11-20. Bonsai 0.9.1 alpha builds were being published daily (2026-11-18/19) — [GitHub IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell), [Releases](https://github.com/IfcOpenShell/IfcOpenShell/releases)
- The PyPI `ifcopenshell` package is at 0.9.0.post1 (uploaded 2026-10-15) with licence expression `LGPL-3.0-or-later`. `ifctester` (the IDS checker) is at 0.9.0 (2026-09-29) — [PyPI ifcopenshell](https://pypi.org/project/ifcopenshell/), [PyPI ifctester](https://pypi.org/project/ifctester/)
- The Python package ships `util` modules including `shape`, `shape_builder`, `element`, `pset`, `placement`, `representation`, `unit`, `structural` and `classification`, and `api` namespaces including `drawing`, `document`, `feature`, `profile`, `material`, `aggregate`, `structural`, `pset` and `geometry` — [util tree v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/tree/v0.9.0/src/ifcopenshell-python/ifcopenshell/util), [api tree v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/tree/v0.9.0/src/ifcopenshell-python/ifcopenshell/api)
- The source tree also contains `ifcconvert`, `ifcclash`, `ifcdiff`, `ifccsv`, `ifcpatch`, `ifc5d` (costing), `ifc2ca` (structural analysis), `svgfill` and `ifcmcp` — [src tree v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/tree/v0.9.0/src)
- For BOMs, the BOM-relevant pieces seen are `ifccsv` (tabular export of IFC elements and attributes), `ifc5d` (cost and quantities), and `util.shape`, `util.element` and `util.pset` (geometry quantities, types and property sets) — [src tree v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/tree/v0.9.0/src), [util tree v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/tree/v0.9.0/src/ifcopenshell-python/ifcopenshell/util)

**IfcConvert output formats (v0.9.0 source)**
- The geometry serializer plugins in `src/serializers` are OBJ, DAE (Collada), glTF/GLB, IGES, STEP, **SVG**, TTL/WKT, USD, XML, RocksDB and an "ifcview" format. **There is no DXF serializer.** The default output extension is `.obj` — [serializers tree v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/tree/v0.9.0/src/serializers), [IfcConvert.cpp v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/ifcconvert/IfcConvert.cpp)
- IfcConvert filters by entity, layer or attribute (`--include`, `--include+`, `--exclude`, `--exclude+`) and supports `--plan`/`--model`, `--center-model`, `--model-offset` and `--model-rotation` — [IfcConvert.cpp v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/ifcconvert/IfcConvert.cpp)
- The SVG serializer (`svg_serializer.cpp`, about 2,900 lines) uses OpenCascade `BRepAlgoAPI_Section` and `BRepAlgoAPI_Cut` for cuts and an `hlr_engine` with a `use_hlr_poly_` switch for projected linework. The header holds a variant of `Handle(HLRBRep_Algo)` (exact) and `Handle(HLRBRep_PolyAlgo)` (polygonal) — [svg_serializer.cpp v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/serializers/svg_serializer.cpp), [svg_serializer.h v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/serializers/svg_serializer.h)

**`ifcopenshell.draw` (headless SVG drawings, LGPL)**
- `draw.py` carries an LGPL-3 header (it is "part of IfcOpenShell"). It defines a `draw_settings` dataclass with these defaults: `width=297.0`, `height=420.0`, `scale=1/100`, `auto_elevation`, `auto_section`, `auto_floorplan=True`, `space_names`, `door_arcs`, `subtract_before_hlr`, `css`, `include_entities`, `exclude_entities="IfcOpeningElement"`, `drawing_guid`, `drawing_object_type` (described as 'Use IfcAnnotations with provided ObjectType for drawings (e.g. "DRAWING")'), `profile_threshold`, `cells`, `merge_cells`, `include_projection`, `hlr_poly`, `prefilter`, `include_curves` and `mirror_y`. The entry point is `main(settings, files, iterators=(), merge_projection=True, ...)` — [draw.py v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/ifcopenshell-python/ifcopenshell/draw.py)
- `main()` maps those fields onto serializer settings such as `elevation-ref-guid`, `elevation-ref`, `svg-without-storeys`, `svg-write-poly`, `svg-project`, `bounds`, `scale`, `auto-section`, `auto-elevation`, `svg-subtract-before`, `svg-poly`, `svg-prefilter` and `svg-mirror-y`. It then runs `ifcopenshell.geom.serializers.svg(buffer, settings)` and calls `sr.write(elem)` for each element — [draw.py v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/ifcopenshell-python/ifcopenshell/draw.py)
- `draw.py` builds an argparse CLI from the `draw_settings` fields, with `--<name>` and `--no-<name>` flags — [draw.py v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/ifcopenshell-python/ifcopenshell/draw.py)

**Bonsai (formerly BlenderBIM) drawing and sheet tooling**
- Bonsai source files are GPL-3 ("Bonsai is free software ... GNU General Public License ... version 3") — [svgwriter.py v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/bonsai/bonsai/bim/module/drawing/svgwriter.py)
- A drawing is an `IfcAnnotation` with `ObjectType == "DRAWING"`. The operators include `bim.add_drawing`, `bim.create_drawing`, `bim.add_annotation`, `bim.add_annotation_type`, `bim.add_sheet`, `bim.add_drawing_to_sheet`, `bim.create_sheets` and `bim.add_drawing_style` — [operator.py v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/bonsai/bonsai/bim/module/drawing/operator.py)
- `create_drawing` configures `ifcopenshell.geom.serializers.svg` with `svg-poly=True`, `svg-project=True`, `svg-subtract-before="always"`, `svg-prefilter`, `svg-segment-projection`, `elevation-ref-guid=<camera GlobalId>` and `profile-threshold=10000`. A code comment says "Objects with more than these edges are rendered as wireframe instead of HLR for optimisation". There are two cut modes, `BISECT` and `OPENCASCADE`, and `svgfill` builds the filled cut polygons — [operator.py v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/bonsai/bonsai/bim/module/drawing/operator.py)
- Annotations are drawn into SVG by `SvgWriter` (svgwrite-based), whose methods each take a `bpy.types.Object`: `draw_dimension_annotations`, `draw_angle_annotations`, `draw_radius_annotations`, `draw_diameter_annotations`, `draw_text_annotation`, `draw_leader_annotation`, `draw_section_annotation`, `draw_elevation_annotation`, `draw_grid_annotation`, `draw_break_annotations`, `draw_plan_level_annotation` and a revision-cloud helper — [svgwriter.py v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/bonsai/bonsai/bim/module/drawing/svgwriter.py)
- Sheets are built by `sheeter.SheetBuilder().build(sheet)` on an `IfcDocumentInformation`. PDF and DXF come from user-configured shell commands, for example `[["inkscape", "svg", "-o", "pdf"]]` for PDF, and `[["inkscape","svg","-o","eps"], ["pstoedit","-dt","-f","dxf:-polyaslines -mm","eps","dxf",...]]` for DXF — [operator.py v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/bonsai/bonsai/bim/module/drawing/operator.py), [sheeter.py v0.9.0](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/bonsai/bonsai/bim/module/drawing/sheeter.py)
- The official guide page says it is "incomplete", calls the Drafting module "still in early development" and requires Inkscape because drafting is "heavily based on SVG files" — [Bonsai docs: Drawings](https://docs.bonsaibim.org/studio/guides/drawings/index.html)
- In a 2024 GitHub discussion, a maintainer confirmed that the sheeter places drawings at a hard-coded 30,30 (Moult: "just get it working" code). A collaborator reported that sheet SVGs were only generated through the UI's `add_sheet`. A contributor stored drawing placement in a pset because `IfcDocumentInformationRelationship` cannot cleanly hold a placement per sheet — [IfcOpenShell discussion #4462](https://github.com/IfcOpenShell/IfcOpenShell/discussions/4462)
- `endrawing` (brunopostle) automatically generates GA plans and elevations per building, runs as a CLI (`python endrawing.py in.ifc out.ifc --scale 50 --titleblock A1`) or inside Bonsai, and is idempotent. It covers buildings, not steel assemblies, and GitHub detects no licence — [endrawing](https://github.com/brunopostle/endrawing)
- The OSArch wiki says Bonsai SVG sheets "can be easily converted into pdf ... or dxf" — [OSArch wiki](https://wiki.osarch.org/bonsai-exporting-2d-documentation/) (search snippet only)

**IFC4 / IFC4.3 entities relevant to steel**
- `IfcElementAssembly`: "Steel construction assemblies, such as trusses and different kinds of frames, can be represented by the IfcElementAssembly entity". It must be decomposed via `IfcRelAggregates`, can be nested, and lists `IfcMember`, `IfcPlate` and `IfcElementComponent` as parts. Parts of an assembly "shall not be additionally contained in the project spatial hierarchy" — [IFC4.3 IfcElementAssembly](https://github.com/buildingSMART/IFC4.3.x-development/blob/ifc4.3-main/docs/schemas/core/IfcProductExtension/Entities/IfcElementAssembly.md)
- `IfcAssemblyPlaceEnum` has the values `SITE`, `FACTORY` and `NOTDEFINED`. `IfcElementAssemblyTypeEnum` includes `ACCESSORY_ASSEMBLY`, `BEAM_GRID`, `BRACED_FRAME`, `GIRDER`, `RIGID_FRAME`, `TRUSS`, `CROSS_BRACING`, `DECK` and `MAST`, among others — [IfcAssemblyPlaceEnum](https://github.com/buildingSMART/IFC4.3.x-development/blob/ifc4.3-main/docs/schemas/core/IfcProductExtension/Types/IfcAssemblyPlaceEnum.md), [IfcElementAssemblyTypeEnum](https://github.com/buildingSMART/IFC4.3.x-development/blob/ifc4.3-main/docs/schemas/core/IfcProductExtension/Types/IfcElementAssemblyTypeEnum.md)
- `IfcVoidingFeature` (new in IFC4) is "a modification of an element which reduces its volume ... by cutting, drilling, or milling". It may use a CSG representation whose attributes "directly correspond with feature parameters, for example diameter of circular holes". Its `PredefinedType` values are `CUTOUT`, `NOTCH`, `HOLE` ("circular or slotted or threaded hole"), `MITER`, `CHAMFER`, `EDGE`, `USERDEFINED` and `NOTDEFINED` — [IfcVoidingFeature](https://github.com/buildingSMART/IFC4.3.x-development/blob/ifc4.3-main/docs/schemas/domain/IfcStructuralElementsDomain/Entities/IfcVoidingFeature.md), [IfcVoidingFeatureTypeEnum](https://github.com/buildingSMART/IFC4.3.x-development/blob/ifc4.3-main/docs/schemas/domain/IfcStructuralElementsDomain/Types/IfcVoidingFeatureTypeEnum.md)
- `IfcMechanicalFastener` is a subtype of `IfcElementComponent`. IFC4.3 recommends `IfcRelAssociatesClassification` with `IfcClassificationReference` for a standard fastener designation, for example 'EN 14399-4' — [IFC4.3 IfcMechanicalFastener](https://ifc43-docs.standards.buildingsmart.org/IFC/RELEASE/IFC4x3/HTML/lexical/IfcMechanicalFastener.htm) (search snippet only; the page could not be fetched)

**IFC for steel fabrication (AISC EM.11 / buildingSMART)**
- The AISC model view docs ("Final Steel Detailing Model", em11v3) for `IfcMechanicalFastener` say: Placement is required on import and export; curve set, polyline path and mapped geometry are optional; Element Decomposition and Realizing Connection are optional; Bolt, Nut and Washer property sets map to `AISC_EM11` psets; and **NominalDiameter, NominalLength and Tag are out of scope (must not be set)**, with ObjectType carrying the designation — [em11v3 IfcMechanicalFastener](https://bsi-infraroom.github.io/ifc4steelfabrication-documentation/em11v3/schema/ifcsharedcomponentelements/lexical/ifcmechanicalfastener.htm)
- The docs repo `bSI-InfraRoom/ifc4steelfabrication-documentation` was created and last pushed on 2024-02-28 and has no licence — [GitHub repo](https://github.com/bSI-InfraRoom/ifc4steelfabrication-documentation)
- An older ENR article describes the AISC project as a neutral IFC file replacing multiple exports. Phase 1 was a proof of concept for a single beam or column, with "nine software vendors and five machinery manufacturers" involved — [ENR](https://www.enr.com/articles/8967-american-institute-of-steel-construction-pushes-more-automated-production-of-steel-structures?page=2) (date not shown in the snippet; it appears to be from the early 2010s)
- An ISARC 2017 paper describes buildingSMART working with FICEP, Steel Projects, Tekla and HGG on IFC for robotised fabrication cells — [ISARC 2017 Paper 089](https://www.iaarc.org/publications/fulltext/ISARC2017-Paper089.pdf) (search snippet)
- Autodesk Advance Steel help describes an "AISC Steel Detailing MVD" IFC export based on IFC2x3 — [Autodesk help](https://help.autodesk.com/cloudhelp/2016/ENU/AdvSteel-WN/files/GUID-8BE01CB2-C04C-4F17-83C5-D4573962682C.htm) (search snippet). **Conflict:** the em11v3 docs are hosted under an "ifc4steelfabrication" name, which implies IFC4, and the fetched page does not state the base schema.

**Standards status**
- ISO 16739-1:2024 (IFC 4.3 ADD2, 2nd edition, 496 pages) was published 2024-03 — [ISO 16739-1:2024](https://www.iso.org/standard/84123.html) (search snippet). Nordic BIM gives January 2024 as the approval date — [Nordic BIM](https://www.nordicbim.com/knowledge/en/ifc-4.3) (snippet)
- IDS 1.0 was approved by buildingSMART on 6 June 2024 — [MDPI Buildings 15(3):378](https://www.mdpi.com/2075-5309/15/3/378), [ingenieur.de](https://www.ingenieur.de/fachmedien/bauingenieur/digitalisierung-bauingenieur/neuer-standard-ids-v1-0-von-buildingsmart/) (both search snippets)

### Inferences
- **The IFC route splits along a licence and runtime line.** Linework (projection, HLR, section cuts, cut fills) comes from the LGPL C++/Python layer and runs headless in plain Python via `ifcopenshell.draw` or `ifcopenshell.geom.serializers.svg`. Dimensions, tags, sheet composition and title blocks come from Bonsai, which is GPL-3 and takes `bpy` objects. A commercial pipeline would reuse the first part and rebuild the second.
- `ifcopenshell.draw` is tuned for architectural drawings (storeys, space names, door arcs, A3 bounds, 1:100). For steel part and assembly drawings you would point `drawing_guid` at a camera `IfcAnnotation` you create per assembly, or call OCC HLR yourself on per-part shapes. The second is probably simpler for single-part views.
- Bonsai's DXF path (SVG → EPS → pstoedit → DXF polylines) gives DXF without DIMENSION entities, blocks or layer semantics. It is not usable as a CAD deliverable for fabricators who expect live dimensions.
- For CNC, the useful IFC data is `IfcVoidingFeature` (HOLE, NOTCH, MITER, CHAMFER) plus opening elements, profile definitions (`IfcProfileDef` via `ifcopenshell.util`/`api.profile`), and assembly decomposition with `AssemblyPlace=FACTORY`. Many authoring tools model holes as plain boolean openings rather than features, so an NC1 writer will usually need to recover holes geometrically, for example by detecting cylinders.
- IDS plus `ifctester` can be used as a gate that checks a model has fabrication-grade data (profiles, grades, assembly marks) before generating drawings.

### Gaps
- I could not confirm the current status, latest version or base schema (IFC2x3 vs IFC4) of AISC EM.11: aisc.org returned HTTP 403, and the docs repo has a single 2024 push. Machine or vendor support today is unknown.
- I did not test whether Bonsai drawings can be generated headlessly with `blender --background` scripts, which would be possible in principle but GPL. Nor did I check whether the 2024 hard-coded 30,30 sheet placement still applies in 0.9.x.
- I did not verify the `IfcMechanicalFastenerTypeEnum` items or whether `ifcopenshell.geom` in 0.9 can hand back native OCC `TopoDS_Shape` objects to Python (needed to feed pythonOCC/OCP HLR directly). Check the 0.9 geometry settings docs.
- I did not verify function-level BOM and quantity entry points (for example which `ifcopenshell.util.shape` functions give net weight or painted area, or `ifccsv` options) for a steel BOM (mark, profile, length, weight, grade, quantity).
- I found no open-source IFC → DSTV converter. The GitHub repository search for "ifc nc1", "ifc steel" and "ifcopenshell steel" returned nothing relevant; code search was not done.

---

## 2. CAD kernels and hidden-line removal: OCCT/pythonOCC, CadQuery/build123d, FreeCAD TechDraw, Blender Freestyle, trimesh

### Takeaway
Every serious open-source option for proper hidden-line views ends in OpenCascade's HLR (`HLRBRep_Algo` exact, or `HLRBRep_PolyAlgo` polygonal). build123d (Apache-2.0) wraps it most cleanly in Python: `project_to_viewport` and the `Drawing(...)` class, then `ExportSVG`/`ExportDXF`. FreeCAD TechDraw is the most complete open-source drawing system (sections, details, dimensions, balloons, hatches), but it is heavy, its PDF/SVG page export lives in the GUI module, and its LGPL desktop runtime does not embed easily. Blender Freestyle and trimesh are not suited to dimensioned shop drawings.

### Cited Findings

**OpenCascade HLR**
- OCCT docs: "HLRBRep_Algo allows working with the shape itself, whereas HLRBRep_PolyAlgo works with a polyhedral simplification of the shape. When you use HLRBRep_Algo, you obtain an exact result, whereas, when you use HLRBRep_PolyAlgo, you reduce the computation time, but obtain polygonal segments." With `HLRBRep_Algo` you call `Add`, `Projector(HLRAlgo_Projector)`, `Update` and `Hide`. `HLRBRep_HLRToShape` and `HLRBRep_PolyHLRToShape` extract visible and hidden sharp, smooth, sewn and outline edges. Points and infinite faces or lines are not processed — [OCCT modeling_algos.md](https://github.com/Open-Cascade-SAS/OCCT/blob/master/dox/user_guides/modeling_algos/modeling_algos.md)
- OCCT is LGPL-2.1 plus `OCCT_LGPL_EXCEPTION.txt`. The latest release is V8.0.1 (2026-07-30) — [OCCT repo](https://github.com/Open-Cascade-SAS/OCCT)
- pythonocc-core is LGPL-3.0, at release 8.0.1.2 (2026-10-14), with about 2,001 stars. Its `Extend/TopologyUtils.py` imports `HLRBRep_Algo`, `HLRBRep_HLRToShape` and `HLRAlgo_Projector` — [pythonocc-core](https://github.com/tpaviot/pythonocc-core), [TopologyUtils.py](https://github.com/tpaviot/pythonocc-core/blob/master/src/Extend/TopologyUtils.py)
- OCP (the CadQuery bindings) is Apache-2.0 at 8.0.1.1, and the PyPI `cadquery-ocp` package is at 8.0.1.1.0 (2026-10-05) — [OCP](https://github.com/CadQuery/OCP), [PyPI cadquery-ocp](https://pypi.org/project/cadquery-ocp/)

**build123d (Apache-2.0, v0.13.0, 2026-09-21)**
- `Drawing(shape, *, look_at=None, look_from=(1,-1,1), look_up=(0,0,1), with_hidden=True, focus=None)` runs `HLRBRep_Algo` (exact) and exposes `.visible_lines` (sharp, smooth and outline edges) and `.hidden_lines` — [exporters.py](https://github.com/gumyr/build123d/blob/dev/src/build123d/exporters.py)
- `project_to_viewport(...)` is defined on 3D shapes and compounds — [three_d.py](https://github.com/gumyr/build123d/blob/dev/src/build123d/topology/three_d.py), [composite.py](https://github.com/gumyr/build123d/blob/dev/src/build123d/topology/composite.py)
- `ExportDXF(version=ezdxf.DXF2013, unit=Unit.MM, color=None, line_weight=None, line_type=None)` provides `.add_layer(name, color=..., line_type=LineType.DASHED)`, `.add_shape(shape, layer="")` and `.write(path)`. It is built on ezdxf. `ExportSVG` has the same `add_layer`/`add_shape`/`write` pattern — [exporters.py](https://github.com/gumyr/build123d/blob/dev/src/build123d/exporters.py)
- The `drafting.py` module provides `Draft`/`Drafting` settings, `ArrowHead`, `Arrow`, `DimensionLine` (path, draft, label, arrows, tolerance, label_angle), `ExtensionLine` and `TechnicalDrawing` (a border and title block with A0–A10, Letter, Legal and Ledger page sizes, title, drawing number, sheet number and scale). All are `BaseSketchObject` subclasses, so they are sketch geometry — [drafting.py](https://github.com/gumyr/build123d/blob/dev/src/build123d/drafting.py)
- Repo: about 3,785 stars, pushed 2026-11-19 — [build123d](https://github.com/gumyr/build123d); [PyPI build123d](https://pypi.org/project/build123d/)

**CadQuery (v2.8.0, 2026-06-20)**
- `getSVG(shape, opts)` takes options including `projectionDir` (default `(-1.75, 1.1, 5)`) and `showHidden` (default True) and uses the `hlr` helper from `..shapes`. `DxfDocument` (built on ezdxf) has `add_layer` and `add_shape` and writes lines, circles, ellipses and splines — [svg.py](https://github.com/CadQuery/cadquery/blob/master/cadquery/occ_impl/exporters/svg.py), [dxf.py](https://github.com/CadQuery/cadquery/blob/master/cadquery/occ_impl/exporters/dxf.py)
- GitHub reports the licence as NOASSERTION, while PyPI lists "Apache Public License 2.0". The repo has about 6,145 stars — [CadQuery](https://github.com/CadQuery/cadquery), [PyPI cadquery](https://pypi.org/project/cadquery/)

**FreeCAD TechDraw (FreeCAD 1.1.4, 2026-09-28, LGPL-2.1)**
- The App-side Python module functions are `edgeWalker`, `findOuterWire`, `findShapeOutline`, `viewPartAsDxf`, `viewPartAsSvg`, `writeDXFView`, `writeDXFPage`, `findCentroid`, `makeExtentDim(DrawViewPart, [edges], direction)`, `makeDistanceDim(DrawViewPart, dimType, fromPoint, toPoint)`, `makeDistanceDim3d(...)`, `makeGeomHatch(face, ...)`, `project`, `projectEx`, `projectToDXF`, `exportSVGEdges`, `makeLeader` and `nearestFraction` — [AppTechDrawPy.cpp](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/TechDraw/App/AppTechDrawPy.cpp)
- The GUI-side module provides `export`, `exportPageAsPdf`, `exportPageAsSvg` and Qt scene helpers such as `addQGIToView` and `getSceneForPage` — [AppTechDrawGuiPy.cpp](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/TechDraw/Gui/AppTechDrawGuiPy.cpp)
- The App document objects include `DrawPage`, `DrawProjGroup`, `DrawViewPart`, `DrawViewSection`, `DrawViewDetail`, `DrawViewDimension`, `DrawViewDimExtent`, `DrawViewBalloon`, `DrawHatch`, `DrawGeomHatch`, `DrawViewSpreadsheet`, `DrawViewSymbol` and `CosmeticExtension` — [TechDraw/App tree](https://github.com/FreeCAD/FreeCAD/tree/main/src/Mod/TechDraw/App)
- Repo: about 35.6k stars, release 1.1.4 on 2026-09-28 — [FreeCAD](https://github.com/FreeCAD/FreeCAD)

**Blender Freestyle**
- The Freestyle SVG Exporter add-on exports Freestyle line renders to SVG and can fill contours with material colours. It exports base colour, alpha, thickness and dashes with modifiers not applied. Fill layering is imperfect (the docs suggest fixing it in Inkscape), and because Freestyle styles per point while SVG styles per path, some output cannot be reproduced — [Blender 4.1 manual](https://docs.blender.org/manual/en/4.1/addons/render/render_freestyle_svg.html) (search snippet)

**trimesh (MIT, 5.2.1, 2026-11-12)**
- `trimesh.path.polygons.projected(mesh, normal, origin=None, ...)` will "Project a mesh onto a plane and then extract the polygon that outlines the mesh projection". It works by unioning padded polygons. `Trimesh` also has `section`, `section_multiplane`, `slice_plane`, `outline` and `projected(normal)`, and path export supports DXF and SVG — [polygons.py](https://github.com/mikedh/trimesh/blob/main/trimesh/path/polygons.py), [base.py](https://github.com/mikedh/trimesh/blob/main/trimesh/base.py), [path/exchange](https://github.com/mikedh/trimesh/tree/main/trimesh/path/exchange)

### Inferences
- **Recommended kernel path:** IFC → OCC B-rep per part or assembly → build123d `Drawing`/`project_to_viewport` (exact HLR) for orthographic views, then section views by `BRepAlgoAPI_Section` or a cut, then your own dimension logic → ezdxf for output. Exact HLR keeps circles and arcs (bolt holes) as true arcs, which matters for DXF dimensioning and readability. PolyAlgo returns segments.
- build123d and CadQuery "dimensions" are drawn geometry (`BaseSketchObject`). Exported to DXF they become lines, arcs and filled faces, **not** DIMENSION entities, so they are fine for PDF but not for editable CAD.
- FreeCAD TechDraw has the richest feature set (`DrawViewSection`, `DrawViewDetail`, balloons, hatching, extent dimensions). The cost is running a FreeCAD runtime (Qt, Coin, a large install) and LGPL-2.1, and PDF page export lives in `TechDrawGui`, which suggests a GUI or offscreen Qt context is needed. App-side `writeDXFPage` may avoid that, but this is unverified.
- trimesh is useful for fast silhouettes, sections and BOM quantities (volume, area) from meshes, but it gives no hidden-line classification of interior edges. That makes it unsuitable for shop-drawing views on its own.
- Blender Freestyle gives raster-style line art from a render pass, with no model semantics and no dimensions. It suits presentation, not shop drawings.

### Gaps
- The FreeCAD wiki (TechDraw API, headless use) was blocked by bot protection, so I could not confirm whether `writeDXFPage` and section views compute in `FreeCADCmd` without the GUI.
- I did not research FreeCAD BIM/Arch (NativeIFC) in this pass. I have no evidence on how well it imports steel IFC assemblies or connections into TechDraw.
- I have no Blender 4.2+ evidence on whether the Freestyle SVG exporter moved to the extensions platform or changed.
- I found no benchmarks of HLR performance on large steel assemblies, exact vs poly.

---

## 3. 2D output: ezdxf, SVG libraries, PDF sheets, proper CAD dimensions

### Takeaway
ezdxf (MIT, 1.4.5, actively maintained) is the only Python library found here that writes real DXF `DIMENSION` entities (linear, aligned, angular, arc, radius, diameter, ordinate), blocks, layouts, paper-space viewports and page setup. Its `drawing` add-on can then render DXF to SVG, PDF or PNG for sheet output. For PDF there are licence-clean options (reportlab BSD, matplotlib, ezdxf's SVG backend). PyMuPDF is AGPL unless you buy a commercial licence, and svgwrite, which Bonsai uses, is archived.

### Cited Findings
- ezdxf is MIT, at PyPI 1.4.5 (2026-10-16), with about 1,541 stars and a push on 2026-11-20 — [ezdxf GitHub](https://github.com/mozman/ezdxf), [PyPI ezdxf](https://pypi.org/project/ezdxf/)
- The dimension factory methods on layouts are `add_linear_dim`, `add_multi_point_linear_dim`, `add_aligned_dim`, `add_angular_dim_2l`, `add_angular_dim_3p`, `add_angular_dim_cra`, `add_angular_dim_arc`, `add_arc_dim_3p`, `add_arc_dim_cra`, `add_arc_dim_arc`, `add_diameter_dim`, `add_diameter_dim_2p`, `add_radius_dim`, `add_radius_dim_2p`, `add_radius_dim_cra`, `add_ordinate_dim`, `add_ordinate_x_dim` and `add_ordinate_y_dim` — [graphicsfactory.py](https://github.com/mozman/ezdxf/blob/master/src/ezdxf/graphicsfactory.py)
- Dimensions are created in two steps: `dim = msp.add_linear_dim(base=(3, 2), p1=(0, 0), p2=(3, 0), dimstyle="EZDXF")` then `dim.render()`. The render step is the "Necessary second step to create the BLOCK entity with the dimension geometry", because AutoCAD needs an anonymous block while BricsCAD renders without it. The factory returns a `DimStyleOverride`, and overrides take a DIMVAR dict (`override={"dimtad": 4}`) or helpers such as `set_tick`, `set_arrow`, `set_tolerance` and `set_limits`. Limits and tolerances need R2000+, background fill and dimension linetypes need R2007, and the tutorial uses `ezdxf.new("R2010", setup=True)`. ezdxf does not implement every DIMSTYLE variable, and text width is estimated unless Matplotlib is installed — [ezdxf linear dimension tutorial](https://ezdxf.mozman.at/docs/tutorials/linear_dimension.html)
- Paper-space layout methods include `page_setup(...)`, `add_viewport(...)`, `reset_viewports()`, `set_plot_type`, `set_plot_style("ezdxf.ctb")` and `set_plot_window(...)` — [layout.py](https://github.com/mozman/ezdxf/blob/master/src/ezdxf/layouts/layout.py)
- The `ezdxf.addons.drawing` package contains modules `frontend`, `svg`, `matplotlib`, `pymupdf`, `pyqt`, `hpgl2`, `dxf`, `json` and `layout`, among others. Other add-ons include `odafc`, `binpacking`, `tablepainter`, `dimlines`, `importer`, `r12writer`, `text2path` and `iterdxf` — [drawing add-on tree](https://github.com/mozman/ezdxf/tree/master/src/ezdxf/addons/drawing), [addons tree](https://github.com/mozman/ezdxf/tree/master/src/ezdxf/addons)
- svgwrite is **archived** on GitHub (last push 2024-02-24), with last PyPI release 1.4.3 (2022-07-14) under MIT. drawsvg 2.5.1 was released 2026-11-19 — [svgwrite](https://github.com/mozman/svgwrite), [PyPI svgwrite](https://pypi.org/project/svgwrite/), [PyPI drawsvg](https://pypi.org/project/drawsvg/)
- PyMuPDF 2.1 (2026-11-02) is licensed "Dual Licensed - GNU AFFERO GPL 3.0 or Artifex commercial", and GitHub shows AGPL-3.0 — [PyPI pymupdf](https://pypi.org/project/pymupdf/), [PyMuPDF GitHub](https://github.com/pymupdf/PyMuPDF)
- reportlab 5.1.0 (2026-10-22) is under a BSD licence. matplotlib is at 3.11.2 (2026-09-11). cairosvg 2.9.1 and svglib 2.4.0 (SVG → PDF) are both LGPL-3.0-or-later. shapely 2.2.0 is BSD-3-Clause — [reportlab](https://pypi.org/project/reportlab/), [matplotlib](https://pypi.org/project/matplotlib/), [cairosvg](https://pypi.org/project/cairosvg/), [svglib](https://pypi.org/project/svglib/), [shapely](https://pypi.org/project/shapely/)
- build123d's `ExportDXF` and CadQuery's `DxfDocument` both write through ezdxf, with build123d defaulting to DXF2013 — [build123d exporters.py](https://github.com/gumyr/build123d/blob/dev/src/build123d/exporters.py), [cadquery dxf.py](https://github.com/CadQuery/cadquery/blob/master/cadquery/occ_impl/exporters/dxf.py)

### Inferences
- **Proposed sheet architecture:** one DXF per drawing. Model space holds the 1:1 part or assembly views as blocks inserted with scale, and `DIMENSION` entities are created with `add_*_dim(...).render()` against the 1:1 geometry. A paper-space layout per sheet gets a `page_setup` (A1/A3), viewports at a fixed scale, and a title block as a block with ATTRIBs. PDF and SVG then come from `ezdxf.addons.drawing` with the SVG or matplotlib backend. This keeps a single source of truth, and fabricators who open the DXF get live dimensions.
- Shop-drawing semantics that ezdxf does not supply have to be written in-house: automatic dimension placement (chain or ordinate dimensions from a datum, hole groups, collision avoidance), part marks and balloons, weld symbols (an AWS A2.4/ISO 2553 symbol block library), BOM tables (ezdxf `tablepainter` or MTEXT), and revision clouds.
- Avoid PyMuPDF in a closed-source SaaS or distributed product unless you buy Artifex's commercial licence, since AGPL network use triggers source disclosure. reportlab (BSD) or ezdxf's SVG backend plus an LGPL converter are cleaner.
- Do not build new code on svgwrite (archived). Use drawsvg, lxml, or ezdxf's SVG backend.

### Gaps
- I did not verify which DXF versions ezdxf can write beyond the R12/R2000/R2007/R2010/R2013 references above, nor how well ezdxf-rendered DIMENSION blocks round-trip in AutoCAD, BricsCAD or nesting CAM imports for steel shop drawings.
- I did not confirm what the `odafc` add-on needs at runtime. From its name it probably wraps the external ODA File Converter for DWG, which is not open source.
- I found no open-source Python library for weld symbols or steel shop-drawing conventions (part-mark callouts, hole tables).

---

## 4. CNC: DSTV NC1, plate DXF, 2D nesting, linear bar nesting

### Takeaway
DSTV NC1 is a plain-text, block-structured format that is simple to write. The most widely circulated English copy of the spec is the 7th edition (July 1998). There are open readers in C#, Rust, Python, Go and JavaScript, but I found **no mature open-source Python NC1 *writer***, so expect to write one, roughly a few hundred lines, and validate it with an existing parser or viewer. For plates, ezdxf DXF plus an open nester works: sparrow/spyrrow (MIT, state of the art, strip packing), Nestbolt (MIT, fixed sheets), libnest2d/pynest2d (LGPL-3) and Deepnest. Linear bar nesting is a classic 1D cutting-stock problem, solvable with OR-Tools or PuLP (MIT examples exist).

### Cited Findings

**DSTV NC1 specification**
- The English translation of the spec is "Recommendations of the DSTV commission July 1998 (7th Edition)", version 980511, which "delete[s] and replace[s] all the previous ones". It notes "In case of problems, only the german version is valid" — [SlideShare copy of DSTV NC standard](https://www.slideshare.net/slideshow/nc-dstvinterface/55670472) (as summarised by a fetch tool; check against the PDF)
- The blocks are `ST` (start of piece description/header), `EN` (end), `BO` (holes), `SI` (numbering/marking text), `AK` (external contour), `IK` (internal contour), `PU` (powder marking), `KO` (punch marking), `SC` (cut: saw/cutting), `TO` (tolerance), `UE` (camber/preform), `PR` (profile description), `KA` (bending), `E0`–`E9` (plane definitions) with plane-specific variants (`B0`–`B9`, `S0`–`S9`, `A0`–`A9`, `I0`–`I9`, `P0`–`P9`, `K0`–`K9`), and `**` comment lines. `IN` (information) is mentioned in the text — [SlideShare DSTV](https://www.slideshare.net/slideshow/nc-dstvinterface/55670472)
- The ST header fields, in order, are: order id, drawing id, phase id, piece id, steel quality, quantity, profile, code profile, length, profile height, flange width, flange thickness, web thickness, radius, weight per metre, painting surface per metre, web start and end cut angles, flange start and end cut angles, and four text lines. The profile codes are `I`, `L`, `U`, `B` (plates), `RU` (round), `RO` (round tube), `M` (rectangular tube), `C`, `T` and `SO` (special). The face codes are `o` (top flange), `v` (front/web), `u` (bottom flange) and `h` (behind) — [SlideShare DSTV](https://www.slideshare.net/slideshow/nc-dstvinterface/55670472)
- **Cross-check against code:** the Rust `dstv` crate recognises `ST`, `EN`, `BO`, `SC`, `KA`, `AK`, `IK` and `SI` and maps faces `v`→Front, `o`→Top, `u`→Bottom, `h`→Behind — [tluijken/dstv src](https://github.com/tluijken/dstv/tree/main/src). DSTV.Net's header model lists the same ST fields and profile codes `I`/`L`/`U`/`B`, though its README table omits flange thickness — [DSTV.Net README](https://github.com/Baseflow/DSTV.Net). OpenSteel parses `BO`, `AK`, `IK`, `SI`, `PU` and `KO` — [OpenSteel](https://github.com/azwsd/OpenSteel)
- On DSTV contour rules (from search snippet): a hole described by BO "can only be described by this block", and the outer contour can be given by SC or AK, with a recommendation to use only one of the two — [SlideShare DSTV](https://www.slideshare.net/slideshow/nc-dstvinterface/55670472)

**Open-source DSTV readers and writers (all as of 2026-11-20)**

| Project | Lang | Licence | Activity | What it does |
|---|---|---|---|---|
| [Baseflow/DSTV.Net](https://github.com/Baseflow/DSTV.Net) | C# | MIT | pushed 2026-11-09, ~9★ | Parser (header, contours, holes), SVG render; NuGet `DSTV.Net` |
| [tluijken/dstv](https://github.com/tluijken/dstv) | Rust | MIT | pushed 2026-03-18, ~4★ | Parser and `to_svg()`; elements OuterBorder, InnerBorder, Cut, Bend, Slot, Hole, Numeration |
| [serg-you-lin/dstvparser](https://github.com/serg-you-lin/dstvparser) / [PyPI dstvparser 0.1.2](https://pypi.org/project/dstvparser/) | Python | README says MIT; GitHub detects none | pushed 2026-01-06, ~3★ | Reader for `.nc`/`.nc1`; detects inclined flange and web cuts; README says NC1 support is "incomplete due to the lack of available sample files" |
| [TheRedJMMonkey/DStVToSTEP](https://github.com/TheRedJMMonkey/DStVToSTEP) | Python | MIT | pushed 2025-10-24 | NC/NC1 → STEP via CadQuery and a PySide6 GUI; warns "DStV-NC exporters are often buggy and imprecise" |
| [thearnkey/dstv_parser](https://github.com/thearnkey/dstv_parser) | Go | none | 2026-11-13, 0★ | Parser for NC1 and linear cutting data |
| [azwsd/OpenSteel](https://github.com/azwsd/OpenSteel) | JS | **custom non-commercial** | pushed 2026-09-23 | DSTV viewer, profile library, linear nesting; "Commercial use is strictly prohibited" without agreement |
| [junjie-he/dstv-nc-ontology](https://github.com/junjie-he/dstv-nc-ontology) | Python | MIT | 2025-03 | DSTV ontology (research) |

- No Python package named `dstv`, `nc1` or `pydstv` exists on PyPI — PyPI JSON lookups returned not-found for each ([PyPI](https://pypi.org/))

**2D plate nesting**

| Project | Lang / Python access | Licence | Status | Notes |
|---|---|---|---|---|
| [JeroenGar/sparrow](https://github.com/JeroenGar/sparrow) | Rust | MIT | v0.3.0 (2026-10-01), ~454★ | "State-of-the-art nesting heuristic for 2D irregular strip packing", built on jagua-rs; paper [arXiv 2509.13329](https://doi.org/10.48550/arXiv.2509.13329) |
| [PaulDL-RS/spyrrow](https://github.com/PaulDL-RS/spyrrow) / [PyPI spyrrow 0.9.0](https://pypi.org/project/spyrrow/) | Python wrapper | MIT | 2026-10-21, ~37★ | "Python wrapper of Sparrow ... 2D irregular strip packing" |
| [JeroenGar/jagua-rs](https://github.com/JeroenGar/jagua-rs) | Rust | MPL-2.0 | ~223★ | Collision-detection engine for 2D nesting |
| [TexasCoding/ironnest](https://github.com/TexasCoding/ironnest) / [PyPI ironnest 0.6.2](https://pypi.org/project/ironnest/) | Rust + PyO3 | MPL-2.0 | 2026-07-11, ~5★ | "Deterministic, embeddable true-shape 2D nesting engine", forked from jagua-rs |
| [skulitom/Nestbolt](https://github.com/skulitom/Nestbolt) | CLI / browser / MCP | MIT | v0.1.0 (2026-10-14), ~18★ | Fixed-sheet nesting, SVG/DXF in and out; **self-reported** benchmark claims 8.5% less material at the median than the best of Deepnest, SVGnest and Sparrow at 60 s |
| [Ultimaker/pynest2d](https://github.com/Ultimaker/pynest2d) on [libnest2d](https://github.com/Ultimaker/libnest2d) | Python bindings (C++) | LGPL-3.0 | 2026-06-25, ~41★ | "Python bindings for libnest2d"; not on PyPI |
| [Jack000/Deepnest](https://github.com/Jack000/Deepnest) / [deepnest-next](https://github.com/deepnest-next/deepnest) | Electron/JS | Jack000: no licence detected; deepnest-next: MIT file ("Deepnest Contributors") | ~1,192★ / ~217★ | Desktop nester; C# ports exist ([DeepNestPort](https://github.com/fel88/DeepNestPort), MIT) |
| [Jack000/SVGnest](https://github.com/Jack000/SVGnest) | JS | MIT | last push 2024-02-01 | Browser-based nester by the same author as Deepnest |
| [fontanf/packingsolver](https://github.com/fontanf/packingsolver) | C++ | MIT | updated 2026-11-20, ~334★ | "A solver for (geometrical) packing problems"; supported problem types not verified |

**Linear (1D) bar nesting**
- [emadehsan/csp](https://github.com/emadehsan/csp): Python, MIT, ~158★, "Algorithm for Cutting Stock Problem using Google OR-Tools". [fdabrandao/vpsolver](https://github.com/fdabrandao/vpsolver): arc-flow vector packing solver, BSD-3. OR-Tools is at 9.15 (Apache-2.0) and PuLP at 4.3.1 (MIT) — [csp](https://github.com/emadehsan/csp), [vpsolver](https://github.com/fdabrandao/vpsolver), [PyPI ortools](https://pypi.org/project/ortools/), [PyPI pulp](https://pypi.org/project/pulp/)
- ezdxf includes a `binpacking` add-on (scope not verified) — [ezdxf addons tree](https://github.com/mozman/ezdxf/tree/master/src/ezdxf/addons)

### Inferences
- **Writing NC1 from IFC is low risk.** It needs a per-part local frame aligned to profile faces (o/v/u/h), contour extraction (AK) per face from planar faces of the B-rep, hole detection (BO: x, y, diameter, depth, plus slot extensions) from cylindrical faces, and end-cut angles. Round-trip test it through DSTV.Net or the Rust `dstv` SVG renderer, or the Python `dstvparser`, and through a vendor viewer before shipping.
- Strip packing (sparrow/spyrrow) minimises the length used on one fixed-width strip, which fits plasma or laser cutting off coil or long plate but not standard fixed-size sheets with remnants. For fixed sheets, use Nestbolt, libnest2d or Deepnest, or wrap sparrow with a sheet-assignment loop.
- Bar nesting for steel needs kerf, saw end trims, mitre-cut length allowances and stock-length catalogues. All of these drop straight into an OR-Tools column-generation or arc-flow model, and the existing MIT examples are a starting point rather than a finished tool.
- Plate DXF for burning tables should be a clean single-layer outer contour plus inner contours and hole circles, with marking text on a separate layer. ezdxf covers that directly.

### Gaps
- I could not get the authoritative DSTV PDF (an Autodesk forum attachment needs login). The block list comes from a summarised SlideShare copy, cross-checked against parser code. Detailed `BO` field encoding (slot lengths and angles, countersinks) and any edition newer than July 1998 remain unverified.
- The "no Python NC1 writer" finding comes from GitHub repository-name searches (`dstv`, `nc1 steel`, `dstv nc`, `nc1 parser`) and PyPI name lookups only. A GitHub code search might find writers buried inside larger projects.
- I found no independent benchmark comparing Nestbolt, sparrow, Deepnest and libnest2d on steel plate parts. Nestbolt's numbers are its own.
- I found no open-source tool that does steel-specific bar nesting with DSTV input apart from OpenSteel, which is non-commercial.

---

## 5. Existing open-source steel detailing projects

### Takeaway
I found no mature open-source steel detailing system that goes from a model to shop drawings and NC1. The closest are BeamCraft, a new pre-alpha Rust detailing workbench (MPL-2.0) with IFC and DSTV planned, and Osdag, an LGPL connection-design tool that exports CAD for others to draft from. Then there are FreeCAD frame add-ons (beam cutting and mitres), DSTV viewers, and Bonsai's general drawing system. A shop-drawing pipeline would be new ground.

### Cited Findings
- **BeamCraft** describes itself as "An open-source structural steel detailing workbench, written from scratch in Rust". It is MPL-2.0, was created 2026-10-14, has about 26 stars, and its README says it "is pre-alpha. There is no usable application yet". USD is the authoritative project format, "IFC export and DSTV NC are later milestones", and every feature is meant to be reachable headlessly from a CLI — [BeamCraft](https://github.com/Apibim-com/BeamCraft)
- **Osdag** ("Open Steel Design and Graphics") is described as "free/libre and open-source software for the design (and detailing) of steel structures, following the Indian Standard IS 800:2007". It exports "the CAD model to any drafting software for the creation of construction/fabrication drawings". The README says it is LGPL-3 while GitHub reports NOASSERTION. It has about 45 stars and was pushed 2026-11-20 — [Osdag](https://github.com/osdag-admin/Osdag)
- **FreeCAD frame add-ons:** [lukh/frameforge](https://github.com/lukh/frameforge) "helps designing beams and frames, with cut, mitter joins" (LGPL-3.0, pushed 2026-11-11). [looooo/freecad.frametools](https://github.com/looooo/freecad.frametools) handles "beams and frames" (LGPL-2.1). [MortenVajhoj/StandardBeams](https://github.com/MortenVajhoj/StandardBeams) creates standard beams (LGPL-2.1) — GitHub metadata
- **Bonsai** provides general IFC drawings and sheets (section 1), and `endrawing` automates building GA sheets on top of it — [endrawing](https://github.com/brunopostle/endrawing)
- **DSTV viewers and converters:** DSTV.Net, the Rust `dstv` crate, OpenSteel, DStVToSTEP and dstvparser (section 4)
- A GitHub search for "steel detailing" otherwise returned mostly service-company websites. One exception, `ahmedalisteel-star/manafe3`, describes itself as "browser-based PEB / steel detailing with PEB design (based on DetailCraft)" (Apache-2.0, 0★); I did not inspect it — [GitHub search results](https://github.com/ahmedalisteel-star/manafe3)

### Inferences
- The gap the market leaves open is exactly this pipeline: IFC assembly → per-part and per-assembly shop drawings with automatic dimensions → NC1/DXF → nesting → BOM. Each component exists in open source, but no project integrates them for steel.
- BeamCraft is worth watching (or contributing to) for DSTV and IFC conventions, but it is weeks old and has no usable code, so nothing in it is reusable today.
- Osdag's value is connection-design logic (IS 800) rather than drawings. Its OCC-based CAD export shows the pythonOCC path is workable for steel geometry.

### Gaps
- I did not inspect `manafe3`/"DetailCraft" or the `CET.SteelConnDesign` FreeCAD add-on mentioned in an OSArch thread, so their capabilities are unknown.
- I found no academic or OSArch write-up of an end-to-end open-source steel shop-drawing generator. GitHub topic and keyword searches for IFC plus steel combinations came back empty.
- I did not check Tekla, Advance Steel or SDS2 open APIs, which are proprietary and out of scope here.

---

## 6. Licences and implications for a commercial product

### Takeaway
The core stack can be assembled from permissive licences (MIT/Apache/BSD) plus LGPL libraries (IfcOpenShell, OCCT, pythonOCC, FreeCAD, libnest2d) used as unmodified, dynamically loaded dependencies. The ones to avoid in a closed commercial product are **Bonsai (GPL-3)** and Blender, **PyMuPDF (AGPL-3 unless licensed commercially)** and **OpenSteel (non-commercial)**. Repositories with no detected licence (Jack000/Deepnest, endrawing, dstv_parser, the EM.11 docs repo) also cannot safely be copied.

### Cited Findings

| Component | Licence (as reported) | Source |
|---|---|---|
| IfcOpenShell / ifcopenshell-python / `ifcopenshell.draw` | LGPL-3.0(-or-later) | [GitHub](https://github.com/IfcOpenShell/IfcOpenShell), [PyPI](https://pypi.org/project/ifcopenshell/), [draw.py header](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/ifcopenshell-python/ifcopenshell/draw.py) |
| Bonsai (drawing module, svgwriter, sheeter) | GPL-3 or later | [svgwriter.py header](https://github.com/IfcOpenShell/IfcOpenShell/blob/v0.9.0/src/bonsai/bonsai/bim/module/drawing/svgwriter.py) |
| OpenCascade (OCCT) | LGPL-2.1 + OCCT LGPL exception | [OCCT repo](https://github.com/Open-Cascade-SAS/OCCT) |
| pythonocc-core | LGPL-3.0 | [GitHub](https://github.com/tpaviot/pythonocc-core) |
| OCP (cadquery-ocp) | Apache-2.0 (wraps LGPL OCCT) | [GitHub](https://github.com/CadQuery/OCP), [PyPI](https://pypi.org/project/cadquery-ocp/) |
| CadQuery | Apache-2.0 per PyPI; GitHub NOASSERTION | [PyPI](https://pypi.org/project/cadquery/) |
| build123d | Apache-2.0 | [GitHub](https://github.com/gumyr/build123d) |
| FreeCAD | LGPL-2.1 | [GitHub](https://github.com/FreeCAD/FreeCAD) |
| ezdxf | MIT | [GitHub](https://github.com/mozman/ezdxf) |
| trimesh | MIT | [PyPI](https://pypi.org/project/trimesh/) |
| svgwrite (archived) | MIT | [PyPI](https://pypi.org/project/svgwrite/) |
| reportlab | BSD | [PyPI](https://pypi.org/project/reportlab/) |
| PyMuPDF | AGPL-3.0 or Artifex commercial | [PyPI](https://pypi.org/project/pymupdf/) |
| cairosvg, svglib | LGPL-3.0-or-later | [cairosvg](https://pypi.org/project/cairosvg/), [svglib](https://pypi.org/project/svglib/) |
| shapely | BSD-3-Clause | [PyPI](https://pypi.org/project/shapely/) |
| sparrow / spyrrow | MIT / MIT | [sparrow](https://github.com/JeroenGar/sparrow), [spyrrow](https://github.com/PaulDL-RS/spyrrow) |
| jagua-rs, ironnest | MPL-2.0 | [jagua-rs](https://github.com/JeroenGar/jagua-rs), [ironnest](https://pypi.org/project/ironnest/) |
| libnest2d / pynest2d | LGPL-3.0 | [pynest2d](https://github.com/Ultimaker/pynest2d), [libnest2d](https://github.com/Ultimaker/libnest2d) |
| Nestbolt | MIT | [GitHub](https://github.com/skulitom/Nestbolt) |
| Deepnest (Jack000) / deepnest-next | none detected / MIT file | [Jack000](https://github.com/Jack000/Deepnest), [deepnest-next](https://github.com/deepnest-next/deepnest) |
| SVGnest | MIT | [GitHub](https://github.com/Jack000/SVGnest) |
| packingsolver | MIT | [GitHub](https://github.com/fontanf/packingsolver) |
| OR-Tools / PuLP | Apache-2.0 / MIT | [ortools](https://pypi.org/project/ortools/), [pulp](https://pypi.org/project/pulp/) |
| DSTV.Net / Rust dstv / DStVToSTEP | MIT | [DSTV.Net](https://github.com/Baseflow/DSTV.Net), [dstv](https://github.com/tluijken/dstv), [DStVToSTEP](https://github.com/TheRedJMMonkey/DStVToSTEP) |
| dstvparser (Python) | README: MIT; GitHub: none | [GitHub](https://github.com/serg-you-lin/dstvparser) |
| OpenSteel | Custom non-commercial | [GitHub](https://github.com/azwsd/OpenSteel) |
| BeamCraft | MPL-2.0 | [GitHub](https://github.com/Apibim-com/BeamCraft) |
| Osdag | LGPL-3 per README; GitHub NOASSERTION | [GitHub](https://github.com/osdag-admin/Osdag) |
| endrawing | none detected | [GitHub](https://github.com/brunopostle/endrawing) |

### Inferences
- These are general reasoning from licence identities, not legal advice.
- **LGPL (IfcOpenShell, OCCT, pythonOCC, FreeCAD, libnest2d, cairosvg, svglib):** importing these unmodified from a proprietary Python application is generally the intended use. Distributing a desktop product means shipping the LGPL source (or an offer for it), any modifications to those libraries, and letting users swap the library. A pure server-side SaaS that does not distribute binaries carries fewer obligations under LGPL or GPL. Prefer `ifcopenshell.draw` and serializers (LGPL) over copying Bonsai code.
- **GPL-3 (Bonsai, Blender):** copying or adapting Bonsai's `svgwriter.py`/`sheeter.py` annotation logic into a closed product distributed to customers would make that product a derivative under GPL. Running Blender with Bonsai server-side as a separate process is a different situation, but it ties the product to Blender's runtime. Reimplement dimensioning and sheets against ezdxf instead.
- **AGPL-3 (PyMuPDF):** AGPL extends source-disclosure duties to network use, so it is a risk for a SaaS. Either buy the Artifex licence or use reportlab, ezdxf's SVG backend, or matplotlib for PDF.
- **MPL-2.0 (jagua-rs, ironnest, BeamCraft):** file-level copyleft. Modified MPL files must stay open, but larger proprietary works can link them.
- **No licence detected (Jack000/Deepnest, endrawing, dstv_parser, the EM.11 docs repo):** treat as all rights reserved. Read for ideas, do not copy code.
- **Standards:** the DSTV spec text is a DSTV/bauforumstahl publication. Implementing the file format is common industry practice (many commercial and open tools do it), but redistributing the spec document itself may not be permitted. IFC schemas are open buildingSMART standards, and ISO 16739-1:2024 is a paid ISO document.

### Gaps
- I did not fetch the GNU licence FAQs or a legal review. The implications above are general reasoning from licence identities, not cited legal analysis, so get counsel before shipping.
- I did not read the OCCT LGPL exception text, which changes how OCCT headers and templates are treated, or CadQuery's actual LICENSE file, which explains the NOASSERTION.
- I did not check DSTV's terms for implementing or redistributing the specification.
