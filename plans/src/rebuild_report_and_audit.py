"""Rebuild report/report.json, .docx, refresh TOC/LOF/LOT & export .pdf via Word COM, and audit pages.

Usage (requires openpyxl in Python + Node.js + Microsoft Word):
  python plans/src/rebuild_report_and_audit.py
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(ROOT, "report")
DOCX = os.path.join(REP, "Group1_Proposed_Structured_Cabling_Plan.docx")
PDF = os.path.join(REP, "Group1_Proposed_Structured_Cabling_Plan.pdf")
AUDIT_DIR = os.path.join(REP, "pdf_audit_pages")

PY_OPENPYXL = r"C:\Users\Marianito Roble\AppData\Local\Programs\Python\Python314\python.exe"
PY_MUPDF = r"C:\Users\Marianito Roble\AppData\Local\Python\pythoncore-3.14-64\python.exe"


def run(cmd: list[str], cwd: str | None = None) -> str:
    print("+", " ".join(cmd))
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True)
    if p.stdout.strip():
        print(p.stdout.strip())
    if p.stderr.strip():
        print(p.stderr.strip(), file=sys.stderr)
    return p.stdout


def main():
    # 1. Build report/report.json
    py_rep = PY_OPENPYXL if os.path.exists(PY_OPENPYXL) else sys.executable
    run([py_rep, os.path.join(HERE, "report_build.py")], cwd=ROOT)

    blocks = json.load(open(os.path.join(REP, "report.json"), encoding="utf-8"))
    placeholders = [b["text"] for b in blocks if b.get("t") == "placeholder"]
    figures = [(i + 1, os.path.basename(b.get("path", "")), b.get("caption", ""))
               for i, b in enumerate(b for b in blocks if b.get("t") in ("figure", "figpair"))]
    print(f"report.json: placeholders={len(placeholders)}, figures={len(figures)}")
    assert not placeholders, f"Placeholders still remain in report.json: {placeholders}"

    # Verify zero unredacted password hashes in report.json
    raw_json = open(os.path.join(REP, "report.json"), encoding="utf-8").read()
    assert not re.search(r"password\s+7\s+(?!<redacted>)\S+", raw_json), "Unredacted password 7 in report.json!"

    # 2. Build .docx via Node
    run(["node", os.path.join(REP, "report_docx.js")], cwd=REP)

    # 3. Refresh TOC/LOF/LOT and export .pdf via Word COM (word_pdf.vbs)
    run(["cscript", "//nologo", os.path.join(REP, "word_pdf.vbs"), DOCX], cwd=REP)

    # 4. Audit PDF pages containing screenshots & render them to PNGs for visual inspection
    audit_code = f"""
import json, os, re, pymupdf
pdf = {json.dumps(PDF)}
out_dir = {json.dumps(AUDIT_DIR)}
os.makedirs(out_dir, exist_ok=True)
doc = pymupdf.open(pdf)
print("PDF total pages:", len(doc))
hits = []
for idx, page in enumerate(doc, 1):
    txt = page.get_text("text")
    assert "SCREENSHOT TO INSERT" not in txt, f"Placeholder found on PDF page {{idx}}!"
    assert not re.search(r"password\\s+7\\s+(?!<redacted>)\\S+", txt), f"Unredacted password 7 on PDF page {{idx}}!"
    caps = re.findall(r"Figure\\s+\\d+\\.[^\\n]+", txt)
    shot_caps = [c for c in caps if any(k in c for k in ("Packet Tracer", "Physical workspace", "Logical workspace", "Cebu HQ MDF", "T-13 ACL"))]
    if shot_caps:
        hits.append({{"page": idx, "captions": shot_caps}})
        pix = page.get_pixmap(dpi=150)
        pix.save(os.path.join(out_dir, f"page_{{idx:02d}}.png"))
print(json.dumps({{"pages": len(doc), "screenshot_pages": hits}}, indent=2))
"""
    py_pdf = PY_MUPDF if os.path.exists(PY_MUPDF) else sys.executable
    run([py_pdf, "-c", audit_code], cwd=ROOT)


if __name__ == "__main__":
    main()
