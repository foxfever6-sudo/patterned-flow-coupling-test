"""PF-J12: Non-Delay Multidimensional Non-Stationary Benchmark (3D MIMO, tanh + linear_ssm, M1-M5).
Separate public protocol commit BEFORE any code or test seeds:
8577243af7b5ad2c70a43b61868a8e621c11c726.
Calibration seeds: 3501-3510 (M1+M2 only). Test seeds: 3601-3640 (40 fresh, run once).
Stream RNG base: 610000.
"""
import csv
import json
import math
import os
import time
from multiprocessing import Pool
import numpy as np

PROTOCOL_COMMIT = "8577243af7b5ad2c70a43b61868a8e621c11c726"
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

CAL = list(range(3501, 3511))
TEST = list(range(3601, 3641))
STREAM_BASE = 610000

CLASSES = ["tanh", "linear_ssm"]
BENCHES = [
    "M1_var2_nl_mix",
    "M2_lorenz3d_forecast",
    "M3_var_aniso_amp",
    "M4_var_heavytail",
    "M5_lorenz_aniso_noise",
]

# Strongly coupled 3D VAR(2) matrices (companion spectral radius = 0.9146)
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
SIGMA_VAR_THEORY = np.array([0.865219, 0.920234, 0.855278], dtype=float)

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

# Anisotropic shock schedules
AMP_M3 = [
    np.array([1.0, 1.0, 1.0]),
    np.array([0.25, 1.0, 0.25]),
    np.array([4.0, 1.0, 0.25]),
    np.array([1.0, 1.0, 1.0]),
]
SIGMA_M5 = [
    np.array([0.0, 0.0, 0.0]),
    np.array([0.5, 0.0, 0.5]),
    np.array([3.0, 0.5, 0.0]),
    np.array([0.0, 0.0, 0.0]),
]

DIAG = np.diag_indices(N)

Q_GRID = [1e-5, 1e-4, 1e-3, 1e-2]
ALPHA_GRID = [0.001, 0.002, 0.005, 0.02, 0.1]
RHO_GRID = [0.1, 0.5, 2.0, 8.0]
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


def _var2_trajectory(rng, heavy_tail=False):
    total = VAR_BURN + L_TRAJ
    if heavy_tail:
        eps = rng.standard_t(3, (total, 3)) / math.sqrt(3.0)
    else:
        eps = rng.standard_normal((total, 3))
    z = np.zeros((total, 3), dtype=float)
    for i in range(2, total):
        z[i] = A1 @ z[i - 1] + A2 @ z[i - 2] + 0.5 * eps[i]
    u_raw = z[VAR_BURN:]
    if heavy_tail:
        return u_raw / SIGMA_VAR_THEORY
    return (u_raw - u_raw.mean(axis=0)) / u_raw.std(axis=0)


def stream(seed, bench):
    rng = np.random.default_rng(STREAM_BASE + seed * 37 + BENCHES.index(bench) * 131)
    inp = np.zeros((T, 3), dtype=float)
    tgt = np.zeros((T, 3), dtype=float)

    if bench in ("M1_var2_nl_mix", "M3_var_aniso_amp", "M4_var_heavytail"):
        u = _var2_trajectory(rng, heavy_tail=(bench == "M4_var_heavytail"))
        for b in range(4):
            idx = np.arange(b * BLOCK, (b + 1) * BLOCK) + WASH
            lin = 0.50 * u[idx] + 0.35 * u[idx - 1] + 0.15 * u[idx - 2]
            if bench == "M1_var2_nl_mix":
                bil = np.stack([
                    u[idx, 0] * u[idx - 1, 1],
                    u[idx, 1] * u[idx - 1, 2],
                    u[idx, 2] * u[idx - 1, 0],
                ], axis=1)
                inp[b * BLOCK : (b + 1) * BLOCK] = u[idx]
                tgt[b * BLOCK : (b + 1) * BLOCK] = lin @ W_STAR_BLOCKS[b].T + 0.25 * bil
            elif bench == "M3_var_aniso_amp":
                bil = np.stack([
                    u[idx, 0] * u[idx - 1, 1],
                    u[idx, 1] * u[idx - 1, 2],
                    u[idx, 2] * u[idx - 1, 0],
                ], axis=1)
                inp[b * BLOCK : (b + 1) * BLOCK] = u[idx] * AMP_M3[b]
                tgt[b * BLOCK : (b + 1) * BLOCK] = (lin + 0.25 * bil) * AMP_M3[b]
            else:  # M4_var_heavytail (strictly linear target)
                inp[b * BLOCK : (b + 1) * BLOCK] = u[idx]
                tgt[b * BLOCK : (b + 1) * BLOCK] = lin @ W_STAR_BLOCKS[b].T

    elif bench in ("M2_lorenz3d_forecast", "M5_lorenz_aniso_noise"):
        z = _lorenz_trajectory(rng)
        for b in range(4):
            idx = np.arange(b * BLOCK, (b + 1) * BLOCK) + WASH
            inp[b * BLOCK : (b + 1) * BLOCK] = z[idx]
            if bench == "M2_lorenz3d_forecast":
                tgt[b * BLOCK : (b + 1) * BLOCK] = z[idx + H_LORENZ] @ W_STAR_BLOCKS[b].T
            else:
                tgt[b * BLOCK : (b + 1) * BLOCK] = (
                    z[idx + H_LORENZ] + rng.standard_normal((BLOCK, 3)) * SIGMA_M5[b]
                )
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


def online(S, tgt, mode, q=None, theta=None, alpha=None, rho=None, s_ref=None, mu=None):
    W_out = np.zeros((N, D_OUT), dtype=float)
    P = np.eye(N, dtype=float) if mode != "cont_nlms" else None
    errs = np.empty((T, D_OUT), dtype=float)
    upd = 0
    block_upd = [0, 0, 0, 0]

    if mode == "adaptive_floor1":
        s = float(s_ref)
    else:
        s = 1.0

    rsum = 0.0
    s_last = 0.0
    s_last_n = 0
    theta_sq = -1.0 if (theta is None or theta < 0.0) else float(theta * theta)

    for t in range(T):
        x = S[t]
        e = tgt[t] - x @ W_out  # shape (3,)
        errs[t] = e
        mse = float(e[0] * e[0] + e[1] * e[1] + e[2] * e[2]) / 3.0

        if mode == "adaptive_floor1":
            s = (1.0 - alpha) * s + alpha * mse
            R = s / s_ref
            if R < 1.0:
                R = 1.0
            rsum += R
            upd += 1
            block_upd[t // BLOCK] += 1
            P[DIAG] += q
            Px = P @ x
            gain = Px / (R + float(x @ Px))
            W_out += np.outer(gain, e)
            P -= np.outer(gain, Px)

        elif mode == "adaptive_kalman":
            s = (1.0 - alpha) * s + alpha * mse
            R = 1.0 + rho * s
            rsum += R
            if t >= T - BLOCK:
                s_last += s
                s_last_n += 1
            upd += 1
            block_upd[t // BLOCK] += 1
            P[DIAG] += q
            Px = P @ x
            gain = Px / (R + float(x @ Px))
            W_out += np.outer(gain, e)
            P -= np.outer(gain, Px)

        elif mode == "fixed_kalman":
            rsum += 1.0
            upd += 1
            block_upd[t // BLOCK] += 1
            P[DIAG] += q
            Px = P @ x
            gain = Px / (1.0 + float(x @ Px))
            W_out += np.outer(gain, e)
            P -= np.outer(gain, Px)

        elif mode in ("selective_bare", "continuous_control"):
            rsum += 1.0
            if mode == "continuous_control" or (theta_sq < 0.0) or (mse > theta_sq):
                upd += 1
                block_upd[t // BLOCK] += 1
                Px = P @ x
                gain = Px / (0.995 + float(x @ Px))
                W_out += np.outer(gain, e)
                P -= np.outer(gain, Px)
                P /= 0.995
                tr = float(np.trace(P))
                if tr > 80.0:
                    P *= 80.0 / tr

        elif mode == "cont_nlms":
            rsum += 1.0
            upd += 1
            block_upd[t // BLOCK] += 1
            step = mu / (1e-8 + float(x @ x))
            W_out += np.outer(x * step, e)

        else:
            raise ValueError(f"Unknown mode: {mode}")

    ch_all = r2_channels(errs, tgt)
    r2_mean = float(np.mean(ch_all))
    r2_v = r2_vec(errs, tgt)
    br2 = []
    blk2_ch = None
    blk3_ch = None
    for b in range(4):
        ch_b = r2_channels(errs[b * BLOCK : (b + 1) * BLOCK], tgt[b * BLOCK : (b + 1) * BLOCK])
        br2.append(float(np.mean(ch_b)))
        if b == 1:
            blk2_ch = ch_b
        elif b == 2:
            blk3_ch = ch_b
    mean_r = rsum / T
    s_fin = (s_last / s_last_n) if s_last_n > 0 else s
    return (
        r2_mean,
        r2_v,
        ch_all,
        blk2_ch,
        blk3_ch,
        upd / T,
        [b / BLOCK for b in block_upd],
        mean_r,
        s_fin,
        br2,
    )


CAL_DATA = []


def cal_eval(job):
    idx, mode, kw = job
    seed, cls, bench, S, tgt, nnz, clip = CAL_DATA[idx]
    v, _, _, _, _, rate, _, _, sfin, _ = online(S, tgt, mode, **kw)
    return idx, cls, v, rate, sfin


def build_cal_data():
    CAL_DATA.clear()
    for s in CAL:
        W, Win = make(s)
        nnz = int(np.count_nonzero(W))
        for bench in BENCHES[:2]:  # M1 + M2 ONLY
            inp, tgt = stream(s, bench)
            for cls in CLASSES:
                S, clip = states(cls, W, Win, inp)
                CAL_DATA.append((s, cls, bench, S, tgt, nnz, clip))


def bisect_rate(mean_eval, mode, param_name, base_kw, lo, hi, target=0.25, tol=0.005, max_iter=24):
    r_lo = mean_eval(mode, {**base_kw, param_name: lo})[1]
    r_hi = mean_eval(mode, {**base_kw, param_name: hi})[1]
    if not (r_lo >= target - tol and r_hi <= target + tol):
        raise RuntimeError(
            f"Bisection bracket failed for {mode} {param_name}: "
            f"lo={lo} rate={r_lo:.4f}, hi={hi} rate={r_hi:.4f}"
        )
    best = None
    iters = 0
    for it in range(1, max_iter + 1):
        iters = it
        mid = float(math.sqrt(lo * hi))
        rate = mean_eval(mode, {**base_kw, param_name: mid})[1]
        err = abs(rate - target)
        if best is None or err < best[0]:
            best = (err, mid, rate, it)
        if err <= tol:
            return mid, rate, it
        if rate > target:
            lo = mid
        else:
            hi = mid
    err, mid, rate, it = best
    if err > tol:
        raise RuntimeError(
            f"Bisection did not converge within +/-{tol} for {mode} {param_name}: "
            f"best={mid:.6f} rate={rate:.4f} after {max_iter} iters"
        )
    return mid, rate, iters


def calibrate(pool):
    knobs = {}
    for cls in CLASSES:
        idxs = [i for i, d in enumerate(CAL_DATA) if d[1] == cls]

        def mean_eval(mode, kw):
            res = pool.map(cal_eval, [(i, mode, kw) for i in idxs])
            return (
                float(np.mean([r[2] for r in res])),
                float(np.mean([r[3] for r in res])),
                float(np.mean([r[4] for r in res])),
            )

        q_scores = {qv: mean_eval("fixed_kalman", dict(q=qv))[0] for qv in Q_GRID}
        q = max(Q_GRID, key=lambda v: q_scores[v])
        q_edge = q in (Q_GRID[0], Q_GRID[-1])
        print(cls, "q_scores", {k: round(v, 4) for k, v in q_scores.items()}, "->", q, f"(edge={q_edge})", flush=True)

        best = None
        for alpha in ALPHA_GRID:
            for rho in RHO_GRID:
                v, _, sfin = mean_eval("adaptive_kalman", dict(q=q, alpha=alpha, rho=rho))
                print(cls, f"adaptive alpha={alpha} rho={rho} r2={v:.4f} s_ref={sfin:.4f}", flush=True)
                if best is None or v > best[0]:
                    best = (v, alpha, rho, sfin)
        _, alpha, rho, s_ref = best
        alpha_edge = alpha in (ALPHA_GRID[0], ALPHA_GRID[-1])
        rho_edge = rho in (RHO_GRID[0], RHO_GRID[-1])
        print(
            cls,
            f"selected alpha={alpha} (edge={alpha_edge}) rho={rho} (edge={rho_edge}) s_ref={s_ref:.6f}",
            flush=True,
        )

        mu_scores = {mv: mean_eval("cont_nlms", dict(mu=mv))[0] for mv in MU_GRID}
        mu = max(MU_GRID, key=lambda v: mu_scores[v])
        mu_edge = mu in (MU_GRID[0], MU_GRID[-1])
        print(cls, "mu_scores", {k: round(v, 4) for k, v in mu_scores.items()}, "->", mu, f"(edge={mu_edge})", flush=True)

        theta_sel, rate_sel, it_sel = bisect_rate(
            mean_eval, "selective_bare", "theta", dict(), 0.01, 5.0
        )
        print(cls, f"selective_bare theta_sel={theta_sel:.6f} cal_rate={rate_sel:.4f} iters={it_sel}", flush=True)
        assert abs(rate_sel - 0.25) <= 0.005

        knobs[cls] = dict(
            q=q,
            q_edge=q_edge,
            alpha=alpha,
            alpha_edge=alpha_edge,
            rho=rho,
            rho_edge=rho_edge,
            s_ref=s_ref,
            mu=mu,
            mu_edge=mu_edge,
            theta_sel=theta_sel,
            cal_rate_sel=rate_sel,
            cal_iters_sel=it_sel,
        )
        print(cls, "frozen", knobs[cls], flush=True)
    return knobs


def test_seed(args):
    seed, knobs = args
    rows = []
    W, Win = make(seed)
    nnz = int(np.count_nonzero(W))
    fwd_base = nnz + N * D_IN + N * D_OUT
    kal_upd = 2 * N * N + N * D_OUT  # 13,040
    nlms_upd = N + N * D_OUT         # 320

    for bench in BENCHES:
        inp, tgt = stream(seed, bench)
        for cls in CLASSES:
            S, clip = states(cls, W, Win, inp)
            k = knobs[cls]
            arm_specs = [
                ("adaptive_floor1", dict(q=k["q"], alpha=k["alpha"], s_ref=k["s_ref"]), kal_upd, 7, N * N + N * D_OUT + 1),
                ("adaptive_kalman", dict(q=k["q"], alpha=k["alpha"], rho=k["rho"]), kal_upd, 7, N * N + N * D_OUT + 1),
                ("fixed_kalman", dict(q=k["q"]), kal_upd, 0, N * N + N * D_OUT),
                ("selective_bare", dict(theta=k["theta_sel"]), kal_upd, 5, N * N + N * D_OUT),
                ("continuous_control", dict(theta=-1.0), kal_upd, 1, N * N + N * D_OUT),
                ("cont_nlms", dict(mu=k["mu"]), nlms_upd, 4, N * D_OUT),
            ]
            for mode, kw, updmac, overhead, mem in arm_specs:
                v, rv, ch_all, blk2_ch, blk3_ch, rate, blocks, mean_r, _sfin, br2 = online(
                    S, tgt, mode, **kw
                )
                block_macs = [fwd_base + overhead + br * updmac for br in blocks]
                rows.append(
                    dict(
                        seed=seed,
                        bench=bench,
                        cls=cls,
                        mode=mode,
                        r2=v,
                        r2_vec=rv,
                        update_rate=rate,
                        mac_step=fwd_base + overhead + rate * updmac,
                        overhead=overhead,
                        nnz_W=nnz,
                        memory_floats=mem,
                        mean_R=mean_r,
                        clip_frac=clip,
                        ch_r2=";".join(f"{c:.6f}" for c in ch_all),
                        blk2_ch_r2=";".join(f"{c:.6f}" for c in blk2_ch),
                        blk3_ch_r2=";".join(f"{c:.6f}" for c in blk3_ch),
                        block_rates=";".join(f"{b:.4f}" for b in blocks),
                        block_macs=";".join(f"{m:.2f}" for m in block_macs),
                        block_r2=";".join(f"{b:.6f}" for b in br2),
                    )
                )
    return rows


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    build_cal_data()
    n_workers = min(8, os.cpu_count() or 4)
    print(f"PF-J12 start | protocol={PROTOCOL_COMMIT} | workers={n_workers}", flush=True)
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
                    rho_grid=RHO_GRID,
                    mu_grid=MU_GRID,
                    knobs=knobs,
                ),
                f,
                indent=2,
            )
        rows = []
        for i, r in enumerate(pool.imap_unordered(test_seed, [(s, knobs) for s in TEST])):
            rows.extend(r)
            if (i + 1) % 5 == 0 or (i + 1) == len(TEST):
                print(f"test seed done {i+1}/{len(TEST)} wall={time.time()-t0:.1f}s", flush=True)
    rows.sort(key=lambda r: (r["seed"], r["bench"], r["cls"], r["mode"]))
    with open(os.path.join(OUT, "trials.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)
    with open(os.path.join(OUT, "run_info.json"), "w") as f:
        json.dump(
            dict(
                protocol_commit=PROTOCOL_COMMIT,
                wall_s=round(time.time() - t0, 2),
                cal_seeds=CAL,
                test_seeds=TEST,
                stream_base=STREAM_BASE,
                rows=len(rows),
                n_workers=n_workers,
            ),
            f,
            indent=2,
        )
    print(f"DONE wall={time.time()-t0:.1f}s rows={len(rows)}", flush=True)


if __name__ == "__main__":
    main()
