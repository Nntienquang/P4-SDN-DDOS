#!/usr/bin/env bash
# gen_versions.sh — TỰ SINH env/versions.txt với phiên bản thật của máy (góp ý #12).
# Chạy TRÊN MÁY ẢO P4 của nhóm:  bash env/gen_versions.sh
set -u
OUT="env/versions.txt"; mkdir -p env
{
  echo "# Phiên bản công cụ — tự sinh bởi gen_versions.sh ngày $(date +%F)"
  echo "os                = $(. /etc/os-release 2>/dev/null; echo "${PRETTY_NAME:-unknown}")"
  echo "kernel            = $(uname -r)"
  echo "p4c               = $(p4c --version 2>/dev/null | head -1 || echo 'N/A')"
  echo "bmv2              = $(simple_switch_grpc --version 2>/dev/null | head -1 || echo 'N/A')"
  echo "mininet           = $(mn --version 2>&1 | head -1 || echo 'N/A')"
  echo "python            = $(python3 --version 2>&1)"
  for pkg in grpcio protobuf scikit-learn numpy pandas scipy matplotlib xgboost; do
    v="$(python3 -c "import importlib.metadata as m; print(m.version('$pkg'))" 2>/dev/null || echo '-')"
    printf "%-17s = %s\n" "$pkg" "$v"
  done
} > "$OUT"
echo "-> Đã ghi $OUT:"
cat "$OUT"
