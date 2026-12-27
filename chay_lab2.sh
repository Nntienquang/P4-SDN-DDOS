#!/bin/bash
cd /home/p4/P4-SDN-DDOS
export P4_UTILS=$HOME/tutorials/utils
sudo env "PATH=$PATH" P4_UTILS=$P4_UTILS python3 experiments/run_matrix.py \
  --scenarios S3 --baselines B0 B3 --seeds 99 --out results/lab --resume

echo ""
echo "=========================================="
echo "KẾT QUẢ LAB 2+3 (SYN FLOOD):"
echo "------------------------------------------"
echo "--- B0 (Không phòng thủ): ---"
python3 analysis/compute_metrics.py --run results/lab/S3_B0_seed99 | grep -E "lsr|lat_p50|detection_latency"
echo ""
echo "--- B3 (Hệ thống nhóm): ---"
python3 analysis/compute_metrics.py --run results/lab/S3_B3_seed99 | grep -E "lsr|lat_p50|detection_latency"
echo "=========================================="
