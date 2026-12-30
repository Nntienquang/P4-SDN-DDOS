#!/usr/bin/env bash
# demo_live.sh — DEMO TRUC TIEP: web that sap/song theo tan cong, bam nut tren dashboard.
# Nang hon demo_start.sh (dung testbed Mininet live). Chay tren SERVER, can sudo.
# !!! NEN CHAY THU (dry-run) TRUOC KHI DEMO HOI DONG. Neu loi, dung demo_start.sh (replay) lam backup.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
export P4_UTILS="${P4_UTILS:-$HOME/tutorials/utils}"
B="build"; P4I="$B/telemetry.p4.p4info.txtpb"; BM="$B/telemetry.json"; RT="mininet/s1-runtime.json"

echo "[live] Don tien trinh cu + mang Mininet cu..."
pkill -9 -f "monitor/server.py" 2>/dev/null || true
pkill -9 -f "monitor/victim_gateway.py" 2>/dev/null || true
pkill -9 -f "controller/detector.py" 2>/dev/null || true
pkill -9 -f "mininet/run_net.py" 2>/dev/null || true
sudo pkill -9 -f simple_switch 2>/dev/null || true
sudo mn -c >/dev/null 2>&1 || true
rm -f logs/net_ready logs/detector_ready logs/realtime.csv logs/attack_cmd.json logs/defense_off 2>/dev/null || true
mkdir -p logs

echo "[live] Kiem tra Flask-WTF + gunicorn cho ROOT (srv trong Mininet chay bang root)..."
sudo python3 -c "import flask_wtf, dotenv, gunicorn" 2>/dev/null || \
    sudo pip install Flask-WTF python-dotenv gunicorn --break-system-packages >/tmp/live_pip.log 2>&1

echo "[live] Build P4 + topo (co retry neu RAM loi)..."
for i in $(seq 1 12); do make build >/tmp/live_build.log 2>&1 && break; sleep 1; done
make topo >/tmp/live_topo.log 2>&1 || { echo "[!] make topo loi - xem /tmp/live_topo.log"; exit 1; }

echo "[live] Khoi dong TESTBED + web victim (nen)..."
sudo env "PATH=$PATH" P4_UTILS="$P4_UTILS" VICTIM_WEB=1 \
    nohup python3 mininet/run_net.py --p4info "$P4I" --bmv2 "$BM" --runtime "$RT" --live-demo \
    > /tmp/live_net.log 2>&1 &
for i in $(seq 1 90); do [ -f logs/net_ready ] && break; sleep 1; done
[ -f logs/net_ready ] || { echo "[!] Testbed chua len (xem /tmp/live_net.log). Thu lai, hoac dung demo_start.sh (replay)."; exit 1; }
echo "[live] Testbed OK."

echo "[live] Bat goi tin cho dashboard (tcpdump tren s1-eth1 = cong toi web victim)..."
sudo pkill -9 -f traffic/pkt_tap.py 2>/dev/null || true
command -v tcpdump >/dev/null 2>&1 || sudo apt-get install -y tcpdump >/tmp/live_tcpdump.log 2>&1
sudo nohup python3 traffic/pkt_tap.py --iface s1-eth1 --out logs/packets.json > /tmp/live_pkt.log 2>&1 &

echo "[live] Khoi dong CONTROLLER B3 (phat hien + chan co muc tieu + phan hoi LSR)..."
# Co retry: detector hay bi segfault do RAM luc load model -> thu lai toi khi detector_ready.
for c in $(seq 1 15); do
    pkill -9 -f controller/detector.py 2>/dev/null; sleep 1
    sudo env "PATH=$PATH" P4_UTILS="$P4_UTILS" \
        nohup python3 controller/detector.py --p4info "$P4I" --bmv2 "$BM" \
        --model models/rf.pkl --mitigation targeted --feedback --out logs/realtime.csv \
        > /tmp/live_ctrl.log 2>&1 &
    for i in $(seq 1 6); do [ -f logs/detector_ready ] && break; sleep 1; done
    [ -f logs/detector_ready ] && { echo "[live] controller OK (lan $c)"; break; }
    echo "[live] controller crash (RAM), thu lai $c"
done
[ -f logs/detector_ready ] || echo "[!] controller chua len sau nhieu lan - xem /tmp/live_ctrl.log"

echo "[live] Khoi dong GATEWAY web qua switch (cong 8088)..."
sudo nohup python3 monitor/victim_gateway.py --port 8088 > /tmp/live_gw.log 2>&1 &

echo "[live] Khoi dong DASHBOARD LIVE + nut dieu khien tan cong (cong 8080)..."
nohup python3 monitor/server.py --csv logs/realtime.csv --enable-attack \
    --host 127.0.0.1 --port 8080 > /tmp/live_dash.log 2>&1 &
sleep 2

echo
echo "==================== LIVE DEMO SAN SANG ===================="
echo " Dashboard (LIVE, co nut tan cong): http://localhost:8080"
echo " Web victim THAT (di qua switch)  : http://localhost:8088"
echo "-----------------------------------------------------------"
echo " TREN LAPTOP, mo tunnel 2 cong (1 lenh):"
echo "   ssh -L 8080:127.0.0.1:8080 -L 8088:127.0.0.1:8088 cntt_dhv@100.106.11.122"
echo "-----------------------------------------------------------"
echo " KICH BAN: mo ca 2 tab trinh duyet. Bam nut tan cong (vd SYN) tren dashboard"
echo "  -> refresh web 8088 thay CHAM/SAP -> dashboard bao 'Tan cong', nang muc chan"
echo "  -> he thong chan a1/a2 -> refresh 8088 web SONG lai -> bam Dung."
echo "==========================================================="
# kiem tra nhanh
sleep 1
ss -ltn 2>/dev/null | grep -q ':8080' && echo "[ok] dashboard 8080" || echo "[!] dashboard chua len - /tmp/live_dash.log"
ss -ltn 2>/dev/null | grep -q ':8088' && echo "[ok] gateway 8088"   || echo "[!] gateway chua len - /tmp/live_gw.log"
echo "[i] Log: /tmp/live_net.log /tmp/live_ctrl.log /tmp/live_gw.log /tmp/live_dash.log"
echo "[i] Dung tat ca: bash scripts/demo_live_stop.sh"
