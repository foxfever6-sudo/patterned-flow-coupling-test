"""PF-J16: Hybrid Narrowband + Broadband Eigen-Spectrum — Above the 50/50 Specialist Chord?
Standalone amended public protocol commit BEFORE any code or test seeds:
d7efe2e19199bad164ae5c9a7c9f05442855a1fa.
Calibration seeds: 8101-8110 (H1+H2 only). Test seeds: 8201-8240 (40 fresh, run once).
Stream RNG base: 1010000.
Note: Separate substrate eigen-spectrum study on locked Architecture v8/v9 1x fixed_kalman
(with cont_nlms in firewalled G4) — NOT a PF-J14 3x decoupled-Kalman continuation.
"""
import csv
import json
import math
import os
import time
from multiprocessing import Pool
import numpy as np

PROTOCOL_COMMIT = "d7efe2e19199bad164ae5c9a7c9f05442855a1fa"
BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "results")

N, D_IN, D_OUT = 80, 1, 1
T, BLOCK, WASH = 4000, 1000, 200
L_TRAJ = T + WASH + 40  # 4240
ENV_BURN = 200
AR_BURN = 200
RHO_ENV = 0.98

CAL = list(range(8101, 8111))
TEST = list(range(8201, 8241))
STREAM_BASE = 1010000

CLASSES = ["tanh", "linear_res"]
ARMS = [
    "hybrid_50_50",
    "hybrid_30_70",
    "detuned_hybrid_50_50",
    "harmonic_pure",
    "broadband_ortho",
    "hybrid_block_diag",
    "tapped_delay_ctrl",
]
BENCHES_PRIMARY = [
    "H1_harmonic_clean",
    "H2_inharmonic_clean",
    "H3_harmonic_noisy_stress",
    "H4_freq_shift_fragility",
    "H5_broadband_ar_control",
]
BENCH_G3 = "H6_switch_harm_broad"
ALL_BENCHES = BENCHES_PRIMARY + [BENCH_G3]

OMEGA_0 = math.pi / 10.0                 # 2*pi/20 = 0.314159265...
PHI = (1.0 + math.sqrt(5.0)) / 2.0       # 1.618033989...
C_HARM = [k * OMEGA_0 for k in (1, 2, 3, 4)]
C_DET = [k * PHI * OMEGA_0 for k in (1, 2, 3, 4)]
FREQS_HARM = [1.0 * OMEGA_0, 2.0 * OMEGA_0, 3.0 * OMEGA_0]
FREQS_DET = [1.0 * PHI * OMEGA_0, 2.0 * PHI * OMEGA_0, 3.0 * PHI * OMEGA_0]
FREQS_H2_GAP = [0.7854, 1.3900, 1.7800]

COMB_HW = 0.03
EXCL_HW = 0.080

G_GRID = [0.70, 0.85, 0.92, 0.96, 0.985, 0.995]
Q_GRID = [1e-5, 1e-4, 1e-3, 1e-2]
MU_GRID = [0.05, 0.1, 0.3, 0.5, 1.0]
NLMS_EPS = 1e-6
CAL_CLIP_LIMIT = 0.01  # 1% hard feasibility filter in linear_res calibration

DIAG = np.diag_indices(N)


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
    assert len(thetas) == N // 2
    B = np.zeros((N, N), dtype=float)
    for m, th in enumerate(thetas):
        c, s = math.cos(float(th)), math.sin(float(th))
        i = 2 * m
        B[i, i] = c
        B[i, i + 1] = -s
        B[i + 1, i] = s
        B[i + 1, i + 1] = c
    return B


# Construct frozen angle sets & verify Dove B2 gap invariant (abort immediately on violation)
COMB_HARM_5 = _comb_n(C_HARM, 5)
COMB_HARM_3 = _comb_n(C_HARM, 3)
COMB_HARM_10 = _comb_n(C_HARM, 10)
COMB_DET_5 = _comb_n(C_DET, 5)

BB_HARM_20, L_TOT_HARM = _excl_backbone(C_HARM, 20, EXCL_HW)
BB_HARM_28, L_TOT_HARM30 = _excl_backbone(C_HARM, 28, EXCL_HW)
BB_DET_20, L_TOT_DET = _excl_backbone(C_DET, 20, EXCL_HW)

GAP_HYB50 = _min_edge_gap(COMB_HARM_5, BB_HARM_20)
GAP_DET50 = _min_edge_gap(COMB_DET_5, BB_DET_20)
GAP_HYB30 = _min_edge_gap(COMB_HARM_3, BB_HARM_28)
GAP_DIFF_50 = abs(GAP_HYB50 - GAP_DET50)

# Hard abort invariant (PROTOCOL.md Section 3, Dove B2)
assert GAP_HYB50 >= 0.045, f"B2 invariant failed: GAP_HYB50={GAP_HYB50}"
assert GAP_DET50 >= 0.045, f"B2 invariant failed: GAP_DET50={GAP_DET50}"
assert GAP_HYB30 >= 0.045, f"B2 invariant failed: GAP_HYB30={GAP_HYB30}"
assert GAP_DIFF_50 <= 0.005, f"B2 invariant failed: |GAP_HYB50 - GAP_DET50|={GAP_DIFF_50}"

B2_INVARIANTS = dict(
    excl_hw=EXCL_HW,
    comb_hw=COMB_HW,
    surviving_arc_len_harm=round(L_TOT_HARM, 6),
    surviving_arc_len_det=round(L_TOT_DET, 6),
    min_edge_gap_hybrid_50_50=round(GAP_HYB50, 6),
    min_edge_gap_detuned_hybrid_50_50=round(GAP_DET50, 6),
    min_edge_gap_hybrid_30_70=round(GAP_HYB30, 6),
    abs_gap_diff_50_50=round(GAP_DIFF_50, 6),
    # Dove non-blocking logging note: nearest backbone distances to opposite tones & H2
    backbone_cross_tone_dists=dict(
        detuned_bb_to_harm_tones=[round(float(np.min(np.abs(BB_DET_20 - f))), 6) for f in FREQS_HARM],
        hybrid_bb_to_det_tones=[round(float(np.min(np.abs(BB_HARM_20 - f))), 6) for f in FREQS_DET],
        hybrid_bb_to_h2_tones=[round(float(np.min(np.abs(BB_HARM_20 - f))), 6) for f in FREQS_H2_GAP],
        detuned_bb_to_h2_tones=[round(float(np.min(np.abs(BB_DET_20 - f))), 6) for f in FREQS_H2_GAP],
    ),
)

THETA_HYB50 = np.concatenate([COMB_HARM_5, BB_HARM_20])
THETA_HYB30 = np.concatenate([COMB_HARM_3, BB_HARM_28])
THETA_DETHYB50 = np.concatenate([COMB_DET_5, BB_DET_20])
THETA_HARM_PURE = COMB_HARM_10
THETA_BROAD_40 = _unif(40)

B_HYB50 = _rot_block_diag(THETA_HYB50)
B_HYB30 = _rot_block_diag(THETA_HYB30)
B_DETHYB50 = _rot_block_diag(THETA_DETHYB50)
B_HARM_PURE = _rot_block_diag(THETA_HARM_PURE)
B_BROAD_40 = _rot_block_diag(THETA_BROAD_40)


def make_seed_matrices(seed):
    rng = np.random.default_rng(seed)
    G = rng.standard_normal((N, N))
    Q, R = np.linalg.qr(G)
    Q = Q * np.where(np.diag(R) >= 0.0, 1.0, -1.0)  # Haar-uniform O(80), shared Arms 1-5
    W_in = 0.5 * rng.standard_normal(N)             # shared Arms 1-6
    W_fir = (1.0 / math.sqrt(float(N))) * rng.standard_normal((N, N))  # tanh Arm 7

    return dict(
        W_hyb50=Q @ B_HYB50 @ Q.T,
        W_hyb30=Q @ B_HYB30 @ Q.T,
        W_dethyb50=Q @ B_DETHYB50 @ Q.T,
        W_harm=Q @ B_HARM_PURE @ Q.T,
        W_broad=Q @ B_BROAD_40 @ Q.T,
        W_bdiag=B_HYB50,
        W_in=W_in,
        W_fir=W_fir,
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
    y_clean = y_lin + 0.15 * np.tanh(2.0 * s[idx_eval] * s[idx_eval - 2] * s[idx_eval - 5])
    return y_clean, y_lin


def _y_ar_targets(u, idx_eval):
    y_lin = 0.60 * u[idx_eval - 3] + 0.25 * u[idx_eval - 9]
    y_clean = y_lin + 0.15 * np.tanh(2.0 * u[idx_eval] * u[idx_eval - 2] * u[idx_eval - 5])
    return y_clean, y_lin


def stream(seed, bench):
    rng = np.random.default_rng(STREAM_BASE + seed * 37 + ALL_BENCHES.index(bench) * 131)
    idx_eval = np.arange(T) + WASH  # 200..4199

    if bench == "H1_harmonic_clean":
        s = _mod_triad(rng, FREQS_HARM)
        inp_full = s[: WASH + T].copy()
        tgt, tgt_lin = _y_harm_targets(s, idx_eval)

    elif bench == "H2_inharmonic_clean":
        s = _mod_triad(rng, FREQS_H2_GAP)
        inp_full = s[: WASH + T].copy()
        tgt, tgt_lin = _y_harm_targets(s, idx_eval)

    elif bench == "H3_harmonic_noisy_stress":
        s = _mod_triad(rng, FREQS_HARM)
        inp_full = s[: WASH + T].copy()
        inp_full[:WASH] += 0.5 * rng.standard_normal(WASH)
        for b, sig in enumerate((0.5, 1.0, 2.0, 0.5)):
            sl = slice(WASH + b * BLOCK, WASH + (b + 1) * BLOCK)
            inp_full[sl] += sig * rng.standard_normal(BLOCK)
        tgt, tgt_lin = _y_harm_targets(s, idx_eval)

    elif bench == "H4_freq_shift_fragility":
        s_harm = _mod_triad(rng, FREQS_HARM)
        s_det = _mod_triad(rng, FREQS_DET)
        inp_full = np.empty(WASH + T, dtype=float)
        tgt = np.empty(T, dtype=float)
        tgt_lin = np.empty(T, dtype=float)
        inp_full[:WASH] = s_harm[:WASH] + 0.5 * rng.standard_normal(WASH)
        sched = [(s_harm, 0.5), (s_det, 0.5), (s_det, 1.5), (s_harm, 0.5)]
        for b, (sb, sig) in enumerate(sched):
            idx_b = np.arange(b * BLOCK, (b + 1) * BLOCK) + WASH
            sl_in = slice(WASH + b * BLOCK, WASH + (b + 1) * BLOCK)
            sl_out = slice(b * BLOCK, (b + 1) * BLOCK)
            inp_full[sl_in] = sb[idx_b] + sig * rng.standard_normal(BLOCK)
            yc, yl = _y_harm_targets(sb, idx_b)
            tgt[sl_out] = yc
            tgt_lin[sl_out] = yl

    elif bench == "H5_broadband_ar_control":
        u = _ar2_stream(rng)
        inp_full = u[: WASH + T].copy()
        tgt, tgt_lin = _y_ar_targets(u, idx_eval)

    elif bench == "H6_switch_harm_broad":  # Firewalled G3 diagnostic ONLY
        s_harm = _mod_triad(rng, FREQS_HARM)
        u = _ar2_stream(rng)
        inp_full = np.empty(WASH + T, dtype=float)
        tgt = np.empty(T, dtype=float)
        tgt_lin = np.empty(T, dtype=float)
        inp_full[:WASH] = s_harm[:WASH] + 1.5 * rng.standard_normal(WASH)
        for b in range(4):
            idx_b = np.arange(b * BLOCK, (b + 1) * BLOCK) + WASH
            sl_in = slice(WASH + b * BLOCK, WASH + (b + 1) * BLOCK)
            sl_out = slice(b * BLOCK, (b + 1) * BLOCK)
            if b in (0, 2):
                inp_full[sl_in] = s_harm[idx_b] + 1.5 * rng.standard_normal(BLOCK)
                yc, yl = _y_harm_targets(s_harm, idx_b)
            else:
                inp_full[sl_in] = u[idx_b]
                yc, yl = _y_ar_targets(u, idx_b)
            tgt[sl_out] = yc
            tgt_lin[sl_out] = yl
    else:
        raise ValueError(f"Unknown bench: {bench}")

    return inp_full, tgt, tgt_lin


def build_states(cls, arm, mats, g, inp_full):
    if arm == "tapped_delay_ctrl":
        U_buf = np.empty((T, N), dtype=float)
        for k in range(N):
            U_buf[:, k] = inp_full[WASH - k : WASH + T - k]
        if cls == "linear_res":
            return U_buf, 0.0
        return np.tanh(U_buf @ mats["W_fir"].T), 0.0

    w_map = {
        "hybrid_50_50": mats["W_hyb50"],
        "hybrid_30_70": mats["W_hyb30"],
        "detuned_hybrid_50_50": mats["W_dethyb50"],
        "harmonic_pure": mats["W_harm"],
        "broadband_ortho": mats["W_broad"],
        "hybrid_block_diag": mats["W_bdiag"],
    }
    W = w_map[arm]
    W_in = mats["W_in"]
    S = np.empty((T, N), dtype=float)
    x = np.zeros(N, dtype=float)
    clips = 0
    if cls == "tanh":
        for t in range(WASH + T):
            x = np.tanh(g * (W @ x) + W_in * inp_full[t])
            if t >= WASH:
                S[t - WASH] = x
    else:
        for t in range(WASH + T):
            x = g * (W @ x) + W_in * inp_full[t]
            c = np.abs(x) > 10.0
            clips += int(c.sum())
            x = np.clip(x, -10.0, 10.0)
            if t >= WASH:
                S[t - WASH] = x
    return S, clips / float((WASH + T) * N)


def r2_scalar(yhat, y):
    e = y - yhat
    mse = float(np.mean(e * e))
    var = float(np.mean((y - y.mean()) ** 2))
    return float(1.0 - mse / var), mse


def online_kalman(S, tgt, tgt_lin, q):
    w = np.zeros(N, dtype=float)
    P = np.eye(N, dtype=float)
    yhat = np.empty(T, dtype=float)
    for t in range(T):
        x = S[t]
        yh = float(x @ w)
        yhat[t] = yh
        e = float(tgt[t]) - yh
        P[DIAG] += q
        Px = P @ x
        gain = Px / (1.0 + float(x @ Px))
        w += gain * e
        P -= np.outer(gain, Px)
    r2, mse = r2_scalar(yhat, tgt)
    r2_l, _ = r2_scalar(yhat, tgt_lin)
    br2 = [r2_scalar(yhat[b * BLOCK : (b + 1) * BLOCK], tgt[b * BLOCK : (b + 1) * BLOCK])[0] for b in range(4)]
    return r2, mse, r2_l, br2


def online_nlms(S, tgt, tgt_lin, mu):
    w = np.zeros(N, dtype=float)
    yhat = np.empty(T, dtype=float)
    for t in range(T):
        x = S[t]
        yh = float(x @ w)
        yhat[t] = yh
        e = float(tgt[t]) - yh
        w += (mu / (NLMS_EPS + float(x @ x))) * e * x
    r2, mse = r2_scalar(yhat, tgt)
    r2_l, _ = r2_scalar(yhat, tgt_lin)
    br2 = [r2_scalar(yhat[b * BLOCK : (b + 1) * BLOCK], tgt[b * BLOCK : (b + 1) * BLOCK])[0] for b in range(4)]
    return r2, mse, r2_l, br2


CAL_RAW = []


def build_cal_raw():
    CAL_RAW.clear()
    for s in CAL:
        mats = make_seed_matrices(s)
        for bench in BENCHES_PRIMARY[:2]:  # H1 + H2 ONLY
            inp_full, tgt, tgt_lin = stream(s, bench)
            CAL_RAW.append((s, bench, mats, inp_full, tgt, tgt_lin))


def cal_job_gq(args):
    cls, arm, g = args
    clip_list = []
    q_r2 = {q: [] for q in Q_GRID}
    for _s, _bench, mats, inp_full, tgt, tgt_lin in CAL_RAW:
        S, clip = build_states(cls, arm, mats, g, inp_full)
        clip_list.append(clip)
        for q in Q_GRID:
            r2, _, _, _ = online_kalman(S, tgt, tgt_lin, q)
            q_r2[q].append(r2)
    return g, float(np.mean(clip_list)), {q: float(np.mean(v)) for q, v in q_r2.items()}


def cal_job_mu(args):
    cls, arm, g = args
    mu_r2 = {mu: [] for mu in MU_GRID}
    for _s, _bench, mats, inp_full, tgt, tgt_lin in CAL_RAW:
        S, _clip = build_states(cls, arm, mats, g, inp_full)
        for mu in MU_GRID:
            r2, _, _, _ = online_nlms(S, tgt, tgt_lin, mu)
            mu_r2[mu].append(r2)
    return {mu: float(np.mean(v)) for mu, v in mu_r2.items()}


def calibrate(pool):
    knobs = {}
    for cls in CLASSES:
        knobs[cls] = {}
        for arm in ARMS:
            g_list = [0.0] if arm == "tapped_delay_ctrl" else G_GRID
            res = pool.map(cal_job_gq, [(cls, arm, g) for g in g_list])

            candidates = []
            for g, mean_clip, q_scores in res:
                feasible = True if (cls == "tanh" or mean_clip < CAL_CLIP_LIMIT) else False
                for q, score in q_scores.items():
                    candidates.append(dict(g=g, q=q, score=score, clip=mean_clip, feasible=feasible))

            feas = [c for c in candidates if c["feasible"]]
            used_fallback = False
            if feas:
                best = max(feas, key=lambda c: c["score"])
            else:
                used_fallback = True
                min_clip = min(c["clip"] for c in candidates)
                best = max([c for c in candidates if c["clip"] <= min_clip + 1e-12], key=lambda c: c["score"])

            g_sel, q_sel = best["g"], best["q"]
            g_edge = False if arm == "tapped_delay_ctrl" else (g_sel in (G_GRID[0], G_GRID[-1]))
            q_edge = q_sel in (Q_GRID[0], Q_GRID[-1])

            mu_scores = cal_job_mu((cls, arm, g_sel))
            mu_sel = max(MU_GRID, key=lambda m: mu_scores[m])
            mu_edge = mu_sel in (MU_GRID[0], MU_GRID[-1])

            knobs[cls][arm] = dict(
                g=g_sel,
                g_edge=g_edge,
                q=q_sel,
                q_edge=q_edge,
                cal_r2=round(best["score"], 6),
                cal_clip_frac=round(best["clip"], 6),
                clip_fallback=used_fallback,
                mu=mu_sel,
                mu_edge=mu_edge,
                cal_nlms_r2=round(mu_scores[mu_sel], 6),
            )
            print(
                f"CAL {cls:10s} {arm:22s} -> g={g_sel:5.3f}(edge={g_edge}) q={q_sel:<6g}(edge={q_edge}) "
                f"r2={best['score']:.4f} clip={best['clip']:.5f} | nlms mu={mu_sel} r2={mu_scores[mu_sel]:.4f}",
                flush=True,
            )
    return knobs


def mac_and_mem(cls, arm):
    rd_kal = 2 * N * N + 3 * N  # 13,040
    rd_nlms = 3 * N             # 240
    if arm in ("hybrid_50_50", "hybrid_30_70", "detuned_hybrid_50_50", "harmonic_pure", "broadband_ortho"):
        feat_mac, nnz, mem_kal = N * N + N, N * N, N * N + N + N * N + N
    elif arm == "hybrid_block_diag":
        feat_mac, nnz, mem_kal = 2 * N + N, 2 * N, 2 * N + N + N * N + N
    elif arm == "tapped_delay_ctrl":
        if cls == "linear_res":
            feat_mac, nnz, mem_kal = 0, 0, N + N * N + N
        else:
            feat_mac, nnz, mem_kal = N * N, N * N, N * N + N * N + N
    else:
        raise ValueError(arm)
    return feat_mac, rd_kal, rd_nlms, nnz, mem_kal


def test_seed(args):
    seed, knobs = args
    mats = make_seed_matrices(seed)
    pri_rows = []
    g1_rows = []
    g3_rows = []
    g4_rows = []

    for bench in ALL_BENCHES:
        inp_full, tgt, tgt_lin = stream(seed, bench)
        is_g3 = bench == BENCH_G3
        for cls in CLASSES:
            for arm in ARMS:
                k = knobs[cls][arm]
                S, clip = build_states(cls, arm, mats, k["g"], inp_full)
                feat_mac, rd_kal, rd_nlms, nnz, mem_kal = mac_and_mem(cls, arm)

                r2, mse, r2_l, br2 = online_kalman(S, tgt, tgt_lin, k["q"])
                row = dict(
                    seed=seed,
                    bench=bench,
                    cls=cls,
                    arm=arm,
                    g=k["g"],
                    q=k["q"],
                    r2=r2,
                    mse=mse,
                    r2_lin=r2_l,
                    block_r2=";".join(f"{b:.6f}" for b in br2),
                    clip_frac=clip,
                    feature_mac=feat_mac,
                    readout_mac=rd_kal,
                    mac_step=feat_mac + rd_kal,
                    nnz_W=nnz,
                    memory_floats=mem_kal,
                )
                if is_g3:
                    g3_rows.append(row)
                else:
                    pri_rows.append(row)
                    # Firewalled G4 cont_nlms readout on H1-H5
                    nr2, nmse, nr2_l, nbr2 = online_nlms(S, tgt, tgt_lin, k["mu"])
                    g4_rows.append(dict(
                        seed=seed,
                        bench=bench,
                        cls=cls,
                        arm=arm,
                        g=k["g"],
                        mu=k["mu"],
                        r2=nr2,
                        mse=nmse,
                        r2_lin=nr2_l,
                        block_r2=";".join(f"{b:.6f}" for b in nbr2),
                        clip_frac=clip,
                        feature_mac=feat_mac,
                        readout_mac=rd_nlms,
                        mac_step=feat_mac + rd_nlms,
                        nnz_W=nnz,
                    ))

            # Firewalled G1 exact matched-(g, q) audit: hybrid_block_diag at hybrid_50_50's (g, q) on H1-H5
            if not is_g3:
                kh = knobs[cls]["hybrid_50_50"]
                S_mg, clip_mg = build_states(cls, "hybrid_block_diag", mats, kh["g"], inp_full)
                feat_mac, rd_kal, _rd_nlms, nnz, mem_kal = mac_and_mem(cls, "hybrid_block_diag")
                r2_mg, mse_mg, r2_l_mg, br2_mg = online_kalman(S_mg, tgt, tgt_lin, kh["q"])
                g1_rows.append(dict(
                    seed=seed,
                    bench=bench,
                    cls=cls,
                    arm="hybrid_block_diag_matched_g",
                    g=kh["g"],
                    q=kh["q"],
                    r2=r2_mg,
                    mse=mse_mg,
                    r2_lin=r2_l_mg,
                    block_r2=";".join(f"{b:.6f}" for b in br2_mg),
                    clip_frac=clip_mg,
                    feature_mac=feat_mac,
                    readout_mac=rd_kal,
                    mac_step=feat_mac + rd_kal,
                    nnz_W=nnz,
                    memory_floats=mem_kal,
                ))
    return pri_rows, g1_rows, g3_rows, g4_rows


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    build_cal_raw()
    n_workers = min(8, os.cpu_count() or 4)
    print(f"PF-J16 start | protocol={PROTOCOL_COMMIT} | workers={n_workers}", flush=True)
    print(f"B2 gap invariants OK: {B2_INVARIANTS}", flush=True)
    with Pool(n_workers) as pool:
        knobs = calibrate(pool)
        with open(os.path.join(OUT, "calibration.json"), "w") as f:
            json.dump(
                dict(
                    protocol_commit=PROTOCOL_COMMIT,
                    cal_seeds=CAL,
                    stream_base=STREAM_BASE,
                    g_grid=G_GRID,
                    q_grid=Q_GRID,
                    mu_grid=MU_GRID,
                    nlms_eps=NLMS_EPS,
                    cal_clip_limit=CAL_CLIP_LIMIT,
                    freqs=dict(omega_0=OMEGA_0, phi=PHI, h1=FREQS_HARM, h2_gap=FREQS_H2_GAP, detuned=FREQS_DET),
                    b2_invariants=B2_INVARIANTS,
                    knobs=knobs,
                ),
                f,
                indent=2,
            )
        p_rows, g1_rows, g3_rows, g4_rows = [], [], [], []
        for i, (pr, g1, g3, g4) in enumerate(pool.imap_unordered(test_seed, [(s, knobs) for s in TEST])):
            p_rows.extend(pr)
            g1_rows.extend(g1)
            g3_rows.extend(g3)
            g4_rows.extend(g4)
            if (i + 1) % 5 == 0 or (i + 1) == len(TEST):
                print(f"test seed done {i+1}/{len(TEST)} wall={time.time()-t0:.1f}s", flush=True)

    for rows_list, fname in [
        (p_rows, "trials.csv"),
        (g1_rows, "g1_matched_g_trials.csv"),
        (g3_rows, "g3_switch_trials.csv"),
        (g4_rows, "g4_nlms_trials.csv"),
    ]:
        rows_list.sort(key=lambda r: (r["seed"], r["bench"], r["cls"], r["arm"]))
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
                g1_matched_g_rows=len(g1_rows),
                g3_switch_rows=len(g3_rows),
                g4_nlms_rows=len(g4_rows),
                n_workers=n_workers,
            ),
            f,
            indent=2,
        )
    print(
        f"DONE wall={time.time()-t0:.1f}s primary={len(p_rows)} g1={len(g1_rows)} g3={len(g3_rows)} g4={len(g4_rows)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
