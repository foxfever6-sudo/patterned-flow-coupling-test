"""PF-J22 Analysis, Mandatory Validity Gate (HY0), Primary Gates (HY1-HY5 + HB),
Firewalled Diagnostics (D1-D4), Leave-One-Seed-Out Stability, and Plot.

Implements frozen pre-code GO protocol 9bac2592b16b94fb80995e67cc6f97c5455e7853
verbatim with exact closed-form df=39 Student-t p-values.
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

PROTOCOL_COMMIT = "9bac2592b16b94fb80995e67cc6f97c5455e7853"
PROTOCOL_BLOB = "c320ff915bbea5dee3cee62b1936d36ed36fabf9"

SEEDS = list(range(14201, 14241))
N_SEEDS = len(SEEDS)
T_CRIT_39 = 2.0226909200367604

ARMS = ["tanh_asym", "linear_ssm", "tanh_sym", "sigmoid_pos_sym"]
BENCHES = ["H_lin", "H_nl"]
L_DWELL_GRID = [50, 200, 1000]
G_GRID = np.array(
    [0.20, 0.50, 0.75, 0.90, 0.95, 1.00, 1.05, 1.15, 1.35, 1.60, 1.90, 2.30, 3.00],
    dtype=float,
)
K_G = len(G_GRID)
G_SPAN = float(G_GRID[-1] - G_GRID[0])
DG = np.diff(G_GRID)

BANDS = {
    "sub_critical": [0, 1, 2],       # 0.20, 0.50, 0.75
    "edge": [3, 4, 5, 6],            # 0.90, 0.95, 1.00, 1.05
    "super_critical": [7, 8, 9, 10, 11, 12],  # 1.15 .. 3.00
}

D2_CONFIGS = ["a1.0_ws0.20", "a0.5_ws0.05", "a0.5_ws0.50"]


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
    if se <= 1e-15:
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
    """Directional HB p-value rule (PROTOCOL.md Section 5): 1.0 if mean <= 0.0 else p_two_sided."""
    return 1.0 if st["mean"] <= 0.0 else float(st["p_two_sided"])


def holm_bonferroni(p_dict):
    """Step-down Holm-Bonferroni adjusted p-values."""
    items = sorted(p_dict.items(), key=lambda kv: kv[1])
    m = len(items)
    adj = {}
    running_max = 0.0
    for idx, (k, p) in enumerate(items):
        val = min(1.0, (m - idx) * float(p))
        running_max = max(running_max, val)
        adj[k] = running_max
    return adj


def trapz_norm(v):
    v = np.asarray(v, dtype=float)
    return float(np.sum(0.5 * (v[:-1] + v[1:]) * DG) / G_SPAN)


def load_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def eval_arm_hy_gates(loop_idx, arm):
    """Compute HY1-HY5 + HB statistics for a given arm (used for primary tanh_asym and D1)."""
    def vec(metric, l_dwell, bench=None):
        if bench is not None:
            return np.array([loop_idx[(s, arm, bench, l_dwell)][metric] for s in SEEDS], dtype=float)
        return np.array(
            [
                0.5 * loop_idx[(s, arm, "H_lin", l_dwell)][metric]
                + 0.5 * loop_idx[(s, arm, "H_nl", l_dwell)][metric]
                for s in SEEDS
            ],
            dtype=float,
        )

    e_norm_1000 = vec("e_norm", 1000)
    e_norm_50 = vec("e_norm", 50)
    e_traj_1000 = vec("e_traj", 1000)
    e_r2_1000 = vec("e_r2", 1000)
    s_norm_1000 = vec("s_norm", 1000)
    p_persist = e_norm_1000 - 0.50 * e_norm_50

    st_hy1 = seed_stats(e_norm_1000)
    st_hy2 = seed_stats(e_traj_1000)
    st_hy3 = seed_stats(e_r2_1000)
    st_hy4_50 = seed_stats(e_norm_50)
    st_hy4_p = seed_stats(p_persist)
    st_hy5 = seed_stats(s_norm_1000)

    b_means = {
        "HY1": {b: float(np.mean(vec("e_norm", 1000, b))) for b in BENCHES},
        "HY2": {b: float(np.mean(vec("e_traj", 1000, b))) for b in BENCHES},
        "HY3": {b: float(np.mean(vec("e_r2", 1000, b))) for b in BENCHES},
        "HY5": {b: float(np.mean(vec("s_norm", 1000, b))) for b in BENCHES},
    }

    hy1_pass = (
        st_hy1["mean"] >= 0.015
        and st_hy1["seed_ci_t39"][0] > 0.0
        and b_means["HY1"]["H_lin"] > 0.0
        and b_means["HY1"]["H_nl"] > 0.0
    )
    hy2_pass = (
        st_hy2["mean"] >= 0.020
        and st_hy2["seed_ci_t39"][0] > 0.0
        and b_means["HY2"]["H_lin"] > 0.0
        and b_means["HY2"]["H_nl"] > 0.0
    )
    hy3_pass = (
        st_hy3["mean"] >= 0.015
        and st_hy3["seed_ci_t39"][0] > 0.0
        and b_means["HY3"]["H_lin"] > 0.0
        and b_means["HY3"]["H_nl"] > 0.0
    )
    hy4_pass = (
        st_hy4_50["mean"] >= 0.015
        and st_hy4_50["seed_ci_t39"][0] > 0.0
        and st_hy4_p["mean"] > 0.0
        and st_hy4_p["seed_ci_t39"][0] > 0.0
    )
    hy5_pass = (
        st_hy5["mean"] >= 0.015
        and st_hy5["seed_ci_t39"][0] > 0.0
        and b_means["HY5"]["H_lin"] > 0.0
        and b_means["HY5"]["H_nl"] > 0.0
    )

    raw_p = {
        "HY1": dir_p(st_hy1),
        "HY2": dir_p(st_hy2),
        "HY3": dir_p(st_hy3),
        "HY4": dir_p(st_hy4_p),
        "HY5": dir_p(st_hy5),
    }
    adj_p = holm_bonferroni(raw_p)
    hb_pass = all(v < 0.05 for v in adj_p.values())

    # Raw & null loop summaries across all 3 dwells
    dwell_summary = {}
    for l_dwell in L_DWELL_GRID:
        dwell_summary[str(l_dwell)] = {
            m: seed_stats(vec(m, l_dwell))
            for m in [
                "a_norm",
                "a_norm_null",
                "e_norm",
                "s_norm",
                "a_dtraj",
                "a_dchaos",
                "e_traj",
                "a_r2",
                "a_r2_null",
                "e_r2",
                "mean_d_chaos_init",
            ]
        }

    return dict(
        HY1=dict(passed=hy1_pass, stats=st_hy1, per_bench_mean=b_means["HY1"], p_dir=raw_p["HY1"], p_adj=adj_p["HY1"]),
        HY2=dict(passed=hy2_pass, stats=st_hy2, per_bench_mean=b_means["HY2"], p_dir=raw_p["HY2"], p_adj=adj_p["HY2"]),
        HY3=dict(passed=hy3_pass, stats=st_hy3, per_bench_mean=b_means["HY3"], p_dir=raw_p["HY3"], p_adj=adj_p["HY3"]),
        HY4=dict(
            passed=hy4_pass,
            e_norm_50=st_hy4_50,
            p_persist=st_hy4_p,
            persistence_ratio=float(st_hy1["mean"] / max(abs(st_hy4_50["mean"]), 1e-12)),
            p_dir=raw_p["HY4"],
            p_adj=adj_p["HY4"],
        ),
        HY5=dict(passed=hy5_pass, stats=st_hy5, per_bench_mean=b_means["HY5"], p_dir=raw_p["HY5"], p_adj=adj_p["HY5"]),
        HB=dict(passed=hb_pass, raw_p=raw_p, adj_p=adj_p),
        by_dwell=dwell_summary,
    )


def eval_hy0(loop_idx):
    """Mandatory positive-control assay validity gate HY0 on sigmoid_pos_sym."""
    arm = "sigmoid_pos_sym"

    def vec(metric, l_dwell):
        return np.array(
            [
                0.5 * loop_idx[(s, arm, "H_lin", l_dwell)][metric]
                + 0.5 * loop_idx[(s, arm, "H_nl", l_dwell)][metric]
                for s in SEEDS
            ],
            dtype=float,
        )

    st_s = seed_stats(vec("s_norm", 1000))
    st_e = seed_stats(vec("e_norm", 1000))
    st_t = seed_stats(vec("e_traj", 1000))
    st_e50 = seed_stats(vec("e_norm", 50))
    ratio = float(st_e["mean"] / max(abs(st_e50["mean"]), 1e-12))

    c1 = st_s["mean"] >= 0.05 and st_s["seed_ci_t39"][0] > 0.0
    c2 = st_e["mean"] >= 0.05 and st_e["seed_ci_t39"][0] > 0.0
    c3 = st_t["mean"] >= 0.05 and st_t["seed_ci_t39"][0] > 0.0
    c4 = st_e["mean"] >= 0.60 * st_e50["mean"]

    return dict(
        passed=bool(c1 and c2 and c3 and c4),
        clauses=dict(c1_s_norm=c1, c2_e_norm=c2, c3_e_traj=c3, c4_persist_60pct=c4),
        s_norm_1000=st_s,
        e_norm_1000=st_e,
        e_traj_1000=st_t,
        e_norm_50=st_e50,
        persistence_ratio=ratio,
    )


def leave_one_seed_out_check(loop_idx):
    """Check if dropping any single seed flips HY0 or any tanh_asym gate."""
    # Evaluate with df=38 t_crit for 39 seeds just as a stability check
    t_crit_38 = 2.024394163911969

    def stats39(arr):
        m = float(np.mean(arr))
        se = float(np.std(arr, ddof=1) / math.sqrt(len(arr)))
        return m, m - t_crit_38 * se

    base_hy0 = eval_hy0(loop_idx)["passed"]
    base_pri = eval_arm_hy_gates(loop_idx, "tanh_asym")
    base_flags = {g: base_pri[g]["passed"] for g in ["HY1", "HY2", "HY3", "HY4", "HY5"]}

    flips = []
    for drop_s in SEEDS:
        sub_seeds = [s for s in SEEDS if s != drop_s]

        def agg(arm, metric, l_dwell):
            return np.array(
                [
                    0.5 * loop_idx[(s, arm, "H_lin", l_dwell)][metric]
                    + 0.5 * loop_idx[(s, arm, "H_nl", l_dwell)][metric]
                    for s in sub_seeds
                ],
                dtype=float,
            )

        # HY0
        ms, ls = stats39(agg("sigmoid_pos_sym", "s_norm", 1000))
        me, le = stats39(agg("sigmoid_pos_sym", "e_norm", 1000))
        mt, lt = stats39(agg("sigmoid_pos_sym", "e_traj", 1000))
        me50, _ = stats39(agg("sigmoid_pos_sym", "e_norm", 50))
        hy0_ok = (ms >= 0.05 and ls > 0.0 and me >= 0.05 and le > 0.0 and mt >= 0.05 and lt > 0.0 and me >= 0.60 * me50)
        if hy0_ok != base_hy0:
            flips.append((drop_s, "HY0", base_hy0, hy0_ok))

        # tanh_asym HY1..HY5
        e1 = agg("tanh_asym", "e_norm", 1000)
        e50 = agg("tanh_asym", "e_norm", 50)
        et = agg("tanh_asym", "e_traj", 1000)
        er = agg("tanh_asym", "e_r2", 1000)
        sn = agg("tanh_asym", "s_norm", 1000)
        pp = e1 - 0.50 * e50

        m1, l1 = stats39(e1)
        m2, l2 = stats39(et)
        m3, l3 = stats39(er)
        m4_50, l4_50 = stats39(e50)
        m4_p, l4_p = stats39(pp)
        m5, l5 = stats39(sn)

        def bpos(metric):
            return (
                np.mean([loop_idx[(s, "tanh_asym", "H_lin", 1000)][metric] for s in sub_seeds]) > 0.0
                and np.mean([loop_idx[(s, "tanh_asym", "H_nl", 1000)][metric] for s in sub_seeds]) > 0.0
            )

        cur = {
            "HY1": bool(m1 >= 0.015 and l1 > 0.0 and bpos("e_norm")),
            "HY2": bool(m2 >= 0.020 and l2 > 0.0 and bpos("e_traj")),
            "HY3": bool(m3 >= 0.015 and l3 > 0.0 and bpos("e_r2")),
            "HY4": bool(m4_50 >= 0.015 and l4_50 > 0.0 and m4_p > 0.0 and l4_p > 0.0),
            "HY5": bool(m5 >= 0.015 and l5 > 0.0 and bpos("s_norm")),
        }
        for g in cur:
            if cur[g] != base_flags[g]:
                flips.append((drop_s, g, base_flags[g], cur[g]))

    return dict(n_flips=len(flips), flips=flips)


def make_plot(summary):
    if not HAS_MPL:
        print("[PF-J22] matplotlib not available; skipping plot.", flush=True)
        return

    fig, axes = plt.subplots(2, 2, figsize=(13, 9.5), dpi=150)
    colors = {
        "tanh_asym": "#1f77b4",
        "linear_ssm": "#ff7f0e",
        "tanh_sym": "#2ca02c",
        "sigmoid_pos_sym": "#d62728",
    }
    labels = {
        "tanh_asym": "tanh_asym (PRIMARY)",
        "linear_ssm": "linear_ssm",
        "tanh_sym": "tanh_sym",
        "sigmoid_pos_sym": "sigmoid_pos_sym (Pos. Ctrl)",
    }

    # Panel A: UP vs DOWN RMS state norm at L=1000 for tanh_asym & sigmoid_pos_sym
    ax = axes[0, 0]
    for arm in ["tanh_asym", "sigmoid_pos_sym"]:
        prof = summary["D1_plateau_profiles"][arm]["1000"]
        m_up = [prof[k]["m_up"] for k in range(K_G)]
        m_dn = [prof[k]["m_down"] for k in range(K_G)]
        ax.plot(G_GRID, m_up, "-o", color=colors[arm], lw=1.8, ms=4, label=f"{arm} UP")
        ax.plot(G_GRID, m_dn, "--s", color=colors[arm], lw=1.8, ms=4, alpha=0.85, label=f"{arm} DOWN")
    ax.axvline(1.0, color="gray", ls=":", lw=1.0)
    ax.axvspan(1.366, 2.116, color="#d62728", alpha=0.08, label="sigmoid MF bistable window")
    ax.set_title("A. UP vs DOWN Activity Loop (L_dwell = 1000)")
    ax.set_xlabel("Coupling gain g")
    ax.set_ylabel("RMS state activity M(g)")
    ax.legend(fontsize=7.5, loc="upper left")
    ax.grid(alpha=0.25)

    # Panel B: Signed Delta_norm(g) = M_DOWN - M_UP across all 4 arms at L=1000
    ax = axes[0, 1]
    for arm in ARMS:
        prof = summary["D1_plateau_profiles"][arm]["1000"]
        dn = [prof[k]["delta_norm"] for k in range(K_G)]
        ax.plot(G_GRID, dn, "-o", color=colors[arm], lw=1.8, ms=4, label=labels[arm])
    ax.axhline(0.0, color="black", lw=0.8)
    ax.axvline(1.0, color="gray", ls=":", lw=1.0)
    ax.set_title("B. Signed Activity Gap (M_DOWN - M_UP) at L = 1000")
    ax.set_xlabel("Coupling gain g")
    ax.set_ylabel("Delta_norm(g)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.25)

    # Panel C: Excess activity loop E_norm vs Dwell L_dwell (50 -> 200 -> 1000)
    ax = axes[1, 0]
    x_pos = np.arange(len(L_DWELL_GRID))
    for arm in ARMS:
        means = [summary["D1_arms"][arm]["by_dwell"][str(L)]["e_norm"]["mean"] for L in L_DWELL_GRID]
        cis = [
            summary["D1_arms"][arm]["by_dwell"][str(L)]["e_norm"]["mean"]
            - summary["D1_arms"][arm]["by_dwell"][str(L)]["e_norm"]["seed_ci_t39"][0]
            for L in L_DWELL_GRID
        ]
        ax.errorbar(x_pos, means, yerr=cis, fmt="-o", color=colors[arm], lw=1.8, capsize=4, label=labels[arm])
    ax.axhline(0.015, color="black", ls="--", lw=1.0, label="HY1 bar (+0.015)")
    ax.axhline(0.0, color="gray", lw=0.8)
    ax.set_xticks(x_pos)
    ax.set_xticklabels([f"L={L}" for L in L_DWELL_GRID])
    ax.set_title("C. Dwell Decay: Excess Activity Loop E_norm (95% t39 CI)")
    ax.set_xlabel("Settling dwell length L_dwell")
    ax.set_ylabel("E_norm = A_norm - A_norm_null")
    ax.legend(fontsize=7.5)
    ax.grid(alpha=0.25)

    # Panel D: Excess trajectory separation D_traj - D_chaos at L=1000
    ax = axes[1, 1]
    for arm in ARMS:
        prof = summary["D1_plateau_profiles"][arm]["1000"]
        ex_t = [prof[k]["d_traj"] - prof[k]["d_chaos"] for k in range(K_G)]
        ax.plot(G_GRID, ex_t, "-o", color=colors[arm], lw=1.8, ms=4, label=labels[arm])
    ax.axhline(0.0, color="black", lw=0.8)
    ax.axvline(1.0, color="gray", ls=":", lw=1.0)
    ax.set_title("D. Excess Trajectory Divergence (D_traj - D_chaos) at L = 1000")
    ax.set_xlabel("Coupling gain g")
    ax.set_ylabel("D_traj(g) - D_chaos(g)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.25)

    verdict = summary["verdict"]
    fig.suptitle(
        f"PF-J22 Coupling-Transition Hysteresis (n=40 seeds 14201-14240) — {verdict}",
        fontsize=12,
        fontweight="bold",
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    out_png = os.path.join(RES, "pf_j22_hysteresis.png")
    plt.savefig(out_png)
    plt.close(fig)
    print(f"[PF-J22] Saved figure: {out_png}", flush=True)


def main():
    loop_rows = load_csv(os.path.join(RES, "loop_trials.csv"))
    plat_rows = load_csv(os.path.join(RES, "plateau_trials.csv"))
    d2_rows = load_csv(os.path.join(RES, "d2_sensitivity_trials.csv"))
    d4_rows = load_csv(os.path.join(RES, "d4_online_readout_trials.csv"))

    # Index loop_trials
    loop_idx = {}
    for r in loop_rows:
        key = (int(r["seed"]), r["arm"], r["bench"], int(r["l_dwell"]))
        loop_idx[key] = {
            k: float(v)
            for k, v in r.items()
            if k not in ("seed", "arm", "bench", "l_dwell")
        }

    # Index plateau_trials
    plat_idx = {}
    for r in plat_rows:
        key = (int(r["seed"]), r["arm"], r["bench"], int(r["l_dwell"]), int(r["k"]))
        plat_idx[key] = {
            k: float(v)
            for k, v in r.items()
            if k not in ("seed", "arm", "bench", "l_dwell", "k")
        }

    # HY0 mandatory positive control validity gate
    hy0 = eval_hy0(loop_idx)

    # All 4 arms HY1-HY5 + HB (tanh_asym is PRIMARY; others are D1)
    d1_arms = {arm: eval_arm_hy_gates(loop_idx, arm) for arm in ARMS}
    primary = d1_arms["tanh_asym"]

    primary_gate_flags = {
        "HY0": hy0["passed"],
        "HY1": primary["HY1"]["passed"],
        "HY2": primary["HY2"]["passed"],
        "HY3": primary["HY3"]["passed"],
        "HY4": primary["HY4"]["passed"],
        "HY5": primary["HY5"]["passed"],
        "HB": primary["HB"]["passed"],
    }
    n_passed = sum(1 for v in primary_gate_flags.values() if v)
    n_primary_tanh_passed = sum(
        1 for k in ["HY1", "HY2", "HY3", "HY4", "HY5", "HB"] if primary_gate_flags[k]
    )

    if not hy0["passed"]:
        verdict = "ASSAY INVALID (HY0 FAILED)"
        kill_switch = False
    elif all(primary_gate_flags.values()):
        verdict = "PRIMARY PASSED (7/7: HY0 + HY1-HY5 + HB)"
        kill_switch = False
    else:
        verdict = f"PRIMARY FAILED ({n_passed}/7 passed; HY0 VALID, tanh_asym {n_primary_tanh_passed}/6) — KILL-SWITCH EXECUTED"
        kill_switch = True

    # D1 plateau profiles (averaged across 40 seeds & both benches)
    d1_profiles = {}
    profile_cols = [
        "m_up",
        "m_down",
        "m_static",
        "m_pert",
        "delta_norm",
        "n_norm",
        "d_traj",
        "d_chaos",
        "d_chaos_init",
        "r2_up",
        "r2_down",
        "r2_static",
        "r2_pert",
        "delta_r2",
        "n_r2",
        "clip_frac_up",
        "clip_frac_down",
        "clip_frac_static",
    ]
    for arm in ARMS:
        d1_profiles[arm] = {}
        for l_dwell in L_DWELL_GRID:
            prof_k = []
            for k in range(K_G):
                entry = dict(k=k, g=float(G_GRID[k]))
                for col in profile_cols:
                    vals = [
                        0.5 * plat_idx[(s, arm, "H_lin", l_dwell, k)][col]
                        + 0.5 * plat_idx[(s, arm, "H_nl", l_dwell, k)][col]
                        for s in SEEDS
                    ]
                    entry[col] = float(np.mean(vals))
                prof_k.append(entry)
            d1_profiles[arm][str(l_dwell)] = prof_k

    # D2 sensitivity summaries
    d2_idx = {}
    for r in d2_rows:
        key = (int(r["seed"]), r["config"], r["arm"], int(r["l_dwell"]))
        d2_idx[key] = {
            k: float(v)
            for k, v in r.items()
            if k not in ("seed", "config", "arm", "l_dwell")
        }
    d2_summary = {}
    for cfg in D2_CONFIGS:
        d2_summary[cfg] = {}
        for arm in ARMS:
            d2_summary[cfg][arm] = {}
            for l_dwell in (50, 1000):
                d2_summary[cfg][arm][str(l_dwell)] = {
                    m: seed_stats([d2_idx[(s, cfg, arm, l_dwell)][m] for s in SEEDS])
                    for m in ["e_norm", "s_norm", "e_traj", "e_r2", "mean_d_chaos_init"]
                }

    # D3 band-resolved critical slowing down decay ratios (PROTOCOL.md Section 7 R4)
    d3_summary = {}
    for arm in ARMS:
        d3_summary[arm] = {}
        for bname, ks in BANDS.items():
            d3_summary[arm][bname] = {}
            for mname in ["abs_delta_norm", "excess_norm", "excess_traj"]:
                mus = {}
                for l_dwell in L_DWELL_GRID:
                    per_seed = []
                    for s in SEEDS:
                        vals_b = []
                        for bench in BENCHES:
                            p_vals = []
                            for k in ks:
                                row = plat_idx[(s, arm, bench, l_dwell, k)]
                                if mname == "abs_delta_norm":
                                    p_vals.append(abs(row["delta_norm"]))
                                elif mname == "excess_norm":
                                    p_vals.append(abs(row["delta_norm"]) - row["n_norm"])
                                else:
                                    p_vals.append(row["d_traj"] - row["d_chaos"])
                            vals_b.append(float(np.mean(p_vals)))
                        per_seed.append(0.5 * vals_b[0] + 0.5 * vals_b[1])
                    mus[l_dwell] = float(np.mean(per_seed))
                denom = max(abs(mus[50]), 1e-12)
                d3_summary[arm][bname][mname] = dict(
                    mu_50=mus[50],
                    mu_200=mus[200],
                    mu_1000=mus[1000],
                    ratio_200_over_50=float(mus[200] / denom),
                    ratio_1000_over_50=float(mus[1000] / denom),
                )

    # D4 online readout-coupled loop separation on H_lin at L_dwell=200
    d4_idx = {}
    for r in d4_rows:
        key = (int(r["seed"]), r["arm"], int(r["k"]))
        d4_idx[key] = {
            k: float(v)
            for k, v in r.items()
            if k not in ("seed", "arm", "k")
        }
    d4_summary = {}
    for arm in ARMS:
        a_k600, s_k600, a_k250, s_k250, a_rid, s_rid = [], [], [], [], [], []
        mean_k600_u, mean_k600_d, mean_rid_u, mean_rid_d = [], [], [], []
        for s in SEEDS:
            dk600 = [d4_idx[(s, arm, k)]["r2_kal_600_down"] - d4_idx[(s, arm, k)]["r2_kal_600_up"] for k in range(K_G)]
            dk250 = [d4_idx[(s, arm, k)]["r2_kal_250_down"] - d4_idx[(s, arm, k)]["r2_kal_250_up"] for k in range(K_G)]
            drid = [d4_idx[(s, arm, k)]["r2_ridge_down"] - d4_idx[(s, arm, k)]["r2_ridge_up"] for k in range(K_G)]
            a_k600.append(trapz_norm(np.abs(dk600)))
            s_k600.append(trapz_norm(dk600))
            a_k250.append(trapz_norm(np.abs(dk250)))
            s_k250.append(trapz_norm(dk250))
            a_rid.append(trapz_norm(np.abs(drid)))
            s_rid.append(trapz_norm(drid))
            mean_k600_u.append(float(np.mean([d4_idx[(s, arm, k)]["r2_kal_600_up"] for k in range(K_G)])))
            mean_k600_d.append(float(np.mean([d4_idx[(s, arm, k)]["r2_kal_600_down"] for k in range(K_G)])))
            mean_rid_u.append(float(np.mean([d4_idx[(s, arm, k)]["r2_ridge_up"] for k in range(K_G)])))
            mean_rid_d.append(float(np.mean([d4_idx[(s, arm, k)]["r2_ridge_down"] for k in range(K_G)])))
        d4_summary[arm] = dict(
            a_kal_600=seed_stats(a_k600),
            s_kal_600=seed_stats(s_k600),
            a_kal_250=seed_stats(a_k250),
            s_kal_250=seed_stats(s_k250),
            a_ridge=seed_stats(a_rid),
            s_ridge=seed_stats(s_rid),
            mean_r2_kal_600_up=float(np.mean(mean_k600_u)),
            mean_r2_kal_600_down=float(np.mean(mean_k600_d)),
            mean_r2_ridge_up=float(np.mean(mean_rid_u)),
            mean_r2_ridge_down=float(np.mean(mean_rid_d)),
        )

    loso = leave_one_seed_out_check(loop_idx)

    summary = dict(
        study="PF-J22",
        protocol_commit=PROTOCOL_COMMIT,
        protocol_blob=PROTOCOL_BLOB,
        n_seeds=N_SEEDS,
        seeds=[SEEDS[0], SEEDS[-1]],
        verdict=verdict,
        kill_switch_executed=kill_switch,
        gate_flags=primary_gate_flags,
        gates_passed=n_passed,
        gates_total=7,
        HY0_positive_control=hy0,
        primary_tanh_asym=primary,
        leave_one_seed_out=loso,
        D1_arms=d1_arms,
        D1_plateau_profiles=d1_profiles,
        D2_sensitivity=d2_summary,
        D3_band_decay=d3_summary,
        D4_online_readout=d4_summary,
    )

    out_json = os.path.join(RES, "summary.json")
    with open(out_json, "w") as f:
        json.dump(summary, f, indent=2)

    make_plot(summary)

    # Concise console report
    print("=" * 72)
    print(f"PF-J22 VERDICT: {verdict}")
    print("=" * 72)
    print(
        f"HY0 (sigmoid_pos_sym positive control): {'PASS' if hy0['passed'] else 'FAIL'} | "
        f"S_norm={hy0['s_norm_1000']['mean']:+.4f} CI[{hy0['s_norm_1000']['seed_ci_t39'][0]:+.4f}, {hy0['s_norm_1000']['seed_ci_t39'][1]:+.4f}] | "
        f"E_norm={hy0['e_norm_1000']['mean']:+.4f} | E_traj={hy0['e_traj_1000']['mean']:+.4f} | "
        f"persist={hy0['persistence_ratio']:.3f}"
    )
    for g in ["HY1", "HY2", "HY3", "HY4", "HY5"]:
        gd = primary[g]
        if g == "HY4":
            st = gd["p_persist"]
            print(
                f"{g} (tanh_asym): {'PASS' if gd['passed'] else 'FAIL'} | "
                f"E_norm(50)={gd['e_norm_50']['mean']:+.5f}, P_persist={st['mean']:+.5f} "
                f"CI[{st['seed_ci_t39'][0]:+.5f}, {st['seed_ci_t39'][1]:+.5f}] "
                f"wins={st['seed_wins']}/40 p_adj={gd['p_adj']:.4g}"
            )
        else:
            st = gd["stats"]
            print(
                f"{g} (tanh_asym): {'PASS' if gd['passed'] else 'FAIL'} | "
                f"mean={st['mean']:+.5f} CI[{st['seed_ci_t39'][0]:+.5f}, {st['seed_ci_t39'][1]:+.5f}] "
                f"wins={st['seed_wins']}/40 H_lin={gd['per_bench_mean']['H_lin']:+.5f} "
                f"H_nl={gd['per_bench_mean']['H_nl']:+.5f} p_adj={gd['p_adj']:.4g}"
            )
    print(f"HB (Holm-Bonferroni): {'PASS' if primary['HB']['passed'] else 'FAIL'} | adj_p={primary['HB']['adj_p']}")
    print(f"Leave-one-seed-out flips: {loso['n_flips']}")
    print("-" * 72)
    print("D1 All-Arm L=1000 Summary (E_norm | S_norm | E_traj | E_R2 | mean D_chaos_init):")
    for arm in ARMS:
        bd = d1_arms[arm]["by_dwell"]["1000"]
        print(
            f"  {arm:16s}: E_norm={bd['e_norm']['mean']:+.5f} | S_norm={bd['s_norm']['mean']:+.5f} | "
            f"E_traj={bd['e_traj']['mean']:+.5f} | E_R2={bd['e_r2']['mean']:+.5f} | "
            f"D_chaos_init={bd['mean_d_chaos_init']['mean']:.5f}"
        )


if __name__ == "__main__":
    main()
