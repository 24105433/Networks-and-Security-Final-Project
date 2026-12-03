# Tulay Contact Solutions — Oral Defense Study Guide & Master Cheat Sheet
**Course:** CPE 3105 – Computer Networks and Security (USC Dept. of Computer Engineering)  
**Instructor:** Dr. Godwin S. Monserate | **Defense Window:** December 1–4, 2026  
**Group 1 Roster:** Marianito Roble · Marchen Viterbo · Andre Merkel Sepe · Armanpreet Talwar · Francis RJ Velasco  

> **Individual Recitation Rule:** Every member is graded individually (0–100, passing = 60) and may be asked to defend **any** part of the project—networking, cabling, electrical gauges, lighting lux, or budget. Memorize the architecture flow and know where every number comes from.

---

## 1. The 2-Minute Big Picture (Elevator Pitch)

* **Who is the client?** **Tulay Contact Solutions, Inc.** (*"tulay"* = bridge), a 24/7 inbound voice BPO connecting overseas clients with Filipino customer-support agents. Every VoIP call, CRM ticket, and QA call recording crosses the LAN/WAN, so structured cabling, clean backup power, ergonomic lighting, and strict network segmentation must be engineered together.
* **Why 3 buildings + 1 Cebu ISP?** Operations span all three major Philippine island groups on standardized **40 × 26 m (`1,040 sqm`) single-floor plates**:
  1. **Building 1 — Clark Branch (Luzon, Clark Freeport Zone):** `15` users (`10` agents + `5` staff: site lead, TL, QA/trainer, HR, IT). Runs **RIPv2 + RIPng**.
  2. **Building 2 — Cebu HQ (Visayas, Cebu IT Park):** `20` active users (`10` agents + `10` staff) + pre-cabled/pre-powered **`10`-seat future pod**, hosting shared enterprise servers (**`SRV-1`**: DNS `www.tulay.ph` + `mail.tulay.ph`, HTTP intranet, HQ DHCPv4, internal email SMTP/POP3 `@tulay.ph`; **`SRV-2`**: call-recording archive) and `8` ceiling PoE APs. Uses **Static Default Routing**. Detailed 5-plan engineering & budget (`₱10,428,789`) are built for this site.
  3. **Building 3 — Davao Branch (Mindanao, Davao City):** `15` users (`10` agents + `5` staff). Runs **EIGRP AS 100 (IPv4 + IPv6)**.
  4. **Central Convergence — `ISP-CEBU` (Cebu Exchange):** Simulates the leased-line carrier (`Serial` DCE `64 kbps` clock rate to all three site routers) and simulated Internet (`Loopback0`: `203.0.113.1/24`, `2001:DB8:FFFF::1/64`), performing **mutual route redistribution** across Static, RIPv2/RIPng, and EIGRP/EIGRPv6.
* **How Physical + Logical Fit Together:**
  * **Physical (`Layers 0–1`):** Every site implements a **true 3-tier physical hierarchy** (`MDF -> IDF-1 / IDF-2 -> CAB-P / CAB-T`) with Copper Wall Mounts, 24-port Copper Patch Panels, and 90-degree orthogonal overhead corridor cable trays (`Enable Cable Length Effects` ON; max planned drop `41.2 m`, max PT routed run `25.0 m` < `90 m` TIA limit).
  * **Logical (`Layers 2–4`):** Because VLANs were not yet covered in class, **each router GigabitEthernet port feeds one dedicated Distribution switch (`DSW`)**, which aggregates room-level Access switches (`SW-*`). Zero end-user PCs plug into a Distribution switch. All `68` end-user hosts + `2` servers run dual-stack **IPv4 VLSM (`192.168.50.0/24`)** + **IPv6 (`2001:DB8:ACAD::/48`)** with **Stateful DHCPv6 (`M=1`)**, automatic **floating static failover**, **SSH-only VTY management**, and **inbound IPv4/IPv6 ACLs**.
* **Deliverables Package:** `4` Packet Tracer 9.0.1 files (`tulay_network.pkt` master 3-site file + `tulay_clark_luzon.pkt`, `tulay_cebu_hq_visayas.pkt`, `tulay_davao_mindanao.pkt` individual Multiuser-capable building files), `60`-page report (`Group1_Proposed_Structured_Cabling_Plan.pdf`), and `5` 1/8-illustration-board tracing-paper overlays.

---

## 2. Physical Engineering & EMI/RFI Separation (Layers 0–1)

### 2.1 Full 3-Tier Physical Layout & Exact Hardware Counts

**Golden Rule:** External WAN links terminate **strictly inside the `MDF` (Core)**. **Zero PCs** connect to `DSW-1` or `DSW-2` (Distribution). Every PC connects through a Wall Mount and Patch Panel into an **Access Switch**.

| Closet / Enclosure | Floor Location (`x, y` m) | Cebu HQ (`tulay_cebu_hq_visayas.pkt`) | Clark (`CLK-`) & Davao (`DVO-`) Branches (each) |
| :--- | :--- | :--- | :--- |
| **`MDF`** *(Core, 2× 42U Racks at HQ; 1× 42U at Branches)* | MDF / Server Room `(20.7, 12.9)` | **R1:** `ISP-CEBU` (in single/master), `R-CEBU` (`2911`), `SW-CORE` (`3650-24PS` PoE), `PP-M` (24p)<br>**R2:** `SRV-1`, `SRV-2`, `PP2` (BOQ), `3 kVA` Online UPS | **R1:** `R-CLARK` or `R-DAVAO` (`2911` + `HWIC-2T`) |
| **`IDF-1`** *(12U Wall Cabinet)* | QA Room `(29.6, 5.6)` | `DSW-1` (Dist, Operations `.64/27`), `SW-QC` (Access, 5 drops), `PP-1` (24p), `1 kVA` UPS | `CLK-DSW-1` / `DVO-DSW-1` (Dist, Agents LAN `.128/28` or `.160/28`) |
| **`IDF-2`** *(12U Wall Cabinet)* | IT Office `(24.6, 12.7)` | `DSW-2` (Dist, Trn/Offices `.96/27`), `SW-OFC` (Access, 7 drops), `PP-2` (24p), `1 kVA` UPS | `DSW-2` (Dist, Staff LAN) + `SW-STAFF` (Access, 5 drops) + `PP-S` (24p) |
| **`CAB-P`** *(9U Wall Cabinet)* | Production South Wall `(11.6, 7.55)` | `SW-PRD` (Access, 13 drops), `PP-P` (24p), `1 kVA` UPS | `SW-AGENTS` (Access, 10 agent drops) + `PP-A` (24p) |
| **`CAB-T`** *(9U Wall Cabinet)* | Training East Wall `(25.7, 6.6)` | `SW-TRN` (Access, 11 drops), `PP-T` (24p), `1 kVA` UPS | *N/A (Training Room unused at 15-user branches)* |

**System-Wide Packet Tracer Hardware Totals (`tulay_network.pkt` = `141` network/patch devices):**
* **Routers (`4`):** `ISP-CEBU`, `R-CEBU`, `R-CLARK`, `R-DAVAO` (`Cisco 2911` in PT; priced as **Cisco ISR 4331** in HQ BOQ).
* **Core PoE Switch (`1`):** `SW-CORE` (`Cisco Catalyst 3650-24PS`, powers `AP1–AP8` over PoE on `Gi1/0/1–8` and connects `SRV-1` on `Gi1/0/9`, `SRV-2` on `Gi1/0/10`, `R-CEBU Gi0/0` on `Gi1/0/24`).
* **Distribution Switches (`6`):** `DSW-1`, `DSW-2`, `CLK-DSW-1`, `CLK-DSW-2`, `DVO-DSW-1`, `DVO-DSW-2` (`Catalyst 2960-24TT`).
* **Access Switches (`8`):** `SW-PRD`, `SW-QC`, `SW-TRN`, `SW-OFC`, `CLK-SW-AGENTS`, `CLK-SW-STAFF`, `DVO-SW-AGENTS`, `DVO-SW-STAFF` (`Catalyst 2960-24TT`). *(Switch-to-switch links use **Copper Cross-Over** cables: `DSW Gi0/2` or `Fa0/24 -> Access Gi0/1`.)*
* **Patch Panels (`9` in PT; `6` at HQ in BOQ incl. server `PP2`):** `PP-M`, `PP-1`, `PP-2`, `PP-P`, `PP-T`, `CLK-PP-A`, `CLK-PP-S`, `DVO-PP-A`, `DVO-PP-S` (`Copper Patch Panel`, `Jack1–24` front / `PunchDown1–24` rear).
* **Wall Mounts & Ceiling Boxes (`33`):** `15` HQ `WJ-*` + `2` HQ ceiling boxes (`CB-1`, `CB-2`) + `8` `CLK-WJ-*` + `8` `DVO-WJ-*` (`Copper Wall Mount`, `Jack1–4` front / `PunchDown1–4` rear).
* **Wireless APs (`8`):** `AP1–AP8` at HQ (`AccessPoint-PT`; priced as **Cisco Catalyst 9105AXI** PoE).
* **Servers (`2`) & End-User Devices (`68`):** `SRV-1`, `SRV-2` + `38` HQ end devices (`36` wired + `2` Wi-Fi laptops) + `15` Clark PCs + `15` Davao PCs = **`70` IP endpoints**.

### 2.2 Mandatory Structured Cabling Chain & TIA-568 90 m / 100 m Rule

Every horizontal copper run uses **Cat6 U/UTP CMR (T568B)** with 1-to-1 port numbering (`Outlet D01 -> Wall Jack -> PP-P-01 -> SW-PRD Fa0/1`):

1. **Wired End-Device Path:**
   `PC Fa0` $\xrightarrow{\text{3 m user patch cord}}$ `WJ-* JackN` $\equiv$ `WJ-* PunchDownN` $\xrightarrow{\text{Cat6 horizontal permanent link}}$ `PP-* PunchDownN` $\equiv$ `PP-* JackN` $\xrightarrow{\text{1 m rack patch cord}}$ `Access Switch Fa0/N` $\xrightarrow{\text{Cross-Over backbone}}$ `DSW` $\xrightarrow{\text{Straight}}$ `Router` $\xrightarrow{\text{Serial WAN}}$ `ISP-CEBU`.
2. **Why Ceiling PoE APs (`AP1–AP8`) Also Terminate Through Surface-Mount Boxes & `PP-M`:**
   * Per **ANSI/TIA-568.1-E** and **TIA-569-E**, solid-conductor horizontal Cat6 riser cable (`CMR`) pulled in overhead trays **must never be crimped directly with modular RJ45 plugs** into a ceiling AP (field-crimped solid wire fatigues, fails PoE thermal cycling, and cannot pass permanent-link certification).
   * Instead, solid horizontal Cat6 terminates on a punch-down keystone inside a **ceiling surface-mount biscuit box (`CB-1` on North Tray for `AP1–AP4`; `CB-2` on South Tray for `AP5–AP8`)** at one end and **`PP-M` (`PunchDown1–8`)** in the MDF at the other, with `1 m` stranded factory patch cords connecting `AP Port 0 -> CB Jack` and `PP-M Jack1–8 -> SW-CORE Gi1/0/1–8 (PoE)`.
   * *(Exception: `SRV-1` and `SRV-2` sit inside MDF Rack R2 right beside R1, so they stay entirely inside the equipment room via short rack patch cords—no horizontal building cable or wall jack needed.)*
3. **TIA-568 Length Limits & Repeater Check:**
   * **ANSI/TIA-568.1-E Limit:** **`90 m` maximum horizontal permanent link** (`PunchDown` to `PunchDown`), **`100 m` maximum total channel** (adding `3 m` work-area cord + `1 m` equipment cord + up to `6 m` patch/cross-connect allowance).
   * **Our Actual Lengths:**
     * **Longest planned HQ horizontal drop (`plans/drop_schedule.csv`):** **`41.2 m`** (`D42`, `AP6` in Pantry $\rightarrow$ `PP-M-06`, including vertical drop, `1.5 m` cabinet slack, `3.0 m` service loop, and `+10%` routing factor). Longest desk drop: **`35.1 m`** (`D33`, `HR-PC`).
     * **Longest HQ backbone uplink (`plans/backbone_schedule.csv`, 2× Cat6 runs each = 1 active + 1 spare):** **`35.3 m`** (`CAB-P -> IDF-1`), `29.6 m` (`IDF-1 -> MDF`), `23.1 m` (`IDF-2 -> MDF`), `16.7 m` (`CAB-T -> IDF-2`). Total HQ Cat6 = **`1,141 m`** (`4` boxes × `305 m` = `1,220 m`).
     * **Longest Packet Tracer real-scale routed copper link (`74 px/m`, `Enable Cable Length Effects` ON):** **`25.0 m`** (`WJ-PRD-TL -> PP-S` on Clark/Davao) and **`24.1 m`** (`DSW-1 -> SW-PRD` on Cebu HQ).
     * **Repeater Needed?** **Zero repeaters required**—every single link is under half the `90 m` permanent-link / `100 m` channel limit, and **100% of linked ports stay UP** (`494/494` in `tulay_network.pkt`).

### 2.3 EMI/RFI Separation Rules (Power `E-1` vs. Data `C-1`)

Unshielded twisted-pair (`Cat6 U/UTP`) is susceptible to `60 Hz` electromagnetic interference (EMI) from `230 V` AC power lines and inverter compressor transients if bundled together. Our design enforces **Philippine Electrical Code (PEC 2017)** and **ANSI/TIA-569-E** separation:
1. **Separate Overhead Pathways (`≥ 300 mm` Parallel Clearance):** All `230 V` THHN branch/feeder conductors run inside **20–50 mm PVC/IMC conduits** routed at least **`300 mm` (`12 in`) away** from the **`100 × 50 mm` galvanized wire-basket data cable trays** running along the North Corridor (`y = 9.6 m`, `+2.90 m` AFF) and South Corridor (`y = 16.4 m`, `+2.90 m` AFF).
2. **Strict `90°` Perpendicular Crossings Only:** Wherever power conduits must cross a data cable tray, they cross **strictly at `90°` right angles** so magnetic flux lines cancel rather than inductively coupling along parallel runs.
3. **Compartmentalized Floor Boxes & Dedicated Grounding:** Shared workstation floor boxes (`26` inserts) use **metal-divided compartments** separating `230 V` duplex receptacles from `Cat6` RJ45 inserts. Telecom racks/cabinets bond to a dedicated **TMGB (`MDF`)** and **TGBs (`IDF-1`, `IDF-2`)** via **`14 mm²` green THHN** bonding conductors (`TIA-607-D`).

### 2.4 Cebu HQ's 5 Engineering Plans & Tracing-Paper Stacking Order

All 5 detailed engineering plans cover **Building 2 (Cebu HQ, `40 × 26 m = 1,040 sqm`)** on `1/8` illustration-board tracing paper with a light-gray base shell so walls/doors align across every overlay.

**Bottom-to-Top Stapling Order (Memorize: `Floor -> Electrical -> Lighting -> Cabling -> Furniture`):**

| Layer (Bottom $\rightarrow$ Top) | Sheet(s) | Key Technical Specs to Cite in Defense |
| :--- | :--- | :--- |
| **1. Floor Plan (Bottom)** | `A-1` (Bare Shell)<br>`A-2` (Modified Fit-Out) | `40 × 26 m = 1,040 sqm` (`120 sqm` base-building core: 2 fire stairs, elevator, CRs, janitor, electrical room; `920 sqm` fit-out with `214 m` new partitions). Two `2.0 m` fire-compliant corridors (`y = 8–10 m` & `16–18 m`); central `MDF` (`19–23 m, 10–16 m`) keeps all drops short. |
| **2. Electrical Plan** | `E-1` (Power Layout)<br>`E-2` (Load Schedule & SLD) | **`230 V`, 3-phase delta, `60 Hz`**, `4` panels (`MDP`, `LP`, `PP`, `ACP`), **`48` bolt-on 2P branch circuits** (`10× 15AT`, `32× 20AT`, `6× 30AT`), balanced across phases `AB/BC/CA`:<br>• **`LP` (Lighting Panel):** `L1–L9` + `1` spare; `7,141 VA` (`100%` demand $\times 125\%$ continuous = `22.4 A` design) $\rightarrow$ **`3P 30AT`**, feeder `3-5.5 + 1-5.5G mm²` THHN in `20 mm` IMC; branch wire **`2.0 mm²` THHN** on `15AT`.<br>• **`PP` (Power Panel):** `R1–R16` + `2` future-pod spares (`180 VA` general duplex, `300 VA` workstation, GFCI in pantry, dedicated `R7` copier `1,500 VA`, `R10` MDF 3kVA UPS `3,000 VA`, `R12` fridge, `R13` microwave); `25,180 VA` connected $\rightarrow$ PEC demand (`100%` first `10 kVA` + `50%` remainder) = `17,590 VA` (`55.2 A` at `125%`) $\rightarrow$ **`3P 60AT`**, feeder `3-14 + 1-5.5G mm²` in `32 mm` IMC; branch wire **`3.5 mm²` THHN** on `20AT`.<br>• **`ACP` (Aircon Panel):** `A1–A19` + `1` spare (`19` inverter AC units); `38,200 VA` connected + `25%` of largest unit (`3,600 VA` 3TR cassette) = `39,100 VA` demand (`98.1 A` design—*not multiplied by `125%` a second time*) $\rightarrow$ **`3P 100AT`**, feeder `3-30 + 1-8.0G mm²` in `40 mm` IMC; branch wire **`5.5 mm²` (`30AT`)** for 3TR cassettes, **`3.5 mm²` (`20AT`)** for $\le 2.0\text{ TR}$ units.<br>• **`MDP` (Main Distribution Panel):** `70,521 VA` connected, `63,831 VA` demand, `175.7 A` design current $\rightarrow$ **`3P 200AT`** main breaker, service feeder **`3-80 + 1-14G mm²` THHN** in `50 mm` IMC. |
| **3. Lighting Plan** | `L-1` (Lighting & Lux Schedule) | Sized via **Lumen Method** ($E = \frac{N \times \Phi \times \text{UF} \times \text{MF}}{A}$ with $\Phi = 4,200\text{ lm}$, $40\text{ W}$ `600×600 mm` `4000 K` recessed LED panels, `105 lm/W`, $\text{UF} = 0.6$, $\text{MF} = 0.8$):<br>• **`168` LED panels** (`6.72 kW`, `6.5 W/m²`) across `24` lit spaces (`995 sqm`; remaining `45 sqm` is landlord stairs/elevator). **All `24/24` rooms meet EN 12464-1 lux targets** (`500 lx` offices/production/training/QA/MDF, `300 lx` conference/pantry/reception, `200 lx` CRs/lounge/lockers, `100 lx` corridors/nap rooms; lowest room achieves `101%` of target).<br>• Practical switching at `1.2 m` AFF latch-side of doors: `16` single-gang (`S`), `6` two-gang (`S2` dual-zone in large rooms), `2` dimmers (`SD` in M/F sleeping quarters), `1` corridor time switch at `LP`, plus `10` twin-head emergency lights + `6` LED exit signs on unswitched circuit `LP-L9`. |
| **4. Structured Cabling Plan** | `C-1` (Cabling Layout)<br>`C-2` (Racks, Topology & Drop Schedule) | `44` Cat6 drops (`D01–D44`: `10` wall outlets, `26` floor-box inserts, `8` ceiling AP boxes), `79 m` of `100×50 mm` wire-basket tray, `295 m` of `20 mm` PVC drop conduit, `2× 42U` MDF racks (`R1` core, `R2` servers), `2× 12U` IDFs (`IDF-1`, `IDF-2`), `2× 9U` room cabinets (`CAB-P`, `CAB-T`), `8` Cat6 backbone runs (`4` pairs × `2`), `TIA-606-C` port matching, `TIA-607-D` grounding. |
| **5. Furniture & Fixtures (Top)** | `A-3` (Furniture & AC Layout) | `178` commercial BPO items (`F1–F34`: `10` acoustic agent pods + `10`-seat future pod footprint, `30` ergonomic chairs, training/conference/cafeteria sets, `6` nap beds, `8` 3-door lockers, clinic bed, `3` 55" TVs, copier, `4` ABC + `1` $\text{CO}_2$ fire extinguisher in MDF) + `19` inverter AC units (`5× 3.0 TR` & `2× 2.0 TR` ceiling cassettes + `12` wall splits, sized at ~`1 TR per 25 sqm`). |

---

## 3. IPv4 VLSM & IPv6 Addressing Scheme

### 3.1 Allocation Strategy (Summarizable Site Blocks)

* **IPv4 Base Block (`192.168.50.0/24`):** Allocated largest-first within contiguous site boundaries so **each site summarizes into a single route** at `ISP-CEBU`:
  * **Cebu HQ Summary:** `192.168.50.0/25` (`.0–.127`: `/26` Servers & Wi-Fi + `/27` Operations + `/27` Training & Offices)
  * **Clark Summary:** `192.168.50.128/27` (`.128–.159`: two `/28` LANs)
  * **Davao Summary:** `192.168.50.160/27` (`.160–.191`: two `/28` LANs)
  * **Point-to-Point Serial WANs:** `192.168.50.192/28` carved into three `/30` links (`.192/30`, `.196/30`, `.200/30`).
  * **Unallocated / Growth Reserve (`52` addresses free):** `192.168.50.204/30` (spare WAN), `192.168.50.208/28`, and **`192.168.50.224/27`** (reserved for branch seat expansion beyond `.128/28` & `.160/28`).
* **IPv6 Base Block (`2001:DB8:ACAD::/48`):** Every LAN and WAN gets a standard `/64` with hex Subnet IDs grouped for clean route summarization:
  * **Cebu HQ (`:10::/62` summary):** `:10::/64`, `:11::/64`, `:12::/64`
  * **Clark (`:20::/63` summary):** `:20::/64`, `:21::/64`
  * **Davao (`:30::/63` summary):** `:30::/64`, `:31::/64`
  * **WAN Serial Links:** `:1::/64` (HQ), `:2::/64` (Clark), `:3::/64` (Davao) — ISP = `::1` (`FE80::1`), Site = `::2` (`FE80::2`).
  * **Simulated Internet (`ISP-CEBU Loopback0`):** `203.0.113.1/24` (TEST-NET-3) and `2001:DB8:FFFF::1/64`.

### 3.2 Master Dual-Stack Subnet Table

| Site / Link | Subnet / LAN Name | Req. Hosts | IPv4 Network / Prefix (Mask) | IPv4 Usable Range & Broadcast | IPv4 Gateway (Router Port) | IPv6 Prefix (`/64`) & Pool | IPv6 Gateway (GUA / LLA) |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| **Cebu HQ** | **Servers & Wi-Fi** (`SW-CORE`) | 30 | `192.168.50.0/26`<br>`(255.255.255.192)` | `.1 – .62`<br>BC: `.63` *(62 usable)* | `192.168.50.1`<br>(`R-CEBU Gi0/0`) | `2001:DB8:ACAD:10::/64`<br>Pool: `HQ-SRV6` | `:10::1` / `FE80::1` |
| **Cebu HQ** | **Operations LAN** (`DSW-1`: PRD, QA, CNF + 10 future) | 28 | `192.168.50.64/27`<br>`(255.255.255.224)` | `.65 – .94`<br>BC: `.95` *(30 usable)* | `192.168.50.65`<br>(`R-CEBU Gi0/1`) | `2001:DB8:ACAD:11::/64`<br>Pool: `HQ-OPS6` | `:11::1` / `FE80::1` |
| **Cebu HQ** | **Training & Offices** (`DSW-2`: TRN, IT, OPS, HR, CLN, HUD, RCP) | 18 | `192.168.50.96/27`<br>`(255.255.255.224)` | `.97 – .126`<br>BC: `.127` *(30 usable)* | `192.168.50.97`<br>(`R-CEBU Gi0/2`) | `2001:DB8:ACAD:12::/64`<br>Pool: `HQ-TRN6` | `:12::1` / `FE80::1` |
| **Clark** | **Agents LAN** (`CLK-DSW-1 -> CLK-SW-AGENTS`) | 10 | `192.168.50.128/28`<br>`(255.255.255.240)` | `.129 – .142`<br>BC: `.143` *(14 usable)* | `192.168.50.129`<br>(`R-CLARK Gi0/0`) | `2001:DB8:ACAD:20::/64`<br>Pool: `CLARK-AGENTS6` | `:20::1` / `FE80::1` |
| **Clark** | **Staff LAN** (`CLK-DSW-2 -> CLK-SW-STAFF`) | 5 | `192.168.50.144/28`<br>`(255.255.255.240)` | `.145 – .158`<br>BC: `.159` *(14 usable)* | `192.168.50.145`<br>(`R-CLARK Gi0/1`) | `2001:DB8:ACAD:21::/64`<br>Pool: `CLARK-STAFF6` | `:21::1` / `FE80::1` |
| **Davao** | **Agents LAN** (`DVO-DSW-1 -> DVO-SW-AGENTS`) | 10 | `192.168.50.160/28`<br>`(255.255.255.240)` | `.161 – .174`<br>BC: `.175` *(14 usable)* | `192.168.50.161`<br>(`R-DAVAO Gi0/0`) | `2001:DB8:ACAD:30::/64`<br>Pool: `DAVAO-AGENTS6` | `:30::1` / `FE80::1` |
| **Davao** | **Staff LAN** (`DVO-DSW-2 -> DVO-SW-STAFF`) | 5 | `192.168.50.176/28`<br>`(255.255.255.240)` | `.177 – .190`<br>BC: `.191` *(14 usable)* | `192.168.50.177`<br>(`R-DAVAO Gi0/1`) | `2001:DB8:ACAD:31::/64`<br>Pool: `DAVAO-STAFF6` | `:31::1` / `FE80::1` |
| **WAN 1** | `ISP-CEBU Se0/0/0` (DCE) $\leftrightarrow$ `R-CEBU Se0/0/0` | 2 | `192.168.50.192/30`<br>`(255.255.255.252)` | `.193` (ISP) – `.194` (HQ)<br>BC: `.195` | Point-to-Point | `2001:DB8:ACAD:1::/64` | ISP `:1::1` (`FE80::1`)<br>HQ `:1::2` (`FE80::2`) |
| **WAN 2** | `ISP-CEBU Se0/0/1` (DCE) $\leftrightarrow$ `R-CLARK Se0/0/0` | 2 | `192.168.50.196/30`<br>`(255.255.255.252)` | `.197` (ISP) – `.198` (CLK)<br>BC: `.199` | Point-to-Point | `2001:DB8:ACAD:2::/64` | ISP `:2::1` (`FE80::1`)<br>CLK `:2::2` (`FE80::2`) |
| **WAN 3** | `ISP-CEBU Se0/1/0` (DCE) $\leftrightarrow$ `R-DAVAO Se0/0/0` | 2 | `192.168.50.200/30`<br>`(255.255.255.252)` | `.201` (ISP) – `.202` (DVO)<br>BC: `.203` | Point-to-Point | `2001:DB8:ACAD:3::/64` | ISP `:3::1` (`FE80::1`)<br>DVO `:3::2` (`FE80::2`) |
| **Internet** | `ISP-CEBU Loopback0` *(Simulated Internet)* | 1 | `203.0.113.0/24`<br>`(255.255.255.0)` | `203.0.113.1` | Loopback | `2001:DB8:FFFF::/64` | `2001:DB8:FFFF::1` |

### 3.3 Dynamic Addressing (DHCPv4, Stateful DHCPv6 vs. SLAAC) & Static Host Exceptions

1. **DHCPv4 Architecture:**
   * **Cebu HQ (Centralized Server DHCP + Relay):** `SRV-1` (`192.168.50.2`) hosts three DHCPv4 scopes: `.11–.62` (Servers/Wi-Fi), `.70–.93` (Operations), and `.102–.125` (Training/Offices). Because DHCPv4 `DHCPDISCOVER` broadcasts cannot cross Layer 3 routers, **`R-CEBU` configures `ip helper-address 192.168.50.2` on `Gi0/1` and `Gi0/2`** to unicast-relay requests to `SRV-1`.
   * **Clark & Davao (Local Router IOS DHCP Pools):** `R-CLARK` (`CLARK-AGENTS`, `CLARK-STAFF`) and `R-DAVAO` (`DAVAO-AGENTS`, `DAVAO-STAFF`) serve local DHCPv4 so branch PCs still boot and lease local IPs even if the Cebu WAN link goes down. All pools hand out central DNS `192.168.50.2` (`SRV-1`).
2. **Stateful DHCPv6 (`M = 1`) vs. SLAAC:**
   * By default in IPv6, Router Advertisements (RAs) let hosts self-generate addresses via **SLAAC** (`A = 1`, `M = 0`), which neither tracks per-host leases in a router binding table nor supplies DNS without stateless DHCPv6.
   * For enterprise BPO auditability, every router LAN interface (`Gi0/0`, `Gi0/1`, `Gi0/2` on `R-CEBU`; `Gi0/0`, `Gi0/1` on `R-CLARK` and `R-DAVAO`) sets **`ipv6 nd managed-config-flag` (`M = 1`)** and binds a local **`ipv6 dhcp server <POOL>`** (`HQ-SRV6`, `HQ-OPS6`, `HQ-TRN6`, `CLARK-AGENTS6`, `CLARK-STAFF6`, `DAVAO-AGENTS6`, `DAVAO-STAFF6`), assigning both a tracked `/64` IA-NA lease and DNS server `2001:DB8:ACAD:10::2` (`tulay.ph`). Every LAN router interface uses `FE80::1` as its link-local gateway.
3. **Why Static IPs Exist & Why `SRV-2` is IPv4-Only:**
   * **Fixed IPv4 & IPv6 Hosts (for deterministic DNS/ACL rules):**
     * `SRV-1` (DNS/HTTP/DHCP): `192.168.50.2/26` & `2001:DB8:ACAD:10::2/64`
     * `COPIER` (Shared network printer): `192.168.50.94/27`
     * `QA-PC` & `REC-PC` (Authorized `SRV-2` reviewers): `192.168.50.66/27` & `192.168.50.67/27`
     * `IT-PC`, `CLK-IT-PC`, `DVO-IT-PC` (Authorized SSH admins, excluded from DHCP pools): `192.168.50.98` (`:12::98`), `192.168.50.158` (`:21::158`), `192.168.50.190` (`:31::190`).
   * **Why `SRV-2` (`192.168.50.3/26`) is IPv4-Only:** `SRV-2` stores sensitive customer call recordings restricted to `QA-PC`, `REC-PC`, and `IT-PC` via IPv4 ACLs `101–103`. Because `QA-PC` and `REC-PC` receive dynamic IPv6 addresses via DHCPv6, leaving `SRV-2` **strictly IPv4-only** eliminates any IPv6 dual-stack bypass surface without requiring static IPv6 management on QA stations (`69/70` IPv6 endpoints; `70/70` IPv4 endpoints).

---

## 4. Routing Protocols, Failover & Redistribution (Why & How)

### 4.1 Protocol Selection & Class Constraints

* **Strictly Excluded:** **OSPF** (not yet covered in class—explicit live-lecture rule) and **RIPv1** (classful, sends no subnet masks, breaks VLSM `/26`, `/27`, `/28`, `/30`).
* **Why Each Site Uses Its Assigned Method:**
  * **Cebu HQ (`R-CEBU`) — Static Default Route (`AD = 1`):** Stub hub with a single WAN exit (`Se0/0/0` to `ISP-CEBU`). Running a dynamic protocol toward HQ wastes CPU/bandwidth; `ISP-CEBU` reaches all three HQ LANs via **one Standard Static summary route** (`192.168.50.0/25` and `2001:DB8:ACAD:10::/62`).
  * **Clark Branch (`R-CLARK`) — RIPv2 (`AD = 120`) + RIPng:** Lightweight classless distance-vector protocol (`version 2`, `no auto-summary`) suited for a small 2-LAN branch.
  * **Davao Branch (`R-DAVAO`) — EIGRP AS 100 (`Internal AD = 90`, `External AD = 170`) + EIGRPv6:** Cisco's advanced distance-vector protocol using **DUAL** (Diffusing Update Algorithm) and composite bandwidth/delay metrics for sub-second convergence.
  * **`passive-interface` on All Branch LANs (`Gi0/0`, `Gi0/1`):** Stops RIP/EIGRP hello & routing advertisements from flooding end-user switches (`SW-AGENTS`, `SW-STAFF`), saving bandwidth and preventing rogue PCs from spoofing routing updates, while still advertising those connected subnets over `Se0/0/0`.

### 4.2 All Three Static Route Types + Administrative Distance (AD) Tuning

| Static Route Type | Exact Router & Command (IPv4 & IPv6) | AD | Purpose & Failover Mechanics |
| :--- | :--- | :---: | :--- |
| **1. Standard Static** | **`ISP-CEBU`:**<br>`ip route 192.168.50.0 255.255.255.128 192.168.50.194`<br>`ipv6 route 2001:DB8:ACAD:10::/62 2001:DB8:ACAD:1::2` | `1` | Summarizes all 3 Cebu HQ LANs (`.0/26`, `.64/27`, `.96/27` $\rightarrow$ `.0/25`; `:10`–`:12` $\rightarrow$ `:10::/62`) in a single forwarding entry. |
| **2. Default Static** | **`R-CEBU`:** `ip route 0.0.0.0 0.0.0.0 192.168.50.193` & `ipv6 route ::/0 2001:DB8:ACAD:1::1`<br>**`ISP-CEBU`:** `ip route 0.0.0.0 0.0.0.0 Loopback0` & `ipv6 route ::/0 Loopback0` | `1` | Sends all HQ non-local traffic to `ISP-CEBU`, and originates the Internet default route at `ISP-CEBU` for redistribution into RIP & EIGRP. |
| **3. Floating Static** *(Outbound + Return!)* | **`R-CLARK`:** `ip route 0.0.0.0 0.0.0.0 192.168.50.197 130` (`::/0 ... 130`)<br>**`R-DAVAO`:** `ip route 0.0.0.0 0.0.0.0 192.168.50.201 180` (`::/0 ... 180`)<br>**`ISP-CEBU` (Return):**<br>`ip route 192.168.50.128 255.255.255.240 192.168.50.198 130` (and `.144/28 ... 130`)<br>`ip route 192.168.50.160 255.255.255.240 192.168.50.202 180` (and `.176/28 ... 180`)<br>*(plus matching IPv6 `:20,:21` AD `130` and `:30,:31` AD `180`)* | **`130`** *(> RIP `120`)*<br><br>**`180`** *(> EIGRP Ext `170`)* | Stays **hidden** from `show ip route` during normal operation because `130 > 120` (RIP) and `180 > 170` (EIGRP external `D*EX`). If RIP or EIGRP fails, the dynamic route vanishes and **both** the branch outbound default AND `ISP-CEBU`'s return `/28` routes automatically install, preserving two-way ping! |

> **Why `AD 180` on Davao instead of `AD 95`?** `R-DAVAO` learns `0.0.0.0/0` from `ISP-CEBU` via *redistribution* into EIGRP, so it arrives as an **EIGRP External (`D*EX`) route with `AD = 170`** (not internal `90`). If we set the floating static to `AD 95`, it would beat `170` and override EIGRP permanently! Setting **`AD = 180` (`> 170`)** ensures `D*EX [170]` wins normally and `S* [180/0]` takes over only on protocol failure.

### 4.3 Exact IOS Routing & Mutual Redistribution Commands

```ios
! ===== R-CLARK (RIPv2 + RIPng + Floating Default AD 130) =====
router rip
 version 2
 no auto-summary
 network 192.168.50.0
 passive-interface GigabitEthernet0/0
 passive-interface GigabitEthernet0/1
ip route 0.0.0.0 0.0.0.0 192.168.50.197 130

ipv6 unicast-routing
ipv6 router rip RIPNG
! (enabled per-interface on Se0/0/0, Gi0/0, Gi0/1 via: ipv6 rip RIPNG enable)
ipv6 route ::/0 2001:DB8:ACAD:2::1 130

! ===== R-DAVAO (EIGRP AS 100 + EIGRPv6 + Floating Default AD 180) =====
router eigrp 100
 no auto-summary
 network 192.168.50.160 0.0.0.15
 network 192.168.50.176 0.0.0.15
 network 192.168.50.200 0.0.0.3
 passive-interface GigabitEthernet0/0
 passive-interface GigabitEthernet0/1
ip route 0.0.0.0 0.0.0.0 192.168.50.201 180

ipv6 unicast-routing
ipv6 router eigrp 100
 eigrp router-id 4.4.4.4
 no shutdown
 passive-interface GigabitEthernet0/0
 passive-interface GigabitEthernet0/1
! (enabled per-interface on Se0/0/0, Gi0/0, Gi0/1 via: ipv6 eigrp 100)
ipv6 route ::/0 2001:DB8:ACAD:3::1 180

! ===== ISP-CEBU (Central Mutual Redistribution Point) =====
router rip
 version 2
 no auto-summary
 network 192.168.50.0
 passive-interface Serial0/0/0
 passive-interface Serial0/1/0
 default-information originate
 redistribute static metric 2
 redistribute eigrp 100 metric 2
 redistribute connected metric 2

router eigrp 100
 no auto-summary
 network 192.168.50.200 0.0.0.3
 redistribute static metric 10000 100 255 1 1500
 redistribute rip metric 10000 100 255 1 1500
 redistribute connected metric 10000 100 255 1 1500

! IPv6 Mutual Redistribution on ISP-CEBU (router-id 1.1.1.1):
ipv6 router rip RIPNG
 redistribute static metric 2
 redistribute eigrp 100 metric 2
 redistribute connected metric 2
ipv6 router eigrp 100
 eigrp router-id 1.1.1.1
 no shutdown
 redistribute static metric 10000 100 255 1 1500
 redistribute rip RIPNG metric 10000 100 255 1 1500
 redistribute connected metric 10000 100 255 1 1500
```
* **Why Seed Metrics Are Mandatory:** RIP measures hops (`metric 2`), whereas EIGRP uses a 5-tuple composite vector (`Bandwidth=10000 kbps, Delay=100 tens-of-µs, Reliability=255, Load=1, MTU=1500`). Without explicit seed metrics, IOS drops redistributed routes with an infinite metric.

---

## 5. How Devices Were Configured & Network Security

### 5.1 Step-by-Step Build & Hardening Workflow

1. **Base Device Hardening (All 4 Routers):** Set `hostname`, `enable secret cisco` (MD5 type-5 hash), `service password-encryption` (type-7 obfuscation on console/VTY passwords—redacted in report outputs), `line console 0` (`password cisco`, `login`), legal warning `banner motd`, `ip domain-name tulay.ph`, local account `username admin password cisco`, **`crypto key generate rsa general-keys modulus 2048`**, and **SSH-only VTY `0 15`** (`login local`, `transport input ssh` — Telnet completely disabled).
2. **Interfaces & DCE Clocking:** Configure IPv4/IPv6 addresses + `no shutdown`; set `clock rate 64000` on `ISP-CEBU` (`Se0/0/0`, `Se0/0/1`, `Se0/1/0` = DCE ends).
3. **DHCPv4 & Stateful DHCPv6:** Configure `SRV-1` pools + `ip helper-address 192.168.50.2` on `R-CEBU Gi0/1–0/2`, branch router DHCPv4 pools (excluding gateways and static IT PCs `.158`/`.190`), and router DHCPv6 pools + `ipv6 nd managed-config-flag` (`M=1`).
4. **Routing & Failover:** Apply Static, RIPv2/RIPng, EIGRP/EIGRPv6, `passive-interface`, mutual redistribution on `ISP-CEBU`, and floating statics (`AD 130` / `AD 180`). Verify full 3-site IPv4/IPv6 reachability **before** applying ACLs.
5. **Inbound Security ACLs:** Assign static IPs to ACL-referenced hosts (`QA-PC .66`, `REC-PC .67`, `IT-PC .98`, `CLK-IT-PC .158`, `DVO-IT-PC .190`), power-cycle those PCs to flush old DHCP ARP states, and apply VTY + interface ACLs **strictly inbound (`in`)**.

### 5.2 Complete IPv4 & IPv6 ACL Enforcement Matrix

> **Why Every Interface ACL is Applied `in` (Inbound):** (1) Best practice places extended ACLs inbound on the source gateway interface so unauthorized traffic is dropped immediately before wasting router/WAN bandwidth; (2) **Packet Tracer 9.0.1 Engine Quirk:** PT skips evaluating an `out` ACL on a router if the same router already evaluated an `in` ACL on that packet! Putting all rules `in` guarantees 100% enforcement.

| ACL Name / # | Type | Router & Interface (`Direction`) | What It Blocks (`deny`) | What It Permits (`permit`) | Security Objective |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`ACL 10`** | IPv4 Standard | **All 4 Routers**<br>`line vty 0 15` (`access-class 10 in`) | Implicit `deny any`: blocks SSH login from all agents, HR, QA, trainees, ops, and outsiders | Only the 3 IT admin workstations: `.98` (`IT-PC`), `.158` (`CLK-IT-PC`), `.190` (`DVO-IT-PC`) | **Obj 1:** Restrict router CLI management to IT only |
| **`SSH-IT6`** | IPv6 Named | **All 4 Routers**<br>`line vty 0 15` (`ipv6 access-class SSH-IT6 in`) | Implicit `deny ipv6 any any` on VTY | `:12::98`, `:21::158`, `:31::190` *(Note: PT also applies IPv4 `access-class 10` to IPv6 VTY, so IT manages over IPv4 SSH)* | **Obj 1 (IPv6):** Prevent IPv6 VTY bypass |
| **`ACL 101`** *(HQ)* | IPv4 Extended | **`R-CEBU` `Gi0/1`** (`in` — Operations LAN `.64/27`) | • Other `.64/27` hosts (`AGENT-PC1–10`, `TL`, `CONF`) $\rightarrow$ `SRV-2` (`.3`)<br>• `.64/27` $\rightarrow$ `SRV-1` (`.2`) **TCP `21` (FTP)** | • `QA-PC` (`.66`) & `REC-PC` (`.67`) $\rightarrow$ `SRV-2` (`.3`)<br>• `.64/27` $\rightarrow$ `SRV-1` TCP `80` (HTTP) & UDP `53` (DNS)<br>• `permit ip any any` (inter-site/Internet) | **Obj 2 & 4:** Protect `SRV-2` call recordings; block agent FTP to `SRV-1` |
| **`ACL 102`** | IPv4 Extended | **`R-CEBU` `Gi0/2`** (`in` — Training & Offices `.96/27`) | All other `.96/27` hosts (`TRAINEE-PC1–10`, `HR`, `OPS`, `CLN`, `RCP`) $\rightarrow$ `SRV-2` (`.3`) | • `IT-PC` (`.98`) $\rightarrow$ `SRV-2` (`.3`)<br>• `permit ip any any` (including HR/staff FTP & web to `SRV-1`) | **Obj 2:** Only `IT-PC` in `.96/27` may reach `SRV-2` |
| **`ACL 103`** | IPv4 Extended | **`R-CEBU` `Se0/0/0`** (`in` — WAN from Clark/Davao) | `deny ip any host 192.168.50.3` (blocks all Clark & Davao users, including `CLK-LEAD-PC`, from `SRV-2`) | `permit ip any any` (allows branch access to `SRV-1` DNS/Web and HQ LANs) | **Obj 2:** Block remote branches from HQ call-recording server |
| **`ACL 101`** *(Branches)* | IPv4 Extended | **`R-CLARK` `Gi0/0`** (`in`)<br>**`R-DAVAO` `Gi0/0`** (`in`) | • Branch Agents (`.128/28` or `.160/28`) $\rightarrow$ Branch **Staff LAN** (`.144/28` or `.176/28`)<br>• Branch Agents $\rightarrow$ `SRV-1` (`.2`) **TCP `21` (FTP)** | • TCP `80` (Web) & UDP `53` (DNS) to `SRV-1`<br>• `permit ip any any` *(Note: Staff $\rightarrow$ Agents is initiated from `Gi0/1`, which has no deny)* | **Obj 3 & 4:** Isolate branch Staff LAN (HR/Lead) from Agents; block Agent FTP |
| **`OPS6`** | IPv6 Extended | **`R-CEBU` `Gi0/1`** (`ipv6 traffic-filter OPS6 in`) | `:11::/64` (HQ Operations) $\rightarrow$ `SRV-1` (`:10::2`) **TCP `21` (FTP)** | `permit ipv6 any any` *(Obj 2 needs no IPv6 rule because `SRV-2` has no IPv6 address)* | **Obj 4 (IPv6):** Block IPv6 FTP bypass from HQ Operations |
| **`AGENTS6`** | IPv6 Extended | **`R-CLARK` `Gi0/0`** (`in`)<br>**`R-DAVAO` `Gi0/0`** (`in`) | • `:20::/64 -> :21::/64` (Clark) / `:30::/64 -> :31::/64` (Davao) Agent-to-Staff<br>• Agents $\rightarrow$ `SRV-1` (`:10::2`) **TCP `21` (FTP)** | `permit ipv6 any any` (DNS, Web, inter-site IPv6 pings) | **Obj 3 & 4 (IPv6):** Mirror branch Staff isolation & FTP block on IPv6 |

*(Architectural Limitation Noted in §1.4 & §5.4: `WIFI-LT1` and `WIFI-LT2` associate to `AP1`/`AP7` on `SW-CORE`, sharing `192.168.50.0/26` at Layer 2 with `SRV-2`, so router ACLs on `R-CEBU` never see intra-subnet Wi-Fi-to-`SRV-2` traffic. Moving Wi-Fi to a separate VLAN/subnet is our #1 Chapter 5 recommendation once VLANs are covered.)*

---

## 6. Testing Evidence, Troubleshooting Story & Budget Summary

### 6.1 Key Verification Highlights (§4.2–§4.8 & Live Automation Audit)

* **Physical & Cable Length Verification (`Enable Cable Length Effects` ON across all 4 `.pkt` files):**
  * **100% of linked ports UP:** `98/98` (`tulay_clark_luzon.pkt`), `294/294` (`tulay_cebu_hq_visayas.pkt`), `98/98` (`tulay_davao_mindanao.pkt`), and **`494/494`** (`tulay_network.pkt`), with crash-free `MDF` Rack View across all buildings and `25.0 m` max routed copper distance.
* **DHCPv4 & Stateful DHCPv6 Audit (`tulay_network.pkt`):**
  * **`70/70` IPv4 endpoints (`68/68` end hosts + `SRV-1`/`SRV-2`)** addressed with **`0` duplicate IPs**.
  * **`69/70` IPv6 endpoints (`68/68` end hosts + `SRV-1`)** addressed via Stateful DHCPv6 (`M=1`) + static admin/server IPs (`SRV-2` intentionally IPv4-only).
* **End-to-End Test Matrix (`T-01` to `T-25` in Report Table 28 + `23/23` Live Automated Checks):**
  * **Inter-Site & Internet Pings (`T-01`–`T-06`, `T-22`–`T-23`):** HQ $\leftrightarrow$ Clark $\leftrightarrow$ Davao, Wi-Fi $\rightarrow$ Clark, Trainee $\rightarrow$ `203.0.113.1`, Clark $\rightarrow$ `2001:DB8:ACAD:10::2`, Davao $\leftrightarrow$ Clark IPv6 — all **PASS (replies)**.
  * **DNS & Intranet Web (`T-07`, `T-08`, `T-17`):** `nslookup www.tulay.ph` resolves to `SRV-1` (`192.168.50.2` / `2001:DB8:ACAD:10::2`), and `http://www.tulay.ph` loads the Tulay intranet page from `DVO-AGENT-PC1` and `AGENT-PC3`.
  * **Security Enforcement (`T-10`–`T-16`, `T-24`–`T-25`):** `IT-PC` SSH into `R-CEBU` **permitted** (`ACL 10` match counter increments); `HR-PC` & `DVO-AGENT-PC1` SSH **refused**; `QA-PC` & `IT-PC` ping `SRV-2` **permitted**; `AGENT-PC1` (`ACL 101`), `TRAINEE-PC1` (`ACL 102`), and `CLK-LEAD-PC` (`ACL 103`) to `SRV-2` **dropped** (`Destination host unreachable`, match counters verified in `show access-lists`); Agent-to-Staff IPv4/IPv6 (`ACL 101` / `AGENTS6`) and Agent FTP (`ACL 101` / `OPS6`) **blocked**.
  * **Floating Static Failover (`T-18`–`T-20`):** Removing EIGRP on `R-DAVAO` switches routing to `S* 0.0.0.0/0 [180/0]` + `ISP-CEBU` `S .160/28, .176/28 [180/0]` with `4/4` pings to `SRV-1`, and automatically hides `S*` when EIGRP is restored (`D*EX [170]`). Removing RIP on `R-CLARK` (+ `clear ip route *`) activates `S* 0.0.0.0/0 [130/0]`.
* **Added Dec 3, 2026 (after report submission; PT files only, not in the PDF):**
  * **`T-26` Email intra-HQ:** `AGENT-PC1` (`agent1@tulay.ph`) sends to `hr@tulay.ph` via `SRV-1` SMTP — **sent**.
  * **`T-27` Email inter-site:** `CLK-AGENT-PC1` → `dvo.agent1@tulay.ph`; `DVO-AGENT-PC1` receives via POP3. Simulation trace: DNS `mail.tulay.ph` → TCP → SMTP accepted at `SRV-1`; Davao POP3 exchange with `SRV-1` completed — **PASS**.
  * **User GUI test (Dec 3):** after every Email client was saved in the GUI (65 accounts, `tulay_network.pkt`), sending mail works from the PCs' Desktop > Email app.
  * **`T-28` New intranet landing page:** `DVO-AGENT-PC1` browser `http://www.tulay.ph` shows the styled Tulay page — **PASS**.
  * **Regression:** `AGENT-PC1` ping `SRV-2` still `Destination host unreachable`; `ftp 192.168.50.2` still times out — ACLs unchanged.

### 6.2 Top Troubleshooting Stories to Retell Fluently in Defense (§4.9, Table 29)

Have at least two of these ready—Dr. Monserate loves concrete diagnostic stories:

1. **Outbound ACL Ignored by Packet Tracer (`SRV-2` Leak):**
   * *Symptom:* `AGENT-PC1` could still ping `SRV-2` (`192.168.50.3`) when the `SRV-2` filter was placed **outbound (`out`)** on `R-CEBU Gi0/0`.
   * *Diagnostic:* Inspected packet flow in **Simulation Mode**—PT evaluated the inbound ACL on `Gi0/1` (`permit`) and then **completely skipped** the outbound ACL check on `Gi0/0`.
   * *Root Cause:* Packet Tracer 9.0.1 engine quirk skips `out` ACLs once an `in` ACL on the same router permits the packet.
   * *Fix & Retest:* Redesigned all policies as **inbound (`in`) extended ACLs** on every entry interface (`ACL 101` on `Gi0/1`, `ACL 102` on `Gi0/2`, `ACL 103` on `Se0/0/0`). Retested: `AGENT-PC1`, `TRAINEE-PC1`, and `CLK-LEAD-PC` all dropped with `4` ACL matches each.
2. **One-Way Floating Static Failover Failure on Davao (`T-18`):**
   * *Symptom:* During the EIGRP fault test, `R-DAVAO` installed `S* 0.0.0.0/0 [180/0]`, yet `DVO-AGENT-PC1` pings to `SRV-1` still timed out (`0/4`).
   * *Diagnostic:* Checked `ISP-CEBU# show ip route`—echo requests reached `SRV-1`, but `ISP-CEBU` had **no return route** to `192.168.50.160/28` once EIGRP went down.
   * *Root Cause:* A floating default on the branch router only fixes the *outbound* path; return traffic needs matching floating statics at the hub.
   * *Fix & Retest:* Added return floating static routes on `ISP-CEBU` (`ip route 192.168.50.128/28` & `.144/28` via `.198` `AD 130`; `.160/28` & `.176/28` via `.202` `AD 180`, plus IPv6 equivalents). Retested: `4/4` replies during EIGRP outage; routes hid automatically once EIGRP was restored.
3. **Branch PCs Falling Back to SLAAC After 3-Tier Re-Cabling:**
   * *Symptom:* After inserting `DSW-1/DSW-2` between `R-CLARK`/`R-DAVAO` and the access switches, branch PCs held SLAAC addresses instead of DHCPv6 pool leases.
   * *Diagnostic:* `show running-config | include managed` returned empty on `Gi0/0` and `Gi0/1`.
   * *Root Cause:* Deleting a router port's copper cable in Packet Tracer silently strips `ipv6 nd managed-config-flag` (`M=1`) from that interface, and PT hosts also do not auto-learn their IPv6 default gateway from RAs (`gateway ::`).
   * *Fix & Retest:* Re-applied `ipv6 nd managed-config-flag` on `R-CLARK` and `R-DAVAO` `Gi0/0–0/1`, set host IPv6 default gateway to `FE80::1`, and ran `ipv6config /renew`. All `69/70` IPv6 hosts leased/bound cleanly.
4. **Branch DHCPv4 Pool Exhaustion (`4` Agents Unleased):**
   * *Symptom:* `4` of `10` branch agents got `0.0.0.0` (`169.254.x.x`).
   * *Diagnostic:* `show ip dhcp pool` showed only `9` of `14` `/28` addresses usable because `.129–.133` (`5` IPs) had been excluded unnecessarily.
   * *Fix & Retest:* Excluded only the gateway (`.129` / `.161` on Agents; gateway + `.158`/`.190` IT PC on Staff) and recreated the pools—all `10` agents leased immediately.

### 6.3 Consolidated Cebu HQ Budget (`₱10,428,789` vs. `₱10,500,000` Client Target)

> **Budget Note for All Members:** An earlier pre-re-cabling draft note in `context.md` listed `₱10,432,531`. After finalizing exact BOQ quantities from our Python-generated drawings (`plans/tulay-hq-budget.xlsx` & Report Table 24), our **official submitted Grand Total is `₱10,428,789`** (`₱71,211` or **`0.7%` under** the `₱10,500,000` client target).

| Engineering Plan (Cebu HQ, `1,040 sqm`) | Materials (PHP) | Labor Rule / Amount (PHP) | Plan Total (PHP) | Share of Subtotal |
| :--- | ---: | ---: | ---: | :---: |
| **1. Floor Plan (Fit-Out)** *(920 sqm, 214 m partitions, doors, ceiling, vinyl/tile)* | *(unit rates incl. labor)* | Included in unit rates | **`₱2,564,500`** | `27.0%` |
| **2. Furniture & Fixtures** *(178 items `F1–F34` + 19 inverter ACs + AC install)* | `₱2,736,500` | AC install itemized (`₱15k`/`₱6k`) | **`₱2,736,500`** | `28.9%` |
| **3. Structured Cabling & Network** *(44 Cat6 drops, racks, Cisco ISR/3650/2960, 8 APs, 2 servers, 5 UPS, 38 end devices, cert labor)* | `₱2,664,705` | Cert/term itemized per drop/link | **`₱2,664,705`** | `28.1%` |
| **4. Electrical Plan** *(4 panels, 48 breakers, outlets, THHN wire, PVC/IMC conduit)* | `₱660,316` | `+35%` licensed electrician (`₱231,111`) | **`₱891,427`** | `9.4%` |
| **5. Lighting Plan** *(168 LED panels, 10 EL, 6 EXIT, switches, `2.0 mm²` THHN, PVC)* | `₱461,915` | `+35%` licensed electrician (`₱161,670`) | **`₱623,585`** | `6.6%` |
| **Subtotal (5 Plans)** | — | — | **`₱9,480,717`** | `100.0%` |
| **Contingency (`10%`)** | — | — | **`₱948,072`** | `+10.0%` |
| **GRAND TOTAL (Cebu HQ, VAT-Inclusive, Nov 2026)** | — | — | **`₱10,428,789`** | **`₱10,028 / sqm`** |

* **Explicitly Excluded (per Scope §1.4 & Table 24):** Base-building construction/shell, floor lease, monthly ISP recurring subscription fees, commercial telephony/CRM software licenses, and fit-out/equipment costs of the conceptual Clark and Davao branches (`₱347,626` per seat at HQ across `20` active + `10` future seats).

---

## 7. Rapid-Fire Defense Q&A (20 Tough Instructor Questions + Concise Answers)

### Networking, VLSM, Routing & Security (For Cabling / Electrical / Lighting Members Too!)

1. **Q: Why didn't you use OSPF for Davao or HQ? Isn't OSPF industry standard?**  
   **A:** Class constraint: during the live lecture Q&A, you specified we must stick strictly to protocols covered in class—Static, RIPv2, and EIGRP—and exclude OSPF and RIPv1. EIGRP AS 100 gives Davao fast DUAL convergence without OSPF.
2. **Q: Why RIPv2 on Clark instead of RIPv1?**  
   **A:** RIPv1 is classful and does not send subnet masks in routing updates, so it cannot distinguish our VLSM `/26`, `/27`, `/28`, and `/30` subnets inside `192.168.50.0/24`. RIPv2 with `no auto-summary` is classless and carries exact prefix lengths.
3. **Q: You have no VLANs—how did you achieve a true 3-tier hierarchy without connecting PCs to Distribution switches?**  
   **A:** Each router `GigabitEthernet` interface terminates one subnet onto a dedicated Distribution switch (`DSW-1` in `IDF-1`, `DSW-2` in `IDF-2`), which then aggregates room-level Access switches (`SW-PRD`, `SW-QC`, `SW-TRN`, `SW-OFC` at HQ; `SW-AGENTS`, `SW-STAFF` at branches). Zero PCs plug into any `DSW`.
4. **Q: Why did you choose `/26`, `/27`, `/28`, and `/30` in your VLSM plan? Show the math for Operations (`28` hosts).**  
   **A:** Usable hosts $= 2^h - 2 \ge \text{needed}$ (hosts + 1 gateway). Operations needs `18` active drops + `10` future-pod seats + `1` gateway $= 29$ addresses; $2^5 - 2 = 30 \ge 29$, giving `/27` (`255.255.255.224`, `.65–.94`). Sorting largest-first inside site boundaries lets HQ summarize as `.0/25`, Clark as `.128/27`, and Davao as `.160/27`.
5. **Q: If Clark hires 10 more agents tomorrow, its `.128/28` only has 14 usable IPs (`3` spare). Does your addressing break?**  
   **A:** No. We left **`192.168.50.224/27` (`30` usable hosts)**, `.208/28`, and `.204/30` completely unallocated at the top of `192.168.50.0/24` specifically for branch seat expansion, plus `65,526` spare `/64`s in our `2001:DB8:ACAD::/48` IPv6 block.
6. **Q: How does an HQ PC on `192.168.50.64/27` get a DHCP address from `SRV-1` at `192.168.50.2` when routers drop broadcasts?**  
   **A:** `R-CEBU` has `ip helper-address 192.168.50.2` configured on `Gi0/1` (and `Gi0/2`), which intercepts the client's Layer 2 `DHCPDISCOVER` broadcast and relays it as a unicast UDP packet to `SRV-1`.
7. **Q: What is the difference between SLAAC and Stateful DHCPv6, and how did you force Stateful DHCPv6?**  
   **A:** With SLAAC (`M=0`), hosts invent their own `/64` interface ID from Router Advertisements without router lease tracking. We enabled **`ipv6 nd managed-config-flag` (`M=1`)** and `ipv6 dhcp server <POOL>` on every router LAN interface so hosts request both their IPv6 address and DNS (`2001:DB8:ACAD:10::2`) from the router's stateful DHCPv6 pool.
8. **Q: Why is the floating static default route `AD 130` on `R-CLARK` but `AD 180` on `R-DAVAO`?**  
   **A:** `R-CLARK` learns its default via RIP (`AD 120`), so `130 > 120` floats just above RIP. `R-DAVAO` learns its default redistributed into EIGRP as an **EIGRP External (`D*EX`) route with `AD 170`** (not internal `90`), so the backup static must be **`180` (`> 170`)** to stay hidden until EIGRP fails.
9. **Q: Why did you also put floating static routes on `ISP-CEBU` pointing back to Clark and Davao?**  
   **A:** Ping requires two-way routing. If EIGRP or RIP fails on the WAN link, the branch router's floating default sends packets *out* to `ISP-CEBU`, but `ISP-CEBU` loses the dynamic branch routes and drops the *replies* unless it also has matching `AD 130` / `AD 180` floating statics back to `.128/28`, `.144/28`, `.160/28`, and `.176/28`.
10. **Q: Why are seed metrics required on `ISP-CEBU` during mutual redistribution?**  
    **A:** RIP counts hops (`0–15`) while EIGRP computes a composite formula from bandwidth and delay. They speak incompatible metric units, so IOS refuses to redistribute routes into RIP (`metric 2`) or EIGRP (`metric 10000 100 255 1 1500`) without explicit seed metrics.
11. **Q: Why are all your Extended ACLs (`101`, `102`, `103`, `OPS6`, `AGENTS6`) applied `in` instead of `out` on `Gi0/0` toward the servers?**  
    **A:** Two reasons: (1) Cisco best practice filters extended ACLs inbound closest to the source so denied packets aren't routed across the WAN/core first; (2) in Packet Tracer 9.0.1, we measured that the simulator skips an `out` ACL if the same router already permitted the packet on an `in` ACL.
12. **Q: Why doesn't `SRV-2` have an IPv6 address?**  
    **A:** `SRV-2` holds confidential call recordings restricted by source IP (`QA-PC .66`, `REC-PC .67`, `IT-PC .98`). Keeping `SRV-2` IPv4-only prevents any dual-stack host from bypassing IPv4 ACLs `101–103` over IPv6 without needing static IPv6 addresses on QA stations.
13. **Q: Can `WIFI-LT1` reach `SRV-2`? Why, and how would you fix it in production?**  
    **A:** Yes—because VLANs are excluded from scope, `AP1–AP8` and `SRV-2` share `SW-CORE` (`192.168.50.0/26`) at Layer 2, so traffic never hits `R-CEBU`'s Layer 3 ACLs. In §5.4 we recommend moving Wi-Fi onto a dedicated VLAN/subnet with 802.1Q trunking so `R-CEBU` filters it.
13b. **Q: Is email set up? Can agents email anyone? Why no ACL for email?**  
    **A:** Yes — `SRV-1` runs SMTP (`25`) and POP3 (`110`) for domain `tulay.ph` (`mail.tulay.ph` → `192.168.50.2`); **65 accounts**, one per computer in `tulay_network.pkt` (password `cisco`; naming: `AGENT-PC2` → `agent2@tulay.ph`, `TRAINEE-PC3` → `trainee3`, `OPS-MGR-PC` → `opsmgr`, `CLK-LEAD-PC` → `clk.lead`, `DVO-IT-PC` → `dvo.it`; the two TV stand-ins have none). Agents can email any **company** address, in their own site or across sites, but nobody outside: the only mail server is our internal `SRV-1`, so mail is internal by design. Our ACLs end in `permit ip any any`, so SMTP/POP3 pass without new rules. Real contact centers do restrict agent email (to stop customer/card data leaving), but they do it on the **mail server and DLP / email-gateway tools** (block external recipients, scan attachments), not with router ACLs — a router ACL cannot see who an email is addressed to.
13c. **Q: Is Telnet on? Can anyone ping the routers or servers?**  
    **A:** Telnet is **off**: every router has `transport input ssh` on `line vty 0 15`, and `ACL 10` limits SSH to the 3 IT PCs. Ping (ICMP) is not filtered on its own: it works everywhere except where a `deny ip` rule blocks all traffic (agents → `SRV-2`, branch agents → branch staff LAN), where the router answers `Destination host unreachable`.
13d. **Q: Is FTP on? On which server?**  
    **A:** `SRV-1` FTP is on (`cisco`/`cisco`); agents and HQ Operations are blocked from it (`ACL 101`, `OPS6`), staff like `HR-PC` can log in. `SRV-2` still has Packet Tracer's default services on (FTP, HTTP, TFTP), but only `QA-PC`, `REC-PC`, `IT-PC` (and the same-subnet Wi-Fi laptops — known limitation) can reach it at all. Production fix: disable every unused service on `SRV-2`.

### Structured Cabling, Electrical, Lighting & Budget (For Networking Members Too!)

14. **Q: Why did you wire `PC -> Wall Mount -> Patch Panel -> Access Switch` instead of plugging PCs straight into switches? What about the ceiling APs?**  
    **A:** Per ANSI/TIA-568, horizontal solid-core Cat6 inside walls/trays must terminate permanently on punch-down blocks (wall jacks / ceiling surface-mount boxes `CB-1`/`CB-2` and 24-port patch panels) so flexing user/AP cords never damages in-wall cable and every permanent link can be certified under the `90 m` limit.
15. **Q: Do you need any repeaters in any of the three buildings? How do you know for sure?**  
    **A:** Zero repeaters needed. TIA-568 allows `90 m` permanent link (`100 m` channel). Because our `MDF` sits mid-floor (`20.7, 12.9 m`) flanked by `IDF-1` and `IDF-2`, our longest planned drop is **`41.2 m`** (`D42 AP6`) and our longest Packet Tracer real-scale copper link is **`25.0 m`** with `Enable Cable Length Effects` ON (`494/494` ports UP).
16. **Q: How do your Electrical (`E-1`) and Cabling (`C-1`) plans prevent EMI/RFI crosstalk?**  
    **A:** `230 V` THHN power runs inside PVC/IMC conduits kept **$\ge 300\text{ mm}$ parallel distance** away from the `100×50 mm` overhead wire-basket Cat6 trays, crossing **only at `90°` right angles**, with divided metal floor boxes and `14 mm²` `TIA-607-D` telecom bonding (`TMGB`/`TGB`).
17. **Q: Explain your electrical wire gauges and circuit breakers on `E-2`—why `2.0 mm²`, `3.5 mm²`, and `5.5 mm²`?**  
    **A:** Sized per **PEC 2017** (`75 °C` THHN copper ampacity):
    * Lighting (`LP-L1..L9`): `15 AT` 2P breakers $\rightarrow$ **`2.0 mm²` THHN** (`20 A` ampacity).
    * Convenience/workstation outlets (`PP-R1..R16`) & small ACs ($\le 2.0\text{ TR}$): `20 AT` 2P breakers $\rightarrow$ **`3.5 mm²` THHN** (`25 A` ampacity).
    * `3.0 TR` cassette ACs (`3,600 VA` = `15.7 A` continuous): `30 AT` 2P breakers $\rightarrow$ **`5.5 mm²` THHN** (`35 A` ampacity).
    * Main `MDP` (`175.7 A` design load): **`3P 200 AT`** main breaker fed by **`3-80 + 1-14G mm²` THHN** in `50 mm` IMC.
18. **Q: Why did you multiply `LP` and `PP` feeders by `125%`, but NOT multiply `ACP` by `125%` again?**  
    **A:** Under PEC 2017, lighting (`LP`) and receptacles (`PP`, after the `100%` first `10 kVA` + `50%` remainder demand rule) are continuous loads requiring a `125%` feeder multiplier. `ACP` demand (`39,100 VA`) *already* includes `+25%` of the largest AC compressor (`3,600 VA`) per motor/AC rules (Art. 4.30/4.40), so multiplying by `125%` again would double-count that margin.
19. **Q: How did you calculate `168` LED panels on `L-1`, and why are there different switch types (`S`, `S2`, `SD`, timer)?**  
    **A:** Using the **Lumen Method** $E = \frac{N \times 4,200\text{ lm} \times 0.6 \times 0.8}{A}$ to hit EN 12464-1 targets (`500 lx` work areas, `300 lx` conf/pantry/lobby, `200 lx` support, `100 lx` corridors/nap). Every switch sits `1.2 m` high on the latch side of the door: `S` for small offices, `S2` two-gang dual-zone for large rooms (Production, Training, Conference, Pantry, Reception), `SD` dimmers for sleeping quarters, a 24/7 panel timer for corridors, and unswitched `LP-L9` for battery emergency/exit lights.
20. **Q: How do you justify a `₱10,428,789` budget—and what is included vs. excluded?**  
    **A:** It covers a full turnkey `1,040 sqm` 24/7 Cebu HQ fit-out (`₱2.56M`), furniture + `19` inverter ACs (`₱2.74M`), enterprise Cisco 3-tier cabling/servers/UPS/`38` endpoints (`₱2.66M`), PEC-compliant electrical (`₱0.89M` incl. `35%` labor), and lighting (`₱0.62M` incl. `35%` labor), plus `10%` contingency (`₱0.95M`)—landing **`₱71,211` (`0.7%`) under** the `₱10.5M` client target (`₱10,028/sqm` or `₱347,626/seat` across `30` seats), while explicitly excluding building shell construction, lease, monthly ISP fees, and software licenses.
