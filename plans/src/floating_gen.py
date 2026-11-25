"""Floating static routes for Tulay (IPv4). Completes the three static types: standard (ISP -> HQ
summary), default (R-CEBU -> ISP) and floating (branch defaults below).

ISP-CEBU sends a default route into RIP and EIGRP (its own default points at Loopback0, the
stand-in Internet). Each branch also has a static default with a HIGHER administrative distance
than the learned one, so it stays out of the table until RIP / EIGRP fails:
  R-CLARK  learns R*   0.0.0.0/0 (AD 120) -> floating static AD 130
  R-DAVAO  learns D*EX 0.0.0.0/0 (AD 170) -> floating static AD 180
IPv6 equivalents live in ipv6_plan.py.

Writes pt/Tulay_Floating_Static.txt; pt_plan.py adds the same lines to new builds.
Run: py -I plans/src/floating_gen.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ISP_HQ, ISP_CLK, ISP_DVO = "192.168.50.193", "192.168.50.197", "192.168.50.201"
AD = {"R-CLARK": 130, "R-DAVAO": 180}

CLI = {
    "ISP-CEBU": ["! default route to the stand-in Internet, sent to both branches",
                 "ip route 0.0.0.0 0.0.0.0 Loopback0",
                 "router rip", " default-information originate", " exit",
                 "! floating statics back to the branch LANs (same ADs), so replies still return if RIP/EIGRP fails",
                 f"ip route 192.168.50.128 255.255.255.240 192.168.50.198 {AD['R-CLARK']}",
                 f"ip route 192.168.50.144 255.255.255.240 192.168.50.198 {AD['R-CLARK']}",
                 f"ip route 192.168.50.160 255.255.255.240 192.168.50.202 {AD['R-DAVAO']}",
                 f"ip route 192.168.50.176 255.255.255.240 192.168.50.202 {AD['R-DAVAO']}"],
    "R-CLARK": ["! floating static default: AD 130 > RIP 120, used only if RIP fails",
                f"ip route 0.0.0.0 0.0.0.0 {ISP_CLK} {AD['R-CLARK']}"],
    "R-DAVAO": ["! floating static default: AD 180 > EIGRP external 170, used only if EIGRP fails",
                f"ip route 0.0.0.0 0.0.0.0 {ISP_DVO} {AD['R-DAVAO']}"],
}


def main():
    out = ["! Tulay Contact Solutions - floating static routes (IPv4). Paste after the base build.",
           "! Console: cisco, then enable / cisco. 'Destination filename [startup-config]?' -> press Enter.",
           "!",
           "! Test on R-DAVAO (measured in PT 9.0.1, Nov 25, 2026):",
           "!   1. show ip route | include 0.0.0.0   -> D*EX 0.0.0.0/0 [170/...]   (learned, floating hidden)",
           "!   2. router eigrp 100 / no network 192.168.50.200 0.0.0.3",
           "!      R-DAVAO: S* 0.0.0.0/0 [180/0] via .201;  ISP-CEBU: S .160/28 and .176/28 [180/0] via .202",
           "!      DVO-AGENT-PC1: ping 192.168.50.2 -> 4/4 replies",
           "!   3. network 192.168.50.200 0.0.0.3 -> D routes return, floating statics hidden again",
           "! R-CLARK: router rip / no network 192.168.50.0, then clear ip route * -> S* 0.0.0.0/0 [130/0]",
           "!   (without clear, PT keeps the RIP routes until the 240 s flush timer). Undo: network 192.168.50.0",
           ""]
    for rtr in ("ISP-CEBU", "R-CLARK", "R-DAVAO"):
        out += [f"! ===== {rtr} =====", "enable", "configure terminal"] + CLI[rtr] + [
            "end", "copy running-config startup-config", ""]
    with open(os.path.join(ROOT, "pt", "Tulay_Floating_Static.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
