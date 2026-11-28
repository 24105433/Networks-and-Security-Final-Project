"""Build complete 3-tier Physical Workspaces across all 4 Tulay Packet Tracer .pkt files.

Reads clean pre-physical-edit backups from pt/backup/pre_agy/ (100% idempotent) and writes
updated .pkt files into pt/ with:
  - Renamed hierarchy (Philippines -> Cebu City / Clark / Davao City -> buildings -> MDF/IDF/CAB closets)
  - Embedded real-scale backgrounds from pt/backgrounds/ (preserving user's downloaded maps)
  - Separate wiring closets (MDF, IDF-1, IDF-2, CAB-P, and CAB-T for HQ) fixing the MDF overload/crash
  - All 60 branch devices in tulay_network.pkt moved into Clark Branch and Davao Branch
  - Exact pixel placement of PCs, laptops, copier, ceiling APs, wall mounts (WJ-*), and ceiling boxes (CB-1/2)
  - Enable Cable Length Effects = true, at exact real floor scale (74 px/m -> 46.54 m x 29.15 m)
  - 100% preservation of all IOS configs, IPv4/IPv6 VLSM, DHCP/DHCPv6, routing, ACLs, and L2/L3 links.
"""
import base64
import copy
import os
import sys
import uuid
import xml.etree.ElementTree as ET

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import pkt_xml  # noqa: E402
import pt_backgrounds as pb  # noqa: E402
from cabling import CABINETS as HQ_CABINETS  # noqa: E402

BACKUP_DIR = os.path.join(ROOT, "pt", "backup", "pre_agy")
OUT_DIR = os.path.join(ROOT, "pt")
BG_DIR = os.path.join(ROOT, "pt", "backgrounds")

# Floor plan pixel geometry (from pt_backgrounds.py: 3444 x 2157, 74 px/m)
FLOOR_W_PX, FLOOR_H_PX = pb.FW, pb.FH  # 3444, 2157
PX_PER_M = pb.S  # 74
FLOOR_W_M = FLOOR_W_PX / PX_PER_M  # 46.5405405...
FLOOR_H_M = FLOOR_H_PX / PX_PER_M  # 29.1486486...
FLOOR_SX = 1.0 / PX_PER_M  # 0.0135135...


def fx(m: float) -> int:
    return int(round(pb.fx(m)))


def fy(m: float) -> int:
    return int(round(pb.fy(m)))


def new_uuid() -> str:
    return "{" + str(uuid.uuid4()) + "}"


def pt_path(filename: str) -> str:
    return os.path.join(BG_DIR, filename).replace("\\", "/")


# Cache encoded images so we only encode each PNG once
_IMG_CACHE: dict[str, tuple[str, int, int]] = {}


def load_bg_image(filename: str, preloaded_pixmaps: dict[str, str]) -> tuple[str, int, int]:
    """Return (base64_content, width, height) for a background image in pt/backgrounds/."""
    if filename in _IMG_CACHE:
        return _IMG_CACHE[filename]
    full = os.path.join(BG_DIR, filename)
    pix = pymupdf.Pixmap(full)
    w, h = pix.width, pix.height
    # Reuse PT's native PTiZ encoding if present in backup tulay_network.pkt (preserves PNG alpha cleanly)
    if filename in preloaded_pixmaps:
        b64 = preloaded_pixmaps[filename]
    else:
        if pix.alpha:
            # Drop alpha over white background before JPEG encoding
            bg = pymupdf.Pixmap(pymupdf.csRGB, pix.irect, False)
            bg.clear_with(255)
            bg.copy(pix, pix.irect)
            pix = bg
        jpg = pix.tobytes("jpeg", jpg_quality=92)
        b64 = base64.b64encode(jpg).decode("ascii")
    _IMG_CACHE[filename] = (b64, w, h)
    return b64, w, h


def extract_preloaded_pixmaps() -> dict[str, str]:
    """Grab existing PTiZ/JPEG pixmap entries from backup tulay_network.pkt by basename."""
    out = {}
    ref = os.path.join(BACKUP_DIR, "tulay_network.pkt")
    root = ET.fromstring(pkt_xml.decode_pkt(open(ref, "rb").read()))
    pb_el = root.find("PIXMAPBANK")
    if pb_el is not None:
        for im in pb_el.findall("IMAGE"):
            p = im.findtext("IMAGE_PATH", "")
            c = im.findtext("IMAGE_CONTENT", "")
            if p and c:
                out[os.path.basename(p.replace("\\", "/"))] = c
    return out


# ============================================================ Site & Device Placement Maps

# Intercity city marker positions on intercity_3_sites.png (2226 x 1382)
INTERCITY_POS = {
    "cebu": (595, 788),
    "clark": (326, 357),
    "davao": (776, 1027),
}

# City configs: (city_name, city_bg, bldg_name, bldg_xy_on_city_map, floor_bg)
SITE_META = {
    "cebu": (
        "Cebu City",
        "Ph_fil_cebu_city.png",
        "Cebu HQ (Visayas)",
        (985, 1170),  # Apas / Lahug (Cebu IT Park) on Ph_fil_cebu_city.png (1280x1728)
        "floor_hq.png",
    ),
    "clark": (
        "Clark",
        "clark.png",
        "Clark Branch (Luzon)",
        (1140, 815),  # District 4 Technology Business Park on clark.png (2148x1462)
        "floor_clark.png",
    ),
    "davao": (
        "Davao City",
        "Ph_fil_Davao_City_districts.png",
        "Davao Branch (Mindanao)",
        (1085, 1300),  # District 1 Poblacion on Ph_fil_Davao_City_districts.png (1280x1651)
        "floor_davao.png",
    ),
}

# Corridor cable tray pixel Y-coordinates per floor plan (C-1.png: TRAY_N = 9.6 m, TRAY_S = 16.4 m)
TRAY_TOP_M = 9.6
TRAY_BOT_M = 16.4
FLOOR_TRAY_Y = {
    "floor_clark.png": (fy(TRAY_TOP_M), fy(TRAY_BOT_M)),  # (880, 1384)
    "floor_hq.png": (fy(TRAY_TOP_M), fy(TRAY_BOT_M)),     # (880, 1384)
    "floor_davao.png": (fy(TRAY_TOP_M), fy(TRAY_BOT_M)),  # (880, 1384)
}

# Closet center positions (in metres on 40x26m floor plate, aligned to red markers on floor_*.png)
CLOSET_POS_M = {
    "MDF": (20.7, 12.9),
    "IDF-1": (HQ_CABINETS["IDF-1"][1], HQ_CABINETS["IDF-1"][2]),  # (29.6, 5.6)
    "IDF-2": (HQ_CABINETS["IDF-2"][1], HQ_CABINETS["IDF-2"][2]),  # (24.6, 12.7)
    "CAB-P": (HQ_CABINETS["CAB-P"][1], HQ_CABINETS["CAB-P"][2]),  # (11.6, 7.55)
    "CAB-T": (HQ_CABINETS["CAB-T"][1], HQ_CABINETS["CAB-T"][2]),  # (25.7, 6.6)
}

# Closet icon sizes in metres (even pixel sizes so center == exact marker with zero corridor overhang)
CLOSET_SIZE_M = {
    "MDF": 1.35,   # ~100x100 px
    "IDF-1": 0.95, # ~70x70 px
    "IDF-2": 0.95, # ~70x70 px
    "CAB-P": 0.90, # ~66x66 px (bottom flush with y=8.0m wall)
    "CAB-T": 0.90, # ~66x66 px
}

# Production Agent PC grid (spread cleanly across desk rows so labels never overlap; aisle gaps at 2.775, 4.725, 6.675, 8.625)
AGENT_COLS_M = [1.80, 3.75, 5.70, 7.65, 9.60]
AGENT_ROW1_Y = 2.95
AGENT_ROW2_Y = 4.65

# HQ Training PC grid (spread cleanly across Training Room x=18..26; aisle gaps at 19.6, 21.2, 22.8, 24.4)
TRAINEE_COLS_M = [18.80, 20.40, 22.00, 23.60, 25.20]
TRAINEE_ROW1_Y = 2.80
TRAINEE_ROW2_Y = 5.10

# Rack vertical unit heights (approximate PT rack slot steps so rack devices never overlap)
RACK_STEP = {
    "Power Distribution Device": 4,
    "Patch Panel": 5,
    "Router": 8,
    "Switch": 8,
    "MultiLayerSwitch": 10,
    "Server": 16,
}


def hq_floor_positions() -> dict[str, tuple[int, int]]:
    """Pixel (x, y) anchor on floor_hq.png for every HQ floor-placed device (TYPE=6 center == (X, Y))."""
    m: dict[str, tuple[float, float]] = {}
    # Production Floor: 10 agent PCs spread cleanly across 2 rows + 2 TLs + copier + 4 wall mounts on y=7.55m
    for i in range(5):
        m[f"AGENT-PC{i + 1}"] = (AGENT_COLS_M[i], AGENT_ROW1_Y)
        m[f"AGENT-PC{i + 6}"] = (AGENT_COLS_M[i], AGENT_ROW2_Y)
    m["COPIER"] = (1.05, 6.15)
    m["TL-PC1"] = (4.725, 6.25)
    m["TL-PC2"] = (7.65, 6.25)
    m["WIFI-LT1"] = (13.8, 6.25)
    m["WJ-PRD4"] = (1.05, 7.55)
    m["WJ-PRD1"] = (2.775, 7.55)
    m["WJ-PRD2"] = (6.675, 7.55)
    m["WJ-PRD3"] = (8.625, 7.55)

    # Training Room: 10 trainee PCs + trainer PC + 3 wall mounts aligned on CAB-T line y=6.6m
    for i in range(5):
        m[f"TRAINEE-PC{i + 1}"] = (TRAINEE_COLS_M[i], TRAINEE_ROW1_Y)
        m[f"TRAINEE-PC{i + 6}"] = (TRAINEE_COLS_M[i], TRAINEE_ROW2_Y)
    m["TRAINER-PC"] = (22.00, 1.15)
    m["WJ-TRN1"] = (19.60, 6.60)
    m["WJ-TRN2"] = (21.20, 6.60)
    m["WJ-TRN3"] = (24.40, 6.60)

    # QA Room & Conference Room
    m["QA-PC"] = (27.00, 0.90)
    m["REC-PC"] = (29.00, 0.90)
    m["WJ-QA"] = (28.00, 2.60)
    m["CONF-TV"] = (34.00, 0.90)
    m["CONF-LT1"] = (34.00, 2.90)
    m["CONF-LT2"] = (34.00, 5.20)
    m["WJ-CNF"] = (31.60, 5.20)

    # Middle Core Offices (IT, Ops, HR, Clinic, Huddle)
    m["IT-PC"] = (26.25, 10.65)
    m["IT-BENCH"] = (26.25, 11.70)
    m["WJ-IT"] = (26.25, 12.70)
    m["OPS-MGR-PC"] = (29.80, 11.80)
    m["WJ-OPS"] = (28.00, 11.80)
    m["HR-PC"] = (29.80, 14.40)
    m["WJ-HR"] = (28.00, 14.40)
    m["CLINIC-PC"] = (23.80, 14.00)
    m["WJ-CLN"] = (23.80, 15.30)
    m["HUDDLE-TV"] = (34.40, 12.10)
    m["WJ-HUD"] = (32.30, 12.10)

    # Reception & South Wing
    m["RECEPTION-PC"] = (17.00, 21.20)
    m["WJ-RCP"] = (17.00, 19.20)
    m["WIFI-LT2"] = (19.50, 23.80)

    # Ceiling Boxes on North/South Corridor Cable Trays & Ceiling APs
    m["CB-1"] = (18.00, TRAY_TOP_M)
    m["CB-2"] = (21.50, TRAY_BOT_M)
    m["AP1"] = (4.725, 1.65)
    m["AP2"] = (13.50, 2.20)
    m["AP3"] = (22.00, 3.95)
    m["AP4"] = (35.80, 6.00)
    m["AP5"] = (30.00, 8.65)
    m["AP6"] = (6.00, 23.30)
    m["AP7"] = (14.50, 23.50)
    m["AP8"] = (25.00, 22.00)

    return {k: (fx(xm), fy(ym)) for k, (xm, ym) in m.items()}


def branch_floor_positions(tag: str) -> dict[str, tuple[int, int]]:
    """Pixel (x, y) anchor on floor_clark.png / floor_davao.png for every branch floor device."""
    m: dict[str, tuple[float, float]] = {}
    for i in range(5):
        m[f"{tag}-AGENT-PC{i + 1}"] = (AGENT_COLS_M[i], AGENT_ROW1_Y)
        m[f"{tag}-AGENT-PC{i + 6}"] = (AGENT_COLS_M[i], AGENT_ROW2_Y)
    m[f"{tag}-TL-PC"] = (4.725, 6.25)
    m[f"{tag}-WJ-PRD1"] = (2.775, 7.55)
    m[f"{tag}-WJ-PRD-TL"] = (4.725, 7.55)
    m[f"{tag}-WJ-PRD2"] = (6.675, 7.55)
    m[f"{tag}-WJ-PRD3"] = (8.625, 7.55)

    m[f"{tag}-QA-PC"] = (27.10, 0.90)
    m[f"{tag}-WJ-QA"] = (27.10, 2.60)
    m[f"{tag}-IT-PC"] = (26.25, 11.00)
    m[f"{tag}-WJ-IT"] = (26.25, 12.70)
    m[f"{tag}-LEAD-PC"] = (29.80, 11.80)
    m[f"{tag}-WJ-LEAD"] = (28.00, 11.80)
    m[f"{tag}-HR-PC"] = (29.80, 14.40)
    m[f"{tag}-WJ-HR"] = (28.00, 14.40)

    return {k: (fx(xm), fy(ym)) for k, (xm, ym) in m.items()}


def site_closets_spec(site: str, include_pdd: bool) -> dict[str, list[list[str]]]:
    """Return {closet_name: [rack1_devices, rack2_devices, ...]} for a site."""
    if site == "cebu":
        r1 = (["Power Distribution Device0"] if include_pdd else []) + [
            "ISP-CEBU", "R-CEBU", "SW-CORE", "PP-M",
        ]
        r2 = (["Power Distribution Device3"] if include_pdd else []) + [
            "SRV-1", "SRV-2",
        ]
        return {
            "MDF": [r1, r2],
            "IDF-1": [["DSW-1", "SW-QC", "PP-1"]],
            "IDF-2": [["DSW-2", "SW-OFC", "PP-2"]],
            "CAB-P": [["SW-PRD", "PP-P"]],
            "CAB-T": [["SW-TRN", "PP-T"]],
        }
    tag = "CLK" if site == "clark" else "DVO"
    rtr = "R-CLARK" if site == "clark" else "R-DAVAO"
    mdf_r = (["Power Distribution Device0"] if include_pdd else []) + [rtr]
    idf2_r = (["Power Distribution Device3"] if include_pdd else []) + [
        f"{tag}-DSW-2", f"{tag}-SW-STAFF", f"{tag}-PP-S",
    ]
    return {
        "MDF": [mdf_r],
        "IDF-1": [[f"{tag}-DSW-1"]],
        "IDF-2": [idf2_r],
        "CAB-P": [[f"{tag}-SW-AGENTS", f"{tag}-PP-A"]],
    }


# ============================================================ XML Node Constructors

def _set_text(parent: ET.Element, tag: str, val: str) -> None:
    el = parent.find(tag)
    if el is None:
        el = ET.SubElement(parent, tag)
    el.text = val


def make_container_node(
    template_env: ET.Element,
    node_type: str,
    name: str,
    x: float,
    y: float,
    w: float,
    h: float,
    d: float,
    sx: float,
    sy: float,
    path_str: str,
    scaled_w: int,
    scaled_h: int,
    scale_factor: float = 1.0,
    include_env: bool = True,
    uid: str | None = None,
) -> ET.Element:
    n = ET.Element("NODE")
    ET.SubElement(n, "X").text = f"{x:g}"
    ET.SubElement(n, "Y").text = f"{y:g}"
    ET.SubElement(n, "TYPE").text = node_type
    ET.SubElement(n, "NAME").text = name
    ET.SubElement(n, "SX").text = f"{sx:.6g}"
    ET.SubElement(n, "SY").text = f"{sy:.6g}"
    ET.SubElement(n, "W").text = f"{w:.6g}"
    ET.SubElement(n, "H").text = f"{h:.6g}"
    ET.SubElement(n, "D").text = f"{d:.6g}"
    ET.SubElement(n, "PATH").text = path_str
    ET.SubElement(n, "CHILDREN")
    ET.SubElement(n, "MANUAL_SCALING").text = "false"
    ET.SubElement(n, "SCALED_PIXMAP_WIDTH").text = str(scaled_w)
    ET.SubElement(n, "SCALED_PIXMAP_HEIGHT").text = str(scaled_h)
    ET.SubElement(n, "INIT_WIDTH").text = f"{w:.6g}"
    ET.SubElement(n, "INIT_HEIGHT").text = f"{h:.6g}"
    ET.SubElement(n, "INIT_DEPTH").text = f"{d:.6g}"
    ET.SubElement(n, "INIT_SX").text = f"{sx:.6g}"
    ET.SubElement(n, "INIT_SY").text = f"{sy:.6g}"
    ET.SubElement(n, "INIT_SZ").text = f"{sx:.6g}"
    ET.SubElement(n, "BG_TILED").text = "false"
    ET.SubElement(n, "CUSTOM_IMAGE_WIDTH").text = "-1"
    ET.SubElement(n, "CUSTOM_IMAGE_HEIGHT").text = "-1"
    ET.SubElement(n, "SCALE_FACTOR").text = f"{scale_factor:.6g}"
    if include_env:
        n.append(copy.deepcopy(template_env))
    ET.SubElement(n, "UUID_STR").text = uid or new_uuid()
    ET.SubElement(n, "SLOT").text = "0"
    ET.SubElement(n, "SUB_SLOT").text = "0"
    ET.SubElement(n, "ICP_CSX").text = "0"
    ET.SubElement(n, "ICP_CSY").text = "0"
    return n


def rebuild_pkt(src_name: str, sites: list[str], preloaded: dict[str, str], dry_run: bool = False) -> dict:
    import hashlib, math
    src_path = os.path.join(BACKUP_DIR, src_name)
    out_path = os.path.join(OUT_DIR, src_name)
    raw = open(src_path, "rb").read()
    root = ET.fromstring(pkt_xml.decode_pkt(raw))

    # Snapshot hashes of every DEVICE <ENGINE> and <LINKS> to prove 100% config preservation
    orig_engines = {
        d.find("ENGINE").findtext("NAME"): hashlib.sha256(ET.tostring(d.find("ENGINE"))).hexdigest()
        for d in root.find("NETWORK").find("DEVICES").findall("DEVICE")
    }
    orig_links_hash = hashlib.sha256(ET.tostring(root.find("NETWORK").find("LINKS"))).hexdigest()

    # 1. Enable Cable Length Effects ON & hide purple AP wireless signal tint in Physical Workspace
    opts = root.find("OPTIONS")
    _set_text(opts, "ENABLE_CABLE_LENGTH_EFFECTS", "true")
    _set_text(opts, "HIDE_WIRELESS_COVERAGE_RANGE", "true")

    # 2. Index every existing DEVICE and its PHYSICALWORKSPACE TYPE=6 NODE
    dev_map: dict[str, ET.Element] = {}
    dev_type_map: dict[str, str] = {}
    for d in root.find("NETWORK").find("DEVICES").findall("DEVICE"):
        eng = d.find("ENGINE")
        nm = eng.findtext("NAME")
        dev_map[nm] = d
        dev_type_map[nm] = eng.findtext("TYPE", "")

    pw = root.find("PHYSICALWORKSPACE")
    old_inter = pw.find("NODE")
    template_env = old_inter.find("ENVIRONMENT")
    old_dev_nodes: dict[str, ET.Element] = {}
    for node in pw.iter("NODE"):
        if node.findtext("TYPE") == "6":
            old_dev_nodes[node.findtext("NAME")] = node

    assert set(dev_map) == set(old_dev_nodes), f"{src_name}: device mismatch"

    # 3. Build PIXMAPBANK cleanly with all required backgrounds for this file
    pb_el = root.find("PIXMAPBANK")
    pb_el.clear()
    # Keep empty default image entry PT uses
    empty_im = ET.SubElement(pb_el, "IMAGE")
    ET.SubElement(empty_im, "IMAGE_PATH").text = ""
    ET.SubElement(empty_im, "IMAGE_CONTENT").text = ""

    needed_bgs = ["intercity_3_sites.png"]
    for s in sites:
        _, city_bg, _, _, floor_bg = SITE_META[s]
        needed_bgs.extend([city_bg, floor_bg])

    bg_dims: dict[str, tuple[int, int]] = {}
    for bg_fn in dict.fromkeys(needed_bgs):
        b64, w, h = load_bg_image(bg_fn, preloaded)
        bg_dims[bg_fn] = (w, h)
        im = ET.SubElement(pb_el, "IMAGE")
        ET.SubElement(im, "IMAGE_PATH").text = pt_path(bg_fn)
        ET.SubElement(im, "IMAGE_CONTENT").text = b64

    # 4. Build clean PHYSICALWORKSPACE hierarchy
    inter_uid = old_inter.findtext("UUID_STR") or new_uuid()
    iw, ih = bg_dims["intercity_3_sites.png"]
    inter_w = 20000.0
    inter_sx = inter_w / iw
    inter_h = ih * inter_sx
    new_inter = make_container_node(
        template_env, "0", "Philippines",
        0, 0, inter_w, inter_h, 30.48, inter_sx, inter_sx,
        pt_path("intercity_3_sites.png"), 0, 0, scale_factor=0.5,
        include_env=True, uid=inter_uid,
    )
    inter_ch = new_inter.find("CHILDREN")

    placed: set[str] = set()
    first_mdf_path: str | None = None
    container_paths: list[str] = [inter_uid]
    bldg_floor_bg: dict[str, str] = {}

    for s_idx, site in enumerate(sites):
        city_name, city_bg, bldg_name, (bx, by), floor_bg = SITE_META[site]
        cx_i, cy_i = INTERCITY_POS[site]
        cw_px, ch_px = bg_dims[city_bg]
        city_w = 1400.0
        city_sx = city_w / cw_px
        city_h = ch_px * city_sx

        city_uid = new_uuid()
        city_path = f"{inter_uid},{city_uid}"
        container_paths.append(city_path)
        city_node = make_container_node(
            template_env, "1", city_name,
            cx_i, cy_i, city_w, city_h, 30.48, city_sx, city_sx,
            pt_path(city_bg), 156, 98, scale_factor=0.6,
            include_env=True, uid=city_uid,
        )
        inter_ch.append(city_node)

        # Building node at EXACT real scale: 3444 x 2157 px at 74 px/m = 46.54 m x 29.15 m
        bldg_uid = new_uuid()
        bldg_path = f"{city_path},{bldg_uid}"
        container_paths.append(bldg_path)
        bldg_floor_bg[bldg_path] = floor_bg
        bldg_node = make_container_node(
            template_env, "2", bldg_name,
            bx, by, FLOOR_W_M, FLOOR_H_M, 3.6576, FLOOR_SX, FLOOR_SX,
            pt_path(floor_bg), 140, 88, scale_factor=0.35,
            include_env=True, uid=bldg_uid,
        )
        city_node.find("CHILDREN").append(bldg_node)
        bldg_ch = bldg_node.find("CHILDREN")

        # Separate Wiring Closets for this site (TYPE=3 uses X,Y as top-left; center on marker so cable anchor == marker)
        include_pdd = (s_idx == 0)  # Single-site files or Cebu HQ in tulay_network.pkt holds the 2 PDDs
        closets = site_closets_spec(site, include_pdd)
        for closet_name, racks in closets.items():
            cl_xm, cl_ym = CLOSET_POS_M[closet_name]
            cl_cx, cl_cy = fx(cl_xm), fy(cl_ym)
            icon_m = CLOSET_SIZE_M[closet_name]
            half_px = int(round(icon_m * PX_PER_M / 2.0))
            icon_px = half_px * 2
            icon_m_exact = icon_px / PX_PER_M
            cl_x = cl_cx - half_px
            cl_y = cl_cy - half_px
            closet_uid = new_uuid()
            closet_path = f"{bldg_path},{closet_uid}"
            container_paths.append(closet_path)
            if first_mdf_path is None and closet_name == "MDF":
                first_mdf_path = closet_path

            closet_node = make_container_node(
                template_env, "3", closet_name,
                cl_x, cl_y, icon_m_exact, icon_m_exact, 3.6576, icon_m_exact / 100.0, icon_m_exact / 100.0,
                "../art/Background/grid_100x100.png", icon_px, icon_px,
                scale_factor=1.0, include_env=True, uid=closet_uid,
            )
            bldg_ch.append(closet_node)
            closet_ch = closet_node.find("CHILDREN")

            for rack_devs in racks:
                rack_uid = new_uuid()
                rack_path = f"{closet_path},{rack_uid}"
                container_paths.append(rack_path)
                rack_node = make_container_node(
                    template_env, "4", "Rack",
                    0, 0, 20.0, 20.0, 0.0, 0.2, 0.2,
                    "../art/Background/grid_100x100.png", 0, 0,
                    scale_factor=1.0, include_env=False, uid=rack_uid,
                )
                closet_ch.append(rack_node)
                rack_ch = rack_node.find("CHILDREN")

                slot_x = 0
                for dname in rack_devs:
                    if dname not in dev_map:
                        continue
                    dnode = copy.deepcopy(old_dev_nodes[dname])
                    duid = dnode.findtext("UUID_STR")
                    _set_text(dnode, "X", str(slot_x))
                    _set_text(dnode, "Y", "0")
                    _set_text(dnode, "SLOT", "0")
                    _set_text(dnode, "SUB_SLOT", "0")
                    _set_text(dnode, "SCALED_PIXMAP_WIDTH", "0")
                    _set_text(dnode, "SCALED_PIXMAP_HEIGHT", "0")
                    rack_ch.append(dnode)

                    # Sync DEVICE WORKSPACE paths
                    ws = dev_map[dname].find("WORKSPACE")
                    _set_text(ws, "PHYSICAL", f"{rack_path},{duid}")
                    cpur = ws.find("PHYSICAL_CPUR")
                    _set_text(cpur, "PARENT_PATH", rack_path)
                    _set_text(cpur, "X", str(slot_x))
                    _set_text(cpur, "Y", "0")
                    _set_text(cpur, "X_PN", f"{slot_x / FLOOR_W_PX:.6g}")
                    _set_text(cpur, "Y_PN", "0")

                    placed.add(dname)
                    slot_x += RACK_STEP.get(dev_type_map[dname], 8)

        # Floor-placed devices (PCs, Laptops, Copier, APs, WJ-*, CB-*)
        floor_pos = hq_floor_positions() if site == "cebu" else branch_floor_positions("CLK" if site == "clark" else "DVO")
        for dname, (px, py) in floor_pos.items():
            if dname not in dev_map:
                continue
            dnode = copy.deepcopy(old_dev_nodes[dname])
            duid = dnode.findtext("UUID_STR")
            _set_text(dnode, "X", str(px))
            _set_text(dnode, "Y", str(py))
            _set_text(dnode, "SLOT", "0")
            _set_text(dnode, "SUB_SLOT", "0")
            # Give clean icon dimensions on floor plan (keep existing if non-zero else 48x36)
            sw = dnode.findtext("SCALED_PIXMAP_WIDTH", "0")
            if sw in ("0", "", None):
                _set_text(dnode, "SCALED_PIXMAP_WIDTH", "48")
                _set_text(dnode, "SCALED_PIXMAP_HEIGHT", "36")
            bldg_ch.append(dnode)

            ws = dev_map[dname].find("WORKSPACE")
            _set_text(ws, "PHYSICAL", f"{bldg_path},{duid}")
            cpur = ws.find("PHYSICAL_CPUR")
            _set_text(cpur, "PARENT_PATH", bldg_path)
            _set_text(cpur, "X", str(px))
            _set_text(cpur, "Y", str(py))
            _set_text(cpur, "X_PN", f"{px / FLOOR_W_PX:.6g}")
            _set_text(cpur, "Y_PN", f"{py / FLOOR_H_PX:.6g}")
            placed.add(dname)

    missing = set(dev_map) - placed
    assert not missing, f"{src_name}: unplaced devices: {sorted(missing)}"

    # Replace old NODE & update HOMERACK
    pw.remove(old_inter)
    # Insert new_inter right after HOMERACK
    hr = pw.find("HOMERACK")
    hr.text = first_mdf_path
    idx = list(pw).index(hr) + 1
    pw.insert(idx, new_inter)

    # 5. Build clean GEOVIEW_GRAPHICSITEMS with strict 90-degree orthogonal corridor/wall routing
    # PT cable anchors: TYPE=3 (closet) anchors at (X + W//2, Y + H//2); TYPE=6 (floor device) anchors at (X, Y)
    ref_to_name = {
        d.find("ENGINE").findtext("SAVE_REF_ID"): d.find("ENGINE").findtext("NAME")
        for d in root.find("NETWORK").find("DEVICES").findall("DEVICE")
    }
    bldg_dev_visual: dict[str, tuple[str, str, str, int, int]] = {}  # dev -> (bldg_path, vis_path, vis_label, cx_px, cy_px)
    for city_n in new_inter.find("CHILDREN").findall("NODE"):
        c_uid = city_n.findtext("UUID_STR")
        for bldg_n in city_n.find("CHILDREN").findall("NODE"):
            b_uid = bldg_n.findtext("UUID_STR")
            bp = f"{inter_uid},{c_uid},{b_uid}"
            for ch_n in bldg_n.find("CHILDREN").findall("NODE"):
                tp = ch_n.findtext("TYPE")
                ch_uid = ch_n.findtext("UUID_STR")
                ch_path = f"{bp},{ch_uid}"
                nx = int(round(float(ch_n.findtext("X", "0"))))
                ny = int(round(float(ch_n.findtext("Y", "0"))))
                if tp == "3":
                    cx = nx + int(round(float(ch_n.findtext("SCALED_PIXMAP_WIDTH", "0")))) // 2
                    cy = ny + int(round(float(ch_n.findtext("SCALED_PIXMAP_HEIGHT", "0")))) // 2
                    cname = ch_n.findtext("NAME", "")
                    for rk in ch_n.find("CHILDREN").findall("NODE"):
                        for dn in rk.find("CHILDREN").findall("NODE"):
                            if dn.findtext("TYPE") == "6":
                                bldg_dev_visual[dn.findtext("NAME")] = (bp, ch_path, cname, cx, cy)
                elif tp == "6":
                    dnm = ch_n.findtext("NAME", "")
                    bldg_dev_visual[dnm] = (bp, ch_path, dnm, nx, ny)

    def _strip_site(lbl: str) -> str:
        for pref in ("CLK-", "DVO-"):
            if lbl.startswith(pref):
                return lbl[len(pref):]
        return lbl

    def _clean_orthogonal_bends(x1: int, y1: int, bends: list[tuple[int, int]], x2: int, y2: int) -> list[tuple[int, int]]:
        """Deduplicate consecutive points and collapse collinear intermediate waypoints."""
        pts: list[tuple[int, int]] = [(x1, y1)]
        for pt in bends + [(x2, y2)]:
            if pt != pts[-1]:
                pts.append(pt)
        simplified: list[tuple[int, int]] = [pts[0]]
        for k in range(1, len(pts) - 1):
            ax, ay = simplified[-1]
            bx, by = pts[k]
            cx, cy = pts[k + 1]
            if (ax == bx == cx) or (ay == by == cy):
                continue
            simplified.append((bx, by))
        if len(pts) > 1:
            simplified.append(pts[-1])
        return simplified[1:-1]

    def _stagger_seq(idx: int, step: int = 3) -> int:
        """Symmetric stagger sequence: 0, -step, +step, -2*step, +2*step, ..."""
        if idx == 0:
            return 0
        k = (idx + 1) // 2
        return -k * step if idx % 2 == 1 else k * step

    # Packet Tracer prepends 1 implicit wireless link per wireless-capable device (AP / Wi-Fi laptop)
    # ahead of <LINKS> in its internal network link array; GEOCONNECTIONITEM <Link> uses that offset index.
    wireless_offset = sum(
        1 for d in root.find("NETWORK").find("DEVICES").findall("DEVICE")
        if any("Wireless" in (p.findtext("TYPE") or "") for p in d.iter("PORT"))
    )

    # Group visible building-level links (intra-building AND cross-building WAN serial exits) by building path
    bldg_site_key: dict[str, str] = {}
    for s_key in sites:
        _, _, bname, _, _ = SITE_META[s_key]
        for b_p in bldg_floor_bg:
            # match via floor_bg
            if bldg_floor_bg[b_p] == SITE_META[s_key][4]:
                bldg_site_key[b_p] = s_key

    all_links = root.find("NETWORK").find("LINKS").findall("LINK")
    bldg_links: dict[str, list[tuple[int, ET.Element]]] = {}
    bldg_wan_links: dict[str, list[tuple[int, ET.Element, bool, str, str, int, int]]] = {}
    for li, lk in enumerate(all_links):
        cab = lk.find("CABLE")
        if cab is None:
            continue
        fa = ref_to_name.get(cab.findtext("FROM", ""))
        fb = ref_to_name.get(cab.findtext("TO", ""))
        if fa not in bldg_dev_visual or fb not in bldg_dev_visual:
            continue
        bp1, vp1, _, x1, y1 = bldg_dev_visual[fa]
        bp2, vp2, _, x2, y2 = bldg_dev_visual[fb]
        if bp1 == bp2 and vp1 != vp2:
            bldg_links.setdefault(bp1, []).append((wireless_offset + li, lk))
        elif bp1 != bp2:
            # Cross-building WAN link (e.g. ISP-CEBU <-> R-CLARK / R-DAVAO): route orthogonally out corridor trays
            bldg_wan_links.setdefault(bp1, []).append((wireless_offset + li, lk, True, vp1, bp2, x1, y1))
            bldg_wan_links.setdefault(bp2, []).append((wireless_offset + li, lk, False, vp2, bp1, x2, y2))

    total_bend_points = 0
    max_routed_m = 0.0
    max_routed_pair = ""

    gv = root.find("GEOVIEW_GRAPHICSITEMS")
    if gv is not None:
        gv.clear()
        for cp in container_paths:
            po = ET.SubElement(gv, "ParentPhyObject")
            ET.SubElement(po, "Path").text = cp
            gci_el = ET.SubElement(po, "GeoConnectionItems")
            bpi_el = ET.SubElement(po, "BreakPointItems")
            ET.SubElement(po, "GroupPointItems")
            ET.SubElement(po, "EllipticalShapes")
            ET.SubElement(po, "RectangularShapes")
            ET.SubElement(po, "LineShapes")
            ET.SubElement(po, "NoteEdits")
            ET.SubElement(po, "PolygonShapes")

            if cp not in bldg_links and cp not in bldg_wan_links:
                continue

            y_tray_top, y_tray_bot = FLOOR_TRAY_Y[bldg_floor_bg[cp]]
            top_lanes: dict[tuple[str, str], int] = {}
            bot_lanes: dict[tuple[str, str], int] = {}
            bus_lanes: dict[str, int] = {}

            def _top_y(k1: str, k2: str) -> int:
                key = tuple(sorted((k1, k2)))
                if key not in top_lanes:
                    top_lanes[key] = y_tray_top + _stagger_seq(len(top_lanes), step=3)
                return top_lanes[key]

            def _bot_y(k1: str, k2: str) -> int:
                key = tuple(sorted((k1, k2)))
                if key not in bot_lanes:
                    bot_lanes[key] = y_tray_bot + _stagger_seq(len(bot_lanes), step=3)
                return bot_lanes[key]

            def _bus_y(bus_name: str, base_y: int, step: int = 3) -> int:
                idx = bus_lanes.get(bus_name, 0)
                bus_lanes[bus_name] = idx + 1
                return base_y + _stagger_seq(idx, step=step)

            def _route_bends_px(lbl1: str, lbl2: str, x1: int, y1: int, x2: int, y2: int) -> list[tuple[int, int]]:
                """Return strictly orthogonal (0°/90°) pixel bend points from (x1,y1) -> (x2,y2)."""
                a, b = _strip_site(lbl1), _strip_site(lbl2)

                def fwd(u: str, v: str, xu: int, yu: int, xv: int, yv: int) -> list[tuple[int, int]] | None:
                    # --- 1. Backbone closet uplinks along Upper Corridor Tray (y_tray_top) ---
                    if (u, v) in (("MDF", "IDF-1"), ("MDF", "IDF-2"), ("IDF-1", "CAB-P"), ("IDF-2", "CAB-T")):
                        yt = _top_y(u, v)
                        return [(xu, yt), (xv, yt)]

                    # --- 2. Wall mounts -> closets ---
                    if u in ("WJ-PRD1", "WJ-PRD2", "WJ-PRD3", "WJ-PRD4") and v == "CAB-P":
                        return [] if yu == yv else [(xu, yv)]
                    if u in ("WJ-TRN1", "WJ-TRN2", "WJ-TRN3") and v == "CAB-T":
                        return [] if yu == yv else [(xu, yv)]
                    if u == "WJ-IT" and v == "IDF-2":
                        return [] if yu == yv else [(xu, yv)]
                    if u == "WJ-QA" and v == "IDF-1":
                        return [(xu, yv)]
                    if u in ("WJ-PRD-TL", "WJ-QA", "WJ-CNF", "WJ-OPS", "WJ-LEAD", "WJ-HUD") and v in ("IDF-1", "IDF-2"):
                        yt = _top_y(u, v)
                        return [(xu, yt), (xv, yt)]
                    if u in ("WJ-HR", "WJ-CLN", "WJ-RCP") and v == "IDF-2":
                        yb = _bot_y(u, v)
                        return [(xu, yb), (xv, yb)]

                    # --- 3. AP ceiling boxes <-> MDF & APs <-> ceiling boxes ---
                    if u == "CB-1" and v == "MDF":
                        yt = _top_y(u, v)
                        return [(xu, yt), (xv, yt)]
                    if u == "CB-2" and v == "MDF":
                        yb = _bot_y(u, v)
                        return [(xu, yb), (xv, yb)]
                    if u in ("AP1", "AP2", "AP3", "AP4") and v == "CB-1":
                        yt = _top_y(u, v)
                        return [(xu, yt), (xv, yt)]
                    if u == "AP5" and v == "CB-2":
                        yt = _top_y(u, v)
                        return [(xu, yt), (xv, yt)]
                    if u in ("AP6", "AP7", "AP8") and v == "CB-2":
                        yb = _bot_y(u, v)
                        return [(xu, yb), (xv, yb)]

                    # --- 4. End devices -> Wall Mounts (strictly 90° Manhattan drops) ---
                    if u.startswith("AGENT-PC") and v.startswith("WJ-PRD"):
                        num = int(u.replace("AGENT-PC", ""))
                        yb = _bus_y("prd_r1", fy(3.85), 3) if num <= 5 else _bus_y("prd_r2", fy(5.45), 3)
                        return [(xu, yb), (xv, yb)]
                    if u in ("TL-PC1", "TL-PC2") and v.startswith("WJ-PRD"):
                        yb = _bus_y("prd_tl", fy(6.95), 3)
                        return [(xu, yb), (xv, yb)]
                    if u.startswith("TRAINEE-PC") and v.startswith("WJ-TRN"):
                        num = int(u.replace("TRAINEE-PC", ""))
                        yb = _bus_y("trn_r1", fy(3.55), 3) if num <= 5 else _bus_y("trn_r2", fy(5.85), 3)
                        return [(xu, yb), (xv, yb)]
                    if u == "TRAINER-PC" and v == "WJ-TRN3":
                        return [(xv, yu)]
                    if u in ("QA-PC", "REC-PC") and v == "WJ-QA":
                        if xu == xv:
                            return []
                        yb = _bus_y("qa_row", fy(1.75), 3)
                        return [(xu, yb), (xv, yb)]
                    if u in ("CONF-TV", "CONF-LT1", "CONF-LT2") and v == "WJ-CNF":
                        return [] if yu == yv else [(xv, yu)]
                    if u in ("TL-PC", "COPIER", "IT-PC", "IT-BENCH", "OPS-MGR-PC", "LEAD-PC",
                             "HR-PC", "CLINIC-PC", "HUDDLE-TV", "RECEPTION-PC") and v.startswith("WJ-"):
                        if xu == xv or yu == yv:
                            return []
                        return [(xu, yv)]
                    return None

                pts = fwd(a, b, x1, y1, x2, y2)
                if pts is None:
                    rev = fwd(b, a, x2, y2, x1, y1)
                    pts = list(reversed(rev)) if rev is not None else ([] if (x1 == x2 or y1 == y2) else [(x1, y2)])
                return _clean_orthogonal_bends(x1, y1, pts, x2, y2)

            entries = bldg_links.get(cp, [])
            wan_entries = bldg_wan_links.get(cp, [])
            n_base = len(entries) + len(wan_entries)
            # First pass: create base segments (indices 0..n_base-1), collect extra segments & breakpoints
            extra_segs: list[ET.Element] = []
            bps: list[tuple[int, int, int, int]] = []

            def _make_seg(sx: int, sy: int, ex: int, ey: int, color: str, vp1: str, vp2: str,
                          start_cable: int, is_start: bool, is_end: bool, link_idx: int) -> ET.Element:
                el = ET.Element("GEOCONNECTIONITEM")
                ET.SubElement(el, "StartX").text = str(sx)
                ET.SubElement(el, "StartY").text = str(sy)
                ET.SubElement(el, "EndX").text = str(ex)
                ET.SubElement(el, "EndY").text = str(ey)
                ET.SubElement(el, "Color").text = color
                ET.SubElement(el, "PhysicalObject1").text = vp1
                ET.SubElement(el, "PhysicalObject2").text = vp2
                ET.SubElement(el, "StartCable").text = str(start_cable)
                ET.SubElement(el, "IsStartCable").text = "true" if is_start else "false"
                ET.SubElement(el, "IsEndCable").text = "true" if is_end else "false"
                ET.SubElement(el, "GroupPoints").text = "0"
                ET.SubElement(el, "Link").text = str(link_idx)
                return el

            for seg0_idx, (li, lk) in enumerate(entries):
                cab = lk.find("CABLE")
                fa = ref_to_name[cab.findtext("FROM")]
                fb = ref_to_name[cab.findtext("TO")]
                _, vp1, lbl1, x1, y1 = bldg_dev_visual[fa]
                _, vp2, lbl2, x2, y2 = bldg_dev_visual[fb]
                ctype = cab.findtext("TYPE", "eStraightThrough")
                ports = [p.text or "" for p in cab.findall("PORT")]
                if ctype == "eCrossOver":
                    color = "#f7990d"
                elif any("PunchDown" in p for p in ports):
                    color = "#000000"
                else:
                    color = "#6ba72e"

                bends_px = _route_bends_px(lbl1, lbl2, x1, y1, x2, y2)

                poly = [(x1, y1)] + bends_px + [(x2, y2)]
                for k in range(len(poly) - 1):
                    pxa, pya = poly[k]
                    pxb, pyb = poly[k + 1]
                    assert pxa == pxb or pya == pyb, (
                        f"{src_name}: NON-ORTHOGONAL segment on {fa} ({lbl1}) -> {fb} ({lbl2}): "
                        f"({pxa},{pya}) -> ({pxb},{pyb}) | poly={poly}"
                    )
                routed_m = sum(math.hypot((poly[k+1][0] - poly[k][0]) * FLOOR_SX,
                                          (poly[k+1][1] - poly[k][1]) * FLOOR_SX)
                               for k in range(len(poly) - 1))
                if lk.findtext("TYPE") == "eCopper":
                    assert routed_m < 95.0, f"{src_name}: routed copper link {fa}->{fb} = {routed_m:.1f}m >= 95m"
                    if routed_m > max_routed_m:
                        max_routed_m = routed_m
                        max_routed_pair = f"{fa} -> {fb}"

                if not bends_px:
                    gci_el.append(_make_seg(x1, y1, x2, y2, color, vp1, vp2, seg0_idx, True, True, li))
                else:
                    gci_el.append(_make_seg(x1, y1, bends_px[0][0], bends_px[0][1], color, vp1, vp2,
                                            seg0_idx, True, False, li))
                    prev_idx = seg0_idx
                    for bi, (bx, by) in enumerate(bends_px):
                        nx, ny = bends_px[bi + 1] if bi + 1 < len(bends_px) else (x2, y2)
                        is_last = (bi + 1 == len(bends_px))
                        new_idx = n_base + len(extra_segs)
                        extra_segs.append(_make_seg(bx, by, nx, ny, color, vp1, vp2,
                                                    seg0_idx, False, is_last, li))
                        bps.append((bx, by, prev_idx, new_idx))
                        prev_idx = new_idx
                        total_bend_points += 1

            # Cross-building WAN serial cables (ISP-CEBU <-> R-CLARK / R-DAVAO):
            # Route strictly orthogonally along corridor trays to outside the building wall so zero wires cut across offices.
            for w_off, (w_li, w_lk, is_from, local_vp, remote_bp, lx, ly) in enumerate(wan_entries):
                seg0_idx = len(entries) + w_off
                s_loc = bldg_site_key.get(cp, "cebu")
                s_rem = bldg_site_key.get(remote_bp, "clark")
                dx_i = INTERCITY_POS[s_rem][0] - INTERCITY_POS[s_loc][0]
                dy_i = INTERCITY_POS[s_rem][1] - INTERCITY_POS[s_loc][1]
                # Far virtual endpoint direction matching PT's intercity projection
                far_x = lx + int(dx_i * 750)
                far_y = ly + int(dy_i * 750)
                if dx_i < 0:
                    # NW-bound (Cebu->Clark, Davao->Cebu): exit MDF up to North Corridor Tray, straight West past left edge
                    yt = _top_y("WAN", f"{s_loc}-{s_rem}")
                    route_from_mdf = [(lx, yt), (-20, yt)]
                else:
                    # SE-bound (Cebu->Davao, Clark->Cebu): exit MDF down to South Corridor Tray, East past Stair 2 (x=3038),
                    # straight South along the white gap between building wall (3020) and Legend (3060) to below floor (y=2170)
                    yb = _bot_y("WAN", f"{s_loc}-{s_rem}")
                    route_from_mdf = [(lx, yb), (3038, yb), (3038, 2170)]

                w_color = "#1e59a5"
                if is_from:
                    vp1_w, vp2_w = local_vp, "NULL"
                    sx, sy, ex, ey = lx, ly, far_x, far_y
                    wbends = route_from_mdf
                else:
                    vp1_w, vp2_w = "NULL", local_vp
                    sx, sy, ex, ey = far_x, far_y, lx, ly
                    wbends = list(reversed(route_from_mdf))

                gci_el.append(_make_seg(sx, sy, wbends[0][0], wbends[0][1], w_color, vp1_w, vp2_w,
                                        seg0_idx, True, False, w_li))
                prev_idx = seg0_idx
                for bi, (bx, by) in enumerate(wbends):
                    nx, ny = wbends[bi + 1] if bi + 1 < len(wbends) else (ex, ey)
                    is_last = (bi + 1 == len(wbends))
                    new_idx = n_base + len(extra_segs)
                    extra_segs.append(_make_seg(bx, by, nx, ny, w_color, vp1_w, vp2_w,
                                                seg0_idx, False, is_last, w_li))
                    bps.append((bx, by, prev_idx, new_idx))
                    prev_idx = new_idx
                    total_bend_points += 1

            for es in extra_segs:
                gci_el.append(es)
            for bx, by, c1, c2 in bps:
                bp_el = ET.SubElement(bpi_el, "BREAKPOINTITEM")
                ET.SubElement(bp_el, "X").text = str(bx)
                ET.SubElement(bp_el, "Y").text = str(by)
                ET.SubElement(bp_el, "Cable1").text = str(c1)
                ET.SubElement(bp_el, "Cable2").text = str(c2)

    # 6. Deep integrity & real-scale cable length audit before encoding
    new_engines = {
        d.find("ENGINE").findtext("NAME"): hashlib.sha256(ET.tostring(d.find("ENGINE"))).hexdigest()
        for d in root.find("NETWORK").find("DEVICES").findall("DEVICE")
    }
    assert new_engines == orig_engines, f"{src_name}: DEVICE ENGINE modified!"
    assert hashlib.sha256(ET.tostring(root.find("NETWORK").find("LINKS"))).hexdigest() == orig_links_hash, \
        f"{src_name}: LINKS modified!"
    assert opts.findtext("ENABLE_CABLE_LENGTH_EFFECTS") == "true"

    # Verify zero default container names and collect building-level coordinates for every device
    forbidden = {"Intercity", "Home City", "Corporate Office", "Main Wiring Closet", "Wiring Closet", "Clark Wiring Closet"}
    pixmap_paths = {im.findtext("IMAGE_PATH", "") for im in pb_el.findall("IMAGE")}
    uid_paths: dict[str, str] = {}
    dev_bldg_xy: dict[str, tuple[str, float, float]] = {}  # dev_name -> (bldg_name, x_px, y_px)

    def walk(node: ET.Element, prefix: str, bldg_name: str | None = None, closet_xy: tuple[float, float] | None = None):
        uid = node.findtext("UUID_STR", "")
        cur = f"{prefix},{uid}" if prefix else uid
        nm = node.findtext("NAME", "")
        tp = node.findtext("TYPE", "")
        if tp in ("0", "1", "2", "3"):
            assert nm not in forbidden, f"{src_name}: forbidden default name {nm!r}"
            p = node.findtext("PATH", "")
            if p and not p.startswith("../art/"):
                assert p in pixmap_paths, f"{src_name}: missing pixmap for {nm}: {p}"
        uid_paths[cur] = nm
        nx = float(node.findtext("X", "0"))
        ny = float(node.findtext("Y", "0"))
        if tp == "2":
            bldg_name = nm
        elif tp == "3":
            closet_xy = (nx, ny)
        elif tp == "6":
            if closet_xy is not None:
                dev_bldg_xy[nm] = (bldg_name or "", closet_xy[0], closet_xy[1])
            else:
                dev_bldg_xy[nm] = (bldg_name or "", nx, ny)
        ch = node.find("CHILDREN")
        if ch is not None:
            for c in ch:
                if c.tag == "NODE":
                    walk(c, cur, bldg_name, closet_xy)

    walk(new_inter, "")
    for dname, d in dev_map.items():
        ws = d.find("WORKSPACE")
        p_full = ws.findtext("PHYSICAL", "")
        p_par = ws.find("PHYSICAL_CPUR").findtext("PARENT_PATH", "")
        assert p_full in uid_paths and uid_paths[p_full] == dname, f"{src_name}: bad PHYSICAL path on {dname}"
        assert p_par in uid_paths, f"{src_name}: bad PARENT_PATH on {dname}"
        if len(sites) == 3:
            b = dev_bldg_xy[dname][0]
            if dname.startswith("CLK-") or dname == "R-CLARK":
                assert b == "Clark Branch (Luzon)", f"{dname} in wrong building {b}"
            elif dname.startswith("DVO-") or dname == "R-DAVAO":
                assert b == "Davao Branch (Mindanao)", f"{dname} in wrong building {b}"
            else:
                assert b == "Cebu HQ (Visayas)", f"{dname} in wrong building {b}"

    # Audit every copper link's real-scale distance in meters
    ref_to_name = {
        d.find("ENGINE").findtext("SAVE_REF_ID"): d.find("ENGINE").findtext("NAME")
        for d in root.find("NETWORK").find("DEVICES").findall("DEVICE")
    }
    max_euclid, max_manh, max_pair = 0.0, 0.0, ""
    copper_count = 0
    for lk in root.find("NETWORK").find("LINKS").findall("LINK"):
        if lk.findtext("TYPE") != "eCopper":
            continue
        copper_count += 1
        cab = lk.find("CABLE")
        a = ref_to_name[cab.findtext("FROM")]
        b = ref_to_name[cab.findtext("TO")]
        ba, xa, ya = dev_bldg_xy[a]
        bb, xb, yb = dev_bldg_xy[b]
        assert ba == bb, f"{src_name}: copper link crosses buildings! {a} ({ba}) -> {b} ({bb})"
        dx_m = abs(xa - xb) * FLOOR_SX
        dy_m = abs(ya - yb) * FLOOR_SX
        eu = math.hypot(dx_m, dy_m)
        mh = dx_m + dy_m
        if eu > max_euclid:
            max_euclid = eu
            max_pair = f"{a} -> {b}"
        if mh > max_manh:
            max_manh = mh
        assert eu < 100.0, f"{src_name}: copper link {a}->{b} exceeds 100m ({eu:.1f}m)!"

    # 7. Serialize & encode back to .pkt
    xml_out = ET.tostring(root, encoding="utf-8")
    pkt_bytes = pkt_xml.encode_pkt(xml_out)
    check_xml = pkt_xml.decode_pkt(pkt_bytes)
    assert check_xml == xml_out, f"{src_name}: round-trip codec mismatch!"
    if not dry_run:
        with open(out_path, "wb") as f:
            f.write(pkt_bytes)

    return {
        "file": src_name,
        "devices": len(placed),
        "copper_links": copper_count,
        "bend_points": total_bend_points,
        "max_routed_m": round(max_routed_m, 1),
        "max_routed_pair": max_routed_pair,
        "max_euclid_m": round(max_euclid, 1),
        "max_manh_m": round(max_manh, 1),
        "max_pair": max_pair,
        "sites": sites,
        "bytes_in": len(raw),
        "bytes_out": len(pkt_bytes),
        "xml_bytes": len(xml_out),
    }


def main():
    dry_run = "--dry-run" in sys.argv
    only = None
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1]
    preloaded = extract_preloaded_pixmaps()
    print("Preloaded native PTiZ/JPEG pixmaps from backup:", sorted(preloaded))
    targets = [
        ("tulay_clark_luzon.pkt", ["clark"]),
        ("tulay_davao_mindanao.pkt", ["davao"]),
        ("tulay_cebu_hq_visayas.pkt", ["cebu"]),
        ("tulay_network.pkt", ["cebu", "clark", "davao"]),
    ]
    for fn, sites in targets:
        if only and fn != only:
            continue
        info = rebuild_pkt(fn, sites, preloaded, dry_run=dry_run)
        mode = "DRY-RUN" if dry_run else "WROTE  "
        print(
            f"{mode} {info['file']:28s} devs={info['devices']:3d} copper={info['copper_links']:3d} "
            f"bends={info['bend_points']:3d} max_routed={info['max_routed_m']:4.1f}m ({info['max_routed_pair']}) "
            f"size={info['bytes_in']:>9,d} -> {info['bytes_out']:>9,d}"
        )


if __name__ == "__main__":
    main()
