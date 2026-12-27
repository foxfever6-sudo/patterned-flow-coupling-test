# PF-J8 — Unclamped adaptive R on linear_ssm (B3+B5)
## Protocol APPROVED by Jessica 2026-12-27 ("one next test today") — committed before any test seed run

Shared credit: Jessica Fox (directing), Grok/Dove (science, audit first),
Muse, Gemini (proposed unclamp/scale-normalize), ChatGPT/Ananta,
Claude (auditor, daily brief only).
Team protocol: Dove audit before briefing Gemini; Claude once per day.
Honest line: serious testable question, never proven.
Results NOT pushed/shared until Jessica decides after seeing them.

## Why — tightest single test, harmonic-resonance combined test declined
PF-J7: adaptive R rescued tanh under stress (+0.049) but linear_ssm
never adapted: stationary calibration froze rho=0.0 (the grid included
0, so calibration clamped adaptation OFF; there was no R>=1 floor in
the code — R=1+rho*s with rho=0 is exactly fixed Kalman). Dove
(exploratory, post-hoc): forcing rho=0.5 on PF-J7 linear gives stress
+0.0505. Gemini: unclamp/scale-normalize and re-run linear B3+B5 to
decide whether N6 was a real limit or a calibration artefact.
PF-J8 is that test alone. A harmonic-resonance gain test is a separate
question (Paper 4 shore); combining would confound both, so it is NOT
combined here.

## Substrate (linear only, frozen as PF-J6/J7)
N=80, W 10% sparse scaled to spectral radius 1, Win ~ 0.5*N(0,1),
washout 200, T=4000 (4 blocks x 1000), prequential R2 pooled over T.
linear_ssm: x_t = 0.5*x_{t-1} + 0.5*(1.0*W x_{t-1} + Win*u_t),
states clipped +-10 as numerical guard, clip fraction reported.

## Benchmarks (as PF-J7; calibration B1+B2 only, stress untuned)
- B1_white_delay (stationary): white; delays [5,13,6,5], amp 1.
- B2_ar2_delay (stationary): AR(2) drive (1.2,-0.6, normalised); delays [5,13,6,5].
- B3_amplitude_drift (stress): white; delay 5; amps [1,0.25,4,1].
- B4_heavytail (stress): Student-t(3)/sqrt(3); delays [4,9,4,4].
- B5_obsnoise_stress (stress): white; delay 5; amp 1; observed target
  = true + N(0,sigma^2), sigma per block [0,0.5,2,0].
Stream RNG offset differs from PF-J7 (seed base 210000) so streams are
fresh as well as seeds.

## Arms (paired same states/targets)
- fixed_kalman: RLS P0=I, P += q*I, gain=Px/(1+xPx) (R=1).
- adaptive_unclamped (candidate): identical model/P0/q/observations;
  s_t=(1-alpha)s_{t-1}+alpha*e_t^2 (s_0=1, before gain), R_t=1+rho*s_t,
  gain=Px/(R_t+xPx). UNCLAMPED = rho grid excludes 0, so calibration
  cannot switch adaptation off; formula otherwise identical to PF-J7
  for comparability. Covariance evolves every step.
- adaptive_scalenorm (secondary, exploratory): R_t = s_t / s_ref,
  s_ref frozen from calibration (mean final-block EWMA s on B1+B2 at
  the candidate's alpha, rho-free), floor 1e-3 only as numerical guard.
  R can fall below 1 in quiet blocks. Not part of primary verdict.
- selective_bare: trace-cap RLS lambda=0.995, tr(P)<=80, |e|>theta_sel.

## Calibration (seeds 1401-1410, B1+B2 only, then frozen)
q in {1e-4,1e-3,1e-2} by fixed_kalman mean R2 (shared by all Kalman
arms). (alpha,rho) in {0.005,0.02,0.1} x {0.5,2,8} — rho=0 excluded
by design — by adaptive_unclamped mean R2 on B1+B2. s_ref computed at
frozen alpha. theta_sel by bisection to ~25% update rate.
No stress bench is ever tuned on.

## Compute / memory (separate, MAC proxy not joules)
MAC/step = nnz(W)+2N + overhead (adaptive 4, selective gate 1)
+ update_rate*2N^2. Memory: N^2+N floats (+1 adaptive scalar).

## Seeds
Calibration 1401-1410. Test 1501-1540 (40 fresh paired seeds, unused
in PF-J3..J7 and Dove's 1301-1340 rerun) run once.
Bug fix = new labelled run, old kept.

## ONE primary outcome (pre-registered)
Linear stress rescue without stationary cost, adaptation actually on.
Delta = R2(adaptive_unclamped)-R2(fixed_kalman), paired per (seed,bench).
Survives only if ALL: mean delta B3+B5 >= +0.02, mean delta B1+B2
>= -0.01, mean_R on B3+B5 > 1.05 (adaptation demonstrably engaged),
and no falsifier triggers.

## Falsifiers
- P1 B3+B5 mean delta < +0.02 -> forcing rho>0 does not rescue linear;
  PF-J7 N6 was a real limit as configured, Dove +0.0505 was post-hoc.
- P2 B1+B2 mean delta < -0.01 -> stationary cost; unclamping trades off.
- P3 adaptive_unclamped <= selective_bare+0.005 on B3+B5 -> redundant
  with selective niche at ~3x compute (architecture unchanged).
- P4 B3 alone delta <= 0 -> no amplitude-drift rescue specifically.
- P5 B5 alone delta <= 0 -> no obs-noise rescue specifically.
- P6 mean_R B3+B5 <= 1.05 -> adaptation still not engaged; test void
  as a rescue test, report as such.
- P7 B4 delta < -0.05 -> heavy-tail fragile (chases outliers).

## Order
1. Jessica approved 2026-12-27. 2. PROTOCOL committed to GitHub before
test seeds; hash in README. 3. Calibration freeze. 4. Test once.
5. Results to Jessica first; push/share only on her yes, Dove audit
before Gemini, Claude daily brief only.

## Not claimed
Consciousness, proof of Patterned Flow, universal law, chip performance,
harmonic resonance (untested here). One toy substrate, 1D streams,
delay memory, MAC proxy not joules.
