"""PF-J3 standard-baselines test. See ../PROTOCOL.md (approved 2026-12-27,
committed to GitHub before any test seed run: ad4c77c197609b0b5360a7dacb5f5953a4cae548).

Order enforced in code: calibration seeds 401-410 tune E/F/G knobs and freeze
them to results/calibration.json BEFORE any test seed (301-340) is touched.

Implementation choices where protocol left parameters open (fixed before run):
- Same reservoir/readout as PF-J2: N=120, g=0.981, 10% sparse W spectral-norm
  scaled, Win~0.5*N(0,1), prequential regularised RLS lam=0.995, P0=I, trace cap 120.
- 4 blocks x 1000 steps; block 4 regime = block 1 (retention probe).
  Task per block: input amp*u[t]+noise, target amp*u[t-delay] (as PF-J2).
- V1 Mackey-Glass tau=17,beta=0.2,gamma=0.1,n=10, Euler dt=0.1, sample every 10 steps.
- V2 Lorenz x (sigma10,rho28,beta8/3), RK4 dt=0.01, sample every 5 steps.
- V3 regime-switching AR(2): coefficients flip between (1.3,-0.55) and
  (0.2,-0.8) at random segment lengths 500-900 steps.
- V4 chirp f 0.015->0.09 cycles/step + slow drift 0.3*sin(2pi t/3000) + noise.
- V5 heavy-tail Student-t(3)/sqrt(3), PF-J2 U3 regimes; reported separately.
- E fixed-threshold: update iff |e|>theta (one global theta).
- F periodic: update iff t % k == 0.
- G set-membership: update iff |e|/sqrt(1+x'Px) > delta (normalised-error
  dead-zone; bound delta from calibration). Gate needs Px every step; that
  cost is counted in MAC/step and Px is reused if the update fires.
- Rate-matched diagnostics (protocol): E_rm/G_rm = top-k per block by that
  baseline's own gate score from its natural run (within-block oracle timing,
  labelled diagnostic); F_rm = exactly k evenly spaced updates per block.
  k = D's per-block update count.
- MAC/step = reservoir nnz + predict N + gate + (updates/T)*update_MAC,
  update_MAC=2N^2 (Px+outer), except G update_MAC=N^2 (Px paid in gate).
  Gate MAC: D/E=5 (error+EMA/compare), F/C/H=1, G=N^2+N, A/B=0.
  The gate saves update compute, not supervision: e is computed every step.
"""
import csv, json, os, sys
import numpy as np
from multiprocessing import Pool

BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "results")
N, BLOCK, NB, WASH = 120, 1000, 4, 200
T = BLOCK * NB
CAL_SEEDS = list(range(401, 411))
TEST_SEEDS = list(range(301, 341))
BENCHES = ["V1_mackeyglass", "V2_lorenz", "V3_regimeswitch_ar", "V4_chirp_drift", "V5_heavytail"]
PRIMARY_BENCHES = BENCHES[:4]
REGIMES = {  # (delay, amp, extra_noise) per block; block4 == block1
    "V1_mackeyglass":     [(3,1,0.05),(12,1,0.05),(4,1,0.05),(3,1,0.05)],
    "V2_lorenz":          [(6,1,0.05),(14,1,0.05),(5,1,0.05),(6,1,0.05)],
    "V3_regimeswitch_ar": [(4,1,0),(10,1,0),(4,1,0.3),(4,1,0)],
    "V4_chirp_drift":     [(8,1,0.15),(8,1,0.15),(16,1,0.6),(8,1,0.15)],
    "V5_heavytail":       [(4,1,0),(9,2.5,0),(4,0.4,0),(4,1,0)],
}

def base_stream(seed, bench):
    rng = np.random.default_rng(50000 + seed * 17 + BENCHES.index(bench) * 131)
    L = T + WASH + 30
    if bench == "V1_mackeyglass":
        tau, dt, sample = 17.0, 0.1, 10
        hist_len = int(tau / dt)
        x = list(1.2 + 0.1 * rng.standard_normal(hist_len))
        out = []
        steps = L * sample + hist_len
        for i in range(steps):
            xd = x[-hist_len]
            dx = 0.2 * xd / (1.0 + xd ** 10) - 0.1 * x[-1]
            x.append(x[-1] + dt * dx)
            if i >= hist_len and i % sample == 0:
                out.append(x[-1])
            if len(out) >= L:
                break
        u = np.array(out[:L])
    elif bench == "V2_lorenz":
        dt, sample = 0.01, 5
        s = rng.standard_normal(3) * np.array([5.0, 5.0, 10.0]) + np.array([0, 0, 20.0])
        def f(s):
            return np.array([10*(s[1]-s[0]), s[0]*(28-s[2])-s[1], s[0]*s[1]-(8/3)*s[2]])
        out = []
        for i in range(2000 + L * sample):
            k1 = f(s); k2 = f(s+dt/2*k1); k3 = f(s+dt/2*k2); k4 = f(s+dt*k3)
            s = s + dt/6*(k1+2*k2+2*k3+k4)
            if i >= 2000 and i % sample == 0:
                out.append(s[0])
            if len(out) >= L:
                break
        u = np.array(out[:L])
    elif bench == "V3_regimeswitch_ar":
        u = np.zeros(L); e = rng.standard_normal(L)
        coefs = [(1.3, -0.55), (0.2, -0.8)]; ci = int(rng.integers(2)); nxt = int(rng.integers(500, 900))
        for i in range(2, L):
            if i >= nxt:
                ci = 1 - ci; nxt = i + int(rng.integers(500, 900))
            a, b = coefs[ci]
            u[i] = a*u[i-1] + b*u[i-2] + e[i]
    elif bench == "V4_chirp_drift":
        t = np.arange(L); fr = 0.015 + 0.075*(t/L)
        u = np.sin(2*np.pi*np.cumsum(fr)) + 0.3*np.sin(2*np.pi*t/3000.0) + 0.3*rng.standard_normal(L)
    else:  # V5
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

def rls(S, tgt, mode, mask=None, theta=None, k=None, delta=None):
    """Modes: frozen | continuous | mask | surprise | threshold | periodic | setmembership.
    Returns errs, updates, gate, gate_scores, w_b1, w_end."""
    w = np.zeros(N); P = np.eye(N); lam = 0.995
    errs = np.empty(T); gate = np.zeros(T, bool); scores = np.zeros(T)
    ema = 1.0; updates = 0; w_b1 = None
    for t in range(T):
        x = S[t]; e = tgt[t] - x @ w; errs[t] = e
        Px = None
        if mode == "surprise":
            scores[t] = abs(e) / np.sqrt(ema); do = scores[t] > 1.0
        elif mode == "threshold":
            scores[t] = abs(e); do = scores[t] > theta
        elif mode == "setmembership":
            Px = P @ x
            scores[t] = abs(e) / np.sqrt(1.0 + x @ Px); do = scores[t] > delta
        elif mode == "periodic":
            do = (t % k == 0)
        elif mode == "mask":
            do = bool(mask[t])
        elif mode == "continuous":
            do = True
        else:
            do = t < BLOCK
        ema = 0.995*ema + 0.005*e*e
        gate[t] = do
        if do:
            updates += 1
            if Px is None: Px = P @ x
            kk = Px/(lam + x @ Px); w = w + kk*e
            P = (P - np.outer(kk, Px))/lam
            tr = np.trace(P)
            if tr > 120.0: P *= 120.0/tr
        if t == BLOCK-1: w_b1 = w.copy()
    return errs, updates, gate, scores, w_b1, w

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
    data = {}
    for bench in benches:
        inp, tgt = base_stream(seed, bench)
        data[bench] = (states(W, Win, inp), tgt)
    return data, nnz

# ---------- calibration (seeds 401-410 only) ----------
def cal_d_rate(seed):
    data, _ = seed_data(seed, PRIMARY_BENCHES)
    rates = []
    for bench in PRIMARY_BENCHES:
        S, tgt = data[bench]
        _, upd, _, _, _, _ = rls(S, tgt, "surprise")
        rates.append(upd / T)
    return float(np.mean(rates))

def cal_rate_for(args):
    seed, mode, knob = args
    data, _ = seed_data(seed, PRIMARY_BENCHES)
    rates = []
    for bench in PRIMARY_BENCHES:
        S, tgt = data[bench]
        if mode == "threshold":
            _, upd, _, _, _, _ = rls(S, tgt, "threshold", theta=knob)
        else:
            _, upd, _, _, _, _ = rls(S, tgt, "setmembership", delta=knob)
        rates.append(upd / T)
    return float(np.mean(rates))

def tune(pool, mode, target, lo, hi, iters=7):
    """Bisection: larger knob -> fewer updates."""
    log = []
    for _ in range(iters):
        mid = float(np.sqrt(lo*hi))  # geometric midpoint
        rate = float(np.mean(pool.map(cal_rate_for, [(s, mode, mid) for s in CAL_SEEDS])))
        log.append(dict(knob=mid, cal_rate=rate))
        print(f"  cal {mode} knob={mid:.5f} rate={rate:.4f} target={target:.4f}", flush=True)
        if rate > target: lo = mid
        else: hi = mid
    knob = float(np.sqrt(lo*hi))
    rate = float(np.mean(pool.map(cal_rate_for, [(s, mode, knob) for s in CAL_SEEDS])))
    log.append(dict(knob=knob, cal_rate=rate, final=True))
    return knob, rate, log

# ---------- test (seeds 301-340) ----------
KNOBS = {}
def seed_work(seed):
    theta, kper, delta = KNOBS["theta"], KNOBS["k_periodic"], KNOBS["delta"]
    data, nnz = seed_data(seed, BENCHES)
    dres = {b: rls(data[b][0], data[b][1], "surprise") for b in BENCHES}
    rows = []
    for bi, bench in enumerate(BENCHES):
        S, tgt = data[bench]
        energy = float(np.mean(np.sum(S**2, axis=1)))
        _, _, dgate, _, _, _ = dres[bench]
        eres = rls(S, tgt, "threshold", theta=theta)
        gres = rls(S, tgt, "setmembership", delta=delta)
        rngr = np.random.default_rng(91000 + seed*7 + bi)
        cmask = np.zeros(T, bool); hmask = np.zeros(T, bool)
        emask = np.zeros(T, bool); gmask = np.zeros(T, bool); fmask = np.zeros(T, bool)
        other_scores = dres[BENCHES[(bi+1) % len(BENCHES)]][3]
        for b in range(NB):
            sl = slice(b*BLOCK, (b+1)*BLOCK); kk = int(dgate[sl].sum())
            if kk:
                cmask[b*BLOCK + rngr.choice(BLOCK, size=kk, replace=False)] = True
                hmask[b*BLOCK + np.argsort(other_scores[sl])[-kk:]] = True
                emask[b*BLOCK + np.argsort(eres[3][sl])[-kk:]] = True
                gmask[b*BLOCK + np.argsort(gres[3][sl])[-kk:]] = True
                fmask[b*BLOCK + np.linspace(0, BLOCK-1, kk).round().astype(int)] = True
        conds = {
            "A_fixed": (rls(S, tgt, "frozen"), 0, 2*N*N),
            "B_continuous": (rls(S, tgt, "continuous"), 0, 2*N*N),
            "C_random": (rls(S, tgt, "mask", cmask), 1, 2*N*N),
            "D_surprise": (dres[bench], 5, 2*N*N),
            "E_fixed_threshold": (eres, 5, 2*N*N),
            "F_periodic": (rls(S, tgt, "periodic", k=kper), 1, 2*N*N),
            "G_set_membership": (gres, N*N + N, N*N),
            "H_shuffled_surprise": (rls(S, tgt, "mask", hmask), 1, 2*N*N),
            "E_rm_rate_matched": (rls(S, tgt, "mask", emask), 5, 2*N*N),
            "F_rm_rate_matched": (rls(S, tgt, "mask", fmask), 1, 2*N*N),
            "G_rm_rate_matched": (rls(S, tgt, "mask", gmask), N*N + N, N*N),
        }
        sd = tgt.std()
        for cond, ((errs, upd, gate, scores, w_b1, w_end), gate_mac, upd_mac) in conds.items():
            mac = nnz + N + gate_mac + upd*upd_mac/T
            rows.append(dict(
                seed=seed, bench=bench, cond=cond, r2=r2(errs, tgt),
                r2_b1late=r2(errs[BLOCK-200:BLOCK], tgt[BLOCK-200:BLOCK]),
                r2_b4late=r2(errs[-200:], tgt[-200:]),
                retention=r2(errs[-200:], tgt[-200:]) - r2(errs[BLOCK-200:BLOCK], tgt[BLOCK-200:BLOCK]),
                recovery=recovery(errs), updates=int(upd), update_frac=upd/T,
                energy=energy, mac_per_step=float(mac),
                energy_per_success=float(np.sum(np.sum(S**2, axis=1)) / max(1, np.sum(np.abs(errs) < 0.5*sd))),
                success_frac=float(np.mean(np.abs(errs) < 0.5*sd)),
                w_drift=float(np.linalg.norm(w_end - w_b1)),
                late_err_var=float(np.var(errs[-200:]))))
    return rows

def init_worker(knobs):
    global KNOBS
    KNOBS = knobs

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with Pool(4) as pool:
        print("Calibration: D rate on seeds 401-410, V1-V4...", flush=True)
        d_rate = float(np.mean(pool.map(cal_d_rate, CAL_SEEDS)))
        print(f"D calibration update rate = {d_rate:.4f}", flush=True)
        theta, e_rate, e_log = tune(pool, "threshold", d_rate, 0.02, 3.0)
        delta, g_rate, g_log = tune(pool, "setmembership", d_rate, 0.001, 1.0)
    kper = max(1, int(round(1.0/d_rate)))
    knobs = dict(theta=theta, delta=delta, k_periodic=kper,
                 d_cal_rate=d_rate, e_cal_rate=e_rate, g_cal_rate=g_rate,
                 f_cal_rate=1.0/kper, cal_seeds=CAL_SEEDS,
                 e_tuning_log=e_log, g_tuning_log=g_log)
    with open(os.path.join(OUT, "calibration.json"), "w") as f:
        json.dump(knobs, f, indent=2)
    print("Knobs frozen:", {k: knobs[k] for k in ("theta","delta","k_periodic","d_cal_rate","e_cal_rate","g_cal_rate","f_cal_rate")}, flush=True)
    print("Test run: seeds 301-340 (once)...", flush=True)
    with Pool(4, initializer=init_worker, initargs=(knobs,)) as pool:
        allrows = [r for rows in pool.map(seed_work, TEST_SEEDS) for r in rows]
    with open(os.path.join(OUT, "trials.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(allrows[0].keys())); wr.writeheader(); wr.writerows(allrows)
    print(len(allrows), "rows written")
