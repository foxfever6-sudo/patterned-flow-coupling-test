import csv, json, os
import numpy as np
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(__file__); OUT = os.path.join(HERE, "..", "results")
rows = list(csv.DictReader(open(os.path.join(OUT, "trials.csv"))))
for r in rows:
    for k in r:
        if k not in ("bench", "cond"): r[k] = float(r[k])
    r["seed"] = int(r["seed"])
CONDS = ["A_fixed","B_continuous","C_random","D_surprise","E_shuffled_surprise"]
BENCHES = ["U1_ar2","U2_chirp","U3_heavytail","U4_telegraph","G1_regimeshift"]
def ci(d):
    d = np.array(d); m = d.mean(); se = d.std(ddof=1)/np.sqrt(len(d))
    return float(m), float(m-2.045*se), float(m+2.045*se), int(np.sum(d>0)), len(d)
def paired(benches, c1, c2, metric="r2"):
    per = defaultdict(dict)
    for r in rows:
        if r["bench"] in benches and r["cond"] in (c1,c2):
            per[r["seed"]].setdefault(r["cond"], []).append(r[metric])
    return ci([np.mean(v[c1])-np.mean(v[c2]) for v in per.values()])
S = {}
S["levels_pooled_U"] = {c: float(np.mean([r["r2"] for r in rows if r["cond"]==c and r["bench"]!="G1_regimeshift"])) for c in CONDS}
S["levels_by_bench"] = {b:{c: float(np.mean([r["r2"] for r in rows if r["cond"]==c and r["bench"]==b])) for c in CONDS} for b in BENCHES}
S["primary_D_minus_C_U1U4"] = paired(BENCHES[:4], "D_surprise", "C_random")
S["D_minus_E_U"] = paired(BENCHES[:4], "D_surprise", "E_shuffled_surprise")
S["B_minus_D_U"] = paired(BENCHES[:4], "B_continuous", "D_surprise")
S["D_minus_C_by_bench"] = {b: paired([b], "D_surprise", "C_random") for b in BENCHES}
S["D_minus_C_G1"] = paired(["G1_regimeshift"], "D_surprise", "C_random")
S["D_minus_B_G1"] = paired(["G1_regimeshift"], "D_surprise", "B_continuous")
S["recovery_D_minus_C_U"] = paired(BENCHES[:4], "D_surprise", "C_random", "recovery")
S["retention"] = {c: float(np.mean([r["retention"] for r in rows if r["cond"]==c and r["bench"]!="G1_regimeshift"])) for c in CONDS}
S["recovery_mean"] = {c: float(np.mean([r["recovery"] for r in rows if r["cond"]==c and r["bench"]!="G1_regimeshift"])) for c in CONDS}
S["update_frac"] = {c: float(np.mean([r["update_frac"] for r in rows if r["cond"]==c])) for c in CONDS}
S["mac_per_step"] = {c: float(np.mean([r["mac_per_step"] for r in rows if r["cond"]==c])) for c in CONDS}
S["energy_per_success_U"] = {c: float(np.mean([r["energy_per_success"] for r in rows if r["cond"]==c and r["bench"]!="G1_regimeshift"])) for c in CONDS}
S["success_frac_U"] = {c: float(np.mean([r["success_frac"] for r in rows if r["cond"]==c and r["bench"]!="G1_regimeshift"])) for c in CONDS}
S["w_drift_U"] = {c: float(np.mean([r["w_drift"] for r in rows if r["cond"]==c and r["bench"]!="G1_regimeshift"])) for c in CONDS}
json.dump(S, open(os.path.join(OUT,"pf_j2_summary.json"),"w"), indent=1)
print(json.dumps(S, indent=1))

fig, ax = plt.subplots(1,2, figsize=(11,4.2))
labels=["A\nfixed","B\ncontinuous","C\nrandom","D\nsurprise","E\nshuffled\nsurprise"]
vals=[S["levels_pooled_U"][c] for c in CONDS]
ax[0].bar(labels, vals, color=["gray","steelblue","orange","crimson","purple"])
ax[0].set_ylabel("prequential R²"); ax[0].set_title("PF-J2 pooled unfamiliar U1–U4 (30 seeds)")
for i,v in enumerate(vals): ax[0].text(i, v+0.01, f"{v:.3f}", ha="center")
x=np.arange(len(BENCHES)); d=[S["D_minus_C_by_bench"][b][0] for b in BENCHES]
lo=[S["D_minus_C_by_bench"][b][0]-S["D_minus_C_by_bench"][b][1] for b in BENCHES]
hi=[S["D_minus_C_by_bench"][b][2]-S["D_minus_C_by_bench"][b][0] for b in BENCHES]
ax[1].bar(x,d,yerr=[lo,hi],capsize=4,color="crimson"); ax[1].axhline(0,color="k")
ax[1].set_xticks(x); ax[1].set_xticklabels([b.split("_")[0] for b in BENCHES])
ax[1].set_ylabel("D − C paired ΔR²"); ax[1].set_title("Surprise vs random, per benchmark")
plt.tight_layout(); plt.savefig(os.path.join(OUT,"pf_j2_plot.png"), dpi=150)
print("plot done")
