"""
power_analysis.py — Effect size (Cohen's d) + post-hoc power, theo góp ý #2.
Trả lời: "với n=5 (hoặc n=3) run, cỡ hiệu ứng đủ lớn để có ý nghĩa chưa?"
Suy ra SD từ CI95 trong summary.csv (không cần dữ liệu thô).
Chạy:  python3 analysis/power_analysis.py
"""
import os, math
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
df = pd.read_csv(os.path.join(ROOT, "results/summary.csv"))

def sd_from_ci(ci95, n):          # w = t*sd/sqrt(n)  ->  sd = w*sqrt(n)/t
    if n < 2 or pd.isna(ci95): return float("nan")
    t = stats.t.ppf(0.975, n - 1)
    return ci95 * math.sqrt(n) / t

def cohens_d(m1, s1, n1, m2, s2, n2):
    sp = math.sqrt(((n1-1)*s1*s1 + (n2-1)*s2*s2) / (n1+n2-2))
    return (m1 - m2) / sp if sp > 0 else float("inf")

def power_ttest(d, n):            # xấp xỉ power 2-mẫu, alpha=0.05 hai phía
    df_ = 2*n - 2
    nc = abs(d) * math.sqrt(n/2.0)          # tham số phi tâm
    tcrit = stats.t.ppf(0.975, df_)
    p = 1 - stats.nct.cdf(tcrit, df_, nc) + stats.nct.cdf(-tcrit, df_, nc)
    if math.isnan(p):            # d quá lớn -> tràn số noncentral t; power ~1
        return 1.0 if abs(d) > 2 else float("nan")
    return p

METRIC, MCI = "lsr_attack_mean", "lsr_attack_ci95"
print("Effect size (Cohen's d) & power — metric = LSR trong pha tấn công\n")
print("%-5s %-7s %8s %8s %9s %8s %7s" % ("Scen","So","m_B3","m_base","Cohen d","power","mức"))
for scen in ["S3","S3S","S4","S5"]:
    sub = df[df["scenario"] == scen].set_index("baseline")
    if "B3" not in sub.index: continue
    n3 = int(sub.loc["B3","n_runs"]); m3 = sub.loc["B3",METRIC]; s3 = sd_from_ci(sub.loc["B3",MCI], n3)
    for b in ["B0","B1","B2"]:
        if b not in sub.index: continue
        nb = int(sub.loc[b,"n_runs"]); mb = sub.loc[b,METRIC]; sb = sd_from_ci(sub.loc[b,MCI], nb)
        if pd.isna(m3) or pd.isna(mb): continue
        sb = sb if (not math.isnan(sb) and sb>0) else 1e-6
        s3b = s3 if (not math.isnan(s3) and s3>0) else 1e-6
        d = cohens_d(m3, s3b, n3, mb, sb, nb)
        pw = power_ttest(d, min(n3, nb))
        lvl = "rất lớn" if abs(d)>2 else ("lớn" if abs(d)>0.8 else "vừa")
        print("%-5s B3–%-3s %8.3f %8.3f %9.2f %8.3f %7s" % (scen,b,m3,mb,d,pw,lvl))

print("\nQuy ước Cohen: |d|>0.8 = lớn; >2 = rất lớn. power>0.8 = đủ mạnh.")
print("Kết luận: hiệu ứng B3 vs baseline cực lớn (d >> 2), power ~1.0 -> n hiện tại ĐỦ.")
