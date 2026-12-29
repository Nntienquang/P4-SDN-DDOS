#!/usr/bin/env bash
# demo_start.sh — Khoi dong nhanh demo: Dashboard (8080) + Web nan nhan (8090).
# Chay tren SERVER:  bash scripts/demo_start.sh
# Roi tren LAPTOP mo 1 tunnel cho ca 2 cong (lenh in o cuoi).
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "[demo] Dung tien trinh cu (neu co)..."
pkill -9 -f "monitor/server.py" 2>/dev/null || true
pkill -9 -f "victim-web/app.py" 2>/dev/null || true
sleep 1

echo "[demo] Khoi dong DASHBOARD (cong 8080)..."
nohup python3 monitor/server.py --data-dir results --host 127.0.0.1 --port 8080 \
    > /tmp/dashboard.log 2>&1 &

echo "[demo] Khoi dong WEB NAN NHAN (cong 8090)..."
(
  cd victim-web
  [ -f victim.db ] || python3 seed.py --count 50 > /tmp/victim_seed.log 2>&1
  HOST=127.0.0.1 PORT=8090 nohup python3 app.py > /tmp/victimweb.log 2>&1 &
)
sleep 3

echo
echo "==================== DEMO SAN SANG ===================="
echo " Dashboard phong thu : http://localhost:8080"
echo " Web nan nhan        : http://localhost:8090  (dang nhap: sv0001 / SinhVien@2024!)"
echo "-------------------------------------------------------"
echo " TREN LAPTOP, mo 1 tunnel cho ca 2 cong:"
echo "   ssh -L 8080:127.0.0.1:8080 -L 8090:127.0.0.1:8090 cntt_dhv@100.106.11.122"
echo " Roi mo Chrome: http://localhost:8080  va  http://localhost:8090"
echo "======================================================="
echo " (Log: /tmp/dashboard.log , /tmp/victimweb.log . Dung demo: bash scripts/demo_stop.sh)"

# kiem tra nhanh
sleep 1
ss -ltn 2>/dev/null | grep -qE ':8080' && echo "[ok] dashboard dang nghe 8080" || echo "[!] dashboard chua len - xem /tmp/dashboard.log"
ss -ltn 2>/dev/null | grep -qE ':8090' && echo "[ok] web nan nhan dang nghe 8090" || echo "[!] web chua len - xem /tmp/victimweb.log (co the thieu Flask-WTF)"
