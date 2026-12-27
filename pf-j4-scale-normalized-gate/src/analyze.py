"""PF-J4 analysis: primary outcome + falsifiers K1-K6 per PROTOCOL.md."""
import csv, json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "results")
rows = list(csv.DictReader(open(os.path.join(OUT, "trials.csv"))))
for r in rows:
    for f in ("seed", "r2", "mse", "update_frac", "mac_per_step", "recovery", "retention"):
        r[f] = float(r[f])
BENCHES = ["W1_rossler", "W2_henon", "W3_nonlinear_ar", "W4_quasiperiodic",
           "S1_amplitude_shift", "S2_heavytail_constamp"]
CONDS = sorted(set(r["cond"] for r in rows))
SEEDS = sorted(set(int(r["seed"]) for r in rows))

def per_seed(cond, benches):
    return np.array([np.mean([r["r2"] for r in rows
                    if r["cond"] == cond and int(r["seed"]) == s and r["bench"] in benches])
                     for s in SEEDS])

def paired(a, b, benches):
    d = per_seed(a, benches) - per_seed(b, benches)
    ci = stats.t.interval(0.95, len(d)-1, loc=d.mean(), scale=stats.sem(d))
    return dict(delta=float(d.mean()), ci=[float(ci[0]), float(ci[1])],
                wins=int(np.sum(d > 0)), n=len(d),
                p=float(stats.ttest_1samp(d, 0).pvalue))

def mean_of(cond, benches, field="r2"):
    v = [r[field] for r in rows if r["cond"] == cond and r["bench"] in benches]
    return float(np.mean(v))

summary = {"protocol_commit": "763ab87a9b2e6ff5cbb0ea5cc56805a60b7cc3c7",
           "n_seeds": len(SEEDS), "conds": {}, "per_bench": {}}
for c in CONDS:
    summary["conds"][c] = dict(
        r2_pooled=mean_of(c, BENCHES), r2_W=mean_of(c, BENCHES[:4]),
        update_frac=mean_of(c, BENCHES, "update_frac"),
        mac_per_step=mean_of(c, BENCHES, "mac_per_step"),
        recovery=mean_of(c, BENCHES, "recovery"))
for b in BENCHES:
    summary["per_bench"][b] = {c: dict(r2=mean_of(c, [b]),
        update_frac=mean_of(c, [b], "update_frac")) for c in CONDS}

parts = ["bare_threshold", "mad_only", "huber_only"]
best_part = max(parts, key=lambda c: summary["conds"][c]["r2_pooled"])
primary = paired("mad_huber", best_part, BENCHES)
summary["primary"] = dict(best_part=best_part, **primary)
summary["paired"] = {
    "mad_huber_vs_bare_S1": paired("mad_huber", "bare_threshold", ["S1_amplitude_shift"]),
    "mad_huber_vs_bare_pooled": paired("mad_huber", "bare_threshold", BENCHES),
    "mad_huber_vs_mad_only": paired("mad_huber", "mad_only", BENCHES),
    "mad_huber_vs_huber_only": paired("mad_huber", "huber_only", BENCHES),
    "mad_huber_vs_huber_S2": paired("mad_huber", "huber_only", ["S2_heavytail_constamp"]),
}
conts = ["cont_ridge", "cont_kalman", "cont_nlms", "cont_matched_step"]
best_cont = max(conts, key=lambda c: summary["conds"][c]["r2_pooled"])
summary["best_regularized_continuous"] = best_cont
summary["paired"]["mad_huber_vs_best_cont"] = paired("mad_huber", best_cont, BENCHES)
summary["paired"]["mad_huber_vs_matched_step"] = paired("mad_huber", "cont_matched_step", BENCHES)
summary["paired"]["mad_huber_vs_tracecap_S2"] = paired("mad_huber", "cont_tracecap", ["S2_heavytail_constamp"])

# K2 starvation/runaway
block_rates = []
for r in rows:
    if r["cond"] == "mad_huber":
        block_rates += [float(x) for x in r["block_rates"].split(";")]
bench_rates = {b: summary["per_bench"][b]["mad_huber"]["update_frac"] for b in BENCHES}
k2 = min(block_rates) < 0.01 or max(block_rates) > 0.90 or \
     any(v < 0.05 or v > 0.60 for v in bench_rates.values())
summary["mad_huber_block_rate_minmax"] = [float(min(block_rates)), float(max(block_rates))]
summary["mad_huber_bench_rates"] = bench_rates

fals = {
 "K1_primary": primary["delta"] <= 0.01 or primary["ci"][0] <= 0,
 "K2_starve_runaway": bool(k2),
 "K3_scale_S1": summary["paired"]["mad_huber_vs_bare_S1"]["delta"] <= 0.05,
 "K4_continuous": summary["paired"]["mad_huber_vs_best_cont"]["delta"] < -0.01,
 "K5_step_size": abs(summary["paired"]["mad_huber_vs_matched_step"]["delta"]) <= 0.005,
 "K6_heavytail": summary["paired"]["mad_huber_vs_huber_S2"]["delta"] < -0.01
                 or summary["paired"]["mad_huber_vs_tracecap_S2"]["delta"] < 0,
}
summary["falsifiers_triggered"] = fals
summary["candidate_survives"] = not any(fals.values())
json.dump(summary, open(os.path.join(OUT, "pf_j4_summary.json"), "w"), indent=2)

order = ["frozen", "bare_threshold", "mad_only", "huber_only", "mad_huber",
         "cont_tracecap", "cont_ridge", "cont_kalman", "cont_nlms", "cont_matched_step"]
fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
for ax, benches, title in [(axes[0], BENCHES, "Pooled W1-W4+S1+S2 (primary)"),
                           (axes[1], ["S1_amplitude_shift"], "S1 amplitude x1/x0.25/x4/x1"),
                           (axes[2], ["S2_heavytail_constamp"], "S2 heavy-tail const amp")]:
    vals = [mean_of(c, benches) for c in order]
    cols = ["#c0392b" if c == "mad_huber" else "#7f8c8d" if c.startswith("cont") else "#2471a3"
            for c in order]
    ax.barh(order, vals, color=cols); ax.set_title(title, fontsize=10)
    ax.set_xlabel("mean prequential R2"); ax.tick_params(labelsize=8)
fig.suptitle("PF-J4 scale-normalized Huber gate (40 fresh seeds, protocol committed pre-run)")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "pf_j4_plot.png"), dpi=150)
print(json.dumps(summary, indent=2))
