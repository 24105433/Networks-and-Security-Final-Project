"""Packet Tracer TopologyPlan for Tulay Contact Solutions (all 3 sites + ISP-CEBU).

Addresses come from vlsm.py (192.168.50.0/24, no VLANs); HQ host names and switch ports
come from drop_schedule.csv (cabling.py). Writes pt/tulay_plan.json for the packet-tracer
MCP (pt_validate_plan / pt_live_deploy).

DHCP: branches use router pools; HQ uses SRV-1 (set after deploy, R-CEBU relays with
ip helper-address), so HQ hosts are deployed without an address.
Run: py -I plans/src/pt_plan.py
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vlsm  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "pt", "tulay_plan.json")
NET = {(r["site"], r["name"]): r for r in vlsm.allocate()}

SRV1, SRV2, DOMAIN = "192.168.50.2", "192.168.50.3", "tulay.ph"
EIGRP_METRIC = "10000 100 255 1 1500"   # instructor's seed metric into EIGRP
RIP_METRIC = "2"                         # instructor's seed metric into RIP


def addr(site, name, host):
    """host-th address of a VLSM network, as a.b.c.d/len."""
    r = NET[(site, name)]
    a = r["network"].split(".")
    return f"{'.'.join(a[:3])}.{int(a[3]) + host}/{r['prefix']}"


def ip(site, name, host):
    return addr(site, name, host).split("/")[0]


devices, links, modules = [], [], []


def dev(name, model, cat, x, y, ifs=None, gw="", role="end_host", **kw):
    d = dict(name=name, model=model, category=cat, role=role, x=x, y=y, interfaces=ifs or {}, gateway=gw)
    d.update(kw)
    devices.append(d)


def link(a, pa, b, pb, cable="straight"):
    links.append(dict(device_a=a, port_a=pa, device_b=b, port_b=pb, cable=cable))


def grid(x0, y0, i, cols, dx=80, dy=75):
    return x0 + dx * (i % cols), y0 + dy * (i // cols)


HQ, CLK, DVO, WAN = "Cebu HQ", "Clark", "Davao", "WAN"
SRVNET = "SERVERS & WI-FI LAN (SW-CORE)"
OPS = "OPERATIONS LAN (DSW-1)"
TRN = "TRAINING & OFFICES LAN (DSW-2)"

# ------------------------------------------------------------------ routers + serial WAN
dev("ISP-CEBU", "2911", "router", 1200, 40, {
    "Serial0/0/0": addr(WAN, "ISP-CEBU - R-CEBU", 1),
    "Serial0/0/1": addr(WAN, "ISP-CEBU - R-CLARK", 1),
    "Serial0/1/0": addr(WAN, "ISP-CEBU - R-DAVAO", 1)}, role="core_router")
dev("R-CEBU", "2911", "router", 1200, 170, {
    "Serial0/0/0": addr(WAN, "ISP-CEBU - R-CEBU", 2),
    "GigabitEthernet0/0": addr(HQ, SRVNET, 1),
    "GigabitEthernet0/1": addr(HQ, OPS, 1),
    "GigabitEthernet0/2": addr(HQ, TRN, 1)}, role="edge_router")
dev("R-CLARK", "2911", "router", 300, 170, {
    "Serial0/0/0": addr(WAN, "ISP-CEBU - R-CLARK", 2),
    "GigabitEthernet0/0": addr(CLK, "AGENTS LAN", 1),
    "GigabitEthernet0/1": addr(CLK, "STAFF LAN", 1)}, role="branch_router")
dev("R-DAVAO", "2911", "router", 2200, 170, {
    "Serial0/0/0": addr(WAN, "ISP-CEBU - R-DAVAO", 2),
    "GigabitEthernet0/0": addr(DVO, "AGENTS LAN", 1),
    "GigabitEthernet0/1": addr(DVO, "STAFF LAN", 1)}, role="branch_router")
for d, slot in (("ISP-CEBU", "0/0"), ("ISP-CEBU", "0/1"), ("R-CEBU", "0/0"), ("R-CLARK", "0/0"), ("R-DAVAO", "0/0")):
    modules.append(dict(device=d, slot=slot, module="HWIC-2T"))
link("ISP-CEBU", "Serial0/0/0", "R-CEBU", "Serial0/0/0", "serial")
link("ISP-CEBU", "Serial0/0/1", "R-CLARK", "Serial0/0/0", "serial")
link("ISP-CEBU", "Serial0/1/0", "R-DAVAO", "Serial0/0/0", "serial")

# ------------------------------------------------------------------ Cebu HQ: 3-tier (core MDF -> IDF -> room access)
# no VLANs, so each distribution switch stays on one router LAN (see cabling.py)
dev("SW-CORE", "3650-24PS", "switch", 760, 300, role="distribution_switch")   # core switch in the MDF
dev("DSW-1", "2960-24TT", "switch", 1160, 280, role="distribution_switch")
dev("DSW-2", "2960-24TT", "switch", 1560, 280, role="distribution_switch")
link("R-CEBU", "GigabitEthernet0/0", "SW-CORE", "GigabitEthernet1/0/24")
link("R-CEBU", "GigabitEthernet0/1", "DSW-1", "GigabitEthernet0/1")
link("R-CEBU", "GigabitEthernet0/2", "DSW-2", "GigabitEthernet0/1")
ACCESS = {"SW-PRD": ("DSW-1", "GigabitEthernet0/2", 1060), "SW-QC": ("DSW-1", "FastEthernet0/24", 1260),
          "SW-TRN": ("DSW-2", "GigabitEthernet0/2", 1460), "SW-OFC": ("DSW-2", "FastEthernet0/24", 1660)}
for sw, (dsw, dport, sx) in ACCESS.items():
    dev(sw, "2960-24TT", "switch", sx, 370, role="access_switch")
    link(dsw, dport, sw, "GigabitEthernet0/1", "cross")   # switch-to-switch: crossover

gw_srv = ip(HQ, SRVNET, 1)
core = [("SRV-1", "Server-PT", "server", "GigabitEthernet1/0/9", {"FastEthernet0": f"{SRV1}/26"}),
        ("SRV-2", "Server-PT", "server", "GigabitEthernet1/0/10", {"FastEthernet0": f"{SRV2}/26"})]
core += [(f"AP{i}", "AccessPoint-PT", "accesspoint", f"GigabitEthernet1/0/{i}", {}) for i in range(1, 9)]
for i, (name, model, cat, port, ifs) in enumerate(core):
    x, y = grid(600, 430, i, 4)
    dev(name, model, cat, x, y, ifs, gw_srv if ifs else "")
    link(name, "FastEthernet0" if cat == "server" else "Port 0", "SW-CORE", port)
for i, ap in ((1, "AP1"), (2, "AP7")):   # Wi-Fi clients: production floor and reception
    dev(f"WIFI-LT{i}", "Laptop-PT", "laptop", 600 + 160 * (i - 1), 660, wireless=True, ap=ap)

NAMES = {  # drop_schedule.csv device -> PT name, model, category
    "Team leader PC 1": ("TL-PC1", "PC-PT", "pc"), "Team leader PC 2": ("TL-PC2", "PC-PT", "pc"),
    "Copier / printer": ("COPIER", "Printer-PT", "pc"), "QA analyst PC": ("QA-PC", "PC-PT", "pc"),
    "Call-recording station": ("REC-PC", "PC-PT", "pc"), "Table data 1": ("CONF-LT1", "Laptop-PT", "laptop"),
    "Table data 2": ("CONF-LT2", "Laptop-PT", "laptop"), "Trainer PC": ("TRAINER-PC", "PC-PT", "pc"),
    "IT PC": ("IT-PC", "PC-PT", "pc"), "Test bench": ("IT-BENCH", "PC-PT", "pc"),
    "Ops manager PC": ("OPS-MGR-PC", "PC-PT", "pc"), "HR PC": ("HR-PC", "PC-PT", "pc"),
    "Clinic PC": ("CLINIC-PC", "PC-PT", "pc"), "Reception PC": ("RECEPTION-PC", "PC-PT", "pc"),
}
with open(os.path.join(ROOT, "plans", "drop_schedule.csv"), encoding="utf-8") as f:
    drops = [r for r in csv.DictReader(f) if r["switch"] in ACCESS]
count = {sw: 0 for sw in ACCESS}
for r in drops:
    d, sw = r["device"], r["switch"]
    if d.startswith("Agent PC"):
        name, model, cat = f"AGENT-PC{d.split()[-1]}", "PC-PT", "pc"
    elif d.startswith("Trainee PC"):
        name, model, cat = f"TRAINEE-PC{d.split()[-1]}", "PC-PT", "pc"
    elif d == "Smart TV":   # PT's TV-PT has only a coax port, so a PC-PT stands in for the TV's LAN card
        name, model, cat = ("CONF-TV" if sw == "SW-QC" else "HUDDLE-TV"), "PC-PT", "pc"
    else:
        name, model, cat = NAMES[d]
    i = count[sw]
    count[sw] += 1
    x, y = grid(ACCESS[sw][2] - 80, 460, i, 3, dx=60, dy=70)
    ifs, gw = {}, ""
    if name == "COPIER":                 # static: last usable of the operations LAN
        ifs, gw = {"FastEthernet0": addr(HQ, OPS, 30)}, ip(HQ, OPS, 1)
    dev(name, model, cat, x, y, ifs, gw)
    link(name, "FastEthernet0", sw, "FastEthernet0/" + r["port"].split("/")[-1])

# ------------------------------------------------------------------ branches: 3-tier like HQ (pt_branch3tier.py)
# R Gi0/0 -> DSW-1 (IDF-1) -> SW-AGENTS (CAB-P); R Gi0/1 -> DSW-2 (IDF-2) -> SW-STAFF. No PC on a DSW.
# Wall mounts and patch panels are added live (pt/branch3tier.json), as for HQ.
import pt_branch3tier as b3   # noqa: E402

for site, tag, rtr, sx in ((CLK, "CLK", "R-CLARK", 150), (DVO, "DVO", "R-DAVAO", 2050)):
    for sw, x, y, role in ((f"{tag}-DSW-1", sx, 250, "distribution_switch"),
                           (f"{tag}-DSW-2", sx + 300, 250, "distribution_switch"),
                           (f"{tag}-SW-AGENTS", sx, 330, "access_switch"),
                           (f"{tag}-SW-STAFF", sx + 300, 330, "access_switch")):
        dev(sw, "2960-24TT", "switch", x, y, role=role)
    for a, pa, b, pb, cable in b3.uplinks(tag):
        link(a, pa, b, pb, cable)
    for i, (pc, _, _, _, _, sw, port) in enumerate(b3.drops(tag)):
        lan = "AGENTS LAN" if sw.endswith("AGENTS") else "STAFF LAN"
        k = port - 1   # host index inside its LAN
        x, y = grid(sx - 110, 430, i, 4) if lan == "AGENTS LAN" else grid(sx + 230, 430, k, 3)
        # address inside the router pool (.2 onward, never the broadcast) -> the deploy puts the host on DHCP
        dev(pc, "PC-PT", "pc", x, y, {"FastEthernet0": addr(site, lan, 2 + k)}, ip(site, lan, 1))
        link(pc, "FastEthernet0", sw, f"FastEthernet0/{port}")

# ------------------------------------------------------------------ router DHCP pools (branches)
pools = []
for site, tag, rtr in ((CLK, "CLARK", "R-CLARK"), (DVO, "DAVAO", "R-DAVAO")):
    for lan in ("AGENTS LAN", "STAFF LAN"):
        r = NET[(site, lan)]
        pools.append(dict(router=rtr, pool_name=f"{tag}-{lan.split()[0]}", network=r["network"], mask=r["mask"],
                          gateway=r["first"], dns=SRV1, excluded_start=r["first"], excluded_end=r["first"]))
# a /28 has 14 usable: gateway + 10 agents leaves 3 spare, so only the gateway is excluded

# ------------------------------------------------------------------ routing
static_routes = [
    dict(router="R-CEBU", destination="0.0.0.0", mask="0.0.0.0", next_hop=ip(WAN, "ISP-CEBU - R-CEBU", 1)),
    dict(router="ISP-CEBU", destination="192.168.50.0", mask="255.255.255.128",
         next_hop=ip(WAN, "ISP-CEBU - R-CEBU", 2)),
]
rip_configs = [dict(router="R-CLARK", version=2, networks=["192.168.50.0"]),
               dict(router="ISP-CEBU", version=2, networks=["192.168.50.0"])]


def eigrp_nets(*keys):
    return [{"network": NET[k]["network"], "wildcard": NET[k]["wildcard"]} for k in keys]


eigrp_configs = [
    dict(router="R-DAVAO", as_number=100,
         networks=eigrp_nets((DVO, "AGENTS LAN"), (DVO, "STAFF LAN"), (WAN, "ISP-CEBU - R-DAVAO"))),
    dict(router="ISP-CEBU", as_number=100, networks=eigrp_nets((WAN, "ISP-CEBU - R-DAVAO"))),
]

# ------------------------------------------------------------------ extra IOS (instructor base config etc.)
DESC = {
    "ISP-CEBU": {"Serial0/0/0": "WAN to R-CEBU (Cebu HQ)", "Serial0/0/1": "WAN to R-CLARK (Luzon)",
                 "Serial0/1/0": "WAN to R-DAVAO (Mindanao)"},
    "R-CEBU": {"Serial0/0/0": "WAN to ISP-CEBU", "GigabitEthernet0/0": "SERVERS and WI-FI LAN (SW-CORE)",
               "GigabitEthernet0/1": "OPERATIONS LAN (DSW-1)", "GigabitEthernet0/2": "TRAINING and OFFICES LAN (DSW-2)"},
    "R-CLARK": {"Serial0/0/0": "WAN to ISP-CEBU", "GigabitEthernet0/0": "AGENTS LAN",
                "GigabitEthernet0/1": "STAFF LAN"},
    "R-DAVAO": {"Serial0/0/0": "WAN to ISP-CEBU", "GigabitEthernet0/0": "AGENTS LAN",
                "GigabitEthernet0/1": "STAFF LAN"},
}
BASE = [
    "username admin password cisco",
    f"ip domain-name {DOMAIN}",
    "banner motd &WARNING!!! Access to this device is strictly prohibited, anybody caught will be dealt "
    "with the full extent of the law!&",
    "enable secret cisco",
    "service password-encryption",
    "line console 0", "password cisco", "login", "exit",
    "line vty 0 15", "password cisco", "login local", "transport input ssh", "exit",   # all 16 lines, like access-class 10
]
extra_cli = {}
for rtr, descs in DESC.items():
    lines = list(BASE)
    for iface, text in descs.items():
        lines += [f"interface {iface}", f"description {text}"]
        if rtr == "ISP-CEBU" and iface.startswith("Serial"):
            lines.append("clock rate 64000")
        if rtr == "R-CEBU" and iface in ("GigabitEthernet0/1", "GigabitEthernet0/2"):
            lines.append(f"ip helper-address {SRV1}")   # DHCP relay to SRV-1
        lines.append("exit")
    extra_cli[rtr] = lines
extra_cli["ISP-CEBU"] += [
    "interface Loopback0", "description Simulated Internet (TEST-NET-3)", "ip address 203.0.113.1 255.255.255.0",
    "exit",
    # RIP covers the whole classful 192.168.50.0: talk RIP only toward Clark
    "router rip", "passive-interface Serial0/0/0", "passive-interface Serial0/1/0",
    f"redistribute static metric {RIP_METRIC}", f"redistribute eigrp 100 metric {RIP_METRIC}",
    f"redistribute connected metric {RIP_METRIC}", "exit",
    "router eigrp 100", f"redistribute static metric {EIGRP_METRIC}", f"redistribute rip metric {EIGRP_METRIC}",
    f"redistribute connected metric {EIGRP_METRIC}", "exit",
]
# no routing updates toward the PCs (CLI Guide 3: passive-interface on LAN ports); networks are still advertised
extra_cli["R-CLARK"] += ["router rip", "passive-interface GigabitEthernet0/0", "passive-interface GigabitEthernet0/1",
                         "exit"]
extra_cli["R-DAVAO"] += ["router eigrp 100", "passive-interface GigabitEthernet0/0",
                         "passive-interface GigabitEthernet0/1", "exit"]
import floating_gen  # noqa: E402  floating statics (third static route type)
for rtr, lines in floating_gen.CLI.items():
    extra_cli[rtr] += [ln.strip() for ln in lines if not ln.startswith("!")]
for rtr in DESC:
    extra_cli[rtr].append("crypto key generate rsa general-keys modulus 2048")   # SSH, last (instructor's order)

plan = dict(name="tulay_network", devices=devices, modules=modules, links=links, dhcp_pools=pools,
            static_routes=static_routes, rip_configs=rip_configs, eigrp_configs=eigrp_configs, extra_cli=extra_cli)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(plan, f, indent=1)
print("wrote", OUT, "| devices", len(devices), "links", len(links), "pools", len(pools))
