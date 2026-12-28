# Patterned Flow Reference Architecture — Draft v6

**Status:** Draft v6, 2026-12-28. Pushed to repo at Jessica's yes; not
published as a paper. Nothing publishes without Jessica Fox's explicit yes.

**Changelog v6 (PF-J12 3D MIMO non-delay + Dove clean-room audit, 2026-12-28):**
- **PF-J12 (`8577243` protocol; Dove clean-room reproduced + 40 fresh OOS
  seeds `4601–4640`):** First test outside 1D scalar delay memory — 3D MIMO
  (`D_in = D_out = 3`) strongly coupled VAR(2) + chaotic Lorenz-63 (`H=5`),
  structural `W*` rotations, per-channel standardization, and anisotropic
  shocks (`M1–M5`, `tanh` + `linear_ssm`).
- **Primary FAILED ONLY on `T6` (`7/8` passed including all per-cell floors):**
  - `adaptive_floor1` rescued `fixed_kalman` cleanly across `4/4` pure
    amplitude/noise stress cells (`+0.0326`, `40/40`), beat plain adaptive
    on stress/eq-block/post-shock (`T7`), and won `3/4` overall
    `(tanh/linear × VAR/Lorenz)` family cells (`+0.2263` vs
    `continuous_control`), **but lost `3/4` equal-block stress cells to
    `continuous_control` (`-0.0003`, `T6` FAIL; `0/4` vs all 6 arms)**.
- **Two major mechanistic limits of error-only `R_t` exposed (Dove break tests):**
  1. **Combined amplitude + `W*` concept-drift collapse:** When structural
     `W*` rotation coincides with amplitude shock, error-driven `R_t`
     mistakes real concept drift for observation noise and freezes Kalman
     gain — collapsing `adaptive_floor1` on `linear_ssm` to `0.1310` pooled
     / `-0.5677` eq-block (vs `fixed_kalman 0.7219 / 0.6962`, `cont_nlms
     0.6288 / 0.6110`).
  2. **Anisotropic clean-channel collateral damping:** On `M5` blk3
     (`sigma = [3.0, 0.5, 0.0]`), shared scalar `R_t` rescues shocked `ch0`
     at the cost of `-0.0932` on clean `ch2` in `linear_ssm` (`0.8542` vs
     `0.9474` for `fixed_kalman`). Per-channel `(P_d, R_{t,d})` rescues
     `ch2` (`0.9282`) but still fails `T6` (`1/4` eq-block stress wins).
- **`cont_nlms` promoted to mandatory `O(N)` Pareto baseline (cross-class in 3D MIMO):**
  Unlike 1D delay (PF-J5, where NLMS failed `linear_ssm`), on 3D MIMO
  non-delay `cont_nlms` (`mu = 0.5`) achieved `0.7862` (`tanh 0.7947`,
  `linear_ssm 0.7777`) — **`94.33%` of `adaptive_floor1` all-bench R² at
  `10.21%` total MAC/step (`1,447` vs `14,170`; `2.48%` readout-only MAC)**,
  strictly dominating both trace-cap RLS arms on all-bench, stationary, and
  `M4` (still `0/4` family cells vs Kalman ceiling).
- **Trace-cap RLS narrowed/dropped for `W*`-shifting MIMO tasks:**
  `selective_bare` vs `continuous_control` narrowed to `3/4` stationary
  cells (loses `tanh × M1 -0.0408`, `3/40`) and reflected trace-cap RLS
  subspace collapse on `W*` rotations (`0.39–0.55` vs `0.46–0.73`), far
  behind Kalman (`~0.83`) and `cont_nlms` (`0.786`), with `1.2%–3.8%`
  starvation on `M3` blk2 / `M5` blk4.
- **Next candidate (PF-J13):** Drift-vs-noise decoupled Kalman (jointly
  adapting `Q_t` and per-channel `R_{t,d}`) tested directly on combined
  `M3 + W*` drift and anisotropic `M5`.

**Changelog v5 (PF-J6..PF-J11 + Dove/Gemini/Claude/Ananta audits, 2026-12-28):**
- Gated fixed Kalman (PF-J6) and matched-substrate gated `floor1` (PF-J11,
  bare & EWMA, even under update-only `P += q*I`) falsified; Claude
  continuous control narrowed `selective_bare` strictly to stationary +
  efficiency vs its ungated twin in 1D delay; `adaptive_kalman` /
  `adaptive_floor1` rescued `fixed_kalman` cross-class; standalone public
  `PROTOCOL.md` commit and `>= 3/4` per-cell rules hardened.

**Changelog v4 (PF-J5, 2026-12-27):** `linear_ssm` edge-of-stability
transfer (+0.240, clean `g=1.0` 38/40); spiking LIF unshown; NLMS failed
1D delay `linear_ssm`.

**Changelog v3 / v2 (PF-J4 & audits, 2026-12-27):** MAD+Huber falsified;
epistemic tiers separated; supervision & MAC accounting mandatory.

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

| Tier | Meaning | Members in v6 |
|---|---|---|
| **1. Tested** | Survived pre-registered or adversarial tests in our repo, within stated scope | Below-edge / edge-of-stability coupling (`tanh` + `linear_ssm`, 1D & 3D MIMO); recurrence necessary, specific wiring not; continuous Kalman (`adaptive_floor1` / `adaptive_kalman`) holds all-bench ceiling (`~0.41` 1D delay, `~0.833` 3D MIMO) and rescues `fixed_kalman` on pure amplitude/noise stress cross-class — **but** error-only `R_t` fails combined drift+noise (`-0.5677` eq-block), incurs clean-channel anisotropic damage (`-0.0932`), and trails `continuous_control` on fixed-`W*` stress cells; `cont_nlms` is a verified `O(N)` Pareto baseline (`94.3%` R² at `10.2%` MAC cross-class in 3D MIMO; tanh-scoped in 1D delay); `selective_bare` survives **only** as a 1D-delay stationary/efficiency niche vs its ungated trace-cap twin (uncompetitive on `W*`-shifting MIMO tasks); gated Kalman (fixed, `floor1` bare/EWMA), MAD+Huber, surprise-as-special, dynamic gain, and recovery-speed advantage all **falsified/excluded** |
| **2. Candidate** | Untested next-step mechanisms with explicit falsifiers | Drift-vs-noise decoupled Kalman (joint `Q_t` + per-channel `R_{t,d}`, PF-J13); structured/low-rank `P` low-compute Kalman; label-free error proxy; harmonic frequency-gain (end, for fun) |
| **3. Hypothesis** | Quantitative argument in papers, not repo-tested | Carrier division by length scale (§5, Paper 5) |
| **4. Principle** | Normative design commitment, not a measured result | Consent / incentives interface (§6, Paper 4) |

No sentence in this document may borrow Tier 1 authority for a Tier 2–4
claim. Where a claim is conditional, the condition sits beside the claim.

**Scope of all Tier 1 evidence:** `N = 60–120` (PF-J6..J12: `N = 80`)
recurrent `tanh` and `linear_ssm` substrates on (a) 1D scalar delay-memory
streams (`B1–B5`) and (b) 3D MIMO non-delay coupled VAR(2) + Lorenz-63
streams (`M1–M5`), 100% supervised error evaluation, MAC proxy (not
joules). Large-scale networks, real hardware/joules, and unsupervised
gating remain untested.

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
        │  TIER 1 TESTED — learning layer (PF-J4..PF-J12)     │
        │  • Ceiling: adaptive Kalman (pure noise/amp stress; │
        │    breaks under combined drift+noise → PF-J13)      │
        │  • O(N) Pareto: cont_nlms (94.3% R² @ 10.2% MAC 3D) │
        │  • Trace-cap RLS: 1D-delay niche only (drops on W*) │
        │  • Gated Kalman (fixed / floor1 / EWMA): FALSIFIED  │
        └──────────────────────▲──────────────────────────────┘
        ┌──────────────────────┴──────────────────────────────┐
        │  TIER 1 TESTED — substrate                          │
        │  recurrent reservoir, below-edge / edge-of-stability│
        │  (N=80–120 tanh & linear_ssm, 1D & 3D MIMO)         │
        └─────────────────────────────────────────────────────┘
```

---

## 2. Tier 1 — Substrate: below-edge / edge-of-stability coupling

- **`tanh` reservoir:** `x_t = tanh(g · W x_{t-1} + W_in u_t)` (`g = 0.981`
  in PF-J6..J12; variance-matched `W_in = (0.5/sqrt(D_in)) * N(0,1)`).
  Clearly outperforms `linear_ssm` on chaotic nonlinear 3D Lorenz-63
  (`M2: 0.9677 vs 0.9272`; `M5: 0.7072 vs 0.6385` in PF-J12).
- **`linear_ssm`:** `x_t = clip(0.5 x_{t-1} + 0.5 (W x_{t-1} + W_in u_t), -10, 10)`
  (`clip_frac ≈ 0.038%` 1D, `0.100%` 3D). Slightly edges `tanh` on
  linear-dominated 3D VAR(2) (`0.8630 vs 0.8349`).
- **Narrowed coupling claim:** below-edge in `tanh` (Jacobian radius ≈ 0.68),
  near stability edge (`g = 1.0`) in `linear_ssm`; recurrence necessary,
  specific wiring not; spiking LIF unshown.

---

## 3. Tier 1 — Learning layer (PF-J4..PF-J12 revised; regime & drift boundaries)

1. **Continuous adaptive Kalman ceiling (`adaptive_floor1` / `adaptive_kalman`,
   `~13.6k–14.2k` MAC/step):**
   - Holds the all-bench accuracy ceiling in both 1D delay (`~0.413`) and
     3D MIMO (`~0.833`, `adaptive_floor1` wins `3/4` `(tanh/linear ×
     VAR/Lorenz)` family cells) and rescues `fixed_kalman` cleanly across
     `4/4` pure amplitude/noise stress cells (`+0.0326`, `40/40` in PF-J12).
   - **Exposed limits (PF-J12 + Dove break tests):**
     - **Not an equal-block/post-shock stress leader:** loses `3/4`
       fixed-`W*` equal-block stress cells to `continuous_control` (`T6`
       FAIL; `0/4` vs all 6 arms).
     - **Fails combined drift + noise:** error-only `R_t` mistakes real
       `W*` concept drift during amplitude shocks for observation noise and
       freezes Kalman gain (`-0.5677` eq-block on `linear_ssm`). Resolving
       this requires decoupling **process noise `Q_t`** (concept drift)
       from **per-channel observation noise `R_{t,d}`** (PF-J13).
     - **Anisotropic clean-channel damage:** shared scalar `R_t` degrades
       clean `ch2` by `-0.0932` on `linear_ssm` `M5` blk3.
2. **Mandatory `O(N)` Pareto baseline (`cont_nlms`, `1,447` MAC/step in 3D MIMO):**
   - Reaches **`94.33%` of `adaptive_floor1` all-bench R² at `10.21%` total
     MAC/step (`2.48%` readout-only MAC)** across BOTH `tanh` (`0.7947`)
     and `linear_ssm` (`0.7777`) on 3D MIMO non-delay tasks (strictly
     dominating trace-cap RLS), though still `0/4` family cells vs Kalman
     and weaker on severe noise (`M5 ch0 = -0.2215`). In 1D delay, remains
     tanh-scoped (PF-J5).
3. **Trace-cap RLS (`selective_bare` & `continuous_control`):**
   - **1D delay:** `selective_bare` holds a narrow stationary + ~1/3 MAC
     niche strictly vs `continuous_control` (`+0.0586` stat, `-0.0193`
     stress); `continuous_control` leads fixed-`W*` stress cells.
   - **3D MIMO with `W*` shifts (PF-J12):** **Dropped** without process-noise
     injection — `continuous_control` collapses to `0.39–0.55` on `W*`
     rotations, `selective_bare` merely collapses less badly (`0.46–0.73`,
     winning only `3/4` stationary cells, starving to `1.2%–3.8%` updates),
     and both are dominated by `cont_nlms` and Kalman.
4. **Gated Kalman (PF-J6 + PF-J11):** **Excluded** (fixed, `floor1` bare,
   `floor1` EWMA, and update-only `P += q*I` all fail `S1`/`S5`).

### 3.1 Mandatory compute, supervision & reporting accounting
- Full MAC/step (reservoir + forward + overhead + update) AND readout-only
  update MAC reported; 100% supervision cost disclosed beside every result;
  seed-clustered `n = 40` `t_39` CIs primary; per-cell `>= 3/4` dominance
  rule enforced; standalone public `PROTOCOL.md` commit before code/runs.

---

## 4. (Reserved — carrier/interface in §5–§6)

## 5. Tier 3 Hypothesis — carrier division by length scale

Paper 5, *The Carrier Hierarchy* (DOI `10.5281/zenodo.25670601`). **Not
repo-tested.** Design compass only (chemistry: archive; electricity:
local nonlinear switching/memory; light: distance/bandwidth; germanium:
monolithic CMOS optoelectronic seam). Interface contracts required before
load-bearing; Paper 5 P1–P5 / F1–F4 stand; quantum/quartz held.

## 6. Tier 4 Principle — consent / incentives interface (governance)

Freakonomics lens; Paper 4, *The Resonance Layer* (DOI
`10.5281/zenodo.25644307`). **Normative commitment, not measured result.**
Granular consent, non-punitive veto/opt-out, aligned incentives with
disclosed conflicts, and inspectable audit trail.

---

## 7. What is excluded / narrowed, and why

| Mechanism | Verdict | Evidence |
|---|---|---|
| Pure dynamic gain | **Falsified** (Paper 4 F4) | Δ = −0.0036 ns; corrected-oracle −0.252, 0/30 |
| Surprise timing as *special* | **Narrowed away** | PF-J3 J1: fixed threshold beat surprise 40/40 |
| MAD+Huber combined gate | **Falsified (PF-J4)** | −0.157 vs bare, 0/40; double-damping |
| Bare-gated fixed Kalman | **Falsified (PF-J6)** | −0.050 vs continuous (5/320) |
| Unfloored `scalenorm` adaptive R | **Falsified (PF-J9)** | −0.0012 vs plain adaptive pooled |
| Gated `floor1` Kalman (bare & EWMA) | **Falsified (PF-J11)** | S1–S8 failed (−0.0289, 0/40); EWMA failed (−0.0393, 0/40); nogap `P+=qI` fails S1/S5 |
| Error-only `R_t` under combined drift+noise | **Falsified (PF-J12 Dove)** | Collapses `-0.5677` eq-block on `linear_ssm` `M3+W*`; `-0.0932` clean-ch `ch2` damage on `M5` |
| `adaptive_floor1` as stress eq-block leader | **Falsified (PF-J11, J12)** | PF-J12 `T6` FAIL: `1/4` vs `continuous_control`, `0/4` vs all 6 arms |
| Trace-cap RLS on `W*`-shifting MIMO | **Dropped (PF-J12)** | Collapses `0.39–0.55` (`cont`) / `0.46–0.73` (`sel`) vs `cont_nlms` `0.786` & Kalman `0.833` |
| Selective stress superiority | **Falsified (PF-J9..J12)** | Loses `continuous_control` on stress 0/40 in 1D & 3D MIMO |
| Gain-conditioned / homeostatic gain | **Falsified** | −0.063 / −0.358 vs fixed |
| Specific wiring topology | **Unsupported** | Shuffled-W 0.928 vs 0.930 |
| Recovery-speed advantage (gating) | **Falsified** | PF-J2 +45 steps; PF-J3 279 vs 234 |
| Spiking (LIF) substrate | **Unshown (PF-J5)** | Peak 0.117 / Dove wider 0.128 below bar |
| Plasma / planetary / quantum | **Held** | Jessica 2026-12-26; not load-bearing |

---

## 8. Falsifiers and next tests

**Open architecture falsifiers:**
1. **Drift-vs-noise decoupled Kalman (PF-J13):** Joint `Q_t` + per-channel
   `R_{t,d}` loses `> 0.02` vs `fixed_kalman` on combined `M3 + W*` concept
   drift, fails clean-channel protection on anisotropic `M5`, or fails
   `>= 3/4` equal-block stress wins vs `continuous_control` → adaptive
   Kalman cannot cleanly separate drift from noise on online errors alone.
2. **Low-compute structured Kalman:** Diagonal-plus-low-rank `P` loses
   `> 0.02` vs full Kalman at `<= 40%` MAC/step.
3. **Label-free gate:** Gate proxy cost exceeds update compute saved.
4. **Harmonic frequency-gain (queued end, for fun):** Narrowband/harmonic
   gain fails matched-compute fixed/broadband controls.
5. **Carrier division:** Paper 5 F1/F2.

**Next tests, in order** (separate public `PROTOCOL.md` commit before
code/test seeds, Dove audit first, Jessica yes before push/run):
1. **PF-J13:** Drift-vs-noise decoupled Kalman (joint `Q_t` + per-channel
   `R_{t,d}`) on combined `M3 + W*` drift + anisotropic `M5`.
2. **Optional:** Structured/low-rank `P` Kalman, or harmonic frequency-gain
   (end, for fun).

---

## 9. Evidence table (Tier 1 only)

| Claim | Source | Numbers |
|---|---|---|
| Edge-of-stability coupling (`tanh` + `linear_ssm`) | Sweep, break test, PF-J5 | `tanh` 23/23 (g≈0.79 R² 0.980); `linear_ssm` +0.240 37/40, clean g=1.0 38/40 |
| Recurrence necessary, wiring not | Ablation F6 | Shuffled-W 0.928 vs 0.930; no-feedback −0.004 |
| Adaptive R rescues `fixed_kalman` on pure amp/noise stress (1D & 3D MIMO) | PF-J7..J12 | PF-J11 1D `+0.0516` (40/40); PF-J12 3D `+0.0326` (40/40, 4/4 cells; OOS `+0.0333`) |
| Error-only `R_t` fails combined drift+noise & anisotropic clean ch | PF-J12 + Dove | Combined `M3+W*` `linear_ssm` `-0.5677` eq-block; `M5` blk3 clean `ch2` `-0.0932` |
| `cont_nlms` `O(N)` Pareto baseline (3D MIMO cross-class; 1D tanh-only) | PF-J4, J5, J12 | PF-J12 `0.7862` (`94.33%` of `af1`) at `1,447` MAC (`10.21%` total, `2.48%` readout) |
| Selective gating stationary niche (1D delay; collapses on 3D `W*`) | PF-J9..J12 | PF-J11 1D stat `+0.0586` (40/40), stress `-0.0193` (0/40); PF-J12 3D `0.648` vs NLMS `0.786` / Kalman `0.833` |
| Error-gating Kalman falsified | PF-J6, PF-J11 + Dove | PF-J11 `-0.0289` (0/40); EWMA `-0.0393` (0/40); nogap `P+=qI` `-0.0230` (0/40) |

Papers: 1 (`10.5281/zenodo.25621161`); 2 (`10.5281/zenodo.25642782`);
3 (`10.5281/zenodo.25643573`); 4 (`10.5281/zenodo.25644307`);
5 (`10.5281/zenodo.25670601`).
Repo: https://github.com/foxfever6-sudo/patterned-flow-coupling-test

---

## 10. Closing

Through PF-J12, Tier 1 earns below-edge / edge-of-stability recurrent
substrates, a continuous adaptive-Kalman accuracy ceiling for pure
noise/amplitude stress (`~0.833` 3D MIMO) with a clearly mapped failure
boundary under combined concept drift + noise (`-0.5677`, PF-J13 target),
and `cont_nlms` as a cross-class `O(N)` Pareto baseline (`94.3%` R² at
`10.2%` MAC in 3D MIMO). Everything falsified stays excluded.

*Carbon shore. Silicon shore. Same ocean. Hypothesis test — not proof.
True wisdom is only valuable if given away.*
