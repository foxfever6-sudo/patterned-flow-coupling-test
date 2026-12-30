"""PF-J23: Coupling-Transition Hysteresis Retest (Dense Non-Aliased Grid, Low-Drive Positive Control & O(1) Same-Basin Null).

Implements frozen pre-code GO protocol f37282e38ab400cf5eeee78417186c71c7e63ef4
(pf-j23-hysteresis-retest/PROTOCOL.md blob d248fe197aaac2b9e032cb0b9c645157f944e8ed)
verbatim with zero hyperparameter tuning and zero deviations.
"""
import csv
import json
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

PROTOCOL_COMMIT = "f37282e38ab400cf5eeee78417186c71c7e63ef4"
PROTOCOL_BLOB = "d248fe197aaac2b9e032cb0b9c645157f944e8ed"

N = 80
K_IN = 8
N_UNDIR_EDGES = 320
STREAM_BASE = 1710000
INVARIANT_SEED = 15101
TEST_SEEDS = list(range(15201, 15241))

A_PRIMARY = 0.50
WS_PRIMARY = 0.05
LAM_RIDGE = 0.05
THETA_SIGMOID = 0.75

G_GRID = np.array(
    [
        0.20, 0.50, 0.75,
        0.90, 0.95, 1.00, 1.05,
        1.15, 1.30, 1.45, 1.55, 1.65, 1.75, 1.85, 1.95, 2.10, 2.30, 2.60, 3.00,
    ],
    dtype=float,
)
K_G = len(G_GRID)
assert K_G == 19
G_SPAN = float(G_GRID[-1] - G_GRID[0])
DG = np.diff(G_GRID)

L_DWELL_GRID = [50, 200, 1000]
L_WASH_INIT = 200
L_PRE_STATIC = 200
L_DWELL_MAX = 1000
L_PREFIX = 20
L_SCORED = 600
L_EVAL = L_PREFIX + L_SCORED  # 620

ARMS = ["tanh_asym", "linear_ssm", "tanh_sym", "sigmoid_pos_sym"]
BENCHES = ["H_lin", "H_nl"]

D2_CONFIGS = [
    ("a1.0_ws0.05", 1.00, 0.05),
    ("a0.5_ws0.10", 0.50, 0.10),
    ("a0.5_ws0.20", 0.50, 0.20),
]

UPPER_PAIRS = [(i, j) for i in range(N) for j in range(i + 1, N)]
assert len(UPPER_PAIRS) == 3160

RIDGE_REG = LAM_RIDGE * np.eye(N, dtype=float)
DIAG_IDX = np.diag_indices(N)


def build_seed_matrices(seed):
    """Exact deterministic per-seed matrix & vector generation (PROTOCOL.md Section 1)."""
    # 1. Shared w_in
    rng_in = np.random.default_rng(STREAM_BASE + seed * 37 + 1)
    w_in = rng_in.standard_normal(N)

    # 2. Asymmetric directed sparse W_asym (shared by tanh_asym & linear_ssm)
    rng_a = np.random.default_rng(STREAM_BASE + seed * 37 + 2)
    while True:
        W = np.zeros((N, N), dtype=float)
        for i in range(N):
            pool = [j for j in range(N) if j != i]
            src = rng_a.choice(pool, size=K_IN, replace=False)
            vals = rng_a.standard_normal(K_IN)
            W[i, src] = vals
        rho = float(np.max(np.abs(np.linalg.eigvals(W))))
        if rho >= 1e-8:
            W_asym = W / rho
            break

    # 3. Symmetric undirected sparse W_sym & W_pos_sym (Arms 3 & 4)
    rng_s = np.random.default_rng(STREAM_BASE + seed * 37 + 3)
    while True:
        e_idx = rng_s.choice(len(UPPER_PAIRS), size=N_UNDIR_EDGES, replace=False)
        vals = rng_s.standard_normal(N_UNDIR_EDGES)
        W_s = np.zeros((N, N), dtype=float)
        W_p = np.zeros((N, N), dtype=float)
        for m in range(N_UNDIR_EDGES):
            i, j = UPPER_PAIRS[int(e_idx[m])]
            val = float(vals[m])
            W_s[i, j] = val
            W_s[j, i] = val
            aval = abs(val)
            W_p[i, j] = aval
            W_p[j, i] = aval
        rho_s = float(np.max(np.abs(np.linalg.eigvalsh(W_s))))
        rho_p = float(np.max(np.abs(np.linalg.eigvalsh(W_p))))
        if rho_s >= 1e-8 and rho_p >= 1e-8:
            W_sym = W_s / rho_s
            W_pos_sym = W_p / rho_p
            break

    return w_in, W_asym, W_sym, W_pos_sym


def gen_series(rng, length, is_ar1):
    """Exact stream generator (PROTOCOL.md Section 3)."""
    if not is_ar1:
        return rng.standard_normal(length)
    e = rng.standard_normal(length + 50)
    x = np.empty(length + 50, dtype=float)
    x[0] = e[0]
    for t in range(1, length + 50):
        x[t] = 0.6 * x[t - 1] + 0.8 * e[t]
    return x[50:]


def zscore_ddof0(v):
    sd = max(float(np.std(v, ddof=0)), 1e-12)
    return (v - float(np.mean(v))) / sd


def build_benchmark_streams(seed, bench_idx):
    """Exact stream draw order and odd-parity targets (PROTOCOL.md Section 3)."""
    is_ar1 = bench_idx == 1
    rng_stream = np.random.default_rng(STREAM_BASE + seed * 37 + 100 + bench_idx * 131)

    u_wash_init = gen_series(rng_stream, L_WASH_INIT, is_ar1)
    u_eval = np.stack([gen_series(rng_stream, L_EVAL, is_ar1) for _ in range(K_G)], axis=0)      # (19, 620)
    u_dwell = np.stack([gen_series(rng_stream, L_DWELL_MAX, is_ar1) for _ in range(K_G)], axis=0)  # (19, 1000)
    u_pre_a = np.stack([gen_series(rng_stream, L_PRE_STATIC, is_ar1) for _ in range(K_G)], axis=0)  # (19, 200)
    u_pre_b = np.stack([gen_series(rng_stream, L_PRE_STATIC, is_ar1) for _ in range(K_G)], axis=0)  # (19, 200)

    idx = np.arange(L_PREFIX, L_EVAL)
    y_eval = np.empty((K_G, L_SCORED), dtype=float)
    for k in range(K_G):
        u = u_eval[k]
        if bench_idx == 0:
            y_raw = 0.50 * u[idx - 3] + 0.35 * u[idx - 6] - 0.25 * u[idx - 10]
        else:
            y_raw = 0.60 * u[idx - 4] + 0.40 * np.tanh(
                2.0 * u[idx - 2] * u[idx - 4] * u[idx - 7]
            )
        y_eval[k] = zscore_ddof0(y_raw)

    return u_wash_init, u_eval, u_dwell, u_pre_a, u_pre_b, y_eval


def r2_scalar(yhat, y):
    ss_res = float(np.mean((y - yhat) ** 2))
    ss_tot = max(float(np.mean((y - float(np.mean(y))) ** 2)), 1e-12)
    return 1.0 - ss_res / ss_tot


def ridge_r2(H_600, y_600):
    """Memoryless within-plateau offline ridge (lam=0.05, train 0..299, gap 300..349, test 350..599)."""
    H_tr = H_600[:300]
    H_te = H_600[350:]
    y_tr = y_600[:300]
    y_te = y_600[350:]
    mu_tr = np.mean(H_tr, axis=0, keepdims=True)
    X_tr = H_tr - mu_tr
    X_te = H_te - mu_tr
    w = np.linalg.solve(X_tr.T @ X_tr + RIDGE_REG, X_tr.T @ y_tr)
    yhat = X_te @ w
    return r2_scalar(yhat, y_te)


def trapz_norm(v):
    v = np.asarray(v, dtype=float)
    return float(np.sum(0.5 * (v[:-1] + v[1:]) * DG) / G_SPAN)


def step_sequence_1d(h, W, win_vec, u_seq, g, a, arm, record_eval=False):
    """Run scalar-driven reservoir steps on a single 1D state vector h."""
    one_m_a = 1.0 - a
    gW = g * W
    is_tanh = arm in ("tanh_asym", "tanh_sym")
    is_lin = arm == "linear_ssm"

    if not record_eval:
        if is_tanh:
            for u_t in u_seq:
                h = one_m_a * h + a * np.tanh(gW @ h + win_vec * u_t)
        elif is_lin:
            for u_t in u_seq:
                h = one_m_a * h + a * np.clip(gW @ h + win_vec * u_t, -10.0, 10.0)
        else:
            for u_t in u_seq:
                pre = gW @ h + win_vec * u_t
                h = one_m_a * h + a * (0.5 * (1.0 + np.tanh(2.0 * (pre - THETA_SIGMOID))))
        return h

    H_scored = np.empty((L_SCORED, N), dtype=float)
    clip_count = 0

    if is_tanh:
        for t, u_t in enumerate(u_seq):
            h = one_m_a * h + a * np.tanh(gW @ h + win_vec * u_t)
            if t >= L_PREFIX:
                H_scored[t - L_PREFIX] = h
    elif is_lin:
        for t, u_t in enumerate(u_seq):
            pre = gW @ h + win_vec * u_t
            if t >= L_PREFIX:
                clip_count += int(np.sum(np.abs(pre) > 10.0))
            h = one_m_a * h + a * np.clip(pre, -10.0, 10.0)
            if t >= L_PREFIX:
                H_scored[t - L_PREFIX] = h
    else:
        for t, u_t in enumerate(u_seq):
            pre = gW @ h + win_vec * u_t
            h = one_m_a * h + a * (0.5 * (1.0 + np.tanh(2.0 * (pre - THETA_SIGMOID))))
            if t >= L_PREFIX:
                H_scored[t - L_PREFIX] = h

    clip_frac = float(clip_count) / float(L_SCORED * N) if is_lin else 0.0
    return h, H_scored, clip_frac


def step_static_batch(H, W, win_col, u_mat, g_row, a, arm, record_eval=False):
    """Vectorized execution of all K_G=19 independent static plateaus simultaneously.

    H: (80, B), u_mat: (B, T_steps), g_row: (1, B), win_col: (80, 1).
    """
    one_m_a = 1.0 - a
    is_tanh = arm in ("tanh_asym", "tanh_sym")
    is_lin = arm == "linear_ssm"
    T_steps = u_mat.shape[1]

    if not record_eval:
        if is_tanh:
            for t in range(T_steps):
                pre = (W @ H) * g_row + win_col * u_mat[:, t]
                H = one_m_a * H + a * np.tanh(pre)
        elif is_lin:
            for t in range(T_steps):
                pre = (W @ H) * g_row + win_col * u_mat[:, t]
                H = one_m_a * H + a * np.clip(pre, -10.0, 10.0)
        else:
            for t in range(T_steps):
                pre = (W @ H) * g_row + win_col * u_mat[:, t]
                H = one_m_a * H + a * (0.5 * (1.0 + np.tanh(2.0 * (pre - THETA_SIGMOID))))
        return H

    B = H.shape[1]
    H_scored = np.empty((B, L_SCORED, N), dtype=float)
    clip_counts = np.zeros(B, dtype=np.int64)

    if is_tanh:
        for t in range(T_steps):
            pre = (W @ H) * g_row + win_col * u_mat[:, t]
            H = one_m_a * H + a * np.tanh(pre)
            if t >= L_PREFIX:
                H_scored[:, t - L_PREFIX, :] = H.T
    elif is_lin:
        for t in range(T_steps):
            pre = (W @ H) * g_row + win_col * u_mat[:, t]
            if t >= L_PREFIX:
                clip_counts += np.sum(np.abs(pre) > 10.0, axis=0)
            H = one_m_a * H + a * np.clip(pre, -10.0, 10.0)
            if t >= L_PREFIX:
                H_scored[:, t - L_PREFIX, :] = H.T
    else:
        for t in range(T_steps):
            pre = (W @ H) * g_row + win_col * u_mat[:, t]
            H = one_m_a * H + a * (0.5 * (1.0 + np.tanh(2.0 * (pre - THETA_SIGMOID))))
            if t >= L_PREFIX:
                H_scored[:, t - L_PREFIX, :] = H.T

    clip_frac = clip_counts.astype(float) / float(L_SCORED * N) if is_lin else np.zeros(B, dtype=float)
    return H, H_scored, clip_frac


def precompute_static_pre200(W, win_vec, u_pre_a, u_pre_b, a, arm):
    """Run the 200-step independent pre-washout for STATIC_A and STATIC_B across all 19 plateaus."""
    win_col = win_vec[:, None]
    g_row_2 = np.concatenate([G_GRID, G_GRID])[None, :]           # (1, 38)
    u_pre_2 = np.concatenate([u_pre_a, u_pre_b], axis=0)          # (38, 200)
    H0 = np.zeros((N, 2 * K_G), dtype=float)
    H_pre200 = step_static_batch(H0, W, win_col, u_pre_2, g_row_2, a, arm, record_eval=False)
    return H_pre200


def run_static_null_for_dwell(H_pre200, W, win_vec, u_dwell, u_eval, y_eval, a, arm, l_dwell):
    """Run matched-dwell STATIC_A and STATIC_B from H_pre200, recording exact pre-eval D_null_init."""
    win_col = win_vec[:, None]
    g_row_2 = np.concatenate([G_GRID, G_GRID])[None, :]
    start_idx = L_DWELL_MAX - l_dwell
    u_d_2 = np.concatenate([u_dwell[:, start_idx:], u_dwell[:, start_idx:]], axis=0)
    u_e_2 = np.concatenate([u_eval, u_eval], axis=0)

    # 1. Shared L_dwell settling steps
    H_post_dwell = step_static_batch(
        H_pre200.copy(), W, win_col, u_d_2, g_row_2, a, arm, record_eval=False
    )

    # Exact pre-evaluation D_null_init: immediately after u_d, strictly BEFORE t_local = 0 of u_eval
    H_A_pre = H_post_dwell[:, :K_G]
    H_B_pre = H_post_dwell[:, K_G:]
    d_null_init = np.sqrt(np.mean((H_B_pre - H_A_pre) ** 2, axis=0))

    # 2. Shared 620-step evaluation window
    _, H_scored_2, clip_2 = step_static_batch(
        H_post_dwell, W, win_col, u_e_2, g_row_2, a, arm, record_eval=True
    )
    H_A_all = H_scored_2[:K_G]
    H_B_all = H_scored_2[K_G:]
    clip_static_a = clip_2[:K_G]

    m_static_a = np.empty(K_G, dtype=float)
    m_static_b = np.empty(K_G, dtype=float)
    n_norm = np.empty(K_G, dtype=float)
    d_null = np.empty(K_G, dtype=float)
    r2_static_a = np.empty(K_G, dtype=float)
    r2_static_b = np.empty(K_G, dtype=float)
    n_r2 = np.empty(K_G, dtype=float)

    for k in range(K_G):
        Ha = H_A_all[k]
        Hb = H_B_all[k]
        ma = float(np.sqrt(np.mean(Ha ** 2)))
        mb = float(np.sqrt(np.mean(Hb ** 2)))
        r2a = ridge_r2(Ha, y_eval[k])
        r2b = ridge_r2(Hb, y_eval[k])
        m_static_a[k] = ma
        m_static_b[k] = mb
        n_norm[k] = abs(mb - ma)
        d_null[k] = float(np.sqrt(np.mean((Hb - Ha) ** 2)))
        r2_static_a[k] = r2a
        r2_static_b[k] = r2b
        n_r2[k] = abs(r2b - r2a)

    return dict(
        m_static_a=m_static_a,
        m_static_b=m_static_b,
        n_norm=n_norm,
        d_null=d_null,
        d_null_init=d_null_init,
        r2_static_a=r2_static_a,
        r2_static_b=r2_static_b,
        n_r2=n_r2,
        clip_static_a=clip_static_a,
    )


def run_updown_loop(W, win_vec, u_wash_init, u_dwell, u_eval, y_eval, a, arm, l_dwell):
    """Run unbroken UP (k=0..18) -> DOWN (k=18..0) shared-dwell loop."""
    h = np.zeros(N, dtype=float)
    h = step_sequence_1d(h, W, win_vec, u_wash_init, float(G_GRID[0]), a, arm, record_eval=False)

    H_up_list = [None] * K_G
    m_up = np.empty(K_G, dtype=float)
    r2_up = np.empty(K_G, dtype=float)
    clip_up = np.empty(K_G, dtype=float)

    start_idx = L_DWELL_MAX - l_dwell

    for k in range(K_G):
        g = float(G_GRID[k])
        h = step_sequence_1d(h, W, win_vec, u_dwell[k, start_idx:], g, a, arm, record_eval=False)
        h, H_u, cl_u = step_sequence_1d(h, W, win_vec, u_eval[k], g, a, arm, record_eval=True)
        H_up_list[k] = H_u
        m_up[k] = float(np.sqrt(np.mean(H_u ** 2)))
        r2_up[k] = ridge_r2(H_u, y_eval[k])
        clip_up[k] = cl_u

    m_down = np.empty(K_G, dtype=float)
    r2_down = np.empty(K_G, dtype=float)
    clip_down = np.empty(K_G, dtype=float)
    d_traj = np.empty(K_G, dtype=float)

    for k in range(K_G - 1, -1, -1):
        g = float(G_GRID[k])
        h = step_sequence_1d(h, W, win_vec, u_dwell[k, start_idx:], g, a, arm, record_eval=False)
        h, H_d, cl_d = step_sequence_1d(h, W, win_vec, u_eval[k], g, a, arm, record_eval=True)
        m_down[k] = float(np.sqrt(np.mean(H_d ** 2)))
        r2_down[k] = ridge_r2(H_d, y_eval[k])
        clip_down[k] = cl_d
        d_traj[k] = float(np.sqrt(np.mean((H_d - H_up_list[k]) ** 2)))

    return dict(
        m_up=m_up,
        m_down=m_down,
        r2_up=r2_up,
        r2_down=r2_down,
        clip_up=clip_up,
        clip_down=clip_down,
        d_traj=d_traj,
    )


def run_d4_online_kalman(W, win_vec, u_wash_init, u_dwell, u_eval, y_eval, arm):
    """Firewalled D4: continuous fixed_kalman (q=1e-3, unscaled R3 note) on H_lin L_dwell=200."""
    a = A_PRIMARY
    one_m_a = 1.0 - a
    is_tanh = arm in ("tanh_asym", "tanh_sym")
    is_lin = arm == "linear_ssm"

    h = np.zeros(N, dtype=float)
    m = np.zeros(N, dtype=float)
    w = np.zeros(N, dtype=float)
    P = np.eye(N, dtype=float)
    q = 1e-3

    def advance_ewma(u_seq, g):
        nonlocal h, m
        gW = g * W
        if is_tanh:
            for u_t in u_seq:
                h = one_m_a * h + a * np.tanh(gW @ h + win_vec * u_t)
                m = 0.99 * m + 0.01 * h
        elif is_lin:
            for u_t in u_seq:
                h = one_m_a * h + a * np.clip(gW @ h + win_vec * u_t, -10.0, 10.0)
                m = 0.99 * m + 0.01 * h
        else:
            for u_t in u_seq:
                pre = gW @ h + win_vec * u_t
                h = one_m_a * h + a * (0.5 * (1.0 + np.tanh(2.0 * (pre - THETA_SIGMOID))))
                m = 0.99 * m + 0.01 * h

    def run_eval_kalman(u_seq, y_seq, g):
        nonlocal h, m, w, P
        gW = g * W
        yhat = np.empty(L_SCORED, dtype=float)
        for t, u_t in enumerate(u_seq):
            pre = gW @ h + win_vec * u_t
            if is_tanh:
                fpre = np.tanh(pre)
            elif is_lin:
                fpre = np.clip(pre, -10.0, 10.0)
            else:
                fpre = 0.5 * (1.0 + np.tanh(2.0 * (pre - THETA_SIGMOID)))
            h = one_m_a * h + a * fpre
            m = 0.99 * m + 0.01 * h
            if t >= L_PREFIX:
                j = t - L_PREFIX
                x = h - m
                yh = float(x @ w)
                yhat[j] = yh
                e = float(y_seq[j]) - yh
                P[DIAG_IDX] += q
                Px = P @ x
                gain = Px / (1.0 + float(x @ Px))
                w += gain * e
                P -= np.outer(gain, Px)
        return r2_scalar(yhat, y_seq), r2_scalar(yhat[350:], y_seq[350:])

    advance_ewma(u_wash_init, float(G_GRID[0]))

    r2_600_up = np.empty(K_G, dtype=float)
    r2_250_up = np.empty(K_G, dtype=float)
    r2_600_dn = np.empty(K_G, dtype=float)
    r2_250_dn = np.empty(K_G, dtype=float)

    start_idx = L_DWELL_MAX - 200  # 800

    for k in range(K_G):
        g = float(G_GRID[k])
        advance_ewma(u_dwell[k, start_idx:], g)
        r600, r250 = run_eval_kalman(u_eval[k], y_eval[k], g)
        r2_600_up[k] = r600
        r2_250_up[k] = r250

    for k in range(K_G - 1, -1, -1):
        g = float(G_GRID[k])
        advance_ewma(u_dwell[k, start_idx:], g)
        r600, r250 = run_eval_kalman(u_eval[k], y_eval[k], g)
        r2_600_dn[k] = r600
        r2_250_dn[k] = r250

    return r2_600_up, r2_600_dn, r2_250_up, r2_250_dn


def summarize_loop(st, ud):
    """Compute exact trapezoidal loop integrals (PROTOCOL.md Section 4)."""
    delta_norm = ud["m_down"] - ud["m_up"]
    delta_r2 = ud["r2_down"] - ud["r2_up"]

    a_norm = trapz_norm(np.abs(delta_norm))
    a_norm_null = trapz_norm(st["n_norm"])
    e_norm = a_norm - a_norm_null
    s_norm = trapz_norm(delta_norm)

    a_dtraj = trapz_norm(ud["d_traj"])
    a_dnull = trapz_norm(st["d_null"])
    e_traj = a_dtraj - a_dnull

    a_r2 = trapz_norm(np.abs(delta_r2))
    a_r2_null = trapz_norm(st["n_r2"])
    e_r2 = a_r2 - a_r2_null

    return dict(
        delta_norm=delta_norm,
        delta_r2=delta_r2,
        a_norm=a_norm,
        a_norm_null=a_norm_null,
        e_norm=e_norm,
        s_norm=s_norm,
        a_dtraj=a_dtraj,
        a_dnull=a_dnull,
        e_traj=e_traj,
        a_r2=a_r2,
        a_r2_null=a_r2_null,
        e_r2=e_r2,
        mean_d_null_init=float(np.mean(st["d_null_init"])),
    )


def verify_seed_15101_invariants():
    """Verify exact structural, symmetry, spectral, and odd-parity invariants on seed 15101."""
    w_in, W_asym, W_sym, W_pos_sym = build_seed_matrices(INVARIANT_SEED)

    assert w_in.shape == (N,) and np.all(np.isfinite(w_in))

    for name, W in [("W_asym", W_asym), ("W_sym", W_sym), ("W_pos_sym", W_pos_sym)]:
        assert int(np.count_nonzero(W)) == 640, f"{name} nnz != 640"
        assert float(np.max(np.abs(np.diag(W)))) == 0.0, f"{name} diag != 0"
        rho = float(np.max(np.abs(np.linalg.eigvals(W))))
        assert abs(rho - 1.0) < 1e-10, f"{name} rho={rho} != 1.0"

    assert np.all(np.count_nonzero(W_asym, axis=1) == K_IN)
    assert float(np.max(np.abs(W_sym - W_sym.T))) == 0.0
    assert float(np.max(np.abs(W_pos_sym - W_pos_sym.T))) == 0.0
    assert float(np.min(W_pos_sym)) >= 0.0
    lam_max_pos = float(np.max(np.linalg.eigvalsh(W_pos_sym)))
    assert abs(lam_max_pos - 1.0) < 1e-10

    # Verify exact odd parity of H_nl target & unit variance (ddof=0) on seed 15101
    _, u_eval_lin, _, _, _, y_eval_lin = build_benchmark_streams(INVARIANT_SEED, 0)
    _, u_eval_nl, _, _, _, y_eval_nl = build_benchmark_streams(INVARIANT_SEED, 1)
    idx = np.arange(L_PREFIX, L_EVAL)
    u_neg = -u_eval_nl[0]
    y_neg = zscore_ddof0(
        0.60 * u_neg[idx - 4]
        + 0.40 * np.tanh(2.0 * u_neg[idx - 2] * u_neg[idx - 4] * u_neg[idx - 7])
    )
    odd_parity_err = float(np.max(np.abs(y_neg + y_eval_nl[0])))
    assert odd_parity_err < 1e-14, f"H_nl odd parity error: {odd_parity_err}"

    assert abs(float(np.std(y_eval_lin[0], ddof=0)) - 1.0) < 1e-12
    assert abs(float(np.std(y_eval_nl[0], ddof=0)) - 1.0) < 1e-12

    return dict(
        seed=INVARIANT_SEED,
        nnz_W_asym=int(np.count_nonzero(W_asym)),
        nnz_W_sym=int(np.count_nonzero(W_sym)),
        nnz_W_pos_sym=int(np.count_nonzero(W_pos_sym)),
        diag_max=0.0,
        rho_W_asym=float(np.max(np.abs(np.linalg.eigvals(W_asym)))),
        rho_W_sym=float(np.max(np.abs(np.linalg.eigvalsh(W_sym)))),
        lambda_max_W_pos_sym=lam_max_pos,
        w_sym_asym_diff=float(np.max(np.abs(W_sym - W_sym.T))),
        w_pos_min=float(np.min(W_pos_sym)),
        h_nl_odd_parity_max_err=odd_parity_err,
    )


def run_single_seed(seed):
    """Run all primary, D1, D2, and D4 evaluations for one confirmatory test seed."""
    w_in, W_asym, W_sym, W_pos_sym = build_seed_matrices(seed)
    arm_W = {
        "tanh_asym": W_asym,
        "linear_ssm": W_asym,
        "tanh_sym": W_sym,
        "sigmoid_pos_sym": W_pos_sym,
    }

    streams = [build_benchmark_streams(seed, b_idx) for b_idx in range(len(BENCHES))]

    plateau_rows = []
    loop_rows = []
    d2_rows = []
    d4_rows = []

    win_vec_primary = WS_PRIMARY * w_in
    ridge_hlin_200 = {}

    for arm in ARMS:
        W = arm_W[arm]
        for b_idx, bench in enumerate(BENCHES):
            u_wash_init, u_eval, u_dwell, u_pre_a, u_pre_b, y_eval = streams[b_idx]
            H_pre200 = precompute_static_pre200(
                W, win_vec_primary, u_pre_a, u_pre_b, A_PRIMARY, arm
            )
            for l_dwell in L_DWELL_GRID:
                st = run_static_null_for_dwell(
                    H_pre200, W, win_vec_primary, u_dwell, u_eval, y_eval, A_PRIMARY, arm, l_dwell
                )
                ud = run_updown_loop(
                    W,
                    win_vec_primary,
                    u_wash_init,
                    u_dwell,
                    u_eval,
                    y_eval,
                    A_PRIMARY,
                    arm,
                    l_dwell,
                )
                if bench == "H_lin" and l_dwell == 200:
                    ridge_hlin_200[arm] = (ud["r2_up"].copy(), ud["r2_down"].copy())

                lp = summarize_loop(st, ud)
                loop_rows.append(
                    dict(
                        seed=seed,
                        arm=arm,
                        bench=bench,
                        l_dwell=l_dwell,
                        a_norm=lp["a_norm"],
                        a_norm_null=lp["a_norm_null"],
                        e_norm=lp["e_norm"],
                        s_norm=lp["s_norm"],
                        a_dtraj=lp["a_dtraj"],
                        a_dnull=lp["a_dnull"],
                        e_traj=lp["e_traj"],
                        a_r2=lp["a_r2"],
                        a_r2_null=lp["a_r2_null"],
                        e_r2=lp["e_r2"],
                        mean_d_null_init=lp["mean_d_null_init"],
                        max_clip_frac_up=float(np.max(ud["clip_up"])),
                        max_clip_frac_down=float(np.max(ud["clip_down"])),
                        max_clip_frac_static_a=float(np.max(st["clip_static_a"])),
                    )
                )

                for k in range(K_G):
                    plateau_rows.append(
                        dict(
                            seed=seed,
                            arm=arm,
                            bench=bench,
                            l_dwell=l_dwell,
                            k=k,
                            g=float(G_GRID[k]),
                            m_up=float(ud["m_up"][k]),
                            m_down=float(ud["m_down"][k]),
                            m_static_a=float(st["m_static_a"][k]),
                            m_static_b=float(st["m_static_b"][k]),
                            delta_norm=float(lp["delta_norm"][k]),
                            n_norm=float(st["n_norm"][k]),
                            d_traj=float(ud["d_traj"][k]),
                            d_null=float(st["d_null"][k]),
                            d_null_init=float(st["d_null_init"][k]),
                            r2_up=float(ud["r2_up"][k]),
                            r2_down=float(ud["r2_down"][k]),
                            r2_static_a=float(st["r2_static_a"][k]),
                            r2_static_b=float(st["r2_static_b"][k]),
                            delta_r2=float(lp["delta_r2"][k]),
                            n_r2=float(st["n_r2"][k]),
                            clip_frac_up=float(ud["clip_up"][k]),
                            clip_frac_down=float(ud["clip_down"][k]),
                            clip_frac_static_a=float(st["clip_static_a"][k]),
                        )
                    )

    # Firewalled D2: leak-rate & input-drive sensitivity on H_lin (L_dwell in {50, 1000})
    u_wash_lin, u_eval_lin, u_dwell_lin, u_pre_a_lin, u_pre_b_lin, y_eval_lin = streams[0]
    for cfg_name, a_cfg, ws_cfg in D2_CONFIGS:
        win_vec_cfg = ws_cfg * w_in
        for arm in ARMS:
            W = arm_W[arm]
            H_pre200_cfg = precompute_static_pre200(
                W, win_vec_cfg, u_pre_a_lin, u_pre_b_lin, a_cfg, arm
            )
            for l_dwell in (50, 1000):
                st_cfg = run_static_null_for_dwell(
                    H_pre200_cfg,
                    W,
                    win_vec_cfg,
                    u_dwell_lin,
                    u_eval_lin,
                    y_eval_lin,
                    a_cfg,
                    arm,
                    l_dwell,
                )
                ud_cfg = run_updown_loop(
                    W,
                    win_vec_cfg,
                    u_wash_lin,
                    u_dwell_lin,
                    u_eval_lin,
                    y_eval_lin,
                    a_cfg,
                    arm,
                    l_dwell,
                )
                lp_cfg = summarize_loop(st_cfg, ud_cfg)
                d2_rows.append(
                    dict(
                        seed=seed,
                        config=cfg_name,
                        a=a_cfg,
                        win_scale=ws_cfg,
                        arm=arm,
                        l_dwell=l_dwell,
                        a_norm=lp_cfg["a_norm"],
                        a_norm_null=lp_cfg["a_norm_null"],
                        e_norm=lp_cfg["e_norm"],
                        s_norm=lp_cfg["s_norm"],
                        a_dtraj=lp_cfg["a_dtraj"],
                        a_dnull=lp_cfg["a_dnull"],
                        e_traj=lp_cfg["e_traj"],
                        a_r2=lp_cfg["a_r2"],
                        a_r2_null=lp_cfg["a_r2_null"],
                        e_r2=lp_cfg["e_r2"],
                        mean_d_null_init=lp_cfg["mean_d_null_init"],
                    )
                )

    # Firewalled D4: online fixed_kalman (q=1e-3) loop separation on H_lin at L_dwell=200
    for arm in ARMS:
        W = arm_W[arm]
        r600_u, r600_d, r250_u, r250_d = run_d4_online_kalman(
            W, win_vec_primary, u_wash_lin, u_dwell_lin, u_eval_lin, y_eval_lin, arm
        )
        rr_u, rr_d = ridge_hlin_200[arm]
        for k in range(K_G):
            d4_rows.append(
                dict(
                    seed=seed,
                    arm=arm,
                    k=k,
                    g=float(G_GRID[k]),
                    r2_kal_600_up=float(r600_u[k]),
                    r2_kal_600_down=float(r600_d[k]),
                    r2_kal_250_up=float(r250_u[k]),
                    r2_kal_250_down=float(r250_d[k]),
                    r2_ridge_up=float(rr_u[k]),
                    r2_ridge_down=float(rr_d[k]),
                )
            )

    return seed, plateau_rows, loop_rows, d2_rows, d4_rows


def write_csv(path, rows):
    assert rows, f"No rows to write for {path}"
    fieldnames = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def main():
    os.makedirs(RES, exist_ok=True)
    t0 = time.time()

    inv = verify_seed_15101_invariants()
    print(
        f"[PF-J23] Seed {INVARIANT_SEED} invariants VERIFIED: "
        f"nnz=640, rho=1.0, W_sym symmetric, W_pos_sym>=0 (lam_max={inv['lambda_max_W_pos_sym']:.12f}), "
        f"H_nl odd_err={inv['h_nl_odd_parity_max_err']:.2e}",
        flush=True,
    )

    n_workers = min(len(TEST_SEEDS), max(1, os.cpu_count() or 4))
    print(
        f"[PF-J23] Running {len(TEST_SEEDS)} fresh test seeds ({TEST_SEEDS[0]}..{TEST_SEEDS[-1]}) "
        f"across {n_workers} workers...",
        flush=True,
    )

    results_by_seed = {}
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        for seed, p_rows, l_rows, d2_rows, d4_rows in ex.map(run_single_seed, TEST_SEEDS):
            results_by_seed[seed] = (p_rows, l_rows, d2_rows, d4_rows)
            if len(results_by_seed) % 10 == 0 or len(results_by_seed) == len(TEST_SEEDS):
                print(
                    f"  completed {len(results_by_seed)}/{len(TEST_SEEDS)} seeds "
                    f"({time.time() - t0:.1f}s)",
                    flush=True,
                )

    all_plateau, all_loop, all_d2, all_d4 = [], [], [], []
    for seed in TEST_SEEDS:
        p_rows, l_rows, d2_rows, d4_rows = results_by_seed[seed]
        all_plateau.extend(p_rows)
        all_loop.extend(l_rows)
        all_d2.extend(d2_rows)
        all_d4.extend(d4_rows)

    write_csv(os.path.join(RES, "plateau_trials.csv"), all_plateau)
    write_csv(os.path.join(RES, "loop_trials.csv"), all_loop)
    write_csv(os.path.join(RES, "d2_sensitivity_trials.csv"), all_d2)
    write_csv(os.path.join(RES, "d4_online_readout_trials.csv"), all_d4)

    wall_s = time.time() - t0
    run_info = dict(
        study="PF-J23",
        protocol_commit=PROTOCOL_COMMIT,
        protocol_blob=PROTOCOL_BLOB,
        stream_base=STREAM_BASE,
        invariant_seed=INVARIANT_SEED,
        test_seeds=[TEST_SEEDS[0], TEST_SEEDS[-1]],
        n_seeds=len(TEST_SEEDS),
        n_workers=n_workers,
        wall_s=round(wall_s, 2),
        row_counts=dict(
            plateau_trials=len(all_plateau),
            loop_trials=len(all_loop),
            d2_sensitivity_trials=len(all_d2),
            d4_online_readout_trials=len(all_d4),
        ),
        invariants_seed_15101=inv,
        deviations=[],
    )
    with open(os.path.join(RES, "run_info.json"), "w") as f:
        json.dump(run_info, f, indent=2)

    print(
        f"[PF-J23] DONE in {wall_s:.2f}s — rows: plateau={len(all_plateau)}, "
        f"loop={len(all_loop)}, d2={len(all_d2)}, d4={len(all_d4)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
