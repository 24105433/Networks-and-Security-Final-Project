"""Generates plans/tulay-hq-floor-plan.drawio (Before + After pages).

Tulay Contact Solutions, Inc. - Cebu HQ, one floor, 40 m x 26 m = 1,040 sqm.
Scale: 1 m = 20 px (about 1:200 on an A4 landscape page). Units below are metres.
Run:  py -I plans/src/floorplan_gen.py
"""
import os
from xml.sax.saxutils import quoteattr

PX = 20          # px per metre
OX, OY = 120, 110  # drawing origin (top-left of building) in px
W, H = 40, 26      # building size in metres
EXT_T = 0.3        # exterior wall thickness (m)

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "tulay-hq-floor-plan.drawio")


def X(m):
    return round(OX + m * PX, 2)


def Y(m):
    return round(OY + m * PX, 2)


class Page:
    def __init__(self, name, pid):
        self.name, self.pid, self.cells, self.n = name, pid, [], 0
        self.layers = [("1", "Walls & Openings")]

    def layer(self, lid, name):
        self.layers.append((lid, name))
        return lid

    def nid(self):
        self.n += 1
        return f"{self.pid}-{self.n}"

    def v(self, value, style, x, y, w, h, parent="1"):
        cid = self.nid()
        self.cells.append(
            f'<mxCell id="{cid}" value={quoteattr(value)} style={quoteattr(style)} '
            f'vertex="1" parent="{parent}"><mxGeometry x="{x}" y="{y}" width="{w}" '
            f'height="{h}" as="geometry"/></mxCell>')
        return cid

    def line(self, x1, y1, x2, y2, style, value="", parent="1"):
        cid = self.nid()
        self.cells.append(
            f'<mxCell id="{cid}" value={quoteattr(value)} style={quoteattr(style)} '
            f'edge="1" parent="{parent}"><mxGeometry relative="1" as="geometry">'
            f'<mxPoint x="{x1}" y="{y1}" as="sourcePoint"/>'
            f'<mxPoint x="{x2}" y="{y2}" as="targetPoint"/></mxGeometry></mxCell>')
        return cid

    def link(self, src, dst, style, parent="1"):
        """Edge between two existing vertices."""
        cid = self.nid()
        self.cells.append(
            f'<mxCell id="{cid}" value="" style={quoteattr(style)} edge="1" parent="{parent}" '
            f'source="{src}" target="{dst}"><mxGeometry relative="1" as="geometry"/></mxCell>')
        return cid

    def xml(self):
        layers = ['<mxCell id="0"/>']
        for lid, name in self.layers:
            layers.append(f'<mxCell id="{lid}" value={quoteattr(name)} parent="0"/>')
        return (f'<diagram name={quoteattr(self.name)} id="{self.pid}">'
                '<mxGraphModel dx="1200" dy="850" grid="0" gridSize="10" guides="1" '
                'tooltips="1" connect="0" arrows="0" fold="1" page="1" pageScale="1" '
                'pageWidth="1169" pageHeight="827" background="#FFFFFF" math="0" shadow="0">'
                '<root>' + "".join(layers) + "".join(self.cells) + '</root></mxGraphModel></diagram>')


FONT = "fontFamily=Arial;"
EXIST = "rounded=0;html=1;fillColor=none;strokeColor=#1A1A1A;strokeWidth=3;"
NEW = "rounded=0;html=1;fillColor=none;strokeColor=#2B6CB0;strokeWidth=1.6;"
GAP = "rounded=0;html=1;fillColor=#FFFFFF;strokeColor=none;"
TEXT = "text;html=1;align=center;verticalAlign=middle;whiteSpace=wrap;" + FONT

# ---------------------------------------------------------------- rooms
# (key, label, x0, y0, x1, y1, existing?)
CORE = [
    ("ST1", "STAIR 1<br>(fire exit)", 2, 10, 5, 16),
    ("CRM", "MALE CR", 5, 10, 9, 16),
    ("CRF", "FEMALE CR", 9, 10, 13, 16),
    ("PWD", "PWD CR", 13, 10, 16, 13),
    ("JAN", "JANITOR", 13, 13, 16, 16),
    ("ELE", "ELEC.<br>ROOM", 16, 10, 19, 13),
    ("LFT", "ELEVATOR", 16, 13, 19, 16),
    ("ST2", "STAIR 2<br>(fire exit)", 35, 10, 38, 16),
]
FITOUT = [
    ("PRD", "<b>PRODUCTION FLOOR</b><br>10 agents + 2 team leaders<br>(space for 10 more seats)", 0, 0, 18, 8),
    ("TRN", "<b>TRAINING ROOM</b><br>10 seats", 18, 0, 26, 8),
    ("QA", "<b>QA &amp; CALL<br>RECORDING</b>", 26, 0, 30, 8),
    ("CNF", "<b>CONFERENCE<br>ROOM</b><br>14 pax", 30, 0, 37, 8),
    ("STO", "<b>SUPPLY<br>STORAGE</b>", 37, 0, 40, 8),
    ("MDF", "<b>MDF /<br>SERVER<br>ROOM</b>", 19, 10, 23, 16),
    ("IT", "<b>IT OFFICE</b>", 23, 10, 27, 13),
    ("CLN", "<b>CLINIC</b>", 23, 13, 27, 16),
    ("OPS", "<b>OPS<br>MANAGER</b>", 27, 10, 31, 13),
    ("HR", "<b>HR / ADMIN</b>", 27, 13, 31, 16),
    ("HUD", "<b>HUDDLE<br>ROOM</b>", 31, 10, 35, 13),
    ("PRY", "<b>PRAYER /<br>LACTATION</b>", 31, 13, 35, 16),
    ("PAN", "<b>PANTRY / CAFETERIA</b><br>24 seats", 0, 18, 12, 26),
    ("RCP", "<b>RECEPTION &amp; LOBBY</b>", 12, 18, 22, 26),
    ("LNG", "<b>LOUNGE /<br>WELLNESS</b>", 22, 18, 28, 26),
    ("SLM", "<b>SLEEPING<br>QTRS (M)</b>", 28, 18, 31, 26),
    ("SLF", "<b>SLEEPING<br>QTRS (F)</b>", 31, 18, 34, 26),
    ("LCK", "<b>LOCKER<br>ROOM</b>", 34, 18, 40, 26),
]

# doors: (x_left_m, width_m, wall_y_m, swing 'down'|'up', double?)
CORE_DOORS = [(3.0, .9, 10, "down"), (6.0, .9, 10, "down"), (10.0, .9, 10, "down"),
              (14.0, .9, 10, "down"), (17.0, .9, 10, "down"), (14.0, .9, 16, "up"),
              (36.0, .9, 10, "down")]
FITOUT_DOORS = [(2.0, .9, 8, "up"), (13.0, 1.8, 8, "up"), (19.0, .9, 8, "up"),
                (27.0, .9, 8, "up"), (31.0, 1.8, 8, "up"), (38.0, .9, 8, "up"),
                (20.5, .9, 10, "down"), (24.0, .9, 10, "down"), (28.0, .9, 10, "down"),
                (32.0, .9, 10, "down"), (24.0, .9, 16, "up"), (28.0, .9, 16, "up"),
                (32.0, .9, 16, "up"), (5.0, 1.8, 18, "down"), (16.1, 1.8, 18, "down"),
                (24.0, .9, 18, "down"), (29.0, .9, 18, "down"), (32.0, .9, 18, "down"),
                (36.0, .9, 18, "down")]
ELEVATOR_OPENING = (17.0, 1.2, 16)

# windows: (side, start_m, end_m); side N/S runs along x, W/E runs along y
WINDOWS = [("N", 1, 4), ("N", 5.5, 8.5), ("N", 10, 13), ("N", 14.5, 17), ("N", 19, 21.5),
           ("N", 22.5, 25), ("N", 27, 29), ("N", 31, 33), ("N", 34, 36),
           ("S", 1, 4), ("S", 6.5, 9.5), ("S", 13, 16), ("S", 18, 21), ("S", 23.5, 26.5),
           ("S", 28.5, 30.5), ("S", 31.5, 33.5), ("S", 36, 38),
           ("W", 2, 6), ("W", 11.5, 14.5), ("W", 20, 24), ("E", 11.5, 14.5)]

COLUMNS_X = [0, 8, 16, 24, 32, 40]
COLUMNS_Y = [0, 13, 26]


def area(r):
    return (r[4] - r[2]) * (r[5] - r[3])


# ---------------------------------------------------------------- drawing helpers
def shell(p):
    """Exterior wall (filled band), columns, windows."""
    t = EXT_T * PX
    p.v("", "rounded=0;html=1;fillColor=#1A1A1A;strokeColor=none;", X(0), Y(0), W * PX, H * PX)
    p.v("", "rounded=0;html=1;fillColor=#FFFFFF;strokeColor=none;", X(0) + t, Y(0) + t,
        W * PX - 2 * t, H * PX - 2 * t)
    c = 0.6 * PX
    for cx in COLUMNS_X:
        for cy in COLUMNS_Y:
            x = min(max(X(cx) - c / 2, X(0)), X(W) - c)
            y = min(max(Y(cy) - c / 2, Y(0)), Y(H) - c)
            p.v("", "rounded=0;html=1;fillColor=#4D4D4D;strokeColor=#1A1A1A;", x, y, c, c)
    ws = "html=1;shape=mxgraph.floorplan.window;fillColor=#FFFFFF;strokeColor=#1A1A1A;"
    for side, a, b in WINDOWS:
        if side == "N":
            p.v("", ws, X(a), Y(0), (b - a) * PX, t)
        elif side == "S":
            p.v("", ws, X(a), Y(H) - t, (b - a) * PX, t)
        elif side == "W":
            p.v("", ws + "direction=south;", X(0), Y(a), t, (b - a) * PX)
        else:
            p.v("", ws + "direction=south;", X(W) - t, Y(a), t, (b - a) * PX)


def rooms(p, rooms_, style):
    for r in rooms_:
        p.v("", style, X(r[2]), Y(r[3]), (r[4] - r[2]) * PX, (r[5] - r[3]) * PX)


def doors(p, ds, wall_px):
    for x, w, wy, swing in ds:
        p.v("", GAP, X(x), Y(wy) - wall_px / 2 - 1, w * PX, wall_px + 2)
        shape = "doorDouble" if w > 1.2 else "doorLeft"
        style = (f"html=1;shape=mxgraph.floorplan.{shape};fillColor=#FFFFFF;"
                 "strokeColor=#1A1A1A;strokeWidth=1;")
        dw = w * PX
        dh = dw * (85 / 160 if shape == "doorDouble" else 85 / 80)
        if swing == "down":
            p.v("", style, X(x), Y(wy) - 2, dw, dh)
        else:
            p.v("", style + "flipV=1;", X(x), Y(wy) - dh + 2, dw, dh)


def stairs_and_lift(p):
    st = "html=1;shape=mxgraph.floorplan.stairs;direction=south;fillColor=#FFFFFF;strokeColor=#1A1A1A;"
    for x0 in (2, 35):
        p.v("", st, X(x0 + 0.3), Y(11.4), 2.4 * PX, 4.3 * PX)
    p.v("", "html=1;shape=mxgraph.floorplan.elevator;fillColor=#FFFFFF;strokeColor=#1A1A1A;",
        X(16.6), Y(13.75), 1.8 * PX, 1.8 * PX)
    x, w, wy = ELEVATOR_OPENING
    p.v("", GAP, X(x), Y(wy) - 3, w * PX, 6)


def label(p, r, layer, show_area=True, size=9):
    w, h = (r[4] - r[2]), (r[5] - r[3])
    small = min(w, h) <= 3
    fs = 7 if small else size
    a = f"<br><font style=\"font-size:{fs - 1}px\">{area(r):g} sqm</font>" if show_area else ""
    if r[0] in ("ST1", "ST2"):  # top landing, beside the door swing (door at x+1.0..x+1.9), clear of the treads
        p.v(r[1].replace("(fire exit)", "fire exit"), TEXT + "fontSize=4.5;fontColor=#1A1A1A;align=left;",
            X(r[2] + 1.95), Y(r[3]) + 2, 1.05 * PX, 15, layer)
        return
    if r[0] == "LFT":  # symbol fills the room: small label on top
        p.v(r[1], TEXT + "fontSize=6;", X(r[2]), Y(r[3]) + 1, w * PX, 12, layer)
        return
    top = "verticalAlign=top;spacingTop=16;" if r[0] in ("CRM", "CRF") else ""  # clear of column
    if r[0] == "ELE":   # door swings in at the top: label at the bottom of the room
        top = "verticalAlign=bottom;spacingBottom=2;"
    p.v(r[1] + a, TEXT + f"fontSize={fs};fontColor=#1A1A1A;" + top,
        X(r[2]) + 2, Y(r[3]) + 2, w * PX - 4, h * PX - 4, layer)


def dims(p, layer, bands=True):
    st = ("html=1;endArrow=dash;startArrow=dash;endSize=6;startSize=6;strokeWidth=0.75;"
          "strokeColor=#1A1A1A;fontSize=9;labelBackgroundColor=#FFFFFF;" + FONT)
    yt = Y(0) - 22
    p.line(X(0), yt, X(W), yt, st, "40.00 m", layer)
    for i in range(5):
        p.line(X(i * 8), yt + 12, X(i * 8 + 8), yt + 12, st + "fontSize=8;", "8.00", layer)
    xl = X(0) - 30
    p.line(xl, Y(0), xl, Y(H), st + "horizontal=0;", "26.00 m", layer)
    if bands:
        xr = X(W) + 22
        y0 = 0
        for d, lab in ((8, "8.00"), (2, "2.00"), (6, "6.00"), (2, "2.00"), (8, "8.00")):
            p.line(xr, Y(y0), xr, Y(y0 + d), st + "fontSize=8;horizontal=0;", lab, layer)
            y0 += d


def north_and_scale(p, layer):
    p.v("", "triangle;direction=north;html=1;fillColor=#1A1A1A;strokeColor=#1A1A1A;",
        1060, 112, 22, 30, layer)
    p.v("<b>N</b>", TEXT + "fontSize=12;", 1056, 144, 30, 16, layer)
    bx, by = X(0), Y(H) + 26
    for i in range(4):
        fill = "#1A1A1A" if i % 2 == 0 else "#FFFFFF"
        p.v("", f"rounded=0;html=1;fillColor={fill};strokeColor=#1A1A1A;", bx + i * 2.5 * PX, by,
            2.5 * PX, 6, layer)
    for m in (0, 5, 10):
        p.v(f"{m}", TEXT + "fontSize=8;", bx + m * PX - 10, by + 7, 20, 12, layer)
    p.v("m", TEXT + "fontSize=8;align=left;", bx + 10 * PX + 6, by + 7, 20, 12, layer)
    p.v("SCALE ≈ 1:200 on A4", TEXT + "fontSize=8;align=left;", bx + 10 * PX + 26, by - 3, 140, 12,
        layer)


def title_block(p, layer, sheet, title, note):
    tb = ("rounded=0;html=1;whiteSpace=wrap;align=left;verticalAlign=top;spacingLeft=6;"
          "spacingTop=4;fillColor=#FFFFFF;strokeColor=#1A1A1A;fontSize=9;" + FONT)
    x, w = 990, 165
    p.v("<b>PROPOSED STRUCTURED<br>CABLING PLAN</b>", tb, x, 470, w, 36, layer)
    p.v("<b>TULAY CONTACT SOLUTIONS, INC.</b><br>Cebu HQ · Cebu IT Park,<br>Cebu City", tb,
        x, 506, w, 46, layer)
    p.v(f"<b>{title}</b><br>{note}", tb, x, 552, w, 46, layer)
    p.v(f"Sheet <b>{sheet}</b> · Nov 2026<br>Drawn by: Group 1", tb, x, 598, w, 32, layer)


def legend(p, layer, fitout):
    x, y = 990, 190
    p.v("<b>LEGEND</b>", TEXT + "fontSize=9;align=left;", x, y, 120, 14, layer)
    rows = [("line", "#1A1A1A", 3, "Existing wall / core")]
    if fitout:
        rows.append(("line", "#2B6CB0", 1.6, "New partition (fit-out)"))
    rows += [("door", None, None, "Door"), ("window", None, None, "Window"),
             ("col", None, None, "Column 0.6 × 0.6 m")]
    yy = y + 20
    for kind, col, sw, txt in rows:
        if kind == "line":
            p.line(x, yy + 6, x + 26, yy + 6, f"html=1;endArrow=none;strokeColor={col};strokeWidth={sw};",
                   "", layer)
        elif kind == "door":
            p.v("", "html=1;shape=mxgraph.floorplan.doorLeft;fillColor=#FFFFFF;strokeColor=#1A1A1A;",
                x + 6, yy - 2, 16, 17, layer)
        elif kind == "window":
            p.v("", "html=1;shape=mxgraph.floorplan.window;fillColor=#FFFFFF;strokeColor=#1A1A1A;",
                x, yy + 3, 26, 6, layer)
        else:
            p.v("", "rounded=0;html=1;fillColor=#4D4D4D;strokeColor=#1A1A1A;", x + 7, yy, 12, 12, layer)
        p.v(txt, TEXT + "fontSize=8;align=left;", x + 32, yy, 130, 14, layer)
        yy += 22


# ---------------------------------------------------------------- pages
def before():
    p = Page("A-1 Before (bare floor plate)", "before")
    lab = p.layer("before-lbl", "Labels & Dimensions")
    shell(p)
    rooms(p, CORE, EXIST)
    doors(p, CORE_DOORS, 3)
    stairs_and_lift(p)
    for r in CORE:
        label(p, r, lab)
    p.v("<b>OPEN FLOOR AREA</b><br>bare shell, to be fitted out", TEXT + "fontSize=11;fontColor=#555555;",
        X(4), Y(2), 32 * PX, 4 * PX, lab)
    p.v("<b>OPEN FLOOR AREA</b><br>bare shell, to be fitted out", TEXT + "fontSize=11;fontColor=#555555;",
        X(4), Y(20), 32 * PX, 4 * PX, lab)
    dims(p, lab, bands=False)
    north_and_scale(p, lab)
    legend(p, lab, fitout=False)
    title_block(p, lab, "A-1", "FLOOR PLAN: BEFORE", "Base building: core only<br>Gross area 1,040 sqm")
    return p


def after():
    p = Page("A-2 After (Tulay HQ layout)", "after")
    lab = p.layer("after-lbl", "Room Labels")
    ann = p.layer("after-dim", "Dimensions & Title")
    shell(p)
    rooms(p, FITOUT, NEW)
    rooms(p, CORE, EXIST)
    doors(p, CORE_DOORS + FITOUT_DOORS, 3)
    stairs_and_lift(p)
    for r in CORE + FITOUT:
        label(p, r, lab)
    cs = TEXT + "fontSize=8;fontColor=#555555;"
    p.v("CORRIDOR 2.0 m", cs, X(2), Y(8), 6 * PX, 2 * PX, lab)
    p.v("CORRIDOR 2.0 m", cs, X(24), Y(8), 6 * PX, 2 * PX, lab)
    p.v("CORRIDOR 2.0 m", cs, X(2), Y(16), 6 * PX, 2 * PX, lab)
    p.v("CORRIDOR 2.0 m", cs, X(28), Y(16), 6 * PX, 2 * PX, lab)
    p.v("▲ main entry<br>from elevator", cs + "fontSize=7;", X(15.5), Y(19.15), 3 * PX, 1.4 * PX, lab)
    dims(p, ann)
    north_and_scale(p, ann)
    legend(p, ann, fitout=True)
    title_block(p, ann, "A-2", "FLOOR PLAN: AFTER", "20 users (10 agents, 10 staff)<br>Gross area 1,040 sqm")
    return p


def main():
    total = sum(area(r) for r in CORE + FITOUT) + 184  # corridors: 80+80+12+12
    assert total == W * H, total
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import furniture
    import electrical
    furn_page, counts = furniture.build()
    import csv
    with open(os.path.join(os.path.dirname(OUT), "furniture_schedule.csv"), "w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["code", "item", "qty"])
        for code, desc in list(furniture.DESC.items()) + list(furniture.AC_DESC.items()):
            if counts[code]:
                wr.writerow([code, desc, counts[code]])
    elec_pages, circuits, summary, boq = electrical.build(os.path.dirname(OUT))
    import lighting
    light_page, lux, _ = lighting.build(os.path.dirname(OUT))
    for name, sqm, target, n, e, w in lux:
        flag = "" if e >= 0.8 * target else "  <-- low"
        print(f"  {name:22s} {sqm:6.0f} m2  target {target:4d}  {n:3d} fx  {e:5.0f} lx  {w:5d} W{flag}")
    import cabling
    cab_pages, drops, cat6_m, boxes = cabling.build(os.path.dirname(OUT))
    print(f"cabling: {len(drops)} drops, Cat6 {cat6_m:.0f} m ({boxes} boxes), max {max(d['length'] for d in drops)} m")
    pages = [before(), after(), furn_page] + elec_pages + [light_page] + cab_pages
    for k in ("LP", "PP", "ACP", "MDP"):
        v = summary[k]
        print(f"{k}: connected {v['conn']:,.0f} VA, demand {v['demand']:,.0f} VA, {v['amps']:.1f} A, "
              f"main 3P {v['at']}AT, feeder {v['wire']} mm2, phases {dict(v['phases'])}")
    xml = '<mxfile host="Electron" type="device">' + "".join(p.xml() for p in pages) + '</mxfile>'
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(xml)
    print("wrote", OUT, "rooms+corridors =", total, "sqm")
    print("furniture:", dict(sorted(counts.items(), key=lambda kv: (kv[0][0], int(kv[0].split('-')[-1].lstrip('F'))))))


if __name__ == "__main__":
    main()
