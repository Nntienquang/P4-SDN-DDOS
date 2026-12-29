# Hướng dẫn: Sửa kịch bản tấn công, thêm máy tấn công & cách hệ thống nhận biết

Tài liệu này trả lời 3 câu hỏi: (A) làm sao thay đổi/sửa kịch bản tấn công, (B) nếu
thêm máy tấn công trong Mininet thì topo có thay đổi không (và hình trên dashboard),
(C) hệ thống "nhận biết" tấn công bằng cách nào — có phải sửa đổi lưu lượng không.

---

## A. Thay đổi & sửa kịch bản tấn công

Mỗi kịch bản là 1 file YAML trong `configs/scenarios/`. Cấu trúc:

```yaml
name: S4_udp_flood        # tên hiển thị
duration: 120             # tổng thời lượng (giây)
probe_rate: 5             # probe đo độ sẵn sàng (req/giây)
phases:                   # các pha chạy theo mốc thời gian (có thể chồng nhau)
  - {kind: normal, start: 0,  end: 30,  hosts: [h1,h2,h3], clients: 3}
  - {kind: udp,    start: 30, end: 90,  hosts: [a1,a2,a3], mbps: 8}
  - {kind: normal, start: 30, end: 120, hosts: [h1,h2,h3], clients: 3}
```

### Sửa gì để đổi "cường độ" / "kiểu" tấn công
| Muốn đổi | Sửa chỗ nào |
|----------|-------------|
| Loại tấn công | `kind:` của pha (xem bảng dưới) |
| Mạnh/yếu | `pps` (SYN/ACK/FIN/RST/ICMP), `mbps` (UDP), `conc` (HTTP/Slow) |
| Dài/ngắn, thời điểm | `start`, `end`, `duration` |
| Dùng mấy máy tấn công | danh sách `hosts: [a1,a2,a3]` (phải ≤ `n_attack` trong topology) |
| Giả mạo IP nguồn | thêm `spoof: true` (chỉ cho syn/ack/fin/rst/icmp/udp) |
| Số người dùng thật | `clients` (normal) hoặc `peak` (flash) |

### Bảng `kind` (loại pha) và tham số
| kind | Ý nghĩa | Tham số |
|------|---------|---------|
| `normal` | người dùng bình thường | `clients` |
| `flash` | Flash Crowd (người thật tăng vọt) | `peak` |
| `syn` | SYN flood (L4) | `pps`, `spoof` |
| `ack`/`fin`/`rst` | ACK/FIN/RST flood (L4) | `pps`, `spoof` |
| `icmp` | ICMP flood (L3) | `pps`, `spoof` |
| `udp` | UDP flood (L3/4) | `mbps`, `spoof` |
| `http` | HTTP GET flood (L7) | `conc` |
| `slow` | Slowloris (L7) | `conc` |

### Tạo kịch bản mới (ví dụ ACK flood mạnh hơn)
```bash
cat > configs/scenarios/S11.yaml << 'EOF'
name: S11_ack_strong
duration: 120
probe_rate: 5
phases:
  - {kind: normal, start: 0,  end: 30, hosts: [h1,h2,h3], clients: 3}
  - {kind: ack,    start: 30, end: 90, hosts: [a1,a2,a3], pps: 4000}
  - {kind: normal, start: 30, end: 120, hosts: [h1,h2,h3], clients: 3}
EOF
```
Chạy để ghi dữ liệu (xem mục A cuối):
```bash
make build && make topo
sudo env "PATH=$PATH" P4_UTILS="$P4_UTILS" python3 experiments/run_matrix.py \
    --scenarios S11 --baselines B0 B3 --seeds 99 --out results
```
Rồi F5 dashboard → kịch bản mới xuất hiện trong dropdown.

> Mọi tấn công chỉ chạy trong Mininet cô lập (đích `10.0.0.100`), `traffic/safety.py`
> chặn mọi IP ngoài dải private. Không ra mạng thật.

---

## B. Thêm máy tấn công trong Mininet — topo có thay đổi không?

**Có 2 thứ "topo" khác nhau, đừng nhầm:**

### B.1. Topo THẬT của testbed (Mininet) — CÓ thay đổi
Số máy tấn công nằm ở `configs/topology.yaml`:
```yaml
n_attack: 3     # so host tan cong a1..a3
```
Tăng lên (ví dụ `n_attack: 5`) rồi dựng lại:
```bash
sed -i 's/^n_attack:.*/n_attack: 5/' configs/topology.yaml
make topo
```
→ Testbed **thật sự có thêm host** a4, a5. Nếu kịch bản dùng `hosts: [a1,a2,a3,a4,a5]` thì cả 5 máy cùng tấn công → **lưu lượng mạnh hơn, nhiều nguồn hơn** → dữ liệu (packet_rate, source_count, entropy...) và kết quả (LSR, phát hiện) **đều phản ánh điều đó**. Đây là thay đổi thật, có tác dụng.

> Lưu ý: `hosts` trong kịch bản phải ≤ `n_attack`. Nếu kịch bản gọi `a4` mà
> `n_attack` chỉ có 3 → lỗi `KeyError: 'a4'`.

### B.2. HÌNH mô phỏng topo trên dashboard — KHÔNG tự thay đổi
Phần "Mô phỏng trực quan luồng tấn công & phòng thủ (topo Mininet)" trong dashboard là
**hình minh hoạ CỐ ĐỊNH** (code cứng trong `monitor/dashboard.html`): luôn vẽ đúng
**a1, a2, nhóm người dùng h1–h10, switch, server**. Cường độ hạt bay phản ánh trạng
thái tấn công, **nhưng số node vẽ ra không đổi** dù bạn tăng `n_attack`.

→ Tóm lại: **thêm máy tấn công ⇒ testbed thật + dữ liệu đổi; HÌNH trên dashboard vẫn chỉ vẽ a1/a2.**

**Muốn hình vẽ đúng số máy tấn công thật** thì phải sửa `monitor/dashboard.html`:
- Biến `NODE` và `sN` (khoảng dòng 247–257): thêm `a3,a4,...` với toạ độ.
- Hai danh sách `['a1','a2','users']` và `['a1','a2','users','sw','srv']` (dòng ~289, 297):
  thêm `a3,a4,...` để vẽ đường + node.
- Panel điều khiển tấn công (dòng ~98) cũng đang cứng `a1+a2` — thêm lựa chọn nếu cần.

(Nếu muốn, mình có thể sửa cho dashboard **tự đọc số máy tấn công** từ dữ liệu và vẽ
động — nói mình làm, sẽ push git.)

---

## C. Hệ thống "nhận biết" tấn công bằng cách nào? Có sửa đổi lưu lượng không?

Có **2 giai đoạn tách biệt**: *phát hiện* (chỉ đọc) và *giảm thiểu* (có tác động).

### C.1. Phát hiện (detection) — CHỈ ĐO, KHÔNG sửa lưu lượng
Switch P4 **đếm** các chỉ số của lưu lượng đi qua (không đổi nội dung gói). Mỗi cửa sổ
thời gian, controller (`controller/detector.py`) lấy ra **8 đặc trưng** (`controller/features.py`):

| Đặc trưng | Ý nghĩa | Vì sao hữu ích |
|-----------|---------|----------------|
| `packet_rate` | gói/giây | tăng vọt khi có flood **hoặc** flash crowd (một mình không đủ phân biệt) |
| `byte_rate` | byte/giây | phân biệt gói nhỏ (SYN) vs gói lớn (UDP payload) |
| `syn_rate` | gói SYN/giây | cao bất thường khi SYN flood |
| `udp_rate` | gói UDP/giây | cao khi UDP flood |
| `syn_ack_ratio` | tỉ lệ SYN/ACK | **đặc trưng quan trọng nhất**: người thật hoàn tất bắt tay (tỉ lệ bình thường); SYN flood gửi SYN mà gần như không ACK → tỉ lệ tụt |
| `source_count` | số nguồn ước lượng | botnet/giả mạo → nhiều nguồn |
| `source_entropy` | độ phân tán nguồn | tấn công rải nguồn → entropy cao |
| `growth_slope` | độ dốc tăng lưu lượng | tấn công thường tăng đột ngột hơn flash crowd |

8 đặc trưng này đưa vào **mô hình Random Forest** (B2/B3) → phân loại **bình thường /
flash crowd / DDoS**. (Baseline B1 chỉ dùng ngưỡng tĩnh trên `packet_rate`.)

**Mấu chốt phân biệt Flash Crowd vs DDoS:** cả hai đều làm `packet_rate` tăng vọt, nên
không thể chỉ nhìn lưu lượng tổng. Phải dựa vào **hành vi**: `syn_ack_ratio` thấp,
`source_entropy`/`source_count` bất thường, `growth_slope` dốc → DDoS; ngược lại →
flash crowd (người thật). → giai đoạn này **chỉ đọc/đo**, hoàn toàn không sửa lưu lượng.

### C.2. Giảm thiểu (mitigation) — CÓ tác động lên luồng (chặn/drop)
Khi đã phán đoán là tấn công, hệ thống **tác động lên việc chuyển gói** (không đổi nội
dung gói, chỉ quyết định cho qua hay chặn). Mức độ theo `--mitigation`:

| Mức | Cách làm | Baseline |
|-----|----------|----------|
| `none` | chỉ ghi log, không chặn | B0 |
| `coarse` | **giới hạn tốc độ THÔ** mọi gói SYN/UDP chung một hạn mức | B1, B2 |
| `targeted` | **chặn THEO CỔNG VÀO** nơi có hành vi tấn công, chừa cổng của người thật | B3 (đề xuất) |

Và chặn **đa tầng** theo mức độ (hysteresis để không giật):
- **L0** — chỉ theo dõi (chưa chặn).
- **L1** — chặn thô / hạn chế một phần.
- **L2** — chặn mạnh/có mục tiêu.

B3 còn có **vòng phản hồi LSR** (`--feedback`): đo tỉ lệ người thật được phục vụ từ
probe rồi điều chỉnh mức chặn, để **chặn tấn công mà vẫn giữ người thật** (LSR cao).

→ Vậy trả lời trực tiếp: **phát hiện = chỉ đọc lưu lượng (không sửa); giảm thiểu = có
tác động — switch P4 DROP/giới hạn gói tấn công (theo cổng vào với B3), cho gói hợp lệ
đi tiếp.** Hệ thống không chỉnh sửa nội dung gói, mà quyết định cho qua hay chặn.

### C.3. Nhìn thấy "nhận biết" trên dashboard
- Ô **PHÁT HIỆN**: Bình thường / Flash Crowd / Tấn công (kết quả mô hình).
- Ô **MỨC CHẶN**: L0 → L1 → L2 (giai đoạn giảm thiểu đang áp dụng).
- Ô **LSR**: % người thật được phục vụ (hiệu quả của giảm thiểu).
- Biểu đồ `syn_rate` thấp trong khi `packet_rate` cao ⇒ dấu hiệu flash crowd, không phải SYN flood.

---

## Tóm tắt

- **Sửa kịch bản** = sửa YAML trong `configs/scenarios/` (đổi `kind`, `pps`/`mbps`/`conc`, thời gian, `hosts`).
- **Thêm máy tấn công** = tăng `n_attack` trong `configs/topology.yaml` + `make topo` → **testbed thật đổi**; **hình trên dashboard KHÔNG đổi** (cố định a1/a2, phải sửa `dashboard.html` nếu muốn).
- **Nhận biết** = đọc 8 đặc trưng lưu lượng → Random Forest phân loại (không sửa lưu lượng); **giảm thiểu** mới tác động: switch chặn/giới hạn gói tấn công theo cổng vào, giữ người thật.
