"""PF-J12 analysis, primary T1-T8 falsifier audit (with per-cell floors),
firewalled diagnostics D1-D3, seed-clustered n=40 t_39 CIs, and plot.
Protocol commit: 8577243af7b5ad2c70a43b61868a8e621c11c726.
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

PROTOCOL_COMMIT = "8577243af7b5ad2c70a43b61868a8e621c11c726"
T_CRIT_39 = 2.0226909200367604  # two-sided 95% Student t-critical, df=39 (n=40 seeds)
SEEDS = list(range(3601, 3641))
CLASSES = ["tanh", "linear_ssm"]
ARMS = [
    "adaptive_floor1",
    "adaptive_kalman",
    "fixed_kalman",
    "selective_bare",
    "continuous_control",
    "cont_nlms",
]

B = {
    "stat": ["M1_var2_nl_mix", "M2_lorenz3d_forecast"],
    "stress": ["M3_var_aniso_amp", "M5_lorenz_aniso_noise"],
    "VAR": ["M1_var2_nl_mix", "M3_var_aniso_amp", "M4_var_heavytail"],
    "Lorenz": ["M2_lorenz3d_forecast", "M5_lorenz_aniso_noise"],
    "M1": ["M1_var2_nl_mix"],
    "M2": ["M2_lorenz3d_forecast"],
    "M3": ["M3_var_aniso_amp"],
    "M4": ["M4_var_heavytail"],
    "M5": ["M5_lorenz_aniso_noise"],
    "all": [
        "M1_var2_nl_mix",
        "M2_lorenz3d_forecast",
        "M3_var_aniso_amp",
        "M4_var_heavytail",
        "M5_lorenz_aniso_noise",
    ],
}

FAMILY_CELLS_4 = [
    ("tanh", "VAR"),
    ("tanh", "Lorenz"),
    ("linear_ssm", "VAR"),
    ("linear_ssm", "Lorenz"),
]
STRESS_CELLS_4 = [
    ("tanh", "M3"),
    ("tanh", "M5"),
    ("linear_ssm", "M3"),
    ("linear_ssm", "M5"),
]
STAT_CELLS_4 = [
    ("tanh", "M1"),
    ("tanh", "M2"),
    ("linear_ssm", "M1"),
    ("linear_ssm", "M2"),
]


def load_rows():
    rows = list(csv.DictReader(open(os.path.join(RES, "trials.csv"))))
    for r in rows:
        for k in ("r2", "r2_vec", "update_rate", "mac_step", "mean_R", "clip_frac"):
            r[k] = float(r[k])
        r["seed"] = int(r["seed"])
        r["overhead"] = int(r["overhead"])
        r["nnz_W"] = int(r["nnz_W"])
        r["memory_floats"] = int(r["memory_floats"])
        r["blocks"] = [float(x) for x in r["block_r2"].split(";")]
        r["brates"] = [float(x) for x in r["block_rates"].split(";")]
        r["bmacs"] = [float(x) for x in r["block_macs"].split(";")]
        r["ch"] = [float(x) for x in r["ch_r2"].split(";")]
        r["blk2_ch"] = [float(x) for x in r["blk2_ch_r2"].split(";")]
        r["blk3_ch"] = [float(x) for x in r["blk3_ch_r2"].split(";")]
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


def eval_kalman_rubric(idx, rows, arm):
    # Stress vs fixed_kalman
    d_str_fix = paired_delta(idx, arm, "fixed_kalman", B["stress"])
    d_str_fix_tanh = paired_delta(idx, arm, "fixed_kalman", B["stress"], cls="tanh")
    d_str_fix_lin = paired_delta(idx, arm, "fixed_kalman", B["stress"], cls="linear_ssm")

    stress_cells_fix_pool = {}
    stress_cells_fix_eq = {}
    stress_cells_fix_post = {}
    for c, bk in STRESS_CELLS_4:
        stress_cells_fix_pool[f"{c}/{bk}"] = paired_delta(idx, arm, "fixed_kalman", B[bk], cls=c, metric="r2")
        stress_cells_fix_eq[f"{c}/{bk}"] = paired_delta(idx, arm, "fixed_kalman", B[bk], cls=c, metric="eq")
        stress_cells_fix_post[f"{c}/{bk}"] = paired_delta(idx, arm, "fixed_kalman", B[bk], cls=c, metric="post")

    wins_str_fix_pool = sum(1 for v in stress_cells_fix_pool.values() if v["mean"] > 0.0)
    wins_str_fix_eq = sum(1 for v in stress_cells_fix_eq.values() if v["mean"] > 0.0)
    wins_post_fix = sum(1 for v in stress_cells_fix_post.values() if v["mean"] > 0.0)
    min_str_cell_fix = min(v["mean"] for v in stress_cells_fix_pool.values())

    # Stationary vs fixed_kalman
    d_stat_fix = paired_delta(idx, arm, "fixed_kalman", B["stat"])
    stat_cells_fix = {
        f"{c}/{bk}": paired_delta(idx, arm, "fixed_kalman", B[bk], cls=c)
        for c, bk in STAT_CELLS_4
    }
    min_stat_cell_fix = min(v["mean"] for v in stat_cells_fix.values())

    # M4 heavy-tail vs fixed_kalman
    d_m4_fix = paired_delta(idx, arm, "fixed_kalman", B["M4"])
    d_m4_fix_tanh = paired_delta(idx, arm, "fixed_kalman", B["M4"], cls="tanh")
    d_m4_fix_lin = paired_delta(idx, arm, "fixed_kalman", B["M4"], cls="linear_ssm")

    # Post-shock pooled vs fixed_kalman
    d_post_fix = paired_delta(idx, arm, "fixed_kalman", B["stress"], metric="post")

    # T6 hard falsifier vs continuous_control
    fam_cells_cont = {
        f"{c}/{fam}": paired_delta(idx, arm, "continuous_control", B[fam], cls=c)
        for c, fam in FAMILY_CELLS_4
    }
    wins_fam_cont = sum(1 for v in fam_cells_cont.values() if v["mean"] > 0.0)

    stress_eq_cells_cont = {
        f"{c}/{bk}": paired_delta(idx, arm, "continuous_control", B[bk], cls=c, metric="eq")
        for c, bk in STRESS_CELLS_4
    }
    wins_str_eq_cont = sum(1 for v in stress_eq_cells_cont.values() if v["mean"] > 0.0)

    # T7 vs adaptive_kalman (meaningful for adaptive_floor1; trivial for adaptive_kalman)
    d_str_plain = paired_delta(idx, arm, "adaptive_kalman", B["stress"])
    d_eq_plain = paired_delta(idx, arm, "adaptive_kalman", B["stress"], metric="eq")
    d_post_plain = paired_delta(idx, arm, "adaptive_kalman", B["stress"], metric="post")

    # T8 adaptation engagement (pooled + per-cell floor)
    arm_stress = [r for r in rows if r["mode"] == arm and r["bench"] in B["stress"]]
    mean_r_stress = float(np.mean([r["mean_R"] for r in arm_stress]))
    mean_r_cells = {}
    for c, bk in STRESS_CELLS_4:
        sub = [r for r in rows if r["mode"] == arm and r["cls"] == c and r["bench"] in B[bk]]
        mean_r_cells[f"{c}/{bk}"] = float(np.mean([r["mean_R"] for r in sub]))
    min_r_cell = min(mean_r_cells.values())

    falsifiers = {
        "T1_stress_rescue_and_cell_floor": dict(
            triggered=bool((d_str_fix["mean"] < 0.02) or (min_str_cell_fix < 0.0)),
            pooled_delta=d_str_fix["mean"],
            seed_ci_t39=d_str_fix["seed_ci_t39"],
            min_stress_cell=min_str_cell_fix,
            cells={k: round(v["mean"], 4) for k, v in stress_cells_fix_pool.items()},
            bar="pooled >= +0.02 AND all 4 stress cells >= 0.0",
        ),
        "T2_cross_class_and_3of4_stress_cells": dict(
            triggered=bool(
                (wins_str_fix_pool < 3)
                or (wins_str_fix_eq < 3)
                or (d_str_fix_tanh["mean"] <= 0.0)
                or (d_str_fix_lin["mean"] <= 0.0)
            ),
            wins_pool_4=wins_str_fix_pool,
            wins_eq_4=wins_str_fix_eq,
            tanh_stress=d_str_fix_tanh["mean"],
            linear_stress=d_str_fix_lin["mean"],
            eq_cells={k: round(v["mean"], 4) for k, v in stress_cells_fix_eq.items()},
            bar=">= 3/4 pool & eq stress cells AND both classes > 0",
        ),
        "T3_stationary_safety_and_cell_floor": dict(
            triggered=bool((d_stat_fix["mean"] < -0.01) or (min_stat_cell_fix < -0.02)),
            pooled_delta=d_stat_fix["mean"],
            seed_ci_t39=d_stat_fix["seed_ci_t39"],
            min_stat_cell=min_stat_cell_fix,
            cells={k: round(v["mean"], 4) for k, v in stat_cells_fix.items()},
            bar="pooled >= -0.01 AND all 4 stat cells >= -0.02",
        ),
        "T4_heavytail_M4_and_class_floor": dict(
            triggered=bool(
                (d_m4_fix["mean"] < -0.05)
                or (d_m4_fix_tanh["mean"] < -0.05)
                or (d_m4_fix_lin["mean"] < -0.05)
            ),
            pooled_delta=d_m4_fix["mean"],
            tanh_delta=d_m4_fix_tanh["mean"],
            linear_delta=d_m4_fix_lin["mean"],
            seed_ci_t39=d_m4_fix["seed_ci_t39"],
            bar="pooled, tanh, linear all >= -0.05",
        ),
        "T5_postshock_and_cell_floor": dict(
            triggered=bool((d_post_fix["mean"] <= 0.0) or (wins_post_fix < 3)),
            pooled_post=d_post_fix["mean"],
            seed_ci_t39=d_post_fix["seed_ci_t39"],
            wins_post_4=wins_post_fix,
            cells={k: round(v["mean"], 4) for k, v in stress_cells_fix_post.items()},
            bar="pooled post > 0 AND >= 3/4 post-shock cells",
        ),
        "T6_hard_vs_continuous_control": dict(
            triggered=bool((wins_fam_cont < 3) or (wins_str_eq_cont < 3)),
            wins_family_4=wins_fam_cont,
            family_cells={k: round(v["mean"], 4) for k, v in fam_cells_cont.items()},
            wins_stress_eq_4=wins_str_eq_cont,
            stress_eq_cells={k: round(v["mean"], 4) for k, v in stress_eq_cells_cont.items()},
            bar=">= 3/4 family cells AND >= 3/4 stress eq-block cells vs continuous_control",
        ),
        "T7_floor1_vs_plain_adaptive": dict(
            triggered=bool(
                (d_str_plain["mean"] <= 0.0)
                and (d_eq_plain["mean"] <= 0.0)
                and (d_post_plain["mean"] <= 0.0)
            ),
            stress_pool=d_str_plain["mean"],
            stress_eq=d_eq_plain["mean"],
            stress_post=d_post_plain["mean"],
            bar="must beat plain adaptive on at least one of pool/eq/post stress",
        ),
        "T8_adaptation_engaged_and_cell_floor": dict(
            triggered=bool((mean_r_stress <= 1.05) or (min_r_cell <= 1.05)),
            mean_R_stress=mean_r_stress,
            min_R_cell=min_r_cell,
            cells={k: round(v, 3) for k, v in mean_r_cells.items()},
            bar="pooled AND all 4 stress cells mean_R > 1.05",
        ),
    }
    triggered = [k for k, v in falsifiers.items() if v["triggered"]]
    return dict(arm=arm, passed_all=(len(triggered) == 0), triggered=triggered, falsifiers=falsifiers)


def make_plot(means, fam_cell_means, stress_eq_cell_means, m3_rates_sel, blk3_ch_m5):
    fig, axes = plt.subplots(2, 2, figsize=(13.2, 9.2))
    fig.suptitle(
        "PF-J12: 3D MIMO Non-Delay Benchmark (tanh + linear_ssm × VAR/Lorenz, 40 fresh seeds)\n"
        "Protocol 8577243 | MAC proxy (100% vector error supervision) | D1–D3 firewalled diagnostics",
        fontsize=11,
        fontweight="bold",
    )

    colors = {
        "adaptive_floor1": "#1f77b4",
        "adaptive_kalman": "#2ca02c",
        "fixed_kalman": "#7f7f7f",
        "selective_bare": "#ff7f0e",
        "continuous_control": "#9467bd",
        "cont_nlms": "#d62728",
    }
    labels = {
        "adaptive_floor1": "adaptive_floor1 (PRI)",
        "adaptive_kalman": "adaptive_kalman (plain)",
        "fixed_kalman": "fixed_kalman (anchor)",
        "selective_bare": "selective_bare (D1)",
        "continuous_control": "continuous_control (twin)",
        "cont_nlms": "cont_nlms (D2)",
    }

    # Panel A: 4 (class x family) Cells (tanh/linear x VAR/Lorenz)
    ax = axes[0, 0]
    c_keys = [f"{c}/{fam}" for c, fam in FAMILY_CELLS_4]
    c_labels = ["tanh\nVAR", "tanh\nLorenz", "linear_ssm\nVAR", "linear_ssm\nLorenz"]
    x_pos = np.arange(len(c_keys))
    width = 0.13
    for i, m in enumerate(ARMS):
        vals = [fam_cell_means[f"{m}/{ck}"] for ck in c_keys]
        ax.bar(x_pos + (i - 2.5) * width, vals, width, label=labels[m], color=colors[m], alpha=0.92)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(c_labels, fontsize=8.5)
    ax.set_ylabel("Mean Channel R² (All-Bench)")
    ax.set_title("A. 4 Primary Family Cells (tanh/linear × VAR/Lorenz)")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=7.0, ncol=2, loc="lower right", framealpha=0.92)

    # Panel B: 4 Stress Cells Equal-Block R² (T2 & T6 Hard Check)
    ax = axes[0, 1]
    s_keys = [f"{c}/{bk}" for c, bk in STRESS_CELLS_4]
    s_labels = ["tanh\nM3 (VAR amp)", "tanh\nM5 (Lor noise)", "linear_ssm\nM3 (VAR amp)", "linear_ssm\nM5 (Lor noise)"]
    x_pos = np.arange(len(s_keys))
    for i, m in enumerate(ARMS):
        vals = [stress_eq_cell_means[f"{m}/{sk}"] for sk in s_keys]
        ax.bar(x_pos + (i - 2.5) * width, vals, width, color=colors[m], alpha=0.92)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(s_labels, fontsize=8.0)
    ax.set_ylabel("Equal-Block Mean Channel R²")
    ax.set_title("B. 4 Stress Cells Equal-Block R² (T2 / T6 Hard Bar)")
    ax.grid(True, axis="y", alpha=0.3)

    # Panel C: All-Bench Accuracy vs MIMO MAC/step
    ax = axes[1, 0]
    offsets = {
        "adaptive_floor1": (-98, 7),
        "adaptive_kalman": (-102, -5),
        "fixed_kalman": (-86, -14),
        "continuous_control": (-88, 6),
        "selective_bare": (10, 4),
        "cont_nlms": (10, 4),
    }
    short_names = {
        "adaptive_floor1": "adaptive_floor1 (PRI)",
        "adaptive_kalman": "adaptive_kalman",
        "fixed_kalman": "fixed_kalman",
        "continuous_control": "continuous_ctrl",
        "selective_bare": "selective_bare",
        "cont_nlms": "cont_nlms (D2)",
    }
    for m in ARMS:
        x = means[f"{m}/pooled"]["mac"]
        y = means[f"{m}/pooled"]["r2"]
        marker = "*" if m == "adaptive_floor1" else "o"
        ms = 170 if m == "adaptive_floor1" else 80
        ax.scatter(x, y, c=colors[m], s=ms, marker=marker, zorder=4)
        ax.annotate(short_names[m], (x, y), textcoords="offset points", xytext=offsets[m], fontsize=7.8)
    ax.set_xlim(500, 15400)
    ax.set_ylim(0.585, 0.862)
    ax.set_xlabel("Mean MIMO MAC / step (all-bench pooled)")
    ax.set_ylabel("All-Bench Mean Channel R² (M1–M5)")
    ax.set_title("C. All-Bench Accuracy vs MIMO Compute (MAC proxy)")
    ax.grid(True, alpha=0.3)

    # Panel D: Anisotropic Shock Channel R² on M5 Block 3 (sigma=[3.0, 0.5, 0.0])
    ax = axes[1, 1]
    ch_x = np.arange(3)
    for i, m in enumerate(ARMS):
        vals = blk3_ch_m5[m]
        ax.bar(ch_x + (i - 2.5) * width, vals, width, color=colors[m], alpha=0.92)
    ax.set_xticks(ch_x)
    ax.set_xticklabels(["ch0\n(σ = 3.0 shock)", "ch1\n(σ = 0.5 mild)", "ch2\n(σ = 0.0 clean)"])
    ax.set_ylabel("Block-3 Per-Channel R² (M5)")
    ax.set_title("D. Anisotropic Noise Shock per Channel (M5 Blk 3, D3)")
    ax.grid(True, axis="y", alpha=0.3)

    plt.tight_layout(rect=[0, 0, 1, 0.93])
    out_path = os.path.join(RES, "pf_j12_plot.png")
    plt.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main():
    rows = load_rows()
    idx = {(r["seed"], r["bench"], r["cls"], r["mode"]): r for r in rows}

    means = {}
    for m in ARMS:
        for cls in ["tanh", "linear_ssm", "pooled"]:
            sel = [r for r in rows if r["mode"] == m and (cls == "pooled" or r["cls"] == cls)]
            sa = [r for r in sel if r["bench"] in B["stat"]]
            st = [r for r in sel if r["bench"] in B["stress"]]
            var_s = [r for r in sel if r["bench"] in B["VAR"]]
            lor_s = [r for r in sel if r["bench"] in B["Lorenz"]]
            m3 = [r for r in sel if r["bench"] == "M3_var_aniso_amp"]
            m4 = [r for r in sel if r["bench"] == "M4_var_heavytail"]
            m5 = [r for r in sel if r["bench"] == "M5_lorenz_aniso_noise"]
            means[f"{m}/{cls}"] = dict(
                r2=float(np.mean([r["r2"] for r in sel])),
                r2_vec=float(np.mean([r["r2_vec"] for r in sel])),
                eq=float(np.mean([r["eq"] for r in sel])),
                mac=float(np.mean([r["mac_step"] for r in sel])),
                upd=float(np.mean([r["update_rate"] for r in sel])),
                stat_r2=float(np.mean([r["r2"] for r in sa])),
                stress_r2=float(np.mean([r["r2"] for r in st])),
                stress_eq=float(np.mean([r["eq"] for r in st])),
                stress_post=float(np.mean([r["post"] for r in st])),
                stress_mac=float(np.mean([r["mac_step"] for r in st])),
                stress_upd=float(np.mean([r["update_rate"] for r in st])),
                stress_meanR=float(np.mean([r["mean_R"] for r in st])),
                var_r2=float(np.mean([r["r2"] for r in var_s])),
                lorenz_r2=float(np.mean([r["r2"] for r in lor_s])),
                m3_r2=float(np.mean([r["r2"] for r in m3])),
                m4_r2=float(np.mean([r["r2"] for r in m4])),
                m5_r2=float(np.mean([r["r2"] for r in m5])),
                clip=float(np.mean([r["clip_frac"] for r in sel])),
            )

    # 4 family cells, 4 stress cells (pool & eq & post), 4 stat cells, 10 (class x bench) cells
    fam_cell_means = {}
    fam_cell_winners = {}
    for c, fam in FAMILY_CELLS_4:
        scores = {}
        for m in ARMS:
            sub = [r for r in rows if r["mode"] == m and r["cls"] == c and r["bench"] in B[fam]]
            v = float(np.mean([r["r2"] for r in sub]))
            fam_cell_means[f"{m}/{c}/{fam}"] = v
            scores[m] = v
        best_arm = max(scores, key=scores.get)
        fam_cell_winners[f"{c}/{fam}"] = dict(best=best_arm, best_r2=scores[best_arm], all=scores)

    stress_eq_cell_means = {}
    stress_pool_winners = {}
    stress_eq_winners = {}
    stress_post_winners = {}
    for c, bk in STRESS_CELLS_4:
        sp, se, spo = {}, {}, {}
        for m in ARMS:
            sub = [r for r in rows if r["mode"] == m and r["cls"] == c and r["bench"] in B[bk]]
            sp[m] = float(np.mean([r["r2"] for r in sub]))
            se[m] = float(np.mean([r["eq"] for r in sub]))
            spo[m] = float(np.mean([r["post"] for r in sub]))
            stress_eq_cell_means[f"{m}/{c}/{bk}"] = se[m]
        stress_pool_winners[f"{c}/{bk}"] = dict(best=max(sp, key=sp.get), all=sp)
        stress_eq_winners[f"{c}/{bk}"] = dict(best=max(se, key=se.get), all=se)
        stress_post_winners[f"{c}/{bk}"] = dict(best=max(spo, key=spo.get), all=spo)

    overall_fam_wins = {m: sum(1 for w in fam_cell_winners.values() if w["best"] == m) for m in ARMS}
    overall_str_pool_wins = {m: sum(1 for w in stress_pool_winners.values() if w["best"] == m) for m in ARMS}
    overall_str_eq_wins = {m: sum(1 for w in stress_eq_winners.values() if w["best"] == m) for m in ARMS}
    overall_str_post_wins = {m: sum(1 for w in stress_post_winners.values() if w["best"] == m) for m in ARMS}

    # Primary T1-T8 audit on adaptive_floor1; diagnostic D2 rubric on adaptive_kalman
    primary_eval = eval_kalman_rubric(idx, rows, "adaptive_floor1")
    plain_diag_eval = eval_kalman_rubric(idx, rows, "adaptive_kalman")

    # Paired deltas
    pairs = [
        ("adaptive_floor1", "fixed_kalman"),
        ("adaptive_floor1", "adaptive_kalman"),
        ("adaptive_floor1", "continuous_control"),
        ("adaptive_floor1", "selective_bare"),
        ("adaptive_kalman", "fixed_kalman"),
        ("adaptive_kalman", "continuous_control"),
        ("selective_bare", "continuous_control"),
        ("cont_nlms", "adaptive_floor1"),
        ("cont_nlms", "selective_bare"),
    ]
    deltas = {}
    for a, b in pairs:
        d = {k: paired_delta(idx, a, b, v) for k, v in B.items()}
        for c in CLASSES:
            d[f"all_{c}"] = paired_delta(idx, a, b, B["all"], cls=c)
            d[f"stat_{c}"] = paired_delta(idx, a, b, B["stat"], cls=c)
            d[f"stress_{c}"] = paired_delta(idx, a, b, B["stress"], cls=c)
            d[f"stress_eq_{c}"] = paired_delta(idx, a, b, B["stress"], cls=c, metric="eq")
            d[f"M4_{c}"] = paired_delta(idx, a, b, B["M4"], cls=c)
        d["all_eq"] = paired_delta(idx, a, b, B["all"], metric="eq")
        d["stress_eq"] = paired_delta(idx, a, b, B["stress"], metric="eq")
        d["stress_post"] = paired_delta(idx, a, b, B["stress"], metric="post")
        d["fam_wins_4"] = sum(
            1 for c, fam in FAMILY_CELLS_4 if paired_delta(idx, a, b, B[fam], cls=c)["mean"] > 0.0
        )
        d["stress_pool_wins_4"] = sum(
            1 for c, bk in STRESS_CELLS_4 if paired_delta(idx, a, b, B[bk], cls=c)["mean"] > 0.0
        )
        d["stress_eq_wins_4"] = sum(
            1 for c, bk in STRESS_CELLS_4 if paired_delta(idx, a, b, B[bk], cls=c, metric="eq")["mean"] > 0.0
        )
        deltas[f"{a}-{b}"] = d

    # Per-block & per-channel diagnostics
    block_r2 = {}
    block_rates = {}
    block_macs = {}
    blk2_ch = {}
    blk3_ch = {}
    for m in ARMS:
        for be in B["all"]:
            sub = [r for r in rows if r["mode"] == m and r["bench"] == be]
            block_r2[f"{m}/{be}"] = [float(np.mean([r["blocks"][i] for r in sub])) for i in range(4)]
            block_rates[f"{m}/{be}"] = [float(np.mean([r["brates"][i] for r in sub])) for i in range(4)]
            block_macs[f"{m}/{be}"] = [float(np.mean([r["bmacs"][i] for r in sub])) for i in range(4)]
            blk2_ch[f"{m}/{be}"] = [float(np.mean([r["blk2_ch"][d] for r in sub])) for d in range(3)]
            blk3_ch[f"{m}/{be}"] = [float(np.mean([r["blk3_ch"][d] for r in sub])) for d in range(3)]

    # D1-D3 firewalled diagnostics
    d1 = dict(
        selective_minus_continuous=dict(
            all=deltas["selective_bare-continuous_control"]["all"],
            stat=deltas["selective_bare-continuous_control"]["stat"],
            stress=deltas["selective_bare-continuous_control"]["stress"],
            stress_eq=deltas["selective_bare-continuous_control"]["stress_eq"],
            stress_post=deltas["selective_bare-continuous_control"]["stress_post"],
            M4=deltas["selective_bare-continuous_control"]["M4"],
            fam_wins_4=deltas["selective_bare-continuous_control"]["fam_wins_4"],
        ),
        selective_M3_block_rates=block_rates["selective_bare/M3_var_aniso_amp"],
        selective_M5_block_rates=block_rates["selective_bare/M5_lorenz_aniso_noise"],
    )
    d2 = dict(
        adaptive_kalman_rubric=plain_diag_eval,
        cont_nlms_tanh=means["cont_nlms/tanh"],
        cont_nlms_linear=means["cont_nlms/linear_ssm"],
        cont_nlms_minus_floor1=deltas["cont_nlms-adaptive_floor1"]["all"],
    )
    d3 = dict(
        aniso_M3_blk3_ch={m: blk3_ch[f"{m}/M3_var_aniso_amp"] for m in ARMS},
        aniso_M5_blk3_ch={m: blk3_ch[f"{m}/M5_lorenz_aniso_noise"] for m in ARMS},
        tanh_vs_linear_by_bench={
            be: {
                c: {
                    m: float(np.mean([r["r2"] for r in rows if r["mode"] == m and r["cls"] == c and r["bench"] == be]))
                    for m in ARMS
                }
                for c in CLASSES
            }
            for be in B["all"]
        },
    )

    summary = dict(
        protocol_commit=PROTOCOL_COMMIT,
        rows=len(rows),
        primary_verdict=primary_eval,
        diagnostics_firewalled=dict(D1_selective_nondelay=d1, D2_plain_and_nlms=d2, D3_substrate_and_aniso=d3),
        cell_win_counts=dict(
            family_4=overall_fam_wins,
            stress_pool_4=overall_str_pool_wins,
            stress_eq_4=overall_str_eq_wins,
            stress_post_4=overall_str_post_wins,
        ),
        family_cell_winners=fam_cell_winners,
        stress_pool_winners=stress_pool_winners,
        stress_eq_winners=stress_eq_winners,
        stress_post_winners=stress_post_winners,
        means=means,
        deltas=deltas,
        block_r2=block_r2,
        block_rates=block_rates,
        block_macs=block_macs,
        blk2_ch=blk2_ch,
        blk3_ch=blk3_ch,
    )
    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    plot_path = make_plot(
        means,
        fam_cell_means,
        stress_eq_cell_means,
        block_rates["selective_bare/M3_var_aniso_amp"],
        d3["aniso_M5_blk3_ch"],
    )

    print("=== PF-J12 PRIMARY VERDICT (adaptive_floor1, T1-T8) ===")
    print("PASSED ALL:", primary_eval["passed_all"], "| TRIGGERED:", primary_eval["triggered"])
    for k, v in primary_eval["falsifiers"].items():
        print(f"  {k}: {'FAIL' if v['triggered'] else 'pass'} -> {v}")

    print("\n=== ARM MEANS (POOLED ACROSS CLASSES) ===")
    print(f"{'arm':20s} {'allR2':>7s} {'eqR2':>7s} {'statR2':>7s} {'strR2':>7s} {'strEq':>7s} {'post':>7s} {'M4':>7s} {'VAR':>7s} {'Lor':>7s} {'upd%':>6s} {'MAC':>7s}")
    for m in ARMS:
        v = means[f"{m}/pooled"]
        print(
            f"{m:20s} {v['r2']:7.4f} {v['eq']:7.4f} {v['stat_r2']:7.4f} {v['stress_r2']:7.4f} "
            f"{v['stress_eq']:7.4f} {v['stress_post']:7.4f} {v['m4_r2']:7.4f} "
            f"{v['var_r2']:7.4f} {v['lorenz_r2']:7.4f} {100*v['upd']:6.1f} {v['mac']:7.0f}"
        )

    print("\n=== 4-CELL WIN COUNTS ===")
    print("  family_4 (tanh/lin x VAR/Lor):", overall_fam_wins)
    print("  stress_pool_4:", overall_str_pool_wins)
    print("  stress_eq_4  :", overall_str_eq_wins)
    print("  stress_post_4:", overall_str_post_wins)

    print("\n=== KEY PAIRED DELTAS (seed-clustered n=40 t39 CI) ===")
    for pair in [
        "adaptive_floor1-fixed_kalman",
        "adaptive_floor1-adaptive_kalman",
        "adaptive_floor1-continuous_control",
        "adaptive_kalman-fixed_kalman",
        "adaptive_kalman-continuous_control",
        "selective_bare-continuous_control",
        "cont_nlms-adaptive_floor1",
    ]:
        d = deltas[pair]
        print(
            f"  {pair:36s} | all={d['all']['mean']:+.4f} [{d['all']['seed_ci_t39'][0]:+.4f},{d['all']['seed_ci_t39'][1]:+.4f}] ({d['all']['seed_wins']}/40)"
            f" | stat={d['stat']['mean']:+.4f} | str={d['stress']['mean']:+.4f} | strEq={d['stress_eq']['mean']:+.4f}"
            f" | post={d['stress_post']['mean']:+.4f} | fam={d['fam_wins_4']}/4 | strEqC={d['stress_eq_wins_4']}/4"
        )
    print("\nPlot saved:", plot_path)


if __name__ == "__main__":
    main()
