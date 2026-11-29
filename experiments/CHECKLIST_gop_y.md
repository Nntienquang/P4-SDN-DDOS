# CHECKLIST 16 góp ý chuyên gia — trạng thái & việc cần làm

> ✅ Đã có/đã làm · 🟡 Một phần · ❌ Chưa · 👤 Nhóm tự làm (cần máy/giấy tờ)

| # | Góp ý | Trạng thái | Minh chứng / Việc cần làm |
|---|---|---|---|
| 1 | Bảng so sánh novelty 5–6 công trình + literature matrix | 🟡 | `novelty_threats_validity.md` — đã có Jaqen/Euclid/ZAPDOS/Jung; nhóm bổ sung SPARQ + 1–2 bài của nhóm |
| 2 | Power analysis / Cohen's d / bootstrap CI | ✅ | `power_analysis.py` — d=5.7–210, power≈1.0; bootstrap CI đã có trong `aggregate.py` |
| 3 | Định nghĩa transition window + báo cả 2 bản (có/không) | 🟡 | Đã loại transition (`TRANSITION_MARGIN`); **cần chạy & báo thêm bản GIỮ transition** |
| 4 | Fairness (Jain / Gini) | ✅ | `service_metrics.py` + bảng kết quả |
| 5 | Mục "Threats to Validity" | ✅ | `novelty_threats_validity.md` — đủ 4 loại validity |
| 6 | Đo baseline BMv2 (throughput/pps/latency + CPU/RAM) | 👤 | `measure_bmv2.sh` — **nhóm chạy trên VM** rồi gửi `results/bmv2_baseline/` |
| 7 | P4Runtime đọc register — test sớm + ghi fallback | 🟡 | Đã có fallback CLI; **ghi rõ trong báo cáo đây là hạn chế BMv2** |
| 8 | Entropy chuẩn hóa theo N; thêm entropy src /24; growth_slope rõ | 🟡 | Đã chuẩn hóa theo N + slope theo window; **entropy /24 là tùy chọn mở rộng** |
| 9 | Class imbalance + SHAP/giải thích + concept drift | ✅/🟡 | `class_weight=balanced` ✅; permutation importance ✅ (`perm_importance.py`); **concept drift ghi ở limitation** |
| 10 | Source attribution (per-source + rate-limit loại + hysteresis 2 ngưỡng) | ✅ | `mitigation/policy.py` — up/down windows, TTL, targeted theo cổng/loại |
| 11 | LSR: định nghĩa "hợp lệ" + timeout đồng nhất + theo window | ✅ | whitelist IP, SLA 1000ms áp mọi baseline, `lsr_attack` theo pha |
| 12 | Reproducibility: Docker + 1 lệnh + tự sinh versions.txt | ✅ | `Dockerfile` + `env/gen_versions.sh` (mới); `make matrix` chạy toàn bộ |
| 13 | Lịch trình có buffer | 👤 | Đã chạy xong thí nghiệm — rủi ro tiến độ đã qua |
| 14 | Phân công nhóm + Definition of Done | 👤 | Nhóm tự ghi trong báo cáo |
| 15 | Kiểm tra tài liệu tham khảo (DOI, preprint) | 🟡 | Jaqen/Euclid/ZAPDOS đã xác minh; **nhóm kiểm DOI các bài còn lại** |
| 16 | Đạo đức: cô lập mạng, không tool tấn công ra mạng thật | ✅ | Mininet cô lập; **ghi rõ trong báo cáo**; tool tấn công chỉ trong testbed |

## Tổng kết việc còn lại (để lên 100%)
- 👤 **Nhóm chạy trên VM:** `measure_bmv2.sh` (#6).
- 🟡 **Viết vào báo cáo:** fallback BMv2 (#7), concept drift (#9), isolation statement (#16), bản có-transition (#3).
- 👤 **Hồ sơ:** điền SV01/SV03 (tên nhóm, GVHD, kê khai sản phẩm).
- (Tùy chọn) bổ sung SPARQ + entropy /24 nếu còn thời gian.
