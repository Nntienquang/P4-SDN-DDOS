# Bổ sung báo cáo: Bảng Novelty + Threats to Validity (góp ý #1 & #5)

> Dùng cho mục "Công trình liên quan" và "Bàn luận" của báo cáo (SV02).
> **Lưu ý:** mọi công trình dưới đây đã được **xác minh qua nguồn thật** (xem Nguồn cuối
> file). Các mục chuyên gia có nêu nhưng mình **chưa xác minh được bản gốc** (SPARQ,
> "hierarchical ML", "early-exit") được **đánh dấu [cần nhóm bổ sung bản gốc]** — nhóm
> tra DOI rồi điền, **không bịa trích dẫn**.

---

## 1. Bảng so sánh có kiểm soát (Literature Matrix)

Cột so sánh theo đúng góp ý chuyên gia #1: *target (P4/SDN/ML), loại attack, có phân biệt
Flash Crowd không, metric mức người dùng, đánh giá Flash+DDoS đồng thời, testbed.*

| Công trình | Kiến trúc (P4 / SDN / ML) | Loại tấn công | Phân biệt Flash Crowd? | Metric mức người dùng (LSR/LDR)? | Flash+DDoS đồng thời? | Testbed |
|---|---|---|---|---|---|---|
| **Jaqen** (USENIX Sec 2021) | P4 switch-native, không ML (chữ ký/ngưỡng) | Volumetric (SYN/UDP/…) | ❌ | ❌ (chỉ thông lượng/độ chính xác) | ❌ | Tofino phần cứng |
| **Euclid** (IEEE TNSM 2021) | P4 in-network, entropy (không ML) | Volumetric | ❌ | ❌ (detection rate) | ❌ | BMv2 + Tofino |
| **ZAPDOS** (Misa et al.) | P4 Tofino + **Random Forest** (control plane) | Volumetric, theo prefix nguồn | ❌ | ❌ (FPR/FNR theo byte) | ❌ | Tofino phần cứng |
| **Jung et al.** (WWW 2002) | Phân tích lưu lượng (không SDN/P4) | — (so sánh Flash vs DoS) | ✅ (kinh điển) | một phần (đặc điểm người dùng) | ❌ | Trace thật |
| SPARQ | [cần nhóm bổ sung bản gốc] | | | | | |
| Hierarchical ML / Cross-layer P4 / Early-exit | [cần nhóm bổ sung bản gốc] | | | | | |
| **ĐỀ TÀI NHÓM** | **P4/SDN in-network + Random Forest + mitigation đa tầng** | SYN/UDP/giả mạo IP (mở rộng ACK/ICMP/HTTP) | ✅ | ✅ **LSR, LDR, Jain** | ✅ **S5: Flash+DDoS** | BMv2/Mininet (+ demo phần cứng) |

## 2. Tuyên bố khoảng trống & điểm mới (Novelty statement)

> *"Qua khảo sát, các công trình phòng thủ DDoS trên switch lập trình (Jaqen, Euclid,
> ZAPDOS) đều tập trung vào tấn công thể tích và đánh giá bằng metric mức mạng (độ chính
> xác phát hiện, FPR theo byte, thông lượng), **không phân biệt Flash Crowd** với tấn công
> và **không đo trải nghiệm người dùng hợp lệ**. Ngược lại, các công trình phân biệt Flash
> Crowd (từ Jung và cộng sự, 2002) chủ yếu ở tầng ứng dụng/máy chủ, **không triển khai
> in-network trên SDN/P4**. Chưa có công trình nào đồng thời: (i) phân biệt Flash Crowd với
> DDoS bằng học máy ngay trong kiến trúc SDN/P4, (ii) đánh giá bằng metric mức người dùng
> (LSR/LDR/Jain), và (iii) kiểm thử kịch bản Flash + DDoS xảy ra đồng thời. Đề tài lấp
> đúng khoảng trống này."*

**3 điểm mới cô đọng (để slide):**
1. **Phân biệt Flash Crowd vs DDoS** bằng Random Forest ngay trong luồng SDN/P4 (không chỉ phát hiện tấn công).
2. **Đánh giá mức người dùng** (LSR, LDR, Jain fairness) thay vì chỉ độ chính xác phát hiện.
3. **Kịch bản Flash + DDoS đồng thời** (S5) — ca thực tế các công trình trước bỏ qua.

---

## 3. Mục "Threats to Validity" (góp ý #5/E — thêm hẳn 1 mục trong báo cáo)

### 3.1. Tính hợp lệ nội tại (Internal validity)
- **Rò rỉ dữ liệu:** đã kiểm soát bằng **GroupKFold theo `run_id`** (mỗi run chỉ ở một phía train/test) → điểm không bị thổi.
- **Yếu tố gây nhiễu (confounding):** cường độ tấn công và cấu hình topology được giữ cố định giữa các baseline trong cùng kịch bản; chỉ thay đổi cơ chế phòng thủ (B0–B3).
- **Sai số đo:** cửa sổ chuyển pha (transition) được loại bỏ quanh ranh giới để không lẫn nhãn.

### 3.2. Tính hợp lệ ngoại tại (External validity) — *hạn chế trung thực*
- **BMv2 không đại diện phần cứng thật:** BMv2 là switch phần mềm; thông lượng/độ trễ khác P4 ASIC (Tofino). Kết quả định tính (xu hướng B3 > baseline) kỳ vọng giữ nguyên, nhưng **con số tuyệt đối không suy ra trực tiếp cho phần cứng**. *(Demo 3 laptop vẫn là BMv2 trên dây thật — không khắc phục điểm này.)*
- **Lưu lượng sinh trong lab:** traffic mô phỏng, chưa phải lưu lượng Internet thật.
- **Số loại tấn công hạn chế:** hiện tập trung SYN/UDP(/giả mạo IP); đang mở rộng ACK/ICMP/HTTP để tăng tính tổng quát.

### 3.3. Tính hợp lệ cấu trúc (Construct validity)
- **LSR có thực sự đo "trải nghiệm người dùng"?** LSR đo tỉ lệ request hợp lệ thành công; đã bổ sung **p95 latency** để phản ánh độ trễ cảm nhận. Có thể bổ sung jitter ở bản sau.
- **Định nghĩa "request hợp lệ":** theo IP nguồn trong whitelist khách thật; timeout 1000ms **áp dụng đồng nhất cho mọi baseline** (kể cả B0) để so sánh công bằng.

### 3.4. Tính hợp lệ kết luận (Conclusion validity)
- **n nhỏ:** mỗi cấu hình 3–5 run. Tuy nhiên **effect size rất lớn** (Cohen's d = 5.7–210) và **post-hoc power ≈ 1.0** → kết luận vững (xem `bo_sung_gop_y_2_9.md`).
- **So sánh nhiều lần:** đã dùng **hiệu chỉnh Holm–Bonferroni** để tránh dương tính giả thống kê.
- **Tự tương quan (autocorrelation):** đơn vị phân tích là **run** (độc lập), không phải window → tránh phụ thuộc chuỗi thời gian.
- **Metric tỉ lệ (LSR ∈ [0,1]):** dùng **bootstrap CI** thay cho t-test thường.

---

## Nguồn (đã xác minh)
- Jaqen: Liu Z. et al., "Jaqen: A High-Performance Switch-Native Approach for Detecting and Mitigating Volumetric DDoS Attacks with Programmable Switches", USENIX Security 2021 — https://www.usenix.org/conference/usenixsecurity21/presentation/liu-zaoxing
- Euclid: "Euclid: A Fully In-Network, P4-Based Approach for Real-Time DDoS Attack Detection and Mitigation", IEEE TNSM 2021 — https://arxiv.org/abs/2104.05117
- ZAPDOS: Misa C., Durairajan R., Gupta A., Rejaie R., Willinger W., "Leveraging Prefix Structure to Detect Volumetric DDoS Attack Signatures with Programmable Switches" — https://par.nsf.gov/servlets/purl/10544178
- Jung J., Krishnamurthy B., Rabinovich M., "Flash Crowds and Denial of Service Attacks: Characterization and Implications for CDNs and Web Sites", WWW 2002 (kinh điển — nhóm đọc toàn văn, trích đúng).
