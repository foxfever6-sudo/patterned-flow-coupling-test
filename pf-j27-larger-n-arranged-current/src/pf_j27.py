"""PF-J27: Larger-N Arranged-Current Flow vs Shuffled, Bidirectional, Global-Input & Small-N Controls.

Implements frozen pre-code GO protocol d0bcf880f2913b69ad6f220275a948ef73a457be
(pf-j27-larger-n-arranged-current/PROTOCOL.md, blob 5560322a2c192bb7e5a805528a5fbd788adf1d93)
verbatim on fresh seeds 19101-19110 (cal + seed-19101 invariants) and 19201-19240 (n=40 test),
STREAM_BASE = 2110000 with provably injective stream IDs 2110000 + seed * 100 + tag.
"""
from concurrent.futures import ProcessPoolExecutor
import csv
import json
import math
import os
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import numpy as np

BASE = os.path.join(os.path.dirname(__file__), "..")
RES = os.path.join(BASE, "results")
os.makedirs(RES, exist_ok=True)

PROTOCOL_COMMIT = "d0bcf880f2913b69ad6f220275a948ef73a457be"
PROTOCOL_BLOB = "5560322a2c192bb7e5a805528a5fbd788adf1d93"

STREAM_BASE = 2110000
CAL_SEEDS = list(range(19101, 19111))
TEST_SEEDS = list(range(19201, 19241))

L_STAGES = 20
L_TRAJ = 2240
WASH = 200
T_EVAL = 2000
BURN = 200

WF = math.sqrt(0.60)
WL = math.sqrt(0.30)
WS = math.sqrt(0.10)

H4 = np.array(
    [
        [1.0, 1.0, 1.0, 1.0],
        [1.0, -1.0, 1.0, -1.0],
        [1.0, 1.0, -1.0, -1.0],
        [1.0, -1.0, -1.0, 1.0],
    ],
    dtype=np.float64,
) / 2.0
H2 = np.array([[1.0, 1.0], [1.0, -1.0]], dtype=np.float64) / math.sqrt(2.0)

TANH_ARMS = [
    "arranged_current_n320",
    "shuffled_current_n320",
    "bidirectional_sym_n320",
    "random_global_n320",
    "arranged_current_n80",
    "shuffled_current_n80",
]
POS_ARMS = [
    "linear_shift_pos_ctrl_n320",
    "linear_shift_shuffled_n320",
]
ALL_ARMS = TANH_ARMS + POS_ARMS

OFFLINE_BENCHES = [
    "A1_clean_multilag",
    "A2_noisy_transit",
    "A3_untuned_mixed_stress",
]
ONLINE_BENCHES = [
    "O1_online_clean",
    "O2_online_noisy",
]
BENCH_IDX = {
    "A1_clean_multilag": 0,
    "A2_noisy_transit": 1,
    "A3_untuned_mixed_stress": 2,
    "O1_online_clean": 3,
    "O2_online_noisy": 4,
}

G_GRID = [0.30, 0.45, 0.60, 0.72, 0.80, 0.86, 0.90, 0.94, 0.97, 1.00, 1.04, 1.10, 1.20, 1.32, 1.45]
MU_GRID = [0.02, 0.05, 0.10, 0.20, 0.35, 0.50, 0.75, 1.00, 1.50]
G_POS_GRID = [0.80, 0.88, 0.93, 0.96, 0.98, 0.99]

D2_VARIANTS = [
    ("lam_0.01", 0.01, False),
    ("lam_0.1", 0.1, False),
    ("lam_1.0", 1.0, False),
    ("lam_10.0", 10.0, False),
    ("zscore_lam_1.0", 1.0, True),
]


def stream_rng(seed, tag):
    return np.random.default_rng(STREAM_BASE + seed * 100 + tag)


def z_std(v):
    arr = np.asarray(v, dtype=np.float64)
    m = float(np.mean(arr))
    sd = max(float(np.std(arr, ddof=0)), 1e-12)
    return (arr - m) / sd


def r2_scalar(yhat, y):
    y = np.asarray(y, dtype=np.float64)
    yhat = np.asarray(yhat, dtype=np.float64)
    mse = float(np.mean((y - yhat) ** 2))
    var = max(float(np.mean((y - float(np.mean(y))) ** 2)), 1e-12)
    return 1.0 - mse / var


def _build_arranged(N, rng):
    d = N // L_STAGES
    while True:
        W = np.zeros((N, N), dtype=np.float64)
        for s in range(L_STAGES):
            r0 = s * d
            p0 = ((s - 1) % L_STAGES) * d
            k0 = ((s - 10) % L_STAGES) * d
            perm = rng.permutation(d)
            for blk in range(d // 4):
                rows = r0 + np.arange(4 * blk, 4 * blk + 4)
                cols = p0 + perm[4 * blk : 4 * blk + 4]
                W[np.ix_(rows, cols)] = WF * H4
            for u in range(d):
                pool = [j for j in range(d) if j != u]
                js = rng.choice(pool, size=3, replace=False)
                vals = rng.standard_normal(3)
                vals = vals / max(float(np.linalg.norm(vals)), 1e-12) * WL
                W[r0 + u, r0 + js] = vals
            skip_perm = rng.permutation(d)
            signs = rng.choice([-1.0, 1.0], size=d)
            for u in range(d):
                W[r0 + u, k0 + skip_perm[u]] = WS * signs[u]
        rho = float(np.max(np.abs(np.linalg.eigvals(W))))
        if rho >= 1e-6:
            return W / rho


def _build_shuffled(W_ref, rng):
    N = W_ref.shape[0]
    while True:
        W = np.zeros((N, N), dtype=np.float64)
        for i in range(N):
            nz = W_ref[i, W_ref[i] != 0.0]
            pool = [j for j in range(N) if j != i]
            cols = rng.choice(pool, size=len(nz), replace=False)
            W[i, cols] = nz
        rho = float(np.max(np.abs(np.linalg.eigvals(W))))
        if rho >= 1e-6:
            return W / rho


def _build_bidir_320(rng):
    N, d = 320, 16
    scale_h2 = WF / math.sqrt(2.0)
    while True:
        W = np.zeros((N, N), dtype=np.float64)
        for s in range(L_STAGES):
            r0 = s * d
            p0 = ((s - 1) % L_STAGES) * d
            n0 = ((s + 1) % L_STAGES) * d
            k0 = ((s - 10) % L_STAGES) * d
            perm_p = rng.permutation(d)
            perm_n = rng.permutation(d)
            for blk in range(d // 2):
                rows = r0 + np.array([2 * blk, 2 * blk + 1])
                W[np.ix_(rows, p0 + perm_p[2 * blk : 2 * blk + 2])] = scale_h2 * H2
                W[np.ix_(rows, n0 + perm_n[2 * blk : 2 * blk + 2])] = scale_h2 * H2
            for u in range(d):
                pool = [j for j in range(d) if j != u]
                js = rng.choice(pool, size=3, replace=False)
                vals = rng.standard_normal(3)
                vals = vals / max(float(np.linalg.norm(vals)), 1e-12) * WL
                W[r0 + u, r0 + js] = vals
            skip_perm = rng.permutation(d)
            signs = rng.choice([-1.0, 1.0], size=d)
            for u in range(d):
                W[r0 + u, k0 + skip_perm[u]] = WS * signs[u]
        rho = float(np.max(np.abs(np.linalg.eigvals(W))))
        if rho >= 1e-6:
            return W / rho


def _build_random_global_320(rng):
    W_in_global = 0.25 * rng.standard_normal((320, 4))
    while True:
        W = np.zeros((320, 320), dtype=np.float64)
        for i in range(320):
            pool = [j for j in range(320) if j != i]
            cols = rng.choice(pool, size=8, replace=False)
            vals = rng.standard_normal(8)
            vals = vals / max(float(np.linalg.norm(vals)), 1e-12)
            W[i, cols] = vals
        rho = float(np.max(np.abs(np.linalg.eigvals(W))))
        if rho >= 1e-6:
            return W / rho, W_in_global


def _build_pos_ctrl_320(rng):
    N, d = 320, 16
    W = np.zeros((N, N), dtype=np.float64)
    for s in range(L_STAGES):
        r0 = s * d
        p0 = ((s - 1) % L_STAGES) * d
        perm = rng.permutation(d)
        for blk in range(4):
            rows = r0 + np.arange(4 * blk, 4 * blk + 4)
            cols = p0 + perm[4 * blk : 4 * blk + 4]
            W[np.ix_(rows, cols)] = H4
    return W


def build_seed_architectures(seed):
    # tag = 1: N=320 Stage-0 W_in and shared bias b_320
    rng1 = stream_rng(seed, 1)
    W_in_320_s0 = np.zeros((320, 4), dtype=np.float64)
    for c in range(4):
        W_in_320_s0[4 * c : 4 * (c + 1), c] = 0.50 * rng1.standard_normal(4)
    b_320 = 0.40 * rng1.standard_normal(320)

    # tag = 2..5: N=320 matrices
    W_arr_320 = _build_arranged(320, stream_rng(seed, 2))
    W_shuf_320 = _build_shuffled(W_arr_320, stream_rng(seed, 3))
    W_bidir_320 = _build_bidir_320(stream_rng(seed, 4))
    W_rglob_320, W_in_320_glob = _build_random_global_320(stream_rng(seed, 5))

    # tag = 6: N=80 Stage-0 W_in and shared bias b_80
    rng6 = stream_rng(seed, 6)
    W_in_80_s0 = np.zeros((80, 4), dtype=np.float64)
    for c in range(4):
        W_in_80_s0[c, c] = 0.50 * float(rng6.standard_normal())
    b_80 = 0.40 * rng6.standard_normal(80)

    # tag = 7..8: N=80 matrices
    W_arr_80 = _build_arranged(80, stream_rng(seed, 7))
    W_shuf_80 = _build_shuffled(W_arr_80, stream_rng(seed, 8))

    # tag = 9..10: AC0 positive-control pair
    W_pos_320 = _build_pos_ctrl_320(stream_rng(seed, 9))
    W_pos_shuf_320 = _build_shuffled(W_pos_320, stream_rng(seed, 10))
    b_zero_320 = np.zeros(320, dtype=np.float64)

    return {
        "arranged_current_n320": (W_arr_320, W_in_320_s0, b_320, "tanh"),
        "shuffled_current_n320": (W_shuf_320, W_in_320_s0, b_320, "tanh"),
        "bidirectional_sym_n320": (W_bidir_320, W_in_320_s0, b_320, "tanh"),
        "random_global_n320": (W_rglob_320, W_in_320_glob, b_320, "tanh"),
        "arranged_current_n80": (W_arr_80, W_in_80_s0, b_80, "tanh"),
        "shuffled_current_n80": (W_shuf_80, W_in_80_s0, b_80, "tanh"),
        "linear_shift_pos_ctrl_n320": (W_pos_320, W_in_320_s0, b_zero_320, "clip"),
        "linear_shift_shuffled_n320": (W_pos_shuf_320, W_in_320_s0, b_zero_320, "clip"),
    }


def _gen_ar2(rng):
    eps = rng.standard_normal(L_TRAJ + BURN)
    v = np.zeros(L_TRAJ + BURN, dtype=np.float64)
    for i in range(2, L_TRAJ + BURN):
        v[i] = 0.45 * v[i - 1] - 0.25 * v[i - 2] + eps[i]
    return z_std(v[BURN:])


def _gen_harm(rng, omega):
    ea = rng.standard_normal(L_TRAJ + BURN)
    eb = rng.standard_normal(L_TRAJ + BURN)
    sc = math.sqrt(1.0 - 0.98 * 0.98)
    a = np.zeros(L_TRAJ + BURN, dtype=np.float64)
    b = np.zeros(L_TRAJ + BURN, dtype=np.float64)
    a[0] = sc * ea[0]
    b[0] = sc * eb[0]
    for i in range(1, L_TRAJ + BURN):
        a[i] = 0.98 * a[i - 1] + sc * ea[i]
        b[i] = 0.98 * b[i - 1] + sc * eb[i]
    t_idx = np.arange(L_TRAJ, dtype=np.float64)
    raw = a[BURN:] * np.cos(omega * t_idx) + b[BURN:] * np.sin(omega * t_idx)
    return z_std(raw)


def _slice_xi_80(xi_320):
    if xi_320 is None:
        return None
    xi_80 = np.empty((xi_320.shape[0], 80), dtype=np.float64)
    for s in range(L_STAGES):
        xi_80[:, 4 * s : 4 * (s + 1)] = xi_320[:, 16 * s : 16 * s + 4]
    return xi_80


def build_benchmark(seed, bench_name):
    bidx = BENCH_IDX[bench_name]
    rng = stream_rng(seed, 20 + bidx)
    U = np.zeros((L_TRAJ, 4), dtype=np.float64)

    if bench_name == "A3_untuned_mixed_stress":
        U[:, 0] = _gen_ar2(rng)
        U[:, 1] = _gen_harm(rng, math.pi / 10.0)
        U[:, 2] = _gen_ar2(rng)
        U[:, 3] = _gen_harm(rng, 3.0 * math.pi / 20.0)
    else:
        for c in range(4):
            U[:, c] = _gen_ar2(rng)

    sigma_x = 0.05 if bench_name in ("A2_noisy_transit", "A3_untuned_mixed_stress", "O2_online_noisy") else 0.0
    xi_320 = rng.standard_normal((WASH + T_EVAL, 320)) if sigma_x > 0.0 else None
    xi_80 = _slice_xi_80(xi_320)

    idx = np.arange(WASH, WASH + T_EVAL)
    i0 = np.arange(WASH, WASH + 1000)
    i1 = np.arange(WASH + 1000, WASH + T_EVAL)

    if bench_name == "A1_clean_multilag":
        y_short = z_std(0.50 * (U[idx - 2, 0] * U[idx - 3, 1]) + 0.50 * (U[idx - 2, 2] ** 2 - U[idx - 4, 3] ** 2))
        y_mid = z_std(0.50 * np.tanh(1.5 * U[idx - 8, 0] * U[idx - 10, 2]) + 0.50 * (U[idx - 9, 1] - U[idx - 11, 3]))
        y_lin_lag = z_std(0.25 * (U[idx - 14, 0] + U[idx - 15, 1] + U[idx - 16, 2] + U[idx - 18, 3]))
        y_long = z_std(0.75 * y_lin_lag + 0.25 * z_std(np.tanh(1.5 * U[idx - 14, 0] * U[idx - 16, 2])))
        y_comp = (y_short + y_mid + y_long) / math.sqrt(3.0)
        return {
            "U": U,
            "sigma_x": sigma_x,
            "xi_320": xi_320,
            "xi_80": xi_80,
            "y_short": y_short,
            "y_mid": y_mid,
            "y_lin_lag": y_lin_lag,
            "y_long": y_long,
            "y_comp": y_comp,
        }
    if bench_name == "A2_noisy_transit":
        y_short = z_std(0.50 * (U[idx - 3, 1] * U[idx - 4, 2]) + 0.50 * (U[idx - 3, 0] ** 2 - U[idx - 5, 3] ** 2))
        y_mid = z_std(0.50 * np.tanh(1.5 * U[idx - 9, 1] * U[idx - 11, 3]) + 0.50 * (U[idx - 10, 0] - U[idx - 12, 2]))
        y_lin_lag = z_std(0.25 * (U[idx - 13, 0] + U[idx - 15, 1] + U[idx - 16, 2] + U[idx - 17, 3]))
        y_long = z_std(0.75 * y_lin_lag + 0.25 * z_std(np.tanh(1.5 * U[idx - 13, 1] * U[idx - 17, 3])))
        y_comp = (y_short + y_mid + y_long) / math.sqrt(3.0)
        return {
            "U": U,
            "sigma_x": sigma_x,
            "xi_320": xi_320,
            "xi_80": xi_80,
            "y_short": y_short,
            "y_mid": y_mid,
            "y_lin_lag": y_lin_lag,
            "y_long": y_long,
            "y_comp": y_comp,
        }
    if bench_name == "A3_untuned_mixed_stress":
        y_short = z_std(0.50 * (U[idx - 4, 0] * U[idx - 5, 2]) + 0.50 * (U[idx - 4, 1] ** 2 - U[idx - 6, 3] ** 2))
        y_mid = z_std(0.50 * np.tanh(1.5 * U[idx - 10, 0] * U[idx - 12, 3]) + 0.50 * (U[idx - 11, 1] - U[idx - 13, 2]))
        y_long = z_std(
            0.20 * U[idx - 15, 0]
            + 0.20 * U[idx - 16, 1]
            + 0.20 * U[idx - 17, 2]
            + 0.20 * U[idx - 19, 3]
            + 0.20 * np.tanh(1.5 * U[idx - 15, 0] * U[idx - 18, 2])
        )
        y_comp = (y_short + y_mid + y_long) / math.sqrt(3.0)
        return {
            "U": U,
            "sigma_x": sigma_x,
            "xi_320": xi_320,
            "xi_80": xi_80,
            "y_short": y_short,
            "y_mid": y_mid,
            "y_long": y_long,
            "y_comp": y_comp,
        }
    if bench_name == "O1_online_clean":
        y = np.zeros(T_EVAL, dtype=np.float64)
        y[:1000] = (
            z_std(0.50 * U[i0 - 3, 0] * U[i0 - 4, 1] + 0.50 * (U[i0 - 2, 2] ** 2 - U[i0 - 3, 3] ** 2))
            + z_std(0.50 * U[i0 - 10, 0] + 0.50 * U[i0 - 14, 2])
            + z_std(0.50 * U[i0 - 15, 1] + 0.50 * U[i0 - 17, 3])
        ) / math.sqrt(3.0)
        y[1000:] = (
            z_std(0.50 * U[i1 - 3, 2] * U[i1 - 5, 3] + 0.50 * (U[i1 - 3, 0] ** 2 - U[i1 - 4, 1] ** 2))
            + z_std(-0.50 * U[i1 - 11, 1] + 0.50 * U[i1 - 15, 3])
            + z_std(0.50 * U[i1 - 14, 0] - 0.50 * U[i1 - 16, 2])
        ) / math.sqrt(3.0)
        return {"U": U, "sigma_x": sigma_x, "xi_320": xi_320, "xi_80": xi_80, "y": y}
    if bench_name == "O2_online_noisy":
        y = np.zeros(T_EVAL, dtype=np.float64)
        y[:1000] = (
            z_std(0.50 * U[i0 - 4, 0] * U[i0 - 5, 1] + 0.50 * (U[i0 - 3, 2] ** 2 - U[i0 - 4, 3] ** 2))
            + z_std(0.50 * U[i0 - 11, 0] + 0.50 * U[i0 - 15, 2])
            + z_std(0.50 * U[i0 - 16, 1] + 0.50 * U[i0 - 18, 3])
        ) / math.sqrt(3.0)
        y[1000:] = (
            z_std(0.50 * U[i1 - 4, 2] * U[i1 - 6, 3] + 0.50 * (U[i1 - 4, 0] ** 2 - U[i1 - 5, 1] ** 2))
            + z_std(-0.50 * U[i1 - 12, 1] + 0.50 * U[i1 - 16, 3])
            + z_std(0.50 * U[i1 - 15, 0] - 0.50 * U[i1 - 17, 2])
        ) / math.sqrt(3.0)
        return {"U": U, "sigma_x": sigma_x, "xi_320": xi_320, "xi_80": xi_80, "y": y}
    raise ValueError(bench_name)


def run_reservoir(W, W_in, b, act, g, U, sigma_x, xi):
    N = W.shape[0]
    drive = U[: WASH + T_EVAL] @ W_in.T + b[None, :]
    if sigma_x > 0.0 and xi is not None:
        drive = drive + sigma_x * xi
    gW = g * W
    S = np.empty((T_EVAL, N), dtype=np.float64)
    x = np.zeros(N, dtype=np.float64)
    if act == "tanh":
        for t in range(WASH + T_EVAL):
            x = np.tanh(gW @ x + drive[t])
            if t >= WASH:
                S[t - WASH] = x
        return S, 0.0
    else:
        clip_hits = 0
        for t in range(WASH + T_EVAL):
            z = gW @ x + drive[t]
            if t >= WASH:
                clip_hits += int(np.sum(np.abs(z) >= 10.0))
            x = np.clip(z, -10.0, 10.0)
            if t >= WASH:
                S[t - WASH] = x
        clip_frac = float(clip_hits) / float(T_EVAL * N)
        return S, clip_frac


def ridge_r2(S, y, lam=1.0, zscore=False):
    Xtr = S[:900]
    Xte = S[1100:2000]
    ytr = y[:900]
    yte = y[1100:2000]
    if zscore:
        mu = np.mean(Xtr, axis=0)
        sd = np.maximum(np.std(Xtr, axis=0, ddof=0), 1e-12)
        Xtr = (Xtr - mu) / sd
        Xte = (Xte - mu) / sd
    N = Xtr.shape[1]
    A = Xtr.T @ Xtr
    A.flat[:: N + 1] += lam
    w = np.linalg.solve(A, Xtr.T @ ytr)
    return r2_scalar(Xte @ w, yte)


def ridge_multi_r2(S, ys, lam=1.0):
    Xtr = S[:900]
    Xte = S[1100:2000]
    N = Xtr.shape[1]
    A = Xtr.T @ Xtr
    A.flat[:: N + 1] += lam
    Ytr = np.column_stack([y[:900] for y in ys])
    W_out = np.linalg.solve(A, Xtr.T @ Ytr)
    Yhat = Xte @ W_out
    return [r2_scalar(Yhat[:, k], ys[k][1100:2000]) for k in range(len(ys))]


def cont_nlms_r2(S, y, mu):
    N = S.shape[1]
    w = np.zeros(N, dtype=np.float64)
    yh = np.empty(T_EVAL, dtype=np.float64)
    for t in range(T_EVAL):
        xt = S[t]
        pred = float(np.dot(xt, w))
        yh[t] = pred
        err = float(y[t]) - pred
        denom = 1.0 + float(np.dot(xt, xt))
        w += (mu / denom) * err * xt
    r0 = r2_scalar(yh[:1000], y[:1000])
    r1 = r2_scalar(yh[1000:], y[1000:])
    return 0.5 * (r0 + r1), r0, r1


def stage16_rms_ratio(S):
    N = S.shape[1]
    d = N // L_STAGES
    r0 = float(np.sqrt(np.mean(S[:, :d] ** 2)))
    r16 = float(np.sqrt(np.mean(S[:, 16 * d : 17 * d] ** 2)))
    return r16 / max(r0, 1e-12)


def verify_seed_19101_invariants():
    seed = 19101
    archs = build_seed_architectures(seed)
    inv = {"seed": seed, "arms": {}, "benchmarks": {}}

    expected = {
        "arranged_current_n320": (320, 2560, 8, 16),
        "shuffled_current_n320": (320, 2560, 8, 16),
        "bidirectional_sym_n320": (320, 2560, 8, 16),
        "random_global_n320": (320, 2560, 8, 1280),
        "arranged_current_n80": (80, 640, 8, 4),
        "shuffled_current_n80": (80, 640, 8, 4),
        "linear_shift_pos_ctrl_n320": (320, 1280, 4, 16),
        "linear_shift_shuffled_n320": (320, 1280, 4, 16),
    }

    for arm in ALL_ARMS:
        W, W_in, b, _ = archs[arm]
        N_exp, nnz_exp, kin_exp, win_exp = expected[arm]
        assert W.shape == (N_exp, N_exp)
        nnz = int(np.count_nonzero(W))
        assert nnz == nnz_exp, f"{arm}: nnz={nnz} != {nnz_exp}"
        row_deg = np.count_nonzero(W, axis=1)
        assert int(np.min(row_deg)) == kin_exp and int(np.max(row_deg)) == kin_exp
        assert float(np.max(np.abs(np.diag(W)))) == 0.0
        rho = float(np.max(np.abs(np.linalg.eigvals(W))))
        assert abs(rho - 1.0) < 1e-10, f"{arm}: rho={rho}"
        nnz_win = int(np.count_nonzero(W_in))
        assert nnz_win == win_exp, f"{arm}: nnz_win={nnz_win} != {win_exp}"
        assert np.all(np.isfinite(W)) and np.all(np.isfinite(W_in)) and np.all(np.isfinite(b))
        op_norm = float(np.linalg.svd(W, compute_uv=False)[0])
        frob_norm = float(np.linalg.norm(W) / math.sqrt(N_exp))
        entry = {
            "N": N_exp,
            "nnz_W": nnz,
            "k_in": kin_exp,
            "diag_zero": True,
            "rho": rho,
            "nnz_W_in": nnz_win,
            "op_norm_W": op_norm,
            "frob_per_sqrtN": frob_norm,
        }
        if arm == "linear_shift_pos_ctrl_n320":
            orth_err = float(np.max(np.abs(W.T @ W - np.eye(320))))
            assert orth_err < 1e-12, f"pos_ctrl orth_err={orth_err}"
            entry["orth_err_WTW_minus_I"] = orth_err
        inv["arms"][arm] = entry

    for bname in OFFLINE_BENCHES:
        b = build_benchmark(seed, bname)
        b_info = {}
        for key in ("y_short", "y_mid", "y_long", "y_lin_lag"):
            if key in b:
                sd = float(np.std(b[key], ddof=0))
                assert abs(sd - 1.0) < 1e-10, f"{bname} {key} sd={sd}"
                assert np.all(np.isfinite(b[key]))
                b_info[f"{key}_std"] = sd
        inv["benchmarks"][bname] = b_info

    for bname in ONLINE_BENCHES:
        b = build_benchmark(seed, bname)
        assert np.all(np.isfinite(b["y"]))
        inv["benchmarks"][bname] = {"len": int(len(b["y"])), "std": float(np.std(b["y"], ddof=0))}

    # Verify all 750 RNG IDs unique
    all_ids = [
        STREAM_BASE + s * 100 + tag
        for s in (CAL_SEEDS + TEST_SEEDS)
        for tag in (list(range(1, 11)) + list(range(20, 25)))
    ]
    assert len(all_ids) == 750 and len(set(all_ids)) == 750
    inv["rng_ids_unique"] = len(set(all_ids))
    inv["rng_id_range"] = [min(all_ids), max(all_ids)]
    return inv


def _cal_offline_seed(seed):
    archs = build_seed_architectures(seed)
    b_a1 = build_benchmark(seed, "A1_clean_multilag")
    b_a2 = build_benchmark(seed, "A2_noisy_transit")
    out = {}
    for arm in TANH_ARMS:
        W, W_in, b_vec, act = archs[arm]
        N = W.shape[0]
        xi1 = b_a1["xi_320"] if N == 320 else b_a1["xi_80"]
        xi2 = b_a2["xi_320"] if N == 320 else b_a2["xi_80"]
        arm_res = {}
        for g in G_GRID:
            S1, _ = run_reservoir(W, W_in, b_vec, act, g, b_a1["U"], b_a1["sigma_x"], xi1)
            S2, _ = run_reservoir(W, W_in, b_vec, act, g, b_a2["U"], b_a2["sigma_x"], xi2)
            r1 = ridge_r2(S1, b_a1["y_comp"], lam=1.0)
            r2 = ridge_r2(S2, b_a2["y_comp"], lam=1.0)
            arm_res[g] = (0.5 * (r1 + r2), 0.0)
        out[arm] = arm_res
    for arm in POS_ARMS:
        W, W_in, b_vec, act = archs[arm]
        arm_res = {}
        for g in G_POS_GRID:
            S1, c1 = run_reservoir(W, W_in, b_vec, act, g, b_a1["U"], b_a1["sigma_x"], b_a1["xi_320"])
            S2, c2 = run_reservoir(W, W_in, b_vec, act, g, b_a2["U"], b_a2["sigma_x"], b_a2["xi_320"])
            r1 = ridge_r2(S1, b_a1["y_lin_lag"], lam=1.0)
            r2 = ridge_r2(S2, b_a2["y_lin_lag"], lam=1.0)
            arm_res[g] = (0.5 * (r1 + r2), 0.5 * (c1 + c2))
        out[arm] = arm_res
    return seed, out


def _cal_online_seed(args):
    seed, g_stars = args
    archs = build_seed_architectures(seed)
    b_o1 = build_benchmark(seed, "O1_online_clean")
    out = {}
    for arm in TANH_ARMS:
        W, W_in, b_vec, act = archs[arm]
        N = W.shape[0]
        xi1 = b_o1["xi_320"] if N == 320 else b_o1["xi_80"]
        S1, _ = run_reservoir(W, W_in, b_vec, act, g_stars[arm], b_o1["U"], b_o1["sigma_x"], xi1)
        arm_res = {}
        for mu in MU_GRID:
            req, _, _ = cont_nlms_r2(S1, b_o1["y"], mu)
            arm_res[mu] = req
        out[arm] = arm_res
    return seed, out


def run_calibration(n_workers):
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        off_results = list(ex.map(_cal_offline_seed, CAL_SEEDS))

    score_rows = []
    cal = {
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_blob": PROTOCOL_BLOB,
        "cal_seeds": list(CAL_SEEDS),
        "arms": {},
    }
    g_stars = {}
    eval_configs = {arm: [] for arm in ALL_ARMS}

    for arm in TANH_ARMS:
        best_g = None
        best_sc = -1e18
        for g in G_GRID:
            sc = float(np.mean([r[arm][g][0] for _, r in off_results]))
            eval_configs[arm].append(("offline_g", g, None))
            score_rows.append(
                {
                    "arm": arm,
                    "stage": "offline_g",
                    "g": g,
                    "mu": "",
                    "cal_score": sc,
                    "clip_frac": 0.0,
                }
            )
            if sc > best_sc:
                best_sc = sc
                best_g = g
        g_stars[arm] = best_g
        cal["arms"][arm] = {
            "g_star": best_g,
            "cal_offline_r2": best_sc,
            "g_edge": bool(best_g in (G_GRID[0], G_GRID[-1])),
        }

    for arm in POS_ARMS:
        cands = []
        for g in G_POS_GRID:
            sc = float(np.mean([r[arm][g][0] for _, r in off_results]))
            cf = float(np.mean([r[arm][g][1] for _, r in off_results]))
            eval_configs[arm].append(("ac0_pos_g", g, None))
            score_rows.append(
                {
                    "arm": arm,
                    "stage": "ac0_pos_g",
                    "g": g,
                    "mu": "",
                    "cal_score": sc,
                    "clip_frac": cf,
                }
            )
            cands.append((g, sc, cf))
        valid = [c for c in cands if c[2] <= 0.01]
        if valid:
            best_g, best_sc, best_cf = valid[0]
            for g, sc, cf in valid[1:]:
                if sc > best_sc:
                    best_g, best_sc, best_cf = g, sc, cf
        else:
            best_g, best_sc, best_cf = cands[0]
            for g, sc, cf in cands[1:]:
                if (cf < best_cf) or (cf == best_cf and sc > best_sc):
                    best_g, best_sc, best_cf = g, sc, cf
        g_stars[arm] = best_g
        cal["arms"][arm] = {
            "g_star": best_g,
            "cal_ac0_r2": best_sc,
            "cal_ac0_clip_frac": best_cf,
            "g_edge_telemetry": bool(best_g in (G_POS_GRID[0], G_POS_GRID[-1])),
            "cal_evals_total": len(eval_configs[arm]),
            "cal_evals_distinct": len(set(eval_configs[arm])),
        }

    # Stage 2: Online cont_nlms mu calibration on O1_online_clean only
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        on_results = list(ex.map(_cal_online_seed, [(s, g_stars) for s in CAL_SEEDS]))

    for arm in TANH_ARMS:
        best_mu = None
        best_sc = -1e18
        for mu in MU_GRID:
            sc = float(np.mean([r[arm][mu] for _, r in on_results]))
            eval_configs[arm].append(("online_mu", g_stars[arm], mu))
            score_rows.append(
                {
                    "arm": arm,
                    "stage": "online_mu",
                    "g": g_stars[arm],
                    "mu": mu,
                    "cal_score": sc,
                    "clip_frac": 0.0,
                }
            )
            if sc > best_sc:
                best_sc = sc
                best_mu = mu
        cal["arms"][arm]["mu_star"] = best_mu
        cal["arms"][arm]["cal_online_o1_r2"] = best_sc
        cal["arms"][arm]["mu_edge"] = bool(best_mu in (MU_GRID[0], MU_GRID[-1]))
        # Live runtime tallies (not hardcoded constants)
        cal["arms"][arm]["cal_evals_total"] = len(eval_configs[arm])
        cal["arms"][arm]["cal_evals_distinct"] = len(set(eval_configs[arm]))

    return cal, score_rows


def _eval_test_seed(args):
    seed, cal_arms = args
    archs = build_seed_architectures(seed)
    benches = {bn: build_benchmark(seed, bn) for bn in (OFFLINE_BENCHES + ONLINE_BENCHES)}

    w_norms = {}
    for arm in ALL_ARMS:
        W = archs[arm][0]
        N = W.shape[0]
        w_norms[arm] = (
            float(np.linalg.svd(W, compute_uv=False)[0]),
            float(np.linalg.norm(W) / math.sqrt(N)),
        )

    offline_rows = []
    comp_rows = []
    d2_rows = []
    ac0_rows = []
    online_rows = []

    for arm in TANH_ARMS:
        W, W_in, b_vec, act = archs[arm]
        N = W.shape[0]
        g = cal_arms[arm]["g_star"]
        mu = cal_arms[arm]["mu_star"]
        op_n, fr_n = w_norms[arm]

        for bname in OFFLINE_BENCHES:
            b = benches[bname]
            xi = b["xi_320"] if N == 320 else b["xi_80"]
            S, _ = run_reservoir(W, W_in, b_vec, act, g, b["U"], b["sigma_x"], xi)
            r_comp, r_sh, r_mid, r_lng = ridge_multi_r2(
                S, [b["y_comp"], b["y_short"], b["y_mid"], b["y_long"]], lam=1.0
            )
            slope = float(np.mean(1.0 - S * S))
            s16_rat = stage16_rms_ratio(S)
            offline_rows.append(
                {
                    "seed": seed,
                    "arm": arm,
                    "bench": bname,
                    "r2_comp": r_comp,
                    "r2_short": r_sh,
                    "r2_mid": r_mid,
                    "r2_long": r_lng,
                    "mean_tanh_slope": slope,
                    "stage16_rms_ratio": s16_rat,
                    "w_op_norm": op_n,
                    "w_frob_norm": fr_n,
                }
            )
            comp_rows.append(
                {
                    "seed": seed,
                    "arm": arm,
                    "bench": bname,
                    "r2_short": r_sh,
                    "r2_mid": r_mid,
                    "r2_long": r_lng,
                    "r2_comp": r_comp,
                }
            )
            if bname in ("A1_clean_multilag", "A2_noisy_transit"):
                for vname, lam_v, zsc in D2_VARIANTS:
                    rv = r_comp if (lam_v == 1.0 and not zsc) else ridge_r2(S, b["y_comp"], lam=lam_v, zscore=zsc)
                    d2_rows.append(
                        {
                            "seed": seed,
                            "arm": arm,
                            "bench": bname,
                            "variant": vname,
                            "r2_comp": rv,
                        }
                    )

        for bname in ONLINE_BENCHES:
            b = benches[bname]
            xi = b["xi_320"] if N == 320 else b["xi_80"]
            S, _ = run_reservoir(W, W_in, b_vec, act, g, b["U"], b["sigma_x"], xi)
            r_eq, r_b0, r_b1 = cont_nlms_r2(S, b["y"], mu)
            slope = float(np.mean(1.0 - S * S))
            online_rows.append(
                {
                    "seed": seed,
                    "arm": arm,
                    "bench": bname,
                    "r2_eq": r_eq,
                    "r2_blk0": r_b0,
                    "r2_blk1": r_b1,
                    "mean_tanh_slope": slope,
                }
            )

    for arm in POS_ARMS:
        W, W_in, b_vec, act = archs[arm]
        g = cal_arms[arm]["g_star"]
        op_n, fr_n = w_norms[arm]
        for bname in ("A1_clean_multilag", "A2_noisy_transit"):
            b = benches[bname]
            S, cfrac = run_reservoir(W, W_in, b_vec, act, g, b["U"], b["sigma_x"], b["xi_320"])
            r_lin = ridge_r2(S, b["y_lin_lag"], lam=1.0)
            s16_rat = stage16_rms_ratio(S)
            ac0_rows.append(
                {
                    "seed": seed,
                    "arm": arm,
                    "bench": bname,
                    "r2_lin_lag": r_lin,
                    "clip_frac": cfrac,
                    "stage16_rms_ratio": s16_rat,
                    "w_op_norm": op_n,
                    "w_frob_norm": fr_n,
                }
            )

    return offline_rows, comp_rows, d2_rows, ac0_rows, online_rows


def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def main():
    t0 = time.time()
    n_workers = min(4, os.cpu_count() or 1)
    print(f"[PF-J27] Verifying seed-19101 invariants (n_workers={n_workers})...", flush=True)
    invariants = verify_seed_19101_invariants()
    print("[PF-J27] Seed-19101 invariants PASSED.", flush=True)

    print("[PF-J27] Running calibration on seeds 19101..19110 (A1+A2 offline, O1 online)...", flush=True)
    t_cal0 = time.time()
    cal, score_rows = run_calibration(n_workers)
    cal_s = time.time() - t_cal0
    print(f"[PF-J27] Calibration complete in {cal_s:.2f}s.", flush=True)
    for arm in TANH_ARMS:
        a = cal["arms"][arm]
        print(
            f"  {arm:28s}: g*={a['g_star']} (edge={a['g_edge']}), "
            f"mu*={a['mu_star']} (edge={a['mu_edge']}), "
            f"cal_off={a['cal_offline_r2']:.4f}, cal_o1={a['cal_online_o1_r2']:.4f}, "
            f"evals={a['cal_evals_total']}/{a['cal_evals_distinct']}",
            flush=True,
        )
    for arm in POS_ARMS:
        a = cal["arms"][arm]
        print(
            f"  {arm:28s}: g*={a['g_star']} (edge={a['g_edge_telemetry']}), "
            f"cal_ac0={a['cal_ac0_r2']:.4f}, clip={a['cal_ac0_clip_frac']:.6f}, "
            f"evals={a['cal_evals_total']}/{a['cal_evals_distinct']}",
            flush=True,
        )

    write_csv(
        os.path.join(RES, "calibration_scores.csv"),
        score_rows,
        ["arm", "stage", "g", "mu", "cal_score", "clip_frac"],
    )
    with open(os.path.join(RES, "calibration.json"), "w") as f:
        json.dump(cal, f, indent=2)

    print("[PF-J27] Running single confirmatory sweep on fresh test seeds 19201..19240...", flush=True)
    t_test0 = time.time()
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        results = list(ex.map(_eval_test_seed, [(s, cal["arms"]) for s in TEST_SEEDS]))
    test_s = time.time() - t_test0

    offline_rows, comp_rows, d2_rows, ac0_rows, online_rows = [], [], [], [], []
    for off_r, cmp_r, d2_r, ac0_r, on_r in results:
        offline_rows.extend(off_r)
        comp_rows.extend(cmp_r)
        d2_rows.extend(d2_r)
        ac0_rows.extend(ac0_r)
        online_rows.extend(on_r)

    write_csv(
        os.path.join(RES, "offline_trials.csv"),
        offline_rows,
        [
            "seed",
            "arm",
            "bench",
            "r2_comp",
            "r2_short",
            "r2_mid",
            "r2_long",
            "mean_tanh_slope",
            "stage16_rms_ratio",
            "w_op_norm",
            "w_frob_norm",
        ],
    )
    write_csv(
        os.path.join(RES, "component_trials.csv"),
        comp_rows,
        ["seed", "arm", "bench", "r2_short", "r2_mid", "r2_long", "r2_comp"],
    )
    write_csv(
        os.path.join(RES, "d2_ridge_sensitivity.csv"),
        d2_rows,
        ["seed", "arm", "bench", "variant", "r2_comp"],
    )
    write_csv(
        os.path.join(RES, "ac0_trials.csv"),
        ac0_rows,
        ["seed", "arm", "bench", "r2_lin_lag", "clip_frac", "stage16_rms_ratio", "w_op_norm", "w_frob_norm"],
    )
    write_csv(
        os.path.join(RES, "online_trials.csv"),
        online_rows,
        ["seed", "arm", "bench", "r2_eq", "r2_blk0", "r2_blk1", "mean_tanh_slope"],
    )

    # Exact per-arm budgets with LIVE runtime calibration counts
    arm_budgets = {}
    for arm in ALL_ARMS:
        inv_a = invariants["arms"][arm]
        N = inv_a["N"]
        nnz_w = inv_a["nnz_W"]
        nnz_win = inv_a["nnz_W_in"]
        sub_mac = nnz_w + N + nnz_win + N
        sub_floats = nnz_w + nnz_win + 2 * N
        is_pos = arm in POS_ARMS
        arm_budgets[arm] = {
            "N": N,
            "nnz_W": nnz_w,
            "nnz_W_in": nnz_win,
            "sub_mac_per_step": sub_mac,
            "online_nlms_mac_per_step": None if is_pos else (sub_mac + 3 * N + 2),
            "sub_memory_floats": sub_floats,
            "online_memory_floats": None if is_pos else (sub_floats + N),
            "cal_evals_total": cal["arms"][arm]["cal_evals_total"],
            "cal_evals_distinct": cal["arms"][arm]["cal_evals_distinct"],
        }

    wall_s = round(time.time() - t0, 2)
    run_info = {
        "study": "PF-J27",
        "protocol_commit": PROTOCOL_COMMIT,
        "protocol_blob": PROTOCOL_BLOB,
        "stream_base": STREAM_BASE,
        "rng_id_range": invariants["rng_id_range"],
        "rng_ids_unique": invariants["rng_ids_unique"],
        "cal_seeds": list(CAL_SEEDS),
        "test_seeds": list(TEST_SEEDS),
        "n_test_seeds": len(TEST_SEEDS),
        "n_workers": n_workers,
        "cal_wall_s": round(cal_s, 2),
        "test_wall_s": round(test_s, 2),
        "wall_s": wall_s,
        "row_counts": {
            "calibration_scores": len(score_rows),
            "offline_trials": len(offline_rows),
            "component_trials": len(comp_rows),
            "d2_ridge_sensitivity": len(d2_rows),
            "ac0_trials": len(ac0_rows),
            "online_trials": len(online_rows),
        },
        "arm_budgets": arm_budgets,
        "invariants_seed_19101": invariants,
        "dove_nonblocking_notes_recorded": [
            "Note 1 (Two sizes / 0.25x compute): Only N=80 and N=320 are tested, and N=80 arms use 0.25x compute, so AC4's direct +0.05 gain includes size/compute scaling.",
            "Note 2 (Input fan-in confound): Input fan-in is 4 units/channel at N=320 vs 1 unit/channel at N=80; disclosed beside AC4.",
            "Note 3 (Bidirectional skip): bidirectional_sym_n320 removes directionality from transport edges only; the half-ring skip (s-10 mod 20) still runs one way.",
            "Note 4 (AC0 scope): AC0 validates linear multi-lag transport only, not nonlinear tanh components (guarded separately by AC1 component bars).",
            "Note 5 (Grid edges): g_edge and mu_edge flags are reported directly beside the verdict in README.md and summary.json.",
            "Note 6 (Pos-ctrl edge telemetry): g_edge_telemetry (g* in {0.80, 0.99}) is logged for Arms 7 and 7s without altering frozen PROTOCOL.md.",
            "Note 7 (Non-reopening completeness): PF-J1 through PF-J13 remain closed/untouched alongside PF-J14 through PF-J26.",
            "Note 8 (AC4 wording): Both parts of AC4 (direct larger-N gain and 2x2 arrangement-by-scale interaction) are reported explicitly.",
        ],
        "deviations": [],
    }
    with open(os.path.join(RES, "run_info.json"), "w") as f:
        json.dump(run_info, f, indent=2)

    print(f"[PF-J27] Complete in {wall_s:.2f}s (test {test_s:.2f}s). Saved all CSVs & JSONs.", flush=True)


if __name__ == "__main__":
    main()
