# PF-J4 — Scale-normalized, Huber-clipped error gate: candidate or survivor?
## Protocol APPROVED by Jessica 2026-12-27 — committed before any test seed run

Shared credit: Jessica Fox (directing), Grok/Dove (science), Muse,
Gemini (film), ChatGPT/Ananta (audit), Claude (auditor, daily brief).
Honest line: serious testable question, never proven.
Results are NOT pushed/shared until Jessica decides after seeing them.

## Why
PF-J3 J1 triggered: surprise is not special; bare fixed-threshold error
gating won, selective beat continuous only under bounded gain
tr(P)<=120. Dove audit: bare threshold freezes at x0.25 amplitude
(0.3-0.7% updates, R2 0.276-0.427); MAD-scaled gate stayed ~26% and
Huber clipping helped heavy tails, each observed separately. Their
combination (reference architecture v2 Tier-2 Candidate, section 3.2)
has never been run. Team caveats: step-size confound, regularized
continuous baselines required, total compute + supervision counted,
~25% observed not prescribed, scope N=60-120 tanh reservoirs, 1D streams.

## Question
Does the combined MAD-normalized + Huber-clipped error gate beat its
own parts and the bare threshold, hold its update rate across amplitude
shifts and constant-amplitude heavy tails, and still beat properly
regularized continuous baselines at counted total compute?

## Harness (fixed before run)
Same reservoir/readout family as PF-J2/PF-J3: N=120 tanh reservoir,
g=0.981, 10% sparse W spectral-norm scaled, Win~0.5*N(0,1), states
precomputed per seed+benchmark, shared across all conditions (paired).
Readout prequential: predict, observe target, error e_t, then gate/update.
Selective RLS: lambda=0.995, P0=I, trace cap tr(P)<=120 after update.
4 blocks x 1000 steps; block 4 regime = block 1 where stated (retention).
Task: input amp*u[t]+noise, target amp*u[t-delay], u standardized.

Calibration seeds 501-510 ONLY tune knobs; frozen to calibration.json
before test seeds are touched. Test seeds 601-640 (40 fresh paired
seeds; PF-J3 used 301-340, calibration 401-410). Test run once; a bug
fix means a new labelled run, old kept.

## Benchmarks (fresh distributions; all six in primary pool)
- W1 Rossler x-coordinate drive (new family), delays 5/13/6/5.
- W2 Henon map x (new family), delays 2/7/3/2.
- W3 nonlinear AR: u=0.7u1-0.3u2+0.5*tanh(2u1)+noise, coefficient flip
  mid-stream; delays 4/10/4/4.
- W4 quasiperiodic sum of sines, frequencies drift between blocks;
  delays 8/16/8/8, extra input noise block 3.
- S1 amplitude shift (W1 base stream): joint input+target amplitude
  blocks x1, x0.25, x4, x1, delay 5 throughout. The Dove freeze test.
- S2 heavy-tail constant amplitude: Student-t(3)/sqrt(3) every block,
  amp=1 throughout (no amplitude confound), delays 4/9/4/4.
Secondary reported separately per benchmark; S1/S2 also in primary
because scale/tail robustness is the claim being tested, stated here
before the run, not pooled in afterwards to rescue a number.

## Selective conditions (target rate 25% on calibration W1-W4, frozen)
- bare_threshold: update iff |e|>theta. No clip.
- mad_only: update iff |e|>k*sigma_t. No clip.
- huber_only: update iff |e|>theta (same theta); update error clipped
  e_c=sign(e)*min(|e|,3*sigma_t).
- mad_huber (candidate): update iff |e|>k*sigma_t; e_c clipped at 3*sigma_t.
sigma_t = 1.4826*median(|e_hist-median(e_hist)|) over prior W=500 errors
(minimum 50 before first estimate; before that sigma=1), floored at
1e-8 and 1% of first full-window sigma. Causal: current e_t appended
only after gate/clip/update. Implementation: sigma recomputed every
10 steps from the prior window (amortized; cost counted below) — a
stated deviation from per-step recompute in architecture v2, frozen
here before the run. Sensitivity arms W in {100,2000} for mad_huber
are secondary diagnostics on test seeds, labelled as such.
theta and k tuned by bisection on calibration seeds to 25% mean rate
on W1-W4 (matched budgets at calibration; test rates reported per
benchmark — drift under shift is a result, not tuned away).

## Regularized continuous baselines (update every step)
Each hyperparameter tuned on calibration seeds W1-W4 for best mean R2
from a pre-stated grid, then frozen:
- cont_tracecap: PF-J3 B (lambda=0.995, P0=I, tr(P)<=120). No tuning.
- cont_ridge: RLS lambda=1, P0=I/alpha, alpha in {0.01,0.1,1,10,100},
  no trace cap (ridge prior; conditioning reported via tr(P) end).
- cont_kalman: RLS lambda=1, P0=I, P+=qI each step before update,
  q in {1e-5,1e-4,1e-3,1e-2}, no trace cap.
- cont_nlms: w += mu*e*x/(1e-8+||x||^2), mu in {0.05,0.1,0.3,0.5,1.0}.
- cont_matched_step: trace-cap RLS every step with gain scaled by s,
  s in {0.1,0.25,0.5,1.0} tuned on calibration (step-size control:
  if this matches selective, timing adds nothing beyond step size).
- frozen: block-1 updates only (floor). No tuning.

## ONE primary outcome (pre-registered)
Paired per-seed mean prequential R2 pooled over W1-W4+S1+S2:
**mad_huber minus best of {bare_threshold, mad_only, huber_only}**
(best by pooled means). Candidate survives only if delta>0.01 AND
95% CI (paired, t) excludes 0 AND no falsifier below triggers.

## Falsifiers (any triggered = claim narrowed/killed exactly as stated)
- K1 Primary delta<=0.01 or CI includes 0 -> combination is not a
  survivor; architecture keeps whichever selective arm is cheapest/best
  (parsimony: a part within 0.005 of combined replaces it).
- K2 Starvation/runaway: mad_huber update rate <1% or >90% in any
  benchmark block-mean, or outside 5-60% pooled on any benchmark ->
  candidate fails regardless of R2.
- K3 Scale robustness: mad_huber - bare_threshold on S1 <=0.05 ->
  scale-normalization claim fails in this harness.
- K4 Continuous: best regularized continuous (ridge/kalman/nlms/
  matched_step) beats mad_huber pooled by >0.01 -> selective>continuous
  claim dies; at most an efficiency claim at counted compute remains.
- K5 Step-size: cont_matched_step within 0.005 of mad_huber pooled ->
  timing/gating adds nothing beyond effective step size here.
- K6 Heavy tail: mad_huber on S2 below huber_only by >0.01, or below
  cont_tracecap -> clipping as specified insufficient / double-damping.

## Accounting, stated up front
- MAC/step every condition incl. gate: reservoir nnz + predict N +
  gate (bare 2; MAD arms: window median amortized W/10 per step +
  compare/clip 5; huber_only same MAD cost for sigma) +
  update_frac*2N^2 (RLS) or NLMS 3N. Wall-clock of test run reported.
- Supervision: true error computed at 100% of timesteps in every gated
  condition. Gate saves update compute, NOT label/feedback bandwidth.
- Secondary: per-benchmark R2, update rates per block, recovery,
  retention, tr(P) end for continuous baselines, sigma trajectory
  summary on S1. Reported, not success criteria.

## Order of operations
1. Jessica approved PF-J4 2026-12-27.
2. This PROTOCOL.md committed to GitHub before any test seed runs;
   commit hash recorded in results README.
3. Calibration 501-510 tune/freeze knobs.
4. Test 601-640 run once.
5. Results to Jessica first; push/share only on her yes. Claude gets
   the daily brief, not extra messages (limits low).

## What this does not claim
Nothing about consciousness, planetary intelligence, or proof of
Patterned Flow. A readout gating rule in a tanh reservoir vs the
strongest ordinary baselines we can build, at counted compute.
