# Quy trình chạy Demo (hướng dẫn cho thành viên)

Có 2 bản demo:
- **Bản REPLAY** — đơn giản, chắc chắn, chỉ phát lại dữ liệu đã ghi. Nên dùng khi chỉ cần trình chiếu.
- **Bản LIVE** — thực tế: web thật sập/sống theo tấn công, bấm nút tấn công, đổi baseline B0–B3, xem gói tin thật. Ấn tượng hơn nhưng nặng hơn (chạy testbed).

> Thông tin server: `cntt_dhv@100.106.11.122` (qua Tailscale). Mật khẩu hỏi anh/chị trong nhóm.
> **Lưu ý chung:** gõ mật khẩu ở ô đăng nhập (đừng gõ như lệnh, đừng dán lên chat). **Đừng nhấn Ctrl+Z** (treo tiến trình, giữ cổng) — muốn dừng dùng Ctrl+C hoặc script stop.

---

## 0. Kết nối + cập nhật code (làm 1 lần mỗi phiên)

Trên laptop, mở **PowerShell**, mở tunnel + đăng nhập (cửa sổ này vừa là đường hầm vừa là shell server — để nguyên nó mở suốt buổi):
```
ssh -L 8080:127.0.0.1:8080 -L 8088:127.0.0.1:8088 -L 8090:127.0.0.1:8090 cntt_dhv@100.106.11.122
```
(Nếu báo `REMOTE HOST IDENTIFICATION HAS CHANGED`: chạy `ssh-keygen -R 100.106.11.122` rồi SSH lại.)

Khi đã vào server, cập nhật code:
```
cd ~/P4-SDN-DDOS
git checkout -- configs/topology.yaml 2>/dev/null; git pull origin main
```

---

## A. BẢN REPLAY (đơn giản)

Trên server (trong cửa sổ tunnel ở trên):
```
bash scripts/demo_start.sh
```
Mở trình duyệt (Chrome) trên laptop:
- **http://localhost:8080** — dashboard (chọn kịch bản trong dropdown; so **B0** vs **B3**, SYN/UDP/ACK/ICMP/HTTP/Slow…)
- **http://localhost:8090** — web nạn nhân (đăng nhập `sv0001` / `SinhVien@2024!`)

Dừng: `bash scripts/demo_stop.sh`

---

## B. BẢN LIVE (thực tế — khuyên cho demo chính)

Trên server:
```
bash scripts/demo_live.sh
```
- Nhập mật khẩu sudo khi hỏi.
- Script tự dựng: testbed + web victim (gunicorn) + controller (mặc định **B3**) + gateway + bắt gói tin.
- **Trên RAM lỗi có thể phải chạy lại 1–2 lần** (script có tự retry). Chờ in ra:
  `[live] controller (B3) OK`, `[ok] dashboard 8080`, `[ok] gateway 8088`.

Mở trình duyệt trên laptop:
- **http://localhost:8080** — dashboard LIVE: nút **Tấn công** (8 loại) + ô **Phòng thủ (B0/B1/B2/B3)** + **bảng gói tin thật** + mô phỏng + trạng thái web.
- **http://localhost:8088** — **web victim thật, đi qua switch P4** (đây là cái "sập/sống" theo tấn công).

### Kịch bản demo (tất cả bấm trên dashboard 8080)
1. Ô **Phòng thủ = B3**. Bấm **Tấn công** (vd SYN, PPS ~1000). → Bảng gói tin đổ gói đỏ, Phát hiện = "Tấn công", nhưng **refresh 8088 web vẫn SỐNG** (được bảo vệ), LSR cao.
2. Đổi **Phòng thủ = B0**, **đợi ~10–15s** (controller khởi động lại). Bấm **Tấn công**. → **refresh 8088 web SẬP** (không phòng thủ), LSR tụt.
3. Đổi lại **B3**, đợi ~10–15s → **web sống lại**. (Thử **B1/B2** để so sánh mức trung gian.)
4. Bấm **Dừng** khi xong.

Dừng tất cả: `bash scripts/demo_live_stop.sh`

### Cho nhiều người cùng xem web (tùy chọn)
- Mỗi người tự mở tunnel: `ssh -L 8088:127.0.0.1:8088 cntt_dhv@100.106.11.122` → `http://localhost:8088`.
- Hoặc mở web cho cả Tailscale (trên server):
  `sudo pkill -9 -f victim_gateway.py; sudo nohup python3 monitor/victim_gateway.py --port 8088 --host 100.106.11.122 >/tmp/live_gw.log 2>&1 &`
  → mọi người trong Tailscale vào **http://100.106.11.122:8088** (không cần tunnel).

---

## C. Giải thích nhanh để trả lời hội đồng

- **4 baseline:** B0 không phòng thủ · B1 ngưỡng tĩnh + chặn thô · B2 ML + chặn thô · B3 (nhóm) ML + chặn mục tiêu + phản hồi LSR.
- **"Chặn" = switch DROP gói tấn công** (không gửi cờ) → trên bảng gói tin, cơn SYN flood tới server **giảm/tắt** khi bật defense. Panel "Nguồn bị chặn" hiện số luật chặn.
- **LSR** = tỉ lệ người dùng hợp lệ được phục vụ (mục tiêu đề tài). Số định lượng (~98% với B3) lấy từ **replay** (trang chuẩn hoá); **live** dùng web gunicorn để minh hoạ "web thật được bảo vệ".
- **Web qua gateway** = request đi qua switch như người dùng nội bộ hợp lệ (probe 10.0.0.200); IP máy thật được cách ly, không vào thí nghiệm.

---

## D. Xử lý sự cố nhanh

| Hiện tượng | Cách xử lý |
|---|---|
| `Address already in use` (cổng bận) | `bash scripts/demo_live_stop.sh` (hoặc `demo_stop.sh`) rồi chạy lại |
| Testbed/controller chưa lên (RAM) | Chạy lại script (có retry). Xem `/tmp/live_net.log`, `/tmp/live_sup.log`, `/tmp/live_ctrl.log` |
| Đổi baseline không ăn | Đợi ~10–15s; xem `/tmp/live_sup.log` |
| Web 8088 "refused/timed out" | Web chưa lên hoặc đang bị đánh mạnh. Xem `/tmp/srv.log`. Hạ PPS hoặc chọn B3 |
| Bảng gói tin trống | `tail /tmp/live_pkt.log`; kiểm tra tên interface `ip -br link \| grep s1-eth` |
| `REMOTE HOST IDENTIFICATION CHANGED` | `ssh-keygen -R 100.106.11.122` rồi SSH lại |
| Mất mạng/laptop tắt | Việc chạy trong server (nền), vào lại là tiếp tục. **Dữ liệu không mất** (ổ server + đã push git) |

**Backup chắc chắn:** nếu bản LIVE trục trặc giữa demo → dùng ngay **bản REPLAY** (`bash scripts/demo_start.sh`) để trình chiếu, vẫn đủ kể câu chuyện.
