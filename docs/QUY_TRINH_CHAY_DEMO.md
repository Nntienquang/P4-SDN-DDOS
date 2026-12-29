# Quy trình chạy demo nhanh (khỏi mò)

## Cài 1 lần (môi trường đã có sẵn trên server; chỉ cần nếu web nạn nhân báo thiếu thư viện)
```bash
sudo apt-get install -y python3-flask python3-dotenv python3-requests
pip install Flask-WTF --break-system-packages        # flask-wtf không có gói apt trên Ubuntu 24.04
```

## Mỗi lần demo — 3 bước

### Bước 1 — TRÊN SERVER: bật cả dashboard + web nạn nhân bằng 1 lệnh
```bash
ssh cntt_dhv@100.106.11.122
cd ~/P4-SDN-DDOS
bash scripts/demo_start.sh
```
Script tự: dừng tiến trình cũ → bật Dashboard (8080) → bật Web nạn nhân (8090) → in hướng dẫn.
Cả 2 chạy nền (nohup), không chiếm terminal, không sợ Ctrl+Z.

### Bước 2 — TRÊN LAPTOP: mở 1 tunnel cho cả 2 cổng (1 lệnh)
```bash
ssh -L 8080:127.0.0.1:8080 -L 8090:127.0.0.1:8090 cntt_dhv@100.106.11.122
```
Để nguyên cửa sổ này (giữ đường hầm).

### Bước 3 — TRÊN LAPTOP: mở trình duyệt
- Dashboard phòng thủ: **http://localhost:8080**
- Web nạn nhân (cổng đăng ký học phần): **http://localhost:8090** — đăng nhập `sv0001` / `SinhVien@2024!`

## Dừng demo
```bash
bash scripts/demo_stop.sh
```

## Kịch bản demo (bấm gì, nói gì)
1. Dashboard → chọn **S3·B0·seed10** (SYN flood, không phòng thủ) → LSR 0%, website sập.
2. Đổi **S3·B3·seed10** (cùng tấn công, có hệ thống) → LSR ~100%, được chặn.
3. Đổi **S2·B3** (Flash Crowd) → Phát hiện "Bình thường", LSR cao → không chặn nhầm người thật.
   (Chỉ cho hội đồng: lưu lượng tăng vọt nhưng đường đỏ `syn_rate` vẫn thấp → không phải SYN flood.)
4. Web nạn nhân (8090) để minh hoạ "website thật được bảo vệ".

Các loại tấn công có dữ liệu: SYN (S3), UDP (S4), ACK (S7), ICMP (S8), HTTP (S9), Slowloris (S10),
Flash Crowd (S2), và các mức nền (S6). Mỗi loại có B0 (sập) và B3 (cứu).

## Khắc phục nhanh
- `Address already in use` (cổng bận) → `bash scripts/demo_stop.sh` rồi chạy lại `demo_start.sh`.
- Web 8090 không lên → xem `/tmp/victimweb.log` (thường thiếu `Flask-WTF` → chạy lệnh pip ở trên).
- SSH `REMOTE HOST IDENTIFICATION HAS CHANGED` → `ssh-keygen -R 100.106.11.122` rồi SSH lại.
- Mất mạng tạm → thử lại sau; **dữ liệu không mất** (nằm trên ổ server + đã push git).
