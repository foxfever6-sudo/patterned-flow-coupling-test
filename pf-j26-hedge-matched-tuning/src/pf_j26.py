"""PF-J26: Unfrozen Modular Fixed-Share Hedge vs Matched-Tuning Single Shared
Kalman Readouts on Regime Switching (Toy Simulated N_s = 48 Reservoirs).

Standalone frozen pre-code GO protocol commit (Dove GO 06:07:02 PST -> Jessica
explicit yes 06:07:51 PST):
180bf82547ca609a33e2e0ab1674abcb01df8cba (blob 662c06929af50c3b193cc2b7a565c2f6666277d4).

Calibration seeds: 18101-18110 (T1_tune_balanced ONLY; exact 72 distinct configs/arm).
Confirmatory test seeds: 18201-18240 (n = 40 fresh paired seeds, evaluated once).
Stream RNG base: 2010000 (250 unique RNG IDs in 2,679,738..2,685,242).
Does NOT reopen PF-J14 or PF-J15-PF-J25.
"""
import csv
import json
import math
import os
import time
from multiprocessing import Pool

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import numpy as np

PROTOCOL_COMMIT = "180bf82547ca609a33e2e0ab1674abcb01df8cba"
PROTOCOL_BLOB = "662c06929af50c3b193cc2b7a565c2f6666277d4"

BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "results")

N48 = 48
N96 = 96
N32 = 32
N64 = 64
WASH = 200
T = 4000
L_TRAJ = T + WASH + 40  # 4240
ENV_BURN = 200
AR_BURN = 200
RHO_ENV = 0.98

CAL = list(range(18101, 18111))
TEST = list(range(18201, 18241))
STREAM_BASE = 2010000

OMEGA_0 = math.pi / 10.0
C_HARM = [k * OMEGA_0 for k in (1, 2, 3, 4)]
FREQS_HARM = [1.0 * OMEGA_0, 2.0 * OMEGA_0, 3.0 * OMEGA_0]
COMB_HW = 0.03

ARMS = [
    "hedge_spec_n48_nofreeze",
    "two_n48_shared_kalman",
    "two_n48_shared_2q_kalman",
    "two_n32_shared_kalman",
    "two_n48_mean_unfrozen",
    "hedge_spec_n48_freeze",
]

ARM_BUDGETS = {
    "hedge_spec_n48_nofreeze": dict(states=96, feature_mac=288, readout_mix_mac=9520, total_mac_per_step=9808, memory_floats=4994, cal_evals_total=72, cal_evals_distinct=72),
    "two_n48_shared_kalman": dict(states=96, feature_mac=288, readout_mix_mac=18720, total_mac_per_step=19008, memory_floats=9600, cal_evals_total=72, cal_evals_distinct=72),
    "two_n48_shared_2q_kalman": dict(states=96, feature_mac=288, readout_mix_mac=18720, total_mac_per_step=19008, memory_floats=9600, cal_evals_total=72, cal_evals_distinct=72),
    "two_n32_shared_kalman": dict(states=64, feature_mac=192, readout_mix_mac=8384, total_mac_per_step=8576, memory_floats=4352, cal_evals_total=72, cal_evals_distinct=72),
    "two_n48_mean_unfrozen": dict(states=96, feature_mac=288, readout_mix_mac=9506, total_mac_per_step=9794, memory_floats=4992, cal_evals_total=72, cal_evals_distinct=72),
    "hedge_spec_n48_freeze": dict(states=96, feature_mac=288, readout_mix_mac=9520, total_mac_per_step=9808, memory_floats=4994, cal_evals_total=72, cal_evals_distinct=72),
}

BENCHES = [
    "T1_tune_balanced",
    "T2_untuned_asymmetric",
    "T3_untuned_fast_uneven",
]

# Brand-new frozen block schedules: (regime [0=H, 1=B], length, sigma_in)
SCHEDULES = {
    "T1_tune_balanced": [
        (1, 700, 0.0),
        (0, 700, 1.50),
        (1, 650, 0.0),
        (0, 650, 1.25),
        (1, 650, 0.0),
        (0, 650, 1.75),
    ],
    "T2_untuned_asymmetric": [
        (0, 900, 1.50),
        (1, 350, 0.0),
        (0, 500, 2.00),
        (1, 1100, 0.0),
        (0, 450, 2.25),
        (1, 350, 0.0),
        (0, 350, 1.25),
    ],
    "T3_untuned_fast_uneven": [
        (1, 500, 0.0),
        (0, 450, 1.25),
        (1, 400, 0.0),
        (0, 500, 1.75),
        (1, 450, 0.0),
        (0, 350, 2.25),
        (1, 500, 0.0),
        (0, 450, 1.50),
        (1, 400, 0.0),
    ],
}

# Exact 72-distinct-config grids (zero duplicates)
G_GRID_6 = [0.70, 0.85, 0.92, 0.96, 0.985, 0.995]
Q_GRID_8 = [1e-5, 1e-4, 1e-3, 1e-2, 5e-2, 2e-1, 5e-1, 1.0]
ETA_GRID = [0.25, 0.5, 1.0, 2.0, 4.0]
ALPHA_GRID = [0.001, 0.005, 0.01, 0.02, 0.05]

G_GRID_8 = [0.70, 0.80, 0.88, 0.92, 0.95, 0.97, 0.985, 0.995]
Q_GRID_9 = [1e-5, 1e-4, 5e-4, 1e-3, 5e-3, 2e-2, 1e-1, 5e-1, 2.0]

Q_GRID_7 = [1e-5, 1e-4, 1e-3, 1e-2, 5e-2, 1e-1, 1.0]
Q_DUAL_6 = [1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0]

DIAG48 = np.diag_indices(N48)
DIAG64 = np.diag_indices(N64)
DIAG96 = np.diag_indices(N96)


def _comb_n(centers, n_per):
    return np.concatenate([c + np.linspace(-COMB_HW, COMB_HW, n_per) for c in centers])


def _unif(M):
    return np.array([math.pi * (m + 0.5) / float(M) for m in range(M)], dtype=float)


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


B_HARM48 = _rot_block_diag(_comb_n(C_HARM, 6))
B_BROAD48 = _rot_block_diag(_unif(24))
B_HARM32 = _rot_block_diag(_comb_n(C_HARM, 4))
B_BROAD32 = _rot_block_diag(_unif(16))

B_HARM48_T = np.ascontiguousarray(B_HARM48.T)
B_BROAD48_T = np.ascontiguousarray(B_BROAD48.T)
B_HARM32_T = np.ascontiguousarray(B_HARM32.T)
B_BROAD32_T = np.ascontiguousarray(B_BROAD32.T)


def make_seed_inputs(seed):
    W_in_96 = 0.5 * np.random.default_rng(STREAM_BASE + seed * 37 + 1).standard_normal(N96)
    W_in_64 = 0.5 * np.random.default_rng(STREAM_BASE + seed * 37 + 2).standard_normal(N64)
    return dict(
        W_in_48_0=W_in_96[:N48],
        W_in_48_1=W_in_96[N48:],
        W_in_32_0=W_in_64[:N32],
        W_in_32_1=W_in_64[N32:],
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
    return (s_raw - float(np.mean(s_raw))) / max(float(np.std(s_raw, ddof=0)), 1e-12)


def _ar2_stream(rng):
    total = AR_BURN + L_TRAJ
    eps = rng.standard_normal(total)
    u_raw = np.zeros(total, dtype=float)
    for i in range(2, total):
        u_raw[i] = 0.35 * u_raw[i - 1] - 0.20 * u_raw[i - 2] + eps[i]
    u_s = u_raw[AR_BURN:]
    return (u_s - float(np.mean(u_s))) / max(float(np.std(u_s, ddof=0)), 1e-12)


def stream(seed, bench):
    bidx = BENCHES.index(bench)
    rng = np.random.default_rng(STREAM_BASE + seed * 37 + 100 + bidx * 131)
    sched = SCHEDULES[bench]
    s_harm = _mod_triad(rng, FREQS_HARM)
    u = _ar2_stream(rng)

    inp_full = np.empty(WASH + T, dtype=float)
    tgt = np.empty(T, dtype=float)
    reg = np.empty(T, dtype=np.int32)

    reg0, _len0, sig0 = sched[0]
    if reg0 == 0:
        inp_full[:WASH] = s_harm[:WASH] + sig0 * rng.standard_normal(WASH)
    else:
        inp_full[:WASH] = u[:WASH]

    pos = 0
    for reg_b, len_b, sig_b in sched:
        idx_b = np.arange(pos, pos + len_b) + WASH
        if reg_b == 0:
            inp_full[idx_b] = s_harm[idx_b] + sig_b * rng.standard_normal(len_b)
            tgt[pos : pos + len_b] = (
                0.60 * s_harm[idx_b + 5]
                + 0.25 * s_harm[idx_b - 7]
                + 0.15 * np.tanh(2.0 * s_harm[idx_b] * s_harm[idx_b - 2] * s_harm[idx_b - 5])
            )
        else:
            inp_full[idx_b] = u[idx_b]
            tgt[pos : pos + len_b] = (
                0.60 * u[idx_b - 3]
                + 0.25 * u[idx_b - 9]
                + 0.15 * np.tanh(2.0 * u[idx_b] * u[idx_b - 2] * u[idx_b - 5])
            )
        reg[pos : pos + len_b] = reg_b
        pos += len_b

    return inp_full, tgt, reg, s_harm, u


def run_res(BT, W_in, inp_full, g):
    n = BT.shape[0]
    gBT = float(g) * BT
    x = np.zeros(n, dtype=float)
    S = np.empty((T, n), dtype=float)
    total = WASH + T
    for t in range(total):
        x = np.tanh(x @ gBT + W_in * inp_full[t])
        if t >= WASH:
            S[t - WASH] = x
    return S


def r2_scalar(yhat, y):
    var = float(np.mean((y - float(np.mean(y))) ** 2))
    return float(1.0 - float(np.mean((y - yhat) ** 2)) / max(var, 1e-12))


def score_predictions(yhat, tgt, sched, p_hist=None):
    pos = 0
    blk_r2s = []
    harm_r2s = []
    broad_r2s = []
    first_r2s = []
    ret100_r2s = []
    steady_r2s = []
    latencies = []

    for j, (reg_b, len_b, _sig_b) in enumerate(sched):
        yh_b = yhat[pos : pos + len_b]
        yt_b = tgt[pos : pos + len_b]
        r2_b = r2_scalar(yh_b, yt_b)
        blk_r2s.append(r2_b)
        if reg_b == 0:
            harm_r2s.append(r2_b)
        else:
            broad_r2s.append(r2_b)
        if j in (0, 1):
            first_r2s.append(r2_b)
        if j >= 2:
            ret100_r2s.append(r2_scalar(yh_b[:100], yt_b[:100]))
        if j >= 1:
            steady_r2s.append(r2_scalar(yh_b[100:], yt_b[100:]))
            if p_hist is not None:
                p_act = p_hist[pos : pos + len_b, reg_b]
                hits = np.where(p_act > 0.8)[0]
                latencies.append(float(hits[0]) if len(hits) > 0 else float(len_b))
        pos += len_b

    return dict(
        eq=float(np.mean(blk_r2s)),
        pooled_r2=r2_scalar(yhat, tgt),
        mse=float(np.mean((tgt - yhat) ** 2)),
        r2_harm_blks=float(np.mean(harm_r2s)),
        r2_broad_blks=float(np.mean(broad_r2s)),
        r2_first_blks=float(np.mean(first_r2s)),
        r2_return100=float(np.mean(ret100_r2s)),
        r2_steady=float(np.mean(steady_r2s)),
        mean_switch_latency=float(np.mean(latencies)) if latencies else float("nan"),
    )


def eval_hedge(S0, S1, tgt, q_h, eta, alpha_share, freeze=False, return_p=False):
    p0, p1 = 0.5, 0.5
    w0 = np.zeros(N48, dtype=float)
    w1 = np.zeros(N48, dtype=float)
    P0 = np.eye(N48, dtype=float)
    P1 = np.eye(N48, dtype=float)
    yhat = np.empty(T, dtype=float)
    p_hist = np.empty((T, 2), dtype=float) if return_p else None
    qf = float(q_h)
    etaf = float(eta)
    one_m_a = 1.0 - float(alpha_share)
    half_a = 0.5 * float(alpha_share)

    for t in range(T):
        if return_p:
            p_hist[t, 0] = p0
            p_hist[t, 1] = p1
        x0 = S0[t]
        x1 = S1[t]
        yh0 = float(x0 @ w0)
        yh1 = float(x1 @ w1)
        yhat[t] = p0 * yh0 + p1 * yh1
        yt = float(tgt[t])
        e0 = yt - yh0
        e1 = yt - yh1
        l0 = min(e0 * e0, 10.0)
        l1 = min(e1 * e1, 10.0)

        if freeze:
            R0 = 1.0 / max(p0, 1e-3)
            R1 = 1.0 / max(p1, 1e-3)
            P0[DIAG48] += qf * p0
            P1[DIAG48] += qf * p1
        else:
            R0 = 1.0
            R1 = 1.0
            P0[DIAG48] += qf
            P1[DIAG48] += qf

        Px0 = P0 @ x0
        g0 = Px0 / (R0 + float(x0 @ Px0))
        w0 += g0 * e0
        P0 -= np.outer(g0, Px0)

        Px1 = P1 @ x1
        g1 = Px1 / (R1 + float(x1 @ Px1))
        w1 += g1 * e1
        P1 -= np.outer(g1, Px1)

        u0 = math.log(max(p0, 1e-12)) - etaf * l0
        u1 = math.log(max(p1, 1e-12)) - etaf * l1
        m = u0 if u0 >= u1 else u1
        ex0 = math.exp(u0 - m)
        ex1 = math.exp(u1 - m)
        inv_s = 1.0 / (ex0 + ex1)
        p0 = one_m_a * (ex0 * inv_s) + half_a
        p1 = one_m_a * (ex1 * inv_s) + half_a

    return yhat, p_hist


def eval_mean_unfrozen(S0, S1, tgt, q):
    w0 = np.zeros(N48, dtype=float)
    w1 = np.zeros(N48, dtype=float)
    P0 = np.eye(N48, dtype=float)
    P1 = np.eye(N48, dtype=float)
    yhat = np.empty(T, dtype=float)
    qf = float(q)

    for t in range(T):
        x0 = S0[t]
        x1 = S1[t]
        yh0 = float(x0 @ w0)
        yh1 = float(x1 @ w1)
        yhat[t] = 0.5 * yh0 + 0.5 * yh1
        yt = float(tgt[t])

        P0[DIAG48] += qf
        Px0 = P0 @ x0
        g0 = Px0 / (1.0 + float(x0 @ Px0))
        w0 += g0 * (yt - yh0)
        P0 -= np.outer(g0, Px0)

        P1[DIAG48] += qf
        Px1 = P1 @ x1
        g1 = Px1 / (1.0 + float(x1 @ Px1))
        w1 += g1 * (yt - yh1)
        P1 -= np.outer(g1, Px1)

    return yhat


def eval_shared_kalman(S_cat, tgt, q0, q1=None):
    n = S_cat.shape[1]
    diag = DIAG96 if n == N96 else DIAG64
    w = np.zeros(n, dtype=float)
    P = np.eye(n, dtype=float)
    yhat = np.empty(T, dtype=float)
    if q1 is None or q0 == q1:
        qf = float(q0)
        for t in range(T):
            x = S_cat[t]
            yh = float(x @ w)
            yhat[t] = yh
            P[diag] += qf
            Px = P @ x
            g = Px / (1.0 + float(x @ Px))
            w += g * (float(tgt[t]) - yh)
            P -= np.outer(g, Px)
    else:
        q_vec = np.empty(n, dtype=float)
        half = n // 2
        q_vec[:half] = float(q0)
        q_vec[half:] = float(q1)
        for t in range(T):
            x = S_cat[t]
            yh = float(x @ w)
            yhat[t] = yh
            P[diag] += q_vec
            Px = P @ x
            g = Px / (1.0 + float(x @ Px))
            w += g * (float(tgt[t]) - yh)
            P -= np.outer(g, Px)
    return yhat


def verify_seed_18101_invariants():
    seed = 18101
    for name, B in (("B_HARM48", B_HARM48), ("B_BROAD48", B_BROAD48), ("B_HARM32", B_HARM32), ("B_BROAD32", B_BROAD32)):
        orth_err = float(np.max(np.abs(B.T @ B - np.eye(B.shape[0]))))
        rho = float(np.max(np.abs(np.linalg.eigvals(B))))
        assert orth_err < 1e-12, (name, orth_err)
        assert abs(rho - 1.0) < 1e-12, (name, rho)

    sched_check = {}
    for b in BENCHES:
        sched = SCHEDULES[b]
        assert sum(L for _, L, _ in sched) == T
        inp_full, tgt, reg, s_harm, u = stream(seed, b)
        assert np.all(np.isfinite(inp_full)) and np.all(np.isfinite(tgt))
        sh_sd = float(np.std(s_harm, ddof=0))
        u_sd = float(np.std(u, ddof=0))
        assert abs(sh_sd - 1.0) < 1e-12 and abs(u_sd - 1.0) < 1e-12
        sched_check[b] = dict(
            n_blocks=len(sched),
            total_steps=T,
            s_harm_std=sh_sd,
            u_std=u_sd,
        )

    # Verify exact 72 distinct configs per arm
    s1_h = [(g, q, 1.0, 0.01) for g in G_GRID_6 for q in Q_GRID_8]
    s2_h = [(eta, a) for eta in ETA_GRID for a in ALPHA_GRID if not (eta == 1.0 and a == 0.01)]
    assert len(s1_h) == 48 and len(s2_h) == 24 and len(s1_h) + len(s2_h) == 72

    s_exh = [(g, q) for g in G_GRID_8 for q in Q_GRID_9]
    assert len(s_exh) == 72 and len(set(s_exh)) == 72

    s1_2q = [(g, q, q) for g in G_GRID_6 for q in Q_GRID_7]
    s2_2q = [(q0, q1) for q0 in Q_DUAL_6 for q1 in Q_DUAL_6 if q0 != q1]
    assert len(s1_2q) == 42 and len(s2_2q) == 30 and len(s1_2q) + len(s2_2q) == 72

    return dict(
        seed=seed,
        orthogonality_verified=True,
        spectral_radius_all_B=1.0,
        cal_distinct_configs_all_6_arms=72,
        schedules=sched_check,
    )


def _cal_stage1_worker(seed):
    wi = make_seed_inputs(seed)
    inp_full, tgt, _reg, _, _ = stream(seed, "T1_tune_balanced")
    sched = SCHEDULES["T1_tune_balanced"]

    # Cache S48 and S32 per unique g across G_GRID_6 U G_GRID_8
    all_g = sorted(set(G_GRID_6) | set(G_GRID_8))
    s48 = {}
    s32 = {}
    for g in all_g:
        S0 = run_res(B_HARM48_T, wi["W_in_48_0"], inp_full, g)
        S1 = run_res(B_BROAD48_T, wi["W_in_48_1"], inp_full, g)
        s48[g] = (S0, S1, np.hstack([S0, S1]))
        if g in G_GRID_8:
            A0 = run_res(B_HARM32_T, wi["W_in_32_0"], inp_full, g)
            A1 = run_res(B_BROAD32_T, wi["W_in_32_1"], inp_full, g)
            s32[g] = np.hstack([A0, A1])

    out = {}

    # Arms 1 & 6 Stage 1 (48 evals: G_GRID_6 x Q_GRID_8 at eta=1.0, alpha=0.01)
    for arm, frz in (("hedge_spec_n48_nofreeze", False), ("hedge_spec_n48_freeze", True)):
        vals = []
        for g in G_GRID_6:
            S0, S1, _ = s48[g]
            for q in Q_GRID_8:
                yh, _ = eval_hedge(S0, S1, tgt, q, 1.0, 0.01, freeze=frz, return_p=False)
                vals.append(score_predictions(yh, tgt, sched)["eq"])
        out[arm] = np.array(vals, dtype=float)

    # Arm 2 single-stage exhaustive (72 evals: G_GRID_8 x Q_GRID_9)
    v2 = []
    for g in G_GRID_8:
        _, _, Sc = s48[g]
        for q in Q_GRID_9:
            yh = eval_shared_kalman(Sc, tgt, q)
            v2.append(score_predictions(yh, tgt, sched)["eq"])
    out["two_n48_shared_kalman"] = np.array(v2, dtype=float)

    # Arm 3 Stage 1 (42 evals: G_GRID_6 x Q_GRID_7 with q0=q1=q)
    v3 = []
    for g in G_GRID_6:
        _, _, Sc = s48[g]
        for q in Q_GRID_7:
            yh = eval_shared_kalman(Sc, tgt, q)
            v3.append(score_predictions(yh, tgt, sched)["eq"])
    out["two_n48_shared_2q_kalman"] = np.array(v3, dtype=float)

    # Arm 4 single-stage exhaustive (72 evals: G_GRID_8 x Q_GRID_9 at N=64)
    v4 = []
    for g in G_GRID_8:
        Sc = s32[g]
        for q in Q_GRID_9:
            yh = eval_shared_kalman(Sc, tgt, q)
            v4.append(score_predictions(yh, tgt, sched)["eq"])
    out["two_n32_shared_kalman"] = np.array(v4, dtype=float)

    # Arm 5 single-stage exhaustive (72 evals: G_GRID_8 x Q_GRID_9 static mean)
    v5 = []
    for g in G_GRID_8:
        S0, S1, _ = s48[g]
        for q in Q_GRID_9:
            yh = eval_mean_unfrozen(S0, S1, tgt, q)
            v5.append(score_predictions(yh, tgt, sched)["eq"])
    out["two_n48_mean_unfrozen"] = np.array(v5, dtype=float)

    # Firewalled N1: two_n48_shared_kalman on Hedge's coarser Stage-1 48-point grid
    vn1 = []
    for g in G_GRID_6:
        _, _, Sc = s48[g]
        for q in Q_GRID_8:
            yh = eval_shared_kalman(Sc, tgt, q)
            vn1.append(score_predictions(yh, tgt, sched)["eq"])
    out["n1_shared_coarse48"] = np.array(vn1, dtype=float)

    return out


def _cal_stage2_worker(args):
    seed, stage1_best = args
    wi = make_seed_inputs(seed)
    inp_full, tgt, _reg, _, _ = stream(seed, "T1_tune_balanced")
    sched = SCHEDULES["T1_tune_balanced"]

    g_needed = sorted(
        {
            stage1_best["hedge_spec_n48_nofreeze"]["g_star"],
            stage1_best["hedge_spec_n48_freeze"]["g_star"],
            stage1_best["two_n48_shared_2q_kalman"]["g_star"],
        }
    )
    s48 = {}
    for g in g_needed:
        S0 = run_res(B_HARM48_T, wi["W_in_48_0"], inp_full, g)
        S1 = run_res(B_BROAD48_T, wi["W_in_48_1"], inp_full, g)
        s48[g] = (S0, S1, np.hstack([S0, S1]))

    out = {}
    for arm, frz in (("hedge_spec_n48_nofreeze", False), ("hedge_spec_n48_freeze", True)):
        g_s = stage1_best[arm]["g_star"]
        q_s = stage1_best[arm]["q_star"]
        S0, S1, _ = s48[g_s]
        vals = []
        for eta in ETA_GRID:
            for alpha in ALPHA_GRID:
                if eta == 1.0 and alpha == 0.01:
                    continue
                yh, _ = eval_hedge(S0, S1, tgt, q_s, eta, alpha, freeze=frz, return_p=False)
                vals.append(score_predictions(yh, tgt, sched)["eq"])
        out[arm] = np.array(vals, dtype=float)

    # Arm 3 Stage 2: 30 off-diagonal (q0, q1) pairs from Q_DUAL_6
    g_s3 = stage1_best["two_n48_shared_2q_kalman"]["g_star"]
    _, _, Sc = s48[g_s3]
    v3 = []
    for q0 in Q_DUAL_6:
        for q1 in Q_DUAL_6:
            if q0 == q1:
                continue
            yh = eval_shared_kalman(Sc, tgt, q0, q1)
            v3.append(score_predictions(yh, tgt, sched)["eq"])
    out["two_n48_shared_2q_kalman"] = np.array(v3, dtype=float)

    return out


def _test_seed_worker(args):
    seed, cal_arms, n1_coarse = args
    wi = make_seed_inputs(seed)
    trial_rows = []
    n1_rows = []

    for bench in BENCHES:
        inp_full, tgt, _reg, _, _ = stream(seed, bench)
        sched = SCHEDULES[bench]

        # Cache reservoir trajectories by unique g needed across arms & N1
        g48_set = {cal_arms[a]["g_star"] for a in ARMS if a != "two_n32_shared_kalman"}
        g48_set.add(n1_coarse["g_star"])
        s48 = {}
        for g in sorted(g48_set):
            S0 = run_res(B_HARM48_T, wi["W_in_48_0"], inp_full, g)
            S1 = run_res(B_BROAD48_T, wi["W_in_48_1"], inp_full, g)
            Sc = np.hstack([S0, S1])
            slope = float(np.mean(1.0 - Sc * Sc))
            s48[g] = (S0, S1, Sc, slope)

        g32 = cal_arms["two_n32_shared_kalman"]["g_star"]
        A0 = run_res(B_HARM32_T, wi["W_in_32_0"], inp_full, g32)
        A1 = run_res(B_BROAD32_T, wi["W_in_32_1"], inp_full, g32)
        Ac = np.hstack([A0, A1])
        slope32 = float(np.mean(1.0 - Ac * Ac))

        for arm in ARMS:
            ca = cal_arms[arm]
            g = ca["g_star"]
            if arm == "hedge_spec_n48_nofreeze":
                S0, S1, _, slope = s48[g]
                yh, ph = eval_hedge(S0, S1, tgt, ca["q_star"], ca["eta_star"], ca["alpha_star"], freeze=False, return_p=True)
                sc = score_predictions(yh, tgt, sched, p_hist=ph)
            elif arm == "hedge_spec_n48_freeze":
                S0, S1, _, slope = s48[g]
                yh, ph = eval_hedge(S0, S1, tgt, ca["q_star"], ca["eta_star"], ca["alpha_star"], freeze=True, return_p=True)
                sc = score_predictions(yh, tgt, sched, p_hist=ph)
            elif arm == "two_n48_shared_kalman":
                _, _, Sc, slope = s48[g]
                yh = eval_shared_kalman(Sc, tgt, ca["q_star"])
                sc = score_predictions(yh, tgt, sched)
            elif arm == "two_n48_shared_2q_kalman":
                _, _, Sc, slope = s48[g]
                yh = eval_shared_kalman(Sc, tgt, ca["q0_star"], ca["q1_star"])
                sc = score_predictions(yh, tgt, sched)
            elif arm == "two_n32_shared_kalman":
                slope = slope32
                yh = eval_shared_kalman(Ac, tgt, ca["q_star"])
                sc = score_predictions(yh, tgt, sched)
            elif arm == "two_n48_mean_unfrozen":
                S0, S1, _, slope = s48[g]
                yh = eval_mean_unfrozen(S0, S1, tgt, ca["q_star"])
                sc = score_predictions(yh, tgt, sched)
            else:
                raise ValueError(arm)

            row = dict(seed=seed, arm=arm, bench=bench, mean_tanh_slope=slope)
            row.update(sc)
            trial_rows.append(row)

        # Firewalled N1: (a) two_n48_shared_kalman on Hedge's coarser 48-point grid
        _, _, Sc_c, slope_c = s48[n1_coarse["g_star"]]
        yh_c = eval_shared_kalman(Sc_c, tgt, n1_coarse["q_star"])
        sc_c = score_predictions(yh_c, tgt, sched)
        r_c = dict(seed=seed, variant="shared_coarse48", bench=bench, mean_tanh_slope=slope_c)
        r_c.update(sc_c)
        n1_rows.append(r_c)

        # Firewalled N1: (b) two_n48_shared_kalman forced to nofreeze's exact (g*, q*)
        ca_nf = cal_arms["hedge_spec_n48_nofreeze"]
        _, _, Sc_l, slope_l = s48[ca_nf["g_star"]]
        yh_l = eval_shared_kalman(Sc_l, tgt, ca_nf["q_star"])
        sc_l = score_predictions(yh_l, tgt, sched)
        r_l = dict(seed=seed, variant="shared_locked_to_nofreeze", bench=bench, mean_tanh_slope=slope_l)
        r_l.update(sc_l)
        n1_rows.append(r_l)

    return seed, trial_rows, n1_rows


def argmax_strict(vals):
    best_i = 0
    best_v = float(vals[0])
    for i in range(1, len(vals)):
        v = float(vals[i])
        if v > best_v:
            best_v = v
            best_i = i
    return best_i, best_v


def write_csv(path, fieldnames, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    n_workers = min(4, os.cpu_count() or 1)

    inv = verify_seed_18101_invariants()
    print(
        f"[PF-J26] Seed 18101 invariants VERIFIED: orth=True, rho=1.0, "
        f"cal_distinct=72 all 6 arms, schedules={list(inv['schedules'].keys())}",
        flush=True,
    )

    print(f"[PF-J26] Calibration Stage 1 / Exhaustive (10 seeds, T1 only) across {n_workers} workers...", flush=True)
    with Pool(n_workers) as pool:
        s1_outs = pool.map(_cal_stage1_worker, CAL)

    stage1_best = {}
    cal_arms = {}

    # Arms 1 & 6 Stage 1
    cands_h1 = [(g, q) for g in G_GRID_6 for q in Q_GRID_8]
    for arm in ("hedge_spec_n48_nofreeze", "hedge_spec_n48_freeze"):
        ms = np.mean(np.vstack([d[arm] for d in s1_outs]), axis=0)
        bi, bv = argmax_strict(ms)
        g_s, q_s = cands_h1[bi]
        stage1_best[arm] = dict(g_star=float(g_s), q_star=float(q_s), stage1_t1_eq=bv)

    # Arm 3 Stage 1
    cands_2q1 = [(g, q) for g in G_GRID_6 for q in Q_GRID_7]
    ms3 = np.mean(np.vstack([d["two_n48_shared_2q_kalman"] for d in s1_outs]), axis=0)
    bi3, bv3 = argmax_strict(ms3)
    g_s3, q_s3 = cands_2q1[bi3]
    stage1_best["two_n48_shared_2q_kalman"] = dict(g_star=float(g_s3), q_star=float(q_s3), stage1_t1_eq=bv3)

    # Single-stage exhaustive 72-config arms (Arms 2, 4, 5)
    cands_exh = [(g, q) for g in G_GRID_8 for q in Q_GRID_9]
    for arm in ("two_n48_shared_kalman", "two_n32_shared_kalman", "two_n48_mean_unfrozen"):
        ms = np.mean(np.vstack([d[arm] for d in s1_outs]), axis=0)
        bi, bv = argmax_strict(ms)
        g_s, q_s = cands_exh[bi]
        cal_arms[arm] = dict(
            g_star=float(g_s),
            q_star=float(q_s),
            cal_t1_eq=bv,
            cal_evals_total=72,
            cal_evals_distinct=72,
            g_edge=bool(g_s in (G_GRID_8[0], G_GRID_8[-1])),
            q_edge=bool(q_s in (Q_GRID_9[0], Q_GRID_9[-1])),
        )
        print(
            f"  Cal {arm:25s}: g*={g_s} (edge={cal_arms[arm]['g_edge']}), "
            f"q*={q_s} (edge={cal_arms[arm]['q_edge']}), T1_eq={bv:.4f} [72 distinct]",
            flush=True,
        )

    # Firewalled N1 coarse 48-point shared calibration
    msn1 = np.mean(np.vstack([d["n1_shared_coarse48"] for d in s1_outs]), axis=0)
    bin1, bvn1 = argmax_strict(msn1)
    gn1, qn1 = cands_h1[bin1]
    n1_coarse = dict(
        g_star=float(gn1),
        q_star=float(qn1),
        cal_t1_eq=bvn1,
        cal_evals_distinct=48,
        g_edge=bool(gn1 in (G_GRID_6[0], G_GRID_6[-1])),
        q_edge=bool(qn1 in (Q_GRID_8[0], Q_GRID_8[-1])),
    )
    print(f"  Cal N1 shared_coarse48        : g*={gn1}, q*={qn1}, T1_eq={bvn1:.4f} [48 distinct]", flush=True)

    print("[PF-J26] Calibration Stage 2 (Arms 1, 3, 6 — remaining 24/30/24 distinct configs)...", flush=True)
    with Pool(n_workers) as pool:
        s2_outs = pool.map(_cal_stage2_worker, [(s, stage1_best) for s in CAL])

    cands_h2 = [(eta, a) for eta in ETA_GRID for a in ALPHA_GRID if not (eta == 1.0 and a == 0.01)]
    for arm in ("hedge_spec_n48_nofreeze", "hedge_spec_n48_freeze"):
        ms = np.mean(np.vstack([d[arm] for d in s2_outs]), axis=0)
        # Incumbent-first strict > tie-break
        best_eta, best_alpha = 1.0, 0.01
        best_sc = stage1_best[arm]["stage1_t1_eq"]
        for (eta, a), sc in zip(cands_h2, ms):
            if float(sc) > best_sc:
                best_sc = float(sc)
                best_eta, best_alpha = float(eta), float(a)
        g_s = stage1_best[arm]["g_star"]
        q_s = stage1_best[arm]["q_star"]
        cal_arms[arm] = dict(
            g_star=g_s,
            q_star=q_s,
            eta_star=best_eta,
            alpha_star=best_alpha,
            stage1_t1_eq=stage1_best[arm]["stage1_t1_eq"],
            cal_t1_eq=best_sc,
            cal_evals_total=72,
            cal_evals_distinct=72,
            g_edge=bool(g_s in (G_GRID_6[0], G_GRID_6[-1])),
            q_edge=bool(q_s in (Q_GRID_8[0], Q_GRID_8[-1])),
            eta_edge=bool(best_eta in (ETA_GRID[0], ETA_GRID[-1])),
            alpha_edge=bool(best_alpha in (ALPHA_GRID[0], ALPHA_GRID[-1])),
        )
        print(
            f"  Cal {arm:25s}: g*={g_s} ({cal_arms[arm]['g_edge']}), q*={q_s} ({cal_arms[arm]['q_edge']}), "
            f"eta*={best_eta} ({cal_arms[arm]['eta_edge']}), alpha*={best_alpha} ({cal_arms[arm]['alpha_edge']}), "
            f"T1_eq={best_sc:.4f} [72 distinct]",
            flush=True,
        )

    cands_2q2 = [(q0, q1) for q0 in Q_DUAL_6 for q1 in Q_DUAL_6 if q0 != q1]
    ms3_2 = np.mean(np.vstack([d["two_n48_shared_2q_kalman"] for d in s2_outs]), axis=0)
    best_q0 = stage1_best["two_n48_shared_2q_kalman"]["q_star"]
    best_q1 = stage1_best["two_n48_shared_2q_kalman"]["q_star"]
    best_sc3 = stage1_best["two_n48_shared_2q_kalman"]["stage1_t1_eq"]
    for (q0, q1), sc in zip(cands_2q2, ms3_2):
        if float(sc) > best_sc3:
            best_sc3 = float(sc)
            best_q0, best_q1 = float(q0), float(q1)
    g_s3 = stage1_best["two_n48_shared_2q_kalman"]["g_star"]
    cal_arms["two_n48_shared_2q_kalman"] = dict(
        g_star=g_s3,
        q0_star=best_q0,
        q1_star=best_q1,
        stage1_q_star=stage1_best["two_n48_shared_2q_kalman"]["q_star"],
        stage1_t1_eq=stage1_best["two_n48_shared_2q_kalman"]["stage1_t1_eq"],
        cal_t1_eq=best_sc3,
        cal_evals_total=72,
        cal_evals_distinct=72,
        g_edge=bool(g_s3 in (G_GRID_6[0], G_GRID_6[-1])),
        q0_edge=bool(best_q0 in (Q_GRID_7[0], Q_GRID_7[-1])),
        q1_edge=bool(best_q1 in (Q_GRID_7[0], Q_GRID_7[-1])),
    )
    print(
        f"  Cal {'two_n48_shared_2q_kalman':25s}: g*={g_s3} ({cal_arms['two_n48_shared_2q_kalman']['g_edge']}), "
        f"q0*={best_q0} ({cal_arms['two_n48_shared_2q_kalman']['q0_edge']}), "
        f"q1*={best_q1} ({cal_arms['two_n48_shared_2q_kalman']['q1_edge']}), "
        f"T1_eq={best_sc3:.4f} [72 distinct]",
        flush=True,
    )

    ordered_cal = {a: cal_arms[a] for a in ARMS}
    cal_json = dict(
        protocol_commit=PROTOCOL_COMMIT,
        protocol_blob=PROTOCOL_BLOB,
        cal_seeds=[CAL[0], CAL[-1]],
        cal_bench="T1_tune_balanced",
        arms=ordered_cal,
        n1_shared_coarse48=n1_coarse,
    )
    with open(os.path.join(OUT, "calibration.json"), "w") as f:
        json.dump(cal_json, f, indent=2)

    print(f"[PF-J26] Running confirmatory sweep (40 seeds: {TEST[0]}..{TEST[-1]})...", flush=True)
    trial_rows = []
    n1_rows = []
    with Pool(n_workers) as pool:
        for idx_done, (s, tr, nr) in enumerate(
            pool.imap(_test_seed_worker, [(s, ordered_cal, n1_coarse) for s in TEST]), start=1
        ):
            trial_rows.extend(tr)
            n1_rows.extend(nr)
            if idx_done % 10 == 0 or idx_done == len(TEST):
                print(f"  completed {idx_done}/{len(TEST)} test seeds ({time.time() - t0:.1f}s)", flush=True)

    fields_main = [
        "seed",
        "arm",
        "bench",
        "eq",
        "pooled_r2",
        "mse",
        "r2_harm_blks",
        "r2_broad_blks",
        "r2_first_blks",
        "r2_return100",
        "r2_steady",
        "mean_switch_latency",
        "mean_tanh_slope",
    ]
    write_csv(os.path.join(OUT, "trials.csv"), fields_main, trial_rows)

    fields_n1 = [
        "seed",
        "variant",
        "bench",
        "eq",
        "pooled_r2",
        "mse",
        "r2_harm_blks",
        "r2_broad_blks",
        "r2_first_blks",
        "r2_return100",
        "r2_steady",
        "mean_switch_latency",
        "mean_tanh_slope",
    ]
    write_csv(os.path.join(OUT, "n1_matched_knob_trials.csv"), fields_n1, n1_rows)

    wall_s = round(time.time() - t0, 2)
    run_info = dict(
        study="PF-J26",
        protocol_commit=PROTOCOL_COMMIT,
        protocol_blob=PROTOCOL_BLOB,
        stream_base=STREAM_BASE,
        rng_id_range=[2679738, 2685242],
        cal_seeds=[CAL[0], CAL[-1]],
        test_seeds=[TEST[0], TEST[-1]],
        n_test_seeds=len(TEST),
        n_workers=n_workers,
        wall_s=wall_s,
        row_counts=dict(
            trials=len(trial_rows),
            n1_matched_knob_trials=len(n1_rows),
        ),
        arm_budgets=ARM_BUDGETS,
        invariants_seed_18101=inv,
        dove_nonblocking_notes_recorded=[
            "Note 1 (PROTOCOL.md:8): tuning budget is matched in exact count (72 distinct configs/arm), not identical search geometry (shared controls get denser 8x9 g x q up to q=2.0; Hedge uses 6x8 + 24 eta x alpha).",
            "Note 2 (Grid edges): all grid-edge flags (g_edge, q_edge, q0_edge, q1_edge, eta_edge, alpha_edge) are reported beside the verdict in README.md and summary.json.",
            "Note 3 (N1): firewalled N1 (shared_coarse48 and shared_locked_to_nofreeze) is reported unconditionally regardless of primary pass/fail.",
            "Note 4 (No positive control): there is no separate positive-control arm; H6 is a floor/balance guard on the primary.",
            "Note 5 (Arm 5): two_n48_mean_unfrozen also uses the denser 8x9 (g, q) grid.",
            "Note 6 (PROTOCOL.md:92): T1_tune_balanced is calibrated on seeds 18101-18110 and scored in the primary on test seeds 18201-18240 only.",
            "Note 7 (PROTOCOL.md:3, cosmetic): frozen protocol status line remains unchanged by governance rule.",
        ],
        deviations=[],
    )
    with open(os.path.join(OUT, "run_info.json"), "w") as f:
        json.dump(run_info, f, indent=2)

    print(
        f"[PF-J26] DONE in {wall_s:.2f}s — rows: trials={len(trial_rows)}, n1={len(n1_rows)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
