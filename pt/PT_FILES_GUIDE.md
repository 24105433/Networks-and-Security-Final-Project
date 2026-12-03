# Tulay PT files: Multiuser and Physical workspace

## Files (this folder)

| File | Holds | Multiuser role |
|---|---|---|
| `tulay_network.pkt` | All 3 sites + ISP, all 3-tier with wall jacks and patch panels (141 devices), works alone | None (full demo) |
| `tulay_cebu_hq_visayas.pkt` | ISP-CEBU, R-CEBU, SW-CORE, 3-tier HQ (DSW-1/2, 4 access switches, patch panels, wall jacks), SRV-1, SRV-2, AP1–AP8, 38 end devices | **Listens** |
| `tulay_clark_luzon.pkt` | R-CLARK, 3-tier: CLK-DSW-1/2, CLK-SW-AGENTS/STAFF, 2 patch panels, 8 wall mounts, 15 PCs | Connects to HQ |
| `tulay_davao_mindanao.pkt` | R-DAVAO, 3-tier: DVO-DSW-1/2, DVO-SW-AGENTS/STAFF, 2 patch panels, 8 wall mounts, 15 PCs | Connects to HQ |

Logins: console `cisco`, then `enable` / `cisco`. SSH: `admin` / `cisco`.

## 3-tier HQ (Nov 25, 2026): done in `tulay_network.pkt` and `tulay_cebu_hq_visayas.pkt`

`tulay_network.pkt` was re-cabled live (data: `plans/src/pt_hq3tier.py` → `pt/hq3tier.json`): ASW-1/2 removed, DSW-1/2 + 4 access switches + 4 patch panels (PP-P, PP-1, PP-T, PP-2) + 15 wall mounts (WJ-PRD1…, WJ-QA, WJ-CNF, WJ-TRN1…, WJ-IT, WJ-OPS, WJ-HR, WJ-CLN, WJ-HUD, WJ-RCP) added; every HQ PC goes PC → wall jack → patch panel → access switch. Tested after the rebuild: all 68 hosts addressed, Davao and Internet pings, SRV-2 allowed for QA-PC and blocked for agents, nslookup, SSH from IT-PC. Before-copy: `backup/tulay_network_before_3tier.pkt`. `tulay_plan.json` has the same tree for a fresh build:

| Tier | Device | Where | Uplink |
|---|---|---|---|
| Core | R-CEBU, SW-CORE (servers, AP1–AP8 via PP-M), PP-M | MDF racks R1, R2 | ISP |
| Distribution | DSW-1 (operations LAN) | IDF-1, 12U cabinet, QA room | R-CEBU Gi0/1 → DSW-1 Gi0/1 |
| Distribution | DSW-2 (training & offices LAN) | IDF-2, 12U cabinet, IT office | R-CEBU Gi0/2 → DSW-2 Gi0/1 |
| Access | SW-PRD (13 production drops) | CAB-P, 9U, production floor | DSW-1 Gi0/2 → Gi0/1, cross |
| Access | SW-QC (QA 2, conference 3) | IDF-1 | DSW-1 Fa0/24 → Gi0/1, cross |
| Access | SW-TRN (11 training drops) | CAB-T, 9U, training room | DSW-2 Gi0/2 → Gi0/1, cross |
| Access | SW-OFC (IT, ops, HR, clinic, huddle, reception) | IDF-2 | DSW-2 Fa0/24 → Gi0/1, cross |

No PC plugs into a DSW. PC ports: `plans/drop_schedule.csv` (same as `backgrounds/floor_hq.png`). Addresses, ACLs and DHCP don't change: the router ports are the same.

### Wall jack → patch panel → switch (measured in PT 9.0.1, Nov 25, 2026)

| PT device (End Devices / Connections area) | Real ports | Use |
|---|---|---|
| `Copper Wall Mount` | Jack1–4 (front), PunchDown1–4 (back) | The outlet: up to 4 drops per faceplate |
| `Copper Patch Panel` | Jack1–24 (front), PunchDown1–24 (back) | One per cabinet: 24 links (SW-PRD's 13 fit) |

Cable each drop with **copper straight-through**, keeping the same number end to end:
`PC Fa0 → Wall Jack1` · `Wall PunchDown1 → Patch panel PunchDown1` (the horizontal run) · `Patch panel Jack1 → switch Fa0/x` (the patch cord).
Tested: a PC behind a wall mount and patch panel got its DHCP lease and pinged Davao 4/4; simulation shows Jack1 → PunchDown1 → PunchDown1 → Jack1 → switch. (The MCP catalog lists these ports as FastEthernet0…: wrong, use the Jack/PunchDown names.)

APs (added Nov 25, 2026, both HQ files): `APn Port 0 → CB-1/CB-2 Jack` (ceiling surface-mount box: AP1–4 on CB-1, AP5–8 on CB-2) · `CB PunchDown → PP-M PunchDownn` · `PP-M Jackn → SW-CORE Gi1/0/n`. 24 straight links; WIFI-LT1 pinged SRV-1, Clark and Davao after the change. Servers stay on SW-CORE inside the MDF rack (patch cords only).

## 3-tier branches (Nov 26, 2026): done in `tulay_network.pkt`, `tulay_clark_luzon.pkt`, `tulay_davao_mindanao.pkt`

Data: `plans/src/pt_branch3tier.py` → `pt/branch3tier.json` (also feeds `tulay_plan.json` and `backgrounds/floor_clark.png`, `floor_davao.png`). Same for Clark (`CLK-`) and Davao (`DVO-`); addresses, pools, routing and ACLs unchanged. Before-copies: `backup/*_before_branch3tier.pkt`.

| Tier | Device | Where | Uplink |
|---|---|---|---|
| Core | R-CLARK / R-DAVAO | MDF rack R1 | ISP (Se0/0/0) |
| Distribution | DSW-1 (AGENTS LAN) | IDF-1, QA room | R Gi0/0 → DSW-1 Gi0/1, straight |
| Distribution | DSW-2 (STAFF LAN) | IDF-2, IT office | R Gi0/1 → DSW-2 Gi0/1, straight |
| Access | SW-AGENTS + PP-A, 10 agents (WJ-PRD1–3) | CAB-P, production | DSW-1 Gi0/2 → Gi0/1, cross |
| Access | SW-STAFF + PP-S, 5 staff (WJ-LEAD, WJ-PRD-TL, WJ-QA, WJ-HR, WJ-IT) | IDF-2, below DSW-2 | DSW-2 Gi0/2 → Gi0/1, cross |

Ports kept: agents Fa0/1–10; staff LEAD, TL, QA, HR, IT on Fa0/1–5; PP port = switch port. No PC on a DSW.
Retested in `tulay_network.pkt` after re-cabling and after reopening: 68/68 IPv4, 67 IPv6 (63 DHCPv6 + 4 static; SRV-2 is IPv4-only), no duplicates; T-01 to T-17 and T-21 to T-25 rerun and pass (failover T-18 to T-20 not rerun; routing config unchanged). Building files: LAN tests pass (gateway, staff ↔ staff IPv4 and IPv6, agent → staff blocked).

**PT trap (measured 3 times):** deleting a router port's link removes `ipv6 nd managed-config-flag` from that interface. PCs then fall back to SLAAC. After any re-cabling, re-enter it on R-CLARK and R-DAVAO Gi0/0 and Gi0/1, then `ipv6config /renew` on the PCs. Don't use `clear ipv6 dhcp binding`: in a building file it left the pools giving no addresses until the file was reopened.

Also applied to all 4 files (Nov 25, 2026): `line vty 5 15` = `vty 0 4` (`login local`, `transport input ssh`, same access-class) on every router; `passive-interface Gi0/0, Gi0/1` under `router rip` on R-CLARK and under `router eigrp 100` + `ipv6 router eigrp 100` on R-DAVAO. Before-copies: `backup/*_before_audit.pkt`.

## A. Join the 3 files (Multiuser)

Same laptop: open each file in its own PT window, **HQ first** (it gets port 38000; later windows take 38001, 38002).

1. **HQ:** Extensions > Multiuser > Listen. Port `38000`, password `cisco`, New Remote Networks = **Always Accept**, then Listen.
2. **Clark:** Device-Type box > **Multiuser Connection** > **Remote Network** cloud. Place it, rename it `CLARK` (click its name label), then click the cloud:
   - Connection Type **Outgoing**
   - Peer Address `127.0.0.1` (2 laptops: the HQ laptop's IP)
   - Port `38000`, Peer Network Name blank, Password `cisco`
   - **Connect**. HQ now shows a cloud named `CLARK`.
3. **HQ:** cable **Serial DCE**, click ISP-CEBU > **Se0/0/1**, click cloud `CLARK` > **Create New Link**.
4. **Clark:** cable **Serial DTE**, click R-CLARK > **Se0/0/0**, click cloud `CLARK` > pick **ISP-CEBU Serial0/0/1**.
   Rule: HQ's end is DCE, so the cloud end on Clark's side must be DCE too, which makes R-CLARK the DTE.
5. **Davao:** repeat 2–4 with cloud `DAVAO`, R-DAVAO **Se0/0/0** and ISP-CEBU **Se0/1/0**.
6. Check:

| On | Do | Expect |
|---|---|---|
| ISP-CEBU | `show ip route` | `R` .128/28, .144/28 · `D` .160/28, .176/28 |
| R-CLARK | `show ip route` | `R` 192.168.50.0/25, .160/28, .176/28 |
| CLK-AGENT-PC1 | `ping 192.168.50.2` | Replies (SRV-1) |
| DVO-AGENT-PC1 | Web Browser `http://www.tulay.ph` | Tulay page |

Notes:
- Simulation mode is off while connected.
- 2 laptops: same PT version (9.0.1); allow Packet Tracer through Windows Firewall (TCP 38000).
- Link down: check the clock icon is at the ISP end.
- Options > Preferences > Interface > **Enable Cable Length Effects**: turn it off only while dragging devices (Part B), then back **on**. The longest HQ drop is 41.2 m (`plans/drop_schedule.csv`), under the 100 m Ethernet limit, so placed links stay up.

## Before testing (any file)

Right after opening, some PCs may show `0.0.0.0` (they asked for DHCP while the routers were still booting). Click **Fast Forward Time** 2–3 times; if a PC is still empty, Desktop > IP Configuration > **Static**, then **DHCP**.

`tulay_network.pkt` (141 devices) is slower: measured Nov 26, it took about 5 rounds of Fast Forward + `ipconfig /renew` / `ipv6config /renew` before all 68 hosts had addresses. Then check for duplicates: if two PCs share an address, `ipconfig /release` then `/renew` on one. If a branch PC keeps getting `DHCP request failed` while the pool has free addresses, recreate that router's pool with the same lines (`no ip dhcp pool X`, then re-enter `network`, `default-router`, `dns-server`).

## Background images (`backgrounds/`)

| File | Use in PT (Physical > Set Background) | Size (px) |
|---|---|---|
| `intercity_3_sites.png` | Intercity: Philippines, 3 sites, WAN links | 2226 × 1382 |
| `city_cebu.png`, `city_clark.png`, `city_davao.png` | Each city | 1685 × 1043 |
| `floor_hq.png`, `floor_clark.png`, `floor_davao.png` | Each building: every PT device at its drop, IDF/cabinet positions, drop/port table (branches: jack → patch → switch) | 3444 × 2157 |

Made by `plans/src/pt_backgrounds.py`. Branches use the HQ floor plate (standard Tulay site). Coastline: Natural Earth 1:50m (public domain).

## ACLs (`Tulay_ACL.txt`, made by `plans/src/acl_gen.py`)

Already applied in all 4 .pkt files.

| # | Objective | ACL | Where (all inbound) |
|---|---|---|---|
| 1 | Only IT PCs may SSH any router | 10 standard, `access-class` | VTY, all 4 routers |
| 2 | Among wired routed subnets, only QA-PC, REC-PC, IT-PC may reach SRV-2 (recordings) | 101, 102, 103 extended | R-CEBU Gi0/1, Gi0/2, Se0/0/0 |
| 3 | Branch agents cannot reach branch STAFF LAN | 101 extended | R-CLARK, R-DAVAO Gi0/0 |
| 4 | Agent/ops LANs: no FTP to SRV-1; web, DNS OK | 101 extended | R-CEBU Gi0/1, branch Gi0/0 |

Fixed IPs: QA-PC .66, REC-PC .67, IT-PC .98, CLK-IT-PC .158, DVO-IT-PC .190.

| Test | Expect |
|---|---|
| IT-PC: `ssh -l admin 192.168.50.97` | Password, then `R-CEBU>` |
| HR-PC: `ssh -l admin 192.168.50.97` | `% Connection refused by remote host` |
| QA-PC: `ping 192.168.50.3` | Replies |
| AGENT-PC1: `ping 192.168.50.3` | Router answers `Destination host unreachable` |
| CLK-AGENT-PC1: ping a CLK staff PC | `Destination host unreachable` |
| AGENT-PC1: `ftp 192.168.50.2` | Never connects |
| HR-PC: `ftp 192.168.50.2` | `Username:` (cisco / cisco) |
| AGENT-PC1: browser `http://www.tulay.ph` | Tulay page |

## Email + intranet page (added Dec 3, 2026)

SRV-1 EMAIL: domain `tulay.ph`, SMTP + POP3 on; DNS `mail.tulay.ph` → `192.168.50.2`. Password `cisco` for every account; incoming and outgoing server `mail.tulay.ph`.
- `tulay_network.pkt`: **all 65 computers** have a saved Email account (every PC and laptop except CONF-TV / HUDDLE-TV). Username = device name without `-PC`, lower case, branch prefix + dot: `AGENT-PC2` → `agent2`, `TRAINEE-PC3` → `trainee3`, `TL-PC1` → `tl1`, `OPS-MGR-PC` → `opsmgr`, `IT-BENCH` → `itbench`, `WIFI-LT1` → `wifilt1`, `CLK-AGENT-PC4` → `clk.agent4`, `CLK-LEAD-PC` → `clk.lead`, `DVO-HR-PC` → `dvo.hr`.
- `tulay_cebu_hq_visayas.pkt`: SRV-1 holds 8 accounts (`it`, `hr`, `qa`, `agent1`, `clk.agent1`, `clk.it`, `dvo.agent1`, `dvo.it`); clients saved on IT-PC, HR-PC, QA-PC, AGENT-PC1.
- Branch files (`tulay_clark_luzon.pkt`, `tulay_davao_mindanao.pkt`): unchanged, no email clients (test email in the master file).
- PT trap: setting the Email account through the Script Engine only pre-fills the Configure Mail form; it must still be **Saved** in the GUI (done for all 65 in the master file). No ACL change: SMTP/POP3 pass under `permit ip any any`; mail is internal only because there is no outside mail server.

Intranet page: `www/index.html` is the copy of SRV-1's `index.html` (HQ file and master).

| Test | Expect |
|---|---|
| AGENT-PC1 Email → `hr@tulay.ph`, then HR-PC Receive | Mail in HR inbox |
| CLK-AGENT-PC1 Email → `dvo.agent1@tulay.ph`, then DVO-AGENT-PC1 Receive | Mail in Davao inbox (inter-site) |
| DVO-AGENT-PC1 browser `http://www.tulay.ph` | Styled Tulay intranet page |

After opening a file, PCs may show `0.0.0.0`: Fast Forward twice, then `ipconfig /renew` before testing.
Backups before this change: `backup/*_before_email.pkt`.

PT 9 traps (measured):
- An `out` ACL is skipped when the same router already permitted the packet `in`, so every rule is inbound.
- `ip access-group` sometimes does not take: in Simulation mode the event shows no ACL check. Fix: on that interface `no ip access-group N in`, then `ip access-group N in`.
- After changing a PC to a fixed IP, power it off and on, or it keeps sending from its old DHCP address.
- "Destination host unreachable" from the router = blocked by the ACL (PT's ping counts it as a reply).

## IPv6 + stateful DHCPv6 (`Tulay_IPv6.txt`, `Tulay_IPv6_ACL.txt`, made by `plans/src/ipv6_plan.py`)

**Applied in all 4 .pkt files (Nov 25, 2026); end-to-end tested in `tulay_network.pkt`, LAN-level tested in each building file.** To redo from scratch, paste in this order:

1. IPv4 works (tests above pass).
2. `Tulay_IPv6.txt`: one block per router (R-CEBU, R-CLARK, R-DAVAO, ISP-CEBU). If PT rejects `ipv6 nd prefix default no-autoconfig`, skip that line only.
3. Hosts: PCs/laptops IPv6 **Automatic** + IPv6 gateway `FE80::1` (PT takes none from the RA), then `ipv6config /renew` in the Command Prompt (PT sends no DHCPv6 request without it). SRV-1 and the 3 IT PCs **Static** (addresses in the file header). SRV-1 DNS: add an IPv6 record for `www.tulay.ph` → `2001:DB8:ACAD:10::2` (it answers both addresses).
4. Check, then `Tulay_IPv6_ACL.txt`.

The IPv6 blocks include floating statics (branch `::/0`, ISP routes to branch /64s). If PT's IPv6 redistribution fails, these take over by themselves, so no separate rescue block is needed.

| On | Do | Expect |
|---|---|---|
| R-CEBU | `show ipv6 dhcp binding` | One binding per HQ host |
| ISP-CEBU | `show ipv6 route` | `R` :20, :21 · `D` :30, :31 · `S` :10::/62 |
| AGENT-PC1 | `ipconfig /all` | Address in `2001:DB8:ACAD:11::/64`, DNS `:10::2` |
| CLK-AGENT-PC1 | `ping 2001:DB8:ACAD:10::2` | Replies |
| CLK-AGENT-PC1 | ping a CLK staff PC's IPv6 (after ACLs) | Blocked (AGENTS6) |

Measured: 63 hosts got DHCPv6 addresses; IPv6 pings Clark→HQ, Davao→Clark, HQ→Internet 4/4; AGENTS6 blocks agent→staff; OPS6 blocks FTP.
PT traps: `ipv6 nd prefix default no-autoconfig` is not in PT (M flag alone works); PT applies IPv4 `access-class 10` to IPv6 SSH too, so IPv6 SSH is closed for everyone and IT manages over IPv4.

## Floating static routes (`Tulay_Floating_Static.txt`, made by `plans/src/floating_gen.py`)

**Applied in all 4 .pkt files.** New builds from `tulay_plan.json` already include them.

| Router | Route | Takes over when |
|---|---|---|
| ISP-CEBU | `0.0.0.0/0 → Loopback0` + RIP `default-information originate` | (sends the default to both branches) |
| R-CLARK | `0.0.0.0/0 via .197` **AD 130** | RIP (120) fails |
| R-DAVAO | `0.0.0.0/0 via .201` **AD 180** | EIGRP external (170) fails |
| ISP-CEBU | Clark /28s via .198 AD 130; Davao /28s via .202 AD 180 | Return path when the branch protocol fails |

The test steps are in the file header (measured Nov 25, 2026). To show the Clark failover, run `clear ip route *`, or PT keeps the RIP routes until the 240 s flush timer.

## B. Physical workspace (each file)

Keys: **Shift+P** Physical, **Shift+L** Logical, **Shift+N** Navigation, **Alt+←** back one level, **Shift+B** new building, **Shift+J** new closet.
No undo in Physical: **save often**.

Default: Intercity > Home City > Corporate Office > Main Wiring Closet. Routers and switches start on racks in the closet; PCs, servers and APs do not (find them in Navigation). Rename = click the name label, type.

| File | Home City → | Corporate Office → | Main Wiring Closet → |
|---|---|---|---|
| HQ | `Cebu City` | `Tulay HQ - Cebu IT Park` | `MDF` |
| Clark | `Clark Freeport` | `Tulay Clark` | `MDF` |
| Davao | `Davao City` | `Tulay Davao` | `MDF` |

1. Shift+P. Rename city, building and closet (table). Then inside the building make the other closets (Shift+J) and drag their devices out of the MDF:

   | Closet | HQ | Clark / Davao (`CLK-` / `DVO-`) |
   |---|---|---|
   | `MDF` | R-CEBU, SW-CORE, PP-M; SRV-1, SRV-2 | R-CLARK / R-DAVAO |
   | `IDF-1` (QA room) | DSW-1, SW-QC, PP-1 | DSW-1 |
   | `IDF-2` (IT office) | DSW-2, SW-OFC, PP-2 | DSW-2, SW-STAFF, PP-S |
   | `CAB-P` (production) | SW-PRD, PP-P | SW-AGENTS, PP-A |
   | `CAB-T` (training) | SW-TRN, PP-T | n/a |

   Wall mounts (`WJ-*`, HQ `CB-1`, `CB-2`) go on the building next to the PCs they serve, at the drops shown on `floor_*.png`.
2. **HQ only:** in Cebu City, new building `ISP Exchange`, inside it new closet `ISP POP`. Navigation: drag **ISP-CEBU** into `ISP POP`.
3. **HQ only:** Navigation: drag **SRV-1, SRV-2** into `MDF` (rack R2, plan C-2).
4. Navigation: drag every PC, laptop, copier and AP onto the **building**. They land top-left; drag each to its room.
   - **HQ:** building > Set Background > floor plan PNG (draw.io page **C-1**: File > Export as > PNG), then place by drop number (D01–D44, `plans/drop_schedule.csv`).
   - **Clark, Davao:** building > Set Background > `backgrounds/floor_clark.png` / `floor_davao.png`; place by drop number D01–D15 (the table on the image gives each PC's wall jack, patch-panel port and switch port).
5. Wi-Fi: keep **WIFI-LT1** near **AP1** (Production) and **WIFI-LT2** near **AP7** (Reception). Out of range = no link.
6. Back to Intercity and check every city and building. Save.
7. Options > Preferences > Interface: tick **Enable Cable Length Effects** again, Fast Forward Time, and check every link is green. A red link = that cable is drawn longer than 100 m: move the device nearer its jack. `length_m` in `plans/drop_schedule.csv` is the planned route length; report a measured length only from what PT or a site survey actually shows. Save.
