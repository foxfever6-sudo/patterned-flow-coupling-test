"""Adversarial robustness attacks on patterned-flow-coupling-test.

Fork-in-spirit: GitHub cannot fork a repo into its own account, so we try to
break the claim locally instead. Claim under attack:
  (1) memory (delay-5 recall R2) follows an inverted-U in coupling gain g,
      peaking at intermediate g (~0.79);
  (2) memory per unit energy peaks at weaker coupling (~0.50).

Attacks vary: seeds, network size, delay/task, input drive, input scaling,
leak rate, connectivity density, state noise, ridge strength, training length,
activation, and the very parametrization of "coupling" (spectral radius vs
operator norm vs orthogonal). Energy accounting is varied too.

Original repo files are untouched; everything lands in this folder.
"""
import csv, json, itertools
import numpy as np
from multiprocessing import Pool

GAINS = np.logspace(-1.0, 0.7, 15)          # 0.1 .. 5.01
DELAYS = [1, 2, 5, 10, 20, 40]
WASH, T_TEST = 200, 800

def make_input(rng, T, drive):
    t = np.arange(T)
    if drive == "mixed":      # original
        u = np.sin(0.11*t) + 0.6*np.sin(0.031*t + 1.7) + 0.35*rng.standard_normal(T)
    elif drive == "white":
        u = rng.standard_normal(T)
    elif drive == "sine":
        u = np.sin(0.11*t) + 0.6*np.sin(0.031*t + 1.7)
    elif drive == "lorenz":
        x, y, z, dt, out = 0.1, 0.0, 0.0, 0.02, []
        for _ in range(T + 2000):
            dx, dy, dz = 10*(y-x), x*(28-z)-y, x*y - (8/3)*z
            x, y, z = x+dt*dx, y+dt*dy, z+dt*dz
            out.append(x)
        u = np.array(out[2000:])
    elif drive == "pulses":   # sparse events
        u = (rng.random(T) < 0.05) * rng.standard_normal(T) * 3
    else:
        raise ValueError(drive)
    return u / u.std()

def base_weights(rng, N, density, kind):
    if kind == "orthogonal":
        Q, _ = np.linalg.qr(rng.standard_normal((N, N)))
        return Q  # spectral radius = operator norm = 1 already
    W = rng.standard_normal((N, N)) * (rng.random((N, N)) < density)
    if kind == "spectral":
        scale = max(abs(np.linalg.eigvals(W)))
    elif kind == "operator":
        scale = np.linalg.norm(W, 2)
    else:
        raise ValueError(kind)
    return W / scale

def activate(z, kind):
    if kind == "tanh": return np.tanh(z)
    if kind == "sigmoid": return 2/(1+np.exp(-z)) - 1
    if kind == "hardtanh": return np.clip(z, -1, 1)
    if kind == "relu_clip": return np.clip(np.maximum(z, 0), 0, 3)
    raise ValueError(kind)

def ridge_r2(Xtr, ytr, Xte, yte, lam):
    A = Xtr.T @ Xtr + lam * len(Xtr) * np.eye(Xtr.shape[1])
    try:
        w = np.linalg.solve(A, Xtr.T @ ytr)
    except np.linalg.LinAlgError:
        return float("nan")
    pred = Xte @ w
    ss = np.sum((yte - yte.mean())**2)
    return float(1 - np.sum((yte-pred)**2)/ss) if ss > 0 else float("nan")

def trial(args):
    cond, seed, g = args
    N = cond.get("N", 120); T_TRAIN = cond.get("T_TRAIN", 1500)
    rng = np.random.default_rng(seed)
    Wb = base_weights(rng, N, cond.get("density", 0.1), cond.get("wkind", "spectral"))
    W = Wb * g
    Win = rng.standard_normal(N) * cond.get("input_scale", 0.5)
    T = WASH + T_TRAIN + T_TEST + 45
    u = make_input(rng, T, cond.get("drive", "mixed"))
    leak = cond.get("leak", 1.0); noise = cond.get("state_noise", 0.0)
    act = cond.get("activation", "tanh")
    nrng = np.random.default_rng(seed + 99991)
    x = np.zeros(N); S = np.empty((T, N))
    for t in range(T):
        xn = activate(W @ x + Win * u[t], act)
        x = (1-leak)*x + leak*xn
        if noise: x = x + noise * nrng.standard_normal(N)
        S[t] = x
    S, uu = S[WASH:], u[WASH:]
    Xtr, Xte = S[:T_TRAIN], S[T_TRAIN:T_TRAIN+T_TEST]
    out = {"condition": cond["name"], "seed": seed, "gain": float(g)}
    for d in DELAYS:
        out[f"mem{d}"] = ridge_r2(Xtr[d:], uu[:T_TRAIN-d],
                                  Xte[d:], uu[T_TRAIN:T_TRAIN+T_TEST-d], 1e-4)
    out["pred"] = ridge_r2(Xtr[:-1], uu[1:T_TRAIN], Xte[:-1],
                           uu[T_TRAIN+1:T_TRAIN+T_TEST], 1e-4)
    for lam, tag in [(1e-2, "lam1e-2"), (1.0, "lam1")]:
        out[f"mem5_{tag}"] = ridge_r2(Xtr[5:], uu[:T_TRAIN-5],
                                      Xte[5:], uu[T_TRAIN:T_TRAIN+T_TEST-5], lam)
    # energy accountings (per step, summed over units)
    out["e_x2"] = float(np.mean(np.sum(Xte**2, axis=1)))            # original
    out["e_abs"] = float(np.mean(np.sum(np.abs(Xte), axis=1)))
    syn = Xte[::4] @ W.T
    out["e_syn"] = float(np.mean(np.sum(syn**2, axis=1)))           # synaptic current^2
    out["e_thresh"] = float(np.mean(np.sum(np.abs(Xte) > 0.5, axis=1)))  # spike-like count
    out["e_dx"] = float(np.mean(np.sum(np.diff(Xte, axis=0)**2, axis=1))) # change cost
    return out

CONDITIONS = [
    {"name": "baseline_orig_seeds", "seeds": list(range(10))},
    {"name": "fresh_seeds_30", "seeds": list(range(100, 130))},
    {"name": "N30", "N": 30}, {"name": "N60", "N": 60}, {"name": "N240", "N": 240},
    {"name": "drive_white", "drive": "white"},
    {"name": "drive_sine", "drive": "sine"},
    {"name": "drive_lorenz", "drive": "lorenz"},
    {"name": "drive_pulses", "drive": "pulses"},
    {"name": "input_scale_0.1", "input_scale": 0.1},
    {"name": "input_scale_2.0", "input_scale": 2.0},
    {"name": "leak_0.3", "leak": 0.3}, {"name": "leak_0.7", "leak": 0.7},
    {"name": "density_1.0", "density": 1.0}, {"name": "density_0.02", "density": 0.02},
    {"name": "state_noise_0.05", "state_noise": 0.05},
    {"name": "state_noise_0.2", "state_noise": 0.2},
    {"name": "train_short_300", "T_TRAIN": 300},
    {"name": "act_sigmoid", "activation": "sigmoid"},
    {"name": "act_hardtanh", "activation": "hardtanh"},
    {"name": "act_relu_clip", "activation": "relu_clip"},
    {"name": "w_operator_norm", "wkind": "operator"},
    {"name": "w_orthogonal", "wkind": "orthogonal"},
]
DEFAULT_SEEDS = list(range(100, 112))  # 12 fresh seeds unless overridden

def main():
    jobs = []
    for cond in CONDITIONS:
        for seed in cond.get("seeds", DEFAULT_SEEDS):
            for g in GAINS:
                jobs.append((cond, seed, float(g)))
    print(f"{len(jobs)} trials", flush=True)
    with Pool(4) as p:
        rows = p.map(trial, jobs, chunksize=8)
    with open("results/break_trials.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

    # ---- summarise: mean curve per condition, peak location, endpoint drops
    summary = {}
    for cond in CONDITIONS:
        name = cond["name"]
        sub = [r for r in rows if r["condition"] == name]
        curves = {}
        for metric in [f"mem{d}" for d in DELAYS] + ["pred", "mem5_lam1e-2", "mem5_lam1"]:
            curves[metric] = [float(np.nanmean([r[metric] for r in sub if r["gain"] == g]))
                              for g in GAINS]
        energies = {}
        for e in ["e_x2", "e_abs", "e_syn", "e_thresh", "e_dx"]:
            energies[e] = [float(np.nanmean([r[e] for r in sub if r["gain"] == g])) for g in GAINS]
        def peak(vals):
            i = int(np.nanargmax(vals))
            return {"g_peak": round(float(GAINS[i]), 3), "peak": round(vals[i], 4),
                    "at_g0.1": round(vals[0], 4), "at_g5": round(vals[-1], 4),
                    "drop_low": round(vals[i]-vals[0], 4), "drop_high": round(vals[i]-vals[-1], 4),
                    "interior": bool(0 < i < len(vals)-1)}
        entry = {m: peak(v) for m, v in curves.items()}
        entry["efficiency_peaks"] = {
            e: peak([m/ev if ev > 0 else np.nan for m, ev in zip(curves["mem5"], energies[e])])
            for e in energies}
        entry["energy_at_g0.1_g5"] = {e: [round(v[0], 2), round(v[-1], 2)]
                                      for e, v in energies.items()}
        # quadratic fit of mem5 vs log10(g): negative curvature = inverted-U
        lg = np.log10(GAINS); c = np.polyfit(lg, curves["mem5"], 2)
        entry["mem5_quad_coef"] = round(float(c[0]), 4)
        entry["mem5_curve"] = [round(v, 4) for v in curves["mem5"]]
        summary[name] = entry
        m = entry["mem5"]
        print(f"{name:22s} mem5 peak g={m['g_peak']:.2f} R2={m['peak']:.3f} "
              f"low={m['at_g0.1']:.3f} high={m['at_g5']:.3f} interior={m['interior']} "
              f"eff(e_x2) peak g={entry['efficiency_peaks']['e_x2']['g_peak']:.2f}")

    # ---- bootstrap peak location over fresh seeds (baseline config)
    rng = np.random.default_rng(0)
    sub = [r for r in rows if r["condition"] == "fresh_seeds_30"]
    seeds = sorted({r["seed"] for r in sub})
    per_seed = {s: [next(r["mem5"] for r in sub if r["seed"] == s and r["gain"] == g)
                    for g in GAINS] for s in seeds}
    peaks, effpeaks = [], []
    per_seed_e = {s: [next(r["e_x2"] for r in sub if r["seed"] == s and r["gain"] == g)
                      for g in GAINS] for s in seeds}
    for _ in range(2000):
        pick = rng.choice(seeds, size=len(seeds), replace=True)
        curve = np.mean([per_seed[s] for s in pick], axis=0)
        peaks.append(GAINS[int(np.argmax(curve))])
        eff = curve / np.mean([per_seed_e[s] for s in pick], axis=0)
        effpeaks.append(GAINS[int(np.argmax(eff))])
    summary["_bootstrap_fresh30"] = {
        "mem5_peak_g_median": float(np.median(peaks)),
        "mem5_peak_g_90pct": [float(np.percentile(peaks, 5)), float(np.percentile(peaks, 95))],
        "eff_peak_g_median": float(np.median(effpeaks)),
        "eff_peak_g_90pct": [float(np.percentile(effpeaks, 5)), float(np.percentile(effpeaks, 95))],
        "per_seed_peak_g": {str(s): round(float(GAINS[int(np.argmax(per_seed[s]))]), 3)
                            for s in seeds}}
    print("bootstrap:", summary["_bootstrap_fresh30"]["mem5_peak_g_median"],
          summary["_bootstrap_fresh30"]["mem5_peak_g_90pct"],
          "| eff:", summary["_bootstrap_fresh30"]["eff_peak_g_median"],
          summary["_bootstrap_fresh30"]["eff_peak_g_90pct"])

    # ---- trivial controls: delay-line readout and no-recurrence
    rng = np.random.default_rng(7)
    u = make_input(rng, 3000, "mixed")
    X = np.stack([u[40-i:3000-i] for i in range(40)], axis=1)  # last 40 inputs
    dl = ridge_r2(X[:1500], u[35:1535], X[1500:2300], u[1535:2335], 1e-4)
    summary["_control_delayline_mem5_R2"] = round(dl, 4)
    print("delay-line control mem5 R2:", round(dl, 4))

    with open("results/break_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

if __name__ == "__main__":
    main()
