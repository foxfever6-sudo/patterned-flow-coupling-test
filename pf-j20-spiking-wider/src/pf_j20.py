"""PF-J20: Wider Spiking LIF Substrate Grid vs Matched-MAC tanh & linear_ssm —
Coupling-Peak Transfer & Online Viability.
Standalone public protocol commit BEFORE any code or test seeds (Dove GO):
9cad719643593a588921e3fdad04b5d0d55c36ab.
Calibration seeds: 12101-12110 (D1+D2 offline; O1+O2 online).
Test seeds: 12201-12240 (40 fresh paired seeds, run once).
Stream RNG base: 1410000.
Does NOT reopen PF-J14, PF-J17, PF-J18, or PF-J19.
"""
import csv
import json
import os
import time
from multiprocessing import Pool

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import numpy as np

PROTOCOL_COMMIT = "9cad719643593a588921e3fdad04b5d0d55c36ab"
BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "results")

N = 80
NNZ = 640
T, WASH = 2000, 200
L_TRAJ = T + WASH + 40  # 2240
DIAG80 = np.diag_indices(N)

CAL = list(range(12101, 12111))
TEST = list(range(12201, 12241))
STREAM_BASE = 1410000

CLASSES = [
    "lif_wide_tuned",
    "lif_pfj5_wide_g",
    "tanh_matched",
    "linear_ssm_matched",
]

OFFLINE_BENCHES = ["D1_white_d5", "D2_ar2_d5", "D3_narma_nl"]
ONLINE_BENCHES = ["O1_shift_white", "O2_shift_ar2"]
ALL_BENCHES = OFFLINE_BENCHES + ONLINE_BENCHES

G_LIF = [0.05, 0.15, 0.35, 0.75, 1.25, 2.0, 3.0, 4.5, 6.5, 9.0, 12.0, 16.0, 24.0]
G_CONT = [0.05, 0.15, 0.30, 0.50, 0.70, 0.85, 0.95, 1.05, 1.25, 1.60, 2.20, 3.20, 5.00]

Q_ONLINE = [1e-5, 1e-4, 1e-3, 1e-2, 1e-1]
MU_ONLINE = [0.05, 0.1, 0.3, 0.5, 1.0]

# Exact 27-point operating-point grids (3x3x3) for the 3 matched classes; 1 point for lif_pfj5_wide_g
OP_GRIDS = {
    "lif_wide_tuned": [
        dict(beta_m=bm, v_rest=vr, win_scale=ws)
        for bm in (0.75, 0.90, 0.97)
        for vr in (0.0, 0.60, 0.95)
        for ws in (0.5, 1.0, 2.0)
    ],
    "lif_pfj5_wide_g": [
        dict(beta_m=0.90, v_rest=0.0, win_scale=0.5),
    ],
    "tanh_matched": [
        dict(a=a, b_0=b0, win_scale=ws)
        for a in (0.25, 0.50, 1.0)
        for b0 in (0.0, 0.30, 0.60)
        for ws in (0.5, 1.0, 2.0)
    ],
    "linear_ssm_matched": [
        dict(a=a, beta_z=bz, win_scale=ws)
        for a in (0.25, 0.50, 1.0)
        for bz in (0.0, 0.50, 0.90)
        for ws in (0.5, 1.0, 2.0)
    ],
}

G_GRIDS = {
    "lif_wide_tuned": G_LIF,
    "lif_pfj5_wide_g": G_LIF,
    "tanh_matched": G_CONT,
    "linear_ssm_matched": G_CONT,
}


def make_seed(seed):
    """Exact frozen shared sparse W (nnz=640, rho=1.0, resampling guard) & W_in_base."""
    rng = np.random.default_rng(seed)
    while True:
        idx = rng.choice(N * N, size=NNZ, replace=False)
        vals = rng.standard_normal(NNZ)
        W = np.zeros(N * N, dtype=float)
        W[idx] = vals
        W = W.reshape(N, N)
        rho = float(np.max(np.abs(np.linalg.eigvals(W))))
        if rho >= 1e-8:
            W /= rho
            break
    W_in_base = rng.standard_normal(N)
    return W, W_in_base


def _ar2(rng):
    e = rng.standard_normal(L_TRAJ)
    u = np.zeros(L_TRAJ, dtype=float)
    for i in range(2, L_TRAJ):
        u[i] = 1.2 * u[i - 1] - 0.6 * u[i - 2] + 0.7 * e[i]
    u /= float(u.std())
    return u


def stream(seed, bench):
    rng = np.random.default_rng(STREAM_BASE + seed * 37 + ALL_BENCHES.index(bench) * 131)
    idx_eval = np.arange(T) + WASH
    if bench == "D1_white_d5":
        u = rng.standard_normal(L_TRAJ)
        y = u[idx_eval - 5].copy()
        return u, y
    if bench == "D2_ar2_d5":
        u = _ar2(rng)
        y = u[idx_eval - 5].copy()
        return u, y
    if bench == "D3_narma_nl":
        u = _ar2(rng)
        y = (
            0.55 * u[idx_eval - 3]
            + 0.25 * u[idx_eval - 7]
            + 0.20 * np.tanh(2.0 * u[idx_eval - 1] * u[idx_eval - 4])
        )
        return u, y
    if bench == "O1_shift_white":
        u = rng.standard_normal(L_TRAJ)
        y = np.empty(T, dtype=float)
        y[:1000] = u[WASH - 5 : WASH - 5 + 1000]
        y[1000:] = u[WASH + 1000 - 12 : WASH + 1000 - 12 + 1000]
        return u, y
    if bench == "O2_shift_ar2":
        u = _ar2(rng)
        y = np.empty(T, dtype=float)
        y[:1000] = u[WASH - 5 : WASH - 5 + 1000]
        y[1000:] = u[WASH + 1000 - 12 : WASH + 1000 - 12 + 1000]
        return u, y
    raise ValueError(f"Unknown bench: {bench}")


def run_substrate_batch(
    cls,
    W,
    W_in_base,
    u,
    g_list,
    op,
    beta_z_override=None,
    subtractive_reset=False,
    center_override=None,
    WT=None,
):
    """Run substrate over 0..WASH+T-1 for all gains in g_list simultaneously.
    Returns (S_all[G, T, N], clip_fracs[G], fire_rates[G]).
    Uses exact protocol parenthesization g * (W @ state).
    """
    G = len(g_list)
    g_col = np.asarray(g_list, dtype=float)[:, None]
    WT_c = np.ascontiguousarray(W.T) if WT is None else WT
    S_all = np.empty((G, T, N), dtype=float)
    total_steps = WASH + T
    denom = float(total_steps * N)

    if cls in ("lif_wide_tuned", "lif_pfj5_wide_g"):
        beta_m = float(op["beta_m"])
        v_rest = float(op["v_rest"])
        ws = float(op["win_scale"])
        beta_z = 0.90 if beta_z_override is None else float(beta_z_override)
        do_center = (cls == "lif_wide_tuned") if center_override is None else bool(center_override)
        I_bias = (1.0 - beta_m) * v_rest
        Win = (ws * W_in_base)[None, :]

        v = np.zeros((G, N), dtype=float)
        s = np.zeros((G, N), dtype=float)
        z = np.zeros((G, N), dtype=float)
        m = np.zeros((G, N), dtype=float)
        clips = np.zeros(G, dtype=np.int64)
        spikes = np.zeros(G, dtype=np.int64)
        for t in range(total_steps):
            v_pre = beta_m * v + (s @ WT_c) * g_col + Win * u[t] + I_bias
            c_mask = (v_pre > 10.0) | (v_pre < -10.0)
            if c_mask.any():
                clips += c_mask.sum(axis=1)
                np.clip(v_pre, -10.0, 10.0, out=v_pre)
            sp = v_pre >= 1.0
            s = sp.astype(float)
            if subtractive_reset:
                v = np.where(sp, np.clip(v_pre - 1.0, -10.0, 10.0), v_pre)
            else:
                v = np.where(sp, 0.0, v_pre)
            z = beta_z * z + s
            spikes += sp.sum(axis=1)
            if do_center:
                m = 0.99 * m + 0.01 * z
                if t >= WASH:
                    S_all[:, t - WASH, :] = z - m
            else:
                if t >= WASH:
                    S_all[:, t - WASH, :] = z
        return S_all, (clips / denom).tolist(), (spikes / denom).tolist()

    if cls == "tanh_matched":
        a = float(op["a"])
        b_0 = float(op["b_0"])
        ws = float(op["win_scale"])
        one_m_a = 1.0 - a
        Win = (ws * W_in_base)[None, :]
        x = np.zeros((G, N), dtype=float)
        m = np.zeros((G, N), dtype=float)
        for t in range(total_steps):
            pre = (x @ WT_c) * g_col + Win * u[t] + b_0
            x = one_m_a * x + a * np.tanh(pre)
            m = 0.99 * m + 0.01 * x
            if t >= WASH:
                S_all[:, t - WASH, :] = x - m
        return S_all, [0.0] * G, [-1.0] * G

    if cls == "linear_ssm_matched":
        a = float(op["a"])
        beta_z = float(op["beta_z"])
        ws = float(op["win_scale"])
        one_m_a = 1.0 - a
        Win = (ws * W_in_base)[None, :]
        x = np.zeros((G, N), dtype=float)
        z = np.zeros((G, N), dtype=float)
        m = np.zeros((G, N), dtype=float)
        clips = np.zeros(G, dtype=np.int64)
        for t in range(total_steps):
            x_raw = one_m_a * x + a * ((x @ WT_c) * g_col + Win * u[t])
            c_mask = (x_raw > 10.0) | (x_raw < -10.0)
            if c_mask.any():
                clips += c_mask.sum(axis=1)
                np.clip(x_raw, -10.0, 10.0, out=x_raw)
            x = x_raw
            z = beta_z * z + x
            m = 0.99 * m + 0.01 * z
            if t >= WASH:
                S_all[:, t - WASH, :] = z - m
        return S_all, (clips / denom).tolist(), [-1.0] * G

    raise ValueError(f"Unknown cls: {cls}")


def run_substrate(
    cls, W, W_in_base, u, g, op, beta_z_override=None, subtractive_reset=False, center_override=None, WT=None
):
    S_all, cls_l, frs_l = run_substrate_batch(
        cls, W, W_in_base, u, [g], op, beta_z_override, subtractive_reset, center_override, WT=WT
    )
    return S_all[0], cls_l[0], frs_l[0]


def r2_scalar(yhat, y):
    e = y - yhat
    mse = float(np.mean(e * e))
    var = float(np.mean((y - y.mean()) ** 2))
    return float(1.0 - mse / var), mse


def score_offline_ridge(S, y):
    Str, ytr = S[:900], y[:900]
    Ste, yte = S[1100:], y[1100:]
    A = Str.T @ Str + np.eye(N, dtype=float)
    w = np.linalg.solve(A, Str.T @ ytr)
    yhat = Ste @ w
    r2, mse = r2_scalar(yhat, yte)
    return r2, mse


def run_online(S, y, readout, q=None, mu=None):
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
    r2_b0, _ = r2_scalar(yhat[:1000], y[:1000])
    r2_b1, _ = r2_scalar(yhat[1000:], y[1000:])
    return r2, mse, 0.5 * (r2_b0 + r2_b1), r2_b0, r2_b1


def mac_and_mem(cls, readout="offline", fire_rate=-1.0):
    sub_mac = 960 if cls == "lif_pfj5_wide_g" else 1120
    if cls == "lif_wide_tuned":
        ev_sub = 480.0 + 640.0 * max(0.0, fire_rate)
        sub_mem = 1040
    elif cls == "lif_pfj5_wide_g":
        ev_sub = 320.0 + 640.0 * max(0.0, fire_rate)
        sub_mem = 960
    elif cls == "tanh_matched":
        ev_sub = 1120.0
        sub_mem = 880
    elif cls == "linear_ssm_matched":
        ev_sub = 1120.0
        sub_mem = 960
    else:
        raise ValueError(cls)

    if readout == "offline":
        return sub_mac, 0, sub_mac, round(ev_sub, 2), sub_mem
    if readout == "fixed_kalman":
        rd_mac = 13040
        return sub_mac, rd_mac, sub_mac + rd_mac, round(ev_sub + rd_mac, 2), sub_mem + 6480
    if readout == "cont_nlms":
        rd_mac = 320
        return sub_mac, rd_mac, sub_mac + rd_mac, round(ev_sub + rd_mac, 2), sub_mem + 80
    raise ValueError(readout)


# ---- Part A Calibration (12101-12110, D1 + D2 ONLY) ----
CAL_DATA = []


def build_cal_data():
    CAL_DATA.clear()
    for s in CAL:
        W, W_in_base = make_seed(s)
        WT = np.ascontiguousarray(W.T)
        d1 = stream(s, "D1_white_d5")
        d2 = stream(s, "D2_ar2_d5")
        o1 = stream(s, "O1_shift_white")
        o2 = stream(s, "O2_shift_ar2")
        CAL_DATA.append((s, W, WT, W_in_base, d1, d2, o1, o2))


def cal_part_a_job(args):
    """Evaluate all 13 g values for one (cls, op_idx) across 10 cal seeds on D1+D2."""
    cls, op_idx, op = args
    g_grid = G_GRIDS[cls]
    G = len(g_grid)
    r2_sum = np.zeros(G, dtype=float)
    clip_sum = np.zeros(G, dtype=float)
    fire_sum = np.zeros(G, dtype=float)
    cnt = 0
    for _s, W, WT, W_in_base, (u1, y1), (u2, y2), _, _ in CAL_DATA:
        for u, y in ((u1, y1), (u2, y2)):
            S_all, cls_l, frs_l = run_substrate_batch(cls, W, W_in_base, u, g_grid, op, WT=WT)
            for gi in range(G):
                r2, _ = score_offline_ridge(S_all[gi], y)
                r2_sum[gi] += r2
                clip_sum[gi] += cls_l[gi]
                if frs_l[gi] >= 0.0:
                    fire_sum[gi] += frs_l[gi]
            cnt += 1
    out = []
    for gi, g in enumerate(g_grid):
        mean_r2 = float(r2_sum[gi] / cnt)
        mean_clip = float(clip_sum[gi] / cnt)
        mean_fire = float(fire_sum[gi] / cnt) if cls.startswith("lif_") else -1.0
        if cls.startswith("lif_"):
            feas = (0.005 <= mean_fire <= 0.50) and (mean_clip <= 0.01)
        elif cls == "linear_ssm_matched":
            feas = mean_clip <= 0.01
        else:
            feas = True
        out.append((cls, op_idx, op, g, mean_r2, mean_clip, mean_fire, feas))
    return out


def calibrate(pool):
    jobs = []
    for cls in CLASSES:
        for op_idx, op in enumerate(OP_GRIDS[cls]):
            jobs.append((cls, op_idx, op))

    res_a = pool.map(cal_part_a_job, jobs)
    by_cls = {cls: [] for cls in CLASSES}
    for chunk in res_a:
        for row in chunk:
            by_cls[row[0]].append(row)

    cal_info = {}
    for cls in CLASSES:
        rows = by_cls[cls]
        feas_rows = [r for r in rows if r[7]]
        cal_feasible = len(feas_rows) > 0
        pool_rows = feas_rows if cal_feasible else rows
        best = max(pool_rows, key=lambda r: r[4])
        _c, op_idx, op_star, g_star, best_r2, best_clip, best_fire, _f = best
        g_grid = G_GRIDS[cls]
        g_edge = bool(g_star in (g_grid[0], g_grid[-1]))

        # Part B: Per-class online calibration on O1 + O2 at frozen (op*, g*)
        states_o = []
        for _s, W, WT, W_in_base, _, _, (u1, y1), (u2, y2) in CAL_DATA:
            S1, _, _ = run_substrate(cls, W, W_in_base, u1, g_star, op_star, WT=WT)
            S2, _, _ = run_substrate(cls, W, W_in_base, u2, g_star, op_star, WT=WT)
            states_o.append((S1, y1, S2, y2))

        q_scores = {}
        for q in Q_ONLINE:
            vals = []
            for S1, y1, S2, y2 in states_o:
                r1, _, _, _, _ = run_online(S1, y1, "fixed_kalman", q=q)
                r2, _, _, _, _ = run_online(S2, y2, "fixed_kalman", q=q)
                vals.append(0.5 * (r1 + r2))
            q_scores[q] = float(np.mean(vals))
        q_star = max(Q_ONLINE, key=lambda q: q_scores[q])

        mu_scores = {}
        for mu in MU_ONLINE:
            vals = []
            for S1, y1, S2, y2 in states_o:
                r1, _, _, _, _ = run_online(S1, y1, "cont_nlms", mu=mu)
                r2, _, _, _, _ = run_online(S2, y2, "cont_nlms", mu=mu)
                vals.append(0.5 * (r1 + r2))
            mu_scores[mu] = float(np.mean(vals))
        mu_star = max(MU_ONLINE, key=lambda mu: mu_scores[mu])

        cal_info[cls] = dict(
            op_idx=op_idx,
            op=op_star,
            g_star=g_star,
            g_edge=g_edge,
            cal_feasible=cal_feasible,
            n_feasible_points=len(feas_rows),
            cal_evals_part_a=len(rows),
            cal_d1d2_r2=round(best_r2, 6),
            cal_clip_frac=round(best_clip, 6),
            cal_fire_rate=(round(best_fire, 6) if best_fire >= 0.0 else -1.0),
            q_star=q_star,
            q_edge=bool(q_star in (Q_ONLINE[0], Q_ONLINE[-1])),
            cal_o1o2_kal_r2=round(q_scores[q_star], 6),
            mu_star=mu_star,
            mu_edge=bool(mu_star in (MU_ONLINE[0], MU_ONLINE[-1])),
            cal_o1o2_nlms_r2=round(mu_scores[mu_star], 6),
        )
        print(
            f"CAL {cls:18s} | op={op_star} g*={g_star}(edge={g_edge}, feas={cal_feasible} {len(feas_rows)}/{len(rows)}) "
            f"D1D2={best_r2:.4f} fr={best_fire:.3f} cl={best_clip:.4f} | "
            f"q*={q_star}(e={cal_info[cls]['q_edge']}) O_kal={q_scores[q_star]:.4f} | "
            f"mu*={mu_star}(e={cal_info[cls]['mu_edge']}) O_nlms={mu_scores[mu_star]:.4f}",
            flush=True,
        )
    return cal_info


# ---- Confirmatory Test Sweep (12201-12240, run ONCE) ----
def eval_test_seed(args):
    seed, cal_info = args
    W, W_in_base = make_seed(seed)
    WT = np.ascontiguousarray(W.T)
    sweep_rows = []
    online_rows = []
    f1_rows = []
    f2_rows = []

    # 1. Offline capacity sweep: 4 classes x 13 gains x 3 benches (D1-D3) = 156 rows/seed
    offline_streams = {b: stream(seed, b) for b in OFFLINE_BENCHES}
    for cls in CLASSES:
        op = cal_info[cls]["op"]
        g_grid = G_GRIDS[cls]
        for bench in OFFLINE_BENCHES:
            u, y = offline_streams[bench]
            S_all, cls_l, frs_l = run_substrate_batch(cls, W, W_in_base, u, g_grid, op, WT=WT)
            for gi, g in enumerate(g_grid):
                r2, mse = score_offline_ridge(S_all[gi], y)
                sub_m, rd_m, tot_m, ev_m, mem = mac_and_mem(cls, "offline", frs_l[gi])
                sweep_rows.append(
                    dict(
                        seed=seed,
                        bench=bench,
                        cls=cls,
                        g=g,
                        is_g_star=int(g == cal_info[cls]["g_star"]),
                        r2=r2,
                        mse=mse,
                        clip_frac=cls_l[gi],
                        fire_rate=frs_l[gi],
                        sub_mac=sub_m,
                        readout_mac=rd_m,
                        mac_step=tot_m,
                        event_mac_step=ev_m,
                        nnz_W=NNZ,
                        memory_floats=mem,
                    )
                )

    # 2. Online learning at frozen (op*, g*): 4 classes x 2 readouts x 2 benches (O1-O2) = 16 rows/seed
    online_streams = {b: stream(seed, b) for b in ONLINE_BENCHES}
    for cls in CLASSES:
        c = cal_info[cls]
        for bench in ONLINE_BENCHES:
            u, y = online_streams[bench]
            S, cl, fr = run_substrate(cls, W, W_in_base, u, c["g_star"], c["op"], WT=WT)
            for readout, param_val in (("fixed_kalman", c["q_star"]), ("cont_nlms", c["mu_star"])):
                if readout == "fixed_kalman":
                    r2, mse, eq, b0, b1 = run_online(S, y, readout, q=param_val)
                else:
                    r2, mse, eq, b0, b1 = run_online(S, y, readout, mu=param_val)
                sub_m, rd_m, tot_m, ev_m, mem = mac_and_mem(cls, readout, fr)
                online_rows.append(
                    dict(
                        seed=seed,
                        bench=bench,
                        cls=cls,
                        readout=readout,
                        g=c["g_star"],
                        readout_param=param_val,
                        r2=r2,
                        mse=mse,
                        eq=eq,
                        blk0_r2=b0,
                        blk1_r2=b1,
                        clip_frac=cl,
                        fire_rate=fr,
                        sub_mac=sub_m,
                        readout_mac=rd_m,
                        mac_step=tot_m,
                        event_mac_step=ev_m,
                        nnz_W=NNZ,
                        memory_floats=mem,
                    )
                )

    # 3. Firewalled F1: Subtractive reset across G_LIF + beta_z in {0.75, 0.97} at frozen (op*, g*)
    c_lif = cal_info["lif_wide_tuned"]
    for bench in OFFLINE_BENCHES:
        u, y = offline_streams[bench]
        S_sub, cl_sub, fr_sub = run_substrate_batch(
            "lif_wide_tuned", W, W_in_base, u, G_LIF, c_lif["op"], subtractive_reset=True, WT=WT
        )
        for gi, g in enumerate(G_LIF):
            r2, mse = score_offline_ridge(S_sub[gi], y)
            f1_rows.append(
                dict(
                    seed=seed,
                    bench=bench,
                    variant="subtractive_reset",
                    g=g,
                    beta_z=0.90,
                    is_g_star=int(g == c_lif["g_star"]),
                    r2=r2,
                    mse=mse,
                    clip_frac=cl_sub[gi],
                    fire_rate=fr_sub[gi],
                )
            )
        for bz in (0.75, 0.97):
            S, cl, fr = run_substrate(
                "lif_wide_tuned", W, W_in_base, u, c_lif["g_star"], c_lif["op"], beta_z_override=bz, WT=WT
            )
            r2, mse = score_offline_ridge(S, y)
            f1_rows.append(
                dict(
                    seed=seed,
                    bench=bench,
                    variant=f"beta_z_{bz:.2f}",
                    g=c_lif["g_star"],
                    beta_z=bz,
                    is_g_star=1,
                    r2=r2,
                    mse=mse,
                    clip_frac=cl,
                    fire_rate=fr,
                )
            )

    # 4. Firewalled F2: Uncentered lif_wide_tuned at exact frozen (op*, g*, q*, mu*)
    for bench in OFFLINE_BENCHES:
        u, y = offline_streams[bench]
        S, cl, fr = run_substrate(
            "lif_wide_tuned", W, W_in_base, u, c_lif["g_star"], c_lif["op"], center_override=False, WT=WT
        )
        r2, mse = score_offline_ridge(S, y)
        f2_rows.append(
            dict(
                seed=seed,
                bench=bench,
                regime="offline",
                readout="ridge",
                g=c_lif["g_star"],
                r2=r2,
                mse=mse,
                clip_frac=cl,
                fire_rate=fr,
            )
        )
    for bench in ONLINE_BENCHES:
        u, y = online_streams[bench]
        S, cl, fr = run_substrate(
            "lif_wide_tuned", W, W_in_base, u, c_lif["g_star"], c_lif["op"], center_override=False, WT=WT
        )
        for readout, kw in (("fixed_kalman", dict(q=c_lif["q_star"])), ("cont_nlms", dict(mu=c_lif["mu_star"]))):
            r2, mse, _eq, _b0, _b1 = run_online(S, y, readout, **kw)
            f2_rows.append(
                dict(
                    seed=seed,
                    bench=bench,
                    regime="online",
                    readout=readout,
                    g=c_lif["g_star"],
                    r2=r2,
                    mse=mse,
                    clip_frac=cl,
                    fire_rate=fr,
                )
            )

    return sweep_rows, online_rows, f1_rows, f2_rows


def write_csv(path, rows):
    fields = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def verify_seed_12101_invariants():
    W, W_in_base = make_seed(12101)
    assert W.shape == (N, N)
    assert int(np.count_nonzero(W)) == NNZ
    rho = float(np.max(np.abs(np.linalg.eigvals(W))))
    assert abs(rho - 1.0) < 1e-10, f"rho={rho}"
    assert W_in_base.shape == (N,)
    for b in ALL_BENCHES:
        u, y = stream(12101, b)
        assert u.shape == (L_TRAJ,)
        assert y.shape == (T,)
    print(f"INVARIANTS OK (seed 12101: nnz={NNZ}, rho={rho:.12f}, 5 benches, 4 classes)", flush=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    verify_seed_12101_invariants()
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
            nnz_W=NNZ,
            g_lif=G_LIF,
            g_cont=G_CONT,
            q_online=Q_ONLINE,
            mu_online=MU_ONLINE,
            classes=cal_info,
        )
        with open(os.path.join(OUT, "calibration.json"), "w") as f:
            json.dump(cal_payload, f, indent=2)

        res = pool.map(eval_test_seed, [(s, cal_info) for s in TEST])

    sweep_rows, online_rows, f1_rows, f2_rows = [], [], [], []
    for sr, onr, r1, r2 in res:
        sweep_rows.extend(sr)
        online_rows.extend(onr)
        f1_rows.extend(r1)
        f2_rows.extend(r2)

    assert len(sweep_rows) == len(TEST) * len(OFFLINE_BENCHES) * len(CLASSES) * 13  # 6240
    assert len(online_rows) == len(TEST) * len(ONLINE_BENCHES) * len(CLASSES) * 2  # 640
    assert len(f1_rows) == len(TEST) * len(OFFLINE_BENCHES) * (len(G_LIF) + 2)     # 1800
    assert len(f2_rows) == len(TEST) * (len(OFFLINE_BENCHES) + len(ONLINE_BENCHES) * 2)  # 280

    write_csv(os.path.join(OUT, "sweep_trials.csv"), sweep_rows)
    write_csv(os.path.join(OUT, "online_trials.csv"), online_rows)
    write_csv(os.path.join(OUT, "f1_lif_variants_trials.csv"), f1_rows)
    write_csv(os.path.join(OUT, "f2_centering_trials.csv"), f2_rows)

    wall_s = time.time() - t0
    run_info = dict(
        protocol_commit=PROTOCOL_COMMIT,
        cal_seeds=f"{CAL[0]}..{CAL[-1]}",
        test_seeds=f"{TEST[0]}..{TEST[-1]}",
        stream_base=STREAM_BASE,
        n_workers=n_workers,
        sweep_rows=len(sweep_rows),
        online_rows=len(online_rows),
        f1_rows=len(f1_rows),
        f2_rows=len(f2_rows),
        cal_s=round(t_cal, 2),
        wall_s=round(wall_s, 2),
        deviations=[],
    )
    with open(os.path.join(OUT, "run_info.json"), "w") as f:
        json.dump(run_info, f, indent=2)

    print(
        f"DONE PF-J20 in {wall_s:.1f}s (cal {t_cal:.1f}s): "
        f"sweep={len(sweep_rows)}, online={len(online_rows)}, F1={len(f1_rows)}, F2={len(f2_rows)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
