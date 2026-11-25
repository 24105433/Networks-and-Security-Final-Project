"""ACLs for Tulay Contact Solutions (course style: extended near the source, standard for VTY
access-class, remarks, `no access-list` before re-pasting). Writes pt/Tulay_ACL.txt and prints a
simulated test matrix (every packet, and its reply, run through every ACL on its path).

Objectives
 1. Only the IT workstations may SSH (manage) any router.            std 10, access-class, all 4 routers
 2. Among wired routed subnets, only QA-PC, REC-PC and IT-PC may reach SRV-2 (call recordings).   ext 101/102/103 inbound at R-CEBU
 3. Branch agents cannot reach their branch STAFF LAN.                ext 101, R-CLARK / R-DAVAO Gi0/0 in
 4. Agent / operations LANs: no FTP to SRV-1; web and DNS allowed.    ext 101, R-CEBU Gi0/1, branch Gi0/0 in

Every rule is INBOUND. Measured on PT 9.0.1: once an inbound ACL has permitted a packet, the same
router does not apply an outbound ACL to it (an `out` ACL on the server LAN let the OPERATIONS LAN
through). VTY access-class is not affected.
Run: py -I plans/src/acl_gen.py
"""
import ipaddress as ip
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "pt", "Tulay_ACL.txt")

SRV1, SRV2 = "192.168.50.2", "192.168.50.3"
NET = {"SRV": "192.168.50.0/26", "OPS": "192.168.50.64/27", "TRN": "192.168.50.96/27",
       "CLK-AGT": "192.168.50.128/28", "CLK-STF": "192.168.50.144/28",
       "DVO-AGT": "192.168.50.160/28", "DVO-STF": "192.168.50.176/28"}
SITE = {"SRV": "R-CEBU", "OPS": "R-CEBU", "TRN": "R-CEBU", "CLK-AGT": "R-CLARK", "CLK-STF": "R-CLARK",
        "DVO-AGT": "R-DAVAO", "DVO-STF": "R-DAVAO"}
STATIC = {   # hosts the ACLs name get fixed addresses, outside every DHCP range: (ip, prefix, gateway)
    "QA-PC": ("192.168.50.66", 27, "192.168.50.65"),
    "REC-PC": ("192.168.50.67", 27, "192.168.50.65"),
    "IT-PC": ("192.168.50.98", 27, "192.168.50.97"),
    "CLK-IT-PC": ("192.168.50.158", 28, "192.168.50.145"),
    "DVO-IT-PC": ("192.168.50.190", 28, "192.168.50.177"),
}
IT_HOSTS = ["IT-PC", "CLK-IT-PC", "DVO-IT-PC"]


def net(key):
    n = ip.ip_network(NET[key])
    return f"{n.network_address} {n.hostmask}"


def h(name):
    return STATIC[name][0]


# ------------------------------------------------------------------ ACL bodies (also fed to the simulator)
# entry: (action, proto, src, dst, port)   src/dst: "any" | "host a.b.c.d" | "a.b.c.d wildcard"
ANY = ("permit", "ip", "any", "any", None)
ACL10 = [("permit", None, f"host {h(n)}", None, None) for n in IT_HOSTS]       # standard


def ftp_web_dns(src):
    return [("deny", "tcp", src, f"host {SRV1}", 21), ("permit", "tcp", src, f"host {SRV1}", 80),
            ("permit", "udp", src, f"host {SRV1}", 53)]


ACL = {   # (router, interface): (number, remark, entries)
    ("R-CEBU", "GigabitEthernet0/1"): (101, "Obj 2+4: OPERATIONS LAN, SRV-2 only for QA-PC and REC-PC; no FTP to SRV-1",
                                       [("permit", "ip", f"host {h('QA-PC')}", f"host {SRV2}", None),
                                        ("permit", "ip", f"host {h('REC-PC')}", f"host {SRV2}", None),
                                        ("deny", "ip", net("OPS"), f"host {SRV2}", None)] +
                                       ftp_web_dns(net("OPS")) + [ANY]),
    ("R-CEBU", "GigabitEthernet0/2"): (102, "Obj 2: TRAINING and OFFICES LAN, SRV-2 only for IT-PC",
                                       [("permit", "ip", f"host {h('IT-PC')}", f"host {SRV2}", None),
                                        ("deny", "ip", net("TRN"), f"host {SRV2}", None), ANY]),
    ("R-CEBU", "Serial0/0/0"): (103, "Obj 2: no other site may reach SRV-2",
                                [("deny", "ip", "any", f"host {SRV2}", None), ANY]),
    ("R-CLARK", "GigabitEthernet0/0"): (101, "Obj 3+4: AGENTS, no STAFF LAN, no FTP to SRV-1; web and DNS allowed",
                                        [("deny", "ip", net("CLK-AGT"), net("CLK-STF"), None)] +
                                        ftp_web_dns(net("CLK-AGT")) + [ANY]),
    ("R-DAVAO", "GigabitEthernet0/0"): (101, "Obj 3+4: AGENTS, no STAFF LAN, no FTP to SRV-1; web and DNS allowed",
                                        [("deny", "ip", net("DVO-AGT"), net("DVO-STF"), None)] +
                                        ftp_web_dns(net("DVO-AGT")) + [ANY]),
}


def fmt(e, std=False):
    act, proto, src, dst, port = e
    if std:
        return f"{act} {src}"
    return f"{act} {proto} {src} {dst}" + (f" eq {port}" if port else "")


def vty_block():
    return (["no access-list 10", "access-list 10 remark Obj 1: only the IT workstations may SSH this router"] +
            [f"access-list 10 {fmt(e, std=True)}" for e in ACL10] + ["line vty 0 15", " access-class 10 in", " exit"])


def router_block(rtr):
    lines = []
    if rtr in ("R-CLARK", "R-DAVAO"):
        it = "CLK-IT-PC" if rtr == "R-CLARK" else "DVO-IT-PC"
        lines += ["! --- keep the IT PC's fixed address out of the DHCP pool ---", f"ip dhcp excluded-address {h(it)}"]
    lines += ["! --- Objective 1 ---"] + vty_block()
    for (r, iface), (num, remark, entries) in ACL.items():
        if r != rtr:
            continue
        lines += [f"! --- ACL {num}, {iface} inbound ---", f"no access-list {num}", f"access-list {num} remark {remark}"]
        lines += [f"access-list {num} {fmt(e)}" for e in entries]
        # rebind: PT 9 sometimes keeps an interface tied to a deleted copy of the ACL
        lines += [f"interface {iface}", f" no ip access-group {num} in", f" ip access-group {num} in", " exit"]
    return lines


def write_file():
    L = ["! Tulay Contact Solutions - ACLs (paste AFTER connectivity is verified)",
         "! Console: cisco, then enable / cisco. 'Destination filename [startup-config]?' -> press Enter.",
         "!",
         "! Objectives",
         "!  1. Only the IT workstations may SSH (manage) any router.",
         "!  2. Among wired routed subnets, only QA-PC, REC-PC and IT-PC may reach SRV-2 (call recordings).",
         "!     (Wi-Fi laptops share SRV-2's /26, so no router ACL sees their traffic: see the Wi-Fi note below.)",
         "!  3. Branch agents cannot reach their branch STAFF LAN (HR, site lead).",
         "!  4. Agent / operations LANs: no FTP to SRV-1; web and DNS stay open.",
         "!",
         "! ACL 10  standard, VTY access-class, every router",
         "! ACL 101 extended, OPERATIONS / AGENTS LAN inbound (R-CEBU Gi0/1, R-CLARK Gi0/0, R-DAVAO Gi0/0)",
         "! ACL 102 extended, TRAINING and OFFICES LAN inbound (R-CEBU Gi0/2)",
         "! ACL 103 extended, WAN inbound (R-CEBU Se0/0/0): the branches",
         "! All inbound: PT 9 skips an 'out' ACL on a router that already permitted the packet 'in'.",
         "! Wi-Fi laptops share the server LAN, so no router ACL can filter them (same subnet).",
         "! Check each rule in Simulation mode (the event list names the ACL line that matched).",
         "! If a rule does nothing, re-enter on that interface: no ip access-group N in / ip access-group N in.",
         "!",
         "! Hosts named by the ACLs get FIXED addresses first (Desktop > IP Configuration > Static, DNS 192.168.50.2),",
         "! then power the PC off and on (Physical tab) so PT really uses the new address:"]
    for n, (a, p, gw) in STATIC.items():
        L.append(f"!   {n:10} {a:15} {str(ip.ip_network(f'0.0.0.0/{p}').netmask):16} gateway {gw}")
    L.append("!")
    for rtr in ("R-CEBU", "R-CLARK", "R-DAVAO", "ISP-CEBU"):
        L += [f"! ===== {rtr} =====", "enable", "configure terminal"] + router_block(rtr) + \
             ["end", "copy running-config startup-config", ""]
    with open(OUT, "w", encoding="utf-8", newline="\r\n") as f:
        f.write("\n".join(L) + "\n")


# ------------------------------------------------------------------ simulator
def match_addr(spec, addr):
    if spec == "any":
        return True
    if spec.startswith("host "):
        return addr == spec[5:]
    a, w = spec.split()
    wild = int(ip.ip_address(w))
    return int(ip.ip_address(addr)) & ~wild == int(ip.ip_address(a)) & ~wild


def evaluate(entries, pkt, std=False):
    src, dst, proto, port = pkt
    for act, p, s, d, pt in entries:
        if std:
            if match_addr(s, src):
                return act
        elif p in ("ip", proto) and match_addr(s, src) and match_addr(d, dst) and (pt is None or pt == port):
            return act
    return "deny"   # implicit deny


LAN_IF = {"OPS": "GigabitEthernet0/1", "TRN": "GigabitEthernet0/2", "SRV": "GigabitEthernet0/0",
          "CLK-AGT": "GigabitEthernet0/0", "CLK-STF": "GigabitEthernet0/1",
          "DVO-AGT": "GigabitEthernet0/0", "DVO-STF": "GigabitEthernet0/1"}
ROUTER_IPS = {"192.168.50.97": "R-CEBU", "192.168.50.145": "R-CLARK", "192.168.50.161": "R-DAVAO",
              "192.168.50.193": "ISP-CEBU"}


def lan_of(addr):
    return next(k for k, n in NET.items() if ip.ip_address(addr) in ip.ip_network(n))


def inbound_hits(src, dst, proto, port, dst_router):
    """Inbound ACLs a packet meets: its own LAN's port, then R-CEBU's WAN port if it crosses into HQ."""
    sl = lan_of(src)
    hops = [(SITE[sl], LAN_IF[sl])]
    if dst_router == "R-CEBU" and SITE[sl] != "R-CEBU":
        hops.append(("R-CEBU", "Serial0/0/0"))
    for hop in hops:
        if hop in ACL:
            num, _, entries = ACL[hop]
            if evaluate(entries, (src, dst, proto, port)) == "deny":
                return f"{num} in on {hop[0]} {hop[1]}"
    return None


def simulate(src, dst, proto, port, ssh=False):
    dst_router = ROUTER_IPS.get(dst) or SITE[lan_of(dst)]
    hit = inbound_hits(src, dst, proto, port, dst_router)
    if hit:
        return "deny", hit
    if ssh:
        ok = evaluate(ACL10, (src, dst, None, None), std=True) == "permit"
        return ("permit" if ok else "deny"), f"access-class 10 on {dst_router}" + ("" if ok else " (refused)")
    if proto == "icmp":   # the echo reply has to come back
        hit = inbound_hits(dst, src, proto, None, SITE[lan_of(src)])
        if hit:
            return "deny", "reply: " + hit
    return "permit", "-"


AG1, CAG1, DAG1, HR = "192.168.50.73", "192.168.50.134", "192.168.50.170", "192.168.50.118"
TESTS = [   # (objective, from, from ip, to, proto, port, ssh?, expected)
    ("1", "IT-PC", h("IT-PC"), "192.168.50.97", "tcp", 22, True, "permit"),
    ("1", "CLK-IT-PC", h("CLK-IT-PC"), "192.168.50.145", "tcp", 22, True, "permit"),
    ("1", "HR-PC", HR, "192.168.50.97", "tcp", 22, True, "deny"),
    ("1", "DVO-AGENT-PC1", DAG1, "192.168.50.161", "tcp", 22, True, "deny"),
    ("2", "QA-PC", h("QA-PC"), SRV2, "icmp", None, False, "permit"),
    ("2", "REC-PC", h("REC-PC"), SRV2, "icmp", None, False, "permit"),
    ("2", "IT-PC", h("IT-PC"), SRV2, "icmp", None, False, "permit"),
    ("2", "AGENT-PC1", AG1, SRV2, "icmp", None, False, "deny"),
    ("2", "TRAINEE-PC1", "192.168.50.110", SRV2, "icmp", None, False, "deny"),
    ("2", "CLK-LEAD-PC", "192.168.50.146", SRV2, "icmp", None, False, "deny"),
    ("2", "DVO-IT-PC", h("DVO-IT-PC"), SRV2, "icmp", None, False, "deny"),
    ("3", "CLK-AGENT-PC1", CAG1, "192.168.50.146", "icmp", None, False, "deny"),
    ("3", "DVO-AGENT-PC1", DAG1, "192.168.50.181", "icmp", None, False, "deny"),
    ("3", "CLK-AGENT-PC1 to HQ", CAG1, HR, "icmp", None, False, "permit"),
    ("4", "AGENT-PC1 FTP", AG1, SRV1, "tcp", 21, False, "deny"),
    ("4", "CLK-AGENT-PC1 FTP", CAG1, SRV1, "tcp", 21, False, "deny"),
    ("4", "AGENT-PC1 web", AG1, SRV1, "tcp", 80, False, "permit"),
    ("4", "DVO-AGENT-PC1 DNS", DAG1, SRV1, "udp", 53, False, "permit"),
    ("4", "HR-PC FTP", HR, SRV1, "tcp", 21, False, "permit"),
    ("-", "AGENT-PC1 ping SRV-1", AG1, SRV1, "icmp", None, False, "permit"),
    ("-", "DVO-AGENT ping CLK-AGENT", DAG1, CAG1, "icmp", None, False, "permit"),
]


def main():
    write_file()
    print("wrote", OUT)
    bad = 0
    print(f"{'obj':3} {'test':25} {'to':15} {'svc':6} {'expect':7} {'sim':7} hit")
    for obj, name, src, dst, proto, port, ssh, exp in TESTS:
        res, why = simulate(src, dst, proto, port, ssh)
        bad += res != exp
        svc = "ssh" if ssh else (f"{proto}/{port}" if port else proto)
        print(f"{obj:3} {name:25} {dst:15} {svc:6} {exp:7} {res:7} {why}{'' if res == exp else '  <-- MISMATCH'}")
    print("all tests match" if not bad else f"{bad} MISMATCH(ES)")


if __name__ == "__main__":
    main()
