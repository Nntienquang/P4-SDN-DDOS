#!/usr/bin/env python3
"""
victim_gateway.py — Mở web victim (srv trong Mininet) bằng trình duyệt của máy thật.

Mỗi kết nối tới 127.0.0.1:<port> được nối tiếp TỪ network namespace của host
'probe' tới 10.0.0.100:80, tức là ĐI QUA switch P4 như một người dùng thật:
khi bị tấn công thì trang cũng chậm/sập theo.

  sudo python3 monitor/victim_gateway.py --port 8088
"""
import argparse
import os
import socket
import socketserver
import subprocess
import threading

ARGS = None


def host_pid(name):
    out = subprocess.run(["pgrep", "-f", "mininet:%s$" % name],
                         capture_output=True, text=True).stdout.split()
    return int(out[0]) if out else None


def pump(src, dst):
    try:
        while True:
            data = src.recv(65536)
            if not data:
                break
            dst.sendall(data)
    except OSError:
        pass
    try:
        dst.shutdown(socket.SHUT_WR)
    except OSError:
        pass


class Handler(socketserver.BaseRequestHandler):
    def fail(self, msg):
        body = ("<meta charset=utf-8><meta http-equiv=refresh content=3>"
                "<h1>Không truy cập được web victim</h1><p>%s</p>" % msg).encode()
        self.request.sendall(b"HTTP/1.1 503 Service Unavailable\r\nContent-Type: text/html\r\n"
                             b"Connection: close\r\nContent-Length: %d\r\n\r\n" % len(body) + body)

    def handle(self):
        pid = ARGS.pid or host_pid("probe")
        if not pid:
            return self.fail("Testbed chưa chạy.")
        try:
            # setns chỉ đổi namespace của thread này; socket tạo ra giữ namespace đó
            with open("/proc/%d/ns/net" % pid) as ns:
                os.setns(ns.fileno(), os.CLONE_NEWNET)
            up = socket.create_connection((ARGS.server, 80), timeout=ARGS.timeout)
        except OSError as e:
            return self.fail("Kết nối qua switch thất bại: %s" % e)
        with up:
            up.settimeout(30)
            t = threading.Thread(target=pump, args=(self.request, up), daemon=True)
            t.start()
            pump(up, self.request)


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8088)
    ap.add_argument("--host", default="127.0.0.1",
                    help="dia chi bind. Mac dinh 127.0.0.1 (chi tunnel). "
                         "De ca nhom Tailscale vao thang: dung IP Tailscale cua server, vd 100.106.11.122")
    ap.add_argument("--server", default="10.0.0.100")
    ap.add_argument("--timeout", type=float, default=5.0)
    ap.add_argument("--pid", type=int, default=None, help="PID của namespace (mặc định: host probe)")
    ARGS = ap.parse_args()
    print("[gateway] http://%s:%d -> probe -> switch -> %s:80" % (ARGS.host, ARGS.port, ARGS.server), flush=True)
    Server((ARGS.host, ARGS.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
