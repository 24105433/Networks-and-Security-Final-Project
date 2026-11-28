"""Builds report/report.json (content + data) for report/report_docx.js, which writes the USC-format .docx.

Every number comes from the project scripts: budget.py (costs), vlsm.py (addresses), electrical.py
(panel loads), lighting.py (lux), cabling CSVs (drops), floorplan_gen.py (rooms).
Run (needs openpyxl, so plain py): py plans/src/report_build.py
"""
import csv
from decimal import Decimal, ROUND_HALF_UP
import ipaddress as ipa
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import budget as bd          # noqa: E402
import electrical as el      # noqa: E402
import floorplan_gen as fp   # noqa: E402
import lighting as lt        # noqa: E402
import vlsm                  # noqa: E402
import ipv6_plan as v6       # noqa: E402
import pt_backgrounds as pb  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(ROOT, "report")
SHEETS = os.path.join(ROOT, "plans", "sheets")
BG = os.path.join(ROOT, "pt", "backgrounds")
SHOTS = os.path.join(REP, "screenshots")
VERIF_JSON = os.path.join(ROOT, "pt", "verification_results.json")
VERIF = json.load(open(VERIF_JSON, encoding="utf-8")) if os.path.exists(VERIF_JSON) else None
blocks = []


def redact_cli_lines(lines):
    out = []
    for ln in lines:
        ln = re.sub(r"(password\s+7\s+)\S+", r"\1<redacted>", ln)
        ln = re.sub(r"(secret\s+\d+\s+)\S+", r"\1<redacted>", ln)
        out.append(ln)
    return out


def F_SHOT(filename, caption, width=6.2):
    p = os.path.join(SHOTS, filename)
    assert os.path.exists(p), f"Missing required screenshot: {p}"
    return F(p, caption, width=width)


def peso(v):
    """Whole pesos, rounded half up (Excel's rule), so Word and the workbook show the same totals."""
    return f"₱{Decimal(str(v)).quantize(Decimal('1'), rounding=ROUND_HALF_UP):,}"


def H1(t): blocks.append({"t": "h1", "text": t})
def H2(t): blocks.append({"t": "h2", "text": t})
def P(t): blocks.append({"t": "p", "text": t})
def B(items): blocks.append({"t": "bullets", "items": items})
def N(items): blocks.append({"t": "numbered", "items": items})
def BR(): blocks.append({"t": "pagebreak"})
def PH(t): blocks.append({"t": "placeholder", "text": t})
def CODE(lines): blocks.append({"t": "code", "lines": lines})


NUM = {"table": 0, "figure": 0}
REF = {}   # forward references filled at the end


def nt():
    """Number the next table will get (Word numbers captions in document order)."""
    return NUM["table"] + 1


def nf():
    return NUM["figure"] + 1


def T(caption, cols, rows, widths, right=(), bold_last=False, font=10):
    NUM["table"] += 1
    blocks.append({"t": "table", "caption": caption, "cols": cols, "rows": [[str(c) for c in r] for r in rows],
                   "widths": widths, "right": list(right), "bold_last": bold_last, "font": font})


def F(path, caption, width=6.2):
    NUM["figure"] += 1
    blocks.append({"t": "figure", "path": path, "caption": caption, "width": width})
    return NUM["figure"]


def F2(paths, caption, width=3.05):
    """Two images side by side, one caption."""
    NUM["figure"] += 1
    blocks.append({"t": "figpair", "paths": paths, "caption": caption, "width": width})
    return NUM["figure"]


# ============================================================ data
elec = bd.read("electrical_boq.csv"); light = bd.read("lighting_boq.csv")
cab = bd.read("cabling_boq.csv"); furn = bd.read("furniture_schedule.csv")
fit, geo = bd.fitout_rows()
LABOR = 0.35
CONT = 0.10
ac_install = [("Installation, 3.0/2.0 TR cassette (piping ≤ 5 m, drain, mounting)",
               sum(float(f["qty"]) for f in furn if f["code"] in ("AC-1", "AC-2")), "unit", 15000, bd.EST),
              ("Installation, wall split (piping ≤ 3 m, bracket)",
               sum(float(f["qty"]) for f in furn if f["code"].startswith("AC-") and f["code"] not in ("AC-1", "AC-2")),
               "unit", 6000, bd.EST)]
furn_rows = [(f"{f['code']} {f['item']}", float(f["qty"]), bd.UNITS.get(f["code"], "pc"), bd.FURN_PRICES[f["code"]],
              bd.FURN_SRC.get(f["code"], bd.EST)) for f in furn if not f["code"].startswith("AC-")]
ac_rows = [(f"{f['code']} {f['item']}", float(f["qty"]), "unit", bd.FURN_PRICES[f["code"]], bd.FURN_SRC.get(f["code"], bd.EST))
           for f in furn if f["code"].startswith("AC-")]
end_devices = bd.END_DEVICES
PLANS = {   # plan: [(section, rows)], labor?
    "Floor plan (fit-out)": ([("Partitions, doors, ceiling, flooring, signage", fit)], False),
    "Furniture and fixtures": ([("Furniture and fixtures", furn_rows), ("Air-conditioning (inverter)", ac_rows + ac_install)], False),
    "Electrical": ([("Wiring devices", bd.to_rows(elec[:7])), ("Protection and panelboards", bd.to_rows(elec[7:14])),
                    ("Conductors, conduit and feeders", bd.to_rows(elec[14:]))], True),
    "Lighting": ([("Fixtures", bd.to_rows(light[:3])), ("Switching and boxes", bd.to_rows(light[3:9])),
                  ("Conductors and conduit", bd.to_rows(light[9:]))], True),
    "Structured cabling and network": ([("Passive cabling (Cat6)", bd.to_rows(bd.grp(cab, "passive"))),
                                        ("Active network and server equipment", bd.to_rows(bd.grp(cab, "active"))),
                                        ("Installation", bd.to_rows(bd.grp(cab, "install"))), ("End devices", end_devices)], False),
}
TOT = {}
for plan, (secs, labor) in PLANS.items():
    mat = sum(q * c for _, rows in secs for (_, q, _, c, _) in rows)
    TOT[plan] = {"sections": [(s, sum(q * c for (_, q, _, c, _) in rows)) for s, rows in secs],
                 "materials": mat, "labor": mat * LABOR if labor else 0}
    TOT[plan]["total"] = TOT[plan]["materials"] + TOT[plan]["labor"]
SUB = sum(v["total"] for v in TOT.values())
GRAND = SUB * (1 + CONT)
TARGET = 10_500_000   # client target budget, Cebu HQ (group's assumed client figure; confirm before submission)
print("plan totals:", {k: round(v["total"]) for k, v in TOT.items()}, "sub", round(SUB), "grand", round(GRAND))


# price sources -> short codes (legend in Appendix D); the estimate source is S1
SRCS = sorted({src for secs, _ in PLANS.values() for _, rws in secs for *_, src in rws}, key=lambda s: (s != bd.EST, s))
SCODE = {s: f"S{i}" for i, s in enumerate(SRCS, 1)}


def sdate(s):
    return "2021 list" if "2021" in s else "Nov 2026"


def src_cell(s):
    return f"{SCODE[s]}, {sdate(s)}"


COST_COLS = ["Item / specification", "Quantity", "Unit", "Unit cost (PHP)", "Subtotal (PHP)", "Price source / date"]
COST_W = [3600, 800, 600, 1250, 1350, 1400]


def qfmt(q):
    return f"{q:,.0f}" if q == int(q) else f"{q:,.1f}"


def plan_cost(plan, title, k=6):
    """Cost analysis table after each plan: largest items, the rest as one line, labor, total."""
    secs, labor = PLANS[plan]
    items = sorted([r for _, rows in secs for r in rows], key=lambda r: -r[1] * r[3])
    top, rest = items[:k], items[k:]
    rows = [[re.sub(r"\s+", " ", i), qfmt(q), u, peso(c), peso(q * c), src_cell(s)] for i, q, u, c, s in top]
    if rest:
        rows.append([f"Other items ({len(rest)} lines, Appendix D)", "", "", "",
                     peso(sum(q * c for _, q, _, c, _ in rest)), "Appendix D"])
    if labor:
        rows.append([f"Labor ({LABOR:.0%} of materials, licensed electrician)", "", "", "", peso(TOT[plan]["labor"]),
                     "Assumed rate"])
    rows.append(["TOTAL", "", "", "", peso(TOT[plan]["total"]), ""])
    T(f"{title} cost analysis", COST_COLS, rows, COST_W, right=[1, 3, 4], bold_last=True, font=8)


VL = vlsm.allocate()
SHORT = {"SERVERS & WI-FI LAN (SW-CORE)": "HQ servers & Wi-Fi", "OPERATIONS LAN (DSW-1)": "HQ operations",
         "TRAINING & OFFICES LAN (DSW-2)": "HQ training & offices", "ISP-CEBU - R-CEBU": "WAN ISP–HQ",
         "ISP-CEBU - R-CLARK": "WAN ISP–Clark", "ISP-CEBU - R-DAVAO": "WAN ISP–Davao"}


def vname(r):
    return SHORT.get(r["name"], f"{r['site']} {r['name'].split()[0].lower()}")
PANEL = el.panel_summary(el.build_circuits())
LUX = lt.lux_rows()
with open(os.path.join(ROOT, "plans", "drop_schedule.csv"), encoding="utf-8") as f:
    DROPS = list(csv.DictReader(f))
with open(os.path.join(ROOT, "plans", "backbone_schedule.csv"), encoding="utf-8") as f:
    BACKBONE = list(csv.DictReader(f))
MAXLINK = max(float(d["length_m"]) for d in DROPS)
CAB_M = sum(float(d["length_m"]) for d in DROPS) + sum(float(b["length_m"]) * int(b["runs"]) for b in BACKBONE)
CAB_BOXES = int(next(r["qty"] for r in cab if r["item"].startswith("Cat6 U/UTP cable")))


def area(r):
    return (r[4] - r[2]) * (r[5] - r[3])


# ============================================================ topology figure (SVG -> PNG via Edge)
def topology_png():
    W, H = 2600, 1250
    t, box = pb.t, []

    def node(x, y, w, h, title, sub, color, fs=None):
        box.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#FFFFFF" stroke="{color}" stroke-width="5"/>')
        box.append(t(x + w / 2, y + 44, title, fs or min(32, int((w - 16) / (len(title) * 0.62))), color, "middle",
                     "bold"))
        for k, s in enumerate(sub):
            box.append(t(x + w / 2, y + 84 + k * 34, s, 24, "#343A40", "middle"))

    def line(x1, y1, x2, y2, label="", color="#495057", dash=""):
        box.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="5" {dash}/>')
        if label:
            box.append(t((x1 + x2) / 2 + 12, (y1 + y2) / 2 - 10, label, 22, color, "start", "bold",
                         'paint-order="stroke" stroke="#FFFFFF" stroke-width="6"'))
    P_, C, D, I = pb.C_HQ, pb.C_CLK, pb.C_DVO, pb.C_ISP
    s = 'stroke-dasharray="20 10"'
    line(1300, 210, 1300, 400, "Se0/0/0 · .192/30", I, s)
    line(1100, 160, 300, 400, "Se0/0/1 · .196/30", I, s)
    line(1500, 160, 2300, 400, "Se0/1/0 · .200/30", I, s)
    node(1100, 40, 400, 170, "ISP-CEBU (2911)", ["redistribution point", "Lo0 203.0.113.1, 2001:DB8:FFFF::1"], I)
    node(1120, 400, 360, 160, "R-CEBU (2911)", ["static default", ".0/25 · :10::/62"], P_)
    node(120, 400, 360, 160, "R-CLARK (2911)", ["RIPv2 + RIPng", ".128/27 · :20::/63"], C)
    node(2120, 400, 360, 160, "R-DAVAO (2911)", ["EIGRP 100 (IPv4 + IPv6)", ".160/27 · :30::/63"], D)
    for x, lab in ((900, "Gi0/0"), (1300, "Gi0/1"), (1700, "Gi0/2")):
        line(1300, 560, x, 700, lab, P_)
    node(750, 700, 300, 170, "SW-CORE 3650", ["SERVERS & WI-FI", ".0/26"], P_)
    node(1150, 700, 300, 170, "DSW-1 (IDF-1)", ["OPERATIONS", ".64/27"], P_)
    node(1550, 700, 300, 170, "DSW-2 (IDF-2)", ["TRAINING & OFFICES", ".96/27"], P_)
    for x in (900, 1300, 1700):
        line(x, 870, x, 960)
    node(740, 960, 320, 200, "SRV-1 .2 · SRV-2 .3", ["DNS · Web · DHCP", "AP1–AP8, 2 Wi-Fi laptops"], P_)
    node(1140, 960, 320, 200, "SW-PRD · SW-QC", ["access: 13 + 5 drops", "agents, TL, QA, conference"], P_)
    node(1540, 960, 320, 200, "SW-TRN · SW-OFC", ["access: 11 + 7 drops", "training, offices, reception"], P_)
    # branches, 3-tier like HQ: router -> DSW-1/DSW-2 (IDF) -> SW-AGENTS (CAB-P) / SW-STAFF (IDF-2)
    # boxes 320 wide, titles capped at 26 px so the all-caps names keep a margin
    for tag, rx, x1, x2, col, a_net, s_net in (("CLK", 300, 20, 360, C, ".128/28", ".144/28"),
                                                ("DVO", 2300, 1920, 2260, D, ".160/28", ".176/28")):
        line(rx, 560, x1 + 160, 700, "Gi0/0", col)
        line(rx, 560, x2 + 160, 700, "Gi0/1", col)
        node(x1, 700, 320, 170, f"{tag}-DSW-1", ["IDF-1 · AGENTS LAN", a_net], col, 26)
        node(x2, 700, 320, 170, f"{tag}-DSW-2", ["IDF-2 · STAFF LAN", s_net], col, 26)
        for x in (x1 + 160, x2 + 160):
            line(x, 870, x, 960, color=col)
        node(x1, 960, 320, 200, f"{tag}-SW-AGENTS", ["CAB-P · PP-A", "10 agent PCs"], col, 26)
        node(x2, 960, 320, 200, f"{tag}-SW-STAFF", ["IDF-2 · PP-S", "5 staff PCs"], col, 26)
    box.append(t(40, 1220, "IPv4 192.168.50.x; IPv6 2001:DB8:ACAD:x::/64, stateful DHCPv6. Serial WAN: ISP end = DCE. "
                 "One LAN per router port.", 26, "#6C757D"))
    out = os.path.join(REP, "figs")
    pb.OUT = out
    pb.render("topology", W, H, "".join(box))
    return os.path.join(out, "topology.png")


# ============================================================ content
os.makedirs(REP, exist_ok=True)
TOPO = topology_png()
FIGS = os.path.join(REP, "figs")          # report-only images (no Packet Tracer how-to lines)
CLI = os.path.join(REP, "cli")            # text captures of show commands from Packet Tracer

GROUP = "Group 1"
M = {   # member -> assigned plan / task (§3.2, Appendix G)
    "Marianito Roble": "Documentation lead",
    "Marchen Viterbo": "Research, organization profile, floor plans (A-1, A-2), Chapters 1–2",
    "Andre Merkel Sepe": "Furniture and fixtures (A-3), electrical plan (E-1, E-2), their costs",
    "Armanpreet Talwar": "Lighting plan (L-1), lighting cost, consolidated budget (§3.15)",
    "Francis RJ Velasco": "Structured cabling (C-1, C-2), 3-tier HQ, Packet Tracer physical workspace",
}
NAMES = list(M)
HQ_USERS, HQ_FUTURE = 20, 10
blocks.append({"t": "cover", "logos": [os.path.join(REP, "assets", "image1.png"), os.path.join(REP, "assets", "image2.png")],
               "lines": ["University of San Carlos", "Department of Computer Engineering"],
               "title": "PROPOSED STRUCTURED CABLING PLAN",
               "subtitle": "For Tulay Contact Solutions, Inc. Across Three Buildings",
               "sub2": "Clark (Luzon) · Cebu IT Park HQ (Visayas) · Davao City (Mindanao)",
               "info": ["School of Engineering", "CPE 3105 – Computer Networks and Security",
                        f"Submitted by: {GROUP}", ", ".join(NAMES[:3]) + ",", ", ".join(NAMES[3:]),
                        "Submitted to: Dr. Godwin S. Monserate",
                        "Submission Date: November 29, 2026", "Presentation Schedule: December 1–4, 2026"]})
blocks.append({"t": "toc"})
blocks.append({"t": "lof"})
blocks.append({"t": "lot"})

# ---------------------------------------------------------------- Chapter 1
H1("CHAPTER 1: INTRODUCTION")
H2("1.1 Background of the Project")
P("Tulay Contact Solutions, Inc. is a proposed voice BPO (outsourced customer support). Every call, ticket and call "
  "recording crosses its network, so cabling, power and addressing must be planned together. The company needs:")
B(["Communication: Cat6 drops for VoIP softphones, PoE Wi-Fi, DNS and an intranet.",
   "Scalability: the HQ operations LAN (192.168.50.64/27) holds a 10-seat future pod; branch /28s have 3 spare "
   "addresses, so branch seat growth takes the reserved, unused 192.168.50.224/27 block.",
   "Reliability: short TIA-compliant links, 3-tier MDF/IDF layout at all three sites, separated power and data, UPS.",
   "Management: labeled cabling, SSH-only router access, DHCP, ACLs."])
H2("1.2 Problem Statement")
N([f"How can a 1,040 sqm floor be laid out, powered, lit and cabled for the HQ's {HQ_USERS} users within code?",
   "What will the fit-out, furniture, electrical, lighting and cabling cost?",
   "How can one private /24 and one IPv6 /48 serve every LAN and WAN link with room to grow?",
   "How can three sites with different routing (static, RIPv2, EIGRP) reach each other through one ISP in Cebu?",
   "How can routers and call recordings be protected from unauthorized users?"])
H2("1.3 Project Objectives")
P("General objective: design, cost and simulate a structured cabling and network plan that links Tulay's three "
  "buildings through an ISP in Cebu. Specific objectives:")
N(["Develop plans for three buildings of at least 1,000 sqm each (Luzon, Visayas, Mindanao).",
   "Prepare floor, electrical, lighting, structured cabling and furniture/fixture plans for the HQ.",
   "Develop a justified, itemized budget.",
   "Calculate and implement VLSM IPv4 and IPv6 addressing with DHCP and stateful DHCPv6.",
   "Implement standard, default and floating static routes, RIPv2, EIGRP and redistribution.",
   "Test the interbuilding network in Cisco Packet Tracer.",
   "Secure the network with ACLs."])
H2("1.4 Scope and Limitations")
P(f"Table {nt()} separates what the project covers from what it leaves out.")
T("Scope and limitations", ["Included", "Excluded / limited"], [
    ["Three 1,040 sqm floor plates (conceptual)", "Building construction, lease, ISP fees"],
    ["Full engineering plans and costs for Cebu HQ (instructor: one detailed site)", "Fit-out costs of Clark and Davao"],
    ["Clark and Davao designed and simulated in Packet Tracer", "Telephony/CRM software and licenses"],
    ["DHCP, DNS, web, SSH, ACL; static, RIPv2, EIGRP, redistribution", "VLANs (not yet covered in class); OSPF"],
    ["IPv6 dual stack: stateful DHCPv6, RIPng, EIGRP for IPv6, IPv6 ACLs", "SLAAC for hosts (stateful DHCPv6 chosen)"],
    ["Tools: draw.io, Python, Packet Tracer 9.0.1", "Power and lighting cannot be simulated in Packet Tracer"],
    ["Prices: Philippine retail estimates, Nov 2026", "Wi-Fi shares the server LAN (no VLANs), see §5.4"]],
  [4500, 4500])
H2("1.5 Description of the Proposed Organization")
P(f"Table {nt()} profiles the organization and its users.")
T("Organization profile", ["Item", "Description"], [
    ["Name", "Tulay Contact Solutions, Inc. (\"tulay\" = bridge)"],
    ["Type", "Business: inbound voice BPO (customer support), 24/7"],
    ["Purpose", "Bridge overseas clients and their customers through Filipino agents"],
    ["Cebu HQ (Visayas)", f"{HQ_USERS} users: 10 agents + 10 staff (2 team leaders, QA analyst, ops manager, HR, "
                          "IT ×2, trainer, clinic nurse, receptionist)"],
    ["Clark and Davao branches", "10 agents + 5 staff each: site lead, team leader, QA/trainer, HR/admin, IT"],
    ["Shared services (HQ)", "SRV-1: DNS, web, DHCP; SRV-2: call recordings"],
    ["Client target budget", f"{peso(TARGET)} for the Cebu HQ fit-out, network and equipment (client figure; §5.3)"]],
  [2600, 6400])
H2("1.6 Project Locations")
FIG_MAP = nf()
P(f"Table {nt()} lists the three buildings, and Figure {FIG_MAP} places them and their WAN links on the map.")
T("Project locations", ["Building", "Region / city", "Function", "Floor area (sqm)", "Plan status"], [
    ["Building 1", "Luzon / Clark Freeport Zone, Pampanga", "Branch", "1,040", "Conceptual, HQ floor plate"],
    ["Building 2", "Visayas / Cebu IT Park, Cebu City", "Headquarters + ISP", "1,040", "Conceptual, detailed"],
    ["Building 3", "Mindanao / Davao City", "Branch", "1,040", "Conceptual, HQ floor plate"]],
  [1300, 2900, 1700, 1300, 1800])
F(os.path.join(FIGS, "intercity_3_sites.png"), "Project locations and WAN links to the ISP in Cebu")
H2("1.7 Significance of the Project")
P(f"Table {nt()} states who benefits and how.")
T("Significance", ["Stakeholder", "Benefit"], [
    ["Users (agents, staff)", "Reliable calls, Wi-Fi and services; safe power and good lighting"],
    ["Administrators", "Labeled cabling, MDF + 2 IDFs, documented addressing, SSH and ACLs"],
    ["Organization", "Costed, code-aware plan; one design repeatable at every site"],
    ["Future expansion", "HQ: 10-seat pod in the .64/27; branches: reserved .224/27 block; spare ports and circuits"]],
  [2600, 6400])
H2("1.8 Project Timeline")
P(f"Table {nt()} gives the schedule and the member responsible for each activity.")
T("Project timeline", ["Activity", "Start date", "End date", "Responsible member", "Output"], [
    ["Research and requirements", "Oct 29, 2026", "Nov 8, 2026", "M. Viterbo", "Brief, business, requirements"],
    ["Building and floor plan design", "Nov 9, 2026", "Nov 22, 2026", "M. Viterbo", "Sheets A-1, A-2"],
    ["Engineering plans and cost analysis", "Nov 15, 2026", "Nov 22, 2026", "A. M. Sepe, A. Talwar, F. R. Velasco",
     "Sheets A-3, E, L, C; budget"],
    ["Network addressing and simulation", "Nov 22, 2026", "Nov 26, 2026", "All (Group 1)", "VLSM, IPv6, .pkt files, ACLs"],
    ["Testing and documentation", "Nov 23, 2026", "Nov 29, 2026", "M. Roble (lead), All", "Test log, this report"],
    ["Presentation", "Dec 1, 2026", "Dec 4, 2026", "All", "Defense"]], [2600, 1200, 1200, 1900, 2100], font=9)

# ---------------------------------------------------------------- Chapter 2
H1("CHAPTER 2: REVIEW OF RELATED LITERATURE")
H2("2.1 Structured Cabling Standards and Best Practices")
P("ANSI/TIA-568.1-E (Telecommunications Industry Association [TIA], 2020) organizes cabling into entrance facility, "
  "equipment room, backbone, horizontal cabling and work areas, and limits a horizontal permanent link to 90 m "
  "(100 m channel with cords). Category 6 components and field testing are specified in ANSI/TIA-568.2-D (TIA, 2018). "
  "Pathways and spaces follow ANSI/TIA-569-E (TIA, 2019b), labeling ANSI/TIA-606-C (TIA, 2017), and bonding "
  "ANSI/TIA-607-D (TIA, 2019a).")
H2("2.2 Building Floor Planning and Space Utilization")
P("Neufert and Neufert (2012) give space standards for workstations, circulation and support rooms. TIA-569-E "
  "(TIA, 2019b) places the equipment room centrally to keep links short. The Fire Code of the Philippines (Republic "
  "Act No. 9514, 2008) and the National Building Code (Presidential Decree No. 1096, 1977) require protected exits "
  "and clear corridors.")
H2("2.3 Electrical Wiring and Safety Considerations")
P("The Philippine Electrical Code (Institute of Integrated Electrical Engineers of the Philippines [IIEE], 2017) sets "
  "receptacle loads (180 VA per outlet), demand factors, conductor ampacity, overcurrent protection and equipment "
  "grounding. TIA-569-E (TIA, 2019b) keeps data pathways separate from power, crossing at right angles.")
H2("2.4 Lighting Design and Illumination")
P("EN 12464-1 (European Committee for Standardization [CEN], 2021) recommends maintained illuminance by task: about "
  "500 lx for office and training work, lower for corridors and toilets. The lumen method, E = N × Φ × UF × MF ÷ A, "
  "sizes the number of fixtures (DiLaura et al., 2011).")
H2("2.5 Network Cabling, Devices, and Infrastructure")
P("Cisco Networking Academy (2020a, 2020b) describes the three-layer hierarchy: core, distribution and access; "
  "access switches serve end devices, distribution switches aggregate them, PoE switches power access points, and "
  "routers join networks.")
H2("2.6 IP Addressing, VLSM, Routing, and Network Protocols")
P("RFC 1918 reserves 192.168.0.0/16 for private use (Rekhter et al., 1996). VLSM and CIDR assign subnets "
  "largest-first so each site summarizes (Fuller & Li, 2006). DHCP relays across routers (Droms, 1997). RIPv2 is "
  "classless with a hop-count metric (Malkin, 1998); EIGRP uses DUAL and a composite metric (Savage et al., 2016). "
  "Redistribution needs a seed metric per target protocol (Odom, 2020). A floating static route carries a higher "
  "administrative distance than the dynamic route it backs up, so it enters the table only when that route is lost "
  "(Cisco Networking Academy, 2020b). IPv6 gives every LAN and link a /64 (Hinden & Deering, 2006); the router "
  "advertisement's M flag makes hosts use stateful DHCPv6 for address and DNS instead of SLAAC (Mrugalski et al., "
  "2018; Cisco Networking Academy, 2020b), and RIPng carries IPv6 routes (Malkin & Minnear, 1997). Extended ACLs "
  "belong near the source, standard ACLs near the destination, and access-class filters VTY logins (Cisco Networking "
  "Academy, 2020c).")
H2("2.7 Network Simulation and Testing Tools")
P("Cisco Packet Tracer 9.0.1 (Cisco Systems, 2026) provides logical and physical workspaces, IOS configuration, "
  "Multiuser links and a simulation mode that shows each device's decision per packet. It cannot model power or "
  "lighting, and some IOS features behave differently from real routers (§4.9).")
H2("2.8 Synthesis and Application to the Proposed Project")
P("The sources point to one design: short Cat6 links to a central MDF, code-based power and lighting, a summarizable "
  "VLSM plan, mixed routing joined at one redistribution point, and inbound ACLs. All three sites apply the full "
  "three tiers (MDF core, two IDFs, room access switches); without VLANs, each distribution switch carries one router "
  "LAN and no PC plugs into it. The gap the sources leave, a costed three-site BPO design verified end to "
  f"end, is what this project fills. Table {nt()} maps each source to its use here.")
T("Source evaluation", ["Category", "Author / organization and year", "Key finding or recommendation",
                        "Application to this project"], [
    ["Cabling", "TIA (2020, 2018)", "90 m permanent link; Cat6 testing", "MDF + 2 IDFs, max drop 41 m"],
    ["Pathways, labels", "TIA (2019b, 2017)", "Tray, separation, labeling scheme", "Corridor trays, drop labels D01–D44"],
    ["Bonding", "TIA (2019a)", "TMGB / TGB, bonding conductors", "TMGB in MDF, TGB in each IDF"],
    ["Electrical", "IIEE (2017)", "Loads, demand, protection, EGC", "Panel schedule E-2"],
    ["Lighting", "CEN (2021); DiLaura et al. (2011)", "Lux targets; lumen method", "168 LED panels, L-1"],
    ["Addressing", "Rekhter et al. (1996); Fuller & Li (2006)", "Private block; VLSM/CIDR", "192.168.50.0/24 plan"],
    ["IPv6", "Hinden & Deering (2006); Mrugalski et al. (2018)", "/64 per link; stateful DHCPv6 (M flag)",
     "2001:DB8:ACAD::/48, router DHCPv6 pools"],
    ["Routing", "Malkin (1998); Malkin & Minnear (1997); Savage et al. (2016); Odom (2020)",
     "RIPv2, RIPng, EIGRP, seed metrics", "ISP-CEBU redistribution"],
    ["Hierarchy", "Cisco Networking Academy (2020a, 2020b)", "Core–distribution–access layers",
     "3-tier at all three sites; no PC on a distribution switch"],
    ["Security", "Cisco Networking Academy (2020c)", "ACL placement, access-class", "ACL 10, 101–103"]],
  [1500, 2600, 2600, 2300], font=9)

# ---------------------------------------------------------------- Chapter 3
H1("CHAPTER 3: METHODOLOGY AND TECHNICAL DESIGN")
H2("3.1 Project Development Methodology")
N(["Requirements from the brief and the instructor's briefing (Oct 29, 2026).",
   "Business and head count chosen; one 40 × 26 m floor plate (1,040 sqm) for all sites.",
   "Plans drawn as layered overlays (for tracing paper), generated by Python scripts so counts stay consistent.",
   "Quantities taken from the drawings; priced into a budget spreadsheet.",
   "VLSM computed largest-first; routing chosen per site.",
   "Network built in Packet Tracer, tested, secured with ACLs, then re-tested.",
   "Issues logged and fixed (§4.9)."])
H2("3.2 Group Member Assignments")
P(f"Table {nt()} assigns each plan and task to the members of {GROUP}.")
T("Member assignments", ["Member", "Assigned plan / task"],
  [[n, t] for n, t in M.items()]
  + [[f"All members ({GROUP})", "VLSM, IPv6, routing, ACLs, Packet Tracer build and tests"]],
  [2400, 6600])
H2("3.3 Three-Building Selection and Site Description")
P(f"Table {nt()} summarizes the three buildings.")
T("Building summary", ["Building", "Region / location", "Intended use", "Floor area (sqm)", "Plan source / status"], [
    ["Building 1", "Luzon: Clark Freeport Zone", "Branch, 15 users", "1,040", "Conceptual (standard Tulay plate)"],
    ["Building 2", "Visayas: Cebu IT Park", f"HQ, {HQ_USERS} users, servers, ISP", "1,040", "Conceptual, by the group"],
    ["Building 3", "Mindanao: Davao City", "Branch, 15 users", "1,040", "Conceptual (standard Tulay plate)"]],
  [1300, 2400, 2000, 1200, 2100])
B(["Assumptions: one leased floor, 40 × 26 m, base-building core (stairs, toilets, lift, electrical room) existing.",
   "230 V three-phase supply from the building riser; ISP fiber at the MDF; ceiling height 2.7 m."])
H2("3.4 Original and Modified Floor Plans")
FIG_AB = nf()
P(f"Figure {FIG_AB} compares the original bare floor plate (Sheet A-1) with the modified plan (Sheet A-2), which "
  "adds the Tulay fit-out. Both are conceptual, drawn by the group; full-size sheets are in Appendix A (A-1) and "
  "Appendix B (A-2), and Clark and Davao reuse A-2. The other plan sheets are in Appendix C.")
F2([os.path.join(SHEETS, "A-1.png"), os.path.join(SHEETS, "A-2.png")],
   "Before (Sheet A-1, bare shell) and after (Sheet A-2, Tulay HQ fit-out)")
B(["Added: production floor (10 seats + 10-seat future pod), training, QA, conference, MDF, IT, ops, HR, clinic, "
   "huddle, prayer room, pantry, reception, lounge, sleeping quarters, lockers.",
   "Two corridors (2 m) connect every room to both fire stairs; MDF sits mid-floor beside the electrical room."])
H2("3.5 Proposed Organization and Room Requirements")
ROOMS = [("PRD", 13, "10 agent PCs, 2 TL PCs, copier, AP1–AP2, CAB-P"), ("TRN", 11, "10 trainee PCs, trainer PC, AP3, CAB-T"),
         ("QA", 2, "QA PC, recording station, IDF-1"), ("CNF", 3, "2 table drops, smart TV, AP4"),
         ("MDF", 0, "Racks R1–R2, router, core switch, 2 servers"), ("IT", 2, "IT PC, test bench, IDF-2"),
         ("OPS", 1, "Ops manager PC"), ("HR", 1, "HR PC"), ("CLN", 1, "Clinic PC (nurse)"), ("HUD", 1, "Smart TV"),
         ("RCP", 1, "Reception PC (receptionist), AP7"), ("PAN", 0, "AP6, appliances")]
lab = {r[0]: re.sub(r"<[^>]+>", " ", r[1]).replace("&amp;", "&").split("  ")[0].strip() for r in fp.FITOUT}
geo_ = {r[0]: r for r in fp.FITOUT}
RNAME = {"PRD": "Production floor", "TRN": "Training room", "QA": "QA & call recording", "CNF": "Conference room",
         "MDF": "MDF / server room", "IT": "IT office", "OPS": "Ops manager", "HR": "HR / admin", "CLN": "Clinic",
         "HUD": "Huddle room", "RCP": "Reception & lobby", "PAN": "Pantry / cafeteria"}
NET_AREA = sum(area(geo_[k]) for k, _, _ in ROOMS)
OTHER = len(fp.FITOUT) + len(fp.CORE) - len(ROOMS)
P(f"Table {nt()} lists the {len(ROOMS)} rooms that hold network or server equipment ({NET_AREA:,.0f} sqm). The other "
  f"{OTHER} spaces (storage, lounge, sleeping quarters, lockers, prayer room, toilets, janitor, stairs, elevator, "
  f"electrical room) and the corridors make up the rest of the 1,040 sqm and appear on Sheet A-2.")
T("Networked room requirements (HQ)", ["Room", "Area (sqm)", "Drops", "Devices"],
  [[RNAME[k], f"{area(geo_[k]):.0f}", n, d] for k, n, d in ROOMS], [2600, 1200, 900, 4300], font=9)
P(f"The 1,040 sqm plate is sized for growth and 24/7 operation: the drawn, cabled and powered future pod adds "
  f"{HQ_FUTURE} seats, and a round-the-clock BPO needs training, QA, clinic, sleeping quarters, lounge, lockers and "
  "pantry.")
H2("3.6 Floor Plan and Cost Analysis")
P(f"Fit-out covers {geo['fit_area']} sqm (1,040 sqm less {geo['core_area']} sqm core) and "
  f"{geo['length']:.0f} m of new partitions measured from A-2. Rates include labor. Table {nt()} prices the fit-out; "
  f"price sources S1–S{len(SRCS)} are listed in Appendix D.")
plan_cost("Floor plan (fit-out)", "Floor plan (fit-out)", 7)
H2("3.7 Electrical Plan and Cost Analysis")
P("Sheet E-1 (Appendix C) shows outlets, home runs and panels; Sheet E-2 shows the single-line diagram. Four panels "
  "(MDP, LP, PP, ACP) feed 48 circuits; every breaker and conductor follows the Philippine Electrical Code (IIEE, 2017). "
  f"Table {nt()} is the circuit schedule of loads, Table {nt() + 1} the panel summary and Table {nt() + 2} the cost.")
SCHED = []
for pnl, cs in el.build_circuits().items():
    groups = []   # consecutive identical circuits (same AC model or spare) share one row
    for c in cs:
        kind = c.desc.split(" · ")[0]
        if groups and groups[-1][0] == (kind, c.va, c.at, c.wire_txt):
            groups[-1][1].append(c)
        else:
            groups.append(((kind, c.va, c.at, c.wire_txt), [c]))
    for (kind, va, at, wire), g in groups:
        kind = kind.replace("Ceiling cassette", "cassette").replace("Wall split", "split").replace(", inverter", "")
        rooms = [c.desc.split(" · ")[1] for c in g if " · " in c.desc]
        d = f"{kind}: {', '.join(rooms)}" if rooms else kind
        cid = f"{pnl}-{g[0].cid}" + (f"–{g[-1].cid}" if len(g) > 1 else "")
        SCHED.append([cid, d + (f" ({len(g)} circuits)" if len(g) > 1 else ""),
                      (f"{va:,}" + (" each" if len(g) > 1 else "")) if va else "—", f"{g[0].amps:.1f}" if va else "—",
                      at, wire, "/".join(c.phase for c in g)])
T("Schedule of loads (230 V, THHN copper in PVC conduit; wire = 2 conductors + ground)",
  ["Circuit", "Load", "VA", "A", "Breaker (AT)", "Wire (mm²)", "Phase"], SCHED,
  [1100, 3800, 900, 550, 800, 1150, 1000], right=[2, 3, 4], font=8)
T("Panel summary (230 V, 3φ; feeder = 3 phase conductors + 1 ground, THHN in IMC)",
  ["Panel", "Connected", "Demand", "Demand rule", "Design A", "Breaker", "Feeder"],
  [[k, f"{v['conn']:,} VA", f"{v['demand']:,.0f} VA", v["rule"], f"{v['design']:.0f}", f"3P {v['at']} AT",
    f"3-{el.g(v['wire'])} + 1-{el.g(v['egc'])}G mm², {v['conduit']} mm"]
   for k, v in PANEL.items()], [700, 1150, 1150, 2400, 800, 1000, 1800], right=[1, 2, 4], font=8)
P("LP and PP feeders are sized at 125 % (continuous load). The ACP demand already adds 25 % of its largest AC unit, "
  "so it is not multiplied by 125 % again; the main sums the three design currents. Circuits are balanced across the "
  "three phases; THHN copper runs in PVC conduit above the ceiling, at least 300 mm from data trays. Sheet E-2 "
  "estimates energy at 24 h/day for 24/7 operation. Design to be signed by a PEE.")
plan_cost("Electrical", "Electrical")
H2("3.8 Lighting Plan and Cost Analysis")
LOW = [r for r in LUX if r[4] < r[2]]
P(f"Sheet L-1 (Appendix C): {sum(r[3] for r in LUX)} LED panels (40 W, {lt.LUMENS:,} lm, "
  f"{lt.LUMENS / lt.WATTS:.0f} lm/W) sized by the lumen method (UF {lt.UF}, MF {lt.MF}). "
  + (f"All {len(LUX)} rooms meet their target (lowest {min(r[4] / r[2] for r in LUX):.0%}); "
     if not LOW else f"{len(LUX) - len(LOW)} of {len(LUX)} rooms meet their target; ")
  + f"the room-by-room check is Table ⟦LUX⟧ in Appendix D. Table {nt()} prices the plan.")
B(["Switches beside each room's entry door, latch side, 1.2 m above floor: S single, S2 two-gang (two zones), "
   "SD dimmer (sleeping quarters).",
   "Corridors on a time switch at panel LP; emergency lights and exit signs on unswitched circuit L9."])
plan_cost("Lighting", "Lighting")
H2("3.9 Structured Cabling Plan and Cost Analysis")
P("Sheet C-1 (Appendix C) shows outlets, trays, cabinets and backbone; Sheet C-2 shows the racks, cabinets, drop "
  "and backbone schedules. All three sites follow the required 3-tier hierarchy (HQ here; branches in §3.11); "
  "without VLANs, each distribution switch serves one router LAN, and no PC connects to it. "
  f"Table {nt()} summarizes the design and Table {nt() + 1} its cost.")
T("Cabling design summary", ["Item", "Design"], [
    ["Hierarchy", "Core: MDF (R-CEBU, SW-CORE) → distribution: IDF-1 in QA room (DSW-1), IDF-2 in IT office "
     "(DSW-2) → access: SW-PRD, SW-QC under DSW-1; SW-TRN, SW-OFC under DSW-2"],
    ["Drops", f"{len(DROPS)} Cat6 U/UTP (36 outlets + 8 PoE APs), D01–D44, each to its cabinet's patch panel"],
    ["Access points", "AP1–AP8 ceiling-mounted: AP → 1 m cord → keystone in a ceiling surface-mount box → horizontal "
     "Cat6 → PP-M (MDF) → SW-CORE Gi1/0/1–8 (PoE)"],
    ["Servers", "SRV-1, SRV-2 sit in rack R2 of the MDF: patch cords to PP2 and on to SW-CORE inside the rack, no "
     "wall jacks (no horizontal cable leaves the room)"],
    ["Longest link", f"Drop {MAXLINK:.1f} m, backbone {max(float(b['length_m']) for b in BACKBONE):.1f} m "
     "(TIA limit 90 m); backbones 2 × Cat6 (1 spare)"],
    ["Cable", f"{CAB_BOXES} boxes × 305 m Cat6, CMR ({CAB_M:,.0f} m incl. backbone)"],
    ["Pathway", "Wire-basket tray above both corridors into the MDF; separate from power"],
    ["Chain", "Jack → patch panel → access switch → distribution switch → router → ISP (fiber leased line)"],
    ["MDF / IDF", "R1: router, SW-CORE, PP-M; R2: SRV-1, SRV-2, PP2, UPS 3 kVA; IDF-1, IDF-2 12U and CAB-P, CAB-T 9U "
     "wall cabinets: 24-port patch panel, switch(es), UPS 1 kVA, own outlet"],
    ["Bonding", "TMGB in the MDF, TGB in IDF-1 and IDF-2, 14 mm² bonding conductors (TIA-607-D)"],
    ["Testing", "Permanent-link certification to Cat6 before handover"]], [2000, 7000], font=9)
plan_cost("Structured cabling and network", "Structured cabling and network", 7)
H2("3.10 Furniture and Fixtures Plan and Cost Analysis")
F_ITEMS = [f for f in furn if f["code"].startswith("F")]
P(f"Sheet A-3 (Appendix C): {sum(float(f['qty']) for f in F_ITEMS):.0f} furniture items (F1–F{len(F_ITEMS)}) and "
  f"19 inverter AC units sized at about 1 TR per 25 sqm. Table {nt()} prices them.")
plan_cost("Furniture and fixtures", "Furniture and fixtures", 7)
H2("3.11 Network Topology and Device Selection")
FIG_TOPO = nf()
P(f"Figure {FIG_TOPO} shows the logical topology and Table {nt()} the devices. All three sites are three-tier. "
  "Clark and Davao (15 users each, same floor plate) mirror the HQ: router in the MDF; DSW-1 in IDF-1 (QA room) "
  "carries the agents LAN to SW-AGENTS in production cabinet CAB-P; DSW-2 in IDF-2 (IT office) carries the staff LAN "
  "to SW-STAFF below it. Every branch PC runs wall jack → patch panel (PP-A or PP-S) → access switch → distribution "
  "switch → router (floor figures, Appendix B).")
F(TOPO, "Logical topology: three sites through ISP-CEBU", 5.6)
T("Network devices (Packet Tracer models)", ["Device", "Model", "Qty", "Role"], [
    ["ISP-CEBU", "2911 + 2 HWIC-2T", 1, "ISP router, redistribution, WAN DCE"],
    ["R-CEBU, R-CLARK, R-DAVAO", "2911 + HWIC-2T", 3, "Site routers (real: ISR 4331)"],
    ["SW-CORE", "3650-24PS", 1, "Core PoE switch (MDF): servers, 8 APs"],
    ["DSW-1, DSW-2; CLK- and DVO-DSW-1, DSW-2", "2960-24TT", 6, "Distribution switches (IDF-1, IDF-2 per site)"],
    ["SW-PRD, SW-QC, SW-TRN, SW-OFC; CLK-, DVO-SW-AGENTS, SW-STAFF", "2960-24TT", 8, "Access switches"],
    ["SRV-1, SRV-2", "Server-PT", 2, "DNS/web/DHCP; call recordings"],
    ["AP1–AP8", "AccessPoint-PT", 8, "Wi-Fi (PoE)"],
    ["PP-M, PP-P, PP-1, PP-T, PP-2; CLK-, DVO-PP-A, PP-S", "Copper Patch Panel", 9, "Patch panels (MDF, IDFs, cabinets)"],
    ["WJ-* (15 HQ + 8 per branch), CB-1, CB-2", "Copper Wall Mount", 33, "Wall jacks; AP ceiling surface-mount boxes"],
    ["End devices", "PC-PT, Laptop-PT, Printer-PT", 68, "36 HQ drops + 2 Wi-Fi + 30 branch PCs"]],
  [3400, 2200, 600, 2800], right=[2], font=9)
H2("3.12 VLSM Addressing Scheme")
P("Block 192.168.50.0/24, largest subnet first inside fixed site areas, so each site is one route: HQ .0/25, "
  "Clark .128/27, Davao .160/27, WAN .192/28. Free: .204/30, .208/28, .224/27 (branch growth). WAN /30s need 2 "
  f"hosts (ISP end and site end). Table {nt()} gives the IPv4 plan.")
T("VLSM addressing", ["Building / VLAN", "Required hosts", "Network / prefix", "Subnet mask", "Usable host range",
                      "Gateway", "Broadcast (IPv4)"],
  [[vname(r), r["hosts"], r["cidr"], r["mask"], f".{r['first'].split('.')[-1]}–.{r['last'].split('.')[-1]}",
    r["gateway"], r["broadcast"]] for r in VL], [1850, 800, 1500, 1500, 1000, 1175, 1175], right=[1], font=8)
P("IPv6 runs beside IPv4 (dual stack) on 2001:DB8:ACAD::/48, the documentation prefix. Each LAN and link gets a /64; "
  "the subnet ID follows the site (HQ 10–12, Clark 20–21, Davao 30–31, WAN 1–3), so each site is one route: "
  "HQ :10::/62, Clark :20::/63, Davao :30::/63. Each router LAN interface sends RAs with M = 1, so hosts "
  "take address and DNS from that router's stateful DHCPv6 pool (gateway FE80::1). SRV-1 (::2) and the IT PCs are "
  f"static; SRV-2 stays IPv4-only behind ACLs 101–103. Table {nt()} gives the IPv6 plan.")
T("IPv6 addressing (stateful DHCPv6; WAN link-locals FE80::1 ISP, FE80::2 site)", ["Building / VLAN", "Required hosts",
                                                                                 "Prefix (/64)", "Gateway GUA / LLA",
                                                                                 "Host addressing", "DHCPv6 pool"],
  [[vname(r), r["hosts"], r["prefix"],
    "ISP ::1 / site ::2" if r["site"] == "WAN" else f"::1 / {r['lla']}",
    "Static" if r["site"] == "WAN" else "DHCPv6", r["pool"] or "—"] for r in v6.ROWS],
  [1800, 850, 2050, 1550, 1000, 1750], right=[1], font=8)
H2("3.13 Routing and Protocol Design")
P("Routing uses only static routes, RIPv2 and EIGRP (no OSPF), each with its IPv6 counterpart. ISP-CEBU is the one "
  "redistribution point; branch LAN ports are passive (no updates toward PCs); security is SSH-only management and "
  f"inbound ACLs. Table {nt()} details each element.")
T("Routing, redistribution and security design", ["Element", "IPv4", "IPv6", "Where / reason"], [
    ["Static, standard", "ISP-CEBU: 192.168.50.0/25 via .194", "ISP-CEBU: :10::/62 via :1::2",
     "HQ summary; HQ runs no routing protocol"],
    ["Static, default", "R-CEBU: 0.0.0.0/0 via .193; ISP-CEBU: 0.0.0.0/0 to Lo0 (sent to branches)",
     "R-CEBU: ::/0 via :1::1; ISP-CEBU: ::/0 to Lo0", "HQ has one exit; branches learn the ISP default"],
    ["Static, floating", "R-CLARK 0.0.0.0/0 via .197 AD 130; R-DAVAO via .201 AD 180; ISP-CEBU branch /28s, same ADs",
     "Same, ::/0 and branch /64s", "Above RIP 120 / EIGRP ext. 170: used only if the protocol fails"],
    ["RIP", "RIPv2, network 192.168.50.0, no auto-summary; passive Gi0/0–0/1", "RIPng (RIPNG) on every Clark interface",
     "Clark: small branch"],
    ["EIGRP", "AS 100, wildcard networks .160/28, .176/28, .200/30; passive Gi0/0–0/1",
     "EIGRP for IPv6 AS 100, router-id 4.4.4.4", "Davao: fast convergence"],
    ["Redistribution (ISP-CEBU)", "Static + EIGRP + connected → RIP metric 2; static + RIP + connected → EIGRP "
     "10000 100 255 1 1500; RIP passive toward HQ and Davao", "Same, into RIPng and EIGRP for IPv6",
     "Every site learns every other"],
    ["Security", "SSH only (RSA 2048, login local, VTY 0–15); ACL 10 on VTY; ACLs 101–103 inbound",
     "SSH-IT6 on VTY; AGENTS6, OPS6 inbound", "Objectives 1–4 (§4.8)"]],
  [1600, 3000, 2400, 2000], font=8)
H2("3.14 ISP Connectivity Plan in Cebu")
P(f"Table {nt()} lists the three WAN links.")
T("WAN links to ISP-CEBU", ["Link", "ISP interface", "ISP IPv4 / IPv6", "Site interface", "Site IPv4 / IPv6"], [
    ["HQ", "Se0/0/0 (DCE)", "192.168.50.193/30; 2001:DB8:ACAD:1::1/64", "R-CEBU Se0/0/0", ".194; :1::2"],
    ["Clark", "Se0/0/1 (DCE)", "192.168.50.197/30; 2001:DB8:ACAD:2::1/64", "R-CLARK Se0/0/0", ".198; :2::2"],
    ["Davao", "Se0/1/0 (DCE)", "192.168.50.201/30; 2001:DB8:ACAD:3::1/64", "R-DAVAO Se0/0/0", ".202; :3::2"]],
  [900, 1500, 3300, 1800, 1500], font=8)
P("Serial links stand in for leased lines. Loopback0 (203.0.113.1/24, 2001:DB8:FFFF::1/64) on ISP-CEBU stands in "
  "for the Internet. In the separate building files, the WAN links cross Packet Tracer Multiuser (the HQ file listens).")
H2("3.15 Consolidated Project Budget")
P(f"Table {nt()} combines the five plan totals.")
rows = [[k, peso(v["total"])] for k, v in TOT.items()]
rows += [["Subtotal", peso(SUB)], [f"Contingency ({CONT:.0%})", peso(SUB * CONT)], ["GRAND TOTAL (Cebu HQ)", peso(GRAND)]]
T(f"Consolidated budget (VAT-inclusive, Nov 2026; {peso(GRAND / 1040)}/sqm; excludes construction, lease, ISP fees, "
  "software)", ["Plan", "Total (PHP)"], rows, [6200, 2800], right=[1], bold_last=True, font=9)

# ---------------------------------------------------------------- Chapter 4
H1("CHAPTER 4: IMPLEMENTATION AND VERIFICATION")
H2("4.1 Implementation Environment and Tools")
P(f"Table {nt()} lists the tools and files.")
T("Tools", ["Tool", "Version / model", "Use"], [
    ["Cisco Packet Tracer", "9.0.1", "Simulation, Physical workspace"],
    ["draw.io", "web app", "Plan sheets (generated XML)"],
    ["Python", "3.14", "Plan, BOQ, budget, VLSM, ACL generators"],
    ["Router / switches", "2911; 3650-24PS; 2960-24TT", "Network devices"],
    ["Patch devices", "Copper Patch Panel, Copper Wall Mount", "Jack → patch panel → switch path"],
    ["Files", "tulay_network.pkt (all sites); tulay_cebu_hq_visayas, tulay_clark_luzon, tulay_davao_mindanao", "Deliverables"]],
  [2200, 3800, 3000], font=9)
for n, (bname, file, closet, shot_fn, extra_shot) in enumerate([
        ("Building 1 (Clark, Luzon)", "tulay_clark_luzon.pkt",
         "R-CLARK (MDF); IDF-1: CLK-DSW-1; IDF-2: CLK-DSW-2, CLK-SW-STAFF, CLK-PP-S; CAB-P: CLK-SW-AGENTS, CLK-PP-A; "
         "every PC runs PC → wall jack → patch panel → access switch → distribution switch",
         "fig_4_2_clark_physical.png", None),
        ("Building 2 (Cebu HQ, Visayas)", "tulay_cebu_hq_visayas.pkt",
         "R-CEBU, SW-CORE, PP-M, SRV-1, SRV-2 (MDF); IDF-1, IDF-2, CAB-P and CAB-T hold the other 6 switches and 4 "
         "patch panels; every PC runs PC → wall jack → patch panel → access switch, and each AP runs through a "
         "ceiling box (CB-1, CB-2) to PP-M",
         "fig_4_3_cebu_hq_physical.png",
         ("fig_4_3b_cebu_mdf_rack.png",
          "Cebu HQ MDF rack view in Packet Tracer 9.0.1 showing core equipment (ISP-CEBU, R-CEBU, SW-CORE, PP-M, "
          "SRV-1, SRV-2) separated from IDF/cabinet switches")),
        ("Building 3 (Davao, Mindanao)", "tulay_davao_mindanao.pkt",
         "R-DAVAO (MDF); IDF-1: DVO-DSW-1; IDF-2: DVO-DSW-2, DVO-SW-STAFF, DVO-PP-S; CAB-P: DVO-SW-AGENTS, DVO-PP-A; "
         "every PC runs PC → wall jack → patch panel → access switch → distribution switch",
         "fig_4_4_davao_physical.png", None)],
        2):
    H2(f"4.{n} Physical Workspace Representation of {bname.split(' (')[0]}")
    P(f"File {file}. City and building backgrounds are applied at real floor scale (74 px/m; 46.54 × 29.15 m); "
      f"the separate wiring closets hold {closet}. With Enable Cable Length Effects turned ON in Packet Tracer "
      f"9.0.1, all linked ports remain UP and every routed copper run stays under 25.1 m along the orthogonal "
      f"corridor cable trays (well below the 90 m TIA permanent-link / 100 m channel limit; Figure {nf()}).")
    F_SHOT(shot_fn,
           f"Physical workspace of {bname} in Packet Tracer 9.0.1 on the scaled floor plan with separate closets "
           f"and orthogonal corridor cable routing (Enable Cable Length Effects ON)")
    if extra_shot:
        F_SHOT(extra_shot[0], extra_shot[1])
H2("4.5 ISP Connectivity and Interbuilding Connections")
P(f"ISP-CEBU joins the three routers over serial links (Figure {FIG_TOPO}). In the separate files, the HQ file "
  "listens (Extensions > Multiuser > Listen, port 38000) and Clark and Davao connect through Remote Network clouds. "
  "In tulay_network.pkt, all three sites sit inside their renamed city and building containers under Philippines.")
F_SHOT("fig_4_5a_intercity_physical.png",
       "Packet Tracer 9.0.1 Intercity Physical workspace (Philippines) showing Clark, Cebu City, and Davao City")
F_SHOT("fig_4_5b_logical_topology.png",
       "Logical workspace of tulay_network.pkt in Packet Tracer 9.0.1 showing ISP-CEBU and all three sites")
H2("4.6 VLSM Address Configuration")
P(f"Table {nt()} lists the router LAN interfaces and Table {nt() + 1} the DHCP scopes and fixed addresses.")
T("Router interfaces", ["Router", "Interface", "Address", "Description"], [
    ["R-CEBU", "Gi0/0", "192.168.50.1/26", "SERVERS and WI-FI LAN (SW-CORE)"],
    ["R-CEBU", "Gi0/1", "192.168.50.65/27", "OPERATIONS LAN (DSW-1), helper → .2"],
    ["R-CEBU", "Gi0/2", "192.168.50.97/27", "TRAINING and OFFICES LAN (DSW-2), helper → .2"],
    ["R-CLARK", "Gi0/0 / Gi0/1", ".129/28 / .145/28", "AGENTS / STAFF LAN"],
    ["R-DAVAO", "Gi0/0 / Gi0/1", ".161/28 / .177/28", "AGENTS / STAFF LAN"]], [1500, 1700, 2300, 3500], font=9)
T("DHCP and fixed addresses", ["Scope", "Server", "Range / address"], [
    ["Servers and Wi-Fi", "SRV-1 pool", ".11–.62"],
    ["Operations", "SRV-1 via relay", ".70–.93"],
    ["Training and offices", "SRV-1 via relay", ".102–.125"],
    ["Clark / Davao", "Router pools", "gateway excluded; IT PCs .158 / .190 excluded"],
    ["Fixed", "Static", "SRV-1 .2, SRV-2 .3, COPIER .94, QA-PC .66, REC-PC .67, IT-PC .98"],
    ["IPv6, all LANs", "Site router pools (stateful DHCPv6)", "Address + DNS 2001:DB8:ACAD:10::2"],
    ["IPv6 fixed", "Static", "SRV-1 :10::2, IT-PC :12::98, CLK-IT-PC :21::158, DVO-IT-PC :31::190"]],
  [2400, 2200, 4400], font=9)
F_SHOT("fig_4_6_vlsm_dhcp_cli.png",
       "Packet Tracer 9.0.1 live CLI verification of R-CEBU interfaces, R-CLARK DHCPv4/DHCPv6 bindings, "
       "and AGENT-PC1 IPv4/IPv6 addressing")
H2("4.7 Routing and Protocol Configuration")
P(f"Table {nt()} summarizes the measured routing tables; the full configurations and the text of each show command "
  "are in Appendix F.")
T("Routing table evidence (show ip route)", ["Router", "Learned routes", "Meaning"], [
    ["ISP-CEBU", "S .0/25; R .128/28, .144/28; D .160/28, .176/28", "Knows every site"],
    ["R-CLARK", "R .0/25, .160/28, .176/28, 203.0.113.0/24 (metric 2)", "Redistributed into RIP"],
    ["R-DAVAO", "D EX .0/25, .128/28, .144/28, 203.0.113.0/24 (AD 170)", "Redistributed into EIGRP"],
    ["R-CEBU", "S* 0.0.0.0/0 via .193", "Default to ISP"],
    ["R-CLARK", "R* 0.0.0.0/0 [120/1]; after RIP removed: S* 0.0.0.0/0 [130/0]", "Floating static takes over"],
    ["R-DAVAO", "D*EX 0.0.0.0/0 [170]; after EIGRP removed: S* 0.0.0.0/0 [180/0]", "Floating static takes over"],
    ["ISP-CEBU", "EIGRP removed: S .160/28, .176/28 [180/0]; restored: D [90]", "Floating hides again"],
    ["ISP-CEBU (IPv6)", "S :10::/62; R :20::/64, :21::/64; D :30::/64, :31::/64; S ::/0 Lo0", "Knows every site"],
    ["R-CLARK (IPv6)", "R* ::/0 [120/1]; R :10::/62, :30::/64, :31::/64, FFFF::/64", "RIPng + redistribution"]],
  [1500, 4500, 3000], font=9)
F_SHOT("fig_4_7_routing_acl_cli.png",
       "Packet Tracer 9.0.1 live CLI verification of ISP-CEBU IPv4/IPv6 routing and redistribution, R-CEBU ACL "
       "hit counters, and SSH VTY configuration (password hashes redacted)")
H2("4.8 Connectivity Testing and Results")
TESTS = [
    ("AGENT-PC1 (HQ)", "CLK-LEAD-PC", "ping", "Reply", "4/4 replies"),
    ("AGENT-PC1 (HQ)", "DVO-LEAD-PC", "ping", "Reply", "4/4 replies"),
    ("CLK-LEAD-PC", "DVO-TL-PC", "ping", "Reply", "4/4 replies"),
    ("DVO-LEAD-PC", "SRV-1", "ping", "Reply", "4/4 replies"),
    ("TRAINEE-PC1", "203.0.113.1", "ping (default route)", "Reply", "4/4 replies"),
    ("WIFI-LT1", "CLK-AGENT-PC1", "ping", "Reply", "4/4 replies"),
    ("CLK-AGENT-PC1", "www.tulay.ph", "nslookup", "SRV-1 address", "2001:DB8:ACAD:10::2 (SRV-1, IPv6 DNS)"),
    ("DVO-AGENT-PC1", "http://www.tulay.ph", "web browser", "Tulay page", "Page loaded"),
    ("All hosts", "DHCP", "health check", "Address, no duplicates", "All leased, 0 duplicates"),
    ("IT-PC", "R-CEBU", "ssh -l admin", "Login (ACL 10)", "R-CEBU> prompt"),
    ("HR-PC, DVO-AGENT-PC1", "R-CEBU, R-DAVAO", "ssh", "Refused", "% Connection refused"),
    ("QA-PC, REC-PC, IT-PC", "SRV-2", "ping", "Reply", "Replies"),
    ("AGENT-PC1, TRAINEE-PC1", "SRV-2", "ping / simulation", "Dropped (101/102)", "Dropped, host unreachable"),
    ("CLK-LEAD-PC", "SRV-2", "ping", "Dropped (103)", "Dropped, 4 ACL matches"),
    ("DVO-AGENT-PC1", "DVO-HR-PC", "simulation", "Dropped (101)", "Dropped at R-DAVAO"),
    ("AGENT-PC2 / HR-PC", "SRV-1", "ftp", "Blocked / allowed", "No connection / logged in"),
    ("AGENT-PC3", "www.tulay.ph", "web browser", "Allowed", "Page loaded"),
    ("DVO-AGENT-PC1 (EIGRP removed)", "SRV-1", "ping", "Reply via floating", "4/4 replies"),
    ("R-DAVAO (EIGRP restored)", "—", "show ip route", "D*EX default back", "D*EX [170]; S* hidden"),
    ("R-CLARK (RIP removed)", "—", "show ip route", "S* 0.0.0.0/0 [130/0]", "S* [130/0] via .197")]
TESTS6 = [
    ("AGENT-PC1 (HQ)", "R-CEBU DHCPv6", "ipv6config /all", "Address in :11::/64, DNS :10::2",
     ":11:9074:…:66AE, DNS :10::2"),
    ("CLK-AGENT-PC1", "2001:DB8:ACAD:10::2", "ping (IPv6)", "Reply", "4/4 replies"),
    ("DVO-LEAD-PC", "CLK-LEAD-PC", "ping (IPv6)", "Reply", "4/4 replies"),
    ("CLK-AGENT-PC1", "CLK-HR-PC", "ping (IPv6)", "Dropped (AGENTS6)", "Host unreachable"),
    ("AGENT-PC3", "SRV-1 (IPv6)", "ftp / ping", "Blocked / reply (OPS6)", "Timed out / 4/4")]
T6 = (len(TESTS) + 1, len(TESTS) + len(TESTS6))
P(f"Table {nt()} records every test: T-01 to T-{len(TESTS):02d} for IPv4, routing failover and the ACLs, "
  f"T-{T6[0]:02d} to T-{T6[1]:02d} for IPv6.")
T("Test results", ["Test ID", "Source", "Destination", "Test / command", "Expected result", "Actual result", "Status"],
  [[f"T-{i:02d}", *r, "Pass"] for i, r in enumerate(TESTS, 1)]
  + [[f"T-{i:02d}", *r, "Pass"] for i, r in enumerate(TESTS6, len(TESTS) + 1)],
  [700, 1650, 1500, 1200, 1500, 1700, 750], font=8)
if os.path.exists(os.path.join(SHOTS, "fig_4_8_connectivity_acl_web.png")):
    F(os.path.join(SHOTS, "fig_4_8_connectivity_acl_web.png"),
      "Packet Tracer 9.0.1 live end-to-end verification of inter-site IPv4/IPv6 pings, www.tulay.ph DNS/HTTP "
      "services, and IPv4/IPv6 ACL enforcement")
H2("4.9 Troubleshooting and Corrective Actions")
P(f"Table {nt()} logs each issue met during the build, how it was found, and the retest.")
T("Troubleshooting log", ["Issue / symptom", "Diagnostic procedure", "Root cause", "Corrective action",
                          "Retest evidence"], [
    ["4 branch agents got no address", "show ip dhcp pool: 9 of 14 usable", "Pool excluded 5 addresses for 10 agents",
     "Exclude only gateway; recreate pool", "All leased"],
    ["Smart TVs would not cable", "Port list showed Port 0 only", "TV-PT has a coax port", "PC-PT stands in for TV LAN card",
     "Linked, leased"],
    ["HQ PCs 0.0.0.0 after opening file", "Health check", "DHCP asked before routers booted; no retry",
     "Fast Forward; static→DHCP", "Leased"],
    ["Agent reached SRV-2 with out ACL", "Simulation: no outbound check", "PT skips out ACL after an in ACL permit",
     "All rules inbound (101–103)", "Dropped"],
    ["ACL had no effect", "Simulation: no ACL check on port", "Binding did not reach the engine",
     "no ip access-group / ip access-group", "Dropped"],
    ["QA-PC matched deny", "Router ARP showed old address", "PC kept DHCP address after static change",
     "Power cycle the PC", "Permitted"],
    ["Davao ping failed in EIGRP fault test", "ISP route table: no .160/28", "Floating default covers only the "
     "outbound path", "Floating statics on ISP to branch /28s", "4/4 replies"],
    ["DHCPv6 hosts could not leave the LAN", "ipv6config: gateway ::", "PT host takes no gateway from the RA",
     "IPv6 gateway FE80::1 on every host", "4/4 IPv6 replies"],
    ["Branch PCs on SLAAC after 3-tier re-cabling", "show run | include managed: empty; DHCPv6 lease unused",
     "PT drops ipv6 nd managed-config-flag when a link is deleted", "M flag re-entered on R-CLARK, R-DAVAO Gi0/0–0/1; "
     "ipv6config /renew", "63 DHCPv6 leases; T-21 to T-25 pass"],
    ["IT-PC SSH over IPv6 closed", "Removed each VTY ACL in turn", "PT applies IPv4 access-class 10 to IPv6 too",
     "Keep both ACLs; IT manages over IPv4", "IPv4 SSH login; others refused"]], [1900, 1800, 1900, 1900, 1000], font=8)
H2("4.10 Implementation Summary")
P(f"Table {nt()} states what is done and what is still pending.")
T("Requirement status", ["Requirement", "Status"], [
    ["Three buildings ≥ 1,000 sqm (Luzon, Visayas, Mindanao)", "Done (conceptual plates)"],
    ["Five plans with cost analysis (HQ)", "Done"],
    ["Budget", f"Done: {peso(GRAND)}"],
    ["VLSM", "Done, verified on all interfaces"],
    ["Static, RIPv2, EIGRP, redistribution", "Done, routing tables verified"],
    ["Interbuilding through ISP in Cebu", "Done in tulay_network.pkt; Multiuser join documented"],
    ["DHCP, DNS, web, SSH, ACLs", "Done, tested"],
    ["Floating static routes", f"Done, failover tested (T-{len(TESTS) - 2:02d} to T-{len(TESTS):02d})"],
    ["IPv6 dual stack, stateful DHCPv6, IPv6 ACLs", f"Done, tested (T-{T6[0]:02d} to T-{T6[1]:02d})"],
    ["3-tier at all 3 sites; wall jack → patch panel → access → distribution switch",
     "Done in all 4 .pkt files; no PC on a distribution switch; T-01 to T-17 and T-21 to T-25 rerun and passed"],
    ["Physical workspace per building",
     f"Done and verified across all 4 .pkt files: renamed hierarchy, scaled backgrounds, separate MDF/IDF/CAB "
     f"closets (crash-free MDF), branch transfer in tulay_network.pkt, strict 90° orthogonal corridor cable-tray "
     f"routing (max routed copper run 25.0 m), Enable Cable Length Effects ON (Clark 98/98, Cebu HQ 294/294, "
     f"Davao 98/98, tulay_network.pkt 494/494 ports UP; 70/70 IPv4 & 69/70 IPv6 leases; 23/23 live tests PASS), "
     f"and all live §4.2–§4.8 & Appendix F screenshots embedded"]],
  [5200, 3800], font=9)

# ---------------------------------------------------------------- Chapter 5
H1("CHAPTER 5: CONCLUSIONS AND RECOMMENDATIONS")
H2("5.1 Summary of the Proposed Project")
P(f"Tulay Contact Solutions links an HQ in Cebu IT Park and branches in Clark and Davao through ISP-CEBU. The HQ has "
  f"full floor, furniture, electrical, lighting and cabling plans costing {peso(GRAND)}, under the client target. One "
  "/24 block, three routing methods and four ACLs were built and tested in Packet Tracer; IPv6 with stateful DHCPv6 "
  "is built and tested too. All three sites are three-tier, with every PC on a wall jack → patch panel → access "
  "switch path.")
H2("5.2 Conclusions Based on the Objectives")
P(f"Table {nt()} ties each specific objective to its evidence.")
T("Objectives", ["Objective", "Result", "Evidence"], [
    ["1 Three buildings ≥ 1,000 sqm", "Achieved", "§1.6, §3.3"],
    ["2 Five engineering plans (HQ)", "Achieved", "Sheets A-1 to C-2"],
    ["3 Justified budget", "Achieved", "§3.15, Appendix D"],
    ["4 VLSM IPv4 + IPv6, DHCP/DHCPv6", "Achieved", f"§3.12, §4.6, T-{T6[0]:02d}"],
    ["5 Static (standard, default, floating), routing, redistribution", "Achieved", "§4.7 route tables"],
    ["6 Interbuilding testing", "Achieved", "§4.8, T-01 to T-09"],
    ["7 Security (ACLs)", "Achieved", f"§4.8, T-10 to T-17, T-{T6[1] - 1:02d} to T-{T6[1]:02d}"]],
  [3600, 1600, 3800], font=9)
H2("5.3 Technical and Financial Feasibility")
SEATS = HQ_USERS + HQ_FUTURE
P(f"Technically feasible: every link is under 45 m, every panel is within rating, all {len(LUX)} rooms meet their lux "
  f"target, and all IPv4 tests (T-01 to T-{len(TESTS):02d}) and IPv6 tests (T-{T6[0]:02d} to T-{T6[1]:02d}) passed. "
  f"Table {nt()} compares the cost with the client target.")
T("Proposed budget vs client target (Cebu HQ)", ["Item", "Amount (PHP)"], [
    ["Client target budget", peso(TARGET)],
    ["Proposed grand total (§3.15, with 10 % contingency)", peso(GRAND)],
    ["Under target by", f"{peso(TARGET - GRAND)} ({(TARGET - GRAND) / TARGET:.1%})"],
    [f"Cost per seat ({HQ_USERS} users + {HQ_FUTURE} future seats)", peso(GRAND / SEATS)]], [6200, 2800], right=[1])
P("The proposal fits the target, with a thin margin for quotation changes; branches reuse the same plate and plans.")
H2("5.4 Recommendations for Improvement")
B(["VLANs and trunking, once covered, to move Wi-Fi off the server LAN.",
   "A second ISP link or 4G backup for each site; UPS for every rack.",
   "SSH version 2 with AAA instead of local passwords; regular config backups.",
   "Certify every link and keep the TIA-606 labels and drop schedule up to date.",
   "Occupancy sensors and daylight zoning for lighting energy."])
H2("5.5 Future Expansion and Maintenance")
P(f"Table {nt()} lists the spare capacity left for growth.")
T("Spare capacity", ["Resource", "Spare"], [
    ["Seats", "HQ: 10-seat future pod, addressed from the .64/27; branches: seats beyond 3 per /28 take the .224/27"],
    ["Addresses", "192.168.50.204/30, .208/28, .224/27 unused; IPv6 /48 leaves 65,526 spare /64s"],
    ["Switch ports", "Access (24 Fa each, uplink on Gi0/1): SW-PRD 11, SW-TRN 13, SW-QC 19, SW-OFC 17; SW-CORE 13; "
     "each branch SW-AGENTS 14, SW-STAFF 19"],
    ["Patch panel / circuits", "Cabinet patch panels 9+ free ports each; panel PP 2 spare breakers"],
    ["Maintenance", "Yearly link test, quarterly config backup, UPS battery check"]], [2600, 6400], font=9)

# ---------------------------------------------------------------- References
H1("REFERENCES")
blocks.append({"t": "refs", "items": [
    "Cisco Networking Academy. (2020a). *Introduction to networks companion guide (CCNAv7)*. Cisco Press.",
    "Cisco Networking Academy. (2020b). *Switching, routing, and wireless essentials companion guide (CCNAv7)*. Cisco Press.",
    "Cisco Networking Academy. (2020c). *Enterprise networking, security, and automation companion guide (CCNAv7)*. Cisco Press.",
    "Cisco Systems. (2026). *Cisco Packet Tracer* (Version 9.0.1) [Computer software]. https://www.netacad.com/cisco-packet-tracer",
    "DiLaura, D. L., Houser, K. W., Mistrick, R. G., & Steffy, G. R. (2011). *The lighting handbook: Reference and application* (10th ed.). Illuminating Engineering Society of North America.",
    "Droms, R. (1997). *Dynamic host configuration protocol* (RFC 2131). Internet Engineering Task Force. https://doi.org/10.17487/RFC2131",
    "European Committee for Standardization. (2021). *Light and lighting: Lighting of work places: Part 1: Indoor work places* (EN 12464-1:2021).",
    "Fuller, V., & Li, T. (2006). *Classless inter-domain routing (CIDR): The Internet address assignment and aggregation plan* (RFC 4632). Internet Engineering Task Force. https://doi.org/10.17487/RFC4632",
    "Hinden, R., & Deering, S. (2006). *IP version 6 addressing architecture* (RFC 4291). Internet Engineering Task Force. https://doi.org/10.17487/RFC4291",
    "Institute of Integrated Electrical Engineers of the Philippines. (2017). *Philippine electrical code, part 1* (2017 ed.).",
    "Malkin, G. (1998). *RIP version 2* (RFC 2453). Internet Engineering Task Force. https://doi.org/10.17487/RFC2453",
    "Malkin, G., & Minnear, R. (1997). *RIPng for IPv6* (RFC 2080). Internet Engineering Task Force. https://doi.org/10.17487/RFC2080",
    "Mrugalski, T., Siodelski, M., Volz, B., Yourtchenko, A., Richardson, M., Jiang, S., Lemon, T., & Winters, T. (2018). *Dynamic host configuration protocol for IPv6 (DHCPv6)* (RFC 8415). Internet Engineering Task Force. https://doi.org/10.17487/RFC8415",
    "Natural Earth. (n.d.). *Admin 0 – countries, 1:50m* [Data set]. https://www.naturalearthdata.com/",
    "Neufert, E., & Neufert, P. (2012). *Architects' data* (4th ed.). Wiley-Blackwell.",
    "Odom, W. (2020). *CCNA 200-301 official cert guide, volume 2*. Cisco Press.",
    "Presidential Decree No. 1096. (1977). National building code of the Philippines.",
    "Rekhter, Y., Moskowitz, B., Karrenberg, D., de Groot, G. J., & Lear, E. (1996). *Address allocation for private internets* (RFC 1918). Internet Engineering Task Force. https://doi.org/10.17487/RFC1918",
    "Republic Act No. 9514. (2008). Fire code of the Philippines of 2008.",
    "Savage, D., Ng, J., Moore, S., Slice, D., Paluch, P., & White, R. (2016). *Cisco's enhanced interior gateway routing protocol (EIGRP)* (RFC 7868). Internet Engineering Task Force. https://doi.org/10.17487/RFC7868",
    "Telecommunications Industry Association. (2017). *Administration standard for telecommunications infrastructure* (ANSI/TIA-606-C).",
    "Telecommunications Industry Association. (2018). *Balanced twisted-pair telecommunications cabling and components standard* (ANSI/TIA-568.2-D).",
    "Telecommunications Industry Association. (2019a). *Generic telecommunications bonding and grounding (earthing) for customer premises* (ANSI/TIA-607-D).",
    "Telecommunications Industry Association. (2019b). *Telecommunications pathways and spaces* (ANSI/TIA-569-E).",
    "Telecommunications Industry Association. (2020). *Commercial building telecommunications infrastructure standard* (ANSI/TIA-568.1-E)."]})

# ---------------------------------------------------------------- Appendices
H1("APPENDICES")
H2("Appendix A: Original Floor Plans and Sources")
P(f"All three buildings use one conceptual 40 × 26 m floor plate drawn by the group; Figure {nf()} is the original "
  "bare shell (Sheet A-1). No external plan was copied. Map coastline: Natural Earth (n.d.), public domain.")
F(os.path.join(SHEETS, "A-1.png"), "Sheet A-1: original floor plate (bare shell)")
H2("Appendix B: Modified Floor Plans")
P(f"Figure {nf()} is the full-size modified HQ plan (Sheet A-2). Figures {nf() + 1} to {nf() + 3} place every Packet "
  "Tracer device of Clark, Davao and the HQ at its drop on the same plate.")
F(os.path.join(SHEETS, "A-2.png"), "Sheet A-2: modified floor plan, Tulay HQ")
F(os.path.join(FIGS, "floor_clark.png"), "Building 1, Clark branch: modified plan with Packet Tracer device positions")
F(os.path.join(FIGS, "floor_davao.png"), "Building 3, Davao branch: modified plan with Packet Tracer device positions")
F(os.path.join(FIGS, "floor_hq.png"), "Building 2, Cebu HQ: device positions and drop-to-port table")
H2("Appendix C: Detailed Engineering Plans")
SHEET_LIST = (("A-3", "Sheet A-3: furniture and fixtures"), ("E-1", "Sheet E-1: power layout"),
              ("E-2", "Sheet E-2: load schedule and single-line diagram"), ("L-1", "Sheet L-1: lighting layout"),
              ("C-1", "Sheet C-1: structured cabling layout"),
              ("C-2", "Sheet C-2: MDF racks, topology and drop schedule"))
P(f"Figures {nf()} to {nf() + len(SHEET_LIST) - 1} are the full-size sheets. They are printed on tracing paper "
  "(about 1/8 illustration board) and stapled bottom to top: floor plan, electrical, lighting, structured cabling, "
  "furniture. The base plan is gray on every sheet so the layers align. Source: plans/tulay-hq-floor-plan.drawio.")
for sheet, cap in SHEET_LIST:
    F(os.path.join(SHEETS, f"{sheet}.png"), cap)
H2("Appendix D: Detailed Cost Estimates")
P(f"Tables {nt()} to {nt() + len(PLANS) - 1} itemize each plan; Table {nt() + len(PLANS)} lists the price sources and "
  f"Table {nt() + len(PLANS) + 1} the illuminance of every room.")
for plan, (secs, labor) in PLANS.items():
    rows = []
    for s, rws in secs:
        for i, q, u, c, src in rws:
            rows.append([re.sub(r"\s+", " ", i), qfmt(q), u, peso(c), peso(q * c), src_cell(src)])
    if labor:
        rows.append([f"Labor {LABOR:.0%} of materials", "", "", "", peso(TOT[plan]["labor"]), "Assumed rate"])
    rows.append(["TOTAL", "", "", "", peso(TOT[plan]["total"]), ""])
    T(f"{plan}: itemized estimate", COST_COLS, rows, COST_W, right=[1, 3, 4], bold_last=True, font=8)
T("Price sources (VAT-inclusive; confirm by quotation)", ["Code", "Source", "Date"],
  [[SCODE[s], s.replace(", Nov 2026", ""), sdate(s)] for s in SRCS], [700, 6800, 1500], font=8)
REF["LUX"] = nt()
T("Illuminance check, all rooms", ["Room", "Area", "Target lx", "Fixtures", "Achieved lx", "W"],
  [[r[0], r[1], r[2], r[3], f"{r[4]:.0f}", r[5]] for r in LUX], [3000, 1000, 1100, 1100, 1300, 1000],
  right=[1, 2, 3, 4, 5], font=8)
LIT = sum(r[1] for r in LUX)
P(f"The {len(LUX)} lit areas total {LIT:,.0f} sqm; the remaining {1040 - LIT:,.0f} sqm (1,040 − {LIT:,.0f}) is the "
  "base-building stairs and elevator, lit by the building owner, not by this plan.")
H2("Appendix E: VLSM Calculations and Addressing Worksheets")
calc = []
for r in VL:
    need = r["hosts"] if r["site"] == "WAN" else r["hosts"] + 1
    bits = 32 - r["prefix"]
    calc.append([vname(r), r["hosts"], need, f"2^{bits} − 2 = {2 ** bits - 2}", f"/{r['prefix']}",
                 r["cidr"], r["wildcard"]])
P(f"Table {nt()} shows the VLSM arithmetic: a LAN needs its hosts plus the gateway; a WAN /30 needs its two router "
  "ends.")
T("VLSM worksheet (needed addresses ≤ 2^h − 2, largest first)", ["Network", "Hosts", "Needed", "Usable", "Prefix",
                                                                  "Allocated", "Wildcard"], calc,
  [2700, 700, 800, 1500, 800, 1500, 1000], right=[1, 2], font=8)
H2("Appendix F: Network Configurations and Test Evidence")


def cfg(path):
    """A config file without its comment lines, keeping the '! ===== ROUTER =====' headers."""
    out = []
    for line in open(os.path.join(ROOT, "pt", path), encoding="utf-8").read().splitlines():
        if line.startswith("! =====") or (line.strip() and not line.lstrip().startswith("!")):
            out.append(line)
    return out


P("Base configuration on every router: hostname, enable secret, console password, local user admin, SSH (RSA 2048) "
  "with login local and transport input ssh on VTY 0–15, warning banner. The configurations below are the exact "
  "files pasted into Packet Tracer (pt/ folder); comment lines are omitted.")
P("ISP-CEBU redistribution (from pt/tulay_plan.json):")
CODE(["router rip", " version 2", " network 192.168.50.0", " no auto-summary",
      " passive-interface Serial0/0/0", " passive-interface Serial0/1/0", " default-information originate",
      " redistribute static metric 2", " redistribute eigrp 100 metric 2", " redistribute connected metric 2",
      "router eigrp 100", " network 192.168.50.200 0.0.0.3", " no auto-summary",
      " redistribute static metric 10000 100 255 1 1500", " redistribute rip metric 10000 100 255 1 1500",
      " redistribute connected metric 10000 100 255 1 1500"])
P("Branch LAN passive interfaces (pt/tulay_plan.json; IPv6 lines from pt/Tulay_IPv6.txt):")
CODE(["! R-CLARK", "router rip", " passive-interface GigabitEthernet0/0", " passive-interface GigabitEthernet0/1",
      "! R-DAVAO", "router eigrp 100", " passive-interface GigabitEthernet0/0", " passive-interface GigabitEthernet0/1",
      "ipv6 router eigrp 100", " passive-interface GigabitEthernet0/0", " passive-interface GigabitEthernet0/1"])
P("Floating static routes (pt/Tulay_Floating_Static.txt):")
CODE(cfg("Tulay_Floating_Static.txt"))
P("IPv4 ACLs, all routers (pt/Tulay_ACL.txt):")
CODE(cfg("Tulay_ACL.txt"))
P("IPv6, DHCPv6, RIPng and EIGRP for IPv6 (pt/Tulay_IPv6.txt):")
CODE(cfg("Tulay_IPv6.txt"))
P("IPv6 ACLs (pt/Tulay_IPv6_ACL.txt):")
CODE(cfg("Tulay_IPv6_ACL.txt"))
CAPS = sorted(f for f in os.listdir(CLI) if f.endswith(".txt")) if os.path.isdir(CLI) else []
if CAPS:
    P("Show-command output captured from tulay_network.pkt (text, redacted):")
    for f in CAPS:
        CODE(redact_cli_lines(open(os.path.join(CLI, f), encoding="utf-8").read().rstrip().splitlines()))
F_SHOT("fig_appf_acl_drop_branch_ping.png",
       "Packet Tracer 9.0.1 live evidence of T-13 ACL 101 drop (AGENT-PC1 to SRV-2), T-14 ACL 103 drop, "
       "and branch PC inter-site ping verification")
H2("Appendix G: Group Task Assignments and Contribution Record")
P(f"Table {nt()} records each member's completed work for {GROUP}.")
T("Contribution record", ["Member", "Task", "Work completed"], [
    ["Marianito Roble", "Documentation lead",
     "Report architecture, editing, formatting, figure/table integration, and final document assembly"],
    ["Marchen Viterbo", "Research, floor plans",
     "Requirements and BPO profile; Sheets A-1, A-2; room program; Chapters 1–2 and references"],
    ["Andre Merkel Sepe", "Furniture, electrical",
     "Sheets A-3, E-1, E-2; schedule of loads, panel and feeder sizing; furniture and electrical costs"],
    ["Armanpreet Talwar", "Lighting, budget",
     "Sheet L-1; lumen-method check of 24 rooms; lighting cost; consolidated budget and price sources"],
    ["Francis RJ Velasco", "Structured cabling, physical workspace",
     "Sheets C-1, C-2; MDF/IDF/cabinet layout, drop and backbone schedules; 3-tier HQ with patch panels in Packet "
     "Tracer; physical workspace placement"],
    [f"All members ({GROUP})", "VLSM, IPv6, routing, ACLs, Packet Tracer build and tests",
     "VLSM and IPv6 plans; static, RIPv2, EIGRP, floating routes and redistribution; DHCP/DHCPv6; IPv4/IPv6 ACLs; "
     "all 4 .pkt files; live tests T-01 to T-25"]], [2000, 2600, 4400], font=9)

# fill forward references (a table numbered after the text that cites it)
for b in blocks:
    for key in ("text",):
        if key in b and "⟦" in b[key]:
            for k, v in REF.items():
                b[key] = b[key].replace(f"⟦{k}⟧", str(v))

with open(os.path.join(REP, "report.json"), "w", encoding="utf-8") as f:
    json.dump(blocks, f, ensure_ascii=False, indent=0)
print("blocks", len(blocks), "tables", NUM["table"], "figures", NUM["figure"], "->", os.path.join(REP, "report.json"))
