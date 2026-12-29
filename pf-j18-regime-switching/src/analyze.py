"""PF-J18 analysis: exact 1/3 equal-benchmark per-seed aggregation (Section 6),
pre-registered Z1-Z6 + top-level HB Holm-Bonferroni gate (Section 7),
firewalled K1 (cal sensitivity), K2 (trace-capped RLS), K3 (oracle regret & transients), and plot.
Protocol commit: 9e07158d1bc5d1716569e01e5a898acf515bf412.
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

PROTOCOL_COMMIT = "9e07158d1bc5d1716569e01e5a898acf515bf412"
T_CRIT_39 = 2.0226909200367604
SEEDS = list(range(10201, 10241))

PRIMARY_ARMS = [
    "unrot_hybrid_50_50",
    "hedge_two_n40",
    "hedge_two_n56_isomac",
    "concat_n80_adapt_q",
    "unrot_harmonic_pure",
    "unrot_broadband_ortho",
    "oracle_boundary_n80",
]
SWITCH_BENCHES = [
    "S1_switch_std",
    "S2_switch_fast_inv",
    "S3_switch_asym_dwell",
]
Z5_COMPARATORS = [
    "unrot_harmonic_pure",
    "unrot_broadband_ortho",
    "hedge_two_n40",
    "hedge_two_n56_isomac",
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
        for k in ("g", "q", "r2", "mse", "eq", "r2_harm_blks", "r2_broad_blks", "r2_trans100", "r2_steady", "mean_tanh_slope", "mean_switch_latency"):
            r[k] = float(r[k])
        for k in ("seed", "feature_mac", "readout_mac", "mac_step", "nnz_W", "memory_floats"):
            r[k] = int(r[k])
        r["block_r2"] = [float(x) for x in r["block_r2"].split(";")]
    return rows


def paired_delta(idx, a, b, benches, metric="eq"):
    """Exact Section 6 equal-benchmark per-seed aggregation (1/len(benches) per bench per seed)."""
    per_seed = []
    for s in SEEDS:
        vals = [idx[(s, be, a)][metric] - idx[(s, be, b)][metric] for be in benches]
        per_seed.append(float(np.mean(vals)))
    ps = np.array(per_seed, dtype=float)
    pm = float(ps.mean())
    se_seed = float(ps.std(ddof=1) / math.sqrt(len(ps)))
    t_stat = (pm / se_seed) if se_seed > 0 else (math.inf if pm != 0 else 0.0)
    return dict(
        mean=pm,
        se_seed=se_seed,
        t_stat=t_stat,
        p_two_sided=t_two_sided_p(t_stat, df=len(SEEDS) - 1),
        seed_ci_t39=[pm - T_CRIT_39 * se_seed, pm + T_CRIT_39 * se_seed],
        seed_wins=int((ps > 0).sum()),
        n_seeds=int(len(ps)),
    )


def dir_p(d):
    return d["p_two_sided"] if d["mean"] > 0.0 else 1.0


def evaluate_gates(idx, hyb="unrot_hybrid_50_50", hp="unrot_harmonic_pure", bo="unrot_broadband_ortho"):
    # Z1: Beats BOTH pure N=80 specialists at exact matched (g_shared, q_shared)
    z1_hp = paired_delta(idx, hyb, hp, SWITCH_BENCHES, metric="eq")
    z1_bo = paired_delta(idx, hyb, bo, SWITCH_BENCHES, metric="eq")
    z1_hp_pb = {b: paired_delta(idx, hyb, hp, [b], metric="eq") for b in SWITCH_BENCHES}
    z1_bo_pb = {b: paired_delta(idx, hyb, bo, [b], metric="eq") for b in SWITCH_BENCHES}
    z1_trig = bool(
        (z1_hp["mean"] < 0.05)
        or (z1_hp["seed_ci_t39"][0] <= 0.0)
        or any(d["mean"] <= 0.0 for d in z1_hp_pb.values())
        or (z1_bo["mean"] < 0.02)
        or (z1_bo["seed_ci_t39"][0] <= 0.0)
        or any(d["mean"] <= 0.0 for d in z1_bo_pb.values())
    )

    # Z2: Beats iso-dimension Fixed-Share Hedge hedge_two_n40 (0.52x MAC)
    z2 = paired_delta(idx, hyb, "hedge_two_n40", SWITCH_BENCHES, metric="eq")
    z2_pb = {b: paired_delta(idx, hyb, "hedge_two_n40", [b], metric="eq") for b in SWITCH_BENCHES}
    z2_trig = bool(
        (z2["mean"] < 0.02)
        or (z2["seed_ci_t39"][0] <= 0.0)
        or any(d["mean"] <= 0.0 for d in z2_pb.values())
    )

    # Z3: Beats exact iso-MAC Fixed-Share Hedge hedge_two_n56_isomac (0.996x MAC)
    z3 = paired_delta(idx, hyb, "hedge_two_n56_isomac", SWITCH_BENCHES, metric="eq")
    z3_pb = {b: paired_delta(idx, hyb, "hedge_two_n56_isomac", [b], metric="eq") for b in SWITCH_BENCHES}
    z3_trig = bool(
        (z3["mean"] < 0.02)
        or (z3["seed_ci_t39"][0] <= 0.0)
        or any(d["mean"] <= 0.0 for d in z3_pb.values())
    )

    # Z4: Non-inferiority vs unconstrained switching-calibrated concat_n80_adapt_q
    z4 = paired_delta(idx, hyb, "concat_n80_adapt_q", SWITCH_BENCHES, metric="eq")
    z4_trig = bool((z4["mean"] < -0.01) or (z4["seed_ci_t39"][0] <= -0.01))

    # Z5: Out-of-schedule switching generalization on BOTH S2 and S3 vs all 4 non-concat comparators
    comp_map = [hp, bo, "hedge_two_n40", "hedge_two_n56_isomac"]
    z5_cells = {}
    for bench in ("S2_switch_fast_inv", "S3_switch_asym_dwell"):
        for c_arm in comp_map:
            z5_cells[f"{bench[:2]}_vs_{c_arm}"] = paired_delta(idx, hyb, c_arm, [bench], metric="eq")
    z5_trig = any((d["mean"] < 0.01) or (d["seed_ci_t39"][0] <= 0.0) for d in z5_cells.values())

    # Z6: No single-regime collapse (equal-benchmark 1/3 aggregate of r2_broad_blks and r2_harm_blks)
    z6_br = paired_delta(idx, hyb, bo, SWITCH_BENCHES, metric="r2_broad_blks")
    z6_hm = paired_delta(idx, hyb, bo, SWITCH_BENCHES, metric="r2_harm_blks")
    z6_trig = bool(
        (z6_br["mean"] < -0.10)
        or (z6_br["seed_ci_t39"][0] <= -0.10)
        or (z6_hm["mean"] < 0.03)
        or (z6_hm["seed_ci_t39"][0] <= 0.0)
    )

    # HB: Separate top-level Holm-Bonferroni gate across the 5 directional superiority gates
    raw_p = dict(
        Z1=max(dir_p(z1_hp), dir_p(z1_bo)),
        Z2=dir_p(z2),
        Z3=dir_p(z3),
        Z5=max(dir_p(d) for d in z5_cells.values()),
        Z6_harm=dir_p(z6_hm),
    )
    holm_p = holm_bonferroni(raw_p)
    hb_trig = not all(p < 0.05 for p in holm_p.values())

    falsifiers = {
        "Z1_vs_pure_specialists": dict(
            triggered=z1_trig,
            vs_hp=round(z1_hp["mean"], 4),
            vs_hp_ci=[round(x, 4) for x in z1_hp["seed_ci_t39"]],
            vs_hp_wins=z1_hp["seed_wins"],
            vs_hp_per_bench={b[:2]: round(z1_hp_pb[b]["mean"], 4) for b in SWITCH_BENCHES},
            vs_bo=round(z1_bo["mean"], 4),
            vs_bo_ci=[round(x, 4) for x in z1_bo["seed_ci_t39"]],
            vs_bo_wins=z1_bo["seed_wins"],
            vs_bo_per_bench={b[:2]: round(z1_bo_pb[b]["mean"], 4) for b in SWITCH_BENCHES},
        ),
        "Z2_vs_hedge_two_n40": dict(
            triggered=z2_trig,
            delta=round(z2["mean"], 4),
            t39_ci=[round(x, 4) for x in z2["seed_ci_t39"]],
            seed_wins=z2["seed_wins"],
            per_bench={b[:2]: round(z2_pb[b]["mean"], 4) for b in SWITCH_BENCHES},
        ),
        "Z3_vs_hedge_two_n56_isomac": dict(
            triggered=z3_trig,
            delta=round(z3["mean"], 4),
            t39_ci=[round(x, 4) for x in z3["seed_ci_t39"]],
            seed_wins=z3["seed_wins"],
            per_bench={b[:2]: round(z3_pb[b]["mean"], 4) for b in SWITCH_BENCHES},
        ),
        "Z4_noninf_concat_n80_adapt_q": dict(
            triggered=z4_trig,
            delta=round(z4["mean"], 4),
            t39_ci=[round(x, 4) for x in z4["seed_ci_t39"]],
            seed_wins=z4["seed_wins"],
        ),
        "Z5_out_of_schedule_S2_S3": dict(
            triggered=z5_trig,
            cells={
                k: dict(
                    mean=round(d["mean"], 4),
                    t39_ci=[round(x, 4) for x in d["seed_ci_t39"]],
                    seed_wins=d["seed_wins"],
                )
                for k, d in z5_cells.items()
            },
        ),
        "Z6_balanced_regime_blocks": dict(
            triggered=z6_trig,
            broad_vs_bo=round(z6_br["mean"], 4),
            broad_ci=[round(x, 4) for x in z6_br["seed_ci_t39"]],
            broad_wins=z6_br["seed_wins"],
            harm_vs_bo=round(z6_hm["mean"], 4),
            harm_ci=[round(x, 4) for x in z6_hm["seed_ci_t39"]],
            harm_wins=z6_hm["seed_wins"],
        ),
        "HB_holm_bonferroni": dict(
            triggered=hb_trig,
            raw_p=raw_p,
            adj_p=holm_p,
        ),
    }
    trig = [k for k, v in falsifiers.items() if v["triggered"]]
    return falsifiers, trig


def make_plot(means, k1_means, k2_means):
    fig, axes = plt.subplots(2, 2, figsize=(14.0, 9.6))
    fig.suptitle(
        "PF-J18: Single-Episode Regime Switching (S1–S3) — Unrotated 2x2 tanh Hybrid vs Switching-Aware Baselines\n"
        "Protocol 9e07158 (40 fresh seeds 10201–10240 | extended q to 1.0 | 1/3 equal-benchmark aggregate | K1–K3 firewalled)",
        fontsize=10.2,
        fontweight="bold",
    )
    short = {
        "unrot_hybrid_50_50": "hyb_50\n(PRI 1x)",
        "hedge_two_n40": "hedge_40\n(0.52x)",
        "hedge_two_n56_isomac": "hedge_56\n(1.00x)",
        "concat_n80_adapt_q": "concat_q\n(1.00x)",
        "unrot_harmonic_pure": "harm_80\n(1.00x)",
        "unrot_broadband_ortho": "broad_80\n(1.00x)",
        "oracle_boundary_n80": "oracle\n(ref)",
    }

    # Panel A: Equal-Block R² across S1, S2, S3 (Primary Arms)
    ax = axes[0, 0]
    x = np.arange(len(PRIMARY_ARMS))
    w = 0.25
    for j, (bk, lab, col) in enumerate([
        ("S1_switch_std", "S1 Std (4x1000)", "#4c78a8"),
        ("S2_switch_fast_inv", "S2 Fast/Inv (8x500)", "#f58518"),
        ("S3_switch_asym_dwell", "S3 Asym Dwell", "#54a24b"),
    ]):
        vals = [means[a][bk] for a in PRIMARY_ARMS]
        ax.bar(x + (j - 1) * w, vals, w, label=lab, color=col, alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels([short[a] for a in PRIMARY_ARMS], fontsize=7.6)
    ax.set_ylabel("Equal-Block R²")
    ax.set_title("A. Primary Switching Benchmarks S1, S2, S3 (Equal-Block R²)")
    ax.set_ylim(0.0, 0.67)
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=7.6, loc="upper left", ncol=3, framealpha=0.92)

    # Panel B: Harmonic Blocks vs Broadband Blocks (Z6 Regime Balance)
    ax = axes[0, 1]
    w2 = 0.35
    vh = [means[a]["r2_harm_blks"] for a in PRIMARY_ARMS]
    vb = [means[a]["r2_broad_blks"] for a in PRIMARY_ARMS]
    ax.bar(x - w2 / 2, vh, w2, label="Harmonic Blocks (noisy)", color="#d62728", alpha=0.88)
    ax.bar(x + w2 / 2, vb, w2, label="Broadband Blocks (AR2)", color="#1f77b4", alpha=0.88)
    ax.set_xticks(x)
    ax.set_xticklabels([short[a] for a in PRIMARY_ARMS], fontsize=7.6)
    ax.set_ylabel("Equal-Benchmark R² (1/3 each)")
    ax.set_title("B. Regime Split: Harmonic vs Broadband Blocks (Z6)")
    ax.set_ylim(-0.10, 1.08)
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=8.0, loc="upper left", ncol=2, framealpha=0.92)

    # Panel C: Post-Switch Transient (first 100 steps) vs Steady-State (K3)
    ax = axes[1, 0]
    vt = [means[a]["r2_trans100"] for a in PRIMARY_ARMS]
    vs = [means[a]["r2_steady"] for a in PRIMARY_ARMS]
    ax.bar(x - w2 / 2, vt, w2, label="Post-Switch First 100 Steps", color="#9467bd", alpha=0.88)
    ax.bar(x + w2 / 2, vs, w2, label="Late-Block Steady (100+)", color="#2ca02c", alpha=0.88)
    ax.set_xticks(x)
    ax.set_xticklabels([short[a] for a in PRIMARY_ARMS], fontsize=7.6)
    ax.set_ylabel("Equal-Benchmark R²")
    ax.set_title("C. Firewalled K3: Post-Switch Transient vs Late-Block Steady")
    ax.set_ylim(0.0, 0.72)
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=7.8, loc="upper left", ncol=2, framealpha=0.92)

    # Panel D: Compute-Performance Pareto (MAC/step vs Equal-Benchmark R²)
    ax = axes[1, 1]
    all_pts = [(a, means[a]["mac"], means[a]["eq_all"]) for a in PRIMARY_ARMS]
    all_pts.append(("concat_n80_rls", k2_means["concat_n80_rls"]["mac"], k2_means["concat_n80_rls"]["eq_all"]))
    all_pts.append(("k1_stat_hyb50", k1_means["k1_stat_unrot_hybrid_50_50"]["mac"], k1_means["k1_stat_unrot_hybrid_50_50"]["eq_all"]))

    p_cols = {
        "unrot_hybrid_50_50": "#1f77b4",
        "hedge_two_n40": "#2ca02c",
        "hedge_two_n56_isomac": "#17becf",
        "concat_n80_adapt_q": "#9467bd",
        "unrot_harmonic_pure": "#d62728",
        "unrot_broadband_ortho": "#ff7f0e",
        "oracle_boundary_n80": "#333333",
        "concat_n80_rls": "#8c564b",
        "k1_stat_hyb50": "#7f7f7f",
    }
    p_labs = {
        "unrot_hybrid_50_50": "hyb_50 (PRI)",
        "hedge_two_n40": "hedge_40 (0.52x)",
        "hedge_two_n56_isomac": "hedge_56 (1.00x)",
        "concat_n80_adapt_q": "concat_q",
        "unrot_harmonic_pure": "harm_80",
        "unrot_broadband_ortho": "broad_80",
        "oracle_boundary_n80": "oracle (ref)",
        "concat_n80_rls": "K2 RLS (1.48x)",
        "k1_stat_hyb50": "K1 stat-cal hyb50",
    }
    offsets = {
        "unrot_hybrid_50_50": (-76, -8),
        "hedge_two_n40": (10, -4),
        "hedge_two_n56_isomac": (-80, 10),
        "concat_n80_adapt_q": (10, 6),
        "unrot_harmonic_pure": (10, -4),
        "unrot_broadband_ortho": (-72, -12),
        "oracle_boundary_n80": (10, -4),
        "concat_n80_rls": (-78, 12),
        "k1_stat_hyb50": (10, -4),
    }
    for name, mx, my in all_pts:
        mk = "*" if name == "unrot_hybrid_50_50" else ("^" if name == "oracle_boundary_n80" else "o")
        sz = 190 if name == "unrot_hybrid_50_50" else 76
        ax.scatter(mx / 1000.0, my, c=p_cols[name], s=sz, marker=mk, zorder=4)
        dx, dy = offsets[name]
        ax.annotate(
            p_labs[name],
            (mx / 1000.0, my),
            textcoords="offset points",
            xytext=(dx, dy),
            fontsize=7.3,
            arrowprops=dict(arrowstyle="-", color="#888888", lw=0.6),
        )
    ax.set_xlabel("Total Compute Proxy (k MAC/step)")
    ax.set_ylabel("Equal-Benchmark R² (S1+S2+S3, 1/3 each)")
    ax.set_title("D. Compute vs Switching Accuracy (Primary + K1/K2 Firewalled)")
    ax.set_xlim(5.5, 22.0)
    ax.set_ylim(0.305, 0.575)
    ax.grid(True, alpha=0.3)

    plt.tight_layout(rect=[0, 0, 1, 0.93])
    out_path = os.path.join(RES, "pf_j18_plot.png")
    plt.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def main():
    rows = load_csv(os.path.join(RES, "trials.csv"))
    k1_rows = load_csv(os.path.join(RES, "k1_cal_sensitivity_trials.csv"))
    k2_rows = load_csv(os.path.join(RES, "k2_rls_forgetting_trials.csv"))

    idx = {(r["seed"], r["bench"], r["arm"]): r for r in rows}
    k1_idx = {(r["seed"], r["bench"], r["arm"]): r for r in k1_rows}
    k2_idx = {(r["seed"], r["bench"], r["arm"]): r for r in k2_rows}

    def summarize(data, arm_list):
        out = {}
        for a in arm_list:
            sel = [r for r in data if r["arm"] == a]
            d = dict(
                eq_all=float(np.mean([np.mean([r["eq"] for r in sel if r["bench"] == bk]) for bk in SWITCH_BENCHES])),
                r2_all=float(np.mean([np.mean([r["r2"] for r in sel if r["bench"] == bk]) for bk in SWITCH_BENCHES])),
                r2_harm_blks=float(np.mean([np.mean([r["r2_harm_blks"] for r in sel if r["bench"] == bk]) for bk in SWITCH_BENCHES])),
                r2_broad_blks=float(np.mean([np.mean([r["r2_broad_blks"] for r in sel if r["bench"] == bk]) for bk in SWITCH_BENCHES])),
                r2_trans100=float(np.mean([np.mean([r["r2_trans100"] for r in sel if r["bench"] == bk]) for bk in SWITCH_BENCHES])),
                r2_steady=float(np.mean([np.mean([r["r2_steady"] for r in sel if r["bench"] == bk]) for bk in SWITCH_BENCHES])),
                mean_tanh_slope=float(np.mean([r["mean_tanh_slope"] for r in sel])),
                mean_switch_latency=float(np.mean([r["mean_switch_latency"] for r in sel])),
                mac=float(np.mean([r["mac_step"] for r in sel])),
                mem=int(sel[0]["memory_floats"]),
            )
            for bk in SWITCH_BENCHES:
                sb = [r for r in sel if r["bench"] == bk]
                d[bk] = float(np.mean([r["eq"] for r in sb]))
                d[bk + "_r2"] = float(np.mean([r["r2"] for r in sb]))
                d[bk + "_lat"] = float(np.mean([r["mean_switch_latency"] for r in sb]))
            out[a] = d
        return out

    means = summarize(rows, PRIMARY_ARMS)
    k1_arms = sorted({r["arm"] for r in k1_rows})
    k1_means = summarize(k1_rows, k1_arms)
    k2_means = summarize(k2_rows, ["concat_n80_rls"])

    # Primary gates Z1-Z6 + HB
    falsifiers, trig = evaluate_gates(idx)

    # Firewalled K1: independent S1 & stationary H1+H2 sensitivity checks
    k1_comb = dict(idx)
    k1_comb.update(k1_idx)
    k1_indep_f, k1_indep_trig = evaluate_gates(
        k1_comb,
        hyb="k1_indep_unrot_hybrid_50_50",
        hp="k1_indep_unrot_harmonic_pure",
        bo="k1_indep_unrot_broadband_ortho",
    )
    k1_stat_delta = dict(
        hyb_sw_minus_stat=paired_delta(k1_comb, "unrot_hybrid_50_50", "k1_stat_unrot_hybrid_50_50", SWITCH_BENCHES, metric="eq"),
        hp_sw_minus_stat=paired_delta(k1_comb, "unrot_harmonic_pure", "k1_stat_unrot_harmonic_pure", SWITCH_BENCHES, metric="eq"),
        bo_sw_minus_stat=paired_delta(k1_comb, "unrot_broadband_ortho", "k1_stat_unrot_broadband_ortho", SWITCH_BENCHES, metric="eq"),
    )

    # Firewalled K2: concat_n80_rls vs unrot_hybrid_50_50 and hedge_two_n56_isomac
    k2_comb = dict(idx)
    k2_comb.update(k2_idx)
    k2_deltas = dict(
        hyb_minus_rls=paired_delta(k2_comb, "unrot_hybrid_50_50", "concat_n80_rls", SWITCH_BENCHES, metric="eq"),
        hedge56_minus_rls=paired_delta(k2_comb, "hedge_two_n56_isomac", "concat_n80_rls", SWITCH_BENCHES, metric="eq"),
    )

    # Firewalled K3: Oracle regret across all non-oracle arms
    k3_oracle_regret = {
        a: paired_delta(idx, a, "oracle_boundary_n80", SWITCH_BENCHES, metric="eq")
        for a in PRIMARY_ARMS
        if a != "oracle_boundary_n80"
    }

    summary = dict(
        protocol_commit=PROTOCOL_COMMIT,
        primary_rows=len(rows),
        k1_rows=len(k1_rows),
        k2_rows=len(k2_rows),
        passed_all=(len(trig) == 0),
        triggered=trig,
        falsifiers=falsifiers,
        means=means,
        k1_means=k1_means,
        k2_means=k2_means,
        diagnostics_firewalled=dict(
            K1_indep_passed_all=(len(k1_indep_trig) == 0),
            K1_indep_triggered=k1_indep_trig,
            K1_indep_falsifiers=k1_indep_f,
            K1_switching_minus_stationary_cal=k1_stat_delta,
            K2_rls_deltas=k2_deltas,
            K3_oracle_regret=k3_oracle_regret,
        ),
    )
    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    plot_path = make_plot(means, k1_means, k2_means)

    print("=== PF-J18 SINGLE-EPISODE REGIME SWITCHING PRIMARY VERDICT (Z1-Z6 + HB) ===")
    print("PASSED ALL:", (len(trig) == 0), "| TRIGGERED:", trig)
    for k, v in falsifiers.items():
        print(f"  {k}: {'FAIL' if v['triggered'] else 'pass'} -> {v}")

    print("\n=== PRIMARY ARM MEANS (10201-10240, Equal-Benchmark 1/3 Aggregate) ===")
    print(f"{'arm':24s} {'All_eq':>7s} {'S1_eq':>7s} {'S2_eq':>7s} {'S3_eq':>7s} {'Harm':>7s} {'Broad':>7s} {'Tr100':>7s} {'Stdy':>7s} {'Lat':>5s} {'MAC':>6s}")
    for a in PRIMARY_ARMS:
        v = means[a]
        lat = f"{v['mean_switch_latency']:5.1f}" if v["mean_switch_latency"] >= 0 else "   - "
        print(
            f"{a:24s} {v['eq_all']:7.4f} {v['S1_switch_std']:7.4f} {v['S2_switch_fast_inv']:7.4f} {v['S3_switch_asym_dwell']:7.4f} "
            f"{v['r2_harm_blks']:7.4f} {v['r2_broad_blks']:7.4f} {v['r2_trans100']:7.4f} {v['r2_steady']:7.4f} {lat} {v['mac']:6.0f}"
        )

    print("\n=== K1 FIREWALLED: Independent S1 & Stationary H1+H2 Calibration Sensitivity ===")
    print("K1 indep PASSED ALL:", (len(k1_indep_trig) == 0), "| TRIGGERED:", k1_indep_trig)
    for k, d in k1_stat_delta.items():
        ci = d["seed_ci_t39"]
        print(f"  {k:22s}: {d['mean']:+.4f}  t39_CI=[{ci[0]:+.4f}, {ci[1]:+.4f}]  wins={d['seed_wins']}/40")

    print("\n=== K2 FIREWALLED: Trace-Capped Forgetting RLS (19,680 MAC 1.48x) ===")
    v = k2_means["concat_n80_rls"]
    print(f"  concat_n80_rls: all={v['eq_all']:.4f} S1={v['S1_switch_std']:.4f} S2={v['S2_switch_fast_inv']:.4f} S3={v['S3_switch_asym_dwell']:.4f}")
    for k, d in k2_deltas.items():
        ci = d["seed_ci_t39"]
        print(f"  {k:22s}: {d['mean']:+.4f}  t39_CI=[{ci[0]:+.4f}, {ci[1]:+.4f}]  wins={d['seed_wins']}/40")

    print("\n=== K3 FIREWALLED: Oracle Regret (arm - oracle_boundary_n80) ===")
    for a, d in k3_oracle_regret.items():
        ci = d["seed_ci_t39"]
        print(f"  {a:24s}: {d['mean']:+.4f}  t39_CI=[{ci[0]:+.4f}, {ci[1]:+.4f}]")
    print("\nPlot saved:", plot_path)


if __name__ == "__main__":
    main()
