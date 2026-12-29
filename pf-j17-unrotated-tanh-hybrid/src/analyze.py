"""PF-J17 analysis: statistically hardened Y1-Y7 + top-level HB Holm-Bonferroni gate (tanh ONLY),
mandatory H1 vs tanh FIR disclosure, observational tanh saturation slopes,
firewalled J1 (symmetric shared-(g,q) gate audit), J2 (unrotated vs rotated basis replication),
J3 (H6 switching), J4 (cont_nlms readout generality), and summary plot.
Protocol commit: ca896b7b48b9495d7c2ff675cb25fbe6fe897555.
"""
import csv
import json
import math
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.join(os.path.dirname(__file__), "..")
RES = os.path.join(BASE, "results")

PROTOCOL_COMMIT = "ca896b7b48b9495d7c2ff675cb25fbe6fe897555"
T_CRIT_39 = 2.0226909200367604
SEEDS = list(range(9201, 9241))

UNROT_ARMS = [
    "unrot_hybrid_50_50",
    "unrot_hybrid_30_70",
    "unrot_detuned_hybrid_50_50",
    "unrot_harmonic_pure",
    "unrot_broadband_ortho",
]
ARMS = UNROT_ARMS + ["tapped_delay_ctrl"]
J2_ROT_PAIRS = [
    ("unrot_hybrid_50_50", "rot_hybrid_50_50"),
    ("unrot_harmonic_pure", "rot_harmonic_pure"),
    ("unrot_broadband_ortho", "rot_broadband_ortho"),
]
BENCHES_PRIMARY = [
    "H1_harmonic_clean",
    "H2_inharmonic_clean",
    "H3_harmonic_noisy_stress",
    "H4_freq_shift_fragility",
    "H5_broadband_ar_control",
]


def t_two_sided_p(t_stat, df=39):
    if not math.isfinite(t_stat):
        return 0.0
    t_abs = abs(float(t_stat))
    if t_abs == 0.0:
        return 1.0
    assert df % 2 == 1
    m = (df - 1) // 2
    theta = math.atan(t_abs / math.sqrt(float(df)))
    c = math.cos(theta)
    s = math.sin(theta)
    c2 = c * c
    term = 1.0
    acc = 1.0
    for j in range(1, m):
        term *= (2.0 * j) / (2.0 * j + 1.0) * c2
        acc += term
    cdf_abs = (2.0 / math.pi) * (theta + s * c * acc)
    return max(0.0, min(1.0, 1.0 - cdf_abs))


def holm_bonferroni(p_dict):
    items = sorted(p_dict.items(), key=lambda kv: kv[1])
    m = len(items)
    adj = {}
    running_max = 0.0
    for idx_i, (k, p) in enumerate(items):
        val = min(1.0, (m - idx_i) * p)
        if val > running_max:
            running_max = val
        adj[k] = running_max
    return adj


def load_csv(path):
    rows = list(csv.DictReader(open(path)))
    for r in rows:
        for k in ("g", "r2", "mse", "r2_lin", "mean_tanh_slope"):
            r[k] = float(r[k])
        for k in ("seed", "feature_mac", "readout_mac", "mac_step", "nnz_W"):
            r[k] = int(r[k])
        r["block_r2"] = [float(x) for x in r["block_r2"].split(";")]
        r["eq"] = float(np.mean(r["block_r2"]))
        r["h4_shift"] = 0.5 * (r["block_r2"][1] + r["block_r2"][2])
        r["h4_recov"] = r["block_r2"][3]
    return rows


def paired_delta(idx, a, b, benches, metric="r2"):
    ds = []
    per_seed = []
    for s in SEEDS:
        vals = []
        for be in benches:
            v = idx[(s, be, a)][metric] - idx[(s, be, b)][metric]
            ds.append(v)
            vals.append(v)
        per_seed.append(float(np.mean(vals)))
    ds = np.array(ds, dtype=float)
    ps = np.array(per_seed, dtype=float)
    se_seed = float(ps.std(ddof=1) / math.sqrt(len(ps)))
    pm = float(ps.mean())
    t_stat = (pm / se_seed) if se_seed > 0 else (math.inf if pm != 0 else 0.0)
    return dict(
        mean=float(ds.mean()),
        se_seed=se_seed,
        t_stat=t_stat,
        p_two_sided=t_two_sided_p(t_stat, df=len(SEEDS) - 1),
        seed_ci_t39=[pm - T_CRIT_39 * se_seed, pm + T_CRIT_39 * se_seed],
        wins=int((ds > 0).sum()),
        n=int(len(ds)),
        seed_wins=int((ps > 0).sum()),
        n_seeds=int(len(ps)),
    )


def paired_above_chord(idx, arm, benches, metric="r2"):
    """Paired delta of arm above UNROTATED 50/50 specialist chord."""
    ds = []
    per_seed = []
    for s in SEEDS:
        vals = []
        for be in benches:
            chord = 0.5 * idx[(s, be, "unrot_harmonic_pure")][metric] + 0.5 * idx[(s, be, "unrot_broadband_ortho")][metric]
            v = idx[(s, be, arm)][metric] - chord
            ds.append(v)
            vals.append(v)
        per_seed.append(float(np.mean(vals)))
    ds = np.array(ds, dtype=float)
    ps = np.array(per_seed, dtype=float)
    se_seed = float(ps.std(ddof=1) / math.sqrt(len(ps)))
    pm = float(ps.mean())
    t_stat = (pm / se_seed) if se_seed > 0 else (math.inf if pm != 0 else 0.0)
    return dict(
        mean=float(ds.mean()),
        se_seed=se_seed,
        t_stat=t_stat,
        p_two_sided=t_two_sided_p(t_stat, df=len(SEEDS) - 1),
        seed_ci_t39=[pm - T_CRIT_39 * se_seed, pm + T_CRIT_39 * se_seed],
        wins=int((ds > 0).sum()),
        n=int(len(ds)),
        seed_wins=int((ps > 0).sum()),
        n_seeds=int(len(ps)),
    )


def paired_rel_mse_red(idx, a, b, benches):
    per_seed = []
    for s in SEEDS:
        mse_a = float(np.mean([idx[(s, be, a)]["mse"] for be in benches]))
        mse_b = float(np.mean([idx[(s, be, b)]["mse"] for be in benches]))
        per_seed.append((mse_b - mse_a) / mse_b)
    ps = np.array(per_seed, dtype=float)
    pm = float(ps.mean())
    se_seed = float(ps.std(ddof=1) / math.sqrt(len(ps)))
    t_stat = (pm / se_seed) if se_seed > 0 else 0.0
    return dict(
        mean=pm,
        seed_ci_t39=[pm - T_CRIT_39 * se_seed, pm + T_CRIT_39 * se_seed],
        p_two_sided=t_two_sided_p(t_stat, df=len(SEEDS) - 1),
        seed_wins=int((ps > 0).sum()),
    )


def evaluate_gates(idx):
    # Y1: H1 clean harmonic (ceiling-safe) + mandatory H1 vs tanh FIR reporting
    y1_r2 = paired_delta(idx, "unrot_hybrid_50_50", "unrot_broadband_ortho", ["H1_harmonic_clean"])
    y1_mse = paired_rel_mse_red(idx, "unrot_hybrid_50_50", "unrot_broadband_ortho", ["H1_harmonic_clean"])
    h1_vs_fir = paired_delta(idx, "unrot_hybrid_50_50", "tapped_delay_ctrl", ["H1_harmonic_clean"])
    y1_bar = (
        ((y1_r2["mean"] >= 0.005) and (y1_r2["seed_ci_t39"][0] > 0.0))
        or ((y1_mse["mean"] >= 0.10) and (y1_mse["seed_ci_t39"][0] > 0.0))
    )
    y1_trig = not y1_bar

    # Y2: H3 substantial noisy stress rejection (>= +0.10 pooled AND eq-block, CIs > 0)
    y2_p = paired_delta(idx, "unrot_hybrid_50_50", "unrot_broadband_ortho", ["H3_harmonic_noisy_stress"])
    y2_eq = paired_delta(idx, "unrot_hybrid_50_50", "unrot_broadband_ortho", ["H3_harmonic_noisy_stress"], metric="eq")
    y2_trig = bool(
        (y2_p["mean"] < 0.10)
        or (y2_eq["mean"] < 0.10)
        or (y2_p["seed_ci_t39"][0] <= 0.0)
        or (y2_eq["seed_ci_t39"][0] <= 0.0)
    )

    # Y3: Specificity vs unrot_detuned_hybrid_50_50 (>= +0.03 on H1+H3, CI > 0, > 0 on H3)
    y3_p = paired_delta(idx, "unrot_hybrid_50_50", "unrot_detuned_hybrid_50_50", ["H1_harmonic_clean", "H3_harmonic_noisy_stress"])
    y3_h3 = paired_delta(idx, "unrot_hybrid_50_50", "unrot_detuned_hybrid_50_50", ["H3_harmonic_noisy_stress"])
    y3_trig = bool((y3_p["mean"] < 0.03) or (y3_p["seed_ci_t39"][0] <= 0.0) or (y3_h3["mean"] <= 0.0))

    # Y4: Non-triviality vs 80-tap nonlinear tanh FIR (>= +0.05 on H3, CI > 0)
    y4_p = paired_delta(idx, "unrot_hybrid_50_50", "tapped_delay_ctrl", ["H3_harmonic_noisy_stress"])
    y4_trig = bool((y4_p["mean"] < 0.05) or (y4_p["seed_ci_t39"][0] <= 0.0))

    # Y5 (Dove B1 exact): H5 broadband non-inferiority (>= -0.15 & CI_lo > -0.15) AND rescue vs hp (>= +0.25 & CI_lo > 0)
    y5_bo = paired_delta(idx, "unrot_hybrid_50_50", "unrot_broadband_ortho", ["H5_broadband_ar_control"])
    y5_hp = paired_delta(idx, "unrot_hybrid_50_50", "unrot_harmonic_pure", ["H5_broadband_ar_control"])
    y5_trig = bool(
        (y5_bo["mean"] < -0.15)
        or (y5_bo["seed_ci_t39"][0] <= -0.15)
        or (y5_hp["mean"] < 0.25)
        or (y5_hp["seed_ci_t39"][0] <= 0.0)
    )

    # Y6: Above UNROTATED 50/50 time-sharing chord (> +0.02 on BOTH H3 and H5, CIs > 0)
    y6_h3 = paired_above_chord(idx, "unrot_hybrid_50_50", ["H3_harmonic_noisy_stress"])
    y6_h5 = paired_above_chord(idx, "unrot_hybrid_50_50", ["H5_broadband_ar_control"])
    y6_trig = bool(
        (y6_h3["mean"] <= 0.02)
        or (y6_h5["mean"] <= 0.02)
        or (y6_h3["seed_ci_t39"][0] <= 0.0)
        or (y6_h5["seed_ci_t39"][0] <= 0.0)
    )

    # Y7: H4 shifted frequency symmetry (>= +0.02 & CI > 0) + blk3 recovery (> 0 & CI > 0)
    y7_sh = paired_delta(idx, "unrot_detuned_hybrid_50_50", "unrot_hybrid_50_50", ["H4_freq_shift_fragility"], metric="h4_shift")
    y7_rc = paired_delta(idx, "unrot_hybrid_50_50", "unrot_detuned_hybrid_50_50", ["H4_freq_shift_fragility"], metric="h4_recov")
    y7_trig = bool(
        (y7_sh["mean"] < 0.02)
        or (y7_sh["seed_ci_t39"][0] <= 0.0)
        or (y7_rc["mean"] <= 0.0)
        or (y7_rc["seed_ci_t39"][0] <= 0.0)
    )

    # HB: Separate top-level Holm-Bonferroni gate across all 7 directional p-values
    raw_p = dict(
        Y1=y1_r2["p_two_sided"] if y1_r2["mean"] > 0 else 1.0,
        Y2=y2_p["p_two_sided"] if y2_p["mean"] > 0 else 1.0,
        Y3=y3_p["p_two_sided"] if y3_p["mean"] > 0 else 1.0,
        Y4=y4_p["p_two_sided"] if y4_p["mean"] > 0 else 1.0,
        Y5=y5_hp["p_two_sided"] if y5_hp["mean"] > 0 else 1.0,
        Y6=max(
            y6_h3["p_two_sided"] if y6_h3["mean"] > 0 else 1.0,
            y6_h5["p_two_sided"] if y6_h5["mean"] > 0 else 1.0,
        ),
        Y7=max(
            y7_sh["p_two_sided"] if y7_sh["mean"] > 0 else 1.0,
            y7_rc["p_two_sided"] if y7_rc["mean"] > 0 else 1.0,
        ),
    )
    holm_p = holm_bonferroni(raw_p)
    hb_trig = not all(p < 0.05 for p in holm_p.values())

    falsifiers = {
        "Y1_H1_clean_harmonic": dict(
            triggered=y1_trig,
            r2_delta=round(y1_r2["mean"], 4),
            t39_ci=[round(x, 4) for x in y1_r2["seed_ci_t39"]],
            seed_wins=y1_r2["seed_wins"],
            rel_mse_red=round(y1_mse["mean"], 4),
            h1_vs_fir=round(h1_vs_fir["mean"], 4),
            h1_vs_fir_ci=[round(x, 4) for x in h1_vs_fir["seed_ci_t39"]],
        ),
        "Y2_H3_noisy_rejection": dict(
            triggered=y2_trig,
            vs_bo=round(y2_p["mean"], 4),
            t39_ci=[round(x, 4) for x in y2_p["seed_ci_t39"]],
            seed_wins=y2_p["seed_wins"],
            vs_bo_eq=round(y2_eq["mean"], 4),
            eq_ci=[round(x, 4) for x in y2_eq["seed_ci_t39"]],
        ),
        "Y3_H1H3_specificity": dict(
            triggered=y3_trig,
            h1h3_delta=round(y3_p["mean"], 4),
            t39_ci=[round(x, 4) for x in y3_p["seed_ci_t39"]],
            seed_wins=y3_p["seed_wins"],
            h3_delta=round(y3_h3["mean"], 4),
            h3_ci=[round(x, 4) for x in y3_h3["seed_ci_t39"]],
        ),
        "Y4_H3_vs_tanh_FIR": dict(
            triggered=y4_trig,
            h3_delta=round(y4_p["mean"], 4),
            t39_ci=[round(x, 4) for x in y4_p["seed_ci_t39"]],
            seed_wins=y4_p["seed_wins"],
        ),
        "Y5_H5_broadband_rescue": dict(
            triggered=y5_trig,
            vs_bo=round(y5_bo["mean"], 4),
            vs_bo_ci=[round(x, 4) for x in y5_bo["seed_ci_t39"]],
            vs_hp=round(y5_hp["mean"], 4),
            vs_hp_ci=[round(x, 4) for x in y5_hp["seed_ci_t39"]],
            vs_hp_seed_wins=y5_hp["seed_wins"],
        ),
        "Y6_above_unrot_50_50_chord": dict(
            triggered=y6_trig,
            h3_above_chord=round(y6_h3["mean"], 4),
            h3_ci=[round(x, 4) for x in y6_h3["seed_ci_t39"]],
            h3_seed_wins=y6_h3["seed_wins"],
            h5_above_chord=round(y6_h5["mean"], 4),
            h5_ci=[round(x, 4) for x in y6_h5["seed_ci_t39"]],
            h5_seed_wins=y6_h5["seed_wins"],
        ),
        "Y7_H4_symmetry_and_recovery": dict(
            triggered=y7_trig,
            det_minus_hyb_shift=round(y7_sh["mean"], 4),
            shift_ci=[round(x, 4) for x in y7_sh["seed_ci_t39"]],
            shift_seed_wins=y7_sh["seed_wins"],
            recov_blk3=round(y7_rc["mean"], 4),
            recov_ci=[round(x, 4) for x in y7_rc["seed_ci_t39"]],
            recov_seed_wins=y7_rc["seed_wins"],
        ),
        "HB_holm_bonferroni": dict(
            triggered=hb_trig,
            raw_p=raw_p,
            adj_p=holm_p,
        ),
    }
    trig = [k for k, v in falsifiers.items() if v["triggered"]]
    return falsifiers, trig


def make_plot(means, h3_blks, j2_deltas, j3_means):
    fig, axes = plt.subplots(2, 2, figsize=(13.6, 9.4))
    fig.suptitle(
        "PF-J17: Matched-Basis Unrotated 2x2 tanh Hybrid Eigen-Spectrum vs Unrotated 50/50 Chord\n"
        "Protocol ca896b7 (40 fresh seeds 9201–9240 | tanh ONLY | W=B(theta) 13,280 MAC | J1–J4 firewalled)",
        fontsize=10.4,
        fontweight="bold",
    )
    colors = {
        "unrot_hybrid_50_50": "#1f77b4",
        "unrot_hybrid_30_70": "#9467bd",
        "unrot_detuned_hybrid_50_50": "#2ca02c",
        "unrot_harmonic_pure": "#d62728",
        "unrot_broadband_ortho": "#ff7f0e",
        "tapped_delay_ctrl": "#7f7f7f",
    }
    short = {
        "unrot_hybrid_50_50": "unrot_hyb_50 (PRI)",
        "unrot_hybrid_30_70": "unrot_hyb_30",
        "unrot_detuned_hybrid_50_50": "unrot_det_50",
        "unrot_harmonic_pure": "unrot_harm (100%)",
        "unrot_broadband_ortho": "unrot_broad (0%)",
        "tapped_delay_ctrl": "tanh FIR (1.46x)",
    }

    # Panel A: (H3, H5) Unrotated Pareto Frontier vs Unrotated 50/50 Chord (Y5/Y6)
    ax = axes[0, 0]
    x0, y0 = means["unrot_broadband_ortho"]["H3_harmonic_noisy_stress"], means["unrot_broadband_ortho"]["H5_broadband_ar_control"]
    x1, y1 = means["unrot_harmonic_pure"]["H3_harmonic_noisy_stress"], means["unrot_harmonic_pure"]["H5_broadband_ar_control"]
    ax.plot([x0, x1], [y0, y1], ls="--", color="#444444", lw=1.4, label="unrotated 50/50 chord", zorder=2)
    ax.scatter([(x0 + x1) / 2], [(y0 + y1) / 2], marker="x", s=72, color="#444444", zorder=3)
    ax.annotate("unrot 50/50\nchord midpoint", ((x0 + x1) / 2, (y0 + y1) / 2), textcoords="offset points", xytext=(8, -16), fontsize=7.0, color="#444444")

    p_arms = ["unrot_broadband_ortho", "unrot_hybrid_30_70", "unrot_hybrid_50_50", "unrot_harmonic_pure"]
    px = [means[a]["H3_harmonic_noisy_stress"] for a in p_arms]
    py = [means[a]["H5_broadband_ar_control"] for a in p_arms]
    ax.plot(px, py, color="#1f77b4", lw=1.8, alpha=0.65, zorder=2)

    offsets = {
        "unrot_broadband_ortho": (-76, 14),
        "unrot_detuned_hybrid_50_50": (-70, -32),
        "unrot_hybrid_30_70": (10, 18),
        "unrot_hybrid_50_50": (18, -22),
        "unrot_harmonic_pure": (-102, 8),
        "tapped_delay_ctrl": (8, -4),
    }
    for a in ARMS:
        x = means[a]["H3_harmonic_noisy_stress"]
        y = means[a]["H5_broadband_ar_control"]
        mk = "*" if a == "unrot_hybrid_50_50" else "o"
        sz = 190 if a == "unrot_hybrid_50_50" else 74
        ax.scatter(x, y, c=colors[a], s=sz, marker=mk, zorder=4)
        dx, dy = offsets[a]
        use_arrow = a in ("unrot_broadband_ortho", "unrot_detuned_hybrid_50_50", "unrot_hybrid_30_70", "unrot_hybrid_50_50")
        ap = dict(arrowstyle="-", color="#888888", lw=0.7) if use_arrow else None
        ax.annotate(short[a], (x, y), textcoords="offset points", xytext=(dx, dy), fontsize=7.4, arrowprops=ap)
    ax.set_xlabel("H3 Noisy Harmonic R² (tanh)")
    ax.set_ylabel("H5 Broadband AR(2) R² (tanh)")
    ax.set_title("A. Unrotated (H3, H5) Frontier vs Unrotated 50/50 Chord (Y5/Y6)")
    ax.set_xlim(min(means[a]["H3_harmonic_noisy_stress"] for a in ARMS) - 0.05,
                max(means[a]["H3_harmonic_noisy_stress"] for a in ARMS) + 0.07)
    ax.set_ylim(min(means[a]["H5_broadband_ar_control"] for a in ARMS) - 0.06, 1.08)
    ax.grid(True, alpha=0.3)

    # Panel B: H3 Per-Block R² (+6, 0, -6, +6 dB SNR)
    ax = axes[0, 1]
    bx = np.arange(4)
    for a in ARMS:
        lw = 2.6 if a == "unrot_hybrid_50_50" else 1.6
        ax.plot(bx, h3_blks[a], marker="o", linewidth=lw, color=colors[a], label=short[a])
    ax.set_xticks(bx)
    ax.set_xticklabels(["Blk 1\n(+6 dB)", "Blk 2\n(0 dB)", "Blk 3\n(-6 dB)", "Blk 4\n(+6 dB)"])
    ax.set_ylabel("Mean Scalar R² (tanh)")
    ax.set_title("B. H3 Harmonic Signal in Broadband Noise (Y2/Y3/Y4)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7.3, ncol=2, loc="lower left", framealpha=0.92)

    # Panel C: Firewalled J2 Unrotated - Dense-Q Basis Gain (matched g, q) across H1-H5
    ax = axes[1, 0]
    b_labels = ["H1", "H2", "H3", "H4", "H5"]
    x_pos = np.arange(len(b_labels))
    w = 0.25
    j2_cols = [("#1f77b4", "hybrid_50_50"), ("#d62728", "harmonic_pure"), ("#ff7f0e", "broadband_ortho")]
    for j, (col, key) in enumerate(j2_cols):
        vals = [j2_deltas[key][bk]["mean"] for bk in BENCHES_PRIMARY]
        ax.bar(x_pos + (j - 1) * w, vals, w, label=f"unrot - rot ({key})", color=col, alpha=0.9)
    ax.axhline(0.0, color="#333333", lw=0.9)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(b_labels)
    ax.set_ylabel("Delta R² (Unrotated B - Dense Q B Qᵀ)")
    ax.set_title("C. Firewalled J2: General Unrotated-Basis Effect (Matched g, q)")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=7.6, loc="upper left")

    # Panel D: Firewalled J3 H6 Alternating Switching Stream
    ax = axes[1, 1]
    a_x = np.arange(len(ARMS))
    w2 = 0.36
    vp = [j3_means[a]["r2"] for a in ARMS]
    ve = [j3_means[a]["eq"] for a in ARMS]
    ax.bar(a_x - w2 / 2, vp, w2, label="Pooled R²", color="#4c78a8", alpha=0.9)
    ax.bar(a_x + w2 / 2, ve, w2, label="Equal-Block R²", color="#f58518", alpha=0.9)
    ax.set_xticks(a_x)
    ax.set_xticklabels(["hyb\n50/50", "hyb\n30/70", "det\n50/50", "harm\npure", "broad\northo", "tanh\nFIR"], fontsize=8.0)
    ax.set_ylabel("Mean Scalar R² (H6 Alternating Stream)")
    ax.set_title("D. Firewalled J3: Single-Episode H6 Switch (Harmonic <-> AR(2))")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=8.0, loc="lower right")

    plt.tight_layout(rect=[0, 0, 1, 0.93])
    out_path = os.path.join(RES, "pf_j17_plot.png")
    plt.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main():
    rows = load_csv(os.path.join(RES, "trials.csv"))
    j1_rows = load_csv(os.path.join(RES, "j1_shared_gq_trials.csv"))
    j2_rows = load_csv(os.path.join(RES, "j2_basis_trials.csv"))
    j3_rows = load_csv(os.path.join(RES, "j3_switch_trials.csv"))
    j4_rows = load_csv(os.path.join(RES, "j4_nlms_trials.csv"))

    idx = {(r["seed"], r["bench"], r["arm"]): r for r in rows}
    j1_idx = {(r["seed"], r["bench"], r["arm"]): r for r in j1_rows}
    # Add tapped_delay_ctrl from primary idx into j1_idx so Y4 evaluates cleanly in J1
    for (s, be, a), r in idx.items():
        if a == "tapped_delay_ctrl":
            j1_idx[(s, be, a)] = r
    j2_comb = dict(idx)
    j2_comb.update({(r["seed"], r["bench"], r["arm"]): r for r in j2_rows})
    j3_idx = {(r["seed"], r["bench"], r["arm"]): r for r in j3_rows}
    j4_idx = {(r["seed"], r["bench"], r["arm"]): r for r in j4_rows}

    def summarize_means(data, arm_list=ARMS, benches=BENCHES_PRIMARY):
        out = {}
        for a in arm_list:
            sel = [r for r in data if r["arm"] == a]
            d = dict(
                r2=float(np.mean([r["r2"] for r in sel])),
                eq=float(np.mean([r["eq"] for r in sel])),
                mac=float(np.mean([r["mac_step"] for r in sel])),
                mean_tanh_slope=float(np.mean([r["mean_tanh_slope"] for r in sel])),
            )
            for bk in benches:
                sb = [r for r in sel if r["bench"] == bk]
                if sb:
                    d[bk] = float(np.mean([r["r2"] for r in sb]))
                    d[bk + "_eq"] = float(np.mean([r["eq"] for r in sb]))
                    d[bk + "_lin"] = float(np.mean([r["r2_lin"] for r in sb]))
                    d[bk + "_slope"] = float(np.mean([r["mean_tanh_slope"] for r in sb]))
            sb4 = [r for r in sel if r["bench"] == "H4_freq_shift_fragility"]
            if sb4:
                d["H4_shift"] = float(np.mean([r["h4_shift"] for r in sb4]))
                d["H4_recov"] = float(np.mean([r["h4_recov"] for r in sb4]))
            out[a] = d
        return out

    means = summarize_means(rows, ARMS, BENCHES_PRIMARY)
    j1_means = summarize_means(j1_rows, UNROT_ARMS, BENCHES_PRIMARY)
    j3_means = summarize_means(j3_rows, ARMS, ["H6_switch_harm_broad"])
    j4_means = summarize_means(j4_rows, ARMS, BENCHES_PRIMARY)

    # Primary gates Y1-Y7 + HB
    falsifiers, trig = evaluate_gates(idx)
    # Firewalled J1 shared-(g,q) gates (cannot rescue failed primary)
    j1_falsifiers, j1_trig = evaluate_gates(j1_idx)

    # Firewalled J2 basis deltas (unrot - rot at matched g, q)
    j2_deltas = {}
    for unrot_a, rot_a in J2_ROT_PAIRS:
        key = unrot_a.replace("unrot_", "")
        j2_deltas[key] = {bk: paired_delta(j2_comb, unrot_a, rot_a, [bk]) for bk in BENCHES_PRIMARY}

    # Firewalled J3 H6 switching deltas
    j3_deltas = dict(
        hyb50_vs_harm_eq=paired_delta(j3_idx, "unrot_hybrid_50_50", "unrot_harmonic_pure", ["H6_switch_harm_broad"], metric="eq"),
        hyb50_vs_broad_eq=paired_delta(j3_idx, "unrot_hybrid_50_50", "unrot_broadband_ortho", ["H6_switch_harm_broad"], metric="eq"),
        hyb50_vs_det_eq=paired_delta(j3_idx, "unrot_hybrid_50_50", "unrot_detuned_hybrid_50_50", ["H6_switch_harm_broad"], metric="eq"),
        hyb50_vs_fir_eq=paired_delta(j3_idx, "unrot_hybrid_50_50", "tapped_delay_ctrl", ["H6_switch_harm_broad"], metric="eq"),
    )

    # Firewalled J4 cont_nlms deltas
    j4_deltas = dict(
        H1_hyb_vs_bo=paired_delta(j4_idx, "unrot_hybrid_50_50", "unrot_broadband_ortho", ["H1_harmonic_clean"]),
        H1_hyb_vs_fir=paired_delta(j4_idx, "unrot_hybrid_50_50", "tapped_delay_ctrl", ["H1_harmonic_clean"]),
        H3_hyb_vs_bo=paired_delta(j4_idx, "unrot_hybrid_50_50", "unrot_broadband_ortho", ["H3_harmonic_noisy_stress"]),
        H3_hyb_vs_det=paired_delta(j4_idx, "unrot_hybrid_50_50", "unrot_detuned_hybrid_50_50", ["H3_harmonic_noisy_stress"]),
        H3_hyb_vs_fir=paired_delta(j4_idx, "unrot_hybrid_50_50", "tapped_delay_ctrl", ["H3_harmonic_noisy_stress"]),
        H5_hyb_vs_bo=paired_delta(j4_idx, "unrot_hybrid_50_50", "unrot_broadband_ortho", ["H5_broadband_ar_control"]),
        H5_hyb_vs_hp=paired_delta(j4_idx, "unrot_hybrid_50_50", "unrot_harmonic_pure", ["H5_broadband_ar_control"]),
    )

    h3_blks = {
        a: [float(np.mean([r["block_r2"][i] for r in rows if r["arm"] == a and r["bench"] == "H3_harmonic_noisy_stress"])) for i in range(4)]
        for a in ARMS
    }

    summary = dict(
        protocol_commit=PROTOCOL_COMMIT,
        primary_rows=len(rows),
        j1_rows=len(j1_rows),
        j2_rows=len(j2_rows),
        j3_rows=len(j3_rows),
        j4_rows=len(j4_rows),
        passed_all=(len(trig) == 0),
        triggered=trig,
        falsifiers=falsifiers,
        means=means,
        j1_shared_gq_means=j1_means,
        j3_switch_means=j3_means,
        j4_nlms_means=j4_means,
        diagnostics_firewalled=dict(
            J1_shared_gq_passed_all=(len(j1_trig) == 0),
            J1_shared_gq_triggered=j1_trig,
            J1_shared_gq_falsifiers=j1_falsifiers,
            J2_basis_unrot_minus_rot=j2_deltas,
            J3_switch_deltas=j3_deltas,
            J4_nlms_deltas=j4_deltas,
        ),
        h3_blks=h3_blks,
    )
    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    plot_path = make_plot(means, h3_blks, j2_deltas, j3_means)

    print("=== PF-J17 UNROTATED 2x2 TANH HYBRID PRIMARY VERDICT (Y1-Y7 + HB) ===")
    print("PASSED ALL:", (len(trig) == 0), "| TRIGGERED:", trig)
    for k, v in falsifiers.items():
        print(f"  {k}: {'FAIL' if v['triggered'] else 'pass'} -> {v}")

    print("\n=== ARM MEANS (tanh ONLY, locked fixed_kalman) ===")
    print(f"{'arm':28s} {'H1':>7s} {'H2':>7s} {'H3':>7s} {'H4_sh':>7s} {'H4_rc':>7s} {'H5':>7s} {'H6_eq':>7s} {'slope':>6s} {'MAC':>6s}")
    for a in ARMS:
        v = means[a]
        j3v = j3_means[a]["eq"]
        print(
            f"{a:28s} {v['H1_harmonic_clean']:7.4f} {v['H2_inharmonic_clean']:7.4f} "
            f"{v['H3_harmonic_noisy_stress']:7.4f} {v['H4_shift']:7.4f} {v['H4_recov']:7.4f} "
            f"{v['H5_broadband_ar_control']:7.4f} {j3v:7.4f} {v['mean_tanh_slope']:6.3f} {v['mac']:6.0f}"
        )

    print("\n=== J1 FIREWALLED (Symmetric shared g,q — cannot rescue failed primary) ===")
    print("J1 PASSED ALL:", (len(j1_trig) == 0), "| J1 TRIGGERED:", j1_trig)
    for k, v in j1_falsifiers.items():
        print(f"  {k}: {'FAIL' if v['triggered'] else 'pass'} -> {v}")

    print("\n=== J2 FIREWALLED: Unrotated B - Dense Q B Q^T (matched g, q) ===")
    for key, bdict in j2_deltas.items():
        line = "  ".join(f"{bk[:2]}:{bdict[bk]['mean']:+.4f}({bdict[bk]['seed_wins']}/40)" for bk in BENCHES_PRIMARY)
        print(f"  {key:16s}: {line}")

    print("\n=== J3 FIREWALLED: H6 Single-Episode Switching (eq-block R²) ===")
    for k, d in j3_deltas.items():
        ci = d["seed_ci_t39"]
        print(f"  {k:20s}: {d['mean']:+.4f}  t39_CI=[{ci[0]:+.4f}, {ci[1]:+.4f}]  seeds={d['seed_wins']}/40")

    print("\n=== J4 FIREWALLED: cont_nlms O(N) Readout ===")
    for k, d in j4_deltas.items():
        ci = d["seed_ci_t39"]
        print(f"  {k:20s}: {d['mean']:+.4f}  t39_CI=[{ci[0]:+.4f}, {ci[1]:+.4f}]  seeds={d['seed_wins']}/40")
    print("\nPlot saved:", plot_path)


if __name__ == "__main__":
    main()
