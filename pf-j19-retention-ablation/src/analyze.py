"""PF-J19 analysis: exact 1/3 equal-benchmark per-seed aggregation (Section 6),
pre-registered M1-M6 + top-level HB Holm-Bonferroni gate (Section 7),
firewalled L1 (locked-knob sensitivity), L2 (2x2 & R-vs-P decomposition),
L3 (N_s=40 continuity), L4 (off_trace_P & regime telemetry), and plot.
Protocol commit: cce7a5b47241bcd27d262c825ba2a6594a4e3df2.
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

PROTOCOL_COMMIT = "cce7a5b47241bcd27d262c825ba2a6594a4e3df2"
T_CRIT_39 = 2.0226909200367604
SEEDS = list(range(11201, 11241))

PRIMARY_ARMS = [
    "hedge_spec_n48_freeze",
    "hedge_spec_n48_nofreeze",
    "hedge_spec_n48_r_only",
    "hedge_spec_n48_p_only",
    "hedge_hyb_n48_freeze",
    "hedge_hyb_n48_nofreeze",
    "two_n48_shared_kalman",
]
SWITCH_BENCHES = [
    "R1_ret_balanced",
    "R2_ret_long_intervene",
    "R3_ret_rapid_bursts",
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
        for k in (
            "g",
            "q",
            "eta",
            "alpha_share",
            "r2",
            "mse",
            "eq",
            "r2_first_blks",
            "r2_return100",
            "r2_steady",
            "r2_harm_blks",
            "r2_broad_blks",
            "off_drift_norm",
            "off_trace_P",
            "mean_tanh_slope",
            "mean_switch_latency",
        ):
            r[k] = float(r[k])
        for k in ("seed", "feature_mac", "readout_mac", "mac_step", "nnz_W", "memory_floats"):
            r[k] = int(r[k])
        r["block_r2"] = [float(x) for x in r["block_r2"].split(";")]
    return rows


def summarize_vec(ps):
    ps = np.asarray(ps, dtype=float)
    pm = float(ps.mean())
    se_seed = float(ps.std(ddof=1) / math.sqrt(len(ps)))
    t_stat = (pm / se_seed) if se_seed > 0 else (math.inf if pm != 0 else 0.0)
    return dict(
        mean=pm,
        se_seed=se_seed,
        t_stat=t_stat,
        p_two_sided=t_two_sided_p(t_stat, df=len(ps) - 1),
        seed_ci_t39=[pm - T_CRIT_39 * se_seed, pm + T_CRIT_39 * se_seed],
        seed_wins=int((ps > 0).sum()),
        n_seeds=int(len(ps)),
    )


def paired_delta(idx, a, b, benches, metric="eq"):
    """Exact Section 6 equal-benchmark per-seed aggregation (1/len(benches) per bench per seed)."""
    per_seed = []
    for s in SEEDS:
        vals = [idx[(s, be, a)][metric] - idx[(s, be, b)][metric] for be in benches]
        per_seed.append(float(np.mean(vals)))
    return summarize_vec(per_seed)


def arm_per_seed_mean(idx, arm, benches, metric="eq"):
    return np.array(
        [float(np.mean([idx[(s, be, arm)][metric] for be in benches])) for s in SEEDS],
        dtype=float,
    )


def dir_p(d):
    return d["p_two_sided"] if d["mean"] > 0.0 else 1.0


def evaluate_gates(idx):
    sf = "hedge_spec_n48_freeze"
    sn = "hedge_spec_n48_nofreeze"
    sr = "hedge_spec_n48_r_only"
    sp = "hedge_spec_n48_p_only"
    hf = "hedge_hyb_n48_freeze"
    hn = "hedge_hyb_n48_nofreeze"
    sh = "two_n48_shared_kalman"

    # M1: Core R + P Freeze Effect on Specialist Pair (R1+R2+R3 eq)
    m1 = paired_delta(idx, sf, sn, SWITCH_BENCHES, metric="eq")
    m1_pb = {b: paired_delta(idx, sf, sn, [b], metric="eq") for b in SWITCH_BENCHES}
    m1_trig = bool(
        (m1["mean"] < 0.02)
        or (m1["seed_ci_t39"][0] <= 0.0)
        or any(d["mean"] <= 0.0 for d in m1_pb.values())
    )

    # M2: Out-of-Schedule Generalization (untuned R2 & R3 individually on eq)
    m2_r2 = paired_delta(idx, sf, sn, ["R2_ret_long_intervene"], metric="eq")
    m2_r3 = paired_delta(idx, sf, sn, ["R3_ret_rapid_bursts"], metric="eq")
    m2_trig = bool(
        (m2_r2["mean"] < 0.01)
        or (m2_r2["seed_ci_t39"][0] <= 0.0)
        or (m2_r3["mean"] < 0.01)
        or (m2_r3["seed_ci_t39"][0] <= 0.0)
    )

    # M3: Return-Transient Retention Gain (R1+R2+R3 r2_return100)
    m3 = paired_delta(idx, sf, sn, SWITCH_BENCHES, metric="r2_return100")
    m3_pb = {b: paired_delta(idx, sf, sn, [b], metric="r2_return100") for b in SWITCH_BENCHES}
    m3_trig = bool(
        (m3["mean"] < 0.05)
        or (m3["seed_ci_t39"][0] <= 0.0)
        or any(d["mean"] <= 0.0 for d in m3_pb.values())
    )

    # M4: Direct Off-Regime Weight-Preservation Signature (nofreeze - freeze on off_drift_norm)
    m4 = paired_delta(idx, sn, sf, SWITCH_BENCHES, metric="off_drift_norm")
    drift_sf_mean = float(arm_per_seed_mean(idx, sf, SWITCH_BENCHES, metric="off_drift_norm").mean())
    drift_sn_mean = float(arm_per_seed_mean(idx, sn, SWITCH_BENCHES, metric="off_drift_norm").mean())
    drift_ratio = (drift_sf_mean / drift_sn_mean) if drift_sn_mean > 0 else math.inf
    m4_trig = bool(
        (m4["mean"] < 0.20)
        or (m4["seed_ci_t39"][0] <= 0.0)
        or (drift_sf_mean >= 0.50 * drift_sn_mean)
    )

    # M5: Substrate-Independence Check on Non-Specialized Hybrid Twins (R1+R2+R3 eq)
    m5 = paired_delta(idx, hf, hn, SWITCH_BENCHES, metric="eq")
    m5_pb = {b: paired_delta(idx, hf, hn, [b], metric="eq") for b in SWITCH_BENCHES}
    m5_trig = bool(
        (m5["mean"] < 0.02)
        or (m5["seed_ci_t39"][0] <= 0.0)
        or any(d["mean"] <= 0.0 for d in m5_pb.values())
    )

    # M6: Beats Iso-State Single-Readout Control & Non-Inferior to r_only and p_only
    m6_sh = paired_delta(idx, sf, sh, SWITCH_BENCHES, metric="eq")
    m6_sh_pb = {b: paired_delta(idx, sf, sh, [b], metric="eq") for b in SWITCH_BENCHES}
    m6_ro = paired_delta(idx, sf, sr, SWITCH_BENCHES, metric="eq")
    m6_po = paired_delta(idx, sf, sp, SWITCH_BENCHES, metric="eq")
    m6_trig = bool(
        (m6_sh["mean"] < 0.03)
        or (m6_sh["seed_ci_t39"][0] <= 0.0)
        or any(d["mean"] <= 0.0 for d in m6_sh_pb.values())
        or (m6_ro["mean"] < -0.01)
        or (m6_ro["seed_ci_t39"][0] <= -0.01)
        or (m6_po["mean"] < -0.01)
        or (m6_po["seed_ci_t39"][0] <= -0.01)
    )

    # HB: Separate Top-Level Holm-Bonferroni Gate across 6 directional p-values
    raw_p = {
        "M1": dir_p(m1),
        "M2": max(dir_p(m2_r2), dir_p(m2_r3)),
        "M3": dir_p(m3),
        "M4": dir_p(m4),
        "M5": dir_p(m5),
        "M6_shared": dir_p(m6_sh),
    }
    adj_p = holm_bonferroni(raw_p)
    hb_trig = any(v >= 0.05 for v in adj_p.values())

    falsifiers = dict(
        M1_core_spec_freeze=dict(
            triggered=m1_trig,
            delta=round(m1["mean"], 4),
            t39_ci=[round(x, 4) for x in m1["seed_ci_t39"]],
            seed_wins=m1["seed_wins"],
            per_bench={b[:2]: round(d["mean"], 4) for b, d in m1_pb.items()},
        ),
        M2_out_of_schedule_R2_R3=dict(
            triggered=m2_trig,
            R2=dict(mean=round(m2_r2["mean"], 4), t39_ci=[round(x, 4) for x in m2_r2["seed_ci_t39"]], seed_wins=m2_r2["seed_wins"]),
            R3=dict(mean=round(m2_r3["mean"], 4), t39_ci=[round(x, 4) for x in m2_r3["seed_ci_t39"]], seed_wins=m2_r3["seed_wins"]),
        ),
        M3_return100_retention=dict(
            triggered=m3_trig,
            delta=round(m3["mean"], 4),
            t39_ci=[round(x, 4) for x in m3["seed_ci_t39"]],
            seed_wins=m3["seed_wins"],
            per_bench={b[:2]: round(d["mean"], 4) for b, d in m3_pb.items()},
        ),
        M4_off_drift_preservation=dict(
            triggered=m4_trig,
            drift_reduction=round(m4["mean"], 4),
            t39_ci=[round(x, 4) for x in m4["seed_ci_t39"]],
            seed_wins=m4["seed_wins"],
            mean_drift_freeze=round(drift_sf_mean, 4),
            mean_drift_nofreeze=round(drift_sn_mean, 4),
            drift_ratio_freeze_over_nofreeze=round(drift_ratio, 4),
        ),
        M5_hyb_twin_freeze=dict(
            triggered=m5_trig,
            delta=round(m5["mean"], 4),
            t39_ci=[round(x, 4) for x in m5["seed_ci_t39"]],
            seed_wins=m5["seed_wins"],
            per_bench={b[:2]: round(d["mean"], 4) for b, d in m5_pb.items()},
        ),
        M6_shared_and_partial_noninf=dict(
            triggered=m6_trig,
            vs_shared=round(m6_sh["mean"], 4),
            vs_shared_ci=[round(x, 4) for x in m6_sh["seed_ci_t39"]],
            vs_shared_wins=m6_sh["seed_wins"],
            vs_shared_per_bench={b[:2]: round(d["mean"], 4) for b, d in m6_sh_pb.items()},
            vs_r_only=round(m6_ro["mean"], 4),
            vs_r_only_ci=[round(x, 4) for x in m6_ro["seed_ci_t39"]],
            vs_r_only_wins=m6_ro["seed_wins"],
            vs_p_only=round(m6_po["mean"], 4),
            vs_p_only_ci=[round(x, 4) for x in m6_po["seed_ci_t39"]],
            vs_p_only_wins=m6_po["seed_wins"],
        ),
        HB_holm_bonferroni=dict(
            triggered=hb_trig,
            raw_p=raw_p,
            adj_p=adj_p,
        ),
    )
    triggered = [k for k, v in falsifiers.items() if v["triggered"]]
    return (len(triggered) == 0), triggered, falsifiers


def compute_arm_means(idx, arms):
    out = {}
    for a in arms:
        entry = dict(
            eq_all=float(arm_per_seed_mean(idx, a, SWITCH_BENCHES, "eq").mean()),
            r2_all=float(arm_per_seed_mean(idx, a, SWITCH_BENCHES, "r2").mean()),
            r2_first_blks=float(arm_per_seed_mean(idx, a, SWITCH_BENCHES, "r2_first_blks").mean()),
            r2_return100=float(arm_per_seed_mean(idx, a, SWITCH_BENCHES, "r2_return100").mean()),
            r2_steady=float(arm_per_seed_mean(idx, a, SWITCH_BENCHES, "r2_steady").mean()),
            r2_harm_blks=float(arm_per_seed_mean(idx, a, SWITCH_BENCHES, "r2_harm_blks").mean()),
            r2_broad_blks=float(arm_per_seed_mean(idx, a, SWITCH_BENCHES, "r2_broad_blks").mean()),
            off_drift_norm=float(arm_per_seed_mean(idx, a, SWITCH_BENCHES, "off_drift_norm").mean()),
            off_trace_P=float(arm_per_seed_mean(idx, a, SWITCH_BENCHES, "off_trace_P").mean()),
            mean_tanh_slope=float(arm_per_seed_mean(idx, a, SWITCH_BENCHES, "mean_tanh_slope").mean()),
            mean_switch_latency=float(arm_per_seed_mean(idx, a, SWITCH_BENCHES, "mean_switch_latency").mean()),
            mac=int(idx[(SEEDS[0], SWITCH_BENCHES[0], a)]["mac_step"]),
            mem=int(idx[(SEEDS[0], SWITCH_BENCHES[0], a)]["memory_floats"]),
        )
        for be in SWITCH_BENCHES:
            entry[be] = float(arm_per_seed_mean(idx, a, [be], "eq").mean())
            entry[f"{be}_ret100"] = float(arm_per_seed_mean(idx, a, [be], "r2_return100").mean())
            entry[f"{be}_drift"] = float(arm_per_seed_mean(idx, a, [be], "off_drift_norm").mean())
            entry[f"{be}_trP"] = float(arm_per_seed_mean(idx, a, [be], "off_trace_P").mean())
        out[a] = entry
    return out


def make_plot(means, l3_means, passed_all, triggered):
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.6))
    fig.suptitle(
        f"PF-J19 Retention-by-Freezing Ablation (N_s=48, 9,808 MAC; R1–R3, seeds 11201–11240) — "
        f"{'PRIMARY PASSED (7/7)' if passed_all else f'PRIMARY FAILED ({7 - len(triggered)}/7 passed)'}",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )

    arm_order = [
        ("hedge_spec_n48_freeze", "Spec Freeze\n(R+P)", "#1b7837"),
        ("hedge_spec_n48_r_only", "Spec R-only\n(P unscaled)", "#5aae61"),
        ("hedge_spec_n48_p_only", "Spec P-only\n(R=1.0)", "#a6dba0"),
        ("hedge_spec_n48_nofreeze", "Spec NoFreeze\n(R=1, P unsc.)", "#d95f02"),
        ("hedge_hyb_n48_freeze", "Hyb Freeze\n(R+P)", "#2166ac"),
        ("hedge_hyb_n48_nofreeze", "Hyb NoFreeze\n(R=1, P unsc.)", "#92c5de"),
        ("two_n48_shared_kalman", "Shared N=96\n(1.94x MAC)", "#7570b3"),
    ]

    # Panel 1: Equal-block R2 across R1, R2, R3 and All-Eq
    ax = axes[0, 0]
    x = np.arange(len(arm_order))
    vals = [means[a]["eq_all"] for a, _, _ in arm_order]
    cols = [c for _, _, c in arm_order]
    bars = ax.bar(x, vals, color=cols, edgecolor="black", linewidth=0.6)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.012, f"{v:.3f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, lbl, _ in arm_order], fontsize=7.8)
    ax.set_ylabel("Equal-Block R² (1/3 R1+R2+R3)")
    ax.set_title("A. Primary Equal-Block R² (Exact 9,808 MAC Arms 1–6)")
    ax.set_ylim(0.0, max(vals) + 0.12)
    ax.grid(axis="y", alpha=0.3)

    # Panel 2: Per-Benchmark Breakdown (R1, R2, R3)
    ax = axes[0, 1]
    w = 0.25
    r1v = [means[a]["R1_ret_balanced"] for a, _, _ in arm_order]
    r2v = [means[a]["R2_ret_long_intervene"] for a, _, _ in arm_order]
    r3v = [means[a]["R3_ret_rapid_bursts"] for a, _, _ in arm_order]
    ax.bar(x - w, r1v, width=w, label="R1 Balanced (cal)", color="#4daf4a", edgecolor="black", linewidth=0.4)
    ax.bar(x, r2v, width=w, label="R2 Long Intervene (1600)", color="#377eb8", edgecolor="black", linewidth=0.4)
    ax.bar(x + w, r3v, width=w, label="R3 Rapid Bursts (10x400)", color="#e41a1c", edgecolor="black", linewidth=0.4)
    ax.set_xticks(x)
    ax.set_xticklabels([lbl.split("\n")[0] for _, lbl, _ in arm_order], fontsize=8, rotation=15, ha="right")
    ax.set_ylabel("Equal-Block R²")
    ax.set_title("B. Per-Schedule Breakdown (R1 vs Untuned R2 & R3)")
    ax.legend(fontsize=8, loc="lower left")
    ax.grid(axis="y", alpha=0.3)

    # Panel 3: Return-Transient R2 (r2_return100, b >= 2)
    ax = axes[1, 0]
    rv = [means[a]["r2_return100"] for a, _, _ in arm_order]
    bars = ax.bar(x, rv, color=cols, edgecolor="black", linewidth=0.6)
    ymin = min(0.0, min(rv) - 0.08)
    ymax = max(rv) + 0.10
    for b, v in zip(bars, rv):
        va = "bottom" if v >= 0 else "top"
        dy = 0.012 if v >= 0 else -0.014
        ax.text(b.get_x() + b.get_width() / 2, v + dy, f"{v:+.3f}", ha="center", va=va, fontsize=8.3, fontweight="bold")
    ax.axhline(0.0, color="black", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, lbl, _ in arm_order], fontsize=7.8)
    ax.set_ylabel("First-100-Step Return R² (b ≥ 2)")
    ax.set_title("C. Return-Transient Retention Signature (M3)")
    ax.set_ylim(ymin, ymax)
    ax.grid(axis="y", alpha=0.3)

    # Panel 4: Direct Off-Regime Weight Drift (off_drift_norm, lower = preserved)
    ax = axes[1, 1]
    dv = [means[a]["off_drift_norm"] for a, _, _ in arm_order]
    bars = ax.bar(x, dv, color=cols, edgecolor="black", linewidth=0.6)
    for b, v in zip(bars, dv):
        ax.text(b.get_x() + b.get_width() / 2, v + max(dv) * 0.025, f"{v:.3f}", ha="center", va="bottom", fontsize=8.3, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, lbl, _ in arm_order], fontsize=7.8)
    ax.set_ylabel("Relative L2 Off-Regime Weight Drift (lower = frozen)")
    ax.set_title("D. Direct Off-Regime Weight Preservation (M4)")
    ax.set_ylim(0.0, max(dv) * 1.18)
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout(rect=[0, 0.0, 1, 0.94])
    plt.savefig(os.path.join(RES, "pf_j19_plot.png"), dpi=160)
    plt.close(fig)


def main():
    prim = load_csv(os.path.join(RES, "trials.csv"))
    l1 = load_csv(os.path.join(RES, "l1_matched_knobs_trials.csv"))
    l3 = load_csv(os.path.join(RES, "l3_n40_continuity_trials.csv"))

    idx = {(r["seed"], r["bench"], r["arm"]): r for r in prim}
    idx_all = dict(idx)
    for r in l1 + l3:
        idx_all[(r["seed"], r["bench"], r["arm"])] = r

    passed_all, triggered, falsifiers = evaluate_gates(idx)
    means = compute_arm_means(idx, PRIMARY_ARMS)
    l1_arms = [
        "l1_nofreeze_at_freeze_knobs",
        "l1_r_only_at_freeze_knobs",
        "l1_p_only_at_freeze_knobs",
        "l1_freeze_at_nofreeze_knobs",
    ]
    l3_arms = ["hedge_spec_n40_freeze", "hedge_spec_n40_nofreeze"]
    l1_means = compute_arm_means(idx_all, l1_arms)
    l3_means = compute_arm_means(idx_all, l3_arms)

    # Firewalled L1: Locked-Knob Sensitivity
    sf = "hedge_spec_n48_freeze"
    sn = "hedge_spec_n48_nofreeze"
    sr = "hedge_spec_n48_r_only"
    sp = "hedge_spec_n48_p_only"
    hf = "hedge_hyb_n48_freeze"
    hn = "hedge_hyb_n48_nofreeze"

    l1_deltas = dict(
        at_freeze_knobs_freeze_minus_nofreeze_eq=paired_delta(idx_all, sf, "l1_nofreeze_at_freeze_knobs", SWITCH_BENCHES, "eq"),
        at_freeze_knobs_freeze_minus_r_only_eq=paired_delta(idx_all, sf, "l1_r_only_at_freeze_knobs", SWITCH_BENCHES, "eq"),
        at_freeze_knobs_freeze_minus_p_only_eq=paired_delta(idx_all, sf, "l1_p_only_at_freeze_knobs", SWITCH_BENCHES, "eq"),
        at_nofreeze_knobs_freeze_minus_nofreeze_eq=paired_delta(idx_all, "l1_freeze_at_nofreeze_knobs", sn, SWITCH_BENCHES, "eq"),
        at_freeze_knobs_freeze_minus_nofreeze_ret100=paired_delta(idx_all, sf, "l1_nofreeze_at_freeze_knobs", SWITCH_BENCHES, "r2_return100"),
        at_freeze_knobs_drift_reduction=paired_delta(idx_all, "l1_nofreeze_at_freeze_knobs", sf, SWITCH_BENCHES, "off_drift_norm"),
    )

    # Firewalled L2: 2x2 Factorial & R-vs-P Decomposition
    spec_diff = arm_per_seed_mean(idx, sf, SWITCH_BENCHES, "eq") - arm_per_seed_mean(idx, sn, SWITCH_BENCHES, "eq")
    hyb_diff = arm_per_seed_mean(idx, hf, SWITCH_BENCHES, "eq") - arm_per_seed_mean(idx, hn, SWITCH_BENCHES, "eq")
    l2_decomp = dict(
        state_spec_effect_freeze_on=paired_delta(idx, sf, hf, SWITCH_BENCHES, "eq"),
        state_spec_effect_freeze_off=paired_delta(idx, sn, hn, SWITCH_BENCHES, "eq"),
        interaction_2x2_spec_minus_hyb_freeze_gain=summarize_vec(spec_diff - hyb_diff),
        r_only_minus_nofreeze_eq=paired_delta(idx, sr, sn, SWITCH_BENCHES, "eq"),
        p_only_minus_nofreeze_eq=paired_delta(idx, sp, sn, SWITCH_BENCHES, "eq"),
        freeze_minus_r_only_eq=paired_delta(idx, sf, sr, SWITCH_BENCHES, "eq"),
        freeze_minus_p_only_eq=paired_delta(idx, sf, sp, SWITCH_BENCHES, "eq"),
        r_only_minus_nofreeze_ret100=paired_delta(idx, sr, sn, SWITCH_BENCHES, "r2_return100"),
        p_only_minus_nofreeze_ret100=paired_delta(idx, sp, sn, SWITCH_BENCHES, "r2_return100"),
        r_only_drift_reduction=paired_delta(idx, sn, sr, SWITCH_BENCHES, "off_drift_norm"),
        p_only_drift_reduction=paired_delta(idx, sn, sp, SWITCH_BENCHES, "off_drift_norm"),
    )

    # Firewalled L3: N_s = 40 Exact-Size Continuity Check
    l3_deltas = dict(
        n40_freeze_minus_nofreeze_eq=paired_delta(idx_all, "hedge_spec_n40_freeze", "hedge_spec_n40_nofreeze", SWITCH_BENCHES, "eq"),
        n40_freeze_minus_nofreeze_ret100=paired_delta(idx_all, "hedge_spec_n40_freeze", "hedge_spec_n40_nofreeze", SWITCH_BENCHES, "r2_return100"),
        n40_drift_reduction=paired_delta(idx_all, "hedge_spec_n40_nofreeze", "hedge_spec_n40_freeze", SWITCH_BENCHES, "off_drift_norm"),
        n40_per_bench_eq={b[:2]: paired_delta(idx_all, "hedge_spec_n40_freeze", "hedge_spec_n40_nofreeze", [b], "eq") for b in SWITCH_BENCHES},
    )

    # Firewalled L4: Covariance Blow-Up & Telemetry Summary
    l4_telemetry = {
        a: dict(
            off_trace_P_all=round(means[a]["off_trace_P"], 4),
            off_trace_P_R1=round(means[a]["R1_ret_balanced_trP"], 4),
            off_trace_P_R2=round(means[a]["R2_ret_long_intervene_trP"], 4),
            off_trace_P_R3=round(means[a]["R3_ret_rapid_bursts_trP"], 4),
            off_drift_all=round(means[a]["off_drift_norm"], 4),
            r2_first_blks=round(means[a]["r2_first_blks"], 4),
            r2_return100=round(means[a]["r2_return100"], 4),
            r2_steady=round(means[a]["r2_steady"], 4),
            mean_switch_latency=round(means[a]["mean_switch_latency"], 2),
        )
        for a in PRIMARY_ARMS
    }

    summary = dict(
        protocol_commit=PROTOCOL_COMMIT,
        primary_rows=len(prim),
        l1_rows=len(l1),
        l3_rows=len(l3),
        passed_all=passed_all,
        triggered=triggered,
        falsifiers=falsifiers,
        means=means,
        l1_means=l1_means,
        l3_means=l3_means,
        diagnostics_firewalled=dict(
            L1_locked_knobs=l1_deltas,
            L2_factorial_and_rp_decomp=l2_decomp,
            L3_n40_continuity=l3_deltas,
            L4_covariance_and_telemetry=l4_telemetry,
        ),
    )

    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    make_plot(means, l3_means, passed_all, triggered)

    print(f"=== PF-J19 VERDICT: {'PRIMARY PASSED (7/7)' if passed_all else f'PRIMARY FAILED ({7 - len(triggered)}/7 passed)'} ===")
    print("Triggered:", triggered)
    print("\n--- PRIMARY GATES (M1-M6 + HB) ---")
    for k, v in falsifiers.items():
        print(f"  {k:32s} -> {'FAIL' if v['triggered'] else 'PASS'} | {v}")
    print("\n--- PRIMARY ARM MEANS (All_eq | R1 | R2 | R3 | Ret100 | Drift | tr(P) | Lat | MAC) ---")
    for a in PRIMARY_ARMS:
        m = means[a]
        print(
            f"  {a:26s} | {m['eq_all']:.4f} | {m['R1_ret_balanced']:.4f} | {m['R2_ret_long_intervene']:.4f} | "
            f"{m['R3_ret_rapid_bursts']:.4f} | {m['r2_return100']:+.4f} | {m['off_drift_norm']:.4f} | "
            f"{m['off_trace_P']:8.2f} | {m['mean_switch_latency']:5.1f} | {m['mac']}"
        )
    print("\n--- FIREWALLED L1 (LOCKED KNOBS) ---")
    for k, d in l1_deltas.items():
        print(f"  {k:44s}: {d['mean']:+.4f} [{d['seed_ci_t39'][0]:+.4f}, {d['seed_ci_t39'][1]:+.4f}] ({d['seed_wins']}/40)")
    print("\n--- FIREWALLED L2 (2x2 & R-vs-P) ---")
    for k, d in l2_decomp.items():
        print(f"  {k:44s}: {d['mean']:+.4f} [{d['seed_ci_t39'][0]:+.4f}, {d['seed_ci_t39'][1]:+.4f}] ({d['seed_wins']}/40)")
    print("\n--- FIREWALLED L3 (N_s=40 CONTINUITY) ---")
    for k in ("n40_freeze_minus_nofreeze_eq", "n40_freeze_minus_nofreeze_ret100", "n40_drift_reduction"):
        d = l3_deltas[k]
        print(f"  {k:44s}: {d['mean']:+.4f} [{d['seed_ci_t39'][0]:+.4f}, {d['seed_ci_t39'][1]:+.4f}] ({d['seed_wins']}/40)")


if __name__ == "__main__":
    main()
