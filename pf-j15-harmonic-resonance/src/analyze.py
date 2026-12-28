"""PF-J15 analysis, statistically hardened W1-W6 falsifiers (seed-clustered t_39 95% CIs,
exact df=39 two-sided p-values, Holm-Bonferroni step-down across W1-W5, linear_res 5% clip guard),
firewalled F1-F3 diagnostics, and 4-panel plot.
Protocol commit: 458b38551bb0b83fc157923553301e6caa7bb0a6.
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

PROTOCOL_COMMIT = "458b38551bb0b83fc157923553301e6caa7bb0a6"
T_CRIT_39 = 2.0226909200367604
SEEDS = list(range(7201, 7241))
CLASSES = ["tanh", "linear_res"]
ARMS = [
    "harmonic_bank",
    "broadband_ortho",
    "detuned_narrowband",
    "harmonic_block_diag",
    "sparse_broadband_std",
    "tapped_delay_ctrl",
]
BENCHES = [
    "H1_harmonic_clean",
    "H2_inharmonic_clean",
    "H3_harmonic_noisy_stress",
    "H4_freq_shift_fragility",
    "H5_broadband_ar_control",
]
CLIP_VIOL_LIMIT = 0.05


def t_two_sided_p(t_stat, df=39):
    """Exact two-sided Student-t p-value for odd integer df (df=39 -> exact finite trig sum)."""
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
    p = max(0.0, min(1.0, 1.0 - cdf_abs))
    return p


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


def paired_rel_mse_red(idx, a, b, benches, cls=None):
    """Per-seed relative MSE reduction: (MSE_b - MSE_a) / MSE_b."""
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


def make_plot(means, h3_blks, h4_blks, f3_means):
    fig, axes = plt.subplots(2, 2, figsize=(13.6, 9.4))
    fig.suptitle(
        "PF-J15: Harmonic Resonance — Frequency-Specific Recurrent Gain vs Iso-Norm/Iso-MAC Broadband\n"
        "Protocol 458b385 (40 fresh seeds 7201–7240 | locked fixed_kalman | tanh + linear_res | F1–F3 firewalled)",
        fontsize=10.5,
        fontweight="bold",
    )
    colors = {
        "harmonic_bank": "#1f77b4",
        "broadband_ortho": "#ff7f0e",
        "detuned_narrowband": "#2ca02c",
        "harmonic_block_diag": "#17becf",
        "sparse_broadband_std": "#7f7f7f",
        "tapped_delay_ctrl": "#d62728",
    }
    short = {
        "harmonic_bank": "harmonic_bank (PRI)",
        "broadband_ortho": "broadband_ortho (1×)",
        "detuned_narrowband": "detuned_narrow (φ)",
        "harmonic_block_diag": "harm_block_diag (1/40)",
        "sparse_broadband_std": "sparse_broadband",
        "tapped_delay_ctrl": "tapped_delay (FIR)",
    }

    # Panel A: H3 Noisy Harmonic Stress Per-Block R² (+6, 0, -6, +6 dB SNR)
    ax = axes[0, 0]
    bx = np.arange(4)
    for a in ARMS:
        lw = 2.6 if a == "harmonic_bank" else 1.7
        ax.plot(bx, h3_blks[a], marker="o", linewidth=lw, color=colors[a], label=short[a])
    ax.set_xticks(bx)
    ax.set_xticklabels(["Blk 1\n(+6 dB)", "Blk 2\n(0 dB)", "Blk 3\n(-6 dB)", "Blk 4\n(+6 dB)"])
    ax.set_ylabel("Mean Scalar R² (Pooled Classes)")
    ax.set_title("A. H3 Harmonic Signal in Broadband Noise (W2/W3/W4)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7.2, ncol=2, loc="lower left", framealpha=0.92)

    # Panel B: H4 Frequency-Shift Fragility & Symmetry (omega_0 -> phi*omega_0 -> omega_0)
    ax = axes[0, 1]
    for a in ARMS:
        lw = 2.6 if a in ("harmonic_bank", "detuned_narrowband") else 1.6
        ax.plot(bx, h4_blks[a], marker="s", linewidth=lw, color=colors[a], label=short[a])
    ax.set_xticks(bx)
    ax.set_xticklabels(["Blk 1\n(ω₀, σ=0.5)", "Blk 2\n(φ·ω₀, σ=0.5)", "Blk 3\n(φ·ω₀, σ=1.5)", "Blk 4\n(ω₀ recov.)"])
    ax.set_ylabel("Mean Scalar R² (Pooled Classes)")
    ax.set_title("B. H4 Frequency Shift: Selectivity vs Brittleness Symmetry (W5/W6)")
    ax.grid(True, alpha=0.3)

    # Panel C: All 5 Benchmarks Grouped Bar (H1..H5 Pooled)
    ax = axes[1, 0]
    b_x = np.arange(len(BENCHES))
    w = 0.13
    for i, a in enumerate(ARMS):
        vals = [means[f"{a}/pooled"][bk] for bk in BENCHES]
        ax.bar(b_x + (i - 2.5) * w, vals, w, color=colors[a], alpha=0.92, label=short[a])
    ax.set_xticks(b_x)
    ax.set_xticklabels(["H1\nHarm Clean", "H2\nInharm Gap", "H3\nHarm Noise", "H4\nFreq Shift", "H5\nBroad AR(2)"], fontsize=8.0)
    ax.set_ylabel("Mean Pooled R²")
    ax.set_title("C. Full 5-Benchmark Profile: Gain vs Generalization Tax (W1/W6/F2)")
    ax.grid(True, axis="y", alpha=0.3)

    # Panel D: F3 Firewalled cont_nlms O(N) Readout on H1, H3, H5
    ax = axes[1, 1]
    a_x = np.arange(len(ARMS))
    w2 = 0.26
    for j, (bk, lab, col) in enumerate([
        ("H1_harmonic_clean", "H1 Clean", "#4c78a8"),
        ("H3_harmonic_noisy_stress", "H3 Noisy", "#f58518"),
        ("H5_broadband_ar_control", "H5 Broad", "#54a24b"),
    ]):
        vals = [f3_means[f"{a}/pooled"][bk] for a in ARMS]
        ax.bar(a_x + (j - 1) * w2, vals, w2, label=lab, color=col, alpha=0.9)
    ax.set_xticks(a_x)
    ax.set_xticklabels([a.replace("harmonic_bank", "harm\nbank").replace("broadband_ortho", "broad\northo").replace("detuned_narrowband", "detuned\n(φ)").replace("harmonic_block_diag", "block\ndiag").replace("sparse_broadband_std", "sparse\nbroad").replace("tapped_delay_ctrl", "tapped\nFIR") for a in ARMS], fontsize=7.5)
    ax.set_ylabel("Mean R² (cont_nlms 240 rdMAC)")
    ax.set_title("D. Firewalled F3: O(N) cont_nlms Readout Check")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=8.0, loc="lower right")

    plt.tight_layout(rect=[0, 0, 1, 0.93])
    out_path = os.path.join(RES, "pf_j15_plot.png")
    plt.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main():
    rows = load_csv(os.path.join(RES, "trials.csv"))
    f3_rows = load_csv(os.path.join(RES, "f3_nlms_trials.csv"))
    cal = json.load(open(os.path.join(RES, "calibration.json")))
    idx = {(r["seed"], r["bench"], r["cls"], r["arm"]): r for r in rows}
    f3_idx = {(r["seed"], r["bench"], r["cls"], r["arm"]): r for r in f3_rows}

    def summarize_means(data):
        out = {}
        for a in ARMS:
            for cls in ["tanh", "linear_res", "pooled"]:
                sel = [r for r in data if r["arm"] == a and (cls == "pooled" or r["cls"] == cls)]
                d = dict(
                    all=float(np.mean([r["r2"] for r in sel])),
                    all_eq=float(np.mean([r["eq"] for r in sel])),
                    mac=float(np.mean([r["mac_step"] for r in sel])),
                    feat_mac=float(np.mean([r["feature_mac"] for r in sel])),
                    rd_mac=float(np.mean([r["readout_mac"] for r in sel])),
                    clip=float(np.mean([r["clip_frac"] for r in sel])),
                )
                for bk in BENCHES:
                    sb = [r for r in sel if r["bench"] == bk]
                    d[bk] = float(np.mean([r["r2"] for r in sb]))
                    d[bk + "_eq"] = float(np.mean([r["eq"] for r in sb]))
                    d[bk + "_lin"] = float(np.mean([r["r2_lin"] for r in sb]))
                    d[bk + "_clip"] = float(np.mean([r["clip_frac"] for r in sb]))
                sb4 = [r for r in sel if r["bench"] == "H4_freq_shift_fragility"]
                d["H4_shift"] = float(np.mean([r["h4_shift"] for r in sb4]))
                d["H4_recov"] = float(np.mean([r["h4_recov"] for r in sb4]))
                out[f"{a}/{cls}"] = d
        return out

    means = summarize_means(rows)
    f3_means = summarize_means(f3_rows)

    # Linearity violation flags in linear_res (clip_frac >= 0.05)
    lin_violations = {}
    for a in ARMS:
        for bk in BENCHES:
            cf = means[f"{a}/linear_res"][bk + "_clip"]
            if cf >= CLIP_VIOL_LIMIT:
                lin_violations[f"{a}/{bk}"] = round(cf, 5)
    harm_lin_viol_h1 = means["harmonic_bank/linear_res"]["H1_harmonic_clean_clip"] >= CLIP_VIOL_LIMIT
    harm_lin_viol_h3 = means["harmonic_bank/linear_res"]["H3_harmonic_noisy_stress_clip"] >= CLIP_VIOL_LIMIT

    # W1: H1 clean harmonic gain (ceiling-safe: >= +0.005 R2 OR >= 10% rel MSE red, CI > 0, > 0 both classes, no clip viol)
    w1_r2 = paired_delta(idx, "harmonic_bank", "broadband_ortho", ["H1_harmonic_clean"])
    w1_r2_t = paired_delta(idx, "harmonic_bank", "broadband_ortho", ["H1_harmonic_clean"], cls="tanh")
    w1_r2_l = paired_delta(idx, "harmonic_bank", "broadband_ortho", ["H1_harmonic_clean"], cls="linear_res")
    w1_mse = paired_rel_mse_red(idx, "harmonic_bank", "broadband_ortho", ["H1_harmonic_clean"])
    w1_bar_ok = (
        ((w1_r2["mean"] >= 0.005) and (w1_r2["seed_ci_t39"][0] > 0.0))
        or ((w1_mse["mean"] >= 0.10) and (w1_mse["seed_ci_t39"][0] > 0.0))
    )
    w1_trig = bool((not w1_bar_ok) or (w1_r2_t["mean"] <= 0.0) or (w1_r2_l["mean"] <= 0.0) or harm_lin_viol_h1)

    # W2: H3 noisy stress vs broadband_ortho & sparse_broadband_std
    w2_bo_p = paired_delta(idx, "harmonic_bank", "broadband_ortho", ["H3_harmonic_noisy_stress"])
    w2_bo_t = paired_delta(idx, "harmonic_bank", "broadband_ortho", ["H3_harmonic_noisy_stress"], cls="tanh")
    w2_bo_l = paired_delta(idx, "harmonic_bank", "broadband_ortho", ["H3_harmonic_noisy_stress"], cls="linear_res")
    w2_bo_eq_t = paired_delta(idx, "harmonic_bank", "broadband_ortho", ["H3_harmonic_noisy_stress"], cls="tanh", metric="eq")
    w2_bo_eq_l = paired_delta(idx, "harmonic_bank", "broadband_ortho", ["H3_harmonic_noisy_stress"], cls="linear_res", metric="eq")
    w2_sp_p = paired_delta(idx, "harmonic_bank", "sparse_broadband_std", ["H3_harmonic_noisy_stress"])
    w2_trig = bool(
        (w2_bo_p["mean"] < 0.03)
        or (w2_bo_p["seed_ci_t39"][0] <= 0.0)
        or (w2_bo_t["mean"] <= 0.0)
        or (w2_bo_l["mean"] <= 0.0)
        or (w2_bo_eq_t["mean"] <= 0.0)
        or (w2_bo_eq_l["mean"] <= 0.0)
        or (w2_sp_p["mean"] <= 0.02)
        or (w2_sp_p["seed_ci_t39"][0] <= 0.0)
        or harm_lin_viol_h3
    )

    # W3: Frequency-matching specificity vs detuned_narrowband on H1+H3
    w3_p = paired_delta(idx, "harmonic_bank", "detuned_narrowband", ["H1_harmonic_clean", "H3_harmonic_noisy_stress"])
    w3_h3_t = paired_delta(idx, "harmonic_bank", "detuned_narrowband", ["H3_harmonic_noisy_stress"], cls="tanh")
    w3_h3_l = paired_delta(idx, "harmonic_bank", "detuned_narrowband", ["H3_harmonic_noisy_stress"], cls="linear_res")
    w3_trig = bool((w3_p["mean"] < 0.03) or (w3_p["seed_ci_t39"][0] <= 0.0) or (w3_h3_t["mean"] <= 0.0) or (w3_h3_l["mean"] <= 0.0))

    # W4: Non-triviality vs class-matched non-recurrent tapped_delay_ctrl on H3
    w4_p = paired_delta(idx, "harmonic_bank", "tapped_delay_ctrl", ["H3_harmonic_noisy_stress"])
    w4_t = paired_delta(idx, "harmonic_bank", "tapped_delay_ctrl", ["H3_harmonic_noisy_stress"], cls="tanh")
    w4_l = paired_delta(idx, "harmonic_bank", "tapped_delay_ctrl", ["H3_harmonic_noisy_stress"], cls="linear_res")
    w4_trig = bool((w4_p["mean"] <= 0.02) or (w4_p["seed_ci_t39"][0] <= 0.0) or (w4_t["mean"] <= 0.0) or (w4_l["mean"] <= 0.0))

    # W5: Symmetric selectivity-vs-brittleness on H4 shifted blocks (blk1 + blk2)
    w5_p = paired_delta(idx, "detuned_narrowband", "harmonic_bank", ["H4_freq_shift_fragility"], metric="h4_shift")
    w5_t = paired_delta(idx, "detuned_narrowband", "harmonic_bank", ["H4_freq_shift_fragility"], cls="tanh", metric="h4_shift")
    w5_l = paired_delta(idx, "detuned_narrowband", "harmonic_bank", ["H4_freq_shift_fragility"], cls="linear_res", metric="h4_shift")
    w5_trig = bool((w5_p["mean"] < 0.02) or (w5_p["seed_ci_t39"][0] <= 0.0) or (w5_t["mean"] <= 0.0) or (w5_l["mean"] <= 0.0))

    # Holm-Bonferroni across W1-W5 per Dove's hygiene note #1
    raw_p = dict(
        W1=w1_r2["p_two_sided"] if w1_r2["mean"] > 0 else 1.0,
        W2=max(
            w2_bo_p["p_two_sided"] if w2_bo_p["mean"] > 0 else 1.0,
            w2_sp_p["p_two_sided"] if w2_sp_p["mean"] > 0 else 1.0,
        ),
        W3=w3_p["p_two_sided"] if w3_p["mean"] > 0 else 1.0,
        W4=w4_p["p_two_sided"] if w4_p["mean"] > 0 else 1.0,
        W5=w5_p["p_two_sided"] if w5_p["mean"] > 0 else 1.0,
    )
    holm_p = holm_bonferroni(raw_p)
    holm_ok = all(p < 0.05 for p in holm_p.values())

    # W6: Broadband H5 non-collapse in BOTH classes + H4 blk3 recovery + Holm-Bonferroni
    w6_h5_t = paired_delta(idx, "harmonic_bank", "broadband_ortho", ["H5_broadband_ar_control"], cls="tanh")
    w6_h5_l = paired_delta(idx, "harmonic_bank", "broadband_ortho", ["H5_broadband_ar_control"], cls="linear_res")
    w6_h4_rec = paired_delta(idx, "harmonic_bank", "detuned_narrowband", ["H4_freq_shift_fragility"], metric="h4_recov")
    w6_trig = bool((w6_h5_t["mean"] < -0.15) or (w6_h5_l["mean"] < -0.15) or (w6_h4_rec["mean"] <= 0.0) or (not holm_ok))

    falsifiers = {
        "W1_H1_clean_harmonic": dict(
            triggered=w1_trig,
            r2_pool=round(w1_r2["mean"], 4),
            t39_ci=[round(x, 4) for x in w1_r2["seed_ci_t39"]],
            tanh=round(w1_r2_t["mean"], 4),
            linear_res=round(w1_r2_l["mean"], 4),
            rel_mse_red=round(w1_mse["mean"], 4),
            rel_mse_ci=[round(x, 4) for x in w1_mse["seed_ci_t39"]],
            p_raw=raw_p["W1"],
            p_holm=holm_p["W1"],
            lin_viol=harm_lin_viol_h1,
        ),
        "W2_H3_noisy_rejection": dict(
            triggered=w2_trig,
            vs_bo_pool=round(w2_bo_p["mean"], 4),
            vs_bo_ci=[round(x, 4) for x in w2_bo_p["seed_ci_t39"]],
            vs_bo_tanh=round(w2_bo_t["mean"], 4),
            vs_bo_lin=round(w2_bo_l["mean"], 4),
            vs_bo_eq_t=round(w2_bo_eq_t["mean"], 4),
            vs_bo_eq_l=round(w2_bo_eq_l["mean"], 4),
            vs_sp_pool=round(w2_sp_p["mean"], 4),
            vs_sp_ci=[round(x, 4) for x in w2_sp_p["seed_ci_t39"]],
            p_raw=raw_p["W2"],
            p_holm=holm_p["W2"],
            lin_viol=harm_lin_viol_h3,
        ),
        "W3_H1H3_specificity_vs_detuned": dict(
            triggered=w3_trig,
            h1h3_pool=round(w3_p["mean"], 4),
            t39_ci=[round(x, 4) for x in w3_p["seed_ci_t39"]],
            h3_tanh=round(w3_h3_t["mean"], 4),
            h3_lin=round(w3_h3_l["mean"], 4),
            p_raw=raw_p["W3"],
            p_holm=holm_p["W3"],
        ),
        "W4_H3_vs_class_matched_FIR": dict(
            triggered=w4_trig,
            h3_pool=round(w4_p["mean"], 4),
            t39_ci=[round(x, 4) for x in w4_p["seed_ci_t39"]],
            h3_tanh=round(w4_t["mean"], 4),
            h3_lin=round(w4_l["mean"], 4),
            p_raw=raw_p["W4"],
            p_holm=holm_p["W4"],
        ),
        "W5_H4_symmetry_brittleness": dict(
            triggered=w5_trig,
            det_minus_harm_shift=round(w5_p["mean"], 4),
            t39_ci=[round(x, 4) for x in w5_p["seed_ci_t39"]],
            tanh=round(w5_t["mean"], 4),
            linear_res=round(w5_l["mean"], 4),
            p_raw=raw_p["W5"],
            p_holm=holm_p["W5"],
        ),
        "W6_H5_noncollapse_H4recov_Holm": dict(
            triggered=w6_trig,
            h5_tanh=round(w6_h5_t["mean"], 4),
            h5_lin=round(w6_h5_l["mean"], 4),
            h4_blk3_recov=round(w6_h4_rec["mean"], 4),
            h4_recov_ci=[round(x, 4) for x in w6_h4_rec["seed_ci_t39"]],
            holm_all_lt_005=holm_ok,
        ),
    }
    trig = [k for k, v in falsifiers.items() if v["triggered"]]

    # Firewalled diagnostics F1-F3
    f1_bdiag_vs_harm = {
        bk: {c: paired_delta(idx, "harmonic_block_diag", "harmonic_bank", [bk], cls=c) for c in CLASSES}
        for bk in ("H1_harmonic_clean", "H3_harmonic_noisy_stress", "H5_broadband_ar_control")
    }
    f3_nlms_deltas = dict(
        H1_harm_vs_bo=paired_delta(f3_idx, "harmonic_bank", "broadband_ortho", ["H1_harmonic_clean"]),
        H3_harm_vs_bo=paired_delta(f3_idx, "harmonic_bank", "broadband_ortho", ["H3_harmonic_noisy_stress"]),
        H3_harm_vs_det=paired_delta(f3_idx, "harmonic_bank", "detuned_narrowband", ["H3_harmonic_noisy_stress"]),
        H4_det_vs_harm_shift=paired_delta(f3_idx, "detuned_narrowband", "harmonic_bank", ["H4_freq_shift_fragility"], metric="h4_shift"),
    )

    h3_blks = {a: [float(np.mean([r["block_r2"][i] for r in rows if r["arm"] == a and r["bench"] == "H3_harmonic_noisy_stress"])) for i in range(4)] for a in ARMS}
    h4_blks = {a: [float(np.mean([r["block_r2"][i] for r in rows if r["arm"] == a and r["bench"] == "H4_freq_shift_fragility"])) for i in range(4)] for a in ARMS}

    summary = dict(
        protocol_commit=PROTOCOL_COMMIT,
        primary_rows=len(rows),
        f3_nlms_rows=len(f3_rows),
        passed_all=(len(trig) == 0),
        triggered=trig,
        falsifiers=falsifiers,
        holm_bonferroni=dict(raw_p=raw_p, adj_p=holm_p, all_sig=holm_ok),
        linear_res_violations=lin_violations,
        means=means,
        f3_nlms_means=f3_means,
        diagnostics_firewalled=dict(F1_block_diag_vs_harm=f1_bdiag_vs_harm, F3_nlms_deltas=f3_nlms_deltas),
        h3_blks=h3_blks,
        h4_blks=h4_blks,
    )
    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    plot_path = make_plot(means, h3_blks, h4_blks, f3_means)

    print("=== PF-J15 HARMONIC RESONANCE PRIMARY VERDICT (W1-W6) ===")
    print("PASSED ALL:", (len(trig) == 0), "| TRIGGERED:", trig)
    for k, v in falsifiers.items():
        print(f"  {k}: {'FAIL' if v['triggered'] else 'pass'} -> {v}")
    print("  linear_res clip >= 5% violations:", lin_violations)

    print("\n=== ARM MEANS (POOLED ACROSS CLASSES, locked fixed_kalman) ===")
    print(f"{'arm':22s} {'H1':>7s} {'H2':>7s} {'H3':>7s} {'H4_sh':>7s} {'H4_rc':>7s} {'H5':>7s} {'MAC':>7s}")
    for a in ARMS:
        v = means[f"{a}/pooled"]
        print(f"{a:22s} {v['H1_harmonic_clean']:7.4f} {v['H2_inharmonic_clean']:7.4f} {v['H3_harmonic_noisy_stress']:7.4f} {v['H4_shift']:7.4f} {v['H4_recov']:7.4f} {v['H5_broadband_ar_control']:7.4f} {v['mac']:7.0f}")

    print("\n=== CALIBRATED (g, q) SUMMARY (H4 transparency note #2) ===")
    for c in CLASSES:
        print(f"  {c}: " + ", ".join(f"{a}=(g={cal['knobs'][c][a]['g']}, q={cal['knobs'][c][a]['q']:g})" for a in ARMS))

    print("\n=== F3 FIREWALLED: cont_nlms O(N) Readout ===")
    for k, d in f3_nlms_deltas.items():
        ci = d["seed_ci_t39"]
        print(f"  {k:24s}: {d['mean']:+.4f}  t39_CI=[{ci[0]:+.4f}, {ci[1]:+.4f}]  seeds={d['seed_wins']}/40")
    print("\nPlot saved:", plot_path)


if __name__ == "__main__":
    main()
