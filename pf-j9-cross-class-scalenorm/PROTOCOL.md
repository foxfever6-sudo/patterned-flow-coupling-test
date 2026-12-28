# PF-J9 — Cross-class scale-normalized adaptive R (tanh + linear_ssm, B1-B5)
## Protocol APPROVED by Jessica 2026-12-28 ("Run PF-J9 cross-class scale-normalized, Muse") — committed locally before any test seed run; NOT pushed/shared without Jessica's yes

Shared credit: Jessica Fox (directing), Grok/Dove (science, audit first),
Muse, Gemini (proposed scale-normalize candidate, PF-J8 audit),
ChatGPT/Ananta, Claude (auditor; trace-cap control 2026-12-28).
Team protocol: Dove audit before briefing Gemini; Claude once per day.
Honest line: serious testable question, never proven.

## Why
PF-J8 (linear only): adaptive_scalenorm pooled 0.370 > adaptive 0.359 >
selective 0.355 > fixed 0.334; scalenorm +0.068 vs fixed on stress
(secondary/exploratory), still -0.042 vs selective on stress. Gemini:
scalenorm candidate accuracy-ceiling baseline pending tanh; tightest
next = cross-class scalenorm vs fixed vs selective, tanh+linear, B1-B5,
fresh seeds, per-block R2. Claude control (post-hoc, PF-J7/J8 seeds):
selective_bare LOSES to its own ungated continuous control under stress
(tanh -0.029, linear -0.011, 0/40) but WINS stationary (+0.035/+0.088,
40/40) — so "selective leads stress" held only vs adaptive variants,
not vs continuous updating. PF-J9 includes that continuous control
preregistered on fresh seeds.

## Substrate (frozen as PF-J6/J7/J8)
N=80, W 10% sparse scaled to spectral radius 1, Win ~ 0.5*N(0,1),
washout 200, T=4000 (4 blocks x 1000), prequential R2 pooled over T,
plus per-block R2 (each block vs its own block target mean).
tanh: x=tanh(0.981*W x + Win*u). linear_ssm: x=0.5x+0.5*(W x+Win*u),
clip +-10 guard, clip fraction reported.

## Benchmarks (as PF-J7/J8; calibration B1+B2 only, stress untuned)
B1 white delays[5,13,6,5]; B2 AR2 delays[5,13,6,5];
B3 amplitude amps[1,0.25,4,1] delay5; B4 Student-t3 delays[4,9,4,4];
B5 obs-noise sigma[0,0.5,2,0] delay5. Stream RNG base 310000 (fresh).

## Arms (paired same states/targets, both classes)
- fixed_kalman: RLS P0=I, P+=qI, gain=Px/(1+xPx).
- adaptive_kalman: R=1+rho*s, s=EWMA(e^2) alpha, rho grid excludes 0.
- adaptive_scalenorm (candidate): R=max(1e-3, s/s_ref), s_ref frozen
  from calibration final-block EWMA s on B1+B2 at frozen alpha.
- selective_bare: trace-cap RLS lambda=0.995, tr(P)<=80, |e|>theta_sel.
- continuous_control: identical selective_bare rule ungated (theta=-1,
  update every step) — Claude's control, preregistered here.

## Calibration (seeds 1701-1710 fresh, B1+B2 only, per class, frozen)
q in {1e-4,1e-3,1e-2} by fixed mean R2 (shared Kalman arms).
(alpha,rho) in {0.005,0.02,0.1}x{0.5,2,8} by adaptive mean R2.
s_ref at frozen alpha. theta_sel bisection to ~25% update rate.
No stress bench tuned on.

## Compute/memory (MAC proxy not joules)
MAC/step = nnz(W)+2N+overhead(adaptive 4, selective/cont gate 1)
+ update_rate*2N^2. Memory N^2+N (+1 adaptive scalar).

## Seeds
Calibration 1701-1710. Test 1801-1840 (40 fresh paired seeds, unused
PF-J3..J8/Dove reruns/Claude control) run once. Bug fix=new labelled run.

## ONE primary outcome (pre-registered)
Scale-normalized adaptive is a cross-class ceiling candidate:
Delta = R2(scalenorm)-R2(fixed), paired per (seed,bench,class).
Survives only if ALL: pooled mean delta B3+B5 >= +0.02; pooled mean
delta B1+B2 >= -0.01; stress delta > 0 in EACH class separately;
mean_R scalenorm B3+B5 differs from 1 (adaptation engaged: >1.05 or
<0.95 pooled); no falsifier triggers.

## Falsifiers
- Q1 pooled B3+B5 delta < +0.02 -> scalenorm rescue does not replicate
  cross-class at bar; PF-J8 result was class/seed-scoped.
- Q2 pooled B1+B2 delta < -0.01 -> stationary cost.
- Q3 either class stress delta <= 0 -> not cross-class.
- Q4 scalenorm <= selective_bare+0.005 pooled B3+B5 -> redundant with
  selective niche at ~3x compute (architecture unchanged on that axis).
- Q5 scalenorm <= adaptive_kalman pooled B3+B5 -> scale-normalization
  adds nothing over plain adaptive R.
- Q6 B4 delta < -0.05 -> heavy-tail fragile.
- Q7 selective_bare >= continuous_control pooled B3+B5 -> Claude
  control result does not replicate (selective stress claim reopens);
  conversely selective<continuous stress AND selective>continuous
  stationary replicates Claude narrowing.
- Q8 mean_R scalenorm B3+B5 within [0.95,1.05] -> adaptation not
  engaged; test void as rescue test.

## Order
1 Jessica approved. 2 PROTOCOL local git commit before test seeds
(hash in README; push only on her yes). 3 Calibration freeze.
4 Test once. 5 Results to Jessica first; Dove audit before Gemini.

## Not claimed
Consciousness, proof, universal law, chip performance. Toy substrate,
1D streams, delay memory, MAC proxy not joules.
