# PF-J7 — Adaptive-noise Kalman under amplitude drift / noise stress
## Protocol APPROVED by Jessica 2026-12-27 ("Proceed") — committed before any test seed run

Shared credit: Jessica Fox (directing), Grok/Dove (science, audit first),
Muse, Gemini, ChatGPT/Ananta (proposed PF-J7), Claude (auditor, daily brief).
Team protocol: Dove audit before briefing Gemini; Claude once per day.
Honest line: serious testable question, never proven.
Results NOT pushed/shared until Jessica decides after seeing them.

## Why
PF-J6: gated Kalman falsified (-0.050 vs continuous). Gemini: fixed-Q/R
continuous Kalman itself collapsed on B3 amplitude drift (0.228 vs
selective_bare 0.338) — selective freezing protected it. Gemini proposed
adaptive/estimated observation noise R; Ananta specified PF-J7:
fixed vs adaptive-noise Kalman vs selective vs continuous, stationary vs
controlled amplitude drift plus separate noise stress, preregistered,
independent seeds, equal tuning, compute/memory separate, paired seed-level.
Falsified if improvement vanishes on independent seeds, needs privileged
tuning, or trades off stationary performance. This protocol implements that.

## Substrates (both, frozen, as PF-J6)
N=80, W 10% sparse scaled to spectral radius 1, Win ~ 0.5*N(0,1),
washout 200, T=4000 (4 blocks x 1000), prequential R2 pooled over T.
- tanh: x_t = tanh(0.981*W x_{t-1} + Win*u_t)
- linear_ssm: x_t = 0.5*x_{t-1} + 0.5*(1.0*W x_{t-1} + Win*u_t),
  states clipped +-10 as numerical guard, clip fraction reported.

## Benchmarks (input u, target delayed u, per-block regimes)
- B1_white_delay (stationary): white; delays [5,13,6,5], amp 1.
- B2_ar2_delay (stationary): AR(2) drive (1.2,-0.6, normalised); delays [5,13,6,5].
- B3_amplitude_drift (stress, untuned): white; delay 5; amps [1,0.25,4,1]
  applied to input and target (signal amplitude varied alone).
- B4_heavytail (stress, untuned): Student-t(3)/sqrt(3); delays [4,9,4,4].
- B5_obsnoise_stress (stress, untuned): white; delay 5; amp 1; observed
  target = true target + N(0,sigma^2), sigma per block [0,0.5,2,0]
  (observation-noise variance varied alone, signal amplitude fixed).
  Learner and scoring both use the observed target (prequential, as deployed).
Calibration tuning uses B1+B2 only; B3/B4/B5 are robustness tests, never
tuned on (no privileged tuning on the stress regimes being claimed).

## Arms (readout learners, paired same states/targets)
- fixed_kalman: RLS P0=I, each step P += q*I, gain=Px/(1+xPx) (R=1 fixed).
- adaptive_kalman (candidate): identical state model, P0, q, observations;
  only R adapts: s_t = (1-alpha)*s_{t-1} + alpha*e_t^2 (s_0=1, updated
  BEFORE the gain using current prequential error e_t), R_t = 1 + rho*s_t,
  gain = Px/(R_t + xPx). Covariance evolves every step (no gating).
- selective_bare: trace-cap RLS lambda=0.995, tr(P)<=80, update iff
  |e| > theta_sel (PF-J5/J6 arm; gate saves update compute, not labels —
  true error computed every step).
- cont_nlms: w += mu*e*x/(1e-8+x.x) every step (continuous baseline).

## Calibration (seeds 1101-1110, B1+B2 only, per class, then frozen)
Equal-budget grids, per class: mu in {0.1,0.3,0.5,1.0}; q in
{1e-4,1e-3,1e-2} (shared by fixed and adaptive — identical model);
(alpha,rho) in {0.005,0.02,0.1} x {0,0.5,2,8} by best mean R2 on B1+B2
(rho=0 recovers fixed Kalman exactly, so adaptation must earn its place
on stationary data or be switched off by calibration itself);
theta_sel by bisection to ~25% update rate. Frozen to calibration.json.

## Compute / memory accounting (reported separately, per Ananta)
MAC/step = substrate nnz(W) + N (input) + N (prediction)
+ arm overhead (adaptive: 4 scalar MAC for EWMA+R; selective gate: 1)
+ update_rate * update_MAC, update_MAC = 2*N^2 (Kalman/selective
covariance) or 3*N (NLMS). Memory: covariance arms N^2+N floats,
NLMS N floats, adaptive +1 scalar. MAC proxy, not joules.

## Seeds
Calibration 1101-1110. Test 1201-1240 (40 fresh paired seeds, unused in
PF-J3..J6) run once. Bug fix = new labelled run, old kept.

## ONE primary outcome (pre-registered)
Stress rescue without stationary cost. Paired per-(seed,class,bench)
delta = R2(adaptive_kalman) - R2(fixed_kalman).
Candidate survives only if ALL hold: mean delta on stress benches
(B3+B5 pooled) >= +0.02, mean delta on stationary benches (B1+B2 pooled)
>= -0.01, and no falsifier triggers.

## Falsifiers
- N1 stress (B3+B5) mean delta < +0.02 -> adaptive R does not rescue
  fixed Kalman under drift/noise as claimed.
- N2 stationary (B1+B2) mean delta < -0.01 -> trades off stationary
  performance (Ananta's condition).
- N3 adaptive <= selective_bare + 0.005 pooled on B3+B5 -> redundant
  with the existing selective niche at far higher compute.
- N4 B3 alone mean delta <= 0 -> no amplitude-drift rescue specifically.
- N5 B5 alone mean delta <= 0 -> no observation-noise rescue specifically.
- N6 either class stress mean delta <= 0 -> claim scoped to other class.
- N7 B4 heavy tail mean delta < -0.05 -> not heavy-tail-robust
  (adaptation chases outliers).

## Order
1. Jessica approved 2026-12-27. 2. PROTOCOL committed to GitHub before
test seeds; hash in README. 3. Calibration freeze. 4. Test once.
5. Results to Jessica first; push/share only on her yes, Dove audit
before Gemini, Claude daily brief only.

## Not claimed
Consciousness, proof of Patterned Flow, universal law, chip performance.
Two toy substrates, 1D streams, delay memory, MAC proxy not joules.
