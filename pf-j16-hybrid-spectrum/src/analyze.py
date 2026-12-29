"""PF-J16 analysis, statistically hardened X1-X7 + separate top-level HB Holm-Bonferroni gate,
mandatory PF-J15 narrowing carry-forwards (H1 vs tanh FIR, G4 cont_nlms H3 vs FIR),
firewalled G1 (tanh-only matched-g), G2 (4-point Pareto curve), G3 (H6 switching), G4 (cont_nlms), and plot.
Protocol commit: d7efe2e19199bad164ae5c9a7c9f05442855a1fa.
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

PROTOCOL_COMMIT = "d7efe2e19199bad164ae5c9a7c9f05442855a1fa"
T_CRIT_39 = 2.0226909200367604
SEEDS = list(range(8201, 8241))
CLASSES = ["tanh", "linear_res"]
ARMS = [
    "hybrid_50_50",
    "hybrid_30_70",
    "detuned_hybrid_50_50",
    "harmonic_pure",
    "broadband_ortho",
    "hybrid_block_diag",
    "tapped_delay_ctrl",
]
BENCHES_PRIMARY = [
    "H1_harmonic_clean",
    "H2_inharmonic_clean",
    "H3_harmonic_noisy_stress",
    "H4_freq_shift_fragility",
    "H5_broadband_ar_control",
]
CLIP_VIOL_LIMIT = 0.05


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
        for k in ("g", "r2", "mse", "r2_lin", "clip_frac"):
            r[k] = float(r[k])
        for k in ("seed", "feature_mac", "readout_mac", "mac_step", "nnz_W"):
            r[k] = int(r[k])
        r["block_r2"] = [float(x) for x in r["block_r2"].split(";")]
        r["eq"] = float(np.mean(r["block_r2"]))
        r["h4_shift"] = 0.5 * (r["block_r2"][1] + r["block_r2"][2])
        r["h4_recov"] = r["block_r2"][3]
    return rows


def paired_delta(idx, a, b, benches, cls=None, metric="r2"):
    ds = []
    per_seed = []
    cls_list = [cls] if cls else CLASSES
    for s in SEEDS:
        vals = []
        for be in benches:
            for c in cls_list:
                v = idx[(s, be, c, a)][metric] - idx[(s, be, c, b)][metric]
                ds.append(v)
                vals.append(v)
        per_seed.append(float(np.mean(vals)))
    ds = np.array(ds, dtype=float)
    ps = np.array(per_seed, dtype=float)
    se_row = float(ds.std(ddof=1) / math.sqrt(len(ds)))
    se_seed = float(ps.std(ddof=1) / math.sqrt(len(ps)))
    m = float(ds.mean())
    pm = float(ps.mean())
    t_stat = (pm / se_seed) if se_seed > 0 else (math.inf if pm != 0 else 0.0)
    p_val = t_two_sided_p(t_stat, df=len(SEEDS) - 1)
    return dict(
        mean=m,
        se_seed=se_seed,
        t_stat=t_stat,
        p_two_sided=p_val,
        seed_ci_z=[pm - 1.96 * se_seed, pm + 1.96 * se_seed],
        seed_ci_t39=[pm - T_CRIT_39 * se_seed, pm + T_CRIT_39 * se_seed],
        row_ci=[m - 1.96 * se_row, m + 1.96 * se_row],
        wins=int((ds > 0).sum()),
        n=int(len(ds)),
        seed_wins=int((ps > 0).sum()),
        n_seeds=int(len(ps)),
    )


def paired_above_chord(idx, arm, benches, cls=None, metric="r2"):
    """Paired delta of arm above 50/50 time-sharing chord: 0.5*harmonic_pure + 0.5*broadband_ortho."""
    ds = []
    per_seed = []
    cls_list = [cls] if cls else CLASSES
    for s in SEEDS:
        vals = []
        for be in benches:
            for c in cls_list:
                chord = 0.5 * idx[(s, be, c, "harmonic_pure")][metric] + 0.5 * idx[(s, be, c, "broadband_ortho")][metric]
                v = idx[(s, be, c, arm)][metric] - chord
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
        t_stat=t_stat,
        p_two_sided=t_two_sided_p(t_stat, df=len(SEEDS) - 1),
        seed_ci_t39=[pm - T_CRIT_39 * se_seed, pm + T_CRIT_39 * se_seed],
        wins=int((ds > 0).sum()),
        n=int(len(ds)),
        seed_wins=int((ps > 0).sum()),
        n_seeds=int(len(ps)),
    )


def paired_rel_mse_red(idx, a, b, benches, cls=None):
    cls_list = [cls] if cls else CLASSES
    per_seed = []
    for s in SEEDS:
        mse_a = float(np.mean([idx[(s, be, c, a)]["mse"] for be in benches for c in cls_list]))
        mse_b = float(np.mean([idx[(s, be, c, b)]["mse"] for be in benches for c in cls_list]))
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


def make_plot(means, h3_blks, g3_means, g4_means):
    fig, axes = plt.subplots(2, 2, figsize=(13.8, 9.5))
    fig.suptitle(
        "PF-J16: Hybrid Narrowband + Broadband Eigen-Spectrum vs 50/50 Specialist Chord\n"
        "Protocol d7efe2e (40 fresh seeds 8201–8240 | symmetric excl=0.080 | locked fixed_kalman | G1–G4 firewalled)",
        fontsize=10.5,
        fontweight="bold",
    )
    colors = {
        "hybrid_50_50": "#1f77b4",
        "hybrid_30_70": "#9467bd",
        "detuned_hybrid_50_50": "#2ca02c",
        "harmonic_pure": "#d62728",
        "broadband_ortho": "#ff7f0e",
        "hybrid_block_diag": "#17becf",
        "tapped_delay_ctrl": "#7f7f7f",
    }
    short = {
        "hybrid_50_50": "hybrid_50_50 (PRI)",
        "hybrid_30_70": "hybrid_30_70",
        "detuned_hybrid_50_50": "detuned_hyb_50",
        "harmonic_pure": "harmonic_pure (100%)",
        "broadband_ortho": "broadband_ortho (0%)",
        "hybrid_block_diag": "hyb_block_diag (1/40)",
        "tapped_delay_ctrl": "tapped_delay (FIR)",
    }

    # Panel A: (H3, H5) Spectral Pareto Frontier & 50/50 Time-Sharing Chord (X5/X6/G2)
    ax = axes[0, 0]
    x0, y0 = means["broadband_ortho/pooled"]["H3_harmonic_noisy_stress"], means["broadband_ortho/pooled"]["H5_broadband_ar_control"]
    x1, y1 = means["harmonic_pure/pooled"]["H3_harmonic_noisy_stress"], means["harmonic_pure/pooled"]["H5_broadband_ar_control"]
    ax.plot([x0, x1], [y0, y1], ls="--", color="#444444", lw=1.4, label="50/50 specialist chord", zorder=2)
    ax.scatter([(x0 + x1) / 2], [(y0 + y1) / 2], marker="x", s=70, color="#444444", zorder=3)
    ax.annotate("50/50 chord\nmidpoint", ((x0 + x1) / 2, (y0 + y1) / 2), textcoords="offset points", xytext=(8, -14), fontsize=7.0, color="#444444")

    p_arms = ["broadband_ortho", "hybrid_30_70", "hybrid_50_50", "harmonic_pure"]
    px = [means[f"{a}/pooled"]["H3_harmonic_noisy_stress"] for a in p_arms]
    py = [means[f"{a}/pooled"]["H5_broadband_ar_control"] for a in p_arms]
    ax.plot(px, py, color="#1f77b4", lw=1.8, alpha=0.65, zorder=2)

    offsets = {
        "broadband_ortho": (-14, 17),
        "detuned_hybrid_50_50": (-14, -26),
        "hybrid_30_70": (14, 17),
        "hybrid_50_50": (-42, -26),
        "hybrid_block_diag": (10, 6),
        "harmonic_pure": (-110, 8),
        "tapped_delay_ctrl": (8, -4),
    }
    for a in ARMS:
        x = means[f"{a}/pooled"]["H3_harmonic_noisy_stress"]
        y = means[f"{a}/pooled"]["H5_broadband_ar_control"]
        mk = "*" if a == "hybrid_50_50" else "o"
        sz = 190 if a == "hybrid_50_50" else 72
        ax.scatter(x, y, c=colors[a], s=sz, marker=mk, zorder=4)
        dx, dy = offsets[a]
        use_arrow = a in ("broadband_ortho", "detuned_hybrid_50_50", "hybrid_30_70", "hybrid_50_50")
        ap = dict(arrowstyle="-", color="#888888", lw=0.7) if use_arrow else None
        ax.annotate(short[a], (x, y), textcoords="offset points", xytext=(dx, dy), fontsize=7.2, arrowprops=ap)
    ax.set_xlabel("H3 Noisy Harmonic R² (Resonant Noise Rejection)")
    ax.set_ylabel("H5 Broadband AR(2) R² (Broadband Recall)")
    ax.set_title("A. (H3, H5) Spectral Pareto Frontier vs 50/50 Chord (X5/X6/G2)")
    ax.set_xlim(min(means[f"{a}/pooled"]["H3_harmonic_noisy_stress"] for a in ARMS) - 0.04,
                max(means[f"{a}/pooled"]["H3_harmonic_noisy_stress"] for a in ARMS) + 0.07)
    ax.set_ylim(min(means[f"{a}/pooled"]["H5_broadband_ar_control"] for a in ARMS) - 0.06, 1.07)
    ax.grid(True, alpha=0.3)

    # Panel B: H3 Per-Block R² (+6, 0, -6, +6 dB SNR)
    ax = axes[0, 1]
    bx = np.arange(4)
    for a in ARMS:
        lw = 2.6 if a == "hybrid_50_50" else 1.6
        ax.plot(bx, h3_blks[a], marker="o", linewidth=lw, color=colors[a], label=short[a])
    ax.set_xticks(bx)
    ax.set_xticklabels(["Blk 1\n(+6 dB)", "Blk 2\n(0 dB)", "Blk 3\n(-6 dB)", "Blk 4\n(+6 dB)"])
    ax.set_ylabel("Mean Scalar R² (Pooled Classes)")
    ax.set_title("B. H3 Harmonic Signal in Broadband Noise (X2/X3/X4)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=6.9, ncol=2, loc="lower left", framealpha=0.92)

    # Panel C: Firewalled G3 H6 Single-Episode Switching (Harmonic <-> Broadband)
    ax = axes[1, 0]
    a_x = np.arange(len(ARMS))
    w = 0.36
    vp = [g3_means[f"{a}/pooled"]["r2"] for a in ARMS]
    ve = [g3_means[f"{a}/pooled"]["eq"] for a in ARMS]
    ax.bar(a_x - w / 2, vp, w, label="Pooled R²", color="#4c78a8", alpha=0.9)
    ax.bar(a_x + w / 2, ve, w, label="Equal-Block R²", color="#f58518", alpha=0.9)
    ax.set_xticks(a_x)
    ax.set_xticklabels([a.replace("detuned_hybrid_50_50", "det_hyb\n50").replace("hybrid_block_diag", "hyb\nbdiag").replace("broadband_ortho", "broad\northo").replace("harmonic_pure", "harm\npure").replace("tapped_delay_ctrl", "tapped\nFIR").replace("hybrid_50_50", "hyb\n50/50").replace("hybrid_30_70", "hyb\n30/70") for a in ARMS], fontsize=7.5)
    ax.set_ylabel("Mean Scalar R² (H6 Alternating Stream)")
    ax.set_title("C. Firewalled G3: Single-Episode H6 Switch (Harmonic ↔ AR(2))")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=8.0, loc="lower right")

    # Panel D: Firewalled G4 cont_nlms O(N) Readout on H1, H3, H5
    ax = axes[1, 1]
    w2 = 0.25
    for j, (bk, lab, col) in enumerate([
        ("H1_harmonic_clean", "H1 Clean", "#4c78a8"),
        ("H3_harmonic_noisy_stress", "H3 Noisy", "#f58518"),
        ("H5_broadband_ar_control", "H5 Broad", "#54a24b"),
    ]):
        vals = [g4_means[f"{a}/pooled"][bk] for a in ARMS]
        ax.bar(a_x + (j - 1) * w2, vals, w2, label=lab, color=col, alpha=0.9)
    ax.set_xticks(a_x)
    ax.set_xticklabels([a.replace("detuned_hybrid_50_50", "det_hyb\n50").replace("hybrid_block_diag", "hyb\nbdiag").replace("broadband_ortho", "broad\northo").replace("harmonic_pure", "harm\npure").replace("tapped_delay_ctrl", "tapped\nFIR").replace("hybrid_50_50", "hyb\n50/50").replace("hybrid_30_70", "hyb\n30/70") for a in ARMS], fontsize=7.5)
    ax.set_ylabel("Mean R² (cont_nlms 240 rdMAC)")
    ax.set_title("D. Firewalled G4: O(N) cont_nlms Readout Generality")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=8.0, loc="lower right")

    plt.tight_layout(rect=[0, 0, 1, 0.93])
    out_path = os.path.join(RES, "pf_j16_plot.png")
    plt.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main():
    rows = load_csv(os.path.join(RES, "trials.csv"))
    g1_rows = load_csv(os.path.join(RES, "g1_matched_g_trials.csv"))
    g3_rows = load_csv(os.path.join(RES, "g3_switch_trials.csv"))
    g4_rows = load_csv(os.path.join(RES, "g4_nlms_trials.csv"))
    cal = json.load(open(os.path.join(RES, "calibration.json")))

    idx = {(r["seed"], r["bench"], r["cls"], r["arm"]): r for r in rows}
    g1_idx = {(r["seed"], r["bench"], r["cls"], r["arm"]): r for r in g1_rows}
    g3_idx = {(r["seed"], r["bench"], r["cls"], r["arm"]): r for r in g3_rows}
    g4_idx = {(r["seed"], r["bench"], r["cls"], r["arm"]): r for r in g4_rows}
    # Combined index for G1 matched-g comparison
    g1_comb = dict(idx)
    g1_comb.update(g1_idx)

    def summarize_means(data, benches=BENCHES_PRIMARY):
        out = {}
        for a in ARMS:
            for cls in ["tanh", "linear_res", "pooled"]:
                sel = [r for r in data if r["arm"] == a and (cls == "pooled" or r["cls"] == cls)]
                d = dict(
                    r2=float(np.mean([r["r2"] for r in sel])),
                    eq=float(np.mean([r["eq"] for r in sel])),
                    mac=float(np.mean([r["mac_step"] for r in sel])),
                    clip=float(np.mean([r["clip_frac"] for r in sel])),
                )
                for bk in benches:
                    sb = [r for r in sel if r["bench"] == bk]
                    if sb:
                        d[bk] = float(np.mean([r["r2"] for r in sb]))
                        d[bk + "_eq"] = float(np.mean([r["eq"] for r in sb]))
                        d[bk + "_lin"] = float(np.mean([r["r2_lin"] for r in sb]))
                        d[bk + "_clip"] = float(np.mean([r["clip_frac"] for r in sb]))
                sb4 = [r for r in sel if r["bench"] == "H4_freq_shift_fragility"]
                if sb4:
                    d["H4_shift"] = float(np.mean([r["h4_shift"] for r in sb4]))
                    d["H4_recov"] = float(np.mean([r["h4_recov"] for r in sb4]))
                out[f"{a}/{cls}"] = d
        return out

    means = summarize_means(rows, BENCHES_PRIMARY)
    g3_means = summarize_means(g3_rows, ["H6_switch_harm_broad"])
    g4_means = summarize_means(g4_rows, BENCHES_PRIMARY)

    # Linearity violation flags in linear_res (clip_frac >= 0.05)
    lin_violations = {}
    for a in ARMS:
        for bk in BENCHES_PRIMARY:
            cf = means[f"{a}/linear_res"][bk + "_clip"]
            if cf >= CLIP_VIOL_LIMIT:
                lin_violations[f"{a}/{bk}"] = round(cf, 5)
    hyb_lin_viol_h1 = means["hybrid_50_50/linear_res"]["H1_harmonic_clean_clip"] >= CLIP_VIOL_LIMIT
    hyb_lin_viol_h3 = means["hybrid_50_50/linear_res"]["H3_harmonic_noisy_stress_clip"] >= CLIP_VIOL_LIMIT

    # X1: H1 clean harmonic gain (ceiling-safe) + mandatory H1 vs FIR reporting
    x1_r2 = paired_delta(idx, "hybrid_50_50", "broadband_ortho", ["H1_harmonic_clean"])
    x1_t = paired_delta(idx, "hybrid_50_50", "broadband_ortho", ["H1_harmonic_clean"], cls="tanh")
    x1_l = paired_delta(idx, "hybrid_50_50", "broadband_ortho", ["H1_harmonic_clean"], cls="linear_res")
    x1_mse = paired_rel_mse_red(idx, "hybrid_50_50", "broadband_ortho", ["H1_harmonic_clean"])
    h1_vs_fir_t = paired_delta(idx, "hybrid_50_50", "tapped_delay_ctrl", ["H1_harmonic_clean"], cls="tanh")
    h1_vs_fir_l = paired_delta(idx, "hybrid_50_50", "tapped_delay_ctrl", ["H1_harmonic_clean"], cls="linear_res")
    x1_bar = (
        ((x1_r2["mean"] >= 0.005) and (x1_r2["seed_ci_t39"][0] > 0.0))
        or ((x1_mse["mean"] >= 0.10) and (x1_mse["seed_ci_t39"][0] > 0.0))
    )
    x1_trig = bool((not x1_bar) or (x1_t["mean"] <= 0.0) or (x1_l["mean"] <= 0.0) or hyb_lin_viol_h1)

    # X2: H3 noisy harmonic stress (>= +0.10 vs broadband_ortho, > 0 both classes pool & eq)
    x2_p = paired_delta(idx, "hybrid_50_50", "broadband_ortho", ["H3_harmonic_noisy_stress"])
    x2_t = paired_delta(idx, "hybrid_50_50", "broadband_ortho", ["H3_harmonic_noisy_stress"], cls="tanh")
    x2_l = paired_delta(idx, "hybrid_50_50", "broadband_ortho", ["H3_harmonic_noisy_stress"], cls="linear_res")
    x2_eq_t = paired_delta(idx, "hybrid_50_50", "broadband_ortho", ["H3_harmonic_noisy_stress"], cls="tanh", metric="eq")
    x2_eq_l = paired_delta(idx, "hybrid_50_50", "broadband_ortho", ["H3_harmonic_noisy_stress"], cls="linear_res", metric="eq")
    x2_trig = bool(
        (x2_p["mean"] < 0.10)
        or (x2_p["seed_ci_t39"][0] <= 0.0)
        or (x2_t["mean"] <= 0.0)
        or (x2_l["mean"] <= 0.0)
        or (x2_eq_t["mean"] <= 0.0)
        or (x2_eq_l["mean"] <= 0.0)
        or hyb_lin_viol_h3
    )

    # X3: Specificity vs detuned_hybrid_50_50 (>= +0.03 on H1+H3, > 0 both classes H3)
    x3_p = paired_delta(idx, "hybrid_50_50", "detuned_hybrid_50_50", ["H1_harmonic_clean", "H3_harmonic_noisy_stress"])
    x3_t = paired_delta(idx, "hybrid_50_50", "detuned_hybrid_50_50", ["H3_harmonic_noisy_stress"], cls="tanh")
    x3_l = paired_delta(idx, "hybrid_50_50", "detuned_hybrid_50_50", ["H3_harmonic_noisy_stress"], cls="linear_res")
    x3_trig = bool((x3_p["mean"] < 0.03) or (x3_p["seed_ci_t39"][0] <= 0.0) or (x3_t["mean"] <= 0.0) or (x3_l["mean"] <= 0.0))

    # X4: Non-triviality vs class-matched 80-tap FIR (>= +0.05 on H3, > 0 both classes)
    x4_p = paired_delta(idx, "hybrid_50_50", "tapped_delay_ctrl", ["H3_harmonic_noisy_stress"])
    x4_t = paired_delta(idx, "hybrid_50_50", "tapped_delay_ctrl", ["H3_harmonic_noisy_stress"], cls="tanh")
    x4_l = paired_delta(idx, "hybrid_50_50", "tapped_delay_ctrl", ["H3_harmonic_noisy_stress"], cls="linear_res")
    x4_trig = bool((x4_p["mean"] < 0.05) or (x4_p["seed_ci_t39"][0] <= 0.0) or (x4_t["mean"] <= 0.0) or (x4_l["mean"] <= 0.0))

    # X5: Broadband H5 rescue (>= -0.15 vs broadband_ortho BOTH classes AND >= +0.25 vs harmonic_pure)
    x5_bo_t = paired_delta(idx, "hybrid_50_50", "broadband_ortho", ["H5_broadband_ar_control"], cls="tanh")
    x5_bo_l = paired_delta(idx, "hybrid_50_50", "broadband_ortho", ["H5_broadband_ar_control"], cls="linear_res")
    x5_hp_p = paired_delta(idx, "hybrid_50_50", "harmonic_pure", ["H5_broadband_ar_control"])
    x5_hp_t = paired_delta(idx, "hybrid_50_50", "harmonic_pure", ["H5_broadband_ar_control"], cls="tanh")
    x5_hp_l = paired_delta(idx, "hybrid_50_50", "harmonic_pure", ["H5_broadband_ar_control"], cls="linear_res")
    x5_trig = bool(
        (x5_bo_t["mean"] < -0.15)
        or (x5_bo_l["mean"] < -0.15)
        or (x5_hp_p["mean"] < 0.25)
        or (x5_hp_p["seed_ci_t39"][0] <= 0.0)
        or (x5_hp_t["mean"] <= 0.0)
        or (x5_hp_l["mean"] <= 0.0)
    )

    # X6: Above 50/50 time-sharing chord (> +0.02 on BOTH H3 and H5 pooled, CIs > 0, > 0 both classes)
    x6_h3_p = paired_above_chord(idx, "hybrid_50_50", ["H3_harmonic_noisy_stress"])
    x6_h3_t = paired_above_chord(idx, "hybrid_50_50", ["H3_harmonic_noisy_stress"], cls="tanh")
    x6_h3_l = paired_above_chord(idx, "hybrid_50_50", ["H3_harmonic_noisy_stress"], cls="linear_res")
    x6_h5_p = paired_above_chord(idx, "hybrid_50_50", ["H5_broadband_ar_control"])
    x6_h5_t = paired_above_chord(idx, "hybrid_50_50", ["H5_broadband_ar_control"], cls="tanh")
    x6_h5_l = paired_above_chord(idx, "hybrid_50_50", ["H5_broadband_ar_control"], cls="linear_res")
    x6_trig = bool(
        (x6_h3_p["mean"] <= 0.02)
        or (x6_h5_p["mean"] <= 0.02)
        or (x6_h3_p["seed_ci_t39"][0] <= 0.0)
        or (x6_h5_p["seed_ci_t39"][0] <= 0.0)
        or (x6_h3_t["mean"] <= 0.0)
        or (x6_h3_l["mean"] <= 0.0)
        or (x6_h5_t["mean"] <= 0.0)
        or (x6_h5_l["mean"] <= 0.0)
    )

    # X7: H4 shifted symmetry + blk3 recovery (Holm separated cleanly into top-level HB gate)
    x7_sh_p = paired_delta(idx, "detuned_hybrid_50_50", "hybrid_50_50", ["H4_freq_shift_fragility"], metric="h4_shift")
    x7_sh_t = paired_delta(idx, "detuned_hybrid_50_50", "hybrid_50_50", ["H4_freq_shift_fragility"], cls="tanh", metric="h4_shift")
    x7_sh_l = paired_delta(idx, "detuned_hybrid_50_50", "hybrid_50_50", ["H4_freq_shift_fragility"], cls="linear_res", metric="h4_shift")
    x7_rc_p = paired_delta(idx, "hybrid_50_50", "detuned_hybrid_50_50", ["H4_freq_shift_fragility"], metric="h4_recov")
    x7_trig = bool(
        (x7_sh_p["mean"] < 0.02)
        or (x7_sh_p["seed_ci_t39"][0] <= 0.0)
        or (x7_sh_t["mean"] <= 0.0)
        or (x7_sh_l["mean"] <= 0.0)
        or (x7_rc_p["mean"] <= 0.0)
    )

    # HB: Separate top-level Holm-Bonferroni gate across 7 directional p-values X1..X7
    raw_p = dict(
        X1=x1_r2["p_two_sided"] if x1_r2["mean"] > 0 else 1.0,
        X2=x2_p["p_two_sided"] if x2_p["mean"] > 0 else 1.0,
        X3=x3_p["p_two_sided"] if x3_p["mean"] > 0 else 1.0,
        X4=x4_p["p_two_sided"] if x4_p["mean"] > 0 else 1.0,
        X5=x5_hp_p["p_two_sided"] if x5_hp_p["mean"] > 0 else 1.0,
        X6=max(
            x6_h3_p["p_two_sided"] if x6_h3_p["mean"] > 0 else 1.0,
            x6_h5_p["p_two_sided"] if x6_h5_p["mean"] > 0 else 1.0,
        ),
        X7=x7_sh_p["p_two_sided"] if x7_sh_p["mean"] > 0 else 1.0,
    )
    holm_p = holm_bonferroni(raw_p)
    hb_trig = not all(p < 0.05 for p in holm_p.values())

    falsifiers = {
        "X1_H1_clean_harmonic": dict(
            triggered=x1_trig,
            r2_pool=round(x1_r2["mean"], 4),
            t39_ci=[round(x, 4) for x in x1_r2["seed_ci_t39"]],
            tanh=round(x1_t["mean"], 4),
            linear_res=round(x1_l["mean"], 4),
            rel_mse_red=round(x1_mse["mean"], 4),
            h1_vs_fir_tanh=round(h1_vs_fir_t["mean"], 4),
            h1_vs_fir_lin=round(h1_vs_fir_l["mean"], 4),
            lin_viol=hyb_lin_viol_h1,
        ),
        "X2_H3_noisy_rejection": dict(
            triggered=x2_trig,
            vs_bo_pool=round(x2_p["mean"], 4),
            t39_ci=[round(x, 4) for x in x2_p["seed_ci_t39"]],
            tanh=round(x2_t["mean"], 4),
            linear_res=round(x2_l["mean"], 4),
            eq_tanh=round(x2_eq_t["mean"], 4),
            eq_lin=round(x2_eq_l["mean"], 4),
            lin_viol=hyb_lin_viol_h3,
        ),
        "X3_H1H3_specificity": dict(
            triggered=x3_trig,
            h1h3_pool=round(x3_p["mean"], 4),
            t39_ci=[round(x, 4) for x in x3_p["seed_ci_t39"]],
            h3_tanh=round(x3_t["mean"], 4),
            h3_lin=round(x3_l["mean"], 4),
        ),
        "X4_H3_vs_class_matched_FIR": dict(
            triggered=x4_trig,
            h3_pool=round(x4_p["mean"], 4),
            t39_ci=[round(x, 4) for x in x4_p["seed_ci_t39"]],
            h3_tanh=round(x4_t["mean"], 4),
            h3_lin=round(x4_l["mean"], 4),
        ),
        "X5_H5_broadband_rescue": dict(
            triggered=x5_trig,
            vs_bo_tanh=round(x5_bo_t["mean"], 4),
            vs_bo_lin=round(x5_bo_l["mean"], 4),
            vs_hp_pool=round(x5_hp_p["mean"], 4),
            vs_hp_ci=[round(x, 4) for x in x5_hp_p["seed_ci_t39"]],
            vs_hp_tanh=round(x5_hp_t["mean"], 4),
            vs_hp_lin=round(x5_hp_l["mean"], 4),
        ),
        "X6_above_50_50_chord": dict(
            triggered=x6_trig,
            h3_above_chord=round(x6_h3_p["mean"], 4),
            h3_ci=[round(x, 4) for x in x6_h3_p["seed_ci_t39"]],
            h3_tanh=round(x6_h3_t["mean"], 4),
            h3_lin=round(x6_h3_l["mean"], 4),
            h5_above_chord=round(x6_h5_p["mean"], 4),
            h5_ci=[round(x, 4) for x in x6_h5_p["seed_ci_t39"]],
            h5_tanh=round(x6_h5_t["mean"], 4),
            h5_lin=round(x6_h5_l["mean"], 4),
        ),
        "X7_H4_symmetry_and_recovery": dict(
            triggered=x7_trig,
            det_minus_hyb_shift=round(x7_sh_p["mean"], 4),
            shift_ci=[round(x, 4) for x in x7_sh_p["seed_ci_t39"]],
            shift_tanh=round(x7_sh_t["mean"], 4),
            shift_lin=round(x7_sh_l["mean"], 4),
            recov_blk3=round(x7_rc_p["mean"], 4),
            recov_ci=[round(x, 4) for x in x7_rc_p["seed_ci_t39"]],
        ),
        "HB_holm_bonferroni": dict(
            triggered=hb_trig,
            raw_p=raw_p,
            adj_p=holm_p,
        ),
    }
    trig = [k for k, v in falsifiers.items() if v["triggered"]]

    # Firewalled diagnostics G1-G4
    g1_matched_g = {
        bk: {c: paired_delta(g1_comb, "hybrid_block_diag_matched_g", "hybrid_50_50", [bk], cls=c) for c in CLASSES}
        for bk in ("H1_harmonic_clean", "H3_harmonic_noisy_stress", "H5_broadband_ar_control")
    }
    g1_indep = {
        bk: {c: paired_delta(idx, "hybrid_block_diag", "hybrid_50_50", [bk], cls=c) for c in CLASSES}
        for bk in ("H1_harmonic_clean", "H3_harmonic_noisy_stress", "H5_broadband_ar_control")
    }
    g3_deltas = dict(
        hyb50_vs_harm_eq=paired_delta(g3_idx, "hybrid_50_50", "harmonic_pure", ["H6_switch_harm_broad"], metric="eq"),
        hyb50_vs_broad_eq=paired_delta(g3_idx, "hybrid_50_50", "broadband_ortho", ["H6_switch_harm_broad"], metric="eq"),
        hyb50_vs_det_eq=paired_delta(g3_idx, "hybrid_50_50", "detuned_hybrid_50_50", ["H6_switch_harm_broad"], metric="eq"),
        hyb50_vs_fir_eq=paired_delta(g3_idx, "hybrid_50_50", "tapped_delay_ctrl", ["H6_switch_harm_broad"], metric="eq"),
    )
    g4_deltas = dict(
        H1_hyb_vs_bo=paired_delta(g4_idx, "hybrid_50_50", "broadband_ortho", ["H1_harmonic_clean"]),
        H1_hyb_vs_fir=paired_delta(g4_idx, "hybrid_50_50", "tapped_delay_ctrl", ["H1_harmonic_clean"]),
        H3_hyb_vs_bo=paired_delta(g4_idx, "hybrid_50_50", "broadband_ortho", ["H3_harmonic_noisy_stress"]),
        H3_hyb_vs_det=paired_delta(g4_idx, "hybrid_50_50", "detuned_hybrid_50_50", ["H3_harmonic_noisy_stress"]),
        H3_hyb_vs_fir=paired_delta(g4_idx, "hybrid_50_50", "tapped_delay_ctrl", ["H3_harmonic_noisy_stress"]),
        H3_hyb_vs_fir_tanh=paired_delta(g4_idx, "hybrid_50_50", "tapped_delay_ctrl", ["H3_harmonic_noisy_stress"], cls="tanh"),
        H5_hyb_vs_bo=paired_delta(g4_idx, "hybrid_50_50", "broadband_ortho", ["H5_broadband_ar_control"]),
        H5_hyb_vs_hp=paired_delta(g4_idx, "hybrid_50_50", "harmonic_pure", ["H5_broadband_ar_control"]),
    )

    h3_blks = {a: [float(np.mean([r["block_r2"][i] for r in rows if r["arm"] == a and r["bench"] == "H3_harmonic_noisy_stress"])) for i in range(4)] for a in ARMS}

    summary = dict(
        protocol_commit=PROTOCOL_COMMIT,
        primary_rows=len(rows),
        g1_rows=len(g1_rows),
        g3_rows=len(g3_rows),
        g4_rows=len(g4_rows),
        passed_all=(len(trig) == 0),
        triggered=trig,
        falsifiers=falsifiers,
        linear_res_violations=lin_violations,
        means=means,
        g3_switch_means=g3_means,
        g4_nlms_means=g4_means,
        diagnostics_firewalled=dict(
            G1_matched_g=g1_matched_g,
            G1_independent=g1_indep,
            G3_switch_deltas=g3_deltas,
            G4_nlms_deltas=g4_deltas,
        ),
        h3_blks=h3_blks,
    )
    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    plot_path = make_plot(means, h3_blks, g3_means, g4_means)

    print("=== PF-J16 HYBRID SPECTRUM PRIMARY VERDICT (X1-X7 + HB) ===")
    print("PASSED ALL:", (len(trig) == 0), "| TRIGGERED:", trig)
    for k, v in falsifiers.items():
        print(f"  {k}: {'FAIL' if v['triggered'] else 'pass'} -> {v}")
    print("  linear_res clip >= 5% violations:", lin_violations)

    print("\n=== ARM MEANS (POOLED ACROSS CLASSES, locked fixed_kalman) ===")
    print(f"{'arm':22s} {'H1':>7s} {'H2':>7s} {'H3':>7s} {'H4_sh':>7s} {'H4_rc':>7s} {'H5':>7s} {'H6_eq':>7s} {'MAC':>7s}")
    for a in ARMS:
        v = means[f"{a}/pooled"]
        g3v = g3_means[f"{a}/pooled"]["eq"]
        print(f"{a:22s} {v['H1_harmonic_clean']:7.4f} {v['H2_inharmonic_clean']:7.4f} {v['H3_harmonic_noisy_stress']:7.4f} {v['H4_shift']:7.4f} {v['H4_recov']:7.4f} {v['H5_broadband_ar_control']:7.4f} {g3v:7.4f} {v['mac']:7.0f}")

    print("\n=== G1 FIREWALLED (tanh-only question): hybrid_block_diag_matched_g - hybrid_50_50 ===")
    for bk in ("H1_harmonic_clean", "H3_harmonic_noisy_stress", "H5_broadband_ar_control"):
        for c in CLASSES:
            d = g1_matched_g[bk][c]
            ci = d["seed_ci_t39"]
            print(f"  {bk:26s} {c:10s}: {d['mean']:+.4f}  t39_CI=[{ci[0]:+.4f}, {ci[1]:+.4f}]  seeds={d['seed_wins']}/40")

    print("\n=== G3 FIREWALLED: H6 Single-Episode Switching (eq-block R²) ===")
    for k, d in g3_deltas.items():
        ci = d["seed_ci_t39"]
        print(f"  {k:22s}: {d['mean']:+.4f}  t39_CI=[{ci[0]:+.4f}, {ci[1]:+.4f}]  seeds={d['seed_wins']}/40")

    print("\n=== G4 FIREWALLED: cont_nlms O(N) Readout ===")
    for k, d in g4_deltas.items():
        ci = d["seed_ci_t39"]
        print(f"  {k:22s}: {d['mean']:+.4f}  t39_CI=[{ci[0]:+.4f}, {ci[1]:+.4f}]  seeds={d['seed_wins']}/40")
    print("\nPlot saved:", plot_path)


if __name__ == "__main__":
    main()
