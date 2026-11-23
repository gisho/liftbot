# Structural steel detailer's deliverable package and drawing conventions (North America: AISC / CISC)

Source-handling notes for the report writer:
- **Primary full text read:** ANSI/AISC 303-22 *Code of Standard Practice* (May 9, 2022, supersedes the June 15, 2016 edition). aisc.org blocks automated fetches, so it was read from a Wayback Machine copy of the official PDF; the citations give the official URL. Section numbers below are 303-22 numbers.
- **PDF fraction glyphs:** the text extraction garbled fraction glyphs (for example "32 in. (1 mm)"). Inch fractions below were reconstructed from the metric values printed beside them in the Code: 1 mm = 1/32 in., 2 mm = 1/16 in., 3 mm = 1/8 in., 6 mm = 1/4 in., 10 mm = 3/8 in., 13 mm = 1/2 in. The column plumbness ratio printed as "500" with no metric value beside it. "1:500" is therefore reconstructed from the extracted text, not read directly.
- **Other full texts read:**
  - AASHTO/NSBA G1.3-2002 *Shop Detail Drawing Presentation Guidelines*, which is bridge-oriented
  - AASHTO/NSBA G1.1-2000 *Shop Detail Drawing Review/Approval Guidelines*, also bridge-oriented; only its approval-status and revision passages were extracted
  - AISC *Model Review and Approval* guide (2022)
  - Four *Modern Steel Construction* articles: 2003 "Reviewing Shop Drawings", 2003 "Standard Details", 2005 "The Devil is in the Details" checker checklist, and 2017 "Quality Procedures in Detailing Offices"
  - The 2017 SteelWise article "Speaking the Same Language"
- **Search excerpts only (marked [snippet]):** the page could not be fetched (403/404), so the claim rests on the search engine's excerpt. These are lower confidence.
  - **Canadian (CISC) primary text:** not obtained. Every CISC copy found was blocked, truncated or behind a viewer. Canadian content is therefore thin and flagged.

---

## Q1. What is in a typical detailing package (erection drawings, shipping-piece drawings, single-part drawings, lists, CNC/MIS files, models, RFIs, approval/revision cycles)?

### Takeaway
AISC 303-22 defines the deliverable formally as **approval documents**:
- shop drawings, erection drawings and embedment drawings, or the agreed fabrication and erection models, or a mix of both
- plus support products the Code names in passing: advance bill of materials, bolt summaries, mill order, field bolt lists, and numerical control (CNC) files

In practice the package also includes:
- single-part (plate/fitting) drawings and assembly drawings from the 3D detailing tool
- DSTV NC1 files per part
- a KISS/XML parts-list export for the fabricator's MIS
- an RFI log
- a revision-tracked approval cycle: submit, then "approved" or "approved subject to corrections noted", then corrected documents for fabrication, with 14 calendar days as the default turnaround

### Cited Findings
**Definitions of the deliverables (AISC 303-22 Glossary)**
- **Approval documents:** "The structural steel shop drawings, erection drawings, and embedment drawings, or where the parties have agreed in the contract documents to provide digital model(s), the fabrication and erection models. A combination of drawings and digital models also may be provided." — [AISC 303-22 Glossary](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **Shop drawings:** "Drawings of the individual structural steel shipping pieces that are to be produced in the fabrication shop." — [AISC 303-22 Glossary](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **Erection drawings:** "Field-installation or member-placement drawings showing the location and attachment of the individual structural steel shipping pieces." — [AISC 303-22 Glossary](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **Embedment drawings:** "Drawings that show the location and placement of items that are installed to receive structural steel" (that is, anchor rod / embed setting plans). — [AISC 303-22 Glossary](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **Erection bracing drawings** are a separate item, prepared by the **erector** rather than the detailer. They show erection sequence, temporary supports, and raising/bolting/welding requirements, "in addition to the erection drawings." — [AISC 303-22 Glossary](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **Fabrication and erection models:**
  - "Fabrication documents" = shop drawings, fabrication model, or a combination.
  - "Erection documents" = erection drawings, erection model, or a combination.
  - The fabrication model is a 3D model "to convey the information necessary to fabricate the structural steel".
  - The erection model "may be the same digital model as the fabrication model, but it is not required to be."
  - Source: [AISC 303-22 Glossary](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **History of model terminology:** AISC added Appendix A "Digital Building Product Models" in 2005. It was removed in 2016 when model terminology (design model, fabrication model, erection model, approval documents) moved into the main text. — [Kruth, "Speaking the Same Language", MSC Apr 2017](https://www.aisc.org/globalassets/modern-steel/archives/2017/04/speakingthesamelanguage.pdf)

**Who produces what (AISC 303-22 Sections 4.2 and 4.5)**
- **4.2.1:** The fabricator produces the approval documents. It is responsible for "(a) The transfer of information from the contract documents into accurate and complete approval documents" and "(b) The development of accurate, detailed dimensional information to provide for the fit-up of parts in the field." — [AISC 303-22 §4.2.1](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **4.2.1 Commentary:** The fabricator "may use the services of independent steel detailers to produce approval documents and to perform other support services, such as producing advanced bills of material and bolt summaries." — [AISC 303-22 §4.2.1 Commentary](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **4.5 Commentary:** When fabrication/erection documents are not prepared by the fabricator, the contract should address the "Standards, format and contents of the fabrication and erection documents… for the **mill order, field bolts, and numerical control files for fabrication**". It should also address "preferred marking system of members, standard material sizes", "Revision and control of fabrication and erection documents", OSHA Subpart R erection aids, and late-released items. This is a useful checklist of what the fabricator normally expects to receive. — [AISC 303-22 §4.5 Commentary](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)

**Connection design (AISC 303-22 Sections 3.2.3 and 4.4)**
- **3.2.3 options:** The design engineer (ODRD) designates one of three options for each connection:
  - Option 1: complete design shown in the design documents
  - Option 2: "to be selected or completed by an experienced steel detailer" using reference information in the design documents
  - Option 3: designed by a licensed engineer working for the fabricator, with "substantiating connection information" and representative samples submitted first
  - Source: [AISC 303-22 §3.2.3](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **4.4:** Substantiating connection information is submitted with the approval documents under Option 3 (and under Option 2 if the contract requires it). — [AISC 303-22 §4.4](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)

**Approval cycle, identification and revisions (AISC 303-22 Sections 4.2.3, 4.4, 4.4.1, 4.4.2)**
- **4.2.3 identification:**
  - Each shop and erection drawing "shall be identified by the same drawing number throughout the duration of the project and shall be identified by revision number and date, with each specific revision clearly identified."
  - For models, "each submittal shall be uniquely identified."
  - Alternative connection details need written advance notice to the ODRD and ODRC.
  - Source: [AISC 303-22 §4.2.3](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **4.4 turnaround and return statuses:**
  - Approval documents "shall be returned to the fabricator within 14 calendar days". The Commentary says this is portal-to-portal and can be assumed for bidding and scheduling.
  - Documents are annotated "either approved or approved subject to corrections noted". The fabricator then furnishes corrected fabrication and erection documents.
  - If not approved: "revisions must be made and the documents resubmitted until approval is achieved."
  - Source: [AISC 303-22 §4.4](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **4.4.1 meaning of approval:** Approval confirms correct interpretation of the contract documents, confirms the ODRD approved the connection details, and releases fabrication. It "shall not relieve the fabricator of the responsibility for either the accuracy of the detailed dimensions… or the general fit-up of parts". — [AISC 303-22 §4.4.1](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **4.4.2:** Changes shown on approved documents or in RFI responses count as release for construction. The fabricator must promptly flag cost or schedule impact. — [AISC 303-22 §4.4.2](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **Design-team review practice (2003 article):** The reviewer reads the submittal in this order:
  1. overall appearance
  2. erection plans against the framing plans (sizes, grids, dimensions, top-of-steel elevations)
  3. field work details
  4. notes against the specifications
  5. the detailer's written questions on the drawings
  6. embedment plans and their piece drawings
  7. piece drawings (first sheets in depth)

  Source: [West, "Reviewing Shop Drawings", MSC Mar 2003](https://www.aisc.org/globalassets/modern-steel/archives/2003/03/2003v03_shop_drawings.pdf)
- **Return statuses in practice:** A project's specific review action terms are "typically defined in the project's specifications (e.g. AIA MasterSpec Section 01 33 00 Submittal Procedures)". Examples given: "Approved, Approved as Noted, Revise and Resubmit, Rejected, Reviewed for Information Only". — [AISC Model Review guide 2022, "Submittal review action"](https://www.aisc.org/globalassets/aisc/publications/references/model_reviewapproval_guide_2022.pdf)
- **Bridge review guideline (G1.1-2000):**
  - Drawings return with the Owner's stamp "indicating either approval, some type of conditional approval, or rejection" (§2.2.2).
  - Conditional stamps include "Approved as Noted", "Approved as Corrected" and "Accepted Subject to Comments" (§5.1.2).
  - "Rejected" or "Revise and Resubmit" is to be used only when a drawing cannot be approved or approved as corrected. Other sheets may still be accepted (§5.1.3).
  - The Owner stamps each drawing (§5.2.1).
  - Resubmittals need "Proper notation of revision date(s) and number(s) on revisions after the first submission" (§4.12).
  - Shop detail drawings "Generally… do not require the stamp and signature of a registered Professional Engineer".
  - Source: [G1.1-2000](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/archived-docs/g-1.1-2000-shop-detail-drawing-review-approval-guidelines.pdf)

**RFIs and erection documents (AISC 303-22 Sections 4.6 and 4.7)**
- **4.6 RFIs:**
  - The RFI process must keep "a written record of inquiries and responses". RFIs "shall not be used for the incremental release for construction of the design documents."
  - The Commentary's recommended RFI fields: RFI number and date, author, reference to the location in the design documents or the spec section, needed response date, suggested solution (graphics recommended), and possible schedule/cost impact. One question per RFI.
  - Source: [AISC 303-22 §4.6](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **4.7:** Erection documents go to the erector "in a timely manner". Preliminary erection documents may be released for planning if requested. — [AISC 303-22 §4.7](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)

**Special content the package must carry (AISC 303-22 Sections 10.3, 1.12, 6.5.2, 9.2)**
- **10.3 AESS:** AESS members "shall be clearly identified to a Category, either AESS 1, 2, 3, 4, or C, in the approval documents". Tack welds, temporary braces, backing and fixtures used for AESS "shall be shown in the fabrication documents". Architecturally sensitive connection details are submitted for approval before the approval documents are completed. — [AISC 303-22 §10.3](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **1.12 seismic:** The fabricator must permanently mark protected zones designated on the design documents (per AISC 341 §A4.1). This is a drawing or marking note item. — [AISC 303-22 §1.12](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **6.5.2 bolt shipping:** Bolt assemblies ship in closed containers sorted by length and diameter, "A list and description of the material shall appear on the outside of each closed container". This is the downstream use of the field bolt list. — [AISC 303-22 §6.5.2](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **9.2 weights:** For price-per-pound contracts, payment quantities are "the calculation of the gross weight of materials as shown in the fabrication documents". The detailer's BOM weights are therefore commercially binding. — [AISC 303-22 §9.2](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)

**Bridge-side inventory (AASHTO/NSBA G1.3-2002)**
- **Shop drawing prefixes (§1.2), the most explicit published inventory of sheet types:**

  | Prefix | Sheet type |
  |---|---|
  | WS | worksheets (calculations/layouts, not reviewed) |
  | TD | typical details |
  | GN | general shop notes |
  | BG | basic girder diagrams (cutting diagrams) |
  | WC | web camber details |
  | FS | flange splicing |
  | FW | field work sheets |
  | HC | horizontal curve diagrams |
  | X / Z / M | girder / stringer / miscellaneous job standards (parts details) |
  | SB or SD | sub-assemblies |
  | E | anchor bolt plans, field bolt and erection framing plans ("not erection procedure plans") |
  | SA | shop assembly diagrams |
  | 1… | numbered member details |
  | SP | shipping procedures |
  | WP | welding procedures, submitted separately |

  Source: [G1.3-2002 §1.2](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/g-1.3-2002-shop-detail-drawing-presentation-guidelines.pdf)
- **Field bolt list (§10.2):** must include all field bolted connections. Per connection:
  - description that lets the erector locate it
  - ply thicknesses and total grip
  - number of bolts and number of occurrences
  - bolt diameter and length
  - washer type and quantity

  Bolt lengths come from the AISC bolt length chart: 1/4 in. increments under 5 in.; 1/4 or 1/2 in. increments over 5 in. A **field bolt summary** (§10.3) gives the material specification of each fastener assembly. — [G1.3-2002 §10.2–10.3](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/g-1.3-2002-shop-detail-drawing-presentation-guidelines.pdf)
- **Material traceability on details:** Details "Give the page and line number of the advance bill of materials where the material is ordered". — [G1.3-2002 §9](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/g-1.3-2002-shop-detail-drawing-presentation-guidelines.pdf)

**Building-side checklist items that name deliverables (2005 checker checklist)**
- Prebills and take-offs as inputs (item 1).
- BOM must match "the billing on the picture" and carry "ABM information" (item 11).
- "Have I prepared a field bolt list? A field bolt summary for purchasing?" (item 19).
- Miscellaneous items often missed: lintels, deck support angles, embedded plates, ladders, stairs, railings (item 14).
- Source: [Yeager/Francis, "The Devil is in the Details", MSC Feb 2005](https://www.aisc.org/globalassets/modern-steel/archives/2005/02/2005v02_devil.pdf)

**Fabricator detailing standards (AISC certification, 2003 article)**
- AISC certification requires fabricators to keep detailing standards covering "information required on advance bills, how mill order lists are prepared and methods of drawing layout". It also requires a documented procedure for preparing shop and erection drawings (Certification Standard 7.1.1 at the time). — [Melnick & Pollak, "Standard Details", MSC Feb 2003](https://www.aisc.org/globalassets/modern-steel/archives/2003/02/2003v02_standard_details.pdf)

**Software outputs: drawing types (Tekla)** [snippet; search excerpt, originating page unconfirmed — the drawing-types page returned 403 when fetched]
- Tekla Structures produces "general arrangement drawings, single-part drawings, assembly drawings, cast unit drawings, and multidrawings".
- "Numbering is a prerequisite for creating single-part, assembly, and cast unit drawings."
- The search engine attributed both quotes to Tekla's quick-start page. The drawing-contents page describes "Automatic workshop single-part and assembly drawings".
- Source: [Tekla – Quick start to drawings](https://support.tekla.com/pt-pt/node/119289); [Tekla drawing contents (2025)](https://support.tekla.com/doc/tekla-structures/2025/dra_drawing_contents)

**Software outputs: CNC files (DSTV)** [snippet; search excerpt, originating pages unconfirmed — Tekla returned 0 bytes and the Autodesk-hosted spec returned HTML]
- DSTV NC is a neutral ASCII interface for steel parts, defined by the German Steel Construction Association (Deutscher Stahlbau-Verband).
- Normally there is one file per part. Data covers sawing, drilling, burning (thermal cutting), punching and marking. The search engine attributed these points to the Bentley page.
- `.nc1` is Tekla's default file extension, per the search engine's summary of Tekla's NC documentation.
- The 1998 (7th edition) recommendation divides part data into header data (including skew cuts and outer contour) and a description of holes. The search engine attributed this to the Autodesk-forum-hosted copy of the DSTV standard.
- Sources: [Bentley ProStructures – DSTV NC Data Output](https://docs.bentley.com/LiveContent/web/ProStructures%20Help-v5/en/GUID-5B478BDC-DE27-4A99-BBDB-D0C3D9B60D7D.html); [Autodesk-hosted "NC DSTV Interface" PDF](https://forums.autodesk.com/autodesk/attachments/autodesk/2056/8772/1/NC-DSTV-Interface.pdf); [Tekla – Create NC files](https://support.tekla.com/doc/tekla-structures/2025/int_create_nc_files)

**Software outputs: MIS export (KISS)** [snippet]
- KISS ("Keep It Simple Steel") is an ASCII `.kss` parts-list exchange file.
- SDS2's FabSuite/EPM export writes a KISS file for Tekla PowerFab (formerly Tekla EPM, formerly FabSuite). It can read from the model, the BOM or the ABM; BOM-sourced data "does not include labor information".
- Tekla says KISS "falls short" and recommends its PowerFab eXchange (PFX) format. SDS2 notes XML transfers more data, such as shop status and custom properties.
- Sources: [SDS2 – Tekla EPM (FabSuite) Export](https://techsupport.sds2.com/main/Export/fabsuite.htm); [Bentley ProStructures – KISS](https://docs.bentley.com/LiveContent/web/ProStructures%20Help-v5/en/PS_KISS.html); [Tekla – Why PFX](https://support.tekla.com/article/why-pfx); [SDS2 – PowerFab best practices](https://techsupport.sds2.com/main/Export/teklabestprac.htm)

**Model-based approval (AISC Model Review and Approval guide, 2022)**
- With model review, "the review action is recorded and tracked for each assembly"; "The fabricator can release assemblies as they are approved while revising and resubmitting only those that need correction."
- Metadata such as hot-dip galvanizing and AESS category can be filtered rather than "noted (and occasionally lost) in text on 2D piece drawings".
- Source: [AISC Model Review and Approval guide (2022)](https://www.aisc.org/globalassets/aisc/publications/references/model_reviewapproval_guide_2022.pdf)

**Canada** [snippet; search excerpts from Scribd copies of older editions, not confirmed for the 8th (2016) or 10th edition]
- The CISC Code has a fabrication and erection documents section that includes "5.1 Erection Diagrams". The search engine attributed this to a **7th edition (2009)** table of contents.
- The Code describes "five types of fabrication and erection documents which may be produced… in the form of drawings, diagrams…". The search engine attributed this to a **6th edition** excerpt.
- Its glossary defines steel detailers as "skilled technicians responsible for the preparation of shop details and other data necessary for fabrication and/or erection". The search engine attributed this to the 7th edition glossary.
- Which Scribd URL carries which excerpt is unconfirmed. A direct fetch of one Scribd copy returned no document text.
- Sources: [Scribd copy of CISC Code (318473212)](https://www.scribd.com/document/318473212/CISC-pdf); [Scribd copy of CISC Code (442885131)](https://www.scribd.com/document/442885131/CISC-codeStandardPractice)

### Inferences
- **Minimum output list for an automated pipeline**, mapped to the sources above:
  1. erection drawings: plans, elevations, sections, and an erection mark on each shipping piece
  2. embedment / anchor rod setting drawings, with anchor rod details
  3. shop (assembly / shipping-piece) drawings
  4. single-part (plate / fitting) drawings; plate DXFs are a common alternative but were not sourced here
  5. advance bill of materials and mill order
  6. shop BOM per assembly, with weights (payment basis per §9.2)
  7. field bolt list and field bolt summary, the latter for purchasing
  8. DSTV NC1 per part
  9. MIS parts-list export: KISS, XML or PFX
  10. optionally an IFC or native fabrication/erection model
  11. RFI log
  12. revision log / transmittals keyed to fixed drawing numbers
  13. substantiating connection calculations when Option 3 applies
- **Model as approval document:** AISC 303-22 allows the model itself to be the approval document. An automated pipeline that produces a reviewable model with per-assembly status could legally replace some 2D approval drawings, but only if the contract says so.
- **Return status as a data field:** status vocabulary is set per project spec, not by the Code. The AISC Code names only "approved" and "approved subject to corrections noted". A pipeline therefore needs a configurable status list, at minimum Approved / Approved as Noted / Revise and Resubmit / Rejected / For Information.

### Gaps
- **Items from the brief not found in any source read:**
  - weld maps as a distinct deliverable
  - gather / cutting lists (saw and plate nesting lists)
  - "issued for approval" (IFA) vs "issued for fabrication" (IFF) / "released for fabrication" sheet-status terminology
  
  The approval-status vocabulary above is sourced; the IFA/IFF issue-stamp convention is not.
- **Building sheet prefixes, unverified practitioner recollection:** E- for erection plans, AB- or A- for anchor rod plans, and per-member-type assembly sheets. To confirm against a fabricator's standards.
- **No full-text primary source** for building-side detail sheet naming and prefixes (for example E1…, AB1…, B/C/V/P mark series). The AISC *Detailing for Steel Construction* manual is paywalled.
- **No current-edition statement** of what an "advance bill of materials" must contain.
- **DSTV NC1 field-level block definitions** (ST, BO, AK, IK, SI, PU, KO, SC…) not verified: the Tekla and Autodesk-hosted specification pages blocked fetches. Block names are known from practice but unconfirmed here.
- **IFC for steel fabrication:** no source read on IFC as a deliverable (IFC2x3 vs IFC4, MVDs used for fabrication hand-off).
- **DXF plate files:** no source read on plate nesting / DXF conventions.
- **Canadian document types:** the five CISC fabrication/erection document types and their required contents, the CISC review period, and the stamp meanings were not read in primary text. The CISC Code (8th ed. 2016; a 10th edition is listed on the CISC Steel Store [snippet: [CISC Steel Store, 10th ed.](https://steelstore.cisc-icca.ca/products/cisc-code-of-standard-practice-for-structural-steel-10th-edition)]) should be checked directly.

---

## Q2. Governing standards and guides (AISC CoSP, AISC detailing manual, NISD, CISC, AWS A2.4, CSA W59/W47.1, RCSC/CSA S16 bolting, coatings)

### Takeaway
**US practice:**
- ANSI/AISC 303-22 is the contractual backbone: definitions, approval process, marking, coatings defaults, tolerances.
- It references AISC 360-22, AISC 341-22, AWS D1.1:2020 / D1.5:2020 / D1.8:2021, the RCSC Specification (2020), SSPC SP2/SP6 and ASTM A6-19.
- Weld symbols follow AWS A2.4:2020.
- Detailing-office quality is governed by fabricator certification (AISC) and NISD's Quality Procedure Program.

**Canadian practice:**
- The CISC Code of Standard Practice (10th edition now listed), CSA S16:24, CSA W59:24 and CSA W47.1:19 (R2024).
- Primary CISC text was not obtained.

### Cited Findings
**AISC 303-22 itself**
- AISC 303-22 is dated May 9, 2022 and supersedes the June 15, 2016 edition. — [AISC 303-22 title page](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- 303-22 §1.2 references:
  - ANSI/AISC 360-22 and ANSI/AISC 341-22
  - ASTM A6/A6M-19
  - AWS D1.1/D1.1M:2020, AWS D1.5M/D1.5:2020, AWS D1.8/D1.8M:2021
  - RCSC *Specification for Structural Joints Using High-Strength Bolts*, 2020
  - SSPC SP2 (hand tool cleaning) and SSPC SP6 (commercial blast)

  Source: [AISC 303-22 §1.2](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **Shop-standard material grades (§6.1.1)**, assumed unless the fabricator's written procedures say otherwise; detailers rely on these defaults for BOM grade fields:

  | Shape | Default grade |
  |---|---|
  | W, WT | ASTM A992 |
  | M, S, MT, ST, HP, L | A572 Gr 50 |
  | C, MC | A992 |
  | HSS | A500 Gr C |
  | Pipe | A53 Gr B |
  | Plates and bars | A572 Gr 50 |

  Source: [AISC 303-22 §6.1.1](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **Coatings defaults (§6.4):**
  - Steel not requiring paint is cleaned of oil, grease and dirt.
  - Painted steel gets at minimum SSPC-SP2 hand cleaning.
  - "Shop coat" with no system specified means the fabricator's standard paint at a minimum 1 mil (0.025 mm) DFT.
  - Field touch-up of shipping/handling damage belongs to the field painting contractor.
  - Source: [AISC 303-22 §6.4](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **Welding details (§6.3.2):** Backing and runoff tabs follow AWS D1.1 and need not be removed unless the contract documents say so. — [AISC 303-22 §6.3.2](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **Shop bolting default (§6.3.3):** "Unless otherwise noted in the fabrication documents, high-strength bolts for shop-attached connection material shall be installed in the shop". — [AISC 303-22 §6.3.3](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **Use of the engineer's files (§4.3):** The fabricator may not reuse design documents in approval documents without the ODRD's written permission. CAD files "shall not be considered to be contract documents". Using copies does not relieve the fabricator of "checking and coordination of dimensions, details, member sizes and fit-up, and quantities". Non-steel information must be removed from copied design drawings. — [AISC 303-22 §4.3](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)

**Welding symbols and Canadian standards**
- AWS A2.4:2020 *Standard Symbols for Welding, Brazing, and Nondestructive Examination* is the current (8th) edition. It revises the 2012 edition. [snippet] — [ANSI blog on A2.4:2020](https://blog.ansi.org/2020/07/standard-welding-symbol-change-aws-a2-4-2020/); [ANSI webstore](https://webstore.ansi.org/Standards/AWS/AWSA22020)
- Current Canadian editions [snippet]:
  - CSA W59:24 (11th edition, March 2024, replaces W59-18)
  - CSA W47.1:19, reaffirmed 2024
  - CSA S16:24 (10th edition) *Design and construction of steel structures*

  Sources: [ANSI webstore CSA W59:2024](https://webstore.ansi.org/standards/csa/csaw592024); [ANSI webstore W47.1-19 (R2024)](https://webstore.ansi.org/standards/csa/csaw4719r2024); [CSA S16:24](https://www.csagroup.org/store/product/2430964/)

**NISD**
- The NISD Industry Standard is the detailing industry's consensus document. It is meant "to support the AISC Code of Standard Practice", and covers the detailing firm's role, defined terms, and rights and responsibilities. [snippet] — [STRUCTURE, "Overview of the National Institute of Steel Detailing"](https://www.structuremag.org/article/overview-of-the-national-institute-of-steel-detailing/)
- NISD guidelines expect:
  - "Approval submittal drawings which have been checked and are fabrication ready"
  - shop and erection drawings with "all the necessary information"
  - an "industry-correct part and piece marking system"
  - "revision history maintenance"

  [snippet] — [STRUCTURE, "The NISD Difference"](https://www.structuremag.org/article/the-nisd-difference/)
- **NISD Quality Procedure Program (QPP):** certification "is now based on a quality procedure manual that uses the NISD-developed checklist as its guide". The checklist format was adopted in 2015. The committee audits the manual item by item, and only two of its five members come from detailing firms. — [Merrifield, "Quality Procedures in Detailing Offices", MSC Mar 2017](https://www.aisc.org/globalassets/modern-steel/archives/2017/03/qualityproceduresindetailingoffices.pdf)

**AISC certification and reference manuals**
- AISC fabricator certification requires:
  - a documented procedure for preparing shop and erection drawings
  - written detailing standards: advance bill content, mill order lists, drawing layout
  - documented checking and approval procedures
  - qualified detailing managers
  - detailers-in-training supervised by trained detailers
  - a documented selection process for subcontract detailers

  Source: [Melnick & Pollak, MSC Feb 2003](https://www.aisc.org/globalassets/modern-steel/archives/2003/02/2003v02_standard_details.pdf)
- Correct presentation references cited by AISC's Committee on Steel Detailing: *Detailing for Steel Construction*, 2nd ed., and AASHTO/NSBA G1.3. — [MSC Feb 2005](https://www.aisc.org/globalassets/modern-steel/archives/2005/02/2005v02_devil.pdf)

**Bridge collaboration documents**
- G1.1-2000 covers shop drawing review/approval. G1.3-2002 covers presentation. — [G1.1-2000](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/archived-docs/g-1.1-2000-shop-detail-drawing-review-approval-guidelines.pdf); [G1.3-2002](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/g-1.3-2002-shop-detail-drawing-presentation-guidelines.pdf)

**Canada**
- Canada's CISC Code of Standard Practice [snippet; neither page could be read]:
  - The search engine described the 8th edition (2016) as a free download on cisc-icca.ca. That link now returns 404, and Wayback copies were truncated.
  - A 10th edition is listed with a "Complimentary PDF Download" on the CISC Steel Store. That page blocked automated fetch.
  - Sources: [CISC 8th ed. URL](https://www.cisc-icca.ca/wp-content/uploads/2017/03/CodeStandardPractice8E_Jun-3-2016.pdf); [CISC Steel Store 10th ed.](https://steelstore.cisc-icca.ca/products/cisc-code-of-standard-practice-for-structural-steel-10th-edition)

### Inferences
- **Weld-symbol rendering (US):** an automated pipeline should render weld symbols per AWS A2.4:2020, the current US symbol standard. The welding codes AISC 303-22 references are all AWS.
- **Bolt and hole callouts:** these should be driven by RCSC 2020, the edition AISC 303-22 references, in the US, and by CSA S16:24 in Canada.
- **Shop-standard grades:** the §6.1.1 defaults give an automated BOM sensible US defaults when the contract is silent.
- **Certification:** NISD QPP and AISC certification both certify the *process*: a written standards manual plus checking procedures. Neither certifies individual drawings. An automated pipeline would need an equivalent documented QA procedure to be accepted by certified fabricators.

### Gaps
- **AISC *Detailing for Steel Construction*:** current edition (3rd?) and its contents not verified; paywalled.
- **NISD documents:** Industry Standard and QPP checklist text not obtained; nisd.org, members only.
- **CISC detailing provisions:** CISC Code text on detailer duties, review periods, erection diagrams and shop details not obtained. CISC/CPMA paint standards (1-73a, 2-75) and their use in Canadian shop-coat notes not verified.
- **CSA S16:24 hole sizes and bolt callouts** (clause numbers), CSA W59 weld symbol annex, and the CSA W47.1 certification requirement on drawings were not read.
- **RCSC 2020** hole size table and AISC 360-22 Table J3.3 were not read in this session. They are known references, but the exact values are not cited here.
- **Galvanizing notes:** venting/drain hole requirements (ASTM A123/A384/A385) not researched. The 2005 checklist only says "Is galvanizing required…? Have we provided proper venting?"
- **Unverified practitioner recollections, to confirm:**
  - CSA W59 uses AWS-style (A2.4) welding symbols.
  - Hole-type codes on drawings are STD / OVS / SSL / LSL, per RCSC / AISC 360.
  - The Canadian default plate and shape grade is CSA G40.21 350W.

---

## Q3. Drawing conventions (marks and numbering, dimensioning, views, title blocks, revisions, scales)

### Takeaway
**Published, citable conventions** are concentrated in bridge guidance (G1.3) and a few AISC 303 rules:
- fixed drawing numbers with revision number and date
- special-material pieces must not share marks
- erection marks painted on members
- shipping marks shown on plans in their erected position

**Building-side conventions** are documented mainly in the paywalled AISC detailing manual and fabricators' own standards. Examples: ordinate/running dimensions from one end, rise/run bevels, gauge lines, mark prefixes (B, C, V, P, etc.) and numbering by sequence. These could not be verified from open primary sources.

### Cited Findings
**AISC 303-22 rules that shape marks and drawings**
- **§4.2.3 numbering and revisions:** Drawing numbers are fixed for the project, and each drawing carries revision number and date with "each specific revision clearly identified". — [AISC 303-22 §4.2.3](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **§6.1.3 special-material marks:** Members made of material ordered to special requirements "shall not be given the same assembling or erection mark as members made of other material, even if they are of identical dimensions and detail". Mark numbering therefore keys on material grade and requirements, not geometry alone. — [AISC 303-22 §6.1.3](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **§6.1.1–6.1.2 identification:** Material identification must stay visible up to assembly: shape designation; grade if non-standard; heat number for special material. — [AISC 303-22 §6.1.1–6.1.2](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **§6.5.1:** "erection marks shall be applied to the structural steel members by painting or other suitable means". — [AISC 303-22 §6.5.1](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **AESS:** "Fabrication, and erection marks not visible" is a characteristic of the higher AESS categories (Table 10.1, item 2.3). — [AISC 303-22 Table 10.1](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **Curved members (§11.2.2.2):** Work points are defined as the member centre at each end of the shipping piece. For horizontal members, the work point is the centreline of the top flange or top surface. — [AISC 303-22 §11.2.2.2](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)

**Sheet format (G1.3-2002 §1.1, bridge)**
- Sheet size 24 × 36 in. (610 × 915 mm), with a 1.5–2 in. left border and 1/2 in. on the other sides.
- Title block "as required by Fabricator" in the lower right. Leave open space near it for approval stamps (about 2 × 1 in.).
- Object lines about 0.70 mm; dimension lines about 0.30 mm.
- Text at least 2.8 mm high, "legible when reduced to half size prints".
- Upper case for all text "except shop assembly piece marks, which are usually shown in lower case".
- Electronic approval files in TIFF or PDF; half-size prints preferred for hard-copy approval.
- Source: [G1.3-2002 §1.1](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/g-1.3-2002-shop-detail-drawing-presentation-guidelines.pdf)

**Numbering and marks (G1.3-2002, bridge)**
- **§1.3 sequence:** Drawings are prefixed by type (see Q1) and sequenced logically. Lettered suffixes (2A, 2B…) are used when a member needs more than one sheet. — [G1.3-2002 §1.3](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/g-1.3-2002-shop-detail-drawing-presentation-guidelines.pdf)
- **§9 piece marks:** "All pieces should be given a piece mark. Labeling varies by Fabricator… the piece mark may be the drawing number followed by a letter." Gusset details carry length, width, thickness, edge distances, hole-to-hole, clip dimensions, material specification, testing, quantity and piece mark. Hole and slot sizes are indicated; "plain" material is noted. — [G1.3-2002 §9](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/g-1.3-2002-shop-detail-drawing-presentation-guidelines.pdf)

**Dimensioning (G1.3-2002, bridge)**
- "Start extension dimensions from the left end of steel, NOT centerline of bearing". This is a running dimension from a reference end.
- Give the centre-to-centre of all connection plates and stiffeners, and the dimension from each end of steel to the nearest stiffener.
- Develop longitudinal dimensions "in the cambered position".
- Dimension hole spacing from the top of the stiffener and from the web-connecting edge, not the other edges.
- Dimension skewed plates to the web face.
- Note clip, snipe and chip dimensions.
- Assign and label work points (WP) controlling geometry.
- Show camber ordinates perpendicular to the baseline.
- Source: [G1.3-2002 §§ on girders, stiffeners, crossframes](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/g-1.3-2002-shop-detail-drawing-presentation-guidelines.pdf)

**Erection framing plan (G1.3-2002 §10.1, bridge)**
- Show span lengths and spacing, but "Do not attempt to dimension the entire structure".
- "Indicate the shipping mark in the same relative position as it will be when the steel is erected".
- Field welds are located accurately, with proper weld symbols.
- Items by others are shown in phantom lines with notes.
- Source: [G1.3-2002 §10.1](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/g-1.3-2002-shop-detail-drawing-presentation-guidelines.pdf)

**Standard abbreviations (G1.3-2002 list, partial)**
- MK (mark), MATL, NC (numerical control), NS (near side), OPP., N.T.S., U.N. (unless noted), WP (work point), RA (ream assembled), WT (wrench tight / snug), and NDT codes (MT, RT, UT).
- Source: [G1.3-2002 abbreviations](https://www.aisc.org/globalassets/nsba/aashto-nsba-collab-docs/g-1.3-2002-shop-detail-drawing-presentation-guidelines.pdf)

**What a correct sheet shows (2005 checker checklist, building-side)**
- **Shop drawings:**
  - all necessary sections and views, "projected properly"
  - no ambiguous or redundant dimensions
  - "Nonstandard hole sizes and slot direction are clearly indicated"
  - all welds present and specified
  - framing faces of shear tabs indicated or marked
  - special remarks such as "ROLLED", "BENT", "Camber=XX"
- **Erection drawings:**
  - marks in the proper location
  - column orientation
  - a north arrow
  - plan and elevation dimensions
  - member sizes
  - field welds
  - top-of-floor, roof and landing elevations
  - "Furnish" / "Verify" items shown and clouded
  - erection sequence
  - special instructions to the erector
  - non-standard bolt sizes and types
- Source: [MSC Feb 2005](https://www.aisc.org/globalassets/modern-steel/archives/2005/02/2005v02_devil.pdf)

**Fabricator-specific standards**
- Fabricators impose their own detailing standards, programmed as software defaults ("all the detailers we work with can program their systems to have the same defaults as ours"). This is why mark and layout conventions differ between shops. — [MSC Feb 2003](https://www.aisc.org/globalassets/modern-steel/archives/2003/02/2003v02_standard_details.pdf)

**Piece marks in 2D vs model review**
- In 2D review, one interior beam-column joint needs "the erection plan (for the piece numbers) and a total of five piece drawings". In model review "piece numbers are irrelevant". — [AISC Model Review guide 2022](https://www.aisc.org/globalassets/aisc/publications/references/model_reviewapproval_guide_2022.pdf)

**Low-confidence mark examples** [snippet]
- Piece marks such as "2B4" or "B125" are painted or stamped on the piece and match a label on the erection drawing. — [open-exam-prep (low-quality study guide)](https://open-exam-prep.com/study-guides/icc-structural-steel-bolting-inspector/structural-drawings-and-schedules/framing-plans-and-grids)

### Inferences
- **Mark identity rule:** under §6.1.3 an automated mark-numbering engine must treat material specification and special requirements (Charpy, heat traceability) as part of mark identity. Geometric identity alone is not enough.
- **Reference-end dimensioning:** G1.3's rule (extension dimensions from the left end of steel, holes dimensioned from a stated reference edge, work points labelled) supports a pipeline default of dimension strings from one reference end and from work points. This is directly evidenced only for bridge members.
- **Revision block content:** AISC §4.2.3 (fixed number, revision number and date, each revision clearly identified) plus the 2005 checklist ("Furnish"/"Verify" items "shown and clouded") together imply each sheet needs a revision block and clouded changes.

### Gaps
- **Unverified practitioner recollections, building-side, to confirm with a fabricator's standards manual or the AISC detailing manual:**
  - **Mark series:**
    - assembly marks by member type: B beams, C columns, V/VB vertical braces, HB horizontal braces, G girders, P plates, L lintels, E embeds, A anchor rods
    - lower-case or prefixed single-part marks for fittings
    - numbering grouped by sequence, phase or area
  - **Dimensioning:**
    - running/ordinate dimension strings from a reference end
    - hole groups as "n spaces @ s = total"
    - gauge lines from the angle heel or web centreline
    - cope depth × length callouts
    - bevels as rise/run triangles (12 over x) rather than degrees
    - sloping members dimensioned along the work line
  - **Views:** elevation plus top/bottom and end views or sections.
  - **Scales:** assembly drawings around 3/4"–1" = 1'-0" (1:10–1:20); erection plans 1/8" = 1'-0" (1:100).
  - **Revisions:** clouds with a delta tag, and a revision block (number, date, description, by/checked).
- **No open primary source** for building-side assembly-drawing dimensioning rules: ordinate vs chain dimensions, rise/run bevel notation, gauge line conventions, cope callouts, hole-group callout format. The AISC *Detailing for Steel Construction* manual (paywalled) is the authoritative source to buy and review.
- **Building conventions** for title block contents, scale conventions, revision-cloud practice and mark prefix series: not found in open sources. Tekla/SDS2 documentation pages were blocked to automated fetch (HTTP 403).
- **Canadian conventions:** "shop details" / "erection diagrams" terminology confirmed only by search snippet; no primary text read.
- **G1.3 currency:** G1.3-2002 is the version read. A newer G1.3 edition may exist; not checked.

---

## Q4. Checks a detailer/checker performs before release

### Takeaway
The published checklists converge on these checks:
- complete and current documents
- every dimension checked
- member sizes and substitutions
- connections checked for fit, OSHA, capacity, erection clearance, matching mating members, and bolt entering and tightening access
- specification items: grade, Charpy, SSPC/paint, NDT, galvanizing venting, no-paint zones
- shippability (weight, width, length)
- quantities and BOM agreement
- shop-equipment limits
- erectability
- interfaces with other trades
- field bolt lists
- OSHA items
- completeness of scope

The tolerances an automated checker must enforce are in AISC 303-22 §7.5, §7.12 and §11. The QA trend is model checking replacing sheet-by-sheet checking.

### Cited Findings
**Checker checklist (MSC Feb 2005, 23 items, compiled with AISC's Committee on Steel Detailing)**
1. Correct and latest documents: prebills, take-offs, weld procedures, specs, addenda, RFIs.
2. Decide early whether a drawing can be saved or must be redrawn.
3. Title block correct.
4. Easy to read: views and sections present and projected properly; no ambiguous or redundant dimensions; details follow AISC, job specs and fabricator policy; "Could the piece be built from the information shown"; non-standard holes and slot direction shown; welds specified.
5. "Did I check ALL the dimensions?"
6. Member sizes, substitution impacts and approvals, required camber.
7. Connections: "a. Fit b. OSHA c. Equilibrium (capacity) d. Erection clearance e. Match mating members f. … framing faces of shear tabs … g. Whether bolts can be entered and properly tightened/tensioned".
8. Specs: material grade, Charpy, SSPC cleaning and painting, shop NDT, weld procedures, "no paint" zones, bolt testing, DTIs, shop assembly, galvanizing and venting, punching disallowed or reaming required.
9. "Is each shipping piece shippable? Overweight? Over width? Over length?"
10. Quantities.
11. BOM matches the picture; special remarks; ABM.
12. Erection-drawing readability items (see Q3).
13. Bolt sizes, grades and quantities; two washers or plate washers where required (slots, A490).
14. Scope complete, including miscellaneous items.
15. Cheaper fabrication alternatives.
16. Shop or galvanizer capacity: bend lengths and thickness, shop splices, punch sizes, lifting capacity.
17. "Are all pieces erectable?"
18. Interfaces with other trades.
19. Field bolt list and summary.
20. Consult the detailer.
21. OSHA (safety cable holes, joist connections).
22. Anything missed.
23. Avoid imposing personal preference.

Source: [Yeager/Francis, MSC Feb 2005](https://www.aisc.org/globalassets/modern-steel/archives/2005/02/2005v02_devil.pdf)
- **Checking roles:** "The checker—a person other than the detailer—then reviews that detail, certifies that it is complete and accurate, and affixes his initials to the 'checked by' block." The checker is expected to be at least equal to the detailer in experience. — [MSC Feb 2005](https://www.aisc.org/globalassets/modern-steel/archives/2005/02/2005v02_devil.pdf)

**Design-team review items (the external check)**
- Member size and material specification.
- Piece mark, plan location and base length.
- Camber.
- Surface preparation and coating.
- Connections: geometry; bolt size, type and spec; hole sizes and types; masking for SC connections; weld geometry, fillet size and length, PJP/CJP; connection material; copes and edge distances.
- Stiffeners.
- Openings for other trades.
- Alertness to "deep copes or top and bottom copes".
- Source: [West, MSC Mar 2003](https://www.aisc.org/globalassets/modern-steel/archives/2003/03/2003v03_shop_drawings.pdf)

**Responsibilities that drive checking (AISC 303-22)**
- **§4.4.1:** Approval "shall not relieve the fabricator of the responsibility for either the accuracy of the detailed dimensions… or the general fit-up of parts that are to be assembled in the field". — [AISC 303-22 §4.4.1](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **§4.3(e):** Using the engineer's files does not remove "responsibility for proper checking and coordination of dimensions, details, member sizes and fit-up, and quantities". — [AISC 303-22 §4.3(e)](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)

**Tolerances an automated checker must enforce (AISC 303-22)**
- **§7.12:** "The accumulation of mill tolerances and fabrication tolerances shall not cause the erection tolerances to be exceeded." — [AISC 303-22 §7.12](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **§11.2.1 member length:**
  - Members with both ends finished for contact bearing: ±1/32 in. (1 mm).
  - Other framing members: 1/16 in. (2 mm) up to 30 ft (9.1 m); 1/8 in. (3 mm) over 30 ft.
  - Source: [AISC 303-22 §11.2.1](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **§11.2.3–11.2.4 camber:**
  - Uncambered beams and trusses are fabricated so incidental camber is upward after erection.
  - Specified camber received at 75% from the mill needs no further cambering.
  - Camber tolerance is −0 / +1/2 in. (13 mm) for beams up to 50 ft (15 m), plus 1/8 in. (3 mm) per 10 ft over 50 ft.
  - Source: [AISC 303-22 §11.2.3–11.2.4](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **§11.2.7:** Base and bearing plate holes: ±1/8 in. (3 mm) from the detailed location relative to the column centrelines. — [AISC 303-22 §11.2.7](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **§11.2.8:** Welded built-up profile tolerances follow AWS D1.1/D1.8 for buildings and D1.5 for bridges. — [AISC 303-22 §11.2.8](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **§7.5.1 anchor rods**, which drive base plate hole oversizing on the embedment and anchor rod drawings:
  - Top of rod: ±1/2 in. (13 mm).
  - Horizontal position: 1/4 in. (6 mm) for 3/4–7/8 in. rods; 3/8 in. (10 mm) for 1–1-1/2 in. rods; 1/2 in. (13 mm) for 1-3/4–2-1/2 in. rods.
  - Source: [AISC 303-22 §7.5.1](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)
- **§11.3.1.1 columns:**
  - Plumbness 1:500 between working points.
  - Base position within 1/4 in. (6 mm).
  - Splice centreline offset ±1/4 in. (6 mm).
  - Elevator-adjacent columns within 1 in. (25 mm) for the first 20 stories, plus 1/32 in. (1 mm) per story, up to 2 in. (50 mm).
  - Source: [AISC 303-22 §11.3.1.1](https://www.aisc.org/globalassets/aisc/publications/standards/a303-22w.pdf)

**Quality trend: model checking (MSC Mar 2017)**
- "model checking is more the norm rather than a complete check of individual drawings".
- "Information now contained in the model is imported directly into shop processes… there are fewer eyes reviewing the work", and detailing offices "have fewer workers per project".
- "the inclusion of quality instructions such as welding and other non-model attributes is a common issue between detailer and fabricator."
- Source: [Merrifield, MSC Mar 2017](https://www.aisc.org/globalassets/modern-steel/archives/2017/03/qualityproceduresindetailingoffices.pdf)

**Fabricator-side check**
- Fabricators require subcontract detailers to deliver checked drawings, then "do a cursory check of our own". — [MSC Feb 2003](https://www.aisc.org/globalassets/modern-steel/archives/2003/02/2003v02_standard_details.pdf)
- [snippet] NISD's design-document guidelines include confirming member erectability. NISD's "Detailing for Erector's Safety and Efficiency" includes a checklist and bolt-access sketches (small columns, bolting access). — [Scribd copy of NISD guidelines](https://www.scribd.com/doc/270934183/GSTTEL)

### Inferences
- **Automatable checks (geometric and data):**
  - clash and clearance
  - bolt entering and tightening clearance (wrench and impact-gun envelope)
  - edge and spacing distances vs hole type
  - matching hole patterns on mating parts
  - shipping envelope and weight
  - BOM vs model reconciliation
  - repeated-mark consistency, including the material-identity rule in §6.1.3
  - camber notes vs the contract
  - tolerance stack-up at anchor rods vs base plate hole sizes
- **Harder to automate (judgement):**
  - "could the piece be built from this drawing"
  - erectability and sequence
  - cheaper alternatives
  - spec-derived notes: Charpy, NDT, no-paint zones, galvanizing venting
  - OSHA Subpart R items
- **Non-model attributes:** the 2017 note on welding instructions suggests that is where automated pipelines most often fail.

### Gaps
- **NISD QPP checklist text** (adopted 2015): not obtained; members only.
- **No quantified data** on checker error-catch rates or typical rework rates.
- **Canada:** CISC checking or quality requirements not found. CSA W47.1 certification affects who may draft or approve weld details on Canadian shop drawings (CWB-certified fabricators), but this was not verified.
- **OSHA 1926 Subpart R** detailing requirements (for example column anchor rod count and safety cable holes) were not read directly in this session.

---

## Q5. Effort / cost metrics (drawings per ton, hours per drawing, modelling vs drawing cleanup)

### Takeaway
No authoritative (AISC, NISD, CISC or peer-reviewed) benchmark for detailing hours per ton, drawings per ton or the modelling-vs-drawing split was found. The only figures are low-confidence blog ranges for detailing *price*: about $50–150 per ton and $85–100 per tonne. Treat them as placeholders, not inputs.

### Cited Findings
- [snippet, vendor/low confidence] "simple structures typically require 8-12 hours per ton of steel, medium complexity projects need 12-20 hours per ton, and complex structures with intricate connections and custom details demand 20-40 hours per ton".
  - The same source gives $50–150 per ton for complete drafting packages and $50–100 per sheet for basic shop drawings.
  - **These hours are almost certainly shop fabrication labour, not detailing.** At 8–40 h/ton, $50–150/ton implies at most about $19/h for drafting ($150 ÷ 8 h). That is below even the $27–32/h freelance rate in the next source. Do not use them as detailing hours.
  - Source: [theworldmag "Steel Fabrication Drawing Cost Guide 2026"](https://theworldmag.com/?p=21677)
- [snippet, marketplace blog/low confidence] Detailing priced at about $85–100 per tonne in the US, with $10,000–15,000 project minimums; freelance hourly rates around $27–32 and US client billing $80–100/h. — [CADcrowd blog](https://www.cadcrowd.com/blog/structural-steel-detailing-services-for-companies-steel-detailer-costs-and-rates/)
- **Drawing count per joint:** reviewing one interior beam-column joint in 2D takes six documents: the erection plan plus five piece drawings. This is a proxy for drawing-count density, not a per-ton metric. — [AISC Model Review guide 2022](https://www.aisc.org/globalassets/aisc/publications/references/model_reviewapproval_guide_2022.pdf)
- **Qualitative only:** detailing offices "have fewer workers per project" because model data flows directly into shop processes. — [MSC Mar 2017](https://www.aisc.org/globalassets/modern-steel/archives/2017/03/qualityproceduresindetailingoffices.pdf)

### Inferences
- **Approval turnaround:** the 14-day default in AISC 303-22 §4.4 sets a floor on calendar time per approval round-trip, independent of detailing hours. Schedule models for an automated pipeline should count approval cycles, not just production hours.
- **Implied detailing effort (rough):** dividing the blog price figures ($85–100/tonne) by the billing rates ($80–100/h) gives roughly 1 detailing hour per tonne at US client rates. This is an order-of-magnitude inference from two low-confidence sources, not a benchmark.

### Gaps
- **Benchmarks:** no credible published benchmark found for:
  - detailing hours per ton by building type
  - drawings per ton (assembly plus single-part sheets)
  - hours per drawing
  - share of time in modelling vs connection work vs drawing cleanup and annotation
  - checker hours as a share of detailer hours
- **Possible sources:**
  - NISD or AISC surveys (not found publicly)
  - fabricator detailing-cost databases
  - interviews with detailing managers
  - detailing-firm time logs, for example drawing-tracking tools such as Soule's (not checked)
- **US vs Canada:** no differences in effort were found.
