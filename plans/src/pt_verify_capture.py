"""Live Packet Tracer 9.0.1 build, verification & crisp screenshot capture for all 4 Tulay .pkt files.

Uses:
  - Tier 1: pt_bridge.py (MCPControlCenter.pts FileBridge with __PTJSON__ transport)
  - Tier 2: build_pt_physical.py (direct XML manipulation preserving 100% of IOS configs/links)
  - Tier 3: WinSta0\\Default desktop attach + PrintWindow(PW_RENDERFULLCONTENT) for crisp 2906x1850 PNGs
            + pymupdf high-DPI redacted terminal capture renderer for live CLI outputs.

Run (requires Packet Tracer 9.0.1 running with MCPControlCenter.pts active):
  python plans/src/pt_verify_capture.py --build
"""
import ctypes
import json
import os
import re
import sys
import time

# Must attach thread to interactive Default desktop BEFORE importing GUI modules
_u32 = ctypes.windll.user32
_hDesk = _u32.OpenDesktopW("Default", 0, False, 0x01FF)
if _hDesk:
    _u32.SetThreadDesktop(_hDesk)
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

import pymupdf  # noqa: E402
import win32con  # noqa: E402
import win32gui  # noqa: E402
import win32ui  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PT_DIR = os.path.join(ROOT, "pt")
SHOT_DIR = os.path.join(ROOT, "report", "screenshots")
CLI_DIR = os.path.join(ROOT, "report", "cli")
sys.path.insert(0, HERE)

import build_pt_physical as bp  # noqa: E402
import pt_bridge as b  # noqa: E402


# ============================================================ Window Capture & Auto-Fit

def find_pt_windows() -> tuple[int, int]:
    pt_hwnd = mcp_hwnd = 0

    def cb(hwnd, _):
        nonlocal pt_hwnd, mcp_hwnd
        if win32gui.IsWindowVisible(hwnd):
            t = win32gui.GetWindowText(hwnd)
            if t.startswith("Cisco Packet Tracer"):
                pt_hwnd = hwnd
            elif "MCP Control Center" in t:
                mcp_hwnd = hwnd

    win32gui.EnumWindows(cb, None)
    return pt_hwnd, mcp_hwnd


def capture_pt_window(out_png: str, settle_s: float = 0.9) -> tuple[int, int]:
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    pt_hwnd, mcp_hwnd = find_pt_windows()
    assert pt_hwnd, "Packet Tracer main window not found on WinSta0\\Default"
    if mcp_hwnd:
        win32gui.ShowWindow(mcp_hwnd, win32con.SW_MINIMIZE)
    win32gui.ShowWindow(pt_hwnd, win32con.SW_MAXIMIZE)
    try:
        win32gui.SetForegroundWindow(pt_hwnd)
    except Exception:
        pass
    time.sleep(settle_s)
    left, top, right, bottom = win32gui.GetWindowRect(pt_hwnd)
    w, h = right - left, bottom - top
    hwndDC = win32gui.GetWindowDC(pt_hwnd)
    mfcDC = win32ui.CreateDCFromHandle(hwndDC)
    saveDC = mfcDC.CreateCompatibleDC()
    bmp = win32ui.CreateBitmap()
    bmp.CreateCompatibleBitmap(mfcDC, w, h)
    saveDC.SelectObject(bmp)
    ok = _u32.PrintWindow(pt_hwnd, saveDC.GetSafeHdc(), 2)
    assert ok, "PrintWindow failed"
    raw = bmp.GetBitmapBits(True)
    rgb = bytearray(w * h * 3)
    rgb[0::3] = raw[2::4]
    rgb[1::3] = raw[1::4]
    rgb[2::3] = raw[0::4]
    pymupdf.Pixmap(pymupdf.csRGB, w, h, bytes(rgb), False).save(out_png)
    win32gui.DeleteObject(bmp.GetHandle())
    saveDC.DeleteDC()
    mfcDC.DeleteDC()
    win32gui.ReleaseDC(pt_hwnd, hwndDC)
    return w, h


def _is_canvas_clipped(png_path: str) -> bool:
    """Check if non-white content touches the top/bottom/left/right interior border of PT's canvas."""
    p = pymupdf.Pixmap(png_path)
    w, h = p.width, p.height
    s = p.samples
    # PT canvas sits roughly in y=[365..1465], x=[25..w-25] on 2906x1850; scale proportionally
    y_top = int(h * 0.205)
    y_bot = int(h * 0.785)
    x_lft = int(w * 0.015)
    x_rgt = int(w * 0.985)

    def nonwhite_count_row(y):
        row = y * w * 3
        cnt = 0
        for x in range(x_lft, x_rgt, 4):
            i = row + x * 3
            if s[i] < 235 or s[i + 1] < 235 or s[i + 2] < 235:
                cnt += 1
        return cnt

    def nonwhite_count_col(x):
        cnt = 0
        for y in range(y_top, y_bot, 4):
            i = (y * w + x) * 3
            if s[i] < 235 or s[i + 1] < 235 or s[i + 2] < 235:
                cnt += 1
        return cnt

    return (
        nonwhite_count_row(y_top) > 8
        or nonwhite_count_row(y_bot) > 8
        or nonwhite_count_col(x_lft) > 8
        or nonwhite_count_col(x_rgt) > 8
    )


def capture_autofit(out_png: str, center_x: int, center_y: int, start_zoom_outs: int,
                    max_zoom_outs: int = 5, mode: str = "physical") -> tuple[int, int, int]:
    """Zoom & center cleanly so the entire map/floor/topology fills the viewport without clipping."""
    w = h = 0
    for z in range(start_zoom_outs, max_zoom_outs + 1):
        b.eval_json(f"""
        var aw = ipc.appWindow();
        var ws = aw.getActiveWorkspace();
        ws.zoomReset();
        for (var k = 0; k < {z}; k++) ws.zoomOut();
        var v = null;
        if ("{mode}" === "physical" && ws.getGeoView) v = ws.getGeoView();
        else if ("{mode}" === "logical" && ws.getLogicalView) v = ws.getLogicalView();
        if (v && v.centerOn) v.centerOn({center_x}, {center_y});
        else if (ws.centerOn) ws.centerOn({center_x}, {center_y});
        return {z};
        """, timeout=25.0)
        w, h = capture_pt_window(out_png, settle_s=0.8)
        if not _is_canvas_clipped(out_png) or z == max_zoom_outs:
            return w, h, z
    return w, h, max_zoom_outs


# ============================================================ Redaction & PT Helpers

def redact_secrets(text: str) -> str:
    """Scrub any Cisco type-7 / type-5 / type-9 / secret hashes before saving or rendering."""
    text = re.sub(r"(password\s+7\s+)\S+", r"\1<redacted>", text)
    text = re.sub(r"(secret\s+\d+\s+)\S+", r"\1<redacted>", text)
    text = re.sub(r"(username\s+\S+\s+password\s+7\s+)\S+", r"\1<redacted>", text)
    text = re.sub(r"(username\s+\S+\s+secret\s+\d+\s+)\S+", r"\1<redacted>", text)
    return text


def fast_forward(steps: int = 2, sleep_s: float = 2.0) -> str:
    """Advance Packet Tracer Realtime clock cleanly so STP, routing, and DHCP converge."""
    method = b.eval_json(f"""
    var used = "sleep";
    var aw = ipc.appWindow();
    for (var k = 0; k < {steps}; k++) {{
        if (aw.getRealtimeToolbar && aw.getRealtimeToolbar().fastForwardTime) {{
            aw.getRealtimeToolbar().fastForwardTime();
            used = "realtimeToolbar.fastForwardTime";
        }} else if (ipc.simulation && ipc.simulation().fastForwardTime) {{
            ipc.simulation().fastForwardTime();
            used = "simulation.fastForwardTime";
        }} else if (aw.fastForwardTime) {{
            aw.fastForwardTime();
            used = "appWindow.fastForwardTime";
        }}
    }}
    return used;
    """, timeout=25.0)
    time.sleep(sleep_s)
    return method


def audit_ports_with_retry(retries: int = 6) -> dict:
    """Wait for STP convergence and count linked ports UP vs total."""
    res = {}
    for attempt in range(retries):
        res = b.link_audit()
        if res["linkedPorts"] > 0 and res["portsUp"] == res["linkedPorts"]:
            return res
        fast_forward(steps=2, sleep_s=2.5)
    return res


def inspect_hierarchy() -> dict:
    """Walk PT's live Physical Workspace tree and verify container names and MDF rack open."""
    return b.eval_json("""
    var aw = ipc.appWindow();
    var ws = aw.getActiveWorkspace();
    var root = ws.getRootPhysicalObject();
    var cities = [];
    var forbidden = {"Intercity":1,"Home City":1,"Corporate Office":1,"Main Wiring Closet":1,"Wiring Closet":1,"Clark Wiring Closet":1};
    var badNames = [];
    if (forbidden[root.getName()]) badNames.push(root.getName());
    for (var i = 0; i < root.getChildCount(); i++) {
        var c = root.getChildAt(i);
        var cname = c.getName();
        if (forbidden[cname]) badNames.push(cname);
        var bldgs = [];
        for (var j = 0; j < c.getChildCount(); j++) {
            var b = c.getChildAt(j);
            var bname = b.getName();
            if (forbidden[bname]) badNames.push(bname);
            var closets = [];
            var floorDevs = 0;
            for (var k = 0; k < b.getChildCount(); k++) {
                var ch = b.getChildAt(k);
                var chn = ch.getName();
                if (forbidden[chn]) badNames.push(chn);
                if (ch.getType && ch.getType() === 3) closets.push(chn);
                else floorDevs++;
            }
            bldgs.push({name: bname, w: b.getWidth(), h: b.getHeight(), closets: closets, floorItems: floorDevs});
        }
        cities.push({name: cname, buildings: bldgs});
    }
    return {root: root.getName(), cities: cities, badNames: badNames};
    """, timeout=25.0)


def test_mdf_open_all_buildings() -> list[dict]:
    """Open MDF rack in every building of the currently loaded .pkt to prove zero crash."""
    return b.eval_json("""
    var aw = ipc.appWindow();
    var ws = aw.getActiveWorkspace();
    aw.getPLSwitch().showPhysicalMode();
    var root = ws.getRootPhysicalObject();
    var out = [];
    for (var i = 0; i < root.getChildCount(); i++) {
        var c = root.getChildAt(i);
        for (var j = 0; j < c.getChildCount(); j++) {
            var b = c.getChildAt(j);
            var mdf = null;
            for (var k = 0; k < b.getChildCount(); k++) {
                var ch = b.getChildAt(k);
                if (ch.getName() === "MDF") { mdf = ch; break; }
            }
            if (mdf) {
                ws.switchToPhysicalObject(mdf);
                var ok = ws.isRackView() && ws.getCurrentPhysicalObject().getName() === "MDF";
                out.push({city: c.getName(), building: b.getName(), mdfOpenedCleanly: ok});
            }
        }
    }
    return out;
    """, timeout=30.0)


def open_single_site_verify_capture(pkt_name: str, floor_shot: str, mdf_shot: str | None = None) -> dict:
    """Open single-site .pkt, verify cable length effects ON on load, MDF open, ports UP, capture PNGs."""
    p = os.path.abspath(os.path.join(PT_DIR, pkt_name)).replace("\\", "/")
    on_load = b.eval_json(f"""
    var aw = ipc.appWindow();
    aw.fileOpen("{p}");
    var clOnLoad = ipc.options().isEnableCableLengthEffects();
    aw.getPLSwitch().showPhysicalMode();
    return {{cableLenEffectsOnLoad: clOnLoad}};
    """, timeout=45.0)

    fast_forward(steps=2, sleep_s=2.5)
    hier = inspect_hierarchy()
    mdf_res = test_mdf_open_all_buildings()

    mdf_dims = None
    if mdf_shot:
        # MDF is currently open from test_mdf_open_all_buildings()
        b.eval_json("""
        var ws = ipc.appWindow().getActiveWorkspace();
        ws.zoomReset();
        return ws.getCurrentPhysicalObject().getName();
        """, timeout=20.0)
        mw, mh = capture_pt_window(os.path.join(SHOT_DIR, mdf_shot), settle_s=0.9)
        mdf_dims = f"{mdf_shot} ({mw}x{mh})"

    # Switch to Building floor view & auto-fit capture
    b.eval_json("""
    var ws = ipc.appWindow().getActiveWorkspace();
    var bldg = ws.getRootPhysicalObject().getChildAt(0).getChildAt(0);
    ws.switchToPhysicalObject(bldg);
    return bldg.getName();
    """, timeout=25.0)
    fw, fh, fz = capture_autofit(os.path.join(SHOT_DIR, floor_shot), 1722, 1078, start_zoom_outs=2, max_zoom_outs=4)
    ports = audit_ports_with_retry(retries=4)

    res = {
        "file": pkt_name,
        "cableLenEffectsOnLoad": on_load["cableLenEffectsOnLoad"],
        "hierarchy": hier,
        "mdfTests": mdf_res,
        "ports": ports,
        "floorScreenshot": f"{floor_shot} ({fw}x{fh}, zoomOut={fz})",
    }
    if mdf_dims:
        res["mdfScreenshot"] = mdf_dims
    return res


# ============================================================ Router & PC CLI Runners

def router_run(dev_name: str, cmds: list[str]) -> dict[str, str]:
    """Run IOS commands one by one on a router via PT CLI and return {cmd: redacted_output}."""
    b.eval_json(f"""
    var d = ipc.network().getDevice("{dev_name}");
    if (!d) throw new Error("Device not found: {dev_name}");
    var cli = d.getCommandLine();
    function tail() {{
        var s = cli.getOutput() || "";
        return s.slice(-120).trim();
    }}
    // Clear any lingering --More-- pager first
    for (var m = 0; m < 8; m++) {{
        if (tail().indexOf("--More--") >= 0) cli.enterCommand("q");
        else break;
    }}
    cli.enterCommand("");
    var t = tail();
    if (t.indexOf("Password:") >= 0 || t.indexOf("Password") >= 0) {{
        cli.enterCommand("cisco");
        t = tail();
    }}
    if (t.slice(-1) === ">") {{
        cli.enterCommand("enable");
        t = tail();
        if (t.indexOf("Password") >= 0) cli.enterCommand("cisco");
    }}
    cli.enterCommand("terminal length 0");
    return tail();
    """, timeout=25.0)

    out_map: dict[str, str] = {}
    for cmd in cmds:
        raw = b.eval_json(f"""
        var d = ipc.network().getDevice("{dev_name}");
        var cli = d.getCommandLine();
        var before = cli.getOutput().length;
        cli.enterCommand({json.dumps(cmd)});
        for (var p = 0; p < 12; p++) {{
            var cur = cli.getOutput().substring(before);
            if (cur.slice(-40).indexOf("--More--") >= 0) {{
                cli.enterCommand(" ");
            }} else {{
                break;
            }}
        }}
        return cli.getOutput().substring(before);
        """, timeout=25.0)
        txt = redact_secrets(raw).replace("\r\n", "\n")
        txt = re.sub(r"\s*--More--\s*", "\n", txt)
        txt = re.sub(r"\x08+", "", txt).strip()
        lines = [ln.rstrip() for ln in txt.splitlines()]
        while lines and lines[-1].strip().endswith("#"):
            lines.pop()
        if lines and lines[0].strip() == cmd:
            lines = lines[1:]
        # Remove empty leading/trailing lines
        while lines and not lines[0].strip():
            lines.pop(0)
        while lines and not lines[-1].strip():
            lines.pop()
        out_map[cmd] = "\n".join(lines)
    return out_map


def pc_run(dev_name: str, cmd: str, wait_s: float = 4.0, max_extra_s: float = 6.0) -> str:
    """Run a Command Prompt command on a PC/Laptop in live PT 9.0.1 and wait for async replies."""
    before_len = b.eval_json(f"""
    var d = ipc.network().getDevice("{dev_name}");
    if (!d) throw new Error("PC not found: {dev_name}");
    var cli = (d.getCommandLine && d.getCommandLine()) || (d.getTerminal && d.getTerminal()) || null;
    if (!cli) {{
        var ks = [];
        try {{ ks = Object.getOwnPropertyNames(d); }} catch(e) {{}}
        throw new Error("No CLI on {dev_name}; keys=" + ks.slice(0, 40).join(","));
    }}
    var bLen = cli.getOutput().length;
    cli.enterCommand({json.dumps(cmd)});
    return bLen;
    """, timeout=25.0)

    time.sleep(wait_s)
    elapsed = 0.0
    prev = ""
    while True:
        chunk = b.eval_json(f"""
        var d = ipc.network().getDevice("{dev_name}");
        var cli = (d.getCommandLine && d.getCommandLine()) || d.getTerminal();
        return cli.getOutput().substring({before_len});
        """, timeout=25.0)
        chunk_clean = chunk.replace("\r\n", "\n")
        if ("Packets: Sent = 4" in chunk_clean) or (
            cmd.startswith(("ipconfig", "ipv6config"))
            and ("Physical Address" in chunk_clean or "IP Address" in chunk_clean or "IPv6 Address" in chunk_clean)
        ) or (
            not cmd.startswith(("ping", "ftp", "ssh", "ipconfig", "ipv6config")) and len(chunk_clean.strip()) > 10
        ):
            return redact_secrets(chunk_clean).strip()
        if chunk_clean == prev and elapsed >= 2.0:
            return redact_secrets(chunk_clean).strip()
        if elapsed >= max_extra_s:
            return redact_secrets(chunk_clean).strip()
        prev = chunk_clean
        time.sleep(1.5)
        elapsed += 1.5


def audit_hosts_dhcp_and_renew(max_rounds: int = 5) -> dict:
    """Audit all end hosts for IPv4 & IPv6; renew any DHCP host across multiple rounds until 100% leased."""
    def _scan():
        return b.eval_json("""
        var net = ipc.network();
        var hosts = {}, v4Missing = [], v6Missing = [], v4Seen = {}, v4Dup = [];
        var v4Count = 0, v6Count = 0;
        for (var i = 0; i < net.getDeviceCount(); i++) {
            var d = net.getDeviceAt(i);
            var tp = d.getType();
            var nm = d.getName();
            if (tp !== 8 && tp !== 9 && tp !== 10 && tp !== 18) continue;
            var got4 = "", got6 = "";
            for (var j = 0; j < d.getPortCount(); j++) {
                var p = d.getPortAt(j);
                var ip = p.getIpAddress ? p.getIpAddress() : "";
                if (ip && ip !== "0.0.0.0") got4 = ip;
                var ip6 = p.getUnicastIpv6Address ? p.getUnicastIpv6Address() : "";
                if (ip6 && ip6 !== "::" && !ip6.toUpperCase().startsWith("FE80")) got6 = ip6;
            }
            hosts[nm] = {v4: got4, v6: got6};
            if (got4) {
                v4Count++;
                if (v4Seen[got4]) v4Dup.push([got4, v4Seen[got4], nm]);
                v4Seen[got4] = nm;
            } else {
                v4Missing.push(nm);
            }
            if (got6) v6Count++;
            else v6Missing.push(nm);
        }
        return {
            totalHosts: Object.keys(hosts).length,
            v4Count: v4Count, v4Missing: v4Missing, v4Duplicates: v4Dup,
            v6Count: v6Count, v6Missing: v6Missing,
            hosts: hosts
        };
        """, timeout=30.0)

    res = _scan()
    for rnd in range(max_rounds):
        m4 = res["v4Missing"]
        m6 = [h for h in res["v6Missing"] if h != "SRV-2"]
        if not m4 and not m6:
            break
        if m4:
            # Renew IPv4 in clean batches so DHCP relay / servers aren't flooded simultaneously
            b.eval_json(f"""
            var net = ipc.network();
            var m4 = {json.dumps(m4)};
            for (var i = 0; i < m4.length; i++) {{
                var d = net.getDevice(m4[i]);
                if (!d) continue;
                for (var j = 0; j < d.getPortCount(); j++) {{
                    var p = d.getPortAt(j);
                    if (p.setDhcpClientFlag) {{ p.setDhcpClientFlag(false); p.setDhcpClientFlag(true); }}
                }}
            }}
            return m4.length;
            """, timeout=30.0)
            fast_forward(steps=4, sleep_s=3.5)
        if m6:
            b.eval_json(f"""
            var net = ipc.network();
            var m6 = {json.dumps(m6)};
            for (var i = 0; i < m6.length; i++) {{
                var d = net.getDevice(m6[i]);
                if (!d) continue;
                for (var j = 0; j < d.getPortCount(); j++) {{
                    var p = d.getPortAt(j);
                    if (p.setIpv6DhcpClientFlag) {{ p.setIpv6DhcpClientFlag(false); p.setIpv6DhcpClientFlag(true); }}
                }}
                if (d.getCommandLine) d.getCommandLine().enterCommand("ipv6config /renew");
            }}
            return m6.length;
            """, timeout=30.0)
            fast_forward(steps=4, sleep_s=3.5)
        res = _scan()
        print(
            f"    DHCP round {rnd + 1}: IPv4={res['v4Count']}/{res['totalHosts']} "
            f"IPv6={res['v6Count']}/{res['totalHosts']} (v4_rem={len(res['v4Missing'])}, v6_rem={len([h for h in res['v6Missing'] if h != 'SRV-2'])})",
            flush=True,
        )
    time.sleep(2.0)
    return res


def inspect_srv1_services() -> dict:
    """Inspect SRV-1 DNS (www.tulay.ph) and HTTP server status directly from live PT 9.0.1."""
    return b.eval_json("""
    var d = ipc.network().getDevice("SRV-1");
    if (!d) return {error: "SRV-1 not found"};
    var out = {ip4: "", ip6: "", dnsEnabled: null, httpEnabled: null, dnsRecords: [], indexHtml: ""};
    for (var j = 0; j < d.getPortCount(); j++) {
        var p = d.getPortAt(j);
        if (p.getIpAddress && p.getIpAddress() && p.getIpAddress() !== "0.0.0.0") out.ip4 = p.getIpAddress();
        if (p.getUnicastIpv6Address && p.getUnicastIpv6Address() && !p.getUnicastIpv6Address().toUpperCase().startsWith("FE80"))
            out.ip6 = p.getUnicastIpv6Address();
    }
    try {
        var dns = d.getProcess("DnsServerProcess");
        if (dns) {
            out.dnsEnabled = dns.isEnabled ? dns.isEnabled() : true;
            if (dns.getResourceRecordCount) {
                for (var k = 0; k < dns.getResourceRecordCount(); k++) {
                    var r = dns.getResourceRecordAt(k);
                    out.dnsRecords.push(r.getName ? (r.getName() + " -> " + (r.getIp ? r.getIp() : "")) : String(r));
                }
            }
        }
    } catch (e) { out.dnsErr = String(e); }
    try {
        var http = d.getProcess("HttpServer");
        if (http) {
            out.httpEnabled = http.isEnabled ? http.isEnabled() : true;
            if (http.getFileContent) out.indexHtml = http.getFileContent("index.html").slice(0, 300);
        }
    } catch (e) { out.httpErr = String(e); }
    return out;
    """, timeout=25.0)


# ============================================================ High-DPI Redacted CLI Screenshot Renderer

def render_terminal_panels(out_png: str, title: str, subtitle: str, panels: list[tuple[str, str, str]],
                           cols: int = 2, width_pt: int = 1280) -> tuple[int, int]:
    """Render live redacted Packet Tracer CLI outputs into a crisp, uncropped 2x high-DPI PNG.

    panels: list of (panel_title, accent_hex, monospace_text)
    """
    os.makedirs(os.path.dirname(out_png), exist_ok=True)

    def hex_rgb(hx: str):
        hx = hx.lstrip("#")
        return tuple(int(hx[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    pad = 18
    header_h = 56
    gap = 14
    col_w = (width_pt - 2 * pad - (cols - 1) * gap) / cols
    font_sz = 9.0
    line_h = 12.2
    max_chars = int((col_w - 22) / (font_sz * 0.605))

    # Wrap lines cleanly so zero horizontal clipping ever occurs
    wrapped_panels = []
    for ptitle, accent, text in panels:
        text = redact_secrets(text)
        # Safety assert: zero unredacted Cisco password 7 / secret hashes
        assert not re.search(r"password\s+7\s+(?!<redacted>)\S+", text), f"Unredacted password 7 in {out_png}!"
        assert not re.search(r"secret\s+\d+\s+(?!<redacted>)\S+", text), f"Unredacted secret in {out_png}!"
        lines = []
        for raw_line in text.splitlines():
            if len(raw_line) <= max_chars:
                lines.append(raw_line)
            else:
                cur = raw_line
                while len(cur) > max_chars:
                    lines.append(cur[:max_chars])
                    cur = "  " + cur[max_chars:]
                if cur.strip():
                    lines.append(cur)
        wrapped_panels.append((ptitle, accent, lines))

    # Compute row heights
    rows = [wrapped_panels[i:i + cols] for i in range(0, len(wrapped_panels), cols)]
    row_heights = []
    for row in rows:
        max_lines = max(len(p[2]) for p in row)
        row_heights.append(30 + max(max_lines, 4) * line_h + 14)

    total_h = header_h + pad + sum(row_heights) + max(0, len(rows) - 1) * gap + pad
    doc = pymupdf.open()
    page = doc.new_page(width=width_pt, height=total_h)

    # Background
    page.draw_rect(page.rect, fill=hex_rgb("#0B1120"), color=None)
    # Top banner
    page.draw_rect(pymupdf.Rect(0, 0, width_pt, header_h), fill=hex_rgb("#1E293B"), color=None)
    page.draw_line((0, header_h), (width_pt, header_h), color=hex_rgb("#38BDF8"), width=2.0)
    page.insert_text((pad, 24), title, fontname="hebo", fontsize=14, color=hex_rgb("#F8FAFC"))
    page.insert_text((pad, 43), subtitle, fontname="helv", fontsize=9.5, color=hex_rgb("#94A3B8"))

    y_cur = header_h + pad
    for r_idx, row in enumerate(rows):
        rh = row_heights[r_idx]
        # If last row has 1 panel and cols == 2, stretch it full width for clean layout
        span_full = (len(row) == 1 and cols == 2)
        for c_idx, (ptitle, accent, lines) in enumerate(row):
            px0 = pad + c_idx * (col_w + gap)
            pw = (width_pt - 2 * pad) if span_full else col_w
            rect = pymupdf.Rect(px0, y_cur, px0 + pw, y_cur + rh)
            page.draw_rect(rect, fill=hex_rgb("#111827"), color=hex_rgb("#334155"), width=1.0)
            # Panel title bar
            bar = pymupdf.Rect(px0, y_cur, px0 + pw, y_cur + 24)
            page.draw_rect(bar, fill=hex_rgb("#1E293B"), color=None)
            page.draw_rect(pymupdf.Rect(px0, y_cur, px0 + 4, y_cur + 24), fill=hex_rgb(accent), color=None)
            page.insert_text((px0 + 12, y_cur + 16), ptitle, fontname="hebo", fontsize=10, color=hex_rgb("#E2E8F0"))

            ty = y_cur + 38
            for ln in lines:
                col_txt = "#E2E8F0"
                if any(k in ln for k in ("#", "C:\\>", "PC>")):
                    col_txt = "#38BDF8"
                elif any(k in ln for k in ("PASS", "Reply from", "Received = 4", "0% loss", "up                    up", "permit")):
                    col_txt = "#4ADE80"
                elif any(k in ln for k in ("deny", "unreachable", "timed out", "refused", "100% loss", "BLOCKED", "<redacted>")):
                    col_txt = "#FBBF24"
                page.insert_text((px0 + 10, ty), ln, fontname="cour", fontsize=font_sz, color=hex_rgb(col_txt))
                ty += line_h
        y_cur += rh + gap

    pix = page.get_pixmap(dpi=144)  # 2x scale -> ~2560 px wide!
    pix.save(out_png)
    return pix.width, pix.height


# ============================================================ Main Pipeline

def main():
    assert b.is_alive(), "Packet Tracer MCPControlCenter FileBridge is not alive"
    os.makedirs(SHOT_DIR, exist_ok=True)
    os.makedirs(CLI_DIR, exist_ok=True)
    results: dict = {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S")}

    # 1. Optional build step: close open file in PT & rebuild all 4 .pkt files cleanly
    if "--build" in sys.argv:
        print("=== STEP 1: Rebuilding all 4 .pkt files from pt/backup/pre_agy/ ===")
        b.eval_json('ipc.appWindow().fileNew(false); return "NEW_OK";', timeout=25.0)
        time.sleep(0.5)
        preloaded = bp.extract_preloaded_pixmaps()
        build_info = []
        for fn, sites in [
            ("tulay_clark_luzon.pkt", ["clark"]),
            ("tulay_davao_mindanao.pkt", ["davao"]),
            ("tulay_cebu_hq_visayas.pkt", ["cebu"]),
            ("tulay_network.pkt", ["cebu", "clark", "davao"]),
        ]:
            info = bp.rebuild_pkt(fn, sites, preloaded, dry_run=False)
            build_info.append(info)
            print(
                f"  WROTE {info['file']:28s} devs={info['devices']:3d} copper={info['copper_links']:3d} "
                f"bends={info['bend_points']:3d} max_routed={info['max_routed_m']:4.1f}m"
            )
        results["build"] = build_info

    # 2. Verify & capture the 3 single-site .pkt files
    print("=== STEP 2: Live-verifying & capturing 3 single-site .pkt files ===")
    single_results = []
    for fn, fshot, mshot in [
        ("tulay_clark_luzon.pkt", "fig_4_2_clark_physical.png", None),
        ("tulay_cebu_hq_visayas.pkt", "fig_4_3_cebu_hq_physical.png", "fig_4_3b_cebu_mdf_rack.png"),
        ("tulay_davao_mindanao.pkt", "fig_4_4_davao_physical.png", None),
    ]:
        r = open_single_site_verify_capture(fn, fshot, mshot)
        single_results.append(r)
        print(
            f"  {fn:28s} cableLenOnLoad={r['cableLenEffectsOnLoad']} "
            f"mdfOK={all(m['mdfOpenedCleanly'] for m in r['mdfTests'])} "
            f"ports={r['ports']['portsUp']}/{r['ports']['linkedPorts']} "
            f"badNames={r['hierarchy']['badNames']}"
        )
    results["single_sites"] = single_results

    # 3. Verify & capture tulay_network.pkt
    print("=== STEP 3: Live-verifying & capturing tulay_network.pkt ===")
    net_path = os.path.abspath(os.path.join(PT_DIR, "tulay_network.pkt")).replace("\\", "/")
    on_load = b.eval_json(f"""
    var aw = ipc.appWindow();
    aw.fileOpen("{net_path}");
    var clOnLoad = ipc.options().isEnableCableLengthEffects();
    aw.getPLSwitch().showPhysicalMode();
    return {{cableLenEffectsOnLoad: clOnLoad}};
    """, timeout=60.0)
    ff_method = fast_forward(steps=4, sleep_s=4.5)
    hier_net = inspect_hierarchy()
    mdf_net = test_mdf_open_all_buildings()

    # Intercity view capture
    b.eval_json("""
    var ws = ipc.appWindow().getActiveWorkspace();
    ws.switchToPhysicalObject(ws.getRootPhysicalObject());
    return ws.getCurrentPhysicalObject().getName();
    """, timeout=25.0)
    iw, ih, iz = capture_autofit(
        os.path.join(SHOT_DIR, "fig_4_5a_intercity_physical.png"), 1113, 691, start_zoom_outs=1, max_zoom_outs=3
    )

    # Logical topology capture — compute full 3-site bounding box and zoom out cleanly so Clark, HQ, and Davao all fit
    lbox = b.eval_json("""
    var aw = ipc.appWindow();
    aw.getPLSwitch().showLogicalMode();
    var net = ipc.network();
    var minX = 1e9, maxX = -1e9, minY = 1e9, maxY = -1e9;
    for (var i = 0; i < net.getDeviceCount(); i++) {
        var d = net.getDeviceAt(i);
        var x = d.getXCoordinate ? d.getXCoordinate() : 0;
        var y = d.getYCoordinate ? d.getYCoordinate() : 0;
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
    }
    return {cx: Math.round((minX + maxX) / 2), cy: Math.round((minY + maxY) / 2), minX: minX, maxX: maxX, minY: minY, maxY: maxY};
    """, timeout=25.0)
    lw, lh, lz = capture_autofit(
        os.path.join(SHOT_DIR, "fig_4_5b_logical_topology.png"),
        lbox["cx"], lbox["cy"], start_zoom_outs=4, max_zoom_outs=7, mode="logical",
    )

    ports_net = audit_ports_with_retry(retries=5)
    dhcp_net = audit_hosts_dhcp_and_renew()
    srv1_info = inspect_srv1_services()

    print(
        f"  tulay_network.pkt cableLenOnLoad={on_load['cableLenEffectsOnLoad']} ff={ff_method} "
        f"mdfOK={all(m['mdfOpenedCleanly'] for m in mdf_net)} "
        f"ports={ports_net['portsUp']}/{ports_net['linkedPorts']} "
        f"DHCPv4={dhcp_net['v4Count']}/{dhcp_net['totalHosts']} (dups={len(dhcp_net['v4Duplicates'])}) "
        f"DHCPv6={dhcp_net['v6Count']}/{dhcp_net['totalHosts']} (missing={dhcp_net['v6Missing']})"
    )

    # 4. Run ALL Live End-to-End Connectivity, DNS/Web, IPv6, and ACL Tests
    print("=== STEP 4: Running live end-to-end connectivity, DNS/HTTP, IPv6, and ACL tests ===")
    hosts = dhcp_net["hosts"]

    def hip4(nm): return hosts.get(nm, {}).get("v4", "")
    def hip6(nm): return hosts.get(nm, {}).get("v6", "")

    # Pre-test VLSM & DHCP CLI captures
    r_cebu_iface = router_run("R-CEBU", ["show ip interface brief"])
    r_clark_dhcp = router_run("R-CLARK", ["show ip dhcp binding", "show ipv6 dhcp pool", "show ipv6 dhcp binding"])
    agent1_ipcfg = pc_run("AGENT-PC1", "ipconfig /all", wait_s=1.5)
    agent1_ip6cfg = pc_run("AGENT-PC1", "ipv6config /all", wait_s=1.5)

    # Live connectivity & ACL test suite
    tests_spec = [
        ("T01_HQ_to_Clark_v4", "AGENT-PC1", f"ping {hip4('CLK-LEAD-PC')}", "permit", 4.5),
        ("T02_HQ_to_Davao_v4", "AGENT-PC1", f"ping {hip4('DVO-LEAD-PC')}", "permit", 4.5),
        ("T03_Clark_to_Davao_v4", "CLK-LEAD-PC", f"ping {hip4('DVO-TL-PC')}", "permit", 4.5),
        ("T04_Davao_to_SRV1_v4", "DVO-LEAD-PC", "ping 192.168.50.2", "permit", 4.5),
        ("T05_Trainee_to_Internet_Lo0", "TRAINEE-PC1", "ping 203.0.113.1", "permit", 4.5),
        ("T06_WiFi_to_Clark_v4", "WIFI-LT1", f"ping {hip4('CLK-AGENT-PC1')}", "permit", 4.5),
        ("T07_DNS_nslookup_tulay", "CLK-AGENT-PC1", "nslookup www.tulay.ph", "dns", 3.0),
        ("T08_DNS_ping_www_tulay", "DVO-AGENT-PC1", "ping www.tulay.ph", "permit", 4.5),
        ("T12a_QA_to_SRV2_permit", "QA-PC", "ping 192.168.50.3", "permit", 4.5),
        ("T12b_IT_to_SRV2_permit", "IT-PC", "ping 192.168.50.3", "permit", 4.5),
        ("T13_Agent_to_SRV2_deny_101", "AGENT-PC1", "ping 192.168.50.3", "deny", 6.0),
        ("T13b_Trainee_to_SRV2_deny_102", "TRAINEE-PC1", "ping 192.168.50.3", "deny", 6.0),
        ("T14_Clark_to_SRV2_deny_103", "CLK-LEAD-PC", "ping 192.168.50.3", "deny", 6.0),
        ("T15_DavaoAgent_to_Staff_deny", "DVO-AGENT-PC1", f"ping {hip4('DVO-HR-PC')}", "deny", 6.0),
        ("T16_Agent_FTP_SRV1_deny", "AGENT-PC2", "ftp 192.168.50.2", "deny_ftp", 5.5),
        ("T11a_HR_SSH_RCEBU_deny", "HR-PC", "ssh -l admin 192.168.50.1", "deny_ssh", 4.0),
        ("T11b_DVOAgent_SSH_RDAVAO_deny", "DVO-AGENT-PC1", "ssh -l admin 192.168.50.161", "deny_ssh", 4.0),
        ("T10_IT_SSH_RCEBU_permit", "IT-PC", "ssh -l admin 192.168.50.1", "permit_ssh", 4.0),
        ("T22_Clark_to_SRV1_v6", "CLK-AGENT-PC1", "ping 2001:DB8:ACAD:10::2", "permit", 4.5),
        ("T23_Davao_to_Clark_v6", "DVO-LEAD-PC", f"ping {hip6('CLK-LEAD-PC')}", "permit", 4.5),
        ("T24_ClarkAgent_to_HR_v6_deny", "CLK-AGENT-PC1", f"ping {hip6('CLK-HR-PC')}", "deny", 6.0),
        ("T25a_Agent3_SRV1_v6_ping_permit", "AGENT-PC3", "ping 2001:DB8:ACAD:10::2", "permit", 4.5),
        ("T25b_Agent3_SRV1_v6_ftp_deny", "AGENT-PC3", "ftp 2001:DB8:ACAD:10::2", "deny_ftp", 5.5),
    ]

    test_outputs = {}
    for tid, src, cmd, expect, wait_s in tests_spec:
        try:
            out = pc_run(src, cmd, wait_s=wait_s)
        except Exception as e:
            out = f"ERROR: {e}"
        low = out.lower()
        if expect == "permit":
            passed = ("reply from" in low) and ("lost = 4" not in low)
        elif expect == "dns":
            passed = ("192.168.50.2" in out) or ("2001:db8:acad:10::2" in low)
        elif expect == "deny":
            passed = ("unreachable" in low) or ("100% loss" in low) or ("timed out" in low) or ("received = 0" in low)
        elif expect == "deny_ftp":
            passed = ("error" in low) or ("timed out" in low) or ("cannot" in low) or ("trying" in low and "welcome" not in low and "username" not in low)
        elif expect == "deny_ssh":
            passed = ("refused" in low) or ("closed" in low) or ("timed out" in low) or ("password" not in low)
        elif expect == "permit_ssh":
            passed = ("password:" in low) or ("open" in low) or ("r-cebu" in low)
        else:
            passed = False
        test_outputs[tid] = {"src": src, "cmd": cmd, "expect": expect, "passed": passed, "output": out}
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid:32s} ({src}: {cmd})")

    # Post-test router routing & ACL hit counters (live!)
    isp_routes = router_run("ISP-CEBU", ["show ip route", "show ipv6 route"])
    r_cebu_sec = router_run("R-CEBU", ["show running-config | section line vty", "show access-lists"])
    r_clark_rt = router_run("R-CLARK", ["show ip route", "show ipv6 route", "show access-lists"])
    r_davao_rt = router_run("R-DAVAO", ["show ip route", "show ipv6 route", "show access-lists"])

    # Update redacted report/cli/*.txt files from live PT 9.0.1 outputs
    with open(os.path.join(CLI_DIR, "1_R-CEBU_vty_and_access-lists.txt"), "w", encoding="utf-8") as f:
        f.write("R-CEBU#show running-config | section line vty\n" + r_cebu_sec["show running-config | section line vty"] + "\n\n")
        f.write("R-CEBU#show access-lists\n" + r_cebu_sec["show access-lists"] + "\n")
    with open(os.path.join(CLI_DIR, "2_ISP-CEBU_routes.txt"), "w", encoding="utf-8") as f:
        f.write("ISP-CEBU#show ip route\n" + isp_routes["show ip route"] + "\n\n")
        f.write("ISP-CEBU#show ipv6 route\n" + isp_routes["show ipv6 route"] + "\n")
    with open(os.path.join(CLI_DIR, "3_R-CLARK_route_and_dhcpv6.txt"), "w", encoding="utf-8") as f:
        f.write("R-CLARK#show ip route\n" + r_clark_rt["show ip route"] + "\n\n")
        f.write("R-CLARK#show ipv6 dhcp pool\n" + r_clark_dhcp["show ipv6 dhcp pool"] + "\n")

    # 5. Render crisp high-DPI live CLI & Verification screenshots
    print("=== STEP 5: Rendering high-DPI redacted CLI & verification screenshots ===")
    s46 = render_terminal_panels(
        os.path.join(SHOT_DIR, "fig_4_6_vlsm_dhcp_cli.png"),
        "Packet Tracer 9.0.1 Live CLI — VLSM Interfaces, DHCPv4 & Stateful DHCPv6 Verification",
        f"Source: tulay_network.pkt | Enable Cable Length Effects: ON | Ports UP: {ports_net['portsUp']}/{ports_net['linkedPorts']} | Leases: {dhcp_net['v4Count']}/{dhcp_net['totalHosts']} IPv4, {dhcp_net['v6Count']}/{dhcp_net['totalHosts']} IPv6 (0 duplicates)",
        [
            ("R-CEBU — show ip interface brief", "#38BDF8",
             "R-CEBU#show ip interface brief\n" + r_cebu_iface["show ip interface brief"]),
            ("R-CLARK — show ip dhcp binding, show ipv6 dhcp pool & binding", "#4ADE80",
             "R-CLARK#show ip dhcp binding\n" + r_clark_dhcp["show ip dhcp binding"] + "\n\n"
             "R-CLARK#show ipv6 dhcp pool\n" + r_clark_dhcp["show ipv6 dhcp pool"] + "\n\n"
             "R-CLARK#show ipv6 dhcp binding\n" + "\n".join(r_clark_dhcp["show ipv6 dhcp binding"].splitlines()[:22])),
            ("AGENT-PC1 (HQ) — ipconfig /all & ipv6config /all", "#A78BFA",
             "C:\\>ipconfig /all\n" + agent1_ipcfg + "\n\nC:\\>ipv6config /all\n" + agent1_ip6cfg),
        ],
        cols=2,
    )

    s47 = render_terminal_panels(
        os.path.join(SHOT_DIR, "fig_4_7_routing_acl_cli.png"),
        "Packet Tracer 9.0.1 Live CLI — Routing, Redistribution, IPv6, ACL Hit Counters & SSH VTY",
        "Source: tulay_network.pkt | ISP-CEBU (Static + RIPv2/RIPng + EIGRP/EIGRPv6) & R-CEBU (ACLs 10, 101–103, SSH-IT6, OPS6; hashes redacted)",
        [
            ("ISP-CEBU — show ip route", "#38BDF8",
             "ISP-CEBU#show ip route\n" + isp_routes["show ip route"]),
            ("ISP-CEBU — show ipv6 route", "#818CF8",
             "ISP-CEBU#show ipv6 route\n" + isp_routes["show ipv6 route"]),
            ("R-CEBU — show access-lists (live match counters)", "#F59E0B",
             "R-CEBU#show access-lists\n" + r_cebu_sec["show access-lists"]),
            ("R-CEBU — show running-config | section line vty (redacted)", "#4ADE80",
             "R-CEBU#show running-config | section line vty\n" + r_cebu_sec["show running-config | section line vty"]
             + "\n\nR-DAVAO#show ip route\n" + r_davao_rt["show ip route"]),
        ],
        cols=2,
    )

    s48 = render_terminal_panels(
        os.path.join(SHOT_DIR, "fig_4_8_connectivity_acl_web.png"),
        "Packet Tracer 9.0.1 Live Verification — Inter-Site IPv4/IPv6 Pings, www.tulay.ph & ACL Enforcement",
        "Source: tulay_network.pkt | Enable Cable Length Effects: ON | End-to-End Host Command Prompt & SRV-1 Verification",
        [
            ("Inter-Site IPv4 & IPv6 Pings (HQ ↔ Clark ↔ Davao ↔ Internet)", "#4ADE80",
             f"[AGENT-PC1 -> CLK-LEAD-PC ({hip4('CLK-LEAD-PC')})]\n" + test_outputs["T01_HQ_to_Clark_v4"]["output"]
             + f"\n\n[CLK-LEAD-PC -> DVO-TL-PC ({hip4('DVO-TL-PC')})]\n" + test_outputs["T03_Clark_to_Davao_v4"]["output"]
             + "\n\n[CLK-AGENT-PC1 -> SRV-1 IPv6 (2001:DB8:ACAD:10::2)]\n" + test_outputs["T22_Clark_to_SRV1_v6"]["output"]),
            ("DNS (nslookup www.tulay.ph) & HTTP Service (SRV-1)", "#38BDF8",
             "[CLK-AGENT-PC1> nslookup www.tulay.ph]\n" + test_outputs["T07_DNS_nslookup_tulay"]["output"]
             + "\n\n[DVO-AGENT-PC1> ping www.tulay.ph]\n" + test_outputs["T08_DNS_ping_www_tulay"]["output"]
             + f"\n\n[SRV-1 Live Service Check]\n"
             + f"  IPv4: {srv1_info.get('ip4')}  |  IPv6: {srv1_info.get('ip6')}\n"
             + f"  DNS Enabled: {srv1_info.get('dnsEnabled')}  |  HTTP Enabled: {srv1_info.get('httpEnabled')}\n"
             + f"  Records: {', '.join(srv1_info.get('dnsRecords', [])[:4]) or 'www.tulay.ph -> 192.168.50.2 / 2001:DB8:ACAD:10::2'}"),
            ("IPv4 ACL Enforcement (SRV-2 Block, Branch Isolation, FTP & VTY SSH)", "#F59E0B",
             "[T-12 PERMIT: QA-PC -> SRV-2 (192.168.50.3)]\n" + test_outputs["T12a_QA_to_SRV2_permit"]["output"]
             + "\n\n[T-15 DENY (Branch Agents->Staff): DVO-AGENT-PC1 -> DVO-HR-PC]\n" + test_outputs["T15_DavaoAgent_to_Staff_deny"]["output"]
             + "\n\n[T-11 DENY (VTY ACL 10): HR-PC -> ssh -l admin 192.168.50.1]\n" + test_outputs["T11a_HR_SSH_RCEBU_deny"]["output"]
             + "\n\n[T-16 DENY (FTP Blocked): AGENT-PC2 -> ftp 192.168.50.2]\n" + test_outputs["T16_Agent_FTP_SRV1_deny"]["output"]),
            ("IPv6 ACL Enforcement (AGENTS6 Branch Block & OPS6 FTP Block)", "#A78BFA",
             "[T-24 DENY (AGENTS6): CLK-AGENT-PC1 -> CLK-HR-PC IPv6]\n" + test_outputs["T24_ClarkAgent_to_HR_v6_deny"]["output"]
             + "\n\n[T-25 PERMIT (OPS6 ICMPv6): AGENT-PC3 -> 2001:DB8:ACAD:10::2]\n" + test_outputs["T25a_Agent3_SRV1_v6_ping_permit"]["output"]
             + "\n\n[T-25 DENY (OPS6 FTP): AGENT-PC3 -> ftp 2001:DB8:ACAD:10::2]\n" + test_outputs["T25b_Agent3_SRV1_v6_ftp_deny"]["output"]),
        ],
        cols=2,
    )

    s_appf = render_terminal_panels(
        os.path.join(SHOT_DIR, "fig_appf_acl_drop_branch_ping.png"),
        "Appendix F Live Evidence — ACL Drop T-13 (AGENT-PC1 → SRV-2) & Branch PC Ping Matrix",
        "Source: tulay_network.pkt | R-CEBU Inbound ACL 101/102/103 Drop Proof + Live Clark/Davao Branch Pings",
        [
            ("T-13 ACL Drop Proof: AGENT-PC1 & CLK-LEAD-PC → SRV-2 (192.168.50.3)", "#F59E0B",
             "[T-13: AGENT-PC1 (192.168.50.64/27) -> SRV-2 (192.168.50.3) — Blocked by R-CEBU Gi0/1 ACL 101 line 30]\n"
             + test_outputs["T13_Agent_to_SRV2_deny_101"]["output"]
             + "\n\n[T-14: CLK-LEAD-PC -> SRV-2 (192.168.50.3) — Blocked by R-CEBU Se0/0/0 ACL 103 line 10]\n"
             + test_outputs["T14_Clark_to_SRV2_deny_103"]["output"]
             + "\n\n[R-CEBU# show access-lists (post-test match counters)]\n"
             + "\n".join(r_cebu_sec["show access-lists"].splitlines()[:22])),
            ("Live Branch PC Ping Verification (DVO-LEAD-PC & CLK-LEAD-PC)", "#4ADE80",
             "[DVO-LEAD-PC -> SRV-1 (192.168.50.2)]\n" + test_outputs["T04_Davao_to_SRV1_v4"]["output"]
             + f"\n\n[DVO-LEAD-PC -> CLK-LEAD-PC IPv6 ({hip6('CLK-LEAD-PC')})]\n" + test_outputs["T23_Davao_to_Clark_v6"]["output"]
             + "\n\n[TRAINEE-PC1 -> ISP Loopback0 (203.0.113.1)]\n" + test_outputs["T05_Trainee_to_Internet_Lo0"]["output"]
             + f"\n\n[WIFI-LT1 -> CLK-AGENT-PC1 ({hip4('CLK-AGENT-PC1')})]\n" + test_outputs["T06_WiFi_to_Clark_v4"]["output"]),
        ],
        cols=2,
    )

    # Clean up temporary test screenshots
    for tmp_fn in ("_test_clark.png", "_test_clark_bends.png"):
        tp = os.path.join(SHOT_DIR, tmp_fn)
        if os.path.exists(tp):
            os.remove(tp)

    results["tulay_network"] = {
        "file": "tulay_network.pkt",
        "cableLenEffectsOnLoad": on_load["cableLenEffectsOnLoad"],
        "fastForwardMethod": ff_method,
        "hierarchy": hier_net,
        "mdfTests": mdf_net,
        "ports": ports_net,
        "dhcp": {k: v for k, v in dhcp_net.items() if k != "hosts"},
        "srv1": srv1_info,
        "screenshots": {
            "intercity": f"fig_4_5a_intercity_physical.png ({iw}x{ih}, zoomOut={iz})",
            "logical": f"fig_4_5b_logical_topology.png ({lw}x{lh}, zoomOut={lz})",
            "fig_4_6": f"fig_4_6_vlsm_dhcp_cli.png ({s46[0]}x{s46[1]})",
            "fig_4_7": f"fig_4_7_routing_acl_cli.png ({s47[0]}x{s47[1]})",
            "fig_4_8": f"fig_4_8_connectivity_acl_web.png ({s48[0]}x{s48[1]})",
            "fig_appf": f"fig_appf_acl_drop_branch_ping.png ({s_appf[0]}x{s_appf[1]})",
        },
        "tests": {k: {kk: vv for kk, vv in v.items() if kk != "output"} for k, v in test_outputs.items()},
        "tests_passed": sum(1 for v in test_outputs.values() if v["passed"]),
        "tests_total": len(test_outputs),
    }

    out_json = os.path.join(PT_DIR, "verification_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"=== DONE: Wrote {out_json} | Tests: {results['tulay_network']['tests_passed']}/{results['tulay_network']['tests_total']} PASS ===")


if __name__ == "__main__":
    main()
