"""PF-J11 analysis, falsifier verification (S1-S9), control checks (C1-C4), and plot.
Protocol commit: 0581fac4ea475499caa65a4815d743487cdc76eb.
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

T_CRIT_39 = 2.0226909200367604  # two-sided 95% t-critical, df=39 (n=40 seeds)
SEEDS = list(range(2201, 2241))
CLASSES = ["tanh", "linear_ssm"]
ARMS = [
    "gated_floor1",
    "adaptive_floor1",
    "adaptive_kalman",
    "selective_bare",
    "continuous_control",
    "fixed_kalman",
    "gated_floor1_ewma",
]

B = {
    "stat": ["B1_white_delay", "B2_ar2_delay"],
    "stress": ["B3_amplitude_drift", "B5_obsnoise_stress"],
    "B1": ["B1_white_delay"],
    "B2": ["B2_ar2_delay"],
    "B3": ["B3_amplitude_drift"],
    "B4": ["B4_heavytail"],
    "B5": ["B5_obsnoise_stress"],
    "all": [
        "B1_white_delay",
        "B2_ar2_delay",
        "B3_amplitude_drift",
        "B4_heavytail",
        "B5_obsnoise_stress",
    ],
}

CELLS_4 = [
    ("tanh", "stat"),
    ("tanh", "stress"),
    ("linear_ssm", "stat"),
    ("linear_ssm", "stress"),
]


def load_rows():
    rows = list(csv.DictReader(open(os.path.join(RES, "trials.csv"))))
    for r in rows:
        for k in ("r2", "update_rate", "mac_step", "mean_R_all", "mean_R_upd", "clip_frac"):
            r[k] = float(r[k])
        r["seed"] = int(r["seed"])
        r["overhead"] = int(r["overhead"])
        r["nnz_W"] = int(r["nnz_W"])
        r["memory_floats"] = int(r["memory_floats"])
        r["blocks"] = [float(x) for x in r["block_r2"].split(";")]
        r["brates"] = [float(x) for x in r["block_rates"].split(";")]
        r["bmacs"] = [float(x) for x in r["block_macs"].split(";")]
        r["eq"] = float(np.mean(r["blocks"]))
        r["post"] = r["blocks"][3]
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
    return dict(
        mean=m,
        seed_ci_z=[pm - 1.96 * se_seed, pm + 1.96 * se_seed],
        seed_ci_t39=[pm - T_CRIT_39 * se_seed, pm + T_CRIT_39 * se_seed],
        row_ci=[m - 1.96 * se_row, m + 1.96 * se_row],
        wins=int((ds > 0).sum()),
        n=int(len(ds)),
        seed_wins=int((ps > 0).sum()),
        n_seeds=int(len(ps)),
    )


def eval_falsifiers(idx, rows, arm):
    # Paired deltas
    d_all_twin = paired_delta(idx, arm, "adaptive_floor1", B["all"])
    d_tanh_twin = paired_delta(idx, arm, "adaptive_floor1", B["all"], cls="tanh")
    d_lin_twin = paired_delta(idx, arm, "adaptive_floor1", B["all"], cls="linear_ssm")
    d_stat_twin = paired_delta(idx, arm, "adaptive_floor1", B["stat"])
    d_b3_twin = paired_delta(idx, arm, "adaptive_floor1", B["B3"])
    d_b4_twin = paired_delta(idx, arm, "adaptive_floor1", B["B4"])
    d_post_twin = paired_delta(idx, arm, "adaptive_floor1", B["stress"], metric="post")

    d_all_sel = paired_delta(idx, arm, "selective_bare", B["all"])
    d_eq_stress_sel = paired_delta(idx, arm, "selective_bare", B["stress"], metric="eq")

    # 4-cell comparison vs selective_bare
    cells_vs_sel = {}
    cell_wins_sel = 0
    for c, reg in CELLS_4:
        dc = paired_delta(idx, arm, "selective_bare", B[reg], cls=c)
        cells_vs_sel[f"{c}/{reg}"] = dc
        if dc["mean"] > 0.0:
            cell_wins_sel += 1

    # Compute & update rates
    arm_all = [r for r in rows if r["mode"] == arm]
    twin_all = [r for r in rows if r["mode"] == "adaptive_floor1"]
    sel_all = [r for r in rows if r["mode"] == "selective_bare"]

    arm_stress = [r for r in arm_all if r["bench"] in B["stress"]]
    twin_stress = [r for r in twin_all if r["bench"] in B["stress"]]
    sel_stress = [r for r in sel_all if r["bench"] in B["stress"]]

    mac_all_ratio = float(np.mean([r["mac_step"] for r in arm_all]) / np.mean([r["mac_step"] for r in twin_all]))
    upd_all = float(np.mean([r["update_rate"] for r in arm_all]))
    mac_stress_ratio = float(np.mean([r["mac_step"] for r in arm_stress]) / np.mean([r["mac_step"] for r in twin_stress]))
    mac_stress_vs_sel = float(np.mean([r["mac_step"] for r in arm_stress]) / np.mean([r["mac_step"] for r in sel_stress]))
    upd_stress = float(np.mean([r["update_rate"] for r in arm_stress]))

    # B3 per-block update rates
    arm_b3 = [r for r in arm_all if r["bench"] == "B3_amplitude_drift"]
    b3_block_rates = [float(np.mean([r["brates"][i] for r in arm_b3])) for i in range(4)]
    b3_rate_oob = any((br < 0.02 or br > 0.80) for br in b3_block_rates)

    # Adaptation engagement on stress update steps
    stress_r_upd_vals = [r["mean_R_upd"] for r in arm_stress if not math.isnan(r["mean_R_upd"])]
    zero_upd_stress_rows = sum(1 for r in arm_stress if math.isnan(r["mean_R_upd"]))
    mean_r_upd_stress = float(np.mean(stress_r_upd_vals)) if stress_r_upd_vals else float("nan")
    mean_r_all_stress = float(np.mean([r["mean_R_all"] for r in arm_stress]))

    falsifiers = {
        "S1_all_vs_twin": dict(
            triggered=bool(d_all_twin["mean"] < -0.02),
            value=d_all_twin["mean"],
            bar=">= -0.02",
            seed_ci_t39=d_all_twin["seed_ci_t39"],
        ),
        "S2_compute_and_stress_match": dict(
            triggered=bool(
                (mac_all_ratio > 0.40)
                or (upd_all > 0.40)
                or (mac_stress_ratio > 0.40)
                or (mac_stress_vs_sel > 1.15)
            ),
            mac_all_ratio=mac_all_ratio,
            upd_all=upd_all,
            mac_stress_ratio=mac_stress_ratio,
            upd_stress=upd_stress,
            mac_stress_vs_sel=mac_stress_vs_sel,
            bar="pooled MAC<=0.40, upd<=0.40, stress MAC<=0.40, stress MAC<=1.15x sel",
        ),
        "S3_redundant_vs_selective": dict(
            triggered=bool((d_all_sel["mean"] <= 0.005) or (cell_wins_sel < 3)),
            delta_all=d_all_sel["mean"],
            seed_ci_t39=d_all_sel["seed_ci_t39"],
            cell_wins_4=cell_wins_sel,
            cells={k: round(v["mean"], 4) for k, v in cells_vs_sel.items()},
            bar="delta_all > +0.005 AND >= 3/4 cells",
        ),
        "S4_cross_class": dict(
            triggered=bool((d_tanh_twin["mean"] < -0.02) or (d_lin_twin["mean"] < -0.02)),
            tanh_delta=d_tanh_twin["mean"],
            linear_delta=d_lin_twin["mean"],
            bar="both >= -0.02",
        ),
        "S5_stationary_vs_twin": dict(
            triggered=bool(d_stat_twin["mean"] < -0.02),
            value=d_stat_twin["mean"],
            seed_ci_t39=d_stat_twin["seed_ci_t39"],
            bar=">= -0.02",
        ),
        "S6_stress_eq_and_postshock": dict(
            triggered=bool((d_eq_stress_sel["mean"] <= 0.0) or (d_post_twin["mean"] < -0.05)),
            eq_stress_vs_sel=d_eq_stress_sel["mean"],
            post_vs_twin=d_post_twin["mean"],
            bar="eq_stress > sel AND post_vs_twin >= -0.05",
        ),
        "S7_heavytail_B4": dict(
            triggered=bool(d_b4_twin["mean"] < -0.05),
            value=d_b4_twin["mean"],
            seed_ci_t39=d_b4_twin["seed_ci_t39"],
            bar=">= -0.05",
        ),
        "S8_amplitude_drift_B3": dict(
            triggered=bool((d_b3_twin["mean"] < -0.05) or b3_rate_oob),
            b3_delta_vs_twin=d_b3_twin["mean"],
            b3_block_rates=b3_block_rates,
            b3_rate_oob=b3_rate_oob,
            bar="B3 delta >= -0.05 AND all B3 block rates in [0.02, 0.80]",
        ),
        "S9_adaptation_engaged": dict(
            triggered=bool(math.isnan(mean_r_upd_stress) or (mean_r_upd_stress <= 1.05)),
            mean_R_upd_stress=mean_r_upd_stress,
            mean_R_all_stress=mean_r_all_stress,
            zero_upd_stress_rows=zero_upd_stress_rows,
            bar="mean_R_upd_stress > 1.05",
        ),
    }
    triggered_list = [k for k, v in falsifiers.items() if v["triggered"]]
    return dict(
        arm=arm,
        passed_all=len(triggered_list) == 0,
        triggered=triggered_list,
        falsifiers=falsifiers,
    )


def make_plot(means, block_rates_b3, cell_means):
    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    fig.suptitle(
        "PF-J11: Matched-Substrate Gated Floor-1 Adaptive Kalman (N=80, tanh + linear_ssm, 40 fresh seeds)\n"
        "Protocol 0581fac | MAC proxy (100% error supervision) | Secondary EWMA arm firewalled",
        fontsize=11,
        fontweight="bold",
    )

    colors = {
        "gated_floor1": "#d62728",
        "adaptive_floor1": "#1f77b4",
        "adaptive_kalman": "#2ca02c",
        "selective_bare": "#ff7f0e",
        "continuous_control": "#9467bd",
        "fixed_kalman": "#7f7f7f",
        "gated_floor1_ewma": "#17becf",
    }
    labels = {
        "gated_floor1": "gated_floor1 (PRIMARY)",
        "adaptive_floor1": "adaptive_floor1 (twin)",
        "adaptive_kalman": "adaptive_kalman (ceiling)",
        "selective_bare": "selective_bare (niche)",
        "continuous_control": "continuous_control (twin)",
        "fixed_kalman": "fixed_kalman (anchor)",
        "gated_floor1_ewma": "gated_floor1_ewma (SEC)",
    }

    # Panel 1: Accuracy vs MAC Pareto (All-bench pooled R2 vs MAC/step)
    ax = axes[0, 0]
    offsets = {
        "gated_floor1": (8, 4),
        "selective_bare": (8, 5),
        "gated_floor1_ewma": (8, -11),
        "adaptive_floor1": (-72, 4),
        "adaptive_kalman": (-72, -12),
        "fixed_kalman": (-76, -3),
        "continuous_control": (-64, 4),
    }
    short_names = {
        "gated_floor1": "gated_floor1 (PRI)",
        "selective_bare": "selective_bare",
        "gated_floor1_ewma": "gated_floor1_ewma (SEC)",
        "adaptive_floor1": "adaptive_floor1",
        "adaptive_kalman": "adaptive_kalman",
        "fixed_kalman": "fixed_kalman",
        "continuous_control": "continuous_ctrl",
    }
    for m in ARMS:
        x = means[f"{m}/pooled"]["mac"]
        y = means[f"{m}/pooled"]["r2"]
        marker = "*" if m == "gated_floor1" else ("D" if m == "gated_floor1_ewma" else "o")
        ms = 150 if m == "gated_floor1" else 75
        ax.scatter(x, y, c=colors[m], s=ms, marker=marker, label=labels[m], zorder=4)
        ax.annotate(short_names[m], (x, y), textcoords="offset points", xytext=offsets[m], fontsize=7.8)
    ax.set_xlim(3200, 14600)
    ax.set_ylim(0.358, 0.421)
    ax.set_xlabel("Mean MAC / step (all-bench pooled)")
    ax.set_ylabel("All-bench Pooled R² (B1–B5)")
    ax.set_title("A. All-Bench Accuracy vs Compute (MAC proxy)")
    ax.grid(True, alpha=0.3)

    # Panel 2: Regime Breakdown (Stationary, Pooled Stress, Equal-Block Stress, Post-Shock, B4)
    ax = axes[0, 1]
    regimes = ["stat_r2", "stress_r2", "stress_eq", "stress_post", "b4_r2"]
    rlabels = ["Stationary\n(B1+B2)", "Pooled Stress\n(B3+B5)", "Eq-Block Stress\n(B3+B5)", "Post-Shock\n(B3+B5 blk4)", "Heavy-Tail\n(B4)"]
    x_pos = np.arange(len(regimes))
    width = 0.115
    for i, m in enumerate(ARMS):
        vals = [means[f"{m}/pooled"][rk] for rk in regimes]
        ax.bar(x_pos + (i - 3) * width, vals, width, label=labels[m], color=colors[m], alpha=0.9)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(rlabels, fontsize=8)
    ax.set_ylabel("Mean R²")
    ax.set_ylim(0.0, 0.72)
    ax.set_title("B. Regime & Recovery Breakdown (Pooled Across Classes)")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=6.8, ncol=2, loc="upper right", framealpha=0.92)

    # Panel 3: 4 (class x regime) Cells (per-cell >= 3/4 rule)
    ax = axes[1, 0]
    c_keys = [f"{c}/{reg}" for c, reg in CELLS_4]
    c_labels = ["tanh\nStat", "tanh\nStress", "linear_ssm\nStat", "linear_ssm\nStress"]
    x_pos = np.arange(len(c_keys))
    for i, m in enumerate(ARMS):
        vals = [cell_means[f"{m}/{ck}"] for ck in c_keys]
        ax.bar(x_pos + (i - 3) * width, vals, width, color=colors[m], alpha=0.9)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(c_labels, fontsize=8.5)
    ax.set_ylabel("Mean Pooled R²")
    ax.set_title("C. 4 (Class × Regime) Cells (Per-Cell ≥3/4 Rule)")
    ax.grid(True, axis="y", alpha=0.3)

    # Panel 4: B3 Amplitude Drift Per-Block Update Rates (S8 freeze/flood check)
    ax = axes[1, 1]
    bx = np.arange(4)
    gated_arms = ["gated_floor1", "selective_bare", "gated_floor1_ewma"]
    for m in gated_arms:
        ax.plot(bx, [100.0 * v for v in block_rates_b3[m]], marker="o", linewidth=2, color=colors[m], label=labels[m])
    ax.axhline(2.0, color="black", linestyle="--", linewidth=1, alpha=0.6, label="S8 bounds (2% / 80%)")
    ax.axhline(80.0, color="black", linestyle="--", linewidth=1, alpha=0.6)
    ax.axhline(25.0, color="gray", linestyle=":", linewidth=1, alpha=0.6, label="Cal target (25%)")
    ax.set_xticks(bx)
    ax.set_xticklabels(["Blk 1\n(×1.0)", "Blk 2\n(×0.25)", "Blk 3\n(×4.0)", "Blk 4\n(×1.0)"])
    ax.set_ylabel("Update Rate (%)")
    ax.set_ylim(-2, 102)
    ax.set_title("D. B3 Amplitude-Drift Block Update Rates (S8 Check)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7.5, loc="upper left")

    plt.tight_layout(rect=[0, 0, 1, 0.93])
    out_path = os.path.join(RES, "pf_j11_plot.png")
    plt.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main():
    rows = load_rows()
    idx = {(r["seed"], r["bench"], r["cls"], r["mode"]): r for r in rows}

    # Means per arm x class/pooled
    means = {}
    for m in ARMS:
        for cls in ["tanh", "linear_ssm", "pooled"]:
            sel = [r for r in rows if r["mode"] == m and (cls == "pooled" or r["cls"] == cls)]
            sa = [r for r in sel if r["bench"] in B["stat"]]
            st = [r for r in sel if r["bench"] in B["stress"]]
            b3 = [r for r in sel if r["bench"] == "B3_amplitude_drift"]
            b4 = [r for r in sel if r["bench"] == "B4_heavytail"]
            b5 = [r for r in sel if r["bench"] == "B5_obsnoise_stress"]
            st_rupd = [r["mean_R_upd"] for r in st if not math.isnan(r["mean_R_upd"])]
            means[f"{m}/{cls}"] = dict(
                r2=float(np.mean([r["r2"] for r in sel])),
                eq=float(np.mean([r["eq"] for r in sel])),
                mac=float(np.mean([r["mac_step"] for r in sel])),
                upd=float(np.mean([r["update_rate"] for r in sel])),
                stat_r2=float(np.mean([r["r2"] for r in sa])),
                stat_mac=float(np.mean([r["mac_step"] for r in sa])),
                stat_upd=float(np.mean([r["update_rate"] for r in sa])),
                stress_r2=float(np.mean([r["r2"] for r in st])),
                stress_eq=float(np.mean([r["eq"] for r in st])),
                stress_post=float(np.mean([r["post"] for r in st])),
                stress_mac=float(np.mean([r["mac_step"] for r in st])),
                stress_upd=float(np.mean([r["update_rate"] for r in st])),
                stress_meanR_all=float(np.mean([r["mean_R_all"] for r in st])),
                stress_meanR_upd=float(np.mean(st_rupd)) if st_rupd else float("nan"),
                b3_r2=float(np.mean([r["r2"] for r in b3])),
                b4_r2=float(np.mean([r["r2"] for r in b4])),
                b5_r2=float(np.mean([r["r2"] for r in b5])),
                clip=float(np.mean([r["clip_frac"] for r in sel])),
            )

    # 4-cell means and per-cell rankings
    cell_means = {}
    cell_winners = {}
    for c, reg in CELLS_4:
        scores = {}
        for m in ARMS:
            sel = [r for r in rows if r["mode"] == m and r["cls"] == c and r["bench"] in B[reg]]
            val = float(np.mean([r["r2"] for r in sel]))
            cell_means[f"{m}/{c}/{reg}"] = val
            scores[m] = val
        best_arm = max(scores, key=scores.get)
        cell_winners[f"{c}/{reg}"] = dict(best=best_arm, best_r2=scores[best_arm], all=scores)

    # Count how many of the 4 cells each arm wins overall (for >=3/4 dominance rule)
    overall_cell_win_counts = {m: 0 for m in ARMS}
    for ck, info in cell_winners.items():
        overall_cell_win_counts[info["best"]] += 1

    # Paired deltas
    pairs = [
        ("gated_floor1", "adaptive_floor1"),
        ("gated_floor1", "selective_bare"),
        ("gated_floor1", "adaptive_kalman"),
        ("gated_floor1", "continuous_control"),
        ("gated_floor1_ewma", "adaptive_floor1"),
        ("gated_floor1_ewma", "selective_bare"),
        ("gated_floor1_ewma", "gated_floor1"),
        ("selective_bare", "continuous_control"),
        ("adaptive_floor1", "adaptive_kalman"),
        ("adaptive_floor1", "fixed_kalman"),
        ("adaptive_kalman", "fixed_kalman"),
    ]
    deltas = {}
    for a, b in pairs:
        d = {k: paired_delta(idx, a, b, v) for k, v in B.items()}
        d["all_tanh"] = paired_delta(idx, a, b, B["all"], cls="tanh")
        d["all_linear"] = paired_delta(idx, a, b, B["all"], cls="linear_ssm")
        d["stat_tanh"] = paired_delta(idx, a, b, B["stat"], cls="tanh")
        d["stat_linear"] = paired_delta(idx, a, b, B["stat"], cls="linear_ssm")
        d["stress_tanh"] = paired_delta(idx, a, b, B["stress"], cls="tanh")
        d["stress_linear"] = paired_delta(idx, a, b, B["stress"], cls="linear_ssm")
        d["all_eq"] = paired_delta(idx, a, b, B["all"], metric="eq")
        d["stress_eq"] = paired_delta(idx, a, b, B["stress"], metric="eq")
        d["stress_post"] = paired_delta(idx, a, b, B["stress"], metric="post")
        d["B3_post"] = paired_delta(idx, a, b, B["B3"], metric="post")
        d["B5_post"] = paired_delta(idx, a, b, B["B5"], metric="post")
        d["cell_wins_4"] = sum(
            1 for c, reg in CELLS_4 if paired_delta(idx, a, b, B[reg], cls=c)["mean"] > 0.0
        )
        deltas[f"{a}-{b}"] = d

    # Per-block R2, rates, and MACs
    block_r2 = {}
    block_rates = {}
    block_macs = {}
    for m in ARMS:
        for be in B["all"]:
            sel = [r for r in rows if r["mode"] == m and r["bench"] == be]
            block_r2[f"{m}/{be}"] = [float(np.mean([r["blocks"][i] for r in sel])) for i in range(4)]
            block_rates[f"{m}/{be}"] = [float(np.mean([r["brates"][i] for r in sel])) for i in range(4)]
            block_macs[f"{m}/{be}"] = [float(np.mean([r["bmacs"][i] for r in sel])) for i in range(4)]

    # Falsifier evaluations (PRIMARY = gated_floor1; FIREWALLED SECONDARY = gated_floor1_ewma)
    primary_eval = eval_falsifiers(idx, rows, "gated_floor1")
    secondary_ewma_eval = eval_falsifiers(idx, rows, "gated_floor1_ewma")

    # Control checks C1-C4
    c1 = dict(
        stress=deltas["selective_bare-continuous_control"]["stress"],
        stat=deltas["selective_bare-continuous_control"]["stat"],
        replicates_claude=bool(
            deltas["selective_bare-continuous_control"]["stress"]["mean"] < 0
            and deltas["selective_bare-continuous_control"]["stat"]["mean"] > 0
        ),
    )
    c2 = dict(
        gated_floor1_minus_twin={
            "all": deltas["gated_floor1-adaptive_floor1"]["all"]["mean"],
            "stat": deltas["gated_floor1-adaptive_floor1"]["stat"]["mean"],
            "stress": deltas["gated_floor1-adaptive_floor1"]["stress"]["mean"],
            "stress_eq": deltas["gated_floor1-adaptive_floor1"]["stress_eq"]["mean"],
            "B4": deltas["gated_floor1-adaptive_floor1"]["B4"]["mean"],
            "post": deltas["gated_floor1-adaptive_floor1"]["stress_post"]["mean"],
        },
        selective_minus_cont={
            "all": deltas["selective_bare-continuous_control"]["all"]["mean"],
            "stat": deltas["selective_bare-continuous_control"]["stat"]["mean"],
            "stress": deltas["selective_bare-continuous_control"]["stress"]["mean"],
            "stress_eq": deltas["selective_bare-continuous_control"]["stress_eq"]["mean"],
            "B4": deltas["selective_bare-continuous_control"]["B4"]["mean"],
            "post": deltas["selective_bare-continuous_control"]["stress_post"]["mean"],
        },
    )
    c3 = dict(
        floor1_minus_plain_stress=deltas["adaptive_floor1-adaptive_kalman"]["stress"],
        floor1_minus_plain_post=deltas["adaptive_floor1-adaptive_kalman"]["stress_post"],
        floor1_minus_fixed_stress=deltas["adaptive_floor1-fixed_kalman"]["stress"],
        plain_minus_fixed_stress=deltas["adaptive_kalman-fixed_kalman"]["stress"],
    )

    summary = dict(
        protocol_commit="0581fac4ea475499caa65a4815d743487cdc76eb",
        rows=len(rows),
        primary_verdict=primary_eval,
        secondary_ewma_firewalled=secondary_ewma_eval,
        controls=dict(C1_claude_replication=c1, C2_matched_2x2=c2, C3_pfj10_replication=c3),
        overall_cell_win_counts=overall_cell_win_counts,
        cell_winners=cell_winners,
        means=means,
        deltas=deltas,
        block_r2=block_r2,
        block_rates=block_rates,
        block_macs=block_macs,
    )
    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    b3_rates_plot = {m: block_rates[f"{m}/B3_amplitude_drift"] for m in ARMS}
    plot_path = make_plot(means, b3_rates_plot, cell_means)

    # Concise stdout report
    print("=== PF-J11 PRIMARY VERDICT (gated_floor1) ===")
    print("PASSED ALL:", primary_eval["passed_all"], "| TRIGGERED:", primary_eval["triggered"])
    for k, v in primary_eval["falsifiers"].items():
        print(f"  {k}: {'FAIL' if v['triggered'] else 'pass'} -> {v}")

    print("\n=== FIREWALLED SECONDARY (gated_floor1_ewma; CANNOT rescue primary) ===")
    print("PASSED ALL:", secondary_ewma_eval["passed_all"], "| TRIGGERED:", secondary_ewma_eval["triggered"])
    for k, v in secondary_ewma_eval["falsifiers"].items():
        print(f"  {k}: {'FAIL' if v['triggered'] else 'pass'} -> {v}")

    print("\n=== ARM MEANS (POOLED ACROSS CLASSES) ===")
    print(f"{'arm':20s} {'allR2':>7s} {'eqR2':>7s} {'statR2':>7s} {'strR2':>7s} {'strEq':>7s} {'post':>7s} {'B4':>7s} {'upd%':>6s} {'strUpd%':>7s} {'MAC':>7s} {'strMAC':>7s}")
    for m in ARMS:
        v = means[f"{m}/pooled"]
        print(
            f"{m:20s} {v['r2']:7.4f} {v['eq']:7.4f} {v['stat_r2']:7.4f} {v['stress_r2']:7.4f} "
            f"{v['stress_eq']:7.4f} {v['stress_post']:7.4f} {v['b4_r2']:7.4f} "
            f"{100*v['upd']:6.1f} {100*v['stress_upd']:7.1f} {v['mac']:7.0f} {v['stress_mac']:7.0f}"
        )

    print("\n=== 4-CELL WINNERS (per-cell >= 3/4 rule) ===")
    for ck, info in cell_winners.items():
        print(f"  {ck:18s}: best={info['best']} ({info['best_r2']:.4f})")
    print("  overall cell win counts:", overall_cell_win_counts)

    print("\n=== KEY PAIRED DELTAS (seed-clustered n=40 t39 CI) ===")
    for pair in [
        "gated_floor1-adaptive_floor1",
        "gated_floor1-selective_bare",
        "gated_floor1_ewma-adaptive_floor1",
        "gated_floor1_ewma-selective_bare",
        "gated_floor1_ewma-gated_floor1",
        "selective_bare-continuous_control",
        "adaptive_floor1-adaptive_kalman",
        "adaptive_floor1-fixed_kalman",
    ]:
        d = deltas[pair]
        print(
            f"  {pair:34s} | all={d['all']['mean']:+.4f} [{d['all']['seed_ci_t39'][0]:+.4f},{d['all']['seed_ci_t39'][1]:+.4f}] ({d['all']['seed_wins']}/40)"
            f" | stat={d['stat']['mean']:+.4f} | str={d['stress']['mean']:+.4f} | strEq={d['stress_eq']['mean']:+.4f}"
            f" | post={d['stress_post']['mean']:+.4f} | B4={d['B4']['mean']:+.4f} | cells={d['cell_wins_4']}/4"
        )
    print("\nPlot saved:", plot_path)


if __name__ == "__main__":
    main()
