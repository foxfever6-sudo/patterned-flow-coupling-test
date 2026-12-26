# Joint-RLS gain-conditioning test — Grok dove's sharpest next test, run 2026-12-26

Shared credit: Jessica Fox, Grok (Dove), Muse, Gemini, ChatGPT.
Nothing pushed/posted/published — Jessica's yes required for push.
Honest line: serious testable question, never proven.
Protocol pre-registered in `PROTOCOL.md` before the run.

## What was fixed / built
- **oracle_g bug fixed:** delay5/amp1 optimum 0.708 (was 0.981).
- **Stale-error bug fixed:** proper joint RLS on `[x, c·x]`, c=log(g/0.981),
  single covariance (was block-diagonal sequential same-error updates).
- **Strict equal compute:** joint N=60, D=120 → 29.6–29.8k MAC/step vs
  fixed N=120 baseline 30.8k MAC/step (actual nnz-based accounting in CSV).
  Plain-causal N=120 is diagnostic only (+0.07%, disclosed).
- **Causal gain estimator:** past u,y only — amplitude EMA + delay
  cross-correlation EMA, classified to corrected oracle table, log-g
  rate-limited. Late-block classification accuracy 100% delay and amplitude
  on every benchmark (30 fresh seeds 101–130).
- **Gemini variants:** amplitude-normalized features; matched-topology
  (random vs modular vs local, exactly 1440 edges each).

## Results (pooled volatile B1–B3, mean R²; paired Δ vs fixed_best g=0.981, 95% CI)
| condition | R² | Δ vs fixed |
|---|---|---|
| fixed_best | 0.588 | — |
| joint_oracle_ampnorm | 0.538 | −0.050 [−0.072,−0.028] |
| joint_oracle | 0.525 | −0.063 [−0.087,−0.040] |
| fixed_0708 | 0.519 | |
| joint_causal / joint_causal_ampnorm | 0.492 / 0.492 | −0.096 / −0.096 |
| joint_fixed (N60 cost control) | 0.447 | −0.141 |
| joint_causal_wrongc | 0.374 | |
| dynamic_oracle_corrected (plain) | 0.337 | −0.252 [−0.270,−0.234] |
| plain_causal | 0.321 | −0.267 |

- **J1 TRIGGERED — equal-compute rescue fails:** joint_oracle loses to fixed
  pooled, and on every benchmark (B1 −0.074, B2 −0.097, B3 −0.019, B4 −0.100).
  Grok's earlier joint win (+0.056) was at 1.63× compute; at strict equal
  compute the smaller reservoir (joint_fixed −0.141) costs more than
  conditioning recovers (+0.078 vs joint_fixed; ampnorm +0.091).
- **J2 TRIGGERED — causal rescue fails vs fixed, conditioning itself works:**
  joint_causal −0.096 vs fixed (0/30 wins) but **+0.171 vs plain_causal**
  [+0.149,+0.193], 30/30 wins. Causal schedule is worse than oracle
  (estimator lag/transition cost), despite perfect late-block classification.
- **J3 MIXED — amplitude norm helps delay, not amplitude:** ampnorm−joint
  pooled +0.013 [+0.010,+0.017]; B1 +0.073 (30/30, ties fixed −0.001),
  B2 only +0.012 (still −0.085 vs fixed), B3 −0.044, B4 −0.125.
  Normalizing removes state-magnitude information the readout uses when
  amplitude itself varies. Amplitude confound remains.
- **J4 NOT triggered — c carries real information:** joint_causal −
  wrongc = **+0.118** [+0.109,+0.127], 30/30 wins.
- **J5 Falsifier 4 stands, stronger:** corrected-oracle plain dynamic
  −0.252 vs fixed, 0/30 wins (B1 −0.436). Matches Grok's bug-fix estimate.
- **J6 Topology mostly unsupported:** peak memory local 0.930, random 0.925,
  modular 0.923 (paired CIs include 0). One real cell: local−random at
  g=0.981 = +0.013 [+0.006,+0.020] at *lower* energy (25.7 vs 27.8);
  modular at g=0.981 +0.009 [−0.001,+0.019], energy 26.0 vs 27.8.
  Structured wiring is slightly more energy-efficient at high g, but does
  not raise peak memory in this task. Paper 3 topology claim still needs a
  substrate where wiring/communication actually costs.

## Bottom line
Gain-conditioning is a real, large rescue of dynamic gain (+0.17–0.19 vs
plain dynamic, c-information +0.118, 30/30) — but at strictly equal compute
it does **not** beat simply holding g fixed in a full-size reservoir, oracle
or causal. The surviving Patterned Flow reading narrows again: conditioning
on coupling state repairs gain-switching damage; it is not (here) a free
efficiency win over tuned fixed coupling. Surprise-timed plasticity remains
the only equal-compute winner found so far. Nothing proven; edge-of-chaos
reservoir theory still covers the static peak.

## Files
- `PROTOCOL.md` — pre-registration
- `src/joint_gain.py`, `src/analyze.py`
- `results/online_trials.csv` (1,200), `results/topology_trials.csv` (540)
- `results/joint_summary.json`, `results/joint_plot.png`
