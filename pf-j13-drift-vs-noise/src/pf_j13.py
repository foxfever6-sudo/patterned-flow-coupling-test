"""PF-J13: Drift-vs-Noise Decoupled Kalman (Per-Channel P_d, Q_{t,d}, R_{t,d}, 3D MIMO, N1-N5 + E3 N6).
Standalone amended public protocol commit BEFORE any code or test seeds:
690f62caadd23584f0d22d3c083d8f320540fcdf.
Calibration seeds: 5101-5110 (N1+N2 only). Test seeds: 5201-5240 (40 fresh, run once).
Stream RNG base: 710000.
"""
import csv
import json
import math
import os
import time
from multiprocessing import Pool
import numpy as np

PROTOCOL_COMMIT = "690f62caadd23584f0d22d3c083d8f320540fcdf"
BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "results")

N, D_IN, D_OUT = 80, 3, 3
T, BLOCK, WASH = 4000, 1000, 200
L_TRAJ = T + WASH + 40  # 4240
VAR_BURN = 200
LORENZ_BURN = 2000
DT_INT = 0.005
SUBSTEPS = 4  # dt_sample = 0.02
H_LORENZ = 5

CAL = list(range(5101, 5111))
TEST = list(range(5201, 5241))
STREAM_BASE = 710000

CLASSES = ["tanh", "linear_ssm"]
BENCHES_PRIMARY = [
    "N1_var2_nl_mix",
    "N2_lorenz3d_forecast",
    "N3_var_combined_drift_amp",
    "N4_var_crossch_noise_drift",
    "N5_lorenz_drift_noise_ht",
]
BENCH_E3 = "N6_colored_ar1_diag"
ALL_BENCHES = BENCHES_PRIMARY + [BENCH_E3]

# Theory-locked decoupling parameters (zero tuning on N1-N6)
BETA = 0.05
NULL_BETA = BETA / (2.0 - BETA)  # 0.02564102564102564
ETA_Q = 10.0
Q_MAX_MULT = 50.0

# Strongly coupled 3D VAR(2) matrices (companion rho = 0.9146)
A1 = np.array([
    [0.40, 0.38, -0.22],
    [-0.34, 0.40, 0.34],
    [0.28, -0.32, 0.38],
], dtype=float)
A2 = np.array([
    [-0.18, 0.10, -0.06],
    [-0.08, -0.18, 0.10],
    [0.10, -0.08, -0.18],
], dtype=float)

# Exact SO(3) structural W* shift matrices
_T3 = 1.0 / 3.0
_S3 = 1.0 / math.sqrt(3.0)
C0 = np.eye(3, dtype=float)
C1 = np.array([
    [_T3, _T3 - _S3, _T3 + _S3],
    [_T3 + _S3, _T3, _T3 - _S3],
    [_T3 - _S3, _T3 + _S3, _T3],
], dtype=float)
C2 = np.array([
    [_T3, -_T3 + _S3, _T3 + _S3],
    [-_T3 - _S3, _T3, -_T3 + _S3],
    [_T3 - _S3, -_T3 - _S3, _T3],
], dtype=float)
W_STAR_BLOCKS = [C0, C1, C2, C0]

# N3 anisotropic amplitudes
AMP_N3 = [
    np.array([1.0, 1.0, 1.0]),
    np.array([0.25, 1.0, 0.25]),
    np.array([4.0, 1.0, 0.25]),
    np.array([1.0, 1.0, 1.0]),
]

# N4 orthogonal cross-channel split (only ch2 drifts; ch0/ch1 identity + white noise)
_IS2 = 1.0 / math.sqrt(2.0)
M_N4 = [
    np.eye(3, dtype=float),
    np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, _IS2, _IS2]], dtype=float),
    np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [-_IS2, 0.0, -_IS2]], dtype=float),
    np.eye(3, dtype=float),
]
SIGMA_N4 = [
    np.array([0.0, 0.0, 0.0]),
    np.array([0.5, 0.0, 0.0]),
    np.array([3.0, 0.5, 0.0]),
    np.array([0.0, 0.0, 0.0]),
]

# N6 colored AR(1) noise schedule (E3 firewalled diagnostic)
PHI_N6 = 0.7
SIGMA_N6 = [
    np.array([0.0, 0.0, 0.0]),
    np.array([0.5, 0.0, 0.5]),
    np.array([3.0, 0.5, 0.0]),
    np.array([0.0, 0.0, 0.0]),
]

DIAG = np.diag_indices(N)

Q_GRID = [1e-5, 1e-4, 1e-3, 1e-2]
ALPHA_GRID = [0.002, 0.005, 0.02, 0.05, 0.1, 0.2]
MU_GRID = [0.05, 0.1, 0.3, 0.5, 1.0]


def _lorenz_trajectory(rng):
    x, y, z = (np.array([1.0, 1.0, 1.0]) + 0.1 * rng.standard_normal(3)).tolist()
    total = LORENZ_BURN + L_TRAJ
    out = np.empty((L_TRAJ, 3), dtype=float)
    dt = DT_INT
    h2 = 0.5 * dt
    h6 = dt / 6.0
    b83 = 8.0 / 3.0
    for step in range(total):
        for _ in range(SUBSTEPS):
            k1x = 10.0 * (y - x)
            k1y = x * (28.0 - z) - y
            k1z = x * y - b83 * z

            x2 = x + h2 * k1x
            y2 = y + h2 * k1y
            z2 = z + h2 * k1z
            k2x = 10.0 * (y2 - x2)
            k2y = x2 * (28.0 - z2) - y2
            k2z = x2 * y2 - b83 * z2

            x3 = x + h2 * k2x
            y3 = y + h2 * k2y
            z3 = z + h2 * k2z
            k3x = 10.0 * (y3 - x3)
            k3y = x3 * (28.0 - z3) - y3
            k3z = x3 * y3 - b83 * z3

            x4 = x + dt * k3x
            y4 = y + dt * k3y
            z4 = z + dt * k3z
            k4x = 10.0 * (y4 - x4)
            k4y = x4 * (28.0 - z4) - y4
            k4z = x4 * y4 - b83 * z4

            x += h6 * (k1x + 2.0 * k2x + 2.0 * k3x + k4x)
            y += h6 * (k1y + 2.0 * k2y + 2.0 * k3y + k4y)
            z += h6 * (k1z + 2.0 * k2z + 2.0 * k3z + k4z)
        if step >= LORENZ_BURN:
            idx = step - LORENZ_BURN
            out[idx, 0] = x
            out[idx, 1] = y
            out[idx, 2] = z
    out = (out - out.mean(axis=0)) / out.std(axis=0)
    return out


def _var2_trajectory(rng):
    total = VAR_BURN + L_TRAJ
    eps = rng.standard_normal((total, 3))
    z = np.zeros((total, 3), dtype=float)
    for i in range(2, total):
        z[i] = A1 @ z[i - 1] + A2 @ z[i - 2] + 0.5 * eps[i]
    u_raw = z[VAR_BURN:]
    return (u_raw - u_raw.mean(axis=0)) / u_raw.std(axis=0)


def stream(seed, bench):
    rng = np.random.default_rng(STREAM_BASE + seed * 37 + ALL_BENCHES.index(bench) * 131)
    inp = np.zeros((T, 3), dtype=float)
    tgt = np.zeros((T, 3), dtype=float)

    if bench in ("N1_var2_nl_mix", "N3_var_combined_drift_amp", "N4_var_crossch_noise_drift"):
        u = _var2_trajectory(rng)
        for b in range(4):
            idx = np.arange(b * BLOCK, (b + 1) * BLOCK) + WASH
            lin = 0.50 * u[idx] + 0.35 * u[idx - 1] + 0.15 * u[idx - 2]
            bil = np.stack([
                u[idx, 0] * u[idx - 1, 1],
                u[idx, 1] * u[idx - 1, 2],
                u[idx, 2] * u[idx - 1, 0],
            ], axis=1)
            sl = slice(b * BLOCK, (b + 1) * BLOCK)
            if bench == "N1_var2_nl_mix":
                inp[sl] = u[idx]
                tgt[sl] = lin @ W_STAR_BLOCKS[b].T + 0.25 * bil
            elif bench == "N3_var_combined_drift_amp":
                inp[sl] = u[idx] * AMP_N3[b]
                tgt[sl] = (lin @ W_STAR_BLOCKS[b].T + 0.25 * bil) * AMP_N3[b]
            else:  # N4_var_crossch_noise_drift
                inp[sl] = u[idx]
                tgt[sl] = (
                    lin @ M_N4[b].T
                    + 0.25 * bil
                    + rng.standard_normal((BLOCK, 3)) * SIGMA_N4[b]
                )

    elif bench in ("N2_lorenz3d_forecast", "N5_lorenz_drift_noise_ht", "N6_colored_ar1_diag"):
        z = _lorenz_trajectory(rng)
        if bench == "N2_lorenz3d_forecast":
            for b in range(4):
                idx = np.arange(b * BLOCK, (b + 1) * BLOCK) + WASH
                sl = slice(b * BLOCK, (b + 1) * BLOCK)
                inp[sl] = z[idx]
                tgt[sl] = z[idx + H_LORENZ] @ W_STAR_BLOCKS[b].T
        elif bench == "N5_lorenz_drift_noise_ht":
            for b in range(4):
                idx = np.arange(b * BLOCK, (b + 1) * BLOCK) + WASH
                sl = slice(b * BLOCK, (b + 1) * BLOCK)
                inp[sl] = z[idx]
                if b == 0 or b == 3:
                    tgt[sl] = z[idx + H_LORENZ]
                elif b == 1:
                    noise_b1 = rng.standard_normal((BLOCK, 3)) * np.array([0.5, 0.0, 0.5])
                    taus = np.arange(BLOCK, dtype=float) / float(BLOCK)
                    z_fut = z[idx + H_LORENZ]
                    t_c0 = z_fut @ C0.T
                    t_c1 = z_fut @ C1.T
                    tgt[sl] = (1.0 - taus[:, None]) * t_c0 + taus[:, None] * t_c1 + noise_b1
                else:  # b == 2: simultaneous -C2 sign-flip + heavy-tail anisotropic noise
                    ht = (rng.standard_t(3, (BLOCK, 3)) / math.sqrt(3.0)) * np.array([2.5, 0.5, 0.0])
                    tgt[sl] = z[idx + H_LORENZ] @ (-C2).T + ht
        else:  # N6_colored_ar1_diag (E3 firewalled diagnostic)
            eps_c = rng.standard_normal((T, 3))
            v = np.zeros((T, 3), dtype=float)
            sc = math.sqrt(1.0 - PHI_N6 * PHI_N6)
            v[0] = sc * eps_c[0]
            for i in range(1, T):
                v[i] = PHI_N6 * v[i - 1] + sc * eps_c[i]
            for b in range(4):
                idx = np.arange(b * BLOCK, (b + 1) * BLOCK) + WASH
                sl = slice(b * BLOCK, (b + 1) * BLOCK)
                inp[sl] = z[idx]
                tgt[sl] = z[idx + H_LORENZ] + v[sl] * SIGMA_N6[b]
    else:
        raise ValueError(f"Unknown bench: {bench}")

    return inp, tgt


def make(seed):
    rng = np.random.default_rng(seed)
    W = rng.standard_normal((N, N)) * (rng.random((N, N)) < 0.1)
    W /= max(abs(np.linalg.eigvals(W)))  # spectral radius 1.0
    Win = (0.5 / math.sqrt(float(D_IN))) * rng.standard_normal((N, D_IN))
    return W, Win


def states(cls, W, Win, inp):
    S = np.empty((T, N), dtype=float)
    clips = 0
    x = np.zeros(N, dtype=float)
    ufull = np.concatenate([inp[:WASH], inp], axis=0)
    for t in range(WASH + T):
        drive = Win @ ufull[t]
        if cls == "tanh":
            x = np.tanh(0.981 * (W @ x) + drive)
        else:
            x = 0.5 * x + 0.5 * (1.0 * (W @ x) + drive)
            c = np.abs(x) > 10.0
            clips += int(c.sum())
            x = np.clip(x, -10.0, 10.0)
        if t >= WASH:
            S[t - WASH] = x
    return S, clips / ((WASH + T) * N)


def r2_channels(E, Y):
    out = []
    for d in range(D_OUT):
        yd = Y[:, d]
        ed = E[:, d]
        denom = float(np.sum((yd - yd.mean()) ** 2))
        out.append(float(1.0 - np.sum(ed * ed) / denom))
    return out


def r2_vec(E, Y):
    denom = float(np.sum((Y - Y.mean(axis=0)) ** 2))
    return float(1.0 - np.sum(E * E) / denom)


def online(S, tgt, mode, q=None, alpha=None, s_ref=None, s_ref_d=None, mu=None, track_alpha_s=None):
    W_out = np.zeros((N, D_OUT), dtype=float)
    errs = np.empty((T, D_OUT), dtype=float)

    if mode in ("decoupled_perch_qr", "perch_r_only"):
        P_list = [np.eye(N, dtype=float) for _ in range(D_OUT)]
        P = None
    elif mode == "cont_nlms":
        P_list = None
        P = None
    else:
        P_list = None
        P = np.eye(N, dtype=float)

    # Adaptive variance state (matched init s_{-1,d} = s_ref_d / s_{-1} = s_ref)
    if mode in ("decoupled_perch_qr", "perch_r_only"):
        s_vec = np.array(s_ref_d, dtype=float).copy()
        s_sc = 0.0
    elif mode in ("shared_qr", "adaptive_floor1"):
        s_vec = None
        s_sc = float(s_ref)
    else:
        s_vec = None
        s_sc = 1.0

    # Optional final-block per-channel EWMA tracker for fixed_kalman calibration
    if track_alpha_s is not None:
        s_track = np.ones(D_OUT, dtype=float)
        s_last_sum = np.zeros(D_OUT, dtype=float)
        s_last_n = 0
    else:
        s_track = None
        s_last_sum = None
        s_last_n = 0

    # Coherent-gradient detector state
    if mode in ("decoupled_perch_qr", "shared_qr"):
        g = np.zeros((D_OUT, N), dtype=float)
        m = np.zeros(D_OUT, dtype=float)
    else:
        g = None
        m = None

    # Windowed trajectory accumulators (per channel d=0..2)
    qrat_w200_b1 = np.zeros(3, dtype=float)  # t in [1000, 1200)
    qrat_w200_b2 = np.zeros(3, dtype=float)  # t in [2000, 2200) (U8 Clause 1)
    r_w50_b2 = np.zeros(3, dtype=float)      # t in [2000, 2050) (alpha>beta transient)
    qrat_blk3 = np.zeros(3, dtype=float)     # t in [2000, 3000) (U8 Clause 2)
    r_blk3 = np.zeros(3, dtype=float)        # t in [2000, 3000) (U8 Clauses 2-3)
    dfrac_blk3 = np.zeros(3, dtype=float)    # t in [2000, 3000)
    qrat_late4 = np.zeros(3, dtype=float)    # t in [3500, 4000) (U8 Clause 4)
    r_late4 = np.zeros(3, dtype=float)       # t in [3500, 4000) (U8 Clause 4)

    q_max = (Q_MAX_MULT * q) if q is not None else 0.0
    one_m_beta = 1.0 - BETA
    denom_null = 1.0 - NULL_BETA
    one_m_alpha = (1.0 - alpha) if alpha is not None else 0.0

    for t in range(T):
        x = S[t]
        e = tgt[t] - x @ W_out
        errs[t] = e
        e0, e1, e2 = float(e[0]), float(e[1]), float(e[2])

        if track_alpha_s is not None:
            ta = track_alpha_s
            s_track[0] = (1.0 - ta) * s_track[0] + ta * (e0 * e0)
            s_track[1] = (1.0 - ta) * s_track[1] + ta * (e1 * e1)
            s_track[2] = (1.0 - ta) * s_track[2] + ta * (e2 * e2)
            if t >= T - BLOCK:
                s_last_sum += s_track
                s_last_n += 1

        # Default per-channel log values for non-adaptive arms
        cur_qrat = (1.0, 1.0, 1.0)
        cur_r = (1.0, 1.0, 1.0)
        cur_df = (0.0, 0.0, 0.0)

        if mode == "decoupled_perch_qr":
            inv_x2 = 1.0 / (1e-8 + float(x @ x))
            qr_l = [1.0, 1.0, 1.0]
            r_l = [1.0, 1.0, 1.0]
            df_l = [0.0, 0.0, 0.0]
            es = (e0, e1, e2)
            for d in range(3):
                ed = es[d]
                ed2 = ed * ed
                gd = g[d]
                gd *= one_m_beta
                gd += (BETA * ed * inv_x2) * x
                md = one_m_beta * m[d] + BETA * (ed2 * inv_x2)
                m[d] = md
                coh = float(gd @ gd) / (md if md > 1e-12 else 1e-12)
                df = (coh - NULL_BETA) / denom_null
                if df < 0.0:
                    df = 0.0
                elif df > 1.0:
                    df = 1.0
                df_l[d] = df

                sd = one_m_alpha * s_vec[d] + alpha * ed2
                s_vec[d] = sd
                ratio = sd / s_ref_d[d]
                Rd = (1.0 - df) * ratio
                if Rd < 1.0:
                    Rd = 1.0
                rmax = ratio if ratio > 1.0 else 1.0
                Qd = q * (1.0 + ETA_Q * (df * df) * rmax)
                if Qd < q:
                    Qd = q
                elif Qd > q_max:
                    Qd = q_max
                qr_l[d] = Qd / q
                r_l[d] = Rd

                Pd = P_list[d]
                Pd[DIAG] += Qd
                Px = Pd @ x
                gain = Px / (Rd + float(x @ Px))
                W_out[:, d] += gain * ed
                Pd -= np.outer(gain, Px)

            cur_qrat = (qr_l[0], qr_l[1], qr_l[2])
            cur_r = (r_l[0], r_l[1], r_l[2])
            cur_df = (df_l[0], df_l[1], df_l[2])

        elif mode == "perch_r_only":
            r_l = [1.0, 1.0, 1.0]
            es = (e0, e1, e2)
            for d in range(3):
                ed = es[d]
                sd = one_m_alpha * s_vec[d] + alpha * (ed * ed)
                s_vec[d] = sd
                Rd = sd / s_ref_d[d]
                if Rd < 1.0:
                    Rd = 1.0
                r_l[d] = Rd
                Pd = P_list[d]
                Pd[DIAG] += q
                Px = Pd @ x
                gain = Px / (Rd + float(x @ Px))
                W_out[:, d] += gain * ed
                Pd -= np.outer(gain, Px)
            cur_r = (r_l[0], r_l[1], r_l[2])

        elif mode == "shared_qr":
            inv_x2 = 1.0 / (1e-8 + float(x @ x))
            df_l = [0.0, 0.0, 0.0]
            es = (e0, e1, e2)
            for d in range(3):
                ed = es[d]
                ed2 = ed * ed
                gd = g[d]
                gd *= one_m_beta
                gd += (BETA * ed * inv_x2) * x
                md = one_m_beta * m[d] + BETA * (ed2 * inv_x2)
                m[d] = md
                coh = float(gd @ gd) / (md if md > 1e-12 else 1e-12)
                df = (coh - NULL_BETA) / denom_null
                if df < 0.0:
                    df = 0.0
                elif df > 1.0:
                    df = 1.0
                df_l[d] = df
            d_bar = (df_l[0] + df_l[1] + df_l[2]) / 3.0
            mse = (e0 * e0 + e1 * e1 + e2 * e2) / 3.0
            s_sc = one_m_alpha * s_sc + alpha * mse
            ratio = s_sc / s_ref
            Rt = (1.0 - d_bar) * ratio
            if Rt < 1.0:
                Rt = 1.0
            rmax = ratio if ratio > 1.0 else 1.0
            Qt = q * (1.0 + ETA_Q * (d_bar * d_bar) * rmax)
            if Qt < q:
                Qt = q
            elif Qt > q_max:
                Qt = q_max
            qrat_v = Qt / q
            cur_qrat = (qrat_v, qrat_v, qrat_v)
            cur_r = (Rt, Rt, Rt)
            cur_df = (df_l[0], df_l[1], df_l[2])

            P[DIAG] += Qt
            Px = P @ x
            gain = Px / (Rt + float(x @ Px))
            W_out += np.outer(gain, e)
            P -= np.outer(gain, Px)

        elif mode == "adaptive_floor1":
            mse = (e0 * e0 + e1 * e1 + e2 * e2) / 3.0
            s_sc = one_m_alpha * s_sc + alpha * mse
            Rt = s_sc / s_ref
            if Rt < 1.0:
                Rt = 1.0
            cur_r = (Rt, Rt, Rt)
            P[DIAG] += q
            Px = P @ x
            gain = Px / (Rt + float(x @ Px))
            W_out += np.outer(gain, e)
            P -= np.outer(gain, Px)

        elif mode == "fixed_kalman":
            P[DIAG] += q
            Px = P @ x
            gain = Px / (1.0 + float(x @ Px))
            W_out += np.outer(gain, e)
            P -= np.outer(gain, Px)

        elif mode == "continuous_control":
            Px = P @ x
            gain = Px / (0.995 + float(x @ Px))
            W_out += np.outer(gain, e)
            P -= np.outer(gain, Px)
            P /= 0.995
            tr = float(np.trace(P))
            if tr > 80.0:
                P *= 80.0 / tr

        elif mode == "cont_nlms":
            step = mu / (1e-8 + float(x @ x))
            W_out += np.outer(x * step, e)

        else:
            raise ValueError(f"Unknown mode: {mode}")

        # Accumulate trajectory windows
        if 1000 <= t < 1200:
            qrat_w200_b1[0] += cur_qrat[0]
            qrat_w200_b1[1] += cur_qrat[1]
            qrat_w200_b1[2] += cur_qrat[2]
        if 2000 <= t < 3000:
            qrat_blk3[0] += cur_qrat[0]
            qrat_blk3[1] += cur_qrat[1]
            qrat_blk3[2] += cur_qrat[2]
            r_blk3[0] += cur_r[0]
            r_blk3[1] += cur_r[1]
            r_blk3[2] += cur_r[2]
            dfrac_blk3[0] += cur_df[0]
            dfrac_blk3[1] += cur_df[1]
            dfrac_blk3[2] += cur_df[2]
            if t < 2200:
                qrat_w200_b2[0] += cur_qrat[0]
                qrat_w200_b2[1] += cur_qrat[1]
                qrat_w200_b2[2] += cur_qrat[2]
            if t < 2050:
                r_w50_b2[0] += cur_r[0]
                r_w50_b2[1] += cur_r[1]
                r_w50_b2[2] += cur_r[2]
        elif t >= 3500:
            qrat_late4[0] += cur_qrat[0]
            qrat_late4[1] += cur_qrat[1]
            qrat_late4[2] += cur_qrat[2]
            r_late4[0] += cur_r[0]
            r_late4[1] += cur_r[1]
            r_late4[2] += cur_r[2]

    ch_all = r2_channels(errs, tgt)
    r2_mean = float(np.mean(ch_all))
    r2_v = r2_vec(errs, tgt)
    br2 = []
    blk_ch = []
    for b in range(4):
        ch_b = r2_channels(errs[b * BLOCK : (b + 1) * BLOCK], tgt[b * BLOCK : (b + 1) * BLOCK])
        br2.append(float(np.mean(ch_b)))
        blk_ch.append(ch_b)

    s_fin_d = (s_last_sum / s_last_n).tolist() if s_last_n > 0 else [0.0, 0.0, 0.0]
    traces = dict(
        qrat_w200_b1=(qrat_w200_b1 / 200.0).tolist(),
        qrat_w200_b2=(qrat_w200_b2 / 200.0).tolist(),
        r_w50_b2=(r_w50_b2 / 50.0).tolist(),
        qrat_blk3=(qrat_blk3 / 1000.0).tolist(),
        r_blk3=(r_blk3 / 1000.0).tolist(),
        dfrac_blk3=(dfrac_blk3 / 1000.0).tolist(),
        qrat_late4=(qrat_late4 / 500.0).tolist(),
        r_late4=(r_late4 / 500.0).tolist(),
    )
    return r2_mean, r2_v, ch_all, blk_ch, br2, s_fin_d, traces


CAL_DATA = []


def cal_eval(job):
    idx, mode, kw = job
    seed, cls, bench, S, tgt, nnz, clip = CAL_DATA[idx]
    v, _, _, _, _, s_fin_d, _ = online(S, tgt, mode, **kw)
    return idx, cls, v, s_fin_d


def build_cal_data():
    CAL_DATA.clear()
    for s in CAL:
        W, Win = make(s)
        nnz = int(np.count_nonzero(W))
        for bench in BENCHES_PRIMARY[:2]:  # N1 + N2 ONLY
            inp, tgt = stream(s, bench)
            for cls in CLASSES:
                S, clip = states(cls, W, Win, inp)
                CAL_DATA.append((s, cls, bench, S, tgt, nnz, clip))


def calibrate(pool):
    knobs = {}
    for cls in CLASSES:
        idxs = [i for i, d in enumerate(CAL_DATA) if d[1] == cls]

        def mean_eval(mode, kw):
            res = pool.map(cal_eval, [(i, mode, kw) for i in idxs])
            v = float(np.mean([r[2] for r in res]))
            sd = np.mean([r[3] for r in res], axis=0).tolist()
            return v, sd

        q_scores = {qv: mean_eval("fixed_kalman", dict(q=qv))[0] for qv in Q_GRID}
        q = max(Q_GRID, key=lambda v: q_scores[v])
        q_edge = q in (Q_GRID[0], Q_GRID[-1])
        print(cls, "q_scores", {k: round(v, 4) for k, v in q_scores.items()}, "->", q, f"(edge={q_edge})", flush=True)

        best = None
        for alpha in ALPHA_GRID:
            _, s_ref_d = mean_eval("fixed_kalman", dict(q=q, track_alpha_s=alpha))
            s_ref = float(np.mean(s_ref_d))
            v, _ = mean_eval("adaptive_floor1", dict(q=q, alpha=alpha, s_ref=s_ref))
            print(cls, f"alpha={alpha} af1_r2={v:.4f} s_ref={s_ref:.4f} s_ref_d={[round(x,4) for x in s_ref_d]}", flush=True)
            if best is None or v > best[0]:
                best = (v, alpha, s_ref, s_ref_d)
        _, alpha, s_ref, s_ref_d = best
        alpha_edge = alpha in (ALPHA_GRID[0], ALPHA_GRID[-1])
        print(cls, f"selected alpha={alpha} (edge={alpha_edge}) s_ref={s_ref:.6f} s_ref_d={s_ref_d}", flush=True)

        mu_scores = {mv: mean_eval("cont_nlms", dict(mu=mv))[0] for mv in MU_GRID}
        mu = max(MU_GRID, key=lambda v: mu_scores[v])
        mu_edge = mu in (MU_GRID[0], MU_GRID[-1])
        print(cls, "mu_scores", {k: round(v, 4) for k, v in mu_scores.items()}, "->", mu, f"(edge={mu_edge})", flush=True)

        knobs[cls] = dict(
            q=q,
            q_edge=q_edge,
            alpha=alpha,
            alpha_edge=alpha_edge,
            s_ref=s_ref,
            s_ref_d=s_ref_d,
            mu=mu,
            mu_edge=mu_edge,
            beta=BETA,
            eta_q=ETA_Q,
            q_max=Q_MAX_MULT * q,
        )
        print(cls, "frozen", knobs[cls], flush=True)
    return knobs


def test_seed(args):
    seed, knobs = args
    primary_rows = []
    e3_rows = []
    W, Win = make(seed)
    nnz = int(np.count_nonzero(W))
    fwd_base = nnz + N * D_IN + N * D_OUT
    upd_1p = 2 * N * N + N * D_OUT         # 13,040
    upd_3p = 3 * 2 * N * N + N * D_OUT     # 38,640
    upd_nlms = N + N * D_OUT               # 320

    for bench in ALL_BENCHES:
        inp, tgt = stream(seed, bench)
        for cls in CLASSES:
            S, clip = states(cls, W, Win, inp)
            k = knobs[cls]
            arm_specs = [
                ("decoupled_perch_qr", dict(q=k["q"], alpha=k["alpha"], s_ref_d=k["s_ref_d"]), upd_3p, 1076, 19686),
                ("perch_r_only", dict(q=k["q"], alpha=k["alpha"], s_ref_d=k["s_ref_d"]), upd_3p, 12, 19443),
                ("shared_qr", dict(q=k["q"], alpha=k["alpha"], s_ref=k["s_ref"]), upd_1p, 1064, 6884),
                ("adaptive_floor1", dict(q=k["q"], alpha=k["alpha"], s_ref=k["s_ref"]), upd_1p, 7, 6641),
                ("fixed_kalman", dict(q=k["q"]), upd_1p, 0, 6640),
                ("continuous_control", dict(), upd_1p, 1, 6640),
                ("cont_nlms", dict(mu=k["mu"]), upd_nlms, 4, 240),
            ]
            for mode, kw, updmac, overhead, mem in arm_specs:
                v, rv, ch_all, blk_ch, br2, _sfin, tr = online(S, tgt, mode, **kw)
                row = dict(
                    seed=seed,
                    bench=bench,
                    cls=cls,
                    mode=mode,
                    r2=v,
                    r2_vec=rv,
                    mac_step=fwd_base + overhead + updmac,
                    readout_mac=overhead + updmac,
                    overhead=overhead,
                    nnz_W=nnz,
                    memory_floats=mem,
                    clip_frac=clip,
                    ch_r2=";".join(f"{c:.6f}" for c in ch_all),
                    blk2_ch_r2=";".join(f"{c:.6f}" for c in blk_ch[1]),
                    blk3_ch_r2=";".join(f"{c:.6f}" for c in blk_ch[2]),
                    blk4_ch_r2=";".join(f"{c:.6f}" for c in blk_ch[3]),
                    block_r2=";".join(f"{b:.6f}" for b in br2),
                    qrat_w200_b1=";".join(f"{x:.6f}" for x in tr["qrat_w200_b1"]),
                    qrat_w200_b2=";".join(f"{x:.6f}" for x in tr["qrat_w200_b2"]),
                    r_w50_b2=";".join(f"{x:.6f}" for x in tr["r_w50_b2"]),
                    qrat_blk3=";".join(f"{x:.6f}" for x in tr["qrat_blk3"]),
                    r_blk3=";".join(f"{x:.6f}" for x in tr["r_blk3"]),
                    dfrac_blk3=";".join(f"{x:.6f}" for x in tr["dfrac_blk3"]),
                    qrat_late4=";".join(f"{x:.6f}" for x in tr["qrat_late4"]),
                    r_late4=";".join(f"{x:.6f}" for x in tr["r_late4"]),
                )
                if bench == BENCH_E3:
                    e3_rows.append(row)
                else:
                    primary_rows.append(row)
    return primary_rows, e3_rows


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    build_cal_data()
    n_workers = min(8, os.cpu_count() or 4)
    print(f"PF-J13 start | protocol={PROTOCOL_COMMIT} | workers={n_workers}", flush=True)
    with Pool(n_workers) as pool:
        knobs = calibrate(pool)
        with open(os.path.join(OUT, "calibration.json"), "w") as f:
            json.dump(
                dict(
                    protocol_commit=PROTOCOL_COMMIT,
                    cal_seeds=CAL,
                    stream_base=STREAM_BASE,
                    q_grid=Q_GRID,
                    alpha_grid=ALPHA_GRID,
                    mu_grid=MU_GRID,
                    fixed_theory=dict(beta=BETA, null_beta=NULL_BETA, eta_q=ETA_Q, q_max_mult=Q_MAX_MULT),
                    knobs=knobs,
                ),
                f,
                indent=2,
            )
        p_rows, e_rows = [], []
        for i, (pr, er) in enumerate(pool.imap_unordered(test_seed, [(s, knobs) for s in TEST])):
            p_rows.extend(pr)
            e_rows.extend(er)
            if (i + 1) % 5 == 0 or (i + 1) == len(TEST):
                print(f"test seed done {i+1}/{len(TEST)} wall={time.time()-t0:.1f}s", flush=True)

    p_rows.sort(key=lambda r: (r["seed"], r["bench"], r["cls"], r["mode"]))
    e_rows.sort(key=lambda r: (r["seed"], r["bench"], r["cls"], r["mode"]))
    with open(os.path.join(OUT, "trials.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(p_rows[0].keys()))
        wr.writeheader()
        wr.writerows(p_rows)
    with open(os.path.join(OUT, "e3_colored_trials.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(e_rows[0].keys()))
        wr.writeheader()
        wr.writerows(e_rows)
    with open(os.path.join(OUT, "run_info.json"), "w") as f:
        json.dump(
            dict(
                protocol_commit=PROTOCOL_COMMIT,
                wall_s=round(time.time() - t0, 2),
                cal_seeds=CAL,
                test_seeds=TEST,
                stream_base=STREAM_BASE,
                primary_rows=len(p_rows),
                e3_colored_rows=len(e_rows),
                n_workers=n_workers,
            ),
            f,
            indent=2,
        )
    print(f"DONE wall={time.time()-t0:.1f}s primary_rows={len(p_rows)} e3_rows={len(e_rows)}", flush=True)


if __name__ == "__main__":
    main()
