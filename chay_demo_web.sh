#!/bin/bash
# Demo tấn công web victim thật trong Mininet, theo dõi qua dashboard.
#   ./chay_demo_web.sh [kịch bản] [baseline...]     vd: ./chay_demo_web.sh S3 B0 B3
# Xem web victim: sudo python3 monitor/victim_gateway.py  -> http://localhost:8088
cd "$(dirname "$0")" || exit 1
export P4_UTILS=${P4_UTILS:-$HOME/tutorials/utils}
SCN=${1:-S3}; shift
[ $# -eq 0 ] && set -- B0 B3
# run_matrix gọi 'mn -c', sẽ phá testbed khác đang chạy trên cùng máy
if pgrep -f '^python3 .*(run_matrix|run_net)\.py' >/dev/null; then
  echo "Testbed đang bận (run_matrix/run_net khác đang chạy). Thử lại sau."; exit 1
fi
# victim.db không nằm trong git: tạo dữ liệu mẫu nếu chưa có
[ -f victim-web/victim.db ] || (cd victim-web && python3 seed.py) || exit 1
exec sudo env "PATH=$PATH" P4_UTILS="$P4_UTILS" VICTIM_WEB=1 python3 experiments/run_matrix.py \
  --scenarios "$SCN" --baselines "$@" --seeds 99 --out results/demo_web
