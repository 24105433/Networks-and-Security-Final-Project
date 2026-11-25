"""L-1 Lighting Layout for Tulay HQ (imported by floorplan_gen.main).

Fixture counts per circuit must match electrical.LIGHTING (the load schedule).
Lumen method: E = N x lumens x UF x MF / area.
"""
import csv
import math
import os
from collections import Counter

import floorplan_gen as fp
import furniture as fu
import electrical as el
from floorplan_gen import X, Y, PX, FONT, TEXT

AMBER = "#D9480F"
GREEN = "#2B8A3E"
LUMENS, WATTS, UF, MF = 4200, 40, 0.6, 0.8   # 40 W, 4,200 lm (105 lm/W) LED panel


def grid(xs, ys):
    """Serpentine order through a fixture grid (keeps the circuit wiring short)."""
    pts = []
    for r, y in enumerate(ys):
        row = [(x, y) for x in xs]
        pts += row if r % 2 == 0 else row[::-1]
    return pts


R3 = (1.33, 4.0, 6.67)
# (circuit, room key, room name, target lux, fixture points)
ROOMS = [
    ("L1", "PRD", "Production floor (W)", 500, grid([0.75 + 1.5 * i for i in range(6)], R3)),
    ("L2", "PRD", "Production floor (E)", 500, grid([0.75 + 1.5 * i for i in range(6, 12)], R3)),
    ("L3", "TRN", "Training room", 500, grid([19, 21, 23, 25], [1, 3, 5, 7])),
    ("L3", "QA", "QA & call recording", 500, grid([27, 29], [1, 3, 5, 7])),
    ("L4", "CNF", "Conference room", 300, grid([31.17, 33.5, 35.83], [1, 3, 5, 7])),
    ("L4", "STO", "Supply storage", 200, grid([38.5], R3)),
    ("L5", "MDF", "MDF / server room", 500, grid([20, 22], [11, 13, 15])),
    ("L5", "IT", "IT office", 500, grid([23.67, 25, 26.33], [11.5])),
    ("L5", "CLN", "Clinic", 500, grid([23.67, 25, 26.33], [14.5])),
    ("L5", "OPS", "Ops manager", 500, grid([27.67, 29, 30.33], [11.5])),
    ("L5", "HR", "HR / admin", 500, grid([27.67, 29, 30.33], [14.5])),
    ("L5", "HUD", "Huddle room", 300, grid([31.67, 33, 34.33], [11.5])),
    ("L5", "PRY", "Prayer / lactation", 200, grid([32.33, 33.67], [14.5])),
    ("L6", "PAN", "Pantry / cafeteria", 300, grid([1.2, 3.6, 6.0, 8.4, 10.8], [19.33, 22.0, 24.67])),
    ("L6", "RCP", "Reception & lobby", 300, grid([13.25, 15.75, 18.25, 20.75], [19.33, 22.0, 24.67])),
    ("L7", "LNG", "Lounge / wellness", 200, grid([23, 25, 27], [20, 24])),
    ("L7", "SLM", "Sleeping qtrs (M)", 100, grid([29.5], [20, 24])),
    ("L7", "SLF", "Sleeping qtrs (F)", 100, grid([32.5], [20, 24])),
    ("L7", "LCK", "Locker room", 200, grid([35, 37, 39], [20, 24])),
    ("L8", "COR", "Corridors", 100, [(1.0, 13.0)] + [(2.5 + 5 * i, 9.0) for i in range(8)] + [(39.0, 13.0)]
     + [(37.5 - 5 * i, 17.0) for i in range(8)]),
    ("L8", "CRM", "Male CR", 200, grid([7], [11, 13, 15])),
    ("L8", "CRF", "Female CR", 200, grid([11], [11, 13, 15])),
    ("L8", "PWD", "PWD CR", 200, [(14.5, 11.5)]),
    ("L8", "JAN", "Janitor", 200, [(14.5, 14.5)]),
    ("L8", "ELE", "Electrical room", 200, [(17.5, 12.2)]),
]
AREA = {r[0]: (r[4] - r[2]) * (r[5] - r[3]) for r in fp.CORE + fp.FITOUT}
AREA["COR"] = 184

# switches: (x, y, label, room keys / circuits they serve, zones)
SWITCHES = [
    (3.2, 7.75, "S2", "L1"), (15.1, 7.75, "S2", "L2"), (20.2, 7.75, "S2", "TRN"), (28.2, 7.75, "S", "QA"),
    (33.1, 7.75, "S2", "CNF"), (39.2, 7.75, "S", "STO"), (21.7, 10.25, "S", "MDF"), (25.2, 10.25, "S", "IT"),
    (29.2, 10.25, "S", "OPS"), (33.2, 10.25, "S", "HUD"), (25.2, 15.75, "S", "CLN"), (29.2, 15.75, "S", "HR"),
    (33.2, 15.75, "S", "PRY"), (7.2, 10.25, "S", "CRM"), (11.2, 10.25, "S", "CRF"), (15.4, 10.25, "S", "PWD"),
    (15.4, 15.75, "S", "JAN"), (18.4, 10.25, "S", "ELE"), (7.1, 18.25, "S2", "PAN"), (18.2, 18.25, "S2", "RCP"),
    (25.2, 18.25, "S", "LNG"), (30.2, 18.25, "SD", "SLM"), (33.2, 18.25, "SD", "SLF"), (37.2, 18.25, "S", "LCK"),
]
EMERGENCY = [(5.0, 9.75), (24.0, 9.75), (14.0, 16.25), (33.0, 17.75), (9.0, 7.7), (22.0, 7.7), (6.0, 25.6),
             (17.0, 25.6), (33.5, 7.7), (36.0, 8.25)]
EXITS = [(3.45, 9.75), (36.45, 9.75), (2.45, 7.7), (19.45, 7.7), (5.9, 18.3), (17.0, 18.3)]


def check_counts():
    have = Counter()
    for c, *_ , pts in ROOMS:
        have[c] += len(pts)
    want = {c: n for c, _, n in el.LIGHTING}
    assert dict(have) == want, (dict(have), want)
    assert len(EMERGENCY) == 10 and len(EXITS) == 6


def lux_rows():
    per_room = {}
    for c, key, name, target, pts in ROOMS:
        k = "PRD" if key == "PRD" else key
        name = "Production floor" if key == "PRD" else name
        r = per_room.setdefault(k, dict(name=name, target=target, n=0, area=AREA[k]))
        r["n"] += len(pts)
    rows = []
    for k, r in per_room.items():
        lux = r["n"] * LUMENS * UF * MF / r["area"]
        rows.append((r["name"], r["area"], r["target"], r["n"], lux, r["n"] * WATTS))
    return rows


def draw(p, layer):
    fix = (f"rounded=0;html=1;fillColor=#FFF4E6;strokeColor={AMBER};strokeWidth=1;")
    wire = (f"html=1;endArrow=none;strokeColor={AMBER};strokeWidth=0.6;edgeStyle=orthogonalEdgeStyle;"
            "rounded=1;")
    s = 0.6 * PX
    ids = {}
    runs = {}
    for c, key, name, target, pts in ROOMS:
        prev = None
        for (x, y) in pts:
            cid = p.v("", fix, X(x) - s / 2, Y(y) - s / 2, s, s, layer)
            p.v("", f"rounded=0;html=1;fillColor=none;strokeColor={AMBER};strokeWidth=0.5;",
                X(x) - s / 4, Y(y) - s / 4, s / 2, s / 2, layer)
            ids[(x, y)] = cid
            if prev:
                p.link(ids[prev], cid, wire, layer)
            prev = (x, y)
        runs.setdefault(c, []).append(pts)
    # join the rooms of one circuit and add one homerun per circuit
    lengths = {}
    for c, groups in runs.items():
        total = 0.0
        for a, b in zip(groups, groups[1:]):
            p.link(ids[a[-1]], ids[b[0]], wire + "dashed=1;", layer)
            total += abs(a[-1][0] - b[0][0]) + abs(a[-1][1] - b[0][1])
        for g in groups:
            total += sum(abs(u[0] - v[0]) + abs(u[1] - v[1]) for u, v in zip(g, g[1:]))
        allpts = [q for g in groups for q in g]
        start = min(allpts, key=lambda q: math.dist(q, el.PANEL_XY))
        total += abs(start[0] - el.PANEL_XY[0]) + abs(start[1] - el.PANEL_XY[1])
        lengths[c] = (total, len(allpts))
        homerun(p, layer, ids[start], start, "LP-" + c)
    # switches and switch legs (to the nearest fixture they control)
    sw_ids = []
    for x, y, lab, target in SWITCHES:
        sid = p.v(f"<b>{lab}</b>", f"ellipse;html=1;fillColor=#FFFFFF;strokeColor={AMBER};fontColor={AMBER};"
                  "fontSize=4.5;" + FONT, X(x) - 4.5, Y(y) - 4.5, 9, 9, layer)
        pts = [q for c, key, _, _, g in ROOMS for q in g if target in (c, key)]
        near = min(pts, key=lambda q: math.dist(q, (x, y)))
        p.link(sid, ids[near], f"html=1;endArrow=none;strokeColor={AMBER};strokeWidth=0.6;dashed=1;curved=1;",
               layer)
        sw_ids.append((lab, math.dist(near, (x, y))))
    for x, y in EMERGENCY:
        p.v("EL", f"rounded=0;html=1;fillColor=#FFFFFF;strokeColor={GREEN};fontColor={GREEN};fontSize=4;"
            "fontStyle=1;" + FONT, X(x) - 7, Y(y) - 3.5, 14, 7, layer)
    for x, y in EXITS:
        p.v("EXIT", f"rounded=0;html=1;fillColor={GREEN};strokeColor={GREEN};fontColor=#FFFFFF;fontSize=4;"
            "fontStyle=1;" + FONT, X(x) - 8, Y(y) - 3.5, 16, 7, layer)
    return lengths, sw_ids


def homerun(p, layer, src_id, pt, tag):
    x, y = pt
    dx, dy = el.PANEL_XY[0] - x, el.PANEL_XY[1] - y
    d = math.hypot(dx, dy) or 1
    tx, ty = x + dx / d * 1.0, y + dy / d * 1.0
    cid = p.nid()
    p.cells.append(
        f'<mxCell id="{cid}" value="" style="html=1;endArrow=block;endSize=3;strokeColor={AMBER};'
        f'strokeWidth=0.8;edgeStyle=none;" edge="1" parent="{layer}" source="{src_id}">'
        f'<mxGeometry relative="1" as="geometry"><mxPoint x="{X(tx)}" y="{Y(ty)}" as="targetPoint"/>'
        f'</mxGeometry></mxCell>')
    lx, ly = x + dx / d * 1.5, y + dy / d * 1.5
    p.v(f"<b>{tag}</b>", TEXT + f"fontSize=4.5;fontColor={AMBER};", X(lx) - 14, Y(ly) - 4, 28, 8, layer)


def legend(p, layer):
    x, y = 990, 180
    p.v("<b>LEGEND</b>", TEXT + "fontSize=9;align=left;", x, y, 120, 14, layer)
    rows = [
        (f"rounded=0;html=1;fillColor=#FFF4E6;strokeColor={AMBER};", 12, 12, "",
         "LED panel 600×600, 40 W, 4,200 lm"),
        (f"ellipse;html=1;fillColor=#FFFFFF;strokeColor={AMBER};fontColor={AMBER};fontSize=4.5;fontStyle=1;",
         9, 9, "S", "Switch (S2 = 2-gang, SD = dimmer)"),
        (f"rounded=0;html=1;fillColor=#FFFFFF;strokeColor={GREEN};fontColor={GREEN};fontSize=4;fontStyle=1;",
         14, 7, "EL", "Emergency light, 90 min battery"),
        (f"rounded=0;html=1;fillColor={GREEN};strokeColor={GREEN};fontColor=#FFFFFF;fontSize=4;fontStyle=1;",
         16, 7, "EXIT", "Exit sign (LED, battery)"),
    ]
    yy = y + 18
    for style, w, h, lab, txt in rows:
        p.v(lab, style + FONT, x + 13 - w / 2, yy + 6 - h / 2, w, h, layer)
        p.v(txt, TEXT + "fontSize=7;align=left;", x + 32, yy, 135, 12, layer)
        yy += 17
    for style, txt in ((f"html=1;endArrow=none;strokeColor={AMBER};strokeWidth=0.6;", "Circuit wiring"),
                       (f"html=1;endArrow=none;strokeColor={AMBER};strokeWidth=0.6;dashed=1;", "Switch leg"),
                       (f"html=1;endArrow=block;endSize=3;strokeColor={AMBER};", "Homerun to panel LP")):
        p.line(x, yy + 6, x + 26, yy + 6, style, "", layer)
        p.v(txt, TEXT + "fontSize=7;align=left;", x + 32, yy, 135, 12, layer)
        yy += 17
    notes = ("<b>NOTES</b><br>1. Fixtures recessed in ceiling at 2.70 m, 4000 K.<br>"
             f"2. Lumen method: E = N × {LUMENS:,} lm × UF {UF} × MF {MF} ÷ area.<br>"
             "3. Circuits LP-L1…L9: 2P 15AT, 2.0 mm² THHN (see E-2).<br>"
             "4. Corridors on 24/7 via timer at LP; sleeping rooms dimmable.<br>"
             "5. Emergency lights and exit signs on unswitched circuit L9.")
    p.v(notes, TEXT + "fontSize=6.5;align=left;verticalAlign=top;", x, yy + 4, 165, 100, layer)


def schedule(p, layer, rows):
    tot_w = sum(r[5] for r in rows)
    lines = [f"<b>{n}</b> {a:g} m² · target {t} lx · {k} × 40 W → <b>{lux:.0f} lx</b>"
             for n, a, t, k, lux, w in rows]
    head = (f"<b>ILLUMINATION SCHEDULE</b> (lumen method) · total {sum(r[3] for r in rows)} panels = "
            f"<b>{tot_w / 1000:.2f} kW</b> · {tot_w / 1040:.1f} W/m² over 1,040 m²")
    p.v(head, TEXT + "fontSize=8;align=left;", X(0), 690, 800, 12, layer)
    per = -(-len(lines) // 3)
    for c in range(3):
        p.v("<br>".join(lines[c * per:(c + 1) * per]), TEXT + "fontSize=6.5;align=left;verticalAlign=top;",
            X(0) + c * 290, 704, 288, 110, layer)


def write_boq(lengths, sw_ids, path):
    n_fix = sum(n for _, n in lengths.values())
    gangs = Counter(lab for lab, _ in sw_ids)
    wire = conduit = 0.0
    for run, n in lengths.values():
        length = run + 1.5 * n + 3.0
        conduit += length
        wire += 3 * length * 1.1
    legs = sum(d + 3.0 for _, d in sw_ids)
    conduit += legs
    wire += 3 * legs * 1.1
    rows = [
        ("LED panel 600×600 mm, 40 W, 4,200 lm (105 lm/W), 4000 K, recessed", "pc", n_fix),
        ("Emergency light, twin-head LED, 90 min battery", "pc", len(EMERGENCY)),
        ("Exit sign, LED with battery", "pc", len(EXITS)),
        ("Switch, 1-gang, with plate", "pc", gangs["S"]),
        ("Switch, 2-gang, with plate", "pc", gangs["S2"]),
        ("Dimmer switch (sleeping quarters)", "pc", gangs["SD"]),
        ("Time switch for corridor lighting (at LP)", "pc", 1),
        ("Octagonal junction box for fixtures", "pc", n_fix),
        ("Utility box for switches", "pc", len(sw_ids)),
        ("THHN Cu wire 2.0 mm² (lighting circuits + switch legs)", "m", round(wire)),
        ("PVC conduit 20 mm with fittings (lighting)", "m", round(conduit)),
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["item", "unit", "qty"])
        wr.writerows(rows)
    return rows


def build(out_dir):
    check_counts()
    p = fp.Page("L-1 Lighting Layout", "light")
    p.layers[0] = ("1", "Base plan (gray)")
    ll = p.layer("light-items", "Lighting & switching")
    an = p.layer("light-ann", "Legend, Schedule & Title")
    fu.base_gray(p)
    lengths, sw_ids = draw(p, ll)
    rows = lux_rows()
    legend(p, an)
    schedule(p, an, rows)
    fp.north_and_scale(p, an)
    n = sum(r[3] for r in rows)
    fp.title_block(p, an, "L-1", "LIGHTING LAYOUT",
                   f"{n} LED panels · {n * WATTS / 1000:.2f} kW<br>{len(EMERGENCY)} EL · {len(EXITS)} exit signs")
    boq = write_boq(lengths, sw_ids, os.path.join(out_dir, "lighting_boq.csv"))
    return p, rows, boq
