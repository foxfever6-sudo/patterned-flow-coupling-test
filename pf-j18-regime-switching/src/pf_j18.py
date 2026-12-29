"""PF-J18: Single-Episode Regime Switching (H6 Primary) — Unrotated 2x2 tanh Hybrid
vs Explicit Switching-Aware Baselines.
Standalone amended public protocol commit BEFORE any code or test seeds:
9e07158d1bc5d1716569e01e5a898acf515bf412.
Calibration seeds: 10101-10110 (S1 only for primary; H1+H2 only for firewalled K1b).
Test seeds: 10201-10240 (40 fresh paired seeds, run once).
Stream RNG base: 1210000.
PF-J14 kill-switch & PF-J17 no-retune compliant.
"""
import csv
import json
import math
import os
import time
from multiprocessing import Pool
import numpy as np

PROTOCOL_COMMIT = "9e07158d1bc5d1716569e01e5a898acf515bf412"
BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "results")

N80 = 80
N40 = 40
N56 = 56
T, WASH = 4000, 200
L_TRAJ = T + WASH + 40  # 4240
ENV_BURN = 200
AR_BURN = 200
RHO_ENV = 0.98

CAL = list(range(10101, 10111))
TEST = list(range(10201, 10241))
STREAM_BASE = 1210000

PRIMARY_ARMS = [
    "unrot_hybrid_50_50",
    "hedge_two_n40",
    "hedge_two_n56_isomac",
    "concat_n80_adapt_q",
    "unrot_harmonic_pure",
    "unrot_broadband_ortho",
    "oracle_boundary_n80",
]
SHARED_GQ_ARMS = [
    "unrot_hybrid_50_50",
    "unrot_harmonic_pure",
    "unrot_broadband_ortho",
]

SWITCH_BENCHES = [
    "S1_switch_std",
    "S2_switch_fast_inv",
    "S3_switch_asym_dwell",
]
STAT_CAL_BENCHES = [
    "H1_harmonic_clean",
    "H2_inharmonic_clean",
]
ALL_BENCHES = SWITCH_BENCHES + STAT_CAL_BENCHES

# Exact frozen block schedules: list of (regime [0=harm, 1=broad], length, sigma_in)
SCHEDULES = {
    "S1_switch_std": [
        (0, 1000, 1.5),
        (1, 1000, 0.0),
        (0, 1000, 1.5),
        (1, 1000, 0.0),
    ],
    "S2_switch_fast_inv": [
        (1, 500, 0.0),
        (0, 500, 1.0),
        (1, 500, 0.0),
        (0, 500, 2.0),
        (1, 500, 0.0),
        (0, 500, 1.5),
        (1, 500, 0.0),
        (0, 500, 2.0),
    ],
    "S3_switch_asym_dwell": [
        (0, 400, 1.5),
        (1, 1200, 0.0),
        (0, 600, 2.0),
        (1, 600, 0.0),
        (0, 1200, 1.0),
    ],
}

OMEGA_0 = math.pi / 10.0
C_HARM = [k * OMEGA_0 for k in (1, 2, 3, 4)]
FREQS_HARM = [1.0 * OMEGA_0, 2.0 * OMEGA_0, 3.0 * OMEGA_0]
FREQS_H2_GAP = [0.7854, 1.3900, 1.7800]

COMB_HW = 0.03
EXCL_HW = 0.080

G_GRID = [0.70, 0.85, 0.92, 0.96, 0.985, 0.995]
Q_GRID = [1e-5, 1e-4, 1e-3, 1e-2, 5e-2, 2e-1, 5e-1, 1.0]
ETA_GRID = [0.25, 0.5, 1.0, 2.0, 4.0]
ALPHA_GRID = [0.001, 0.005, 0.01, 0.02, 0.05]
LAM_GRID_K2 = [0.985, 0.992, 0.996, 0.999]

DIAG80 = np.diag_indices(N80)
DIAG40 = np.diag_indices(N40)
DIAG56 = np.diag_indices(N56)


def _comb_n(centers, n_per):
    return np.concatenate([c + np.linspace(-COMB_HW, COMB_HW, n_per) for c in centers])


def _unif(M):
    return np.array([math.pi * (m + 0.5) / float(M) for m in range(M)], dtype=float)


def _excl_backbone(centers, M, excl=EXCL_HW):
    ex = sorted((max(0.0, c - excl), min(math.pi, c + excl)) for c in centers)
    merged = []
    for a, b in ex:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    surv = []
    cur = 0.0
    for a, b in merged:
        if a > cur:
            surv.append((cur, a))
        cur = max(cur, b)
    if cur < math.pi:
        surv.append((cur, math.pi))
    lens = [b - a for a, b in surv]
    L_tot = sum(lens)
    out = []
    for m in range(M):
        s = (m + 0.5) * L_tot / float(M)
        acc = 0.0
        for (a, b), ln in zip(surv, lens):
            if s <= acc + ln or (a, b) == surv[-1]:
                out.append(a + (s - acc))
                break
            acc += ln
    return np.array(out, dtype=float), L_tot


def _min_edge_gap(comb, bb):
    return float(np.min(np.abs(comb[:, None] - bb[None, :])))


def _rot_block_diag(thetas):
    n = 2 * len(thetas)
    B = np.zeros((n, n), dtype=float)
    for m, th in enumerate(thetas):
        c, s = math.cos(float(th)), math.sin(float(th))
        i = 2 * m
        B[i, i] = c
        B[i, i + 1] = -s
        B[i + 1, i] = s
        B[i + 1, i + 1] = c
    return B


# Build frozen eigen-angle sets & verify B2 gap invariants (abort on violation)
COMB_HARM_5 = _comb_n(C_HARM, 5)    # 20 pairs = N40
COMB_HARM_7 = _comb_n(C_HARM, 7)    # 28 pairs = N56
COMB_HARM_10 = _comb_n(C_HARM, 10)  # 40 pairs = N80

BB_HARM_20, L_TOT_HARM = _excl_backbone(C_HARM, 20, EXCL_HW)
UNIF_20 = _unif(20)
UNIF_28 = _unif(28)
UNIF_40 = _unif(40)

GAP_HYB50 = _min_edge_gap(COMB_HARM_5, BB_HARM_20)
GAP_CONCAT = _min_edge_gap(COMB_HARM_5, UNIF_20)

assert GAP_HYB50 >= 0.045, f"B2 invariant failed: GAP_HYB50={GAP_HYB50}"
assert GAP_CONCAT >= 0.045, f"Concat gap invariant failed: GAP_CONCAT={GAP_CONCAT}"

B2_INVARIANTS = dict(
    excl_hw=EXCL_HW,
    comb_hw=COMB_HW,
    surviving_arc_len_harm=round(L_TOT_HARM, 6),
    min_edge_gap_unrot_hybrid_50_50=round(GAP_HYB50, 6),
    min_edge_gap_concat_n80_adapt_q=round(GAP_CONCAT, 6),
)

B_HYB50 = _rot_block_diag(np.concatenate([COMB_HARM_5, BB_HARM_20]))
B_CONCAT80 = _rot_block_diag(np.concatenate([COMB_HARM_5, UNIF_20]))
B_HARM80 = _rot_block_diag(COMB_HARM_10)
B_BROAD80 = _rot_block_diag(UNIF_40)

B_HARM40 = _rot_block_diag(COMB_HARM_5)
B_BROAD40 = _rot_block_diag(UNIF_20)
B_HARM56 = _rot_block_diag(COMB_HARM_7)
B_BROAD56 = _rot_block_diag(UNIF_28)


def make_seed_inputs(seed):
    # Exact frozen RNG draw order (PROTOCOL.md Section 3)
    rng = np.random.default_rng(seed)
    W_in_80 = 0.5 * rng.standard_normal(N80)
    W_in_56_harm = 0.5 * rng.standard_normal(N56)
    W_in_56_broad = 0.5 * rng.standard_normal(N56)
    return dict(
        W_in_80=W_in_80,
        W_in_40_harm=W_in_80[:N40],
        W_in_40_broad=W_in_80[N40:],
        W_in_56_harm=W_in_56_harm,
        W_in_56_broad=W_in_56_broad,
    )


def _mod_triad(rng, freqs):
    total = ENV_BURN + L_TRAJ
    sc = math.sqrt(1.0 - RHO_ENV * RHO_ENV)
    t_idx = np.arange(L_TRAJ, dtype=float)
    s_raw = np.zeros(L_TRAJ, dtype=float)
    for f in freqs:
        eps_a = rng.standard_normal(total)
        eps_b = rng.standard_normal(total)
        a = np.empty(total, dtype=float)
        b = np.empty(total, dtype=float)
        a[0] = sc * eps_a[0]
        b[0] = sc * eps_b[0]
        for i in range(1, total):
            a[i] = RHO_ENV * a[i - 1] + sc * eps_a[i]
            b[i] = RHO_ENV * b[i - 1] + sc * eps_b[i]
        s_raw += a[ENV_BURN:] * np.cos(f * t_idx) + b[ENV_BURN:] * np.sin(f * t_idx)
    s_raw /= math.sqrt(3.0)
    return (s_raw - s_raw.mean()) / s_raw.std()


def _ar2_stream(rng):
    total = AR_BURN + L_TRAJ
    eps = rng.standard_normal(total)
    u_raw = np.zeros(total, dtype=float)
    for i in range(2, total):
        u_raw[i] = 0.35 * u_raw[i - 1] - 0.20 * u_raw[i - 2] + eps[i]
    u = u_raw[AR_BURN:]
    return (u - u.mean()) / u.std()


def _y_harm_targets(s, idx_eval):
    y_lin = 0.60 * s[idx_eval + 5] + 0.25 * s[idx_eval - 7]
    return y_lin + 0.15 * np.tanh(2.0 * s[idx_eval] * s[idx_eval - 2] * s[idx_eval - 5])


def _y_ar_targets(u, idx_eval):
    y_lin = 0.60 * u[idx_eval - 3] + 0.25 * u[idx_eval - 9]
    return y_lin + 0.15 * np.tanh(2.0 * u[idx_eval] * u[idx_eval - 2] * u[idx_eval - 5])


def stream(seed, bench):
    rng = np.random.default_rng(STREAM_BASE + seed * 37 + ALL_BENCHES.index(bench) * 131)
    idx_eval = np.arange(T) + WASH

    if bench in SCHEDULES:
        sched = SCHEDULES[bench]
        s_harm = _mod_triad(rng, FREQS_HARM)
        u = _ar2_stream(rng)
        inp_full = np.empty(WASH + T, dtype=float)
        tgt = np.empty(T, dtype=float)
        reg = np.empty(T, dtype=np.int32)

        # Pre-roll matches initial regime
        reg0, _len0, sig0 = sched[0]
        if reg0 == 0:
            inp_full[:WASH] = s_harm[:WASH] + sig0 * rng.standard_normal(WASH)
        else:
            inp_full[:WASH] = u[:WASH]

        pos = 0
        for reg_b, len_b, sig_b in sched:
            idx_b = np.arange(pos, pos + len_b) + WASH
            sl_in = slice(WASH + pos, WASH + pos + len_b)
            sl_out = slice(pos, pos + len_b)
            if reg_b == 0:
                inp_full[sl_in] = s_harm[idx_b] + sig_b * rng.standard_normal(len_b)
                tgt[sl_out] = _y_harm_targets(s_harm, idx_b)
            else:
                inp_full[sl_in] = u[idx_b]
                tgt[sl_out] = _y_ar_targets(u, idx_b)
            reg[sl_out] = reg_b
            pos += len_b
        assert pos == T
        return inp_full, tgt, reg, sched

    elif bench == "H1_harmonic_clean":
        s = _mod_triad(rng, FREQS_HARM)
        return s[: WASH + T].copy(), _y_harm_targets(s, idx_eval), np.zeros(T, dtype=np.int32), None

    elif bench == "H2_inharmonic_clean":
        s = _mod_triad(rng, FREQS_H2_GAP)
        return s[: WASH + T].copy(), _y_harm_targets(s, idx_eval), np.zeros(T, dtype=np.int32), None

    raise ValueError(f"Unknown bench: {bench}")


def run_reservoir(W, W_in, g, inp_full):
    n = W.shape[0]
    S = np.empty((T, n), dtype=float)
    x = np.zeros(n, dtype=float)
    for t in range(WASH + T):
        x = np.tanh(g * (W @ x) + W_in * inp_full[t])
        if t >= WASH:
            S[t - WASH] = x
    slope = float(np.mean(1.0 - S * S))
    return S, slope


def r2_scalar(yhat, y):
    e = y - yhat
    mse = float(np.mean(e * e))
    var = float(np.mean((y - y.mean()) ** 2))
    return float(1.0 - mse / var), mse


def score_predictions(yhat, tgt, sched, p_hist=None):
    r2, mse = r2_scalar(yhat, tgt)
    br2 = []
    harm_r2 = []
    broad_r2 = []
    trans100 = []
    steady = []
    lats = []
    pos = 0
    for b_idx, (reg_b, len_b, _sig_b) in enumerate(sched):
        yh_b = yhat[pos : pos + len_b]
        tg_b = tgt[pos : pos + len_b]
        b_score, _ = r2_scalar(yh_b, tg_b)
        br2.append(b_score)
        if reg_b == 0:
            harm_r2.append(b_score)
        else:
            broad_r2.append(b_score)
        if b_idx >= 1:
            t_score, _ = r2_scalar(yh_b[:100], tg_b[:100])
            s_score, _ = r2_scalar(yh_b[100:], tg_b[100:])
            trans100.append(t_score)
            steady.append(s_score)
            if p_hist is not None:
                p_act = p_hist[pos : pos + len_b, reg_b]
                hits = np.where(p_act > 0.8)[0]
                lats.append(float(hits[0]) if len(hits) > 0 else float(len_b))
        pos += len_b
    return dict(
        r2=r2,
        mse=mse,
        eq=float(np.mean(br2)),
        r2_harm_blks=float(np.mean(harm_r2)),
        r2_broad_blks=float(np.mean(broad_r2)),
        r2_trans100=float(np.mean(trans100)),
        r2_steady=float(np.mean(steady)),
        block_r2=br2,
        mean_switch_latency=(float(np.mean(lats)) if lats else -1.0),
    )


def online_fixed_kalman(S, tgt, q):
    n = S.shape[1]
    diag = DIAG80 if n == 80 else (DIAG40 if n == 40 else DIAG56)
    w = np.zeros(n, dtype=float)
    P = np.eye(n, dtype=float)
    yhat = np.empty(T, dtype=float)
    for t in range(T):
        x = S[t]
        yh = float(x @ w)
        yhat[t] = yh
        e = float(tgt[t]) - yh
        P[diag] += q
        Px = P @ x
        gain = Px / (1.0 + float(x @ Px))
        w += gain * e
        P -= np.outer(gain, Px)
    return yhat


def online_hedge_two(S0, S1, tgt, q_h, eta, alpha_share):
    n = S0.shape[1]
    diag = DIAG40 if n == 40 else DIAG56
    w0 = np.zeros(n, dtype=float)
    w1 = np.zeros(n, dtype=float)
    P0 = np.eye(n, dtype=float)
    P1 = np.eye(n, dtype=float)
    p0, p1 = 0.5, 0.5
    yhat = np.empty(T, dtype=float)
    p_hist = np.empty((T, 2), dtype=float)
    for t in range(T):
        p_hist[t, 0] = p0
        p_hist[t, 1] = p1
        x0 = S0[t]
        x1 = S1[t]
        yh0 = float(x0 @ w0)
        yh1 = float(x1 @ w1)
        yhat[t] = p0 * yh0 + p1 * yh1
        y = float(tgt[t])
        e0 = y - yh0
        e1 = y - yh1
        l0 = min(e0 * e0, 10.0)
        l1 = min(e1 * e1, 10.0)

        # Strictly causal soft responsibility-weighted Kalman updates (pre-update p)
        R0 = 1.0 / max(p0, 1e-3)
        P0[diag] += q_h * p0
        Px0 = P0 @ x0
        g0 = Px0 / (R0 + float(x0 @ Px0))
        w0 += g0 * e0
        P0 -= np.outer(g0, Px0)

        R1 = 1.0 / max(p1, 1e-3)
        P1[diag] += q_h * p1
        Px1 = P1 @ x1
        g1 = Px1 / (R1 + float(x1 @ Px1))
        w1 += g1 * e1
        P1 -= np.outer(g1, Px1)

        # Log-sum-exp stabilized Fixed-Share Hedge update
        u0 = math.log(max(p0, 1e-12)) - eta * l0
        u1 = math.log(max(p1, 1e-12)) - eta * l1
        m = u0 if u0 >= u1 else u1
        e_u0 = math.exp(u0 - m)
        e_u1 = math.exp(u1 - m)
        denom = e_u0 + e_u1
        v0 = e_u0 / denom
        v1 = e_u1 / denom
        p0 = (1.0 - alpha_share) * v0 + 0.5 * alpha_share
        p1 = (1.0 - alpha_share) * v1 + 0.5 * alpha_share
    return yhat, p_hist


def online_oracle_n80(S_harm, S_broad, tgt, reg, q):
    w0 = np.zeros(N80, dtype=float)
    w1 = np.zeros(N80, dtype=float)
    P0 = np.eye(N80, dtype=float)
    P1 = np.eye(N80, dtype=float)
    yhat = np.empty(T, dtype=float)
    for t in range(T):
        if reg[t] == 0:
            x = S_harm[t]
            yh = float(x @ w0)
            yhat[t] = yh
            e = float(tgt[t]) - yh
            P0[DIAG80] += q
            Px = P0 @ x
            gain = Px / (1.0 + float(x @ Px))
            w0 += gain * e
            P0 -= np.outer(gain, Px)
        else:
            x = S_broad[t]
            yh = float(x @ w1)
            yhat[t] = yh
            e = float(tgt[t]) - yh
            P1[DIAG80] += q
            Px = P1 @ x
            gain = Px / (1.0 + float(x @ Px))
            w1 += gain * e
            P1 -= np.outer(gain, Px)
    return yhat


def online_trace_cap_rls(S, tgt, lam):
    """Firewalled K2: trace-capped forgetting-factor RLS (tr(P) <= 10*N80)."""
    w = np.zeros(N80, dtype=float)
    P = np.eye(N80, dtype=float)
    yhat = np.empty(T, dtype=float)
    cap = 10.0 * float(N80)
    inv_lam = 1.0 / lam
    for t in range(T):
        x = S[t]
        yh = float(x @ w)
        yhat[t] = yh
        e = float(tgt[t]) - yh
        Px = P @ x
        gain = Px / (lam + float(x @ Px))
        w += gain * e
        P = (P - np.outer(gain, Px)) * inv_lam
        tr = float(np.trace(P))
        if tr > cap:
            P *= cap / tr
    return yhat


def mac_and_mem(arm):
    if arm in ("unrot_hybrid_50_50", "concat_n80_adapt_q", "unrot_harmonic_pure", "unrot_broadband_ortho") or arm.startswith("k1_"):
        return 240, 13040, 13280, 160, 6720
    if arm == "hedge_two_n40":
        return 240, 6656, 6896, 160, 3522
    if arm == "hedge_two_n56_isomac":
        return 336, 12896, 13232, 224, 6722
    if arm == "oracle_boundary_n80":
        return 480, 13040, 13520, 320, 13440
    if arm == "concat_n80_rls":
        return 240, 19440, 19680, 160, 6720
    raise ValueError(arm)


# ---- Calibration (10101-10110) ----
CAL_S1 = []
CAL_STAT = []


def build_cal_data():
    CAL_S1.clear()
    CAL_STAT.clear()
    for s in CAL:
        inps = make_seed_inputs(s)
        inp_full, tgt, reg, sched = stream(s, "S1_switch_std")
        CAL_S1.append((s, inps, inp_full, tgt, reg, sched))
        for b in STAT_CAL_BENCHES:
            st_inp, st_tgt, _, _ = stream(s, b)
            CAL_STAT.append((s, b, inps, st_inp, st_tgt))


def _w_for_single(arm):
    return {
        "unrot_hybrid_50_50": B_HYB50,
        "concat_n80_adapt_q": B_CONCAT80,
        "unrot_harmonic_pure": B_HARM80,
        "unrot_broadband_ortho": B_BROAD80,
    }[arm]


def cal_job_single_s1(args):
    arm, g = args
    W = _w_for_single(arm)
    q_scores = {q: [] for q in Q_GRID}
    for _s, inps, inp_full, tgt, _reg, sched in CAL_S1:
        S, _ = run_reservoir(W, inps["W_in_80"], g, inp_full)
        for q in Q_GRID:
            yh = online_fixed_kalman(S, tgt, q)
            q_scores[q].append(score_predictions(yh, tgt, sched)["eq"])
    return arm, g, {q: float(np.mean(v)) for q, v in q_scores.items()}


def cal_job_hedge_stage1(args):
    arm, g = args
    B0, B1 = (B_HARM40, B_BROAD40) if arm == "hedge_two_n40" else (B_HARM56, B_BROAD56)
    k0, k1 = ("W_in_40_harm", "W_in_40_broad") if arm == "hedge_two_n40" else ("W_in_56_harm", "W_in_56_broad")
    q_scores = {q: [] for q in Q_GRID}
    for _s, inps, inp_full, tgt, _reg, sched in CAL_S1:
        S0, _ = run_reservoir(B0, inps[k0], g, inp_full)
        S1, _ = run_reservoir(B1, inps[k1], g, inp_full)
        for q in Q_GRID:
            yh, _ = online_hedge_two(S0, S1, tgt, q, 1.0, 0.01)
            q_scores[q].append(score_predictions(yh, tgt, sched)["eq"])
    return arm, g, {q: float(np.mean(v)) for q, v in q_scores.items()}


def cal_job_hedge_stage2(args):
    arm, g, q, eta = args
    B0, B1 = (B_HARM40, B_BROAD40) if arm == "hedge_two_n40" else (B_HARM56, B_BROAD56)
    k0, k1 = ("W_in_40_harm", "W_in_40_broad") if arm == "hedge_two_n40" else ("W_in_56_harm", "W_in_56_broad")
    a_scores = {a: [] for a in ALPHA_GRID}
    for _s, inps, inp_full, tgt, _reg, sched in CAL_S1:
        S0, _ = run_reservoir(B0, inps[k0], g, inp_full)
        S1, _ = run_reservoir(B1, inps[k1], g, inp_full)
        for a in ALPHA_GRID:
            yh, _ = online_hedge_two(S0, S1, tgt, q, eta, a)
            a_scores[a].append(score_predictions(yh, tgt, sched)["eq"])
    return eta, {a: float(np.mean(v)) for a, v in a_scores.items()}


def cal_job_stat_k1(args):
    arm, g = args
    W = _w_for_single(arm)
    q_scores = {q: [] for q in Q_GRID}
    for _s, _b, inps, inp_full, tgt in CAL_STAT:
        S, _ = run_reservoir(W, inps["W_in_80"], g, inp_full)
        for q in Q_GRID:
            yh = online_fixed_kalman(S, tgt, q)
            q_scores[q].append(r2_scalar(yh, tgt)[0])
    return arm, g, {q: float(np.mean(v)) for q, v in q_scores.items()}


def cal_job_rls_k2(g):
    l_scores = {lam: [] for lam in LAM_GRID_K2}
    for _s, inps, inp_full, tgt, _reg, sched in CAL_S1:
        S, _ = run_reservoir(B_CONCAT80, inps["W_in_80"], g, inp_full)
        for lam in LAM_GRID_K2:
            yh = online_trace_cap_rls(S, tgt, lam)
            l_scores[lam].append(score_predictions(yh, tgt, sched)["eq"])
    return g, {lam: float(np.mean(v)) for lam, v in l_scores.items()}


def calibrate(pool):
    # 1. Single N=80 arms on S1_switch_std
    single_arms = ["unrot_hybrid_50_50", "concat_n80_adapt_q", "unrot_harmonic_pure", "unrot_broadband_ortho"]
    res_s1 = pool.map(cal_job_single_s1, [(a, g) for a in single_arms for g in G_GRID])
    grid_s1 = {a: {} for a in single_arms}
    for arm, g, q_dict in res_s1:
        for q, sc in q_dict.items():
            grid_s1[arm][(g, q)] = sc

    # Exact matched (g_shared, q_shared) across SHARED_GQ_ARMS
    best_sh = max(
        ((g, q) for g in G_GRID for q in Q_GRID),
        key=lambda gq: float(np.mean([grid_s1[a][gq] for a in SHARED_GQ_ARMS])),
    )
    gs, qs = best_sh
    shared_gq = dict(
        arms_averaged=SHARED_GQ_ARMS,
        g=gs,
        g_edge=(gs in (G_GRID[0], G_GRID[-1])),
        q=qs,
        q_edge=(qs in (Q_GRID[0], Q_GRID[-1])),
        cal_mean_s1_eq=round(float(np.mean([grid_s1[a][best_sh] for a in SHARED_GQ_ARMS])), 6),
        per_arm_s1_eq={a: round(grid_s1[a][best_sh], 6) for a in SHARED_GQ_ARMS},
    )
    print(f"CAL SHARED_GQ (S1)             -> g={gs:.3f}(edge={shared_gq['g_edge']}) q={qs:<6g}(edge={shared_gq['q_edge']}) mean_eq={shared_gq['cal_mean_s1_eq']:.4f}", flush=True)

    # Independent S1 calibration for concat_n80_adapt_q (primary) and SHARED_GQ_ARMS (firewalled K1a)
    indep_s1 = {}
    for a in single_arms:
        bg, bq = max(((g, q) for g in G_GRID for q in Q_GRID), key=lambda gq: grid_s1[a][gq])
        indep_s1[a] = dict(
            g=bg,
            g_edge=(bg in (G_GRID[0], G_GRID[-1])),
            q=bq,
            q_edge=(bq in (Q_GRID[0], Q_GRID[-1])),
            cal_s1_eq=round(grid_s1[a][(bg, bq)], 6),
        )
        print(f"CAL INDEP_S1  {a:24s} -> g={bg:.3f}(edge={indep_s1[a]['g_edge']}) q={bq:<6g}(edge={indep_s1[a]['q_edge']}) eq={indep_s1[a]['cal_s1_eq']:.4f}", flush=True)

    # 2. Hedge two-stage calibration on S1_switch_std
    hedge_knobs = {}
    for h_arm in ("hedge_two_n40", "hedge_two_n56_isomac"):
        res_h1 = pool.map(cal_job_hedge_stage1, [(h_arm, g) for g in G_GRID])
        h_grid = {}
        for _a, g, q_dict in res_h1:
            for q, sc in q_dict.items():
                h_grid[(g, q)] = sc
        gh, qh = max(((g, q) for g in G_GRID for q in Q_GRID), key=lambda gq: h_grid[gq])
        res_h2 = pool.map(cal_job_hedge_stage2, [(h_arm, gh, qh, eta) for eta in ETA_GRID])
        ea_grid = {}
        for eta, a_dict in res_h2:
            for al, sc in a_dict.items():
                ea_grid[(eta, al)] = sc
        beh, bal = max(((e, al) for e in ETA_GRID for al in ALPHA_GRID), key=lambda ea: ea_grid[ea])
        hedge_knobs[h_arm] = dict(
            g=gh,
            g_edge=(gh in (G_GRID[0], G_GRID[-1])),
            q=qh,
            q_edge=(qh in (Q_GRID[0], Q_GRID[-1])),
            eta=beh,
            eta_edge=(beh in (ETA_GRID[0], ETA_GRID[-1])),
            alpha_share=bal,
            alpha_edge=(bal in (ALPHA_GRID[0], ALPHA_GRID[-1])),
            cal_stage1_eq=round(h_grid[(gh, qh)], 6),
            cal_s1_eq=round(ea_grid[(beh, bal)], 6),
        )
        print(
            f"CAL HEDGE_S1  {h_arm:24s} -> g={gh:.3f} q={qh:<6g}(edge={hedge_knobs[h_arm]['q_edge']}) "
            f"eta={beh}(edge={hedge_knobs[h_arm]['eta_edge']}) alpha={bal}(edge={hedge_knobs[h_arm]['alpha_edge']}) "
            f"eq={hedge_knobs[h_arm]['cal_s1_eq']:.4f}",
            flush=True,
        )

    # 3. Firewalled K1b: stationary H1+H2 calibration for SHARED_GQ_ARMS
    res_st = pool.map(cal_job_stat_k1, [(a, g) for a in SHARED_GQ_ARMS for g in G_GRID])
    grid_st = {a: {} for a in SHARED_GQ_ARMS}
    for arm, g, q_dict in res_st:
        for q, sc in q_dict.items():
            grid_st[arm][(g, q)] = sc
    stat_k1 = {}
    for a in SHARED_GQ_ARMS:
        bg, bq = max(((g, q) for g in G_GRID for q in Q_GRID), key=lambda gq: grid_st[a][gq])
        stat_k1[a] = dict(
            g=bg,
            g_edge=(bg in (G_GRID[0], G_GRID[-1])),
            q=bq,
            q_edge=(bq in (Q_GRID[0], Q_GRID[-1])),
            cal_h1h2_r2=round(grid_st[a][(bg, bq)], 6),
        )
        print(f"CAL K1b_STAT  {a:24s} -> g={bg:.3f} q={bq:<6g}(edge={stat_k1[a]['q_edge']}) h1h2={stat_k1[a]['cal_h1h2_r2']:.4f}", flush=True)

    # 4. Firewalled K2: trace-capped forgetting RLS calibration on S1
    res_k2 = pool.map(cal_job_rls_k2, G_GRID)
    k2_grid = {}
    for g, l_dict in res_k2:
        for lam, sc in l_dict.items():
            k2_grid[(g, lam)] = sc
    gk2, lk2 = max(((g, lam) for g in G_GRID for lam in LAM_GRID_K2), key=lambda gl: k2_grid[gl])
    k2_rls = dict(
        g=gk2,
        g_edge=(gk2 in (G_GRID[0], G_GRID[-1])),
        lam=lk2,
        lam_edge=(lk2 in (LAM_GRID_K2[0], LAM_GRID_K2[-1])),
        cal_s1_eq=round(k2_grid[(gk2, lk2)], 6),
    )
    print(f"CAL K2_RLS    concat_n80_rls           -> g={gk2:.3f} lam={lk2}(edge={k2_rls['lam_edge']}) eq={k2_rls['cal_s1_eq']:.4f}", flush=True)

    return dict(
        shared_gq=shared_gq,
        indep_s1=indep_s1,
        hedge_knobs=hedge_knobs,
        stat_k1=stat_k1,
        k2_rls=k2_rls,
    )


def _pack_row(seed, bench, arm, g, q_or_lam, sc, slope):
    fm, rm, tot, nnz, mem = mac_and_mem(arm)
    return dict(
        seed=seed,
        bench=bench,
        arm=arm,
        g=g,
        q=q_or_lam,
        r2=sc["r2"],
        mse=sc["mse"],
        eq=sc["eq"],
        r2_harm_blks=sc["r2_harm_blks"],
        r2_broad_blks=sc["r2_broad_blks"],
        r2_trans100=sc["r2_trans100"],
        r2_steady=sc["r2_steady"],
        block_r2=";".join(f"{x:.6f}" for x in sc["block_r2"]),
        mean_tanh_slope=slope,
        mean_switch_latency=sc["mean_switch_latency"],
        feature_mac=fm,
        readout_mac=rm,
        mac_step=tot,
        nnz_W=nnz,
        memory_floats=mem,
    )


def test_seed(args):
    seed, cal = args
    inps = make_seed_inputs(seed)
    gs = cal["shared_gq"]["g"]
    qs = cal["shared_gq"]["q"]
    pri_rows = []
    k1_rows = []
    k2_rows = []

    for bench in SWITCH_BENCHES:
        inp_full, tgt, reg, sched = stream(seed, bench)

        # Shared-(g, q) primary arms: hyb50, hp, bo, oracle
        S_hyb, sl_hyb = run_reservoir(B_HYB50, inps["W_in_80"], gs, inp_full)
        S_hp, sl_hp = run_reservoir(B_HARM80, inps["W_in_80"], gs, inp_full)
        S_bo, sl_bo = run_reservoir(B_BROAD80, inps["W_in_80"], gs, inp_full)

        for arm_name, S_mat, slp in [
            ("unrot_hybrid_50_50", S_hyb, sl_hyb),
            ("unrot_harmonic_pure", S_hp, sl_hp),
            ("unrot_broadband_ortho", S_bo, sl_bo),
        ]:
            yh = online_fixed_kalman(S_mat, tgt, qs)
            pri_rows.append(_pack_row(seed, bench, arm_name, gs, qs, score_predictions(yh, tgt, sched), slp))

        # Oracle boundary reference (privileged upper bound)
        yh_or = online_oracle_n80(S_hp, S_bo, tgt, reg, qs)
        pri_rows.append(_pack_row(seed, bench, "oracle_boundary_n80", gs, qs, score_predictions(yh_or, tgt, sched), 0.5 * (sl_hp + sl_bo)))

        # Unconstrained extended-q concat_n80_adapt_q
        kc = cal["indep_s1"]["concat_n80_adapt_q"]
        S_cat, sl_cat = run_reservoir(B_CONCAT80, inps["W_in_80"], kc["g"], inp_full)
        yh_cat = online_fixed_kalman(S_cat, tgt, kc["q"])
        pri_rows.append(_pack_row(seed, bench, "concat_n80_adapt_q", kc["g"], kc["q"], score_predictions(yh_cat, tgt, sched), sl_cat))

        # Fixed-Share Hedge switching baselines (iso-dim N40 & iso-MAC N56)
        for h_arm, B0, B1, k0, k1 in [
            ("hedge_two_n40", B_HARM40, B_BROAD40, "W_in_40_harm", "W_in_40_broad"),
            ("hedge_two_n56_isomac", B_HARM56, B_BROAD56, "W_in_56_harm", "W_in_56_broad"),
        ]:
            kh = cal["hedge_knobs"][h_arm]
            S0, sl0 = run_reservoir(B0, inps[k0], kh["g"], inp_full)
            S1, sl1 = run_reservoir(B1, inps[k1], kh["g"], inp_full)
            yh_h, p_hist = online_hedge_two(S0, S1, tgt, kh["q"], kh["eta"], kh["alpha_share"])
            pri_rows.append(_pack_row(seed, bench, h_arm, kh["g"], kh["q"], score_predictions(yh_h, tgt, sched, p_hist), 0.5 * (sl0 + sl1)))

        # Firewalled K1: independent S1 & stationary H1+H2 calibration sensitivity
        for base_arm in SHARED_GQ_ARMS:
            W = _w_for_single(base_arm)
            for tag, kdict in [("k1_indep_", cal["indep_s1"][base_arm]), ("k1_stat_", cal["stat_k1"][base_arm])]:
                S_k, sl_k = run_reservoir(W, inps["W_in_80"], kdict["g"], inp_full)
                yh_k = online_fixed_kalman(S_k, tgt, kdict["q"])
                k1_rows.append(_pack_row(seed, bench, tag + base_arm, kdict["g"], kdict["q"], score_predictions(yh_k, tgt, sched), sl_k))

        # Firewalled K2: trace-capped forgetting RLS
        kr = cal["k2_rls"]
        S_rls, sl_rls = run_reservoir(B_CONCAT80, inps["W_in_80"], kr["g"], inp_full)
        yh_rls = online_trace_cap_rls(S_rls, tgt, kr["lam"])
        k2_rows.append(_pack_row(seed, bench, "concat_n80_rls", kr["g"], kr["lam"], score_predictions(yh_rls, tgt, sched), sl_rls))

    return pri_rows, k1_rows, k2_rows


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    build_cal_data()
    n_workers = min(8, os.cpu_count() or 4)
    print(f"PF-J18 start | protocol={PROTOCOL_COMMIT} | workers={n_workers}", flush=True)
    print(f"B2 gap invariants OK: {B2_INVARIANTS}", flush=True)
    with Pool(n_workers) as pool:
        cal = calibrate(pool)
        with open(os.path.join(OUT, "calibration.json"), "w") as f:
            json.dump(
                dict(
                    protocol_commit=PROTOCOL_COMMIT,
                    cal_seeds=CAL,
                    stream_base=STREAM_BASE,
                    g_grid=G_GRID,
                    q_grid=Q_GRID,
                    eta_grid=ETA_GRID,
                    alpha_grid=ALPHA_GRID,
                    lam_grid_k2=LAM_GRID_K2,
                    b2_invariants=B2_INVARIANTS,
                    **cal,
                ),
                f,
                indent=2,
            )

        p_rows, k1_rows, k2_rows = [], [], []
        for i, (pr, k1, k2) in enumerate(pool.imap_unordered(test_seed, [(s, cal) for s in TEST])):
            p_rows.extend(pr)
            k1_rows.extend(k1)
            k2_rows.extend(k2)
            if (i + 1) % 5 == 0 or (i + 1) == len(TEST):
                print(f"test seed done {i+1}/{len(TEST)} wall={time.time()-t0:.1f}s", flush=True)

    for rows_list, fname in [
        (p_rows, "trials.csv"),
        (k1_rows, "k1_cal_sensitivity_trials.csv"),
        (k2_rows, "k2_rls_forgetting_trials.csv"),
    ]:
        rows_list.sort(key=lambda r: (r["seed"], r["bench"], r["arm"]))
        with open(os.path.join(OUT, fname), "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=list(rows_list[0].keys()))
            wr.writeheader()
            wr.writerows(rows_list)

    with open(os.path.join(OUT, "run_info.json"), "w") as f:
        json.dump(
            dict(
                protocol_commit=PROTOCOL_COMMIT,
                wall_s=round(time.time() - t0, 2),
                cal_seeds=CAL,
                test_seeds=TEST,
                stream_base=STREAM_BASE,
                primary_rows=len(p_rows),
                k1_cal_sensitivity_rows=len(k1_rows),
                k2_rls_forgetting_rows=len(k2_rows),
                n_workers=n_workers,
            ),
            f,
            indent=2,
        )
    print(
        f"DONE wall={time.time()-t0:.1f}s primary={len(p_rows)} k1={len(k1_rows)} k2={len(k2_rows)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
