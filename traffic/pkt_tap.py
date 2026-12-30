#!/usr/bin/env python3
"""pkt_tap.py — Bat goi THAT bang tcpdump tren 1 interface cua switch, phan tich
ngan gon roi ghi ra logs/packets.json (vong 150 goi gan nhat) de dashboard hien
nhu Wireshark thu nho.

Dung:
  sudo python3 traffic/pkt_tap.py --iface s1-eth1 --out logs/packets.json

Mac dinh bat tren s1-eth1 (cong noi toi web victim srv). Khi tan cong -> thay o at
goi SYN toi :80; khi defense chan -> goi SYN toi server giam han.
"""
import argparse
import collections
import json
import os
import re
import subprocess
import sys
import time

# vi du dong tcpdump -ln -tt -n:
#  1798595000.123456 IP 10.0.0.50.4455 > 10.0.0.100.80: Flags [S], seq 1, length 0
#  1798595000.200000 IP 10.0.0.50 > 10.0.0.100: ICMP echo request, id 1, length 64
RE_IP = re.compile(
    r"^(?P<t>\d+\.\d+)\s+IP6?\s+(?P<src>\S+?)\s+>\s+(?P<dst>\S+?):\s+(?P<rest>.*)$")
RE_LEN = re.compile(r"length (\d+)")
RE_FLAGS = re.compile(r"Flags \[([^\]]*)\]")


def parse(line):
    m = RE_IP.match(line.strip())
    if not m:
        return None
    rest = m.group("rest")
    proto, info = "IP", ""
    fl = RE_FLAGS.search(rest)
    if fl:
        proto = "TCP"
        info = "[" + fl.group(1) + "]"      # S, S., ., P., F., R. ...
    elif rest.startswith("UDP"):
        proto = "UDP"
    elif "ICMP" in rest:
        proto = "ICMP"
        info = rest.split(",")[0].replace("ICMP", "").strip()
    ln = RE_LEN.search(rest)
    return {
        "t": round(float(m.group("t")), 2),
        "src": m.group("src"),
        "dst": m.group("dst"),
        "proto": proto,
        "info": info,
        "len": int(ln.group(1)) if ln else 0,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iface", default="s1-eth1", help="interface switch de bat (vd s1-eth1 = cong srv)")
    ap.add_argument("--out", default="logs/packets.json")
    ap.add_argument("--keep", type=int, default=150, help="so goi gan nhat giu lai")
    ap.add_argument("--flush", type=float, default=0.4, help="chu ky ghi file (giay)")
    args = ap.parse_args()

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
    buf = collections.deque(maxlen=args.keep)
    cmd = ["tcpdump", "-i", args.iface, "-ln", "-tt", "-n"]
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, bufsize=1)
    except FileNotFoundError:
        sys.stderr.write("[pkt_tap] thieu tcpdump — cai: sudo apt install -y tcpdump\n")
        sys.exit(1)

    last = 0.0
    tmp = args.out + ".tmp"
    try:
        for line in proc.stdout:
            p = parse(line)
            if p:
                buf.append(p)
            now = time.time()
            if now - last >= args.flush:
                last = now
                try:
                    with open(tmp, "w") as f:
                        json.dump({"iface": args.iface, "pkts": list(buf)}, f)
                    os.replace(tmp, args.out)
                except OSError:
                    pass
    except KeyboardInterrupt:
        pass
    finally:
        proc.terminate()


if __name__ == "__main__":
    main()
