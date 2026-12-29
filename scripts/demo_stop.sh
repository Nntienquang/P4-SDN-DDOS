#!/usr/bin/env bash
# demo_stop.sh — Dung dashboard + web nan nhan.
pkill -9 -f "monitor/server.py" 2>/dev/null && echo "[demo] da dung dashboard" || echo "[demo] dashboard khong chay"
pkill -9 -f "victim-web/app.py" 2>/dev/null && echo "[demo] da dung web nan nhan" || echo "[demo] web khong chay"
