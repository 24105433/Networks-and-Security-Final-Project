"""VLSM plan for Tulay Contact Solutions (Cebu HQ, Clark, Davao) and ISP-CEBU.

Block 192.168.50.0/24. Largest subnet first, each site kept contiguous so it summarizes:
HQ = 192.168.50.0/25, Clark = .128/27, Davao = .160/27, WAN links = .192/28.
Run: py -I plans/src/vlsm.py   (writes plans/vlsm_plan.csv)
"""
import csv
import ipaddress as ip
import os

BLOCK = ip.ip_network("192.168.50.0/24")

# (site, network name, device on gateway, hosts needed incl. growth, prefix, note)
PLAN = [
    # no VLANs: one LAN per R-CEBU Gigabit port; each LAN = its distribution switch + room access switches (C-1/C-2)
    ("Cebu HQ", "SERVERS & WI-FI LAN (SW-CORE)", "R-CEBU Gi0/0", 30, 26,
     "SRV-1, SRV-2, 8 APs, ~20 wireless clients"),
    ("Cebu HQ", "OPERATIONS LAN (DSW-1)", "R-CEBU Gi0/1", 28, 27,
     "10 agents, 2 TL, copier, QA 2, conference 3, + 10 future seats"),
    ("Cebu HQ", "TRAINING & OFFICES LAN (DSW-2)", "R-CEBU Gi0/2", 18, 27,
     "11 training PCs, IT 2, ops, HR, clinic, huddle TV, reception"),
    ("Clark", "AGENTS LAN", "R-CLARK Gi0/0", 10, 28, "10 agents"),
    ("Clark", "STAFF LAN", "R-CLARK Gi0/1", 5, 28, "site lead, TL, QA/trainer, HR/admin, IT"),
    ("Davao", "AGENTS LAN", "R-DAVAO Gi0/0", 10, 28, "10 agents"),
    ("Davao", "STAFF LAN", "R-DAVAO Gi0/1", 5, 28, "site lead, TL, QA/trainer, HR/admin, IT"),
    # WAN: 2 hosts = the two router interfaces (ISP end + site end); no separate gateway
    ("WAN", "ISP-CEBU - R-CEBU", "ISP-CEBU S0/0/0", 2, 30, "serial"),
    ("WAN", "ISP-CEBU - R-CLARK", "ISP-CEBU S0/0/1", 2, 30, "serial"),
    ("WAN", "ISP-CEBU - R-DAVAO", "ISP-CEBU S0/1/0", 2, 30, "serial"),
]
# fixed start of each site's area, so every site is one summary
AREAS = {"Cebu HQ": ip.ip_network("192.168.50.0/25"), "Clark": ip.ip_network("192.168.50.128/27"),
         "Davao": ip.ip_network("192.168.50.160/27"), "WAN": ip.ip_network("192.168.50.192/28")}


def allocate():
    rows = []
    for site, area in AREAS.items():
        cursor = int(area.network_address)
        items = sorted([p for p in PLAN if p[0] == site], key=lambda p: p[4])  # largest first
        for s, name, gw_dev, hosts, prefix, note in items:
            size = 2 ** (32 - prefix)
            cursor = -(-cursor // size) * size  # align to the subnet size
            net = ip.ip_network(f"{ip.ip_address(cursor)}/{prefix}")
            assert net.subnet_of(area), (name, net, area)
            usable = net.num_addresses - 2
            need = hosts if s == "WAN" else hosts + 1        # LAN: hosts + gateway; WAN: both router ends
            assert need <= usable, (name, need, usable)
            first, last = net.network_address + 1, net.broadcast_address - 1
            rows.append(dict(site=s, name=name, hosts=hosts, prefix=prefix, network=str(net.network_address),
                             cidr=str(net), mask=str(net.netmask), wildcard=str(net.hostmask),
                             first=str(first), last=str(last), broadcast=str(net.broadcast_address),
                             gateway=str(first), gw_dev=gw_dev, usable=usable, note=note))
            cursor += size
    nets = [ip.ip_network(r["cidr"]) for r in rows]
    for i, a in enumerate(nets):  # no overlaps anywhere
        for b in nets[i + 1:]:
            assert not a.overlaps(b), (a, b)
    return rows


def main():
    rows = allocate()
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vlsm_plan.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    used = sum(2 ** (32 - r["prefix"]) for r in rows)
    print(f"{'site':8} {'network':24} {'need':>4} {'cidr':18} {'mask':16} {'usable range':32} {'bcast':15} {'gw':15} wildcard")
    for r in rows:
        print(f"{r['site']:8} {r['name']:24} {r['hosts']:>4} {r['cidr']:18} {r['mask']:16} "
              f"{r['first'] + ' - ' + r['last']:32} {r['broadcast']:15} {r['gateway']:15} {r['wildcard']}")
    print(f"used {used} of 256 addresses; free:",
          [str(n) for n in ip.collapse_addresses(
              set(BLOCK.subnets(new_prefix=30)) - {s for r in rows for s in ip.ip_network(r['cidr']).subnets(new_prefix=30)
                                                   if ip.ip_network(r['cidr']).prefixlen <= 30})])
    print("summaries:", {k: str(v) for k, v in AREAS.items()})


if __name__ == "__main__":
    main()
