"""
attack_agent.py — Tác tử tấn công trên host tấn công (a1/a2) trong Mininet.

Dashboard KHÔNG gọi thẳng vào namespace của host được, nên dùng FILE DÙNG CHUNG:
dashboard/server ghi lệnh vào logs/attack_cmd.json; agent (chạy sẵn trên a1/a2)
đọc file đó và tự chạy traffic/attack_lab.py NGAY TRONG host của mình.
Nhờ mọi tiến trình Mininet chung một hệ thống file nên cách này đơn giản & chắc chắn.

Chạy trên host tấn công (trong mininet CLI), ví dụ:
  mininet> a1 python3 traffic/attack_agent.py --id a1 --server 10.0.0.100 &
  mininet> a2 python3 traffic/attack_agent.py --id a2 --server 10.0.0.100 &

Lệnh (logs/attack_cmd.json), do server ghi:
  {"seq": 3, "target": "all", "type": "syn", "pps": 2000, "mbps": 8,
   "conc": 200, "duration": 120, "spoof": false}
  type="stop" để dừng. target="all" hoặc "a1"/"a2".
"""
import argparse
import json
import os
import signal
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ATTACK = os.path.join(ROOT, "traffic", "attack_lab.py")


class Runner:
    def __init__(self, hid, server):
        self.hid = hid
        self.server = server
        self.proc = None
        self.cur = None

    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                os.killpg(os.getpgid(self.proc.pid), signal.SIGTERM)
            except Exception:
                pass
        self.proc = None
        self.cur = None

    def start(self, cmd):
        self.stop()
        t = cmd.get("type")
        dur = min(600, int(cmd.get("duration", 120)))
        args = [sys.executable, ATTACK, "--type", t, "--server", self.server,
                "--duration", str(dur)]
        if t in ("syn", "ack", "fin", "rst", "icmp"):
            args += ["--pps", str(int(cmd.get("pps", 2000)))]
        elif t == "udp":
            args += ["--mbps", str(int(cmd.get("mbps", 8)))]
        elif t in ("http", "slow"):
            args += ["--conc", str(int(cmd.get("conc", 200)))]
        if cmd.get("spoof"):
            args += ["--spoof"]
        print("[agent %s] CHẠY: %s" % (self.hid, " ".join(args)), flush=True)
        self.proc = subprocess.Popen(args, preexec_fn=os.setsid, cwd=ROOT)
        self.cur = t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True, help="tên host tấn công, vd a1")
    ap.add_argument("--server", required=True)
    ap.add_argument("--cmd", default=os.path.join(ROOT, "logs", "attack_cmd.json"))
    ap.add_argument("--poll", type=float, default=0.5)
    args = ap.parse_args()
    os.makedirs(os.path.dirname(args.cmd), exist_ok=True)
    r = Runner(args.id, args.server)
    last_seq = -1
    print("[agent %s] sẵn sàng, theo dõi %s" % (args.id, args.cmd), flush=True)
    try:
        while True:
            try:
                with open(args.cmd) as f:
                    cmd = json.load(f)
            except Exception:
                time.sleep(args.poll); continue
            seq = cmd.get("seq", 0)
            if seq != last_seq:
                last_seq = seq
                tgt = cmd.get("target", "all")
                if tgt in ("all", args.id):
                    if cmd.get("type") == "stop":
                        print("[agent %s] DỪNG" % args.id, flush=True); r.stop()
                    else:
                        r.start(cmd)
            # tấn công có --duration nên tự kết thúc; agent không cần làm gì thêm
            time.sleep(args.poll)
    except KeyboardInterrupt:
        r.stop()


if __name__ == "__main__":
    main()
