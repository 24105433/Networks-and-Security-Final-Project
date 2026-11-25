"""Render each page of plans/tulay-hq-floor-plan.drawio to PNG (plans/sheets/<code>.png).

Uses the official draw.io viewer (viewer.diagrams.net) inside headless Microsoft Edge, so no
draw.io desktop install is needed. Run: py -I plans/src/render_sheets.py
"""
import html
import json
import os
import re
import struct
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
PLANS = os.path.dirname(HERE)
SRC = os.path.join(PLANS, "tulay-hq-floor-plan.drawio")
OUT = os.path.join(PLANS, "sheets")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
ZOOM, W, H = 2, 2420, 1720          # page is 1169 x 827 at zoom 1


def main():
    os.makedirs(os.path.join(OUT, "_html"), exist_ok=True)
    xml = open(SRC, encoding="utf-8").read()
    diagrams = re.findall(r"<diagram .*?</diagram>", xml, flags=re.S)
    prof = os.path.join(os.environ.get("TEMP", OUT), "tulay_edge_profile")
    for d in diagrams:
        name = html.unescape(re.search(r'name="([^"]+)"', d).group(1))
        code = name.split()[0]
        cfg = {"xml": f'<mxfile host="Electron">{d}</mxfile>', "zoom": ZOOM, "toolbar": "", "nav": False,
               "lightbox": False, "resize": False, "border": 10}
        page = ("<!doctype html><html><head><meta charset='utf-8'><style>html,body{margin:0;background:#fff}"
                "</style></head><body><div class='mxgraph' data-mxgraph='"
                + html.escape(json.dumps(cfg), quote=True) +
                "'></div><script src='https://viewer.diagrams.net/js/viewer-static.min.js'></script></body></html>")
        # window = drawing bounds (vertex geometries) at ZOOM, so the PNG has no empty margin
        xs, ys = [], []
        for g in re.findall(r"<mxGeometry ([^>]*?)/?>", d):
            a = dict(re.findall(r'(\w+)="([-\d.]+)"', g))
            if "width" in a and "height" in a:
                x0, y0 = float(a.get("x", 0)), float(a.get("y", 0))
                xs += [x0, x0 + float(a["width"])]
                ys += [y0, y0 + float(a["height"])]
        for pt in re.findall(r"<mxPoint ([^>]*?)/?>", d):   # edge ends (dimension lines) widen the drawing too
            a = dict(re.findall(r'(\w+)="([-\d.]+)"', pt))
            if "x" in a:
                xs.append(float(a["x"]))
            if "y" in a:
                ys.append(float(a["y"]))
        w = int((max(xs) - min(xs)) * ZOOM + 60)
        h = int((max(ys) - min(ys)) * ZOOM + 60)
        hp = os.path.join(OUT, "_html", code + ".html")
        with open(hp, "w", encoding="utf-8") as f:
            f.write(page)
        png = os.path.join(OUT, code + ".png")
        subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        f"--user-data-dir={prof}", f"--window-size={w},{h}", "--virtual-time-budget=20000",
                        f"--screenshot={png}", "file:///" + hp.replace("\\", "/")],
                       check=True, capture_output=True, timeout=180)
        with open(png, "rb") as f:
            w, h = struct.unpack(">II", f.read(24)[16:24])
        print(f"{code:4} {name:40} -> {png} {w}x{h}")


if __name__ == "__main__":
    main()
