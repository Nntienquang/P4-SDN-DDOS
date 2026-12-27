import time
import threading
from collections import deque

class MetricsCollector:
    """Bộ thu thập chỉ số hiệu năng và trạng thái máy chủ (Thread-safe)"""

    def __init__(self, window_size_seconds=10, latency_samples_limit=1000):
        self.lock = threading.Lock()
        self.start_time = time.time()
        self.window_size = window_size_seconds
        self.latency_samples_limit = latency_samples_limit

        # Tổng số request nhận được
        self.total_requests = 0

        # Đếm số lượng request theo nhóm mã phản hồi HTTP
        self.status_counts = {
            "2xx": 0,
            "3xx": 0,
            "4xx": 0,
            "5xx": 0
        }

        # Lưu vết các mốc thời gian request để tính throughput (req/s) trong 10s gần nhất
        self.recent_request_timestamps = deque()

        # Lưu mẫu độ trễ gần nhất (tính bằng mili-giây) để tính avg, p95, p99
        self.recent_latencies = deque(maxlen=self.latency_samples_limit)

        # Đếm số phiên người dùng đăng nhập hiện tại
        self.active_sessions = 0

    def record_request(self, status_code, duration_ms):
        """Ghi nhận một request vừa hoàn thành"""
        now = time.time()
        with self.lock:
            self.total_requests += 1

            # Phân loại mã phản hồi
            if 200 <= status_code < 300:
                self.status_counts["2xx"] += 1
            elif 300 <= status_code < 400:
                self.status_counts["3xx"] += 1
            elif 400 <= status_code < 500:
                self.status_counts["4xx"] += 1
            elif 500 <= status_code < 600:
                self.status_counts["5xx"] += 1

            # Lưu mốc thời gian cho throughput
            self.recent_request_timestamps.append(now)

            # Làm sạch các mốc quá cửa sổ window_size (10 giây)
            cutoff = now - self.window_size
            while self.recent_request_timestamps and self.recent_request_timestamps[0] < cutoff:
                self.recent_request_timestamps.popleft()

            # Lưu mẫu độ trễ
            self.recent_latencies.append(duration_ms)

    def change_session_count(self, delta):
        """Tăng hoặc giảm số phiên đăng nhập"""
        with self.lock:
            self.active_sessions = max(0, self.active_sessions + delta)

    def get_metrics(self):
        """Lấy bản báo cáo chỉ số hiện tại phục vụ API /metrics"""
        now = time.time()
        uptime_seconds = round(now - self.start_time, 2)

        with self.lock:
            # Dọn dẹp timestamps cũ
            cutoff = now - self.window_size
            while self.recent_request_timestamps and self.recent_request_timestamps[0] < cutoff:
                self.recent_request_timestamps.popleft()

            # Thông lượng (req/s) trung bình 10 giây qua
            recent_count = len(self.recent_request_timestamps)
            req_per_sec_last_10s = round(recent_count / float(self.window_size), 2)

            # Tính độ trễ (latency stats)
            latencies = list(self.recent_latencies)

        if latencies:
            sorted_latencies = sorted(latencies)
            count = len(sorted_latencies)
            avg_latency = round(sum(sorted_latencies) / count, 2)
            min_latency = round(sorted_latencies[0], 2)
            max_latency = round(sorted_latencies[-1], 2)

            # Tính phân vị p95, p99
            idx_p95 = min(int(count * 0.95), count - 1)
            idx_p99 = min(int(count * 0.99), count - 1)
            p95_latency = round(sorted_latencies[idx_p95], 2)
            p99_latency = round(sorted_latencies[idx_p99], 2)
        else:
            avg_latency = 0.0
            min_latency = 0.0
            max_latency = 0.0
            p95_latency = 0.0
            p99_latency = 0.0

        return {
            "status": "healthy",
            "uptime_seconds": uptime_seconds,
            "total_requests": self.total_requests,
            "req_per_sec_last_10s": req_per_sec_last_10s,
            "status_codes": dict(self.status_counts),
            "active_sessions": self.active_sessions,
            "latency_ms": {
                "avg": avg_latency,
                "p95": p95_latency,
                "p99": p99_latency,
                "min": min_latency,
                "max": max_latency,
                "samples_analyzed": len(latencies)
            }
        }

# Khởi tạo một singleton metrics collector dùng chung
metrics = MetricsCollector()
