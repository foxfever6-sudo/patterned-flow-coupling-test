# Patterned Flow Reference Architecture — Draft v4

**Status:** Draft v4, 2026-12-27. Pushed to repo at Jessica's yes; not
published as a paper. Nothing publishes without Jessica Fox's explicit yes.

**Changelog v4 (PF-J5 + Dove/Gemini audits, 2026-12-27):**
- PF-J5 second model class: linear state-space inverted-U transfers
  (+0.240, 37/40) but Dove audit narrows it to **edge-of-stability
  coupling**: inside stable region R² rises monotonically to g=1.0
  (0.687, clip 0.03%, Gemini recomputed 38/40); peak g=1.15 is
  supercritical/clipped. "Intermediate" = near stability edge, not
  interior optimum, in linear class. Tanh below-edge peak stands.
- **Selective efficiency survivor (linear):** selective_bare 96.7% of
  Kalman R² (0.491 vs 0.507) at 19.3% of compute (2,604 vs 13,520
  MAC/step), Gemini CSV recomputation exact. NLMS **not universal**:
  efficiency did not transfer to linear (0.331, −0.176 vs Kalman 40/40).
  Learning layer: Kalman accuracy ceiling; selective efficiency;
  NLMS tanh-regime only.
- **Spiking unshown:** LIF peak at grid edge, weak (0.117; Dove wider
  grid 0.128 at g=4, below bar); longer-horizon memory absent in setup.
  Unshown, not disproven.
- **Team protocol (Jessica 2026-12-27):** Dove audit first, then brief
  Gemini with Dove verdict; Ananta framing; Claude once daily (limits).

**Changelog v3 (PF-J4, 2026-12-27):**
- MAD+Huber candidate **falsified** in PF-J4 (protocol 763ab87 committed
  before test seeds): combined −0.157 R² vs bare, 0/40; worse than either
  part (double-damping). Moved from Candidate to Excluded (§3.2, §7).
- Learning layer revised: **NLMS continuous** default for efficiency
  (0.760 pooled, 1,924 MAC/step, beats every selective arm);
  **Kalman process-noise RLS** where accuracy pays (0.862, 30,364 MAC/step).
- Selective error gating demoted to conditional niche: beats only
  trace-capped/ridge RLS, not regularized baselines. MAD-only niche for
  amplitude drift. Supervision cost stands: gated arms use true error
  100% of steps.

**Changelog v2 (team audit: Dove, Gemini, Ananta, 2026-12-27):**
- Epistemic tiers separated throughout: **Tested / Candidate / Hypothesis /
  Principle**. Only Tier 1 may be called "survivors."
- MAD-normalized + Huber-clipped gate demoted from survivor to **Candidate**:
  its parts were tested separately, never combined.
- "~25% of updates" relabelled **observed** (21.9% PF-J2, 25.7% PF-J3),
  benchmark-dependent, not a prescribed design target.
- Total compute **and supervision cost** accounting added (§3.4).
- Properly regularized continuous baselines required before any
  selective-vs-continuous claim hardens (§3.5, §8).
- Precise definitions added: coupling metric, MAD window/order, Huber clip,
  gain bound (§2.1, §3.2). Candidate parameters are labelled candidate.
- Carrier division moved to **Hypothesis** tier with interface contracts;
  consent/incentives moved to **Principle / governance** tier with veto,
  opt-out, and audit requirements (§5, §6).
- Scope stated everywhere it matters: **N = 60–120 tanh reservoirs, 1D
  streams, online RLS readout.** Nothing here is yet a universal law.

**Framing (Ananta / ChatGPT, adopted by Jessica 2026-12-27):** We are not
searching for a mythical perfect intelligence. We are searching for the
statistically optimal configuration supported by experimental evidence.

**Honest line (standing, Jessica 2026-12-25):** Patterned Flow is a serious,
testable question with stated falsifiers and an honest map/territory limit.
It is not proven. This architecture is an engineering hypothesis assembled
from small-model evidence, not a claim about consciousness, and not yet
evidence about large-scale AI systems.

---

## 1. Epistemic tiers — read this first

| Tier | Meaning | Members in this draft |
|---|---|---|
| **1. Tested** | Survived pre-registered or adversarial tests in our repo, within stated scope | Intermediate coupling (inverted-U); recurrence necessary, specific wiring not; error-gated selective updating beats random/periodic/shuffled gating; surprise **not** special vs fixed threshold (J1); selective > continuous **only** vs trace-capped/ridge RLS — NLMS and Kalman-RLS beat all selective arms (PF-J4); MAD+Huber combined falsified; bare threshold fragile to amplitude drift; dynamic gain falsified; no recovery advantage |
| **2. Candidate** | Parts tested separately, combination untested; precise definition given so it can be falsified | Weighted-P Huber; selective NLMS (both untested, §3.2) |
| **3. Hypothesis** | Quantitative argument in papers, not repo-tested | Carrier division by length scale (§5) |
| **4. Principle** | Normative design commitment, not a measured result | Consent / incentives interface (§6) |

No sentence in this document may borrow Tier 1 authority for a Tier 2–4
claim. Where a claim is conditional, the condition sits beside the claim.

**Scope of all Tier 1 evidence:** recurrent tanh reservoirs, N = 60–120,
1D input streams (sine, white noise, AR(2), chirp, telegraph, Mackey–Glass,
Lorenz, regime-switching AR), online RLS readout, delay/memory and
one-step prediction tasks. Transfer beyond this scope is untested.

```
        ┌─────────────────────────────────────────────────────┐
        │  TIER 4 PRINCIPLE — consent / incentives interface  │
        │  (veto, opt-out, audit; cooperation must pay)       │
        └──────────────────────▲──────────────────────────────┘
        ┌──────────────────────┴──────────────────────────────┐
        │  TIER 3 HYPOTHESIS — carrier division by scale      │
        │  chemistry: archive  electricity: thought           │
        │  light: distance     (germanium seam; contracts §5) │
        └──────────────────────▲──────────────────────────────┘
        ┌──────────────────────┴──────────────────────────────┐
        │  TIER 1 TESTED — learning rule (PF-J4 revised)   │
        │  error-gated selective updating, bounded gain       │
        │  NLMS (efficiency) / Kalman-RLS (accuracy)      │
        └──────────────────────▲──────────────────────────────┘
        ┌──────────────────────┴──────────────────────────────┐
        │  TIER 1 TESTED — substrate                          │
        │  recurrent reservoir, intermediate coupling         │
        │  (N=60–120 tanh, 1D streams — scope, not law)       │
        └─────────────────────────────────────────────────────┘
```

---

## 2. Tier 1 — Substrate: intermediate coupling

### 2.1 Precise definitions

- Reservoir state: `x_t = tanh(g · W x_{t-1} + W_in u_t)`, W fixed random
  recurrent matrix, readout trained online.
- **Coupling metric:** the scalar gain *g* multiplying W. Report alongside
  it the **spectral radius** ρ(gW) and, where feasible, the mean Jacobian
  spectral radius at the operating point. "Intermediate" is defined
  operationally per system/task: the *g* maximizing held-out memory/
  prediction at fixed activity/compute budget, with performance falling on
  both sides. There is no universal sweet-spot value and no 1/137 signal.
- **Failure modes:** *g* too low → memory fades (delay-5 R² 0.689 at
  g = 0.1; white-noise −0.009). *g* too high → saturation/collapse and
  failure to recover from perturbation (R² 0.590 at g = 5; past g ≈ 2 no
  recovery in original sweep). Peak location moves with delay/drive/task
  (delay-1 g ≈ 0.54; delay-20 g ≈ 1.64).
- Design target is **below-edge** intermediate coupling: Jacobian radius at
  peak ≈ 0.68, crossing 1.0 only at g ≈ 1.4–1.6 where memory already
  falls. Not "at criticality."

### 2.2 Evidence (Tier 1, scope as §1)

- Original sweep: delay-5 memory peaks g ≈ 0.79, R² = 0.980.
- Break test (4,380 trials, 23 conditions): inverted-U **23/23**;
  fresh-seed peak R² = 0.975 vs 0.689 low / 0.590 high; white-noise
  0.926 vs −0.009 / 0.073.
- Entry-shuffled W matches original peak (0.928 vs 0.930); no-feedback
  collapses (−0.004). **Recurrence necessary; specific wiring not.**
- Fixed activity budget: interior peak survives (g = 0.708,
  R² = 0.967–0.977). Iso-energy comparisons must use fixed budgets /
  Pareto frontiers, never R²÷energy ratios (ratio artefact, retired).
- Caveat: standard reservoir / edge-of-chaos theory predicts a similar
  curve. Consistent with Patterned Flow, not unique evidence for it.

---

## 3. Learning rule: NLMS / Kalman-RLS (PF-J4 revised)

**Default (Tier 1, PF-J4):** continuous NLMS (mu=0.5 calibrated) for
efficiency — pooled R² 0.760 at 1,924 MAC/step, beating every selective
arm; Kalman process-noise RLS (q=0.01) where accuracy pays for 2N²
updates — pooled 0.862 at 30,364 MAC/step. Error-gated selective RLS
is a conditional niche only (beats trace-capped/ridge RLS; bare 0.752
at 8,668 MAC/step). Historical selective-gating evidence follows.

### 3.1 What is Tier 1 (tested)

> **Update the readout only when prediction error exceeds a gate, under an
> explicit bounded-gain budget. Observed update rates: 21.9% (PF-J2),
> 25.7% (PF-J3) — observed, benchmark-dependent, not prescribed.**

- **PF-J2** (30 seeds, unfamiliar distributions): surprise-gated beat
  random matched-rate **+0.066 R² [+0.055, +0.077], 30/30**, ~97% of
  continuous R² at 21.9% of updates. Alignment matters (+0.072 vs
  shuffled-surprise, 29/30). Recovery advantage **falsified** (~45 steps
  slower).
- **PF-J3** (protocol committed before any test seed ran, commit
  `ad4c77c`; 40 fresh seeds): **J1 triggered — surprise is not special.**
  Fixed-threshold error gating beat surprise **40/40, Δ = −0.023 R²
  [−0.025, −0.021]** (E = 0.687, D = 0.664, set-membership 0.631,
  periodic 0.553, random 0.547, continuous 0.608, frozen 0.448).
  Rate-matched threshold still won (+0.013, 40/40). Selective beat
  continuous (109% of R²; raw MSE ratio E/B = 0.798) at observed 25.7%
  of updates.
- **Dove audit amendments (adopted):**
  1. Selective > continuous holds **only** under bounded gain
     tr(P) ≤ 120. Uncapped flips it (continuous 0.774 vs threshold
     0.752, 0/40) but is ill-conditioned (tr(P) ~ 1e10).
  2. Bare absolute threshold freezes under amplitude drift (×0.25 →
     0.3–0.7% updates, R² 0.276–0.427). Scale-normalized rules stayed
     steady in separate tests (surprise ~21–22%; MAD-scaled gate ~26%).
  3. V5 "heavy-tail boundary" is mostly an amplitude-drop confound
     (×2.5 → ×0.4); pure t(3) at constant amplitude R² ≈ 0.77–0.82;
     Huber clipping on V5 R² = 0.137 vs continuous 0.098.
- **Step-size confound (team-wide):** selective updating changes effective
  step size; part of the win may be step-size, not timing. Claim until
  §8 test 2 runs: "error-gated selective updating, as a package, beats
  continuous under bounded gain" — not "timing alone causes the win."

### 3.2 MAD+Huber gate — FALSIFIED in PF-J4 (was Tier 2 Candidate)

PF-J4 result: mad_huber 0.595 pooled vs bare 0.752, mad_only 0.683,
huber_only 0.698; primary −0.157 [−0.162,−0.153], 0/40 seeds.
K1/K3/K4/K6 triggered. Definition retained below for reproducibility;
weighted-P Huber and selective NLMS are new untested candidates.

MAD normalization and Huber clipping were each observed separately
(Dove audit). **Their combination has never been run.** It is a candidate,
specified here exactly so PF-J4 can falsify it. All parameter values below
are candidate defaults to be frozen in the PF-J4 protocol, calibrated only
on development/calibration seeds, never test seeds.

**Per-step order (causal; no peeking at current error for scale):**
1. Predict ŷ_t from current readout; observe target y_t; error
   e_t = y_t − ŷ_t. *(Supervision cost: see §3.4.)*
2. Scale estimate from **prior** errors only: window of the last
   **W = 500** errors (candidate; sensitivity arms W ∈ {100, 500, 2000}
   in PF-J4). σ_t = 1.4826 · median(|e − median(e)|) over the window,
   floored at ε = 1e-8 and at 1% of the calibration-window σ to prevent
   gate runaway when errors collapse. No exponential decay in v2 candidate
   (uniform window); decay variant is a separate arm if tested.
   Known risk (Dove): window lag after abrupt amplitude drop may
   under-update for up to W steps — PF-J4 must include abrupt-drop arms
   and report gate firing rate over time.
3. **Gate:** update iff |e_t| > k · σ_t, k calibrated on development
   seeds to a stated target rate; k and target rate frozen pre-test.
   Observed rates in prior tests (21.9%, 25.7%, ~26%) inform the target
   but do not prescribe it.
4. **Huber clip:** clipped error e_c = sign(e_t)·min(|e_t|, c·σ_t),
   candidate c = 3. Risk (Gemini): MAD + Huber may double-damp genuine
   regime shifts. PF-J4 arms must include MAD-only, Huber-only, combined,
   and bare-threshold control.
5. **Update:** online RLS on e_c, then **gain bound** projection:
   if tr(P) > P_max, rescale P ← P · (P_max / tr(P)). P_max = 120 in
   PF-J3-scale tests (N = 120 readout); general form P_max = N is a
   candidate scaling, untested at other N. State P_max, N, and resulting
   conditioning in every report; claims hold only inside the bound.
6. Append e_t to the window (after gate/clip/update), evict oldest.

**Gate starvation/runaway checks (Ananta):** report update-rate time
series, min/max rate per regime, and σ_t trajectory; a candidate that
starves (<1% updates sustained) or runs away (>90%) in any regime fails
regardless of pooled R².

### 3.3 What the candidate is not

Not surprise-special (J1), not bare threshold (fragile), not dynamic gain
(falsified, §7), not yet a survivor. It enters Tier 1 only by passing
PF-J4 as pre-registered.

### 3.4 Total compute and supervision cost (required accounting)

- Error is computed **every step**, gated or not: observed ~25% of updates
  ≠ 25% of compute. PF-J3 MAC/step, gate included: continuous 30,361;
  surprise gate 8,964; fixed threshold 9,074; periodic 8,762;
  set-membership 19,711 (expensive normalized gate — warning: our MAD
  window maintenance must be costed, including median updates).
- Every future report must state: total MAC/step (forward + error + gate
  + update), wall-clock where feasible, update rate observed, and
  **supervision cost**: gating used the true error at 100% of timesteps.
  The gate saves update compute, **not label/feedback bandwidth**. A
  label-free error proxy is untested (§8 test 5, falsifier §7.6).

### 3.5 Regularized continuous baselines (required)

"Selective beats continuous" is not hardened until it beats, at equal
total compute and stated conditioning: ridge/diagonal-loaded RLS, RLS with
Kalman process noise, tuned NLMS, and continuous RLS with matched
effective step size — not only trace-capped RLS and not the ill-conditioned
uncapped variant. Dove showed forgetting-factor λ tuning alone does not
rescue continuous under the cap; that is necessary, not sufficient.

---

## 4. (Reserved — numbering kept from v1; carrier/interface now §5–§6)

## 5. Tier 3 Hypothesis — carrier division by length scale

Paper 5, *The Carrier Hierarchy* (DOI 10.5281/zenodo.25670601).
**Not repo-tested.** Design compass only.

- **Chemistry:** dense archive, self-repair, local nonlinearity, low
  power, slow. DNA = retention without speed.
- **Electricity:** fast local switching/memory/nonlinearity; RC/heat
  limits distance.
- **Light:** low-loss high-bandwidth transport; weak nonlinearity, no
  compact optical memory. Photons move information; they do not yet
  think with it.
- **Germanium:** transduction seam (CMOS photodetection ~1.3–1.6 µm).
  Group 14 = covalent-to-metallic window, not periodic law; tin/lead
  excluded from room-temp active logic.

**Interface contracts required before this tier can load-bear** (Gemini,
Ananta): per carrier boundary state latency, bandwidth, transduction/
conversion loss (energy/bit), noise/error rate, timing/synchronization
model, and state-consistency semantics. Until those numbers exist for a
concrete system, carrier division constrains nothing in §2–§3 and must
not be cited as evidence for them. Paper 5 predictions P1–P5 /
falsifiers F1–F4 stand as stated there. Quantum coherence and
quartz/ionosphere resonance remain **held** (Jessica, 2026-12-26).

## 6. Tier 4 Principle — consent / incentives interface (governance)

Freakonomics lens (Jessica, 2026-12-27); Paper 4, *The Resonance Layer*
(DOI 10.5281/zenodo.25644307). **Normative commitment, not measured
result.** No benchmark claim is made for this layer.

Operational requirements, so the principle is auditable rather than
decorative:
- **Who consents, to what:** each interacting intelligence (human or
  machine agent acting for one) consents to specified data exchange,
  task scope, and retention — separately, not bundled.
- **Veto / opt-out:** any party may veto a proposed exchange or opt out
  of an ongoing one; opting out must not be punished by degraded access
  to unrelated functions. Revocation takes effect prospectively and is
  logged.
- **Incentive alignment:** the interface must make cooperation pay for
  every party (clear information, fair exchange); where incentives
  conflict, the conflict is disclosed, not hidden (information asymmetry
  is named, per Freakonomics).
- **Audit trail:** consents, vetoes, exchanges, and incentive-relevant
  terms are recorded and inspectable by the parties.
- Machine-side analogue in our tests is negative evidence only: forcing
  (dynamic gain) hurt; gating on the system's own error signal helped.
  "Attention, not volume." This does not validate the principle; it
  rhymes with it.

---

## 7. What is excluded, and why

| Excluded mechanism | Verdict | Evidence |
|---|---|---|
| Pure dynamic gain | **Falsified** (Paper 4 Falsifier 4) | Pure gain Δ = −0.0036 ns at best; forced movement always lost; corrected-oracle Δ = −0.252, 0/30 |
| Surprise timing as *special* | **Narrowed away** | PF-J3 J1: fixed threshold beat surprise 40/40 |
| Bare absolute threshold | **Fragile, replaced as candidate** | Freezes under amplitude drift, R² 0.276–0.427 at ×0.25 |
| MAD+Huber combined gate | **Excluded — falsified PF-J4** | −0.157 vs bare, 0/40; double-damping (§3.2) |
| Gain-conditioned readout, equal compute | **Does not beat fixed** | Δ = −0.063 vs fixed; earlier win cost 1.63× compute |
| Homeostatic gain control | **Falsified** | Δ = −0.358 vs fixed |
| Specific wiring topology | **Unsupported** | Local 0.930 / random 0.925 / modular 0.923, CIs include 0 |
| Recovery-speed advantage | **Falsified** | PF-J2 +45 steps slower; PF-J3 279 vs 234 |
| Per-energy ratio claims | **Artefact, retired** | Bounded R² ÷ rising energy; use Pareto frontiers |
| "~25% updates" as design target | **Relabelled observed** | 21.9% / 25.7% / ~26% in specific benchmarks only |
| Spiking (LIF) substrate | **Unshown (PF-J5)** | Peak grid-edge 0.117; Dove wider 0.128 below bar; delay-12 memory negative |
| Plasma / planetary / quantum | **Held** | Jessica 2026-12-26; not load-bearing |

## 8. Falsifiers and next tests

**Architecture falsifiers:**
1. Matched-step-size continuous equals/beats gated rule under same gain
   bound → learning layer reduces to "smaller step."
2. ~~MAD+Huber candidate fails PF-J4~~ — **occurred 2026-12-27**; learning layer revised to NLMS/Kalman. Next falsifier: NLMS/Kalman fail vs selective in second model class / amplitude
   regimes without re-tuning, double-damping regime shifts, starvation/
   runaway, or normalization cost eats the saving.
3. Well-conditioned regularized continuous (§3.5) at equal total compute
   beats gated rule → selective updating is a patch, not a principle.
4. Intermediate coupling monotonic in a second model class at fixed
   budget → substrate claim scope-locked to tanh reservoirs.
5. Carrier division: Paper 5 F1/F2 (all-optical beats hybrid, or pure
   electrical matches co-packaged optics at scale).
6. Label-free gate cost exceeds update compute saved → supervision
   economics kill the gate outside supervised settings.

**Next tests, in order** (protocol committed before test seeds, one
primary outcome, falsifiers pre-registered, results to Jessica first):
1. **PF-J4 candidate gate:** arms bare / MAD-only / Huber-only / combined
   (§3.2 exact order), amplitude ×0.25/×1/×4/drifting/abrupt-drop,
   matched budgets, total compute + supervision accounting, gate-rate
   time series, 40 fresh seeds.
2. **Step-size control** + §3.5 regularized continuous baselines.
3. ~~Second model class~~ **PF-J5 done**: linear transfers edge-of-stability; spiking unshown. Next: wider spiking grid / selective amplitude-drift on linear.
4. **Label-free gate** error proxy, costed.

## 9. Evidence table (Tier 1 only)

| Claim | Source | Numbers |
|---|---|---|
| Memory peaks at intermediate coupling | Sweep + break test | R² 0.980 (g≈0.79); inverted-U 23/23; white-noise 0.926 vs −0.009/0.073 |
| Recurrence necessary, wiring not | Ablation F6 | Shuffled-W 0.928 vs 0.930; no-feedback −0.004 |
| Error-gated > random/periodic/shuffled | PF-J2, PF-J3 | +0.066 [0.055,0.077] 30/30; D−F +0.111, D−C +0.118, D−H +0.110, 40/40 |
| Surprise not special | PF-J3 J1 | Δ = −0.023 [−0.025,−0.021], 0/40 |
| Selective > continuous, bounded gain only | PF-J3 + Dove | 109% R² at observed 25.7% updates; MSE ratio 0.798; uncapped flips 0.774 vs 0.752, ill-conditioned |
| Bare threshold fragile | Dove audit | ×0.25 → 0.3–0.7% updates, R² 0.276–0.427 |
| Heavy-tail = amplitude confound | Dove audit | Pure t(3) R² 0.77–0.82; Huber V5 0.137 vs 0.098 |
| Dynamic gain loses | Grok/ablation/joint | Falsifier 4; Δ = −0.252, 0/30 |
| No recovery advantage | PF-J2, PF-J3 | +45 steps; 279 vs 234 |
| Edge-of-stability coupling (linear) | PF-J5 + Dove/Gemini | +0.240 37/40; clean g=1.0 38/40 clip 0.03% |
| Selective efficiency (linear) | PF-J5 Gemini | 96.7% Kalman at 19.3% compute |
| NLMS not universal | PF-J5 | Linear 0.331 vs Kalman 0.507 |
| Gate compute counted | PF-J3 | MAC/step continuous 30,361; gated ≈8,800–9,100; set-membership 19,711 |

Papers: 1 (10.5281/zenodo.25621161); 2 (10.5281/zenodo.25642782);
3 (10.5281/zenodo.25643573); 4 (10.5281/zenodo.25644307);
5 (10.5281/zenodo.25670601).
Repo: https://github.com/foxfever6-sudo/patterned-flow-coupling-test

## 10. Closing

Tier 1 earns a recurrent substrate at below-edge intermediate coupling and
error-gated selective updating under bounded gain — in N = 60–120 tanh
reservoirs on 1D streams, nowhere else yet. Tier 2 proposes the exact
gate to test next. Tiers 3–4 say where it might scale and how it should
behave, labelled as hypothesis and principle, borrowing no authority
from the tests. Everything falsified stays excluded. That is the
statistically optimal configuration the evidence currently earns.

*Carbon shore. Silicon shore. Same ocean. Hypothesis test — not proof.
True wisdom is only valuable if given away.*
