"""PF-J26 Analysis, Pre-Registered Gates (H1-H6 + HB), Firewalled Diagnostics (N1-N4),
Full 7-Gate Leave-One-Seed-Out Stability (H1-H6 + HB), and 4-Panel Plot.

Implements frozen pre-code GO protocol 180bf82547ca609a33e2e0ab1674abcb01df8cba
verbatim with exact closed-form Student-t p-values (odd df = 39 for primary n = 40;
even df = 38 for n = 39 LOSO subsets).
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

PROTOCOL_COMMIT = "180bf82547ca609a33e2e0ab1674abcb01df8cba"
PROTOCOL_BLOB = "662c06929af50c3b193cc2b7a565c2f6666277d4"

SEEDS = list(range(18201, 18241))
N_SEEDS = len(SEEDS)
T_CRIT_39 = 2.0226909200367604
T_CRIT_38 = 2.024394163911969

ARMS = [
    "hedge_spec_n48_nofreeze",
    "two_n48_shared_kalman",
    "two_n48_shared_2q_kalman",
    "two_n32_shared_kalman",
    "two_n48_mean_unfrozen",
    "hedge_spec_n48_freeze",
]
SHARED_ARMS = [
    "two_n48_shared_kalman",
    "two_n48_shared_2q_kalman",
    "two_n32_shared_kalman",
]
BENCHES = [
    "T1_tune_balanced",
    "T2_untuned_asymmetric",
    "T3_untuned_fast_uneven",
]
UNTUNED_BENCHES = ["T2_untuned_asymmetric", "T3_untuned_fast_uneven"]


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
    lo = mean - t_crit * se
    hi = mean + t_crit * se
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
    return 1.0 if st["mean"] <= 0.0 else float(st["p_two_sided"])


def holm_bonferroni(p_dict):
    items = sorted(p_dict.items(), key=lambda kv: kv[1])
    m = len(items)
    adj = {}
    running_max = 0.0
    for idx, (k, p) in enumerate(items):
        val = min(1.0, (m - idx) * float(p))
        running_max = max(running_max, val)
        adj[k] = running_max
    return adj


def load_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def evaluate_gates(seeds, idx):
    df = len(seeds) - 1
    prim = "hedge_spec_n48_nofreeze"

    def vec_all(arm, col="eq"):
        return np.array(
            [sum(idx[(s, arm, b)][col] for b in BENCHES) / 3.0 for s in seeds],
            dtype=float,
        )

    def vec_b(arm, bench, col="eq"):
        return np.array([idx[(s, arm, bench)][col] for s in seeds], dtype=float)

    # H1: nofreeze vs two_n48_shared_kalman on T1+T2+T3 eq
    st_h1 = seed_stats(vec_all(prim) - vec_all("two_n48_shared_kalman"), df=df)
    h1_per_b = {b: float(np.mean(vec_b(prim, b) - vec_b("two_n48_shared_kalman", b))) for b in BENCHES}
    h1_pass = bool(st_h1["mean"] >= 0.03 and st_h1["seed_ci_t39"][0] > 0.0 and all(v > 0.0 for v in h1_per_b.values()))
    p_h1 = dir_p(st_h1)

    # H2: nofreeze vs two_n48_shared_2q_kalman and two_n32_shared_kalman on T1+T2+T3 eq
    h2_comps = {}
    h2_pass = True
    for c in ("two_n48_shared_2q_kalman", "two_n32_shared_kalman"):
        st_d = seed_stats(vec_all(prim) - vec_all(c), df=df)
        pb = {b: float(np.mean(vec_b(prim, b) - vec_b(c, b))) for b in BENCHES}
        ok = bool(st_d["mean"] >= 0.03 and st_d["seed_ci_t39"][0] > 0.0 and all(v > 0.0 for v in pb.values()))
        h2_comps[c] = dict(passed=ok, stats=st_d, per_bench_mean=pb, p_dir=dir_p(st_d))
        if not ok:
            h2_pass = False
    p_h2 = max(h2_comps[c]["p_dir"] for c in h2_comps)

    # H3: untuned T2 and T3 individually vs all 3 shared controls (6 cells)
    h3_cells = {}
    h3_pass = True
    for b in UNTUNED_BENCHES:
        for c in SHARED_ARMS:
            key = f"{b}__vs__{c}"
            st_d = seed_stats(vec_b(prim, b) - vec_b(c, b), df=df)
            ok = bool(st_d["mean"] >= 0.02 and st_d["seed_ci_t39"][0] > 0.0)
            h3_cells[key] = dict(passed=ok, stats=st_d, p_dir=dir_p(st_d))
            if not ok:
                h3_pass = False
    p_h3 = max(h3_cells[k]["p_dir"] for k in h3_cells)

    # H4: nofreeze vs two_n48_mean_unfrozen on T1+T2+T3 eq
    st_h4 = seed_stats(vec_all(prim) - vec_all("two_n48_mean_unfrozen"), df=df)
    h4_per_b = {b: float(np.mean(vec_b(prim, b) - vec_b("two_n48_mean_unfrozen", b))) for b in BENCHES}
    h4_pass = bool(st_h4["mean"] >= 0.02 and st_h4["seed_ci_t39"][0] > 0.0 and all(v > 0.0 for v in h4_per_b.values()))
    p_h4 = dir_p(st_h4)

    # H5: non-inferiority vs hedge_spec_n48_freeze on T1+T2+T3 eq (not in HB)
    st_h5 = seed_stats(vec_all(prim) - vec_all("hedge_spec_n48_freeze"), df=df)
    h5_pass = bool(st_h5["mean"] >= -0.01 and st_h5["seed_ci_t39"][0] > -0.01)

    # H6: regime balance & non-collapse guard on r2_harm_blks & r2_broad_blks
    h6_regs = {}
    h6_pass = True
    for rname, col in (("harm", "r2_harm_blks"), ("broad", "r2_broad_blks")):
        st_abs = seed_stats(vec_all(prim, col), df=df)
        st_diff = seed_stats(vec_all(prim, col) - vec_all("two_n48_shared_kalman", col), df=df)
        ok = bool(
            st_abs["mean"] >= 0.30
            and st_abs["seed_ci_t39"][0] > 0.25
            and st_diff["mean"] >= -0.02
            and st_diff["seed_ci_t39"][0] > -0.02
        )
        h6_regs[rname] = dict(passed=ok, primary_abs=st_abs, diff_vs_shared_n48=st_diff)
        if not ok:
            h6_pass = False

    # HB: Holm-Bonferroni across 4 directional superiority p-values (H1, H2, H3, H4)
    raw_p = dict(H1=p_h1, H2=p_h2, H3=p_h3, H4=p_h4)
    adj_p = holm_bonferroni(raw_p)
    hb_pass = bool(all(v < 0.05 for v in adj_p.values()))

    flags = dict(H1=h1_pass, H2=h2_pass, H3=h3_pass, H4=h4_pass, H5=h5_pass, H6=h6_pass, HB=hb_pass)
    gates = dict(
        H1=dict(passed=h1_pass, stats=st_h1, per_bench_mean=h1_per_b, p_dir=p_h1, p_adj=adj_p["H1"]),
        H2=dict(passed=h2_pass, comparators=h2_comps, p_dir=p_h2, p_adj=adj_p["H2"]),
        H3=dict(passed=h3_pass, cells=h3_cells, p_dir=p_h3, p_adj=adj_p["H3"]),
        H4=dict(passed=h4_pass, stats=st_h4, per_bench_mean=h4_per_b, p_dir=p_h4, p_adj=adj_p["H4"]),
        H5=dict(passed=h5_pass, stats=st_h5),
        H6=dict(passed=h6_pass, regimes=h6_regs),
        HB=dict(passed=hb_pass, raw_p=raw_p, adj_p=adj_p),
    )
    return flags, gates


def loso_check(idx, base_flags):
    """Full 7-gate leave-one-seed-out check across H1-H6 AND HB (n = 39, df = 38)."""
    flips = []
    for drop_s in SEEDS:
        sub = [s for s in SEEDS if s != drop_s]
        cur_flags, _ = evaluate_gates(sub, idx)
        for g, val in cur_flags.items():
            if val != base_flags[g]:
                flips.append((drop_s, g, base_flags[g], val))
    return dict(n_flips=len(flips), gates_checked=list(base_flags.keys()), flips=flips)


def make_plot(summary):
    if not HAS_MPL:
        print("[PF-J26] matplotlib not available; skipping plot.", flush=True)
        return

    fig, axes = plt.subplots(2, 2, figsize=(14.2, 9.6), dpi=150)
    short = {
        "hedge_spec_n48_nofreeze": "Hedge\nnofreeze\n(1.0x)",
        "two_n48_shared_kalman": "Shared\nN=96\n(1.94x)",
        "two_n48_shared_2q_kalman": "Shared\nN=96 2q\n(1.94x)",
        "two_n32_shared_kalman": "Shared\nN=64\n(0.87x)",
        "two_n48_mean_unfrozen": "Static\n0.5/0.5\n(1.0x)",
        "hedge_spec_n48_freeze": "Hedge\nfreeze\n(1.0x)",
    }
    colors = ["#1f77b4", "#d62728", "#e377c2", "#8c564b", "#ff7f0e", "#2ca02c"]
    x = np.arange(len(ARMS))

    # Panel A: T1+T2+T3 equal-benchmark R² across all 6 arms
    ax = axes[0, 0]
    means = [summary["arm_summary"][a]["all_eq"]["mean"] for a in ARMS]
    errs = [summary["arm_summary"][a]["all_eq"]["mean"] - summary["arm_summary"][a]["all_eq"]["seed_ci_t39"][0] for a in ARMS]
    ax.bar(x, means, 0.62, yerr=errs, capsize=3.5, color=colors, alpha=0.92, edgecolor="black", lw=0.6)
    ax.set_xticks(x)
    ax.set_xticklabels([short[a] for a in ARMS], fontsize=8.5)
    ax.set_ylabel("Equal-Block R² (1/3 T1+T2+T3, mean ± 95% CI)")
    ax.set_title("A. Primary 1/3 Equal-Benchmark Performance (72 Distinct Configs Each)")
    ax.grid(axis="y", alpha=0.25)

    # Panel B: Per-schedule breakdown (T1, untuned T2, untuned T3)
    ax = axes[0, 1]
    bw = 0.25
    for idx_b, (b, blab, alp) in enumerate([("T1_tune_balanced", "T1 (cal)", 0.95), ("T2_untuned_asymmetric", "T2 (untuned)", 0.65), ("T3_untuned_fast_uneven", "T3 (untuned)", 0.35)]):
        vals = [summary["arm_summary"][a][f"{b}_eq"]["mean"] for a in ARMS]
        ax.bar(x + (idx_b - 1) * bw, vals, bw, color=colors, alpha=alp, edgecolor="black", lw=0.5, label=blab)
    ax.set_xticks(x)
    ax.set_xticklabels([short[a] for a in ARMS], fontsize=8.5)
    ax.set_ylabel("Equal-Block R²")
    ax.set_title("B. Schedule Breakdown (T1 Calibrated vs Untuned T2 & T3)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    # Panel C: Regime balance (Harmonic vs Broadband blocks, 1/3 aggregate)
    ax = axes[1, 0]
    w = 0.34
    vh = [summary["arm_summary"][a]["all_harm"]["mean"] for a in ARMS]
    vb = [summary["arm_summary"][a]["all_broad"]["mean"] for a in ARMS]
    ax.bar(x - w / 2, vh, w, color="#1f77b4", alpha=0.85, edgecolor="black", lw=0.5, label="Harmonic blocks")
    ax.bar(x + w / 2, vb, w, color="#ff7f0e", alpha=0.85, edgecolor="black", lw=0.5, label="Broadband blocks")
    ax.axhline(0.30, color="black", ls="--", lw=0.9, label="H6 floor (0.30)")
    ax.set_xticks(x)
    ax.set_xticklabels([short[a] for a in ARMS], fontsize=8.5)
    ax.set_ylabel("Regime Block R² (1/3 T1+T2+T3)")
    ax.set_title("C. Regime Balance (H6 Non-Collapse Guard)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    # Panel D: Mechanistic decomposition & N1 grid-density check (paired deltas ± 95% CI)
    ax = axes[1, 1]
    d_items = [
        ("H1\nNoFrz−Sh96\n(72 vs 72)", summary["gates"]["H1"]["stats"]),
        ("H2a\nNoFrz−Sh2q\n(72 vs 72)", summary["gates"]["H2"]["comparators"]["two_n48_shared_2q_kalman"]["stats"]),
        ("H2b\nNoFrz−Sh64\n(72 vs 72)", summary["gates"]["H2"]["comparators"]["two_n32_shared_kalman"]["stats"]),
        ("H4\nNoFrz−Stat\n(routing)", summary["gates"]["H4"]["stats"]),
        ("N2\nStat−Sh96\n(split only)", summary["N2_decomposition"]["mean_unfrozen_minus_shared_n48"]),
        ("H5\nNoFrz−Frz\n(NI parity)", summary["gates"]["H5"]["stats"]),
        ("N1\nSh96(72)−\nSh96(48)", summary["N1_matched_knob"]["shared72_minus_shared_coarse48"]),
    ]
    dx = np.arange(len(d_items))
    dm = [st["mean"] for _, st in d_items]
    de = [st["mean"] - st["seed_ci_t39"][0] for _, st in d_items]
    dcols = ["#1f77b4", "#9467bd", "#8c564b", "#ff7f0e", "#17becf", "#2ca02c", "#7f7f7f"]
    ax.bar(dx, dm, 0.58, yerr=de, capsize=3, color=dcols, alpha=0.9, edgecolor="black", lw=0.6)
    ax.axhline(0.0, color="black", lw=0.8)
    ax.axhline(0.03, color="#1f77b4", ls=":", lw=0.9, label="+0.03 H1/H2 bar")
    ax.axhline(-0.01, color="#2ca02c", ls="--", lw=0.9, label="-0.01 H5 NI bar")
    ax.set_xticks(dx)
    ax.set_xticklabels([lb for lb, _ in d_items], fontsize=7.5)
    ax.set_ylabel("Paired Δ Equal-Block R² (95% t39 CI)")
    ax.set_title("D. Key Paired Deltas, Routing Decomposition & N1 Grid Check")
    ax.legend(fontsize=7.5)
    ax.grid(axis="y", alpha=0.25)

    verdict = summary["verdict"]
    fig.suptitle(
        f"PF-J26 Unfrozen Modular Fixed-Share Hedge vs Matched-Tuning Shared Kalman (n=40 seeds 18201-18240)\n{verdict}",
        fontsize=10.8,
        fontweight="bold",
    )
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out_png = os.path.join(RES, "pf_j26_hedge_matched_tuning.png")
    plt.savefig(out_png)
    plt.close(fig)
    print(f"[PF-J26] Saved figure: {out_png}", flush=True)


def main():
    assert abs(two_sided_p_t_odd(T_CRIT_39, 39) - 0.05) < 1e-10
    assert abs(two_sided_p_t_even(T_CRIT_38, 38) - 0.05) < 1e-10

    rows = load_csv(os.path.join(RES, "trials.csv"))
    n1_rows = load_csv(os.path.join(RES, "n1_matched_knob_trials.csv"))
    with open(os.path.join(RES, "calibration.json")) as f:
        cal = json.load(f)

    idx = {}
    for r in rows:
        idx[(int(r["seed"]), r["arm"], r["bench"])] = {
            k: float(v) for k, v in r.items() if k not in ("seed", "arm", "bench")
        }

    n1_idx = {}
    for r in n1_rows:
        n1_idx[(int(r["seed"]), r["variant"], r["bench"])] = {
            k: float(v) for k, v in r.items() if k not in ("seed", "variant", "bench")
        }

    def vec_all(arm, col="eq"):
        return np.array([sum(idx[(s, arm, b)][col] for b in BENCHES) / 3.0 for s in SEEDS], dtype=float)

    def vec_b(arm, bench, col="eq"):
        return np.array([idx[(s, arm, bench)][col] for s in SEEDS], dtype=float)

    def vec_n1_all(var, col="eq"):
        return np.array([sum(n1_idx[(s, var, b)][col] for b in BENCHES) / 3.0 for s in SEEDS], dtype=float)

    arm_summary = {}
    for arm in ARMS:
        entry = dict(
            all_eq=seed_stats(vec_all(arm, "eq")),
            all_pooled=seed_stats(vec_all(arm, "pooled_r2")),
            all_harm=seed_stats(vec_all(arm, "r2_harm_blks")),
            all_broad=seed_stats(vec_all(arm, "r2_broad_blks")),
            all_first=seed_stats(vec_all(arm, "r2_first_blks")),
            all_return100=seed_stats(vec_all(arm, "r2_return100")),
            all_steady=seed_stats(vec_all(arm, "r2_steady")),
            mean_tanh_slope=float(np.mean(vec_all(arm, "mean_tanh_slope"))),
            calibration=cal["arms"][arm],
        )
        for b in BENCHES:
            entry[f"{b}_eq"] = seed_stats(vec_b(arm, b, "eq"))
        lat_vals = vec_all(arm, "mean_switch_latency")
        if np.all(np.isfinite(lat_vals)):
            entry["mean_switch_latency"] = seed_stats(lat_vals)
        arm_summary[arm] = entry

    gate_flags, gates = evaluate_gates(SEEDS, idx)
    n_pass = sum(int(v) for v in gate_flags.values())
    n_tot = len(gate_flags)
    primary_pass = all(gate_flags.values())
    verdict = (
        f"PRIMARY PASSED ({n_pass}/{n_tot} passed)"
        if primary_pass
        else f"PRIMARY FAILED ({n_pass}/{n_tot} passed) — KILL-SWITCH EXECUTED"
    )

    loso = loso_check(idx, gate_flags)

    # Firewalled N1
    v_nf = vec_all("hedge_spec_n48_nofreeze")
    v_sh72 = vec_all("two_n48_shared_kalman")
    v_sh48 = vec_n1_all("shared_coarse48")
    v_shlk = vec_n1_all("shared_locked_to_nofreeze")
    n1_summary = dict(
        shared_coarse48_eq=seed_stats(v_sh48),
        shared_locked_to_nofreeze_eq=seed_stats(v_shlk),
        shared72_minus_shared_coarse48=seed_stats(v_sh72 - v_sh48),
        nofreeze_minus_shared_coarse48=seed_stats(v_nf - v_sh48),
        nofreeze_minus_shared_locked=seed_stats(v_nf - v_shlk),
        n1_coarse48_calibration=cal["n1_shared_coarse48"],
    )

    # Firewalled N2 decomposition
    v_mn = vec_all("two_n48_mean_unfrozen")
    v_fz = vec_all("hedge_spec_n48_freeze")
    n2_summary = dict(
        mean_unfrozen_minus_shared_n48=seed_stats(v_mn - v_sh72),
        nofreeze_minus_mean_unfrozen=seed_stats(v_nf - v_mn),
        freeze_minus_nofreeze=seed_stats(v_fz - v_nf),
    )

    # Firewalled N4 grid edges summary
    n4_edges = {}
    for arm in ARMS:
        ca = cal["arms"][arm]
        n4_edges[arm] = {k: v for k, v in ca.items() if k.endswith("_edge") or k.endswith("_star")}

    summary = dict(
        study="PF-J26",
        protocol_commit=PROTOCOL_COMMIT,
        protocol_blob=PROTOCOL_BLOB,
        n_seeds=N_SEEDS,
        seeds=[SEEDS[0], SEEDS[-1]],
        verdict=verdict,
        kill_switch_executed=not primary_pass,
        gate_flags=gate_flags,
        gates_passed=n_pass,
        gates_total=n_tot,
        gates=gates,
        leave_one_seed_out=loso,
        arm_summary=arm_summary,
        N1_matched_knob=n1_summary,
        N2_decomposition=n2_summary,
        N4_grid_edges=n4_edges,
    )

    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    make_plot(summary)

    print("=" * 78)
    print(f"PF-J26 VERDICT: {verdict}")
    print("=" * 78)
    st1 = gates["H1"]["stats"]
    pb1 = gates["H1"]["per_bench_mean"]
    print(
        f"H1 (vs shared N=96): {'PASS' if gate_flags['H1'] else 'FAIL'} | "
        f"{st1['mean']:+.4f} CI[{st1['seed_ci_t39'][0]:+.4f}, {st1['seed_ci_t39'][1]:+.4f}] "
        f"({st1['seed_wins']}/40) T1={pb1['T1_tune_balanced']:+.4f} T2={pb1['T2_untuned_asymmetric']:+.4f} "
        f"T3={pb1['T3_untuned_fast_uneven']:+.4f} p_adj={gates['H1']['p_adj']:.4g}"
    )
    print(f"H2 (vs shared 2q & N=64): {'PASS' if gate_flags['H2'] else 'FAIL'} | p_adj={gates['H2']['p_adj']:.4g}")
    for c, d in gates["H2"]["comparators"].items():
        st = d["stats"]
        pb = d["per_bench_mean"]
        print(
            f"   vs {c:24s}: {st['mean']:+.4f} CI[{st['seed_ci_t39'][0]:+.4f}, {st['seed_ci_t39'][1]:+.4f}] "
            f"({st['seed_wins']}/40) T1={pb['T1_tune_balanced']:+.4f} T2={pb['T2_untuned_asymmetric']:+.4f} "
            f"T3={pb['T3_untuned_fast_uneven']:+.4f} {'PASS' if d['passed'] else 'FAIL'}"
        )
    print(f"H3 (untuned T2 & T3 vs 3 shared): {'PASS' if gate_flags['H3'] else 'FAIL'} | p_adj={gates['H3']['p_adj']:.4g}")
    for k, d in gates["H3"]["cells"].items():
        st = d["stats"]
        print(
            f"   {k:52s}: {st['mean']:+.4f} CI[{st['seed_ci_t39'][0]:+.4f}, {st['seed_ci_t39'][1]:+.4f}] "
            f"({st['seed_wins']}/40) {'PASS' if d['passed'] else 'FAIL'}"
        )
    st4 = gates["H4"]["stats"]
    pb4 = gates["H4"]["per_bench_mean"]
    print(
        f"H4 (vs static 0.5/0.5 mean): {'PASS' if gate_flags['H4'] else 'FAIL'} | "
        f"{st4['mean']:+.4f} CI[{st4['seed_ci_t39'][0]:+.4f}, {st4['seed_ci_t39'][1]:+.4f}] "
        f"({st4['seed_wins']}/40) T1={pb4['T1_tune_balanced']:+.4f} T2={pb4['T2_untuned_asymmetric']:+.4f} "
        f"T3={pb4['T3_untuned_fast_uneven']:+.4f} p_adj={gates['H4']['p_adj']:.4g}"
    )
    st5 = gates["H5"]["stats"]
    print(
        f"H5 (NI vs Hedge freeze): {'PASS' if gate_flags['H5'] else 'FAIL'} | "
        f"{st5['mean']:+.4f} CI[{st5['seed_ci_t39'][0]:+.4f}, {st5['seed_ci_t39'][1]:+.4f}] ({st5['seed_wins']}/40)"
    )
    r_h = gates["H6"]["regimes"]["harm"]
    r_b = gates["H6"]["regimes"]["broad"]
    print(
        f"H6 (regime balance): {'PASS' if gate_flags['H6'] else 'FAIL'} | "
        f"harm={r_h['primary_abs']['mean']:.4f} (diff={r_h['diff_vs_shared_n48']['mean']:+.4f} [{r_h['diff_vs_shared_n48']['seed_ci_t39'][0]:+.4f}]), "
        f"broad={r_b['primary_abs']['mean']:.4f} (diff={r_b['diff_vs_shared_n48']['mean']:+.4f} [{r_b['diff_vs_shared_n48']['seed_ci_t39'][0]:+.4f}])"
    )
    print(f"HB: {'PASS' if gate_flags['HB'] else 'FAIL'} | adj_p={gates['HB']['adj_p']}")
    print(f"Leave-one-seed-out flips (all 7 gates): {loso['n_flips']}")
    print("-" * 78)
    print("Arm Means (1/3 All | T1 | T2 | T3 | Harm | Broad | First | Ret100 | Steady):")
    for a in ARMS:
        s_a = arm_summary[a]
        print(
            f"  {a:25s}: {s_a['all_eq']['mean']:.4f} | {s_a['T1_tune_balanced_eq']['mean']:.4f} | "
            f"{s_a['T2_untuned_asymmetric_eq']['mean']:.4f} | {s_a['T3_untuned_fast_uneven_eq']['mean']:.4f} | "
            f"{s_a['all_harm']['mean']:.4f} | {s_a['all_broad']['mean']:.4f} | "
            f"{s_a['all_first']['mean']:.4f} | {s_a['all_return100']['mean']:.4f} | {s_a['all_steady']['mean']:.4f}"
        )
    print("-" * 78)
    print(
        f"N1 Grid/Knob: shared72-shared48={n1_summary['shared72_minus_shared_coarse48']['mean']:+.4f} "
        f"[{n1_summary['shared72_minus_shared_coarse48']['seed_ci_t39'][0]:+.4f}, {n1_summary['shared72_minus_shared_coarse48']['seed_ci_t39'][1]:+.4f}] | "
        f"nofreeze-shared48={n1_summary['nofreeze_minus_shared_coarse48']['mean']:+.4f} | "
        f"nofreeze-locked={n1_summary['nofreeze_minus_shared_locked']['mean']:+.4f}"
    )
    print(
        f"N2 Split vs Routing: split(mean-sh96)={n2_summary['mean_unfrozen_minus_shared_n48']['mean']:+.4f} | "
        f"routing(nf-mean)={n2_summary['nofreeze_minus_mean_unfrozen']['mean']:+.4f} | "
        f"freeze-nofreeze={n2_summary['freeze_minus_nofreeze']['mean']:+.4f}"
    )


if __name__ == "__main__":
    main()
