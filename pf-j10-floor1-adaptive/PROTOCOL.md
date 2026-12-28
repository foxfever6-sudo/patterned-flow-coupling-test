# PF-J10 — Floor-1 scale-normalized adaptive R (tanh + linear_ssm, B1-B5)
## Protocol APPROVED by Jessica 2026-12-28 ("Run PF-J10 floor-1 adaptive, Muse") — committed locally, separately, before any test seed run; NOT pushed/shared without Jessica's yes (next push, then Antigravity per Jessica)

Shared credit: Jessica Fox (directing), Grok/Dove (science, audit first; proposed this test in PF-J9 audit), Muse, Gemini, ChatGPT/Ananta, Claude (auditor).
Team protocol: Dove audit before Gemini; Claude morning, Ananta night.
Honest line: serious testable question, never proven.

## Why
PF-J9 primary FAILED Q4/Q5: unfloored scalenorm R=max(1e-3,s/s_ref), s0=1.0 added nothing pooled over plain adaptive (-0.0012 stress), though +0.0295 equal-block stress, wins B5/post-shock (Dove audit). Dove decomposition (post-hoc, PF-J9 seeds): floor-1 R=max(1.0,s/s_ref) with s0=s_ref lifts pooled stress 0.2765->0.2840 (ahead adaptive 0.2777), all-bench pooled 0.4240 highest, equal-block stress 0.4586. PF-J10 tests that exact fix preregistered on fresh seeds, against a slope-matched control so "s_ref normalization" is separated from mere stronger damping slope (1/s_ref = 4.60 tanh / 2.58 linear in PF-J9 vs plain rho=0.5).

## Substrate (frozen as PF-J6..J9)
N=80, W 10% sparse spectral radius 1, Win ~ 0.5*N(0,1), washout 200, T=4000 (4x1000), prequential R2 pooled over T, per-block R2 (block vs own mean), equal-block R2 = mean of 4 block R2.
tanh: x=tanh(0.981*W x + Win*u). linear_ssm: x=0.5x+0.5*(W x+Win*u), clip +-10, clip fraction reported.

## Benchmarks (calibration B1+B2 only, stress untuned)
B1 white delays[5,13,6,5]; B2 AR2 delays[5,13,6,5]; B3 amplitude amps[1,0.25,4,1] delay5; B4 Student-t3 delays[4,9,4,4]; B5 obs-noise sigma[0,0.5,2,0] delay5. Stream RNG base 410000 (fresh).

## Arms (paired same states/targets, both classes, 6 arms)
- fixed_kalman: RLS P0=I, P+=qI, R=1.
- adaptive_kalman (plain): R=1+rho*s, s=EWMA(e^2) alpha, s0=1.0, rho grid excludes 0.
- adaptive_floor1 (candidate): R=max(1.0, s/s_ref), s0=s_ref, same alpha.
- adaptive_slope (slope-matched control): R=1+(1/s_ref)*s, s0=s_ref, same alpha. Same damping slope as floor1 above floor; differs in intercept/floor only.
- selective_bare: trace-cap RLS lambda=0.995, tr(P)<=80, |e|>theta_sel.
- continuous_control: selective rule ungated (theta=-1).

## Calibration (seeds 1901-1910 fresh, B1+B2 only, per class, frozen)
q in {1e-4,1e-3,1e-2} by fixed mean R2. (alpha,rho) in {0.005,0.02,0.1}x{0.5,2,8} by plain adaptive mean R2. s_ref = mean final-block EWMA s, plain adaptive at frozen alpha/rho, B1+B2. theta_sel bisection to ~25% update rate. No stress tuning. Floor1/slope use frozen alpha/s_ref untuned.

## Metrics (all reported)
Pooled R2; equal-block R2; post-shock recovery R2 = mean block-4 (index 3) R2 over B3+B5 (amp/sigma back to baseline after shock block); per-block R2; MAC/step = nnz(W)+2N+overhead(adaptive 4, gate 1)+update_rate*2N^2; mean_R. Paired deltas per (seed,bench,class), row CI and seed-clustered note.

## Seeds
Calibration 1901-1910. Test 2001-2040 (40 fresh paired, unused PF-J3..J9/Dove fresh 2801-2840/Claude control) run once. Bug fix = new labelled run.

## ONE primary outcome (pre-registered)
Floor1 is a real improvement, not just stronger slope: survives only if ALL:
floor1 > slope pooled stress (B3+B5) AND floor1 > plain adaptive pooled stress AND floor1 > slope equal-block stress AND floor1-fixed pooled stationary (B1+B2) >= -0.01 AND floor1-fixed stress > 0 in EACH class AND mean_R floor1 stress > 1.05 AND no falsifier triggers.

## Falsifiers
- R1 floor1 <= slope pooled stress -> s_ref normalization adds nothing beyond slope; Dove floor decomposition was seed/post-hoc scoped.
- R2 floor1 <= plain adaptive pooled stress -> floor fix does not beat clean ceiling variant.
- R3 floor1 <= slope equal-block stress -> equal-block advantage was weighting artefact.
- R4 floor1-fixed stationary < -0.01 -> stationary cost.
- R5 either class floor1-fixed stress <= 0 -> not cross-class.
- R6 floor1-fixed B4 < -0.05 -> heavy-tail fragile.
- R7 floor1 <= selective_bare+0.005 pooled stress -> redundant vs selective niche at ~3x compute.
- R8 mean_R floor1 stress <= 1.05 -> adaptation not engaged, void.
- R9 floor1 <= plain adaptive post-shock recovery (B3+B5 block4) -> recovery claim fails.

## Order
1 Jessica approved. 2 PROTOCOL separate local git commit before test seeds (hash in README; push only on her yes). 3 Calibration freeze. 4 Test once. 5 Results to Jessica first; Dove audit before Gemini; Claude morning, Ananta night.

## Not claimed
Consciousness, proof, universal law, chip performance. Toy substrate, 1D streams, delay memory, MAC proxy not joules.
