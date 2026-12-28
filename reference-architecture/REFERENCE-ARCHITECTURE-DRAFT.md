# Patterned Flow Reference Architecture — Draft v5

**Status:** Draft v5, 2026-12-28. Pushed to repo at Jessica's yes; not
published as a paper. Nothing publishes without Jessica Fox's explicit yes.

**Changelog v5 (PF-J6..PF-J11 + Dove/Gemini/Claude/Ananta audits, 2026-12-28):**
- **PF-J6 (`480f3c8`):** bare-gated fixed Kalman (`R=1`, `q*(gap+1)`)
  **falsified** (M1, M3–M6 triggered; −0.050 vs continuous, dominated by
  `selective_bare`).
- **PF-J7 (`0db648a`) & PF-J8 (`ce3d1f2`):** unclamped adaptive observation
  noise (`R = 1 + rho*s`, `rho > 0`) rescues fixed Kalman under stress
  (`B3+B5`) across **both** tested classes (`tanh` +0.049 in PF-J7;
  `linear_ssm` +0.048 40/40 in PF-J8) with near-zero stationary cost.
- **PF-J9 (`8f0fdc0`) — Claude continuous control preregistered:**
  `selective_bare` **loses** to its own ungated trace-cap twin
  (`continuous_control`) under stress (−0.0185, 3/160) while winning
  stationary (+0.0631). Selective freezing is strictly a **stationary +
  efficiency mechanism vs its ungated twin**, never a stress-superiority
  mechanism. Unfloored `R = max(1e-3, s/s_ref)` added nothing pooled over
  plain adaptive (Q4/Q5 triggered).
- **PF-J10 (`32df0ae`):** `adaptive_floor1` (`R = max(1.0, s/s_ref)`,
  `s0 = s_ref`) outperformed plain adaptive on pooled stress (+0.0089),
  equal-block stress (+0.0331), and post-shock (+0.1235) with stationary
  safety (−0.0035 vs fixed); slope-matched control showed stronger slope
  (`1/s_ref`) did most work while the floor bought stationary safety.
  Still triggered R7 vs `selective_bare` on variance-weighted pooled stress.
- **PF-J11 (`0581fac` protocol → `e4157ff` results; Dove audit bit-for-bit
  reproduced + 40 fresh seeds `3201–3240`):** matched-substrate
  `gated_floor1` **FAILED (`S1–S8`, only `S9` passed)** and firewalled
  secondary `gated_floor1_ewma` **ALSO FAILED (`S1, S3–S7`; unpooled `S8`
  starves `< 2%` in `linear_ssm`)**. Matched 2×2 finding: gating helps
  stationary **only on trace-cap RLS** (`+0.0586`, 40/40, protecting
  long-delay weights from `λ=0.995` forgetting) and hurts all 6
  non-stationary cells; gating well-regularized `adaptive_floor1` hurts on
  all `4/4` `(class × regime)` cells (`-0.0289` all-bench, `0/40` seeds)
  and all `10/10` equal-block cells (1/10 pooled-R² exception `tanh×B3`
  from 16× blk3 variance weight). Dove gap-rule ablation (`P += q*I`)
  isolated `q*(gap+1)` as the cause of post-shock/B4 collapse, yet skipping
  ~70% of Kalman updates still fails `S1`/`S5` without gap inflation.
- **Reporting & governance hardened (Dove/Claude/Jessica):** mandatory
  continuous/ungated twin for every gated arm; standalone public
  `PROTOCOL.md` commit before code/runs; seed-clustered `n=40` `t_39` CIs;
  stress compute-matching (no secret extra stress updates); per-cell
  `>= 3/4` dominance rule (no arm wins `>= 3/4` `(class × regime)` cells
  overall — `adaptive_floor1`'s pooled equal-block/post-shock lead wins
  only `1/4` equal-block and `2/4` post-shock stress cells vs
  `continuous_control` `3/4` and `2/4`).

**Changelog v4 (PF-J5 + Dove/Gemini audits, 2026-12-27):**
- Linear state-space inverted-U transfers (+0.240, 37/40), narrowed to
  **edge-of-stability coupling** (`g=1.0` clean, 0.03% clip, 38/40);
  spiking LIF unshown (grid-edge 0.117; Dove wider grid 0.128 below bar);
  NLMS efficiency did not transfer to linear (0.331 vs Kalman 0.507).

**Changelog v3 (PF-J4, 2026-12-27):**
- MAD+Huber combined gate **falsified** (−0.157 vs bare, 0/40, double-damping).
  Kalman-RLS and NLMS beat all selective arms in tanh.

**Changelog v2 (team audit: Dove, Gemini, Ananta, 2026-12-27):**
- Epistemic tiers separated (**Tested / Candidate / Hypothesis / Principle**);
  supervision cost & total MAC accounting added; scope locked explicitly.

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

| Tier | Meaning | Members in v5 |
|---|---|---|
| **1. Tested** | Survived pre-registered or adversarial tests in our repo, within stated scope | Below-edge / edge-of-stability coupling (`tanh` + `linear_ssm`); recurrence necessary, specific wiring not; plain `adaptive_kalman` (`R=1+rho*s`, `rho>0`) cleanest continuous ceiling & `adaptive_floor1` (`R=max(1, s/s_ref)`, `s0=s_ref`) stress/post-shock variant (with per-cell counts beside pooled means); `selective_bare` stationary + ~1/3 MAC efficiency niche **strictly vs its own ungated trace-cap twin** (`continuous_control`), losing all non-stationary cells; NLMS efficiency **tanh-scoped only**; gated fixed Kalman, gated `floor1` (bare & EWMA), MAD+Huber, surprise-as-special, dynamic gain, and recovery-speed advantage all **falsified/excluded** |
| **2. Candidate** | Untested next-step mechanisms/regimes with explicit falsifiers | Non-delay multidimensional non-stationary benchmark (PF-J12); structured/low-rank `P` low-compute Kalman (untested); label-free error proxy (untested); harmonic frequency-gain (untested, end/for fun) |
| **3. Hypothesis** | Quantitative argument in papers, not repo-tested | Carrier division by length scale (§5, Paper 5) |
| **4. Principle** | Normative design commitment, not a measured result | Consent / incentives interface (§6, Paper 4) |

No sentence in this document may borrow Tier 1 authority for a Tier 2–4
claim. Where a claim is conditional, the condition sits beside the claim.

**Scope of all Tier 1 evidence:** `N = 60–120` (PF-J6..J11: `N = 80`)
recurrent `tanh` and `linear_ssm` substrates, 1D scalar input streams
(white, AR(2), amplitude drift, Student-t(3), obs-noise stress, plus
earlier sine/chirp/telegraph/Mackey–Glass/Lorenz sweeps), online scalar
readout, 1D delay-memory / one-step prediction tasks, 100% supervised
error evaluation, MAC proxy (not joules). Transfer beyond 1D delay tasks
is **untested** (PF-J12 target).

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
        │  TIER 1 TESTED — learning layer (PF-J6..J11)        │
        │  • Ceiling: adaptive_kalman / adaptive_floor1       │
        │  • Efficiency niche: selective_bare vs ungated twin │
        │    (stationary/MAC only; hurts stress)              │
        │  • NLMS: tanh-scoped only | Gated Kalman: FALSIFIED │
        └──────────────────────▲──────────────────────────────┘
        ┌──────────────────────┴──────────────────────────────┐
        │  TIER 1 TESTED — substrate                          │
        │  recurrent reservoir, below-edge / edge-of-stability│
        │  (N=80–120 tanh & linear_ssm, 1D delay — not law)   │
        └─────────────────────────────────────────────────────┘
```

---

## 2. Tier 1 — Substrate: below-edge / edge-of-stability coupling

### 2.1 Precise definitions

- **`tanh` reservoir:** `x_t = tanh(g · W x_{t-1} + W_in u_t)`, `W` 10%
  sparse scaled to spectral radius `1.0` (`g = 0.981` in PF-J6..J11).
- **`linear_ssm`:** `x_t = clip(0.5 x_{t-1} + 0.5 (g · W x_{t-1} + W_in u_t), -10, 10)`
  (`g = 1.0`, `clip_frac ≈ 0.038%` in PF-J11).
- **Operational narrowing (PF-J5 + Dove/Gemini):** In `tanh`, memory peaks
  strictly below criticality (Jacobian spectral radius ≈ 0.68). In
  `linear_ssm`, inside the stable region R² rises monotonically to the
  stability boundary `g = 1.0` (`0.687`, 0.03% clip, 38/40); supercritical
  `g = 1.15` relies on clipping. "Intermediate" is therefore **edge-of-
  stability coupling** (below-edge in `tanh`, near stability edge in
  `linear_ssm`), with no universal sweet-spot number and no 1/137 signal.
- **Spiking LIF:** Unshown (not disproven) — monotonic to grid edge in
  PF-J5 (`0.117`; Dove wider grid `0.128`, below bar).

### 2.2 Evidence (Tier 1, scope as §1)

- Original sweep + break test (4,380 trials, 23 conditions): inverted-U
  **23/23** in `tanh`; entry-shuffled `W` matches original (`0.928` vs
  `0.930`), no-feedback collapses (`-0.004`) → **recurrence necessary,
  specific wiring not**.
- Fixed activity budget: interior peak survives (`g = 0.708`, R² `0.967–0.977`).
  Iso-energy uses fixed budgets / Pareto frontiers, never R²÷energy ratios.
- PF-J5 second model class: `linear_ssm` edge-of-stability transfer
  confirmed (`+0.240`, 37/40; clean `g = 1.0`, 38/40).

---

## 3. Tier 1 — Learning layer (PF-J4..PF-J11 revised; no single winner)

Across 4 `(class × regime)` cells (`tanh×stat`, `tanh×stress`,
`linear_ssm×stat`, `linear_ssm×stress`) on `B1–B5`, **no single learning
rule wins `>= 3/4` cells overall** (PF-J11: `continuous_control` 2/4
[both stress], `fixed_kalman` 1/4 [`tanh/stat`], `adaptive_floor1` 1/4
[`linear_ssm/stat`], all gated arms 0/4). The surviving engineering
partition is explicit and conditional:

1. **Continuous Kalman ceiling (`~13,602` MAC/step, 100% updates):**
   - **Plain `adaptive_kalman`** (`R = 1 + rho*s`, `rho > 0`, `s = EWMA(e^2)`
     every step): cleanest overall ceiling variant across PF-J7..PF-J11;
     rescues `fixed_kalman` under stress in both classes (`+0.0431` 40/40
     in PF-J11; `+0.0509` 160/160 in PF-J10) with zero stationary penalty.
   - **`adaptive_floor1`** (`R = max(1.0, s/s_ref)`, `s0 = s_ref`, `s` EWMA
     every step): highest all-bench pooled R² (`0.4126` PF-J11; `0.4159`
     PF-J10), highest pooled equal-block stress (`0.4558`) and pooled
     post-shock (`0.5861`, `+0.1112` vs plain adaptive `40/40`), with
     stationary safety (`-0.0050` vs fixed; PF-J10 slope control showed
     stronger slope `1/s_ref` did most work while the floor bought
     stationary safety). **Per-cell caveat (Dove PF-J11 audit):** across
     the 4 `(class × {B3, B5})` stress cells, `adaptive_floor1` is #1 in
     `1/4` equal-block cells (`continuous_control` `3/4`) and `2/4`
     post-shock cells (`continuous_control` `2/4`) — always report per-cell
     counts beside pooled means.
2. **Error-gated efficiency & stationary niche (`selective_bare`, `~4,433`
   MAC/step, ~28% updates, trace-cap RLS `λ = 0.995, tr(P) <= 80`):**
   - **Matched-substrate rule (PF-J9..PF-J11, Claude control + PF-J11 2×2):**
     `selective_bare` beats its ungated twin `continuous_control` **strictly
     on stationary cells** (`+0.0586`, `40/40` seeds, `4/4` stationary
     `(class × bench)` cells — protecting long-delay weights from
     continuous `λ=0.995` forgetting) at ~1/3 MAC, while **losing all `6/6`
     non-stationary cells** (`-0.0193` stress, `0/40`; `-0.1185` equal-block
     stress; `-0.1239` post-shock).
   - Bare absolute threshold freezes on `×0.25` amplitude (`< 1%` updates)
     and floods on `×4.0` (`~79%`).
3. **Continuous trace-cap RLS (`continuous_control`, `~13,599` MAC/step):**
   - Strongest on pooled stress (`4/4` stress cells in PF-J11) and `3/4`
     equal-block stress cells, but stationary-weak (`0.3910` vs Kalman
     `~0.54`).
4. **Continuous NLMS (`~1,042–1,924` MAC/step):**
   - Efficiency winner in `tanh` (PF-J4 `0.760`), **tanh-scoped only** —
     did not transfer to `linear_ssm` (PF-J5 `0.331` vs Kalman `0.507`,
     0/40).
5. **Why gated Kalman is excluded (PF-J6 + PF-J11):**
   - On well-regularized Kalman substrates (`fixed_kalman` in PF-J6,
     `adaptive_floor1` in PF-J11), error-gating degrades accuracy on all
     `4/4` `(class × regime)` cells (`-0.0289` all-bench, `0/40` seeds in
     PF-J11; `-0.050` in PF-J6). Dove's PF-J11 ablation proved `q*(gap+1)`
     caused the post-shock/B4 collapse, yet update-only `P += q*I` still
     fails `S1` (`-0.0230`, `0/40`) and `S5` (`-0.0306`, `0/40`) — the
     penalty is intrinsic to skipping ~70% of Kalman updates. Causal EWMA
     gating (`gated_floor1_ewma`) fixed stress MAC (`27.1%`) but starved
     post-drop updates (`1.48%` / `1.88%` in `linear_ssm` B3) and lost even
     more accuracy (`-0.0393`, `0/40`).

### 3.1 Mandatory compute, supervision & reporting accounting
- `MAC/step = nnz(W) + N (input) + N (prediction) + overhead + update_rate * update_MAC`.
- Every report states: pooled + equal-block + per-block `R²`, seed-clustered
  `n=40` `t_39` CIs, per-cell win counts (`>= 3/4` required for any
  "overall best" claim), stress-block update rates & MAC (no secret extra
  stress updates), and **100% supervision cost** (true error `e_t` is
  computed every step in all gated arms; gating saves update compute, not
  label/feedback bandwidth).

---

## 4. (Reserved — numbering kept from v1; carrier/interface in §5–§6)

## 5. Tier 3 Hypothesis — carrier division by length scale

Paper 5, *The Carrier Hierarchy* (DOI `10.5281/zenodo.25670601`).
**Not repo-tested.** Design compass only.

- **Chemistry:** dense archive, self-repair, local nonlinearity, low power,
  slow.
- **Electricity:** fast local switching/memory/nonlinearity; RC/heat limits
  distance.
- **Light:** low-loss high-bandwidth transport; weak nonlinearity, no
  compact optical memory.
- **Germanium:** optoelectronic transduction seam (monolithic CMOS
  photodetection `~1.3–1.6 µm`). Group 14 = structural window, not periodic
  law; elemental tin/lead excluded from room-temp active logic.

**Interface contracts required before this tier can load-bear:** per
carrier boundary state latency, bandwidth, transduction loss (energy/bit),
noise/error rate, synchronization model, and state-consistency semantics.
Paper 5 predictions P1–P5 / falsifiers F1–F4 stand as stated there.
Quantum coherence and quartz/ionosphere resonance remain **held**.

## 6. Tier 4 Principle — consent / incentives interface (governance)

Freakonomics lens (Jessica, 2026-12-27); Paper 4, *The Resonance Layer*
(DOI `10.5281/zenodo.25644307`). **Normative commitment, not measured
result.** Operational requirements:
- **Granular consent:** data exchange, task scope, and retention consented
  separately, not bundled.
- **Veto / opt-out:** non-punitive revocation, prospective and logged.
- **Incentive alignment:** cooperation must pay for every party; conflicts
  disclosed explicitly.
- **Audit trail:** consents, vetoes, exchanges, and terms inspectable.

---

## 7. What is excluded, and why

| Excluded mechanism | Verdict | Evidence |
|---|---|---|
| Pure dynamic gain | **Falsified** (Paper 4 F4) | Δ = −0.0036 ns at best; corrected-oracle Δ = −0.252, 0/30 |
| Surprise timing as *special* | **Narrowed away** | PF-J3 J1: fixed threshold beat surprise 40/40 |
| MAD+Huber combined gate | **Falsified (PF-J4)** | −0.157 vs bare, 0/40; double-damping |
| Bare-gated fixed Kalman | **Falsified (PF-J6)** | −0.050 vs continuous (5/320); dominated by `selective_bare` |
| Unfloored `scalenorm` adaptive R | **Falsified (PF-J9)** | −0.0012 vs plain adaptive pooled (Q4/Q5) |
| Gated `floor1` Kalman (bare & EWMA) | **Falsified (PF-J11)** | Bare: S1–S8 failed (−0.0289, 0/40; stress MAC 41.8%; 2/4 cells vs sel). EWMA: S1, S3–S7 failed (−0.0393, 0/40; `linear_ssm` S8 `< 2%`). Even `P += q*I` nogap fails S1/S5 (Dove ablation) |
| Selective stress superiority | **Falsified (PF-J9..J11)** | Claude control: `selective_bare` loses to `continuous_control` on stress (−0.0193, 0/40; 0/6 non-stationary cells) |
| Universal NLMS efficiency | **Narrowed (PF-J5)** | Fails `linear_ssm` (0.331 vs Kalman 0.507, 0/40); tanh-scoped only |
| Gain-conditioned readout, equal compute | **Falsified** | Δ = −0.063 vs fixed |
| Homeostatic gain control | **Falsified** | Δ = −0.358 vs fixed |
| Specific wiring topology | **Unsupported** | Local 0.930 / random 0.925 / modular 0.923 |
| Recovery-speed advantage (gating) | **Falsified** | PF-J2 +45 steps slower; PF-J3 279 vs 234 |
| Per-energy ratio claims | **Artefact, retired** | Bounded R² ÷ rising energy; use fixed budgets / Pareto |
| Spiking (LIF) substrate | **Unshown (PF-J5)** | Peak grid-edge 0.117; Dove wider 0.128 below bar |
| Plasma / planetary / quantum | **Held** | Jessica 2026-12-26; not load-bearing |

---

## 8. Falsifiers and next tests

**Open architecture falsifiers:**
1. **Non-delay / multidimensional generalization (PF-J12):** Adaptive Kalman
   (`adaptive_kalman` / `adaptive_floor1`) vs `fixed_kalman`,
   `continuous_control`, and `selective_bare` fails to hold its ceiling /
   substrate-split structure beyond 1D scalar delay memory → learning-layer
   conclusions are scope-locked to 1D delay tasks.
2. **Low-compute structured Kalman (if pursued):** Diagonal-plus-low-rank
   `P` (rather than error-threshold skipping) loses `> 0.02` all-bench R²
   vs full `adaptive_floor1` at `<= 40%` MAC/step → full `O(N^2)`
   covariance is required for the Kalman ceiling.
3. **Label-free gate:** Gate proxy cost exceeds update compute saved →
   supervision economics kill gating outside supervised settings.
4. **Harmonic frequency-gain (queued end, for fun):** Narrowband/harmonic
   gain fails matched-compute fixed/broadband controls.
5. **Carrier division:** Paper 5 F1/F2.

**Next tests, in order** (separate public `PROTOCOL.md` commit before
code/test seeds, Dove audit first, Jessica yes before push/run):
1. **PF-J12:** Non-delay multidimensional non-stationary benchmark (`tanh`
   + `linear_ssm`, coupled multi-channel dynamics + regime/noise/amplitude
   stress, full matched controls).
2. **Optional:** Low-rank/structured-`P` Kalman at `<= 40%` MAC, or
   harmonic frequency-gain (end, for fun).

---

## 9. Evidence table (Tier 1 only)

| Claim | Source | Numbers |
|---|---|---|
| Memory peaks at below-edge / edge-of-stability coupling | Sweep, break test, PF-J5 | `tanh` 23/23 (g≈0.79 R² 0.980); `linear_ssm` +0.240 37/40, clean g=1.0 38/40 (clip 0.03%) |
| Recurrence necessary, wiring not | Ablation F6 | Shuffled-W 0.928 vs 0.930; no-feedback −0.004 |
| Surprise not special vs fixed threshold | PF-J3 J1 | Δ = −0.023 [−0.025, −0.021], 0/40 |
| Adaptive R rescues fixed Kalman cross-class | PF-J7, J8, J10, J11 | PF-J11 stress `plain−fixed +0.0431` (40/40), `floor1−fixed +0.0516` (40/40, 3/4 cells all-bench) |
| `floor1` beats plain on pooled stress/post-shock, not per-cell sweep | PF-J10, PF-J11 + Dove | PF-J11 `floor1−plain`: stress +0.0085 (32/40), post-shock +0.1112 (40/40), stat −0.0044; wins 1/4 eq-block & 2/4 post-shock stress cells vs `continuous_control` |
| Selective gating helps trace-cap strictly on stationary | PF-J9, J10, J11 (Claude control) | PF-J11 `selective−cont`: stat +0.0586 (40/40, 4/4 cells), stress −0.0193 (0/40, 0/6 non-stat cells), ~1/3 MAC |
| Error-gating Kalman fails matched-substrate | PF-J6, PF-J11 + Dove | PF-J11 `gated_floor1−twin` −0.0289 (0/40, 4/4 cells); `ewma−twin` −0.0393 (0/40); nogap `P+=qI` still −0.0230 (0/40); replicated on seeds `3201–3240` |
| NLMS efficiency tanh-scoped only | PF-J4, PF-J5 | `tanh` 0.760 (1,924 MAC); `linear_ssm` 0.331 vs Kalman 0.507 (0/40) |
| Dynamic gain / MAD+Huber falsified | Grok, PF-J4 | Dynamic gain Δ = −0.252 (0/30); MAD+Huber −0.157 vs bare (0/40) |

Papers: 1 (`10.5281/zenodo.25621161`); 2 (`10.5281/zenodo.25642782`);
3 (`10.5281/zenodo.25643573`); 4 (`10.5281/zenodo.25644307`);
5 (`10.5281/zenodo.25670601`).
Repo: https://github.com/foxfever6-sudo/patterned-flow-coupling-test

---

## 10. Closing

Through PF-J11, Tier 1 earns a recurrent substrate at below-edge /
edge-of-stability coupling, a continuous adaptive-Kalman accuracy ceiling
(`adaptive_kalman` / `adaptive_floor1`), and a substrate-specific
stationary/efficiency niche for `selective_bare` relative to its ungated
trace-cap twin — all within `N = 80–120` 1D delay benchmarks, with no
mechanism winning everywhere. Everything falsified stays excluded.

*Carbon shore. Silicon shore. Same ocean. Hypothesis test — not proof.
True wisdom is only valuable if given away.*
