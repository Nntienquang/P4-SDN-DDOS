#!/usr/bin/env python3
"""
measure.py - Công cụ đo lường độ sẵn sàng và độ trễ của Victim Server trong Mininet
Chạy từ một host kiểm thử (ví dụ: h2 hoặc h3) để gửi request thăm dò liên tục.
"""

import sys
import time
import argparse
import csv
from datetime import datetime, timezone
import requests

def run_probe(target_url, output_csv, interval=1.0, duration=None):
    """
    Gửi request định kỳ đến /health và /login, ghi lại độ trễ và tỷ lệ phản hồi.
    """
    health_url = f"{target_url.rstrip('/')}/health"
    login_url = f"{target_url.rstrip('/')}/login"

    print("=" * 60)
    print("BẮT ĐẦU ĐO ĐẠC MÁY CHỦ MỤC TIÊU (PROBING)")
    print(f"Mục tiêu: {target_url}")
    print(f"File kết quả: {output_csv}")
    print(f"Chu kỳ gửi: {interval} giây")
    if duration:
        print(f"Thời gian chạy: {duration} giây")
    print("=" * 60)

    # Mở file CSV để ghi kết quả
    with open(output_csv, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "target", "status_code", "latency_ms", "success", "error"])

    start_time = time.time()
    total_probes = 0
    successful_probes = 0

    try:
        while True:
            current_time = time.time()
            if duration and (current_time - start_time) >= duration:
                break

            iso_now = datetime.now(timezone.utc).isoformat()

            # 1. Thăm dò /health
            for endpoint_name, endpoint_url in [("health", health_url), ("login", login_url)]:
                total_probes += 1
                status_code = 0
                latency_ms = 0.0
                success = False
                error_msg = ""

                t0 = time.time()
                try:
                    resp = requests.get(endpoint_url, timeout=3.0)
                    latency_ms = round((time.time() - t0) * 1000, 2)
                    status_code = resp.status_code
                    if resp.status_code == 200:
                        success = True
                        successful_probes += 1
                    else:
                        error_msg = f"HTTP_{status_code}"
                except requests.exceptions.Timeout:
                    latency_ms = round((time.time() - t0) * 1000, 2)
                    error_msg = "TIMEOUT"
                except requests.exceptions.ConnectionError:
                    latency_ms = round((time.time() - t0) * 1000, 2)
                    error_msg = "CONN_REFUSED"
                except Exception as e:
                    latency_ms = round((time.time() - t0) * 1000, 2)
                    error_msg = str(e).replace(",", ";")

                # Ghi vào CSV
                with open(output_csv, mode="a", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow([iso_now, endpoint_name, status_code, latency_ms, 1 if success else 0, error_msg])

                status_label = f"OK ({latency_ms}ms)" if success else f"FAIL ({error_msg})"
                print(f"[{iso_now[11:19]}] {endpoint_name.upper():<6} -> {status_label}")

            time.sleep(interval)

    except KeyboardInterrupt:
        print("\n[!] Dừng đo đạc bởi người dùng.")

    elapsed = round(time.time() - start_time, 2)
    avail_rate = round((successful_probes / total_probes * 100), 2) if total_probes > 0 else 0.0
    print("=" * 60)
    print(f"KẾT QUẢ ĐO ĐẠC ({elapsed} giây):")
    print(f"- Tổng số mẫu thăm dò: {total_probes}")
    print(f"- Mẫu thành công (HTTP 200): {successful_probes}")
    print(f"- Tỷ lệ sẵn sàng (Availability): {avail_rate}%")
    print(f"- File CSV lưu tại: {output_csv}")
    print("=" * 60)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Đo lường độ sẵn sàng và độ trễ Victim Server trong Mininet")
    parser.add_argument("--target", type=str, default="http://10.0.0.1:8080", help="Địa chỉ Victim Server (mặc định: http://10.0.0.1:8080)")
    parser.add_argument("--output", type=str, default="measurements.csv", help="Tên file CSV lưu kết quả (mặc định: measurements.csv)")
    parser.add_argument("--interval", type=float, default=1.0, help="Khoảng cách giữa các lần thăm dò tính bằng giây (mặc định: 1.0)")
    parser.add_argument("--duration", type=int, default=None, help="Thời gian đo tính bằng giây (để trống để chạy liên tục)")
    args = parser.parse_args()

    run_probe(args.target, args.output, args.interval, args.duration)
