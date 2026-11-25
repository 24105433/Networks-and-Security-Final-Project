"""E-1 Power Layout and E-2 Load Schedule for Tulay HQ (imported by floorplan_gen.main).

System: 230 V, 3-phase (delta), 60 Hz from the building riser. Branch circuits are
230 V line-to-line (2P breakers). Loads per PEC 2017: 180 VA per general duplex
outlet, 300 VA per workstation, nameplate VA for dedicated loads and aircon.
Demand: lighting 100 %; receptacles first 10 kVA at 100 %, rest at 50 %;
aircon 100 % + 25 % of the largest unit. Verify with a licensed PEE.
"""
import csv
import math
import os
from collections import Counter, defaultdict

import floorplan_gen as fp
import furniture as fu
from floorplan_gen import X, Y, PX, FONT, TEXT

RED = "#C92A2A"
DARK = "#7F1D1D"
V = 230
SQ3V = math.sqrt(3) * V
PANEL_XY = (17.5, 11.5)  # electrical room centre (homeruns point here)

# ------------------------------------------------------------------ lighting (counts only;
# fixtures are placed on the lighting plan). 40 W LED panel, pf 0.95 -> 42 VA.
LIGHT_VA = 42
LIGHTING = [
    ("L1", "Production floor, west half", 18),
    ("L2", "Production floor, east half", 18),
    ("L3", "Training room (16) + QA room (8)", 24),
    ("L4", "Conference (12) + supply storage (3)", 15),
    ("L5", "MDF, IT, clinic, ops, HR, huddle, prayer", 23),
    ("L6", "Pantry (15) + reception (12)", 27),
    ("L7", "Lounge, sleeping quarters, lockers", 16),
    ("L8", "Corridors (18) + CRs, janitor, elec. rm (9)", 27),
]
EMERGENCY = ("L9", "Emergency lights (10) + exit signs (6)", 85)

# ------------------------------------------------------------------ receptacles
# (circuit, kind, x_m, y_m, VA). kinds: dup general duplex, ws workstation floor box,
# fb floor box, gf GFCI duplex, ded dedicated outlet
POD_X = [3.6 + 1.2 * i for i in range(5)]
OUTLETS = (
    [("R1", "ws", x, 4.0, 300) for x in POD_X] +
    [("R2", "ws", x, 4.0, 300) for x in POD_X] +
    [("R3", "ws", 4.7, 6.65, 300), ("R3", "ws", 6.9, 6.65, 300), ("R3", "dup", 0.25, 1.2, 550),
     ("R3", "dup", 9.0, 0.25, 180), ("R3", "dup", 17.75, 2.0, 180), ("R3", "dup", 17.75, 6.0, 180),
     ("R3", "dup", 11.0, 7.75, 180), ("R3", "dup", 10.0, 8.25, 180), ("R3", "dup", 12.2, 7.75, 180)] +
    [("R4", "ws", 19.6 + 1.2 * i, 3.1, 300) for i in range(5)] + [("R4", "ws", 22.0, 1.45, 300)] +
    [("R5", "ws", 19.6 + 1.2 * i, 5.1, 300) for i in range(5)] + [("R5", "dup", 22.0, 2.2, 300), ("R5", "dup", 25.75, 7.2, 180)] +
    [("R6", "dup", 27.1, 0.25, 300), ("R6", "dup", 28.9, 0.25, 300), ("R6", "dup", 26.25, 6.0, 180),
     ("R6", "dup", 29.75, 5.0, 180), ("R6", "fb", 33.5, 2.8, 180), ("R6", "fb", 33.5, 5.2, 180),
     ("R6", "dup", 33.5, 0.25, 300), ("R6", "dup", 30.25, 4.0, 180), ("R6", "dup", 36.75, 6.5, 180),
     ("R6", "dup", 30.0, 8.25, 180), ("R6", "dup", 38.5, 7.75, 180), ("R6", "dup", 29.75, 6.2, 180)] +
    [("R7", "ded", 0.25, 6.5, 1500)] +
    [("R8", "dup", 26.75, 11.3, 300), ("R8", "dup", 25.0, 12.75, 180), ("R8", "dup", 23.25, 14.3, 300),
     ("R8", "dup", 26.0, 15.75, 180), ("R8", "dup", 29.8, 12.75, 300), ("R8", "dup", 27.25, 10.8, 180),
     ("R8", "dup", 25.2, 12.75, 180)] +
    [("R9", "dup", 29.8, 13.25, 300), ("R9", "dup", 27.25, 15.2, 180), ("R9", "dup", 34.75, 12.5, 300),
     ("R9", "dup", 31.25, 11.6, 180), ("R9", "dup", 31.25, 14.2, 200), ("R9", "dup", 34.0, 15.75, 180)] +
    [("R10", "ded", 20.7, 12.0, 3000)] +
    [("R11", "dup", 22.75, 11.0, 180), ("R11", "dup", 19.25, 14.5, 180), ("R11", "dup", 17.5, 12.75, 180)] +
    [("R12", "ded", 0.25, 25.2, 300)] +
    [("R13", "ded", 0.25, 22.3, 1200)] +
    [("R14", "gf", 0.25, 19.5, 180), ("R14", "gf", 0.25, 21.5, 180), ("R14", "gf", 0.25, 23.0, 180),
     ("R14", "dup", 6.0, 25.75, 180), ("R14", "dup", 11.75, 23.0, 180), ("R14", "dup", 3.0, 18.25, 180),
     ("R14", "dup", 11.75, 19.0, 550), ("R14", "dup", 8.5, 17.75, 180)] +
    [("R15", "fb", 16.2, 21.35, 300), ("R15", "fb", 17.8, 21.35, 300), ("R15", "dup", 12.25, 24.5, 180),
     ("R15", "dup", 21.75, 22.0, 180), ("R15", "dup", 27.75, 21.0, 300), ("R15", "dup", 22.25, 24.5, 180),
     ("R15", "dup", 25.0, 25.75, 180), ("R15", "dup", 26.5, 17.75, 180)] +
    [("R16", "dup", 28.25, 19.5, 180), ("R16", "dup", 33.75, 19.5, 180), ("R16", "dup", 34.25, 23.0, 180)]
)
RECEPT_DESC = {
    "R1": "Workstations, pod north row (5)", "R2": "Workstations, pod south row (5)",
    "R3": "Production: TL desks, general, corridor, CAB-P", "R4": "Training row 1 + trainer desk",
    "R5": "Training row 2, projector, CAB-T", "R6": "QA, conference, storage, corridor, IDF-1",
    "R7": "Copier (dedicated)", "R8": "IT office, IDF-2, clinic, ops manager",
    "R9": "HR, huddle, prayer/lactation", "R10": "MDF rack UPS 3 kVA (dedicated)",
    "R11": "MDF + elec. room general", "R12": "Pantry refrigerator (dedicated)",
    "R13": "Pantry microwave (dedicated)", "R14": "Pantry GFCI, general, water disp., corridor",
    "R15": "Reception, lounge, corridor", "R16": "Sleeping quarters + lockers",
}
FUTURE_POD = [(10.6 + 1.2 * i, 4.0) for i in range(5)]

# ------------------------------------------------------------------ aircon special outlets
AC_VA = {"AC-1": 3600, "AC-2": 2400, "AC-3": 2200, "AC-4": 1800, "AC-5": 1200, "AC-6": 900}
SPO = [
    ("A1", "AC-1", 6.8, 1.7, "Production floor (W)"), ("A2", "AC-1", 13.8, 1.7, "Production floor (E)"),
    ("A3", "AC-1", 22.8, 6.9, "Training room"), ("A4", "AC-1", 35.4, 2.05, "Conference room"),
    ("A5", "AC-1", 17.8, 24.0, "Reception & lobby"), ("A6", "AC-2", 4.3, 22.4, "Pantry (W)"),
    ("A7", "AC-2", 10.3, 22.4, "Pantry (E)"), ("A8", "AC-3", 25.9, 18.35, "Lounge"),
    ("A9", "AC-4", 26.3, 2.6, "QA room"), ("A10", "AC-4", 21.3, 15.45, "MDF / server room"),
    ("A11", "AC-4", 39.0, 18.35, "Locker room"), ("A12", "AC-5", 30.3, 24.9, "Sleeping qtrs (M)"),
    ("A13", "AC-5", 33.3, 24.9, "Sleeping qtrs (F)"), ("A14", "AC-6", 23.3, 10.75, "IT office"),
    ("A15", "AC-6", 26.6, 14.3, "Clinic"), ("A16", "AC-6", 30.5, 11.4, "Ops manager"),
    ("A17", "AC-6", 30.5, 14.35, "HR / admin"), ("A18", "AC-6", 32.4, 12.75, "Huddle room"),
    ("A19", "AC-6", 34.5, 14.35, "Prayer / lactation"),
]

# ------------------------------------------------------------------ sizing tables
STD_BREAKERS = [15, 20, 30, 40, 50, 60, 70, 80, 100, 125, 150, 175, 200, 225, 250, 300]
WIRE_AMP = [(2.0, 20), (3.5, 25), (5.5, 35), (8.0, 50), (14, 65), (22, 85), (30, 115), (38, 130),
            (50, 150), (60, 175), (80, 200), (100, 230)]  # THHN Cu 75 C (approx. PEC 3.10.1.16)
EGC = [(15, 2.0), (20, 3.5), (60, 5.5), (100, 8.0), (200, 14), (300, 22)]  # PEC 2.50.6.13 (approx.)
CONDUIT = [(5.5, 20), (8.0, 25), (14, 32), (38, 40), (80, 50), (100, 63)]


def pick(table, value):
    for k, v in table:
        if value <= k:
            return v
    return table[-1][1]


def breaker_for(amps):
    return next(b for b in STD_BREAKERS if b >= amps)


def wire_for(breaker):
    return next(w for w, a in WIRE_AMP if a >= breaker)


def egc_for(breaker):
    return next(g for b, g in EGC if breaker <= b)


def g(n):
    return f"{n:.1f}" if n < 10 else f"{n:g}"


class Circuit:
    def __init__(self, panel, cid, desc, va, at, wire):
        self.panel, self.cid, self.desc, self.va, self.at, self.wire = panel, cid, desc, va, at, wire
        self.phase = ""

    @property
    def amps(self):
        return self.va / V

    @property
    def wire_txt(self):
        if not self.va and self.desc.startswith("Spare"):
            return "—"
        return f"2-{g(self.wire)} + {g(self.wire if self.wire <= 3.5 else 3.5)}G"


def build_circuits():
    lp = [Circuit("LP", c, d, n * LIGHT_VA, 15, 2.0) for c, d, n in LIGHTING]
    lp.append(Circuit("LP", EMERGENCY[0], EMERGENCY[1], EMERGENCY[2], 15, 2.0))
    lp.append(Circuit("LP", "LS", "Spare", 0, 15, 2.0))
    va = defaultdict(int)
    for c, _, _, _, w in OUTLETS:
        va[c] += w
    pp = [Circuit("PP", c, RECEPT_DESC[c], va[c], 20, 3.5) for c in RECEPT_DESC]
    pp += [Circuit("PP", "SP1", "Spare (future pod, roughed-in)", 0, 20, 3.5),
           Circuit("PP", "SP2", "Spare (future pod, roughed-in)", 0, 20, 3.5)]
    acp = []
    for c, tag, _, _, room in SPO:
        w = AC_VA[tag]
        at = 30 if w > 2400 else 20
        acp.append(Circuit("ACP", c, f"{tag} {fu.AC_DESC[tag]} · {room}", w, at, 5.5 if at == 30 else 3.5))
    acp.append(Circuit("ACP", "AS", "Spare", 0, 30, 5.5))
    for panel in (lp, pp, acp):  # balance 1-phase 230 V loads across the delta phase pairs
        load = {"AB": 0, "BC": 0, "CA": 0}
        for c in sorted(panel, key=lambda c: -c.va):
            ph = min(load, key=load.get)
            c.phase, load[ph] = ph, load[ph] + c.va
    return {"LP": lp, "PP": pp, "ACP": acp}


def panel_summary(circuits):
    lp, pp, acp = circuits["LP"], circuits["PP"], circuits["ACP"]
    s = {}
    conn = sum(c.va for c in lp)
    s["LP"] = dict(conn=conn, demand=conn, rule="Lighting at 100 %")
    conn = sum(c.va for c in pp)
    s["PP"] = dict(conn=conn, demand=min(conn, 10000) + 0.5 * max(0, conn - 10000),
                   rule="First 10 kVA at 100 %, rest at 50 %")
    conn = sum(c.va for c in acp)
    big = max(c.va for c in acp)
    s["ACP"] = dict(conn=conn, demand=conn + 0.25 * big, rule=f"100 % + 25 % of largest ({big:,} VA)")
    tot = sum(v["demand"] for v in s.values())
    s["MDP"] = dict(conn=sum(v["conn"] for v in s.values()), demand=tot, rule="Sum of panel demands")
    for v in s.values():
        v["amps"] = v["demand"] / SQ3V
    # Design current (PEC 2017): continuous lighting/receptacle feeders at 125 %; the ACP demand already holds the
    # +25 % of its largest motor load (Art. 4.30/4.40), so it is NOT multiplied by 125 % again.
    for k in ("LP", "PP"):
        s[k]["design"], s[k]["basis"] = 1.25 * s[k]["amps"], "125 % (continuous)"
    s["ACP"]["design"], s["ACP"]["basis"] = s["ACP"]["amps"], "100 % (+25 % of largest motor already in demand)"
    s["MDP"]["design"] = s["LP"]["design"] + s["PP"]["design"] + s["ACP"]["design"]
    s["MDP"]["basis"] = "sum of panel design currents"
    for k, v in s.items():
        v["at"] = breaker_for(v["design"])
        v["wire"] = wire_for(v["at"])
        v["egc"] = egc_for(v["at"])
        v["conduit"] = pick(CONDUIT, v["wire"])
        ph = Counter()
        for c in circuits.get(k, []):
            ph[c.phase] += c.va
        v["phases"] = ph
    return s


# ------------------------------------------------------------------ E-1 drawing
# AC tag position where "below" would hit a wall or wire: left (sleeping quarters, south wall), above (small rooms)
SPO_LABEL = {"A12": "left", "A13": "left", "A15": "above", "A16": "above", "A18": "above"}


def symbol(p, layer, kind, x, y, tag="", where="below"):
    s = 0.48 * PX
    cx, cy = X(x) - s / 2, Y(y) - s / 2
    base = f"html=1;strokeColor={RED};strokeWidth=1;fontColor={RED};fontStyle=1;" + FONT
    if kind in ("ws", "fb"):
        return p.v("||", "rounded=0;fillColor=#FFFFFF;fontSize=5;" + base, cx, cy, s, s, layer)
    if kind == "gf":
        return p.v("GF", "ellipse;fillColor=#FFFFFF;fontSize=4;" + base, cx, cy, s, s, layer)
    if kind == "ded":
        return p.v("D", f"ellipse;fillColor={RED};fontSize=5;" + base.replace(f"fontColor={RED}",
                                                                            "fontColor=#FFFFFF"),
                   cx, cy, s, s, layer)
    if kind == "spo":
        t = 0.55 * PX
        cid = p.v("", f"triangle;direction=north;fillColor={RED};" + base, X(x) - t / 2, Y(y) - t / 2, t, t,
                  layer)
        st = TEXT + f"fontSize=4.5;fontColor={RED};fontStyle=1;"
        if where == "left":
            p.v(tag, st + "align=right;", X(x) - t / 2 - 26, Y(y) - 3.5, 24, 7, layer)
        elif where == "above":
            p.v(tag, st, X(x) - 12, Y(y) - t / 2 - 7, 24, 7, layer)
        else:
            p.v(tag, st, X(x) - 12, Y(y) + t / 2 - 1, 24, 7, layer)
        return cid
    return p.v("||", "ellipse;fillColor=#FFFFFF;fontSize=5;" + base, cx, cy, s, s, layer)


# homerun labels that would land on the panels / panel names: place them beside the first outlet instead
HOMERUN_LABEL_AT = {"PP-R10": (21.75, 12.0), "PP-R11": (18.4, 13.0),
                    "PP-R7": (1.0, 6.2)}   # above its arrow, off the wall-side wire and the door swing


def homerun(p, layer, src_id, x, y, tag):
    dx, dy = PANEL_XY[0] - x, PANEL_XY[1] - y
    d = math.hypot(dx, dy) or 1
    ln = 1.1
    tx, ty = x + dx / d * ln, y + dy / d * ln
    cid = p.nid()
    p.cells.append(
        f'<mxCell id="{cid}" value="" style="html=1;endArrow=block;endSize=3;strokeColor={RED};'
        f'strokeWidth=0.8;edgeStyle=none;" edge="1" parent="{layer}" source="{src_id}">'
        f'<mxGeometry relative="1" as="geometry"><mxPoint x="{X(tx)}" y="{Y(ty)}" as="targetPoint"/>'
        f'</mxGeometry></mxCell>')
    lx, ly = HOMERUN_LABEL_AT.get(tag, (x + dx / d * (ln + 0.55), y + dy / d * (ln + 0.55)))
    p.v(tag, TEXT + f"fontSize=4.5;fontColor={DARK};", X(lx) - 16, Y(ly) - 4, 32, 8, layer)


def order_chain(pts):
    """Greedy path starting from the point nearest the panel."""
    rest = sorted(set(pts), key=lambda q: math.dist(q, PANEL_XY))
    chain = [rest.pop(0)]
    while rest:
        nxt = min(rest, key=lambda q: abs(q[0] - chain[-1][0]) + abs(q[1] - chain[-1][1]))
        rest.remove(nxt)
        chain.append(nxt)
    return chain


def draw_power(p, layer):
    wire = (f"html=1;endArrow=none;strokeColor={RED};strokeWidth=0.7;edgeStyle=orthogonalEdgeStyle;"
            "rounded=1;jumpStyle=none;")
    for x0, y0, name in ((16.1, 10.35, "MDP"), (16.1, 11.65, "ACP"), (18.65, 10.35, "PP"),
                         (18.65, 11.65, "LP")):
        p.v("", f"rounded=0;html=1;fillColor={DARK};strokeColor={DARK};", X(x0), Y(y0), 0.25 * PX,
            1.0 * PX, layer)
        p.v(f"<b>{name}</b>", TEXT + f"fontSize=5;fontColor={DARK};", X(x0 + (0.3 if x0 < 17 else -0.95)),
            Y(y0) + 6, 0.9 * PX, 8, layer)
    ids = {}
    for c, kind, x, y, _ in OUTLETS:
        if (x, y) not in ids:
            ids[(x, y)] = symbol(p, layer, kind, x, y)
    by_ckt = defaultdict(list)
    for c, _, x, y, _ in OUTLETS:
        by_ckt[c].append((x, y))
    drawn = {}
    runs = {}
    for c, pts in by_ckt.items():
        key = tuple(sorted(set(pts)))
        chain = order_chain(pts)
        manhattan = sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(chain, chain[1:]))
        home = abs(chain[0][0] - PANEL_XY[0]) + abs(chain[0][1] - PANEL_XY[1])
        runs[c] = (manhattan + home, len(set(pts)))
        if key in drawn:
            drawn[key].append(c)
            continue
        drawn[key] = [c]
        for a, b in zip(chain, chain[1:]):
            p.link(ids[a], ids[b], wire, layer)
    for key, ckts in drawn.items():
        chain = order_chain(list(key))
        homerun(p, layer, ids[chain[0]], chain[0][0], chain[0][1], "PP-" + ",".join(ckts))
    for x, y in FUTURE_POD:
        p.v("SP", "rounded=0;html=1;fillColor=none;dashed=1;strokeColor=#999999;fontColor=#999999;"
            "fontSize=4;" + FONT, X(x) - 4.8, Y(y) - 4.8, 9.6, 9.6, layer)
    for c, tag, x, y, _ in SPO:
        sid = symbol(p, layer, "spo", x, y, tag, SPO_LABEL.get(c, "below"))
        homerun(p, layer, sid, x, y, "ACP-" + c)
        runs[c] = (abs(x - PANEL_XY[0]) + abs(y - PANEL_XY[1]), 1)
    return runs


def legend_e1(p, layer):
    x, y = 990, 180
    p.v("<b>LEGEND</b>", TEXT + "fontSize=9;align=left;", x, y, 120, 14, layer)
    rows = [("dup", "Duplex outlet, 180 VA, 0.30 m AFF"), ("ws", "Floor box duplex (desk/table)"),
            ("gf", "GFCI duplex, counter 1.10 m"), ("ded", "Dedicated outlet (appliance)"),
            ("spo", "Special outlet for AC, 2.20 m"), ("pnl", "Panelboard (elec. room)"),
            ("wire", "Branch wiring (THHN in conduit)"), ("home", "Homerun to panel, circuit no.")]
    yy = y + 18
    for kind, txt in rows:
        cx = (x + 13 - X(0)) / PX
        cy = (yy + 6 - Y(0)) / PX
        if kind in ("dup", "ws", "gf", "ded"):
            symbol(p, layer, kind, cx, cy)
        elif kind == "spo":
            symbol(p, layer, "spo", cx, cy - 0.15)
        elif kind == "pnl":
            p.v("", f"rounded=0;html=1;fillColor={DARK};strokeColor={DARK};", x + 8, yy, 10, 12, layer)
        elif kind == "wire":
            p.line(x, yy + 6, x + 26, yy + 6, f"html=1;endArrow=none;strokeColor={RED};strokeWidth=0.7;",
                   "", layer)
        else:
            p.line(x, yy + 6, x + 26, yy + 6, f"html=1;endArrow=block;endSize=3;strokeColor={RED};", "",
                   layer)
        p.v(txt, TEXT + "fontSize=7;align=left;", x + 32, yy, 135, 12, layer)
        yy += 17
    notes = ("<b>NOTES</b><br>1. 230 V, 3-phase, 60 Hz from building riser to MDP.<br>"
             "2. THHN Cu in 20 mm PVC above ceiling; floor boxes via in-slab conduit.<br>"
             "3. Power conduits kept ≥ 300 mm from data cable tray; cross at 90° only.<br>"
             "4. Separate grounding conductor (G) on every circuit.<br>"
             "5. Circuit loads and breakers: sheet E-2.<br>"
             "6. Design per PEC 2017; to be signed by a licensed PEE.")
    p.v(notes, TEXT + "fontSize=6.5;align=left;verticalAlign=top;", x, yy + 6, 165, 120, layer)


# ------------------------------------------------------------------ E-2 drawing
def table_html(title, circuits, summary):
    th = "border:0.6px solid #444;padding:0 2px;background:#EEEEEE;"
    td = "border:0.6px solid #888;padding:0 2px;"
    rows = [f'<tr><td style="{th}">CKT</td><td style="{th}">DESCRIPTION</td><td style="{th}">VA</td>'
            f'<td style="{th}">A</td><td style="{th}">AT/P</td><td style="{th}">WIRE mm²</td>'
            f'<td style="{th}">PH</td></tr>']
    for c in circuits:
        rows.append(
            f'<tr><td style="{td}">{c.cid}</td><td style="{td}">{c.desc}</td>'
            f'<td style="{td}text-align:right">{c.va:,}</td><td style="{td}text-align:right">'
            f'{c.amps:.1f}</td><td style="{td}">{c.at}/2P</td><td style="{td}">{c.wire_txt}</td>'
            f'<td style="{td}">{c.phase}</td></tr>')
    ph = summary["phases"]
    rows.append(
        f'<tr><td style="{th}" colspan="2"><b>TOTAL CONNECTED</b> · AB {ph["AB"]:,} · BC {ph["BC"]:,} · '
        f'CA {ph["CA"]:,}</td><td style="{th}text-align:right"><b>{summary["conn"]:,.0f}</b></td>'
        f'<td style="{th}" colspan="4"></td></tr>')
    calc = (f'Demand: {summary["rule"]} = <b>{summary["demand"]:,.0f} VA</b>; '
            f'I = VA / (√3 × 230) = <b>{summary["amps"]:.1f} A</b>; design {summary["basis"]} = '
            f'{summary["design"]:.1f} A → '
            f'<b>3P {summary["at"]}AT</b>; feeder <b>3-{g(summary["wire"])} + 1-{g(summary["egc"])}G mm² '
            f'THHN in {summary["conduit"]} mm IMC</b>')
    return (f'<div style="font-size:9px;font-weight:bold;margin-bottom:2px">{title}</div>'
            f'<table style="border-collapse:collapse;width:100%;font-size:7.5px;font-family:Arial">'
            + "".join(rows) + f'</table><div style="font-size:7px;margin-top:2px">{calc}</div>')


def single_line(p, layer, s, x0, y0):
    box = ("rounded=0;html=1;whiteSpace=wrap;fillColor=#FFFFFF;strokeColor=#1A1A1A;fontSize=6.5;"
           "align=center;" + FONT)
    ln = "html=1;endArrow=none;strokeColor=#1A1A1A;strokeWidth=1.2;"
    p.v("<b>SINGLE-LINE DIAGRAM</b>", TEXT + "fontSize=8;align=left;", x0, y0, 200, 12, layer)
    p.v("Building riser / VECO kWh meter<br>230 V, 3φ, 60 Hz", box, x0 + 150, y0 + 18, 150, 26, layer)
    p.line(x0 + 225, y0 + 44, x0 + 225, y0 + 66, ln, "", layer)
    m = s["MDP"]
    p.v(f"3-{g(m['wire'])} + {g(m['egc'])}G mm² THHN, {m['conduit']} mm IMC", TEXT + "fontSize=5.5;align=left;",
        x0 + 230, y0 + 46, 160, 10, layer)
    p.v(f"<b>MDP</b> · main 3P {m['at']}AT<br>demand {m['demand']:,.0f} VA · {m['amps']:.0f} A", box,
        x0 + 150, y0 + 66, 150, 28, layer)
    p.line(x0 + 225, y0 + 94, x0 + 225, y0 + 106, ln, "", layer)
    p.line(x0 + 60, y0 + 106, x0 + 390, y0 + 106, ln + "strokeWidth=2;", "", layer)
    for i, k in enumerate(("LP", "PP", "ACP")):
        v = s[k]
        cx = x0 + 60 + i * 165
        p.line(cx, y0 + 106, cx, y0 + 150, ln, "", layer)
        p.v(f"3P {v['at']}AT<br>3-{g(v['wire'])} + {g(v['egc'])}G<br>{v['conduit']} mm", TEXT +
            "fontSize=5.5;align=left;", cx + 4, y0 + 110, 80, 30, layer)
        name = {"LP": "LP · lighting", "PP": "PP · receptacles", "ACP": "ACP · aircon"}[k]
        p.v(f"<b>{name}</b><br>{v['demand']:,.0f} VA · {v['amps']:.0f} A", box, cx - 55, y0 + 150, 110, 26,
            layer)


def energy_box(p, layer, s, x, y, w):
    hours, days, rate = 24, 30, 12.0   # 24/7 BPO operation
    pf = 0.92
    light_kw = s["LP"]["conn"] * 0.95 / 1000
    ac_kw = s["ACP"]["conn"] * pf / 1000 * 0.6
    rec_kw = s["PP"]["demand"] * pf / 1000 * 0.5
    kwh = (light_kw + ac_kw + rec_kw) * hours * days
    txt = (f"<b>ESTIMATED ENERGY USE</b> (assumed {hours} h/day, {days} days, ₱{rate:.2f}/kWh)<br>"
           f"Lighting {light_kw:.1f} kW · Aircon {ac_kw:.1f} kW (60 % duty) · Receptacles {rec_kw:.1f} kW "
           f"(50 % use)<br><b>≈ {kwh:,.0f} kWh/month ≈ ₱{kwh * rate:,.0f}/month</b>")
    p.v(txt, "rounded=0;html=1;whiteSpace=wrap;align=left;verticalAlign=top;spacing=4;fillColor=#F7F7F7;"
        "strokeColor=#999999;fontSize=7;" + FONT, x, y, w, 48, layer)
    return kwh


# ------------------------------------------------------------------ BOQ
def write_boq(circuits, s, runs, path):
    kinds = Counter()
    seen = set()
    for c, kind, x, y, _ in OUTLETS:
        kinds[kind] += 1
        seen.add((x, y))
    floor_boxes = len({(x, y) for c, k, x, y, _ in OUTLETS if k in ("ws", "fb")})
    rows = [
        ("Duplex convenience outlet, 15 A, with plate", "pc", kinds["dup"]),
        ("Floor box with duplex outlet (desk/table)", "pc", floor_boxes),
        ("Extra duplex receptacle in shared floor box", "pc", kinds["ws"] + kinds["fb"] - floor_boxes),
        ("GFCI duplex outlet (pantry counter)", "pc", kinds["gf"]),
        ("Dedicated outlet, 20 A (copier, UPS, fridge, microwave)", "pc", kinds["ded"]),
        ("Special purpose outlet / disconnect for AC", "set", len(SPO)),
        ("Future pod floor box, roughed-in", "pc", len(FUTURE_POD)),
    ]
    brk = Counter()
    for ps in circuits.values():
        for c in ps:
            brk[f"Circuit breaker {c.at}AT, 2P, bolt-on"] += 1
    rows += [(k, "pc", n) for k, n in sorted(brk.items())]
    rows.append((f"Main distribution panel MDP, 230 V 3φ, main 3P {s['MDP']['at']}AT + 3 feeder breakers "
                 f"(3P {s['LP']['at']}/{s['PP']['at']}/{s['ACP']['at']}AT)", "set", 1))
    for k in ("LP", "PP", "ACP"):
        poles = len(circuits[k]) * 2
        rows.append((f"Panelboard {k}, 230 V 3φ, main 3P {s[k]['at']}AT, {poles}-pole branch", "set", 1))
    wire = Counter()
    conduit = 0.0
    for ps in circuits.values():
        for c in ps:
            if c.cid not in runs or not c.va:
                continue
            run, n = runs[c.cid]
            length = run + 3.0 * n + 3.0  # drops to boxes + slack at panel
            conduit += length
            wire[c.wire] += 2 * length * 1.1
            wire[c.wire if c.wire <= 3.5 else 3.5] += length * 1.1
    for w, m in sorted(wire.items()):
        rows.append((f"THHN Cu wire {g(w)} mm² (power branch circuits)", "m", round(m)))
    rows.append(("PVC conduit 20 mm with fittings (power branch)", "m", round(conduit)))
    for k in ("LP", "PP", "ACP"):
        rows.append((f"Feeder MDP→{k}: 3-{g(s[k]['wire'])} + 1-{g(s[k]['egc'])}G mm² THHN, "
                     f"{s[k]['conduit']} mm IMC", "m", 6))
    rows.append((f"Service feeder riser→MDP: 3-{g(s['MDP']['wire'])} + 1-{g(s['MDP']['egc'])}G mm² THHN",
                 "m", 10))
    with open(path, "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["item", "unit", "qty"])
        wr.writerows(rows)
    return rows


# ------------------------------------------------------------------ pages
def build(out_dir):
    circuits = build_circuits()
    s = panel_summary(circuits)

    p1 = fp.Page("E-1 Power Layout", "elec1")
    p1.layers[0] = ("1", "Base plan (gray)")
    el = p1.layer("elec1-items", "Power outlets & wiring")
    an = p1.layer("elec1-ann", "Legend & Title")
    fu.base_gray(p1)
    runs = draw_power(p1, el)
    legend_e1(p1, an)
    fp.north_and_scale(p1, an)
    n_out = len({(x, y) for _, _, x, y, _ in OUTLETS})
    fp.title_block(p1, an, "E-1", "POWER LAYOUT",
                   f"{n_out} outlets · {len(SPO)} AC outlets<br>{len(RECEPT_DESC)} power ckts · 4 panels")

    p2 = fp.Page("E-2 Load Schedule & Single-Line", "elec2")
    an2 = "1"
    p2.layers[0] = ("1", "Schedule")
    cell = "text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;overflow=visible;" + FONT
    p2.v(table_html("PANEL PP · RECEPTACLES (230 V, 3φ)", circuits["PP"], s["PP"]), cell, 30, 25, 460, 290, an2)
    p2.v(table_html("PANEL LP · LIGHTING (40 W LED panels, 42 VA each)", circuits["LP"], s["LP"]), cell, 30,
         330, 460, 190, an2)
    p2.v(table_html("PANEL ACP · AIRCONDITIONING (inverter units)", circuits["ACP"], s["ACP"]), cell, 505, 25,
         470, 300, an2)
    m = s["MDP"]
    p2.v(f"<b>MDP (main distribution panel)</b>: LP {s['LP']['demand']:,.0f} + PP {s['PP']['demand']:,.0f} + "
         f"ACP {s['ACP']['demand']:,.0f} = <b>{m['demand']:,.0f} VA</b>; I = {m['amps']:.1f} A; "
         f"design = LP {s['LP']['design']:.1f} + PP {s['PP']['design']:.1f} + ACP {s['ACP']['design']:.1f} = "
         f"{m['design']:.1f} A → <b>3P {m['at']}AT</b>; service feeder <b>3-{g(m['wire'])} + 1-{g(m['egc'])}G mm² "
         f"THHN in {m['conduit']} mm IMC</b>. Connected load {m['conn']:,.0f} VA.",
         "text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;fontSize=7;" + FONT, 505, 335, 470, 32,
         an2)
    kwh = energy_box(p2, an2, s, 505, 372, 470)
    single_line(p2, an2, s, 520, 432)
    p2.v("Wire sizes: THHN copper, 75 °C ampacity (PEC Table 3.10.1.16). Branch: lighting 2P 15AT · 2.0 mm²; "
         "receptacles 2P 20AT · 3.5 mm²; AC ≤ 2.4 kVA 2P 20AT · 3.5 mm²; AC 3.0 TR 2P 30AT · 5.5 mm². "
         "Every circuit has its own grounding conductor (G).",
         "text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;fontSize=7;" + FONT, 30, 535, 460, 44, an2)
    fp.title_block(p2, an2, "E-2", "LOAD SCHEDULE",
                   f"Demand {m['demand'] / 1000:.1f} kVA · main 3P {m['at']}AT<br>≈ {kwh:,.0f} kWh/month")
    boq = write_boq(circuits, s, runs, os.path.join(out_dir, "electrical_boq.csv"))
    return [p1, p2], circuits, s, boq
