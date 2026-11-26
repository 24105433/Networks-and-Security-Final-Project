"""Clark and Davao branches as 3-tier (core MDF -> distribution IDF -> room access), same as Cebu HQ.

  core:          R-CLARK / R-DAVAO (MDF)
  distribution:  {T}-DSW-1 (IDF-1, QA room)   R Gi0/0 -> DSW-1 Gi0/1  AGENTS LAN   (straight)
                 {T}-DSW-2 (IDF-2, IT office) R Gi0/1 -> DSW-2 Gi0/1  STAFF LAN    (straight)
  access:        {T}-SW-AGENTS (CAB-P, production)  DSW-1 Gi0/2 -> Gi0/1 (cross), patch panel {T}-PP-A
                 {T}-SW-STAFF  (IDF-2, below DSW-2) DSW-2 Gi0/2 -> Gi0/1 (cross), patch panel {T}-PP-S
  drops:         PC Fa0 -> wall mount JackK · wall PunchDownK -> PP PunchDownN · PP JackN -> switch Fa0/N

No VLANs and no address changes: each DSW carries one router LAN, the router ports stay Gi0/0 and Gi0/1, and every
PC keeps its switch port (agents Fa0/1-10; staff LEAD, TL, QA, HR, IT on Fa0/1-5, read live from tulay_network.pkt).
Shared by pt_plan.py (fresh-build plan), pt_backgrounds.py (branch floor figures) and the live re-cabling.
Run: py -I plans/src/pt_branch3tier.py > pt/branch3tier.json
"""
import json

TAGS = {"CLK": "R-CLARK", "DVO": "R-DAVAO"}
AGENTS = [f"AGENT-PC{i}" for i in range(1, 11)]
STAFF = ["LEAD-PC", "TL-PC", "QA-PC", "HR-PC", "IT-PC"]          # SW-STAFF Fa0/1-5
STAFF_WJ = {"LEAD-PC": "WJ-LEAD", "TL-PC": "WJ-PRD-TL", "QA-PC": "WJ-QA", "HR-PC": "WJ-HR", "IT-PC": "WJ-IT"}
# branch cabinets: same floor plate and wall positions as Cebu HQ (cabling.py CABINETS)
CABINETS = {"IDF-1": ("QA room", ["DSW-1"]), "IDF-2": ("IT office", ["DSW-2", "SW-STAFF"]),
            "CAB-P": ("Production", ["SW-AGENTS"])}
UPLINKS = [  # (a, port, b, port, cable) without the site tag on switches
    ("RTR", "GigabitEthernet0/0", "DSW-1", "GigabitEthernet0/1", "straight"),
    ("RTR", "GigabitEthernet0/1", "DSW-2", "GigabitEthernet0/1", "straight"),
    ("DSW-1", "GigabitEthernet0/2", "SW-AGENTS", "GigabitEthernet0/1", "cross"),
    ("DSW-2", "GigabitEthernet0/2", "SW-STAFF", "GigabitEthernet0/1", "cross"),
]
CABLE = {"straight": 8100, "cross": 8101}


def drops(tag):
    """One row per PC: (pc, wall mount, jack, patch panel, panel port, switch, switch port), drop D01-D15."""
    rows = [(f"{tag}-{pc}", f"{tag}-WJ-PRD{i // 4 + 1}", i % 4 + 1, f"{tag}-PP-A", i + 1, f"{tag}-SW-AGENTS", i + 1)
            for i, pc in enumerate(AGENTS)]
    rows += [(f"{tag}-{pc}", f"{tag}-{STAFF_WJ[pc]}", 1, f"{tag}-PP-S", k, f"{tag}-SW-STAFF", k)
             for k, pc in enumerate(STAFF, 1)]
    return rows


def uplinks(tag):
    name = lambda d: TAGS[tag] if d == "RTR" else f"{tag}-{d}"   # noqa: E731
    return [(name(a), pa, name(b), pb, c) for a, pa, b, pb, c in UPLINKS]


def layout(tag):
    """Logical-canvas data for one branch (Davao = Clark shifted 1,900 px right)."""
    ox = {"CLK": 0, "DVO": 1900}[tag]
    devices = [dict(name=f"{tag}-DSW-1", type=1, model="2960-24TT", x=114 + ox, y=250),
               dict(name=f"{tag}-DSW-2", type=1, model="2960-24TT", x=380 + ox, y=250),
               dict(name=f"{tag}-PP-A", type=46, model="Copper Patch Panel", x=114 + ox, y=400),
               dict(name=f"{tag}-PP-S", type=46, model="Copper Patch Panel", x=380 + ox, y=400)]
    moves = [dict(name=f"{tag}-SW-AGENTS", x=114 + ox, y=330), dict(name=f"{tag}-SW-STAFF", x=380 + ox, y=330)]
    wj_x = {f"{tag}-WJ-PRD{k}": 30 + ox + 84 * (k - 1) for k in (1, 2, 3)}
    wj_x.update({f"{tag}-{STAFF_WJ[pc]}": 270 + ox + 55 * k for k, pc in enumerate(STAFF)})
    devices += [dict(name=w, type=47, model="Copper Wall Mount", x=x, y=470) for w, x in wj_x.items()]
    unlink = [dict(device=TAGS[tag], port=p) for p in ("GigabitEthernet0/0", "GigabitEthernet0/1")]
    links = [dict(a=a, pa=pa, b=b, pb=pb, cable=CABLE[c]) for a, pa, b, pb, c in uplinks(tag)]
    for pc, wj, jack, pp, n, sw, port in drops(tag):
        moves.append(dict(name=pc, x=wj_x[wj], y=540 + 55 * (jack - 1)))
        unlink.append(dict(device=pc, port="FastEthernet0"))
        links += [dict(a=pc, pa="FastEthernet0", b=wj, pb=f"Jack{jack}", cable=8100),
                  dict(a=wj, pa=f"PunchDown{jack}", b=pp, pb=f"PunchDown{n}", cable=8100),
                  dict(a=pp, pa=f"Jack{n}", b=sw, pb=f"FastEthernet0/{port}", cable=8100)]
    return dict(devices=devices, moves=moves, unlink=unlink, links=links)


def main():
    print(json.dumps({tag: layout(tag) for tag in TAGS}, separators=(",", ":")))


if __name__ == "__main__":
    main()
