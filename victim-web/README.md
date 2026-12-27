# Cổng Đăng Ký Học Phần (Mô Phỏng) - Victim Web Server
### Testbed Nghiên cứu Khoa học: Phát hiện & Giảm thiểu DDoS trên Mạng SDN/P4 (Phân biệt Flash Crowd)

---

## 1. Giới thiệu Tổng quan
Hệ thống web này được thiết kế đặc thù để làm **Máy chủ mục tiêu (Victim Server)** chạy trên môi trường máy ảo Ubuntu 24.04 (P4 Tutorial VM / Mininet + BMv2). 

Hệ thống mô phỏng một **Cổng đăng ký học phần trực tuyến**, phục vụ bài toán nghiên cứu thực nghiệm:
- **Lưu lượng hợp lệ đột biến (Flash Crowd):** Hàng chục đến hàng trăm sinh viên đồng thời truy cập, đăng nhập và tranh suất đăng ký môn học khi cổng mở.
- **Lưu lượng tấn công (DDoS HTTP Flood):** Kẻ tấn công huy động Botnet liên tục dội request làm sập máy chủ.
- **Mục tiêu Data Plane P4:** Phân biệt chính xác hai loại lưu lượng trên dựa vào entropy, tính tuần tự của phiên (Session) và hành vi gửi biểu mẫu (CSRF/Cookies), drop gói tin tấn công và bảo vệ phiên của sinh viên thật.

---

## 2. Cấu trúc Thư mục Dự án

```text
victim-web/
├── app.py              # Mã nguồn Flask chính (Routing, Auth, Session, Rate Limit, Security Headers)
├── config.py           # Đọc biến môi trường từ .env
├── db.py               # Kết nối SQLite (WAL mode, Thread-safe, Connection pool)
├── seed.py             # Script tạo tài khoản nghiên cứu & N sinh viên giả lập
├── metrics.py          # Bộ đếm hiệu năng thời gian thực (Throughput, Latency p95/p99, Codes)
├── templates/          # Giao diện Jinja2 (HTML thuần, không CDN internet)
│   ├── base.html       # Khung giao diện chuẩn, Navbar cố định, Flash message, Footer
│   ├── index.html      # Landing page: Đề tài, Sơ đồ SVG kiến trúc Testbed, Thành viên
│   ├── login.html      # Form đăng nhập bảo mật (CSRF, validate chặt chẽ)
│   ├── dashboard.html  # Bảng đăng ký học phần (tạo tải truy vấn SQLite có khóa)
│   ├── 404.html        # Trang 404 tùy chỉnh
│   └── 500.html        # Trang 500 ẩn hoàn toàn stack trace
├── static/             # Tài nguyên tĩnh nội bộ (chạy offline 100%)
│   ├── css/style.css   # Giao diện chuẩn, responsive, font hệ thống
│   └── js/main.js      # Hamburger menu, avatar chữ cái, đóng thông báo
├── tools/              # Công cụ phục vụ đo đạc trong Mininet
│   ├── measure.py      # Thăm dò /health & /login định kỳ mỗi giây, xuất CSV đo độ sẵn sàng
│   └── legit_users.py  # Tạo luồng sinh viên đăng nhập, đăng ký môn, mô phỏng Flash Crowd
├── .env.example        # File mẫu cấu hình biến môi trường
├── requirements.txt    # Danh sách thư viện tối giản
└── README.md           # Tài liệu hướng dẫn chi tiết
```

---

## 3. Hướng dẫn Cài đặt & Chạy trên Ubuntu 24.04

### Bước 1: Chuẩn bị môi trường Python
Mở Terminal trên máy ảo Ubuntu:
```bash
cd /home/p4/victim-web

# Khởi tạo môi trường ảo (khuyến nghị trên Ubuntu 24.04)
python3 -m venv venv
source venv/bin/activate

# Cài đặt các thư viện cần thiết
pip install -r requirements.txt
```

### Bước 2: Thiết lập file môi trường `.env`
Sao chép từ file mẫu:
```bash
cp .env.example .env
```
Nội dung file `.env`:
- `SECRET_KEY`: Chuỗi bí mật dùng để mã hóa Cookie Session và sinh mã CSRF Token.
- `HOST`: `0.0.0.0` để lắng nghe mọi card mạng (bao gồm card `h1-eth0` trong Mininet).
- `PORT`: `8080` (hoặc `80` nếu chạy quyền root).
- `APP_RATE_LIMIT`: Mặc định `off` (xem giải thích ở mục 7).
- `LOG_FILE`: `access.log` (để trống nếu muốn tắt ghi đĩa khi tải quá lớn).

### Bước 3: Khởi tạo dữ liệu mẫu (Seed Data)
Chạy script `seed.py` để tạo bảng và tài khoản:
```bash
# Tạo mặc định 50 sinh viên giả lập
python3 seed.py

# Hoặc tùy biến số lượng sinh viên (ví dụ 100 sinh viên)
python3 seed.py --count 100 --password "SinhVien@2024!"
```

---

## 4. Chế độ Chạy Ứng dụng

### Chế độ 1: Chạy thử nghiệm phát triển (Dev Mode)
```bash
python3 app.py
```
Truy cập bằng trình duyệt tại: `http://localhost:8080` hoặc `http://<IP_VM>:8080`.

### Chế độ 2: Chạy đo đạc thực nghiệm tải cao (Gunicorn WSGI)
Gunicorn hỗ trợ đa luồng xử lý và nhiều worker, không bị nghẽn đơn luồng như server mặc định:
```bash
# Chạy với 2 worker (phù hợp máy ảo 2 vCPU):
gunicorn -w 2 -b 0.0.0.0:8080 app:app
```

---

## 5. Hướng dẫn Thực nghiệm Bên trong Mininet

Giả sử topology Mininet có cấu hình cơ bản:
- `h1`: Victim Web Server (IP: `10.0.0.1`)
- `h2`: Host sinh viên hợp lệ (Legitimate Host, IP: `10.0.0.2`)
- `h3`: Host kiểm định / đo lường (Probe Host, IP: `10.0.0.3`)
- `h4`, `h5`: Host tấn công DDoS HTTP Flood (Attacker Hosts)
- `s1`: Switch BMv2 nạp chương trình P4

### Bước 5.1: Khởi động Web Server trên host `h1`
Tại giao diện dòng lệnh của Mininet (`mininet>`):
```text
mininet> h1 python3 /home/p4/victim-web/app.py > /home/p4/victim-web/server.log 2>&1 &
```
Hoặc chạy bằng Gunicorn:
```text
mininet> h1 gunicorn -w 2 -b 10.0.0.1:8080 --chdir /home/p4/victim-web app:app &
```

Kiểm tra server đã online từ host `h2`:
```text
mininet> h2 curl -I http://10.0.0.1:8080/health
# Kết quả trả về HTTP/1.1 200 OK
```

### Bước 5.2: Khởi động công cụ đo đạc từ host `h3`
Host `h3` đóng vai trò giám sát, định kỳ mỗi 1 giây gửi probe vào `/health` và `/login`:
```text
mininet> h3 python3 /home/p4/victim-web/tools/measure.py --target http://10.0.0.1:8080 --output /home/p4/victim-web/measurements.csv &
```

### Bước 5.3: Tạo kịch bản Flash Crowd từ host `h2`
Mô phỏng 20 sinh viên truy cập đồng thời, thực hiện đăng nhập, duyệt dashboard và đăng ký môn học trong 60 giây:
```text
mininet> h2 python3 /home/p4/victim-web/tools/legit_users.py --target http://10.0.0.1:8080 --users 20 --duration 60 --think-time 1.0 --output /home/p4/victim-web/legit_traffic.csv &
```

### Bước 5.4: Tạo tấn công DDoS từ host `h4`, `h5`
Dùng công cụ kiểm thử tải (như `hping3`, `wrk`, hoặc Python script tấn công flood request) để tạo tải tấn công:
```text
mininet> h4 wrk -t2 -c50 -d30s http://10.0.0.1:8080/ &
```

---

## 6. Danh sách Tài khoản Kiểm thử (Sau khi chạy Seed)

Mật khẩu mặc định chung cho toàn bộ tài khoản: `SinhVien@2024!`

| STT | Username | Họ và tên | Quyền / Vai trò | Mục đích sử dụng |
|:---:|:---|:---|:---|:---|
| 1 | `an_admin` | Nguyễn Văn An | Chủ nhiệm đề tài | Kiểm tra giao diện quản trị, demo thủ công |
| 2 | `binh_research` | Trần Thị Bình | Nghiên cứu viên | Kiểm tra đăng ký / hủy môn học |
| 3 | `cuong_testbed` | Lê Hoàng Cường | Kỹ sư testbed | Kiểm tra phiên làm việc |
| 4 | `sv0001` đến `sv0050` | Sinh Viên Giả Lập 0001..0050 | Sinh viên | Dùng cho kịch bản `legit_users.py` tạo Flash Crowd |

---

## 7. Bảng Kiểm thử Chức năng & Bảo mật

| STT | Kịch bản kiểm thử | Thao tác thực hiện | Kết quả mong đợi |
|:---:|:---|:---|:---|
| 1 | **Đăng nhập hợp lệ** | Nhập `an_admin` / `SinhVien@2024!` | Đăng nhập thành công, chuyển hướng đến `/dashboard`, hiện đúng tên và thời điểm đăng nhập. |
| 2 | **Sai mật khẩu** | Nhập `an_admin` / sai mật khẩu | Báo lỗi: *"Tên đăng nhập hoặc mật khẩu không đúng"*, không đăng nhập được. |
| 3 | **Rate limit tầng App** | Bật `APP_RATE_LIMIT=on` trong `.env`, nhập sai liên tiếp 6 lần | Từ lần thứ 6 trả về HTTP 429: *"Bạn đã đăng nhập sai quá 5 lần. Vui lòng thử lại sau 15 phút."* |
| 4 | **Truy cập trái phép** | Chưa đăng nhập, gõ thẳng URL `http://10.0.0.1:8080/dashboard` | Bị chặn, chuyển hướng về `/login` với thông báo *"Vui lòng đăng nhập..."*. |
| 5 | **Nút Back sau Đăng xuất** | Đăng nhập vào dashboard, bấm nút "Đăng xuất", sau đó bấm nút Back trên trình duyệt | Trình duyệt không tải lại dashboard mà buộc chuyển về `/login` do có header `Cache-Control: no-store`. |
| 6 | **Thiếu CSRF Token** | Dùng Postman hoặc curl gửi POST lên `/login` hoặc `/dashboard/enroll` không kèm `csrf_token` | Bị chặn ngay lập tức, trả về lỗi mã kiểm thực CSRF không hợp lệ. |
| 7 | **Đăng ký khi hết chỗ** | Chọn học phần đã đủ `max_seats` (ví dụ 40/40) và bấm "Đăng ký" | Báo lỗi: *"Học phần này đã hết chỗ đăng ký"*, số lượng đăng ký không bị vượt ngưỡng nhờ SQLite transaction. |

---

## 8. Các Chỉ số Đánh giá Thực nghiệm (Báo cáo NCKH)

Khi bảo vệ đề tài hoặc viết bài báo khoa học, hãy trình bày các số liệu so sánh giữa 3 trạng thái:
1. **Normal State:** Chỉ có lưu lượng sinh viên bình thường.
2. **Under Attack (Không có P4 Defense):** Flash Crowd + DDoS tấn công đồng thời; victim server bị sập, độ trễ tăng vọt.
3. **Under Attack (Có P4 Defense):** Switch P4 drop gói DDoS; tỷ lệ thành công của sinh viên thật phục hồi.

### Cách lấy số liệu:
1. **Truy vấn nhanh trạng thái qua API `/metrics`:**
   ```bash
   curl -s http://10.0.0.1:8080/metrics | jq .
   ```
   Các trường quan trọng:
   - `req_per_sec_last_10s`: Thông lượng tức thời (Throughput).
   - `latency_ms.avg`: Độ trễ xử lý trung bình.
   - `latency_ms.p95`, `p95.p99`: Độ trễ của 95% và 99% request (rất quan trọng để chứng minh QoS người dùng).
   - `status_codes`: Tỷ lệ mã phản hồi (2xx thành công so với 5xx nghẽn máy chủ).

2. **Từ file `measurements.csv` (thu thập từ `measure.py`):**
   - **Tỷ lệ sẵn sàng (Availability %):**
     $$\text{Availability} = \frac{\sum \text{success == 1}}{\text{Total probes}} \times 100\%$$
   - Vẽ đồ thị hàm thời gian biểu diễn **RTT Latency (ms)** trước và sau khi bật phòng thủ P4.

3. **Từ file `legit_traffic.csv` (thu thập từ `legit_users.py`):**
   - **Tỷ lệ sinh viên hoàn thành phiên (Legitimate Transaction Success Rate):** Đo lường trực tiếp trải nghiệm người dùng thực tế.

---

## 9. Giải thích Cơ chế Bảo mật (Phục vụ Trả lời Hội đồng)

1. **Băm mật khẩu bằng Werkzeug (PBKDF2/Scrypt):**
   > *Giải thích:* Không bao giờ lưu mật khẩu dạng văn bản thô (plain text). Khi cơ sở dữ liệu bị lộ, kẻ tấn công cũng không thể dịch ngược mật khẩu nhờ cơ chế muối (salt) ngẫu nhiên và hàm băm tốn kém chi phí tính toán.
2. **Chống Session Fixation (`session.clear()` khi login):**
   > *Giải thích:* Kẻ tấn công có thể gài bẫy trước một Session ID cho nạn nhân. Khi đăng nhập thành công, hệ thống bắt buộc phải hủy Session ID cũ và sinh ra một Session ID hoàn toàn mới để vô hiệu hóa bẫy này.
3. **Cookie thuộc tính HttpOnly và SameSite=Lax:**
   > *Giải thích:* `HttpOnly` ngăn chặn mã độc JavaScript (XSS) đọc trộm cookie phiên từ `document.cookie`. `SameSite=Lax` ngăn chặn trình duyệt tự động gửi cookie khi có yêu cầu chuyển hướng từ trang web độc hại của bên thứ ba.
4. **Token chống Cross-Site Request Forgery (CSRF):**
   > *Giải thích:* Đảm bảo các yêu cầu thay đổi trạng thái (POST `/login`, `/dashboard/enroll`, `/logout`) chỉ có thể được tạo ra từ chính biểu mẫu hợp lệ trên website của hệ thống, ngăn chặn kẻ tấn công lừa người dùng bấm vào liên kết kích hoạt hành động ngoài ý muốn.
5. **Prepared Statements (Tham số hóa SQL `?`):**
   > *Giải thích:* Phân tách rõ ràng giữa câu lệnh SQL và dữ liệu đầu vào của người dùng, triệt tiêu hoàn toàn nguy cơ kẻ tấn công tiêm mã SQL (SQL Injection) để chiếm quyền điều khiển cơ sở dữ liệu.
6. **Header `Cache-Control: no-store` cho trang Dashboard:**
   > *Giải thích:* Cấm trình duyệt lưu bản sao trang web nhạy cảm vào bộ nhớ đệm (cache). Khi người dùng đã đăng xuất hoặc rời máy tính, người khác bấm nút Back trên trình duyệt sẽ không thể xem lại thông tin cá nhân.
7. **Tùy chọn Bật/Tắt Rate Limit ứng dụng (`APP_RATE_LIMIT=off`):**
   > *Giải thích:* Điểm độc đáo của đề tài là kiểm thử cơ chế phòng vệ **tại tầng Data Plane của mạng SDN/P4**. Nếu bật rate limit ở tầng ứng dụng web, server sẽ tự chặn request khiến ta không thể đo đạc và chứng minh được hiệu quả lọc gói tin của Switch P4 bên dưới. Do đó, cờ này được thiết kế để có thể tắt khi làm thí nghiệm mạng và bật khi kiểm thử độc lập ứng dụng web.
