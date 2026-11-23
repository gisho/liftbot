# AI, LLMs, ML and rule engines for structural steel detailing, connection design and drawing automation (2022-2026)

Evidence tags used below:
- **[fetched]**: I read the page directly.
- **[summary]**: taken from a search-result summary; the page itself was not read.
- **[title only]**: only the title or a one-line description was seen.
- **[marketing]**: the vendor's own claim, not independently verified.
- **[background, pre-2022]**: older than the 2022-2026 window.

## 1. Startups and products using AI for steel estimating, detailing and drawing automation

### Takeaway
Most of the commercial AI activity and money is in PDF takeoff for estimating. Most vendors frame it as AI drafting the takeoff and the estimator verifying it. A few small AI-first detailing entrants exist (Structomat, DraftAid), but all their evidence is self-reported demos. AI drawing-review and RFI-prevention startups raised seed rounds in 2025, but they serve general construction rather than steel, and none publish accuracy figures.

### Cited Findings
**AI takeoff and estimating from PDFs**
- Attentive.ai, maker of Beam AI takeoff, raised a $30.5M Series B in November 2025. Insight Partners led it, total funding is about $48M, and the money is to expand "beyond automated takeoffs" into estimating and bidding [summary]. Sources: [Business Wire](https://www.businesswire.com/news/home/20251112659082/en/Attentive.ai-Secures-$30.5-Million-Series-B-to-Accelerate-AI-Innovation-in-Construction), [Construction Dive press release](https://www.constructiondive.com/press-release/20251111-attentiveai-secures-305-million-series-b-to-accelerate-ai-innovation-in).
- Before that, Attentive.ai closed a $12M Series A in two tranches in early 2025 [summary]. Source: [Vertex Holdings](https://vertexholdings.com/news/attentive-ai-completes-12m-series-a-round-to-expand-ai-offerings-for-the-construction-industry/).
- Beam AI's reported customer count varies between more than 1,100 companies and more than 1,200 contractors and suppliers across coverage. I did not verify which figure comes from which source [summary, marketing]. Sources: [Attentive.ai blog](https://attentive.ai/blog/attentive-ai-secures-30-5m-series-b-to-make-ai-the-backbone-of-preconstruction), [Inc42](https://inc42.com/?p=538494).
- Beam AI's structural steel page offers AI steel takeoffs with QA review, exported to Excel or PDF [summary, marketing]. Source: [Beam AI structural steel](https://www.ibeam.ai/subcontractors/structural-steel).
- SteelFlo targets small and mid-size fabricators [summary, marketing]. Source: [SteelFlo](https://www.steelfloai.com/), [pricing](https://www.steelfloai.com/pricing).
  - The AI finds and boxes every steel member on every page, and the estimator verifies each detection against the drawing.
  - Its Pro plan is listed at $399/month for 10 AI takeoffs.
- Alkali takes off beams, columns, bracing, base plates and panels from PDF bid sets and exports to Tekla, Bluebeam, Adobe and Excel. It claims more than 2,500 steel projects [summary, marketing]. Source: [Alkali](https://takeoff.alkali.engineering/).
- SketchDeck takes full PDF sets, including scanned sheets, and outputs a bill of materials plus a marked-up PDF showing where each number came from. It exports to Tekla PowerFab, STRUMIS, E.J.E., FabTrol and Excel [summary, marketing]. Source: [SketchDeck product page](https://sketchdeck.ai/product/).
- Allplan/SDS2 markets "Steel Genie" with the page title "Estimate Structural Steel Up to 50% Faster" [title only, marketing]. Source: [SDS2/Allplan](https://go.sds2.com/whats-new-steel-genie-estimate-structural-steel-up-to-50-faster).

**AI-first detailing and drawing generation**
- Structomat calls itself "an AI engineering agent" [fetched, marketing]. Source: [Structomat](https://structomat.com/).
  - **Inputs:** DWG, DXF, PDF, scans or photos, IFC, or existing models.
  - **Outputs:** an analysis model with code checks (AISC 360, Eurocode 3), a PDF calculation report, connection design with finite-element check reports, a numbered 3D fabrication model, GA and assembly drawings in DWG, shop drawings, and IFC4 handover.
  - **Software:** "Every step runs in the industry's own software, driven through its API", but the site does not name the products.
  - **Review:** "Automation prepares; a licensed engineer reviews and signs anything that will be built."
  - **Crane-canopy demo timings:** analysis, design and report in 5 min 52 s; connections in 19 min 15 s (15 connections); shop drawings and package in 8 min 18 s (104 shop drawings). The engineer's review time is excluded.
  - **Not stated:** customer counts, location, founding date and funding.
- Another Structomat case study describes a detailing model turned into 924 shop drawings, 21 GA sheets, CNC files and lists [summary, marketing]. Source: [Structomat](https://structomat.com/).
- Engineering.com covered DraftAid on 2 Apr 2024 [fetched]. Source: [Engineering.com, "Hey, AI. Make my drawings."](https://www.engineering.com/hey-ai-make-my-drawings/).
  - **What it does:** generates dimensioned 2D drawings of structural steel and aluminium extrusion parts from Autodesk Inventor or STEP files, using "a combination of machine learning and rules".
  - **Company:** Y Combinator, $500k initial funding, a team of five in San Jose.
  - **Output quality:** the founder claims output is "80 to 90% complete". The reviewer estimated 95% after a quick check that found one error, but says that check was much lighter than a real fabrication drawing check.
  - **Maturity:** "closest to a salable product" as a structural shape detailer, with no price set.
  - **Scope:** part drawings from mechanical CAD, not Tekla/SDS2-class detailing of whole structures. Its current status is unknown.
- Parabuild generates 2D part and assembly drawings from the 3D model and uses AI to place dimensions [summary, marketing]. Source: [Parabuild](https://www.parabuild.com/).
- Detailing service firms now advertise AI [summary, marketing]:
  - Quantum Steel Design cites "proprietary AI and jumpSteel Pro automation". Source: [Quantum Steel Design](https://www.quantumsteeldesign.com/).
  - Advanced Steel Detailing says it uses AI models while experienced detailers check every drawing. Source: [Advanced Steel Detailing](https://advancedsteeldetailing.com/).
- Qnect's QuickQnect is cloud software that automates connection design for fabricators [background, pre-2022]. I found no information on its current status.
  - Nucor was the lead investor in 2018. Source: [AISC Modern Steel news, 2018](https://aisc.org/modernsteel/news/2018/april/qnect-receives-investment-from-nucor).
  - Walters Group became a fabricator partner. Source: [SteelOrbis](https://www.steelorbis.com/steel-news/latest-news/canadian-fabricator-signs-on-as-strategic-partner-with-software-company-892152.htm).
  - Coverage of the cloud approach: [ENR](https://www.enr.com/articles/39051-detailing-and-optimizing-steel-connections-in-the-cloud).

**AI drawing review and RFI prevention (general construction, not steel-specific)**
- Buildcheck raised a $5.9M seed round announced 9 Dec 2025, led by Uncork Capital. It checks drawings across disciplines for errors and coordination conflicts and reports more than 50 paying customers [summary, marketing]. Sources: [Buildcheck](https://buildcheck.ai/insights-case-studies/buildcheck-raises-5-9m), [Pulse 2.0](https://pulse2.com/buildcheck-5-9-million-seed-funding/).
- Structured AI (YC-backed, founded in Oxford) raised a $4.2M seed round. Its agents review construction drawings "to catch problems before they turn into RFIs and change orders", and its platform loads IFC or Revit models alongside the PDF set. The round date was not found [summary, marketing]. Source: [Construction Industry AI](https://www.constructionindustry.ai/funding/structured-ai-42m-seed-construction-qaqc/).

### Inferences
- Funding is concentrated in takeoff (tens of millions of dollars for Attentive.ai) and in generic drawing QA (single-digit-million seed rounds). I found no comparably funded AI company doing steel detailing or connection design.
- The takeoff products converge on one pattern: detect members on PDFs, then have a human verify each detection, with traceability back to the sheet. This suggests full autonomy is not yet trusted, or not yet good enough.
- Structomat's stated architecture is the credible pattern for detailing given liability (see Q5): drive incumbent detailing and analysis software through its API, keep a deterministic core, and have a licensed engineer sign.
- "AI-enabled detailing" from service firms is marketing language. No firm documents what the AI actually does.

### Gaps
- I found no funding information for Togal.AI or other general takeoff players; the one search that covered them returned nothing.
- Structomat's underlying software, customers, funding and independent validation are unknown.
- DraftAid's status after 2024 is unknown.
- I found no independent, third-party accuracy test of any steel takeoff tool. All accuracy claims are vendor-side or absent.
- Buildcheck and Structured AI publish no RFI-reduction or defect-catch rates.

## 2. Vendor AI features in Tekla, Advance Steel/Autodesk, SDS2 and IDEA StatiCa

### Takeaway
Incumbents add AI in three ways:
- **Retrieval of firm drawing templates:** Tekla's AI Cloud Fabrication Drawings.
- **Chat and natural-language assistants:** the Trimble Assistant and AI Model Assistant, and Allplan Max inside SDS2.
- **ML surrogates on top of deterministic checks:** IDEA StatiCa's utilisation predictor.

Connection design itself stays rule-, library- or FE-based. No vendor publishes accuracy or productivity measurements. Maturity varies by feature:
- **Preview, labs or beta:** Tekla's AI drawings, Tekla's AI Model Assistant and SDS2's AI label placement.
- **Shipped:** IDEA StatiCa's ML predictor, in release 26.0.
- **Unknown:** the general-availability status of the SDS2 2027 Allplan Max tools.

### Cited Findings
**Trimble Tekla**
- Tekla Structures 2025, announced 12 Mar 2025, introduced an "AI Cloud Fabrication Drawing service" as a preview, alongside drawing automation tools and the Trimble Assistant [summary]. Sources: [Trimble press release](https://news.trimble.com/2025-03-12-Trimble-Expands-Connected-Workflows-in-Tekla-Structures-2025), [Tekla 2025 support page](https://support.tekla.com/tekla-2025/tekla-structures).
- The Tekla 2026 release notes describe the AI drawing feature as follows [fetched]. Source: [Trimble help, Tekla 2026](https://help.trimble.com/tekla-2026/tekla-structures).
  - It was "Launched in 2025 as a preview feature for Diamond licenses".
  - A new AI model "improves template matching from the cloud libraries", and the interface shows the top three matches.
  - "a human-in-the-loop step helps fine-tune the AI suggestions".
  - Cloning of annotations, dimensions and views is more reliable.
  - The page gives no accuracy or time numbers and does not state that the feature is generally available.
- The same 2026 page describes the Trimble Assistants for Tekla (Preview) and an **AI Model Assistant** (early preview, via Trimble Labs) [fetched]. Source: [Trimble help, Tekla 2026](https://help.trimble.com/tekla-2026/tekla-structures).
  - It performs natural-language modelling tasks such as creating columns at grid points, modifying beam profiles, creating connections and exporting drawings.
  - "The AI Model Assistant reads your model context in real-time"; "The feature is still learning, but it is already making headway."
- A third-party glossary page claims the AI drawings reach "95% of manual standard". I found no Trimble source for this figure, so treat it as unverified. Source: [Nomic glossary](https://www.nomic.ai/glossary/ai-cloud-fabrication-drawings).

**Allplan / SDS2** (all [summary, marketing])
- SDS2 2027 brings in "Allplan Max" AI tools [summary, marketing]. Sources: [What's new in 2027](https://go.sds2.com/whats-new-in-2027-sds2-steel-genie-manufacton), [SDS2 2027 modelling](https://go.sds2.com/whats-new-in-sds2-2027-smarter-more-efficient-modeling).
  - **AI BIM Analyst:** natural-language queries of the model, "up to 5x faster".
  - **AI Coach:** chat help inside the software.
  - **Non-AI connection features:** "Direct Welded Connection Design" and "Advanced Connection Group Reporting" for reviewing connection design packages.
- The SDS2 beta programme advertises "AI-driven label placement [that] reads the geometry instead of guessing" [summary, marketing]. Source: [SDS2 Beta](https://sds2.com/beta/).
- SDS2 2026 focused on a redesigned drawing editor, "connection intelligence" and auto-grouping of connections [summary, marketing]. Source: [SDS2 2026](https://sds2.com/sds2-2026/webinar-series/).
- SDS2's long-standing connection design is rule-based: it "builds a connection based on the given load requirements and framing conditions" [summary]. Source: [SDS2 blog](https://blog.sds2.com/5-ways-sds2-can-improve-your-bim-projects-in-structural-steel).

**IDEA StatiCa**
- IDEA StatiCa 26.0 was released on 22 Apr 2026 [fetched]. Source: [IDEA StatiCa 26.0 blog](https://www.ideastatica.com/blog/idea-statica-26-0-synchronized-anchoring-bulk-connection-workflows-aashto-for-infrastructure-projects-and-the-new-section-app).
  - It adds a "machine learning prediction engine" in the Connection app that shows the maximum utilisation in real time as parameters change, as a rough estimate before the full CBFEM calculation.
  - The API plus Connection Library lets users automate connection design via "AI-assisted prompts", with no advanced programming needed.
  - Bulk workflows group similar connections and apply a template to one reference connection, and the "Checkbot algorithm" handles the rest. This grouping is not labelled as AI.
  - No accuracy or time figures are given.
- Version 24.0 reportedly added automatic weld and bolt sizing trained on ML data from "thousands of weld models" [summary; I could not pin this to a specific page]. Sources: [IDEA StatiCa blog](https://www.ideastatica.com/support-center/blog/design-connections-in-just-a-few-clicks), [IDEA StatiCa APIs](https://www.ideastatica.com/bim-links/apis).
- A claim that design time falls by "up to 75-85%" appears only in a LinkedIn post [marketing, unverified]. Source: [LinkedIn](https://ee.linkedin.com/in/alexander-denisov-053a3a152).

**Autodesk**
- Revit 2023 (April 2022) added library-based connection design automation. Out-of-the-box rules read analysis results, match steel intersections to library connections and model them automatically [summary]. Source: [Autodesk Revit blog](https://blogs.autodesk.com/revit/2022/04/14/revit-2023-library-based-connection-design-automation).

### Inferences
- **Generation by retrieval:** Tekla's AI drawings retrieve and clone the firm's existing drawing templates rather than generate drawings from scratch, which is lower risk because the firm's standards are reused. The human-in-the-loop step shows that template choice is still error-prone.
- **AI at the periphery:** vendors put AI in search, chat, label placement and pre-check estimates. The authoritative engineering result (CBFEM, AISC/EC3 checks, connection rules) stays deterministic. This is consistent with liability constraints.
- **Natural language driving the API:** Tekla's AI Model Assistant ("create connections") and IDEA's "AI-assisted prompts" via the API both convert natural language into calls to an existing deterministic API. This is the same architecture Structomat claims.

### Gaps
- No Advance Steel or Autodesk Assistant feature for steel detailing was found.
- I found no general-availability date and no measured template-match accuracy for Tekla's AI drawings.
- I found no validation error statistics for IDEA StatiCa's ML utilisation predictor.
- I found no independent user studies of any of these features.

## 3. Research on knowledge-based and rule-based connection detailing, automatic connection selection and design-for-fabrication rules

### Takeaway
In-window research is thin. The only confirmed in-window item is a 2023 KTH master's thesis that frames connection-type selection in Tekla as classification. An undated Tampere thesis uses k-NN matching over connections in existing Tekla models. Production systems (SDS2, Revit libraries, Tekla components, Qnect, IDEA templates) remain rule- and library-based. LLM-agent papers in structural engineering cover analysis modelling, not connection detailing. I found no 2022-2026 peer-reviewed work on design-for-fabrication rules for steel detailing.

### Cited Findings
- Zixin Zhou's 2023 KTH master's thesis, "Building Information Modeling Connection Recommendation Based on Machine Learning Using Multimodal Information", frames recommending the connection type in Tekla Structures as a classification problem [fetched abstract]. Source: [DiVA / KTH thesis](https://www.diva-portal.org/smash/get/diva2:1784233/FULLTEXT01.pdf).
  - BIM objects are represented as attributes plus 2D images.
  - XGBoost on the attribute data performed best, with a maximum accuracy of 0.9283.
  - An improved CNN on the images reportedly gained up to about 5%; the PDF text is garbled, so this figure is uncertain.
  - Late and intermediate multimodal fusion did not improve results.
  - The abstract does not report dataset size.
  - The thesis motivates the work by noting that existing approaches "rely on predefined rules" or scale poorly.
- Helminen (Tampere University) studied automated generation of steel connections by machine learning [summary; date not verified, it may predate 2022]. Sources: [Tampere thesis](https://trepo.tuni.fi/bitstream/handle/10024/115724/Helminen.pdf?sequence=2&isAllowed=y), [ResearchGate](https://www.researchgate.net/publication/377635305_Automated_Generation_of_Steel_Connections_of_BIM_by_Machine_Learning).
  - It clusters existing connections, uses k-NN to place the best-matching connection into new models, and tests on 13 industrial steel structures modelled in Tekla (10 used to build datasets).
  - Labels came from a decision-tree clustering approach, and the author notes that exact labelling "is a time-consuming task".
  - It suggests accuracy could be tuned by weighting each connection feature.
- A 2026 Springer paper predicts the structural performance of a long-bolted steel connection with ML, reporting 95% validation and test accuracy. It concerns capacity prediction, not selection or detailing [summary]. Source: [Springer](https://link.springer.com/article/10.1007/s43503-026-00087-9).
- Commercial rule engines remain the working approach:
  - Revit 2023 rules match intersections to a connection library using analysis results [summary]. Source: [Autodesk](https://blogs.autodesk.com/revit/2022/04/14/revit-2023-library-based-connection-design-automation).
  - SDS2 designs connections from loads and framing conditions [summary]. Source: [SDS2 blog](https://blog.sds2.com/5-ways-sds2-can-improve-your-bim-projects-in-structural-steel).
  - IDEA StatiCa uses templates, Checkbot grouping and an API [fetched]. Source: [IDEA StatiCa 26.0](https://www.ideastatica.com/blog/idea-statica-26-0-synchronized-anchoring-bulk-connection-workflows-aashto-for-infrastructure-projects-and-the-new-section-app).
- LLM-agent papers in structural engineering:
  - arXiv 2510.11004 (Oct 2025) builds steel braced-frame models with a multi-agent setup that handles element connectivity and brace connection nodes. It addresses analysis modelling, not connection design [summary]. Source: [arXiv 2510.11004](https://arxiv.org/pdf/2510.11004).
  - arXiv 2507.02938 describes an LLM agent that goes from natural-language prompts and calculation documents to a complete STAAD model [summary]. Source: [arXiv 2507.02938](https://arxiv.org/pdf/2507.02938).
  - Related titles on hallucination-reducing multi-agent modelling, verification-driven code-compliant design and traceable agent benchmarks [title only]. Sources: [arXiv 2603.07728](https://arxiv.org/pdf/2603.07728), [arXiv 2608.07978](https://arxiv.org/pdf/2608.07978), [arXiv 2607.14896, StructureClaw](https://arxiv.org/pdf/2607.14896).

### Inferences
- **Labels are the bottleneck.** ML connection selection depends on labelled connections from a firm's past Tekla models, and labelling is costly according to Helminen. Rule libraries encoding firm standards plus AISC/EC3 limits are therefore still the practical baseline. ML at best recommends a connection type within those libraries.
- **Agents call deterministic tools.** The recurring architecture in the LLM structural papers is an agent that calls deterministic tools (STAAD, FE) and verification loops. Connection detailing would plausibly follow that pattern, with the LLM choosing and parameterising library connections and a rule or FE engine checking them, but I found no paper demonstrating it.

### Gaps
- I found no 2022-2026 peer-reviewed paper (e.g. in Automation in Construction or ASCE) on knowledge-based or ontology-based steel connection design. The searches surfaced only theses and vendor material, so this may be a search limit rather than true absence.
- I found nothing on design-for-fabrication or constructability rule checking for steel detailing, such as bolt access, weld access, cope rules or shop-versus-field preferences.
- I found no paper on an LLM agent for steel connection selection or detailing. The structural LLM-agent papers found cover analysis modelling only.
- The publication year of the Helminen thesis was not verified; the DiVA thesis is from 2023 (KTH).
- Fabricators report that connection preferences are shop- and equipment-specific (ISARC 2026, Q5). No research I found models connection selection conditioned on a fabricator's equipment or shop standards.

## 4. Research on LLM and vision-model reading of engineering drawings, and on generating or checking drawings

### Takeaway
2024-2026 benchmarks agree:
- **Text:** multimodal models read the text on drawings well (up to 0.95 on OCR-type QA).
- **Symbols and counting:** they are weak at symbols and counting (0.40-0.55 on symbol tasks).
- **Cross-sheet reasoning:** they are weak at reasoning that cross-references sheets.
- **Versus professionals:** on real structural drawings the best model scores about 77% against about 95% for experienced professionals.
- **Quantity takeoff:** this is the weakest category, with the best model at 41.7% and several models near zero.

Drawing-to-model research is mostly member detection (YOLO) on concrete or general structural drawings. I found no end-to-end steel pipeline. Drawing generation in practice is template- and rule-driven, not LLM-generated.

### Cited Findings
**Benchmarks**
- AECV-Bench (Kondratenko et al., arXiv, 8 Jan 2026) evaluates models on 120 architectural floor plans for counting doors, windows, bedrooms and toilets, plus 192 drawing-grounded QA pairs [fetched abstract]. Source: [arXiv 2601.04819](https://arxiv.org/abs/2601.04819).
  - OCR and text-centric QA reach up to 0.95 accuracy, while spatial reasoning is "moderate".
  - Symbol-centric understanding is the weakest area, "often 0.40-0.55", with "substantial proportional errors"; door and window counting is especially unreliable.
  - The authors call robust drawing understanding "unsolved" and recommend domain-specific representations and tool-augmented, human-in-the-loop workflows.
  - The model names were not visible in the abstract.
- DrawingVQA (Jung, Fu and Golparvar-Fard; arXiv 16 Jul 2026; CVPR 2026 findings) uses 92 QA pairs drawn from 33 structural Issued-for-Construction drawing sets across six campus building projects [fetched]. Sources: [arXiv 2607.15418](https://arxiv.org/html/2607.15418v1), [CVF](https://openaccess.thecvf.com/content/CVPR2026F/papers/Jung_DrawingVQA_A_Real-World_Benchmark_for_Multi-Depth_Visual-Textual_Reasoning_on_Construction_CVPRF_2026_paper.pdf).
  - **Small sample:** with only 92 items, each question is worth about 1.1 points, and the quantity-takeoff subscore rests on a handful of items.
  - **Model scores:** Gemini-2.5-Pro 71.7%, Gemini-2.5-Flash 66.3%, o3 58.7%, Claude-4.5-Sonnet 57.6%, GPT-4o 48.9%. Open-source models scored about 28-53%, against a random baseline of 27.2%. Gemini-3-pro-preview scored 77.2% (appendix).
  - **Human scores:** the human average was 68.4%; undergraduates 62.8%, graduate and early-career 78.2%, experienced professionals 94.9%.
  - **Quantity takeoff** was the weakest category: the best model scored 41.7%, and several scored near zero.
  - **Failure modes:**
    - The model reasons correctly but miscounts columns or attaches a callout to the wrong neighbouring element.
    - It stops cross-referencing after the first plausible reference.
    - It misreads drafting conventions such as weld symbols and acronyms.
  - **Text-only ablation:** o3 fell from 58.7% to 29.5%, and Gemini-2.5-Flash from 66.3% to 9.8%.
  - The authors judge current models "not yet reliable for autonomous professional practice".
- Enginuity (arXiv 2606.03410) uses diagrams from military service manuals [summary]. Source: [arXiv 2606.03410](https://arxiv.org/pdf/2606.03410).
  - Frontier models localise components fairly well, but description fidelity and free-form diagram reasoning are weak.
  - Token-overlap metrics understate capability in this domain.
- MechVQA (arXiv 2605.30794) benchmarks mechanical-drawing understanding: dimensions, callouts, symbols, cross-view spatial reasoning and drafting-standard conventions [summary; results not read]. Source: [arXiv 2605.30794](https://arxiv.org/html/2605.30794v1).
- DesignQA (arXiv 2404.07917, 2024) pairs engineering drawings with design rules to test dimension-based compliance questions [summary; results not read]. Source: [arXiv 2404.07917](https://arxiv.org/pdf/2404.07917).
- A Springer (Artificial Intelligence Review) evaluation found that GPT-4V extracted all dimensions from a drawing correctly in 67% of trials when told the part type, and described the part poorly without that hint [summary]. Source: [Springer AIR](https://link.springer.com/article/10.1007/s10462-025-11290-y).
- Related titles on fine-tuning a VLM for engineering-drawing information extraction, and on compact VLMs for PCB drawing parsing [title only]. Sources: [arXiv 2411.03707](https://arxiv.org/pdf/2411.03707), [arXiv 2608.29268](https://arxiv.org/pdf/2608.29268).

**Drawing-to-model (2D to BIM)**
- A YOLO detector was trained on 1,500 scanned structural drawings to detect components for reconstructing 3D models of existing buildings [background, pre-2022, summary]. Source: [MDPI Applied Sciences 2020](https://doi.org/10.3390/app10062066).
- A YOLO conference paper reports over 80% average recognition accuracy and 0.63 s per image for beams and columns [background, pre-2022 per search summary; ASCE proceedings, date not verified]. Source: [ASCE](https://ascelibrary.org/doi/10.1061/9780784482865.080).
- DBAL-YOLO targets the known weakness of detectors on "slender structural components like beams and columns amidst the dense linework", then combines detected members with U-Net-segmented walls to reconstruct a 3D model independently of commercial BIM software [summary]. Source: [EurekAlert](https://www.eurekalert.org/news-releases/1117571).

**Generating and checking drawings**
- Generation in shipping products is template- or rule-driven:
  - Tekla matches templates from cloud libraries and clones annotations, with a human-in-the-loop step [fetched]. Source: [Trimble help](https://help.trimble.com/tekla-2026/tekla-structures).
  - SDS2 is beta-testing AI label placement [summary]. Source: [SDS2 Beta](https://sds2.com/beta/).
  - DraftAid combines ML and rules; its founder claims "80 to 90% complete" [fetched]. Source: [Engineering.com](https://www.engineering.com/hey-ai-make-my-drawings/).
- Checking: Buildcheck and Structured AI sell AI review of drawing sets but publish no detection rates [summary, marketing]. Sources: [Buildcheck](https://buildcheck.ai/insights-case-studies/buildcheck-raises-5-9m), [Construction Industry AI](https://www.constructionindustry.ai/funding/structured-ai-42m-seed-construction-qaqc/).

### Inferences
- **The failure modes are the steel content.** The weaknesses benchmarks find are exactly what steel takeoff and detailing from PDFs relies on: symbol literacy (weld symbols, section marks), counting repeated members, and cross-referencing plans to sections and schedules. DrawingVQA is the closest evidence because it uses real structural Issued-for-Construction drawing sets.
- **AECV-Bench transfer is an inference.** AECV-Bench uses architectural floor plans, and applying its symbol and counting results to steel framing plans is an inference, not a finding.
- **Recommended pipeline shape:** benchmark authors recommend VLM/LLM reading for text and OCR plus localisation, combined with deterministic geometry and rules, tool calls, and human verification at the member level. This matches what commercial takeoff vendors ship, where the estimator verifies each detection.
- **Visual input matters.** The large text-only drops in DrawingVQA show that answers genuinely depend on the image. Better drawing representations (vector or PDF geometry rather than raster) are a plausible lever, but none of the sources here tested that on steel.

### Gaps
- I found no benchmark built on steel framing plans, steel shop drawings or connection details.
- I found no end-to-end pipeline from steel drawings to a model. The drawing-to-BIM work found targets general or concrete structural drawings (beams, columns, walls).
- I found no published work on LLMs generating fabrication drawings, or on LLM checking of steel shop drawings against design drawings, with measured accuracy.
- I did not read the per-model and per-task results of MechVQA, DesignQA, Enginuity or arXiv 2411.03707.
- AECV-Bench's model list and counting metrics (exact match, MAPE) require the PDF, which was not read.

## 5. Evidence on accuracy, productivity gains and adoption barriers (liability, EOR approval, standards)

### Takeaway
Hard evidence is scarce.
- **Productivity:** the published figures are vendor-run timings or marketing percentages.
- **Accuracy:** the only independent figures come from academic benchmarks, which show performance below professional level.
- **The structural barrier:** under AISC 303-22, connection design responsibility stays with the engineer of record or a delegated licensed engineer. This rests on a search summary of a March 2026 MSC article (the page returned 403) and a 2020 MSC article on the earlier 303-16. Credible products therefore position AI as drafting, with human or engineer review and a stamp.
- **Other barriers:** broader surveys cite skills shortages, cost, data quality and coordination.

### Cited Findings
**Liability, the engineer of record (EOR) and standards**
- Under ANSI/AISC 303-22, the EOR must designate one of three options for each connection: provide the complete design; let an experienced detailer select or complete it from supplied criteria; or delegate it to a licensed engineer working for the fabricator [summary]. Source: [Modern Steel Construction, March 2026, "Proper Delegation"](https://lsc-pagepro.mydigitalpublication.com/publication/?i=860299&article_id=5106216&view=articleBrowser).
- When connection design is delegated, the EOR must supply the required forces, specify LRFD or ASD, and review the submitted calculations [summary]. Source: [MSC, March 2026](https://lsc-pagepro.mydigitalpublication.com/publication/?i=860299&article_id=5106216&view=articleBrowser).
- Delegation does not shift responsibility: the EOR remains responsible for the structure's adequacy, citing AISC 303-16 Section 1.9.2 [background, pre-2022, summary]. Source: [MSC, April 2020, "Delegating Connection Design"](https://lsc-pagepro.mydigitalpublication.com/publication/?m=7946&i=653320&view=articleBrowser&article_id=3624311).
- Vendors and practitioners state that a licensed person signs:
  - Structomat: "a licensed engineer reviews and signs anything that will be built" [fetched]. Source: [Structomat](https://structomat.com/).
  - A structural engineering software blog says "the engineer of record - not the model - verifies, stamps and owns every number" [summary, vendor opinion]. Source: [CalcSteel blog](https://calcsteel.com/blog/ai-structural-engineering).
  - A fabrication software blog says AI generates preliminary connection designs that a PE reviews and stamps, and it flags liability for AI-designed connections as an open question [summary, vendor opinion]. Source: [SteelFlo blog](https://www.steelfloai.com/blog/ai-in-construction-2026).
- In adjacent Revit documentation tooling, Pirros's "Mira" previews proposed changes and waits for engineer approval before modifying the model [summary]. Source: [ENGtechnica](https://engtechnica.com/steel-detailing-connects-structural-design-with-fabrication/).

**Accuracy (independent)**
- DrawingVQA, on 92 items: best model 77.2% overall against 94.9% for experienced professionals; quantity takeoff at most 41.7% [fetched]. Source: [arXiv 2607.15418](https://arxiv.org/html/2607.15418v1).
- AECV-Bench: symbol-centric tasks 0.40-0.55, OCR up to 0.95 [fetched abstract]. Source: [arXiv 2601.04819](https://arxiv.org/abs/2601.04819).

**Productivity claims** (all vendor-originated)
- Structomat: about 33 minutes of machine time for analysis, 15 connections and 104 shop drawings on a demo canopy, excluding engineer review [fetched, marketing]. Source: [Structomat](https://structomat.com/).
- DraftAid: drawings "80 to 90% complete" [fetched, founder claim]. Source: [Engineering.com](https://www.engineering.com/hey-ai-make-my-drawings/).
- SDS2 AI BIM Analyst: "up to 5x faster" information retrieval [summary, marketing]. Source: [SDS2 2027](https://go.sds2.com/whats-new-in-2027-sds2-steel-genie-manufacton).
- Steel Genie: "up to 50% faster" estimating [title only, marketing]. Source: [SDS2/Allplan](https://go.sds2.com/whats-new-steel-genie-estimate-structural-steel-up-to-50-faster).
- IDEA StatiCa: "75-85%" design-time reduction, from a LinkedIn post [marketing, unverified]. Source: [LinkedIn](https://ee.linkedin.com/in/alexander-denisov-053a3a152).
- Tekla AI drawings: "95% of manual standard", from a third-party glossary [unverified]. Source: [Nomic glossary](https://www.nomic.ai/glossary/ai-cloud-fabrication-drawings).

**Adoption barriers**
- RICS's 2025 AI in construction report found nearly three-quarters of companies have not moved beyond initial discussions or have no AI capability or planning. Lack of skilled personnel is the most-cited barrier [summary]. Source: [RICS 2025](https://www.rics.org/news-insights/artificial-intelligence-in-construction-report).
- Baghery and Afsari (Virginia Tech), in their ISARC 2026 paper "Opportunities and Challenges of the Adoption of Artificial Intelligence in Steel Fabrication for Construction", combine a literature review with a focus group of eight experts from US steel fabrication companies [fetched, excerpts: text extracted from the PDF and read in parts]. Source: [IAARC ISARC 2026](https://www.iaarc.org/publications/fulltext/ISARC2026_1067.pdf).
  - "None of the participants reported having experience with AI-based cost-estimating tools", though they said other fabricators had used such tools and named one commercial takeoff vendor (SketchDeck).
  - Participants viewed automated shop-drawing generation as an opportunity: "we are going to have shop-drawings supplied to us; they will automatically be done once they go to the next stage by the engineer".
  - **Lack of standardisation in connection design workflow:** "connection design preferences were driven by the equipment we had on the shop floor". Robotic fitting shifted connections from bolted clip angles to flat plates "because the robotic arm handles flat plates". "in the bridge work, you don't delegate connections". The authors conclude this "limits the applicability of AI, as data-driven models require consistent design patterns and structured inputs".
  - **Incomplete design models:** engineers' models "aren't complete enough", so AI-based estimation "cannot fully rely on existing design models".
  - **Unreliable, poorly formatted data:** reliability depends on training ("the reliability of AI is based off of how well you train"). Input data is non-standardised ("the format of the data and the way it is set up is the real challenge"). When older or differently detailed drawings are uploaded, "the model will see the differences and will not know how to interpret them".
  - **Limited supply-chain integration:** poor digital coordination among mills, fabricators and contractors (for example, inconsistent barcoding) limits AI integration.
  - **Other barriers:** high implementation cost, a non-standardised data collection system, data cleaning, worker reluctance and a shortage of AI-skilled staff.
  - The authors call for a larger survey to validate these focus-group findings.
- A widely repeated "68% of fabrication facilities use AI" statistic comes from a small business-advice site with no methodology. I excluded it as unreliable. Source: [osforyour.business](https://www.osforyour.business/metal-fabrication/ai-adoption-in-metal-fabrication-key-statistics-and-trends-for-2025).

### Inferences
- **Product boundary.** Under AISC 303-22 as summarised above, the defensible boundary is that AI prepares and a responsible human verifies and signs. Which human depends on the option the EOR designates for each connection:
  - complete design by the EOR;
  - selection or completion by an experienced detailer from supplied criteria;
  - delegation to a licensed engineer working for the fabricator.

  In every case the EOR still reviews or owns the result. AI connection tools therefore compete on how cheaply and transparently their output can be reviewed, not on autonomy. I did not read the standard itself to confirm the review duties under each option.
- **Productivity gains are unmeasured.** Every vendor timing excludes human verification time, and no study measures verification cost. The real productivity gain is therefore unknown.
- **The gap is largest where takeoff lives.** The gap between demo claims and independent benchmarks is largest for symbol- and quantity-heavy tasks, which is exactly where takeoff and member extraction sit.

### Gaps
- I found no steel-specific AI adoption survey from AISC, NISD, SEAA or The Fabricator for 2022-2026.
- I found no independent time-and-motion or controlled productivity study of AI takeoff, drawing generation or connection design.
- I found no AISC, NCSEA or state-board guidance on using AI in connection design or shop-drawing preparation, and no insurance or legal analysis or case law on AI-produced connection designs.
- The MSC March 2026 delegation article returned HTTP 403, and I did not read the RICS report; findings from both come from search summaries.
- The only steel-fabricator evidence I read is qualitative and comes from eight people (ISARC 2026), so no quantitative adoption rate exists in these notes.
