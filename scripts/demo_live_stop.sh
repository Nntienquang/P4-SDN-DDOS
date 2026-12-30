#!/usr/bin/env bash
# demo_live_stop.sh — Dung demo live (dashboard, gateway, controller, testbed) + don Mininet.
pkill -9 -f "monitor/server.py" 2>/dev/null && echo "[live] da dung dashboard" || true
sudo pkill -9 -f "traffic/pkt_tap.py" 2>/dev/null || true
pkill -9 -f "monitor/victim_gateway.py" 2>/dev/null && echo "[live] da dung gateway" || true
sudo pkill -9 -f "controller/controller_supervisor.py" 2>/dev/null || true
pkill -9 -f "controller/detector.py" 2>/dev/null && echo "[live] da dung controller" || true
pkill -9 -f "mininet/run_net.py" 2>/dev/null && echo "[live] da dung testbed" || true
sudo pkill -9 -f simple_switch 2>/dev/null || true
sudo mn -c >/dev/null 2>&1 || true
echo "[live] xong - da don Mininet."
