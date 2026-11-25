"""C-1 Structured Cabling Layout and C-2 MDF, Topology & Drop Schedule (imported by floorplan_gen).

Cat6 U/UTP horizontal cabling, one drop per desk/device, TIA-568 90 m permanent-link limit.
3-tier hierarchy (no VLANs, so each distribution switch stays on one router LAN):
  core (MDF): R-CEBU + SW-CORE (servers, APs)
  distribution: DSW-1 in IDF-1 (QA room, operations LAN), DSW-2 in IDF-2 (IT office, training & offices LAN)
  access (room level): SW-PRD, SW-QC under DSW-1; SW-TRN, SW-OFC under DSW-2. No PC on a DSW.
Chain: jack -> patch panel -> access switch -> distribution switch (IDF) -> router (MDF) -> ISP.
"""
import csv
import math
import os
from collections import Counter

import floorplan_gen as fp
import furniture as fu
from floorplan_gen import X, Y, PX, FONT, TEXT

BLUE = "#1864AB"
TRAY = "#74C0FC"
PURPLE = "#862E9C"
BACKBONE = "#C92A2A"
TRAY_N, TRAY_S = 9.6, 16.4     # tray centre lines (m) in the north / south corridors
MDF_ENTRY = 21.5                # x where trays enter the MDF
RACK_PT = (20.7, 12.9)          # rack R1 centre

# (room, device, x, y, kind, switch)  kind: wall | floor | ceil
POD_X = [3.6 + 1.2 * i for i in range(5)]
DROPS = (
    [("Production", f"Agent PC {i + 1}", x, 3.8, "floor", "SW-PRD") for i, x in enumerate(POD_X)] +
    [("Production", f"Agent PC {i + 6}", x, 4.2, "floor", "SW-PRD") for i, x in enumerate(POD_X)] +
    [("Production", "Team leader PC 1", 4.7, 6.65, "floor", "SW-PRD"),
     ("Production", "Team leader PC 2", 6.9, 6.65, "floor", "SW-PRD"),
     ("Production", "Copier / printer", 0.25, 6.0, "wall", "SW-PRD"),
     ("QA room", "QA analyst PC", 27.1, 0.25, "wall", "SW-QC"),
     ("QA room", "Call-recording station", 28.9, 0.25, "wall", "SW-QC"),
     ("Conference", "Table data 1", 33.5, 2.8, "floor", "SW-QC"),
     ("Conference", "Table data 2", 33.5, 5.2, "floor", "SW-QC"),
     ("Conference", "Smart TV", 33.5, 0.25, "wall", "SW-QC")] +
    [("Training", f"Trainee PC {i + 1}", 19.6 + 1.2 * i, 3.1, "floor", "SW-TRN") for i in range(5)] +
    [("Training", f"Trainee PC {i + 6}", 19.6 + 1.2 * i, 5.1, "floor", "SW-TRN") for i in range(5)] +
    [("Training", "Trainer PC", 22.0, 1.45, "floor", "SW-TRN"),
     ("IT office", "IT PC", 26.75, 11.0, "wall", "SW-OFC"),
     ("IT office", "Test bench", 26.75, 11.8, "wall", "SW-OFC"),
     ("Ops manager", "Ops manager PC", 29.8, 12.75, "wall", "SW-OFC"),
     ("HR / admin", "HR PC", 29.8, 13.25, "wall", "SW-OFC"),
     ("Clinic", "Clinic PC", 23.25, 14.6, "wall", "SW-OFC"),
     ("Huddle room", "Smart TV", 34.75, 12.2, "wall", "SW-OFC"),
     ("Reception", "Reception PC", 17.0, 21.35, "floor", "SW-OFC")] +
    [("Production", "AP1", 4.5, 2.2, "ceil", "SW-CORE"), ("Production", "AP2", 13.5, 2.2, "ceil", "SW-CORE"),
     ("Training", "AP3", 22.0, 4.0, "ceil", "SW-CORE"), ("Conference", "AP4", 35.5, 6.0, "ceil", "SW-CORE"),
     ("North corridor", "AP5", 30.0, 9.0, "ceil", "SW-CORE"), ("Pantry", "AP6", 6.0, 23.3, "ceil", "SW-CORE"),
     ("Reception", "AP7", 14.5, 23.5, "ceil", "SW-CORE"), ("Lounge", "AP8", 25.0, 22.0, "ceil", "SW-CORE")]
)
# cabinet: (room, x, y, size, switches inside, uplink to)  x/y = cabinet centre on the wall (m)
CABINETS = {
    "IDF-1": ("QA room", 29.6, 5.6, "12U", ["DSW-1", "SW-QC"], "MDF"),
    "IDF-2": ("IT office", 24.6, 12.7, "12U", ["DSW-2", "SW-OFC"], "MDF"),
    "CAB-P": ("Production", 11.6, 7.55, "9U", ["SW-PRD"], "IDF-1"),
    "CAB-T": ("Training", 25.7, 6.6, "9U", ["SW-TRN"], "IDF-2"),
}
CAB_OF = {sw: c for c, v in CABINETS.items() for sw in v[4]}
CAB_OF["SW-CORE"] = "MDF"
PP_OF = {"MDF": "PP-M", "IDF-1": "PP-1", "IDF-2": "PP-2", "CAB-P": "PP-P", "CAB-T": "PP-T"}
MDF_PT = (MDF_ENTRY, 12.9)
ROLE = {"DSW-1": "distribution", "DSW-2": "distribution", "SW-PRD": "access", "SW-QC": "access",
        "SW-TRN": "access", "SW-OFC": "access", "SW-CORE": "core"}

RACKS = [
    ("R1 · core", [(42, 1, "ISP ONT / fiber termination box", PURPLE), (41, 1, "Router ISR 4331 (PT: 2911)", "#5F3DC4"),
                   (40, 1, "Cable manager", "#ADB5BD"), (39, 1, "SW-CORE 3650-24PS (PoE): servers, APs", BLUE),
                   (38, 1, "Cable manager", "#ADB5BD"), (37, 1, "Patch panel PP-M, 24-port: APs + IDF uplinks", "#343A40"),
                   (36, 1, "Cable manager", "#ADB5BD"), (2, 1, "PDU, 8-outlet", "#868E96")]),
    ("R2 · servers", [(42, 1, "Patch panel PP2, 24-port (servers)", "#343A40"),
                      (40, 1, "SRV-1: DNS / Web / DHCP (PT: Server-PT)", "#2B8A3E"),
                      (38, 2, "SRV-2: call recording / file", "#2B8A3E"),
                      (35, 1, "KVM + LCD drawer", "#868E96"), (5, 3, "UPS 3 kVA online, rack-mount", "#E67700"),
                      (2, 1, "PDU, 8-outlet", "#868E96")]),
]


def cab_xy(cab):
    return MDF_PT if cab == "MDF" else CABINETS[cab][1:3]


def tray_of(y):
    return TRAY_N if (y < 8.5 or 10 <= y <= 13) else TRAY_S


def route(x, y, cab, same_room):
    """Horizontal path (m) from (x, y) to a cabinet: straight across the room ceiling, else via the corridor trays."""
    cx, cy = cab_xy(cab)
    if same_room:
        return abs(x - cx) + abs(y - cy)
    t1, t2 = tray_of(y), (TRAY_N if cab == "MDF" else tray_of(cy))
    if t1 == t2:
        return abs(y - t1) + abs(x - cx) + abs(cy - t2) + (3.5 if cab == "MDF" else 0)
    return abs(y - t1) + abs(x - MDF_ENTRY) + abs(t1 - t2) + abs(MDF_ENTRY - cx) + abs(cy - t2)


def backbone():
    """Cabinet uplinks (Cat6, 2 runs each: 1 active + 1 spare). Same-cabinet uplinks are patch cords."""
    out = []
    for cab, (room, x, y, size, sws, up) in CABINETS.items():
        h = route(x, y, up, False)
        out.append(dict(frm=cab, to=up, sw=sws[0], length=round((h + 2 * 1.5 + 5.0) * 1.1, 1), runs=2))
    return out


def assign_ports():
    rows = []
    swp = Counter()
    ppn = Counter()
    for i, (room, dev, x, y, kind, sw) in enumerate(DROPS, 1):
        swp[sw] += 1
        n = swp[sw]
        port = f"Gi1/0/{n}" if sw == "SW-CORE" else f"Fa0/{n}"
        cab = CAB_OF[sw]
        ppn[cab] += 1
        same = cab != "MDF" and CABINETS[cab][0] == room
        horiz = route(x, y, cab, same)
        vert = 3.0 if kind != "ceil" else 0.5                 # ceiling to outlet / AP
        length = round((horiz + vert + 1.5 + 3.0) * 1.1, 1)   # +1.5 m into cabinet, +3 m service loop, +10 %
        rows.append(dict(id=f"D{i:02d}", room=room, dev=dev, x=x, y=y, kind=kind, sw=sw, port=port, cab=cab,
                         pp=f"{PP_OF[cab]}-{ppn[cab]:02d}", tray=tray_of(y), same=same, length=length))
    return rows


# ------------------------------------------------------------------ C-1
# drop-label offsets (px): first agent row above its outlet, copier inside the wall, QA drops below the room name
LABEL_OFF = {**{f"D{i:02d}": (0, -13) for i in range(1, 6)}, "D13": (11, 4), "D14": (0, 15), "D15": (0, 15),
             # second agent row and team leaders: beside the box, clear of the triangle and its dashed drop
             **{f"D{i:02d}": (10, -3.5) for i in range(6, 12)}, "D12": (-10, -3.5),
             **{f"D{i:02d}": (10, -3.5) for i in range(19, 30)}}   # training rows + trainer: same rule


def outlet(p, layer, r):
    s = 0.5 * PX
    if r["kind"] == "ceil":
        cid = p.v("<b>AP</b>", f"ellipse;html=1;fillColor=#E7F5FF;strokeColor={BLUE};fontColor={BLUE};fontSize=4.5;"
                  + FONT, X(r["x"]) - 6, Y(r["y"]) - 6, 12, 12, layer)
        # AP name to the right of the circle: the drop wire leaves from its centre, up or down
        p.v(r["dev"], TEXT + f"fontSize=4;fontColor={BLUE};align=left;", X(r["x"]) + 7, Y(r["y"]) - 3.5, 20, 7, layer)
        return cid
    else:
        style = (f"triangle;direction=south;html=1;fillColor={BLUE if r['kind'] == 'wall' else '#FFFFFF'};"
                 f"strokeColor={BLUE};strokeWidth=1;")
        cid = p.v("", style, X(r["x"]) - s / 2, Y(r["y"]) - s / 2, s, s, layer)
        tag = r["id"]
    dx, dy = LABEL_OFF.get(r["id"], (0, 4))
    p.v(tag, TEXT + f"fontSize=4;fontColor={BLUE};", X(r["x"]) - 10 + dx, Y(r["y"]) + dy, 20, 7, layer)
    return cid


def draw_c1(p, layer, rows):
    tray = f"rounded=0;html=1;fillColor={TRAY};strokeColor={BLUE};strokeWidth=0.6;opacity=70;"
    w = 0.3 * PX
    for ty in (TRAY_N, TRAY_S):
        p.v("", tray, X(0.8), Y(ty) - w / 2, (39.2 - 0.8) * PX, w, layer)
    p.v("", tray, X(MDF_ENTRY) - w / 2, Y(TRAY_N), w, Y(10.6) - Y(TRAY_N), layer)
    p.v("", tray, X(MDF_ENTRY) - w / 2, Y(15.4), w, Y(TRAY_S) - Y(15.4), layer)
    p.v("CABLE TRAY 100×50 mm wire basket, above ceiling (+2.90 m)", TEXT + f"fontSize=5;fontColor={BLUE};align=left;",
        X(1.0), Y(TRAY_N) + 2, 260, 8, layer)
    p.v("CABLE TRAY 100×50 mm wire basket, above ceiling (+2.90 m)", TEXT + f"fontSize=5;fontColor={BLUE};align=left;",
        X(1.0), Y(TRAY_S) - 10, 260, 8, layer)
    drop = f"html=1;endArrow=none;strokeColor={BLUE};strokeWidth=0.6;"
    for r in rows:
        oid = outlet(p, layer, r)
        st = drop + ("dashed=1;" if r["kind"] == "floor" else "")
        if r["same"]:   # in-room home run to the room cabinet, above the ceiling
            cx, cy = cab_xy(r["cab"])
            p.line(X(r["x"]), Y(r["y"]), X(r["x"]), Y(cy), st, "", layer)
            p.line(X(r["x"]), Y(cy), X(cx), Y(cy), drop, "", layer)
        else:
            p.line(X(r["x"]), Y(r["y"]), X(r["x"]), Y(r["tray"]), st, "", layer)
    # IDF / room cabinets and their backbone uplinks
    bb = f"html=1;endArrow=none;strokeColor={BACKBONE};strokeWidth=2.2;"
    for cab, (room, x, y, size, sws, up) in CABINETS.items():
        t = tray_of(y)
        p.line(X(x), Y(y), X(x), Y(t), bb, "", layer)
        p.v("", f"rounded=0;html=1;fillColor={BACKBONE};strokeColor=#000000;", X(x) - 5, Y(y) - 4, 10, 8, layer)
        lab = f"<b>{cab}</b> {size}<br>{', '.join(sws)}"   # two lines, inside the room, left of the cabinet
        if cab == "IDF-2":   # left of it is the MDF wall: put the label above-right, inside the IT office
            p.v(lab, TEXT + f"fontSize=4.5;fontColor={BACKBONE};align=left;", X(x) + 3, Y(y) - 19, 36, 14, layer)
        elif cab == "IDF-1":   # QA drops come in level with the cabinet: label below that wire, off the box
            p.v(lab, TEXT + f"fontSize=4.5;fontColor={BACKBONE};align=right;", X(x) - 56, Y(y) + 5, 45, 14, layer)
        else:
            p.v(lab, TEXT + f"fontSize=4.5;fontColor={BACKBONE};align=right;", X(x) - 52, Y(y) - 8, 45, 14, layer)
    p.line(X(MDF_ENTRY) + 3, Y(TRAY_N), X(MDF_ENTRY) + 3, Y(11.0), bb, "", layer)
    # racks in the MDF
    for x0, name in ((20.0, "R1"), (20.8, "R2")):
        p.v(f"<b>{name}</b>", f"rounded=0;html=1;fillColor=#343A40;strokeColor=#000000;fontColor=#FFFFFF;fontSize=5;"
            + FONT, X(x0), Y(12.4), 0.6 * PX, 1.0 * PX, layer)
    p.v("<b>MDF</b> · 2 racks (see C-2)", TEXT + f"fontSize=5;fontColor={BLUE};", X(19.2), Y(13.6), 3.6 * PX, 8, layer)
    # ISP fiber from the building telecom riser
    p.line(X(19.3), Y(TRAY_N) - 4, X(19.3), Y(12.6), f"html=1;endArrow=block;endSize=3;strokeColor={PURPLE};"
           "strokeWidth=1.2;dashed=1;", "", layer)
    p.v("ISP fiber (single-mode) from building riser", TEXT + f"fontSize=4.5;fontColor={PURPLE};align=right;",
        X(12.0), Y(TRAY_N) - 12, 7.2 * PX, 8, layer)


def legend_c1(p, layer, rows):
    x, y = 990, 180
    p.v("<b>LEGEND</b>", TEXT + "fontSize=9;align=left;", x, y, 120, 14, layer)
    items = [
        (f"triangle;direction=south;html=1;fillColor={BLUE};strokeColor={BLUE};", 10, 10, "", "Wall data outlet, Cat6 RJ45"),
        (f"triangle;direction=south;html=1;fillColor=#FFFFFF;strokeColor={BLUE};", 10, 10, "", "Floor-box data outlet"),
        (f"ellipse;html=1;fillColor=#E7F5FF;strokeColor={BLUE};fontColor={BLUE};fontSize=4.5;", 12, 12, "<b>AP</b>",
         "Wi-Fi access point (PoE), ceiling"),
        (f"rounded=0;html=1;fillColor={TRAY};strokeColor={BLUE};", 26, 6, "", "Cable tray, wire basket"),
        (f"rounded=0;html=1;fillColor=#343A40;strokeColor=#000000;", 10, 14, "", "42U rack in MDF (core)"),
        (f"rounded=0;html=1;fillColor={BACKBONE};strokeColor=#000000;", 10, 8, "", "Wall cabinet: IDF / room switch"),
    ]
    yy = y + 18
    for style, w, h, lab, txt in items:
        p.v(lab, style + FONT, x + 13 - w / 2, yy + 6 - h / 2, w, h, layer)
        p.v(txt, TEXT + "fontSize=7;align=left;", x + 32, yy, 135, 12, layer)
        yy += 17
    for style, txt in ((f"html=1;endArrow=none;strokeColor={BLUE};strokeWidth=0.6;", "Drop: conduit, ceiling to wall box"),
                       (f"html=1;endArrow=none;strokeColor={BLUE};strokeWidth=0.6;dashed=1;", "Drop: in-slab conduit to floor box"),
                       (f"html=1;endArrow=none;strokeColor={BACKBONE};strokeWidth=2.2;", "Backbone uplink, 2 × Cat6 (in tray)"),
                       (f"html=1;endArrow=block;endSize=3;strokeColor={PURPLE};dashed=1;", "ISP fiber to MDF")):
        p.line(x, yy + 6, x + 26, yy + 6, style, "", layer)
        p.v(txt, TEXT + "fontSize=7;align=left;", x + 32, yy, 135, 12, layer)
        yy += 17
    longest = max(r["length"] for r in rows)
    notes = (f"<b>NOTES</b><br>1. 3-tier: core (MDF) → distribution IDF-1, IDF-2 → room access switches; "
             f"Cat6 T568B, longest drop {longest:.0f} m (limit 90 m).<br>"
             "2. Tray ≥ 300 mm from power conduits; crossings at 90° (TIA-569).<br>"
             "3. Labels per TIA-606: outlet D01 = patch port PP-P-01 in its cabinet.<br>"
             "4. Every link certified (Cat6 permanent link) after termination.<br>"
             "5. Ports and rack layout: sheet C-2.")
    p.v(notes, TEXT + "fontSize=6.5;align=left;verticalAlign=top;", x, yy + 4, 165, 110, layer)


# ------------------------------------------------------------------ C-2
def drop_table(rows):
    th = "border:0.6px solid #444;padding:0 2px;background:#E7F5FF;"
    td = "border:0.6px solid #999;padding:0 2px;"
    out = [f'<tr><td style="{th}">DROP</td><td style="{th}">LOCATION</td><td style="{th}">DEVICE</td>'
           f'<td style="{th}">PATCH</td><td style="{th}">SWITCH PORT</td><td style="{th}">LENGTH m</td></tr>']
    for r in rows:
        out.append(f'<tr><td style="{td}">{r["id"]}</td><td style="{td}">{r["room"]}</td><td style="{td}">{r["dev"]}</td>'
                   f'<td style="{td}">{r["pp"]}</td><td style="{td}">{r["sw"]} {r["port"]}</td>'
                   f'<td style="{td}text-align:right">{r["length"]:.1f}</td></tr>')
    tot = sum(r["length"] for r in rows)
    out.append(f'<tr><td style="{th}" colspan="5"><b>TOTAL Cat6 horizontal cable</b> ({len(rows)} drops, avg '
               f'{tot / len(rows):.1f} m, max {max(r["length"] for r in rows):.1f} m)</td>'
               f'<td style="{th}text-align:right"><b>{tot:,.0f}</b></td></tr>')
    return ('<div style="font-size:9px;font-weight:bold;margin-bottom:2px">DROP / PORT SCHEDULE · jack → patch panel → '
            'switch</div><table style="border-collapse:collapse;width:100%;font-size:6.6px;font-family:Arial">'
            + "".join(out) + "</table>")


def rack_elevation(p, layer, x0, y0):
    u = 7.5
    p.v("<b>RACK ELEVATIONS</b> (42U, 600×1000 mm)", TEXT + "fontSize=8;align=left;", x0, y0 - 16, 260, 12, layer)
    for k, (name, items) in enumerate(RACKS):
        rx = x0 + k * 190
        p.v("", "rounded=0;html=1;fillColor=#F8F9FA;strokeColor=#212529;strokeWidth=2;", rx, y0, 170, 42 * u + 4, layer)
        p.v(f"<b>{name}</b>", TEXT + "fontSize=7;", rx, y0 + 42 * u + 6, 170, 10, layer)
        for top, height, label, color in items:
            yy = y0 + 2 + (42 - top) * u
            p.v(label, f"rounded=0;html=1;whiteSpace=wrap;fillColor={color};strokeColor=#212529;fontColor=#FFFFFF;"
                f"fontSize=5.8;fontStyle=1;" + FONT, rx + 6, yy, 158, height * u, layer)
        p.v("U42", TEXT + "fontSize=4.5;fontColor=#868E96;", rx - 16, y0, 14, 8, layer)
        p.v("U1", TEXT + "fontSize=4.5;fontColor=#868E96;", rx - 16, y0 + 42 * u - 6, 14, 8, layer)


def cabinet_elevation(p, layer, x0, y0):
    u = 7.0
    p.v("<b>IDF / ROOM CABINETS</b> (wall-mount)", TEXT + "fontSize=8;align=left;", x0, y0 - 16, 200, 12, layer)
    for k, (cab, (room, x, y, size, sws, up)) in enumerate(CABINETS.items()):
        n = int(size[:-1])
        cx, cy = x0 + (k % 2) * 105, y0 + (k // 2) * 120
        p.v("", "rounded=0;html=1;fillColor=#F8F9FA;strokeColor=#212529;strokeWidth=1.5;", cx, cy, 95, n * u + 4, layer)
        p.v(f"<b>{cab}</b> {size} · {room}", TEXT + "fontSize=5.5;", cx - 5, cy + n * u + 5, 105, 9, layer)
        items = [(f"Patch panel {PP_OF[cab]}, 24-port", "#343A40"), ("Cable manager", "#ADB5BD")]
        items += [(f"{sw} 2960-24TT ({ROLE[sw]})", BACKBONE if ROLE[sw] == "distribution" else "#1971C2") for sw in sws]
        for j, (label, color) in enumerate(items):
            p.v(label, f"rounded=0;html=1;whiteSpace=wrap;fillColor={color};strokeColor=#212529;fontColor=#FFFFFF;"
                "fontSize=4.8;fontStyle=1;" + FONT, cx + 4, cy + 2 + j * u, 87, u, layer)
        p.v("UPS 1 kVA", "rounded=0;html=1;fillColor=#E67700;strokeColor=#212529;fontColor=#FFFFFF;fontSize=4.8;"
            "fontStyle=1;" + FONT, cx + 4, cy + 2 + (n - 2) * u, 87, 2 * u, layer)


def topology(p, layer, x0, y0, rows):
    box = ("rounded=1;html=1;whiteSpace=wrap;fillColor=#FFFFFF;strokeColor=#1864AB;fontSize=6;" + FONT)
    dbox = box.replace("#1864AB", BACKBONE)
    p.v("<b>3-TIER TOPOLOGY · HQ</b> (core MDF → distribution IDF → room access; one LAN per router port, no VLANs)",
        TEXT + "fontSize=8;align=left;", x0, y0 - 16, 420, 12, layer)
    isp = p.v("ISP · Cebu", "ellipse;shape=cloud;html=1;whiteSpace=wrap;fillColor=#F3F0FF;strokeColor=#862E9C;"
              "fontSize=6;" + FONT, x0 + 170, y0, 80, 30, layer)
    r = p.v("<b>R-CEBU</b> (MDF, core)", box, x0 + 160, y0 + 40, 100, 20, layer)
    c = p.v("<b>SW-CORE</b> 3650 · Gi0/0<br>servers, AP1–AP8", box, x0 + 300, y0 + 80, 100, 26, layer)
    d1 = p.v("<b>DSW-1</b> · IDF-1 · Gi0/1<br>operations .64/27", dbox, x0 + 20, y0 + 80, 110, 26, layer)
    d2 = p.v("<b>DSW-2</b> · IDF-2 · Gi0/2<br>training, offices .96/27", dbox, x0 + 160, y0 + 80, 110, 26, layer)
    a = [p.v("<b>SW-PRD</b><br>13 production", box, x0, y0 + 125, 62, 24, layer),
         p.v("<b>SW-QC</b><br>QA 2, conf. 3", box, x0 + 68, y0 + 125, 62, 24, layer),
         p.v("<b>SW-TRN</b><br>11 training", box, x0 + 140, y0 + 125, 62, 24, layer),
         p.v("<b>SW-OFC</b><br>7 offices", box, x0 + 208, y0 + 125, 62, 24, layer)]
    p.v("ACCESS (room)", TEXT + "fontSize=5.5;fontColor=#868E96;align=left;", x0 + 280, y0 + 130, 60, 10, layer)
    p.v("DISTRIBUTION (IDF)", TEXT + "fontSize=5.5;fontColor=#868E96;align=left;", x0 + 300, y0 + 110, 80, 10, layer)
    e = "html=1;endArrow=none;strokeColor=#495057;strokeWidth=1.2;"
    for x, y in ((isp, r), (r, c), (r, d1), (r, d2), (d1, a[0]), (d1, a[1]), (d2, a[2]), (d2, a[3])):
        p.link(x, y, e, layer)


def write_boq(rows, path):
    total = sum(r["length"] for r in rows) + sum(b["length"] * b["runs"] for b in backbone())
    kinds = Counter(r["kind"] for r in rows)
    boxes = math.ceil(total / 305)
    tray_m = 2 * (39.2 - 0.8) + 2 * 1.0
    conduit = sum(abs(r["y"] - r["tray"]) + 3.0 for r in rows if r["kind"] != "ceil")
    n_cab = len(CABINETS)
    items = [   # (group, item, unit, qty)
        ("passive", "Cat6 U/UTP cable, CMR, 305 m box", "box", boxes),
        ("passive", "Cat6 RJ45 keystone jack (T568B), incl. 8 in AP surface-mount boxes", "pc", len(rows)),
        ("passive", "Faceplate 1-port with label window (wall outlets)", "pc", kinds["wall"]),
        ("passive", "Floor-box data insert, 1-port (shares power floor box)", "pc", kinds["floor"]),
        ("passive", "Surface/ceiling mount box for AP drop", "pc", kinds["ceil"]),
        ("passive", "Patch panel 24-port Cat6, 1U (PP-M, PP-1, PP-2, PP-P, PP-T, PP2 servers)", "pc", n_cab + 2),
        ("passive", "Cat6 patch cord 1 m (rack side)", "pc", len(rows) + 6 + 4 * n_cab),
        ("passive", "Cat6 patch cord 3 m (user side)", "pc", len(rows) - kinds["ceil"]),
        ("passive", "Cat6 patch cord 1 m (AP to ceiling surface-mount box)", "pc", kinds["ceil"]),
        ("passive", "Horizontal cable manager 1U", "pc", 3 + n_cab),
        ("passive", "42U floor-standing rack 600×1000 with fans (MDF)", "pc", 2),
        ("passive", "Wall-mount cabinet 12U, locking, with fan (IDF-1, IDF-2)", "pc", 2),
        ("passive", "Wall-mount cabinet 9U, locking (CAB-P, CAB-T)", "pc", 2),
        ("passive", "Wire-basket cable tray 100×50 mm with supports", "m", round(tray_m)),
        ("passive", "PVC conduit 20 mm for data drops", "m", round(conduit)),
        ("passive", "Velcro ties, labels (TIA-606)", "lot", 1),
        ("passive", "Telecom main grounding busbar TMGB, MDF (TIA-607-D)", "pc", 1),
        ("passive", "Telecom grounding busbar TGB, IDF-1 and IDF-2 (TIA-607-D)", "pc", 2),
        ("passive", "Bonding conductor 14 mm² green THHN, TMGB→TGBs + rack/cabinet bonds", "m",
         round(sum(b["length"] for b in backbone() if b["to"] == "MDF") + 4 * 3 + 10)),
        ("active", "Router Cisco ISR 4331 (PT: 2911)", "pc", 1),
        ("active", "Core PoE switch SW-CORE Cisco Catalyst 3650-24PS (servers + APs)", "pc", 1),
        ("active", "Distribution switch Cisco Catalyst 2960-24TT (DSW-1, DSW-2)", "pc", 2),
        ("active", "Access switch Cisco Catalyst 2960-24TT (SW-PRD, SW-QC, SW-TRN, SW-OFC)", "pc", 4),
        ("active", "Wi-Fi access point, PoE, ceiling (Cisco Catalyst 9105AXI)", "pc", kinds["ceil"]),
        ("active", "Server, 1U (DNS/Web/DHCP)", "pc", 1),
        ("active", "Server, 2U (call recording / file)", "pc", 1),
        ("active", "KVM switch with LCD drawer", "pc", 1),
        ("active", "UPS 3 kVA online, rack-mount", "pc", 1),
        ("active", "UPS 1 kVA line-interactive, cabinet (IDF / room)", "pc", n_cab),
        ("active", "PDU 8-outlet rack-mount", "pc", 2),
        ("install", "Termination, labeling and Cat6 certification per drop (labor)", "drop", len(rows)),
        ("install", "Backbone link termination and certification (labor)", "link", 2 * n_cab),
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["group", "item", "unit", "qty"])
        wr.writerows(items)
    with open(os.path.join(os.path.dirname(path), "drop_schedule.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["drop", "room", "device", "patch_port", "switch", "port", "length_m"])
        for r in rows:
            wr.writerow([r["id"], r["room"], r["dev"], r["pp"], r["sw"], r["port"], r["length"]])
    with open(os.path.join(os.path.dirname(path), "backbone_schedule.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["from", "to", "switch", "runs", "length_m"])
        for b in backbone():
            wr.writerow([b["frm"], b["to"], b["sw"], b["runs"], b["length"]])
    return items, total, boxes


def build(out_dir):
    rows = assign_ports()
    assert max(r["length"] for r in rows) <= 90
    p1 = fp.Page("C-1 Structured Cabling Layout", "cab1")
    p1.layers[0] = ("1", "Base plan (gray)")
    cl = p1.layer("cab1-items", "Data outlets, APs & trays")
    an = p1.layer("cab1-ann", "Legend & Title")
    fu.base_gray(p1)
    draw_c1(p1, cl, rows)
    legend_c1(p1, an, rows)
    fp.north_and_scale(p1, an)
    n_ap = sum(1 for r in rows if r["kind"] == "ceil")
    fp.title_block(p1, an, "C-1", "STRUCTURED CABLING",
                   f"{len(rows)} Cat6 drops ({n_ap} APs)<br>max link {max(r['length'] for r in rows):.0f} m · MDF + 2 IDF")

    p2 = fp.Page("C-2 MDF, Topology & Drop Schedule", "cab2")
    p2.layers[0] = ("1", "Schedule")
    cell = "text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;overflow=visible;" + FONT
    p2.v(drop_table(rows), cell, 30, 25, 470, 600, "1")
    th = "border:0.6px solid #444;padding:0 2px;background:#FFE3E3;"
    td = "border:0.6px solid #999;padding:0 2px;"
    bb = "".join(f'<tr><td style="{td}">{b["frm"]} ({b["sw"]})</td><td style="{td}">{b["to"]}</td>'
                 f'<td style="{td}text-align:right">{b["runs"]}</td><td style="{td}text-align:right">{b["length"]:.1f}</td>'
                 f'</tr>' for b in backbone())
    p2.v('<div style="font-size:9px;font-weight:bold;margin-bottom:2px">BACKBONE SCHEDULE · Cat6, in corridor tray '
         '(1 active + 1 spare run)</div><table style="border-collapse:collapse;width:100%;font-size:6.6px;'
         f'font-family:Arial"><tr><td style="{th}">FROM</td><td style="{th}">TO</td><td style="{th}">RUNS</td>'
         f'<td style="{th}">LENGTH m</td></tr>{bb}</table>', cell, 30, 560, 330, 80, "1")
    rack_elevation(p2, "1", 560, 40)
    cabinet_elevation(p2, "1", 945, 40)
    topology(p2, "1", 560, 395, rows)
    items, total, boxes = write_boq(rows, os.path.join(out_dir, "cabling_boq.csv"))
    fp.title_block(p2, "1", "C-2", "MDF &amp; DROP SCHEDULE",
                   f"Cat6 {total:,.0f} m → {boxes} × 305 m boxes<br>core + 2 distribution + 4 access")
    return [p1, p2], rows, total, boxes
