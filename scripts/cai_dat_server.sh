#!/usr/bin/env bash
# =============================================================================
# cai_dat_server.sh — Cai dat MOT LAN toan bo moi truong de tai tren server.
#
# Danh cho nguoi moi (zero). Chay trong thu muc repo, BEN TRONG tmux:
#     cd ~/P4-SDN-DDOS
#     tmux
#     bash scripts/cai_dat_server.sh
#
# Script tu lam: cai cong cu + thu vien Python + bo P4 (p4c/BMv2/Mininet) + kiem tra.
# Phan cai P4 lau ~1-2h -> cu de chay, DUNG tat cua so (dang trong tmux la an toan).
# Muon roi di: bam Ctrl+b roi d (tmux chay nen tiep). Ve nha: ssh lai + tmux attach.
# =============================================================================
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
say(){ echo; echo "============================================================"; echo ">>> $*"; echo "============================================================"; }

# 0) Kiem tra he dieu hanh
say "0. Kiem tra he dieu hanh"
. /etc/os-release 2>/dev/null || true
echo "OS: ${PRETTY_NAME:-khong ro}"
case "${ID:-}:${VERSION_ID:-}" in
  ubuntu:20.04|ubuntu:22.04|ubuntu:24.04) echo "OK: Ubuntu duoc ho tro." ;;
  ubuntu:26.04) echo "!! Ubuntu 26.04 bien dich p4c co the loi. Neu buoc 5 loi -> dung Docker/VM (xem CAM_NANG)." ;;
  *) echo "!! Khong phai Ubuntu 20/22/24.04 — buoc cai P4 (5) co the khong chay. Neu loi -> dung Docker/VM." ;;
esac

# 1) Cong cu he thong + cong cu tan cong
say "1. Cai cong cu (git, tmux, hping3, ab, slowhttptest, iperf3...)"
sudo apt-get update
sudo apt-get install -y git tmux curl iperf3 hping3 apache2-utils slowhttptest \
     python3 python3-pip python3-venv || echo "!! apt loi — kiem tra mang/sudo."

# 2) Thu vien Python (web victim + model)
say "2. Cai thu vien Python (Flask, scikit-learn...)"
pip3 install -r victim-web/requirements.txt 2>/dev/null \
  || pip3 install --user -r victim-web/requirements.txt 2>/dev/null \
  || pip3 install --break-system-packages -r victim-web/requirements.txt || echo "!! pip Flask loi."
pip3 install scikit-learn pandas numpy scapy 2>/dev/null \
  || pip3 install --user scikit-learn pandas numpy scapy 2>/dev/null \
  || pip3 install --break-system-packages scikit-learn pandas numpy scapy || echo "!! pip model loi."

# 3) Tao du lieu web victim
say "3. Tao du lieu web victim (seed.py)"
( cd victim-web && python3 seed.py ) || echo "!! seed.py loi — co the Flask chua cai xong."

# 4) Kiem tra logic offline (khong can P4)
say "4. Kiem tra logic offline (test_offline.py)"
python3 scripts/test_offline.py || echo "!! test_offline co loi — gui log cho nhom."

# 5) Cai bo P4 (lau nhat) — chi cai neu chua co
say "5. Kiem tra / cai bo P4 (p4c, BMv2, Mininet) — co the lau 1-2h"
if command -v simple_switch_grpc >/dev/null 2>&1 && command -v mn >/dev/null 2>&1; then
  echo "DA CO P4 san tren may -> bo qua buoc cai."
else
  echo "CHUA CO P4 -> bat dau cai. DUNG tat cua so. (nhat ky: ~/install-p4dev.log)"
  cd "$HOME"
  [ -d p4-guide ] || git clone https://github.com/jafingerhut/p4-guide
  if [ -x p4-guide/bin/install-p4dev-v8.sh ]; then
    ./p4-guide/bin/install-p4dev-v8.sh 2>&1 | tee "$HOME/install-p4dev.log"
  else
    echo "!! Khong thay install-p4dev-v8.sh — kiem tra lai p4-guide."
  fi
  cd "$ROOT"
fi

say "HOAN TAT. Buoc tiep theo (lam tu xa cung duoc):"
cat <<'NEXT'
  1) Mo terminal moi:  source ~/.bashrc ; export P4_UTILS=$HOME/tutorials/utils
  2) Kiem tra P4:      which simple_switch_grpc p4c mn   (phai co du 3)
  3) Chay he thong:    make build && make topo && make run
  4) Demo:             xem file 00_HUONG_DAN/CAM_NANG... hoac SETUP_A_Z
Nho: lam trong tmux. Mat mang -> ssh lai + 'tmux attach'.
NEXT
