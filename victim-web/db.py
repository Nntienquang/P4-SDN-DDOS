import sqlite3
from flask import g
from config import Config

def get_db():
    """Lấy kết nối SQLite cho từng request (thread-safe theo context của Flask)"""
    if "db" not in g:
        g.db = sqlite3.connect(
            Config.DATABASE_PATH,
            detect_types=sqlite3.PARSE_DECLTYPES,
            timeout=10.0  # Chờ tối đa 10s nếu DB đang bị khóa bởi tiến trình khác
        )
        # Bật foreign keys và chế độ trả về row dạng từ điển
        g.db.execute("PRAGMA foreign_keys = ON;")
        # Dùng WAL mode (Write-Ahead Logging) để tăng tốc đọc/ghi đồng thời trong testbed
        g.db.execute("PRAGMA journal_mode = WAL;")
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(e=None):
    """Đóng kết nối DB khi request kết thúc"""
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db(db_path=None):
    """Khởi tạo cấu trúc các bảng trong cơ sở dữ liệu"""
    path = db_path or Config.DATABASE_PATH
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA journal_mode = WAL;")
    cursor = conn.cursor()

    # Bảng người dùng (Users)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        full_name TEXT NOT NULL,
        student_id TEXT,
        role TEXT NOT NULL DEFAULT 'student',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Bảng học phần mở đăng ký (Courses)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_code TEXT UNIQUE NOT NULL,
        course_name TEXT NOT NULL,
        credits INTEGER NOT NULL,
        lecturer TEXT NOT NULL,
        max_seats INTEGER NOT NULL,
        enrolled_seats INTEGER NOT NULL DEFAULT 0
    );
    """)

    # Bảng đăng ký học phần của sinh viên (Enrollments)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS enrollments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        course_id INTEGER NOT NULL,
        enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(user_id, course_id),
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE
    );
    """)

    # Chỉ mục giúp tối ưu truy vấn khi số lượng request tăng vọt (Flash crowd)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_enrollments_user ON enrollments(user_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_enrollments_course ON enrollments(course_id);")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Khởi tạo cấu trúc cơ sở dữ liệu SQLite thành công.")
