# PF-J6 — Gated Kalman: accuracy of Kalman at selective compute?
## Protocol APPROVED by Jessica 2026-12-27 — committed before any test seed run

Shared credit: Jessica Fox (directing), Grok/Dove (science, audit first),
Muse, Gemini, ChatGPT/Ananta (audit), Claude (auditor, daily brief).
Team protocol: Dove audit before briefing Gemini; Claude once per day.
Honest line: serious testable question, never proven.
Results NOT pushed/shared until Jessica decides after seeing them.

## Why
PF-J4: Kalman-RLS accuracy ceiling (0.862), NLMS efficiency in tanh only.
PF-J5: on linear SSM selective_bare reached 96.7% of Kalman R2 at 19.3%
of its compute (Gemini recomputation); Dove found gated Kalman ~0.490 at
~15% writes vs Kalman 0.507. Ananta proposed gated Kalman as the hardware
candidate. PF-J6 tests that candidate directly, in both surviving classes,
under amplitude drift and heavy tails (the known selective failure modes).

## Substrates (both, frozen)
N=80, W 10% sparse scaled to spectral radius 1 (radius, not norm —
PF-J5 wording corrected), Win ~ 0.5*N(0,1), washout 200, T=4000
(4 blocks x 1000), prequential R2 pooled over T.
- tanh: x_t = tanh(0.981*W x_{t-1} + Win*u_t)
- linear_ssm: x_t = 0.5*x_{t-1} + 0.5*(1.0*W x_{t-1} + Win*u_t),
  states clipped +-10 as numerical guard, clip fraction reported.

## Benchmarks (input u, target delayed u, per-block regimes)
- B1_white_delay: white noise; delays [5,13,6,5], amp 1.
- B2_ar2_delay: AR(2) drive (1.2,-0.6, normalised); delays [5,13,6,5].
- B3_amplitude_drift (stress, untuned): white; delay 5; amps [1,0.25,4,1]
  applied to input and target.
- B4_heavytail (stress, untuned): Student-t(3)/sqrt(3), constant amp;
  delays [4,9,4,4].
Calibration tuning uses B1+B2 only; B3/B4 are robustness tests, never tuned on.

## Arms (readout learners, paired same states/targets)
- cont_kalman: RLS P0=I, each step P += q*I then Kalman update, lambda=1.
- gated_kalman (candidate): update iff |e| > theta_gk. On an update step
  after a gap of k skipped steps, P += q*(k+1)*I (process noise accumulates
  over skipped steps), then Kalman update. Skipped steps do no covariance
  work at all — that is the claimed saving.
- selective_bare: trace-cap RLS lambda=0.995, tr(P)<=80, update iff
  |e| > theta_sel (PF-J5 arm).
- cont_nlms: w += mu*e*x/(1e-8+x.x) every step.
Supervision: true error computed every step in gated arms; the gate saves
update compute, not labels/feedback bandwidth. Stated beside every number.

## Calibration (seeds 901-910, B1+B2 only, per class, then frozen)
mu in {0.1,0.3,0.5,1.0} and q in {1e-4,1e-3,1e-2} by best mean R2;
theta_gk and theta_sel by bisection to ~25% update rate. Per-class knobs
(PF-J5 pooled-mu weakness corrected). Frozen to calibration.json.

## Compute accounting
MAC/step = substrate nnz(W) + N (input) + N (prediction) + 1 (gate, gated
arms) + update_rate * update_MAC, update_MAC = 2*N^2 (Kalman/gated/
selective covariance update) or 3*N (NLMS). Reported per arm/class/bench
beside R2 and update rate; block update rates reported for B3.

## Seeds
Calibration 901-910. Test 1001-1040 (40 fresh paired seeds) run once.
Bug fix = new labelled run, old kept.

## ONE primary outcome (pre-registered)
Non-inferiority at a fraction of compute: paired per-(seed,class,bench)
delta = R2(gated_kalman) - R2(cont_kalman), pooled all benches/classes.
Candidate survives only if ALL hold: mean delta >= -0.02, gated MAC/step
<= 40% of cont_kalman MAC/step, gated update rate <= 40%, and no
falsifier triggers.

## Falsifiers
- M1 mean delta < -0.02 -> gated Kalman is not accuracy-preserving.
- M2 MAC ratio > 0.40 or update rate > 0.40 -> no efficiency case.
- M3 gated_kalman <= selective_bare + 0.005 pooled -> candidate redundant
  with the existing selective niche; no new architecture layer.
- M4 B3 amplitude: delta < -0.05, or gated block update rate outside
  [2%,80%] in a drift block -> not amplitude-robust (bare-threshold freeze/
  flood, PF-J3/J4 failure mode).
- M5 B4 heavy tail: delta < -0.05 -> not heavy-tail-robust.
- M6 either class mean delta < -0.02 -> claim scoped to the other class.

## Order
1. Jessica approved 2026-12-27. 2. PROTOCOL committed to GitHub before
test seeds; hash in README. 3. Calibration freeze. 4. Test once.
5. Results to Jessica first; push/share only on her yes, Dove audit
before Gemini, Claude daily brief only.

## Not claimed
Consciousness, proof of Patterned Flow, universal law, chip performance.
Two toy substrates, 1D streams, delay memory, MAC proxy not joules.
