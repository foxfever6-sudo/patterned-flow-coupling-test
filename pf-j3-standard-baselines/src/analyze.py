"""PF-J3 analysis: one primary outcome + pre-registered falsifiers J1-J5, V5 separate."""
import csv, json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from collections import defaultdict

BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "results")
PRIMARY = ["V1_mackeyglass", "V2_lorenz", "V3_regimeswitch_ar", "V4_chirp_drift"]
CONDS = ["A_fixed","B_continuous","C_random","D_surprise","E_fixed_threshold",
         "F_periodic","G_set_membership","H_shuffled_surprise",
         "E_rm_rate_matched","F_rm_rate_matched","G_rm_rate_matched"]

rows = list(csv.DictReader(open(os.path.join(OUT, "trials.csv"))))
for r in rows:
    for k in ("r2","update_frac","mac_per_step","retention","recovery","energy_per_success","success_frac"):
        r[k] = float(r[k])
    r["seed"] = int(r["seed"])

def pooled(cond, benches=PRIMARY):
    """per-seed mean R2 over benches -> dict seed->value"""
    d = defaultdict(list)
    for r in rows:
        if r["cond"] == cond and r["bench"] in benches:
            d[r["seed"]].append(r["r2"])
    return {s: float(np.mean(v)) for s, v in d.items()}

def paired(a, b, benches=PRIMARY):
    A, B = pooled(a, benches), pooled(b, benches)
    seeds = sorted(A)
    diffs = np.array([A[s]-B[s] for s in seeds])
    mean = float(diffs.mean()); se = float(diffs.std(ddof=1)/np.sqrt(len(diffs)))
    return dict(delta=mean, ci95=[mean-1.96*se, mean+1.96*se],
                wins=int(np.sum(diffs > 0)), n=len(diffs))

levels = {c: float(np.mean(list(pooled(c).values()))) for c in CONDS}
best_std = max(["E_fixed_threshold","F_periodic","G_set_membership"], key=lambda c: levels[c])
primary = paired("D_surprise", best_std)
primary.update(dict(best_standard=best_std,
                    success=bool(primary["delta"] > 0.01 and primary["ci95"][0] > 0)))

def mean_field(cond, field, benches=PRIMARY):
    vals = [r[field] for r in rows if r["cond"] == cond and r["bench"] in benches]
    return float(np.mean(vals))

per_bench = {}
for bench in PRIMARY + ["V5_heavytail"]:
    per_bench[bench] = {c: float(np.mean([r["r2"] for r in rows if r["cond"]==c and r["bench"]==bench]))
                        for c in CONDS}
    per_bench[bench]["update_frac"] = {c: float(np.mean([r["update_frac"] for r in rows if r["cond"]==c and r["bench"]==bench]))
                                       for c in CONDS}

v5 = {c: paired("D_surprise", c, ["V5_heavytail"]) for c in
      ["C_random","E_fixed_threshold","F_periodic","G_set_membership","B_continuous"]}

falsifiers = {
  "J1_surprise_not_special": bool(primary["delta"] <= 0.01 or primary["ci95"][0] <= 0),
  "J2_periodic_matches_D": None,  # filled below: F within 0.01 of D or CI incl 0
  "J3_pf_j2_not_replicate": None,
  "J4_alignment_not_necessary": None,
  "J5_near_full_fails": None,
}
d_f = paired("D_surprise", "F_periodic")
d_c = paired("D_surprise", "C_random")
d_h = paired("D_surprise", "H_shuffled_surprise")
b_d = paired("B_continuous", "D_surprise")
falsifiers["J2_periodic_matches_D"] = bool(d_f["delta"] <= 0.01 or d_f["ci95"][0] <= 0)
falsifiers["J3_pf_j2_not_replicate"] = bool(d_c["delta"] <= 0.01 or d_c["ci95"][0] <= 0)
falsifiers["J4_alignment_not_necessary"] = bool(d_h["delta"] <= 0 or d_h["ci95"][0] <= 0)
falsifiers["J5_near_full_fails"] = bool(b_d["delta"] > 0.02)

summary = dict(
    protocol_commit="ad4c77c197609b0b5360a7dacb5f5953a4cae548",
    calibration=json.load(open(os.path.join(OUT, "calibration.json"))),
    primary_outcome=dict(description="D surprise minus best(E/F/G), pooled V1-V4, 40 seeds",
                         **primary),
    pooled_levels_V1_V4=levels,
    paired=dict(D_minus_E=paired("D_surprise","E_fixed_threshold"),
                D_minus_F=d_f, D_minus_G=paired("D_surprise","G_set_membership"),
                D_minus_C=d_c, D_minus_H=d_h, B_minus_D=b_d,
                D_minus_E_rm=paired("D_surprise","E_rm_rate_matched"),
                D_minus_F_rm=paired("D_surprise","F_rm_rate_matched"),
                D_minus_G_rm=paired("D_surprise","G_rm_rate_matched")),
    falsifiers_triggered=falsifiers,
    update_frac_V1_V4={c: mean_field(c, "update_frac") for c in CONDS},
    mac_per_step_V1_V4={c: mean_field(c, "mac_per_step") for c in CONDS},
    retention_V1_V4={c: mean_field(c, "retention") for c in CONDS},
    recovery_V1_V4={c: mean_field(c, "recovery") for c in CONDS},
    energy_per_success_V1_V4={c: mean_field(c, "energy_per_success") for c in CONDS},
    per_bench=per_bench,
    V5_heavytail_separate=dict(levels=per_bench["V5_heavytail"],
                               D_minus={k: v for k, v in v5.items()}),
    d_frac_of_continuous=float(levels["D_surprise"]/levels["B_continuous"]) if levels["B_continuous"] else None,
)
json.dump(summary, open(os.path.join(OUT, "pf_j3_summary.json"), "w"), indent=2)

# plot: pooled levels + per-bench D vs best standard
fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
short = ["A\nfixed","B\ncont.","C\nrandom","D\nsurprise","E\nthresh.","F\nperiodic","G\nset-mem.","H\nshuffled"]
vals = [levels[c] for c in CONDS[:8]]
cols = ["#999999","#333333","#bbbbbb","#d4a017","#4a7ebb","#7aa87a","#9a6bb5","#cccccc"]
axes[0].bar(short, vals, color=cols)
axes[0].set_ylabel("mean prequential R² (V1–V4 pooled)")
axes[0].set_title("PF-J3 pooled levels, 40 seeds")
for i, v in enumerate(vals):
    axes[0].text(i, v+0.01, f"{v:.3f}", ha="center", fontsize=8)
benches = PRIMARY + ["V5_heavytail"]
x = np.arange(len(benches)); wdt = 0.38
axes[1].bar(x-wdt/2, [per_bench[b]["D_surprise"] for b in benches], wdt, label="D surprise", color="#d4a017")
axes[1].bar(x+wdt/2, [per_bench[b][best_std] for b in benches], wdt, label=f"best std ({best_std})", color="#4a7ebb")
axes[1].set_xticks(x); axes[1].set_xticklabels([b.split("_")[0] for b in benches])
axes[1].set_ylabel("mean R²"); axes[1].legend(fontsize=8)
axes[1].set_title("Per benchmark (V5 heavy-tail separate)")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "pf_j3_plot.png"), dpi=150)
print(json.dumps({k: summary[k] for k in ("primary_outcome","pooled_levels_V1_V4","falsifiers_triggered","update_frac_V1_V4")}, indent=2))
