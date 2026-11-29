"""
perm_importance.py — Độ quan trọng đặc trưng BỀN VỮNG (permutation importance),
theo đúng góp ý chuyên gia #8: kiểm chứng lại Gini importance.
Thêm: giải thích cục bộ "vì sao model báo DDoS" cho 1 cửa sổ mẫu.
Chạy:  python3 analysis/perm_importance.py
"""
import os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.model_selection import GroupShuffleSplit

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FEATS = ["packet_rate","byte_rate","syn_rate","udp_rate",
         "syn_ack_ratio","source_count","source_entropy","growth_slope"]
OUT = os.path.join(ROOT, "figures"); os.makedirs(OUT, exist_ok=True)

df = pd.read_csv(os.path.join(ROOT, "data/uniflash_v01.csv"))
df["y"] = (df["label"] == "ddos").astype(int)
X, y, g = df[FEATS].values, df["y"].values, df["run_id"].values

# Chia train/test theo RUN (không rò rỉ), đúng tinh thần GroupKFold
itr, ite = next(GroupShuffleSplit(n_splits=1, test_size=0.3, random_state=0).split(X, y, g))
rf = RandomForestClassifier(n_estimators=200, class_weight="balanced",
                            min_samples_leaf=2, random_state=0, n_jobs=1)
rf.fit(X[itr], y[itr])

gini = rf.feature_importances_
perm = permutation_importance(rf, X[ite], y[ite], n_repeats=30,
                              random_state=0, scoring="f1")
pm, ps = perm.importances_mean, perm.importances_std

order = np.argsort(perm.importances_mean)
print("\n=== So sánh Gini vs Permutation importance (test theo run) ===")
print("%-16s %8s %8s" % ("feature", "Gini", "Perm"))
for i in np.argsort(-pm):
    print("%-16s %8.3f %8.3f ± %.3f" % (FEATS[i], gini[i], pm[i], ps[i]))

# --- Hình: Gini vs Permutation cạnh nhau ---
fig, ax = plt.subplots(1, 2, figsize=(10, 4.2))
yy = np.arange(len(FEATS))
o2 = np.argsort(gini)
ax[0].barh(yy, gini[o2], color="#2e5496"); ax[0].set_yticks(yy)
ax[0].set_yticklabels([FEATS[i] for i in o2], fontsize=8)
ax[0].set_title("Gini importance (mặc định)", fontsize=10)
ax[1].barh(yy, pm[order], xerr=ps[order], color="#1e8449"); ax[1].set_yticks(yy)
ax[1].set_yticklabels([FEATS[i] for i in order], fontsize=8)
ax[1].set_title("Permutation importance (bền vững) — F1 giảm", fontsize=10)
plt.tight_layout()
plt.savefig(os.path.join(OUT, "fig8_perm_importance.png"), dpi=130)
print("\n-> figures/fig8_perm_importance.png")

# --- Giải thích cục bộ: vì sao 1 cửa sổ bị báo DDoS ---
mu = df.groupby("label")[FEATS].mean()
samp = df[(df["label"] == "ddos") & (df["scenario"].str.contains("S3"))].iloc[0]
print("\n=== Vì sao model báo DDoS cho 1 cửa sổ (S3 SYN flood) ===")
print("%-16s %12s %12s %12s" % ("feature", "mẫu này", "TB normal", "TB ddos"))
for f in FEATS:
    print("%-16s %12.3f %12.3f %12.3f" % (f, samp[f], mu.loc["normal", f], mu.loc["ddos", f]))
print("Model dự đoán:", "DDoS" if rf.predict([samp[FEATS].values])[0] == 1 else "không DDoS",
      "| xác suất DDoS = %.3f" % rf.predict_proba([samp[FEATS].values])[0][1])
