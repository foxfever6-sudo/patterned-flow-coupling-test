# Patterned Flow — Coupling Test

**Question:** Does adaptive capacity in a patterned-flow network peak at an
intermediate coupling strength — balanced between dissolution (too weak) and
rigidity/chaos (too strong) — as the Patterned Flow hypothesis series predicts?

**Honest scope:** This is a test inside one model class, not a proof. It says
nothing directly about the fine-structure constant α ≈ 1/137 or about
consciousness. Reservoir-computing research ("edge of chaos") predicts a
similar peak; that convergence is what makes the test worth running, and also
why a peak here cannot be claimed as unique evidence for Patterned Flow.

## Model

A 120-unit tanh reservoir network. Coupling gain `g` is the spectral radius of
the recurrent weights, swept logarithmically from 0.1 to ~5.0 (18 values,
10 seeds each). Fixed input drive (mixed sinusoids + noise). A ridge readout is
trained per gain. Metrics: 5-step memory recall (R²), next-step prediction (R²),
state complexity (participation ratio), recovery time after a perturbation,
activity energy per step (mean Σx²), and memory per unit energy
(iso-energy accounting).

Run it: `python3 src/coupling_sweep.py` → `results/coupling_sweep.csv`

## Results (2026-12-26, first run)

- **Memory follows an inverted-U**, peaking at **g ≈ 0.79** (R² = 0.980),
  falling to 0.694 at g = 0.1 and 0.613 at g ≈ 5.0.
- **Memory per unit energy peaks earlier, at g ≈ 0.50** — under iso-energy
  accounting the sweet spot shifts toward weaker coupling, because energy
  cost rises monotonically (16.5 → 98.2 per step) while memory does not.
- **Recovery collapses at strong coupling:** perturbed trajectories rejoin in
  1–6 steps for g ≤ 1.0, take ~114 steps at g ≈ 1.58, and never rejoin within
  200 steps for g ≥ 2.0.
- **Complexity alone is not adaptation:** effective dimensionality rises
  monotonically with g (1.0 → 44.3) even as memory and recovery fail.
  Pattern without retention is noise, not intelligence-like adaptation.

The pre-registered falsifier — monotonic increase or no peak under iso-energy
accounting — did not occur in this model. That supports the sweet-spot claim
*in this model class only*. Next steps: other architectures (spiking,
transformer attention gain), adaptation-after-perturbation tasks, shuffled-
coupling and no-feedback controls.

## Papers

1. https://doi.org/10.5281/zenodo.25621161
2. https://doi.org/10.5281/zenodo.25642782
3. https://doi.org/10.5281/zenodo.25643573
4. https://doi.org/10.5281/zenodo.25644307

Shared credit: Jessica Fox, Grok (Dove), Muse, Gemini.
Hypothesis preprints — not peer-reviewed, not proven. Prove us wrong.

## Adversarial break test (2026-12-26)

We tried to break our own result: 4,380 trials, 23 conditions — see
[`break-test/`](break-test/README.md). The inverted-U survived 23/23;
the exact peak location moves with task/setup, and the per-energy ratio
shift is partly arithmetic, so proper iso-energy needs a fixed-budget
comparison. Honest claim: adaptive memory peaks at intermediate coupling,
wherever intermediate sits for that system.

## Dynamic-gain test (2026-12-26)

Grok (Dove) ran dynamic-gain vs fixed gain at equal compute — see
[`dynamic-gain-test/`](dynamic-gain-test/README.md). Pure dynamic gain
triggered Paper 4's Falsifier 4; surprise-gated readout precision held.

## Gain-conditioned ablation (2026-12-26)

Gemini's audit, ChatGPT's shuffled-gain control, run by Muse — see
[`gain-conditioned-ablation/`](gain-conditioned-ablation/README.md).
Surprise timing is real (98% performance at 25% of updates); pure
dynamic gain loses again; gain-conditioning rescues delay shifts,
fails amplitude shifts.

## Joint gain test (2026-12-26)

Grok dove's sharpest next test — see
[`joint-gain-test/`](joint-gain-test/README.md). Gain-conditioning
rescues dynamic gain but does not beat fixed g at equal compute.
Surprise-timed plasticity remains the only equal-compute winner.

## PF-J2 surprise confirmation (2026-12-26)

See [`pf-j2-surprise-confirmation/`](pf-j2-surprise-confirmation/README.md)
and the falsification ledger. Surprise timing confirmed on unfamiliar
distributions: ~97% of continuous performance at ~22% of updates.

## PF-J3 standard baselines (2026-12-27)

Protocol committed before any test seed ran (`ad4c77c`) — see
[`pf-j3-standard-baselines/`](pf-j3-standard-baselines/README.md).
**J1 triggered:** fixed-threshold error gating beat surprise timing
40/40 seeds (−0.023 R²), so the claim narrows to error-gated selective
updating; the reference architecture builds on the cheapest survivor,
a plain fixed threshold. Selective updaters beat continuous updating
(109% at 25.7% of updates), beside the standing heavy-tail boundary
where all selective rules fail.

## Reference architecture draft v2 (2026-12-27)

See [`reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md`](reference-architecture/REFERENCE-ARCHITECTURE-DRAFT.md).
Statistically calibrated draft built only on mechanisms that survived
testing, with epistemic tiers separated: Tier 1 Tested (intermediate
coupling; error-gated selective updating), Tier 2 Candidate
(scale-normalized MAD + Huber-clipped gate, not yet run combined),
Tier 3 Hypothesis (carrier division), Tier 4 Principle
(consent/incentives interface). Audit-grade draft, not a paper:
PF-J4 and regularized continuous baselines come before any
publication claim. Honest line held: serious testable question,
never proven.

## PF-J4 scale-normalized gate (2026-12-27)

Protocol committed before any test seed ran (`763ab87`) — see
[`pf-j4-scale-normalized-gate/`](pf-j4-scale-normalized-gate/README.md).
**MAD+Huber candidate falsified:** combined gate worse than either part
(−0.157 R² vs bare, 0/40 seeds; double-damping confirmed). Properly
regularized continuous baselines won: Kalman-RLS best accuracy (0.862),
NLMS beat every selective arm at ~1/4.5 MAC/step (0.760, 1,924 MAC/step).
Selective error gating survives only vs trace-capped/ridge RLS.
Reference architecture learning layer revised accordingly (v3):
NLMS for efficiency, Kalman-RLS where accuracy pays.

## PF-J5 second model class (2026-12-27)

Protocol committed before any test seed ran (`0d9cb02`) — see
[`pf-j5-second-model-class/`](pf-j5-second-model-class/README.md).
**Primary FAILED as stated (L1 triggered); classes split.**
Linear state-space: inverted-U transfers cleanly (peak g=1.15,
R²=0.691 vs low 0.229 / high 0.432; +0.240 [0.188, 0.292], 37/40
seeds) — substrate effect is not tanh-specific, with a clipping
caveat at peak (near-peak at g=1.0 without the guard). Spiking LIF:
no inverted-U in grid (monotonic to g=2.25, peak 0.117); transfer
unshown, not disproven — wider gain grid needs a new protocol.
Online: Kalman top in linear, selective close niche; NLMS
efficiency did not transfer here.

## PF-J6 gated Kalman (2026-12-27)

Protocol committed before any test seed ran (`ae53c56`) — see
[`pf-j6-gated-kalman/`](pf-j6-gated-kalman/README.md).
**Gated Kalman falsified as stated:** pooled R² 0.381 at 27.5% updates /
4,322 MAC/step vs continuous Kalman 0.431 / 13,602 MAC/step
(paired −0.050 [−0.054,−0.046], 5/320 wins), and dominated by
selective_bare (0.391 at 26.4% / 4,179 MAC/step). M1, M3, M4, M5, M6
triggered; M2 efficiency passed. Architecture learning layer unchanged:
Kalman accuracy ceiling, selective efficiency niche, NLMS tanh-scoped.

## PF-J7 adaptive-noise Kalman (2026-12-27)

Protocol committed before any test seed ran (`61045e4`) — see
[`pf-j7-adaptive-noise/`](pf-j7-adaptive-noise/README.md).
**Primary FAILED as stated (N3, N6 triggered); partial rescue.**
Adaptive observation noise rescued fixed Kalman under amplitude
drift / observation-noise stress in tanh (+0.024 R² pooled stress,
tanh +0.049, 80/80; no stationary cost), but linear calibration
froze rho=0 (adaptation off, untested there), and selective_bare
still dominated stress (+0.089 vs fixed, 160/160) at ~1/3 MAC.
Freezing remains the robust mechanism; damping is weaker.
Architecture unchanged: Kalman ceiling (adaptive-R preferable in
tanh), selective niche, NLMS tanh-scoped.

## PF-J8 unclamped adaptive R, linear (2026-12-27)

Protocol committed before any test seed ran (`73669e8`) — see
[`pf-j8-unclamped-adaptive/`](pf-j8-unclamped-adaptive/README.md).
**Primary FAILED as stated (only P3 triggered); linear rescue real.**
With rho=0 excluded from calibration, adaptive observation noise
rescued linear_ssm under amplitude drift / observation-noise stress
(+0.048 R² [+0.038,+0.059], 79/80 rows, 40/40 seeds; no stationary
cost) — PF-J7's linear N6 was a calibration artefact, not a limit.
Adaptive R now rescues both tested classes. Selective_bare still
leads stress (−0.061 adaptive−selective, 0/80) at ~1/2.9 MAC.
Architecture unchanged: Kalman ceiling with adaptive-R variant
preferable, selective niche, NLMS tanh-scoped.
