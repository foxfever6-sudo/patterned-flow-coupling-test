"""PF-J15: Harmonic Resonance — Frequency-Specific Recurrent Gain vs Exact Iso-Norm / Iso-MAC Broadband.
Standalone amended public protocol commit BEFORE any code or test seeds:
458b38551bb0b83fc157923553301e6caa7bb0a6.
Calibration seeds: 7101-7110 (H1+H2 only). Test seeds: 7201-7240 (40 fresh, run once).
Stream RNG base: 910000.
Note: Separate substrate eigen-spectrum study using Architecture v8 locked 1x fixed_kalman
(and firewalled F3 cont_nlms) — NOT a PF-J14 3x decoupled-Kalman continuation.
"""
import csv
import json
import math
import os
import time
from multiprocessing import Pool
import numpy as np

PROTOCOL_COMMIT = "458b38551bb0b83fc157923553301e6caa7bb0a6"
BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "results")

N, D_IN, D_OUT = 80, 1, 1
T, BLOCK, WASH = 4000, 1000, 200
L_TRAJ = T + WASH + 40  # 4240
ENV_BURN = 200
AR_BURN = 200
RHO_ENV = 0.98

CAL = list(range(7101, 7111))
TEST = list(range(7201, 7241))
STREAM_BASE = 910000

CLASSES = ["tanh", "linear_res"]
ARMS = [
    "harmonic_bank",
    "broadband_ortho",
    "detuned_narrowband",
    "harmonic_block_diag",
    "sparse_broadband_std",
    "tapped_delay_ctrl",
]
BENCHES = [
    "H1_harmonic_clean",
    "H2_inharmonic_clean",
    "H3_harmonic_noisy_stress",
    "H4_freq_shift_fragility",
    "H5_broadband_ar_control",
]

OMEGA_0 = math.pi / 10.0                 # 2*pi/20 = 0.314159265...
PHI = (1.0 + math.sqrt(5.0)) / 2.0       # 1.618033989...
FREQS_HARM = [1.0 * OMEGA_0, 2.0 * OMEGA_0, 3.0 * OMEGA_0]
FREQS_DET = [1.0 * PHI * OMEGA_0, 2.0 * PHI * OMEGA_0, 3.0 * PHI * OMEGA_0]
FREQS_H2_GAP = [0.7854, 1.3900, 1.7800]  # >= 0.103 rad clear of all harmonic & detuned combs

G_GRID = [0.70, 0.85, 0.92, 0.96, 0.985, 0.995]
Q_GRID = [1e-5, 1e-4, 1e-3, 1e-2]
MU_GRID = [0.05, 0.1, 0.3, 0.5, 1.0]
NLMS_EPS = 1e-6
CAL_CLIP_LIMIT = 0.01  # 1% hard feasibility filter in linear_res calibration

DIAG = np.diag_indices(N)


def _comb(centers):
    return np.concatenate([c + np.linspace(-0.03, 0.03, 10) for c in centers])


THETA_HARM = _comb([k * OMEGA_0 for k in (1, 2, 3, 4)])
THETA_UNIF = np.array([math.pi * (m + 0.5) / 40.0 for m in range(40)], dtype=float)
THETA_DET = _comb([k * PHI * OMEGA_0 for k in (1, 2, 3, 4)])


def _rot_block_diag(thetas):
    B = np.zeros((N, N), dtype=float)
    for m, th in enumerate(thetas):
        c, s = math.cos(float(th)), math.sin(float(th))
        i = 2 * m
        B[i, i] = c
        B[i, i + 1] = -s
        B[i + 1, i] = s
        B[i + 1, i + 1] = c
    return B


B_HARM = _rot_block_diag(THETA_HARM)
B_UNIF = _rot_block_diag(THETA_UNIF)
B_DET = _rot_block_diag(THETA_DET)


def make_seed_matrices(seed):
    rng = np.random.default_rng(seed)
    G = rng.standard_normal((N, N))
    Q, R = np.linalg.qr(G)
    Q = Q * np.where(np.diag(R) >= 0.0, 1.0, -1.0)  # Haar-uniform O(80)
    W_in = 0.5 * rng.standard_normal(N)

    # 10% sparse Gaussian with rho > 0 guard
    while True:
        W_sp = rng.standard_normal((N, N)) * (rng.random((N, N)) < 0.1)
        rho = float(np.max(np.abs(np.linalg.eigvals(W_sp))))
        if rho >= 1e-8:
            W_sp /= rho
            break
    nnz_sp = int(np.count_nonzero(W_sp))
    opnorm_sp = float(np.linalg.norm(W_sp, ord=2))

    # Matched nonlinear FIR weights for tanh tapped_delay_ctrl
    W_fir = (1.0 / math.sqrt(float(N))) * rng.standard_normal((N, N))

    return dict(
        W_harm=Q @ B_HARM @ Q.T,
        W_broad=Q @ B_UNIF @ Q.T,
        W_det=Q @ B_DET @ Q.T,
        W_bdiag=B_HARM,
        W_sparse=W_sp,
        W_in=W_in,
        W_fir=W_fir,
        nnz_sparse=nnz_sp,
        opnorm_sparse=opnorm_sp,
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
        a_tr = a[ENV_BURN:]
        b_tr = b[ENV_BURN:]
        s_raw += a_tr * np.cos(f * t_idx) + b_tr * np.sin(f * t_idx)
    s_raw /= math.sqrt(3.0)
    return (s_raw - s_raw.mean()) / s_raw.std()


def _y_targets(s, idx_eval):
    y_lin = 0.60 * s[idx_eval + 5] + 0.25 * s[idx_eval - 7]
    y_clean = y_lin + 0.15 * np.tanh(2.0 * s[idx_eval] * s[idx_eval - 2] * s[idx_eval - 5])
    return y_clean, y_lin


def stream(seed, bench):
    rng = np.random.default_rng(STREAM_BASE + seed * 37 + BENCHES.index(bench) * 131)
    idx_eval = np.arange(T) + WASH  # 200..4199

    if bench == "H1_harmonic_clean":
        s = _mod_triad(rng, FREQS_HARM)
        inp_full = s[: WASH + T].copy()
        tgt, tgt_lin = _y_targets(s, idx_eval)

    elif bench == "H2_inharmonic_clean":
        s = _mod_triad(rng, FREQS_H2_GAP)
        inp_full = s[: WASH + T].copy()
        tgt, tgt_lin = _y_targets(s, idx_eval)

    elif bench == "H3_harmonic_noisy_stress":
        s = _mod_triad(rng, FREQS_HARM)
        inp_full = s[: WASH + T].copy()
        inp_full[:WASH] += 0.5 * rng.standard_normal(WASH)
        for b, sig in enumerate((0.5, 1.0, 2.0, 0.5)):
            sl = slice(WASH + b * BLOCK, WASH + (b + 1) * BLOCK)
            inp_full[sl] += sig * rng.standard_normal(BLOCK)
        tgt, tgt_lin = _y_targets(s, idx_eval)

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
            yc, yl = _y_targets(sb, idx_b)
            tgt[sl_out] = yc
            tgt_lin[sl_out] = yl

    elif bench == "H5_broadband_ar_control":
        total = AR_BURN + L_TRAJ
        eps = rng.standard_normal(total)
        u_raw = np.zeros(total, dtype=float)
        for i in range(2, total):
            u_raw[i] = 0.35 * u_raw[i - 1] - 0.20 * u_raw[i - 2] + eps[i]
        u = u_raw[AR_BURN:]
        u = (u - u.mean()) / u.std()
        inp_full = u[: WASH + T].copy()
        tgt_lin = 0.60 * u[idx_eval - 3] + 0.25 * u[idx_eval - 9]
        tgt = tgt_lin + 0.15 * np.tanh(2.0 * u[idx_eval] * u[idx_eval - 2] * u[idx_eval - 5])

    else:
        raise ValueError(f"Unknown bench: {bench}")

    return inp_full, tgt, tgt_lin


def build_states(cls, arm, mats, g, inp_full):
    if arm == "tapped_delay_ctrl":
        # Strictly causal 80-tap lag buffer: u_buf[t, k] = inp_full[WASH + t - k]
        # At t=0, k=79 -> index 121 >= 0 (zero future leakage)
        U_buf = np.empty((T, N), dtype=float)
        for k in range(N):
            U_buf[:, k] = inp_full[WASH - k : WASH + T - k]
        if cls == "linear_res":
            return U_buf, 0.0
        return np.tanh(U_buf @ mats["W_fir"].T), 0.0

    w_map = {
        "harmonic_bank": mats["W_harm"],
        "broadband_ortho": mats["W_broad"],
        "detuned_narrowband": mats["W_det"],
        "harmonic_block_diag": mats["W_bdiag"],
        "sparse_broadband_std": mats["W_sparse"],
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
    else:  # unleaked linear_res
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
        for bench in BENCHES[:2]:  # H1 + H2 ONLY
            inp_full, tgt, tgt_lin = stream(s, bench)
            CAL_RAW.append((s, bench, mats, inp_full, tgt, tgt_lin))


def cal_job_gq(args):
    cls, arm, g = args
    # Build states once per (cal_item, g), evaluate all Q_GRID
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

            # Apply hard clip_frac < 1% feasibility filter in linear_res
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

            # F3 firewalled cont_nlms calibration on H1 + H2 at frozen g_sel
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
                harm_low_g_h2_note=(arm == "harmonic_bank" and g_sel < 0.985),
            )
            print(
                f"CAL {cls:10s} {arm:20s} -> g={g_sel:5.3f}(edge={g_edge}) q={q_sel:<6g}(edge={q_edge}) "
                f"r2={best['score']:.4f} clip={best['clip']:.5f} | nlms mu={mu_sel} r2={mu_scores[mu_sel]:.4f}",
                flush=True,
            )
    return knobs


def mac_and_mem(cls, arm, nnz_sparse):
    rd_kal = 2 * N * N + 3 * N  # 13,040 (matches PF-J14 D_out=1 convention)
    rd_nlms = 3 * N             # 240
    if arm in ("harmonic_bank", "broadband_ortho", "detuned_narrowband"):
        feat_mac, nnz, mem_kal = N * N + N, N * N, N * N + N + N * N + N
    elif arm == "harmonic_block_diag":
        feat_mac, nnz, mem_kal = 2 * N + N, 2 * N, 2 * N + N + N * N + N
    elif arm == "sparse_broadband_std":
        feat_mac, nnz, mem_kal = nnz_sparse + N, nnz_sparse, nnz_sparse + N + N * N + N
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
    f3_rows = []

    for bench in BENCHES:
        inp_full, tgt, tgt_lin = stream(seed, bench)
        for cls in CLASSES:
            for arm in ARMS:
                k = knobs[cls][arm]
                S, clip = build_states(cls, arm, mats, k["g"], inp_full)
                feat_mac, rd_kal, rd_nlms, nnz, mem_kal = mac_and_mem(cls, arm, mats["nnz_sparse"])

                r2, mse, r2_l, br2 = online_kalman(S, tgt, tgt_lin, k["q"])
                pri_rows.append(dict(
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
                    opnorm_sparse=round(mats["opnorm_sparse"], 6) if arm == "sparse_broadband_std" else 1.0,
                ))

                # Firewalled F3 cont_nlms readout
                nr2, nmse, nr2_l, nbr2 = online_nlms(S, tgt, tgt_lin, k["mu"])
                f3_rows.append(dict(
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
    return pri_rows, f3_rows


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    build_cal_raw()
    n_workers = min(8, os.cpu_count() or 4)
    print(f"PF-J15 start | protocol={PROTOCOL_COMMIT} | workers={n_workers}", flush=True)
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
                    knobs=knobs,
                ),
                f,
                indent=2,
            )
        p_rows, f_rows = [], []
        for i, (pr, fr) in enumerate(pool.imap_unordered(test_seed, [(s, knobs) for s in TEST])):
            p_rows.extend(pr)
            f_rows.extend(fr)
            if (i + 1) % 5 == 0 or (i + 1) == len(TEST):
                print(f"test seed done {i+1}/{len(TEST)} wall={time.time()-t0:.1f}s", flush=True)

    p_rows.sort(key=lambda r: (r["seed"], r["bench"], r["cls"], r["arm"]))
    f_rows.sort(key=lambda r: (r["seed"], r["bench"], r["cls"], r["arm"]))
    with open(os.path.join(OUT, "trials.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(p_rows[0].keys()))
        wr.writeheader()
        wr.writerows(p_rows)
    with open(os.path.join(OUT, "f3_nlms_trials.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(f_rows[0].keys()))
        wr.writeheader()
        wr.writerows(f_rows)
    with open(os.path.join(OUT, "run_info.json"), "w") as f:
        json.dump(
            dict(
                protocol_commit=PROTOCOL_COMMIT,
                wall_s=round(time.time() - t0, 2),
                cal_seeds=CAL,
                test_seeds=TEST,
                stream_base=STREAM_BASE,
                primary_rows=len(p_rows),
                f3_nlms_rows=len(f_rows),
                n_workers=n_workers,
            ),
            f,
            indent=2,
        )
    print(f"DONE wall={time.time()-t0:.1f}s primary_rows={len(p_rows)} f3_nlms_rows={len(f_rows)}", flush=True)


if __name__ == "__main__":
    main()
