"""PF-J2 surprise-timed plasticity confirmation. See ../PROTOCOL.md."""
import csv, json, os
import numpy as np
from multiprocessing import Pool

OUT = os.path.join(os.path.dirname(__file__), "..", "results")
N, BLOCK, NB, WASH = 120, 1000, 4, 200
T = BLOCK * NB
SEEDS = list(range(201, 231))
BENCHES = ["U1_ar2", "U2_chirp", "U3_heavytail", "U4_telegraph", "G1_regimeshift"]
# (delay, amp, extra_noise) per block; block4 == block1
REGIMES = {
    "U1_ar2":        [(3,1,0),(12,1,0),(4,1,0),(3,1,0)],
    "U2_chirp":      [(6,1,0.15),(6,1,0.15),(14,1,0.7),(6,1,0.15)],
    "U3_heavytail":  [(4,1,0),(9,2.5,0),(4,0.4,0),(4,1,0)],
    "U4_telegraph":  [(8,1,0.2),(3,1,0.2),(8,1,0.2),(8,1,0.2)],
    "G1_regimeshift":[(3,1,0),(12,1,0.8),(4,0.35,0),(3,1,0)],
}

def base_stream(seed, bench):
    rng = np.random.default_rng(30000 + seed * 17 + BENCHES.index(bench) * 131)
    L = T + WASH + 30
    if bench == "U1_ar2":
        u = np.zeros(L); e = rng.standard_normal(L)
        for i in range(2, L): u[i] = 1.3*u[i-1] - 0.55*u[i-2] + e[i]
    elif bench == "U2_chirp":
        t = np.arange(L); f = 0.02 + 0.10*(t/L)
        u = np.sin(2*np.pi*np.cumsum(f)) + 0.3*rng.standard_normal(L)
    elif bench == "U3_heavytail":
        u = rng.standard_t(3, L) / np.sqrt(3.0)
    elif bench == "U4_telegraph":
        u = np.empty(L); v = rng.standard_normal()
        for i in range(L):
            if rng.random() < 0.02: v = rng.standard_normal()
            u[i] = v
        u = u + 0.2*rng.standard_normal(L)
    else:
        u = rng.standard_normal(L)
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

def rls(S, tgt, mode, mask=None):
    """mode: frozen_after_b1 | continuous | mask | surprise.
    Returns errs, updates, gate_mask, surprise_scores, w_b1, w_end."""
    w = np.zeros(N); P = np.eye(N); lam = 0.995
    errs = np.empty(T); gate = np.zeros(T, bool); scores = np.zeros(T)
    ema = 1.0; updates = 0; w_b1 = None
    for t in range(T):
        x = S[t]; e = tgt[t] - x @ w; errs[t] = e
        scores[t] = abs(e) / np.sqrt(ema)
        ema = 0.995*ema + 0.005*e*e
        if mode == "surprise": do = scores[t] > 1.0
        elif mode == "mask": do = bool(mask[t])
        elif mode == "continuous": do = True
        else: do = t < BLOCK  # frozen_after_b1
        gate[t] = do
        if do:
            updates += 1
            Px = P @ x; k = Px/(lam + x @ Px); w = w + k*e
            P = (P - np.outer(k, Px))/lam
            tr = np.trace(P)
            if tr > 120.0: P *= 120.0/tr
        if t == BLOCK-1: w_b1 = w.copy()
    return errs, updates, gate, scores, w_b1, w

def r2(e, y): return float(1 - np.sum(e**2)/np.sum((y-y.mean())**2))

def recovery(errs):
    """Mean capped steps after shifts (blocks 2-4) to rolling-50 MSE
    <= 1.25x late-block MSE."""
    recs = []
    for b in range(1, NB):
        seg = errs[b*BLOCK:(b+1)*BLOCK]
        late = np.mean(seg[-200:]**2)
        roll = np.convolve(seg**2, np.ones(50)/50, mode="valid")
        hit = np.where(roll <= 1.25*late)[0]
        recs.append(int(hit[0])+50 if len(hit) else BLOCK)
    return float(np.mean(recs))

def seed_work(seed):
    rng = np.random.default_rng(seed)
    W = make_W(rng, N); Win = rng.standard_normal(N)*0.5
    nnz = int(np.count_nonzero(W))
    data = {}
    for bench in BENCHES:
        inp, tgt = base_stream(seed, bench)
        data[bench] = (states(W, Win, inp), tgt)
    # D first everywhere (scores needed for E)
    dres = {b: rls(data[b][0], data[b][1], "surprise") for b in BENCHES}
    rows = []
    for bi, bench in enumerate(BENCHES):
        S, tgt = data[bench]
        energy = float(np.mean(np.sum(S**2, axis=1)))
        _, _, dgate, _, _, _ = dres[bench]
        rngr = np.random.default_rng(91000 + seed*7 + bi)
        cmask = np.zeros(T, bool); emask = np.zeros(T, bool)
        other_scores = dres[BENCHES[(bi+1) % len(BENCHES)]][3]
        for b in range(NB):
            sl = slice(b*BLOCK, (b+1)*BLOCK); k = int(dgate[sl].sum())
            cmask[b*BLOCK + rngr.choice(BLOCK, size=k, replace=False)] = True
            topk = np.argsort(other_scores[sl])[-k:] if k else np.array([], int)
            emask[b*BLOCK + topk] = True
        conds = {
            "A_fixed": rls(S, tgt, "frozen"),
            "B_continuous": rls(S, tgt, "continuous"),
            "C_random": rls(S, tgt, "mask", cmask),
            "D_surprise": dres[bench],
            "E_shuffled_surprise": rls(S, tgt, "mask", emask),
        }
        sd = tgt.std()
        for cond, (errs, upd, gate, scores, w_b1, w_end) in conds.items():
            mac = nnz + N + upd*(2*N*N)/T  # reservoir + predict + RLS update avg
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

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with Pool(4) as p: allrows = [r for rows in p.map(seed_work, SEEDS) for r in rows]
    with open(os.path.join(OUT, "trials.csv"), "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(allrows[0].keys())); wr.writeheader(); wr.writerows(allrows)
    print(len(allrows), "rows")
