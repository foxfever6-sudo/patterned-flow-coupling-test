"""PF-J11: Matched-substrate gated floor-1 adaptive Kalman (tanh + linear_ssm, B1-B5).
Separate public protocol commit BEFORE any code or test seeds:
0581fac4ea475499caa65a4815d743487cdc76eb.
Calibration seeds: 2101-2110 (B1+B2 only). Test seeds: 2201-2240 (40 fresh, run once).
Stream RNG base: 510000.
"""
import csv
import json
import os
import time
from multiprocessing import Pool
import numpy as np

PROTOCOL_COMMIT = "0581fac4ea475499caa65a4815d743487cdc76eb"
BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "results")

N, T, BLOCK, WASH = 80, 4000, 1000, 200
CAL = list(range(2101, 2111))
TEST = list(range(2201, 2241))
STREAM_BASE = 510000

CLASSES = ["tanh", "linear_ssm"]
BENCHES = [
    "B1_white_delay",
    "B2_ar2_delay",
    "B3_amplitude_drift",
    "B4_heavytail",
    "B5_obsnoise_stress",
]
REGIMES = {  # (delay, amp) per block
    "B1_white_delay": [(5, 1.0), (13, 1.0), (6, 1.0), (5, 1.0)],
    "B2_ar2_delay": [(5, 1.0), (13, 1.0), (6, 1.0), (5, 1.0)],
    "B3_amplitude_drift": [(5, 1.0), (5, 0.25), (5, 4.0), (5, 1.0)],
    "B4_heavytail": [(4, 1.0), (9, 1.0), (4, 1.0), (4, 1.0)],
    "B5_obsnoise_stress": [(5, 1.0), (5, 1.0), (5, 1.0), (5, 1.0)],
}
SIGMA_B5 = [0.0, 0.5, 2.0, 0.0]
DIAG = np.diag_indices(N)

Q_GRID = [1e-4, 1e-3, 1e-2]
ALPHA_GRID = [0.001, 0.002, 0.005, 0.02, 0.1]
RHO_GRID = [0.5, 2.0, 8.0]


def stream(seed, bench):
    rng = np.random.default_rng(STREAM_BASE + seed * 37 + BENCHES.index(bench) * 131)
    L = T + WASH + 40
    if bench == "B2_ar2_delay":
        u = np.zeros(L)
        e = rng.standard_normal(L)
        for i in range(2, L):
            u[i] = 1.2 * u[i - 1] - 0.6 * u[i - 2] + 0.7 * e[i]
        u /= u.std()
    elif bench == "B4_heavytail":
        u = rng.standard_t(3, L) / np.sqrt(3.0)
    else:
        u = rng.standard_normal(L)
    inp = np.zeros(T)
    tgt = np.zeros(T)
    for b, (delay, amp) in enumerate(REGIMES[bench]):
        idx = np.arange(b * BLOCK, (b + 1) * BLOCK) + WASH
        inp[b * BLOCK : (b + 1) * BLOCK] = amp * u[idx]
        tgt[b * BLOCK : (b + 1) * BLOCK] = amp * u[idx - delay]
    if bench == "B5_obsnoise_stress":
        for b, sig in enumerate(SIGMA_B5):
            if sig > 0.0:
                tgt[b * BLOCK : (b + 1) * BLOCK] += sig * rng.standard_normal(BLOCK)
    return inp, tgt


def make(seed):
    rng = np.random.default_rng(seed)
    W = rng.standard_normal((N, N)) * (rng.random((N, N)) < 0.1)
    W /= max(abs(np.linalg.eigvals(W)))  # spectral radius 1.0
    Win = rng.standard_normal(N) * 0.5
    return W, Win


def states(cls, W, Win, inp):
    S = np.empty((T, N))
    clips = 0
    x = np.zeros(N)
    ufull = np.concatenate([inp[:WASH], inp])
    for t in range(WASH + T):
        if cls == "tanh":
            x = np.tanh(0.981 * (W @ x) + Win * ufull[t])
        else:
            x = 0.5 * x + 0.5 * (1.0 * (W @ x) + Win * ufull[t])
            c = np.abs(x) > 10.0
            clips += int(c.sum())
            x = np.clip(x, -10.0, 10.0)
        if t >= WASH:
            S[t - WASH] = x
    return S, clips / ((WASH + T) * N)


def r2(e, y):
    return float(1.0 - np.sum(e * e) / np.sum((y - y.mean()) ** 2))


def online(S, tgt, mode, q=None, theta=None, alpha=None, rho=None, s_ref=None, k_gf=None):
    w = np.zeros(N)
    P = np.eye(N)
    errs = np.empty(T)
    upd = 0
    block_upd = [0, 0, 0, 0]
    gap = 0

    if mode in ("adaptive_floor1", "gated_floor1", "gated_floor1_ewma"):
        s = float(s_ref)
    else:
        s = 1.0

    rsum_all = 0.0
    rsum_upd = 0.0
    s_last = 0.0
    s_last_n = 0

    if mode == "gated_floor1_ewma":
        k_sq = -1.0 if k_gf < 0.0 else float(k_gf * k_gf)
        s_floor = 0.01 * float(s_ref)
    else:
        k_sq = 0.0
        s_floor = 0.0

    for t in range(T):
        x = S[t]
        e = float(tgt[t] - x @ w)
        errs[t] = e

        if mode == "gated_floor1":
            s = (1.0 - alpha) * s + alpha * e * e
            R = s / s_ref
            if R < 1.0:
                R = 1.0
            rsum_all += R
            if abs(e) > theta:
                upd += 1
                block_upd[t // BLOCK] += 1
                rsum_upd += R
                P[DIAG] += q * (gap + 1)
                Px = P @ x
                gain = Px / (R + float(x @ Px))
                w = w + gain * e
                P -= np.outer(gain, Px)
                gap = 0
            else:
                gap += 1

        elif mode == "gated_floor1_ewma":
            s_gate = s if s > s_floor else s_floor  # strictly prior s_{t-1}
            do = True if k_sq < 0.0 else (e * e > k_sq * s_gate)
            s = (1.0 - alpha) * s + alpha * e * e
            R = s / s_ref
            if R < 1.0:
                R = 1.0
            rsum_all += R
            if do:
                upd += 1
                block_upd[t // BLOCK] += 1
                rsum_upd += R
                P[DIAG] += q * (gap + 1)
                Px = P @ x
                gain = Px / (R + float(x @ Px))
                w = w + gain * e
                P -= np.outer(gain, Px)
                gap = 0
            else:
                gap += 1

        elif mode == "adaptive_floor1":
            s = (1.0 - alpha) * s + alpha * e * e
            R = s / s_ref
            if R < 1.0:
                R = 1.0
            rsum_all += R
            rsum_upd += R
            upd += 1
            block_upd[t // BLOCK] += 1
            P[DIAG] += q
            Px = P @ x
            gain = Px / (R + float(x @ Px))
            w = w + gain * e
            P -= np.outer(gain, Px)

        elif mode == "adaptive_kalman":
            s = (1.0 - alpha) * s + alpha * e * e
            R = 1.0 + rho * s
            rsum_all += R
            rsum_upd += R
            if t >= T - BLOCK:
                s_last += s
                s_last_n += 1
            upd += 1
            block_upd[t // BLOCK] += 1
            P[DIAG] += q
            Px = P @ x
            gain = Px / (R + float(x @ Px))
            w = w + gain * e
            P -= np.outer(gain, Px)

        elif mode == "fixed_kalman":
            rsum_all += 1.0
            rsum_upd += 1.0
            upd += 1
            block_upd[t // BLOCK] += 1
            P[DIAG] += q
            Px = P @ x
            gain = Px / (1.0 + float(x @ Px))
            w = w + gain * e
            P -= np.outer(gain, Px)

        elif mode in ("selective_bare", "continuous_control"):
            rsum_all += 1.0
            if mode == "continuous_control" or abs(e) > theta:
                rsum_upd += 1.0
                upd += 1
                block_upd[t // BLOCK] += 1
                Px = P @ x
                gain = Px / (0.995 + float(x @ Px))
                w = w + gain * e
                P -= np.outer(gain, Px)
                P /= 0.995
                tr = float(np.trace(P))
                if tr > 80.0:
                    P *= 80.0 / tr
        else:
            raise ValueError(f"Unknown mode: {mode}")

    br2 = [r2(errs[b * BLOCK : (b + 1) * BLOCK], tgt[b * BLOCK : (b + 1) * BLOCK]) for b in range(4)]
    mean_r_all = rsum_all / T
    mean_r_upd = (rsum_upd / upd) if upd > 0 else float("nan")
    s_fin = (s_last / s_last_n) if s_last_n > 0 else s
    return r2(errs, tgt), upd / T, [b / BLOCK for b in block_upd], mean_r_all, mean_r_upd, s_fin, br2


CAL_DATA = []


def cal_eval(job):
    idx, mode, kw = job
    seed, cls, bench, S, tgt, nnz, clip = CAL_DATA[idx]
    v, rate, _, _, _, sfin, _ = online(S, tgt, mode, **kw)
    return idx, cls, v, rate, sfin


def build_cal_data():
    CAL_DATA.clear()
    for s in CAL:
        W, Win = make(s)
        nnz = int(np.count_nonzero(W))
        for bench in BENCHES[:2]:  # B1 + B2 ONLY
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
        mid = float(np.sqrt(lo * hi))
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

        q_scores = {}
        for qv in Q_GRID:
            q_scores[qv] = mean_eval("fixed_kalman", dict(q=qv))[0]
        q = max(Q_GRID, key=lambda v: q_scores[v])
        print(cls, "q_scores", {k: round(v, 4) for k, v in q_scores.items()}, "->", q, flush=True)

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

        theta_gf, rate_gf, it_gf = bisect_rate(
            mean_eval, "gated_floor1", "theta", dict(q=q, alpha=alpha, s_ref=s_ref), 0.01, 5.0
        )
        print(cls, f"gated_floor1 theta_gf={theta_gf:.6f} cal_rate={rate_gf:.4f} iters={it_gf}", flush=True)

        theta_sel, rate_sel, it_sel = bisect_rate(
            mean_eval, "selective_bare", "theta", dict(), 0.01, 5.0
        )
        print(cls, f"selective_bare theta_sel={theta_sel:.6f} cal_rate={rate_sel:.4f} iters={it_sel}", flush=True)

        k_gf, rate_ewma, it_ewma = bisect_rate(
            mean_eval, "gated_floor1_ewma", "k_gf", dict(q=q, alpha=alpha, s_ref=s_ref), 0.1, 10.0
        )
        print(cls, f"gated_floor1_ewma k_gf={k_gf:.6f} cal_rate={rate_ewma:.4f} iters={it_ewma}", flush=True)

        assert abs(rate_gf - 0.25) <= 0.005
        assert abs(rate_sel - 0.25) <= 0.005
        assert abs(rate_ewma - 0.25) <= 0.005

        knobs[cls] = dict(
            q=q,
            alpha=alpha,
            rho=rho,
            s_ref=s_ref,
            alpha_edge=alpha_edge,
            rho_edge=rho_edge,
            theta_gf=theta_gf,
            cal_rate_gf=rate_gf,
            cal_iters_gf=it_gf,
            theta_sel=theta_sel,
            cal_rate_sel=rate_sel,
            cal_iters_sel=it_sel,
            k_gf=k_gf,
            cal_rate_ewma=rate_ewma,
            cal_iters_ewma=it_ewma,
        )
        print(cls, "frozen", knobs[cls], flush=True)
    return knobs


def test_seed(args):
    seed, knobs = args
    rows = []
    W, Win = make(seed)
    nnz = int(np.count_nonzero(W))
    for bench in BENCHES:
        inp, tgt = stream(seed, bench)
        for cls in CLASSES:
            S, clip = states(cls, W, Win, inp)
            k = knobs[cls]
            arm_specs = [
                ("gated_floor1", dict(q=k["q"], alpha=k["alpha"], s_ref=k["s_ref"], theta=k["theta_gf"]), 2 * N * N, 5, N * N + N + 2),
                ("adaptive_floor1", dict(q=k["q"], alpha=k["alpha"], s_ref=k["s_ref"]), 2 * N * N, 4, N * N + N + 1),
                ("adaptive_kalman", dict(q=k["q"], alpha=k["alpha"], rho=k["rho"]), 2 * N * N, 4, N * N + N + 1),
                ("selective_bare", dict(theta=k["theta_sel"]), 2 * N * N, 1, N * N + N),
                ("continuous_control", dict(theta=-1.0), 2 * N * N, 1, N * N + N),
                ("fixed_kalman", dict(q=k["q"]), 2 * N * N, 0, N * N + N),
                ("gated_floor1_ewma", dict(q=k["q"], alpha=k["alpha"], s_ref=k["s_ref"], k_gf=k["k_gf"]), 2 * N * N, 7, N * N + N + 2),
            ]
            for mode, kw, updmac, overhead, mem in arm_specs:
                v, rate, blocks, mean_r_all, mean_r_upd, _sfin, br2 = online(S, tgt, mode, **kw)
                block_macs = [nnz + N + N + overhead + br * updmac for br in blocks]
                rows.append(
                    dict(
                        seed=seed,
                        bench=bench,
                        cls=cls,
                        mode=mode,
                        r2=v,
                        update_rate=rate,
                        mac_step=nnz + N + N + overhead + rate * updmac,
                        overhead=overhead,
                        nnz_W=nnz,
                        memory_floats=mem,
                        mean_R_all=mean_r_all,
                        mean_R_upd=mean_r_upd,
                        clip_frac=clip,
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
    print(f"PF-J11 start | protocol={PROTOCOL_COMMIT} | workers={n_workers}", flush=True)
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
