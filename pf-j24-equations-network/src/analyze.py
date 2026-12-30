"""PF-J24 Analysis, Pre-Registered Gates (EN1-EN6 + HB), Firewalled Diagnostics (F1-F4),
Leave-One-Seed-Out Stability, and Plot.

Implements frozen pre-code GO protocol 2099fbe89ec57bd4a27a3f8ad71586a68bf75a70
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

PROTOCOL_COMMIT = "2099fbe89ec57bd4a27a3f8ad71586a68bf75a70"
PROTOCOL_BLOB = "bca45632075516ea1b8e9cd604cc59c74baf90e7"

SEEDS = list(range(16201, 16241))
N_SEEDS = len(SEEDS)
T_CRIT_39 = 2.0226909200367604

ARMS = [
    "eq_net_coupled",
    "eq_net_uncoupled",
    "homog_tanh",
    "homog_osc",
    "homog_slow_lin",
]
HOMOG_ARMS = ["homog_tanh", "homog_osc", "homog_slow_lin"]
ALL_COMPS = ["eq_net_uncoupled"] + HOMOG_ARMS

OFFLINE_BENCHES = ["E1_multiregime_white", "E2_multiregime_ar2", "E3_untuned_stress"]
ONLINE_BENCHES = ["O1_online_shift_white", "O2_online_shift_ar2"]
F1_COMPONENTS = ["osc", "slow", "nl_cross", "even_fast", "odd_fast", "cross_A_q"]
F2_VARIANTS = ["lam_0.01", "lam_0.1", "lam_1.0", "lam_10.0", "zscore_lam_1.0"]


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


def loso_check(off_idx, on_idx, f1_idx, base_flags):
    t_crit_38 = 2.024394163911969

    def st39(arr):
        m = float(np.mean(arr))
        se = float(np.std(arr, ddof=1) / math.sqrt(len(arr)))
        return m, m - t_crit_38 * se

    flips = []
    for drop_s in SEEDS:
        sub = [s for s in SEEDS if s != drop_s]

        def e12(arm):
            return np.array(
                [0.5 * off_idx[(s, arm, "E1_multiregime_white")]["r2"] + 0.5 * off_idx[(s, arm, "E2_multiregime_ar2")]["r2"] for s in sub],
                dtype=float,
            )

        def e3(arm):
            return np.array([off_idx[(s, arm, "E3_untuned_stress")]["r2"] for s in sub], dtype=float)

        def o12(arm):
            return np.array(
                [0.5 * on_idx[(s, arm, "O1_online_shift_white", "fixed_kalman")]["eq_r2"] + 0.5 * on_idx[(s, arm, "O2_online_shift_ar2", "fixed_kalman")]["eq_r2"] for s in sub],
                dtype=float,
            )

        # EN1
        m1, lb1 = st39(e12("eq_net_coupled"))
        cf1 = float(np.mean([0.5 * off_idx[(s, "eq_net_coupled", "E1_multiregime_white")]["clip_frac"] + 0.5 * off_idx[(s, "eq_net_coupled", "E2_multiregime_ar2")]["clip_frac"] for s in sub]))
        en1 = bool(m1 >= 0.40 and lb1 > 0.35 and cf1 <= 0.01)

        # EN2
        en2 = True
        for b in HOMOG_ARMS:
            dm, dlb = st39(e12("eq_net_coupled") - e12(b))
            m_e1 = float(np.mean([off_idx[(s, "eq_net_coupled", "E1_multiregime_white")]["r2"] - off_idx[(s, b, "E1_multiregime_white")]["r2"] for s in sub]))
            m_e2 = float(np.mean([off_idx[(s, "eq_net_coupled", "E2_multiregime_ar2")]["r2"] - off_idx[(s, b, "E2_multiregime_ar2")]["r2"] for s in sub]))
            if not (dm >= 0.03 and dlb > 0.0 and m_e1 > 0.0 and m_e2 > 0.0):
                en2 = False

        # EN3
        um, ulb = st39(e12("eq_net_coupled") - e12("eq_net_uncoupled"))
        u_e1 = float(np.mean([off_idx[(s, "eq_net_coupled", "E1_multiregime_white")]["r2"] - off_idx[(s, "eq_net_uncoupled", "E1_multiregime_white")]["r2"] for s in sub]))
        u_e2 = float(np.mean([off_idx[(s, "eq_net_coupled", "E2_multiregime_ar2")]["r2"] - off_idx[(s, "eq_net_uncoupled", "E2_multiregime_ar2")]["r2"] for s in sub]))
        en3 = bool(um >= 0.02 and ulb > 0.0 and u_e1 > 0.0 and u_e2 > 0.0)

        # EN4
        m4 = float(np.mean(e3("eq_net_coupled")))
        cf4 = float(np.mean([off_idx[(s, "eq_net_coupled", "E3_untuned_stress")]["clip_frac"] for s in sub]))
        en4 = bool(m4 >= 0.30 and cf4 <= 0.02)
        for b in HOMOG_ARMS:
            dm, dlb = st39(e3("eq_net_coupled") - e3(b))
            if not (dm >= 0.02 and dlb > 0.0):
                en4 = False
        du4, dlu4 = st39(e3("eq_net_coupled") - e3("eq_net_uncoupled"))
        if not (du4 > 0.0 and dlu4 > 0.0):
            en4 = False

        # EN5
        m5, lb5 = st39(o12("eq_net_coupled"))
        en5 = bool(m5 >= 0.25 and lb5 > 0.20)
        for b in HOMOG_ARMS:
            dm, dlb = st39(o12("eq_net_coupled") - o12(b))
            if not (dm >= 0.02 and dlb > 0.0):
                en5 = False
        du5, dlu5 = st39(o12("eq_net_coupled") - o12("eq_net_uncoupled"))
        if not (du5 >= -0.01 and dlu5 > -0.01):
            en5 = False

        # EN6
        en6 = True
        for c in ("osc", "slow", "nl_cross"):
            vals = np.array([0.5 * f1_idx[(s, "eq_net_coupled", "E1_multiregime_white", c)] + 0.5 * f1_idx[(s, "eq_net_coupled", "E2_multiregime_ar2", c)] for s in sub], dtype=float)
            mc, lbc = st39(vals)
            if not (mc >= 0.20 and lbc > 0.15):
                en6 = False

        cur = dict(EN1=en1, EN2=en2, EN3=en3, EN4=en4, EN5=en5, EN6=en6)
        for g, val in cur.items():
            if val != base_flags[g]:
                flips.append((drop_s, g, base_flags[g], val))

    return dict(n_flips=len(flips), flips=flips)


def make_plot(summary):
    if not HAS_MPL:
        print("[PF-J24] matplotlib not available; skipping plot.", flush=True)
        return

    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.5), dpi=150)
    short = {
        "eq_net_coupled": "eq_net\ncoupled",
        "eq_net_uncoupled": "eq_net\nuncoupled",
        "homog_tanh": "homog\ntanh",
        "homog_osc": "homog\nosc",
        "homog_slow_lin": "homog\nslow_lin",
    }
    colors = ["#1f77b4", "#9467bd", "#2ca02c", "#ff7f0e", "#d62728"]
    x = np.arange(len(ARMS))

    # Panel A: Offline E1+E2 and Untuned E3
    ax = axes[0, 0]
    w = 0.36
    m12 = [summary["arm_summary"][a]["E1_E2_r2"]["mean"] for a in ARMS]
    c12 = [summary["arm_summary"][a]["E1_E2_r2"]["mean"] - summary["arm_summary"][a]["E1_E2_r2"]["seed_ci_t39"][0] for a in ARMS]
    m3 = [summary["arm_summary"][a]["E3_r2"]["mean"] for a in ARMS]
    c3 = [summary["arm_summary"][a]["E3_r2"]["mean"] - summary["arm_summary"][a]["E3_r2"]["seed_ci_t39"][0] for a in ARMS]
    ax.bar(x - w / 2, m12, w, yerr=c12, capsize=3, color=colors, alpha=0.9, label="E1+E2 (offline)")
    ax.bar(x + w / 2, m3, w, yerr=c3, capsize=3, color=colors, alpha=0.45, hatch="//", edgecolor="black", lw=0.6, label="E3 (untuned noisy)")
    ax.axhline(0.40, color="black", ls="--", lw=0.9, label="EN1 bar (0.40)")
    ax.set_xticks(x)
    ax.set_xticklabels([short[a] for a in ARMS], fontsize=8.5)
    ax.set_ylabel("Test R² (mean ± 95% t39 CI)")
    ax.set_title("A. Offline Multi-Regime Performance (E1+E2 & Untuned E3)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    # Panel B: Online O1+O2 (fixed_kalman vs cont_nlms)
    ax = axes[0, 1]
    mk = [summary["arm_summary"][a]["O1_O2_kal_eq"]["mean"] for a in ARMS]
    ck = [summary["arm_summary"][a]["O1_O2_kal_eq"]["mean"] - summary["arm_summary"][a]["O1_O2_kal_eq"]["seed_ci_t39"][0] for a in ARMS]
    mn = [summary["arm_summary"][a]["O1_O2_nlms_eq"]["mean"] for a in ARMS]
    cn = [summary["arm_summary"][a]["O1_O2_nlms_eq"]["mean"] - summary["arm_summary"][a]["O1_O2_nlms_eq"]["seed_ci_t39"][0] for a in ARMS]
    ax.bar(x - w / 2, mk, w, yerr=ck, capsize=3, color=colors, alpha=0.9, label="fixed_kalman (14.2k MAC)")
    ax.bar(x + w / 2, mn, w, yerr=cn, capsize=3, color=colors, alpha=0.45, hatch="..", edgecolor="black", lw=0.6, label="cont_nlms F3 (1.44k MAC)")
    ax.axhline(0.25, color="black", ls="--", lw=0.9, label="EN5 bar (0.25)")
    ax.set_xticks(x)
    ax.set_xticklabels([short[a] for a in ARMS], fontsize=8.5)
    ax.set_ylabel("Equal-Block R² (mean ± 95% t39 CI)")
    ax.set_title("B. Online Shift Performance (O1+O2)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    # Panel C: F1 Component Decomposition on E1+E2 (osc, slow, nl_cross)
    ax = axes[1, 0]
    bw = 0.25
    for idx_c, (cname, clabel, alpha_v) in enumerate([
        ("osc", "y_osc", 0.95),
        ("slow", "y_slow", 0.65),
        ("nl_cross", "y_nl_cross", 0.35),
    ]):
        vals = [summary["F1_components_E1E2"][a][cname]["mean"] for a in ARMS]
        ax.bar(x + (idx_c - 1) * bw, vals, bw, label=clabel, alpha=alpha_v, edgecolor="black", lw=0.5)
    ax.axhline(0.20, color="black", ls="--", lw=0.9, label="EN6 bar (0.20)")
    ax.set_xticks(x)
    ax.set_xticklabels([short[a] for a in ARMS], fontsize=8.5)
    ax.set_ylabel("Component R² (E1+E2)")
    ax.set_title("C. F1 Component Decomposition (y_osc / y_slow / y_nl_cross)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    # Panel D: F1 Sub-Component Decomposition of y_nl_cross (even_fast, odd_fast, cross_A_q)
    ax = axes[1, 1]
    for idx_c, (cname, clabel, alpha_v) in enumerate([
        ("even_fast", "even_fast (u_1 u_3)", 0.95),
        ("odd_fast", "odd_fast (cubic)", 0.65),
        ("cross_A_q", "cross (A_s * q_s)", 0.35),
    ]):
        vals = [summary["F1_components_E1E2"][a][cname]["mean"] for a in ARMS]
        ax.bar(x + (idx_c - 1) * bw, vals, bw, label=clabel, alpha=alpha_v, edgecolor="black", lw=0.5)
    ax.axhline(0.0, color="gray", lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([short[a] for a in ARMS], fontsize=8.5)
    ax.set_ylabel("Sub-Component R² (E1+E2)")
    ax.set_title("D. F1 Parity & Cross-Scale Sub-Components")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    verdict = summary["verdict"]
    fig.suptitle(
        f"PF-J24 Heterogeneous Coupled Equations Network (n=40 seeds 16201-16240)\n{verdict}",
        fontsize=11,
        fontweight="bold",
    )
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out_png = os.path.join(RES, "pf_j24_equations_network.png")
    plt.savefig(out_png)
    plt.close(fig)
    print(f"[PF-J24] Saved figure: {out_png}", flush=True)


def main():
    off_rows = load_csv(os.path.join(RES, "offline_trials.csv"))
    on_rows = load_csv(os.path.join(RES, "online_trials.csv"))
    f1_rows = load_csv(os.path.join(RES, "f1_component_trials.csv"))
    f2_rows = load_csv(os.path.join(RES, "f2_ridge_sensitivity_trials.csv"))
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

    f1_idx = {}
    for r in f1_rows:
        f1_idx[(int(r["seed"]), r["arm"], r["bench"], r["component"])] = float(r["r2"])

    f2_idx = {}
    for r in f2_rows:
        f2_idx[(int(r["seed"]), r["arm"], r["bench"], r["variant"])] = float(r["r2"])

    def vec_e12(arm, col="r2"):
        return np.array(
            [0.5 * off_idx[(s, arm, "E1_multiregime_white")][col] + 0.5 * off_idx[(s, arm, "E2_multiregime_ar2")][col] for s in SEEDS],
            dtype=float,
        )

    def vec_b(arm, bench, col="r2"):
        return np.array([off_idx[(s, arm, bench)][col] for s in SEEDS], dtype=float)

    def vec_o12(arm, readout="fixed_kalman"):
        return np.array(
            [0.5 * on_idx[(s, arm, "O1_online_shift_white", readout)]["eq_r2"] + 0.5 * on_idx[(s, arm, "O2_online_shift_ar2", readout)]["eq_r2"] for s in SEEDS],
            dtype=float,
        )

    # Arm summary
    arm_summary = {}
    for arm in ARMS:
        arm_summary[arm] = dict(
            E1_r2=seed_stats(vec_b(arm, "E1_multiregime_white")),
            E2_r2=seed_stats(vec_b(arm, "E2_multiregime_ar2")),
            E1_E2_r2=seed_stats(vec_e12(arm)),
            E3_r2=seed_stats(vec_b(arm, "E3_untuned_stress")),
            O1_kal_eq=seed_stats([on_idx[(s, arm, "O1_online_shift_white", "fixed_kalman")]["eq_r2"] for s in SEEDS]),
            O2_kal_eq=seed_stats([on_idx[(s, arm, "O2_online_shift_ar2", "fixed_kalman")]["eq_r2"] for s in SEEDS]),
            O1_O2_kal_eq=seed_stats(vec_o12(arm, "fixed_kalman")),
            O1_O2_nlms_eq=seed_stats(vec_o12(arm, "cont_nlms")),
            clip_E1E2_mean=float(np.mean(vec_e12(arm, "clip_frac"))),
            clip_E3_mean=float(np.mean(vec_b(arm, "E3_untuned_stress", "clip_frac"))),
            clip_O_E1E2_mean=float(np.mean(vec_e12(arm, "clip_frac_O"))),
            clip_L_E1E2_mean=float(np.mean(vec_e12(arm, "clip_frac_L"))),
            calibration=cal["arms"][arm],
        )

    # --- EN1 ---
    st_en1 = arm_summary["eq_net_coupled"]["E1_E2_r2"]
    cf_en1 = arm_summary["eq_net_coupled"]["clip_E1E2_mean"]
    en1_pass = bool(st_en1["mean"] >= 0.40 and st_en1["seed_ci_t39"][0] > 0.35 and cf_en1 <= 0.01)

    # --- EN2 (vs 3 homogeneous baselines on E1+E2) ---
    en2_details = {}
    en2_pass = True
    for b in HOMOG_ARMS:
        st_d = seed_stats(vec_e12("eq_net_coupled") - vec_e12(b))
        m_e1 = float(np.mean(vec_b("eq_net_coupled", "E1_multiregime_white") - vec_b(b, "E1_multiregime_white")))
        m_e2 = float(np.mean(vec_b("eq_net_coupled", "E2_multiregime_ar2") - vec_b(b, "E2_multiregime_ar2")))
        ok = bool(st_d["mean"] >= 0.03 and st_d["seed_ci_t39"][0] > 0.0 and m_e1 > 0.0 and m_e2 > 0.0)
        en2_details[b] = dict(passed=ok, stats=st_d, E1_mean=m_e1, E2_mean=m_e2, p_dir=dir_p(st_d))
        if not ok:
            en2_pass = False
    p_en2 = max(en2_details[b]["p_dir"] for b in HOMOG_ARMS)

    # --- EN3 (vs eq_net_uncoupled on E1+E2) ---
    st_en3 = seed_stats(vec_e12("eq_net_coupled") - vec_e12("eq_net_uncoupled"))
    u_e1 = float(np.mean(vec_b("eq_net_coupled", "E1_multiregime_white") - vec_b("eq_net_uncoupled", "E1_multiregime_white")))
    u_e2 = float(np.mean(vec_b("eq_net_coupled", "E2_multiregime_ar2") - vec_b("eq_net_uncoupled", "E2_multiregime_ar2")))
    en3_pass = bool(st_en3["mean"] >= 0.02 and st_en3["seed_ci_t39"][0] > 0.0 and u_e1 > 0.0 and u_e2 > 0.0)
    p_en3 = dir_p(st_en3)

    # --- EN4 (Untuned E3_untuned_stress) ---
    st_e3_c = arm_summary["eq_net_coupled"]["E3_r2"]
    cf_e3 = arm_summary["eq_net_coupled"]["clip_E3_mean"]
    en4_comps = {}
    en4_pass = bool(st_e3_c["mean"] >= 0.30 and cf_e3 <= 0.02)
    for k in ALL_COMPS:
        st_d = seed_stats(vec_b("eq_net_coupled", "E3_untuned_stress") - vec_b(k, "E3_untuned_stress"))
        if k in HOMOG_ARMS:
            ok = bool(st_d["mean"] >= 0.02 and st_d["seed_ci_t39"][0] > 0.0)
        else:
            ok = bool(st_d["mean"] > 0.0 and st_d["seed_ci_t39"][0] > 0.0)
        en4_comps[k] = dict(passed=ok, stats=st_d, p_dir=dir_p(st_d))
        if not ok:
            en4_pass = False
    p_en4 = max(en4_comps[k]["p_dir"] for k in ALL_COMPS)

    # --- EN5 (Online fixed_kalman on O1+O2) ---
    st_o_c = arm_summary["eq_net_coupled"]["O1_O2_kal_eq"]
    en5_comps = {}
    en5_pass = bool(st_o_c["mean"] >= 0.25 and st_o_c["seed_ci_t39"][0] > 0.20)
    for k in ALL_COMPS:
        st_d = seed_stats(vec_o12("eq_net_coupled", "fixed_kalman") - vec_o12(k, "fixed_kalman"))
        if k in HOMOG_ARMS:
            ok = bool(st_d["mean"] >= 0.02 and st_d["seed_ci_t39"][0] > 0.0)
        else:
            ok = bool(st_d["mean"] >= -0.01 and st_d["seed_ci_t39"][0] > -0.01)
        en5_comps[k] = dict(passed=ok, stats=st_d, p_dir=dir_p(st_d))
        if not ok:
            en5_pass = False
    p_en5 = max(en5_comps[b]["p_dir"] for b in HOMOG_ARMS)

    # --- EN6 (Parity-Safe All-Component Solving Guard on E1+E2) ---
    en6_comps = {}
    en6_pass = True
    for c in ("osc", "slow", "nl_cross"):
        vals = np.array(
            [0.5 * f1_idx[(s, "eq_net_coupled", "E1_multiregime_white", c)] + 0.5 * f1_idx[(s, "eq_net_coupled", "E2_multiregime_ar2", c)] for s in SEEDS],
            dtype=float,
        )
        st_c = seed_stats(vals)
        ok = bool(st_c["mean"] >= 0.20 and st_c["seed_ci_t39"][0] > 0.15)
        en6_comps[c] = dict(passed=ok, stats=st_c)
        if not ok:
            en6_pass = False

    # --- HB (Holm-Bonferroni across 4 directional superiority p-values) ---
    raw_p = dict(EN2=p_en2, EN3=p_en3, EN4=p_en4, EN5=p_en5)
    adj_p = holm_bonferroni(raw_p)
    hb_pass = all(v < 0.05 for v in adj_p.values())

    gate_flags = dict(
        EN1=en1_pass,
        EN2=en2_pass,
        EN3=en3_pass,
        EN4=en4_pass,
        EN5=en5_pass,
        EN6=en6_pass,
        HB=hb_pass,
    )
    n_passed = sum(1 for v in gate_flags.values() if v)
    if all(gate_flags.values()):
        verdict = "PRIMARY PASSED (7/7: EN1-EN6 + HB)"
        kill_switch = False
    else:
        verdict = f"PRIMARY FAILED ({n_passed}/7 passed) — KILL-SWITCH EXECUTED"
        kill_switch = True

    # --- Firewalled F1 (all 5 arms, E1+E2 and E3) ---
    f1_e12 = {}
    f1_e3 = {}
    for arm in ARMS:
        f1_e12[arm] = {}
        f1_e3[arm] = {}
        for c in F1_COMPONENTS:
            v12 = [0.5 * f1_idx[(s, arm, "E1_multiregime_white", c)] + 0.5 * f1_idx[(s, arm, "E2_multiregime_ar2", c)] for s in SEEDS]
            v3 = [f1_idx[(s, arm, "E3_untuned_stress", c)] for s in SEEDS]
            f1_e12[arm][c] = seed_stats(v12)
            f1_e3[arm][c] = seed_stats(v3)

    # --- Firewalled F2 (ridge sensitivity on E1+E2) ---
    f2_summary = {}
    for arm in ARMS:
        f2_summary[arm] = {}
        for vname in F2_VARIANTS:
            vals = [0.5 * f2_idx[(s, arm, "E1_multiregime_white", vname)] + 0.5 * f2_idx[(s, arm, "E2_multiregime_ar2", vname)] for s in SEEDS]
            f2_summary[arm][vname] = seed_stats(vals)

    # --- Firewalled F3 (cont_nlms vs fixed_kalman) ---
    f3_summary = {}
    for arm in ARMS:
        k_v = vec_o12(arm, "fixed_kalman")
        n_v = vec_o12(arm, "cont_nlms")
        f3_summary[arm] = dict(
            fixed_kalman=seed_stats(k_v),
            cont_nlms=seed_stats(n_v),
            nlms_minus_kalman=seed_stats(n_v - k_v),
        )

    loso = loso_check(off_idx, on_idx, f1_idx, gate_flags)

    summary = dict(
        study="PF-J24",
        protocol_commit=PROTOCOL_COMMIT,
        protocol_blob=PROTOCOL_BLOB,
        n_seeds=N_SEEDS,
        seeds=[SEEDS[0], SEEDS[-1]],
        verdict=verdict,
        kill_switch_executed=kill_switch,
        gate_flags=gate_flags,
        gates_passed=n_passed,
        gates_total=7,
        gates=dict(
            EN1=dict(passed=en1_pass, stats=st_en1, mean_clip_frac=cf_en1),
            EN2=dict(passed=en2_pass, comparators=en2_details, p_dir=p_en2, p_adj=adj_p["EN2"]),
            EN3=dict(passed=en3_pass, stats=st_en3, E1_mean=u_e1, E2_mean=u_e2, p_dir=p_en3, p_adj=adj_p["EN3"]),
            EN4=dict(passed=en4_pass, eq_net_coupled=st_e3_c, mean_clip_frac=cf_e3, comparators=en4_comps, p_dir=p_en4, p_adj=adj_p["EN4"]),
            EN5=dict(passed=en5_pass, eq_net_coupled=st_o_c, comparators=en5_comps, p_dir=p_en5, p_adj=adj_p["EN5"]),
            EN6=dict(passed=en6_pass, components=en6_comps),
            HB=dict(passed=hb_pass, raw_p=raw_p, adj_p=adj_p),
        ),
        leave_one_seed_out=loso,
        arm_summary=arm_summary,
        F1_components_E1E2=f1_e12,
        F1_components_E3=f1_e3,
        F2_ridge_sensitivity=f2_summary,
        F3_online_pareto=f3_summary,
    )

    out_json = os.path.join(RES, "summary.json")
    with open(out_json, "w") as f:
        json.dump(summary, f, indent=2)

    make_plot(summary)

    print("=" * 76)
    print(f"PF-J24 VERDICT: {verdict}")
    print("=" * 76)
    print(f"EN1 (E1+E2 floor): {'PASS' if en1_pass else 'FAIL'} | eq_net_coupled={st_en1['mean']:.4f} CI[{st_en1['seed_ci_t39'][0]:.4f}, {st_en1['seed_ci_t39'][1]:.4f}], clip={cf_en1:.6f}")
    print(f"EN2 (vs 3 homog, E1+E2): {'PASS' if en2_pass else 'FAIL'} | p_adj={adj_p['EN2']:.4g}")
    for b in HOMOG_ARMS:
        d = en2_details[b]
        st = d["stats"]
        print(f"   vs {b:16s}: {st['mean']:+.4f} CI[{st['seed_ci_t39'][0]:+.4f}, {st['seed_ci_t39'][1]:+.4f}] ({st['seed_wins']}/40) E1={d['E1_mean']:+.4f} E2={d['E2_mean']:+.4f} {'PASS' if d['passed'] else 'FAIL'}")
    print(f"EN3 (vs uncoupled, E1+E2): {'PASS' if en3_pass else 'FAIL'} | {st_en3['mean']:+.4f} CI[{st_en3['seed_ci_t39'][0]:+.4f}, {st_en3['seed_ci_t39'][1]:+.4f}] ({st_en3['seed_wins']}/40) E1={u_e1:+.4f} E2={u_e2:+.4f} p_adj={adj_p['EN3']:.4g}")
    print(f"EN4 (untuned E3): {'PASS' if en4_pass else 'FAIL'} | coupled={st_e3_c['mean']:.4f}, clip={cf_e3:.6f}, p_adj={adj_p['EN4']:.4g}")
    for k in ALL_COMPS:
        d = en4_comps[k]
        st = d["stats"]
        print(f"   vs {k:16s}: {st['mean']:+.4f} CI[{st['seed_ci_t39'][0]:+.4f}, {st['seed_ci_t39'][1]:+.4f}] ({st['seed_wins']}/40) {'PASS' if d['passed'] else 'FAIL'}")
    print(f"EN5 (online O1+O2 Kal): {'PASS' if en5_pass else 'FAIL'} | coupled={st_o_c['mean']:.4f} CI[{st_o_c['seed_ci_t39'][0]:.4f}, {st_o_c['seed_ci_t39'][1]:.4f}], p_adj={adj_p['EN5']:.4g}")
    for k in ALL_COMPS:
        d = en5_comps[k]
        st = d["stats"]
        print(f"   vs {k:16s}: {st['mean']:+.4f} CI[{st['seed_ci_t39'][0]:+.4f}, {st['seed_ci_t39'][1]:+.4f}] ({st['seed_wins']}/40) {'PASS' if d['passed'] else 'FAIL'}")
    print(f"EN6 (3 components E1+E2): {'PASS' if en6_pass else 'FAIL'} | " + ", ".join(
        f"{c}={en6_comps[c]['stats']['mean']:.4f} [{en6_comps[c]['stats']['seed_ci_t39'][0]:.4f}]"
        for c in ("osc", "slow", "nl_cross")
    ))
    print(f"HB: {'PASS' if hb_pass else 'FAIL'} | adj_p={adj_p}")
    print(f"Leave-one-seed-out flips: {loso['n_flips']}")
    print("-" * 76)
    print("Arm Means (E1+E2 | E3 | O1+O2 Kal | O1+O2 NLMS | osc | slow | nl_cross | cross_A_q):")
    for a in ARMS:
        s_a = arm_summary[a]
        f1a = f1_e12[a]
        print(
            f"  {a:16s}: {s_a['E1_E2_r2']['mean']:.4f} | {s_a['E3_r2']['mean']:.4f} | "
            f"{s_a['O1_O2_kal_eq']['mean']:.4f} | {s_a['O1_O2_nlms_eq']['mean']:.4f} | "
            f"{f1a['osc']['mean']:.4f} | {f1a['slow']['mean']:.4f} | "
            f"{f1a['nl_cross']['mean']:.4f} | {f1a['cross_A_q']['mean']:.4f}"
        )


if __name__ == "__main__":
    main()
