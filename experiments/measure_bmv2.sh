#!/usr/bin/env bash
# measure_bmv2.sh — Đo baseline BMv2 theo góp ý chuyên gia #6.
# Đo: (1) CPU%/RAM của tiến trình BMv2, (2) latency qua switch, và hướng dẫn
# đo throughput/pps trần. CHẠY TRÊN MÁY ẢO CỦA NHÓM (nơi BMv2 đang chạy).
#
# Cách dùng:
#   1) Mở topology như thường:     make run          (để nguyên, mạng đang chạy)
#   2) Mở terminal khác, chạy:     bash experiments/measure_bmv2.sh 60
#      (60 = số giây lấy mẫu; mặc định 30)
#
# Kết quả lưu ở: results/bmv2_baseline/
set -u
DUR="${1:-30}"
OUT="results/bmv2_baseline"; mkdir -p "$OUT"
echo "== Đo baseline BMv2 trong ${DUR}s =="

# ---- 1) Tìm tiến trình BMv2 ----
PID="$(pgrep -f 'simple_switch_grpc' | head -1 || true)"
if [ -z "${PID:-}" ]; then PID="$(pgrep -f 'simple_switch' | head -1 || true)"; fi
if [ -z "${PID:-}" ]; then
  echo "[LỖI] Không thấy tiến trình BMv2. Hãy chạy 'make run' trước rồi thử lại."
  exit 1
fi
echo "BMv2 PID = $PID"

# ---- 2) Lấy mẫu CPU%/RAM mỗi giây ----
CSV="$OUT/bmv2_cpu_ram.csv"
echo "t_s,cpu_pct,rss_mb" > "$CSV"
NCPU="$(nproc)"
for s in $(seq 1 "$DUR"); do
  # %CPU tức thời của riêng tiến trình + RSS (KB -> MB)
  read -r CPU RSSKB < <(ps -p "$PID" -o %cpu=,rss= 2>/dev/null || echo "0 0")
  RSSMB=$(awk "BEGIN{printf \"%.1f\", ${RSSKB:-0}/1024}")
  echo "$s,${CPU:-0},$RSSMB" >> "$CSV"
  sleep 1
done
echo "-> $CSV"
awk -F, 'NR>1{c+=$2; if($2>mc)mc=$2; r+=$3; n++} END{
  printf "   CPU trung bình: %.1f%% (đỉnh %.1f%%) trên %d nhân | RAM ~ %.0f MB\n", c/n, mc, '"$NCPU"', r/n}' "$CSV"

# ---- 3) Latency qua switch (h1 -> server) ----
echo
echo "== Latency qua switch (nếu dùng Mininet, chạy trong Mininet CLI) =="
echo "   Trong cửa sổ 'make run' (dấu nhắc mininet>), gõ:"
echo "     h1 ping -c 20 10.0.0.100   > $PWD/$OUT/ping.txt"
echo "   Rồi xem: tail -3 $OUT/ping.txt   (lấy min/avg/max RTT)"

# ---- 4) Throughput / pps trần (hướng dẫn) ----
cat <<EOF

== Throughput & pps trần của BMv2 (đo bằng iperf3 trong Mininet) ==
Trong cửa sổ 'make run' (mininet>), chạy lần lượt:
   # mở server trên host đích:
   h2 iperf3 -s -1 &
   # TCP throughput:
   h1 iperf3 -c 10.0.0.2 -t 15        > $PWD/$OUT/iperf_tcp.txt
   # UDP: tăng dần -b (5M,10M,20M,50M) tới khi 'Lost' tăng vọt -> đó là TRẦN:
   h1 iperf3 -c 10.0.0.2 -u -b 10M -t 10 > $PWD/$OUT/iperf_udp_10M.txt
   h1 iperf3 -c 10.0.0.2 -u -b 50M -t 10 > $PWD/$OUT/iperf_udp_50M.txt

GHI LẠI cho báo cáo (#6): throughput TCP (Mbps), mức UDP bắt đầu mất gói (trần),
RTT trung bình, CPU%/RAM đỉnh của BMv2 ở trên.
Ý nghĩa: rate tấn công trong thí nghiệm phải NHỎ hơn trần BMv2 nhưng LỚN hơn
ngưỡng chịu tải của server — xác nhận khoảng này tồn tại và đủ rộng.
EOF
echo
echo "Xong phần tự động. Gửi mình thư mục $OUT/ để mình tổng hợp vào báo cáo."
