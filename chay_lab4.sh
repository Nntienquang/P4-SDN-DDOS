#!/bin/bash
cd /home/p4/P4-SDN-DDOS
export P4_UTILS=$HOME/tutorials/utils
sudo env "PATH=$PATH" P4_UTILS=$P4_UTILS python3 experiments/run_matrix.py \
  --scenarios S2 --baselines B1 B3 --seeds 99 --out results/lab --resume

echo ""
echo "=========================================="
echo "KẾT QUẢ LAB 4 (FLASH CROWD):"
echo "------------------------------------------"
echo "--- B1 (Ngưỡng tĩnh): ---"
python3 analysis/compute_metrics.py --run results/lab/S2_B1_seed99 | grep "flash_fpr"
echo ""
echo "--- B3 (Random Forest): ---"
python3 analysis/compute_metrics.py --run results/lab/S2_B3_seed99 | grep "flash_fpr"
echo "=========================================="
