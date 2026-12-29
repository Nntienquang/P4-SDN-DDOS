# Hướng dẫn: Kịch bản tấn công, chỉnh Mininet & mở Web nạn nhân

Tài liệu này giải thích đầy đủ các kịch bản, baseline, cách chỉnh topology Mininet,
cách thêm/chạy các loại tấn công khác (ngoài SYN flood), và cách mở website được bảo
vệ để test. Áp dụng cho repo chạy trên server (Ubuntu 24.04, P4 cài bằng gói prebuilt).

> **An toàn (bắt buộc):** mọi tấn công CHỈ chạy trong Mininet cô lập, đích là IP lab
> nội bộ `10.0.0.100`. File `traffic/safety.py` chặn mọi IP ngoài dải private. KHÔNG
> bao giờ hướng traffic ra mạng trường/Internet.

---

## 1. Toàn cảnh: Kịch bản (S) × Baseline (B) × seed

Mỗi lần chạy = một tổ hợp **Scenario × Baseline × seed**, lưu vào `results/<S>_<B>_seed<k>/`.
Dashboard đọc các thư mục này để phát lại.

### 1.1. Baseline (cách phòng thủ) — định nghĩa trong `experiments/run_matrix.py`

| Mã | Ý nghĩa |
|----|---------|
| **B0** | Không phòng thủ — detector chỉ GHI LOG đặc trưng (dùng để thu dataset / làm mốc "sập") |
| **B1** | Ngưỡng tĩnh trên packet_rate + rate-limit THÔ theo loại gói (SYN/UDP) |
| **B2** | Mô hình ML (Random Forest) + rate-limit THÔ theo loại gói |
| **B3** | Mô hình ML + chặn CHỌN LỌC theo cổng vào + vòng phản hồi LSR (**hệ thống đề xuất của nhóm**) |

So sánh ý nghĩa: **B1↔B2** = đóng góp của bộ phát hiện; **B2↔B3** = đóng góp của cơ chế giảm thiểu.

### 1.2. Scenario (tình huống) — file trong `configs/scenarios/*.yaml`

| File | Tên | Nội dung |
|------|-----|----------|
| S1 | S1_normal | Chỉ lưu lượng bình thường (mốc nền) |
| S2 | S2_flash_only | **Flash Crowd** — người dùng THẬT tăng đột biến (không phải tấn công) |
| S3 | S3_syn_flood | **SYN flood** (DDoS L4) |
| S3S | S3S_syn_flood_spoofed | SYN flood **giả mạo IP nguồn** (kiểm chứng chặn theo cổng vào) |
| S4 | S4_udp_flood | **UDP flood** (DDoS L3/4) |
| S5 | S5_flash_plus_ddos | **Flash Crowd + DDoS đồng thời** (kịch bản chính — đo thiệt hại liên đới) |
| S6 | S6_background_shift | Nền Normal đổi mức theo giai đoạn (đánh giá ngưỡng thích ứng) |
| **S7** | S7_ack_flood | **ACK flood** (L4) — *mới thêm* |
| **S8** | S8_icmp_flood | **ICMP flood** (L3) — *mới thêm* |
| **S9** | S9_http_flood | **HTTP GET flood** (L7, ApacheBench) — *mới thêm* |
| **S10** | S10_slowloris | **Slowloris** (L7, băng thông thấp giữ kết nối dở) — *mới thêm* |

---

## 2. Cấu trúc một file kịch bản (YAML)

Ví dụ `configs/scenarios/S3.yaml`:

```yaml
name: S3_syn_flood      # tên hiển thị
duration: 120           # tổng thời lượng (giây)
probe_rate: 5           # tần suất probe đo độ sẵn sàng (req/giây)
phases:                 # các pha, chạy song song theo mốc thời gian
  - {kind: normal, start: 0,  end: 30,  hosts: [h1,h2,h3], clients: 3}
  - {kind: syn,    start: 30, end: 90,  hosts: [a1,a2,a3], pps: 2000}
  - {kind: normal, start: 30, end: 120, hosts: [h1,h2,h3], clients: 3}
```

**Các loại pha (`kind`) và tham số:**

| kind | Ý nghĩa | Tham số | Host dùng |
|------|---------|---------|-----------|
| `normal` | Người dùng bình thường | `clients` (số client) | h1..h10 |
| `flash` | Flash Crowd (người thật tăng vọt) | `peak` (đỉnh) | h1..h10 (càng nhiều host càng đa dạng nguồn) |
| `syn` | SYN flood | `pps` (gói/giây), `spoof: true` (giả IP) | a1,a2,... |
| `udp` | UDP flood | `mbps` (Mbps trần) | a1,a2,... |
| `ack`/`fin`/`rst` | ACK/FIN/RST flood (L4) | `pps` | a1,a2,... |
| `icmp` | ICMP flood (L3) | `pps` | a1,a2,... |
| `http` | HTTP GET flood (L7) | `conc` (số kết nối) | a1,a2,... |
| `slow` | Slowloris (L7) | `conc` | a1,a2,... |

> Các pha có thể **chồng thời gian** (ví dụ S5: `flash` và `syn` cùng chạy) để mô phỏng
> tấn công lẫn trong lưu lượng thật.

---

## 3. Chỉnh sửa topology Mininet

### 3.1. Sửa quy mô mạng — `configs/topology.yaml`

```yaml
subnet: "10.0.0"        # dải IP lab (PHẢI khớp traffic/safety.py)
n_legit: 10             # số host hợp lệ h1..h10
n_attack: 2             # số host tấn công a1..a2  (tăng nếu kịch bản dùng a3, a4...)
server_octet: 100       # srv = 10.0.0.100
probe_octet: 200        # probe = 10.0.0.200
link_bw_mbps: 20        # băng thông link host-switch
server_bw_mbps: 10      # link tới server = nút cổ chai (để DDoS gây hại rõ)
link_delay: "2ms"
```

Sau khi sửa, sinh lại topology:
```bash
python3 mininet/build_topo.py      # tạo build/topology.json + s1-runtime.json
```

> **Lưu ý:** nếu một kịch bản dùng host `a3` thì `n_attack` phải ≥ 3. Các kịch bản mẫu
> mới (S7–S10) dùng `a1,a2` nên chạy được với `n_attack: 2` mặc định.

### 3.2. Logic topology — `mininet/build_topo.py`
File này đọc `topology.yaml` và dựng: 1 switch BMv2 (`s1`), các host hợp lệ `h*`, host
tấn công `a*`, server `srv`, probe `probe`. Muốn đổi cách đấu nối/băng thông từng link
thì sửa ở đây.

### 3.3. Luồng chạy testbed — `mininet/run_net.py`
File này: dựng Mininet, nạp pipeline P4 vào switch, rồi theo `phases` của kịch bản mà
gọi `traffic/legit.py` (normal/flash) hoặc `traffic/attack_lab.py` (các loại tấn công).

---

## 4. Thêm một loại tấn công MỚI vào kịch bản

Công cụ sinh tấn công `traffic/attack_lab.py` **đã hỗ trợ sẵn 8 loại**:
`syn, ack, fin, rst, udp, icmp, http, slow`. Và `mininet/run_net.py` **đã được nối dây
cho cả 8 loại** (bản cập nhật này). Nên để thêm một loại vào kịch bản, bạn **chỉ cần
viết file YAML** với `kind` tương ứng — ví dụ ACK flood:

```yaml
name: S7_ack_flood
duration: 120
probe_rate: 5
phases:
  - {kind: normal, start: 0,  end: 30, hosts: [h1,h2,h3], clients: 3}
  - {kind: ack,    start: 30, end: 90, hosts: [a1,a2], pps: 2000}
  - {kind: normal, start: 30, end: 120, hosts: [h1,h2,h3], clients: 3}
```

**Nếu sau này cần một công cụ tấn công hoàn toàn mới** (chưa có trong 8 loại):
1. Thêm hàm `run_<ten>()` trong `traffic/attack_lab.py` (gọi công cụ chuẩn như hping3,
   có `assert_lab_target` + giới hạn rate + `timeout`).
2. Thêm `<ten>` vào `choices` của `--type` và nhánh dispatch trong `main()`.
3. Thêm nhánh `elif kind == "<ten>"` trong `mininet/run_net.py` (cả phần `params` và
   phần `h.cmd(... attack_lab.py --type <ten> ...)`).
4. Viết file kịch bản YAML dùng `kind: <ten>`.

**Công cụ cần có trên máy** (cài bằng apt, nhẹ RAM):
```bash
sudo apt-get install -y hping3 apache2-utils slowhttptest iperf3
```
(`apache2-utils` chứa `ab` cho HTTP flood; `slowhttptest` cho Slowloris.)

---

## 5. Chạy một kịch bản để GHI DỮ LIỆU cho dashboard

Dashboard hiện **chỉ hiện SYN flood** vì tới giờ **mới chạy & ghi các kịch bản SYN**.
Muốn dashboard có thêm loại khác (UDP, ACK, ICMP, HTTP, Slow...), phải **chạy kịch bản
đó để sinh dữ liệu** vào `results/`.

### 5.1. Chạy nhanh một kịch bản (ghi vào results/)
```bash
cd ~/P4-SDN-DDOS
export P4_UTILS=$HOME/tutorials/utils
make build                 # (nếu chưa build) biên dịch P4 -> build/telemetry.json
make topo                  # BẮT BUỘC: sinh mininet/topology.json (run_matrix cần file này)
sudo env "PATH=$PATH" P4_UTILS="$P4_UTILS" python3 experiments/run_matrix.py \
    --scenarios S4 --baselines B0 B3 --seeds 99 --out results
```
Đổi `--scenarios` thành `S7`, `S8`, `S9`, `S10`... để ghi các loại tấn công mới.
Chạy nhiều loại: `--scenarios S3 S4 S7 S8 --baselines B0 B3`.

### 5.2. Máy RAM lỗi → bọc tự chạy lại
Việc dựng testbed khá nặng, trên RAM lỗi có thể crash giữa chừng. Bọc retry:
```bash
for i in $(seq 1 10); do
  sudo env "PATH=$PATH" P4_UTILS="$P4_UTILS" python3 experiments/run_matrix.py \
      --scenarios S4 --baselines B0 B3 --seeds 99 --out results && break
  echo "crash, chay lai $i"; sudo mn -c 2>/dev/null; sleep 2
done
```
Sau khi có dữ liệu mới, F5 lại dashboard — dropdown sẽ có thêm run mới.

> **Trên máy RAM lỗi:** nếu dựng testbed cứ fail, cách chắc nhất để demo vẫn là
> **phát lại dữ liệu đã ghi** (các run SYN đang có). Dữ liệu các loại khác nên được
> ghi khi server đã thay RAM tốt.

---

## 6. Mở WEBSITE ĐƯỢC BẢO VỆ (victim-web) để test

`victim-web/` là một web Flask thật (cổng đăng ký học phần mô phỏng: đăng nhập, đăng ký
môn). Có thể chạy **độc lập** để xem/thử — nhẹ RAM, không cần dựng Mininet.

### 6.1. Cài thư viện (ưu tiên apt cho nhẹ RAM)
```bash
sudo apt-get install -y python3-flask python3-flask-wtf
```
(hoặc `pip install -r victim-web/requirements.txt --break-system-packages` nếu thiếu gói)

### 6.2. Khởi tạo dữ liệu mẫu + chạy
```bash
cd ~/P4-SDN-DDOS/victim-web
cp -n .env.example .env          # tạo cấu hình (PORT mặc định 8080)
python3 seed.py --count 50       # tạo 50 tài khoản sv0001..sv0050
python3 app.py                   # chạy web, lắng nghe cổng 8080
```
Tài khoản đăng nhập: `sv0001` … `sv0050`, mật khẩu mặc định `SinhVien@2024!`.

### 6.3. Xem từ laptop qua SSH tunnel (an toàn, không hở internet)
Mở tab terminal MỚI trên laptop:
```bash
ssh -L 8081:127.0.0.1:8080 cntt_dhv@100.106.11.122
```
Rồi mở trình duyệt: **http://localhost:8081**

> Dùng cổng laptop **8081** để không đụng cổng **8080** đang dùng cho dashboard. Nếu
> web chạy cổng khác, sửa `.env` (`PORT=...`) cho khớp.

### 6.4. Tạo tải thử (Flash Crowd / đo độ sẵn sàng)
```bash
# mô phỏng sinh viên đăng nhập + đăng ký môn (flash crowd hợp lệ):
python3 victim-web/tools/legit_users.py --help
# đo độ sẵn sàng /health & /login mỗi giây, xuất CSV:
python3 victim-web/tools/measure.py --help
```

---

## 7. Vì sao dashboard chỉ thấy `syn_rate`?

- Biểu đồ "Lưu lượng vào switch" vẽ `packet_rate` (tổng gói/giây) và `syn_rate` (gói
  SYN/giây). Với **SYN flood**, `syn_rate` vọt lên rõ.
- Với **UDP/ICMP flood**, `syn_rate` thấp nhưng `packet_rate` vẫn vọt — đó chính là
  dấu hiệu "không phải SYN". File `logs/realtime.csv` / dữ liệu run còn có thêm cột
  `udp_rate`, `source_entropy`, `syn_ack_ratio`... dùng cho mô hình.
- Muốn thấy các loại tấn công khác **trên dashboard**, hãy **chạy các kịch bản tương
  ứng** (mục 5) để ghi dữ liệu; dropdown sẽ có thêm run, và các chỉ số (Phát hiện,
  Mức chặn, LSR) phản ánh đúng từng loại.

---

## 8. Tóm tắt lệnh hay dùng

```bash
# build chương trình P4 (có retry nếu RAM lỗi)
for i in $(seq 1 12); do make build && break; sleep 1; done

# bật dashboard phát lại dữ liệu đã ghi
python3 monitor/server.py --data-dir results --host 127.0.0.1 --port 8080

# SSH tunnel xem dashboard (chạy trên laptop)
ssh -L 8080:127.0.0.1:8080 cntt_dhv@100.106.11.122      # -> http://localhost:8080

# chạy 1 kịch bản ghi dữ liệu mới
sudo env "PATH=$PATH" P4_UTILS="$P4_UTILS" python3 experiments/run_matrix.py \
    --scenarios S4 --baselines B0 B3 --seeds 99 --out results

# dọn Mininet nếu kẹt
sudo mn -c
```
