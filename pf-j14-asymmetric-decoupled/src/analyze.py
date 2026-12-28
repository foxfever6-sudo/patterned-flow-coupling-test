"""PF-J14 analysis, strict primary V1-V9 falsifier audit (including 50-step V8.1, absolute V8.4 R<3.0,
hard V9 compute bar >= +0.015 stress_eq vs matched shared_qr, and permanent kill-switch),
firewalled E1-E3 diagnostics, seed-clustered n=40 t_39 CIs, and plot.
Protocol commit: 09f1351cb7589a674cf9dd8238bbe31c606c36b9.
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

PROTOCOL_COMMIT = "09f1351cb7589a674cf9dd8238bbe31c606c36b9"
T_CRIT_39 = 2.0226909200367604
SEEDS = list(range(6201, 6241))
CLASSES = ["tanh", "linear_ssm"]
ARMS = [
    "decoupled_perch_qr",
    "perch_r_only",
    "shared_qr",
    "adaptive_floor1",
    "fixed_kalman",
    "continuous_control",
    "cont_nlms",
]

B = {
    "stat": ["N1_var2_nl_mix", "N2_lorenz3d_forecast"],
    "stress": ["N3_var_combined_drift_amp", "N4_var_crossch_noise_drift", "N5_lorenz_drift_noise_ht"],
    "stress_n3n5": ["N3_var_combined_drift_amp", "N5_lorenz_drift_noise_ht"],
    "VAR": ["N1_var2_nl_mix", "N3_var_combined_drift_amp", "N4_var_crossch_noise_drift"],
    "Lorenz": ["N2_lorenz3d_forecast", "N5_lorenz_drift_noise_ht"],
    "N1": ["N1_var2_nl_mix"],
    "N2": ["N2_lorenz3d_forecast"],
    "N3": ["N3_var_combined_drift_amp"],
    "N4": ["N4_var_crossch_noise_drift"],
    "N5": ["N5_lorenz_drift_noise_ht"],
    "all": [
        "N1_var2_nl_mix",
        "N2_lorenz3d_forecast",
        "N3_var_combined_drift_amp",
        "N4_var_crossch_noise_drift",
        "N5_lorenz_drift_noise_ht",
    ],
}

FAMILY_CELLS_4 = [("tanh", "VAR"), ("tanh", "Lorenz"), ("linear_ssm", "VAR"), ("linear_ssm", "Lorenz")]
STAT_CELLS_4 = [("tanh", "N1"), ("tanh", "N2"), ("linear_ssm", "N1"), ("linear_ssm", "N2")]
STRESS_CELLS_4 = [("tanh", "N3"), ("tanh", "N5"), ("linear_ssm", "N3"), ("linear_ssm", "N5")]
STRESS_CELLS_6 = [
    ("tanh", "N3"), ("tanh", "N4"), ("tanh", "N5"),
    ("linear_ssm", "N3"), ("linear_ssm", "N4"), ("linear_ssm", "N5"),
]


def load_csv(path):
    rows = list(csv.DictReader(open(path)))
    for r in rows:
        for k in ("r2", "r2_vec", "mac_step", "readout_mac", "clip_frac"):
            r[k] = float(r[k])
        for k in ("seed", "overhead", "nnz_W", "memory_floats"):
            r[k] = int(r[k])
        for k in (
            "ch_r2", "blk2_ch_r2", "blk3_ch_r2", "blk4_ch_r2", "block_r2",
            "qrat_w50_b1", "qrat_w50_b2", "qrat_w200_b1", "qrat_w200_b2",
            "r_w50_b2", "qrat_blk3", "r_blk3", "dfrac_blk3", "qrat_late4", "r_late4",
        ):
            r[k] = [float(x) for x in r[k].split(";")]
        r["eq"] = float(np.mean(r["block_r2"]))
        r["post"] = r["block_r2"][3]
        r["blk3_ch0"] = r["blk3_ch_r2"][0]
        r["blk3_ch2"] = r["blk3_ch_r2"][2]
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


def eval_rubric(idx, rows, arm):
    # V1: N3 combined drift+amp rescue (pooled AND eq-block)
    v1_fix_p = paired_delta(idx, arm, "fixed_kalman", B["N3"])
    v1_fix_eq = paired_delta(idx, arm, "fixed_kalman", B["N3"], metric="eq")
    v1_fix_p_t = paired_delta(idx, arm, "fixed_kalman", B["N3"], cls="tanh")
    v1_fix_p_l = paired_delta(idx, arm, "fixed_kalman", B["N3"], cls="linear_ssm")
    v1_fix_eq_t = paired_delta(idx, arm, "fixed_kalman", B["N3"], cls="tanh", metric="eq")
    v1_fix_eq_l = paired_delta(idx, arm, "fixed_kalman", B["N3"], cls="linear_ssm", metric="eq")
    v1_af1_eq = paired_delta(idx, arm, "adaptive_floor1", B["N3"], metric="eq")
    v1_trig = bool(
        (v1_fix_p["mean"] < -0.02)
        or (v1_fix_eq["mean"] < -0.02)
        or (v1_fix_p_t["mean"] < -0.02)
        or (v1_fix_p_l["mean"] < -0.02)
        or (v1_fix_eq_t["mean"] < -0.02)
        or (v1_fix_eq_l["mean"] < -0.02)
        or (v1_af1_eq["mean"] <= 0.02)
    )

    # V2: N4 cross-channel anisotropic noise + clean ch2 drift protection
    v2_fix_p = paired_delta(idx, arm, "fixed_kalman", B["N4"])
    v2_fix_p_t = paired_delta(idx, arm, "fixed_kalman", B["N4"], cls="tanh")
    v2_fix_p_l = paired_delta(idx, arm, "fixed_kalman", B["N4"], cls="linear_ssm")
    v2_fix_eq_t = paired_delta(idx, arm, "fixed_kalman", B["N4"], cls="tanh", metric="eq")
    v2_fix_eq_l = paired_delta(idx, arm, "fixed_kalman", B["N4"], cls="linear_ssm", metric="eq")
    v2_ch2_t = paired_delta(idx, arm, "fixed_kalman", B["N4"], cls="tanh", metric="blk3_ch2")
    v2_ch2_l = paired_delta(idx, arm, "fixed_kalman", B["N4"], cls="linear_ssm", metric="blk3_ch2")
    v2_trig = bool(
        (v2_fix_p["mean"] < 0.02)
        or (v2_fix_p_t["mean"] <= 0.0)
        or (v2_fix_p_l["mean"] <= 0.0)
        or (v2_fix_eq_t["mean"] <= 0.0)
        or (v2_fix_eq_l["mean"] <= 0.0)
        or (v2_ch2_t["mean"] < -0.02)
        or (v2_ch2_l["mean"] < -0.02)
    )

    # V3: N5 Lorenz drift+heavy-tail + 6 stress-cell sweep vs af1 & fixed
    v3_n5_p = paired_delta(idx, arm, "fixed_kalman", B["N5"])
    v3_n5_eq_t = paired_delta(idx, arm, "fixed_kalman", B["N5"], cls="tanh", metric="eq")
    v3_n5_eq_l = paired_delta(idx, arm, "fixed_kalman", B["N5"], cls="linear_ssm", metric="eq")
    str6_vs_af1 = {f"{c}/{bk}": paired_delta(idx, arm, "adaptive_floor1", B[bk], cls=c, metric="eq")["mean"] for c, bk in STRESS_CELLS_6}
    str6_vs_fix = {f"{c}/{bk}": paired_delta(idx, arm, "fixed_kalman", B[bk], cls=c, metric="eq")["mean"] for c, bk in STRESS_CELLS_6}
    wins6_af1 = sum(1 for v in str6_vs_af1.values() if v > 0.0)
    wins6_fix = sum(1 for v in str6_vs_fix.values() if v > 0.0)
    v3_trig = bool(
        (v3_n5_p["mean"] < 0.01)
        or (v3_n5_eq_t["mean"] <= 0.0)
        or (v3_n5_eq_l["mean"] <= 0.0)
        or (wins6_af1 < 5)
        or (wins6_fix < 5)
    )

    # V4: Stationary safety + per-cell floor (N1+N2)
    v4_p = paired_delta(idx, arm, "fixed_kalman", B["stat"])
    v4_eq = paired_delta(idx, arm, "fixed_kalman", B["stat"], metric="eq")
    v4_cells = {f"{c}/{bk}": paired_delta(idx, arm, "fixed_kalman", B[bk], cls=c)["mean"] for c, bk in STAT_CELLS_4}
    v4_trig = bool((v4_p["mean"] < -0.01) or (v4_eq["mean"] < -0.01) or (min(v4_cells.values()) < -0.02))

    # V5: Bilateral post-shock recovery (N3+N4+N5 blk4)
    v5_post = paired_delta(idx, arm, "fixed_kalman", B["stress"], metric="post")
    v5_cells6 = {f"{c}/{bk}": paired_delta(idx, arm, "fixed_kalman", B[bk], cls=c, metric="post")["mean"] for c, bk in STRESS_CELLS_6}
    v5_wins6 = sum(1 for v in v5_cells6.values() if v > 0.0)
    v5_wins4 = sum(1 for c, bk in STRESS_CELLS_4 if v5_cells6[f"{c}/{bk}"] > 0.0)
    v5_trig = bool((v5_post["mean"] <= 0.0) or (v5_wins6 < 5) or (v5_wins4 < 3))

    # V6: HARD falsifier vs continuous_control
    v6_fam_p = {f"{c}/{f}": paired_delta(idx, arm, "continuous_control", B[f], cls=c)["mean"] for c, f in FAMILY_CELLS_4}
    v6_fam_eq = {f"{c}/{f}": paired_delta(idx, arm, "continuous_control", B[f], cls=c, metric="eq")["mean"] for c, f in FAMILY_CELLS_4}
    v6_str6 = {f"{c}/{bk}": paired_delta(idx, arm, "continuous_control", B[bk], cls=c, metric="eq")["mean"] for c, bk in STRESS_CELLS_6}
    v6_w_fp = sum(1 for v in v6_fam_p.values() if v > 0.0)
    v6_w_fe = sum(1 for v in v6_fam_eq.values() if v > 0.0)
    v6_w_s6 = sum(1 for v in v6_str6.values() if v > 0.0)
    v6_w_s4 = sum(1 for c, bk in STRESS_CELLS_4 if v6_str6[f"{c}/{bk}"] > 0.0)
    v6_trig = bool((v6_w_fp < 3) or (v6_w_fe < 3) or (v6_w_s6 < 5) or (v6_w_s4 < 3))

    # V7: Factorial isolation (beat perch_r_only on N3 AND shared_qr on N4 ch2 & N4 eq)
    v7_pr_n3 = paired_delta(idx, arm, "perch_r_only", B["N3"], metric="eq")
    v7_pr_n3_t = paired_delta(idx, arm, "perch_r_only", B["N3"], cls="tanh", metric="eq")
    v7_pr_n3_l = paired_delta(idx, arm, "perch_r_only", B["N3"], cls="linear_ssm", metric="eq")
    v7_sq_ch2 = paired_delta(idx, arm, "shared_qr", B["N4"], metric="blk3_ch2")
    v7_sq_ch2_t = paired_delta(idx, arm, "shared_qr", B["N4"], cls="tanh", metric="blk3_ch2")
    v7_sq_ch2_l = paired_delta(idx, arm, "shared_qr", B["N4"], cls="linear_ssm", metric="blk3_ch2")
    v7_sq_n4_eq = paired_delta(idx, arm, "shared_qr", B["N4"], metric="eq")
    v7_trig = bool(
        (v7_pr_n3["mean"] <= 0.02)
        or (v7_pr_n3_t["mean"] <= 0.0)
        or (v7_pr_n3_l["mean"] <= 0.0)
        or (v7_sq_ch2["mean"] <= 0.02)
        or (v7_sq_ch2_t["mean"] <= 0.0)
        or (v7_sq_ch2_l["mean"] <= 0.0)
        or (v7_sq_n4_eq["mean"] <= 0.0)
    )

    # V8: Bilateral mechanism separation (50-step Clause 1) & ABSOLUTE R < 3.0 late blk4 recovery
    v8_detail = {}
    v8_trig = False
    for c in CLASSES:
        r_n3 = [r for r in rows if r["mode"] == arm and r["cls"] == c and r["bench"] == "N3_var_combined_drift_amp"]
        r_n4 = [r for r in rows if r["mode"] == arm and r["cls"] == c and r["bench"] == "N4_var_crossch_noise_drift"]
        r_n5 = [r for r in rows if r["mode"] == arm and r["cls"] == c and r["bench"] == "N5_lorenz_drift_noise_ht"]

        q_n4_ch2_w50 = float(np.mean([r["qrat_w50_b2"][2] for r in r_n4]))
        q_n3_w50 = float(np.mean([0.5 * (np.mean(r["qrat_w50_b1"]) + np.mean(r["qrat_w50_b2"])) for r in r_n3]))
        q_n4_ch2_w200 = float(np.mean([r["qrat_w200_b2"][2] for r in r_n4]))
        q_n3_w200 = float(np.mean([0.5 * (np.mean(r["qrat_w200_b1"]) + np.mean(r["qrat_w200_b2"])) for r in r_n3]))

        q_n4_ch0_b3 = float(np.mean([r["qrat_blk3"][0] for r in r_n4]))
        r_n4_ch0_b3 = float(np.mean([r["r_blk3"][0] for r in r_n4]))
        r_n4_ch2_b3 = float(np.mean([r["r_blk3"][2] for r in r_n4]))
        r_n4_ch2_w50 = float(np.mean([r["r_w50_b2"][2] for r in r_n4]))

        r_n3_ch0_late4 = float(np.mean([r["r_late4"][0] for r in r_n3]))
        q_n3_late4 = float(np.mean([np.mean(r["qrat_late4"]) for r in r_n3]))
        r_n4_ch0_late4 = float(np.mean([r["r_late4"][0] for r in r_n4]))
        q_n4_ch2_late4 = float(np.mean([r["qrat_late4"][2] for r in r_n4]))
        r_n5_ch0_late4 = float(np.mean([r["r_late4"][0] for r in r_n5]))
        q_n5_ch2_late4 = float(np.mean([r["qrat_late4"][2] for r in r_n5]))

        c1_ok = (q_n4_ch2_w50 > 1.5) and (q_n3_w50 > 1.5)
        c2_ok = (q_n4_ch0_b3 < 1.2) and (r_n4_ch0_b3 > 1.5)
        c3_ok = r_n4_ch2_b3 < 1.2
        c4_ok = (
            (r_n3_ch0_late4 < 3.0)
            and (r_n4_ch0_late4 < 3.0)
            and (r_n5_ch0_late4 < 3.0)
            and (q_n3_late4 < 1.5)
            and (q_n4_ch2_late4 < 1.5)
            and (q_n5_ch2_late4 < 1.5)
        )
        if not (c1_ok and c2_ok and c3_ok and c4_ok):
            v8_trig = True
        v8_detail[c] = dict(
            c1_drift_ok=c1_ok,
            q_n4_ch2_w50=round(q_n4_ch2_w50, 4),
            q_n3_w50=round(q_n3_w50, 4),
            q_n4_ch2_w200=round(q_n4_ch2_w200, 4),
            q_n3_w200=round(q_n3_w200, 4),
            c2_noise_ok=c2_ok,
            q_n4_ch0_b3=round(q_n4_ch0_b3, 4),
            r_n4_ch0_b3=round(r_n4_ch0_b3, 4),
            c3_clean_ok=c3_ok,
            r_n4_ch2_b3=round(r_n4_ch2_b3, 4),
            r_n4_ch2_w50=round(r_n4_ch2_w50, 4),
            c4_abs_recov_ok=c4_ok,
            r_n3_ch0_late4=round(r_n3_ch0_late4, 4),
            r_n4_ch0_late4=round(r_n4_ch0_late4, 4),
            r_n5_ch0_late4=round(r_n5_ch0_late4, 4),
            q_n3_late4=round(q_n3_late4, 4),
            q_n4_ch2_late4=round(q_n4_ch2_late4, 4),
            q_n5_ch2_late4=round(q_n5_ch2_late4, 4),
        )

    # V9: HARD compute-value bar over matched 1x shared_qr (>= +0.015 stress_eq pooled AND > 0 both classes)
    v9_pool = paired_delta(idx, arm, "shared_qr", B["stress"], metric="eq")
    v9_t = paired_delta(idx, arm, "shared_qr", B["stress"], cls="tanh", metric="eq")
    v9_l = paired_delta(idx, arm, "shared_qr", B["stress"], cls="linear_ssm", metric="eq")
    v9_trig = bool((v9_pool["mean"] < 0.015) or (v9_t["mean"] <= 0.0) or (v9_l["mean"] <= 0.0))

    falsifiers = {
        "V1_N3_combined_drift_amp": dict(
            triggered=v1_trig,
            vs_fixed_pool=round(v1_fix_p["mean"], 4),
            vs_fixed_eq=round(v1_fix_eq["mean"], 4),
            tanh_eq=round(v1_fix_eq_t["mean"], 4),
            lin_eq=round(v1_fix_eq_l["mean"], 4),
            vs_af1_eq=round(v1_af1_eq["mean"], 4),
            seed_ci_t39_af1=[round(x, 4) for x in v1_af1_eq["seed_ci_t39"]],
        ),
        "V2_N4_crossch_noise_drift": dict(
            triggered=v2_trig,
            vs_fixed_pool=round(v2_fix_p["mean"], 4),
            tanh_p=round(v2_fix_p_t["mean"], 4),
            lin_p=round(v2_fix_p_l["mean"], 4),
            tanh_eq=round(v2_fix_eq_t["mean"], 4),
            lin_eq=round(v2_fix_eq_l["mean"], 4),
            ch2_tanh=round(v2_ch2_t["mean"], 4),
            ch2_lin=round(v2_ch2_l["mean"], 4),
        ),
        "V3_N5_and_6cell_stress_sweep": dict(
            triggered=v3_trig,
            n5_vs_fixed_p=round(v3_n5_p["mean"], 4),
            n5_tanh_eq=round(v3_n5_eq_t["mean"], 4),
            n5_lin_eq=round(v3_n5_eq_l["mean"], 4),
            wins6_vs_af1=wins6_af1,
            wins6_vs_fixed=wins6_fix,
            cells_vs_af1={k: round(v, 4) for k, v in str6_vs_af1.items()},
            cells_vs_fixed={k: round(v, 4) for k, v in str6_vs_fix.items()},
        ),
        "V4_stationary_safety": dict(
            triggered=v4_trig,
            pool=round(v4_p["mean"], 4),
            eq=round(v4_eq["mean"], 4),
            cells={k: round(v, 4) for k, v in v4_cells.items()},
        ),
        "V5_postshock_recovery": dict(
            triggered=v5_trig,
            pooled_post=round(v5_post["mean"], 4),
            wins6=v5_wins6,
            wins4_n3n5=v5_wins4,
            cells={k: round(v, 4) for k, v in v5_cells6.items()},
        ),
        "V6_hard_vs_continuous_control": dict(
            triggered=v6_trig,
            wins_fam_pool=v6_w_fp,
            wins_fam_eq=v6_w_fe,
            wins_str6_eq=v6_w_s6,
            wins_str4_n3n5_eq=v6_w_s4,
            str6_cells={k: round(v, 4) for k, v in v6_str6.items()},
        ),
        "V7_factorial_isolation": dict(
            triggered=v7_trig,
            vs_perch_n3_eq=round(v7_pr_n3["mean"], 4),
            vs_perch_n3_t=round(v7_pr_n3_t["mean"], 4),
            vs_perch_n3_l=round(v7_pr_n3_l["mean"], 4),
            vs_shared_n4_ch2=round(v7_sq_ch2["mean"], 4),
            vs_shared_n4_ch2_t=round(v7_sq_ch2_t["mean"], 4),
            vs_shared_n4_ch2_l=round(v7_sq_ch2_l["mean"], 4),
            vs_shared_n4_eq=round(v7_sq_n4_eq["mean"], 4),
        ),
        "V8_bilateral_mechanism": dict(
            triggered=v8_trig,
            detail=v8_detail,
        ),
        "V9_compute_bar_vs_shared_qr": dict(
            triggered=v9_trig,
            stress_eq_pool=round(v9_pool["mean"], 4),
            seed_ci_t39=[round(x, 4) for x in v9_pool["seed_ci_t39"]],
            seed_wins=v9_pool["seed_wins"],
            tanh_stress_eq=round(v9_t["mean"], 4),
            lin_stress_eq=round(v9_l["mean"], 4),
        ),
    }
    trig = [k for k, v in falsifiers.items() if v["triggered"]]
    return dict(
        arm=arm,
        passed_all=(len(trig) == 0),
        kill_switch_triggered=(len(trig) > 0),
        triggered=trig,
        falsifiers=falsifiers,
    )


def make_plot(means, blk_r2_n3, n4_ch_b3, e3_means):
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.4))
    fig.suptitle(
        "PF-J14: Kill-Switched Asymmetric + Deadband-Linear Decoupled Kalman (40 fresh seeds 6201–6240)\n"
        "Protocol 09f1351 (α_dn=0.05, β=0.10, null_hi=4/19, η_q=49, V9 ≥ +0.015 vs shared_qr) | 100% vector sup.",
        fontsize=10.5,
        fontweight="bold",
    )
    colors = {
        "decoupled_perch_qr": "#1f77b4",
        "perch_r_only": "#aec7e8",
        "shared_qr": "#2ca02c",
        "adaptive_floor1": "#ff7f0e",
        "fixed_kalman": "#7f7f7f",
        "continuous_control": "#9467bd",
        "cont_nlms": "#d62728",
    }
    short = {
        "decoupled_perch_qr": "decoupled_perch (PRI)",
        "perch_r_only": "perch_r_only",
        "shared_qr": "shared_qr (1×)",
        "adaptive_floor1": "adaptive_floor1",
        "fixed_kalman": "fixed_kalman",
        "continuous_control": "continuous_ctrl",
        "cont_nlms": "cont_nlms (O(N))",
    }

    # Panel A: N3 Combined Drift+Amp Per-Block R²
    ax = axes[0, 0]
    bx = np.arange(4)
    for m in ARMS:
        lw = 2.6 if m == "decoupled_perch_qr" else 1.7
        ax.plot(bx, blk_r2_n3[m], marker="o", linewidth=lw, color=colors[m], label=short[m])
    ax.set_xticks(bx)
    ax.set_xticklabels(["Blk 1\n(C0, ×1)", "Blk 2\n(C1, aniso)", "Blk 3\n(C2, ×4/1/0.25)", "Blk 4\n(C0, ×1)"])
    ax.set_ylabel("Mean Channel R² (Pooled Classes)")
    ax.set_title("A. N3 Combined W* Drift + Aniso Amplitude Shock (V1/V5)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7.0, ncol=2, loc="lower left", framealpha=0.92)

    # Panel B: N4 Cross-Channel Split Blk3
    ax = axes[0, 1]
    ch_x = np.arange(3)
    width = 0.115
    for i, m in enumerate(ARMS):
        ax.bar(ch_x + (i - 3) * width, n4_ch_b3[m], width, color=colors[m], alpha=0.92, label=short[m])
    ax.set_xticks(ch_x)
    ax.set_xticklabels(["ch0\n(σ=3.0 noise, 0 drift)", "ch1\n(σ=0.5 mild, 0 drift)", "ch2\n(σ=0 clean + W* drift)"])
    ax.set_ylabel("Block-3 Per-Channel R² (N4)")
    ax.set_title("B. N4 Cross-Channel Split: Noise vs Clean Drift (V2/V7)")
    ax.grid(True, axis="y", alpha=0.3)

    # Panel C: Equal-Block Stress R² vs Total MIMO MAC/step (V9 Compute Frontier)
    ax = axes[1, 0]
    label_offsets = {
        "decoupled_perch_qr": (-124, 7),
        "perch_r_only": (-92, -13),
        "shared_qr": (8, 8),
        "fixed_kalman": (-72, 10),
        "adaptive_floor1": (8, -12),
        "continuous_control": (8, 4),
        "cont_nlms": (8, -4),
    }
    for m in ARMS:
        x = means[f"{m}/pooled"]["mac"]
        y = means[f"{m}/pooled"]["stress_eq"]
        marker = "*" if m == "decoupled_perch_qr" else "o"
        ms = 180 if m == "decoupled_perch_qr" else 75
        ax.scatter(x, y, c=colors[m], s=ms, marker=marker, zorder=4)
        dx, dy = label_offsets[m]
        ax.annotate(short[m], (x, y), textcoords="offset points", xytext=(dx, dy), fontsize=7.5)
    ax.set_xlim(0, 44500)
    ys = [means[f"{m}/pooled"]["stress_eq"] for m in ARMS]
    ax.set_ylim(min(ys) - 0.03, max(ys) + 0.045)
    ax.set_xlabel("Mean Total MIMO MAC / step (N1–N5)")
    ax.set_ylabel("Stress Equal-Block R² (N3+N4+N5)")
    ax.set_title("C. Stress Equal-Block R² vs MAC/step (V9 Bar vs shared_qr)")
    ax.grid(True, alpha=0.3)

    # Panel D: E3 Firewalled Colored AR(1) Observation Noise (N6, phi=0.7)
    ax = axes[1, 1]
    e_x = np.arange(len(ARMS))
    vals_p = [e3_means[m]["r2"] for m in ARMS]
    vals_eq = [e3_means[m]["eq"] for m in ARMS]
    w2 = 0.36
    ax.bar(e_x - w2 / 2, vals_p, w2, label="Pooled R²", color="#4c78a8", alpha=0.9)
    ax.bar(e_x + w2 / 2, vals_eq, w2, label="Equal-Block R²", color="#f58518", alpha=0.9)
    ax.set_xticks(e_x)
    ax.set_xticklabels([m.replace("decoupled_perch_qr", "decoupled\nperch").replace("continuous_control", "cont\nctrl").replace("adaptive_floor1", "ad_floor1").replace("perch_r_only", "perch_r").replace("fixed_kalman", "fixed") for m in ARMS], fontsize=7.5)
    ax.set_ylabel("Mean Channel R² (N6 Colored AR(1))")
    ax.set_title("D. Firewalled E3: Colored AR(1) Noise (φ=0.7, Adversarial)")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=8.0, loc="lower right")

    plt.tight_layout(rect=[0, 0, 1, 0.93])
    out_path = os.path.join(RES, "pf_j14_plot.png")
    plt.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main():
    rows = load_csv(os.path.join(RES, "trials.csv"))
    e3_rows = load_csv(os.path.join(RES, "e3_colored_trials.csv"))
    idx = {(r["seed"], r["bench"], r["cls"], r["mode"]): r for r in rows}
    e3_idx = {(r["seed"], r["bench"], r["cls"], r["mode"]): r for r in e3_rows}

    means = {}
    for m in ARMS:
        for cls in ["tanh", "linear_ssm", "pooled"]:
            sel = [r for r in rows if r["mode"] == m and (cls == "pooled" or r["cls"] == cls)]
            sa = [r for r in sel if r["bench"] in B["stat"]]
            st = [r for r in sel if r["bench"] in B["stress"]]
            n3 = [r for r in sel if r["bench"] == "N3_var_combined_drift_amp"]
            n4 = [r for r in sel if r["bench"] == "N4_var_crossch_noise_drift"]
            n5 = [r for r in sel if r["bench"] == "N5_lorenz_drift_noise_ht"]
            means[f"{m}/{cls}"] = dict(
                r2=float(np.mean([r["r2"] for r in sel])),
                r2_vec=float(np.mean([r["r2_vec"] for r in sel])),
                eq=float(np.mean([r["eq"] for r in sel])),
                mac=float(np.mean([r["mac_step"] for r in sel])),
                readout_mac=float(np.mean([r["readout_mac"] for r in sel])),
                stat_r2=float(np.mean([r["r2"] for r in sa])),
                stat_eq=float(np.mean([r["eq"] for r in sa])),
                stress_r2=float(np.mean([r["r2"] for r in st])),
                stress_eq=float(np.mean([r["eq"] for r in st])),
                stress_post=float(np.mean([r["post"] for r in st])),
                n3_r2=float(np.mean([r["r2"] for r in n3])),
                n3_eq=float(np.mean([r["eq"] for r in n3])),
                n4_r2=float(np.mean([r["r2"] for r in n4])),
                n4_eq=float(np.mean([r["eq"] for r in n4])),
                n4_ch2=float(np.mean([r["blk3_ch2"] for r in n4])),
                n5_r2=float(np.mean([r["r2"] for r in n5])),
                n5_eq=float(np.mean([r["eq"] for r in n5])),
                clip=float(np.mean([r["clip_frac"] for r in sel])),
            )

    primary_eval = eval_rubric(idx, rows, "decoupled_perch_qr")
    e1_shared_eval = eval_rubric(idx, rows, "shared_qr")

    # E3 Colored AR(1) diagnostic summary
    e3_means = {}
    for m in ARMS:
        sub = [r for r in e3_rows if r["mode"] == m]
        e3_means[m] = dict(
            r2=float(np.mean([r["r2"] for r in sub])),
            eq=float(np.mean([r["eq"] for r in sub])),
            blk3_ch0=float(np.mean([r["blk3_ch0"] for r in sub])),
            blk3_ch2=float(np.mean([r["blk3_ch2"] for r in sub])),
            qrat_ch0_b3=float(np.mean([r["qrat_blk3"][0] for r in sub])),
            r_ch0_b3=float(np.mean([r["r_blk3"][0] for r in sub])),
            dfrac_ch0_b3=float(np.mean([r["dfrac_blk3"][0] for r in sub])),
            r_ch0_late4=float(np.mean([r["r_late4"][0] for r in sub])),
        )
    e3_deltas = {
        "decoupled_perch_qr-fixed_kalman": paired_delta(e3_idx, "decoupled_perch_qr", "fixed_kalman", ["N6_colored_ar1_diag"]),
        "decoupled_perch_qr-adaptive_floor1": paired_delta(e3_idx, "decoupled_perch_qr", "adaptive_floor1", ["N6_colored_ar1_diag"]),
        "shared_qr-fixed_kalman": paired_delta(e3_idx, "shared_qr", "fixed_kalman", ["N6_colored_ar1_diag"]),
        "shared_qr-adaptive_floor1": paired_delta(e3_idx, "shared_qr", "adaptive_floor1", ["N6_colored_ar1_diag"]),
    }

    # Cell winners across all 7 arms
    fam_winners = {}
    for c, f in FAMILY_CELLS_4:
        sc = {m: float(np.mean([r["r2"] for r in rows if r["mode"] == m and r["cls"] == c and r["bench"] in B[f]])) for m in ARMS}
        fam_winners[f"{c}/{f}"] = dict(best=max(sc, key=sc.get), all=sc)
    str6_eq_winners = {}
    for c, bk in STRESS_CELLS_6:
        sc = {m: float(np.mean([r["eq"] for r in rows if r["mode"] == m and r["cls"] == c and r["bench"] in B[bk]])) for m in ARMS}
        str6_eq_winners[f"{c}/{bk}"] = dict(best=max(sc, key=sc.get), all=sc)

    blk_r2_n3 = {
        m: [float(np.mean([r["block_r2"][i] for r in rows if r["mode"] == m and r["bench"] == "N3_var_combined_drift_amp"])) for i in range(4)]
        for m in ARMS
    }
    n4_ch_b3 = {
        m: [float(np.mean([r["blk3_ch_r2"][d] for r in rows if r["mode"] == m and r["bench"] == "N4_var_crossch_noise_drift"])) for d in range(3)]
        for m in ARMS
    }

    pairs = [
        ("decoupled_perch_qr", "fixed_kalman"),
        ("decoupled_perch_qr", "adaptive_floor1"),
        ("decoupled_perch_qr", "perch_r_only"),
        ("decoupled_perch_qr", "shared_qr"),
        ("decoupled_perch_qr", "continuous_control"),
        ("shared_qr", "adaptive_floor1"),
        ("shared_qr", "fixed_kalman"),
        ("cont_nlms", "decoupled_perch_qr"),
        ("cont_nlms", "shared_qr"),
    ]
    deltas = {}
    for a, b in pairs:
        deltas[f"{a}-{b}"] = {
            k: paired_delta(idx, a, b, B[k]) for k in ("all", "stat", "stress", "N3", "N4", "N5")
        }
        deltas[f"{a}-{b}"]["all_eq"] = paired_delta(idx, a, b, B["all"], metric="eq")
        deltas[f"{a}-{b}"]["stress_eq"] = paired_delta(idx, a, b, B["stress"], metric="eq")
        deltas[f"{a}-{b}"]["N3_eq"] = paired_delta(idx, a, b, B["N3"], metric="eq")
        deltas[f"{a}-{b}"]["N4_eq"] = paired_delta(idx, a, b, B["N4"], metric="eq")
        deltas[f"{a}-{b}"]["N4_ch2"] = paired_delta(idx, a, b, B["N4"], metric="blk3_ch2")
        deltas[f"{a}-{b}"]["N5_eq"] = paired_delta(idx, a, b, B["N5"], metric="eq")
        deltas[f"{a}-{b}"]["stress_post"] = paired_delta(idx, a, b, B["stress"], metric="post")

    summary = dict(
        protocol_commit=PROTOCOL_COMMIT,
        primary_rows=len(rows),
        e3_rows=len(e3_rows),
        primary_verdict=primary_eval,
        diagnostics_firewalled=dict(
            E1_shared_qr=e1_shared_eval,
            E3_colored_ar1=dict(means=e3_means, deltas=e3_deltas),
        ),
        cell_winners=dict(family_4=fam_winners, stress_eq_6=str6_eq_winners),
        means=means,
        deltas=deltas,
        blk_r2_n3=blk_r2_n3,
        n4_ch_b3=n4_ch_b3,
    )
    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    plot_path = make_plot(means, blk_r2_n3, n4_ch_b3, e3_means)

    print("=== PF-J14 PRIMARY VERDICT (decoupled_perch_qr, V1-V9 + KILL-SWITCH) ===")
    print("PASSED ALL:", primary_eval["passed_all"], "| KILL-SWITCH:", primary_eval["kill_switch_triggered"], "| TRIGGERED:", primary_eval["triggered"])
    for k, v in primary_eval["falsifiers"].items():
        print(f"  {k}: {'FAIL' if v['triggered'] else 'pass'} -> {v}")

    print("\n=== ARM MEANS (POOLED ACROSS CLASSES, N1-N5) ===")
    print(f"{'arm':20s} {'allR2':>7s} {'eqR2':>7s} {'statR2':>7s} {'str_eq':>7s} {'N3_eq':>7s} {'N4_eq':>7s} {'N4_ch2':>7s} {'N5_eq':>7s} {'post':>7s} {'MAC':>7s} {'rdMAC':>7s}")
    for m in ARMS:
        v = means[f"{m}/pooled"]
        print(
            f"{m:20s} {v['r2']:7.4f} {v['eq']:7.4f} {v['stat_r2']:7.4f} {v['stress_eq']:7.4f} {v['n3_eq']:7.4f} "
            f"{v['n4_eq']:7.4f} {v['n4_ch2']:7.4f} {v['n5_eq']:7.4f} {v['stress_post']:7.4f} "
            f"{v['mac']:7.0f} {v['readout_mac']:7.0f}"
        )

    print("\n=== E1 FIREWALLED: shared_qr (1x MAC, asymmetric + deadband linear) ===")
    e1_v1_v6_v8 = [k for k in e1_shared_eval["triggered"] if not k.startswith(("V7", "V9"))]
    print("  shared_qr triggered (V1-V6, V8):", e1_v1_v6_v8)
    for k in ("V1_N3_combined_drift_amp", "V2_N4_crossch_noise_drift", "V3_N5_and_6cell_stress_sweep", "V4_stationary_safety", "V5_postshock_recovery", "V6_hard_vs_continuous_control", "V8_bilateral_mechanism"):
        v = e1_shared_eval["falsifiers"][k]
        print(f"    {k}: {'FAIL' if v['triggered'] else 'pass'}")

    print("\n=== E3 FIREWALLED: Colored AR(1) Noise (N6, phi=0.7) ===")
    for m in ARMS:
        v = e3_means[m]
        print(f"  {m:20s} R2={v['r2']:.4f} eq={v['eq']:.4f} ch0={v['blk3_ch0']:.4f} ch2={v['blk3_ch2']:.4f} Q0/q={v['qrat_ch0_b3']:.3f} R0={v['r_ch0_b3']:.3f} R0_l4={v['r_ch0_late4']:.3f} df0={v['dfrac_ch0_b3']:.4f}")

    print("\n=== CELL WINNERS (ALL 7 ARMS) ===")
    print("  family_4:", {m: sum(1 for w in fam_winners.values() if w["best"] == m) for m in ARMS})
    print("  stress_eq_6:", {m: sum(1 for w in str6_eq_winners.values() if w["best"] == m) for m in ARMS})
    print("\nPlot saved:", plot_path)


if __name__ == "__main__":
    main()
