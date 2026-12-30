"""PF-J27 Analysis, Assay Validity (AC0), Pre-Registered Gates (AC1-AC6 + HB),
Firewalled Diagnostics (D1-D4), Full 8-Gate Leave-One-Seed-Out Stability, and 4-Panel Plot.

Implements frozen pre-code GO protocol d0bcf880f2913b69ad6f220275a948ef73a457be
verbatim with exact closed-form Student-t p-values (odd df = 39 for n = 40; even df = 38 for LOSO).
"""
import csv
import json
import math
import os

import numpy as np

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    HAS_MPL = True
except ImportError:
    HAS_MPL = False

BASE = os.path.join(os.path.dirname(__file__), "..")
RES = os.path.join(BASE, "results")

PROTOCOL_COMMIT = "d0bcf880f2913b69ad6f220275a948ef73a457be"
PROTOCOL_BLOB = "5560322a2c192bb7e5a805528a5fbd788adf1d93"

SEEDS = list(range(19201, 19241))
N_SEEDS = len(SEEDS)
T_CRIT_39 = 2.0226909200367604
T_CRIT_38 = 2.024394163911969

TANH_ARMS = [
    "arranged_current_n320",
    "shuffled_current_n320",
    "bidirectional_sym_n320",
    "random_global_n320",
    "arranged_current_n80",
    "shuffled_current_n80",
]
POS_ARMS = [
    "linear_shift_pos_ctrl_n320",
    "linear_shift_shuffled_n320",
]
OFFLINE_BENCHES = ["A1_clean_multilag", "A2_noisy_transit", "A3_untuned_mixed_stress"]
ONLINE_BENCHES = ["O1_online_clean", "O2_online_noisy"]


def two_sided_p_t_odd(t_abs, df=39):
    if not math.isfinite(t_abs):
        return 0.0
    if t_abs <= 0.0:
        return 1.0
    theta = math.atan(t_abs / math.sqrt(df))
    c2 = math.cos(theta) ** 2
    s = 1.0
    term = 1.0
    for k in range(1, (df - 1) // 2):
        term *= (2 * k) / (2 * k + 1) * c2
        s += term
    prob_in = (2.0 / math.pi) * (theta + math.sin(theta) * math.cos(theta) * s)
    return max(0.0, min(1.0, 1.0 - prob_in))


def two_sided_p_t_even(t_abs, df=38):
    if not math.isfinite(t_abs):
        return 0.0
    if t_abs <= 0.0:
        return 1.0
    m = df // 2
    x = t_abs / math.sqrt(t_abs * t_abs + df)
    c2 = df / (t_abs * t_abs + df)
    s = 1.0
    term = 1.0
    for k in range(1, m):
        term *= (2 * k - 1) / (2 * k) * c2
        s += term
    prob_in = x * s
    return max(0.0, min(1.0, 1.0 - prob_in))


def seed_stats(vals, df=39):
    arr = np.asarray(vals, dtype=float)
    n = len(arr)
    assert n == df + 1
    mean = float(np.mean(arr))
    se = float(np.std(arr, ddof=1) / math.sqrt(n))
    if se <= 1e-15:
        t_stat = float("inf") if mean > 0 else (float("-inf") if mean < 0 else 0.0)
        p_val = 0.0 if mean != 0.0 else 1.0
    else:
        t_stat = mean / se
        p_val = two_sided_p_t_odd(abs(t_stat), df) if (df % 2 == 1) else two_sided_p_t_even(abs(t_stat), df)
    t_crit = T_CRIT_39 if df == 39 else T_CRIT_38
    return {
        "mean": mean,
        "se_seed": se,
        "t_stat": float(t_stat),
        "p_two_sided": float(p_val),
        "seed_ci_t": [float(mean - t_crit * se), float(mean + t_crit * se)],
        "seed_wins": int(np.sum(arr > 0.0)),
        "n_seeds": n,
    }


def p_dir(st):
    return 1.0 if st["mean"] <= 0.0 else float(st["p_two_sided"])


def holm_bonferroni(p_dict):
    items = sorted(p_dict.items(), key=lambda kv: kv[1])
    m = len(items)
    adj = {}
    running = 0.0
    for idx, (k, p) in enumerate(items):
        val = min(1.0, (m - idx) * p)
        running = max(running, val)
        adj[k] = float(running)
    return adj


def load_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def evaluate_all_gates(off_map, on_map, ac0_map, seed_list):
    df = len(seed_list) - 1
    prim = "arranged_current_n320"

    def off_arr(arm, bench, col="r2_comp"):
        return np.array([off_map[(s, arm, bench)][col] for s in seed_list], dtype=float)

    def off_a12(arm, col="r2_comp"):
        return 0.5 * (off_arr(arm, "A1_clean_multilag", col) + off_arr(arm, "A2_noisy_transit", col))

    def on_o12(arm):
        return 0.5 * (
            np.array([on_map[(s, arm, "O1_online_clean")]["r2_eq"] for s in seed_list], dtype=float)
            + np.array([on_map[(s, arm, "O2_online_noisy")]["r2_eq"] for s in seed_list], dtype=float)
        )

    # AC0: Assay validity positive control (A1 + A2 y_lin_lag)
    pos_r2 = 0.5 * (
        np.array([ac0_map[(s, "linear_shift_pos_ctrl_n320", "A1_clean_multilag")]["r2_lin_lag"] for s in seed_list])
        + np.array([ac0_map[(s, "linear_shift_pos_ctrl_n320", "A2_noisy_transit")]["r2_lin_lag"] for s in seed_list])
    )
    shuf_r2 = 0.5 * (
        np.array([ac0_map[(s, "linear_shift_shuffled_n320", "A1_clean_multilag")]["r2_lin_lag"] for s in seed_list])
        + np.array([ac0_map[(s, "linear_shift_shuffled_n320", "A2_noisy_transit")]["r2_lin_lag"] for s in seed_list])
    )
    pos_clip = 0.5 * (
        np.array([ac0_map[(s, "linear_shift_pos_ctrl_n320", "A1_clean_multilag")]["clip_frac"] for s in seed_list])
        + np.array([ac0_map[(s, "linear_shift_pos_ctrl_n320", "A2_noisy_transit")]["clip_frac"] for s in seed_list])
    )
    ac0_pos_st = seed_stats(pos_r2, df)
    ac0_diff_st = seed_stats(pos_r2 - shuf_r2, df)
    ac0_clip_mean = float(np.mean(pos_clip))
    ac0_pass = (
        ac0_pos_st["mean"] >= 0.70
        and ac0_pos_st["seed_ci_t"][0] > 0.65
        and ac0_clip_mean <= 0.01
        and ac0_diff_st["mean"] >= 0.15
        and ac0_diff_st["seed_ci_t"][0] > 0.10
    )

    # AC1: Composite floor + all 3 component solvability / parity guard
    ac1_comp_st = seed_stats(off_a12(prim, "r2_comp"), df)
    ac1_comps = {}
    ac1_comp_ok = ac1_comp_st["mean"] >= 0.45 and ac1_comp_st["seed_ci_t"][0] > 0.40
    for cname, col in [("y_short", "r2_short"), ("y_mid", "r2_mid"), ("y_long", "r2_long")]:
        st = seed_stats(off_a12(prim, col), df)
        ok = st["mean"] >= 0.20 and st["seed_ci_t"][0] > 0.15
        ac1_comps[cname] = {"passed": ok, "stats": st}
        ac1_comp_ok = ac1_comp_ok and ok
    ac1_pass = bool(ac1_comp_ok)

    # AC2: Beats shuffled_current_n320 & bidirectional_sym_n320 on A1 + A2
    ac2_comps = {}
    ac2_pass = True
    ac2_pdirs = []
    for c in ("shuffled_current_n320", "bidirectional_sym_n320"):
        d_all = off_a12(prim) - off_a12(c)
        st = seed_stats(d_all, df)
        m_a1 = float(np.mean(off_arr(prim, "A1_clean_multilag") - off_arr(c, "A1_clean_multilag")))
        m_a2 = float(np.mean(off_arr(prim, "A2_noisy_transit") - off_arr(c, "A2_noisy_transit")))
        ok = st["mean"] >= 0.03 and st["seed_ci_t"][0] > 0.0 and m_a1 > 0.0 and m_a2 > 0.0
        pd = p_dir(st)
        ac2_comps[c] = {
            "passed": ok,
            "stats": st,
            "per_bench_mean": {"A1_clean_multilag": m_a1, "A2_noisy_transit": m_a2},
            "p_dir": pd,
        }
        ac2_pass = ac2_pass and ok
        ac2_pdirs.append(pd)
    p_ac2 = max(ac2_pdirs)

    # AC3: Beats random_global_n320 on A1 + A2
    c_rg = "random_global_n320"
    ac3_st = seed_stats(off_a12(prim) - off_a12(c_rg), df)
    ac3_m1 = float(np.mean(off_arr(prim, "A1_clean_multilag") - off_arr(c_rg, "A1_clean_multilag")))
    ac3_m2 = float(np.mean(off_arr(prim, "A2_noisy_transit") - off_arr(c_rg, "A2_noisy_transit")))
    ac3_pass = ac3_st["mean"] >= 0.02 and ac3_st["seed_ci_t"][0] > 0.0 and ac3_m1 > 0.0 and ac3_m2 > 0.0
    p_ac3 = p_dir(ac3_st)

    # AC4: Larger-N scaling (direct gain >= +0.05 AND 2x2 interaction >= +0.02)
    d_scale = off_a12(prim) - off_a12("arranged_current_n80")
    ac4_scale_st = seed_stats(d_scale, df)
    ac4_s1 = float(np.mean(off_arr(prim, "A1_clean_multilag") - off_arr("arranged_current_n80", "A1_clean_multilag")))
    ac4_s2 = float(np.mean(off_arr(prim, "A2_noisy_transit") - off_arr("arranged_current_n80", "A2_noisy_transit")))
    ac4_scale_ok = ac4_scale_st["mean"] >= 0.05 and ac4_scale_st["seed_ci_t"][0] > 0.0 and ac4_s1 > 0.0 and ac4_s2 > 0.0

    d_int = (off_a12(prim) - off_a12("shuffled_current_n320")) - (
        off_a12("arranged_current_n80") - off_a12("shuffled_current_n80")
    )
    ac4_int_st = seed_stats(d_int, df)
    ac4_int_ok = ac4_int_st["mean"] >= 0.02 and ac4_int_st["seed_ci_t"][0] > 0.0
    ac4_pass = ac4_scale_ok and ac4_int_ok
    p_ac4 = max(p_dir(ac4_scale_st), p_dir(ac4_int_st))

    # AC5: Untuned A3 generalization (>= 0.35 floor AND >= +0.02 vs all 3 N=320 controls)
    ac5_abs_st = seed_stats(off_arr(prim, "A3_untuned_mixed_stress"), df)
    ac5_abs_ok = ac5_abs_st["mean"] >= 0.35 and ac5_abs_st["seed_ci_t"][0] > 0.30
    ac5_comps = {}
    ac5_pass = ac5_abs_ok
    ac5_pdirs = []
    for c in ("shuffled_current_n320", "bidirectional_sym_n320", "random_global_n320"):
        st = seed_stats(off_arr(prim, "A3_untuned_mixed_stress") - off_arr(c, "A3_untuned_mixed_stress"), df)
        ok = st["mean"] >= 0.02 and st["seed_ci_t"][0] > 0.0
        pd = p_dir(st)
        ac5_comps[c] = {"passed": ok, "stats": st, "p_dir": pd}
        ac5_pass = ac5_pass and ok
        ac5_pdirs.append(pd)
    p_ac5 = max(ac5_pdirs)

    # AC6: Online O(N) cont_nlms on O1 + O2
    ac6_abs_st = seed_stats(on_o12(prim), df)
    ac6_abs_ok = ac6_abs_st["mean"] >= 0.25 and ac6_abs_st["seed_ci_t"][0] > 0.20
    ac6_sup = {}
    ac6_pass = ac6_abs_ok
    ac6_pdirs = []
    for c in ("shuffled_current_n320", "bidirectional_sym_n320"):
        st = seed_stats(on_o12(prim) - on_o12(c), df)
        ok = st["mean"] >= 0.02 and st["seed_ci_t"][0] > 0.0
        pd = p_dir(st)
        ac6_sup[c] = {"passed": ok, "stats": st, "p_dir": pd}
        ac6_pass = ac6_pass and ok
        ac6_pdirs.append(pd)
    ac6_ni_st = seed_stats(on_o12(prim) - on_o12("random_global_n320"), df)
    ac6_ni_ok = ac6_ni_st["mean"] >= -0.01 and ac6_ni_st["seed_ci_t"][0] > -0.01
    ac6_pass = ac6_pass and ac6_ni_ok
    p_ac6 = max(ac6_pdirs)

    # HB: Holm-Bonferroni over 5 directional superiority p-values (AC2..AC6)
    raw_p = {"AC2": p_ac2, "AC3": p_ac3, "AC4": p_ac4, "AC5": p_ac5, "AC6": p_ac6}
    adj_p = holm_bonferroni(raw_p)
    hb_pass = all(v < 0.05 for v in adj_p.values())

    flags = {
        "AC0": bool(ac0_pass),
        "AC1": bool(ac1_pass),
        "AC2": bool(ac2_pass),
        "AC3": bool(ac3_pass),
        "AC4": bool(ac4_pass),
        "AC5": bool(ac5_pass),
        "AC6": bool(ac6_pass),
        "HB": bool(hb_pass),
    }

    details = {
        "AC0": {
            "passed": bool(ac0_pass),
            "pos_ctrl_stats": ac0_pos_st,
            "pos_minus_shuffled_stats": ac0_diff_st,
            "pos_ctrl_mean_clip_frac": ac0_clip_mean,
            "shuf_ctrl_stats": seed_stats(shuf_r2, df),
        },
        "AC1": {
            "passed": bool(ac1_pass),
            "composite_stats": ac1_comp_st,
            "components": ac1_comps,
        },
        "AC2": {"passed": bool(ac2_pass), "comparators": ac2_comps, "p_dir": p_ac2, "p_adj": adj_p["AC2"]},
        "AC3": {
            "passed": bool(ac3_pass),
            "stats": ac3_st,
            "per_bench_mean": {"A1_clean_multilag": ac3_m1, "A2_noisy_transit": ac3_m2},
            "p_dir": p_ac3,
            "p_adj": adj_p["AC3"],
        },
        "AC4": {
            "passed": bool(ac4_pass),
            "direct_scale_passed": bool(ac4_scale_ok),
            "direct_scale_stats": ac4_scale_st,
            "direct_scale_per_bench": {"A1_clean_multilag": ac4_s1, "A2_noisy_transit": ac4_s2},
            "interaction_passed": bool(ac4_int_ok),
            "interaction_stats": ac4_int_st,
            "p_dir": p_ac4,
            "p_adj": adj_p["AC4"],
        },
        "AC5": {
            "passed": bool(ac5_pass),
            "abs_passed": bool(ac5_abs_ok),
            "abs_stats": ac5_abs_st,
            "comparators": ac5_comps,
            "p_dir": p_ac5,
            "p_adj": adj_p["AC5"],
        },
        "AC6": {
            "passed": bool(ac6_pass),
            "abs_passed": bool(ac6_abs_ok),
            "abs_stats": ac6_abs_st,
            "superiority_comparators": ac6_sup,
            "non_inferiority_random_global_passed": bool(ac6_ni_ok),
            "non_inferiority_random_global_stats": ac6_ni_st,
            "p_dir": p_ac6,
            "p_adj": adj_p["AC6"],
        },
        "HB": {"passed": bool(hb_pass), "raw_p": raw_p, "adj_p": adj_p},
    }
    return flags, details


def make_plot(summary):
    if not HAS_MPL:
        return
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.6), dpi=160)
    fig.subplots_adjust(hspace=0.38, wspace=0.28, top=0.90, bottom=0.10, left=0.07, right=0.97)

    verdict = summary["verdict"]
    fig.suptitle(f"PF-J27 Larger-N Arranged-Current (N=320 vs N=80, n=40) — {verdict}", fontsize=12.5, fontweight="bold")

    # Panel A: 6-Arm Offline A1+A2, A3, Online O1+O2
    ax = axes[0, 0]
    short_names = ["Arr\nN=320", "Shuf\nN=320", "Bidir\nN=320", "RandGlob\nN=320", "Arr\nN=80", "Shuf\nN=80"]
    x = np.arange(len(TANH_ARMS))
    w = 0.25
    a12 = [summary["arm_summary"][a]["A1_A2_comp"]["mean"] for a in TANH_ARMS]
    a12_e = [summary["arm_summary"][a]["A1_A2_comp"]["mean"] - summary["arm_summary"][a]["A1_A2_comp"]["seed_ci_t"][0] for a in TANH_ARMS]
    a3 = [summary["arm_summary"][a]["A3_comp"]["mean"] for a in TANH_ARMS]
    a3_e = [summary["arm_summary"][a]["A3_comp"]["mean"] - summary["arm_summary"][a]["A3_comp"]["seed_ci_t"][0] for a in TANH_ARMS]
    o12 = [summary["arm_summary"][a]["O1_O2_nlms"]["mean"] for a in TANH_ARMS]
    o12_e = [summary["arm_summary"][a]["O1_O2_nlms"]["mean"] - summary["arm_summary"][a]["O1_O2_nlms"]["seed_ci_t"][0] for a in TANH_ARMS]

    ax.bar(x - w, a12, w, yerr=a12_e, capsize=2.5, label="Offline A1+A2", color="#1f77b4")
    ax.bar(x, a3, w, yerr=a3_e, capsize=2.5, label="Untuned A3", color="#ff7f0e")
    ax.bar(x + w, o12, w, yerr=o12_e, capsize=2.5, label="Online O1+O2 (NLMS)", color="#2ca02c")
    ax.axhline(0.45, color="#1f77b4", ls="--", lw=0.9, alpha=0.6)
    ax.axhline(0.25, color="#2ca02c", ls=":", lw=0.9, alpha=0.6)
    ax.set_xticks(x)
    ax.set_xticklabels(short_names, fontsize=8.5)
    ax.set_ylabel("Mean R² (95% t₃₉ CI)")
    ax.set_title("A. Six-Arm Summary (Offline A1+A2, Untuned A3, Online O1+O2)", fontsize=10)
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(axis="y", alpha=0.25)

    # Panel B: Per-Component Breakdown D1 (A1+A2)
    ax = axes[0, 1]
    sh = [summary["D1_components"][a]["A1_A2"]["y_short"]["mean"] for a in TANH_ARMS]
    md = [summary["D1_components"][a]["A1_A2"]["y_mid"]["mean"] for a in TANH_ARMS]
    lg = [summary["D1_components"][a]["A1_A2"]["y_long"]["mean"] for a in TANH_ARMS]
    ax.bar(x - w, sh, w, label="y_short (even+odd)", color="#9467bd")
    ax.bar(x, md, w, label="y_mid (lags 8-12)", color="#17becf")
    ax.bar(x + w, lg, w, label="y_long (lags 13-18)", color="#d62728")
    ax.axhline(0.20, color="black", ls="--", lw=0.9, alpha=0.7, label="AC1 comp floor (0.20)")
    ax.set_xticks(x)
    ax.set_xticklabels(short_names, fontsize=8.5)
    ax.set_ylabel("Component R² (A1+A2)")
    ax.set_title("B. Per-Component Solvability & Parity Guard (D1)", fontsize=10)
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(axis="y", alpha=0.25)

    # Panel C: Paired Gate Margins (AC0 diff, AC2, AC3, AC4, AC6)
    ax = axes[1, 0]
    g = summary["gates"]
    labels = [
        "AC0\nPos-Shuf",
        "AC2\nvs Shuf320",
        "AC2\nvs Bidir320",
        "AC3\nvs RandGlob",
        "AC4\nN320-N80",
        "AC4\n2x2 Int",
        "AC6\nNLMS-Shuf",
    ]
    stats_list = [
        g["AC0"]["pos_minus_shuffled_stats"],
        g["AC2"]["comparators"]["shuffled_current_n320"]["stats"],
        g["AC2"]["comparators"]["bidirectional_sym_n320"]["stats"],
        g["AC3"]["stats"],
        g["AC4"]["direct_scale_stats"],
        g["AC4"]["interaction_stats"],
        g["AC6"]["superiority_comparators"]["shuffled_current_n320"]["stats"],
    ]
    bars = [0.15, 0.03, 0.03, 0.02, 0.05, 0.02, 0.02]
    means = [s["mean"] for s in stats_list]
    errs = [s["mean"] - s["seed_ci_t"][0] for s in stats_list]
    colors = ["#2ca02c" if (m >= b and (m - e) > 0) else "#d62728" for m, e, b in zip(means, errs, bars)]
    px = np.arange(len(labels))
    ax.bar(px, means, 0.58, yerr=errs, capsize=3, color=colors, alpha=0.88)
    for i, b in enumerate(bars):
        ax.hlines(b, i - 0.35, i + 0.35, colors="black", linestyles="--", linewidth=1.1)
    ax.axhline(0.0, color="black", lw=0.8)
    ax.set_xticks(px)
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("Paired Δ R² (95% t₃₉ CI)")
    ax.set_title("C. Key Paired Margins vs Pre-Registered Bars (Dashed)", fontsize=10)
    ax.grid(axis="y", alpha=0.25)

    # Panel D: 2x2 Scaling Interaction & D2 Ridge Sensitivity
    ax = axes[1, 1]
    variants = ["lam_0.01", "lam_0.1", "lam_1.0", "lam_10.0", "zscore_lam_1.0"]
    vlabels = ["λ=0.01", "λ=0.1", "λ=1.0", "λ=10", "z+λ=1"]
    vx = np.arange(len(variants))
    for arm, lbl, col, mk in [
        ("arranged_current_n320", "Arr N=320", "#1f77b4", "o"),
        ("shuffled_current_n320", "Shuf N=320", "#d62728", "s"),
        ("bidirectional_sym_n320", "Bidir N=320", "#ff7f0e", "^"),
        ("random_global_n320", "RandGlob N=320", "#2ca02c", "D"),
        ("arranged_current_n80", "Arr N=80", "#9467bd", "v"),
    ]:
        ys = [summary["D2_ridge_sensitivity"][arm][v]["mean"] for v in variants]
        ax.plot(vx, ys, marker=mk, lw=1.8, label=lbl, color=col)
    ax.set_xticks(vx)
    ax.set_xticklabels(vlabels, fontsize=8.5)
    ax.set_ylabel("A1+A2 Composite R²")
    ax.set_title("D. Firewalled D2 Ridge & Feature-Scale Sensitivity", fontsize=10)
    ax.legend(fontsize=7.8, loc="best")
    ax.grid(alpha=0.25)

    plt.savefig(os.path.join(RES, "pf_j27_larger_n_arranged_current.png"), dpi=160)
    plt.close(fig)


def main():
    off_rows = load_csv(os.path.join(RES, "offline_trials.csv"))
    on_rows = load_csv(os.path.join(RES, "online_trials.csv"))
    ac0_rows = load_csv(os.path.join(RES, "ac0_trials.csv"))
    d2_rows = load_csv(os.path.join(RES, "d2_ridge_sensitivity.csv"))
    with open(os.path.join(RES, "calibration.json")) as f:
        cal = json.load(f)

    off_map = {}
    for r in off_rows:
        off_map[(int(r["seed"]), r["arm"], r["bench"])] = {
            k: float(r[k])
            for k in (
                "r2_comp",
                "r2_short",
                "r2_mid",
                "r2_long",
                "mean_tanh_slope",
                "stage16_rms_ratio",
                "w_op_norm",
                "w_frob_norm",
            )
        }
    on_map = {}
    for r in on_rows:
        on_map[(int(r["seed"]), r["arm"], r["bench"])] = {
            k: float(r[k]) for k in ("r2_eq", "r2_blk0", "r2_blk1", "mean_tanh_slope")
        }
    ac0_map = {}
    for r in ac0_rows:
        ac0_map[(int(r["seed"]), r["arm"], r["bench"])] = {
            k: float(r[k]) for k in ("r2_lin_lag", "clip_frac", "stage16_rms_ratio", "w_op_norm", "w_frob_norm")
        }

    flags, details = evaluate_all_gates(off_map, on_map, ac0_map, SEEDS)

    if not flags["AC0"]:
        verdict = "ASSAY INVALID / INCONCLUSIVE"
        kill_switch = False
        gates_passed = None
    else:
        n_pass = sum(1 for v in flags.values() if v)
        gates_passed = n_pass
        if n_pass == 8:
            verdict = "PRIMARY PASSED (8/8 passed)"
            kill_switch = False
        else:
            verdict = f"PRIMARY FAILED ({n_pass}/8 passed) — KILL-SWITCH EXECUTED"
            kill_switch = True

    # Full 8-gate LOSO (n = 39, df = 38)
    loso_flips = []
    for drop_seed in SEEDS:
        sub = [s for s in SEEDS if s != drop_seed]
        sub_flags, _ = evaluate_all_gates(off_map, on_map, ac0_map, sub)
        for gname in ("AC0", "AC1", "AC2", "AC3", "AC4", "AC5", "AC6", "HB"):
            if sub_flags[gname] != flags[gname]:
                loso_flips.append(
                    {"dropped_seed": drop_seed, "gate": gname, "full": flags[gname], "subset": sub_flags[gname]}
                )

    # Arm summary & firewalled diagnostics D1-D4
    arm_summary = {}
    d1_components = {}
    d3_flow = {}
    for arm in TANH_ARMS:
        a1 = np.array([off_map[(s, arm, "A1_clean_multilag")]["r2_comp"] for s in SEEDS])
        a2 = np.array([off_map[(s, arm, "A2_noisy_transit")]["r2_comp"] for s in SEEDS])
        a3 = np.array([off_map[(s, arm, "A3_untuned_mixed_stress")]["r2_comp"] for s in SEEDS])
        o1 = np.array([on_map[(s, arm, "O1_online_clean")]["r2_eq"] for s in SEEDS])
        o2 = np.array([on_map[(s, arm, "O2_online_noisy")]["r2_eq"] for s in SEEDS])
        arm_summary[arm] = {
            "A1_A2_comp": seed_stats(0.5 * (a1 + a2), 39),
            "A1_comp": seed_stats(a1, 39),
            "A2_comp": seed_stats(a2, 39),
            "A3_comp": seed_stats(a3, 39),
            "O1_O2_nlms": seed_stats(0.5 * (o1 + o2), 39),
            "O1_nlms": seed_stats(o1, 39),
            "O2_nlms": seed_stats(o2, 39),
            "calibration": cal["arms"][arm],
        }
        d1_components[arm] = {"A1_A2": {}, "A1": {}, "A2": {}, "A3": {}}
        for cname, col in [("y_short", "r2_short"), ("y_mid", "r2_mid"), ("y_long", "r2_long")]:
            c1 = np.array([off_map[(s, arm, "A1_clean_multilag")][col] for s in SEEDS])
            c2 = np.array([off_map[(s, arm, "A2_noisy_transit")][col] for s in SEEDS])
            c3 = np.array([off_map[(s, arm, "A3_untuned_mixed_stress")][col] for s in SEEDS])
            d1_components[arm]["A1_A2"][cname] = seed_stats(0.5 * (c1 + c2), 39)
            d1_components[arm]["A1"][cname] = seed_stats(c1, 39)
            d1_components[arm]["A2"][cname] = seed_stats(c2, 39)
            d1_components[arm]["A3"][cname] = seed_stats(c3, 39)

        d3_flow[arm] = {
            "w_op_norm_mean": float(np.mean([off_map[(s, arm, "A1_clean_multilag")]["w_op_norm"] for s in SEEDS])),
            "w_frob_per_sqrtN_mean": float(np.mean([off_map[(s, arm, "A1_clean_multilag")]["w_frob_norm"] for s in SEEDS])),
            "mean_tanh_slope_A1_A2": float(
                np.mean(
                    [
                        0.5 * (off_map[(s, arm, "A1_clean_multilag")]["mean_tanh_slope"] + off_map[(s, arm, "A2_noisy_transit")]["mean_tanh_slope"])
                        for s in SEEDS
                    ]
                )
            ),
            "stage16_rms_ratio_A1_A2": float(
                np.mean(
                    [
                        0.5 * (off_map[(s, arm, "A1_clean_multilag")]["stage16_rms_ratio"] + off_map[(s, arm, "A2_noisy_transit")]["stage16_rms_ratio"])
                        for s in SEEDS
                    ]
                )
            ),
        }

    for arm in POS_ARMS:
        d3_flow[arm] = {
            "w_op_norm_mean": float(np.mean([ac0_map[(s, arm, "A1_clean_multilag")]["w_op_norm"] for s in SEEDS])),
            "w_frob_per_sqrtN_mean": float(np.mean([ac0_map[(s, arm, "A1_clean_multilag")]["w_frob_norm"] for s in SEEDS])),
            "mean_tanh_slope_A1_A2": None,
            "stage16_rms_ratio_A1_A2": float(
                np.mean(
                    [
                        0.5 * (ac0_map[(s, arm, "A1_clean_multilag")]["stage16_rms_ratio"] + ac0_map[(s, arm, "A2_noisy_transit")]["stage16_rms_ratio"])
                        for s in SEEDS
                    ]
                )
            ),
        }

    # D2 ridge sensitivity
    d2_map = {}
    for r in d2_rows:
        d2_map[(int(r["seed"]), r["arm"], r["bench"], r["variant"])] = float(r["r2_comp"])
    d2_summary = {}
    for arm in TANH_ARMS:
        d2_summary[arm] = {}
        for v in ("lam_0.01", "lam_0.1", "lam_1.0", "lam_10.0", "zscore_lam_1.0"):
            vals = [
                0.5 * (d2_map[(s, arm, "A1_clean_multilag", v)] + d2_map[(s, arm, "A2_noisy_transit", v)])
                for s in SEEDS
            ]
            d2_summary[arm][v] = seed_stats(vals, 39)

    summary = {
        "study": "PF-J27",
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_blob": PROTOCOL_BLOB,
        "n_seeds": N_SEEDS,
        "seeds": list(SEEDS),
        "verdict": verdict,
        "kill_switch_executed": kill_switch,
        "gate_flags": flags,
        "gates_passed": gates_passed,
        "gates_total": 8,
        "gates": details,
        "leave_one_seed_out": {
            "n_flips": len(loso_flips),
            "gates_checked": ["AC0", "AC1", "AC2", "AC3", "AC4", "AC5", "AC6", "HB"],
            "flips": loso_flips,
        },
        "arm_summary": arm_summary,
        "D1_components": d1_components,
        "D2_ridge_sensitivity": d2_summary,
        "D3_flow_telemetry": d3_flow,
        "D4_grid_edges": {arm: cal["arms"][arm] for arm in (TANH_ARMS + POS_ARMS)},
    }

    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    make_plot(summary)

    print(f"\n=== PF-J27 VERDICT: {verdict} ===")
    print(f"Gate flags: {flags}")
    print(f"LOSO flips across all 8 gates: {len(loso_flips)}")
    print(
        f"AC0: pos={details['AC0']['pos_ctrl_stats']['mean']:.4f} "
        f"[{details['AC0']['pos_ctrl_stats']['seed_ci_t'][0]:.4f}, {details['AC0']['pos_ctrl_stats']['seed_ci_t'][1]:.4f}], "
        f"clip={details['AC0']['pos_ctrl_mean_clip_frac']:.6f}, "
        f"diff={details['AC0']['pos_minus_shuffled_stats']['mean']:+.4f} "
        f"[{details['AC0']['pos_minus_shuffled_stats']['seed_ci_t'][0]:+.4f}, {details['AC0']['pos_minus_shuffled_stats']['seed_ci_t'][1]:+.4f}]"
    )
    print(
        f"AC1: comp={details['AC1']['composite_stats']['mean']:.4f} "
        f"({details['AC1']['components']['y_short']['stats']['mean']:.4f} / "
        f"{details['AC1']['components']['y_mid']['stats']['mean']:.4f} / "
        f"{details['AC1']['components']['y_long']['stats']['mean']:.4f})"
    )
    for c, d in details["AC2"]["comparators"].items():
        print(f"AC2 vs {c}: {d['stats']['mean']:+.4f} [{d['stats']['seed_ci_t'][0]:+.4f}, {d['stats']['seed_ci_t'][1]:+.4f}] ({d['stats']['seed_wins']}/40)")
    print(f"AC3 vs random_global_n320: {details['AC3']['stats']['mean']:+.4f} [{details['AC3']['stats']['seed_ci_t'][0]:+.4f}, {details['AC3']['stats']['seed_ci_t'][1]:+.4f}] ({details['AC3']['stats']['seed_wins']}/40)")
    print(
        f"AC4 scale={details['AC4']['direct_scale_stats']['mean']:+.4f} [{details['AC4']['direct_scale_stats']['seed_ci_t'][0]:+.4f}, {details['AC4']['direct_scale_stats']['seed_ci_t'][1]:+.4f}] ({details['AC4']['direct_scale_stats']['seed_wins']}/40); "
        f"int={details['AC4']['interaction_stats']['mean']:+.4f} [{details['AC4']['interaction_stats']['seed_ci_t'][0]:+.4f}, {details['AC4']['interaction_stats']['seed_ci_t'][1]:+.4f}] ({details['AC4']['interaction_stats']['seed_wins']}/40)"
    )
    print(f"AC5 A3={details['AC5']['abs_stats']['mean']:.4f}; diffs=" + ", ".join(f"{c}:{d['stats']['mean']:+.4f}" for c, d in details["AC5"]["comparators"].items()))
    print(
        f"AC6 O1+O2={details['AC6']['abs_stats']['mean']:.4f}; "
        + ", ".join(f"{c}:{d['stats']['mean']:+.4f}" for c, d in details["AC6"]["superiority_comparators"].items())
        + f"; vs rg:{details['AC6']['non_inferiority_random_global_stats']['mean']:+.4f}"
    )
    print(f"HB adj_p: {details['HB']['adj_p']}")


if __name__ == "__main__":
    main()
