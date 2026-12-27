import os
from datetime import timedelta
from dotenv import load_dotenv

# Tải cấu hình từ file .env nếu có
load_dotenv()

class Config:
    """Cấu hình ứng dụng máy chủ thử nghiệm SDN/P4"""
    # Khóa bí mật cho Session và CSRF
    SECRET_KEY = os.getenv("SECRET_KEY", "p4-victim-default-secret-key-change-me-2026")

    # Địa chỉ IP và Port lắng nghe
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "8080"))

    # Đường dẫn cơ sở dữ liệu SQLite
    DATABASE_PATH = os.getenv("DATABASE_PATH", "victim.db")

    # File log CSV (để trống để tắt ghi log nhằm tiết kiệm I/O)
    LOG_FILE = os.getenv("LOG_FILE", "access.log")

    # Bật/tắt Rate Limit ở tầng ứng dụng (mặc định tắt để thử nghiệm khả năng của P4 switch)
    APP_RATE_LIMIT = os.getenv("APP_RATE_LIMIT", "off").lower() in ("on", "true", "1")

    # Cấu hình Cookie phiên làm việc (Session)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "False").lower() in ("true", "1")
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=60)

    # Bảo vệ CSRF qua Flask-WTF
    WTF_CSRF_TIME_LIMIT = 3600  # 1 giờ
