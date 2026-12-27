#!/usr/bin/env python3
"""
server.py — Máy chủ web theo dõi real-time cho hệ thống phòng thủ DDoS SDN/P4.
Đọc THẲNG logs/realtime.csv do controller ghi → phục vụ dashboard + API JSON.
Chỉ dùng thư viện chuẩn Python 3 — KHÔNG cần cài gì trên máy ảo.

Chạy (trên máy ảo, trong thư mục repo, sau khi controller đã chạy):
    python3 monitor/server.py --csv logs/realtime.csv --port 8080
Rồi mở trình duyệt: http://localhost:8080  (từ xa: SSH port-forward, xem hướng dẫn)
"""
import argparse, csv, json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))

def tail_rows(path, n=90):
    """Đọc n dòng cuối của CSV -> list dict. An toàn nếu file chưa có / đang ghi."""
    if not os.path.exists(path):
        return {"ready": False, "reason": "chưa thấy file log — controller đã chạy chưa?", "rows": []}
    try:
        with open(path, "r", newline="") as f:
            lines = f.readlines()
    except Exception as e:
        return {"ready": False, "reason": str(e), "rows": []}
    if len(lines) < 2:
        return {"ready": False, "reason": "log còn trống, đang chờ dữ liệu…", "rows": []}
    header = next(csv.reader([lines[0]]))
    out = []
    for ln in lines[-n:]:
        if not ln.strip() or ln.startswith(header[0] + ","):
            continue
        vals = next(csv.reader([ln]))
        if len(vals) != len(header):
            continue
        out.append(dict(zip(header, vals)))
    return {"ready": bool(out), "rows": out, "latest": out[-1] if out else None}

class H(BaseHTTPRequestHandler):
    csv_path = "logs/realtime.csv"
    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body if isinstance(body, bytes) else body.encode("utf-8"))
    def do_GET(self):
        if self.path.startswith("/api/status"):
            self._send(200, json.dumps(tail_rows(self.csv_path)), "application/json")
        elif self.path in ("/", "/index.html", "/dashboard"):
            try:
                with open(os.path.join(HERE, "dashboard.html"), "rb") as f:
                    self._send(200, f.read(), "text/html; charset=utf-8")
            except FileNotFoundError:
                self._send(404, "dashboard.html không thấy cạnh server.py", "text/plain; charset=utf-8")
        else:
            self._send(404, "not found", "text/plain")
    def log_message(self, *a):  # tắt log ồn
        pass

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="logs/realtime.csv", help="đường dẫn realtime.csv controller ghi")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--host", default="0.0.0.0")
    args = ap.parse_args()
    H.csv_path = args.csv
    print("== Dashboard theo dõi DDoS ==")
    print("   đọc log : %s" % os.path.abspath(args.csv))
    print("   mở      : http://localhost:%d  (Ctrl+C để dừng)" % args.port)
    ThreadingHTTPServer((args.host, args.port), H).serve_forever()

if __name__ == "__main__":
    main()
