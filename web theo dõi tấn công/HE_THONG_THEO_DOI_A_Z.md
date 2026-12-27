# HỆ THỐNG THEO DÕI REAL-TIME — Hướng dẫn A–Z (chạy trên máy ảo)

> Biến đề tài thành **hệ thống có giao diện**: một dashboard web đọc **dữ liệu thật**
> từ controller và hiển thị real-time (phát hiện, mức chặn, LSR, nguồn bị chặn, biểu đồ).
> **Không cần cài gì thêm** — chỉ dùng Python 3 có sẵn.

## Nó hoạt động thế nào (rất đơn giản)
Controller đã ghi sẵn file `logs/realtime.csv` **mỗi giây** (features + `pred`, `level`,
`mode`, `lsr_recent`, `n_rules`, `suspects`, `cpu_pct`). Dashboard chỉ **đọc đuôi file này**
rồi vẽ ra. Không đụng gì vào code lõi.

```
[traffic/attack] → [switch P4 + controller] → ghi logs/realtime.csv → [server.py đọc] → [dashboard trên trình duyệt]
```

## Đặt file vào repo
Tạo thư mục `monitor/` trong repo, bỏ 2 file vào:
```
P4-SDN-DDOS/
└── monitor/
    ├── server.py        ← máy chủ web (Python chuẩn)
    └── dashboard.html   ← giao diện
```

## Chạy — đúng thứ tự (mở nhiều terminal / SSH)

**Terminal 1 — mạng + switch:**
```bash
cd ~/P4-SDN-DDOS && make run      # để nguyên ở mininet>
```

**Terminal 2 — controller (ghi realtime.csv):** trong `mininet>`, chạy controller trên host điều khiển, ví dụ:
```
mininet> h1 python3 controller/detector.py --p4info build/telemetry.p4.p4info.txtpb \
         --bmv2 build/telemetry.json --model models/rf.pkl \
         --mitigation targeted --feedback --out logs/realtime.csv &
```
*(Đổi `--mitigation`/`--model` để chạy B0/B1/B2/B3 như thường.)*

**Terminal 3 — dashboard:**
```bash
cd ~/P4-SDN-DDOS
python3 monitor/server.py --csv logs/realtime.csv --port 8080
```
→ Mở trình duyệt **trên máy ảo**: `http://localhost:8080`

## Xem dashboard TỪ XA (khi server đặt ở phòng máy / server thầy cấp)
Trên **máy cá nhân**, mở một "đường hầm" SSH đẩy cổng 8080 về máy mình:
```bash
ssh -L 8080:localhost:8080  tenuser@dia_chi_server
```
Rồi mở trình duyệt máy mình: `http://localhost:8080`. (Không cần mở cổng ra ngoài — an toàn.)

## Đổi phương thức tấn công → dashboard tự cập nhật
Dashboard phản ánh **bất cứ traffic nào** controller thấy. Trong `mininet>`, cho host tấn công (vd a1) chạy:

| Muốn tấn công kiểu | Lệnh (trong mininet>) |
|---|---|
| SYN flood | `a1 python3 traffic/attack_lab.py --type syn --server 10.0.0.100 --pps 2000 --duration 60` |
| SYN **giả mạo IP** | thêm `--spoof` vào lệnh SYN |
| UDP flood | `a1 python3 traffic/attack_lab.py --type udp --server 10.0.0.100 --mbps 8 --duration 60` |
| ACK / ICMP / HTTP (mở rộng) | `a1 bash experiments/run_attack_demo.sh 10.0.0.100` rồi chọn menu |

→ Vừa chạy lệnh, nhìn dashboard: `packet_rate`/`syn_rate` vọt lên, **Phát hiện** chuyển
"Tấn công (DDoS)", **Mức chặn** leo L0→L1→L2, **LSR** và trạng thái **website** đổi theo,
**nguồn bị chặn** hiện ra.

Đổi **cường độ**: chỉnh `--pps` (SYN) hoặc `--mbps` (UDP). Đổi **cách phòng thủ**: chạy lại
controller với `--mitigation none|coarse|targeted` (± `--feedback`) để so B0/B1/B2/B3.

## Dashboard hiển thị gì (đều từ realtime.csv)
- **Phát hiện** ← `pred` (0 = bình thường, khác 0 = tấn công)
- **Mức chặn** ← `level` (0/1/2) + `mode`
- **LSR** ← `lsr_recent` (tỉ lệ người dùng hợp lệ được phục vụ)
- **Tải controller** ← `cpu_pct`, `infer_ms`
- **Biểu đồ** ← `packet_rate`, `syn_rate`
- **Nguồn bị chặn** ← `suspects`, `n_rules`
- **Website** (sập/chập chờn/bình thường) suy từ `lsr_recent`

## An toàn (giữ nguyên)
Mọi tấn công chạy **bên trong Mininet trên máy ảo/server** — không ra mạng trường. Dashboard
chỉ đọc file, không gửi gì ra ngoài. Xem từ xa qua SSH tunnel, không mở cổng công khai.

## Lỗi thường gặp
| Hiện tượng | Cách xử lý |
|---|---|
| Dashboard báo "chưa thấy file log" | Controller chưa chạy, hoặc sai đường dẫn `--csv` (phải trùng `--out` của controller) |
| Số không nhúc nhích | Chưa có traffic — chạy một lệnh tấn công/traffic trong mininet |
| Mở từ xa không được | Kiểm tra lệnh `ssh -L 8080:localhost:8080`; đổi cổng nếu 8080 bận |
| `Address already in use` | Đổi `--port` sang 8090… |

---
*Đây là lớp "sản phẩm" đặt trên lõi nghiên cứu — hợp cho cuộc thi rèn nghề, mà không thay đổi
gì phần NCKH đã chạy. Muốn thêm nút bấm chạy tấn công ngay trên web, hoặc thêm biểu đồ
entropy/số nguồn, báo mình.*
