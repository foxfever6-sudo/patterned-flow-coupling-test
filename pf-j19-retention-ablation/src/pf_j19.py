"""PF-J19: Retention-by-Freezing Mechanism Ablation — Fixed-Share Hedge R + P
Responsibility Scaling vs No-Freeze (R_k = 1.0, P_k[diag] += q_h) on Fresh
Switching Schedules (R1-R3).
Standalone amended public protocol commit BEFORE any code or test seeds:
cce7a5b47241bcd27d262c825ba2a6594a4e3df2.
Calibration seeds: 11101-11110 (R1_ret_balanced only).
Test seeds: 11201-11240 (40 fresh paired seeds, run once).
Stream RNG base: 1310000.
Does NOT reopen PF-J18 (Z1-Z6), PF-J17 (H1-H5), or PF-J14 (3x decoupled Kalman).
"""
import csv
import json
import math
import os
import time
from multiprocessing import Pool
import numpy as np

PROTOCOL_COMMIT = "cce7a5b47241bcd27d262c825ba2a6594a4e3df2"
BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "results")

N48 = 48
N96 = 96
N40 = 40
T, WASH = 4000, 200
L_TRAJ = T + WASH + 40  # 4240
ENV_BURN = 200
AR_BURN = 200
RHO_ENV = 0.98

CAL = list(range(11101, 11111))
TEST = list(range(11201, 11241))
STREAM_BASE = 1310000

PRIMARY_ARMS = [
    "hedge_spec_n48_freeze",
    "hedge_spec_n48_nofreeze",
    "hedge_spec_n48_r_only",
    "hedge_spec_n48_p_only",
    "hedge_hyb_n48_freeze",
    "hedge_hyb_n48_nofreeze",
    "two_n48_shared_kalman",
]

HEDGE_PRIMARY_ARMS = [
    "hedge_spec_n48_freeze",
    "hedge_spec_n48_nofreeze",
    "hedge_spec_n48_r_only",
    "hedge_spec_n48_p_only",
    "hedge_hyb_n48_freeze",
    "hedge_hyb_n48_nofreeze",
]

L3_ARMS = [
    "hedge_spec_n40_freeze",
    "hedge_spec_n40_nofreeze",
]

SWITCH_BENCHES = [
    "R1_ret_balanced",
    "R2_ret_long_intervene",
    "R3_ret_rapid_bursts",
]

# Brand-new frozen block schedules (disjoint from PF-J18 S1-S3):
# list of (regime [0=harm, 1=broad], length, sigma_in)
SCHEDULES = {
    "R1_ret_balanced": [
        (0, 800, 1.25),
        (1, 800, 0.0),
        (0, 600, 1.75),
        (1, 600, 0.0),
        (0, 600, 1.25),
        (1, 600, 0.0),
    ],
    "R2_ret_long_intervene": [
        (1, 700, 0.0),
        (0, 700, 1.5),
        (1, 1600, 0.0),
        (0, 500, 2.0),
        (1, 500, 0.0),
    ],
    "R3_ret_rapid_bursts": [
        (0, 400, 1.0),
        (1, 400, 0.0),
        (0, 400, 1.75),
        (1, 400, 0.0),
        (0, 400, 2.25),
        (1, 400, 0.0),
        (0, 400, 1.25),
        (1, 400, 0.0),
        (0, 400, 2.0),
        (1, 400, 0.0),
    ],
}

OMEGA_0 = math.pi / 10.0
C_HARM = [k * OMEGA_0 for k in (1, 2, 3, 4)]
FREQS_HARM = [1.0 * OMEGA_0, 2.0 * OMEGA_0, 3.0 * OMEGA_0]

COMB_HW = 0.03
EXCL_HW = 0.080

G_GRID = [0.70, 0.85, 0.92, 0.96, 0.985, 0.995]
Q_GRID = [1e-5, 1e-4, 1e-3, 1e-2, 5e-2, 2e-1, 5e-1, 1.0]
ETA_GRID = [0.25, 0.5, 1.0, 2.0, 4.0]
ALPHA_GRID = [0.001, 0.005, 0.01, 0.02, 0.05]

DIAG48 = np.diag_indices(N48)
DIAG96 = np.diag_indices(N96)
DIAG40 = np.diag_indices(N40)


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


# Frozen eigen-angle sets & B2 gap invariant check (abort on violation)
COMB_HARM_6 = _comb_n(C_HARM, 6)    # 24 pairs = N48
UNIF_24 = _unif(24)                 # 24 pairs = N48

COMB_HARM_3 = _comb_n(C_HARM, 3)    # 12 pairs
BB_HARM_12, L_TOT_HARM = _excl_backbone(C_HARM, 12, EXCL_HW)  # 12 pairs

GAP_HYB48 = _min_edge_gap(COMB_HARM_3, BB_HARM_12)
assert GAP_HYB48 >= 0.045, f"B2 invariant failed: GAP_HYB48={GAP_HYB48}"

# Firewalled L3 (exact PF-J18 N_s = 40 specialist pair)
COMB_HARM_5 = _comb_n(C_HARM, 5)    # 20 pairs = N40
UNIF_20 = _unif(20)                 # 20 pairs = N40

B2_INVARIANTS = dict(
    excl_hw=EXCL_HW,
    comb_hw=COMB_HW,
    surviving_arc_len_harm=round(L_TOT_HARM, 6),
    min_edge_gap_hedge_hyb_n48=round(GAP_HYB48, 6),
)

B_HARM48 = _rot_block_diag(COMB_HARM_6)
B_BROAD48 = _rot_block_diag(UNIF_24)
B_HYB48 = _rot_block_diag(np.concatenate([COMB_HARM_3, BB_HARM_12]))

B_HARM40 = _rot_block_diag(COMB_HARM_5)
B_BROAD40 = _rot_block_diag(UNIF_20)


def make_seed_inputs(seed):
    """Exact frozen RNG draw order (PROTOCOL.md Section 3)."""
    rng = np.random.default_rng(seed)
    W_in_96 = 0.5 * rng.standard_normal(N96)
    W_in_80_l3 = 0.5 * rng.standard_normal(2 * N40)
    return dict(
        W_in_96=W_in_96,
        W_in_48_0=W_in_96[:N48],
        W_in_48_1=W_in_96[N48:],
        W_in_40_0=W_in_80_l3[:N40],
        W_in_40_1=W_in_80_l3[N40:],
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
    rng = np.random.default_rng(STREAM_BASE + seed * 37 + SWITCH_BENCHES.index(bench) * 131)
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


def get_block_ends(sched):
    ends = []
    pos = 0
    for _reg_b, len_b, _sig_b in sched:
        pos += len_b
        ends.append(pos - 1)
    assert pos == T
    return ends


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


def online_fixed_kalman(S, tgt, q, block_ends=None):
    """Arm 7 (two_n48_shared_kalman): N = 96 single fixed_kalman readout."""
    n = S.shape[1]
    assert n == N96
    w = np.zeros(n, dtype=float)
    P = np.eye(n, dtype=float)
    yhat = np.empty(T, dtype=float)
    end_set = set(block_ends) if block_ends is not None else None
    snaps = []
    for t in range(T):
        x = S[t]
        yh = float(x @ w)
        yhat[t] = yh
        e = float(tgt[t]) - yh
        P[DIAG96] += q
        Px = P @ x
        gain = Px / (1.0 + float(x @ Px))
        w += gain * e
        P -= np.outer(gain, Px)
        if end_set is not None and t in end_set:
            dP = np.diag(P)
            snaps.append((w[:N48].copy(), w[N48:].copy(), float(dP[:N48].sum()), float(dP[N48:].sum())))
    return yhat, snaps


def online_hedge_two(S0, S1, tgt, q_h, eta, alpha_share, mode, block_ends=None):
    """Fixed-Share Hedge + 4 exact freeze-ablation modes (Section 3)."""
    n = S0.shape[1]
    diag = DIAG48 if n == N48 else DIAG40
    use_r_scale = mode in ("freeze", "r_only")
    use_p_scale = mode in ("freeze", "p_only")
    w0 = np.zeros(n, dtype=float)
    w1 = np.zeros(n, dtype=float)
    P0 = np.eye(n, dtype=float)
    P1 = np.eye(n, dtype=float)
    p0, p1 = 0.5, 0.5
    yhat = np.empty(T, dtype=float)
    p_hist = np.empty((T, 2), dtype=float)
    end_set = set(block_ends) if block_ends is not None else None
    snaps = []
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

        # Strictly causal Kalman update (pre-update p0, p1)
        R0 = (1.0 / max(p0, 1e-3)) if use_r_scale else 1.0
        P0[diag] += (q_h * p0) if use_p_scale else q_h
        Px0 = P0 @ x0
        g0 = Px0 / (R0 + float(x0 @ Px0))
        w0 += g0 * e0
        P0 -= np.outer(g0, Px0)

        R1 = (1.0 / max(p1, 1e-3)) if use_r_scale else 1.0
        P1[diag] += (q_h * p1) if use_p_scale else q_h
        Px1 = P1 @ x1
        g1 = Px1 / (R1 + float(x1 @ Px1))
        w1 += g1 * e1
        P1 -= np.outer(g1, Px1)

        if end_set is not None and t in end_set:
            snaps.append((w0.copy(), w1.copy(), float(np.trace(P0)), float(np.trace(P1))))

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
    return yhat, p_hist, snaps


def score_predictions(yhat, tgt, sched, p_hist=None, block_snaps=None, is_twin_hyb=False):
    r2, mse = r2_scalar(yhat, tgt)
    br2 = []
    harm_r2 = []
    broad_r2 = []
    first_r2 = []
    return100 = []
    steady = []
    lats = []
    block_slices = []
    pos = 0
    for b_idx, (reg_b, len_b, _sig_b) in enumerate(sched):
        block_slices.append((pos, pos + len_b, reg_b))
        yh_b = yhat[pos : pos + len_b]
        tg_b = tgt[pos : pos + len_b]
        b_score, _ = r2_scalar(yh_b, tg_b)
        br2.append(b_score)
        if reg_b == 0:
            harm_r2.append(b_score)
        else:
            broad_r2.append(b_score)
        if b_idx <= 1:
            first_r2.append(b_score)
        if b_idx >= 1:
            s_score, _ = r2_scalar(yh_b[100:], tg_b[100:])
            steady.append(s_score)
            if p_hist is not None:
                if is_twin_hyb:
                    p_act = np.maximum(p_hist[pos : pos + len_b, 0], p_hist[pos : pos + len_b, 1])
                else:
                    p_act = p_hist[pos : pos + len_b, reg_b]
                hits = np.where(p_act > 0.8)[0]
                lats.append(float(hits[0]) if len(hits) > 0 else float(len_b))
        if b_idx >= 2:
            r_score, _ = r2_scalar(yh_b[:100], tg_b[:100])
            return100.append(r_score)
        pos += len_b

    off_drifts = []
    off_traces = []
    if block_snaps is not None:
        assert len(block_snaps) == len(sched)
        for j in range(2, len(sched)):
            reg_j = sched[j][0]
            assert reg_j == sched[j - 2][0], "Schedule must alternate identically at j and j-2"
            if is_twin_hyb:
                s0, s1, _ = block_slices[j - 2]
                m0 = float(np.mean(p_hist[s0:s1, 0]))
                m1 = float(np.mean(p_hist[s0:s1, 1]))
                k = 0 if m0 >= m1 else 1
            else:
                k = reg_j
            w_prev = block_snaps[j - 2][k]
            w_ret = block_snaps[j - 1][k]
            denom = max(float(np.linalg.norm(w_prev)), 1e-8)
            off_drifts.append(float(np.linalg.norm(w_ret - w_prev)) / denom)
            off_traces.append(float(block_snaps[j - 1][2 + k]))

    return dict(
        r2=r2,
        mse=mse,
        eq=float(np.mean(br2)),
        r2_first_blks=float(np.mean(first_r2)),
        r2_return100=float(np.mean(return100)),
        r2_steady=float(np.mean(steady)),
        r2_harm_blks=float(np.mean(harm_r2)),
        r2_broad_blks=float(np.mean(broad_r2)),
        off_drift_norm=(float(np.mean(off_drifts)) if off_drifts else -1.0),
        off_trace_P=(float(np.mean(off_traces)) if off_traces else -1.0),
        block_r2=br2,
        mean_switch_latency=(float(np.mean(lats)) if lats else -1.0),
    )


def eq_only(yhat, tgt, sched):
    br2 = []
    pos = 0
    for _reg_b, len_b, _sig_b in sched:
        b_score, _ = r2_scalar(yhat[pos : pos + len_b], tgt[pos : pos + len_b])
        br2.append(b_score)
        pos += len_b
    return float(np.mean(br2))


def mac_and_mem(arm):
    if arm in HEDGE_PRIMARY_ARMS or arm.startswith("l1_"):
        return 288, 9520, 9808, 192, 4994
    if arm == "two_n48_shared_kalman":
        return 288, 18720, 19008, 192, 9600
    if arm in L3_ARMS:
        return 240, 6656, 6896, 160, 3522
    raise ValueError(arm)


def arm_mode(arm):
    if arm.endswith("_nofreeze"):
        return "nofreeze"
    if arm.endswith("_r_only"):
        return "r_only"
    if arm.endswith("_p_only"):
        return "p_only"
    if arm.endswith("_freeze"):
        return "freeze"
    raise ValueError(arm)


# ---- Calibration on R1_ret_balanced (11101-11110 ONLY) ----
CAL_R1 = []


def build_cal_data():
    CAL_R1.clear()
    for s in CAL:
        inps = make_seed_inputs(s)
        inp_full, tgt, reg, sched = stream(s, "R1_ret_balanced")
        CAL_R1.append((s, inps, inp_full, tgt, reg, sched))


def cal_job_stage1(g):
    """Evaluate all 6 primary Hedge arms, Arm 7, and L3 N40 pair over Q_GRID at one g."""
    # Precompute reservoir states per calibration seed at this g
    acc = {arm: {q: 0.0 for q in Q_GRID} for arm in PRIMARY_ARMS + L3_ARMS}
    for _s, inps, inp_full, tgt, _reg, sched in CAL_R1:
        S_h48, _ = run_reservoir(B_HARM48, inps["W_in_48_0"], g, inp_full)
        S_b48, _ = run_reservoir(B_BROAD48, inps["W_in_48_1"], g, inp_full)
        S_hyb0, _ = run_reservoir(B_HYB48, inps["W_in_48_0"], g, inp_full)
        S_hyb1, _ = run_reservoir(B_HYB48, inps["W_in_48_1"], g, inp_full)
        S_cat96 = np.concatenate([S_h48, S_b48], axis=1)
        S_h40, _ = run_reservoir(B_HARM40, inps["W_in_40_0"], g, inp_full)
        S_b40, _ = run_reservoir(B_BROAD40, inps["W_in_40_1"], g, inp_full)

        for q in Q_GRID:
            for arm in ("hedge_spec_n48_freeze", "hedge_spec_n48_nofreeze", "hedge_spec_n48_r_only", "hedge_spec_n48_p_only"):
                yh, _, _ = online_hedge_two(S_h48, S_b48, tgt, q, 1.0, 0.01, arm_mode(arm))
                acc[arm][q] += eq_only(yh, tgt, sched)
            for arm in ("hedge_hyb_n48_freeze", "hedge_hyb_n48_nofreeze"):
                yh, _, _ = online_hedge_two(S_hyb0, S_hyb1, tgt, q, 1.0, 0.01, arm_mode(arm))
                acc[arm][q] += eq_only(yh, tgt, sched)
            yh7, _ = online_fixed_kalman(S_cat96, tgt, q)
            acc["two_n48_shared_kalman"][q] += eq_only(yh7, tgt, sched)
            for arm in L3_ARMS:
                yh40, _, _ = online_hedge_two(S_h40, S_b40, tgt, q, 1.0, 0.01, arm_mode(arm))
                acc[arm][q] += eq_only(yh40, tgt, sched)

    n_cal = float(len(CAL_R1))
    return g, {arm: {q: v / n_cal for q, v in qd.items()} for arm, qd in acc.items()}


def cal_job_stage2(args):
    """Evaluate Stage 2 (ETA_GRID x ALPHA_GRID) for one Hedge arm at its frozen (g*, q*)."""
    arm, g_best, q_best = args
    mode = arm_mode(arm)
    is_hyb = arm.startswith("hedge_hyb_n48_")
    is_n40 = arm.startswith("hedge_spec_n40_")
    grid = {(eta, al): 0.0 for eta in ETA_GRID for al in ALPHA_GRID}
    for _s, inps, inp_full, tgt, _reg, sched in CAL_R1:
        if is_hyb:
            S0, _ = run_reservoir(B_HYB48, inps["W_in_48_0"], g_best, inp_full)
            S1, _ = run_reservoir(B_HYB48, inps["W_in_48_1"], g_best, inp_full)
        elif is_n40:
            S0, _ = run_reservoir(B_HARM40, inps["W_in_40_0"], g_best, inp_full)
            S1, _ = run_reservoir(B_BROAD40, inps["W_in_40_1"], g_best, inp_full)
        else:
            S0, _ = run_reservoir(B_HARM48, inps["W_in_48_0"], g_best, inp_full)
            S1, _ = run_reservoir(B_BROAD48, inps["W_in_48_1"], g_best, inp_full)
        for eta in ETA_GRID:
            for al in ALPHA_GRID:
                yh, _, _ = online_hedge_two(S0, S1, tgt, q_best, eta, al, mode)
                grid[(eta, al)] += eq_only(yh, tgt, sched)
    n_cal = float(len(CAL_R1))
    grid = {k: v / n_cal for k, v in grid.items()}
    best_eta, best_al = max(grid.keys(), key=lambda ea: grid[ea])
    return arm, best_eta, best_al, grid[(best_eta, best_al)]


def calibrate(pool):
    res1 = pool.map(cal_job_stage1, G_GRID)
    stage1_scores = {arm: {} for arm in PRIMARY_ARMS + L3_ARMS}
    for g, arm_dict in res1:
        for arm, q_dict in arm_dict.items():
            for q, sc in q_dict.items():
                stage1_scores[arm][(g, q)] = sc

    cal_arms = {}
    stage2_jobs = []
    for arm in PRIMARY_ARMS + L3_ARMS:
        gb, qb = max(
            ((g, q) for g in G_GRID for q in Q_GRID),
            key=lambda gq: stage1_scores[arm][gq],
        )
        st1_sc = stage1_scores[arm][(gb, qb)]
        if arm == "two_n48_shared_kalman":
            cal_arms[arm] = dict(
                g=gb,
                g_edge=(gb in (G_GRID[0], G_GRID[-1])),
                q=qb,
                q_edge=(qb in (Q_GRID[0], Q_GRID[-1])),
                cal_evals=len(G_GRID) * len(Q_GRID),
                cal_unique=len(G_GRID) * len(Q_GRID),
                cal_r1_eq=round(st1_sc, 6),
            )
            print(
                f"CAL ARM7    {arm:26s} -> g={gb:.3f}(edge={cal_arms[arm]['g_edge']}) "
                f"q={qb}(edge={cal_arms[arm]['q_edge']}) eq={st1_sc:.4f}",
                flush=True,
            )
        else:
            cal_arms[arm] = dict(
                g=gb,
                g_edge=(gb in (G_GRID[0], G_GRID[-1])),
                q=qb,
                q_edge=(qb in (Q_GRID[0], Q_GRID[-1])),
                cal_stage1_eq=round(st1_sc, 6),
            )
            stage2_jobs.append((arm, gb, qb))

    res2 = pool.map(cal_job_stage2, stage2_jobs)
    for arm, best_eta, best_al, st2_sc in res2:
        cal_arms[arm].update(
            eta=best_eta,
            eta_edge=(best_eta in (ETA_GRID[0], ETA_GRID[-1])),
            alpha_share=best_al,
            alpha_edge=(best_al in (ALPHA_GRID[0], ALPHA_GRID[-1])),
            cal_evals=len(G_GRID) * len(Q_GRID) + len(ETA_GRID) * len(ALPHA_GRID),
            cal_unique=len(G_GRID) * len(Q_GRID) + len(ETA_GRID) * len(ALPHA_GRID) - 1,
            cal_r1_eq=round(st2_sc, 6),
        )
        c = cal_arms[arm]
        print(
            f"CAL HEDGE   {arm:26s} -> g={c['g']:.3f}(e={c['g_edge']}) q={c['q']}(e={c['q_edge']}) "
            f"eta={c['eta']}(e={c['eta_edge']}) al={c['alpha_share']}(e={c['alpha_edge']}) eq={st2_sc:.4f}",
            flush=True,
        )
    return cal_arms


# ---- Confirmatory Test Sweep (11201-11240, run ONCE) ----
def make_row(seed, bench, arm, g, q, eta, alpha_share, sc, slope):
    fm, rm, tot, nnz, mem = mac_and_mem(arm)
    return dict(
        seed=seed,
        bench=bench,
        arm=arm,
        g=g,
        q=q,
        eta=eta,
        alpha_share=alpha_share,
        r2=sc["r2"],
        mse=sc["mse"],
        eq=sc["eq"],
        r2_first_blks=sc["r2_first_blks"],
        r2_return100=sc["r2_return100"],
        r2_steady=sc["r2_steady"],
        r2_harm_blks=sc["r2_harm_blks"],
        r2_broad_blks=sc["r2_broad_blks"],
        off_drift_norm=sc["off_drift_norm"],
        off_trace_P=sc["off_trace_P"],
        mean_tanh_slope=slope,
        mean_switch_latency=sc["mean_switch_latency"],
        feature_mac=fm,
        readout_mac=rm,
        mac_step=tot,
        nnz_W=nnz,
        memory_floats=mem,
        block_r2=";".join(f"{x:.6f}" for x in sc["block_r2"]),
    )


def eval_seed(args):
    seed, cal_arms = args
    inps = make_seed_inputs(seed)
    prim_rows = []
    l1_rows = []
    l3_rows = []

    for bench in SWITCH_BENCHES:
        inp_full, tgt, _reg, sched = stream(seed, bench)
        b_ends = get_block_ends(sched)
        cache = {}

        def get_res(tag, W, w_in_key, g):
            k = (tag, g)
            if k not in cache:
                cache[k] = run_reservoir(W, inps[w_in_key], g, inp_full)
            return cache[k]

        # 1. Primary 6 Hedge arms (exact 9,808 MAC, 4,994 floats)
        for arm in HEDGE_PRIMARY_ARMS:
            c = cal_arms[arm]
            mode = arm_mode(arm)
            is_hyb = arm.startswith("hedge_hyb_n48_")
            if is_hyb:
                S0, sl0 = get_res("hyb48_0", B_HYB48, "W_in_48_0", c["g"])
                S1, sl1 = get_res("hyb48_1", B_HYB48, "W_in_48_1", c["g"])
            else:
                S0, sl0 = get_res("harm48", B_HARM48, "W_in_48_0", c["g"])
                S1, sl1 = get_res("broad48", B_BROAD48, "W_in_48_1", c["g"])
            yh, p_hist, snaps = online_hedge_two(
                S0, S1, tgt, c["q"], c["eta"], c["alpha_share"], mode, block_ends=b_ends
            )
            sc = score_predictions(yh, tgt, sched, p_hist=p_hist, block_snaps=snaps, is_twin_hyb=is_hyb)
            prim_rows.append(
                make_row(seed, bench, arm, c["g"], c["q"], c["eta"], c["alpha_share"], sc, 0.5 * (sl0 + sl1))
            )

        # 2. Primary Arm 7: two_n48_shared_kalman (exact [S_harm48; S_broad48])
        c7 = cal_arms["two_n48_shared_kalman"]
        S0_7, sl0_7 = get_res("harm48", B_HARM48, "W_in_48_0", c7["g"])
        S1_7, sl1_7 = get_res("broad48", B_BROAD48, "W_in_48_1", c7["g"])
        S_cat96 = np.concatenate([S0_7, S1_7], axis=1)
        yh7, snaps7 = online_fixed_kalman(S_cat96, tgt, c7["q"], block_ends=b_ends)
        sc7 = score_predictions(yh7, tgt, sched, p_hist=None, block_snaps=snaps7, is_twin_hyb=False)
        prim_rows.append(
            make_row(seed, bench, "two_n48_shared_kalman", c7["g"], c7["q"], -1.0, -1.0, sc7, 0.5 * (sl0_7 + sl1_7))
        )

        # 3. Firewalled L1: Locked-Knob Sensitivity (4 arms x 3 benches x 40 seeds = 480 rows)
        c_fr = cal_arms["hedge_spec_n48_freeze"]
        S0_fr, sl0_fr = get_res("harm48", B_HARM48, "W_in_48_0", c_fr["g"])
        S1_fr, sl1_fr = get_res("broad48", B_BROAD48, "W_in_48_1", c_fr["g"])
        for l1_arm, mode in (
            ("l1_nofreeze_at_freeze_knobs", "nofreeze"),
            ("l1_r_only_at_freeze_knobs", "r_only"),
            ("l1_p_only_at_freeze_knobs", "p_only"),
        ):
            yh_l1, p_l1, sn_l1 = online_hedge_two(
                S0_fr, S1_fr, tgt, c_fr["q"], c_fr["eta"], c_fr["alpha_share"], mode, block_ends=b_ends
            )
            sc_l1 = score_predictions(yh_l1, tgt, sched, p_hist=p_l1, block_snaps=sn_l1, is_twin_hyb=False)
            l1_rows.append(
                make_row(
                    seed, bench, l1_arm, c_fr["g"], c_fr["q"], c_fr["eta"], c_fr["alpha_share"], sc_l1, 0.5 * (sl0_fr + sl1_fr)
                )
            )

        c_nf = cal_arms["hedge_spec_n48_nofreeze"]
        S0_nf, sl0_nf = get_res("harm48", B_HARM48, "W_in_48_0", c_nf["g"])
        S1_nf, sl1_nf = get_res("broad48", B_BROAD48, "W_in_48_1", c_nf["g"])
        yh_fn, p_fn, sn_fn = online_hedge_two(
            S0_nf, S1_nf, tgt, c_nf["q"], c_nf["eta"], c_nf["alpha_share"], "freeze", block_ends=b_ends
        )
        sc_fn = score_predictions(yh_fn, tgt, sched, p_hist=p_fn, block_snaps=sn_fn, is_twin_hyb=False)
        l1_rows.append(
            make_row(
                seed,
                bench,
                "l1_freeze_at_nofreeze_knobs",
                c_nf["g"],
                c_nf["q"],
                c_nf["eta"],
                c_nf["alpha_share"],
                sc_fn,
                0.5 * (sl0_nf + sl1_nf),
            )
        )

        # 4. Firewalled L3: PF-J18 N_s = 40 exact-size continuity check (240 rows)
        for arm in L3_ARMS:
            c40 = cal_arms[arm]
            S0_40, sl0_40 = get_res("harm40", B_HARM40, "W_in_40_0", c40["g"])
            S1_40, sl1_40 = get_res("broad40", B_BROAD40, "W_in_40_1", c40["g"])
            yh40, p40, sn40 = online_hedge_two(
                S0_40, S1_40, tgt, c40["q"], c40["eta"], c40["alpha_share"], arm_mode(arm), block_ends=b_ends
            )
            sc40 = score_predictions(yh40, tgt, sched, p_hist=p40, block_snaps=sn40, is_twin_hyb=False)
            l3_rows.append(
                make_row(
                    seed, bench, arm, c40["g"], c40["q"], c40["eta"], c40["alpha_share"], sc40, 0.5 * (sl0_40 + sl1_40)
                )
            )

    return prim_rows, l1_rows, l3_rows


def write_csv(path, rows):
    fields = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def verify_seed_11101_invariants():
    inps = make_seed_inputs(11101)
    assert np.allclose(B_HARM48.T @ B_HARM48, np.eye(N48), atol=1e-12)
    assert np.allclose(B_BROAD48.T @ B_BROAD48, np.eye(N48), atol=1e-12)
    assert np.allclose(B_HYB48.T @ B_HYB48, np.eye(N48), atol=1e-12)
    assert np.allclose(B_HARM40.T @ B_HARM40, np.eye(N40), atol=1e-12)
    assert np.allclose(B_BROAD40.T @ B_BROAD40, np.eye(N40), atol=1e-12)
    assert np.array_equal(inps["W_in_96"][:N48], inps["W_in_48_0"])
    assert np.array_equal(inps["W_in_96"][N48:], inps["W_in_48_1"])
    for b in SWITCH_BENCHES:
        inp_full, tgt, reg, sched = stream(11101, b)
        assert inp_full.shape == (WASH + T,)
        assert tgt.shape == (T,)
        assert sum(lb for _, lb, _ in sched) == T
        assert all(sched[j][0] == sched[j - 2][0] for j in range(2, len(sched)))
    print(f"INVARIANTS OK (B2 GAP_HYB48={GAP_HYB48:.6f} rad, orthogonality, pairing, R1-R3)", flush=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    verify_seed_11101_invariants()
    build_cal_data()
    n_workers = min(8, os.cpu_count() or 4)

    with Pool(processes=n_workers) as pool:
        cal_arms = calibrate(pool)
        t_cal = time.time() - t0
        print(f"Calibration complete in {t_cal:.1f}s", flush=True)

        cal_payload = dict(
            protocol_commit=PROTOCOL_COMMIT,
            cal_seeds=CAL,
            test_seeds=[TEST[0], TEST[-1]],
            stream_base=STREAM_BASE,
            g_grid=G_GRID,
            q_grid=Q_GRID,
            eta_grid=ETA_GRID,
            alpha_grid=ALPHA_GRID,
            b2_invariants=B2_INVARIANTS,
            arms=cal_arms,
        )
        with open(os.path.join(OUT, "calibration.json"), "w") as f:
            json.dump(cal_payload, f, indent=2)

        res = pool.map(eval_seed, [(s, cal_arms) for s in TEST])

    prim_rows = []
    l1_rows = []
    l3_rows = []
    for pr, r1, r3 in res:
        prim_rows.extend(pr)
        l1_rows.extend(r1)
        l3_rows.extend(r3)

    assert len(prim_rows) == len(TEST) * len(SWITCH_BENCHES) * len(PRIMARY_ARMS)  # 840
    assert len(l1_rows) == len(TEST) * len(SWITCH_BENCHES) * 4  # 480
    assert len(l3_rows) == len(TEST) * len(SWITCH_BENCHES) * 2  # 240

    write_csv(os.path.join(OUT, "trials.csv"), prim_rows)
    write_csv(os.path.join(OUT, "l1_matched_knobs_trials.csv"), l1_rows)
    write_csv(os.path.join(OUT, "l3_n40_continuity_trials.csv"), l3_rows)

    wall_s = time.time() - t0
    run_info = dict(
        protocol_commit=PROTOCOL_COMMIT,
        cal_seeds=f"{CAL[0]}..{CAL[-1]}",
        test_seeds=f"{TEST[0]}..{TEST[-1]}",
        stream_base=STREAM_BASE,
        n_workers=n_workers,
        primary_rows=len(prim_rows),
        l1_rows=len(l1_rows),
        l3_rows=len(l3_rows),
        cal_s=round(t_cal, 2),
        wall_s=round(wall_s, 2),
        deviations=[],
    )
    with open(os.path.join(OUT, "run_info.json"), "w") as f:
        json.dump(run_info, f, indent=2)

    print(
        f"DONE PF-J19 in {wall_s:.1f}s (cal {t_cal:.1f}s): "
        f"primary={len(prim_rows)}, L1={len(l1_rows)}, L3={len(l3_rows)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
