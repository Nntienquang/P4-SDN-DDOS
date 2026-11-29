# Dockerfile — tái lập môi trường phân tích/ML của đề tài (góp ý #12).
# LƯU Ý: image này dùng để chạy lại phần DỮ LIỆU/ML/PHÂN TÍCH & sinh hình/bảng
# (không chứa BMv2/Mininet — phần đó chạy trên máy ảo P4 tutorial).
#
# Build:  docker build -t p4ddos-analysis .
# Chạy :  docker run --rm -v "$PWD":/work p4ddos-analysis make analyze
FROM python:3.11-slim

WORKDIR /work
RUN apt-get update && apt-get install -y --no-install-recommends make \
    && rm -rf /var/lib/apt/lists/*

# Cài đúng phiên bản thư viện phân tích (ghim để tái lập)
RUN pip install --no-cache-dir \
    numpy==1.26.4 pandas==2.2.2 scikit-learn==1.5.1 \
    scipy==1.13.1 matplotlib==3.9.0

COPY . /work
CMD ["bash"]
