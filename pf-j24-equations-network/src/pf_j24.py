"""PF-J24: Heterogeneous Coupled Equations Network (Multi-Law Node Dynamics vs Matched-MAC Controls).

Implements frozen pre-code GO protocol 2099fbe89ec57bd4a27a3f8ad71586a68bf75a70
(pf-j24-equations-network/PROTOCOL.md blob bca45632075516ea1b8e9cd604cc59c74baf90e7)
verbatim with Dove's five non-blocking implementation notes applied and zero deviations.
"""
import csv
import json
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")

import numpy as np

BASE = os.path.join(os.path.dirname(__file__), "..")
RES = os.path.join(BASE, "results")

PROTOCOL_COMMIT = "2099fbe89ec57bd4a27a3f8ad71586a68bf75a70"
PROTOCOL_BLOB = "bca45632075516ea1b8e9cd604cc59c74baf90e7"

N = 80
WASH = 200
T = 2000
L_STEPS = WASH + T   # 2200
L_TRAJ = 2260

STREAM_BASE = 1810000
CAL_SEEDS = list(range(16101, 16111))
TEST_SEEDS = list(range(16201, 16241))

ARMS = [
    "eq_net_coupled",
    "eq_net_uncoupled",
    "homog_tanh",
    "homog_osc",
    "homog_slow_lin",
]
OFFLINE_BENCHES = ["E1_multiregime_white", "E2_multiregime_ar2", "E3_untuned_stress"]
ONLINE_BENCHES = ["O1_online_shift_white", "O2_online_shift_ar2"]
ALL_BENCHES = OFFLINE_BENCHES + ONLINE_BENCHES

OMEGA_10 = np.linspace(0.15, 0.75, 10)
OMEGA_40 = np.linspace(0.15, 0.75, 40)
A_FAST_HET = 0.75
BIAS_SCALE = 0.50

G_GRID = [0.40, 0.70, 0.85, 0.95, 1.05, 1.25]
WS_GRID = [0.25, 0.50, 1.00]
Q_ONLINE = [1e-5, 1e-4, 1e-3, 1e-2, 1e-1]
MU_ONLINE = [0.05, 0.1, 0.3, 0.5, 1.0]

EYE_N = np.eye(N, dtype=float)
DIAG_IDX = np.diag_indices(N)


def zscore_ddof0(v):
    v = np.asarray(v, dtype=float)
    sd = max(float(np.std(v, ddof=0)), 1e-12)
    return (v - float(np.mean(v))) / sd


def fill_row(rng, W, i, specs):
    """Draw indices then Gaussian weights in strict specs order (PROTOCOL.md Section 1)."""
    for pool, k in specs:
        src = rng.choice(pool, size=k, replace=False)
        vals = rng.standard_normal(k)
        W[i, src] = vals


def build_seed_matrices(seed):
    """Exact deterministic per-seed matrices & vectors (PROTOCOL.md Section 1)."""
    # 1. Shared w_in
    rng_in = np.random.default_rng(STREAM_BASE + seed * 37 + 1)
    w_in = rng_in.standard_normal(N)

    # 2. Shared b_base
    rng_b = np.random.default_rng(STREAM_BASE + seed * 37 + 2)
    b_base = rng_b.standard_normal(N)

    # 3. W_coupled (Arm 1)
    rng_c = np.random.default_rng(STREAM_BASE + seed * 37 + 3)
    pool_O = list(range(0, 20))
    pool_T = list(range(20, 60))
    pool_L = list(range(60, 80))
    while True:
        W = np.zeros((N, N), dtype=float)
        for i in range(N):
            if i < 20:
                p_i = i ^ 1
                specs = [([j for j in range(N) if j != i and j != p_i], 7)]
            elif i < 60:
                specs = [
                    (pool_O, 2),
                    ([j for j in range(20, 60) if j != i], 4),
                    (pool_L, 2),
                ]
            else:
                specs = [
                    (pool_O, 2),
                    (pool_T, 2),
                    ([j for j in range(60, 80) if j != i], 4),
                ]
            fill_row(rng_c, W, i, specs)
        rho = float(np.max(np.abs(np.linalg.eigvals(W))))
        if rho >= 1e-8:
            W_coupled = W / rho
            break

    # 4. W_uncoupled (Arm 2): exact block-diagonal O, T, L each normalized to rho=1.0
    rng_u = np.random.default_rng(STREAM_BASE + seed * 37 + 4)
    while True:
        W_OO = np.zeros((20, 20), dtype=float)
        for i in range(20):
            p_i = i ^ 1
            fill_row(rng_u, W_OO, i, [([j for j in range(20) if j != i and j != p_i], 7)])
        rho_O = float(np.max(np.abs(np.linalg.eigvals(W_OO))))
        if rho_O >= 1e-8:
            W_OO = W_OO / rho_O
            break
    while True:
        W_TT = np.zeros((40, 40), dtype=float)
        for i in range(40):
            fill_row(rng_u, W_TT, i, [([j for j in range(40) if j != i], 8)])
        rho_T = float(np.max(np.abs(np.linalg.eigvals(W_TT))))
        if rho_T >= 1e-8:
            W_TT = W_TT / rho_T
            break
    while True:
        W_LL = np.zeros((20, 20), dtype=float)
        for i in range(20):
            fill_row(rng_u, W_LL, i, [([j for j in range(20) if j != i], 8)])
        rho_L = float(np.max(np.abs(np.linalg.eigvals(W_LL))))
        if rho_L >= 1e-8:
            W_LL = W_LL / rho_L
            break
    W_uncoupled = np.zeros((N, N), dtype=float)
    W_uncoupled[0:20, 0:20] = W_OO
    W_uncoupled[20:60, 20:60] = W_TT
    W_uncoupled[60:80, 60:80] = W_LL

    # 5. W_global (Arms 3 & 5)
    rng_g = np.random.default_rng(STREAM_BASE + seed * 37 + 5)
    while True:
        W = np.zeros((N, N), dtype=float)
        for i in range(N):
            fill_row(rng_g, W, i, [([j for j in range(N) if j != i], 8)])
        rho = float(np.max(np.abs(np.linalg.eigvals(W))))
        if rho >= 1e-8:
            W_global = W / rho
            break

    # 6. W_osc (Arm 4)
    rng_o = np.random.default_rng(STREAM_BASE + seed * 37 + 6)
    while True:
        W = np.zeros((N, N), dtype=float)
        for i in range(N):
            p_i = i ^ 1
            fill_row(rng_o, W, i, [([j for j in range(N) if j != i and j != p_i], 7)])
        rho = float(np.max(np.abs(np.linalg.eigvals(W))))
        if rho >= 1e-8:
            W_osc = W / rho
            break

    return w_in, b_base, W_coupled, W_uncoupled, W_global, W_osc


def build_benchmark(seed, bench_idx):
    """Exact benchmark streams and targets (PROTOCOL.md Section 3 + Dove Notes 1 & 4)."""
    rng = np.random.default_rng(STREAM_BASE + seed * 37 + 100 + bench_idx * 131)
    e_sig = rng.standard_normal(L_TRAJ)
    e_noise = rng.standard_normal(L_TRAJ) if bench_idx == 2 else None

    is_ar2 = bench_idx in (1, 4)
    if not is_ar2:
        u_sig = e_sig
    else:
        u_sig = np.zeros(L_TRAJ, dtype=float)
        for k in range(2, L_TRAJ):
            u_sig[k] = 1.2 * u_sig[k - 1] - 0.6 * u_sig[k - 2] + 0.7 * e_sig[k]
        u_sig = u_sig / max(float(np.std(u_sig, ddof=0)), 1e-12)

    u_obs = u_sig + 0.50 * e_noise if bench_idx == 2 else u_sig

    if bench_idx in (0, 3):
        omega, r_t, gamma = 0.315, 0.94, 0.96
    elif bench_idx in (1, 4):
        omega, r_t, gamma = 0.450, 0.94, 0.97
    else:
        omega, r_t, gamma = 0.585, 0.95, 0.975

    # Causal resonator (q_x, q_v)
    c_t = r_t * math.cos(omega)
    s_t = r_t * math.sin(omega)
    one_m_r = 1.0 - r_t
    q_x = np.zeros(L_TRAJ, dtype=float)
    q_v = np.zeros(L_TRAJ, dtype=float)
    for k in range(1, L_TRAJ):
        qx_prev = q_x[k - 1]
        qv_prev = q_v[k - 1]
        q_x[k] = c_t * qx_prev - s_t * qv_prev + one_m_r * u_sig[k - 1]
        q_v[k] = s_t * qx_prev + c_t * qv_prev
    sd_q = math.sqrt(0.5 * (1.0 - r_t) / (1.0 + r_t))
    q_s = q_x / sd_q

    # Causal slow integrator A
    one_m_g = 1.0 - gamma
    A = np.zeros(L_TRAJ, dtype=float)
    for k in range(1, L_TRAJ):
        A[k] = gamma * A[k - 1] + one_m_g * u_sig[k - 1]
    sd_A = math.sqrt((1.0 - gamma) / (1.0 + gamma))
    A_s = A / sd_A

    idx = np.arange(T) + WASH  # 200..2199
    inv_sqrt3 = 1.0 / math.sqrt(3.0)

    if bench_idx < 3:
        # Offline E1, E2, E3
        if bench_idx == 0:
            ev = np.tanh(2.0 * u_sig[idx - 1] * u_sig[idx - 3])
            od = np.tanh(2.0 * u_sig[idx - 2] * u_sig[idx - 4] * u_sig[idx - 6])
        elif bench_idx == 1:
            ev = np.tanh(2.0 * u_sig[idx - 2] * u_sig[idx - 5])
            od = np.tanh(2.0 * u_sig[idx - 1] * u_sig[idx - 3] * u_sig[idx - 5])
        else:
            ev = np.tanh(2.0 * u_sig[idx - 1] * u_sig[idx - 4])
            od = np.tanh(2.0 * u_sig[idx - 2] * u_sig[idx - 4] * u_sig[idx - 7])
        cr = np.tanh(2.0 * A_s[idx] * q_s[idx])

        y_osc = zscore_ddof0(q_x[idx])
        y_slow = zscore_ddof0(A[idx])
        y_nl_cross = zscore_ddof0((ev + od + cr) / 3.0)
        y = (y_osc + y_slow + y_nl_cross) * inv_sqrt3

        comps = dict(
            osc=y_osc,
            slow=y_slow,
            nl_cross=y_nl_cross,
            even_fast=zscore_ddof0(ev),
            odd_fast=zscore_ddof0(od),
            cross_A_q=zscore_ddof0(cr),
        )
        return u_obs[:L_STEPS], y, comps

    # Online O1, O2: separate per-1000-sample-block standardization
    idx0 = np.arange(1000) + WASH          # 200..1199
    idx1 = np.arange(1000) + WASH + 1000   # 1200..2199
    if bench_idx == 3:
        nl0 = (
            np.tanh(2.0 * u_sig[idx0 - 1] * u_sig[idx0 - 3])
            + np.tanh(2.0 * u_sig[idx0 - 2] * u_sig[idx0 - 4] * u_sig[idx0 - 6])
            + np.tanh(2.0 * A_s[idx0] * q_s[idx0])
        ) / 3.0
        nl1 = (
            -np.tanh(2.0 * u_sig[idx1 - 1] * u_sig[idx1 - 3])
            + np.tanh(2.0 * u_sig[idx1 - 2] * u_sig[idx1 - 4] * u_sig[idx1 - 6])
            - np.tanh(2.0 * A_s[idx1] * q_s[idx1])
        ) / 3.0
    else:
        nl0 = (
            np.tanh(2.0 * u_sig[idx0 - 2] * u_sig[idx0 - 5])
            + np.tanh(2.0 * u_sig[idx0 - 1] * u_sig[idx0 - 3] * u_sig[idx0 - 5])
            + np.tanh(2.0 * A_s[idx0] * q_s[idx0])
        ) / 3.0
        nl1 = (
            -np.tanh(2.0 * u_sig[idx1 - 2] * u_sig[idx1 - 5])
            + np.tanh(2.0 * u_sig[idx1 - 1] * u_sig[idx1 - 3] * u_sig[idx1 - 5])
            - np.tanh(2.0 * A_s[idx1] * q_s[idx1])
        ) / 3.0

    y0 = (zscore_ddof0(q_x[idx0]) + zscore_ddof0(A[idx0]) + zscore_ddof0(nl0)) * inv_sqrt3
    y1 = (zscore_ddof0(q_v[idx1]) + zscore_ddof0(-A[idx1]) + zscore_ddof0(nl1)) * inv_sqrt3
    y = np.concatenate([y0, y1])
    return u_obs[:L_STEPS], y, None


def run_substrate(arm, W, w_in, b_base, u_seq, op, g):
    """Run exact node-level equations and causal EWMA centering (PROTOCOL.md Section 1)."""
    ws = op[0]
    win_vec = ws * w_in
    gW = g * W

    h = np.zeros(N, dtype=float)
    m = np.zeros(N, dtype=float)
    S = np.empty((T, N), dtype=float)

    clip_O = 0
    clip_L = 0

    if arm in ("eq_net_coupled", "eq_net_uncoupled"):
        _, r_osc, a_slow = op
        a_osc = 1.0 - r_osc
        c_vec = r_osc * np.cos(OMEGA_10)
        s_vec = r_osc * np.sin(OMEGA_10)
        a_fast = A_FAST_HET
        om_fast = 1.0 - a_fast
        om_slow = 1.0 - a_slow
        b_T = BIAS_SCALE * b_base[20:60]

        for t in range(L_STEPS):
            pre = gW @ h + win_vec * u_seq[t]
            pre_O = pre[0:20]
            pre_T = pre[20:60]
            pre_L = pre[60:80]

            clip_O += int(np.sum(np.abs(pre_O) > 10.0))
            clip_L += int(np.sum(np.abs(pre_L) > 10.0))

            hx_prev = h[0:20:2]
            hv_prev = h[1:20:2]
            pO_cl = np.clip(pre_O, -10.0, 10.0)
            hx_new = c_vec * hx_prev - s_vec * hv_prev + a_osc * pO_cl[0::2]
            hv_new = s_vec * hx_prev + c_vec * hv_prev + a_osc * pO_cl[1::2]

            h_new = np.empty(N, dtype=float)
            h_new[0:20:2] = hx_new
            h_new[1:20:2] = hv_new
            h_new[20:60] = om_fast * h[20:60] + a_fast * np.tanh(pre_T + b_T)
            h_new[60:80] = om_slow * h[60:80] + a_slow * np.clip(pre_L, -10.0, 10.0)

            h = h_new
            m = 0.99 * m + 0.01 * h
            if t >= WASH:
                S[t - WASH] = h - m

        cf_O = float(clip_O) / float(L_STEPS * 20)
        cf_L = float(clip_L) / float(L_STEPS * 20)
        cf_tot = float(clip_O + clip_L) / float(L_STEPS * 40)
        return S, cf_tot, cf_O, cf_L

    if arm == "homog_tanh":
        _, a = op
        om_a = 1.0 - a
        b_vec = BIAS_SCALE * b_base
        for t in range(L_STEPS):
            pre = gW @ h + win_vec * u_seq[t]
            h = om_a * h + a * np.tanh(pre + b_vec)
            m = 0.99 * m + 0.01 * h
            if t >= WASH:
                S[t - WASH] = h - m
        return S, 0.0, 0.0, 0.0

    if arm == "homog_osc":
        _, r_osc = op
        a_osc = 1.0 - r_osc
        c_vec = r_osc * np.cos(OMEGA_40)
        s_vec = r_osc * np.sin(OMEGA_40)
        for t in range(L_STEPS):
            pre = gW @ h + win_vec * u_seq[t]
            clip_O += int(np.sum(np.abs(pre) > 10.0))
            hx_prev = h[0::2]
            hv_prev = h[1::2]
            p_cl = np.clip(pre, -10.0, 10.0)
            h_new = np.empty(N, dtype=float)
            h_new[0::2] = c_vec * hx_prev - s_vec * hv_prev + a_osc * p_cl[0::2]
            h_new[1::2] = s_vec * hx_prev + c_vec * hv_prev + a_osc * p_cl[1::2]
            h = h_new
            m = 0.99 * m + 0.01 * h
            if t >= WASH:
                S[t - WASH] = h - m
        cf_tot = float(clip_O) / float(L_STEPS * N)
        return S, cf_tot, cf_tot, 0.0

    # homog_slow_lin
    _, a_slow = op
    om_s = 1.0 - a_slow
    for t in range(L_STEPS):
        pre = gW @ h + win_vec * u_seq[t]
        clip_L += int(np.sum(np.abs(pre) > 10.0))
        h = om_s * h + a_slow * np.clip(pre, -10.0, 10.0)
        m = 0.99 * m + 0.01 * h
        if t >= WASH:
            S[t - WASH] = h - m
    cf_tot = float(clip_L) / float(L_STEPS * N)
    return S, cf_tot, 0.0, cf_tot


def r2_scalar(yhat, y):
    ss_res = float(np.mean((y - yhat) ** 2))
    ss_tot = max(float(np.mean((y - float(np.mean(y))) ** 2)), 1e-12)
    return 1.0 - ss_res / ss_tot


def ridge_r2(S, y, lam=1.0, zscore=False):
    Str = S[:900]
    Ste = S[1100:]
    ytr = y[:900]
    yte = y[1100:]
    if zscore:
        mu = np.mean(Str, axis=0, keepdims=True)
        sd = np.maximum(np.std(Str, axis=0, ddof=0, keepdims=True), 1e-12)
        Str = (Str - mu) / sd
        Ste = (Ste - mu) / sd
    w = np.linalg.solve(Str.T @ Str + lam * EYE_N, Str.T @ ytr)
    yhat = Ste @ w
    return r2_scalar(yhat, yte)


def run_fixed_kalman(S, y, q):
    """Exact predict-before-update fixed_kalman (PROTOCOL.md Section 4 + Dove Note 4)."""
    w = np.zeros(N, dtype=float)
    P = np.eye(N, dtype=float)
    yhat = np.empty(T, dtype=float)
    for t in range(T):
        x = S[t]
        yh = float(x @ w)
        yhat[t] = yh
        e = float(y[t]) - yh
        P[DIAG_IDX] += q
        Px = P @ x
        gain = Px / (1.0 + float(x @ Px))
        w += gain * e
        P -= np.outer(gain, Px)
    r0 = r2_scalar(yhat[:1000], y[:1000])
    r1 = r2_scalar(yhat[1000:], y[1000:])
    return 0.5 * (r0 + r1), r0, r1


def run_cont_nlms(S, y, mu):
    """Exact predict-before-update cont_nlms (PROTOCOL.md Section 4 + Dove Note 4)."""
    w = np.zeros(N, dtype=float)
    yhat = np.empty(T, dtype=float)
    for t in range(T):
        x = S[t]
        yh = float(x @ w)
        yhat[t] = yh
        e = float(y[t]) - yh
        w += (mu * e / (1e-8 + float(x @ x))) * x
    r0 = r2_scalar(yhat[:1000], y[:1000])
    r1 = r2_scalar(yhat[1000:], y[1000:])
    return 0.5 * (r0 + r1), r0, r1


def get_arm_grid(arm):
    """Exact ascending enumeration order of (op, g) (72 candidates per arm, PROTOCOL.md Section 4)."""
    cands = []
    if arm in ("eq_net_coupled", "eq_net_uncoupled"):
        for ws in WS_GRID:
            for r_osc in (0.90, 0.96):
                for a_slow in (0.02, 0.05):
                    for g in G_GRID:
                        cands.append(((ws, r_osc, a_slow), g))
    elif arm == "homog_tanh":
        for ws in WS_GRID:
            for a in (0.05, 0.20, 0.50, 1.00):
                for g in G_GRID:
                    cands.append(((ws, a), g))
    elif arm == "homog_osc":
        for ws in WS_GRID:
            for r_osc in (0.85, 0.90, 0.94, 0.97):
                for g in G_GRID:
                    cands.append(((ws, r_osc), g))
    else:
        for ws in WS_GRID:
            for a_slow in (0.01, 0.02, 0.05, 0.15):
                for g in G_GRID:
                    cands.append(((ws, a_slow), g))
    assert len(cands) == 72
    return cands


def verify_seed_16101_invariants():
    """Verify exact structural, spectral, block-isolation, and component unit-variance invariants."""
    seed = 16101
    w_in, b_base, W_c, W_u, W_g, W_o = build_seed_matrices(seed)

    assert w_in.shape == (N,) and np.all(np.isfinite(w_in))
    assert b_base.shape == (N,) and np.all(np.isfinite(b_base))

    # Off-diagonal coupling counts (W nonzeros + local oscillator partner terms == 640)
    assert int(np.count_nonzero(W_c)) == 620
    assert int(np.count_nonzero(W_u)) == 620
    assert int(np.count_nonzero(W_g)) == 640
    assert int(np.count_nonzero(W_o)) == 560

    for name, W in [("W_coupled", W_c), ("W_uncoupled", W_u), ("W_global", W_g), ("W_osc", W_o)]:
        assert float(np.max(np.abs(np.diag(W)))) == 0.0, f"{name} diag != 0"
        rho = float(np.max(np.abs(np.linalg.eigvals(W))))
        assert abs(rho - 1.0) < 1e-10, f"{name} rho={rho}"

    # Zero partner duplicate edges on oscillator pairs
    for W in (W_c, W_u):
        for p in range(10):
            assert W[2 * p, 2 * p + 1] == 0.0 and W[2 * p + 1, 2 * p] == 0.0
    for p in range(40):
        assert W_o[2 * p, 2 * p + 1] == 0.0 and W_o[2 * p + 1, 2 * p] == 0.0

    # W_uncoupled exact block-diagonal isolation & independent rho=1.0 per block
    cross_u = (
        float(np.max(np.abs(W_u[0:20, 20:80])))
        + float(np.max(np.abs(W_u[20:60, 0:20])))
        + float(np.max(np.abs(W_u[20:60, 60:80])))
        + float(np.max(np.abs(W_u[60:80, 0:60])))
    )
    assert cross_u == 0.0
    rho_O = float(np.max(np.abs(np.linalg.eigvals(W_u[0:20, 0:20]))))
    rho_T = float(np.max(np.abs(np.linalg.eigvals(W_u[20:60, 20:60]))))
    rho_L = float(np.max(np.abs(np.linalg.eigvals(W_u[60:80, 60:80]))))
    assert abs(rho_O - 1.0) < 1e-10 and abs(rho_T - 1.0) < 1e-10 and abs(rho_L - 1.0) < 1e-10

    # Dove Note 1: verify exact unit variance (ddof=0) of the 3 standardized components
    comp_stds = {}
    for b_idx, bname in enumerate(OFFLINE_BENCHES):
        _, y, comps = build_benchmark(seed, b_idx)
        for cname in ("osc", "slow", "nl_cross"):
            sd = float(np.std(comps[cname], ddof=0))
            assert abs(sd - 1.0) < 1e-12, f"{bname} {cname} std={sd}"
        comp_stds[bname] = dict(
            osc_std=float(np.std(comps["osc"], ddof=0)),
            slow_std=float(np.std(comps["slow"], ddof=0)),
            nl_cross_std=float(np.std(comps["nl_cross"], ddof=0)),
            combined_y_var=float(np.var(y, ddof=0)),
        )

    return dict(
        seed=seed,
        nnz_W_coupled=int(np.count_nonzero(W_c)),
        nnz_W_uncoupled=int(np.count_nonzero(W_u)),
        nnz_W_global=int(np.count_nonzero(W_g)),
        nnz_W_osc=int(np.count_nonzero(W_o)),
        total_offdiag_couplings_all_arms=640,
        rho_W_coupled=float(np.max(np.abs(np.linalg.eigvals(W_c)))),
        rho_W_uncoupled_blocks=[rho_O, rho_T, rho_L],
        w_uncoupled_cross_max=cross_u,
        rho_W_global=float(np.max(np.abs(np.linalg.eigvals(W_g)))),
        rho_W_osc=float(np.max(np.abs(np.linalg.eigvals(W_o)))),
        component_stds_and_combined_var=comp_stds,
    )


def eval_cal_seed_partA(seed):
    """Evaluate all 5 arms × 72 Part-A grid points on E1 + E2 for one calibration seed."""
    w_in, b_base, W_c, W_u, W_g, W_o = build_seed_matrices(seed)
    arm_W = {
        "eq_net_coupled": W_c,
        "eq_net_uncoupled": W_u,
        "homog_tanh": W_g,
        "homog_osc": W_o,
        "homog_slow_lin": W_g,
    }
    u1, y1, _ = build_benchmark(seed, 0)
    u2, y2, _ = build_benchmark(seed, 1)

    out = {}
    for arm in ARMS:
        W = arm_W[arm]
        cands = get_arm_grid(arm)
        scores = np.empty(len(cands), dtype=float)
        clips = np.empty(len(cands), dtype=float)
        for idx_c, (op, g) in enumerate(cands):
            S1, cf1, _, _ = run_substrate(arm, W, w_in, b_base, u1, op, g)
            S2, cf2, _, _ = run_substrate(arm, W, w_in, b_base, u2, op, g)
            r1 = ridge_r2(S1, y1, lam=1.0)
            r2 = ridge_r2(S2, y2, lam=1.0)
            scores[idx_c] = 0.5 * (r1 + r2)
            clips[idx_c] = 0.5 * (cf1 + cf2)
        out[arm] = (scores, clips)
    return seed, out


def eval_cal_seed_partB(args):
    """Evaluate Part-B online q (5) and mu (5) on O1 + O2 at frozen (op*, g*) for one cal seed."""
    seed, frozen_partA = args
    w_in, b_base, W_c, W_u, W_g, W_o = build_seed_matrices(seed)
    arm_W = {
        "eq_net_coupled": W_c,
        "eq_net_uncoupled": W_u,
        "homog_tanh": W_g,
        "homog_osc": W_o,
        "homog_slow_lin": W_g,
    }
    uo1, yo1, _ = build_benchmark(seed, 3)
    uo2, yo2, _ = build_benchmark(seed, 4)

    out = {}
    for arm in ARMS:
        W = arm_W[arm]
        op = tuple(frozen_partA[arm]["op_star"])
        g = float(frozen_partA[arm]["g_star"])
        So1, _, _, _ = run_substrate(arm, W, w_in, b_base, uo1, op, g)
        So2, _, _, _ = run_substrate(arm, W, w_in, b_base, uo2, op, g)
        q_scores = [
            0.5 * (run_fixed_kalman(So1, yo1, q)[0] + run_fixed_kalman(So2, yo2, q)[0])
            for q in Q_ONLINE
        ]
        mu_scores = [
            0.5 * (run_cont_nlms(So1, yo1, mu)[0] + run_cont_nlms(So2, yo2, mu)[0])
            for mu in MU_ONLINE
        ]
        out[arm] = (np.array(q_scores, dtype=float), np.array(mu_scores, dtype=float))
    return seed, out


def run_test_seed(args):
    """Run all primary (E1-E3, O1-O2, EN6) & firewalled F1-F4 evaluations for one test seed."""
    seed, cal = args
    w_in, b_base, W_c, W_u, W_g, W_o = build_seed_matrices(seed)
    arm_W = {
        "eq_net_coupled": W_c,
        "eq_net_uncoupled": W_u,
        "homog_tanh": W_g,
        "homog_osc": W_o,
        "homog_slow_lin": W_g,
    }
    benches = [build_benchmark(seed, b_idx) for b_idx in range(5)]

    off_rows = []
    on_rows = []
    f1_rows = []
    f2_rows = []

    for arm in ARMS:
        W = arm_W[arm]
        op = tuple(cal[arm]["op_star"])
        g = float(cal[arm]["g_star"])
        q_star = float(cal[arm]["q_star"])
        mu_star = float(cal[arm]["mu_star"])

        # Offline E1, E2, E3
        for b_idx, bname in enumerate(OFFLINE_BENCHES):
            u_obs, y, comps = benches[b_idx]
            S, cf_tot, cf_O, cf_L = run_substrate(arm, W, w_in, b_base, u_obs, op, g)
            r2 = ridge_r2(S, y, lam=1.0)
            off_rows.append(
                dict(
                    seed=seed,
                    arm=arm,
                    bench=bname,
                    r2=r2,
                    clip_frac=cf_tot,
                    clip_frac_O=cf_O,
                    clip_frac_L=cf_L,
                )
            )

            # EN6 + F1 component & sub-component decomposition
            for cname in ("osc", "slow", "nl_cross", "even_fast", "odd_fast", "cross_A_q"):
                r2_c = ridge_r2(S, comps[cname], lam=1.0)
                f1_rows.append(
                    dict(seed=seed, arm=arm, bench=bname, component=cname, r2=r2_c)
                )

            # F2 ridge & feature-scale sensitivity on E1 + E2
            if b_idx < 2:
                for vname, lam, zsc in [
                    ("lam_0.01", 0.01, False),
                    ("lam_0.1", 0.1, False),
                    ("lam_1.0", 1.0, False),
                    ("lam_10.0", 10.0, False),
                    ("zscore_lam_1.0", 1.0, True),
                ]:
                    r2_v = ridge_r2(S, y, lam=lam, zscore=zsc)
                    f2_rows.append(
                        dict(seed=seed, arm=arm, bench=bname, variant=vname, r2=r2_v)
                    )

        # Online O1, O2 (fixed_kalman primary + cont_nlms F3)
        for offset, bname in enumerate(ONLINE_BENCHES):
            u_obs, y, _ = benches[3 + offset]
            S, cf_tot, cf_O, cf_L = run_substrate(arm, W, w_in, b_base, u_obs, op, g)
            k_eq, k_b0, k_b1 = run_fixed_kalman(S, y, q_star)
            n_eq, n_b0, n_b1 = run_cont_nlms(S, y, mu_star)
            on_rows.append(
                dict(
                    seed=seed,
                    arm=arm,
                    bench=bname,
                    readout="fixed_kalman",
                    eq_r2=k_eq,
                    blk0_r2=k_b0,
                    blk1_r2=k_b1,
                    clip_frac=cf_tot,
                    clip_frac_O=cf_O,
                    clip_frac_L=cf_L,
                )
            )
            on_rows.append(
                dict(
                    seed=seed,
                    arm=arm,
                    bench=bname,
                    readout="cont_nlms",
                    eq_r2=n_eq,
                    blk0_r2=n_b0,
                    blk1_r2=n_b1,
                    clip_frac=cf_tot,
                    clip_frac_O=cf_O,
                    clip_frac_L=cf_L,
                )
            )

    return seed, off_rows, on_rows, f1_rows, f2_rows


def write_csv(path, rows):
    assert rows, f"Empty rows for {path}"
    fieldnames = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def main():
    os.makedirs(RES, exist_ok=True)
    t0 = time.time()

    inv = verify_seed_16101_invariants()
    print(
        f"[PF-J24] Seed 16101 invariants VERIFIED: offdiag=640 all arms, "
        f"rho_c={inv['rho_W_coupled']:.12f}, rho_u_blocks={[round(x, 12) for x in inv['rho_W_uncoupled_blocks']]}, "
        f"cross_u={inv['w_uncoupled_cross_max']}, E1 combined_y_var={inv['component_stds_and_combined_var']['E1_multiregime_white']['combined_y_var']:.4f}",
        flush=True,
    )

    n_workers = min(len(TEST_SEEDS), max(1, os.cpu_count() or 4))

    # --- Calibration Part A (E1 + E2 on 16101..16110) ---
    print(f"[PF-J24] Calibration Part A ({len(CAL_SEEDS)} seeds, 72 evals/arm) across {n_workers} workers...", flush=True)
    partA_by_seed = {}
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        for seed, out in ex.map(eval_cal_seed_partA, CAL_SEEDS):
            partA_by_seed[seed] = out

    cal = {}
    for arm in ARMS:
        cands = get_arm_grid(arm)
        mat_scores = np.stack([partA_by_seed[s][arm][0] for s in CAL_SEEDS], axis=0)
        mat_clips = np.stack([partA_by_seed[s][arm][1] for s in CAL_SEEDS], axis=0)
        mean_scores = np.mean(mat_scores, axis=0)
        mean_clips = np.mean(mat_clips, axis=0)

        feas_idx = [i for i in range(len(cands)) if mean_clips[i] <= 0.01]
        cal_feasible = len(feas_idx) > 0
        pool_idx = feas_idx if cal_feasible else list(range(len(cands)))

        # Strict > so first-encountered wins exact float64 ties
        best_i = pool_idx[0]
        best_val = float(mean_scores[best_i])
        for i in pool_idx[1:]:
            if float(mean_scores[i]) > best_val:
                best_i = i
                best_val = float(mean_scores[i])

        op_star, g_star = cands[best_i]
        cal[arm] = dict(
            op_star=list(op_star),
            g_star=float(g_star),
            cal_e1e2_r2=best_val,
            cal_e1e2_clip_frac=float(mean_clips[best_i]),
            cal_feasible=cal_feasible,
            n_feasible_points=len(feas_idx),
            g_edge=bool(g_star in (G_GRID[0], G_GRID[-1])),
        )
        print(
            f"  Part A {arm:16s}: op*={op_star}, g*={g_star:.2f} (edge={cal[arm]['g_edge']}), "
            f"E1+E2={best_val:.4f}, clip={mean_clips[best_i]:.5f} ({len(feas_idx)}/72 feas)",
            flush=True,
        )

    # --- Calibration Part B (O1 + O2 on 16101..16110 at frozen (op*, g*)) ---
    print(f"[PF-J24] Calibration Part B (O1 + O2 online q & mu)...", flush=True)
    partB_by_seed = {}
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        for seed, out in ex.map(eval_cal_seed_partB, [(s, cal) for s in CAL_SEEDS]):
            partB_by_seed[seed] = out

    for arm in ARMS:
        q_means = np.mean(np.stack([partB_by_seed[s][arm][0] for s in CAL_SEEDS], axis=0), axis=0)
        mu_means = np.mean(np.stack([partB_by_seed[s][arm][1] for s in CAL_SEEDS], axis=0), axis=0)

        best_qi = 0
        for i in range(1, len(Q_ONLINE)):
            if float(q_means[i]) > float(q_means[best_qi]):
                best_qi = i
        best_mi = 0
        for i in range(1, len(MU_ONLINE)):
            if float(mu_means[i]) > float(mu_means[best_mi]):
                best_mi = i

        q_star = Q_ONLINE[best_qi]
        mu_star = MU_ONLINE[best_mi]
        cal[arm].update(
            q_star=float(q_star),
            cal_o1o2_kal_eq=float(q_means[best_qi]),
            q_edge=bool(q_star in (Q_ONLINE[0], Q_ONLINE[-1])),
            mu_star=float(mu_star),
            cal_o1o2_nlms_eq=float(mu_means[best_mi]),
            mu_edge=bool(mu_star in (MU_ONLINE[0], MU_ONLINE[-1])),
        )
        print(
            f"  Part B {arm:16s}: q*={q_star:g} (edge={cal[arm]['q_edge']}, O1+O2={q_means[best_qi]:.4f}) | "
            f"mu*={mu_star:g} (edge={cal[arm]['mu_edge']}, O1+O2={mu_means[best_mi]:.4f})",
            flush=True,
        )

    with open(os.path.join(RES, "calibration.json"), "w") as f:
        json.dump(
            dict(
                protocol_commit=PROTOCOL_COMMIT,
                cal_seeds=[CAL_SEEDS[0], CAL_SEEDS[-1]],
                evals_per_arm=dict(part_a=72, part_b_kalman=5, part_b_nlms=5, total=82),
                arms=cal,
            ),
            f,
            indent=2,
        )

    # --- Confirmatory Test Sweep (16201..16240, run once) ---
    print(f"[PF-J24] Running confirmatory sweep ({len(TEST_SEEDS)} seeds: 16201..16240)...", flush=True)
    test_by_seed = {}
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        for seed, off_r, on_r, f1_r, f2_r in ex.map(run_test_seed, [(s, cal) for s in TEST_SEEDS]):
            test_by_seed[seed] = (off_r, on_r, f1_r, f2_r)
            if len(test_by_seed) % 10 == 0 or len(test_by_seed) == len(TEST_SEEDS):
                print(
                    f"  completed {len(test_by_seed)}/{len(TEST_SEEDS)} test seeds ({time.time() - t0:.1f}s)",
                    flush=True,
                )

    all_off, all_on, all_f1, all_f2 = [], [], [], []
    for s in TEST_SEEDS:
        off_r, on_r, f1_r, f2_r = test_by_seed[s]
        all_off.extend(off_r)
        all_on.extend(on_r)
        all_f1.extend(f1_r)
        all_f2.extend(f2_r)

    write_csv(os.path.join(RES, "offline_trials.csv"), all_off)
    write_csv(os.path.join(RES, "online_trials.csv"), all_on)
    write_csv(os.path.join(RES, "f1_component_trials.csv"), all_f1)
    write_csv(os.path.join(RES, "f2_ridge_sensitivity_trials.csv"), all_f2)

    wall_s = time.time() - t0
    rng_min = STREAM_BASE + CAL_SEEDS[0] * 37 + 1
    rng_max = STREAM_BASE + TEST_SEEDS[-1] * 37 + 100 + 4 * 131  # 2,411,504 (Dove Note 2)
    run_info = dict(
        study="PF-J24",
        protocol_commit=PROTOCOL_COMMIT,
        protocol_blob=PROTOCOL_BLOB,
        stream_base=STREAM_BASE,
        rng_id_range=[rng_min, rng_max],
        cal_seeds=[CAL_SEEDS[0], CAL_SEEDS[-1]],
        test_seeds=[TEST_SEEDS[0], TEST_SEEDS[-1]],
        n_test_seeds=len(TEST_SEEDS),
        n_workers=n_workers,
        wall_s=round(wall_s, 2),
        row_counts=dict(
            offline_trials=len(all_off),
            online_trials=len(all_on),
            f1_component_trials=len(all_f1),
            f2_ridge_sensitivity_trials=len(all_f2),
        ),
        invariants_seed_16101=inv,
        dove_nonblocking_notes_applied=[
            "Note 1: unit-variance check on the 3 standardized components (not re-standardizing combined y)",
            "Note 2: exact RNG upper bound recorded as 2,411,504 (protocol typo was 2,411,648)",
            "Note 3: 0.315 and 0.585 sit ~0.002 rad/step off exact OMEGA_10 midpoints (>= 0.0317 clear)",
            "Note 4: online O1/O2 block R^2 computed over all 1,000 samples per block",
            "Note 5: F2 z-score ridge uses max(sd, 1e-12) guard",
        ],
        deviations=[],
    )
    with open(os.path.join(RES, "run_info.json"), "w") as f:
        json.dump(run_info, f, indent=2)

    print(
        f"[PF-J24] DONE in {wall_s:.2f}s — rows: off={len(all_off)}, on={len(all_on)}, "
        f"f1={len(all_f1)}, f2={len(all_f2)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
