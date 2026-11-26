"""PNG backgrounds for Packet Tracer's Physical workspace (pt/backgrounds/).

- Intercity: the Philippines with the 3 sites and the WAN links  (2226 x 1382, PT's Intercity size)
- City:      one regional map per site                            (1685 x 1043, PT's City size)
- Building:  floor plan per site, every PT device at its drop     (3444 x 2157, PT's Office size)

SVG is written here and turned into PNG by headless Microsoft Edge (no Python image library).
Coastline: Natural Earth 1:50m admin-0 (public domain), plans/src/data/phl_50m_naturalearth.json.
Branches use the HQ floor plate (standard Tulay site, 40 x 26 m) with their own 15 devices.
Run: py -I plans/src/pt_backgrounds.py
"""
import json
import math
import os
import re
import struct
import subprocess
import sys
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import floorplan_gen as fp  # noqa: E402
from cabling import DROPS, CABINETS  # noqa: E402
import pt_branch3tier as b3  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "pt", "backgrounds")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
FONT = "Arial, Helvetica, sans-serif"

SEA, LAND, COAST = "#D6E9F5", "#F2ECDD", "#8C7B5E"
C_HQ, C_CLK, C_DVO, C_ISP = "#1864AB", "#2B8A3E", "#C2255C", "#862E9C"


def t(x, y, s, size=20, color="#212529", anchor="start", weight="normal", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}" font-weight="{weight}" {extra}>{escape(s)}</text>')


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<rect width="{w}" height="{h}" fill="#FFFFFF"/>{body}</svg>')


# ============================================================ maps
COAST_DATA = json.load(open(os.path.join(HERE, "data", "phl_50m_naturalearth.json"), encoding="utf-8"))
SITES = {   # lat, lon (approximate site locations)
    "CLK": ("Tulay Clark (Luzon)", 15.185, 120.546, C_CLK, "R-CLARK · RIPv2 · 192.168.50.128/27"),
    "HQ": ("Tulay HQ, Cebu IT Park (Visayas)", 10.3305, 123.9055, C_HQ, "R-CEBU · static · 192.168.50.0/25"),
    "DVO": ("Tulay Davao (Mindanao)", 7.0731, 125.6128, C_DVO, "R-DAVAO · EIGRP 100 · 192.168.50.160/27"),
}
ISP_LL = (10.300, 123.895)   # ISP-CEBU exchange, Cebu City (illustrative position)


class Proj:
    """Equirectangular projection of a lat/lon box onto a pixel box."""

    def __init__(self, lat_c, lon_c, lon_span, px_box):
        x0, y0, x1, y1 = px_box
        self.coslat = math.cos(math.radians(lat_c))
        self.k = (x1 - x0) / (lon_span * self.coslat)
        lat_span = (y1 - y0) / self.k
        self.lon0, self.lat1 = lon_c - lon_span / 2, lat_c + lat_span / 2
        self.x0, self.y0 = x0, y0

    def __call__(self, lat, lon):
        return self.x0 + (lon - self.lon0) * self.coslat * self.k, self.y0 + (self.lat1 - lat) * self.k


def land_paths(proj, smooth):
    out = []
    for poly in COAST_DATA["coordinates"]:
        pts = [proj(lat, lon) for lon, lat in poly[0]]
        if pts[0] == pts[-1]:
            pts = pts[:-1]
        if smooth and len(pts) > 3:   # quadratic curves through mid-points: a smooth, stylised coast
            mids = [((pts[i][0] + pts[(i + 1) % len(pts)][0]) / 2, (pts[i][1] + pts[(i + 1) % len(pts)][1]) / 2)
                    for i in range(len(pts))]
            d = f"M{mids[-1][0]:.1f},{mids[-1][1]:.1f}" + "".join(
                f"Q{pts[i][0]:.1f},{pts[i][1]:.1f} {mids[i][0]:.1f},{mids[i][1]:.1f}" for i in range(len(pts)))
        else:
            d = "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        out.append(f'<path d="{d}Z" fill="{LAND}" stroke="{COAST}" stroke-width="2" stroke-linejoin="round"/>')
    return "".join(out)


def graticule(proj, box, step, lat_rng, lon_rng):
    x0, y0, x1, y1 = box
    g = []
    for lat in range(lat_rng[0], lat_rng[1] + 1, step):
        _, y = proj(lat, 0)
        if y0 < y < y1:
            g.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="#B5CCDD" stroke-width="1"/>')
            g.append(t(x0 + 8, y - 6, f"{lat}°N", 18, "#6C8FA8"))
    for lon in range(lon_rng[0], lon_rng[1] + 1, step):
        x, _ = proj(0, lon)
        if x0 < x < x1:
            g.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y1}" stroke="#B5CCDD" stroke-width="1"/>')
            g.append(t(x + 6, y1 - 10, f"{lon}°E", 18, "#6C8FA8"))
    return "".join(g)


def marker(x, y, color, r=16):
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r + 6}" fill="#FFFFFF" opacity="0.85"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}" stroke="#FFFFFF" stroke-width="4"/>')


def label_box(x, y, lines, color, anchor="start", size=24):
    """White box with a bold first line, at (x, y) = baseline of line 1."""
    w = max(len(s) for s in lines) * size * 0.56 + 24
    h = len(lines) * size * 1.25 + 14
    bx = x - 12 if anchor == "start" else x - w + 12
    body = [f'<rect x="{bx:.1f}" y="{y - size - 6:.1f}" width="{w:.1f}" height="{h:.1f}" rx="8" fill="#FFFFFF" '
            f'opacity="0.92" stroke="{color}" stroke-width="3"/>']
    for i, s in enumerate(lines):
        body.append(t(x, y + i * size * 1.25, s, size if i == 0 else size - 4, color if i == 0 else "#343A40",
                      anchor, "bold" if i == 0 else "normal"))
    return "".join(body)


def intercity():
    W, H = 2226, 1382
    box = (0, 0, 1180, H)
    proj = Proj(12.75, 122.1, 14.6, box)
    b = [f'<rect x="0" y="0" width="{box[2]}" height="{H}" fill="{SEA}"/>', graticule(proj, box, 2, (4, 22), (116, 128)),
         land_paths(proj, smooth=False)]
    for name, la, lo in (("LUZON", 16.9, 121.95), ("VISAYAS", 11.75, 122.6), ("MINDANAO", 7.9, 124.35)):
        x, y = proj(la, lo)
        b.append(t(x, y, name, 46, "#A39377", "middle", "bold", 'letter-spacing="10" opacity="0.75"'))
    ix, iy = proj(*ISP_LL)
    ix, iy = ix - 30, iy + 30          # ISP dot drawn beside the HQ dot (same city)
    for key, wan in (("CLK", "Serial WAN 192.168.50.196/30"), ("DVO", "Serial WAN 192.168.50.200/30")):
        _, la, lo, color, _ = SITES[key]
        x, y = proj(la, lo)
        b.append(f'<line x1="{ix:.1f}" y1="{iy:.1f}" x2="{x:.1f}" y2="{y:.1f}" stroke="{C_ISP}" stroke-width="7" '
                 f'stroke-dasharray="22 12" stroke-linecap="round"/>')
        mx, my = (ix + x) / 2, (iy + y) / 2
        b.append(t(mx + 30, my, wan, 22, C_ISP, "start", "bold", 'paint-order="stroke" stroke="#FFFFFF" stroke-width="6"'))
    for key, (name, la, lo, color, info) in SITES.items():
        x, y = proj(la, lo)
        b.append(marker(x, y, color))
    x, y = proj(*SITES["CLK"][1:3])
    b.append(label_box(x - 40, y - 60, ["CLARK FREEPORT (Luzon)", "Tulay Clark · R-CLARK", "RIPv2 · 192.168.50.128/27"],
                       C_CLK, "end"))
    x, y = proj(*SITES["HQ"][1:3])
    b.append(label_box(x + 44, y - 30, ["CEBU CITY (Visayas)", "Tulay HQ · R-CEBU · static", "ISP-CEBU · redistribution",
                                        "HQ link 192.168.50.192/30"], C_HQ))
    x, y = proj(*SITES["DVO"][1:3])
    b.append(label_box(x - 44, y + 80, ["DAVAO CITY (Mindanao)", "Tulay Davao · R-DAVAO", "EIGRP 100 · 192.168.50.160/27"],
                       C_DVO, "end"))
    b.append(marker(ix, iy, C_ISP, 11))
    # right panel
    px = 1240
    b.append(t(px, 90, "TULAY CONTACT SOLUTIONS, INC.", 44, "#212529", weight="bold"))
    b.append(t(px, 140, "Three sites linked to an ISP in Cebu", 30, "#495057"))
    rows = [("CEBU CITY · Visayas", "HQ + ISP-CEBU", "static default · DHCP SRV-1", C_HQ),
            ("CLARK · Luzon", "branch, 10 agents + 5 staff", "RIPv2 · router DHCP", C_CLK),
            ("DAVAO CITY · Mindanao", "branch, 10 agents + 5 staff", "EIGRP 100 · router DHCP", C_DVO)]
    y = 230
    for title, sub, proto, color in rows:
        b.append(f'<rect x="{px}" y="{y - 34}" width="900" height="132" rx="12" fill="#F8F9FA" stroke="{color}" '
                 f'stroke-width="4"/>')
        b.append(marker(px + 46, y + 32, color, 14))
        b.append(t(px + 90, y + 8, title, 32, color, weight="bold"))
        b.append(t(px + 90, y + 50, sub, 26, "#343A40"))
        b.append(t(px + 90, y + 84, proto, 26, "#343A40"))
        y += 170
    b.append(f'<line x1="{px}" y1="{y + 10}" x2="{px + 70}" y2="{y + 10}" stroke="{C_ISP}" stroke-width="7" '
             f'stroke-dasharray="22 12"/>')
    b.append(t(px + 90, y + 19, "Serial WAN to ISP-CEBU (ISP = DCE)", 26, C_ISP, weight="bold"))
    b.append(t(px + 90, y + 57, "ISP-CEBU redistributes static, RIP and EIGRP", 24, "#343A40"))
    y += 130
    notes = ("In PT: Physical (Shift+P) > Intercity > Set Background > this file.",
             "Drag each city icon onto its marker.") if not CLEAN else ()
    for s in notes + ("Coastline: Natural Earth 1:50m (public domain). Site positions approximate.",):
        b.append(t(px, y, s, 22, "#6C757D"))
        y += 36
    return W, H, "".join(b)


CITY = {   # title, subtitle, centre lat, centre lon, lon span, site, reference points, area labels (w=water, l=land)
    "clark": ("CENTRAL LUZON · CLARK FREEPORT ZONE", "Luzon · Tulay Clark site", 15.1, 120.75, 4.0, "CLK",
              [("Manila", 14.599, 120.984), ("Mt. Pinatubo", 15.13, 120.35, "end"), ("Tarlac City", 15.486, 120.598)],
              [("MANILA BAY", 14.47, 120.6, "w"), ("SOUTH CHINA SEA", 15.0, 119.55, "w"), ("LUZON", 15.75, 121.35, "l")]),
    "cebu": ("CENTRAL VISAYAS · CEBU CITY", "Visayas · Tulay HQ (Cebu IT Park) + ISP-CEBU", 10.2, 123.9, 4.0, "HQ",
             [], [("BOHOL", 9.86, 124.2, "l"), ("CAMOTES SEA", 10.55, 124.45, "w"), ("NEGROS", 10.0, 122.95, "l"),
                  ("CEBU", 10.95, 123.95, "l"), ("BOHOL SEA", 9.2, 124.0, "w")]),
    "davao": ("DAVAO REGION · DAVAO CITY", "Mindanao · Tulay Davao site", 7.0, 125.6, 4.0, "DVO",
              [("Mt. Apo", 6.987, 125.271), ("Samal Island", 7.1, 125.72), ("General Santos", 6.116, 125.172)],
              [("DAVAO GULF", 6.55, 125.8, "w"), ("MINDANAO", 7.75, 124.85, "l"), ("CELEBES SEA", 5.95, 124.4, "w")]),
}


def city(key):
    W, H = 1685, 1043
    title, sub, lat_c, lon_c, span, site, refs, areas = CITY[key]
    box = (0, 0, W, H)
    proj = Proj(lat_c, lon_c, span, box)
    b = [f'<rect width="{W}" height="{H}" fill="{SEA}"/>',
         graticule(proj, box, 1, (4, 22), (116, 128)), land_paths(proj, smooth=True)]
    for name, la, lo, kind in areas:
        x, y = proj(la, lo)
        b.append(t(x, y, name, 32, "#6F8BA3" if kind == "w" else "#A39377", "middle", "bold", 'letter-spacing="5"'))
    for name, la, lo, *anc in refs:
        x, y = proj(la, lo)
        end = anc == ["end"]
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="#495057"/>')
        b.append(t(x - 14 if end else x + 14, y + 8, name, 24, "#495057", "end" if end else "start",
                   extra='paint-order="stroke" stroke="#F2ECDD" stroke-width="5"'))
    name, la, lo, color, info = SITES[site]
    x, y = proj(la, lo)
    if key == "cebu":
        ix, iy = proj(*ISP_LL)
        ix, iy = ix - 26, iy + 34          # drawn beside HQ so both dots show
        b.append(marker(ix, iy, C_ISP, 12))
        b.append(label_box(ix + 40, iy + 66, ["ISP-CEBU exchange", "redistribution point"], C_ISP, "start", 24))
    b.append(marker(x, y, color, 18))
    dx, dy, anchor = {"davao": (-44, -70, "end")}.get(key, (44, -20, "start"))
    b.append(label_box(x + dx, y + dy, [name, info], color, anchor, 26))
    b.append('<rect x="20" y="20" width="860" height="140" rx="10" fill="#FFFFFF" opacity="0.92"/>')
    b.append(t(40, 66, title, 34, "#212529", weight="bold"))
    b.append(t(40, 106, sub, 24, "#495057"))
    b.append(t(40, 142, "Coastline: Natural Earth 1:50m (public domain), smoothed. Positions approximate.", 18,
               "#6C757D"))
    return W, H, "".join(b)


# ============================================================ floor plans
S = 74                      # px per metre
OX, OY = 60, 170            # building top-left in px
FW, FH = 3444, 2157


def fx(m):
    return OX + m * S


def fy(m):
    return OY + m * S


ROOM_FILL = {"PRD": "#E7F1FF", "TRN": "#EBF7EC", "QA": "#FFF4E6", "CNF": "#FFF4E6", "MDF": "#F3E8FF",
             "IT": "#FFF9DB", "CLN": "#FFF9DB", "OPS": "#FFF9DB", "HR": "#FFF9DB", "HUD": "#FFF4E6"}
LAN = {   # key: (colour, legend text)
    "OPS": ("#1971C2", "OPERATIONS LAN · DSW-1 (IDF-1) · 192.168.50.64/27"),
    "TRN": ("#2B8A3E", "TRAINING & OFFICES LAN · DSW-2 (IDF-2) · 192.168.50.96/27"),
    "SRV": ("#E8590C", "SERVERS & WI-FI LAN · SW-CORE · 192.168.50.0/26"),
}
DESKS = ([(3.0 + 1.2 * i, 3.25, 1.2, 0.7) for i in range(5)] + [(3.0 + 1.2 * i, 4.05, 1.2, 0.7) for i in range(5)] +
         [(4.0, 6.3, 1.4, 0.7), (6.2, 6.3, 1.4, 0.7)] +
         [(19.0 + 1.2 * i, ry, 1.2, 0.6) for ry in (2.8, 4.8) for i in range(5)] + [(21.3, 1.1, 1.4, 0.7)] +
         [(26.5, 0.45, 1.2, 0.7), (28.3, 0.45, 1.2, 0.7), (32.9, 1.6, 1.2, 4.8), (25.9, 10.6, 0.7, 1.4),
          (23.25, 13.25, 1.2, 0.6), (29.0, 11.6, 1.6, 0.7), (29.0, 14.0, 1.6, 0.7), (16.0, 20.9, 2.0, 0.6),
          (20.0, 12.4, 0.6, 1.0), (20.8, 12.4, 0.6, 1.0)])
FUTURE_POD = (10.0, 3.25, 6.0, 1.5)
LABEL_OFF = {"QA": 2.2, "CLN": 2.15, "CNF": 1.0}   # metres down from the room's top, where desks hide the name

AGENT_XY = [(3.6 + 1.2 * i, 3.6) for i in range(5)] + [(3.6 + 1.2 * i, 4.4) for i in range(5)]


def pod_label(i):
    """Agent/trainee labels: row 1 above, row 2 below, alternating two tiers so names never overlap."""
    tier = (i % 5) % 2
    return ("N", 0.55 + 0.42 * tier) if i < 5 else ("S", 0.62 + 0.42 * tier)


def hq_devices():
    d = []   # (name, x, y, lan, drop, port, (side, gap))
    rows = {r[1]: r for r in []}
    drop_no = {}
    for i, (room, dev, x, y, kind, sw) in enumerate(DROPS, 1):
        drop_no.setdefault(dev, []).append((f"D{i:02d}", sw, x, y))
    ports = {sw: 0 for *_, sw in DROPS}

    def nxt(dev):
        dno, sw, x, y = drop_no[dev].pop(0)
        ports[sw] += 1
        port = f"Gi1/0/{ports[sw]}" if sw == "SW-CORE" else f"Fa0/{ports[sw]}"
        return dno, f"{sw} {port}", x, y
    for i in range(10):
        dno, sp, _, _ = nxt(f"Agent PC {i + 1}")
        d.append((f"AGENT-PC{i + 1}", *AGENT_XY[i], "OPS", dno, sp, pod_label(i)))
    fixed = [("Team leader PC 1", "TL-PC1", 4.7, 6.65, "OPS", ("S", 0.6)),
             ("Team leader PC 2", "TL-PC2", 6.9, 6.65, "OPS", ("S", 1.0)),
             ("Copier / printer", "COPIER (.94)", 1.05, 6.5, "OPS", ("N", 0.55)),
             ("QA analyst PC", "QA-PC", 27.1, 0.8, "OPS", ("S", 0.6)),
             ("Call-recording station", "REC-PC", 28.9, 0.8, "OPS", ("S", 1.0)),
             ("Table data 1", "CONF-LT1", 33.5, 2.8, "OPS", ("E", 0.5)),
             ("Table data 2", "CONF-LT2", 33.5, 5.2, "OPS", ("E", 0.5)),
             ("Smart TV", "CONF-TV", 33.5, 0.45, "OPS", ("E", 0.5))]
    for dev, name, x, y, lan, lab in fixed:
        dno, sp, _, _ = nxt(dev)
        d.append((name, x, y, lan, dno, sp, lab))
    for i in range(10):
        dno, sp, _, _ = nxt(f"Trainee PC {i + 1}")
        x, y = 19.6 + 1.2 * (i % 5), 3.1 if i < 5 else 5.1
        d.append((f"TRAINEE-PC{i + 1}", x, y, "TRN", dno, sp, pod_label(i)))
    fixed = [("Trainer PC", "TRAINER-PC", 22.0, 1.45, "TRN", ("E", 0.75)),
             ("IT PC", "IT-PC", 26.25, 11.0, "TRN", ("W", 0.5)),
             ("Test bench", "IT-BENCH", 26.25, 12.2, "TRN", ("W", 0.5)),
             ("Ops manager PC", "OPS-MGR-PC", 29.8, 11.95, "TRN", ("N", 0.55)),
             ("HR PC", "HR-PC", 29.8, 14.35, "TRN", ("S", 0.6)),
             ("Clinic PC", "CLINIC-PC", 23.85, 13.55, "TRN", ("S", 0.6)),
             ("Smart TV", "HUDDLE-TV", 34.75, 12.2, "TRN", ("W", 0.5)),
             ("Reception PC", "RECEPTION-PC", 17.0, 21.2, "TRN", ("N", 0.6))]
    for dev, name, x, y, lan, lab in fixed:
        dno, sp, _, _ = nxt(dev)
        d.append((name, x, y, lan, dno, sp, lab))
    for k in range(1, 9):
        dno, sp, x, y = nxt(f"AP{k}")
        d.append((f"AP{k}", x, y, "SRV", dno, sp, ("E", 0.5)))
    d.append(("WIFI-LT1", 9.2, 6.6, "SRV", "Wi-Fi", "via AP1", ("E", 0.5)))
    d.append(("WIFI-LT2", 19.5, 23.8, "SRV", "Wi-Fi", "via AP7", ("E", 0.5)))
    return d


BRANCH_STAFF_XY = {"TL-PC": (4.7, 6.65, ("S", 0.6)), "QA-PC": (27.1, 0.8, ("S", 0.6)),
                   "LEAD-PC": (29.8, 11.95, ("N", 0.55)), "HR-PC": (29.8, 14.35, ("S", 0.6)),
                   "IT-PC": (26.25, 11.0, ("W", 0.5))}


def branch_devices(tag):
    """PCs at their drops; 'sp' = full patch path from pt_branch3tier (wall jack -> patch panel -> switch port)."""
    d = []
    short = lambda s: s.split("-", 1)[1]   # noqa: E731  drop the site tag
    for k, (pc, wj, jack, pp, n, sw, port) in enumerate(b3.drops(tag), 1):
        path = f"{short(wj)} J{jack} → {short(pp)}-{n} → {short(sw)} Fa0/{port}"
        if "AGENT" in pc:
            i = int(pc.split("PC")[-1]) - 1
            d.append((pc, *AGENT_XY[i], "AGT", f"D{k:02d}", path, pod_label(i)))
        else:
            x, y, lab = BRANCH_STAFF_XY[short(pc)]
            d.append((pc, x, y, "STF", f"D{k:02d}", path, lab))
    return d


def clean(label):
    s = re.sub(r"<br>", "\n", label)
    return escape_html(re.sub(r"<[^>]+>", "", s))


def escape_html(s):
    return s.replace("&amp;", "&")


def floor(site):
    hq = site == "hq"
    tag = {"clark": "CLK", "davao": "DVO"}.get(site)
    lans = LAN if hq else {
        "AGT": ("#1971C2", f"AGENTS LAN .{128 if tag == 'CLK' else 160}/28 · DSW-1 → SW-AGENTS (CAB-P)"),
        "STF": ("#2B8A3E", f"STAFF LAN .{144 if tag == 'CLK' else 176}/28 · DSW-2 → SW-STAFF (IDF-2)")}
    devs = hq_devices() if hq else branch_devices(tag)
    over = {} if hq else {"PRD": "PRODUCTION FLOOR\n10 agents + 1 team leader", "OPS": "SITE LEAD",
                          "MDF": "MDF", "TRN": "TRAINING ROOM"}
    b = [f'<rect x="{fx(0)}" y="{fy(0)}" width="{40 * S}" height="{26 * S}" fill="#F1F3F5"/>']
    for key, lab, x0, y0, x1, y1 in fp.FITOUT:
        fill = ROOM_FILL.get(key, "#FFFFFF")
        b.append(f'<rect x="{fx(x0)}" y="{fy(y0)}" width="{(x1 - x0) * S}" height="{(y1 - y0) * S}" '
                 f'fill="{fill}" stroke="#343A40" stroke-width="4"/>')
        text = over.get(key, clean(lab))
        for k, line in enumerate(text.split("\n")):
            b.append(t(fx(x0) + 14, fy(y0 + LABEL_OFF.get(key, 0)) + 38 + k * 30, line, 30 if k == 0 else 24,
                       "#343A40" if k == 0 else "#6C757D", weight="bold" if k == 0 else "normal"))
    for key, lab, x0, y0, x1, y1 in fp.CORE:
        b.append(f'<rect x="{fx(x0)}" y="{fy(y0)}" width="{(x1 - x0) * S}" height="{(y1 - y0) * S}" '
                 f'fill="#DEE2E6" stroke="#343A40" stroke-width="4"/>')
        for k, line in enumerate(clean(lab).split("\n")):
            b.append(t(fx((x0 + x1) / 2), fy((y0 + y1) / 2) + k * 28, line, 22, "#495057", "middle"))
    for xl, w, wy, *_ in fp.FITOUT_DOORS + fp.CORE_DOORS:   # openings
        b.append(f'<line x1="{fx(xl)}" y1="{fy(wy)}" x2="{fx(xl + w)}" y2="{fy(wy)}" stroke="#FFFFFF" '
                 f'stroke-width="8"/>')
    b.append(f'<rect x="{fx(0)}" y="{fy(0)}" width="{40 * S}" height="{26 * S}" fill="none" stroke="#212529" '
             f'stroke-width="12"/>')
    for yy in (9.0, 17.0):
        b.append(t(fx(1.0), fy(yy) + 9, "CORRIDOR", 24, "#ADB5BD", weight="bold", extra='letter-spacing="6"'))
    for x, y, w, h in DESKS:
        b.append(f'<rect x="{fx(x)}" y="{fy(y)}" width="{w * S}" height="{h * S}" fill="#FFFFFF" '
                 f'stroke="#8A5A2B" stroke-width="2"/>')
    x, y, w, h = FUTURE_POD
    b.append(f'<rect x="{fx(x)}" y="{fy(y)}" width="{w * S}" height="{h * S}" fill="none" stroke="#ADB5BD" '
             f'stroke-width="3" stroke-dasharray="14 8"/>')
    b.append(t(fx(x + w / 2), fy(y + h / 2) + 9, "future pod (10 seats)", 24, "#ADB5BD", "middle"))
    # IDF and room cabinets (PT: wiring closets / racks); branches use the same wall positions as HQ
    cab_list = ({c: v[4] for c, v in CABINETS.items()} if hq else
                {c: sws + ["PP-A" if "SW-AGENTS" in sws else "PP-S"] if c != "IDF-1" else sws
                 for c, (room, sws) in b3.CABINETS.items()})
    for cab, sws in cab_list.items():
        cx, cy = CABINETS[cab][1], CABINETS[cab][2]
        b.append(f'<rect x="{fx(cx) - 22}" y="{fy(cy) - 16}" width="44" height="32" fill="#C92A2A" '
                 f'stroke="#FFFFFF" stroke-width="3"/>')
        halo = 'paint-order="stroke" stroke="#FFFFFF" stroke-width="6"'
        if cab == "IDF-2" and not hq:   # 3 items: two lines above the cabinet, inside the IT office
            b.append(t(fx(cx), fy(cy) - 56, f"{cab}: {sws[0]},", 22, "#C92A2A", "middle", "bold", halo))
            b.append(t(fx(cx), fy(cy) - 28, ", ".join(sws[1:]), 22, "#C92A2A", "middle", "bold", halo))
        else:
            b.append(t(fx(cx), fy(cy) + (44 if cab == "IDF-2" else -26), f"{cab}: {', '.join(sws)}", 22, "#C92A2A",
                       "middle", "bold", halo))
    rack = (["R1: R-CEBU, SW-CORE", "R2: SRV-1, SRV-2", "(core)"] if hq else
            [f"R1: R-{'CLARK' if tag == 'CLK' else 'DAVAO'}", "(core)"])
    for k, line in enumerate(rack):
        b.append(t(fx(19.3), fy(14.0) + k * 30, line, 22, "#5F3DC4", weight="bold"))
    if not CLEAN:   # PT hint only on the pt/backgrounds copies, not the report figures
        b.append(t(fx(19.3), fy(15.6), "PT: wiring closet", 20, "#7950F2"))
    for name, x, y, lan, dno, sp, (side, gap) in devs:
        color = lans[lan][0]
        if name.startswith("AP"):
            b.append(f'<circle cx="{fx(x)}" cy="{fy(y)}" r="20" fill="{color}" stroke="#FFFFFF" stroke-width="4"/>')
            b.append(f'<circle cx="{fx(x)}" cy="{fy(y)}" r="34" fill="none" stroke="{color}" stroke-width="3" '
                     f'stroke-dasharray="6 6"/>')
        else:
            dash = ' stroke-dasharray="5 4"' if name.startswith("WIFI") else ""
            b.append(f'<rect x="{fx(x) - 20}" y="{fy(y) - 15}" width="40" height="30" rx="5" fill="{color}" '
                     f'stroke="#FFFFFF" stroke-width="3"{dash}/>')
        lx, ly, anchor = fx(x), fy(y), "middle"
        if side == "N":
            ly -= gap * S - 8
        elif side == "S":
            ly += gap * S + 8
        elif side == "E":
            lx, ly, anchor = fx(x + gap), fy(y) + 8, "start"
        else:
            lx, ly, anchor = fx(x - gap), fy(y) + 8, "end"
        shown = name if hq else name.split("-", 1)[1]
        b.append(t(lx, ly, shown, 22, color, anchor, "bold",
                   'paint-order="stroke" stroke="#FFFFFF" stroke-width="6" stroke-linejoin="round"'))
    # title, scale, legend, device table
    site_name = {"hq": "CEBU HQ · Cebu IT Park (Visayas)", "clark": "CLARK BRANCH (Luzon)",
                 "davao": "DAVAO BRANCH (Mindanao)"}[site]
    b.append(t(OX, 70, f"TULAY CONTACT SOLUTIONS · {site_name}", 48, "#212529", weight="bold"))
    sub = ("Floor plan with every PT device at its drop · 40 × 26 m = 1,040 sqm" if hq else
           "Same floor plate as Cebu HQ · 3-tier: MDF → IDF-1, IDF-2 → CAB-P · 15 PCs at their drops · 40 × 26 m")
    b.append(t(OX, 120, sub, 28, "#495057"))
    sx, sy = fx(30), 110
    b.append(f'<rect x="{sx}" y="{sy - 12}" width="{5 * S}" height="12" fill="#212529"/>'
             f'<rect x="{sx + 5 * S}" y="{sy - 12}" width="{5 * S}" height="12" fill="#FFFFFF" stroke="#212529" '
             f'stroke-width="2"/>')
    for m in (0, 5, 10):
        b.append(t(sx + m * S, sy + 28, f"{m} m", 22, "#212529", "middle"))
    px = OX + 40 * S + 34
    y = 190
    b.append(t(px, y, "LEGEND", 30, "#212529", weight="bold"))
    y += 44
    for key, (color, text) in lans.items():
        b.append(f'<rect x="{px}" y="{y - 24}" width="40" height="30" rx="5" fill="{color}"/>')
        name, rest = text.split(" · ", 1)
        b.append(t(px + 52, y - 2, name, 21, color, weight="bold"))
        b.append(t(px + 52, y + 24, rest, 19, "#495057"))
        y += 70
    if hq:
        b.append(f'<circle cx="{px + 20}" cy="{y - 10}" r="16" fill="{LAN["SRV"][0]}"/>')
        b.append(t(px + 52, y - 2, "Access point (ceiling, PoE)", 20, "#495057"))
        y += 44
    b.append(t(px, y, "Square = wired device, at its drop", 19, "#6C757D"))
    if not hq:
        y += 30
        b.append(t(px, y, f"On the plan, names omit '{tag}-'", 19, "#6C757D"))
    y += 52
    b.append(t(px, y, "DROP · PT DEVICE · SWITCH PORT" if hq else "DROP · PC · PATCH PATH", 21,
               "#212529", weight="bold"))
    y += 34
    size = 17 if hq else 19
    for name, x, yy, lan, dno, sp, _ in devs:
        b.append(t(px, y, f"{dno}  {name if hq else name.split('-', 1)[1]}", size, lans[lan][0], weight="bold"))
        if hq:
            b.append(t(OX + 40 * S + 34 + 368 - 6, y, sp, size - 2, "#495057", "end"))
            y += size + 12
        else:   # branch: the patch path on its own line under the PC
            b.append(t(px + 14, y + 24, sp, 15, "#495057"))
            y += 58
    y += 20
    for s in (() if CLEAN else ("PT: Building > Set Background >", "this file. Drag each device to", "its marker.")):
        b.append(t(px, y, s, 20, "#6C757D"))
        y += 28
    return FW, FH, "".join(b)


# ============================================================ render
def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def render(name, w, h, body):
    os.makedirs(OUT, exist_ok=True)
    svg_path = os.path.join(OUT, "_src", name + ".svg")
    os.makedirs(os.path.dirname(svg_path), exist_ok=True)
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg(w, h, body))
    png = os.path.join(OUT, name + ".png")
    prof = os.path.join(os.environ.get("TEMP", OUT), "tulay_edge_profile")
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    f"--user-data-dir={prof}", f"--window-size={w},{h}", f"--screenshot={png}",
                    "file:///" + svg_path.replace("\\", "/")], check=True, capture_output=True, timeout=120)
    got = png_size(png)
    print(f"{name}.png {got[0]}x{got[1]} {'OK' if got == (w, h) else 'SIZE MISMATCH'}")


CLEAN = False   # True = report copies without the Packet Tracer how-to lines


def main():
    global CLEAN, OUT
    CLEAN = True    # report-only variants (report/figs/), no PT instructions
    pt_out, OUT = OUT, os.path.join(ROOT, "report", "figs")
    render("intercity_3_sites", *intercity())
    for site in ("hq", "clark", "davao"):
        render(f"floor_{site}", *floor(site))
    CLEAN, OUT = False, pt_out
    render("intercity_3_sites", *intercity())
    for key in CITY:
        render(f"city_{key}", *city(key))
    for site in ("hq", "clark", "davao"):
        render(f"floor_{site}", *floor(site))


if __name__ == "__main__":
    main()
