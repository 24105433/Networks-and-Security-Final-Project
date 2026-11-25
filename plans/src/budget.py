"""Builds plans/tulay-hq-budget.xlsx from the plan BOQs (run floorplan_gen.py first).

Run (needs openpyxl, installed per-user):  py plans/src/budget.py
Quantities come from the drawings; unit prices are PHP, VAT-inclusive estimates, Nov 2026.
Edit the blue unit-cost cells in Excel; every subtotal and total is a formula.
"""
import csv
import os
import sys
from collections import defaultdict

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
PLANS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import floorplan_gen as fp  # noqa: E402

EST = "Estimate, PH retail (Wilcon / CW Home Depot / Lazada), Nov 2026 — verify by quote"
S_CAT6 = "netcodex.ph Prolink Cat6 305 m ₱3,795; ph.rs-online.com ₱18.6k–27.7k; mid-range brand assumed"
S_THHN = "Phelps Dodge price list 2021: 3.5 mm² ₱33/m (scribd.com); +15 % escalation to 2026"
S_CASS3 = "Midea PH 3TR inverter cassette MSRP ₱132,695 (midea.com/ph); Daikin SRP ₱116,900"
S_CASS2 = "Midea PH 2TR inverter cassette listing (midea.com/ph); estimate"
S_LED = "ph.rs-online.com: ARC 36 W 600×600 ₱1,822.60; PowerLED 40 W ₱4,614 at 50+ units"
S_2960 = "Resellers USD 509–1,544 (ormsystems.com, directmacro.com) × ₱58/USD, refurbished grade"
S_CISCO = "Reseller/refurbished pricing in USD × ₱58/USD; estimate — verify with Cisco partner"

BYOD = "Not purchased: user/visitor-owned laptops (PT: CONF-LT1/2 table drops, WIFI-LT1/2 Wi-Fi)"
# HQ end devices: 31 desktops = 10 agents, 2 TL, QA, recording station, 10 trainees, trainer, IT PC, IT test bench,
# ops manager, HR, clinic, reception (one per wired PC drop)
END_DEVICES = [("Desktop PC bundle: i5, 16 GB RAM, 512 GB SSD, 24-in monitor, keyboard, mouse", 31, "pc", 35000, EST),
               ("USB noise-cancelling headset (agents + team leaders)", 12, "pc", 2500, EST),
               ("Laptop (conference table drops, Wi-Fi clients)", 4, "pc", 0, BYOD)]

# ------------------------------------------------------------------ unit prices (PHP)
# BOQ item text (prefix match) -> (unit price, source)
PRICES = {
    # electrical
    "Duplex convenience outlet": (350, EST), "Floor box with duplex outlet": (3500, EST),
    "Extra duplex receptacle": (450, EST), "GFCI duplex outlet": (1800, EST),
    "Dedicated outlet": (650, EST), "Special purpose outlet": (1500, EST),
    "Future pod floor box": (2500, EST), "Circuit breaker 15AT": (900, EST), "Circuit breaker 20AT": (950, EST),
    "Circuit breaker 30AT": (1050, EST), "Main distribution panel MDP": (120000, EST),
    "Panelboard LP": (18000, EST), "Panelboard PP": (28000, EST), "Panelboard ACP": (38000, EST),
    "THHN Cu wire 3.5 mm²": (38, S_THHN), "THHN Cu wire 5.5 mm²": (58, S_THHN),
    "THHN Cu wire 2.0 mm²": (24, S_THHN), "PVC conduit 20 mm": (45, EST),
    "Feeder MDP→LP": (410, EST), "Feeder MDP→PP": (860, EST), "Feeder MDP→ACP": (1380, EST),   # 3-30 + 1-8.0G = 98 mm² vs 128 mm² before (₱1,800 × 98/128)
    "Service feeder": (3300, EST),   # 3-80 + 1-14G mm² THHN per metre
    # lighting
    "LED panel 600×600": (1800, S_LED), "Emergency light": (1800, EST), "Exit sign": (1500, EST),
    "Switch, 1-gang": (180, EST), "Switch, 2-gang": (260, EST), "Dimmer switch": (1200, EST),
    "Time switch": (3500, EST), "Octagonal junction box": (45, EST), "Utility box for switches": (40, EST),
    # cabling & network
    "Cat6 U/UTP cable": (6000, S_CAT6), "Cat6 RJ45 keystone jack": (180, EST),
    "Faceplate 1-port": (90, EST), "Floor-box data insert": (250, EST), "Surface/ceiling mount box": (150, EST),
    "Patch panel 48-port": (6500, EST), "Patch panel 24-port": (3500, EST),
    "Cat6 patch cord 1 m": (120, EST), "Cat6 patch cord 3 m": (180, EST), "Horizontal cable manager": (1200, EST),
    "42U floor-standing rack": (35000, EST), "Wire-basket cable tray": (650, EST),
    "Velcro ties, labels": (5000, EST), "Router Cisco ISR 4331": (120000, S_CISCO),
    "Core PoE switch SW-CORE": (110000, S_CISCO), "Access switch Cisco Catalyst 2960": (45000, S_2960),
    "Distribution switch Cisco Catalyst 2960": (45000, S_2960),
    "Wall-mount cabinet 12U": (9500, EST), "Wall-mount cabinet 9U": (7000, EST),
    "UPS 1 kVA": (7500, EST), "Backbone link termination": (800, EST),
    "Telecom main grounding busbar": (6500, EST), "Telecom grounding busbar": (3500, EST),
    "Bonding conductor 14 mm²": (180, EST),
    "Wi-Fi access point": (28000, S_CISCO), "Server, 1U": (120000, EST), "Server, 2U": (220000, EST),
    "KVM switch": (45000, EST), "UPS 3 kVA": (80000, EST), "PDU 8-outlet": (6500, EST),
    "Termination, labeling": (600, EST),
    "Desktop PC": (35000, EST), "USB noise-cancelling headset": (2500, EST),
}
FURN_PRICES = {
    "F1": 12000, "F2": 4500, "F3": 8000, "F4": 4500, "F5": 8000, "F6": 45000, "F7": 3800, "F8": 7500,
    "F9": 1800, "F10": 9500, "F11": 3500, "F12": 6500, "F13": 4500, "F14": 1200, "F15": 75000, "F16": 18000,
    "F17": 45000, "F18": 22000, "F19": 8500, "F20": 4500, "F21": 9500, "F22": 7500, "F23": 4500, "F24": 28000,
    "F25": 45000, "F26": 85000, "F27": 8500, "F28": 18000, "F29": 6500, "F30": 0, "F31": 2800, "F32": 6500,
    "F33": 1500, "F34": 6500, "AC-1": 125000, "AC-2": 95000, "AC-3": 55000, "AC-4": 45000, "AC-5": 35000, "AC-6": 28000,
}
FURN_SRC = {"AC-1": S_CASS3, "AC-2": S_CASS2, "F30": "Costed under Cabling & Network (racks)"}
UNITS = {"F15": "lot", "F17": "lot", "F25": "set"}


def price(item):
    for k, v in PRICES.items():
        if item.startswith(k):
            return v
    raise KeyError(item)


def read(name):
    with open(os.path.join(PLANS, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ------------------------------------------------------------------ fit-out quantities
def partition_length():
    """Length of new partitions (m): fit-out room edges, minus exterior walls and existing core walls."""
    lines = defaultdict(list)
    for r in fp.FITOUT:
        _, _, x0, y0, x1, y1 = r
        for orient, c, a, b in (("H", y0, x0, x1), ("H", y1, x0, x1), ("V", x0, y0, y1), ("V", x1, y0, y1)):
            if (orient == "H" and c in (0, fp.H)) or (orient == "V" and c in (0, fp.W)):
                continue
            lines[(orient, c)].append((a, b))
    core = defaultdict(list)
    for r in fp.CORE:
        _, _, x0, y0, x1, y1 = r
        for orient, c, a, b in (("H", y0, x0, x1), ("H", y1, x0, x1), ("V", x0, y0, y1), ("V", x1, y0, y1)):
            core[(orient, c)].append((a, b))
    total = 0.0
    for key, ivs in lines.items():
        cells = set()
        for a, b in ivs:  # 0.5 m resolution is enough for this grid
            cells |= {round(a + 0.5 * i, 1) for i in range(int(round((b - a) / 0.5)))}
        for a, b in core.get(key, []):
            cells -= {round(a + 0.5 * i, 1) for i in range(int(round((b - a) / 0.5)))}
        total += 0.5 * len(cells)
    return total


def fitout_rows():
    length = partition_length()
    height = 2.7
    singles = sum(1 for _, w, _, _ in fp.FITOUT_DOORS if w < 1.2)
    doubles = sum(1 for _, w, _, _ in fp.FITOUT_DOORS if w >= 1.2) - 1  # reception door is glass
    core_area = sum(fp.area(r) for r in fp.CORE)
    fit_area = fp.W * fp.H - core_area
    return [
        (f"Gypsum board partition on metal studs, both faces, painted, {height} m high "
         f"({length:.1f} m run)", round(length * height, 1), "m²", 1500, EST),
        ("Solid-core flush door 0.9 m with frame, lockset, closer", singles, "set", 12000, EST),
        ("Double door 1.8 m with frame and hardware", doubles, "set", 24000, EST),
        ("Frameless glass double door, reception (with access-control lock)", 1, "set", 45000, EST),
        ("Suspended acoustic ceiling, 600×600 mineral fiber on T-grid (fit-out area)", fit_area, "m²", 850, EST),
        ("Vinyl plank / SPC flooring, installed (fit-out area)", fit_area, "m²", 650, EST),
        ("Room ID and safety signage", len(fp.FITOUT) + len(fp.CORE), "pc", 800, EST),
    ], dict(length=length, fit_area=fit_area, core_area=core_area)


# ------------------------------------------------------------------ workbook
FONT = "Arial"
HDR = PatternFill("solid", fgColor="1F3864")
SUB = PatternFill("solid", fgColor="D9E1F2")
YEL = PatternFill("solid", fgColor="FFFF00")
thin = Side(style="thin", color="A6A6A6")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
PHP = '₱#,##0;(₱#,##0);"-"'
QTY = '#,##0.##;(#,##0.##);"-"'
COLS = ["Item / specification", "Quantity", "Unit", "Unit cost (PHP)", "Subtotal (PHP)", "Price source / date"]
WIDTHS = [62, 11, 8, 15, 16, 70]


def header(ws, title, note):
    ws["A1"] = title
    ws["A1"].font = Font(name=FONT, size=14, bold=True)
    ws["A2"] = note
    ws["A2"].font = Font(name=FONT, size=9, italic=True, color="595959")
    for i, (c, w) in enumerate(zip(COLS, WIDTHS), 1):
        cell = ws.cell(row=4, column=i, value=c)
        cell.font = Font(name=FONT, bold=True, color="FFFFFF")
        cell.fill = HDR
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BOX
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A5"
    return 5


def item_row(ws, r, item, qty, unit, cost, src):
    ws.cell(row=r, column=1, value=item)
    ws.cell(row=r, column=2, value=qty).number_format = QTY
    ws.cell(row=r, column=3, value=unit)
    c = ws.cell(row=r, column=4, value=cost)
    c.number_format = PHP
    c.font = Font(name=FONT, color="0000FF")
    ws.cell(row=r, column=5, value=f"=B{r}*D{r}").number_format = PHP
    ws.cell(row=r, column=6, value=src)
    for col in range(1, 7):
        cell = ws.cell(row=r, column=col)
        cell.border = BOX
        if col != 4:
            cell.font = Font(name=FONT, color="000000")
        cell.alignment = Alignment(vertical="top", wrap_text=col in (1, 6))
    return r + 1


def section(ws, r, text):
    ws.cell(row=r, column=1, value=text).font = Font(name=FONT, bold=True)
    for col in range(1, 7):
        ws.cell(row=r, column=col).fill = SUB
        ws.cell(row=r, column=col).border = BOX
    return r + 1


def total_row(ws, r, label, formula):
    ws.cell(row=r, column=1, value=label).font = Font(name=FONT, bold=True)
    c = ws.cell(row=r, column=5, value=formula)
    c.number_format = PHP
    c.font = Font(name=FONT, bold=True)
    for col in range(1, 7):
        ws.cell(row=r, column=col).border = BOX
    return r


def labor_row(ws, r, label, rate_cell, first, last, note):
    ws.cell(row=r, column=1, value=label)
    ws.cell(row=r, column=2, value=1).number_format = QTY
    ws.cell(row=r, column=3, value="lot")
    c = ws.cell(row=r, column=4, value=f"=SUM(E{first}:E{last})*{rate_cell}")
    c.number_format = PHP
    ws.cell(row=r, column=5, value=f"=B{r}*D{r}").number_format = PHP
    ws.cell(row=r, column=6, value=note)
    for col in range(1, 7):
        ws.cell(row=r, column=col).border = BOX
        ws.cell(row=r, column=col).font = Font(name=FONT)
        ws.cell(row=r, column=col).alignment = Alignment(vertical="top", wrap_text=col in (1, 6))
    return r + 1


def boq_sheet(wb, name, title, note, rows_by_section, labor=None):
    """rows_by_section: [(section title, [(item, qty, unit, cost, src), ...]), ...]"""
    ws = wb.create_sheet(name)
    r = header(ws, title, note)
    first = r
    expected = 0.0
    for sec, rows in rows_by_section:
        r = section(ws, r, sec)
        for item, qty, unit, cost, src in rows:
            r = item_row(ws, r, item, qty, unit, cost, src)
            expected += float(qty) * cost
    last = r - 1
    if labor:
        label, rate_ref, rate, note2 = labor
        r = section(ws, r, "Labor")
        r = labor_row(ws, r, label, rate_ref, first, last, note2)
        expected *= 1 + rate
    tot = total_row(ws, r, f"TOTAL — {title}", f"=SUM(E{first}:E{r - 1})")
    for col in range(1, 7):
        ws.cell(row=tot, column=col).fill = SUB
    return ws, tot, expected


def grp(boq, g):
    return [r for r in boq if r.get("group") == g]


def to_rows(boq, skip=()):
    out = []
    for row in boq:
        if any(row["item"].startswith(s) for s in skip):
            continue
        cost, src = price(row["item"])
        out.append((row["item"], float(row["qty"]), row["unit"], cost, src))
    return out


def main():
    elec = read("electrical_boq.csv")
    light = read("lighting_boq.csv")
    cab = read("cabling_boq.csv")
    furn = read("furniture_schedule.csv")
    fit, geo = fitout_rows()

    wb = Workbook()
    summary = wb.active
    summary.title = "Summary"
    # assumptions on the summary sheet (yellow = key inputs)
    summary["A1"] = "TULAY CONTACT SOLUTIONS, INC. — CEBU HQ · PROPOSED STRUCTURED CABLING PLAN · BUDGET"
    summary["A1"].font = Font(name=FONT, size=14, bold=True)
    summary["A2"] = ("PHP, VAT-inclusive estimates as of Nov 2026. Quantities come from the drawings "
                     "(plans/tulay-hq-floor-plan.drawio). Edit blue unit costs and yellow assumptions only.")
    summary["A2"].font = Font(name=FONT, size=9, italic=True, color="595959")
    summary["A4"], summary["B4"] = "Electrical & lighting labor (% of materials)", 0.35
    summary["A5"], summary["B5"] = "Contingency (% of total)", 0.10
    for ref in ("B4", "B5"):
        summary[ref].number_format = "0.0%"
        summary[ref].fill = YEL
        summary[ref].font = Font(name=FONT, color="0000FF", bold=True)
    for ref in ("A4", "A5"):
        summary[ref].font = Font(name=FONT)
    summary.column_dimensions["A"].width = 58
    summary.column_dimensions["B"].width = 20
    summary.column_dimensions["C"].width = 60

    sheets = []
    ws, tot, e = boq_sheet(
        wb, "Floor plan (fit-out)", "Floor Plan — Fit-out", (
            f"New partitions measured from sheet A-2: {geo['length']:.1f} m run. Fit-out area = 1,040 m² gross − "
            f"{geo['core_area']:.0f} m² base-building core = {geo['fit_area']:.0f} m². Installed rates (labor "
            "included). Building shell / lease excluded."),
        [("Partitions, doors, ceiling, flooring, signage", fit)])
    sheets.append(("Floor plan (fit-out)", "Partitions, doors, ceiling, flooring, signage", ws, tot, e))

    ac_install = [("Installation, 3.0/2.0 TR cassette (piping ≤ 5 m, drain, mounting)",
                   sum(float(f["qty"]) for f in furn if f["code"] in ("AC-1", "AC-2")), "unit", 15000, EST),
                  ("Installation, wall split (piping ≤ 3 m, bracket)",
                   sum(float(f["qty"]) for f in furn if f["code"].startswith("AC-") and f["code"] not in ("AC-1", "AC-2")),
                   "unit", 6000, EST)]
    furn_rows = [(f"{f['code']} {f['item']}", float(f["qty"]), UNITS.get(f["code"], "pc"), FURN_PRICES[f["code"]],
                  FURN_SRC.get(f["code"], EST)) for f in furn if not f["code"].startswith("AC-")]
    ac_rows = [(f"{f['code']} {f['item']}", float(f["qty"]), "unit", FURN_PRICES[f["code"]], FURN_SRC.get(f["code"], EST))
               for f in furn if f["code"].startswith("AC-")]
    ws, tot, e = boq_sheet(wb, "Furniture & fixtures", "Furniture & Fixtures",
                           "Quantities from the schedule on sheet A-3 (auto-counted). AC sized ~1 TR per 25 m².",
                           [("Furniture and fixtures", furn_rows), ("Air-conditioning (inverter)", ac_rows + ac_install)])
    sheets.append(("Furniture & fixtures", "Furniture, appliances, fire extinguishers, 19 AC units", ws, tot, e))

    ws, tot, e = boq_sheet(wb, "Electrical", "Electrical (power)",
                           "Quantities from sheets E-1/E-2 (electrical_boq.csv). Wire lengths estimated from circuit routes.",
                           [("Wiring devices", to_rows(elec[:7])), ("Protection and panelboards", to_rows(elec[7:14])),
                            ("Conductors, conduit and feeders", to_rows(elec[14:]))],
                           labor=("Electrical labor (licensed electrician, supervision by PEE)", "Summary!$B$4", 0.35,
                                  "% of materials, rate on Summary!B4"))
    sheets.append(("Electrical", "Outlets, panels, breakers, wires, feeders + labor", ws, tot, e))

    ws, tot, e = boq_sheet(wb, "Lighting", "Lighting",
                           "Quantities from sheet L-1 (lighting_boq.csv): 168 LED panels, lumen method.",
                           [("Fixtures", to_rows(light[:3])), ("Switching and boxes", to_rows(light[3:9])),
                            ("Conductors and conduit", to_rows(light[9:]))],
                           labor=("Lighting installation labor", "Summary!$B$4", 0.35, "% of materials, rate on Summary!B4"))
    sheets.append(("Lighting", "LED panels, emergency/exit, switches, wiring + labor", ws, tot, e))

    end_devices = END_DEVICES
    PRICES["Desktop PC"] = (35000, EST)
    ws, tot, e = boq_sheet(wb, "Cabling & network", "Structured Cabling & Network",
                           "Quantities from sheets C-1/C-2 (cabling_boq.csv): 44 Cat6 drops, max link 41 m, MDF + 2 IDFs (3-tier).",
                           [("Passive cabling (Cat6, TIA-568)", to_rows(grp(cab, "passive"))),
                            ("Active network and server equipment", to_rows(grp(cab, "active"))),
                            ("Installation", to_rows(grp(cab, "install"))),
                            ("End devices", end_devices)])
    sheets.append(("Cabling & network", "Cat6, racks, tray, router, switches, APs, servers, UPS, PCs", ws, tot, e))

    # summary table
    r = 7
    for i, c in enumerate(["Plan", "Total (PHP)", "Covers"], 1):
        cell = summary.cell(row=r, column=i, value=c)
        cell.font = Font(name=FONT, bold=True, color="FFFFFF")
        cell.fill = HDR
        cell.border = BOX
    r += 1
    first = r
    expected = 0.0
    for name, covers, ws, tot, e in sheets:
        summary.cell(row=r, column=1, value=name).font = Font(name=FONT)
        c = summary.cell(row=r, column=2, value=f"='{name}'!E{tot}")
        c.number_format = PHP
        c.font = Font(name=FONT, color="008000")
        summary.cell(row=r, column=3, value=covers).font = Font(name=FONT)
        for col in range(1, 4):
            summary.cell(row=r, column=col).border = BOX
        expected += e
        r += 1
    last = r - 1
    rows = [("Subtotal", f"=SUM(B{first}:B{last})"), ("Contingency", f"=B{r}*$B$5"),
            ("GRAND TOTAL (excluding building)", f"=B{r}+B{r + 1}")]
    for label, formula in rows:
        summary.cell(row=r, column=1, value=label).font = Font(name=FONT, bold=True)
        c = summary.cell(row=r, column=2, value=formula)
        c.number_format = PHP
        c.font = Font(name=FONT, bold=True)
        for col in range(1, 4):
            summary.cell(row=r, column=col).border = BOX
            summary.cell(row=r, column=col).fill = SUB
        r += 1
    grand_row = r - 1
    summary.cell(row=grand_row + 1, column=1, value="Cost per m² (1,040 m² gross)").font = Font(name=FONT)
    c = summary.cell(row=grand_row + 1, column=2, value=f"=B{grand_row}/1040")
    c.number_format = PHP
    notes = [
        "LEGEND: blue = editable input (unit cost, rate); black = formula; green = link to another sheet; "
        "yellow = key assumption.",
        "EXCLUDED: building shell and lease, ISP monthly subscription, permits and professional fees, "
        "software licenses, branch sites (Clark, Davao).",
        "Prices are planning estimates; replace with supplier quotations before purchase. Sources are listed "
        "per line on each sheet.",
    ]
    for i, n in enumerate(notes):
        cell = summary.cell(row=grand_row + 3 + i, column=1, value=n)
        cell.font = Font(name=FONT, size=9, italic=True)
    wb.calculation.fullCalcOnLoad = True
    out = os.path.join(PLANS, "tulay-hq-budget.xlsx")
    wb.save(out)

    print("wrote", out)
    for name, _, _, tot, e in sheets:
        print(f"  {name:22s} ₱{e:,.0f}")
    print(f"  {'Subtotal':22s} ₱{expected:,.0f}")
    print(f"  {'Contingency 10 %':22s} ₱{expected * 0.10:,.0f}")
    print(f"  {'GRAND TOTAL':22s} ₱{expected * 1.10:,.0f}  (₱{expected * 1.10 / 1040:,.0f}/m²)")


if __name__ == "__main__":
    main()
