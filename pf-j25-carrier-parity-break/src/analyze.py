"""PF-J25 Analysis, Pre-Registered Gates (CP1-CP7 + HB), Firewalled Diagnostics (G1-G4),
Full 8-Gate Leave-One-Seed-Out Stability (CP1-CP7 + HB), and 4-Panel Plot.

Implements frozen pre-code GO protocol 5b1e32b8db7fdbd4b6aeb4e1b0956104ce74b723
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

PROTOCOL_COMMIT = "5b1e32b8db7fdbd4b6aeb4e1b0956104ce74b723"
PROTOCOL_BLOB = "07c0f81df575db48f0a1d4585ce1c927e857deb3"

SEEDS = list(range(17201, 17241))
N_SEEDS = len(SEEDS)
T_CRIT_39 = 2.0226909200367604
T_CRIT_38 = 2.024394163911969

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
STRUCT_ARMS = ["carrier_inverted", "unseparated_mixed"]
ALL_COMPS = STRUCT_ARMS + SINGLE_ARMS

OFFLINE_BENCHES = ["C1_multiscale_white", "C2_multiscale_ar2", "C3_untuned_stress"]
ONLINE_BENCHES = ["O1_online_shift_white", "O2_online_shift_ar2"]
G1_COMPONENTS = ["loc", "dist", "arch"]
G2_VARIANTS = ["lam_0.01", "lam_0.1", "lam_1.0", "lam_10.0", "zscore_lam_1.0"]


def two_sided_p_t_odd(t_abs, df=39):
    """Exact closed-form two-sided Student-t p-value for odd df."""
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
    """Exact closed-form two-sided Student-t p-value for even df = 2m."""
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
        seed_ci_t39=[lo, hi] if df == 39 else [lo, hi],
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


def evaluate_gates(seeds, off_idx, on_idx, g1_idx):
    df = len(seeds) - 1

    def vec_c12(arm, col="r2"):
        return np.array(
            [
                0.5 * off_idx[(s, arm, "C1_multiscale_white")][col]
                + 0.5 * off_idx[(s, arm, "C2_multiscale_ar2")][col]
                for s in seeds
            ],
            dtype=float,
        )

    def vec_b(arm, bench, col="r2"):
        return np.array([off_idx[(s, arm, bench)][col] for s in seeds], dtype=float)

    def vec_o12(arm, readout="fixed_kalman"):
        return np.array(
            [
                0.5 * on_idx[(s, arm, "O1_online_shift_white", readout)]["eq_r2"]
                + 0.5 * on_idx[(s, arm, "O2_online_shift_ar2", readout)]["eq_r2"]
                for s in seeds
            ],
            dtype=float,
        )

    # CP1
    st_cp1 = seed_stats(vec_c12("carrier_hierarchy"), df=df)
    cf_cp1 = float(np.mean(vec_c12("carrier_hierarchy", "clip_frac")))
    cp1_pass = bool(
        st_cp1["mean"] >= 0.40 and st_cp1["seed_ci_t39"][0] > 0.35 and cf_cp1 <= 0.01
    )

    # CP2
    cp2_details = {}
    cp2_pass = True
    for b in SINGLE_ARMS:
        st_d = seed_stats(vec_c12("carrier_hierarchy") - vec_c12(b), df=df)
        m_c1 = float(
            np.mean(
                vec_b("carrier_hierarchy", "C1_multiscale_white")
                - vec_b(b, "C1_multiscale_white")
            )
        )
        m_c2 = float(
            np.mean(
                vec_b("carrier_hierarchy", "C2_multiscale_ar2")
                - vec_b(b, "C2_multiscale_ar2")
            )
        )
        ok = bool(
            st_d["mean"] >= 0.03 and st_d["seed_ci_t39"][0] > 0.0 and m_c1 > 0.0 and m_c2 > 0.0
        )
        cp2_details[b] = dict(
            passed=ok, stats=st_d, C1_mean=m_c1, C2_mean=m_c2, p_dir=dir_p(st_d)
        )
        if not ok:
            cp2_pass = False
    p_cp2 = max(cp2_details[b]["p_dir"] for b in SINGLE_ARMS)

    # CP3
    st_cp3 = seed_stats(
        vec_c12("carrier_hierarchy") - vec_c12("carrier_inverted"), df=df
    )
    inv_c1 = float(
        np.mean(
            vec_b("carrier_hierarchy", "C1_multiscale_white")
            - vec_b("carrier_inverted", "C1_multiscale_white")
        )
    )
    inv_c2 = float(
        np.mean(
            vec_b("carrier_hierarchy", "C2_multiscale_ar2")
            - vec_b("carrier_inverted", "C2_multiscale_ar2")
        )
    )
    cp3_pass = bool(
        st_cp3["mean"] >= 0.02
        and st_cp3["seed_ci_t39"][0] > 0.0
        and inv_c1 > 0.0
        and inv_c2 > 0.0
    )
    p_cp3 = dir_p(st_cp3)

    # CP4
    st_cp4 = seed_stats(
        vec_c12("carrier_hierarchy") - vec_c12("unseparated_mixed"), df=df
    )
    uns_c1 = float(
        np.mean(
            vec_b("carrier_hierarchy", "C1_multiscale_white")
            - vec_b("unseparated_mixed", "C1_multiscale_white")
        )
    )
    uns_c2 = float(
        np.mean(
            vec_b("carrier_hierarchy", "C2_multiscale_ar2")
            - vec_b("unseparated_mixed", "C2_multiscale_ar2")
        )
    )
    cp4_pass = bool(
        st_cp4["mean"] >= 0.02
        and st_cp4["seed_ci_t39"][0] > 0.0
        and uns_c1 > 0.0
        and uns_c2 > 0.0
    )
    p_cp4 = dir_p(st_cp4)

    # CP5
    st_c3_h = seed_stats(vec_b("carrier_hierarchy", "C3_untuned_stress"), df=df)
    cf_c3 = float(np.mean(vec_b("carrier_hierarchy", "C3_untuned_stress", "clip_frac")))
    cp5_comps = {}
    cp5_pass = bool(st_c3_h["mean"] >= 0.30 and cf_c3 <= 0.02)
    for k in ALL_COMPS:
        st_d = seed_stats(
            vec_b("carrier_hierarchy", "C3_untuned_stress")
            - vec_b(k, "C3_untuned_stress"),
            df=df,
        )
        if k in SINGLE_ARMS:
            ok = bool(st_d["mean"] >= 0.02 and st_d["seed_ci_t39"][0] > 0.0)
        else:
            ok = bool(st_d["mean"] > 0.0 and st_d["seed_ci_t39"][0] > 0.0)
        cp5_comps[k] = dict(passed=ok, stats=st_d, p_dir=dir_p(st_d))
        if not ok:
            cp5_pass = False
    p_cp5 = max(cp5_comps[k]["p_dir"] for k in ALL_COMPS)

    # CP6
    st_o_h = seed_stats(vec_o12("carrier_hierarchy", "fixed_kalman"), df=df)
    cp6_comps = {}
    cp6_pass = bool(st_o_h["mean"] >= 0.25 and st_o_h["seed_ci_t39"][0] > 0.20)
    for k in ALL_COMPS:
        st_d = seed_stats(
            vec_o12("carrier_hierarchy", "fixed_kalman") - vec_o12(k, "fixed_kalman"),
            df=df,
        )
        if k in SINGLE_ARMS:
            ok = bool(st_d["mean"] >= 0.02 and st_d["seed_ci_t39"][0] > 0.0)
        else:
            ok = bool(st_d["mean"] >= -0.01 and st_d["seed_ci_t39"][0] > -0.01)
        cp6_comps[k] = dict(passed=ok, stats=st_d, p_dir=dir_p(st_d))
        if not ok:
            cp6_pass = False
    p_cp6 = max(cp6_comps[b]["p_dir"] for b in SINGLE_ARMS)

    # CP7
    cp7_comps = {}
    cp7_pass = True
    for c in G1_COMPONENTS:
        vals = np.array(
            [
                0.5 * g1_idx[(s, "carrier_hierarchy", "C1_multiscale_white", c)]
                + 0.5 * g1_idx[(s, "carrier_hierarchy", "C2_multiscale_ar2", c)]
                for s in seeds
            ],
            dtype=float,
        )
        st_c = seed_stats(vals, df=df)
        ok = bool(st_c["mean"] >= 0.15 and st_c["seed_ci_t39"][0] > 0.10)
        cp7_comps[c] = dict(passed=ok, stats=st_c)
        if not ok:
            cp7_pass = False

    # HB
    raw_p = dict(CP2=p_cp2, CP3=p_cp3, CP4=p_cp4, CP5=p_cp5, CP6=p_cp6)
    adj_p = holm_bonferroni(raw_p)
    hb_pass = bool(all(v < 0.05 for v in adj_p.values()))

    flags = dict(
        CP1=cp1_pass,
        CP2=cp2_pass,
        CP3=cp3_pass,
        CP4=cp4_pass,
        CP5=cp5_pass,
        CP6=cp6_pass,
        CP7=cp7_pass,
        HB=hb_pass,
    )
    gates = dict(
        CP1=dict(passed=cp1_pass, stats=st_cp1, mean_clip_frac=cf_cp1),
        CP2=dict(passed=cp2_pass, comparators=cp2_details, p_dir=p_cp2, p_adj=adj_p["CP2"]),
        CP3=dict(
            passed=cp3_pass,
            stats=st_cp3,
            C1_mean=inv_c1,
            C2_mean=inv_c2,
            p_dir=p_cp3,
            p_adj=adj_p["CP3"],
        ),
        CP4=dict(
            passed=cp4_pass,
            stats=st_cp4,
            C1_mean=uns_c1,
            C2_mean=uns_c2,
            p_dir=p_cp4,
            p_adj=adj_p["CP4"],
        ),
        CP5=dict(
            passed=cp5_pass,
            carrier_hierarchy=st_c3_h,
            mean_clip_frac=cf_c3,
            comparators=cp5_comps,
            p_dir=p_cp5,
            p_adj=adj_p["CP5"],
        ),
        CP6=dict(
            passed=cp6_pass,
            carrier_hierarchy=st_o_h,
            comparators=cp6_comps,
            p_dir=p_cp6,
            p_adj=adj_p["CP6"],
        ),
        CP7=dict(passed=cp7_pass, components=cp7_comps),
        HB=dict(passed=hb_pass, raw_p=raw_p, adj_p=adj_p),
    )
    return flags, gates


def loso_check(off_idx, on_idx, g1_idx, base_flags):
    """Full 8-gate leave-one-seed-out check across CP1-CP7 AND HB (n = 39, df = 38)."""
    flips = []
    for drop_s in SEEDS:
        sub = [s for s in SEEDS if s != drop_s]
        cur_flags, _ = evaluate_gates(sub, off_idx, on_idx, g1_idx)
        for g, val in cur_flags.items():
            if val != base_flags[g]:
                flips.append((drop_s, g, base_flags[g], val))
    return dict(n_flips=len(flips), gates_checked=list(base_flags.keys()), flips=flips)


def make_plot(summary):
    if not HAS_MPL:
        print("[PF-J25] matplotlib not available; skipping plot.", flush=True)
        return

    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.8), dpi=150)
    short = {
        "carrier_hierarchy": "carrier\nhierarchy",
        "carrier_inverted": "carrier\ninverted",
        "unseparated_mixed": "unsep\nmixed",
        "single_ring1_tanh": "single\nring1 tanh",
        "single_global_tanh": "single\nglob tanh",
        "single_global_linear": "single\nglob lin",
        "single_slow_archive": "single\nslow arch",
    }
    colors = ["#1f77b4", "#ff7f0e", "#9467bd", "#2ca02c", "#17becf", "#8c564b", "#d62728"]
    x = np.arange(len(ARMS))

    # Panel A: Offline C1+C2 and Untuned C3
    ax = axes[0, 0]
    w = 0.36
    m12 = [summary["arm_summary"][a]["C1_C2_r2"]["mean"] for a in ARMS]
    c12 = [
        summary["arm_summary"][a]["C1_C2_r2"]["mean"]
        - summary["arm_summary"][a]["C1_C2_r2"]["seed_ci_t39"][0]
        for a in ARMS
    ]
    m3 = [summary["arm_summary"][a]["C3_r2"]["mean"] for a in ARMS]
    c3 = [
        summary["arm_summary"][a]["C3_r2"]["mean"]
        - summary["arm_summary"][a]["C3_r2"]["seed_ci_t39"][0]
        for a in ARMS
    ]
    ax.bar(x - w / 2, m12, w, yerr=c12, capsize=3, color=colors, alpha=0.92, label="C1+C2 (offline)")
    ax.bar(x + w / 2, m3, w, yerr=c3, capsize=3, color=colors, alpha=0.42, hatch="//", edgecolor="black", lw=0.6, label="C3 (untuned)")
    ax.axhline(0.40, color="black", ls="--", lw=0.9, label="CP1 bar (0.40)")
    ax.set_xticks(x)
    ax.set_xticklabels([short[a] for a in ARMS], fontsize=8)
    ax.set_ylabel("Test R² (mean ± 95% t39 CI)")
    ax.set_title("A. Offline Multi-Scale Performance (C1+C2 & Untuned C3)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    # Panel B: Online O1+O2 (fixed_kalman vs cont_nlms)
    ax = axes[0, 1]
    mk = [summary["arm_summary"][a]["O1_O2_kal_eq"]["mean"] for a in ARMS]
    ck = [
        summary["arm_summary"][a]["O1_O2_kal_eq"]["mean"]
        - summary["arm_summary"][a]["O1_O2_kal_eq"]["seed_ci_t39"][0]
        for a in ARMS
    ]
    mn = [summary["arm_summary"][a]["O1_O2_nlms_eq"]["mean"] for a in ARMS]
    cn = [
        summary["arm_summary"][a]["O1_O2_nlms_eq"]["mean"]
        - summary["arm_summary"][a]["O1_O2_nlms_eq"]["seed_ci_t39"][0]
        for a in ARMS
    ]
    ax.bar(x - w / 2, mk, w, yerr=ck, capsize=3, color=colors, alpha=0.92, label="fixed_kalman (14.2k MAC)")
    ax.bar(x + w / 2, mn, w, yerr=cn, capsize=3, color=colors, alpha=0.42, hatch="..", edgecolor="black", lw=0.6, label="cont_nlms G3 (1.44k MAC)")
    ax.axhline(0.25, color="black", ls="--", lw=0.9, label="CP6 bar (0.25)")
    ax.set_xticks(x)
    ax.set_xticklabels([short[a] for a in ARMS], fontsize=8)
    ax.set_ylabel("Equal-Block R² (mean ± 95% t39 CI)")
    ax.set_title("B. Online Shift Performance (O1+O2)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    # Panel C: G1 Component Decomposition (loc, dist, arch) on C1+C2
    ax = axes[1, 0]
    bw = 0.25
    for idx_c, (cname, clabel, alpha_v) in enumerate(
        [("loc", "y_loc (d=0 even)", 0.95), ("dist", "y_dist (d=2 even)", 0.65), ("arch", "y_arch (slow)", 0.35)]
    ):
        vals = [summary["G1_components_C1C2"][a][cname]["mean"] for a in ARMS]
        ax.bar(x + (idx_c - 1) * bw, vals, bw, label=clabel, alpha=alpha_v, edgecolor="black", lw=0.5)
    ax.axhline(0.15, color="black", ls="--", lw=0.9, label="CP7 bar (0.15)")
    ax.axhline(0.0, color="gray", lw=0.7)
    ax.set_xticks(x)
    ax.set_xticklabels([short[a] for a in ARMS], fontsize=8)
    ax.set_ylabel("Component R² (C1+C2)")
    ax.set_title("C. G1 Parity-Broken Component Decomposition (C1+C2)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    # Panel D: G2 Ridge & Feature-Scale Sensitivity on C1+C2
    ax = axes[1, 1]
    vlabels = [
        ("lam_0.01", "λ=0.01"),
        ("lam_0.1", "λ=0.1"),
        ("lam_1.0", "λ=1.0"),
        ("lam_10.0", "λ=10"),
        ("zscore_lam_1.0", "z+λ=1"),
    ]
    vx = np.arange(len(vlabels))
    for a, col in zip(ARMS, colors):
        yv = [summary["G2_ridge_sensitivity"][a][vk]["mean"] for vk, _ in vlabels]
        ax.plot(vx, yv, marker="o", lw=1.8, color=col, label=a)
    ax.set_xticks(vx)
    ax.set_xticklabels([vl for _, vl in vlabels], fontsize=8.5)
    ax.set_ylabel("Offline R² (C1+C2)")
    ax.set_title("D. G2 Ridge & Feature-Scale Sensitivity (C1+C2)")
    ax.legend(fontsize=7.2, ncol=2)
    ax.grid(alpha=0.25)

    verdict = summary["verdict"]
    fig.suptitle(
        f"PF-J25 Parity-Broken Carrier Division Spatial Ring (n=40 seeds 17201-17240)\n{verdict}",
        fontsize=11,
        fontweight="bold",
    )
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out_png = os.path.join(RES, "pf_j25_carrier_parity_break.png")
    plt.savefig(out_png)
    plt.close(fig)
    print(f"[PF-J25] Saved figure: {out_png}", flush=True)


def main():
    # Sanity verify exact closed-form df=38 & df=39 p-value functions at 95% critical values
    assert abs(two_sided_p_t_odd(T_CRIT_39, 39) - 0.05) < 1e-10
    assert abs(two_sided_p_t_even(T_CRIT_38, 38) - 0.05) < 1e-10

    off_rows = load_csv(os.path.join(RES, "offline_trials.csv"))
    on_rows = load_csv(os.path.join(RES, "online_trials.csv"))
    g1_rows = load_csv(os.path.join(RES, "g1_component_trials.csv"))
    g2_rows = load_csv(os.path.join(RES, "g2_ridge_sensitivity_trials.csv"))
    with open(os.path.join(RES, "calibration.json")) as f:
        cal = json.load(f)

    off_idx = {}
    for r in off_rows:
        off_idx[(int(r["seed"]), r["arm"], r["bench"])] = {
            k: float(v) for k, v in r.items() if k not in ("seed", "arm", "bench")
        }

    on_idx = {}
    for r in on_rows:
        on_idx[(int(r["seed"]), r["arm"], r["bench"], r["readout"])] = {
            k: float(v) for k, v in r.items() if k not in ("seed", "arm", "bench", "readout")
        }

    g1_idx = {}
    for r in g1_rows:
        g1_idx[(int(r["seed"]), r["arm"], r["bench"], r["component"])] = float(r["r2"])

    g2_idx = {}
    for r in g2_rows:
        g2_idx[(int(r["seed"]), r["arm"], r["bench"], r["variant"])] = float(r["r2"])

    def vec_c12(arm, col="r2"):
        return np.array(
            [
                0.5 * off_idx[(s, arm, "C1_multiscale_white")][col]
                + 0.5 * off_idx[(s, arm, "C2_multiscale_ar2")][col]
                for s in SEEDS
            ],
            dtype=float,
        )

    def vec_b(arm, bench, col="r2"):
        return np.array([off_idx[(s, arm, bench)][col] for s in SEEDS], dtype=float)

    def vec_o12(arm, readout="fixed_kalman"):
        return np.array(
            [
                0.5 * on_idx[(s, arm, "O1_online_shift_white", readout)]["eq_r2"]
                + 0.5 * on_idx[(s, arm, "O2_online_shift_ar2", readout)]["eq_r2"]
                for s in SEEDS
            ],
            dtype=float,
        )

    arm_summary = {}
    for arm in ARMS:
        arm_summary[arm] = dict(
            C1_r2=seed_stats(vec_b(arm, "C1_multiscale_white")),
            C2_r2=seed_stats(vec_b(arm, "C2_multiscale_ar2")),
            C1_C2_r2=seed_stats(vec_c12(arm)),
            C3_r2=seed_stats(vec_b(arm, "C3_untuned_stress")),
            O1_kal_eq=seed_stats(
                [on_idx[(s, arm, "O1_online_shift_white", "fixed_kalman")]["eq_r2"] for s in SEEDS]
            ),
            O2_kal_eq=seed_stats(
                [on_idx[(s, arm, "O2_online_shift_ar2", "fixed_kalman")]["eq_r2"] for s in SEEDS]
            ),
            O1_O2_kal_eq=seed_stats(vec_o12(arm, "fixed_kalman")),
            O1_O2_nlms_eq=seed_stats(vec_o12(arm, "cont_nlms")),
            clip_C1C2_mean=float(np.mean(vec_c12(arm, "clip_frac"))),
            clip_C3_mean=float(np.mean(vec_b(arm, "C3_untuned_stress", "clip_frac"))),
            clip_A_C1C2_mean=float(np.mean(vec_c12(arm, "clip_A"))),
            clip_B_C1C2_mean=float(np.mean(vec_c12(arm, "clip_B"))),
            clip_C_C1C2_mean=float(np.mean(vec_c12(arm, "clip_C"))),
            mean_edge_dist=float(np.mean(vec_b(arm, "C1_multiscale_white", "mean_edge_dist"))),
            nl_edge_dist_sum=float(np.mean(vec_b(arm, "C1_multiscale_white", "nl_edge_dist_sum"))),
            calibration=cal["arms"][arm],
        )

    gate_flags, gates = evaluate_gates(SEEDS, off_idx, on_idx, g1_idx)
    n_pass = sum(int(v) for v in gate_flags.values())
    n_tot = len(gate_flags)
    primary_pass = all(gate_flags.values())
    verdict = (
        f"PRIMARY PASSED ({n_pass}/{n_tot} passed)"
        if primary_pass
        else f"PRIMARY FAILED ({n_pass}/{n_tot} passed) — KILL-SWITCH EXECUTED"
    )

    loso = loso_check(off_idx, on_idx, g1_idx, gate_flags)

    # Firewalled G1 summaries
    g1_c12 = {}
    g1_c3 = {}
    for arm in ARMS:
        g1_c12[arm] = {}
        g1_c3[arm] = {}
        for c in G1_COMPONENTS:
            v12 = np.array(
                [
                    0.5 * g1_idx[(s, arm, "C1_multiscale_white", c)]
                    + 0.5 * g1_idx[(s, arm, "C2_multiscale_ar2", c)]
                    for s in SEEDS
                ],
                dtype=float,
            )
            v3 = np.array([g1_idx[(s, arm, "C3_untuned_stress", c)] for s in SEEDS], dtype=float)
            g1_c12[arm][c] = seed_stats(v12)
            g1_c3[arm][c] = seed_stats(v3)

    # Firewalled G2 summaries
    g2_c12 = {}
    for arm in ARMS:
        g2_c12[arm] = {}
        for var in G2_VARIANTS:
            v12 = np.array(
                [
                    0.5 * g2_idx[(s, arm, "C1_multiscale_white", var)]
                    + 0.5 * g2_idx[(s, arm, "C2_multiscale_ar2", var)]
                    for s in SEEDS
                ],
                dtype=float,
            )
            g2_c12[arm][var] = seed_stats(v12)

    # Firewalled G3 online Pareto & descriptive ring edge-distance summary
    g3_pareto = {}
    for arm in ARMS:
        vk = vec_o12(arm, "fixed_kalman")
        vn = vec_o12(arm, "cont_nlms")
        g3_pareto[arm] = dict(
            fixed_kalman=seed_stats(vk),
            cont_nlms=seed_stats(vn),
            nlms_minus_kalman=seed_stats(vn - vk),
            mean_edge_dist=arm_summary[arm]["mean_edge_dist"],
            nl_edge_dist_sum=arm_summary[arm]["nl_edge_dist_sum"],
        )

    summary = dict(
        study="PF-J25",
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
        G1_components_C1C2=g1_c12,
        G1_components_C3=g1_c3,
        G2_ridge_sensitivity=g2_c12,
        G3_online_pareto_and_edges=g3_pareto,
    )

    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    make_plot(summary)

    print("=" * 78)
    print(f"PF-J25 VERDICT: {verdict}")
    print("=" * 78)
    st1 = gates["CP1"]["stats"]
    print(
        f"CP1 (C1+C2 floor): {'PASS' if gate_flags['CP1'] else 'FAIL'} | "
        f"hier={st1['mean']:.4f} CI[{st1['seed_ci_t39'][0]:.4f}, {st1['seed_ci_t39'][1]:.4f}], "
        f"clip={gates['CP1']['mean_clip_frac']:.6f}"
    )
    print(
        f"CP2 (vs 4 singles, C1+C2): {'PASS' if gate_flags['CP2'] else 'FAIL'} | "
        f"p_adj={gates['CP2']['p_adj']:.4g}"
    )
    for b, d in gates["CP2"]["comparators"].items():
        st = d["stats"]
        print(
            f"   vs {b:20s}: {st['mean']:+.4f} CI[{st['seed_ci_t39'][0]:+.4f}, {st['seed_ci_t39'][1]:+.4f}] "
            f"({st['seed_wins']}/40) C1={d['C1_mean']:+.4f} C2={d['C2_mean']:+.4f} {'PASS' if d['passed'] else 'FAIL'}"
        )
    st3 = gates["CP3"]["stats"]
    print(
        f"CP3 (vs carrier_inverted): {'PASS' if gate_flags['CP3'] else 'FAIL'} | "
        f"{st3['mean']:+.4f} CI[{st3['seed_ci_t39'][0]:+.4f}, {st3['seed_ci_t39'][1]:+.4f}] "
        f"({st3['seed_wins']}/40) C1={gates['CP3']['C1_mean']:+.4f} C2={gates['CP3']['C2_mean']:+.4f} p_adj={gates['CP3']['p_adj']:.4g}"
    )
    st4 = gates["CP4"]["stats"]
    print(
        f"CP4 (vs unseparated_mixed): {'PASS' if gate_flags['CP4'] else 'FAIL'} | "
        f"{st4['mean']:+.4f} CI[{st4['seed_ci_t39'][0]:+.4f}, {st4['seed_ci_t39'][1]:+.4f}] "
        f"({st4['seed_wins']}/40) C1={gates['CP4']['C1_mean']:+.4f} C2={gates['CP4']['C2_mean']:+.4f} p_adj={gates['CP4']['p_adj']:.4g}"
    )
    st5 = gates["CP5"]["carrier_hierarchy"]
    print(
        f"CP5 (untuned C3): {'PASS' if gate_flags['CP5'] else 'FAIL'} | "
        f"hier={st5['mean']:.4f} CI[{st5['seed_ci_t39'][0]:.4f}, {st5['seed_ci_t39'][1]:.4f}], "
        f"clip={gates['CP5']['mean_clip_frac']:.6f}, p_adj={gates['CP5']['p_adj']:.4g}"
    )
    for k, d in gates["CP5"]["comparators"].items():
        st = d["stats"]
        print(
            f"   vs {k:20s}: {st['mean']:+.4f} CI[{st['seed_ci_t39'][0]:+.4f}, {st['seed_ci_t39'][1]:+.4f}] "
            f"({st['seed_wins']}/40) {'PASS' if d['passed'] else 'FAIL'}"
        )
    st6 = gates["CP6"]["carrier_hierarchy"]
    print(
        f"CP6 (online O1+O2 Kal): {'PASS' if gate_flags['CP6'] else 'FAIL'} | "
        f"hier={st6['mean']:.4f} CI[{st6['seed_ci_t39'][0]:.4f}, {st6['seed_ci_t39'][1]:.4f}], "
        f"p_adj={gates['CP6']['p_adj']:.4g}"
    )
    for k, d in gates["CP6"]["comparators"].items():
        st = d["stats"]
        print(
            f"   vs {k:20s}: {st['mean']:+.4f} CI[{st['seed_ci_t39'][0]:+.4f}, {st['seed_ci_t39'][1]:+.4f}] "
            f"({st['seed_wins']}/40) {'PASS' if d['passed'] else 'FAIL'}"
        )
    c7 = gates["CP7"]["components"]
    print(
        f"CP7 (3 components C1+C2): {'PASS' if gate_flags['CP7'] else 'FAIL'} | "
        f"loc={c7['loc']['stats']['mean']:.4f} [{c7['loc']['stats']['seed_ci_t39'][0]:.4f}], "
        f"dist={c7['dist']['stats']['mean']:.4f} [{c7['dist']['stats']['seed_ci_t39'][0]:.4f}], "
        f"arch={c7['arch']['stats']['mean']:.4f} [{c7['arch']['stats']['seed_ci_t39'][0]:.4f}]"
    )
    print(f"HB: {'PASS' if gate_flags['HB'] else 'FAIL'} | adj_p={gates['HB']['adj_p']}")
    print(f"Leave-one-seed-out flips (all 8 gates): {loso['n_flips']}")
    print("-" * 78)
    print("Arm Means (C1+C2 | C3 | O1+O2 Kal | O1+O2 NLMS | loc | dist | arch):")
    for a in ARMS:
        s_a = arm_summary[a]
        print(
            f"  {a:20s}: {s_a['C1_C2_r2']['mean']:.4f} | {s_a['C3_r2']['mean']:.4f} | "
            f"{s_a['O1_O2_kal_eq']['mean']:.4f} | {s_a['O1_O2_nlms_eq']['mean']:.4f} | "
            f"{g1_c12[a]['loc']['mean']:.4f} | {g1_c12[a]['dist']['mean']:.4f} | {g1_c12[a]['arch']['mean']:.4f}"
        )


if __name__ == "__main__":
    main()
