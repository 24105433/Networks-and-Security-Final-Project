"""Data for re-cabling the Cebu HQ in a live Packet Tracer file as 3-tier with wall jacks and patch panels.

Reads plans/drop_schedule.csv (from cabling.py). Each drop becomes:
  PC Fa0 -> wall mount JackK  ·  wall mount PunchDownK -> patch panel PunchDownN  ·  patch panel JackN -> access switch Fa0/N
(all copper straight; measured in PT 9.0.1). Wall mounts are 4-port faceplates, one or more per room.
Prints JSON: devices to create (name, type, model, x, y), PC moves, AP ports to unlink first, and links (a, pa, b, pb, cable).
Run: py -I plans/src/pt_hq3tier.py > pt/hq3tier.json
"""
import csv
import json
import os
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NAMES = {
    "Team leader PC 1": "TL-PC1", "Team leader PC 2": "TL-PC2", "Copier / printer": "COPIER",
    "QA analyst PC": "QA-PC", "Call-recording station": "REC-PC", "Table data 1": "CONF-LT1",
    "Table data 2": "CONF-LT2", "Trainer PC": "TRAINER-PC", "IT PC": "IT-PC", "Test bench": "IT-BENCH",
    "Ops manager PC": "OPS-MGR-PC", "HR PC": "HR-PC", "Clinic PC": "CLINIC-PC", "Reception PC": "RECEPTION-PC",
}
ROOM = {"Production": "PRD", "QA room": "QA", "Conference": "CNF", "Training": "TRN", "IT office": "IT",
        "Ops manager": "OPS", "HR / admin": "HR", "Clinic": "CLN", "Huddle room": "HUD", "Reception": "RCP"}
PP = {"SW-PRD": "PP-P", "SW-QC": "PP-1", "SW-TRN": "PP-T", "SW-OFC": "PP-2"}
UP = {"SW-PRD": ("DSW-1", "GigabitEthernet0/2"), "SW-QC": ("DSW-1", "FastEthernet0/24"),
      "SW-TRN": ("DSW-2", "GigabitEthernet0/2"), "SW-OFC": ("DSW-2", "FastEthernet0/24")}
X0 = {"SW-PRD": 860, "SW-QC": 1110, "SW-TRN": 1250, "SW-OFC": 1450}   # first wall-mount column per group
DX, Y_SW, Y_PP, Y_WJ, Y_PC, DY = 55, 370, 440, 510, 580, 55


def pc_name(dev, sw):
    if dev.startswith("Agent PC"):
        return f"AGENT-PC{dev.split()[-1]}"
    if dev.startswith("Trainee PC"):
        return f"TRAINEE-PC{dev.split()[-1]}"
    if dev == "Smart TV":
        return "CONF-TV" if sw == "SW-QC" else "HUDDLE-TV"
    return NAMES[dev]


def main():
    with open(os.path.join(ROOT, "plans", "drop_schedule.csv"), encoding="utf-8") as f:
        drops = [r for r in csv.DictReader(f) if r["switch"] in PP]
    devices = [dict(name="DSW-1", type=1, model="2960-24TT", x=1160, y=280),
               dict(name="DSW-2", type=1, model="2960-24TT", x=1560, y=280)]
    links = [dict(a="R-CEBU", pa="GigabitEthernet0/1", b="DSW-1", pb="GigabitEthernet0/1", cable=8100),
             dict(a="R-CEBU", pa="GigabitEthernet0/2", b="DSW-2", pb="GigabitEthernet0/1", cable=8100)]
    # group drops: switch -> room -> list, keep schedule order
    groups = OrderedDict()
    for r in drops:
        groups.setdefault(r["switch"], OrderedDict()).setdefault(r["room"], []).append(r)
    moves = []
    for sw, rooms in groups.items():
        col = 0
        wj_cols = []
        for room, rs in rooms.items():
            chunks = [rs[i:i + 4] for i in range(0, len(rs), 4)]
            for k, chunk in enumerate(chunks, 1):
                wj = f"WJ-{ROOM[room]}{k if len(chunks) > 1 else ''}"
                x = X0[sw] + col * DX
                devices.append(dict(name=wj, type=47, model="Copper Wall Mount", x=x, y=Y_WJ))
                wj_cols.append(x)
                for j, r in enumerate(chunk, 1):
                    pc = pc_name(r["device"], sw)
                    n = int(r["patch_port"].split("-")[-1])
                    moves.append(dict(name=pc, x=x, y=Y_PC + (j - 1) * DY))
                    links += [dict(a=pc, pa="FastEthernet0", b=wj, pb=f"Jack{j}", cable=8100),
                              dict(a=wj, pa=f"PunchDown{j}", b=PP[sw], pb=f"PunchDown{n}", cable=8100),
                              dict(a=PP[sw], pa=f"Jack{n}", b=sw, pb=r["port"], cable=8100)]
                col += 1
        cx = round(sum(wj_cols) / len(wj_cols))
        devices += [dict(name=sw, type=1, model="2960-24TT", x=cx, y=Y_SW),
                    dict(name=PP[sw], type=46, model="Copper Patch Panel", x=cx, y=Y_PP)]
        d, dp = UP[sw]
        links.append(dict(a=d, pa=dp, b=sw, pb="GigabitEthernet0/1", cable=8101))
    # APs: ceiling surface-mount box (4-port wall mount) -> PP-M in the MDF -> SW-CORE Gi1/0/1-8
    devices += [dict(name="PP-M", type=46, model="Copper Patch Panel", x=640, y=345),
                dict(name="CB-1", type=47, model="Copper Wall Mount", x=600, y=385),
                dict(name="CB-2", type=47, model="Copper Wall Mount", x=860, y=385)]
    unlink = [dict(device=f"AP{i}", port="Port 0") for i in range(1, 9)]   # old direct AP-SW-CORE cords
    for i in range(1, 9):
        cb, j = ("CB-1" if i <= 4 else "CB-2"), (i - 1) % 4 + 1
        links += [dict(a=f"AP{i}", pa="Port 0", b=cb, pb=f"Jack{j}", cable=8100),
                  dict(a=cb, pa=f"PunchDown{j}", b="PP-M", pb=f"PunchDown{i}", cable=8100),
                  dict(a="PP-M", pa=f"Jack{i}", b="SW-CORE", pb=f"GigabitEthernet1/0/{i}", cable=8100)]
    print(json.dumps(dict(devices=devices, moves=moves, unlink=unlink, links=links), separators=(",", ":")))


if __name__ == "__main__":
    main()
