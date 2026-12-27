import time
import re
from datetime import datetime, timezone
from functools import wraps
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, jsonify, g, flash, make_response
)
from flask_wtf.csrf import CSRFProtect, CSRFError
from werkzeug.security import check_password_hash

from config import Config
from db import get_db, close_db, init_db
from metrics import metrics

app = Flask(__name__)
app.config.from_object(Config)

# Bật bảo vệ CSRF toàn cục
csrf = CSRFProtect(app)

# Đóng kết nối cơ sở dữ liệu khi kết thúc mỗi request
app.teardown_appcontext(close_db)

# ==========================================
# BỘ ĐỆM RATE LIMIT TẦNG ỨNG DỤNG (IN-MEMORY)
# ==========================================
# Cấu trúc lưu: { "ip_address": [timestamp1, timestamp2, ...] }
failed_login_attempts = {}
LOGIN_MAX_FAILS = 5
LOGIN_BAN_SECONDS = 15 * 60  # 15 phút

def is_ip_rate_limited(ip):
    """Kiểm tra IP có vượt ngưỡng 5 lần đăng nhập sai trong 15 phút không"""
    if not Config.APP_RATE_LIMIT:
        return False
    now = time.time()
    attempts = failed_login_attempts.get(ip, [])
    # Lọc các mốc thời gian còn hiệu lực trong 15 phút
    valid_attempts = [t for t in attempts if now - t < LOGIN_BAN_SECONDS]
    failed_login_attempts[ip] = valid_attempts
    return len(valid_attempts) >= LOGIN_MAX_FAILS

def record_failed_login(ip):
    """Ghi nhận 1 lần đăng nhập sai từ IP"""
    if not Config.APP_RATE_LIMIT:
        return
    now = time.time()
    if ip not in failed_login_attempts:
        failed_login_attempts[ip] = []
    failed_login_attempts[ip].append(now)

def clear_failed_logins(ip):
    """Xóa lịch sử đăng nhập sai của IP khi đăng nhập thành công"""
    if ip in failed_login_attempts:
        del failed_login_attempts[ip]

# ==========================================
# MIDDLEWARE KIỂM TRA ĐĂNG NHẬP & CACHE
# ==========================================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Vui lòng đăng nhập để truy cập trang này.", "warning")
            return redirect(url_for("login", next=request.path))
        # Thực thi hàm route
        response = make_response(f(*args, **kwargs))
        # Đặt header chống cache trình duyệt để nút Back không hiện lại dashboard sau logout
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response
    return decorated_function

# ==========================================
# HOOKS GHI LOG TRUY CẬP VÀ ĐẶT HEADER BẢO MẬT
# ==========================================
@app.before_request
def before_request_hook():
    g.request_start_time = time.time()

@app.after_request
def after_request_hook(response):
    # Tính thời gian xử lý request (mili-giây)
    duration_ms = 0.0
    if hasattr(g, "request_start_time"):
        duration_ms = round((time.time() - g.request_start_time) * 1000, 2)

    # Ghi nhận chỉ số vào bộ thu thập metrics
    metrics.record_request(response.status_code, duration_ms)

    # Ghi access log dạng CSV nếu cấu hình bật
    if Config.LOG_FILE:
        try:
            client_ip = request.headers.get("X-Forwarded-For", request.remote_addr)
            iso_now = datetime.now(timezone.utc).isoformat()
            log_line = f"{iso_now},{client_ip},{request.method},{request.path},{response.status_code},{duration_ms}\n"
            with open(Config.LOG_FILE, "a", encoding="utf-8") as f:
                f.write(log_line)
        except Exception:
            pass  # Tránh làm gãy request nếu việc ghi log gặp lỗi

    # Đặt các HTTP Security Headers cơ bản (chống XSS, clickjacking, MIME sniffing)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "font-src 'self';"
    )
    return response

# ==========================================
# CÁC ROUTE PHỤC VỤ ĐO ĐẠC & KIỂM TRA HỆ THỐNG
# ==========================================
@app.route("/health", methods=["GET"])
def health():
    """Endpoint siêu nhẹ để đo độ sẵn sàng (Availability) từ Mininet"""
    return jsonify({
        "status": "ok",
        "timestamp": time.time()
    }), 200

@app.route("/metrics", methods=["GET"])
def get_metrics_endpoint():
    """Endpoint trả về số liệu hiệu năng (Throughput, Latency, Mã HTTP)"""
    return jsonify(metrics.get_metrics()), 200

# ==========================================
# CÁC ROUTE GIAO DIỆN CHÍNH
# ==========================================
@app.route("/")
def index():
    """Trang landing page giới thiệu nhóm và đề tài nghiên cứu P4/SDN"""
    # Dữ liệu tĩnh giới thiệu thành viên nghiên cứu
    members = [
        {
            "name": "Nguyễn Văn An",
            "student_id": "20110001",
            "role": "Chủ nhiệm đề tài",
            "desc": "Chịu trách nhiệm thiết kế P4 data plane pipeline, phân loại lưu lượng và điều khiển BMv2 switch.",
            "avatar": "/static/images/avatar_an.png",
            "github": "https://github.com/nguyenvanan"
        },
        {
            "name": "Trần Thị Bình",
            "student_id": "20110002",
            "role": "Thành viên nghiên cứu",
            "desc": "Nghiên cứu thuật toán phát hiện bất thường và phân biệt Flash Crowd với tấn công HTTP Flood.",
            "avatar": "/static/images/avatar_binh.png",
            "github": "https://github.com/tranthibinh"
        },
        {
            "name": "Lê Hoàng Cường",
            "student_id": "20110003",
            "role": "Thành viên nghiên cứu",
            "desc": "Xây dựng kịch bản Mininet, victim web server mô phỏng và công cụ tạo tải đo lường độ trễ.",
            "avatar": "/static/images/avatar_cuong.png",
            "github": "https://github.com/lehoangcuong"
        }
    ]
    return render_template("index.html", members=members)

@app.route("/login", methods=["GET", "POST"])
def login():
    """Trang đăng nhập hệ thống với kiểm tra bảo mật chặt chẽ"""
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    client_ip = request.headers.get("X-Forwarded-For", request.remote_addr)

    if request.method == "POST":
        # Kiểm tra rate limit nếu đang bật
        if is_ip_rate_limited(client_ip):
            flash("Bạn đã đăng nhập sai quá 5 lần. Vui lòng thử lại sau 15 phút.", "danger")
            return render_template("login.html"), 429

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        # Validate định dạng input
        username_regex = r"^[a-zA-Z0-9_]{3,30}$"
        if not re.match(username_regex, username) or not (6 <= len(password) <= 100):
            record_failed_login(client_ip)
            # Thông báo lỗi chung, không tiết lộ sai username hay sai password
            flash("Tên đăng nhập hoặc mật khẩu không đúng.", "danger")
            return render_template("login.html"), 400

        # Truy vấn an toàn với tham số chống SQL Injection
        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            # Đăng nhập thành công -> Xóa vết rate limit của IP
            clear_failed_logins(client_ip)

            # Chống Session Fixation: Xóa sạch phiên cũ và tạo lại phiên mới
            session.clear()
            session.permanent = True
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["full_name"] = user["full_name"]
            session["role"] = user["role"]
            session["student_id"] = user["student_id"]
            session["login_time"] = datetime.now().strftime("%H:%M:%S - %d/%m/%Y")

            # Cập nhật số phiên hoạt động
            metrics.change_session_count(1)

            flash(f"Đăng nhập thành công! Chào mừng {user['full_name']}.", "success")
            next_url = request.args.get("next")
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            return redirect(url_for("dashboard"))
        else:
            # Đăng nhập thất bại
            record_failed_login(client_ip)
            flash("Tên đăng nhập hoặc mật khẩu không đúng.", "danger")
            return render_template("login.html"), 400

    return render_template("login.html")

@app.route("/logout", methods=["POST"])
def logout():
    """Đăng xuất an toàn: xóa session, giảm bộ đếm và xóa cookie"""
    if "user_id" in session:
        metrics.change_session_count(-1)

    # Xóa toàn bộ dữ liệu trong session phía server
    session.clear()

    resp = make_response(redirect(url_for("login")))
    # Đặt cookie hết hạn ngay lập tức
    resp.set_cookie(app.config["SESSION_COOKIE_NAME"], "", expires=0)
    flash("Bạn đã đăng xuất thành công khỏi hệ thống.", "info")
    return resp

@app.route("/dashboard")
@login_required
def dashboard():
    """Trang đăng ký học phần mô phỏng (tạo tải truy vấn database giống thực tế)"""
    db = get_db()
    user_id = session["user_id"]

    # Lấy danh sách tất cả học phần và trạng thái đăng ký của user hiện tại
    courses = db.execute("""
        SELECT c.*, 
               CASE WHEN e.id IS NOT NULL THEN 1 ELSE 0 END AS is_enrolled
        FROM courses c
        LEFT JOIN enrollments e ON c.id = e.course_id AND e.user_id = ?
        ORDER BY c.course_code ASC
    """, (user_id,)).fetchall()

    return render_template("dashboard.html", courses=courses)

@app.route("/dashboard/enroll", methods=["POST"])
@login_required
def enroll_course():
    """Xử lý đăng ký học phần với kiểm tra còn chỗ (Atomic Transaction)"""
    course_id = request.form.get("course_id")
    user_id = session["user_id"]

    if not course_id or not course_id.isdigit():
        flash("Mã học phần không hợp lệ.", "danger")
        return redirect(url_for("dashboard"))

    course_id = int(course_id)
    db = get_db()

    try:
        # Bắt đầu giao dịch để chống xung đột khi nhiều sinh viên đăng ký cùng lúc (Flash crowd)
        # 1. Kiểm tra đã đăng ký chưa
        existing = db.execute(
            "SELECT id FROM enrollments WHERE user_id = ? AND course_id = ?",
            (user_id, course_id)
        ).fetchone()

        if existing:
            flash("Bạn đã đăng ký học phần này rồi.", "warning")
            return redirect(url_for("dashboard"))

        # 2. Cập nhật số lượng chỗ trống một cách nguyên tử
        cursor = db.execute(
            "UPDATE courses SET enrolled_seats = enrolled_seats + 1 WHERE id = ? AND enrolled_seats < max_seats",
            (course_id,)
        )

        if cursor.rowcount == 0:
            flash("Rất tiếc! Học phần này đã hết chỗ đăng ký.", "danger")
            return redirect(url_for("dashboard"))

        # 3. Thêm bản ghi đăng ký
        db.execute(
            "INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)",
            (user_id, course_id)
        )
        db.commit()
        flash("Đăng ký học phần thành công!", "success")
    except Exception as e:
        db.rollback()
        flash("Có lỗi xảy ra trong quá trình đăng ký. Vui lòng thử lại.", "danger")

    return redirect(url_for("dashboard"))

@app.route("/dashboard/unenroll", methods=["POST"])
@login_required
def unenroll_course():
    """Hủy đăng ký học phần"""
    course_id = request.form.get("course_id")
    user_id = session["user_id"]

    if not course_id or not course_id.isdigit():
        flash("Mã học phần không hợp lệ.", "danger")
        return redirect(url_for("dashboard"))

    course_id = int(course_id)
    db = get_db()

    try:
        deleted = db.execute(
            "DELETE FROM enrollments WHERE user_id = ? AND course_id = ?",
            (user_id, course_id)
        )
        if deleted.rowcount > 0:
            db.execute(
                "UPDATE courses SET enrolled_seats = enrolled_seats - 1 WHERE id = ? AND enrolled_seats > 0",
                (course_id,)
            )
            db.commit()
            flash("Đã hủy đăng ký học phần thành công.", "info")
        else:
            flash("Bạn chưa đăng ký học phần này.", "warning")
    except Exception:
        db.rollback()
        flash("Có lỗi xảy ra khi hủy đăng ký.", "danger")

    return redirect(url_for("dashboard"))

# ==========================================
# XỬ LÝ LỖI KHÔNG LỘ THÔNG TIN RA NGOÀI
# ==========================================
@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template("500.html"), 500

@app.errorhandler(CSRFError)
def handle_csrf_error(e):
    flash("Mã kiểm thực bảo mật CSRF không hợp lệ hoặc đã hết hạn. Vui lòng thử lại.", "danger")
    return redirect(url_for("login"))

if __name__ == "__main__":
    # Đảm bảo cơ sở dữ liệu đã được tạo
    init_db()
    print(f"[*] Máy chủ Victim khởi động tại http://{Config.HOST}:{Config.PORT}")
    print(f"[*] Trạng thái App Rate Limit: {'BẬT' if Config.APP_RATE_LIMIT else 'TẮT (cho P4 quản lý)'}")
    # Chạy ở chế độ debug=False để đo đạc chính xác hiệu năng
    app.run(host=Config.HOST, port=Config.PORT, debug=False)
