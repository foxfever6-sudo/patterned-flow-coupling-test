"""PF-J21: Carrier Division by Length Scale (Toy Simulated N = 80 Spatial Ring).
Standalone amended pre-code protocol commit (Dove GO + Jessica explicit yes):
f22a5eda1b3c8a0af3e079349d8990a85a0e5556 (blob 2569f7cb2e1b135225f0164ab0843bb951cb4be3).
Calibration seeds: 13101-13110 (C1+C2 offline; O1+O2 online; zero C3 exposure).
Confirmatory test seeds: 13201-13240 (n = 40 fresh paired seeds, run once).
Stream RNG base: 1510000.
Does NOT reopen PF-J14, PF-J17, PF-J18, PF-J19, or PF-J20.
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

PROTOCOL_COMMIT = "f22a5eda1b3c8a0af3e079349d8990a85a0e5556"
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
DIAG80 = np.diag_indices(N)

CAL = list(range(13101, 13111))
TEST = list(range(13201, 13241))
STREAM_BASE = 1510000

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

G_GRID = [0.50, 0.75, 0.90, 0.98, 1.05, 1.25]
WS_GRID = [0.25, 0.50, 1.0]
Q_ONLINE = [1e-5, 1e-4, 1e-3, 1e-2, 1e-1]
MU_ONLINE = [0.05, 0.1, 0.3, 0.5, 1.0]
G2_LAMBDAS = [0.01, 0.1, 1.0, 10.0]

# Precomputed module & sub-bank masks (loc = i % 20)
MOD_IDX = np.array([i // N_MOD for i in range(N)], dtype=np.int64)
LOC_IDX = np.array([i % N_MOD for i in range(N)], dtype=np.int64)
MASK_A = LOC_IDX < 10
MASK_B = (LOC_IDX >= 10) & (LOC_IDX < 15)
MASK_C = LOC_IDX >= 15

# Exact deterministic B8 enumeration order per arm (12 ops x 6 g = 72 evals)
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
    """Exact B4 deterministic wiring RNG: ascending unit order, sorted pools,
    indices drawn before weights, continuous rng on rho < 1e-8 resample."""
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
                        [j for j in (list(range(20 * m, 20 * m + 10)) + list(range(20 * m + 15, 20 * m + 20))) if j != i]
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
    w_in_base = np.random.default_rng(seed).standard_normal(N)
    W_global = make_W(np.random.default_rng(seed * 10 + 1), "W_global")
    W_hier = make_W(np.random.default_rng(seed * 10 + 2), "W_hier")
    W_ring1 = make_W(np.random.default_rng(seed * 10 + 3), "W_ring1")
    graphs = {
        "W_global": (W_global, np.ascontiguousarray(W_global.T)),
        "W_hier": (W_hier, np.ascontiguousarray(W_hier.T)),
        "W_ring1": (W_ring1, np.ascontiguousarray(W_ring1.T)),
    }
    return w_in_base, graphs


def graph_edge_metrics(W, arm):
    """Descriptive G3 ring edge-distance summaries."""
    is_tanh = arm_tanh_mask(arm)
    rows, cols = np.nonzero(W)
    dists = np.array([ring_dist(int(r) // N_MOD, int(c) // N_MOD) for r, c in zip(rows, cols)], dtype=float)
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
    """Exact B5 ascending channel order m=0..3 & B6 ddof=0 standardization.
    Returns (U_mod[WASH+T, 80], y[T], (z_loc, z_dist, z_arch) or None).
    """
    bidx = ALL_BENCHES.index(bench)
    rng = np.random.default_rng(STREAM_BASE + seed * 37 + bidx * 131)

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

    # Precompute module-broadcast input matrix U_mod[WASH+T, 80]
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
        y_dist = np.tanh(2.0 * u[0, idx - 3] * u[2, idx - 3]) + np.tanh(2.0 * u[1, idx - 4] * u[3, idx - 4])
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
        y_dist = np.tanh(2.0 * u[0, idx - 4] * u[2, idx - 4]) + np.tanh(2.0 * u[1, idx - 6] * u[3, idx - 6])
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
        y_dist = np.tanh(2.0 * u[0, idx - 4] * u[2, idx - 4]) - np.tanh(2.0 * u[1, idx - 3] * u[3, idx - 3])
        y_arch = A[0][idx] + A[2][idx] - A[1][idx] - A[3][idx]
        zl, zd, za = z_std(y_loc), z_std(y_dist), z_std(y_arch)
        return U_mod, (zl + zd + za) * inv_sqrt3, (zl, zd, za)

    if bench == "O1_online_shift_white":
        A = [_archive(u[m], 0.96) for m in range(M)]
        i0, i1 = idx[:1000], idx[1000:]
        yl0 = (
            np.tanh(2.0 * u[0, i0 - 1] * u[0, i0 - 3])
            - np.tanh(2.0 * u[1, i0 - 1] * u[1, i0 - 3])
            + np.tanh(2.0 * u[2, i0 - 1] * u[2, i0 - 3])
            - np.tanh(2.0 * u[3, i0 - 1] * u[3, i0 - 3])
        )
        yd0 = np.tanh(2.0 * u[0, i0 - 3] * u[2, i0 - 3]) + np.tanh(2.0 * u[1, i0 - 4] * u[3, i0 - 4])
        ya0 = A[0][i0] - A[1][i0] + A[2][i0] - A[3][i0]

        yl1 = -(
            np.tanh(2.0 * u[0, i1 - 1] * u[0, i1 - 3])
            - np.tanh(2.0 * u[1, i1 - 1] * u[1, i1 - 3])
            + np.tanh(2.0 * u[2, i1 - 1] * u[2, i1 - 3])
            - np.tanh(2.0 * u[3, i1 - 1] * u[3, i1 - 3])
        )
        yd1 = np.tanh(2.0 * u[0, i1 - 5] * u[2, i1 - 5]) - np.tanh(2.0 * u[1, i1 - 6] * u[3, i1 - 6])
        ya1 = A[0][i1] + A[1][i1] - A[2][i1] - A[3][i1]

        y = np.empty(T, dtype=float)
        y[:1000] = (z_std(yl0) + z_std(yd0) + z_std(ya0)) * inv_sqrt3
        y[1000:] = (z_std(yl1) + z_std(yd1) + z_std(ya1)) * inv_sqrt3
        return U_mod, y, None

    if bench == "O2_online_shift_ar2":
        A = [_archive(u[m], 0.97) for m in range(M)]
        i0, i1 = idx[:1000], idx[1000:]
        yl0 = (
            np.tanh(2.0 * u[0, i0 - 2] * u[0, i0 - 5])
            - np.tanh(2.0 * u[1, i0 - 2] * u[1, i0 - 5])
            + np.tanh(2.0 * u[2, i0 - 2] * u[2, i0 - 5])
            - np.tanh(2.0 * u[3, i0 - 2] * u[3, i0 - 5])
        )
        yd0 = np.tanh(2.0 * u[0, i0 - 4] * u[2, i0 - 4]) + np.tanh(2.0 * u[1, i0 - 6] * u[3, i0 - 6])
        ya0 = A[0][i0] - A[1][i0] + A[2][i0] - A[3][i0]

        yl1 = -(
            np.tanh(2.0 * u[0, i1 - 2] * u[0, i1 - 5])
            - np.tanh(2.0 * u[1, i1 - 2] * u[1, i1 - 5])
            + np.tanh(2.0 * u[2, i1 - 2] * u[2, i1 - 5])
            - np.tanh(2.0 * u[3, i1 - 2] * u[3, i1 - 5])
        )
        yd1 = np.tanh(2.0 * u[0, i1 - 6] * u[2, i1 - 6]) - np.tanh(2.0 * u[1, i1 - 4] * u[3, i1 - 4])
        ya1 = A[0][i1] + A[1][i1] - A[2][i1] - A[3][i1]

        y = np.empty(T, dtype=float)
        y[:1000] = (z_std(yl0) + z_std(yd0) + z_std(ya0)) * inv_sqrt3
        y[1000:] = (z_std(yl1) + z_std(yd1) + z_std(ya1)) * inv_sqrt3
        return U_mod, y, None

    raise ValueError(bench)


def run_substrate_batch(arm, WT, w_in_base, U_mod, g_list, op):
    """Unified batched substrate update over g_list.
    Returns (S_all[G, T, N], clip_fracs[G], sub_clips_list[G] of (cl_A, cl_B, cl_C)).
    """
    G = len(g_list)
    g_col = np.asarray(g_list, dtype=float)[:, None]
    total_steps = WASH + T

    is_tanh = arm_tanh_mask(arm)
    is_lin = ~is_tanh
    n_lin = int(np.sum(is_lin))
    lin_A = is_lin & MASK_A
    lin_B = is_lin & MASK_B
    lin_C = is_lin & MASK_C
    n_lin_A = int(np.sum(lin_A))
    n_lin_B = int(np.sum(lin_B))
    n_lin_C = int(np.sum(lin_C))

    a_vec = arm_leak_vec(arm, op)[None, :]
    one_m_a = 1.0 - a_vec
    win = (float(op["win_scale"]) * w_in_base)[None, :]

    h = np.zeros((G, N), dtype=float)
    m = np.zeros((G, N), dtype=float)
    S_all = np.empty((G, T, N), dtype=float)
    clips_tot = np.zeros(G, dtype=np.int64)
    clips_A = np.zeros(G, dtype=np.int64)
    clips_B = np.zeros(G, dtype=np.int64)
    clips_C = np.zeros(G, dtype=np.int64)

    all_tanh = n_lin == 0
    all_lin = n_lin == N

    for t in range(total_steps):
        pre = (h @ WT) * g_col + win * U_mod[t]
        if all_tanh:
            act = np.tanh(pre)
        elif all_lin:
            cm = (pre > 10.0) | (pre < -10.0)
            if cm.any():
                clips_tot += cm.sum(axis=1)
                clips_A += cm[:, MASK_A].sum(axis=1)
                clips_B += cm[:, MASK_B].sum(axis=1)
                clips_C += cm[:, MASK_C].sum(axis=1)
                np.clip(pre, -10.0, 10.0, out=pre)
            act = pre
        else:
            pre_lin = pre[:, is_lin]
            cm = (pre_lin > 10.0) | (pre_lin < -10.0)
            if cm.any():
                clips_tot += cm.sum(axis=1)
                if n_lin_A > 0:
                    clips_A += ((pre[:, lin_A] > 10.0) | (pre[:, lin_A] < -10.0)).sum(axis=1)
                if n_lin_B > 0:
                    clips_B += ((pre[:, lin_B] > 10.0) | (pre[:, lin_B] < -10.0)).sum(axis=1)
                if n_lin_C > 0:
                    clips_C += ((pre[:, lin_C] > 10.0) | (pre[:, lin_C] < -10.0)).sum(axis=1)
            act = np.empty_like(pre)
            act[:, is_tanh] = np.tanh(pre[:, is_tanh])
            act[:, is_lin] = np.clip(pre_lin, -10.0, 10.0)

        h = one_m_a * h + a_vec * act
        m = 0.99 * m + 0.01 * h
        if t >= WASH:
            S_all[:, t - WASH, :] = h - m

    if n_lin == 0:
        clip_fracs = [0.0] * G
        sub_clips = [(0.0, 0.0, 0.0)] * G
    else:
        clip_fracs = (clips_tot / float(total_steps * n_lin)).tolist()
        sub_clips = []
        for gi in range(G):
            ca = float(clips_A[gi] / (total_steps * n_lin_A)) if n_lin_A > 0 else 0.0
            cb = float(clips_B[gi] / (total_steps * n_lin_B)) if n_lin_B > 0 else 0.0
            cc = float(clips_C[gi] / (total_steps * n_lin_C)) if n_lin_C > 0 else 0.0
            sub_clips.append((ca, cb, cc))
    return S_all, clip_fracs, sub_clips


def run_substrate(arm, WT, w_in_base, U_mod, g, op):
    S_all, cl, sc = run_substrate_batch(arm, WT, w_in_base, U_mod, [g], op)
    return S_all[0], cl[0], sc[0]


def r2_scalar(yhat, y):
    e = y - yhat
    mse = float(np.mean(e * e))
    var = max(float(np.mean((y - float(np.mean(y))) ** 2)), 1e-12)
    return float(1.0 - mse / var), mse


def score_offline_ridge(S, y, lam=1.0, zscore_train=False):
    Str, ytr = S[:900], y[:900]
    Ste, yte = S[1100:], y[1100:]
    if zscore_train:
        mu_tr = np.mean(Str, axis=0)
        sd_tr = np.maximum(np.std(Str, axis=0, ddof=0), 1e-12)
        Str = (Str - mu_tr) / sd_tr
        Ste = (Ste - mu_tr) / sd_tr
    A = Str.T @ Str + lam * np.eye(N, dtype=float)
    w = np.linalg.solve(A, Str.T @ ytr)
    yhat = Ste @ w
    return r2_scalar(yhat, yte)


def run_online(S, y, readout, q=None, mu=None):
    """Exact B7 no-intercept predict-before-update fixed_kalman / cont_nlms."""
    w = np.zeros(N, dtype=float)
    yhat = np.empty(T, dtype=float)
    if readout == "fixed_kalman":
        P = np.eye(N, dtype=float)
        for t in range(T):
            x = S[t]
            yh = float(x @ w)
            yhat[t] = yh
            e = float(y[t]) - yh
            P[DIAG80] += q
            Px = P @ x
            gain = Px / (1.0 + float(x @ Px))
            w += gain * e
            P -= np.outer(gain, Px)
    elif readout == "cont_nlms":
        for t in range(T):
            x = S[t]
            yh = float(x @ w)
            yhat[t] = yh
            e = float(y[t]) - yh
            w += (mu * e / (1e-8 + float(x @ x))) * x
    else:
        raise ValueError(readout)
    r2, mse = r2_scalar(yhat, y)
    b0, _ = r2_scalar(yhat[:1000], y[:1000])
    b1, _ = r2_scalar(yhat[1000:], y[1000:])
    return r2, mse, 0.5 * (b0 + b1), b0, b1


# ---- Part A & Part B Calibration (13101-13110 ONLY; ZERO C3 exposure) ----
CAL_DATA = []


def build_cal_data():
    CAL_DATA.clear()
    for s in CAL:
        w_in_base, graphs = make_seed_graphs(s)
        c1 = stream(s, "C1_multiscale_white")
        c2 = stream(s, "C2_multiscale_ar2")
        o1 = stream(s, "O1_online_shift_white")
        o2 = stream(s, "O2_online_shift_ar2")
        CAL_DATA.append((s, w_in_base, graphs, c1, c2, o1, o2))


def cal_part_a_job(args):
    arm, op_idx, op = args
    topo = ARM_TOPO[arm]
    G = len(G_GRID)
    r2_sum = np.zeros(G, dtype=float)
    clip_sum = np.zeros(G, dtype=float)
    cnt = 0
    for _s, w_in_base, graphs, (U1, y1, _), (U2, y2, _), _, _ in CAL_DATA:
        WT = graphs[topo][1]
        for U_mod, y in ((U1, y1), (U2, y2)):
            S_all, cl_l, _ = run_substrate_batch(arm, WT, w_in_base, U_mod, G_GRID, op)
            for gi in range(G):
                r2, _ = score_offline_ridge(S_all[gi], y, lam=1.0)
                r2_sum[gi] += r2
                clip_sum[gi] += cl_l[gi]
            cnt += 1
    out = []
    for gi, g in enumerate(G_GRID):
        mean_r2 = float(r2_sum[gi] / cnt)
        mean_clip = float(clip_sum[gi] / cnt)
        feas = mean_clip <= 0.01
        out.append((arm, op_idx, gi, op, g, mean_r2, mean_clip, feas))
    return out


def calibrate(pool):
    jobs = []
    for arm in ARMS:
        for op_idx, op in enumerate(OP_GRIDS[arm]):
            jobs.append((arm, op_idx, op))
    res_a = pool.map(cal_part_a_job, jobs)
    by_arm = {a: [] for a in ARMS}
    for chunk in res_a:
        for row in chunk:
            by_arm[row[0]].append(row)

    cal_info = {}
    for arm in ARMS:
        # Sort strictly by exact B8 enumeration order (op_idx, g_idx) so max() breaks ties first-wins
        rows = sorted(by_arm[arm], key=lambda r: (r[1], r[2]))
        feas_rows = [r for r in rows if r[7]]
        cal_feasible = len(feas_rows) > 0
        pool_rows = feas_rows if cal_feasible else rows
        best = max(pool_rows, key=lambda r: r[5])
        _a, op_idx, _gi, op_star, g_star, best_r2, best_clip, _f = best
        g_edge = bool(g_star in (G_GRID[0], G_GRID[-1]))

        # Part B: online readout calibration on O1 + O2 at frozen (op*, g*)
        topo = ARM_TOPO[arm]
        states_o = []
        for _s, w_in_base, graphs, _, _, (U1, y1, _), (U2, y2, _) in CAL_DATA:
            WT = graphs[topo][1]
            S1, _, _ = run_substrate(arm, WT, w_in_base, U1, g_star, op_star)
            S2, _, _ = run_substrate(arm, WT, w_in_base, U2, g_star, op_star)
            states_o.append((S1, y1, S2, y2))

        q_scores = {}
        for q in Q_ONLINE:
            vals = []
            for S1, y1, S2, y2 in states_o:
                _, _, eq1, _, _ = run_online(S1, y1, "fixed_kalman", q=q)
                _, _, eq2, _, _ = run_online(S2, y2, "fixed_kalman", q=q)
                vals.append(0.5 * (eq1 + eq2))
            q_scores[q] = float(np.mean(vals))
        q_star = max(Q_ONLINE, key=lambda q: q_scores[q])

        mu_scores = {}
        for mu in MU_ONLINE:
            vals = []
            for S1, y1, S2, y2 in states_o:
                _, _, eq1, _, _ = run_online(S1, y1, "cont_nlms", mu=mu)
                _, _, eq2, _, _ = run_online(S2, y2, "cont_nlms", mu=mu)
                vals.append(0.5 * (eq1 + eq2))
            mu_scores[mu] = float(np.mean(vals))
        mu_star = max(MU_ONLINE, key=lambda mu: mu_scores[mu])

        cal_info[arm] = dict(
            op_idx=op_idx,
            op=op_star,
            g_star=g_star,
            g_edge=g_edge,
            cal_feasible=cal_feasible,
            n_feasible_points=len(feas_rows),
            cal_evals_part_a=len(rows),
            cal_c1c2_r2=round(best_r2, 6),
            cal_clip_frac=round(best_clip, 6),
            q_star=q_star,
            q_edge=bool(q_star in (Q_ONLINE[0], Q_ONLINE[-1])),
            cal_o1o2_kal_eq=round(q_scores[q_star], 6),
            mu_star=mu_star,
            mu_edge=bool(mu_star in (MU_ONLINE[0], MU_ONLINE[-1])),
            cal_o1o2_nlms_eq=round(mu_scores[mu_star], 6),
        )
        print(
            f"CAL {arm:22s} | op={op_star} g*={g_star}(e={g_edge}, feas={cal_feasible} {len(feas_rows)}/{len(rows)}) "
            f"C1C2={best_r2:.4f} cl={best_clip:.5f} | q*={q_star}(e={cal_info[arm]['q_edge']}) O_kal={q_scores[q_star]:.4f} | "
            f"mu*={mu_star}(e={cal_info[arm]['mu_edge']}) O_nlms={mu_scores[mu_star]:.4f}",
            flush=True,
        )
    return cal_info


# ---- Confirmatory Test Sweep (13201-13240, run ONCE) ----
def eval_test_seed(args):
    seed, cal_info = args
    w_in_base, graphs = make_seed_graphs(seed)
    off_streams = {b: stream(seed, b) for b in OFFLINE_BENCHES}
    onl_streams = {b: stream(seed, b) for b in ONLINE_BENCHES}

    offline_rows = []
    online_rows = []
    g1_rows = []
    g2_rows = []

    for arm in ARMS:
        c = cal_info[arm]
        topo = ARM_TOPO[arm]
        W, WT = graphs[topo]
        mean_d, nl_d, d2_cnt = graph_edge_metrics(W, arm)

        # 1. Offline benchmarks (C1, C2, C3) + G1 component decomposition + G2 ridge sensitivity
        for bench in OFFLINE_BENCHES:
            U_mod, y, (zl, zd, za) = off_streams[bench]
            S, cl, (cl_A, cl_B, cl_C) = run_substrate(arm, WT, w_in_base, U_mod, c["g_star"], c["op"])
            r2, mse = score_offline_ridge(S, y, lam=1.0)
            offline_rows.append(
                dict(
                    seed=seed,
                    bench=bench,
                    arm=arm,
                    g=c["g_star"],
                    r2=r2,
                    mse=mse,
                    clip_frac=cl,
                    clip_A=cl_A,
                    clip_B=cl_B,
                    clip_C=cl_C,
                    sub_mac=1120,
                    readout_mac=0,
                    mac_step=1120,
                    nnz_W=NNZ,
                    memory_floats=880,
                    mean_edge_dist=round(mean_d, 6),
                    nl_edge_dist_sum=round(nl_d, 4),
                    d2_edges=d2_cnt,
                )
            )
            # Firewalled G1: component-wise decomposition on C1-C3
            for comp_name, y_comp in (("loc", zl), ("dist", zd), ("arch", za)):
                rc, mc = score_offline_ridge(S, y_comp, lam=1.0)
                g1_rows.append(
                    dict(seed=seed, bench=bench, arm=arm, component=comp_name, r2=rc, mse=mc)
                )
            # Firewalled G2: ridge & train-zscore sensitivity on C1 + C2
            if bench in ("C1_multiscale_white", "C2_multiscale_ar2"):
                for lam in G2_LAMBDAS:
                    rg, mg = score_offline_ridge(S, y, lam=lam, zscore_train=False)
                    g2_rows.append(
                        dict(seed=seed, bench=bench, arm=arm, variant=f"lam_{lam}", lam=lam, zscore=0, r2=rg, mse=mg)
                    )
                rz, mz = score_offline_ridge(S, y, lam=1.0, zscore_train=True)
                g2_rows.append(
                    dict(seed=seed, bench=bench, arm=arm, variant="zscore_lam_1.0", lam=1.0, zscore=1, r2=rz, mse=mz)
                )

        # 2. Online shift benchmarks (O1, O2) under locked fixed_kalman & firewalled cont_nlms
        for bench in ONLINE_BENCHES:
            U_mod, y, _ = onl_streams[bench]
            S, cl, (cl_A, cl_B, cl_C) = run_substrate(arm, WT, w_in_base, U_mod, c["g_star"], c["op"])
            for readout, pval, rd_mac, mem in (
                ("fixed_kalman", c["q_star"], 13040, 7360),
                ("cont_nlms", c["mu_star"], 320, 960),
            ):
                if readout == "fixed_kalman":
                    r2, mse, eq, b0, b1 = run_online(S, y, readout, q=pval)
                else:
                    r2, mse, eq, b0, b1 = run_online(S, y, readout, mu=pval)
                online_rows.append(
                    dict(
                        seed=seed,
                        bench=bench,
                        arm=arm,
                        readout=readout,
                        g=c["g_star"],
                        readout_param=pval,
                        r2=r2,
                        mse=mse,
                        eq=eq,
                        blk0_r2=b0,
                        blk1_r2=b1,
                        clip_frac=cl,
                        clip_A=cl_A,
                        clip_B=cl_B,
                        clip_C=cl_C,
                        sub_mac=1120,
                        readout_mac=rd_mac,
                        mac_step=1120 + rd_mac,
                        nnz_W=NNZ,
                        memory_floats=mem,
                        mean_edge_dist=round(mean_d, 6),
                        nl_edge_dist_sum=round(nl_d, 4),
                    )
                )

    return offline_rows, online_rows, g1_rows, g2_rows


def write_csv(path, rows):
    fields = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def verify_seed_13101_invariants():
    """Exact pre-sweep invariant checks including Dove N1 per-arm edge distances."""
    w_in_base, graphs = make_seed_graphs(13101)
    assert w_in_base.shape == (N,)
    for tname, (W, _WT) in graphs.items():
        assert W.shape == (N, N)
        assert int(np.count_nonzero(W)) == NNZ
        assert np.all(np.diag(W) == 0.0)
        assert np.all(np.count_nonzero(W, axis=1) == K_IN)
        rho = float(np.max(np.abs(np.linalg.eigvals(W))))
        assert abs(rho - 1.0) < 1e-10, f"{tname} rho={rho}"

    # Per-arm N1 checks: Arm 1 (W_hier) nl=0, Arm 2 (W_hier) nl=160, Arm 4 (W_ring1) nl=160 & d2=0
    md1, nl1, d2_1 = graph_edge_metrics(graphs["W_hier"][0], "carrier_hierarchy")
    md2, nl2, d2_2 = graph_edge_metrics(graphs["W_hier"][0], "carrier_inverted")
    md4, nl4, d2_4 = graph_edge_metrics(graphs["W_ring1"][0], "single_ring1_tanh")
    assert abs(md1 - 0.25) < 1e-12 and abs(md2 - 0.25) < 1e-12 and abs(md4 - 0.25) < 1e-12
    assert abs(nl1 - 0.0) < 1e-12 and abs(nl2 - 160.0) < 1e-12 and abs(nl4 - 160.0) < 1e-12
    assert d2_4 == 0 and d2_1 == 40 and d2_2 == 40

    # Component unit-variance balance check on C1-C3 & O1-O2
    for b in OFFLINE_BENCHES:
        U_mod, y, (zl, zd, za) = stream(13101, b)
        assert U_mod.shape == (WASH + T, N) and y.shape == (T,)
        for zc in (zl, zd, za):
            assert abs(float(np.mean(zc))) < 1e-10
            assert abs(float(np.std(zc, ddof=0)) - 1.0) < 1e-10
    for b in ONLINE_BENCHES:
        U_mod, y, _ = stream(13101, b)
        assert U_mod.shape == (WASH + T, N) and y.shape == (T,)

    print(
        f"INVARIANTS OK (seed 13101: nnz=640, k_in=8, diag=0, rho=1.0, "
        f"W_hier mean_d={md1:.4f} [Arm1 nl={nl1:.1f}, Arm2 nl={nl2:.1f}], "
        f"W_ring1 mean_d={md4:.4f} [Arm4 nl={nl4:.1f}, d2={d2_4}], 5 benches, 7 arms)",
        flush=True,
    )


def main():
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    verify_seed_13101_invariants()
    build_cal_data()
    n_workers = min(8, os.cpu_count() or 4)

    with Pool(processes=n_workers) as pool:
        cal_info = calibrate(pool)
        t_cal = time.time() - t0
        print(f"Calibration complete in {t_cal:.1f}s", flush=True)

        cal_payload = dict(
            protocol_commit=PROTOCOL_COMMIT,
            cal_seeds=CAL,
            test_seeds=[TEST[0], TEST[-1]],
            stream_base=STREAM_BASE,
            n_units=N,
            n_modules=M,
            nnz_W=NNZ,
            k_in=K_IN,
            g_grid=G_GRID,
            ws_grid=WS_GRID,
            q_online=Q_ONLINE,
            mu_online=MU_ONLINE,
            arms=cal_info,
        )
        with open(os.path.join(OUT, "calibration.json"), "w") as f:
            json.dump(cal_payload, f, indent=2)

        res = pool.map(eval_test_seed, [(s, cal_info) for s in TEST])

    offline_rows, online_rows, g1_rows, g2_rows = [], [], [], []
    for ofr, onr, r1, r2 in res:
        offline_rows.extend(ofr)
        online_rows.extend(onr)
        g1_rows.extend(r1)
        g2_rows.extend(r2)

    assert len(offline_rows) == len(TEST) * len(OFFLINE_BENCHES) * len(ARMS)         # 840
    assert len(online_rows) == len(TEST) * len(ONLINE_BENCHES) * len(ARMS) * 2       # 1120
    assert len(g1_rows) == len(TEST) * len(OFFLINE_BENCHES) * len(ARMS) * 3          # 2520
    assert len(g2_rows) == len(TEST) * 2 * len(ARMS) * (len(G2_LAMBDAS) + 1)         # 2800

    write_csv(os.path.join(OUT, "offline_trials.csv"), offline_rows)
    write_csv(os.path.join(OUT, "online_trials.csv"), online_rows)
    write_csv(os.path.join(OUT, "g1_component_trials.csv"), g1_rows)
    write_csv(os.path.join(OUT, "g2_ridge_sensitivity_trials.csv"), g2_rows)

    wall_s = time.time() - t0
    run_info = dict(
        protocol_commit=PROTOCOL_COMMIT,
        cal_seeds=f"{CAL[0]}..{CAL[-1]}",
        test_seeds=f"{TEST[0]}..{TEST[-1]}",
        stream_base=STREAM_BASE,
        n_workers=n_workers,
        offline_rows=len(offline_rows),
        online_rows=len(online_rows),
        g1_rows=len(g1_rows),
        g2_rows=len(g2_rows),
        cal_s=round(t_cal, 2),
        wall_s=round(wall_s, 2),
        deviations=[],
    )
    with open(os.path.join(OUT, "run_info.json"), "w") as f:
        json.dump(run_info, f, indent=2)

    print(
        f"DONE PF-J21 in {wall_s:.1f}s (cal {t_cal:.1f}s): "
        f"offline={len(offline_rows)}, online={len(online_rows)}, G1={len(g1_rows)}, G2={len(g2_rows)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
