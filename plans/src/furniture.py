"""A-3 Furniture & Fixtures plan for Tulay HQ (imported by floorplan_gen.main).

Same grid as the floor plan (1 m = 20 px), so the furniture layer lines up as a
tracing-paper overlay. Hide the 'Base plan' layer to print the overlay alone.
"""
from collections import Counter

import floorplan_gen as fp
from floorplan_gen import X, Y, PX, FONT, TEXT

BROWN = "#8A5A2B"
TEAL = "#0B7285"
FILL = "#FFF7EE"
RECT = f"rounded=0;html=1;fillColor={FILL};strokeColor={BROWN};strokeWidth=1;"

DESC = {
    "F1": "Agent workstation 1.2×0.7 m, 1.2 m partition",
    "F2": "Ergonomic task chair",
    "F3": "Team leader desk 1.4×0.7 m",
    "F4": "Training desk 1.2×0.6 m",
    "F5": "Trainer desk 1.4×0.7 m",
    "F6": "Conference table 4.8×1.2 m",
    "F7": "Conference chair, mid-back",
    "F8": "Office desk 1.2–1.6 m",
    "F9": "Visitor / meeting chair",
    "F10": "Filing / storage cabinet",
    "F11": "Steel shelving 1.2 m, 5-tier",
    "F12": "Meeting table (QA, huddle)",
    "F13": "Cafeteria table 1.2×0.8 m",
    "F14": "Cafeteria chair",
    "F15": "Pantry counter 5 m w/ sink",
    "F16": "Refrigerator",
    "F17": "Reception counter 3.0 m",
    "F18": "Sofa, 3-seater",
    "F19": "Armchair",
    "F20": "Coffee / side table",
    "F21": "Single bed w/ foam (nap)",
    "F22": "Steel locker, 3-door",
    "F23": "Locker bench 2.0 m",
    "F24": "55-inch TV display",
    "F25": "Projector screen + whiteboard",
    "F26": "Multifunction printer/copier",
    "F27": "Water dispenser",
    "F28": "Clinic examination bed",
    "F29": "Medicine cabinet",
    "F30": "42U server rack (in cabling cost)",
    "F31": "Fire extinguisher ABC 10 lb",
    "F32": "Fire extinguisher CO2 (MDF)",
    "F33": "Indoor plant",
    "F34": "Microwave oven 25 L, 1,200 W",
}
AC_DESC = {
    "AC-1": "Ceiling cassette 3.0 TR",
    "AC-2": "Ceiling cassette 2.0 TR",
    "AC-3": "Wall split 2.5 HP, inverter",
    "AC-4": "Wall split 2.0 HP, inverter",
    "AC-5": "Wall split 1.5 HP, inverter",
    "AC-6": "Wall split 1.0 HP, inverter",
}
ROT = {"S": 0, "W": 90, "N": 180, "E": 270}  # stencil chairs face south by default


class Furn:
    def __init__(self, page, layer):
        self.p, self.l, self.count = page, layer, Counter()

    def rect(self, code, x, y, w, h, label="", extra=""):
        if code:
            self.count[code] += 1
        self.p.v(label, RECT + "fontSize=5;fontColor=" + BROWN + ";" + FONT + extra,
                 X(x), Y(y), w * PX, h * PX, self.l)

    def stencil(self, code, shape, cx, cy, w, h, rot=0, extra=""):
        if code:
            self.count[code] += 1
        style = (f"html=1;shape=mxgraph.floorplan.{shape};fillColor={FILL};strokeColor={BROWN};"
                 f"strokeWidth=1;rotation={rot};" + extra)
        self.p.v("", style, X(cx - w / 2), Y(cy - h / 2), w * PX, h * PX, self.l)

    def chair(self, code, cx, cy, facing, size=0.55):
        shape = "office_chair" if code == "F2" else "chair"
        self.stencil(code, shape, cx, cy, size, size, ROT[facing])

    def cassette(self, tag, cx, cy):
        self.count[tag] += 1
        s = 0.84
        self.p.v(f"<b>{tag}</b>", f"rounded=0;html=1;fillColor=none;strokeColor={TEAL};dashed=1;"
                 f"strokeWidth=1.2;fontSize=5;fontColor={TEAL};" + FONT,
                 X(cx - s / 2), Y(cy - s / 2), s * PX, s * PX, self.l)

    def split(self, tag, x, y, w, h, tx, ty):
        """Wall unit bar (x,y,w,h in m) and its tag at (tx,ty)."""
        self.count[tag] += 1
        self.p.v("", f"rounded=0;html=1;fillColor={TEAL};strokeColor=none;",
                 X(x), Y(y), w * PX, h * PX, self.l)
        self.p.v(f"<b>{tag}</b>", TEXT + f"fontSize=5;fontColor={TEAL};", X(tx) - 12, Y(ty) - 4,
                 24, 8, self.l)

    def extinguisher(self, code, cx, cy):
        self.count[code] += 1
        self.p.v("FE" if code == "F31" else "CO2",
                 "ellipse;html=1;fillColor=#C92A2A;strokeColor=none;fontColor=#FFFFFF;fontSize=4;"
                 "fontStyle=1;" + FONT, X(cx) - 4, Y(cy) - 4, 8, 8, self.l)

    def note(self, text, x, y, w, h, size=5, color=BROWN, extra=""):
        self.p.v(text, TEXT + f"fontSize={size};fontColor={color};" + extra, X(x), Y(y), w * PX,
                 h * PX, self.l)


def place(f):
    # ---- Production floor (0-18 x 0-8)
    for i in range(5):
        f.rect("F1", 3.0 + 1.2 * i, 3.25, 1.2, 0.7)
        f.chair("F2", 3.6 + 1.2 * i, 2.9, "S")
        f.rect("F1", 3.0 + 1.2 * i, 4.05, 1.2, 0.7)
        f.chair("F2", 3.6 + 1.2 * i, 5.1, "N")
    f.rect(None, 3.0, 3.95, 6.0, 0.1, extra="fillColor=" + BROWN + ";")
    f.rect(None, 10.0, 3.25, 6.0, 1.5, "FUTURE POD (10 seats)",
           "dashed=1;fillColor=none;strokeColor=#999999;fontColor=#999999;fontSize=6;")
    for x in (4.0, 6.2):
        f.rect("F3", x, 6.3, 1.4, 0.7)
        f.chair("F2", x + 0.7, 7.35, "N")
    f.stencil("F26", "copier", 1.05, 6.5, 1.1, 0.6)
    f.stencil("F27", "water_cooler_2", 0.75, 1.2, 0.4, 0.4)
    f.stencil("F33", "plant", 17.4, 0.75, 0.5, 0.5)
    f.cassette("AC-1", 6.0, 1.7)
    f.cassette("AC-1", 13.0, 1.7)
    f.note("F1 ×10 agents", 3.0, 5.45, 3.0, 0.5)
    f.note("F3 team leaders", 4.0, 5.85, 3.6, 0.45)

    # ---- Training room (18-26 x 0-8)
    f.rect("F25", 20.0, 0.32, 4.0, 0.12)
    f.rect("F5", 21.3, 1.1, 1.4, 0.7)
    f.chair("F2", 22.0, 0.8, "S")
    for ry in (2.8, 4.8):
        for i in range(5):
            f.rect("F4", 19.0 + 1.2 * i, ry, 1.2, 0.6)
            f.chair("F2", 19.6 + 1.2 * i, ry + 0.95, "N")
    f.cassette("AC-1", 22.0, 6.9)

    # ---- QA & recording (26-30 x 0-8)
    for x in (26.5, 28.3):
        f.rect("F8", x, 0.45, 1.2, 0.7)
        f.chair("F2", x + 0.6, 1.5, "N")
    f.rect("F10", 29.15, 2.8, 0.5, 0.6)
    f.rect("F12", 27.2, 4.6, 1.6, 0.8)
    for cx in (27.6, 28.4):
        f.chair("F9", cx, 4.25, "S")
        f.chair("F9", cx, 5.75, "N")
    f.split("AC-4", 26.05, 3.0, 0.25, 1.0, 26.75, 3.5)

    # ---- Conference (30-37 x 0-8)
    f.rect("F24", 32.6, 0.3, 1.8, 0.12)
    f.rect("F6", 32.9, 1.6, 1.2, 4.8)
    for cy in (2.0, 2.8, 3.6, 4.4, 5.2, 6.0):
        f.chair("F7", 32.55, cy, "E")
        f.chair("F7", 34.45, cy, "W")
    f.chair("F7", 33.5, 1.25, "S")
    f.chair("F7", 33.5, 6.75, "N")
    f.rect("F10", 36.2, 2.5, 0.5, 3.0)
    f.cassette("AC-1", 35.4, 1.2)

    # ---- Supply storage (37-40 x 0-8)
    for y in (0.6, 1.9, 3.2, 4.5):
        f.rect("F11", 39.2, y, 0.5, 1.2)
    for y in (0.6, 1.9):
        f.rect("F11", 37.3, y, 0.5, 1.2)

    # ---- MDF / server room (19-23 x 10-16)
    f.rect("F30", 20.0, 12.4, 0.6, 1.0, "R1", "fontSize=5;")
    f.rect("F30", 20.8, 12.4, 0.6, 1.0, "R2", "fontSize=5;")
    f.note("see cabling plan", 19.6, 13.5, 2.8, 0.5, 4.5, "#777777")
    f.split("AC-4", 21.6, 15.72, 1.0, 0.25, 22.1, 15.3)
    f.extinguisher("F32", 19.5, 15.5)

    # ---- IT office (23-27 x 10-13)
    f.rect("F8", 25.9, 10.6, 0.7, 1.4)
    f.chair("F2", 25.55, 11.3, "E")
    f.rect("F11", 23.3, 12.45, 1.2, 0.3)
    f.split("AC-6", 23.05, 11.2, 0.22, 0.9, 23.75, 11.65)

    # ---- Clinic (23-27 x 13-16)
    f.stencil("F28", "bed_single", 25.85, 13.65, 0.8, 1.9, 90)
    f.rect("F8", 23.25, 13.25, 1.2, 0.6)
    f.chair("F2", 23.85, 14.2, "N")
    f.rect("F29", 26.45, 14.5, 0.3, 1.0)
    f.split("AC-6", 26.75, 13.2, 0.22, 0.9, 26.0, 14.3)   # tag between bed and cabinet, off the partition

    # ---- Ops manager (27-31 x 10-13)
    f.rect("F8", 29.0, 11.6, 1.6, 0.7)
    f.chair("F2", 29.8, 12.6, "N")
    f.chair("F9", 29.4, 11.25, "S")
    f.chair("F9", 30.2, 11.25, "S")
    f.rect("F10", 27.2, 11.8, 0.5, 0.6)
    f.split("AC-6", 30.75, 10.2, 0.22, 0.9, 30.3, 10.4)

    # ---- HR / admin (27-31 x 13-16)
    f.rect("F8", 29.0, 14.0, 1.6, 0.7)
    f.chair("F2", 29.8, 13.6, "S")
    f.chair("F9", 29.8, 15.1, "N")
    f.rect("F10", 27.2, 13.3, 0.5, 0.6)
    f.rect("F10", 27.2, 13.95, 0.5, 0.6)
    f.split("AC-6", 30.75, 14.6, 0.22, 0.9, 30.3, 15.6)

    # ---- Huddle (31-35 x 10-13)
    f.rect("F12", 32.9, 11.1, 1.0, 1.0, extra="ellipse;")
    f.chair("F9", 33.4, 10.75, "S")
    f.chair("F9", 33.4, 12.45, "N")
    f.chair("F9", 32.55, 11.6, "E")
    f.chair("F9", 34.25, 11.6, "W")
    f.rect("F24", 34.78, 10.9, 0.12, 1.4)
    f.split("AC-6", 31.2, 12.73, 0.9, 0.22, 31.65, 12.3)

    # ---- Prayer / lactation (31-35 x 13-16)
    f.stencil("F19", "sofa", 34.3, 13.65, 0.9, 0.8)
    f.rect("F20", 33.2, 13.3, 0.5, 0.5)
    f.stencil("F16", "refrigerator", 31.55, 13.55, 0.55, 0.55)
    f.rect(None, 33.2, 14.3, 1.5, 1.3, "prayer mat", "dashed=1;fillColor=none;fontSize=5;")
    f.split("AC-6", 34.73, 14.6, 0.22, 0.9, 34.3, 15.75)

    # ---- Pantry / cafeteria (0-12 x 18-26)
    f.rect("F15", 0.3, 19.0, 0.6, 5.0, "counter", "horizontal=0;")
    f.stencil(None, "sink_1", 0.6, 20.3, 0.45, 0.4, 270)
    f.stencil("F16", "refrigerator", 0.62, 24.6, 0.6, 0.6, 270)
    f.rect("F34", 0.35, 22.05, 0.5, 0.45, "MW")   # on the counter, dedicated outlet PP-R13
    f.stencil("F27", "water_cooler_2", 11.45, 18.6, 0.4, 0.4)
    for cx in (3.5, 6.5, 9.5):
        for cy in (21.0, 23.8):
            f.rect("F13", cx - 0.6, cy - 0.4, 1.2, 0.8)
            for dx in (-0.3, 0.3):
                f.chair("F14", cx + dx, cy - 0.72, "S", 0.45)
                f.chair("F14", cx + dx, cy + 0.72, "N", 0.45)
    f.cassette("AC-2", 3.5, 22.4)
    f.cassette("AC-2", 9.5, 22.4)

    # ---- Reception & lobby (12-22 x 18-26)
    f.rect("F17", 15.5, 21.0, 3.0, 0.7, "reception", "fontSize=5;")
    f.chair("F2", 17.0, 22.1, "N")
    f.stencil("F18", "couch", 12.8, 20.4, 1.5, 0.8, 270)
    f.stencil("F18", "couch", 12.8, 22.6, 1.5, 0.8, 270)
    f.rect("F20", 13.6, 20.8, 0.6, 1.4)
    f.stencil("F33", "plant", 21.5, 18.55, 0.5, 0.5)
    f.stencil("F33", "plant", 12.55, 25.3, 0.5, 0.5)
    f.cassette("AC-1", 17.0, 24.0)

    # ---- Lounge / wellness (22-28 x 18-26)
    f.stencil("F18", "couch", 25.0, 20.9, 1.5, 0.8)
    f.stencil("F18", "couch", 25.0, 23.7, 1.5, 0.8, 180)
    f.rect("F20", 24.4, 21.8, 1.2, 1.0)
    f.stencil("F19", "sofa", 23.3, 22.3, 0.9, 0.8, 270)
    f.stencil("F19", "sofa", 26.7, 22.3, 0.9, 0.8, 90)
    f.rect("F24", 27.62, 21.6, 0.12, 1.4)
    f.split("AC-3", 26.2, 18.05, 1.0, 0.25, 26.7, 18.6)

    # ---- Sleeping quarters M (28-31) and F (31-34), y 18-26
    for cy in (20.4, 22.4, 24.4):
        f.stencil("F21", "bed_single", 30.0, cy, 0.9, 1.9, 90)
        f.stencil("F21", "bed_single", 32.95, cy, 0.9, 1.9, 270)
    f.split("AC-5", 29.0, 25.45, 1.0, 0.25, 29.5, 25.0)
    f.split("AC-5", 32.0, 25.45, 1.0, 0.25, 32.5, 25.0)

    # ---- Locker room (34-40 x 18-26)
    for i in range(4):
        f.rect("F22", 39.25, 19.2 + 0.9 * i, 0.45, 0.9)
        f.rect("F22", 34.6 + 0.9 * i, 25.25, 0.9, 0.45)
    f.rect("F23", 36.0, 22.0, 2.0, 0.4)
    f.split("AC-4", 37.6, 18.05, 1.0, 0.25, 38.1, 18.6)

    # ---- Corridor fire extinguishers
    for cx, cy in ((7.5, 9.8), (26.0, 8.2), (10.5, 16.2), (34.0, 17.8)):
        f.extinguisher("F31", cx, cy)


def schedule(p, layer, count):
    codes = [k for k in DESC if count[k]] + [k for k in AC_DESC if count[k]]
    lines = []
    for k in codes:
        d = DESC.get(k) or AC_DESC[k]
        lines.append(f"<b>{k}</b> {d} <b>×{count[k]}</b>")
    cols, per = 4, -(-len(lines) // 4)
    p.v("<b>FURNITURE &amp; FIXTURES SCHEDULE</b> (qty from this plan; prices in report §3.10)",
        TEXT + "fontSize=8;align=left;", X(0), 690, 700, 12, layer)
    for c in range(cols):
        chunk = lines[c * per:(c + 1) * per]
        p.v("<br>".join(chunk), TEXT + "fontSize=6.5;align=left;verticalAlign=top;",
            X(0) + c * 218, 704, 216, 120, layer)


def legend(p, layer):
    x, y = 990, 190
    p.v("<b>LEGEND</b>", TEXT + "fontSize=9;align=left;", x, y, 120, 14, layer)
    rows = [
        (f"rounded=0;html=1;fillColor={FILL};strokeColor={BROWN};", 26, 10, "Furniture (F-code)"),
        (f"rounded=0;html=1;fillColor=none;strokeColor={TEAL};dashed=1;", 14, 14, "Ceiling cassette AC"),
        (f"rounded=0;html=1;fillColor={TEAL};strokeColor=none;", 20, 5, "Wall split AC"),
        ("ellipse;html=1;fillColor=#C92A2A;strokeColor=none;", 8, 8, "Fire extinguisher"),
        ("rounded=0;html=1;fillColor=none;strokeColor=#AAAAAA;strokeWidth=2;", 26, 10, "Base plan (hide to trace)"),
    ]
    yy = y + 20
    for style, w, h, txt in rows:
        p.v("", style, x + (26 - w) / 2, yy + (12 - h) / 2, w, h, layer)
        p.v(txt, TEXT + "fontSize=8;align=left;", x + 32, yy, 130, 12, layer)
        yy += 20
    p.v("Chairs and tables:<br>draw.io floorplan stencils", TEXT + "fontSize=7;align=left;fontColor=#777777;",
        x, yy + 4, 160, 22, layer)


def base_gray(p):
    """Walls, doors and stairs in light gray on the default layer, plus small room names."""
    start = len(p.cells)
    fp.shell(p)
    fp.rooms(p, fp.FITOUT, fp.NEW)
    fp.rooms(p, fp.CORE, fp.EXIST)
    fp.doors(p, fp.CORE_DOORS + fp.FITOUT_DOORS, 3)
    fp.stairs_and_lift(p)
    for i in range(start, len(p.cells)):
        p.cells[i] = (p.cells[i].replace("#1A1A1A", "#A6A6A6").replace("#2B6CB0", "#A6A6A6")
                      .replace("#4D4D4D", "#CFCFCF").replace("strokeWidth=3;", "strokeWidth=2;"))
    for r in fp.CORE + fp.FITOUT:
        name = r[1].replace("<b>", "").replace("</b>", "").split("<br>")
        skip = ("seats", "pax", "agents", "space for", "fire exit")
        name = " ".join(n for n in name if not any(s in n for s in skip))
        p.v(name, TEXT + "fontSize=5;fontColor=#8C8C8C;align=left;verticalAlign=top;spacingLeft=2;",
            X(r[2]) + 1, Y(r[3]) + 1, (r[4] - r[2]) * PX - 2, 10, "1")


def build():
    p = fp.Page("A-3 Furniture & Fixtures", "furn")
    p.layers[0] = ("1", "Base plan (gray)")
    fl = p.layer("furn-items", "Furniture & Fixtures")
    an = p.layer("furn-ann", "Schedule & Title")
    base_gray(p)
    f = Furn(p, fl)
    place(f)
    schedule(p, an, f.count)
    legend(p, an)
    fp.north_and_scale(p, an)
    fp.title_block(p, an, "A-3", "FURNITURE &amp; FIXTURES",
                   f"{sum(f.count[k] for k in DESC)} items · {sum(f.count[k] for k in AC_DESC)} AC units")
    return p, f.count
