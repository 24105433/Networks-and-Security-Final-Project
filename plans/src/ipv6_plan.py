"""IPv6 dual-stack plan with stateful DHCPv6 for Tulay Contact Solutions.

Prefix 2001:DB8:ACAD::/48 (documentation range). One /64 per LAN and per WAN link; the
subnet ID (4th hextet) follows the site: HQ 10-12, Clark 20-21, Davao 30-31, WAN links 1-3.
Each site stays one summary, like IPv4: HQ :10::/62, Clark :20::/63, Davao :30::/63.

Hosts get addresses by stateful DHCPv6 (RA M=1, A=0) from a pool on their own router.
Routing mirrors IPv4: static at HQ, RIPng at Clark, EIGRP for IPv6 (AS 100) at Davao,
redistributed on ISP-CEBU. IPv6 ACLs mirror the IPv4 objectives.

Writes plans/ipv6_plan.csv, pt/Tulay_IPv6.txt, pt/Tulay_IPv6_ACL.txt.
Run: py -I plans/src/ipv6_plan.py
"""
import csv
import ipaddress as ipa
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vlsm  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
BASE = ipa.ip_network("2001:db8:acad::/48")
INTERNET = ipa.ip_interface("2001:db8:ffff::1/64")   # ISP Loopback0, stands in for the Internet
DOMAIN = "tulay.ph"
RIP_METRIC, EIGRP_METRIC = "2", "10000 100 255 1 1500"   # same seed metrics as IPv4

# (site, vlsm name) -> subnet ID (hex), router, interface, DHCPv6 pool
SUBNETS = {
    ("Cebu HQ", "SERVERS & WI-FI LAN (SW-CORE)"): ("10", "R-CEBU", "GigabitEthernet0/0", "HQ-SRV6"),
    ("Cebu HQ", "OPERATIONS LAN (DSW-1)"): ("11", "R-CEBU", "GigabitEthernet0/1", "HQ-OPS6"),
    ("Cebu HQ", "TRAINING & OFFICES LAN (DSW-2)"): ("12", "R-CEBU", "GigabitEthernet0/2", "HQ-TRN6"),
    ("Clark", "AGENTS LAN"): ("20", "R-CLARK", "GigabitEthernet0/0", "CLARK-AGENTS6"),
    ("Clark", "STAFF LAN"): ("21", "R-CLARK", "GigabitEthernet0/1", "CLARK-STAFF6"),
    ("Davao", "AGENTS LAN"): ("30", "R-DAVAO", "GigabitEthernet0/0", "DAVAO-AGENTS6"),
    ("Davao", "STAFF LAN"): ("31", "R-DAVAO", "GigabitEthernet0/1", "DAVAO-STAFF6"),
    ("WAN", "ISP-CEBU - R-CEBU"): ("1", "R-CEBU", "Serial0/0/0", ""),
    ("WAN", "ISP-CEBU - R-CLARK"): ("2", "R-CLARK", "Serial0/0/0", ""),
    ("WAN", "ISP-CEBU - R-DAVAO"): ("3", "R-DAVAO", "Serial0/0/0", ""),
}
ISP_IF = {"1": "Serial0/0/0", "2": "Serial0/0/1", "3": "Serial0/1/0"}
SUMMARY = {"Cebu HQ": "2001:db8:acad:10::/62", "Clark": "2001:db8:acad:20::/63", "Davao": "2001:db8:acad:30::/63"}
EIGRP_ID = {"ISP-CEBU": "1.1.1.1", "R-DAVAO": "4.4.4.4"}
FLOAT_AD = {"R-CLARK": 130, "R-DAVAO": 180}   # floating statics: above RIPng 120 and EIGRP external 170


def net(sid):
    return ipa.ip_network(f"2001:db8:acad:{sid}::/64")


def host(sid, iid):
    """Address `iid` (hex string) inside subnet `sid`."""
    return ipa.ip_address(f"2001:db8:acad:{sid}::{iid}")


def up(x):
    return str(x).upper()


# Static IPv6 hosts: servers and the IT PCs named by the SSH ACL (ID = IPv4 last octet, read as hex).
# SRV-2 (call recordings) stays IPv4-only, so the IPv4 ACLs 101-103 keep protecting it.
STATIC = [("SRV-1", "10", "2"), ("IT-PC", "12", "98"), ("CLK-IT-PC", "21", "158"), ("DVO-IT-PC", "31", "190")]
DNS6 = host("10", "2")
IT6 = [host(s, i) for n, s, i in STATIC if n.endswith("IT-PC")]


def allocate():
    rows = []
    for r in vlsm.allocate():
        sid, rtr, iface, pool = SUBNETS[(r["site"], r["name"])]
        n = net(sid)
        wan = r["site"] == "WAN"
        rows.append(dict(site=r["site"], name=r["name"], hosts=r["hosts"], ipv4=r["cidr"], sid=sid, prefix=up(n),
                         router=rtr, iface=iface, pool=pool,
                         gua=up(host(sid, "2" if wan else "1")), lla="FE80::2" if wan else "FE80::1",
                         isp_gua=up(host(sid, "1")) if wan else "", isp_if=ISP_IF.get(sid, "") if wan else "",
                         assign="static ::1 / ::2" if wan else "stateful DHCPv6"))
    nets = [ipa.ip_network(r["prefix"]) for r in rows]
    for i, a in enumerate(nets):
        assert a.subnet_of(BASE), a
        for b in nets[i + 1:]:
            assert not a.overlaps(b), (a, b)
    for site, s in SUMMARY.items():   # every site LAN sits inside its summary
        for r in rows:
            if r["site"] == site:
                assert ipa.ip_network(r["prefix"]).subnet_of(ipa.ip_network(s)), (r["prefix"], s)
    for name, sid, iid in STATIC:
        assert host(sid, iid) in net(sid), name
    return rows


ROWS = allocate()


def cfg_router(rtr):
    mine = [r for r in ROWS if r["router"] == rtr]
    lan = [r for r in mine if r["pool"]]
    wan = next(r for r in mine if r["site"] == "WAN")
    out = [f"! ===== {rtr} =====", "enable", "configure terminal", "ipv6 unicast-routing"]
    if rtr == "R-CLARK":
        out += ["ipv6 router rip RIPNG", " exit"]
    if rtr == "R-DAVAO":
        out += ["ipv6 router eigrp 100", f" eigrp router-id {EIGRP_ID[rtr]}", " no shutdown", " exit"]
    for r in lan:
        out += [f"ipv6 dhcp pool {r['pool']}", f" address prefix {r['prefix']}", f" dns-server {up(DNS6)}",
                f" domain-name {DOMAIN}", " exit"]
    proto = {"R-CLARK": " ipv6 rip RIPNG enable", "R-DAVAO": " ipv6 eigrp 100"}.get(rtr)
    out += [f"interface {wan['iface']}", f" ipv6 address {wan['gua']}/64", f" ipv6 address {wan['lla']} link-local"]
    out += [proto] if proto else []
    out += [" exit"]
    for r in lan:
        out += [f"interface {r['iface']}", f" ipv6 address {r['gua']}/64", f" ipv6 address {r['lla']} link-local",
                f" ipv6 dhcp server {r['pool']}", " ipv6 nd managed-config-flag"]
        out += [proto] if proto else []
        out += [" exit"]
    if rtr == "R-DAVAO":   # LAN ports: no EIGRP hellos toward PCs (same as IPv4 router eigrp 100)
        out += ["ipv6 router eigrp 100"] + [f" passive-interface {r['iface']}" for r in lan] + [" exit"]
    if rtr == "R-CEBU":
        out += ["! default static route to the ISP", f"ipv6 route ::/0 {wan['isp_gua']}"]
    if rtr in FLOAT_AD:
        out += [f"! floating static default: AD {FLOAT_AD[rtr]}, used only if the learned ::/0 is missing",
                f"ipv6 route ::/0 {wan['isp_gua']} {FLOAT_AD[rtr]}"]
    out += ["end", "copy running-config startup-config", ""]
    return out


def cfg_isp():
    out = ["! ===== ISP-CEBU =====", "enable", "configure terminal", "ipv6 unicast-routing",
           "ipv6 router rip RIPNG", " exit",
           "ipv6 router eigrp 100", f" eigrp router-id {EIGRP_ID['ISP-CEBU']}", " no shutdown", " exit"]
    proto = {"2": [" ipv6 rip RIPNG enable", " ipv6 rip RIPNG default-information originate"],
             "3": [" ipv6 eigrp 100"]}
    for r in (r for r in ROWS if r["site"] == "WAN"):
        out += [f"interface {r['isp_if']}", f" ipv6 address {r['isp_gua']}/64", " ipv6 address FE80::1 link-local"]
        out += proto.get(r["sid"], [])
        out += [" exit"]
    hq = next(r for r in ROWS if r["sid"] == "1")
    wan = {r["router"]: r for r in ROWS if r["site"] == "WAN"}
    out += ["interface Loopback0", f" ipv6 address {up(INTERNET)}", " exit",
            "! standard static route: HQ summary", f"ipv6 route {up(SUMMARY['Cebu HQ'])} {hq['gua']}",
            "! default route to the stand-in Internet (sent to Clark by RIPng, to Davao by redistribution)",
            "ipv6 route ::/0 Loopback0",
            "! floating statics back to the branch LANs, used only if RIPng / EIGRP routes are missing"]
    out += [f"ipv6 route {r['prefix']} {wan[r['router']]['gua']} {FLOAT_AD[r['router']]}"
            for r in ROWS if r["router"] in FLOAT_AD and r["pool"]]
    out += [
            "! redistribution (IPv6 needs 'connected' listed: it is not carried along as in IPv4)",
            "ipv6 router rip RIPNG", f" redistribute static metric {RIP_METRIC}",
            f" redistribute eigrp 100 metric {RIP_METRIC}", f" redistribute connected metric {RIP_METRIC}", " exit",
            "ipv6 router eigrp 100", f" redistribute static metric {EIGRP_METRIC}",
            f" redistribute rip RIPNG metric {EIGRP_METRIC}", f" redistribute connected metric {EIGRP_METRIC}", " exit",
            "end", "copy running-config startup-config", ""]
    return out


def header():
    lines = ["! Tulay Contact Solutions - IPv6 dual stack + stateful DHCPv6 (paste AFTER IPv4 works, BEFORE ACLs)",
             "! Console: cisco, then enable / cisco. 'Destination filename [startup-config]?' -> press Enter.",
             f"! Prefix {up(BASE)} (documentation range). One /64 per LAN and link; IDs: HQ 10-12, Clark 20-21,",
             "! Davao 30-31, WAN 1-3. Gateway = ::1 and FE80::1 on every LAN; WAN: ISP ::1 / FE80::1, site ::2 / FE80::2.",
             "! Hosts: RA M flag = 1 -> PCs take address + DNS from the router's DHCPv6 pool (stateful DHCPv6).",
             "! (PT 9 has no 'ipv6 nd prefix ... no-autoconfig'; M = 1 alone is enough, measured.)",
             "!",
             "! PCs and laptops: IPv6 Configuration = Automatic, IPv6 gateway FE80::1 (PT takes none from the RA),",
             "!   then Command Prompt: ipv6config /renew  (measured: without it PT never sends the DHCPv6 request).",
             "! Static IPv6 hosts (IPv6 Configuration = Static, gateway FE80::1, DNS " + up(DNS6) + "):"]
    for n, sid, iid in STATIC:
        lines.append(f"!   {n:10} {up(host(sid, iid))}/64")
    lines += ["!   SRV-2      no IPv6 (call recordings stay IPv4-only, behind ACLs 101-103)",
              f"! SRV-1 DNS: add AAAA record www.{DOMAIN} -> {up(DNS6)}",
              "!",
              "! Check: show ipv6 interface brief | show ipv6 route | show ipv6 dhcp pool | show ipv6 dhcp binding",
              "!        PC: ipconfig /all, ping " + up(DNS6) + ", ping " + str(INTERNET.ip).upper(), ""]
    return lines


def acl_file():
    out = ["! Tulay Contact Solutions - IPv6 ACLs (paste AFTER IPv6 pings work). Mirror of Tulay_ACL.txt:",
           "! without them, IPv4 objectives 1, 3 and 4 could be bypassed over IPv6. Objective 2 needs none:",
           "! SRV-2 has no IPv6 address. All filters inbound, as in IPv4.", ""]
    srv1 = up(DNS6)
    for rtr in ("R-CEBU", "R-CLARK", "R-DAVAO", "ISP-CEBU"):
        out += [f"! ===== {rtr} =====", "enable", "configure terminal", "! --- Objective 1: only the IT workstations may SSH ---",
                "ipv6 access-list SSH-IT6"] + [f" permit ipv6 host {up(a)} any" for a in IT6] + [
                " exit", "line vty 0 15", " ipv6 access-class SSH-IT6 in", " exit"]
        if rtr == "R-CEBU":
            ops = next(r for r in ROWS if r["sid"] == "11")
            out += ["! --- Objective 4: OPERATIONS LAN, no FTP to SRV-1; web and DNS allowed ---",
                    "ipv6 access-list OPS6", f" deny tcp {ops['prefix']} host {srv1} eq 21", " permit ipv6 any any", " exit",
                    f"interface {ops['iface']}", " ipv6 traffic-filter OPS6 in", " exit"]
        if rtr in ("R-CLARK", "R-DAVAO"):
            ag = next(r for r in ROWS if r["router"] == rtr and r["name"] == "AGENTS LAN")
            st = next(r for r in ROWS if r["router"] == rtr and r["name"] == "STAFF LAN")
            out += ["! --- Objectives 3 + 4: AGENTS, no STAFF LAN, no FTP to SRV-1; web and DNS allowed ---",
                    "ipv6 access-list AGENTS6", f" deny ipv6 {ag['prefix']} {st['prefix']}",
                    f" deny tcp {ag['prefix']} host {srv1} eq 21", " permit ipv6 any any", " exit",
                    f"interface {ag['iface']}", " ipv6 traffic-filter AGENTS6 in", " exit"]
        out += ["end", "copy running-config startup-config", ""]
    return out


def main():
    with open(os.path.join(ROOT, "plans", "ipv6_plan.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(ROWS[0].keys()))
        wr.writeheader()
        wr.writerows(ROWS)
    cfg = header()
    for rtr in ("R-CEBU", "R-CLARK", "R-DAVAO"):
        cfg += cfg_router(rtr)
    cfg += cfg_isp()
    with open(os.path.join(ROOT, "pt", "Tulay_IPv6.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(cfg) + "\n")
    with open(os.path.join(ROOT, "pt", "Tulay_IPv6_ACL.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(acl_file()) + "\n")
    for r in ROWS:
        print(f"{r['site']:8} {r['name']:32} {r['prefix']:24} {r['gua']:24} {r['lla']:8} {r['pool']}")
    print("summaries:", SUMMARY, "| static:", [(n, up(host(s, i))) for n, s, i in STATIC])


if __name__ == "__main__":
    main()
