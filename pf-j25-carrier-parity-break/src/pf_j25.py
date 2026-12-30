"""PF-J25: Parity-Broken Carrier Division by Graph-Hop & Leak-Rate Assignment
(Toy Simulated N = 80 Spatial Ring).

Standalone frozen pre-code GO protocol commit (Dove GO 22:56:43 PST -> Jessica
explicit yes 22:57:40/45 PST):
5b1e32b8db7fdbd4b6aeb4e1b0956104ce74b723 (blob 07c0f81df575db48f0a1d4585ce1c927e857deb3).

Calibration seeds: 17101-17110 (C1+C2 offline; O1+O2 online; zero C3 exposure).
Confirmatory test seeds: 17201-17240 (n = 40 fresh paired seeds, evaluated once).
Stream RNG base: 1910000 (500 unique RNG IDs in 2,542,738..2,548,504).
Does NOT reopen PF-J14 or PF-J15-PF-J24.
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

PROTOCOL_COMMIT = "5b1e32b8db7fdbd4b6aeb4e1b0956104ce74b723"
PROTOCOL_BLOB = "07c0f81df575db48f0a1d4585ce1c927e857deb3"

BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "results")

N = 80
M = 4
N_MOD = 20
NNZ = 640
K_IN = 8
WASH = 200
T = 2000
L_TRAJ = 2260
BIAS_SCALE = 0.50
DIAG80 = np.diag_indices(N)

CAL = list(range(17101, 17111))
TEST = list(range(17201, 17241))
STREAM_BASE = 1910000

ARMS = [
    "carrier_hierarchy",
    "carrier_inverted",
    "unseparated_mixed",
    "single_ring1_tanh",
    "single_global_tanh",
    "single_global_linear",
    "single_slow_archive",
]

ARM_TOPO = {
    "carrier_hierarchy": "W_hier",
    "carrier_inverted": "W_hier",
    "unseparated_mixed": "W_global",
    "single_ring1_tanh": "W_ring1",
    "single_global_tanh": "W_global",
    "single_global_linear": "W_global",
    "single_slow_archive": "W_global",
}

OFFLINE_BENCHES = ["C1_multiscale_white", "C2_multiscale_ar2", "C3_untuned_stress"]
ONLINE_BENCHES = ["O1_online_shift_white", "O2_online_shift_ar2"]
ALL_BENCHES = OFFLINE_BENCHES + ONLINE_BENCHES

G_GRID = [0.35, 0.60, 0.85, 0.98, 1.15, 1.40]
WS_GRID = [0.25, 0.50, 1.0]
Q_ONLINE = [1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 0.5]
MU_ONLINE = [0.05, 0.1, 0.3, 0.5, 1.0]
G2_LAMBDAS = [0.01, 0.1, 1.0, 10.0]

MOD_IDX = np.array([i // N_MOD for i in range(N)], dtype=np.int64)
LOC_IDX = np.array([i % N_MOD for i in range(N)], dtype=np.int64)
MASK_A = LOC_IDX < 10
MASK_B = (LOC_IDX >= 10) & (LOC_IDX < 15)
MASK_C = LOC_IDX >= 15

# Exact deterministic ascending enumeration order per arm (12 ops x 6 g = 72 evals)
OP_GRIDS = {}
for _arm in ("carrier_hierarchy", "carrier_inverted", "unseparated_mixed"):
    OP_GRIDS[_arm] = [
        dict(win_scale=ws, a_fast=af, a_arch=aa)
        for ws in WS_GRID
        for af in (0.5, 1.0)
        for aa in (0.02, 0.05)
    ]
for _arm in ("single_ring1_tanh", "single_global_tanh", "single_global_linear"):
    OP_GRIDS[_arm] = [
        dict(win_scale=ws, a=a)
        for ws in WS_GRID
        for a in (0.10, 0.25, 0.50, 1.0)
    ]
OP_GRIDS["single_slow_archive"] = [
    dict(win_scale=ws, a_arch=aa)
    for ws in WS_GRID
    for aa in (0.01, 0.02, 0.05, 0.10)
]


def arm_tanh_mask(arm):
    if arm in ("carrier_hierarchy", "unseparated_mixed"):
        return MASK_A.copy()
    if arm == "carrier_inverted":
        return MASK_B.copy()
    if arm in ("single_ring1_tanh", "single_global_tanh"):
        return np.ones(N, dtype=bool)
    if arm in ("single_global_linear", "single_slow_archive"):
        return np.zeros(N, dtype=bool)
    raise ValueError(arm)


def arm_leak_vec(arm, op):
    a_vec = np.empty(N, dtype=float)
    if arm in ("carrier_hierarchy", "carrier_inverted", "unseparated_mixed"):
        a_vec[MASK_A] = float(op["a_fast"])
        a_vec[MASK_B] = 1.0
        a_vec[MASK_C] = float(op["a_arch"])
    elif arm in ("single_ring1_tanh", "single_global_tanh", "single_global_linear"):
        a_vec[:] = float(op["a"])
    elif arm == "single_slow_archive":
        a_vec[:] = float(op["a_arch"])
    else:
        raise ValueError(arm)
    return a_vec


def ring_dist(m1, m2):
    d = abs(m1 - m2)
    return min(d, M - d)


def make_W(rng, topo):
    """Exact deterministic wiring RNG: ascending unit order, sorted pools,
    indices drawn before weights, continuing rng on rho < 1e-8 resample."""
    while True:
        W = np.zeros((N, N), dtype=float)
        for i in range(N):
            m = i // N_MOD
            loc = i % N_MOD
            if topo == "W_global":
                pools = [([j for j in range(N) if j != i], 8)]
            elif topo == "W_hier":
                if loc < 10 or loc >= 15:
                    p1 = sorted(
                        [
                            j
                            for j in (
                                list(range(20 * m, 20 * m + 10))
                                + list(range(20 * m + 15, 20 * m + 20))
                            )
                            if j != i
                        ]
                    )
                    p2 = list(range(20 * m + 10, 20 * m + 15))
                    pools = [(p1, 6), (p2, 2)]
                else:
                    pools = []
                    for mp in [x for x in range(M) if x != m]:
                        pools.append((list(range(20 * mp, 20 * mp + 15)), 2))
                    pools.append((list(range(20 * m, 20 * m + 10)), 2))
            elif topo == "W_ring1":
                p1 = [j for j in range(20 * m, 20 * m + 20) if j != i]
                m_prev = (m - 1) % M
                m_next = (m + 1) % M
                p2 = list(range(20 * m_prev, 20 * m_prev + 20))
                p3 = list(range(20 * m_next, 20 * m_next + 20))
                pools = [(p1, 6), (p2, 1), (p3, 1)]
            else:
                raise ValueError(topo)

            for pool, k in pools:
                src = rng.choice(pool, size=k, replace=False)
                vals = rng.standard_normal(k)
                W[i, src] = vals

        rho = float(np.max(np.abs(np.linalg.eigvals(W))))
        if rho >= 1e-8:
            W /= rho
            return W


def make_seed_graphs(seed):
    w_in_base = np.random.default_rng(STREAM_BASE + seed * 37 + 1).standard_normal(N)
    b_base = np.random.default_rng(STREAM_BASE + seed * 37 + 2).standard_normal(N)
    W_global = make_W(np.random.default_rng(STREAM_BASE + seed * 37 + 3), "W_global")
    W_hier = make_W(np.random.default_rng(STREAM_BASE + seed * 37 + 4), "W_hier")
    W_ring1 = make_W(np.random.default_rng(STREAM_BASE + seed * 37 + 5), "W_ring1")
    graphs = {
        "W_global": (W_global, np.ascontiguousarray(W_global.T)),
        "W_hier": (W_hier, np.ascontiguousarray(W_hier.T)),
        "W_ring1": (W_ring1, np.ascontiguousarray(W_ring1.T)),
    }
    return w_in_base, b_base, graphs


def graph_edge_metrics(W, arm):
    """Descriptive G3 ring edge-distance summaries."""
    is_tanh = arm_tanh_mask(arm)
    rows, cols = np.nonzero(W)
    dists = np.array(
        [ring_dist(int(r) // N_MOD, int(c) // N_MOD) for r, c in zip(rows, cols)],
        dtype=float,
    )
    mean_d = float(np.mean(dists))
    nl_d = float(np.sum(dists[is_tanh[rows]]))
    d2_count = int(np.sum(dists == 2.0))
    return mean_d, nl_d, d2_count


def _ar2_from_noise(e):
    u = np.zeros(L_TRAJ, dtype=float)
    for k in range(2, L_TRAJ):
        u[k] = 1.2 * u[k - 1] - 0.6 * u[k - 2] + 0.7 * e[k]
    u /= max(float(np.std(u, ddof=0)), 1e-12)
    return u


def _archive(u_m, gamma):
    A = np.zeros(L_TRAJ, dtype=float)
    one_m_g = 1.0 - gamma
    for k in range(1, L_TRAJ):
        A[k] = gamma * A[k - 1] + one_m_g * u_m[k - 1]
    return A


def z_std(v):
    return (v - float(np.mean(v))) / max(float(np.std(v, ddof=0)), 1e-12)


def stream(seed, bench):
    """Exact ascending channel order m=0..3 & ddof=0 standardization.
    Returns (U_mod[WASH+T, 80], y[T], (z_loc, z_dist, z_arch) or None).
    """
    bidx = ALL_BENCHES.index(bench)
    rng = np.random.default_rng(STREAM_BASE + seed * 37 + 100 + bidx * 131)

    if bench in ("C1_multiscale_white", "O1_online_shift_white"):
        u = np.vstack([rng.standard_normal(L_TRAJ) for _ in range(M)])
    elif bench in ("C2_multiscale_ar2", "O2_online_shift_ar2"):
        u = np.vstack([_ar2_from_noise(rng.standard_normal(L_TRAJ)) for _ in range(M)])
    elif bench == "C3_untuned_stress":
        chs = []
        for m in range(M):
            e = rng.standard_normal(L_TRAJ)
            chs.append(_ar2_from_noise(e) if m in (0, 2) else e)
        u = np.vstack(chs)
    else:
        raise ValueError(bench)

    total_steps = WASH + T
    U_mod = np.empty((total_steps, N), dtype=float)
    for m in range(M):
        U_mod[:, 20 * m : 20 * (m + 1)] = u[m, :total_steps, None]

    idx = np.arange(T) + WASH
    inv_sqrt3 = 1.0 / math.sqrt(3.0)

    if bench == "C1_multiscale_white":
        A = [_archive(u[m], 0.96) for m in range(M)]
        y_loc = (
            np.tanh(2.0 * u[0, idx - 1] * u[0, idx - 3])
            - np.tanh(2.0 * u[1, idx - 1] * u[1, idx - 3])
            + np.tanh(2.0 * u[2, idx - 1] * u[2, idx - 3])
            - np.tanh(2.0 * u[3, idx - 1] * u[3, idx - 3])
        )
        y_dist = np.tanh(2.0 * u[0, idx - 3] * u[2, idx - 3]) + np.tanh(
            2.0 * u[1, idx - 4] * u[3, idx - 4]
        )
        y_arch = A[0][idx] - A[1][idx] + A[2][idx] - A[3][idx]
        zl, zd, za = z_std(y_loc), z_std(y_dist), z_std(y_arch)
        return U_mod, (zl + zd + za) * inv_sqrt3, (zl, zd, za)

    if bench == "C2_multiscale_ar2":
        A = [_archive(u[m], 0.97) for m in range(M)]
        y_loc = (
            np.tanh(2.0 * u[0, idx - 2] * u[0, idx - 5])
            - np.tanh(2.0 * u[1, idx - 2] * u[1, idx - 5])
            + np.tanh(2.0 * u[2, idx - 2] * u[2, idx - 5])
            - np.tanh(2.0 * u[3, idx - 2] * u[3, idx - 5])
        )
        y_dist = np.tanh(2.0 * u[0, idx - 4] * u[2, idx - 4]) + np.tanh(
            2.0 * u[1, idx - 6] * u[3, idx - 6]
        )
        y_arch = A[0][idx] - A[1][idx] + A[2][idx] - A[3][idx]
        zl, zd, za = z_std(y_loc), z_std(y_dist), z_std(y_arch)
        return U_mod, (zl + zd + za) * inv_sqrt3, (zl, zd, za)

    if bench == "C3_untuned_stress":
        A = [_archive(u[m], 0.975) for m in range(M)]
        y_loc = (
            np.tanh(2.0 * u[0, idx - 2] * u[0, idx - 4])
            + np.tanh(2.0 * u[2, idx - 2] * u[2, idx - 4])
            - np.tanh(2.0 * u[1, idx - 1] * u[1, idx - 3])
            - np.tanh(2.0 * u[3, idx - 1] * u[3, idx - 3])
        )
        y_dist = np.tanh(2.0 * u[0, idx - 4] * u[2, idx - 4]) - np.tanh(
            2.0 * u[1, idx - 3] * u[3, idx - 3]
        )
        y_arch = A[0][idx] + A[2][idx] - A[1][idx] - A[3][idx]
        zl, zd, za = z_std(y_loc), z_std(y_dist), z_std(y_arch)
        return U_mod, (zl + zd + za) * inv_sqrt3, (zl, zd, za)

    if bench == "O1_online_shift_white":
        A = [_archive(u[m], 0.96) for m in range(M)]
        i0 = np.arange(1000) + WASH
        i1 = np.arange(1000) + WASH + 1000

        yl0 = (
            np.tanh(2.0 * u[0, i0 - 1] * u[0, i0 - 3])
            - np.tanh(2.0 * u[1, i0 - 1] * u[1, i0 - 3])
            + np.tanh(2.0 * u[2, i0 - 1] * u[2, i0 - 3])
            - np.tanh(2.0 * u[3, i0 - 1] * u[3, i0 - 3])
        )
        yd0 = np.tanh(2.0 * u[0, i0 - 3] * u[2, i0 - 3]) + np.tanh(
            2.0 * u[1, i0 - 4] * u[3, i0 - 4]
        )
        ya0 = A[0][i0] - A[1][i0] + A[2][i0] - A[3][i0]
        y0 = (z_std(yl0) + z_std(yd0) + z_std(ya0)) * inv_sqrt3

        yl1 = -(
            np.tanh(2.0 * u[0, i1 - 1] * u[0, i1 - 3])
            - np.tanh(2.0 * u[1, i1 - 1] * u[1, i1 - 3])
            + np.tanh(2.0 * u[2, i1 - 1] * u[2, i1 - 3])
            - np.tanh(2.0 * u[3, i1 - 1] * u[3, i1 - 3])
        )
        yd1 = np.tanh(2.0 * u[0, i1 - 5] * u[2, i1 - 5]) - np.tanh(
            2.0 * u[1, i1 - 6] * u[3, i1 - 6]
        )
        ya1 = A[0][i1] + A[1][i1] - A[2][i1] - A[3][i1]
        y1 = (z_std(yl1) + z_std(yd1) + z_std(ya1)) * inv_sqrt3
        return U_mod, np.concatenate([y0, y1]), None

    if bench == "O2_online_shift_ar2":
        A = [_archive(u[m], 0.97) for m in range(M)]
        i0 = np.arange(1000) + WASH
        i1 = np.arange(1000) + WASH + 1000

        yl0 = (
            np.tanh(2.0 * u[0, i0 - 2] * u[0, i0 - 5])
            - np.tanh(2.0 * u[1, i0 - 2] * u[1, i0 - 5])
            + np.tanh(2.0 * u[2, i0 - 2] * u[2, i0 - 5])
            - np.tanh(2.0 * u[3, i0 - 2] * u[3, i0 - 5])
        )
        yd0 = np.tanh(2.0 * u[0, i0 - 4] * u[2, i0 - 4]) + np.tanh(
            2.0 * u[1, i0 - 6] * u[3, i0 - 6]
        )
        ya0 = A[0][i0] - A[1][i0] + A[2][i0] - A[3][i0]
        y0 = (z_std(yl0) + z_std(yd0) + z_std(ya0)) * inv_sqrt3

        yl1 = -(
            np.tanh(2.0 * u[0, i1 - 2] * u[0, i1 - 5])
            - np.tanh(2.0 * u[1, i1 - 2] * u[1, i1 - 5])
            + np.tanh(2.0 * u[2, i1 - 2] * u[2, i1 - 5])
            - np.tanh(2.0 * u[3, i1 - 2] * u[3, i1 - 5])
        )
        yd1 = np.tanh(2.0 * u[0, i1 - 6] * u[2, i1 - 6]) - np.tanh(
            2.0 * u[1, i1 - 4] * u[3, i1 - 4]
        )
        ya1 = A[0][i1] + A[1][i1] - A[2][i1] - A[3][i1]
        y1 = (z_std(yl1) + z_std(yd1) + z_std(ya1)) * inv_sqrt3
        return U_mod, np.concatenate([y0, y1]), None

    raise ValueError(bench)


def run_substrate(WT, w_in_base, b_base, U_mod, arm, op, g):
    """Unified discrete-time state update with parity-breaking static bias
    b[i] = 0.50 * b_base[i] on tanh units and 0.0 on piecewise-linear units,
    causal EWMA centering (0.99 / 0.01), and pre-clip telemetry."""
    is_tanh = arm_tanh_mask(arm)
    is_lin = ~is_tanh
    n_lin = int(np.sum(is_lin))

    a_vec = arm_leak_vec(arm, op)
    one_m_a = 1.0 - a_vec
    w_in = float(op["win_scale"]) * w_in_base
    b_vec = np.where(is_tanh, BIAS_SCALE * b_base, 0.0)
    gWT = float(g) * WT

    total_steps = WASH + T
    U_drive = U_mod * w_in[None, :] + b_vec[None, :]

    h = np.zeros(N, dtype=float)
    m = np.zeros(N, dtype=float)
    S = np.empty((T, N), dtype=float)

    lin_A = is_lin & MASK_A
    lin_B = is_lin & MASK_B
    lin_C = is_lin & MASK_C
    n_lin_A = int(np.sum(lin_A))
    n_lin_B = int(np.sum(lin_B))
    n_lin_C = int(np.sum(lin_C))

    clip_tot = 0
    clip_A = 0
    clip_B = 0
    clip_C = 0

    all_tanh = n_lin == 0
    all_lin = n_lin == N

    for t in range(total_steps):
        pre = h @ gWT + U_drive[t]
        if all_tanh:
            act = np.tanh(pre)
        elif all_lin:
            ov = np.abs(pre) > 10.0
            clip_tot += int(np.sum(ov))
            if n_lin_A:
                clip_A += int(np.sum(ov[lin_A]))
            if n_lin_B:
                clip_B += int(np.sum(ov[lin_B]))
            if n_lin_C:
                clip_C += int(np.sum(ov[lin_C]))
            act = np.clip(pre, -10.0, 10.0)
        else:
            ov = np.abs(pre[is_lin]) > 10.0
            clip_tot += int(np.sum(ov))
            if n_lin_A:
                clip_A += int(np.sum(np.abs(pre[lin_A]) > 10.0))
            if n_lin_B:
                clip_B += int(np.sum(np.abs(pre[lin_B]) > 10.0))
            if n_lin_C:
                clip_C += int(np.sum(np.abs(pre[lin_C]) > 10.0))
            act = np.empty(N, dtype=float)
            act[is_tanh] = np.tanh(pre[is_tanh])
            act[is_lin] = np.clip(pre[is_lin], -10.0, 10.0)

        h = one_m_a * h + a_vec * act
        m = 0.99 * m + 0.01 * h
        if t >= WASH:
            S[t - WASH] = h - m

    cf_all = float(clip_tot / (total_steps * n_lin)) if n_lin > 0 else 0.0
    cf_A = float(clip_A / (total_steps * n_lin_A)) if n_lin_A > 0 else 0.0
    cf_B = float(clip_B / (total_steps * n_lin_B)) if n_lin_B > 0 else 0.0
    cf_C = float(clip_C / (total_steps * n_lin_C)) if n_lin_C > 0 else 0.0
    return S, dict(clip_frac=cf_all, clip_A=cf_A, clip_B=cf_B, clip_C=cf_C)


def r2_scalar(yhat, y):
    var = float(np.mean((y - float(np.mean(y))) ** 2))
    return float(1.0 - float(np.mean((y - yhat) ** 2)) / max(var, 1e-12))


def ridge_eval(S, y, lam=1.0, zscore_train=False):
    Str = S[:900]
    Ste = S[1100:]
    if zscore_train:
        mu = np.mean(Str, axis=0)
        sd = np.maximum(np.std(Str, axis=0, ddof=0), 1e-12)
        Str = (Str - mu) / sd
        Ste = (Ste - mu) / sd
    A = Str.T @ Str
    A[DIAG80] += float(lam)
    w = np.linalg.solve(A, Str.T @ y[:900])
    yhat = Ste @ w
    return r2_scalar(yhat, y[1100:])


def online_kalman(S, y, q):
    w = np.zeros(N, dtype=float)
    P = np.eye(N, dtype=float)
    yhat = np.empty(T, dtype=float)
    qf = float(q)
    for t in range(T):
        x = S[t]
        yh = float(x @ w)
        yhat[t] = yh
        e = float(y[t]) - yh
        P[DIAG80] += qf
        Px = P @ x
        gain = Px / (1.0 + float(x @ Px))
        w += gain * e
        P -= np.outer(gain, Px)
    b0 = r2_scalar(yhat[:1000], y[:1000])
    b1 = r2_scalar(yhat[1000:], y[1000:])
    return b0, b1, 0.5 * (b0 + b1)


def online_nlms(S, y, mu):
    w = np.zeros(N, dtype=float)
    yhat = np.empty(T, dtype=float)
    muf = float(mu)
    for t in range(T):
        x = S[t]
        yh = float(x @ w)
        yhat[t] = yh
        e = float(y[t]) - yh
        w += (muf * e / (1e-8 + float(x @ x))) * x
    b0 = r2_scalar(yhat[:1000], y[:1000])
    b1 = r2_scalar(yhat[1000:], y[1000:])
    return b0, b1, 0.5 * (b0 + b1)


def verify_seed_17101_invariants():
    seed = 17101
    w_in_base, b_base, graphs = make_seed_graphs(seed)
    assert w_in_base.shape == (N,) and np.all(np.isfinite(w_in_base))
    assert b_base.shape == (N,) and np.all(np.isfinite(b_base))

    rhos = {}
    for topo, (W, _) in graphs.items():
        nnz = int(np.count_nonzero(W))
        assert nnz == NNZ, f"{topo} nnz={nnz}"
        assert np.all(np.diag(W) == 0.0), f"{topo} diag != 0"
        kin = np.count_nonzero(W, axis=1)
        assert np.all(kin == K_IN), f"{topo} k_in != {K_IN}"
        rho = float(np.max(np.abs(np.linalg.eigvals(W))))
        assert abs(rho - 1.0) < 1e-10, f"{topo} rho={rho}"
        rhos[topo] = rho

    arm_metrics = {}
    for arm in ARMS:
        W = graphs[ARM_TOPO[arm]][0]
        md, nld, d2c = graph_edge_metrics(W, arm)
        arm_metrics[arm] = dict(mean_edge_dist=md, nl_edge_dist_sum=nld, d2_edges=d2c)

    # Exact per-arm construction checks (PF-J25 Section 8 step 3)
    assert abs(arm_metrics["carrier_hierarchy"]["mean_edge_dist"] - 0.25) < 1e-12
    assert abs(arm_metrics["single_ring1_tanh"]["mean_edge_dist"] - 0.25) < 1e-12
    assert abs(arm_metrics["carrier_hierarchy"]["nl_edge_dist_sum"] - 0.0) < 1e-12
    assert abs(arm_metrics["carrier_inverted"]["nl_edge_dist_sum"] - 160.0) < 1e-12
    assert abs(arm_metrics["single_ring1_tanh"]["nl_edge_dist_sum"] - 160.0) < 1e-12
    assert abs(arm_metrics["single_global_linear"]["nl_edge_dist_sum"] - 0.0) < 1e-12
    assert abs(arm_metrics["single_slow_archive"]["nl_edge_dist_sum"] - 0.0) < 1e-12
    assert arm_metrics["single_ring1_tanh"]["d2_edges"] == 0

    comp_stds = {}
    for bench in OFFLINE_BENCHES:
        U_mod, y, (zl, zd, za) = stream(seed, bench)
        assert np.all(np.isfinite(U_mod)) and np.all(np.isfinite(y))
        sl = float(np.std(zl, ddof=0))
        sd = float(np.std(zd, ddof=0))
        sa = float(np.std(za, ddof=0))
        assert abs(sl - 1.0) < 1e-12 and abs(sd - 1.0) < 1e-12 and abs(sa - 1.0) < 1e-12
        comp_stds[bench] = dict(
            loc_std=sl, dist_std=sd, arch_std=sa, combined_y_var=float(np.var(y, ddof=0))
        )

    return dict(
        seed=seed,
        nnz_all_topos=NNZ,
        k_in_all_topos=K_IN,
        rhos=rhos,
        arm_edge_metrics=arm_metrics,
        component_stds_and_combined_var=comp_stds,
    )


def _cal_part_a_worker(seed):
    w_in_base, b_base, graphs = make_seed_graphs(seed)
    U1, y1, _ = stream(seed, "C1_multiscale_white")
    U2, y2, _ = stream(seed, "C2_multiscale_ar2")
    out = {}
    for arm in ARMS:
        WT = graphs[ARM_TOPO[arm]][1]
        scores = []
        clips = []
        for op in OP_GRIDS[arm]:
            for g in G_GRID:
                S1, c1 = run_substrate(WT, w_in_base, b_base, U1, arm, op, g)
                S2, c2 = run_substrate(WT, w_in_base, b_base, U2, arm, op, g)
                r1 = ridge_eval(S1, y1, lam=1.0)
                r2 = ridge_eval(S2, y2, lam=1.0)
                scores.append(0.5 * (r1 + r2))
                clips.append(0.5 * (c1["clip_frac"] + c2["clip_frac"]))
        out[arm] = (np.array(scores, dtype=float), np.array(clips, dtype=float))
    return out


def _cal_part_b_worker(args):
    seed, frozen_a = args
    w_in_base, b_base, graphs = make_seed_graphs(seed)
    U1, y1, _ = stream(seed, "O1_online_shift_white")
    U2, y2, _ = stream(seed, "O2_online_shift_ar2")
    out = {}
    for arm in ARMS:
        WT = graphs[ARM_TOPO[arm]][1]
        op = frozen_a[arm]["op_star"]
        g = frozen_a[arm]["g_star"]
        S1, _ = run_substrate(WT, w_in_base, b_base, U1, arm, op, g)
        S2, _ = run_substrate(WT, w_in_base, b_base, U2, arm, op, g)
        q_scores = []
        for q in Q_ONLINE:
            _, _, eq1 = online_kalman(S1, y1, q)
            _, _, eq2 = online_kalman(S2, y2, q)
            q_scores.append(0.5 * (eq1 + eq2))
        mu_scores = []
        for mu in MU_ONLINE:
            _, _, eq1 = online_nlms(S1, y1, mu)
            _, _, eq2 = online_nlms(S2, y2, mu)
            mu_scores.append(0.5 * (eq1 + eq2))
        out[arm] = (np.array(q_scores, dtype=float), np.array(mu_scores, dtype=float))
    return out


def _test_seed_worker(args):
    seed, cal_arms = args
    w_in_base, b_base, graphs = make_seed_graphs(seed)

    off_data = {b: stream(seed, b) for b in OFFLINE_BENCHES}
    on_data = {b: stream(seed, b) for b in ONLINE_BENCHES}

    off_rows = []
    on_rows = []
    g1_rows = []
    g2_rows = []

    for arm in ARMS:
        W, WT = graphs[ARM_TOPO[arm]]
        mean_d, nl_d, d2_c = graph_edge_metrics(W, arm)
        ca = cal_arms[arm]
        op = ca["op_star"]
        g = ca["g_star"]
        q = ca["q_star"]
        mu = ca["mu_star"]

        # Offline C1, C2, C3 + G1 + G2
        for bench in OFFLINE_BENCHES:
            U_mod, y, (zl, zd, za) = off_data[bench]
            S, cf = run_substrate(WT, w_in_base, b_base, U_mod, arm, op, g)
            r2 = ridge_eval(S, y, lam=1.0, zscore_train=False)
            off_rows.append(
                dict(
                    seed=seed,
                    arm=arm,
                    bench=bench,
                    r2=r2,
                    clip_frac=cf["clip_frac"],
                    clip_A=cf["clip_A"],
                    clip_B=cf["clip_B"],
                    clip_C=cf["clip_C"],
                    mean_edge_dist=mean_d,
                    nl_edge_dist_sum=nl_d,
                    d2_edges=d2_c,
                )
            )
            # G1 components on C1, C2, C3
            for cname, cvec in (("loc", zl), ("dist", zd), ("arch", za)):
                g1_rows.append(
                    dict(
                        seed=seed,
                        arm=arm,
                        bench=bench,
                        component=cname,
                        r2=ridge_eval(S, cvec, lam=1.0, zscore_train=False),
                    )
                )
            # G2 ridge & feature-scale sensitivity on C1, C2
            if bench in ("C1_multiscale_white", "C2_multiscale_ar2"):
                for lam in G2_LAMBDAS:
                    g2_rows.append(
                        dict(
                            seed=seed,
                            arm=arm,
                            bench=bench,
                            variant=f"lam_{lam}",
                            r2=r2 if lam == 1.0 else ridge_eval(S, y, lam=lam, zscore_train=False),
                        )
                    )
                g2_rows.append(
                    dict(
                        seed=seed,
                        arm=arm,
                        bench=bench,
                        variant="zscore_lam_1.0",
                        r2=ridge_eval(S, y, lam=1.0, zscore_train=True),
                    )
                )

        # Online O1, O2 (fixed_kalman + cont_nlms)
        for bench in ONLINE_BENCHES:
            U_mod, y, _ = on_data[bench]
            S, cf = run_substrate(WT, w_in_base, b_base, U_mod, arm, op, g)
            b0_k, b1_k, eq_k = online_kalman(S, y, q)
            on_rows.append(
                dict(
                    seed=seed,
                    arm=arm,
                    bench=bench,
                    readout="fixed_kalman",
                    blk0_r2=b0_k,
                    blk1_r2=b1_k,
                    eq_r2=eq_k,
                    clip_frac=cf["clip_frac"],
                )
            )
            b0_n, b1_n, eq_n = online_nlms(S, y, mu)
            on_rows.append(
                dict(
                    seed=seed,
                    arm=arm,
                    bench=bench,
                    readout="cont_nlms",
                    blk0_r2=b0_n,
                    blk1_r2=b1_n,
                    eq_r2=eq_n,
                    clip_frac=cf["clip_frac"],
                )
            )

    return seed, off_rows, on_rows, g1_rows, g2_rows


def write_csv(path, fieldnames, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    n_workers = min(4, os.cpu_count() or 1)

    inv = verify_seed_17101_invariants()
    print(
        f"[PF-J25] Seed 17101 invariants VERIFIED: nnz={inv['nnz_all_topos']} k_in={inv['k_in_all_topos']} "
        f"rho_hier={inv['rhos']['W_hier']:.12f} mean_d_hier={inv['arm_edge_metrics']['carrier_hierarchy']['mean_edge_dist']:.4f} "
        f"nl_d(Arm1/2/4)={inv['arm_edge_metrics']['carrier_hierarchy']['nl_edge_dist_sum']:.1f}/"
        f"{inv['arm_edge_metrics']['carrier_inverted']['nl_edge_dist_sum']:.1f}/"
        f"{inv['arm_edge_metrics']['single_ring1_tanh']['nl_edge_dist_sum']:.1f}",
        flush=True,
    )

    print(f"[PF-J25] Calibration Part A (10 seeds, 72 evals/arm) across {n_workers} workers...", flush=True)
    with Pool(n_workers) as pool:
        part_a_seed_outs = pool.map(_cal_part_a_worker, CAL)

    frozen_a = {}
    for arm in ARMS:
        score_mat = np.vstack([d[arm][0] for d in part_a_seed_outs])
        clip_mat = np.vstack([d[arm][1] for d in part_a_seed_outs])
        mean_scores = np.mean(score_mat, axis=0)
        mean_clips = np.mean(clip_mat, axis=0)

        cands = [(op, g) for op in OP_GRIDS[arm] for g in G_GRID]
        feas_idx = [i for i, cf in enumerate(mean_clips) if cf <= 0.01]
        cal_feasible = len(feas_idx) > 0
        pool_idx = feas_idx if cal_feasible else list(range(len(cands)))

        # Strict > tie-break: first-encountered candidate wins on exact float64 ties
        best_i = pool_idx[0]
        best_sc = float(mean_scores[best_i])
        for i in pool_idx[1:]:
            sc = float(mean_scores[i])
            if sc > best_sc:
                best_sc = sc
                best_i = i

        op_star, g_star = cands[best_i]
        frozen_a[arm] = dict(
            op_star=op_star,
            g_star=float(g_star),
            cal_c1c2_r2=best_sc,
            cal_c1c2_clip_frac=float(mean_clips[best_i]),
            cal_feasible=cal_feasible,
            n_feasible_points=len(feas_idx),
            g_edge=bool(g_star in (G_GRID[0], G_GRID[-1])),
        )
        print(
            f"  Part A {arm:20s}: op*={op_star}, g*={g_star} (edge={frozen_a[arm]['g_edge']}), "
            f"C1+C2={best_sc:.4f}, clip={mean_clips[best_i]:.5f} ({len(feas_idx)}/72 feas)",
            flush=True,
        )

    print("[PF-J25] Calibration Part B (O1 + O2 online q & mu)...", flush=True)
    with Pool(n_workers) as pool:
        part_b_seed_outs = pool.map(_cal_part_b_worker, [(s, frozen_a) for s in CAL])

    cal_arms = {}
    for arm in ARMS:
        q_mat = np.vstack([d[arm][0] for d in part_b_seed_outs])
        mu_mat = np.vstack([d[arm][1] for d in part_b_seed_outs])
        mq = np.mean(q_mat, axis=0)
        mmu = np.mean(mu_mat, axis=0)

        best_qi = 0
        for i in range(1, len(Q_ONLINE)):
            if float(mq[i]) > float(mq[best_qi]):
                best_qi = i
        best_mi = 0
        for i in range(1, len(MU_ONLINE)):
            if float(mmu[i]) > float(mmu[best_mi]):
                best_mi = i

        q_star = float(Q_ONLINE[best_qi])
        mu_star = float(MU_ONLINE[best_mi])
        entry = dict(frozen_a[arm])
        entry.update(
            q_star=q_star,
            cal_o1o2_kal_eq=float(mq[best_qi]),
            q_edge=bool(q_star in (Q_ONLINE[0], Q_ONLINE[-1])),
            mu_star=mu_star,
            cal_o1o2_nlms_eq=float(mmu[best_mi]),
            mu_edge=bool(mu_star in (MU_ONLINE[0], MU_ONLINE[-1])),
        )
        cal_arms[arm] = entry
        print(
            f"  Part B {arm:20s}: q*={q_star} (edge={entry['q_edge']}, O1+O2={mq[best_qi]:.4f}) | "
            f"mu*={mu_star} (edge={entry['mu_edge']}, O1+O2={mmu[best_mi]:.4f})",
            flush=True,
        )

    cal_json = dict(
        protocol_commit=PROTOCOL_COMMIT,
        protocol_blob=PROTOCOL_BLOB,
        cal_seeds=[CAL[0], CAL[-1]],
        evals_per_arm=dict(part_a=72, part_b_kalman=6, part_b_nlms=5, total=83),
        arms=cal_arms,
    )
    with open(os.path.join(OUT, "calibration.json"), "w") as f:
        json.dump(cal_json, f, indent=2)

    print(f"[PF-J25] Running confirmatory sweep (40 seeds: {TEST[0]}..{TEST[-1]})...", flush=True)
    off_rows, on_rows, g1_rows, g2_rows = [], [], [], []
    with Pool(n_workers) as pool:
        for idx_done, (s, r_off, r_on, r_g1, r_g2) in enumerate(
            pool.imap(_test_seed_worker, [(s, cal_arms) for s in TEST]), start=1
        ):
            off_rows.extend(r_off)
            on_rows.extend(r_on)
            g1_rows.extend(r_g1)
            g2_rows.extend(r_g2)
            if idx_done % 10 == 0 or idx_done == len(TEST):
                print(f"  completed {idx_done}/{len(TEST)} test seeds ({time.time() - t0:.1f}s)", flush=True)

    write_csv(
        os.path.join(OUT, "offline_trials.csv"),
        [
            "seed",
            "arm",
            "bench",
            "r2",
            "clip_frac",
            "clip_A",
            "clip_B",
            "clip_C",
            "mean_edge_dist",
            "nl_edge_dist_sum",
            "d2_edges",
        ],
        off_rows,
    )
    write_csv(
        os.path.join(OUT, "online_trials.csv"),
        ["seed", "arm", "bench", "readout", "blk0_r2", "blk1_r2", "eq_r2", "clip_frac"],
        on_rows,
    )
    write_csv(
        os.path.join(OUT, "g1_component_trials.csv"),
        ["seed", "arm", "bench", "component", "r2"],
        g1_rows,
    )
    write_csv(
        os.path.join(OUT, "g2_ridge_sensitivity_trials.csv"),
        ["seed", "arm", "bench", "variant", "r2"],
        g2_rows,
    )

    wall_s = round(time.time() - t0, 2)
    run_info = dict(
        study="PF-J25",
        protocol_commit=PROTOCOL_COMMIT,
        protocol_blob=PROTOCOL_BLOB,
        stream_base=STREAM_BASE,
        rng_id_range=[2542738, 2548504],
        cal_seeds=[CAL[0], CAL[-1]],
        test_seeds=[TEST[0], TEST[-1]],
        n_test_seeds=len(TEST),
        n_workers=n_workers,
        wall_s=wall_s,
        row_counts=dict(
            offline_trials=len(off_rows),
            online_trials=len(on_rows),
            g1_component_trials=len(g1_rows),
            g2_ridge_sensitivity_trials=len(g2_rows),
        ),
        invariants_seed_17101=inv,
        dove_nonblocking_notes_recorded=[
            "Note 1 (PROTOCOL.md:7): PF-J24 F1 supported parity-breaking on a different task (PF-J24 itself failed EN6 at nl_cross=0.1924).",
            "Note 2 (Arms 6-7): single_global_linear and single_slow_archive use zero-bias piecewise-linear clip units (odd on [-10,10]), so they cannot fit even-parity components; CP2 also requires beating biased-tanh Arms 4 and 5.",
            "Note 3 (CP7 bars): CP7 uses 0.15/0.10 (lower than PF-J24 EN6 0.20/0.15), still well above PF-J21's parity collapse (<= -0.0069).",
            "Note 4 (Raised floors): CP1 (0.40/0.35) and CP6 (0.25/0.20) are stricter than PF-J21's CS1 (0.35/0.30) and CS6 (0.20/0.15).",
            "Note 5 (Grid edges): G4 reports g_edge, q_edge, and mu_edge across all 7 arms.",
            "Note 6 (PROTOCOL.md:7,261): non-reopening covers the full prior series PF-J14 through PF-J24 (including PF-J15 and PF-J16, matching line 118).",
        ],
        deviations=[],
    )
    with open(os.path.join(OUT, "run_info.json"), "w") as f:
        json.dump(run_info, f, indent=2)

    print(
        f"[PF-J25] DONE in {wall_s:.2f}s — rows: off={len(off_rows)}, on={len(on_rows)}, "
        f"g1={len(g1_rows)}, g2={len(g2_rows)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
