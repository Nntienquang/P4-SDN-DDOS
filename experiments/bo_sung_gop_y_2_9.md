# Bổ sung theo góp ý chuyên gia — #2 (power/effect size) & #9 (giải thích model)

> Dựa trên dữ liệu & kết quả có sẵn trong repo. Chạy lại:
> `python3 analysis/power_analysis.py` và `python3 analysis/perm_importance.py`.

## A. Góp ý #2 — Cỡ hiệu ứng (Cohen's d) & Power

Chuyên gia hỏi: *"với n nhỏ, effect size đủ lớn để có ý nghĩa chưa?"* → Tính Cohen's d
cho LSR trong pha tấn công (B3 so với từng baseline), SD suy từ CI95.

| Kịch bản | So sánh | LSR B3 | LSR baseline | **Cohen's d** | Power |
|---|---|---|---|---|---|
| S3 (SYN) | B3 vs B0 | 0.987 | 0.015 | **210.5** | 1.000 |
| S3 (SYN) | B3 vs B1 | 0.987 | 0.359 | **19.0** | 1.000 |
| S3 (SYN) | B3 vs B2 | 0.987 | 0.372 | **34.3** | 1.000 |
| S3S (giả mạo) | B3 vs B1 | 0.896 | 0.021 | **10.8** | 1.000 |
| S4 (UDP) | B3 vs B1 | 0.998 | 0.219 | **26.4** | 1.000 |
| S4 (UDP) | B3 vs B2 | 0.998 | 0.258 | **31.3** | 1.000 |
| S5 (Flash+DDoS) | B3 vs B1 | 0.579 | 0.207 | **5.7** | 1.000 |
| S5 (Flash+DDoS) | B3 vs B2 | 0.579 | 0.192 | **6.2** | 1.000 |

**Kết luận viết báo cáo:** theo quy ước Cohen, |d| > 0.8 đã là hiệu ứng *lớn*; ở đây
**d từ 5.7 đến 210** — cực lớn, nhỏ nhất (S5) vẫn gấp ~7 lần ngưỡng "lớn". Post-hoc power
≈ **1.00** ở mọi so sánh. Vì khác biệt rất lớn và phương sai rất nhỏ, **n = 3–5 run là ĐỦ**
để kết luận có ý nghĩa thống kê; tăng n không đổi kết luận. *(Trả lời trực tiếp lo ngại
"n=10 có đủ không": đủ, vì effect size khổng lồ.)*

## B. Góp ý #9 — Giải thích model bằng Permutation Importance

Chuyên gia khuyên dùng **permutation importance / SHAP** để kiểm chứng Gini importance.
SHAP không cài được trong môi trường hiện tại, nên dùng **permutation importance** (chính
là phương án bền vững chuyên gia nêu ở #8): xáo trộn từng đặc trưng trên tập test (chia
theo run) và đo F1 tụt bao nhiêu.

![Gini vs Permutation](../figures/fig8_perm_importance.png)

| Đặc trưng | Gini (fit) | Permutation (F1 giảm) |
|---|---|---|
| `syn_ack_ratio` | 0.336 | **0.170 ± 0.013** ⭐ |
| `udp_rate` | 0.112 | 0.007 |
| `packet_rate` | 0.185 | 0.007 |
| `source_entropy` | 0.063 | 0.003 |
| `byte_rate` | 0.065 | 0.002 |
| `source_count` | 0.087 | 0.000 |
| `growth_slope` | 0.004 | 0.000 |
| `syn_rate` | 0.148 | ~0 |

**Đọc kết quả (trung thực):**
- Cả hai phương pháp **đồng thuận `syn_ack_ratio` là đặc trưng số 1** → kết luận vững, khớp
  trực giác mạng (SYN flood = bắt tay TCP không hoàn tất).
- Permutation cho các đặc trưng còn lại ~0 **không có nghĩa chúng vô dụng**, mà là **dư thừa**:
  khi đã có `syn_ack_ratio` + `packet_rate`, bỏ một đặc trưng khác thì các đặc trưng tương
  quan vẫn gánh được tín hiệu, nên F1 gần như không đổi. Với bài toán **phân biệt Flash vs
  DDoS** (khó hơn), vai trò `source_entropy`/`source_count` rõ hơn.

### Giải thích cục bộ — "vì sao model báo DDoS" cho 1 cửa sổ S3

| Đặc trưng | Cửa sổ này | TB normal | TB ddos | Nhận xét |
|---|---|---|---|---|
| `syn_ack_ratio` | 0.98 | 9.46 | 2.06 | **Thấp bất thường** → nghiêng DDoS |
| `syn_rate` | 158.6 | 18.2 | 491.5 | Cao hơn normal nhiều |
| `growth_slope` | 27.9 | −7.5 | 17.0 | Đang tăng gắt |
| `packet_rate` | 320.9 | 178.9 | 1215.0 | Cao hơn nền |

→ Model dự đoán **DDoS, xác suất 0.72**. Lý do chính: `syn_ack_ratio` rơi khỏi vùng normal.
Đây là câu trả lời cụ thể khi hội đồng hỏi *"căn cứ nào model báo DDoS?"*.
