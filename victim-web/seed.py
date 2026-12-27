import argparse
import sqlite3
from werkzeug.security import generate_password_hash
from config import Config
from db import init_db

def seed_database(student_count=50, default_password="SinhVien@2024!"):
    """Tạo dữ liệu mẫu cho hệ thống thử nghiệm SDN/P4"""
    print("=" * 60)
    print("BẮT ĐẦU KHỞI TẠO DỮ LIỆU THỬ NGHIỆM (SEED DATABASE)")
    print("=" * 60)

    # 1. Khởi tạo cấu trúc bảng
    init_db()

    conn = sqlite3.connect(Config.DATABASE_PATH)
    cursor = conn.cursor()

    # Xóa sạch dữ liệu cũ để tránh trùng lặp
    cursor.execute("DELETE FROM enrollments;")
    cursor.execute("DELETE FROM courses;")
    cursor.execute("DELETE FROM users;")

    hashed_pw = generate_password_hash(default_password)

    # 2. Tạo tài khoản cho các thành viên nhóm nghiên cứu
    team_members = [
        ("an_admin", hashed_pw, "Nguyễn Văn An", "20110001", "leader"),
        ("binh_research", hashed_pw, "Trần Thị Bình", "20110002", "researcher"),
        ("cuong_testbed", hashed_pw, "Lê Hoàng Cường", "20110003", "tester")
    ]

    cursor.executemany("""
        INSERT INTO users (username, password_hash, full_name, student_id, role)
        VALUES (?, ?, ?, ?, ?)
    """, team_members)
    print(f"[+] Đã tạo {len(team_members)} tài khoản thành viên nhóm nghiên cứu.")

    # 3. Tạo N tài khoản sinh viên giả lập phục vụ mô phỏng Flash Crowd
    students = []
    for i in range(1, student_count + 1):
        username = f"sv{i:04d}"
        full_name = f"Sinh Viên Giả Lập {i:04d}"
        student_id = f"2400{i:04d}"
        students.append((username, hashed_pw, full_name, student_id, "student"))

    cursor.executemany("""
        INSERT INTO users (username, password_hash, full_name, student_id, role)
        VALUES (?, ?, ?, ?, ?)
    """, students)
    print(f"[+] Đã tạo {student_count} tài khoản sinh viên giả lập (sv0001 -> sv{student_count:04d}).")

    # 4. Tạo danh sách học phần mở đăng ký
    sample_courses = [
        ("IT4010", "Mạng máy tính nâng cao & SDN", 3, "TS. Nguyễn Văn Hướng", 40, 0),
        ("IT4020", "Lập trình đường dữ liệu P4 & BMv2", 3, "ThS. Trần Văn Minh", 30, 0),
        ("IT4030", "An toàn mạng và Phòng chống DDoS", 3, "TS. Lê Thanh Sơn", 35, 0),
        ("IT4040", "Học máy trong phân tích lưu lượng mạng", 3, "TS. Hoàng Thị Mai", 25, 0),
        ("IT3050", "Hệ phân tán và Điện toán đám mây", 4, "ThS. Phạm Quốc Tuấn", 50, 0),
        ("IT3060", "Kiến trúc máy tính & Vi điều khiển", 3, "TS. Đặng Quang Huy", 45, 0)
    ]

    cursor.executemany("""
        INSERT INTO courses (course_code, course_name, credits, lecturer, max_seats, enrolled_seats)
        VALUES (?, ?, ?, ?, ?, ?)
    """, sample_courses)
    print(f"[+] Đã tạo {len(sample_courses)} học phần mở đăng ký.")

    conn.commit()
    conn.close()

    print("=" * 60)
    print("HOÀN TẤT KHỞI TẠO!")
    print(f"Mật khẩu mặc định cho toàn bộ tài khoản: {default_password}")
    print("Tài khoản thành viên:")
    for member in team_members:
        print(f"  - Username: {member[0]} | Tên: {member[2]} | Quyền: {member[4]}")
    print("Tài khoản sinh viên giả lập:")
    print(f"  - Username: sv0001 đến sv{student_count:04d}")
    print("=" * 60)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Khởi tạo cơ sở dữ liệu mẫu cho Victim Server")
    parser.add_argument("--count", type=int, default=50, help="Số lượng tài khoản sinh viên giả lập (mặc định: 50)")
    parser.add_argument("--password", type=str, default="SinhVien@2024!", help="Mật khẩu mặc định (mặc định: SinhVien@2024!)")
    args = parser.parse_args()

    seed_database(student_count=args.count, default_password=args.password)
