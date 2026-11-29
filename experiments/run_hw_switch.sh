#!/usr/bin/env bash
# run_hw_switch.sh — Dựng switch P4 (BMv2) trên CARD MẠNG THẬT cho demo phần cứng.
# (gắn với TRIEN_KHAI_PHAN_CUNG_A_Z.md). CHẠY TRÊN LAPTOP A trong máy ảo P4.
#
# ⚠️ PHẦN NÂNG CAO — cần chỉnh đúng tên card + MAC của 3 máy rồi test nhiều lần.
#    Giữ bản mô phỏng + video làm phương án an toàn.
#
# CÁCH DÙNG:
#   1) Sửa 5 biến dưới đây cho khớp máy nhóm (xem bằng `ip link` trên mỗi máy).
#   2) cd ~/P4-SDN-DDOS && make build        (tạo build/telemetry.json)
#   3) sudo bash experiments/run_hw_switch.sh
set -eu

# ====== CHỈNH 5 BIẾN NÀY ======
IF_B="ens37"                 # card trên Laptop A nối tới Laptop B (khách)
IF_C="ens38"                 # card trên Laptop A nối tới Laptop C (kẻ tấn công)
MAC_B="AA:BB:CC:00:00:0B"    # MAC card của Laptop B
MAC_C="AA:BB:CC:00:00:0C"    # MAC card của Laptop C
MAC_SRV="AA:BB:CC:00:00:64"  # MAC của server (veth-srv-h, tự đặt cũng được)
# ==============================

ROOT="$HOME/P4-SDN-DDOS"; cd "$ROOT"
JSON="build/telemetry.json"
[ -f "$JSON" ] || { echo "[LỖI] chưa có $JSON — chạy 'make build' trước."; exit 1; }

echo "== 1) Tạo server nội bộ qua veth (cổng 2) =="
sudo ip link add veth-srv type veth peer name veth-srv-h 2>/dev/null || true
sudo ip link set veth-srv up; sudo ip link set veth-srv-h up
sudo ip addr add 10.0.0.100/24 dev veth-srv-h 2>/dev/null || true
sudo ip link set veth-srv-h address "$MAC_SRV" 2>/dev/null || true
( cd /tmp && echo "<h1>Demo DDoS Defense - Nhom NCKH</h1>" > index.html
  sudo pkill -f "http.server 80" 2>/dev/null || true
  sudo nohup python3 -m http.server 80 --bind 10.0.0.100 >/tmp/websrv.log 2>&1 & )
echo "   server web chạy ở 10.0.0.100:80"

echo "== 2) Khởi động BMv2 trên 2 card thật + veth =="
sudo pkill -f simple_switch_grpc 2>/dev/null || true; sleep 1
sudo nohup simple_switch_grpc \
  -i 0@"$IF_B" -i 1@"$IF_C" -i 2@veth-srv \
  --thrift-port 9090 -- --grpc-server-addr 0.0.0.0:50051 \
  "$JSON" >/tmp/bmv2.log 2>&1 &
sleep 3
echo "   BMv2 PID: $(pgrep -f simple_switch_grpc | head -1)  (log: /tmp/bmv2.log)"

echo "== 3) Nạp bảng forward ipv4_lpm (IP đích -> MAC + cổng) =="
simple_switch_CLI --thrift-port 9090 <<EOF
table_add MyIngress.ipv4_lpm MyIngress.ipv4_forward 10.0.0.11/32 => $MAC_B 0
table_add MyIngress.ipv4_lpm MyIngress.ipv4_forward 10.0.0.13/32 => $MAC_C 1
table_add MyIngress.ipv4_lpm MyIngress.ipv4_forward 10.0.0.100/32 => $MAC_SRV 2
EOF
echo "   đã nạp 3 entry forward."

cat <<EOF

== XONG phần switch. Bước tiếp theo ==
- Laptop B (10.0.0.11) và C (10.0.0.13): đặt IP tĩnh + chạy traffic (xem TRIEN_KHAI_PHAN_CUNG_A_Z.md phần 4).
- Chạy bộ não (controller) để bật phòng thủ:
    python3 controller/detector.py --p4info build/telemetry.p4.p4info.txtpb \\
      --bmv2 $JSON --model models/rf.pkl --feedback --out logs/hw.csv
- Kiểm tra: từ Laptop B mở http://10.0.0.100/  (phải thấy trang).
Nếu lỗi: xem /tmp/bmv2.log ; kiểm tra tên card (ip link) và MAC đã đúng chưa.
EOF
