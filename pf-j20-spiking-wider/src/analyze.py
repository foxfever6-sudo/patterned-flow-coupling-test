"""PF-J20 analysis: exact 1/2 equal-benchmark per-seed aggregation (Section 5),
pre-registered P1-P6 + top-level HB Holm-Bonferroni gate (Section 6),
firewalled F1 (subtractive reset & beta_z), F2 (centering ablation),
F3 (cont_nlms Pareto & event-driven LIF ops), F4 (continuous inverted-U), and plot.
Protocol commit: 9cad719643593a588921e3fdad04b5d0d55c36ab.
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

PROTOCOL_COMMIT = "9cad719643593a588921e3fdad04b5d0d55c36ab"
T_CRIT_39 = 2.0226909200367604
SEEDS = list(range(12201, 12241))

CLASSES = [
    "lif_wide_tuned",
    "lif_pfj5_wide_g",
    "tanh_matched",
    "linear_ssm_matched",
]
D1D2 = ["D1_white_d5", "D2_ar2_d5"]
D3 = ["D3_narma_nl"]
O1O2 = ["O1_shift_white", "O2_shift_ar2"]

G_LIF = [0.05, 0.15, 0.35, 0.75, 1.25, 2.0, 3.0, 4.5, 6.5, 9.0, 12.0, 16.0, 24.0]
G_CONT = [0.05, 0.15, 0.30, 0.50, 0.70, 0.85, 0.95, 1.05, 1.25, 1.60, 2.20, 3.20, 5.00]
G_GRIDS = {
    "lif_wide_tuned": G_LIF,
    "lif_pfj5_wide_g": G_LIF,
    "tanh_matched": G_CONT,
    "linear_ssm_matched": G_CONT,
}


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


def dir_p(d):
    return d["p_two_sided"] if d["mean"] > 0.0 else 1.0


def load_sweep(path):
    rows = list(csv.DictReader(open(path)))
    for r in rows:
        for k in ("g", "r2", "mse", "clip_frac", "fire_rate", "event_mac_step"):
            r[k] = float(r[k])
        for k in ("seed", "is_g_star", "sub_mac", "readout_mac", "mac_step", "nnz_W", "memory_floats"):
            r[k] = int(r[k])
    return rows


def load_online(path):
    rows = list(csv.DictReader(open(path)))
    for r in rows:
        for k in ("g", "readout_param", "r2", "mse", "eq", "blk0_r2", "blk1_r2", "clip_frac", "fire_rate", "event_mac_step"):
            r[k] = float(r[k])
        for k in ("seed", "sub_mac", "readout_mac", "mac_step", "nnz_W", "memory_floats"):
            r[k] = int(r[k])
    return rows


def load_simple(path, float_cols, int_cols):
    rows = list(csv.DictReader(open(path)))
    for r in rows:
        for k in float_cols:
            r[k] = float(r[k])
        for k in int_cols:
            r[k] = int(r[k])
    return rows


def seed_vec_sweep(sw_idx, cls, g, benches, metric="r2"):
    return np.array(
        [float(np.mean([sw_idx[(s, b, cls, g)][metric] for b in benches])) for s in SEEDS],
        dtype=float,
    )


def seed_vec_online(on_idx, cls, readout, benches, metric="r2"):
    return np.array(
        [float(np.mean([on_idx[(s, b, cls, readout)][metric] for b in benches])) for s in SEEDS],
        dtype=float,
    )


def evaluate_gates(sw_idx, on_idx, cal):
    g_w = float(cal["classes"]["lif_wide_tuned"]["g_star"])
    g_p5 = float(cal["classes"]["lif_pfj5_wide_g"]["g_star"])
    g_th = float(cal["classes"]["tanh_matched"]["g_star"])
    g_ln = float(cal["classes"]["linear_ssm_matched"]["g_star"])

    # P1: Non-degenerate interior solving floor on D1 + D2
    v_p1 = seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, D1D2, "r2")
    p1_stat = summarize_vec(v_p1)
    p1_fr = float(seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, D1D2, "fire_rate").mean())
    p1_cl = float(seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, D1D2, "clip_frac").mean())
    p1_edge = bool(g_w in (G_LIF[0], G_LIF[-1]))
    p1_trig = bool(
        p1_edge
        or (p1_fr < 0.005)
        or (p1_fr > 0.50)
        or (p1_cl > 0.01)
        or (p1_stat["mean"] < 0.30)
        or (p1_stat["seed_ci_t39"][0] <= 0.25)
    )

    # P2: Interior Inverted-U Transfer vs BOTH edges on D1 + D2
    d_low = summarize_vec(
        seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, D1D2)
        - seed_vec_sweep(sw_idx, "lif_wide_tuned", G_LIF[0], D1D2)
    )
    d_high = summarize_vec(
        seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, D1D2)
        - seed_vec_sweep(sw_idx, "lif_wide_tuned", G_LIF[-1], D1D2)
    )
    p2_pb = {}
    for b in D1D2:
        p2_pb[f"{b[:2]}_low"] = summarize_vec(
            seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, [b])
            - seed_vec_sweep(sw_idx, "lif_wide_tuned", G_LIF[0], [b])
        )
        p2_pb[f"{b[:2]}_high"] = summarize_vec(
            seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, [b])
            - seed_vec_sweep(sw_idx, "lif_wide_tuned", G_LIF[-1], [b])
        )
    p2_trig = bool(
        (d_low["mean"] < 0.05)
        or (d_low["seed_ci_t39"][0] <= 0.0)
        or (d_high["mean"] < 0.05)
        or (d_high["seed_ci_t39"][0] <= 0.0)
        or any(d["mean"] <= 0.0 for d in p2_pb.values())
    )

    # P3: Beats PF-J5 extended-g control offline on D1 + D2
    p3 = summarize_vec(
        seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, D1D2)
        - seed_vec_sweep(sw_idx, "lif_pfj5_wide_g", g_p5, D1D2)
    )
    p3_pb = {
        b[:2]: summarize_vec(
            seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, [b])
            - seed_vec_sweep(sw_idx, "lif_pfj5_wide_g", g_p5, [b])
        )
        for b in D1D2
    }
    p3_trig = bool(
        (p3["mean"] < 0.05)
        or (p3["seed_ci_t39"][0] <= 0.0)
        or any(d["mean"] <= 0.0 for d in p3_pb.values())
    )

    # P4: Untuned nonlinear generalization & inverted-U on D3_narma_nl
    p4_abs = summarize_vec(seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, D3))
    p4_low = summarize_vec(
        seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, D3)
        - seed_vec_sweep(sw_idx, "lif_wide_tuned", G_LIF[0], D3)
    )
    p4_high = summarize_vec(
        seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, D3)
        - seed_vec_sweep(sw_idx, "lif_wide_tuned", G_LIF[-1], D3)
    )
    p4_trig = bool(
        (p4_abs["mean"] < 0.20)
        or (p4_low["mean"] < 0.03)
        or (p4_low["seed_ci_t39"][0] <= 0.0)
        or (p4_high["mean"] < 0.03)
        or (p4_high["seed_ci_t39"][0] <= 0.0)
    )

    # P5: Online prequential viability under locked 1x fixed_kalman on O1 + O2
    p5_abs = summarize_vec(seed_vec_online(on_idx, "lif_wide_tuned", "fixed_kalman", O1O2))
    p5_vs = summarize_vec(
        seed_vec_online(on_idx, "lif_wide_tuned", "fixed_kalman", O1O2)
        - seed_vec_online(on_idx, "lif_pfj5_wide_g", "fixed_kalman", O1O2)
    )
    p5_trig = bool(
        (p5_abs["mean"] < 0.20)
        or (p5_abs["seed_ci_t39"][0] <= 0.15)
        or (p5_vs["mean"] < 0.05)
        or (p5_vs["seed_ci_t39"][0] <= 0.0)
    )

    # P6: Matched-MAC competitiveness floor (>= -0.25, CI LB > -0.25) vs BOTH tanh & linear_ssm
    p6_cells = {
        "off_vs_tanh": summarize_vec(
            seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, D1D2)
            - seed_vec_sweep(sw_idx, "tanh_matched", g_th, D1D2)
        ),
        "off_vs_linear": summarize_vec(
            seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, D1D2)
            - seed_vec_sweep(sw_idx, "linear_ssm_matched", g_ln, D1D2)
        ),
        "onl_kal_vs_tanh": summarize_vec(
            seed_vec_online(on_idx, "lif_wide_tuned", "fixed_kalman", O1O2)
            - seed_vec_online(on_idx, "tanh_matched", "fixed_kalman", O1O2)
        ),
        "onl_kal_vs_linear": summarize_vec(
            seed_vec_online(on_idx, "lif_wide_tuned", "fixed_kalman", O1O2)
            - seed_vec_online(on_idx, "linear_ssm_matched", "fixed_kalman", O1O2)
        ),
    }
    p6_trig = any((d["mean"] < -0.25) or (d["seed_ci_t39"][0] <= -0.25) for d in p6_cells.values())

    # HB: Top-level Holm-Bonferroni across 4 directional superiority p-values
    raw_p = {
        "P2": max(dir_p(d_low), dir_p(d_high)),
        "P3": dir_p(p3),
        "P4": max(dir_p(p4_low), dir_p(p4_high)),
        "P5": dir_p(p5_vs),
    }
    adj_p = holm_bonferroni(raw_p)
    hb_trig = any(v >= 0.05 for v in adj_p.values())

    falsifiers = dict(
        P1_nondegenerate_solving_floor=dict(
            triggered=p1_trig,
            g_star=g_w,
            g_edge=p1_edge,
            r2_d1d2=round(p1_stat["mean"], 4),
            t39_ci=[round(x, 4) for x in p1_stat["seed_ci_t39"]],
            fire_rate=round(p1_fr, 4),
            clip_frac=round(p1_cl, 6),
        ),
        P2_inverted_u_d1d2=dict(
            triggered=p2_trig,
            delta_low=round(d_low["mean"], 4),
            low_ci=[round(x, 4) for x in d_low["seed_ci_t39"]],
            low_wins=d_low["seed_wins"],
            delta_high=round(d_high["mean"], 4),
            high_ci=[round(x, 4) for x in d_high["seed_ci_t39"]],
            high_wins=d_high["seed_wins"],
            per_bench={k: round(v["mean"], 4) for k, v in p2_pb.items()},
        ),
        P3_beats_pfj5_wide_g_offline=dict(
            triggered=p3_trig,
            delta=round(p3["mean"], 4),
            t39_ci=[round(x, 4) for x in p3["seed_ci_t39"]],
            seed_wins=p3["seed_wins"],
            per_bench={k: round(v["mean"], 4) for k, v in p3_pb.items()},
        ),
        P4_untuned_d3_nonlinear=dict(
            triggered=p4_trig,
            r2_d3=round(p4_abs["mean"], 4),
            r2_d3_ci=[round(x, 4) for x in p4_abs["seed_ci_t39"]],
            delta_low=round(p4_low["mean"], 4),
            low_ci=[round(x, 4) for x in p4_low["seed_ci_t39"]],
            low_wins=p4_low["seed_wins"],
            delta_high=round(p4_high["mean"], 4),
            high_ci=[round(x, 4) for x in p4_high["seed_ci_t39"]],
            high_wins=p4_high["seed_wins"],
        ),
        P5_online_kalman_viability=dict(
            triggered=p5_trig,
            r2_o1o2=round(p5_abs["mean"], 4),
            r2_o1o2_ci=[round(x, 4) for x in p5_abs["seed_ci_t39"]],
            delta_vs_pfj5=round(p5_vs["mean"], 4),
            vs_ci=[round(x, 4) for x in p5_vs["seed_ci_t39"]],
            vs_wins=p5_vs["seed_wins"],
        ),
        P6_matched_mac_floor=dict(
            triggered=p6_trig,
            cells={
                k: dict(
                    mean=round(d["mean"], 4),
                    t39_ci=[round(x, 4) for x in d["seed_ci_t39"]],
                    seed_wins=d["seed_wins"],
                )
                for k, d in p6_cells.items()
            },
        ),
        HB_holm_bonferroni=dict(
            triggered=hb_trig,
            raw_p=raw_p,
            adj_p=adj_p,
        ),
    )
    triggered = [k for k, v in falsifiers.items() if v["triggered"]]
    return (len(triggered) == 0), triggered, falsifiers


def make_plot(curves, f1_sub_curve, class_summary, passed_all, triggered):
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.6))
    fig.suptitle(
        f"PF-J20 Wider Spiking LIF vs Matched-MAC tanh & linear_ssm (N=80, 1,120 sub MAC; seeds 12201–12240) — "
        f"{'PRIMARY PASSED (7/7)' if passed_all else f'PRIMARY FAILED ({7 - len(triggered)}/7 passed)'}",
        fontsize=12.0,
        fontweight="bold",
        y=0.98,
    )

    # Panel A: LIF Coupling Curves on D1 + D2
    ax = axes[0, 0]
    gs = G_LIF
    y_w = [curves["lif_wide_tuned"][str(g)]["d1d2_r2"] for g in gs]
    y_p5 = [curves["lif_pfj5_wide_g"][str(g)]["d1d2_r2"] for g in gs]
    y_sub = [f1_sub_curve[str(g)]["d1d2_r2"] for g in gs]
    ax.plot(gs, y_w, "-o", color="#1b7837", linewidth=2.2, label="lif_wide_tuned (PRI, 1,120 MAC)")
    ax.plot(gs, y_p5, "--s", color="#d95f02", linewidth=1.8, label="lif_pfj5_wide_g (PF-J5 ext. g)")
    ax.plot(gs, y_sub, ":^", color="#7570b3", linewidth=1.6, label="F1 subtractive_reset (firewalled)")
    gw = class_summary["lif_wide_tuned"]["g_star"]
    ax.axvline(gw, color="#1b7837", linestyle=":", alpha=0.6, label=f"cal g* = {gw}")
    ax.axvline(2.25, color="gray", linestyle="--", alpha=0.5, label="PF-J5 ceiling (2.25)")
    ax.axhline(0.0, color="black", linewidth=0.7, alpha=0.5)
    ax.set_xscale("log")
    ax.set_ylim(-0.35, 0.30)
    ax.annotate(
        "pfj5 collapses to −2.72\nat g=12 (below axis)",
        xy=(12.0, -0.34),
        xytext=(3.8, -0.27),
        fontsize=7.6,
        color="#d95f02",
        arrowprops=dict(arrowstyle="->", color="#d95f02", lw=1.0),
    )
    ax.set_xlabel("Synaptic Gain g (log scale)")
    ax.set_ylabel("Offline Ridge R² (1/2 D1+D2)")
    ax.set_title("A. Spiking LIF Coupling Curves (Wide g ∈ [0.05..24.0])")
    ax.legend(fontsize=7.6, loc="lower left")
    ax.grid(True, alpha=0.3)

    # Panel B: Continuous Coupling Curves on D1 + D2
    ax = axes[0, 1]
    gc = G_CONT
    y_th = [curves["tanh_matched"][str(g)]["d1d2_r2"] for g in gc]
    y_ln = [curves["linear_ssm_matched"][str(g)]["d1d2_r2"] for g in gc]
    ax.plot(gc, y_th, "-o", color="#2166ac", linewidth=2.2, label="tanh_matched (1,120 MAC)")
    ax.plot(gc, y_ln, "-s", color="#b2182b", linewidth=2.2, label="linear_ssm_matched (1,120 MAC)")
    ax.axvline(class_summary["tanh_matched"]["g_star"], color="#2166ac", linestyle=":", alpha=0.6)
    ax.axvline(class_summary["linear_ssm_matched"]["g_star"], color="#b2182b", linestyle=":", alpha=0.6)
    ax.set_xscale("log")
    ax.set_xlabel("Coupling Gain g (log scale)")
    ax.set_ylabel("Offline Ridge R² (1/2 D1+D2)")
    ax.set_title("B. Continuous Matched-MAC Coupling Curves (g ∈ [0.05..5.0])")
    ax.legend(fontsize=8.2, loc="best")
    ax.grid(True, alpha=0.3)

    # Panel C: Offline Capacity at Frozen (op*, g*): D1+D2 & Untuned D3
    ax = axes[1, 0]
    labels = ["lif_wide\ntuned", "lif_pfj5\nwide_g", "tanh\nmatched", "linear_ssm\nmatched"]
    x = np.arange(len(CLASSES))
    w = 0.34
    d12_v = [class_summary[c]["off_d1d2_r2"] for c in CLASSES]
    d3_v = [class_summary[c]["off_d3_r2"] for c in CLASSES]
    b1 = ax.bar(x - w / 2, d12_v, width=w, label="D1+D2 (cal-frozen g*)", color="#4daf4a", edgecolor="black", linewidth=0.5)
    b2 = ax.bar(x + w / 2, d3_v, width=w, label="D3_narma_nl (untuned)", color="#377eb8", edgecolor="black", linewidth=0.5)
    for bars in (b1, b2):
        for b in bars:
            v = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{v:.3f}", ha="center", va="bottom", fontsize=8.0, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylabel("Offline Ridge R²")
    ax.set_title("C. Offline Capacity at Frozen (op*, g*)")
    ax.set_ylim(0.0, max(max(d12_v), max(d3_v)) + 0.14)
    ax.legend(fontsize=8.2, loc="upper left")
    ax.grid(axis="y", alpha=0.3)

    # Panel D: Online Shift Learning (O1 + O2) under Locked fixed_kalman & cont_nlms
    ax = axes[1, 1]
    kal_v = [class_summary[c]["onl_kal_o1o2_r2"] for c in CLASSES]
    nlms_v = [class_summary[c]["onl_nlms_o1o2_r2"] for c in CLASSES]
    b1 = ax.bar(x - w / 2, kal_v, width=w, label="fixed_kalman (14,160 MAC)", color="#984ea3", edgecolor="black", linewidth=0.5)
    b2 = ax.bar(x + w / 2, nlms_v, width=w, label="cont_nlms (1,440 MAC)", color="#ff7f00", edgecolor="black", linewidth=0.5)
    ymin = min(0.0, min(min(kal_v), min(nlms_v)) - 0.10)
    ymax = max(max(kal_v), max(nlms_v)) + 0.14
    for bars in (b1, b2):
        for b in bars:
            v = b.get_height()
            dy = 0.015 if v >= 0 else -0.020
            va = "bottom" if v >= 0 else "top"
            ax.text(b.get_x() + b.get_width() / 2, v + dy, f"{v:.3f}", ha="center", va=va, fontsize=8.0, fontweight="bold")
    ax.axhline(0.0, color="black", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylabel("Online Prequential R² (1/2 O1+O2, shift 5→12)")
    ax.set_title("D. Online Shift Viability at Matched MAC (Locked v8 Readouts)")
    ax.set_ylim(ymin, ymax)
    ax.legend(fontsize=8.2, loc="upper left")
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout(rect=[0, 0.0, 1, 0.94])
    plt.savefig(os.path.join(RES, "pf_j20_plot.png"), dpi=160)
    plt.close(fig)


def main():
    cal = json.load(open(os.path.join(RES, "calibration.json")))
    sw = load_sweep(os.path.join(RES, "sweep_trials.csv"))
    on = load_online(os.path.join(RES, "online_trials.csv"))
    f1 = load_simple(
        os.path.join(RES, "f1_lif_variants_trials.csv"),
        ("g", "beta_z", "r2", "mse", "clip_frac", "fire_rate"),
        ("seed", "is_g_star"),
    )
    f2 = load_simple(
        os.path.join(RES, "f2_centering_trials.csv"),
        ("g", "r2", "mse", "clip_frac", "fire_rate"),
        ("seed",),
    )

    sw_idx = {(r["seed"], r["bench"], r["cls"], r["g"]): r for r in sw}
    on_idx = {(r["seed"], r["bench"], r["cls"], r["readout"]): r for r in on}

    passed_all, triggered, falsifiers = evaluate_gates(sw_idx, on_idx, cal)

    # Full coupling curves per class
    curves = {}
    for cls in CLASSES:
        curves[cls] = {}
        for g in G_GRIDS[cls]:
            curves[cls][str(g)] = dict(
                d1d2_r2=round(float(seed_vec_sweep(sw_idx, cls, g, D1D2).mean()), 4),
                d1_r2=round(float(seed_vec_sweep(sw_idx, cls, g, ["D1_white_d5"]).mean()), 4),
                d2_r2=round(float(seed_vec_sweep(sw_idx, cls, g, ["D2_ar2_d5"]).mean()), 4),
                d3_r2=round(float(seed_vec_sweep(sw_idx, cls, g, D3).mean()), 4),
                fire_rate=round(float(seed_vec_sweep(sw_idx, cls, g, D1D2, "fire_rate").mean()), 4),
                clip_frac=round(float(seed_vec_sweep(sw_idx, cls, g, D1D2, "clip_frac").mean()), 6),
            )

    # Per-class summary at frozen (op*, g*)
    class_summary = {}
    for cls in CLASSES:
        c = cal["classes"][cls]
        gs = float(c["g_star"])
        fr_off = float(seed_vec_sweep(sw_idx, cls, gs, D1D2, "fire_rate").mean())
        cl_off = float(seed_vec_sweep(sw_idx, cls, gs, D1D2, "clip_frac").mean())
        ev_off = float(seed_vec_sweep(sw_idx, cls, gs, D1D2, "event_mac_step").mean())
        ev_kal = float(seed_vec_online(on_idx, cls, "fixed_kalman", O1O2, "event_mac_step").mean())
        ev_nlms = float(seed_vec_online(on_idx, cls, "cont_nlms", O1O2, "event_mac_step").mean())
        class_summary[cls] = dict(
            op=c["op"],
            g_star=gs,
            g_edge=c["g_edge"],
            q_star=c["q_star"],
            q_edge=c["q_edge"],
            mu_star=c["mu_star"],
            mu_edge=c["mu_edge"],
            off_d1d2_r2=round(float(seed_vec_sweep(sw_idx, cls, gs, D1D2).mean()), 4),
            off_d1_r2=round(float(seed_vec_sweep(sw_idx, cls, gs, ["D1_white_d5"]).mean()), 4),
            off_d2_r2=round(float(seed_vec_sweep(sw_idx, cls, gs, ["D2_ar2_d5"]).mean()), 4),
            off_d3_r2=round(float(seed_vec_sweep(sw_idx, cls, gs, D3).mean()), 4),
            off_fire_rate=round(fr_off, 4),
            off_clip_frac=round(cl_off, 6),
            onl_kal_o1o2_r2=round(float(seed_vec_online(on_idx, cls, "fixed_kalman", O1O2).mean()), 4),
            onl_kal_o1_r2=round(float(seed_vec_online(on_idx, cls, "fixed_kalman", ["O1_shift_white"]).mean()), 4),
            onl_kal_o2_r2=round(float(seed_vec_online(on_idx, cls, "fixed_kalman", ["O2_shift_ar2"]).mean()), 4),
            onl_kal_o1o2_eq=round(float(seed_vec_online(on_idx, cls, "fixed_kalman", O1O2, "eq").mean()), 4),
            onl_nlms_o1o2_r2=round(float(seed_vec_online(on_idx, cls, "cont_nlms", O1O2).mean()), 4),
            onl_nlms_o1_r2=round(float(seed_vec_online(on_idx, cls, "cont_nlms", ["O1_shift_white"]).mean()), 4),
            onl_nlms_o2_r2=round(float(seed_vec_online(on_idx, cls, "cont_nlms", ["O2_shift_ar2"]).mean()), 4),
            onl_nlms_o1o2_eq=round(float(seed_vec_online(on_idx, cls, "cont_nlms", O1O2, "eq").mean()), 4),
            sub_mac=int(sw_idx[(SEEDS[0], D1D2[0], cls, gs)]["sub_mac"]),
            kal_mac=int(on_idx[(SEEDS[0], O1O2[0], cls, "fixed_kalman")]["mac_step"]),
            nlms_mac=int(on_idx[(SEEDS[0], O1O2[0], cls, "cont_nlms")]["mac_step"]),
            event_sub_ops=round(ev_off, 2),
            event_kal_ops=round(ev_kal, 2),
            event_nlms_ops=round(ev_nlms, 2),
            mem_kal=int(on_idx[(SEEDS[0], O1O2[0], cls, "fixed_kalman")]["memory_floats"]),
            mem_nlms=int(on_idx[(SEEDS[0], O1O2[0], cls, "cont_nlms")]["memory_floats"]),
        )

    # Firewalled F1: Subtractive reset curve & beta_z sensitivity
    f1_idx = {(r["seed"], r["bench"], r["variant"], r["g"]): r for r in f1}
    g_w = float(cal["classes"]["lif_wide_tuned"]["g_star"])
    f1_sub_curve = {}
    for g in G_LIF:
        v12 = np.array([0.5 * (f1_idx[(s, "D1_white_d5", "subtractive_reset", g)]["r2"] + f1_idx[(s, "D2_ar2_d5", "subtractive_reset", g)]["r2"]) for s in SEEDS])
        v3 = np.array([f1_idx[(s, "D3_narma_nl", "subtractive_reset", g)]["r2"] for s in SEEDS])
        fr = np.mean([0.5 * (f1_idx[(s, "D1_white_d5", "subtractive_reset", g)]["fire_rate"] + f1_idx[(s, "D2_ar2_d5", "subtractive_reset", g)]["fire_rate"]) for s in SEEDS])
        f1_sub_curve[str(g)] = dict(d1d2_r2=round(float(v12.mean()), 4), d3_r2=round(float(v3.mean()), 4), fire_rate=round(float(fr), 4))
    sub_at_gw = np.array([0.5 * (f1_idx[(s, "D1_white_d5", "subtractive_reset", g_w)]["r2"] + f1_idx[(s, "D2_ar2_d5", "subtractive_reset", g_w)]["r2"]) for s in SEEDS])
    hard_at_gw = seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, D1D2)
    bz75 = np.array([0.5 * (f1_idx[(s, "D1_white_d5", "beta_z_0.75", g_w)]["r2"] + f1_idx[(s, "D2_ar2_d5", "beta_z_0.75", g_w)]["r2"]) for s in SEEDS])
    bz97 = np.array([0.5 * (f1_idx[(s, "D1_white_d5", "beta_z_0.97", g_w)]["r2"] + f1_idx[(s, "D2_ar2_d5", "beta_z_0.97", g_w)]["r2"]) for s in SEEDS])
    f1_summary = dict(
        subtractive_curve=f1_sub_curve,
        subtractive_minus_hard_at_g_star=summarize_vec(sub_at_gw - hard_at_gw),
        beta_z_075_minus_090=summarize_vec(bz75 - hard_at_gw),
        beta_z_097_minus_090=summarize_vec(bz97 - hard_at_gw),
    )

    # Firewalled F2: Centering ablation (centered lif_wide_tuned - uncentered lif_wide_tuned)
    f2_idx = {(r["seed"], r["bench"], r["readout"]): r for r in f2}
    f2_off_unc = np.array([0.5 * (f2_idx[(s, "D1_white_d5", "ridge")]["r2"] + f2_idx[(s, "D2_ar2_d5", "ridge")]["r2"]) for s in SEEDS])
    f2_d3_unc = np.array([f2_idx[(s, "D3_narma_nl", "ridge")]["r2"] for s in SEEDS])
    f2_kal_unc = np.array([0.5 * (f2_idx[(s, "O1_shift_white", "fixed_kalman")]["r2"] + f2_idx[(s, "O2_shift_ar2", "fixed_kalman")]["r2"]) for s in SEEDS])
    f2_nlms_unc = np.array([0.5 * (f2_idx[(s, "O1_shift_white", "cont_nlms")]["r2"] + f2_idx[(s, "O2_shift_ar2", "cont_nlms")]["r2"]) for s in SEEDS])
    f2_summary = dict(
        uncentered_d1d2_r2=round(float(f2_off_unc.mean()), 4),
        uncentered_d3_r2=round(float(f2_d3_unc.mean()), 4),
        uncentered_kal_o1o2_r2=round(float(f2_kal_unc.mean()), 4),
        uncentered_nlms_o1o2_r2=round(float(f2_nlms_unc.mean()), 4),
        centering_gain_d1d2=summarize_vec(hard_at_gw - f2_off_unc),
        centering_gain_d3=summarize_vec(seed_vec_sweep(sw_idx, "lif_wide_tuned", g_w, D3) - f2_d3_unc),
        centering_gain_kal_o1o2=summarize_vec(seed_vec_online(on_idx, "lif_wide_tuned", "fixed_kalman", O1O2) - f2_kal_unc),
        centering_gain_nlms_o1o2=summarize_vec(seed_vec_online(on_idx, "lif_wide_tuned", "cont_nlms", O1O2) - f2_nlms_unc),
    )

    # Firewalled F3: O(N) cont_nlms vs fixed_kalman Pareto across all 4 classes
    f3_summary = {}
    for cls in CLASSES:
        v_k = seed_vec_online(on_idx, cls, "fixed_kalman", O1O2)
        v_n = seed_vec_online(on_idx, cls, "cont_nlms", O1O2)
        f3_summary[cls] = dict(
            kal_r2=round(float(v_k.mean()), 4),
            nlms_r2=round(float(v_n.mean()), 4),
            nlms_minus_kal=summarize_vec(v_n - v_k),
            event_sub_ops=class_summary[cls]["event_sub_ops"],
            event_kal_ops=class_summary[cls]["event_kal_ops"],
            event_nlms_ops=class_summary[cls]["event_nlms_ops"],
        )

    # Firewalled F4: Continuous-class inverted-U replication & clipping
    f4_summary = {}
    for cls in ("tanh_matched", "linear_ssm_matched", "lif_pfj5_wide_g"):
        gs = float(cal["classes"][cls]["g_star"])
        gg = G_GRIDS[cls]
        dl = summarize_vec(seed_vec_sweep(sw_idx, cls, gs, D1D2) - seed_vec_sweep(sw_idx, cls, gg[0], D1D2))
        dh = summarize_vec(seed_vec_sweep(sw_idx, cls, gs, D1D2) - seed_vec_sweep(sw_idx, cls, gg[-1], D1D2))
        d3l = summarize_vec(seed_vec_sweep(sw_idx, cls, gs, D3) - seed_vec_sweep(sw_idx, cls, gg[0], D3))
        d3h = summarize_vec(seed_vec_sweep(sw_idx, cls, gs, D3) - seed_vec_sweep(sw_idx, cls, gg[-1], D3))
        f4_summary[cls] = dict(
            g_star=gs,
            d1d2_delta_low=dl,
            d1d2_delta_high=dh,
            d3_delta_low=d3l,
            d3_delta_high=d3h,
            clip_frac_at_g_star=class_summary[cls]["off_clip_frac"],
        )

    summary = dict(
        protocol_commit=PROTOCOL_COMMIT,
        sweep_rows=len(sw),
        online_rows=len(on),
        f1_rows=len(f1),
        f2_rows=len(f2),
        passed_all=passed_all,
        triggered=triggered,
        falsifiers=falsifiers,
        class_summary=class_summary,
        curves=curves,
        diagnostics_firewalled=dict(
            F1_lif_variants=f1_summary,
            F2_centering_ablation=f2_summary,
            F3_nlms_pareto_and_event_ops=f3_summary,
            F4_other_classes_inverted_u=f4_summary,
        ),
    )

    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    make_plot(curves, f1_sub_curve, class_summary, passed_all, triggered)

    print(f"=== PF-J20 VERDICT: {'PRIMARY PASSED (7/7)' if passed_all else f'PRIMARY FAILED ({7 - len(triggered)}/7 passed)'} ===")
    print("Triggered:", triggered)
    print("\n--- PRIMARY GATES (P1-P6 + HB) ---")
    for k, v in falsifiers.items():
        print(f"  {k:34s} -> {'FAIL' if v['triggered'] else 'PASS'} | {v}")
    print("\n--- CLASS SUMMARY AT FROZEN (op*, g*) ---")
    for cls in CLASSES:
        m = class_summary[cls]
        print(
            f"  {cls:18s} | g*={m['g_star']:5.2f} | D1D2={m['off_d1d2_r2']:.4f} (D1={m['off_d1_r2']:.4f}, D2={m['off_d2_r2']:.4f}) | "
            f"D3={m['off_d3_r2']:.4f} | fr={m['off_fire_rate']:.4f} cl={m['off_clip_frac']:.5f} | "
            f"Kal={m['onl_kal_o1o2_r2']:.4f} (eq={m['onl_kal_o1o2_eq']:.4f}) | "
            f"NLMS={m['onl_nlms_o1o2_r2']:.4f} (eq={m['onl_nlms_o1o2_eq']:.4f}) | ev_sub={m['event_sub_ops']:.1f}"
        )
    print("\n--- LIF WIDE TUNED CURVE (D1D2 | D3 | fr | cl) ---")
    for g in G_LIF:
        c = curves["lif_wide_tuned"][str(g)]
        c5 = curves["lif_pfj5_wide_g"][str(g)]
        print(f"  g={g:5.2f} | wide: D1D2={c['d1d2_r2']:+.4f} D3={c['d3_r2']:+.4f} fr={c['fire_rate']:.4f} cl={c['clip_frac']:.5f} | pfj5: D1D2={c5['d1d2_r2']:+.4f} fr={c5['fire_rate']:.4f}")
    print("\n--- FIREWALLED F1 & F2 ---")
    print("  F1 sub - hard @g* :", round(f1_summary["subtractive_minus_hard_at_g_star"]["mean"], 4), [round(x, 4) for x in f1_summary["subtractive_minus_hard_at_g_star"]["seed_ci_t39"]])
    print("  F1 bz0.75 - 0.90  :", round(f1_summary["beta_z_075_minus_090"]["mean"], 4))
    print("  F1 bz0.97 - 0.90  :", round(f1_summary["beta_z_097_minus_090"]["mean"], 4))
    print("  F2 centering D1D2 :", round(f2_summary["centering_gain_d1d2"]["mean"], 4), f"(unc={f2_summary['uncentered_d1d2_r2']})")
    print("  F2 centering Kal  :", round(f2_summary["centering_gain_kal_o1o2"]["mean"], 4), f"(unc={f2_summary['uncentered_kal_o1o2_r2']})")
    print("  F2 centering NLMS :", round(f2_summary["centering_gain_nlms_o1o2"]["mean"], 4), f"(unc={f2_summary['uncentered_nlms_o1o2_r2']})")
    print("\n--- FIREWALLED F4 (CONTINUOUS INVERTED-U) ---")
    for cls in ("tanh_matched", "linear_ssm_matched", "lif_pfj5_wide_g"):
        d = f4_summary[cls]
        print(
            f"  {cls:18s} g*={d['g_star']:5.2f} | D1D2 low={d['d1d2_delta_low']['mean']:+.4f} high={d['d1d2_delta_high']['mean']:+.4f} | "
            f"D3 low={d['d3_delta_low']['mean']:+.4f} high={d['d3_delta_high']['mean']:+.4f}"
        )


if __name__ == "__main__":
    main()
