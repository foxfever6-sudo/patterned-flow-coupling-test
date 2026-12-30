"""PF-J21 Analysis, Pre-Registered Gates (CS1-CS6 + HB), Firewalled Diagnostics (G1-G4), and Plot.
Frozen pre-code GO protocol commit: f22a5eda1b3c8a0af3e079349d8990a85a0e5556.
"""
import csv
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE = os.path.join(os.path.dirname(__file__), "..")
RES = os.path.join(BASE, "results")

PROTOCOL_COMMIT = "f22a5eda1b3c8a0af3e079349d8990a85a0e5556"
SEEDS = list(range(13201, 13241))
N_SEEDS = 40
T_CRIT_39 = 2.0226909200367604

ARMS = [
    "carrier_hierarchy",
    "carrier_inverted",
    "unseparated_mixed",
    "single_ring1_tanh",
    "single_global_tanh",
    "single_global_linear",
    "single_slow_archive",
]
SINGLE_ARMS = [
    "single_ring1_tanh",
    "single_global_tanh",
    "single_global_linear",
    "single_slow_archive",
]
STRUCT_CTRLS = ["carrier_inverted", "unseparated_mixed"]
ALL_COMPARATORS = STRUCT_CTRLS + SINGLE_ARMS

OFFLINE_BENCHES = ["C1_multiscale_white", "C2_multiscale_ar2", "C3_untuned_stress"]
ONLINE_BENCHES = ["O1_online_shift_white", "O2_online_shift_ar2"]
G2_VARIANTS = ["lam_0.01", "lam_0.1", "lam_1.0", "lam_10.0", "zscore_lam_1.0"]


def two_sided_p_t39(t_abs):
    """Exact closed-form two-sided Student-t p-value for odd df = 39."""
    if not math.isfinite(t_abs):
        return 0.0
    if t_abs <= 0.0:
        return 1.0
    df = 39
    theta = math.atan(t_abs / math.sqrt(df))
    c2 = math.cos(theta) ** 2
    s = 1.0
    term = 1.0
    for k in range(1, (df - 1) // 2):
        term *= (2 * k) / (2 * k + 1) * c2
        s += term
    prob_in = (2.0 / math.pi) * (theta + math.sin(theta) * math.cos(theta) * s)
    return max(0.0, min(1.0, 1.0 - prob_in))


def seed_stats(vals):
    arr = np.asarray(vals, dtype=float)
    n = len(arr)
    assert n == N_SEEDS
    mean = float(np.mean(arr))
    se = float(np.std(arr, ddof=1) / math.sqrt(n))
    if se == 0.0:
        t_stat = float("inf") if mean > 0 else (float("-inf") if mean < 0 else 0.0)
        p_val = 0.0 if mean != 0.0 else 1.0
    else:
        t_stat = mean / se
        p_val = two_sided_p_t39(abs(t_stat))
    lo = mean - T_CRIT_39 * se
    hi = mean + T_CRIT_39 * se
    return dict(
        mean=mean,
        se_seed=se,
        t_stat=t_stat,
        p_two_sided=p_val,
        seed_ci_t39=[lo, hi],
        seed_wins=int(np.sum(arr > 0.0)),
        n_seeds=n,
    )


def dir_p(st):
    """Directional superiority p-value: set to 1.0 whenever point estimate <= 0.0."""
    return 1.0 if st["mean"] <= 0.0 else float(st["p_two_sided"])


def holm_bonferroni(raw_p_dict):
    items = sorted(raw_p_dict.items(), key=lambda kv: kv[1])
    m = len(items)
    adj = {}
    running = 0.0
    for idx, (k, p) in enumerate(items):
        val = min(1.0, p * (m - idx))
        running = max(running, val)
        adj[k] = running
    return adj


def load_csv(path, float_cols, int_cols):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            for c in float_cols:
                r[c] = float(r[c])
            for c in int_cols:
                r[c] = int(r[c])
            rows.append(r)
    return rows


def evaluate_gates(off_idx, onl_idx):
    # Per-seed helper vectors
    def off_c1c2(arm):
        return [
            0.5 * (off_idx[(s, "C1_multiscale_white", arm)]["r2"] + off_idx[(s, "C2_multiscale_ar2", arm)]["r2"])
            for s in SEEDS
        ]

    def off_b(arm, bench):
        return [off_idx[(s, bench, arm)]["r2"] for s in SEEDS]

    def onl_o1o2_kal(arm):
        return [
            0.5
            * (
                onl_idx[(s, "O1_online_shift_white", arm, "fixed_kalman")]["eq"]
                + onl_idx[(s, "O2_online_shift_ar2", arm, "fixed_kalman")]["eq"]
            )
            for s in SEEDS
        ]

    # CS1: Solving floor & linearity guard on C1 + C2
    hier_c1c2 = off_c1c2("carrier_hierarchy")
    st_cs1 = seed_stats(hier_c1c2)
    cl_c1c2 = float(
        np.mean(
            [
                0.5
                * (
                    off_idx[(s, "C1_multiscale_white", "carrier_hierarchy")]["clip_frac"]
                    + off_idx[(s, "C2_multiscale_ar2", "carrier_hierarchy")]["clip_frac"]
                )
                for s in SEEDS
            ]
        )
    )
    cs1_trig = bool(
        (st_cs1["mean"] < 0.35)
        or (st_cs1["seed_ci_t39"][0] <= 0.30)
        or (cl_c1c2 > 0.01)
    )

    # CS2: Beats ALL 4 single-carrier baselines offline on C1 + C2
    cs2_cells = {}
    cs2_trig = False
    p_cs2_list = []
    for b in SINGLE_ARMS:
        bv = off_c1c2(b)
        d = seed_stats([a - x for a, x in zip(hier_c1c2, bv)])
        d_c1 = float(np.mean([a - x for a, x in zip(off_b("carrier_hierarchy", "C1_multiscale_white"), off_b(b, "C1_multiscale_white"))]))
        d_c2 = float(np.mean([a - x for a, x in zip(off_b("carrier_hierarchy", "C2_multiscale_ar2"), off_b(b, "C2_multiscale_ar2"))]))
        cs2_cells[b] = dict(
            mean=round(d["mean"], 4),
            t39_ci=[round(x, 4) for x in d["seed_ci_t39"]],
            seed_wins=d["seed_wins"],
            C1=round(d_c1, 4),
            C2=round(d_c2, 4),
            p_dir=dir_p(d),
        )
        p_cs2_list.append(dir_p(d))
        if (d["mean"] < 0.03) or (d["seed_ci_t39"][0] <= 0.0) or (d_c1 <= 0.0) or (d_c2 <= 0.0):
            cs2_trig = True

    # CS3: Pure identical-graph activation swap vs carrier_inverted on C1 + C2
    inv_c1c2 = off_c1c2("carrier_inverted")
    st_cs3 = seed_stats([a - x for a, x in zip(hier_c1c2, inv_c1c2)])
    cs3_c1 = float(np.mean([a - x for a, x in zip(off_b("carrier_hierarchy", "C1_multiscale_white"), off_b("carrier_inverted", "C1_multiscale_white"))]))
    cs3_c2 = float(np.mean([a - x for a, x in zip(off_b("carrier_hierarchy", "C2_multiscale_ar2"), off_b("carrier_inverted", "C2_multiscale_ar2"))]))
    cs3_trig = bool((st_cs3["mean"] < 0.02) or (st_cs3["seed_ci_t39"][0] <= 0.0) or (cs3_c1 <= 0.0) or (cs3_c2 <= 0.0))

    # CS4: Hop-distance separation vs unseparated_mixed on C1 + C2
    uns_c1c2 = off_c1c2("unseparated_mixed")
    st_cs4 = seed_stats([a - x for a, x in zip(hier_c1c2, uns_c1c2)])
    cs4_c1 = float(np.mean([a - x for a, x in zip(off_b("carrier_hierarchy", "C1_multiscale_white"), off_b("unseparated_mixed", "C1_multiscale_white"))]))
    cs4_c2 = float(np.mean([a - x for a, x in zip(off_b("carrier_hierarchy", "C2_multiscale_ar2"), off_b("unseparated_mixed", "C2_multiscale_ar2"))]))
    cs4_trig = bool((st_cs4["mean"] < 0.02) or (st_cs4["seed_ci_t39"][0] <= 0.0) or (cs4_c1 <= 0.0) or (cs4_c2 <= 0.0))

    # CS5: Untuned C3 generalization
    hier_c3 = off_b("carrier_hierarchy", "C3_untuned_stress")
    st_c3_abs = seed_stats(hier_c3)
    cl_c3 = float(np.mean([off_idx[(s, "C3_untuned_stress", "carrier_hierarchy")]["clip_frac"] for s in SEEDS]))
    cs5_cells = {}
    cs5_trig = bool((st_c3_abs["mean"] < 0.30) or (cl_c3 > 0.02))
    p_cs5_list = []
    for k in ALL_COMPARATORS:
        kv = off_b(k, "C3_untuned_stress")
        d = seed_stats([a - x for a, x in zip(hier_c3, kv)])
        cs5_cells[k] = dict(
            mean=round(d["mean"], 4),
            t39_ci=[round(x, 4) for x in d["seed_ci_t39"]],
            seed_wins=d["seed_wins"],
            p_dir=dir_p(d),
        )
        p_cs5_list.append(dir_p(d))
        if k in SINGLE_ARMS:
            if (d["mean"] < 0.02) or (d["seed_ci_t39"][0] <= 0.0):
                cs5_trig = True
        else:
            if (d["mean"] <= 0.0) or (d["seed_ci_t39"][0] <= 0.0):
                cs5_trig = True

    # CS6: Online fixed_kalman on O1 + O2
    hier_onl = onl_o1o2_kal("carrier_hierarchy")
    st_onl_abs = seed_stats(hier_onl)
    cs6_cells = {}
    cs6_trig = bool((st_onl_abs["mean"] < 0.20) or (st_onl_abs["seed_ci_t39"][0] <= 0.15))
    p_cs6_list = []
    for k in ALL_COMPARATORS:
        kv = onl_o1o2_kal(k)
        d = seed_stats([a - x for a, x in zip(hier_onl, kv)])
        cs6_cells[k] = dict(
            mean=round(d["mean"], 4),
            t39_ci=[round(x, 4) for x in d["seed_ci_t39"]],
            seed_wins=d["seed_wins"],
        )
        if k in SINGLE_ARMS:
            cs6_cells[k]["p_dir"] = dir_p(d)
            p_cs6_list.append(dir_p(d))
            if (d["mean"] < 0.02) or (d["seed_ci_t39"][0] <= 0.0):
                cs6_trig = True
        else:
            # Explicit non-inferiority vs structured controls (does NOT enter HB)
            if (d["mean"] < -0.01) or (d["seed_ci_t39"][0] <= -0.01):
                cs6_trig = True

    # HB: Top-level Holm-Bonferroni across 5 directional p-values
    raw_p = dict(
        CS2=max(p_cs2_list),
        CS3=dir_p(st_cs3),
        CS4=dir_p(st_cs4),
        CS5=max(p_cs5_list),
        CS6=max(p_cs6_list),
    )
    adj_p = holm_bonferroni(raw_p)
    hb_trig = bool(any(v >= 0.05 for v in adj_p.values()))

    falsifiers = dict(
        CS1_solving_floor_and_linearity=dict(
            triggered=cs1_trig,
            r2_c1c2=round(st_cs1["mean"], 4),
            t39_ci=[round(x, 4) for x in st_cs1["seed_ci_t39"]],
            clip_frac_c1c2=round(cl_c1c2, 6),
        ),
        CS2_beats_single_carriers_c1c2=dict(
            triggered=cs2_trig,
            cells=cs2_cells,
        ),
        CS3_beats_inverted_swap_c1c2=dict(
            triggered=cs3_trig,
            delta=round(st_cs3["mean"], 4),
            t39_ci=[round(x, 4) for x in st_cs3["seed_ci_t39"]],
            seed_wins=st_cs3["seed_wins"],
            C1=round(cs3_c1, 4),
            C2=round(cs3_c2, 4),
        ),
        CS4_beats_unseparated_c1c2=dict(
            triggered=cs4_trig,
            delta=round(st_cs4["mean"], 4),
            t39_ci=[round(x, 4) for x in st_cs4["seed_ci_t39"]],
            seed_wins=st_cs4["seed_wins"],
            C1=round(cs4_c1, 4),
            C2=round(cs4_c2, 4),
        ),
        CS5_untuned_c3_generalization=dict(
            triggered=cs5_trig,
            r2_c3=round(st_c3_abs["mean"], 4),
            r2_c3_ci=[round(x, 4) for x in st_c3_abs["seed_ci_t39"]],
            clip_frac_c3=round(cl_c3, 6),
            cells=cs5_cells,
        ),
        CS6_online_kalman_o1o2=dict(
            triggered=cs6_trig,
            r2_o1o2_eq=round(st_onl_abs["mean"], 4),
            r2_o1o2_ci=[round(x, 4) for x in st_onl_abs["seed_ci_t39"]],
            cells=cs6_cells,
        ),
        HB_holm_bonferroni=dict(
            triggered=hb_trig,
            raw_p=raw_p,
            adj_p=adj_p,
        ),
    )
    triggered = [k for k, v in falsifiers.items() if v["triggered"]]
    return (len(triggered) == 0), triggered, falsifiers


def make_plot(arm_summary, g1_summary, g2_summary, passed_all, triggered):
    fig, axes = plt.subplots(2, 2, figsize=(15.0, 9.8))
    fig.suptitle(
        f"PF-J21 Carrier Division by Length Scale (N=80, 4-Mod Ring, 1,120 sub MAC; seeds 13201–13240) — "
        f"{'PRIMARY PASSED (7/7)' if passed_all else f'PRIMARY FAILED ({7 - len(triggered)}/7 passed)'}",
        fontsize=11.8,
        fontweight="bold",
        y=0.98,
    )
    short = [
        "carrier\nhier (PRI)",
        "carrier\ninverted",
        "unsep\nmixed",
        "single\nring1 tanh",
        "single\nglob tanh",
        "single\nglob lin",
        "single\nslow arch",
    ]
    x = np.arange(len(ARMS))
    w = 0.36

    # Panel A: Offline Composite Capacity (C1+C2 & Untuned C3)
    ax = axes[0, 0]
    v12 = [arm_summary[a]["off_c1c2_r2"] for a in ARMS]
    v3 = [arm_summary[a]["off_c3_r2"] for a in ARMS]
    b1 = ax.bar(x - w / 2, v12, width=w, label="C1+C2 (1/2 equal)", color="#1b7837", edgecolor="black", lw=0.5)
    b2 = ax.bar(x + w / 2, v3, width=w, label="C3_untuned_stress", color="#2166ac", edgecolor="black", lw=0.5)
    ymax = max(max(v12), max(v3)) + 0.14
    for bars in (b1, b2):
        for b in bars:
            v = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, max(0.0, v) + 0.012, f"{v:.3f}", ha="center", va="bottom", fontsize=7.2, fontweight="bold")
    ax.axhline(0.0, color="black", lw=0.7)
    ax.set_xticks(x)
    ax.set_xticklabels(short, fontsize=7.8)
    ax.set_ylabel("Offline Ridge R² (λ=1.0)")
    ax.set_title("A. Offline Balanced Multi-Scale Capacity (C1+C2 & Untuned C3)")
    ax.set_ylim(min(0.0, min(min(v12), min(v3)) - 0.08), ymax)
    ax.legend(fontsize=8.0, loc="upper right")
    ax.grid(axis="y", alpha=0.3)

    # Panel B: Firewalled G1 Component Decomposition (mean across C1+C2)
    ax = axes[0, 1]
    w3 = 0.25
    vl = [g1_summary[a]["c1c2_loc"] for a in ARMS]
    vd = [g1_summary[a]["c1c2_dist"] for a in ARMS]
    va = [g1_summary[a]["c1c2_arch"] for a in ARMS]
    ax.bar(x - w3, vl, width=w3, label="Local NL (d=0)", color="#e66101", edgecolor="black", lw=0.4)
    ax.bar(x, vd, width=w3, label="Opposite NL (d=2)", color="#5e3c99", edgecolor="black", lw=0.4)
    ax.bar(x + w3, va, width=w3, label="Slow Archive (τ=25–33)", color="#1b9e77", edgecolor="black", lw=0.4)
    ax.axhline(0.0, color="black", lw=0.7)
    ax.set_xticks(x)
    ax.set_xticklabels(short, fontsize=7.8)
    ax.set_ylabel("Component Offline Ridge R² (1/2 C1+C2)")
    ax.set_title("B. Firewalled G1: Per-Role Subtask Decomposition")
    ax.set_ylim(-0.08, 1.05)
    ax.legend(fontsize=7.8, loc="upper right", ncol=3)
    ax.grid(axis="y", alpha=0.3)

    # Panel C: Online Shift Learning (O1+O2 eq) — Locked fixed_kalman & Firewalled cont_nlms
    ax = axes[1, 0]
    vk = [arm_summary[a]["onl_kal_o1o2_eq"] for a in ARMS]
    vn = [arm_summary[a]["onl_nlms_o1o2_eq"] for a in ARMS]
    b1 = ax.bar(x - w / 2, vk, width=w, label="fixed_kalman (14,160 MAC)", color="#984ea3", edgecolor="black", lw=0.5)
    b2 = ax.bar(x + w / 2, vn, width=w, label="cont_nlms (1,440 MAC, G3)", color="#ff7f00", edgecolor="black", lw=0.5)
    for bars in (b1, b2):
        for b in bars:
            v = b.get_height()
            dy = 0.012 if v >= 0 else -0.015
            va_t = "bottom" if v >= 0 else "top"
            ax.text(b.get_x() + b.get_width() / 2, v + dy, f"{v:.3f}", ha="center", va=va_t, fontsize=7.2, fontweight="bold")
    ax.axhline(0.0, color="black", lw=0.7)
    ax.set_xticks(x)
    ax.set_xticklabels(short, fontsize=7.8)
    ax.set_ylabel("Online Equal-Block R² (1/2 O1+O2)")
    ax.set_title("C. Online Structural-Shift Viability (Locked v14 Readouts)")
    ax.set_ylim(min(-0.08, min(min(vk), min(vn)) - 0.10), max(max(vk), max(vn)) + 0.14)
    ax.legend(fontsize=8.0, loc="upper left")
    ax.grid(axis="y", alpha=0.3)

    # Panel D: Firewalled G2 Ridge & Z-Score Sensitivity on C1+C2
    ax = axes[1, 1]
    styles = [
        ("carrier_hierarchy", "-o", "#1b7837", 2.2),
        ("carrier_inverted", "--s", "#d95f02", 1.8),
        ("unseparated_mixed", ":^", "#7570b3", 1.8),
        ("single_slow_archive", "-P", "#111111", 1.9),
        ("single_global_tanh", "-d", "#2166ac", 1.5),
        ("single_global_linear", "-.v", "#b2182b", 1.4),
        ("single_ring1_tanh", "--x", "#666666", 1.4),
    ]
    xg = np.arange(len(G2_VARIANTS))
    for arm, ls, col, lw in styles:
        ys = [g2_summary[arm][v] for v in G2_VARIANTS]
        ax.plot(xg, ys, ls, color=col, linewidth=lw, label=arm)
    ax.set_xticks(xg)
    ax.set_xticklabels(["λ=0.01", "λ=0.1", "λ=1.0\n(PRI)", "λ=10.0", "z-score\nλ=1.0"], fontsize=8.2)
    ax.set_ylabel("Offline R² (1/2 C1+C2)")
    ax.set_title("D. Firewalled G2: Ridge & Feature-Scale Sensitivity")
    ax.legend(fontsize=7.3, loc="best", ncol=2)
    ax.grid(True, alpha=0.3)

    plt.tight_layout(rect=[0, 0.0, 1, 0.94])
    plt.savefig(os.path.join(RES, "pf_j21_plot.png"), dpi=160)
    plt.close(fig)


def main():
    cal = json.load(open(os.path.join(RES, "calibration.json")))
    off = load_csv(
        os.path.join(RES, "offline_trials.csv"),
        ("g", "r2", "mse", "clip_frac", "clip_A", "clip_B", "clip_C", "mean_edge_dist", "nl_edge_dist_sum"),
        ("seed", "sub_mac", "readout_mac", "mac_step", "nnz_W", "memory_floats", "d2_edges"),
    )
    onl = load_csv(
        os.path.join(RES, "online_trials.csv"),
        ("g", "readout_param", "r2", "mse", "eq", "blk0_r2", "blk1_r2", "clip_frac", "clip_A", "clip_B", "clip_C", "mean_edge_dist", "nl_edge_dist_sum"),
        ("seed", "sub_mac", "readout_mac", "mac_step", "nnz_W", "memory_floats"),
    )
    g1 = load_csv(os.path.join(RES, "g1_component_trials.csv"), ("r2", "mse"), ("seed",))
    g2 = load_csv(os.path.join(RES, "g2_ridge_sensitivity_trials.csv"), ("lam", "r2", "mse"), ("seed", "zscore"))

    off_idx = {(r["seed"], r["bench"], r["arm"]): r for r in off}
    onl_idx = {(r["seed"], r["bench"], r["arm"], r["readout"]): r for r in onl}

    passed_all, triggered, falsifiers = evaluate_gates(off_idx, onl_idx)

    # Arm summary table
    arm_summary = {}
    for arm in ARMS:
        c = cal["arms"][arm]
        c1 = [off_idx[(s, "C1_multiscale_white", arm)]["r2"] for s in SEEDS]
        c2 = [off_idx[(s, "C2_multiscale_ar2", arm)]["r2"] for s in SEEDS]
        c3 = [off_idx[(s, "C3_untuned_stress", arm)]["r2"] for s in SEEDS]
        cl12 = [0.5 * (off_idx[(s, "C1_multiscale_white", arm)]["clip_frac"] + off_idx[(s, "C2_multiscale_ar2", arm)]["clip_frac"]) for s in SEEDS]
        cl_A = [0.5 * (off_idx[(s, "C1_multiscale_white", arm)]["clip_A"] + off_idx[(s, "C2_multiscale_ar2", arm)]["clip_A"]) for s in SEEDS]
        cl_B = [0.5 * (off_idx[(s, "C1_multiscale_white", arm)]["clip_B"] + off_idx[(s, "C2_multiscale_ar2", arm)]["clip_B"]) for s in SEEDS]
        cl_C = [0.5 * (off_idx[(s, "C1_multiscale_white", arm)]["clip_C"] + off_idx[(s, "C2_multiscale_ar2", arm)]["clip_C"]) for s in SEEDS]
        o1k = [onl_idx[(s, "O1_online_shift_white", arm, "fixed_kalman")]["eq"] for s in SEEDS]
        o2k = [onl_idx[(s, "O2_online_shift_ar2", arm, "fixed_kalman")]["eq"] for s in SEEDS]
        o1n = [onl_idx[(s, "O1_online_shift_white", arm, "cont_nlms")]["eq"] for s in SEEDS]
        o2n = [onl_idx[(s, "O2_online_shift_ar2", arm, "cont_nlms")]["eq"] for s in SEEDS]
        md = [off_idx[(s, "C1_multiscale_white", arm)]["mean_edge_dist"] for s in SEEDS]
        nld = [off_idx[(s, "C1_multiscale_white", arm)]["nl_edge_dist_sum"] for s in SEEDS]
        arm_summary[arm] = dict(
            op=c["op"],
            g_star=c["g_star"],
            g_edge=c["g_edge"],
            q_star=c["q_star"],
            q_edge=c["q_edge"],
            mu_star=c["mu_star"],
            mu_edge=c["mu_edge"],
            cal_feasible=c["cal_feasible"],
            n_feasible_points=c["n_feasible_points"],
            off_c1c2_r2=round(float(np.mean([0.5 * (a + b) for a, b in zip(c1, c2)])), 4),
            off_c1_r2=round(float(np.mean(c1)), 4),
            off_c2_r2=round(float(np.mean(c2)), 4),
            off_c3_r2=round(float(np.mean(c3)), 4),
            off_clip_c1c2=round(float(np.mean(cl12)), 6),
            off_clip_A=round(float(np.mean(cl_A)), 6),
            off_clip_B=round(float(np.mean(cl_B)), 6),
            off_clip_C=round(float(np.mean(cl_C)), 6),
            onl_kal_o1o2_eq=round(float(np.mean([0.5 * (a + b) for a, b in zip(o1k, o2k)])), 4),
            onl_kal_o1_eq=round(float(np.mean(o1k)), 4),
            onl_kal_o2_eq=round(float(np.mean(o2k)), 4),
            onl_nlms_o1o2_eq=round(float(np.mean([0.5 * (a + b) for a, b in zip(o1n, o2n)])), 4),
            onl_nlms_o1_eq=round(float(np.mean(o1n)), 4),
            onl_nlms_o2_eq=round(float(np.mean(o2n)), 4),
            sub_mac=1120,
            kal_mac=14160,
            nlms_mac=1440,
            mem_kal=7360,
            mem_nlms=960,
            mean_edge_dist=round(float(np.mean(md)), 4),
            nl_edge_dist_sum=round(float(np.mean(nld)), 2),
        )

    # Firewalled G1: component decomposition
    g1_idx = {(r["seed"], r["bench"], r["arm"], r["component"]): r["r2"] for r in g1}
    g1_summary = {}
    for arm in ARMS:
        g1_summary[arm] = {}
        for comp in ("loc", "dist", "arch"):
            v12 = [0.5 * (g1_idx[(s, "C1_multiscale_white", arm, comp)] + g1_idx[(s, "C2_multiscale_ar2", arm, comp)]) for s in SEEDS]
            v3 = [g1_idx[(s, "C3_untuned_stress", arm, comp)] for s in SEEDS]
            g1_summary[arm][f"c1c2_{comp}"] = round(float(np.mean(v12)), 4)
            g1_summary[arm][f"c3_{comp}"] = round(float(np.mean(v3)), 4)

    # Firewalled G2: ridge sensitivity
    g2_idx = {(r["seed"], r["bench"], r["arm"], r["variant"]): r["r2"] for r in g2}
    g2_summary = {}
    for arm in ARMS:
        g2_summary[arm] = {}
        for v in G2_VARIANTS:
            vals = [0.5 * (g2_idx[(s, "C1_multiscale_white", arm, v)] + g2_idx[(s, "C2_multiscale_ar2", arm, v)]) for s in SEEDS]
            g2_summary[arm][v] = round(float(np.mean(vals)), 4)

    # Firewalled G3: cont_nlms vs fixed_kalman paired & wiring distances
    g3_summary = {}
    for arm in ARMS:
        kv = [
            0.5
            * (
                onl_idx[(s, "O1_online_shift_white", arm, "fixed_kalman")]["eq"]
                + onl_idx[(s, "O2_online_shift_ar2", arm, "fixed_kalman")]["eq"]
            )
            for s in SEEDS
        ]
        nv = [
            0.5
            * (
                onl_idx[(s, "O1_online_shift_white", arm, "cont_nlms")]["eq"]
                + onl_idx[(s, "O2_online_shift_ar2", arm, "cont_nlms")]["eq"]
            )
            for s in SEEDS
        ]
        g3_summary[arm] = dict(
            kal_eq=round(float(np.mean(kv)), 4),
            nlms_eq=round(float(np.mean(nv)), 4),
            nlms_minus_kal=seed_stats([n - k for n, k in zip(nv, kv)]),
            mean_edge_dist=arm_summary[arm]["mean_edge_dist"],
            nl_edge_dist_sum=arm_summary[arm]["nl_edge_dist_sum"],
        )

    summary = dict(
        protocol_commit=PROTOCOL_COMMIT,
        offline_rows=len(off),
        online_rows=len(onl),
        g1_rows=len(g1),
        g2_rows=len(g2),
        passed_all=passed_all,
        triggered=triggered,
        falsifiers=falsifiers,
        arm_summary=arm_summary,
        diagnostics_firewalled=dict(
            G1_component_decomposition=g1_summary,
            G2_ridge_sensitivity=g2_summary,
            G3_nlms_pareto_and_edge_dist=g3_summary,
        ),
    )
    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    make_plot(arm_summary, g1_summary, g2_summary, passed_all, triggered)

    # Concise full printout
    print(f"=== PF-J21 VERDICT: {'PRIMARY PASSED (7/7)' if passed_all else f'PRIMARY FAILED ({7 - len(triggered)}/7 passed)'} ===")
    print("Triggered:", triggered)
    print("\n--- PRIMARY GATES (CS1-CS6 + HB) ---")
    for k, v in falsifiers.items():
        print(f"  {k:34s} -> {'FAIL' if v['triggered'] else 'PASS'} | {v}")
    print("\n--- ARM SUMMARY AT FROZEN (op*, g*) ---")
    for arm in ARMS:
        d = arm_summary[arm]
        print(
            f"  {arm:22s} | g*={d['g_star']:.2f}(e={int(d['g_edge'])}) | "
            f"C1C2={d['off_c1c2_r2']:.4f} (C1={d['off_c1_r2']:.4f}, C2={d['off_c2_r2']:.4f}) | "
            f"C3={d['off_c3_r2']:.4f} | cl={d['off_clip_c1c2']:.5f} | "
            f"Kal={d['onl_kal_o1o2_eq']:.4f}(q={d['q_star']}) | NLMS={d['onl_nlms_o1o2_eq']:.4f}(mu={d['mu_star']}) | "
            f"d_mean={d['mean_edge_dist']:.4f} nl_d={d['nl_edge_dist_sum']:.1f}"
        )
    print("\n--- FIREWALLED G1 (C1+C2 COMPONENT R2: loc | dist | arch) ---")
    for arm in ARMS:
        g = g1_summary[arm]
        print(
            f"  {arm:22s} | C1C2: loc={g['c1c2_loc']:.4f} dist={g['c1c2_dist']:.4f} arch={g['c1c2_arch']:.4f} | "
            f"C3: loc={g['c3_loc']:.4f} dist={g['c3_dist']:.4f} arch={g['c3_arch']:.4f}"
        )
    print("\n--- FIREWALLED G2 (RIDGE & Z-SCORE SENSITIVITY ON C1+C2) ---")
    for arm in ARMS:
        g = g2_summary[arm]
        print(f"  {arm:22s} | " + " ".join(f"{v}={g[v]:.4f}" for v in G2_VARIANTS))


if __name__ == "__main__":
    main()
