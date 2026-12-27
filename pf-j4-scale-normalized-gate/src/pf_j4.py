"""PF-J4 scale-normalized Huber gate. See ../PROTOCOL.md (approved 2026-12-27,
committed before any test seed: 763ab87a9b2e6ff5cbb0ea5cc56805a60b7cc3c7).
Calibration seeds 501-510 tune/freeze knobs before test seeds 601-640 run once.
"""
import csv, json, os, time
from collections import deque
import numpy as np
from multiprocessing import Pool

BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "results")
N, BLOCK, NB, WASH = 120, 1000, 4, 200
T = BLOCK * NB
CAL_SEEDS = list(range(501, 511))
TEST_SEEDS = list(range(601, 641))
BENCHES = ["W1_rossler", "W2_henon", "W3_nonlinear_ar", "W4_quasiperiodic",
           "S1_amplitude_shift", "S2_heavytail_constamp"]
CAL_BENCHES = BENCHES[:4]
REGIMES = {  # (delay, amp, extra_noise) per block
    "W1_rossler":          [(5,1,0.05),(13,1,0.05),(6,1,0.05),(5,1,0.05)],
    "W2_henon":            [(2,1,0.02),(7,1,0.02),(3,1,0.02),(2,1,0.02)],
    "W3_nonlinear_ar":     [(4,1,0),(10,1,0),(4,1,0.3),(4,1,0)],
    "W4_quasiperiodic":    [(8,1,0.1),(16,1,0.1),(8,1,0.5),(8,1,0.1)],
    "S1_amplitude_shift":  [(5,1,0.05),(5,0.25,0.0125),(5,4,0.2),(5,1,0.05)],
    "S2_heavytail_constamp": [(4,1,0),(9,1,0),(4,1,0),(4,1,0)],
}
DIAG = np.diag_indices(N)

def base_stream(seed, bench):
    rng = np.random.default_rng(70000 + seed * 19 + BENCHES.index(bench) * 173)
    L = T + WASH + 40
    if bench in ("W1_rossler", "S1_amplitude_shift"):
        dt, sample = 0.05, 4
        s = rng.standard_normal(3) * np.array([2.0, 2.0, 1.0]) + np.array([0, 0, 1.0])
        def f(s):
            return np.array([-s[1]-s[2], s[0]+0.2*s[1], 0.2+s[2]*(s[0]-5.7)])
        out = []
        for i in range(2000 + L * sample):
            k1=f(s); k2=f(s+dt/2*k1); k3=f(s+dt/2*k2); k4=f(s+dt*k3)
            s = s + dt/6*(k1+2*k2+2*k3+k4)
            if i >= 2000 and i % sample == 0:
                out.append(s[0])
            if len(out) >= L: break
        u = np.array(out[:L])
    elif bench == "W2_henon":
        u = np.zeros(L); x, y = 0.1*rng.standard_normal(), 0.1*rng.standard_normal()
        for i in range(L + 500):
            x, y = 1 - 1.4*x*x + y, 0.3*x
            if i >= 500: u[i-500] = x
    elif bench == "W3_nonlinear_ar":
        u = np.zeros(L); e = rng.standard_normal(L)
        for i in range(2, L):
            flip = 1.0 if (i // 1100) % 2 == 0 else -0.6
            u[i] = 0.7*flip*u[i-1] - 0.3*u[i-2] + 0.5*np.tanh(2*u[i-1]) + 0.5*e[i]
    elif bench == "W4_quasiperiodic":
        t = np.arange(L)
        f1 = 0.015 + 0.012*(t/L); f2 = f1*1.618
        u = (np.sin(2*np.pi*np.cumsum(f1)) + 0.6*np.sin(2*np.pi*np.cumsum(f2)+1.3)
             + 0.2*rng.standard_normal(L))
    else:
        u = rng.standard_t(3, L) / np.sqrt(3.0)
    u = u / u.std()
    inp = np.zeros(T); tgt = np.zeros(T)
    for b, (delay, amp, noise) in enumerate(REGIMES[bench]):
        idx = np.arange(b*BLOCK, (b+1)*BLOCK) + WASH
        inp[b*BLOCK:(b+1)*BLOCK] = amp*u[idx] + noise*rng.standard_normal(BLOCK)
        tgt[b*BLOCK:(b+1)*BLOCK] = amp*u[idx-delay]
    return inp, tgt

def make_W(rng, n):
    W = rng.standard_normal((n, n)) * (rng.random((n, n)) < 0.1)
    return W / max(abs(np.linalg.eigvals(W)))

def states(W, Win, inp, g=0.981):
    x = np.zeros(N); S = np.empty((T, N))
    ufull = np.concatenate([inp[:WASH], inp])
    for t in range(WASH + T):
        x = np.tanh(g*(W @ x) + Win*ufull[t])
        if t >= WASH: S[t-WASH] = x
    return S

def run(S, tgt, mode, theta=None, k=None, Wmad=500, alpha=None, q=None, mu=None, s=None):
    """Returns errs, updates, block_updates, trP_end, sigma_block_ends."""
    w = np.zeros(N)
    lam = 0.995
    if mode == "cont_ridge":
        P = np.eye(N) / alpha; lam = 1.0
    elif mode == "cont_kalman":
        P = np.eye(N); lam = 1.0
    else:
        P = np.eye(N)
    errs = np.empty(T); updates = 0; block_upd = [0]*NB
    hist = deque(maxlen=Wmad); sigma = 1.0; sigma_ref = None; sigma_ends = []
    for t in range(T):
        x = S[t]; e = tgt[t] - x @ w; errs[t] = e
        if mode in ("mad_only", "huber_only", "mad_huber"):
            if t % 10 == 0 and len(hist) >= 50:
                h = np.fromiter(hist, dtype=float, count=len(hist))
                med = np.median(h)
                raw = 1.4826 * np.median(np.abs(h - med))
                if sigma_ref is None and len(hist) >= Wmad:
                    sigma_ref = max(raw, 1e-8)
                floor = max(1e-8, 0.01*sigma_ref) if sigma_ref else 1e-8
                sigma = max(raw, floor)
        if mode == "bare_threshold" or mode == "huber_only":
            do = abs(e) > theta
        elif mode in ("mad_only", "mad_huber"):
            do = abs(e) > k * sigma
        elif mode == "frozen":
            do = t < BLOCK
        else:
            do = True
        e_c = e
        if do and mode in ("huber_only", "mad_huber"):
            e_c = np.sign(e) * min(abs(e), 3.0*sigma)
        hist.append(e)
        if do:
            updates += 1; block_upd[t//BLOCK] += 1
            if mode == "cont_nlms":
                w = w + mu * e_c * x / (1e-8 + x @ x)
            else:
                if mode == "cont_kalman":
                    P[DIAG] += q
                Px = P @ x
                gain = Px / (lam + x @ Px)
                if mode == "cont_matched_step":
                    gain = gain * s
                w = w + gain * e_c
                P -= np.outer(gain if mode != "cont_matched_step" else Px/(lam + x @ Px), Px)
                P /= lam
                if mode not in ("cont_ridge", "cont_kalman"):
                    tr = np.trace(P)
                    if tr > 120.0: P *= 120.0/tr
        if (t+1) % BLOCK == 0:
            sigma_ends.append(float(sigma))
    trP = float(np.trace(P)) if mode != "cont_nlms" else float("nan")
    return errs, updates, block_upd, trP, sigma_ends

def r2(e, y): return float(1 - np.sum(e**2)/np.sum((y-y.mean())**2))

def recovery(errs):
    recs = []
    for b in range(1, NB):
        seg = errs[b*BLOCK:(b+1)*BLOCK]
        late = np.mean(seg[-200:]**2)
        roll = np.convolve(seg**2, np.ones(50)/50, mode="valid")
        hit = np.where(roll <= 1.25*late)[0]
        recs.append(int(hit[0])+50 if len(hit) else BLOCK)
    return float(np.mean(recs))

def seed_data(seed, benches):
    rng = np.random.default_rng(seed)
    W = make_W(rng, N); Win = rng.standard_normal(N)*0.5
    nnz = int(np.count_nonzero(W))
    return {b: (lambda it: (states(W, Win, it[0]), it[1]))(base_stream(seed, b))
            for b in benches}, nnz

# ---------- calibration ----------
def cal_eval(args):
    seed, mode, kw = args
    data, _ = seed_data(seed, CAL_BENCHES)
    rates, r2s = [], []
    for bench in CAL_BENCHES:
        S, tgt = data[bench]
        errs, upd, _, _, _ = run(S, tgt, mode, **kw)
        rates.append(upd/T); r2s.append(r2(errs, tgt))
    return float(np.mean(rates)), float(np.mean(r2s))

def tune_rate(pool, mode, kwname, target, lo, hi, iters=7):
    log = []
    for _ in range(iters):
        mid = float(np.sqrt(lo*hi))
        rate = float(np.mean([r for r, _ in pool.map(
            cal_eval, [(s, mode, {kwname: mid}) for s in CAL_SEEDS])]))
        log.append(dict(knob=mid, cal_rate=rate))
        print(f"  cal {mode} {kwname}={mid:.5f} rate={rate:.4f}", flush=True)
        if rate > target: lo = mid
        else: hi = mid
    knob = float(np.sqrt(lo*hi))
    rate = float(np.mean([r for r, _ in pool.map(
        cal_eval, [(s, mode, {kwname: knob}) for s in CAL_SEEDS])]))
    log.append(dict(knob=knob, cal_rate=rate, final=True))
    return knob, rate, log

def tune_best_r2(pool, mode, kwname, grid):
    results = []
    for val in grid:
        mean_r2 = float(np.mean([v for _, v in pool.map(
            cal_eval, [(s, mode, {kwname: val}) for s in CAL_SEEDS])]))
        results.append(dict(value=val, cal_r2=mean_r2))
        print(f"  cal {mode} {kwname}={val} R2={mean_r2:.4f}", flush=True)
    best = max(results, key=lambda d: d["cal_r2"])
    return best["value"], results

# ---------- test ----------
KNOBS = {}
CONDS = [
    # name, mode, kwargs-from-knobs, gate_mac, upd_mac
    ("bare_threshold", "bare_threshold", lambda K: dict(theta=K["theta"]), 2, 2*N*N),
    ("mad_only", "mad_only", lambda K: dict(k=K["k_mad"]), 500//10+5, 2*N*N),
    ("huber_only", "huber_only", lambda K: dict(theta=K["theta"]), 500//10+5, 2*N*N),
    ("mad_huber", "mad_huber", lambda K: dict(k=K["k_mad"]), 500//10+5, 2*N*N),
    ("mad_huber_W100", "mad_huber", lambda K: dict(k=K["k_mad"], Wmad=100), 100//10+5, 2*N*N),
    ("mad_huber_W2000", "mad_huber", lambda K: dict(k=K["k_mad"], Wmad=2000), 2000//10+5, 2*N*N),
    ("cont_tracecap", "cont_tracecap", lambda K: dict(), 0, 2*N*N),
    ("cont_ridge", "cont_ridge", lambda K: dict(alpha=K["alpha"]), 0, 2*N*N),
    ("cont_kalman", "cont_kalman", lambda K: dict(q=K["q"]), 0, 2*N*N),
    ("cont_nlms", "cont_nlms", lambda K: dict(mu=K["mu"]), 0, 3*N),
    ("cont_matched_step", "cont_matched_step", lambda K: dict(s=K["s_step"]), 0, 2*N*N),
    ("frozen", "frozen", lambda K: dict(), 0, 2*N*N),
]

def seed_work(seed):
    data, nnz = seed_data(seed, BENCHES)
    rows = []
    for bench in BENCHES:
        S, tgt = data[bench]
        for name, mode, kwf, gate_mac, upd_mac in CONDS:
            errs, upd, block_upd, trP, sigma_ends = run(S, tgt, mode, **kwf(KNOBS))
            rows.append(dict(
                seed=seed, bench=bench, cond=name, r2=r2(errs, tgt),
                mse=float(np.mean(errs**2)), updates=int(upd),
                update_frac=upd/T,
                block_rates=";".join(f"{u/BLOCK:.3f}" for u in block_upd),
                recovery=recovery(errs),
                retention=r2(errs[-200:], tgt[-200:]) - r2(errs[BLOCK-200:BLOCK], tgt[BLOCK-200:BLOCK]),
                mac_per_step=float(nnz + N + gate_mac + upd*upd_mac/T),
                trP_end=trP, sigma_block_ends=";".join(f"{v:.4f}" for v in sigma_ends)))
    return rows

def init_worker(knobs):
    global KNOBS; KNOBS = knobs

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    with Pool(4) as pool:
        print("Calibration seeds 501-510 (W1-W4)...", flush=True)
        theta, theta_rate, theta_log = tune_rate(pool, "bare_threshold", "theta", 0.25, 0.01, 3.0)
        k_mad, k_rate, k_log = tune_rate(pool, "mad_only", "k", 0.25, 0.1, 5.0)
        alpha, alpha_log = tune_best_r2(pool, "cont_ridge", "alpha", [0.01, 0.1, 1, 10, 100])
        q, q_log = tune_best_r2(pool, "cont_kalman", "q", [1e-5, 1e-4, 1e-3, 1e-2])
        mu, mu_log = tune_best_r2(pool, "cont_nlms", "mu", [0.05, 0.1, 0.3, 0.5, 1.0])
        s_step, s_log = tune_best_r2(pool, "cont_matched_step", "s", [0.1, 0.25, 0.5, 1.0])
    knobs = dict(theta=theta, theta_cal_rate=theta_rate, k_mad=k_mad, k_cal_rate=k_rate,
                 alpha=alpha, q=q, mu=mu, s_step=s_step, cal_seeds=CAL_SEEDS,
                 target_rate=0.25, theta_log=theta_log, k_log=k_log,
                 alpha_log=alpha_log, q_log=q_log, mu_log=mu_log, s_log=s_log,
                 protocol_commit="763ab87a9b2e6ff5cbb0ea5cc56805a60b7cc3c7")
    with open(os.path.join(OUT, "calibration.json"), "w") as f:
        json.dump(knobs, f, indent=2)
    print("Knobs frozen:", {k2: knobs[k2] for k2 in
          ("theta", "theta_cal_rate", "k_mad", "k_cal_rate", "alpha", "q", "mu", "s_step")}, flush=True)
    print("Test seeds 601-640 run once...", flush=True)
    with Pool(4, initializer=init_worker, initargs=(knobs,)) as pool:
        allrows = [r for rows in pool.map(seed_work, TEST_SEEDS) for r in rows]
    with open(os.path.join(OUT, "trials.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(allrows[0].keys()))
        wr.writeheader(); wr.writerows(allrows)
    with open(os.path.join(OUT, "run_info.json"), "w") as f:
        json.dump(dict(rows=len(allrows), wall_clock_s=time.time()-t0,
                       test_seeds=TEST_SEEDS), f, indent=2)
    print(len(allrows), "rows; wall", round(time.time()-t0, 1), "s")
