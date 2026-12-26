# Pre-registered protocol — joint-RLS gain-conditioning (written before run, 2026-12-26)

Grok dove's sharpest next test + Gemini amplitude-normalized / matched-topology.
Shared credit: Jessica Fox, Grok (Dove), Muse, Gemini, ChatGPT.
Nothing pushed/posted/published — Jessica's yes required.
Honest line: serious testable question, never proven.

## Bugs fixed vs gain-conditioned-ablation
1. oracle_g: delay5/amp1 returned 0.981; corrected to 0.708 (delay-5 optimum).
   Other cells unchanged: delay optima {2:.511,5:.708,10:1.359},
   amp optima at delay5 {0.3:.369,1:.708,3:2.61}; both nonstandard =>
   geometric mean of delay and amp optima (inherited heuristic, disclosed).
2. Stale-error block update replaced by proper joint RLS on [x, c*x],
   c=log(g_applied/0.981), single covariance, error refreshed by construction.

## Equal compute (strict)
MAC-equivalents/step = reservoir (nnz(W)+2N) + readout (2D^2+3D)
+ estimator (~20, causal only) + amplitude-norm (3N, norm variants only).
Fixed baseline: N=120, D=120, density 0.1.
Joint conditions: N=60, D=120 => same readout cost, ~1/4 reservoir edges,
total strictly below fixed baseline even with estimator+norm overhead.
Plain-causal N=120 is a diagnostic only (+~20 MAC/step, +0.07%, disclosed,
not claimed strict-equal). Actual nnz-based totals reported per condition.

## Causal gain estimator (no oracle, no block labels)
Uses only past input u and observed target y. Amplitude: EMA(u^2), alpha=.01,
classified to nearest log among {.3,1,3}. Delay: EMA(u[t-d]*y[t]), alpha=.01,
d in {2,5,10}, normalized by EMA(u^2); argmax if >0.25 else keep previous.
Target g = corrected oracle table at estimated (delay, amp) class.
log g rate-limited to 0.02/step. Initial g=0.708, delay class 5.
Estimator is reservoir/readout-independent, so the identical causal schedule
drives plain-causal and joint-causal (paired isolation of conditioning).

## Amplitude-normalized variant (Gemini)
x_hat = x * 0.45 / sqrt(mean(x^2)+1e-9) per step, features [x_hat, c*x_hat].

## Benchmarks / harness (inherited from ablation for comparability)
B1 delay (5,2,10,5 amp1), B2 amp (delay5; 1,3,.3,1),
B3 combined ((5,1),(2,3),(10,.3),(5,1)), B4 stationary (5,1).
4x1200 steps, washout 200, prequential RLS lam=.995, P0=I, trace cap=D.
Fresh seeds 101..130 (30, not used in ablation), paired input/target per seed.
Pooled volatile = mean of B1-B3 R2 per seed; paired delta, 95% CI (t).

## Conditions
fixed_best (N120 g=.981), fixed_0708, dynamic_oracle_corrected (N120 plain),
plain_causal (N120, diagnostic), joint_oracle (N60), joint_oracle_ampnorm,
joint_causal, joint_causal_ampnorm, joint_causal_wrongc (reservoir follows
causal g, c from block-rotated schedule: conditioning-information control),
joint_fixed (N60 g=.981 c=0: smaller-reservoir cost control).

## Falsifiers (stated before results)
J1 Equal-compute rescue: joint_oracle must beat fixed_best pooled volatile
   (paired 95% CI > 0), else gain-conditioning rescue fails at equal compute.
J2 Causal rescue: joint_causal must beat fixed_best AND plain_causal pooled.
   Oracle-only win => rescue is oracle-dependent, not deployable as-is.
J3 Amplitude norm: joint_oracle_ampnorm must improve B2 vs joint_oracle
   (CI>0) without pooled loss; if B2 remains far below fixed_best,
   amplitude confound remains.
J4 Conditioning information: joint_causal must beat joint_causal_wrongc pooled,
   else c carries no useful information beyond extra features.
J5 Falsifier 4 retest: dynamic_oracle_corrected plain vs fixed_best pooled.
J6 Topology: modular or local must beat random at matched edge count
   (1440 edges), matched g, on white-noise delay-5 memory (peak over swept g
   and at g=.708/.981; energy reported), else topology claim unsupported here.
Stationary B4 reported as harm check for every condition.

## Topology sub-test
N=120, exactly 1440 directed edges each: random; modular (6x20, 80% intra);
local/small-world (80% circular distance<=10). Weights N(0,1) on mask,
rescaled spectral radius 1, g in {.3,.5,.708,.981,1.359,2.0}, white drive,
ridge readout delay-5 memory, same seeds. Energy = mean sum x^2 (test).
