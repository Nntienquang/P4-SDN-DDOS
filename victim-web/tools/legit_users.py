#!/usr/bin/env python3
"""
legit_users.py - Kịch bản mô phỏng sinh viên đăng ký học phần (Flash Crowd Traffic Generator)
Chạy từ một host Mininet hợp lệ (ví dụ: h2, h3).
Xử lý chính xác Session Cookie và CSRF Token của Flask-WTF.
"""

import sys
import time
import argparse
import threading
import re
import random
import csv
from datetime import datetime, timezone
import requests

# Biểu thức chính quy bóc tách CSRF token từ HTML
CSRF_REGEX = re.compile(r'name="csrf_token"\s+value="([^"]+)"')
COURSE_ID_REGEX = re.compile(r'name="course_id"\s+value="(\d+)"')

class UserSimulator:
    def __init__(self, target_url, username, password, think_time, log_file, stats_lock, global_stats):
        self.target_url = target_url.rstrip("/")
        self.username = username
        self.password = password
        self.think_time = think_time
        self.log_file = log_file
        self.stats_lock = stats_lock
        self.global_stats = global_stats

    def log_action(self, action, status_code, latency_ms, success, note=""):
        iso_now = datetime.now(timezone.utc).isoformat()
        with self.stats_lock:
            self.global_stats["total_actions"] += 1
            if success:
                self.global_stats["success_actions"] += 1
            else:
                self.global_stats["failed_actions"] += 1

            if self.log_file:
                with open(self.log_file, "a", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow([iso_now, self.username, action, status_code, latency_ms, 1 if success else 0, note])

    def run_session_cycle(self):
        """Mô phỏng một phiên làm việc đầy đủ của sinh viên thật"""
        session = requests.Session()
        session.headers.update({
            "User-Agent": f"Mozilla/5.0 (Mininet-Host; User-{self.username}) LegitStudent/1.0"
        })

        # Bước 1: Truy cập trang đăng nhập để lấy CSRF token
        t0 = time.time()
        try:
            resp = session.get(f"{self.target_url}/login", timeout=5.0)
            lat = round((time.time() - t0) * 1000, 2)
            if resp.status_code != 200:
                self.log_action("GET_LOGIN", resp.status_code, lat, False, "HTTP_NOT_200")
                return
            match = CSRF_REGEX.search(resp.text)
            if not match:
                self.log_action("GET_LOGIN", resp.status_code, lat, False, "NO_CSRF_FOUND")
                return
            csrf_token = match.group(1)
            self.log_action("GET_LOGIN", resp.status_code, lat, True)
        except Exception as e:
            lat = round((time.time() - t0) * 1000, 2)
            self.log_action("GET_LOGIN", 0, lat, False, str(e)[:30])
            return

        # Tạm nghỉ nhẹ giữa thao tác nhập form
        time.sleep(random.uniform(0.2, 0.6))

        # Bước 2: Gửi POST đăng nhập
        t0 = time.time()
        try:
            login_data = {
                "csrf_token": csrf_token,
                "username": self.username,
                "password": self.password
            }
            resp = session.post(f"{self.target_url}/login", data=login_data, timeout=5.0, allow_redirects=True)
            lat = round((time.time() - t0) * 1000, 2)
            if "dashboard" in resp.url or "Xin chào" in resp.text:
                self.log_action("POST_LOGIN", resp.status_code, lat, True)
            else:
                self.log_action("POST_LOGIN", resp.status_code, lat, False, "AUTH_FAILED")
                return
        except Exception as e:
            lat = round((time.time() - t0) * 1000, 2)
            self.log_action("POST_LOGIN", 0, lat, False, str(e)[:30])
            return

        # Nghỉ đọc trang dashboard (Think time)
        time.sleep(self.think_time)

        # Bước 3: Xem dashboard và chọn học phần đăng ký
        t0 = time.time()
        try:
            resp = session.get(f"{self.target_url}/dashboard", timeout=5.0)
            lat = round((time.time() - t0) * 1000, 2)
            csrf_match = CSRF_REGEX.search(resp.text)
            courses = COURSE_ID_REGEX.findall(resp.text)
            if resp.status_code == 200 and csrf_match and courses:
                dash_csrf = csrf_match.group(1)
                selected_course = random.choice(courses)
                self.log_action("VIEW_DASHBOARD", resp.status_code, lat, True)
            else:
                self.log_action("VIEW_DASHBOARD", resp.status_code, lat, False, "CANNOT_PARSE_COURSES")
                return
        except Exception as e:
            lat = round((time.time() - t0) * 1000, 2)
            self.log_action("VIEW_DASHBOARD", 0, lat, False, str(e)[:30])
            return

        # Bước 4: Gửi POST đăng ký học phần
        t0 = time.time()
        try:
            enroll_data = {
                "csrf_token": dash_csrf,
                "course_id": selected_course
            }
            resp = session.post(f"{self.target_url}/dashboard/enroll", data=enroll_data, timeout=5.0)
            lat = round((time.time() - t0) * 1000, 2)
            self.log_action("POST_ENROLL", resp.status_code, lat, True, f"Course_{selected_course}")
        except Exception as e:
            lat = round((time.time() - t0) * 1000, 2)
            self.log_action("POST_ENROLL", 0, lat, False, str(e)[:30])

        # Nghỉ trước khi đăng xuất
        time.sleep(random.uniform(0.5, 1.5))

        # Bước 5: Đăng xuất an toàn (POST /logout kèm CSRF)
        t0 = time.time()
        try:
            # Lấy lại CSRF token nếu cần
            dash_resp = session.get(f"{self.target_url}/dashboard", timeout=5.0)
            logout_csrf = CSRF_REGEX.search(dash_resp.text)
            token = logout_csrf.group(1) if logout_csrf else dash_csrf

            resp = session.post(f"{self.target_url}/logout", data={"csrf_token": token}, timeout=5.0)
            lat = round((time.time() - t0) * 1000, 2)
            self.log_action("POST_LOGOUT", resp.status_code, lat, True)
        except Exception as e:
            lat = round((time.time() - t0) * 1000, 2)
            self.log_action("POST_LOGOUT", 0, lat, False, str(e)[:30])

def worker_thread(target_url, username, password, think_time, log_file, stats_lock, global_stats, stop_event):
    sim = UserSimulator(target_url, username, password, think_time, log_file, stats_lock, global_stats)
    while not stop_event.is_set():
        sim.run_session_cycle()
        # Nghỉ ngẫu nhiên giữa các chu kỳ mô phỏng
        time.sleep(random.uniform(1.0, 3.0))

def run_simulation(target_url, num_users, duration, think_time, password, output_csv):
    print("=" * 60)
    print("BẮT ĐẦU MÔ PHỎNG LƯU LƯỢNG NGƯỜI DÙNG HỢP LỆ (FLASH CROWD)")
    print(f"Địa chỉ đích: {target_url}")
    print(f"Số sinh viên đồng thời: {num_users}")
    print(f"Thời gian mô phỏng: {duration} giây")
    print(f"Thời gian suy nghĩ (Think time): {think_time}s")
    print(f"File log: {output_csv}")
    print("=" * 60)

    # Khởi tạo file log
    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "username", "action", "status_code", "latency_ms", "success", "note"])

    global_stats = {
        "total_actions": 0,
        "success_actions": 0,
        "failed_actions": 0
    }
    stats_lock = threading.Lock()
    stop_event = threading.Event()

    threads = []
    for i in range(1, num_users + 1):
        username = f"sv{i:04d}"
        t = threading.Thread(
            target=worker_thread,
            args=(target_url, username, password, think_time, output_csv, stats_lock, global_stats, stop_event),
            daemon=True
        )
        threads.append(t)
        t.start()
        # Giãn nhẹ thời gian khởi động từng user để tạo đường cong gia tăng tải
        time.sleep(0.1)

    start_time = time.time()
    try:
        while time.time() - start_time < duration:
            elapsed = int(time.time() - start_time)
            with stats_lock:
                tot = global_stats["total_actions"]
                succ = global_stats["success_actions"]
                rate = round(succ / tot * 100, 1) if tot > 0 else 100.0
            print(f"[{elapsed}s/{duration}s] Đã thực hiện: {tot} thao tác | Thành công: {succ} ({rate}%)", end="\r")
            time.sleep(1.0)
    except KeyboardInterrupt:
        print("\n[!] Dừng sớm bởi người dùng.")

    stop_event.set()
    print("\n[+] Đang kết thúc các luồng...")
    for t in threads:
        t.join(timeout=1.0)

    print("=" * 60)
    print("KẾT QUẢ MÔ PHỎNG FLASH CROWD:")
    print(f"- Tổng số thao tác HTTP thực hiện: {global_stats['total_actions']}")
    print(f"- Thao tác thành công: {global_stats['success_actions']}")
    print(f"- Thao tác thất bại (bị drop / timeout / 5xx): {global_stats['failed_actions']}")
    success_rate = (global_stats['success_actions'] / global_stats['total_actions'] * 100) if global_stats['total_actions'] > 0 else 0
    print(f"- Tỷ lệ hoàn thành tác vụ của người dùng: {success_rate:.2f}%")
    print(f"- Dữ liệu chi tiết đã lưu vào: {output_csv}")
    print("=" * 60)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Mô phỏng lưu lượng sinh viên hợp lệ (Flash Crowd) trong Mininet")
    parser.add_argument("--target", type=str, default="http://10.0.0.1:8080", help="Địa chỉ Victim Server")
    parser.add_argument("--users", type=int, default=15, help="Số sinh viên đồng thời (mặc định: 15)")
    parser.add_argument("--duration", type=int, default=60, help="Thời gian chạy tính bằng giây (mặc định: 60s)")
    parser.add_argument("--think-time", type=float, default=1.0, help="Thời gian dừng nghỉ giữa các thao tác (mặc định: 1.0s)")
    parser.add_argument("--password", type=str, default="SinhVien@2024!", help="Mật khẩu của tài khoản sv (mặc định: SinhVien@2024!)")
    parser.add_argument("--output", type=str, default="legit_traffic.csv", help="File CSV lưu log chi tiết (mặc định: legit_traffic.csv)")
    args = parser.parse_args()

    run_simulation(args.target, args.users, args.duration, args.think_time, args.password, args.output)
