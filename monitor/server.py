#!/usr/bin/env python3
"""
server.py — Máy chủ web theo dõi hệ thống phòng thủ DDoS SDN/P4.
Hai chế độ, KHÔNG cần Mininet/root, chỉ dùng Python chuẩn:

  (A) PHÁT LẠI dữ liệu đã ghi (chạy ở bất kỳ máy nào — demo không cần Mininet):
        python3 monitor/server.py --data-dir results --port 8080
      -> dashboard hiện danh sách các run đã ghi (results/*/realtime.csv) để chọn & phát lại.

  (B) TRỰC TIẾP (khi có controller đang chạy & ghi realtime.csv):
        python3 monitor/server.py --csv logs/realtime.csv --port 8080

Có thể bật cả hai: --data-dir results --csv logs/realtime.csv
Mở: http://localhost:8080   (từ xa: ssh -L 8080:localhost:8080 user@host)
"""
import argparse, csv, json, os, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# --- Điều khiển tấn công: ghi lệnh ra logs/attack_cmd.json cho attack_agent đọc ---
_LOCK = threading.Lock()
LAST_CMD = {"seq": 0, "type": None, "target": "all"}
ATTACK_TYPES = ("syn", "ack", "fin", "rst", "udp", "icmp", "http", "slow")

def write_attack_cmd(cmd):
    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
    path = os.path.join(ROOT, "logs", "attack_cmd.json")
    with _LOCK:
        LAST_CMD["seq"] += 1
        cmd = dict(cmd); cmd["seq"] = LAST_CMD["seq"]; cmd["ts"] = time.time()
        LAST_CMD.update({k: cmd.get(k) for k in ("seq", "type", "target")})
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(cmd, f)
        os.replace(tmp, path)
    return cmd

def read_csv_rows(path, limit=None):
    with open(path, "r", newline="") as f:
        lines = f.readlines()
    if len(lines) < 2:
        return []
    header = next(csv.reader([lines[0]]))
    rows = []
    for ln in lines[1:]:
        if not ln.strip():
            continue
        vals = next(csv.reader([ln]))
        if len(vals) == len(header):
            rows.append(dict(zip(header, vals)))
    return rows[-limit:] if limit else rows

def fill_lsr(rows, probe_path, window_s=5.0, sla_ms=1000.0):
    """Điền lsr_recent từ probe.csv khi controller không ghi (B0-B2 không bật
    --feedback). Cùng định nghĩa với ProbeFeedback trong controller/detector.py."""
    if not os.path.exists(probe_path):
        return rows
    pts = []
    for p in read_csv_rows(probe_path):
        try:
            pts.append((float(p["wall"]), p["ok"] == "1" and float(p["latency_ms"]) <= sla_ms))
        except (KeyError, ValueError):
            continue
    for r in rows:
        if r.get("lsr_recent") or not r.get("wall"):
            continue
        w = float(r["wall"])
        ok = [o for t, o in pts if 0 <= w - t <= window_s]
        if ok:
            r["lsr_recent"] = str(round(sum(ok) / len(ok), 3))
    return rows

def probe_for(csv_path):
    """probe.csv cạnh realtime.csv (run đã ghi); run đang chạy thì ở <repo>/logs/."""
    d = os.path.dirname(os.path.realpath(csv_path))
    p = os.path.join(d, "probe.csv")
    while not os.path.exists(p) and os.path.dirname(d) != d:
        d = os.path.dirname(d)
        p = os.path.join(d, "logs", "probe.csv")
    return p

def tail_status(path):
    if not path or not os.path.exists(path):
        return {"ready": False, "reason": "chưa thấy file log trực tiếp"}
    rows = fill_lsr(read_csv_rows(path, limit=90), probe_for(path))
    return {"ready": bool(rows), "rows": rows, "latest": rows[-1] if rows else None}

def list_runs(data_dir):
    out = []
    if not data_dir or not os.path.isdir(data_dir):
        return out
    for root, _dirs, files in os.walk(data_dir):
        if "realtime.csv" in files:
            rel = os.path.relpath(root, data_dir)
            base = os.path.basename(root)              # vd S3_B3_seed13
            parts = base.split("_")
            scen = parts[0] if parts else base
            bl = next((p for p in parts if p.startswith("B") and p[1:].isdigit()), "")
            seed = next((p for p in parts if p.startswith("seed")), "")
            try:
                n = sum(1 for _ in open(os.path.join(root, "realtime.csv"))) - 1
            except Exception:
                n = 0
            out.append({"name": rel, "scenario": scen, "baseline": bl, "seed": seed, "rows": max(0, n)})
    out.sort(key=lambda r: (r["scenario"], r["baseline"], r["seed"]))
    return out

def safe_run_csv(data_dir, name):
    if not data_dir or not name:
        return None
    p = os.path.realpath(os.path.join(data_dir, name, "realtime.csv"))
    if not p.startswith(os.path.realpath(data_dir) + os.sep):
        return None
    return p if os.path.exists(p) else None

def read_baseline():
    """Doc baseline hien tai (b0/b1/b2/b3) tu logs/baseline_cmd; mac dinh b3."""
    cf = os.path.join(os.path.dirname(HERE), "logs", "baseline_cmd")
    try:
        bl = open(cf).read().strip().lower()
        return bl if bl in ("b0", "b1", "b2", "b3") else "b3"
    except OSError:
        return "b3"


def read_packets():
    """Doc logs/packets.json do traffic/pkt_tap.py ghi (goi tin that tu tcpdump)."""
    p = os.path.join(os.path.dirname(HERE), "logs", "packets.json")
    try:
        with open(p) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"iface": None, "pkts": []}


class H(BaseHTTPRequestHandler):
    csv_path = None
    data_dir = None
    enable_attack = False
    server_ip = "10.0.0.100"
    def _send(self, code, body, ctype):
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store"); self.end_headers()
        self.wfile.write(body if isinstance(body, bytes) else body.encode("utf-8"))
    def _json(self, obj): self._send(200, json.dumps(obj), "application/json")
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path == "/api/status":
            self._json(tail_status(self.csv_path))
        elif u.path == "/api/runs":
            self._json({"runs": list_runs(self.data_dir), "live": bool(self.csv_path)})
        elif u.path == "/api/run":
            p = safe_run_csv(self.data_dir, (q.get("name") or [""])[0])
            if not p: self._json({"ok": False, "reason": "run không hợp lệ"}); return
            self._json({"ok": True, "rows": fill_lsr(read_csv_rows(p), os.path.join(os.path.dirname(p), "probe.csv"))})
        elif u.path == "/api/mode":
            self._json({"live": bool(self.csv_path), "attack": bool(self.enable_attack and self.csv_path),
                        "server_ip": self.server_ip, "baseline": read_baseline()})
        elif u.path == "/api/attack_state":
            self._json(LAST_CMD)
        elif u.path == "/api/packets":
            self._json(read_packets())
        elif u.path in ("/", "/index.html", "/dashboard"):
            try:
                with open(os.path.join(HERE, "dashboard.html"), "rb") as f:
                    self._send(200, f.read(), "text/html; charset=utf-8")
            except FileNotFoundError:
                self._send(404, "dashboard.html không thấy cạnh server.py", "text/plain; charset=utf-8")
        else:
            self._send(404, "not found", "text/plain")
    def do_POST(self):
        u = urlparse(self.path)
        if not (self.enable_attack and self.csv_path):
            self._json({"ok": False, "reason": "điều khiển tấn công đang tắt"}); return
        try:
            n = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            body = {}
        if u.path == "/api/attack":
            t = body.get("type")
            if t not in ATTACK_TYPES:
                self._json({"ok": False, "reason": "type không hợp lệ"}); return
            cmd = write_attack_cmd({"type": t, "target": body.get("target", "all"),
                "pps": int(body.get("pps", 2000)), "mbps": int(body.get("mbps", 8)),
                "conc": int(body.get("conc", 200)), "duration": int(body.get("duration", 120)),
                "spoof": bool(body.get("spoof", False))})
            self._json({"ok": True, "cmd": cmd})
        elif u.path == "/api/stop":
            self._json({"ok": True, "cmd": write_attack_cmd({"type": "stop", "target": "all"})})
        elif u.path == "/api/baseline":
            m = str(body.get("mode", "")).lower()
            if m in ("b0", "b1", "b2", "b3"):
                cf = os.path.join(os.path.dirname(HERE), "logs", "baseline_cmd")
                os.makedirs(os.path.dirname(cf), exist_ok=True)
                open(cf, "w").write(m)
                self._json({"ok": True, "baseline": m})
            else:
                self._json({"ok": False, "reason": "mode phải là b0/b1/b2/b3"})
        else:
            self._json({"ok": False, "reason": "not found"})
    def log_message(self, *a): pass

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=None, help="thư mục chứa các run đã ghi (vd results)")
    ap.add_argument("--csv", default=None, help="realtime.csv trực tiếp (chế độ live)")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--enable-attack", action="store_true",
                    help="bật điều khiển tấn công từ dashboard (chỉ ở chế độ --csv/live)")
    ap.add_argument("--server-ip", default="10.0.0.100")
    args = ap.parse_args()
    if not args.data_dir and not args.csv:
        args.data_dir = "results"   # mặc định: phát lại
    H.csv_path = args.csv; H.data_dir = args.data_dir
    H.enable_attack = args.enable_attack; H.server_ip = args.server_ip
    print("== Dashboard theo dõi DDoS ==")
    if args.data_dir: print("   phát lại: %s (%d run)" % (os.path.abspath(args.data_dir), len(list_runs(args.data_dir))))
    if args.csv:      print("   trực tiếp: %s" % os.path.abspath(args.csv))
    if args.enable_attack and args.csv: print("   điều khiển tấn công: BẬT")
    print("   mở      : http://localhost:%d  (Ctrl+C để dừng)" % args.port)
    ThreadingHTTPServer((args.host, args.port), H).serve_forever()

if __name__ == "__main__":
    main()
