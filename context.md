# AI Context Document: Multi-Branch Network & Structured Cabling Project

## 1. Assistant Role & Core Directives

* **Role:** Act as a Computer Engineering and Network Infrastructure advisor assisting an undergraduate team at the **University of San Carlos (Department of Computer Engineering)** in designing, simulating, documenting, and costing a multi-branch structured cabling and network infrastructure proposal.
* **Tone & Writing Style:** Be concise, technical, and strictly specific. Avoid filler paragraphs or generic prose. The instructor grades heavily on specificity and favors concise, IEEE-style technical writing.
* **Strict Protocol Constraint (Live Lecture Override):** Although the written brief says *"implement your own protocol,"* the instructor explicitly clarified during the live Q&A that groups must **stick strictly to protocols taught in class** (see Section 4). Allowed routing: **RIPv2**, **EIGRP** (taught in the ACL lecture) and **static** routes (standard, default, floating). Do **not** use **OSPF** (not taught) or other non-standard setups. (Group decision, Nov 25, 2026: keep EIGRP; exclude OSPF only.)
* **Currency & Region:** Use **Philippine Pesos (PHP)** and realistic Philippine electrical, lighting, furniture, and networking market prices (with price sources and dates). The three branches span **Luzon, Visayas, and Mindanao**, converging at an **ISP located in Cebu**.
* **No Unverified Claims:** Never claim a protocol, route, or connectivity test works unless backed by actual configuration/test evidence. Clearly distinguish simulated vs. conceptual elements.

---

## 2. Project Overview, Deadlines & Deliverables

* **Document Title:** *PROPOSED STRUCTURED CABLING PLAN For [Organization Name] Across Three Buildings*
* **Grading Weight & Passing Threshold:** Counts as the semi-final grade, scored **0 to 100** with **60 as the passing score** (0–59 fails).
* **Key Dates:**
  * **Online Submission Deadline:** November 29, 2026
  * **Oral Presentation / Defense Schedule:** December 1–4, 2026
* **Canvas Submission (2 Separate Uploads):**
  1. **Project Documentation:** Drafted using the `.docx` template (`GroupName_Proposed_Structured_Cabling_Plan.docx`) and submitted as a **PDF file**.
  2. **Cisco Packet Tracer Files:** Saved as separate Packet Tracer files, **zipped**, and uploaded separately.
* **Physical Defense Materials:** Bring printed documentation (Chapters 1–5) and stapled **tracing-paper overlay plans** (approx. 1/8 illustration board size). Every group member will be questioned individually; inability to explain any section results in a zero for recitation.

---

## 3. Resolved Design Decisions & Document-vs-Lecture Alignment

All earlier design tensions between the written brief and live lecture guidance have been resolved and implemented:

1. **Minimum 1,000 sqm Floor Area per Building `[FINALIZED — IMPLEMENTED]`:**
   * All three buildings use a standardized **40 × 26 m = 1,040 sqm single-floor plate** (conceptual shell drawn by the group: `120 sqm` base-building core + `920 sqm` fit-out), satisfying the $\ge 1,000\text{ sqm}$ requirement across Luzon, Visayas, and Mindanao without copying external plans.
2. **Report Length & Core-vs-Appendix Split `[FINALIZED — IMPLEMENTED]`:**
   * In the live lecture, the instructor requested a tight main narrative rather than bloated prose, while the official template mandates **38 subsections across Chapters 1–5** plus **Appendices A–G**.
   * **Current `Group1_Proposed_Structured_Cabling_Plan.pdf` Breakdown (60 PDF pages total):**
     * **Front Matter:** **8 pages** (PDF pp. 1–8: Cover Page, TOC, List of Figures, List of Tables).
     * **Main Body (Chapters 1–5):** **30 pages** (PDF pp. 9–38 / printed pp. 8–37) — Ch. 1: 4 pp., Ch. 2: 3 pp., Ch. 3: 10 pp., Ch. 4: 11 pp. (includes 9 high-DPI Packet Tracer verification screenshots), Ch. 5: 2 pp.
     * **References:** **2 pages** (PDF pp. 39–40 / printed pp. 38–39; 25 APA 7th entries).
     * **Appendices A–G:** **20 pages** (PDF pp. 41–60 / printed pp. 40–59) — holds all full-size engineering sheets (`A-1` to `C-2`), PT floor device maps, itemized BOQs/lux tables, VLSM arithmetic worksheet, and full router/ACL CLI configs + live captures.
   * *Trimming Note:* If a shorter printout is desired for Chapters 1–5, scaling Chapter 4's 9 screenshots from full width (`6.2 in`) to side-by-side pairs (`F2`) would cut ~4–5 pages without losing any required subsection or table.
3. **Packet Tracer File Packaging `[FINALIZED — 4-FILE DELIVERABLE]`:**
   * Implemented **both** packaging modes across **4 verified `.pkt` files** in `pt/`:
     1. `tulay_network.pkt`: Master unified 3-site + `ISP-CEBU` topology (`141` network/patch devices) with all 3 cities and buildings placed inside a single renamed Physical Workspace (`Philippines -> Clark / Cebu City / Davao City`) for standalone end-to-end verification.
     2. `tulay_clark_luzon.pkt`, `tulay_cebu_hq_visayas.pkt`, `tulay_davao_mindanao.pkt`: Three separate per-building `.pkt` files with full Physical Workspaces and documented Packet Tracer **Multiuser** WAN linking (`tulay_cebu_hq_visayas.pkt` listens on TCP port `38000`; Clark and Davao connect via Remote Network clouds).
4. **Five Plans Scope (1 Building vs. 3 Buildings) `[FINALIZED — IMPLEMENTED]`:**
   * Full **5 detailed engineering plans** (`A-1/A-2` Floor, `E-1/E-2` Electrical, `L-1` Lighting, `C-1/C-2` Structured Cabling, `A-3` Furniture & Fixtures), itemized BOQs, and tracing-paper overlays are built for **Building 2 (Cebu HQ)**, while **all three buildings** have Original + Modified floor plans, full 3-tier structured cabling, and scaled Packet Tracer Physical Workspaces with `Enable Cable Length Effects` ON and live screenshots embedded in Chapter 4 & Appendix F.

---

## 4. Technical & Simulation Requirements (Cisco Packet Tracer)

### Site & Floor Plan Scope
* **3 Buildings:** Located in **Luzon**, **Visayas**, and **Mindanao** (e.g., Main Office, Branch A, Branch B), each serving realistic rooms/departments (offices, conference rooms, HR, production, marketing, labs, etc.).
* **1 ISP in Cebu:** Acts as the central convergence point connecting all three regional buildings. Does not need elaborate interior design.
* **Before & After Floor Plans:** Existing floor plans found online or conceptual designs are accepted. If using existing plans, you **must cite the original source** and include both **Original (Before Modification)** and **Modified (After Modification)** plans with labeled rooms, dimensions, scale, circulation, and total floor area.

### Required 3-Tier Hierarchical Network Architecture (Implemented Across All 3 Sites)
* **Full 3-Tier Hierarchy at Cebu HQ, Clark Branch, and Davao Branch:** Every building strictly enforces `Core (MDF) -> Distribution (IDF-1, IDF-2) -> Access (CAB-P, CAB-T / IDF cabinets)`. Because VLANs were not yet covered in class, each Distribution switch aggregates a single router LAN subnet, and **zero end-user PCs connect directly to any Distribution switch**:
  * **Core Layer (`MDF`):** Houses site routers (`R-CEBU`, `R-CLARK`, `R-DAVAO`), external WAN/ISP serial termination (`ISP-CEBU` at Cebu), and at Cebu HQ: core PoE switch `SW-CORE` (`3650-24PS`), patch panel `PP-M`, and rack servers `SRV-1` / `SRV-2` (Rack R2).
  * **Distribution Layer (`IDF-1` in QA Room, `IDF-2` in IT Office):** 12U wall cabinets housing `DSW-1` and `DSW-2` (`2960-24TT`) at each site (`CLK-DSW-1/2`, `DVO-DSW-1/2`), relaying uplinks between the Core router and room-level Access switches.
  * **Access Layer (`CAB-P`, `CAB-T`, `IDF-1`, `IDF-2`):** `2960-24TT` access switches (`SW-PRD` in `CAB-P`, `SW-QC` in `IDF-1`, `SW-TRN` in `CAB-T`, `SW-OFC` in `IDF-2` at HQ; `SW-AGENTS` + `PP-A` in `CAB-P` and `SW-STAFF` + `PP-S` in `IDF-2` at Clark and Davao) serving all end-user drops via 24-port copper patch panels.

### Mandatory Structured Cabling & Physical Workspace Rules (Implemented & Verified)
* **Implemented Physical Path (Every Wired Host & PoE AP):**
  * **PCs / Laptops / Copier / TVs:** `End Device -> Copper Wall Mount (WJ-*) -> Copper Patch Panel (PP-*) -> Access Switch -> Distribution Switch -> Core Router -> ISP-CEBU`
  * **Ceiling PoE APs (`AP1–AP8` at HQ):** `AP -> 1 m Patch Cord -> Ceiling Surface-Mount Box (CB-1 / CB-2) -> Horizontal Cat6 -> Patch Panel (PP-M in MDF) -> SW-CORE (Gi1/0/1–8 PoE) -> R-CEBU`
* **Physical Workspace Representation:** Built across all 4 `.pkt` files at exact real floor scale (`3444 × 2157 px` at `74 px/m` = `46.54 × 29.15 m`) with renamed hierarchy (`Philippines -> Cebu City / Clark / Davao City -> Building -> Separate MDF, IDF-1, IDF-2, CAB-P, CAB-T closets`).
* **Strict 90° Orthogonal Cable-Tray Routing:** Automated via `plans/src/build_pt_physical.py` along the North Corridor (`y = 9.6 m`, `880 px`) and South Corridor (`y = 16.4 m`, `1384 px`) wire-basket cable trays with `3 px` parallel staggering and zero diagonal cross-room wires (`34` bends each on Clark/Davao, `109` on Cebu HQ, `177` on `tulay_network.pkt`).
* **Cable Length & Repeater Rule:** Verified live in Packet Tracer 9.0.1 with **`Enable Cable Length Effects` ON**: longest planned HQ drop is `41.2 m` (`D42 AP6`, `plans/drop_schedule.csv`) and longest PT routed copper segment is `25.0 m`—all well under the **90 m TIA-568 permanent-link / 100 m channel** limit (`100%` of linked ports UP: `98/98` Clark, `294/294` Cebu HQ, `98/98` Davao, `494/494` `tulay_network.pkt`; zero repeaters required).
* **EMI/RFI Separation:** Electrical THHN power conduits (`E-1`/`E-2`) maintain $\ge 300\text{ mm}$ parallel separation from overhead Cat6 wire-basket trays (`C-1`) above the ceiling and cross only at $90^\circ$ right angles per PEC 2017 and ANSI/TIA-569-E.

### Allowed & Required Networking Configurations
* **Base Setup:** Initial device configuration and interface configuration.
* **IP Addressing:** **VLSM (Variable Length Subnet Mask)** addressing scheme for **IPv4** (and **IPv6** where required), with complete host calculations, network IDs, subnet masks/prefixes, usable host ranges, gateways, and IPv4 broadcast addresses.
* **Dynamic Host Addressing:** **DHCP (IPv4)**, **DHCPv6**, and **SLAAC** (avoid hardcoding static IPs on end-user hosts where dynamic assignment applies).
* **Dynamic Routing (Internal):** **RIPv2** (Clark, RIPng for IPv6) and **EIGRP AS 100** (Davao, EIGRP for IPv6); static at Cebu HQ. Strictly **no RIPv1** and **no OSPF**. Branch LAN interfaces are passive.
* **Static Routing (External/WAN):** Must incorporate all three static route types: **Standard**, **Default**, and **Floating**.
* **Route Redistribution:** Configure redistribution between dynamic (**RIPv2**, **EIGRP**) and **static** routes so internal and external networks communicate seamlessly.
* **Security:** Apply device and network security configurations covered in class.

---

## 5. Physical Plans & Tracing-Paper Overlays (1 Selected Building)

Create **five distinct plans** (with individual cost analyses) for **one chosen building**, using CAD, SketchUp, or equivalent drawing tools (never MS Word):

1. **Floor Plan:** Room layout, dimensions, area schedule, circulation, and fit-out/finishing items (excluding building construction).
2. **Electrical Plan:** Follows exact floor plan contour; shows convenience/special outlets, circuits, distribution panels, wiring routes, conductor types/gauges, amperage ratings, circuit protection, and schedule of loads (separated from data pathways).
3. **Lighting Plan:** Separate from electrical outlets; shows room-appropriate fixture types, illumination rationale, switching zones, and practical switch placement (e.g., beside entry doors).
4. **Structured Cabling Plan:** Data outlets, wall jacks, horizontal/backbone runs (overhead, floor, or wall-mounted), cable trays/conduits, patch panels, racks, switches, routers, APs, repeaters, and labeling.
5. **Furniture and Fixtures Plan:** Placement and specifications for tables, chairs, workstations, storage, air-conditioning units, and other fixtures.

**Tracing-Paper Stacking Requirement (for Defense):**
* Print/draw the plans on **tracing paper** sized approximately to a **1/8 illustration board** (slightly larger than bond paper; no giant blueprints).
* Staple in bottom-to-top alignment (Floor Plan on bottom -> Electrical -> Lighting -> Structured Cabling -> Furniture/Fixtures as applicable) so the instructor can flip through layers and verify alignment.

---

## 6. Official Documentation Formatting & Exact Outline

### Mandatory Formatting Rules
* **Paper:** A4
* **Font:** Times New Roman, 12 pt
* **Line Spacing:** 1.5 lines (tables may use single spacing)
* **Margins:** 1 inch on all sides
* **Alignment:** Justified body text; centered cover page
* **Figures & Tables:** Number and title every figure and table; explain every one in the body text.
* **Screenshots:** Readable, captioned, and discussed.
* **Citations & References:** APA 7th edition; every in-text citation must match a Reference entry and vice versa.

### Exact Report Structure & Required Tables

* **Front Matter:** Cover Page (USC Header, Title, Group/Member Names, Instructor, Dates), Table of Contents, List of Figures, List of Tables.
* **CHAPTER 1: INTRODUCTION**
  * `1.1` Background of the Project
  * `1.2` Problem Statement
  * `1.3` Project Objectives (General objective + 6 specific objectives: 3 buildings, 5 plans, justified budget, VLSM addressing, routing/protocol implementation, inter-building network testing)
  * `1.4` Scope and Limitations (explicitly exclude building construction costs; note simulation limits)
  * `1.5` Description of the Proposed Organization (Name, Type, Mission, Departments, User Groups)
  * `1.6` Project Locations (Luzon, Visayas, Mindanao — city/province, function, floor area, existing vs. conceptual)
  * `1.7` Significance of the Project
  * `1.8` Project Timeline — *Required Table Columns:* `Activity | Start date | End date | Responsible member | Output`
* **CHAPTER 2: REVIEW OF RELATED LITERATURE**
  * `2.1` Structured Cabling Standards and Best Practices
  * `2.2` Building Floor Planning and Space Utilization
  * `2.3` Electrical Wiring and Safety Considerations
  * `2.4` Lighting Design and Illumination
  * `2.5` Network Cabling, Devices, and Infrastructure
  * `2.6` IP Addressing, VLSM, Routing, and Network Protocols
  * `2.7` Network Simulation and Testing Tools
  * `2.8` Synthesis and Application to the Proposed Project
  * *Required Source Evaluation Table Columns:* `Category | Author / organization and year | Key finding or recommendation | Application to this project`
* **CHAPTER 3: METHODOLOGY AND TECHNICAL DESIGN**
  * `3.1` Project Development Methodology
  * `3.2` Group Member Assignments
  * `3.3` Three-Building Selection and Site Description — *Required Building Summary Table Columns:* `Building | Region / location | Intended use | Floor area (sqm) | Plan source / status`
  * `3.4` Original and Modified Floor Plans (Before & After with citations and explanation of changes)
  * `3.5` Proposed Organization and Room Requirements
  * `3.6` Floor Plan and Cost Analysis
  * `3.7` Electrical Plan and Cost Analysis (include schedule of loads, conductor gauges, circuit protection)
  * `3.8` Lighting Plan and Cost Analysis
  * `3.9` Structured Cabling Plan and Cost Analysis (match Packet Tracer cable lengths)
  * `3.10` Furniture and Fixtures Plan and Cost Analysis
  * *Required Cost Analysis Table Columns (after each plan 3.6–3.10):* `Item / specification | Quantity | Unit | Unit cost (PHP) | Subtotal (PHP) | Price source / date`
  * `3.11` Network Topology and Device Selection (logical topology + links to Cebu ISP)
  * `3.12` VLSM Addressing Scheme — *Required VLSM Table Columns:* `Building / VLAN | Required hosts | Network / prefix | Subnet mask | Usable host range | Gateway | Broadcast (IPv4)`
  * `3.13` Routing and Protocol Design (RIPv2, Standard/Default/Floating static, Redistribution, Security)
  * `3.14` ISP Connectivity Plan in Cebu
  * `3.15` Consolidated Project Budget (Grand Total combining all 5 plans, optional contingency, price dates, excluding building construction)
* **CHAPTER 4: IMPLEMENTATION AND VERIFICATION**
  * `4.1` Implementation Environment and Tools
  * `4.2` Physical Workspace Representation of Building 1 (screenshot + explanation)
  * `4.3` Physical Workspace Representation of Building 2 (screenshot + explanation)
  * `4.4` Physical Workspace Representation of Building 3 (screenshot + explanation)
  * `4.5` ISP Connectivity and Interbuilding Connections (Cebu ISP topology)
  * `4.6` VLSM Address Configuration (configs + screenshots)
  * `4.7` Routing and Protocol Configuration (configs + verification outputs; redact sensitive info)
  * `4.8` Connectivity Testing and Results — *Required Test Results Table Columns:* `Test ID | Source | Destination | Test / command | Expected result | Actual result | Status`
  * `4.9` Troubleshooting and Corrective Actions (must document at least one realistic issue—or a safe planned fault test—with symptoms, diagnostics, root cause, fix, and retest) — *Required Troubleshooting Log Columns:* `Issue / symptom | Diagnostic procedure | Root cause | Corrective action | Retest evidence`
  * `4.10` Implementation Summary (transparent summary of implemented vs. documented items)
* **CHAPTER 5: CONCLUSIONS AND RECOMMENDATIONS**
  * `5.1` Summary of the Proposed Project
  * `5.2` Conclusions Based on the Objectives (address each specific objective with evidence)
  * `5.3` Technical and Financial Feasibility (e.g., comparing proposed budget vs. client target budget)
  * `5.4` Recommendations for Improvement
  * `5.5` Future Expansion and Maintenance
* **REFERENCES** (APA 7th edition)
* **APPENDICES**
  * `Appendix A:` Original Floor Plans and Sources
  * `Appendix B:` Modified Floor Plans
  * `Appendix C:` Detailed Engineering Plans
  * `Appendix D:` Detailed Cost Estimates
  * `Appendix E:` VLSM Calculations and Addressing Worksheets
  * `Appendix F:` Network Configurations and Test Evidence
  * `Appendix G:` Group Task Assignments and Contribution Record

### Quality Benchmark (Class Reference Example)
* A top-rated prior project (*"Cafe Academia – Structured Cabling Plan"*) featured a detailed electrical schedule of loads, wire length/gauge calculations, circuit protection, itemized lighting (e.g., 8 industrial pendant lights at PHP 910 = PHP 7,280; lighting subtotal PHP 33,000), furniture visuals, and a ~PHP 1.5M branch budget. Match this level of realism and granularity.

---

## 7. Group Project Details (Finalized Build)

* **Course Code & Title:** CPE 3105 – Computer Networks and Security
* **Instructor's Name:** Dr. Godwin S. Monserate
* **Group Name & Members (with Assigned Plan/Role, per §3.2 & Appendix G):** Group 1
  * **Marianito Roble** – Documentation lead
  * **Marchen Viterbo** – Research, organization profile, floor plans (`A-1`, `A-2`), Chapters 1–2
  * **Andre Merkel Sepe** – Furniture and fixtures (`A-3`), electrical plan (`E-1`, `E-2`), their costs
  * **Armanpreet Talwar** – Lighting plan (`L-1`), lighting cost, consolidated budget (§3.15)
  * **Francis RJ Velasco** – Structured cabling (`C-1`, `C-2`), 3-tier HQ, Packet Tracer physical workspace
  * **All members (Group 1)** – VLSM, IPv6, routing, ACLs, Packet Tracer build and tests
* **Organization Name & Type:** Tulay Contact Solutions, Inc. – Inbound voice BPO / contact center (24/7)
* **Floor Area (Finalized):** `40 × 26 m = 1,040 sqm` single floor (`120 sqm` base-building core + `920 sqm` fit-out; `214 m` new partitions), conceptual plate drawn by the group across all 3 sites
* **3 Building Locations, Architecture & Plan Sources:**
  * **Building 1 (Luzon):** Clark Freeport Zone, Pampanga | Branch (`10` agents + `5` staff = `15` wired PCs) | `1,040 sqm` | Full 3-tier (`MDF: R-CLARK` -> `IDF-1: CLK-DSW-1`, `IDF-2: CLK-DSW-2` -> `CAB-P: CLK-SW-AGENTS + CLK-PP-A`, `IDF-2: CLK-SW-STAFF + CLK-PP-S` + `8` `CLK-WJ-*`)
  * **Building 2 (Visayas):** Cebu IT Park, Cebu City | Headquarters + ISP (`20` users + `10`-seat future pod; `38` end devices + `2` servers + `8` PoE APs) | `1,040 sqm` | Full 3-tier (`MDF: ISP-CEBU, R-CEBU, SW-CORE, PP-M, SRV-1, SRV-2` -> `IDF-1: DSW-1`, `IDF-2: DSW-2` -> `CAB-P: SW-PRD + PP-P`, `IDF-1: SW-QC + PP-1`, `CAB-T: SW-TRN + PP-T`, `IDF-2: SW-OFC + PP-2` + `15` `WJ-*` + `CB-1/CB-2`)
  * **Building 3 (Mindanao):** Davao City | Branch (`10` agents + `5` staff = `15` wired PCs) | `1,040 sqm` | Full 3-tier (`MDF: R-DAVAO` -> `IDF-1: DVO-DSW-1`, `IDF-2: DVO-DSW-2` -> `CAB-P: DVO-SW-AGENTS + DVO-PP-A`, `IDF-2: DVO-SW-STAFF + DVO-PP-S` + `8` `DVO-WJ-*`)
* **Selected Building for the 5 Detailed Plans & Tracing-Paper Stack:** Building 2 (Cebu HQ), stacked bottom-to-top: Floor (`A-2`) -> Electrical (`E-1`) -> Lighting (`L-1`) -> Structured Cabling (`C-1`) -> Furniture & Fixtures (`A-3`)
* **Rooms & Cabling Count (Cebu HQ):** `44` Cat6 drops (`36` data outlets `D01–D36` + `8` ceiling PoE AP drops `D37–D44`; `1,141 m` total Cat6 including `2 × 4` backbone runs = `4` boxes of `305 m` CMR cable; max drop `41.2 m`)
  * Drop distribution (`D01–D36`): Production `13` (`SW-PRD`), Training `11` (`SW-TRN`), QA `2` + Conference `3` (`SW-QC`), IT `2` + Ops `1` + HR `1` + Clinic `1` + Huddle `1` + Reception `1` (`SW-OFC`); PoE APs (`D37–D44`): Production `2`, Training `1`, Conference `1`, North Corridor `1`, Pantry `1`, Reception `1`, Lounge `1` (`SW-CORE Gi1/0/1–8`)
* **Consolidated Cebu HQ Budget (PHP, VAT-inclusive, Nov 2026, excluding building construction/lease/ISP fees):**
  * **Client Target Budget:** `₱10,500,000`
  * **Final Proposed Grand Total:** **`₱10,428,789`** (`₱71,211` or `0.7%` under target; `₱10,028/sqm`; `₱347,626/seat` across `30` total seats) — Subtotal `₱9,480,717` (Floor fit-out `₱2,564,500` + Furniture/AC `₱2,736,500` + Cabling/Network `₱2,664,705` + Electrical `₱891,427` + Lighting `₱623,585`) + `10%` Contingency `₱948,072` *(supersedes earlier pre-re-cabling draft figure `₱10,432,531`)*
* **Base IPv4 & IPv6 Address Blocks:** `192.168.50.0/24` (summarized per site: HQ `.0/25`, Clark `.128/27`, Davao `.160/27`, WAN `.192/28`, spare `.204/30`, `.208/28`, `.224/27`) and `2001:DB8:ACAD::/48` (HQ `:10::/62`, Clark `:20::/63`, Davao `:30::/63`, WAN `:1::`–`:3::/64`, Simulated Internet `ISP-CEBU Lo0`: `203.0.113.1/24` & `2001:DB8:FFFF::1/64`)
* **Live Verification Status (Packet Tracer 9.0.1):** `Enable Cable Length Effects` ON; `100%` of linked ports UP (`494/494` in `tulay_network.pkt`); `70/70` IPv4 endpoints (`68/68` end hosts + `SRV-1`/`SRV-2`) & `69/70` IPv6 endpoints (`68/68` end hosts + `SRV-1`; `SRV-2` IPv4-only) addressed with `0` duplicates; `23/23` live connectivity, DNS/HTTP, SSH VTY, and IPv4/IPv6 ACL tests **PASS**; all Chapter 4 & Appendix F screenshots embedded in `report/Group1_Proposed_Structured_Cabling_Plan.docx` and `.pdf`.

---

## 8. Example Prompts to Use With This Context

1. *"Using this context file and our filled-in Section 7 details, generate our complete VLSM Addressing Table (Section 3.12), Cebu ISP WAN links (Section 3.14), and Cisco IOS CLI scripts for RIPv2, Standard/Default/Floating static routes, redistribution, DHCP/DHCPv6/SLAAC, and basic security."*
2. *"Draft concise, IEEE-style prose for Chapter 1 (1.1–1.8) and Chapter 2 (2.1–2.8 + Source Evaluation Table) using APA 7th edition placeholders, keeping the word count lean so Chapters 1–5 stay within 15–20 A4 pages."*
3. *"Generate realistic Philippine-market itemized Cost Analysis tables (Sections 3.6–3.10 + Section 3.15 Consolidated Budget) including an electrical schedule of loads, wire gauges, lighting fixtures, furniture, and structured cabling matched to our room list."*
4. *"Draft Section 4.8 (Test Results Table) and Section 4.9 (Troubleshooting Log) with realistic verification commands (`ping`, `show ip route`, `show run`, Telnet, web test) and a realistic RIPv2-to-static redistribution fault scenario."*