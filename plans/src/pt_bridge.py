"""Direct Python client for Packet Tracer 9.0.1's MCPControlCenter.pts FileBridge."""
import json
import os
import time
from pathlib import Path

BRIDGE_DIR = Path(os.environ["LOCALAPPDATA"]) / "packet-tracer-mcp" / "bridge"


def is_alive(max_age: float = 10.0) -> bool:
    alive = BRIDGE_DIR / "alive.txt"
    try:
        return (time.time() - alive.stat().st_mtime) < max_age
    except OSError:
        return False


def eval_js(js_code: str, timeout: float = 25.0) -> str:
    """Execute JavaScript inside Packet Tracer's Script Engine via FileBridge.

    Note: PT 9.0.1's MCPControlCenter.pts FileBridge only writes the response file
    payload when an exception message is thrown (normal return writes 0 bytes).
    Use eval_json() to reliably return structured JSON values.
    """
    BRIDGE_DIR.mkdir(parents=True, exist_ok=True)
    name = f"agy_{os.getpid()}_{int(time.time() * 1000)}"
    req = BRIDGE_DIR / f"req_{name}.js"
    res = BRIDGE_DIR / f"res_{name}.txt"
    tmp = BRIDGE_DIR / f"req_{name}.js.tmp"
    tmp.write_bytes(js_code.encode("utf-8"))
    os.replace(tmp, req)
    deadline = time.time() + timeout
    while time.time() < deadline:
        if res.exists():
            time.sleep(0.08)
            txt = res.read_text(encoding="utf-8", errors="replace")
            try:
                res.unlink()
            except OSError:
                pass
            return txt
        time.sleep(0.05)
    raise TimeoutError(f"PT FileBridge timed out after {timeout}s for {name}")


def eval_json(js_expr_body: str, timeout: float = 25.0):
    """Wrap body in IIFE and return structured JSON via PT_ERROR marker transport."""
    marker = "__PTJSON__"
    js = (
        f"var __r = (function(){{ {js_expr_body} }})(); "
        f"throw new Error('{marker}' + JSON.stringify(__r));"
    )
    raw = eval_js(js, timeout=timeout)
    if marker in raw:
        return json.loads(raw.split(marker, 1)[1])
    raise RuntimeError(raw or "Empty response from PT FileBridge")


def introspect():
    return eval_json("""
    function props(o) {
        if (!o) return [];
        var s = {};
        try { Object.getOwnPropertyNames(o).forEach(function(k){ s[k]=1; }); } catch(e){}
        try { for (var k in o) s[k]=1; } catch(e){}
        return Object.keys(s).sort();
    }
    var aw = ipc.appWindow();
    var ws = aw.getActiveWorkspace();
    var net = ipc.network();
    var phys = ws && ws.getPhysicalWorkspace ? ws.getPhysicalWorkspace() : null;
    var geo = ws && ws.getGeoView ? ws.getGeoView() : (aw.getGeoView ? aw.getGeoView() : null);
    return {
        ipc_keys: props(ipc),
        aw_keys: props(aw),
        ws_keys: props(ws),
        net_keys: props(net),
        file: aw.getFileName ? aw.getFileName() : null,
        devCount: net ? net.getDeviceCount() : -1
    };
    """)


def open_file(pkt_path: str) -> str:
    p = os.path.abspath(pkt_path).replace("\\", "/")
    return eval_json(f'ipc.appWindow().fileOpen("{p}"); return "OK";', timeout=45.0)


def save_file(pkt_path: str | None = None) -> str:
    if pkt_path:
        p = os.path.abspath(pkt_path).replace("\\", "/")
        return eval_json(f'ipc.appWindow().fileSaveAs("{p}"); return "OK";', timeout=45.0)
    return eval_json('ipc.appWindow().fileSave(); return "OK";', timeout=45.0)


def link_audit() -> dict:
    """Count total linked ports and UP ports across all devices in the open .pkt file."""
    return eval_json("""
    var net = ipc.network();
    var n = net.getDeviceCount();
    var totalLinks = net.getLinkCount ? net.getLinkCount() : -1;
    var portsTotal = 0, portsUp = 0, downList = [];
    for (var i = 0; i < n; i++) {
        var d = net.getDeviceAt(i);
        var dn = d.getName();
        var pc = d.getPortCount();
        for (var j = 0; j < pc; j++) {
            var p = d.getPortAt(j);
            var lk = p.getLink ? p.getLink() : null;
            if (lk) {
                portsTotal++;
                var up = (p.isPortUp && p.isPortUp()) || (p.getLightStatus && p.getLightStatus() === 2);
                if (up) portsUp++;
                else downList.push(dn + ":" + p.getName());
            }
        }
    }
    return {devices: n, links: totalLinks, linkedPorts: portsTotal, portsUp: portsUp, downSample: downList.slice(0, 30)};
    """, timeout=30.0)


if __name__ == "__main__":
    print("PT alive:", is_alive())
    info = introspect()
    print(json.dumps(info, indent=2))
