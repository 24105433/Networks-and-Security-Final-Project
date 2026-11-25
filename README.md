# Networks and Security Final Project

Proposed Structured Cabling Plan for Tulay Contact Solutions, Inc. (BPO): Cebu IT Park HQ, Clark and Davao branches, ISP in Cebu.
CPE 3105 – Computer Networks and Security, University of San Carlos. Group 1. Due Nov 29, 2026.

| Folder | Contents |
|---|---|
| `report/` | `Group1_Proposed_Structured_Cabling_Plan.docx/.pdf`, build scripts, figures, CLI captures (`cli/`) |
| `plans/` | Drawings (`tulay-hq-floor-plan.drawio`, `sheets/*.png`), budget workbook, CSV schedules, generators (`src/`) |
| `pt/` | Packet Tracer files (all-in-one + 3 buildings), config/ACL/IPv6 scripts, `PT_FILES_GUIDE.md` |
| `practice-tests/`, `CLI Guide/` | Practice labs and command notes |

## Rebuild

```powershell
py -I plans/src/floorplan_gen.py      # drawio pages, schedules, BOQs
py -I plans/src/render_sheets.py      # plans/sheets/*.png
py -I plans/src/pt_backgrounds.py     # PT backgrounds + report floor figures
py plans/src/budget.py                # plans/tulay-hq-budget.xlsx
py plans/src/report_build.py          # report/report.json
cd report; npm install; node report_docx.js
cscript //nologo word_pdf.vbs <full path to the .docx>   # TOC + PDF via Word
```
