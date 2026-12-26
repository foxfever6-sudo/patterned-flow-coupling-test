"""Patterned Flow coupling test: does adaptive capacity peak at intermediate coupling?

A recurrent reservoir network with tunable coupling gain g (the spectral radius
of its recurrent weights), driven by a fixed input stream. For each g we measure,
across seeds:
  - memory: ridge-readout R^2 for recalling the input 5 steps ago
  - prediction: R^2 for predicting the next input value
  - complexity: participation ratio (effective dimensionality) of state covariance
  - recovery: steps for a perturbed trajectory to rejoin the unperturbed one
  - energy: mean sum of squared activations per step (activity cost proxy)
  - efficiency: memory R^2 per unit energy (iso-energy accounting)

Prediction (Patterned Flow): adaptive capacity follows an inverted-U in g.
Falsifier: monotonic increase, or no peak, under iso-energy accounting.

Honest scope: this tests the sweet-spot claim inside this model class. It does
not prove anything about alpha = 1/137 or consciousness. The reservoir
"edge of chaos" literature predicts a similar peak; that convergence is the point
of interest, and also the reason this is a test, not a proof.
"""
import csv
import numpy as np

N = 120          # reservoir units
T_TRAIN, T_TEST, WASH = 1500, 800, 200
DELAY = 5
SEEDS = range(10)
GAINS = np.logspace(-1.0, 0.7, 18)   # 0.1 .. ~5.0


def make_reservoir(rng, g):
    W = rng.standard_normal((N, N)) * (rng.random((N, N)) < 0.1)
    rho = max(abs(np.linalg.eigvals(W)))
    W *= g / rho
    Win = rng.standard_normal((N, 1)) * 0.5
    return W, Win


def run(W, Win, u):
    x = np.zeros(N)
    states = []
    for t in range(len(u)):
        x = np.tanh(W @ x + Win[:, 0] * u[t])
        states.append(x.copy())
    return np.array(states)


def ridge_r2(Xtr, ytr, Xte, yte, lam=1e-4):
    A = Xtr.T @ Xtr + lam * len(Xtr) * np.eye(Xtr.shape[1])
    w = np.linalg.solve(A, Xtr.T @ ytr)
    pred = Xte @ w
    ss_res = np.sum((yte - pred) ** 2)
    ss_tot = np.sum((yte - yte.mean()) ** 2)
    return 1.0 - ss_res / ss_tot


def trial(seed, g):
    rng = np.random.default_rng(seed)
    W, Win = make_reservoir(rng, g)
    t = np.arange(T_TRAIN + T_TEST + WASH + DELAY + 2)
    u = np.sin(0.11 * t) + 0.6 * np.sin(0.031 * t + 1.7) + 0.35 * rng.standard_normal(len(t))
    u /= u.std()
    S = run(W, Win, u)
    S, uu = S[WASH:], u[WASH:]
    Xtr, Xte = S[:T_TRAIN], S[T_TRAIN:T_TRAIN + T_TEST]
    mem = ridge_r2(Xtr[DELAY:], uu[:T_TRAIN - DELAY],
                   Xte[DELAY:], uu[T_TRAIN:T_TRAIN + T_TEST - DELAY])
    pred = ridge_r2(Xtr[:-1], uu[1:T_TRAIN],
                    Xte[:-1], uu[T_TRAIN + 1:T_TRAIN + T_TEST])
    cov = np.cov(Xte.T)
    ev = np.linalg.eigvalsh(cov)
    ev = ev[ev > 1e-12]
    complexity = (ev.sum() ** 2) / np.sum(ev ** 2)   # participation ratio
    energy = float(np.mean(np.sum(Xte ** 2, axis=1)))
    # recovery: perturb mid-test, count steps to rejoin (dist < 0.05*sqrt(N))
    x = Xte[len(Xte) // 2].copy()
    xp = x + 0.5 * rng.standard_normal(N)
    rec = 200
    for step in range(200):
        idx = T_TRAIN + len(Xte) // 2 + step
        if idx >= len(uu):
            break
        x = np.tanh(W @ x + Win[:, 0] * uu[idx])
        xp = np.tanh(W @ xp + Win[:, 0] * uu[idx])
        if np.linalg.norm(x - xp) < 0.05 * np.sqrt(N):
            rec = step + 1
            break
    return dict(memory=mem, prediction=pred, complexity=float(complexity),
                energy=energy, efficiency=mem / energy, recovery=rec)


def main():
    rows = []
    for g in GAINS:
        ms = [trial(s, g) for s in SEEDS]
        row = {"gain": round(float(g), 4)}
        for k in ms[0]:
            vals = [m[k] for m in ms]
            row[k] = round(float(np.mean(vals)), 4)
            row[k + "_sd"] = round(float(np.std(vals)), 4)
        rows.append(row)
        print(row)
    with open("results/coupling_sweep.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    best = max(rows, key=lambda r: r["memory"])
    beste = max(rows, key=lambda r: r["efficiency"])
    print(f"\nMemory peak at g={best['gain']} (R2={best['memory']})")
    print(f"Efficiency (memory/energy) peak at g={beste['gain']} ({beste['efficiency']})")


if __name__ == "__main__":
    main()
