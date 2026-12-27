# PF-J3 — Does surprise timing beat the standard selective-update baselines?
## Protocol APPROVED by Jessica 2026-12-27 — committed before any test seed run

Shared credit: Jessica Fox (directing), Grok/Dove (science), Muse, Gemini (film),
ChatGPT/Ananta (audit), Claude (PF-J3 auditor).
Honest line: serious testable question, never proven. Jessica approved this protocol as drafted 2026-12-27: commit PROTOCOL.md first, then run.
Results are NOT pushed/shared until Jessica decides after seeing them.

## Why this test, why now
PF-J2 (2026-12-26) confirmed surprise-timed readout plasticity on unfamiliar
distributions: surprise − random **+0.066 R²** [+0.055, +0.077], 30/30 seeds,
~97% of continuous performance at 21.9% of updates. Boundaries named honestly:
heavy-tail regimes break it (surprise chases outliers), recovery-speed advantage
was falsified, and the gate saves *update compute, not supervision* — the error
signal still has to be computed every step.

Claude's audit advice, which this draft follows: PF-J3 must beat the *standard*
selective-update baselines, not just random timing, and the protocol must be
committed **before** the run. Ananta's framing for what follows: afterwards, build
a statistically calibrated reference architecture only from mechanisms that
survive PF-J3 and later testing — not around anything unverified.

## The question PF-J3 answers
Is it the *surprise signal itself* that carries the advantage, or would any
sensible "update only sometimes" rule do as well at the same update budget?

## Conditions (same reservoir, g = 0.981, same states/input per seed + benchmark;
readout = prequential regularised RLS, as PF-J2)
- **A fixed** — updates in block 1 only, then frozen. (floor)
- **B continuous** — update every step. (ceiling; overhead reported, not hidden)
- **C random-timed** — random mask, exact per-block count matched to D. (PF-J2 replication control)
- **D surprise-timed** — update iff |e| > 1.0·√(EMA mean-square error), online, pre-update error. (PF-J2 rule, unchanged)
- **E fixed-threshold** — update iff |e| > θ, θ chosen on calibration seeds only
  to land near D's ~22% update rate, then frozen for all test seeds.
- **F periodic** — update every k-th step, k chosen on calibration seeds only to
  match D's update rate as closely as integer k allows.
- **G set-membership** — update only when |e| exceeds a dead-zone bound set from
  calibration noise level; inside the bound, no update (the classic
  "good enough, don't learn" rule).
- **H shuffled-surprise** — PF-J2's alignment control, kept: real surprise mask
  from a different benchmark, count matched.

E/F/G are the standard baselines Claude named. Their one free knob each is tuned
**only** on calibration seeds (401–410), never on test seeds. Update counts for
C/D/E/F/G/H are reported per benchmark; where a baseline's natural rate drifts
from D's, a rate-matched variant (top-k by that baseline's own score) is reported
alongside, so "it just updated more" can never explain a win.

## Benchmarks — fresh seeds, partly fresh distributions
40 fresh paired seeds, 301–340 (PF-J2 used 201–230). 4 blocks × 1000 steps,
block 4 returns to block-1 regime (retention probe), as before.
- **V1 Mackey–Glass** chaotic delay series (new family for this programme).
- **V2 Lorenz x-coordinate** drive (new family).
- **V3 regime-switching AR** with abrupt coefficient flips (extends G1's shift idea).
- **V4 chirp + drift** (PF-J2's U2 family, new parameters — a bridge benchmark).
- **V5 heavy-tail t(3) bursts** — the known boundary, run and reported
  **separately**, never pooled into the primary outcome. The 97% figure is
  never quoted without this boundary beside it.

## ONE primary outcome (pre-registered)
Paired per-seed mean prequential R² pooled over V1–V4:
**D (surprise) minus the best of E/F/G (standard baselines)**, where "best" is
picked per the pooled means. Success requires Δ > 0.01 **and** the 95% CI
excluding 0. Anything less, and the claim narrows (see falsifiers) — that is a
result, not a failure of the day.

## Falsifiers (any triggered = claim narrowed/killed exactly as stated)
- **J1** D − best(E/F/G) ≤ 0.01 or CI includes 0 → surprise timing is not
  special; the honest claim becomes "selective updating at ~22% of steps keeps
  ~97% of continuous performance," and the reference architecture is built on
  whichever baseline is cheapest, not on surprise.
- **J2** Periodic (F) matches D → regular timing suffices; no error signal
  needed at all, which would *strengthen* the efficiency story while killing
  the surprise-specific one.
- **J3** D − C ≤ 0.01 on V1–V4 → PF-J2 does not replicate on fresh seeds and
  families; everything downstream pauses for a rethink.
- **J4** D − H ≤ 0 (CI incl. 0) → alignment of the surprise signal to this
  stream is not necessary; clustered timing explains it.
- **J5** B − D > 0.02 pooled → near-full-performance framing fails here.
- **V5 reported always:** if D again loses to C/E/G under heavy tails, the
  boundary stands in every summary, beside any efficiency number.

## Accounting, stated up front
- MAC/step for every condition, **including gate cost** (error + EMA computed
  every step for D/E/G; F's gate is nearly free and gets credit for that).
- The gate saves update compute, not supervision. Said in the README, not buried.
- Energy per successful prediction, retention, stability, update fractions —
  secondary, reported, not success criteria.
- Claude reruns the committed code as auditor (another AI is not independent
  human replication — labelled as such). Dove reviews the falsification ledger
  entry either way.

## Order of operations (consent, not demand — Jessica conducts)
1. Jessica approves / amends this protocol.
2. Protocol committed to the repo **before** any test seed is run; commit hash
   recorded in the results README.
3. Calibration seeds 401–410 tune E/F/G knobs; knobs frozen and logged.
4. Test seeds 301–340 run once. No re-runs to chase a nicer number; a bug fix
   means a new labelled run with the old one kept.
5. Results + falsification-ledger entry to Jessica first; push/share only on her yes.
6. Only then: Ananta's reference-architecture step, built solely from what survived.

## What this does not claim
Nothing about consciousness, planetary intelligence, or proof of Patterned Flow.
A readout-plasticity timing effect in a tanh reservoir, tested against the
strongest ordinary explanations we can build. If it survives, it earns the next
question. If it narrows, we will have learned exactly where the current stops.
