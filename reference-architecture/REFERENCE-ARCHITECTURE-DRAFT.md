# Patterned Flow Reference Architecture — Draft v10 (PF-J1..PF-J16 Closeout)

**Status:** Draft v10, 2026-12-29. Updated after Dove's bit-for-bit
verification of PF-J16 (`b877684`, `max_abs_diff = 0.0`, 0 mismatches);
not published as a paper. Nothing pushes or publishes without Jessica
Fox's explicit yes.

**Changelog v10 (PF-J16 Hybrid Eigen-Spectrum + Dove bit-for-bit audit, 2026-12-29):**
- **PF-J16 (`d7efe2e` amended protocol → `b877684` results; Dove exact
  byte-identical reproduction `max_abs_diff = 0.0`, 0 mismatches, 0 lines
  protocol drift, zero `linear_res` clipping violations):** Substrate
  eigen-spectrum study (locked to v8's `1×` `fixed_kalman` readout; NOT a
  PF-J14 decoupled-Kalman continuation). Tested iso-norm/iso-MAC
  `hybrid_50_50` (20 harmonic pairs + 20 symmetric `excl = 0.080 rad`
  excluded-backbone pairs, `Q B_hyb50 Q^T`, `19,520` MAC) vs `hybrid_30_70`,
  `detuned_hybrid_50_50`, `harmonic_pure`, `broadband_ortho`,
  `hybrid_block_diag` (`1/40` res. MAC), and class-matched 80-tap FIR on
  `tanh` + `linear_res` (`8201–8240`, `stream_base = 1010000`).
- **Pre-registered primary FAILED (`5/8` passed `X1–X5`; `3/8` triggered
  `X6, X7, HB`) — sharp `linear_res` vs `tanh` basis split:**
  - **What survived:** `hybrid_50_50` **completely fixed PF-J15's
    broadband `H5` collapse in both classes** (`-0.0029` `tanh`, `-0.0266`
    `linear_res` vs `broadband_ortho`; `+0.8981` rescue over
    `harmonic_pure`), retained strong pooled `H3` noise rejection
    (`+0.1763` vs `broadband_ortho`, `+0.1817` vs class-matched FIR), beat
    both pure specialists `40/40` on alternating `H6` (`G3`), and **passed
    every gate `X1–X7` and per-class Holm (`max p_adj = 1.96e-6`) inside
    `linear_res`** (`H3 +0.0374` above the 50/50 specialist chord via
    exact direct-sum feature union + diminishing-returns saturation — NOT
    cross-mode interaction synergy).
  - **Exact boundaries & Dove audit narrowings:**
    1. **Dense `tanh` failure (`X6, X7, HB`) and broader `tanh` weakness:**
       Dense `Q B Q^T` `tanh` failed `X6` (`H3 -0.0413`, `0/40`), failed
       `X7` (`H4` shift `-0.0118`, `12/40`), caused pooled `HB` to fail
       (`X6 p = 1.0`, while `X1–X5, X7 <= 9.5e-11`), fell below the pooled
       floors on `X2` (`+0.0318 < +0.10`) and `X3` (`+0.0141 < +0.03`) on
       its own (carried only by pooling with `linear_res`), and lost clean
       `H1` to `tanh` FIR (`-0.1541`). Dove cal-seed checks ruled out
       `(g, q)` mismatch, backbone asymmetry, and `blk0` carry-over.
    2. **Readout generality split (`G4` `cont_nlms`, firewalled):** Under
       `O(N)` `cont_nlms`, `hybrid_50_50` beat `broadband_ortho` (`+0.0361`)
       and rescued `H5` (`+0.4133`), **but lost `H1` (`-0.0739`) and pooled
       `H3` (`-0.0814`) to class-matched FIR** — driven entirely by `tanh`
       (`-0.1969`), whereas `linear_res` beat FIR (`+0.0340`, `37/40`).
    3. **General `tanh` unrotated-`2×2` basis effect (`G1`, Tier 2 only):**
       At matched `(g, q)` in `tanh`, unrotated `hybrid_block_diag` beat
       dense `hybrid_50_50` on all 5 benchmarks (`H1 +0.0355`, `H2 +0.0204`,
       `H3 +0.0768`, `H4 shift +0.0579`, `H5 +0.0449`, `35–40/40`), and
       Dove's zero-harmonic cal-seed `B_unif` check (`+0.0393` on `H5`)
       proved this is a **general `tanh` unrotated-`2×2` basis advantage
       over dense `Q`**, NOT hybrid-specific cross-saturation isolation.
       Comparing unrotated `block_diag` against a rotated specialist chord
       is invalid (`+0.0140 < +0.02` at own cal); testing whether an
       unrotated `tanh` hybrid beats an unrotated specialist chord requires
       fresh pre-registered PF-J17.
- **Learning layer remains LOCKED from v8** (zero changes to PF-J14
  kill-switch or Tier 1 `1×`/`O(N)` Pareto frontier).

**Changelog v9 (PF-J15 Harmonic Resonance + Dove bit-for-bit audit, 2026-12-28):**
Pure narrowband `harmonic_bank` cleared `W1–W5` (`+0.3361` `H3` vs
`broadband_ortho`, `+0.3320` vs FIR, `p_holm < 1e-15`) under `fixed_kalman`
but failed `W6` via severe broadband `H5` collapse (`-0.4205` `tanh`,
`-0.7928` `linear_res`), lost `H1` to `tanh` FIR (`-0.0570`), and lost
`F3 cont_nlms H3` to FIR (`-0.0729`).

**Changelog v8 (PF-J14 kill-switch + Dove bit-for-bit audit, 2026-12-28):**
Permanently retired `3×` per-channel `P_d` decoupled Kalman and `25:1`
asymmetric EWMA after PF-J14 failed `4/9` (`V1, V3, V5, V8`); locked Tier 1
learning layer to `fixed_kalman` / symmetric `adaptive_floor1` / symmetric
`shared_qr` + `cont_nlms`.

**Changelog v7 / v6 / v5 / v4 / v3 / v2 (PF-J4..PF-J13, 2026-12-27–28):**
Demoted PF-J13 `3×` decoupled Kalman (`4/8` fail); verified 3D MIMO
`cont_nlms` `O(N)` Pareto (`94.3%` at `10.2%` MAC, PF-J12); falsified
gated Kalman (PF-J6, PF-J11) and MAD+Huber (PF-J4); verified `linear_ssm`
edge-of-stability transfer (PF-J5); narrowed `selective_bare` strictly to
1D stationary/efficiency vs its ungated trace-cap twin; spiking LIF unshown.

**Framing (Ananta / ChatGPT, adopted by Jessica 2026-12-27):** We are not
searching for a mythical perfect intelligence. We are searching for the
statistically optimal configuration supported by experimental evidence.

**Honest line (standing, Jessica 2026-12-25):** Patterned Flow is a serious,
testable question with stated falsifiers and an honest map/territory limit.
It is not proven. This architecture is an engineering hypothesis assembled
from small-model evidence, not a claim about consciousness, and not yet
evidence about large-scale AI systems.

---

## 1. Epistemic tiers — Series Ledger (PF-J1..PF-J16)

| Tier | Meaning | Members in v10 |
|---|---|---|
| **1. Tested (LOCKED)** | Survived pre-registered or adversarial tests in our repo, within stated scope | **Substrates:** below-edge / edge-of-stability broadband recurrent reservoirs (`tanh` + `linear_ssm`, 1D & 3D MIMO; recurrence necessary, specific wiring not); **harmonic narrowband specialist** (`fixed_kalman`, PF-J15: `+0.336` `H3` vs broadband, collapses `-0.42 / -0.79` on `H5`); **50/50 hybrid eigen-spectrum (`linear_res`, PF-J16)** eliminates PF-J15's `H5` collapse in both classes (`-0.003 / -0.027` vs broadband) and passes all `X1–X7` + Holm (`max p_adj = 1.96e-6`) in `linear_res` via direct-sum feature union + diminishing returns (NOT synergy; also beats FIR under `G4 cont_nlms` `+0.034`), while **dense-`Q` `tanh` hybrid FAILS `X6, X7, HB`**, falls below `X2/X3` pooled floors alone, and trails `tanh` FIR on `H1` (`-0.154`) and `G4 H3` (`-0.197`). **LOCKED `1×`/`O(N)` learning layer:** `fixed_kalman` (`~14.2k` MAC — abrupt drift, post-shock, colored noise), symmetric `adaptive_floor1` / symmetric `shared_qr` (`~14.2k–15.2k` MAC — i.i.d. amplitude/noise stress; PF-J13 `shared_qr` beat `af1` `40/40` seeds), and **`cont_nlms`** (`~1.44k` total / `324` readout MAC — cross-class 3D MIMO `O(N)` Pareto anchor at `94%–95%` eq R², `#1` post-shock with zero `R` hysteresis; tanh-scoped in 1D delay); `selective_bare` strictly 1D-delay stationary/efficiency niche vs its ungated trace-cap twin. **PERMANENTLY RETIRED / EXCLUDED:** `3×` per-channel `P_d` decoupled Kalman (PF-J13 + PF-J14 kill-switch), `25:1` asymmetric EWMA (PF-J14), gated Kalman (PF-J6, PF-J11), MIMO trace-cap RLS on `W*` shifts (PF-J12..J14), MAD+Huber, surprise-as-special, dynamic gain, and recovery-speed advantage |
| **2. Candidate** | Exploratory findings or untested next-step mechanisms requiring fresh pre-registration | **Matched-basis unrotated `2×2` `tanh` hybrid** (PF-J15 `F1` + PF-J16 `G1` show a general `tanh` advantage for unrotated `2×2` blocks over dense `Q` across all 5 benchmarks at `1/40` res. MAC — requires fresh pre-registered apples-to-apples PF-J17 vs unrotated specialist chord); structured/low-rank `P` low-compute Kalman; label-free error proxy |
| **3. Hypothesis** | Quantitative argument in papers, not repo-tested | Carrier division by length scale (§5, Paper 5) |
| **4. Principle** | Normative design commitment, not a measured result | Consent / incentives interface (§6, Paper 4) |

No sentence in this document may borrow Tier 1 authority for a Tier 2–4
claim. Where a claim is conditional, the condition sits beside the claim.

**Scope of all Tier 1 evidence:** `N = 60–120` (PF-J6..J16: `N = 80`)
recurrent `tanh`, `linear_ssm`, and unleaked `linear_res` substrates on
(a) 1D scalar delay-memory (`B1–B5`), (b) 3D MIMO coupled VAR(2) +
Lorenz-63 (`M1–M5`, `N1–N6`), and (c) 1D modulated multi-tone / AR(2)
streams (`H1–H6`), 100% supervised error evaluation, MAC proxy (not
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
        │  TIER 1 LOCKED — learning layer (PF-J4..PF-J14)     │
        │  • 1× Kalman: fixed_kalman (drift & colored noise)  │
        │    + sym adaptive_floor1 / sym shared_qr (i.i.d.)   │
        │  • O(N) Pareto: cont_nlms (1.44k MAC; 94-95% eq R²; │
        │    #1 post-shock, zero R hysteresis)                │
        │  • RETIRED: 3× per-ch Q+R (PF-J14 kill-switch),     │
        │    25:1 asym EWMA, gated Kalman, MIMO trace-cap RLS │
        └──────────────────────▲──────────────────────────────┘
        ┌──────────────────────┴──────────────────────────────┐
        │  TIER 1 TESTED — substrate (PF-J1..PF-J16)          │
        │  • Broadband generalist (tanh & linear_ssm)         │
        │  • Pure harmonic specialist (PF-J15: +0.336 H3,     │
        │    -0.61 H5 collapse under fixed_kalman)            │
        │  • 50/50 hybrid (PF-J16): fixes H5 in BOTH classes; │
        │    linear_res passes X1–X7 (direct-sum union);      │
        │    dense-Q tanh FAILS X6/X7 (PF-J17 unrotated next) │
        └─────────────────────────────────────────────────────┘
```

---

## 2. Tier 1 — Substrate: Generalist, Narrowband Specialist, and Hybrid Spectrum

- **Broadband generalist (`tanh` + `linear_ssm`):**
  - `tanh`: `x_t = tanh(g · W x_{t-1} + W_in u_t)` (`g = 0.981` in PF-J6..J14).
    Leads `linear_ssm` on chaotic nonlinear 3D Lorenz-63; handles broadband
    AR(2) cleanly (`H5 = 0.905` iso-MAC orthogonal, `0.868` sparse).
  - `linear_ssm`: `x_t = clip(0.5 x_{t-1} + 0.5 (W x_{t-1} + W_in u_t), -10, 10)`
    (`clip_frac ≈ 0.038%–0.124%`). Edges `tanh` on linear-dominated VAR(2).
  - Narrowed coupling claim: below-edge in `tanh`, near stability edge
    (`g = 1.0`) in `linear_ssm`; recurrence necessary, specific wiring not;
    spiking LIF unshown (PF-J5).
- **Harmonic narrowband specialist (PF-J15, narrowed):**
  - Concentrating orthogonal `2×2` eigen-pairs around `[1, 2, 3, 4] * omega_0`
    delivers massive noise rejection on frequency-matched harmonic signals
    under `fixed_kalman` (`H3 +0.3361` vs iso-MAC `broadband_ortho`, `+0.3320`
    vs class-matched 80-tap FIR, zero `linear_res` clipping violations),
    at the direct cost of broadband AR(2) collapse (`H5`: `-0.4205` `tanh`,
    `-0.7928` `linear_res`, failing `W6`) and no `cont_nlms` readout
    generality (`F3 -0.0729` vs FIR).
- **50/50 hybrid eigen-spectrum (PF-J16, sharp linear vs dense-`tanh` split):**
  - Splitting `N = 80` into 20 harmonic pairs + 20 `excl = 0.080 rad`
    broadband backbone pairs **completely eliminates PF-J15's broadband `H5`
    collapse in both classes** (`-0.0029` `tanh`, `-0.0266` `linear_res` vs
    `broadband_ortho`; `+0.8981` over `harmonic_pure`) and crushes both pure
    specialists `40/40` on alternating `H6` (`G3`).
  - **In `linear_res`:** passes every pre-registered gate `X1–X7` and
    per-class Holm (`max p_adj = 1.96e-6`), beating the 50/50 specialist
    chord on `H3` (`+0.0374`) via exact direct-sum feature union +
    diminishing returns (not cross-mode synergy), and beats linear FIR even
    under `G4 cont_nlms` (`+0.0340`, `37/40`).
  - **In dense-`Q` `tanh`:** **FAILS `X6` (`-0.0413`, `0/40`), `X7`
    (`-0.0118`, `12/40`), and pooled `HB`**, falls below the `X2`/`X3`
    pooled floors alone (`+0.0318`, `+0.0141`), loses clean `H1` to `tanh`
    FIR (`-0.1541`), and loses `G4 cont_nlms H3` to FIR (`-0.1969`).
    Unrotated `2×2` blocks (`G1`) improve `tanh` broadly across all 5
    benchmarks (including zero-harmonic `H5`), motivating an apples-to-apples
    unrotated-basis `tanh` test (PF-J17, Tier 2).

---

## 3. Tier 1 — LOCKED Learning Layer (PF-J4..PF-J14 Final Configuration)

1. **`1×`-MAC Continuous Kalman (`~14.2k–15.2k` MAC/step, `~6.6k–6.9k` floats):**
   - **`fixed_kalman` (`14,158` MAC):** Default under abrupt combined concept
     drift (`N3`), post-shock recovery (`0.7120`), colored AR(1) observation
     noise (`N6: 0.7732`, `40/40`), and resonant narrowband filtering (PF-J15).
     Zero variance-EWMA hysteresis.
   - **Symmetric `adaptive_floor1` / symmetric `shared_qr` (`14,166` /
     `15,223` MAC):** Preferred specifically under pure i.i.d. amplitude or
     observation-noise shocks (`N4`, `M3`, `M5`, `B3`, `B5`). PF-J13's
     *symmetric* `shared_qr` beat `adaptive_floor1` `40/40` seeds at `1.07×`
     MAC without asymmetric `N3` collapse.
2. **`O(N)` Pareto Anchor (`cont_nlms`, `1,442–1,447` total / `324` readout MAC, `240` floats):**
   - Cross-class 3D MIMO workhorse: **`94.3%`** all-bench R² (PF-J12) and
     **`94.1%–94.8%`** equal-block R² (PF-J13/J14) at `~10%` of `1×` Kalman
     MAC (`2.5%` readout MAC), and **`#1` post-shock recovery (`0.7168`)**
     with zero hysteresis. Tanh-scoped in 1D delay (PF-J5); weaker on severe
     i.i.d. noise (`N4 ch0`) and resonant narrowband FIR comparisons (`F3`).
3. **Permanently Retired / Excluded:** `3×` per-channel `P_d` decoupled
   Kalman (PF-J14 kill-switch), `25:1` asymmetric EWMA (PF-J14), gated
   Kalman (PF-J6, PF-J11), and MIMO trace-cap RLS on `W*` shifts
   (PF-J12..J14; retained solely as a 1D-delay stationary/efficiency niche).

### 3.1 Mandatory compute, supervision & reporting accounting
- Full MAC/step + readout-only MAC + `memory_floats` disclosed; 100% error
  supervision disclosed; seed-clustered `n = 40` `t_39` CIs + Holm-Bonferroni
  when testing multiple directional gates; standalone public `PROTOCOL.md`
  commit before code/runs.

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

## 7. Complete Exclusion / Retirement / Narrowing Ledger (PF-J1..PF-J16)

| Mechanism | Verdict | Evidence |
|---|---|---|
| Pure dynamic gain | **Falsified** (Paper 4 F4) | Δ = −0.0036 ns; corrected-oracle −0.252, 0/30 |
| Surprise timing as *special* | **Narrowed away** | PF-J3 J1: fixed threshold beat surprise 40/40 |
| MAD+Huber combined gate | **Falsified (PF-J4)** | −0.157 vs bare, 0/40; double-damping |
| Bare-gated fixed Kalman | **Falsified (PF-J6)** | −0.050 vs continuous (5/320) |
| Unfloored `scalenorm` adaptive R | **Falsified (PF-J9)** | −0.0012 vs plain adaptive pooled |
| Gated `floor1` Kalman (bare & EWMA) | **Falsified (PF-J11)** | S1–S8 failed (−0.0289, 0/40); EWMA failed (−0.0393); nogap fails S1/S5 |
| Error-only `R_t` under combined drift+noise | **Falsified (PF-J12 Dove)** | Collapses `-0.5677` eq-block on `linear_ssm` `M3+W*`; `-0.0932` clean `ch2` |
| `3×` per-channel `Q+R` decoupled Kalman | **PERMANENTLY RETIRED (PF-J13 + PF-J14 kill-switch)** | PF-J13 `4/8` fail; PF-J14 `4/9` fail (`V1 -0.1019`, `V5 -0.4107`, `V8.4` Lorenz residual `Q/q = 3.54–4.82`, `E3` colored `-0.0392`); beaten on `stress_eq` by `1×` `fixed_kalman` |
| `25:1` asymmetric variance EWMA | **RETIRED (PF-J14)** | Over-inflates `N3` blk3 `R = 44–54`; wrecks `shared_qr` (`-0.1142` `N3_eq` vs `af1`) |
| Broadband-safe pure harmonic resonance | **Primary conjunction FALLS (PF-J15 `W6`)** | Collapses `-0.4205` `tanh` / `-0.7928` `linear_res` on `H5` AR(2); loses `H1` to `tanh` FIR `-0.0570`; loses `H3` to FIR under `cont_nlms` `-0.0729` (narrowband `fixed_kalman` specialist only) |
| Dense-`Q` `tanh` 50/50 hybrid above specialist chord | **Primary FAILED (PF-J16 `X6, X7, HB`)** | Fixes `H5` (`-0.0029` vs `bo`), but dense `tanh` fails `X6` (`-0.0413`, `0/40`), `X7` (`-0.0118`, `12/40`), sits below `X2/X3` pooled floors alone (`+0.0318/+0.0141`), loses `H1` (`-0.1541`) & `G4 H3` (`-0.1969`) to `tanh` FIR; `G1` is a general unrotated-basis `tanh` effect (not hybrid-specific isolation) |
| Cross-mode synergy in linear hybrid | **Not identifiable / Not claimed (PF-J16)** | `linear_res` passes `X1–X7` (`H3 +0.0374` above chord), but `Q B Q^T` is an exact direct sum — gain comes from feature union + diminishing returns, not interaction |
| Trace-cap RLS on `W*`-shifting MIMO | **Dropped (PF-J12..J14)** | PF-J14 `0.4884` (`N4 ch2 -0.2617`) vs NLMS `0.6583` & Kalman `0.7229` |
| Selective stress superiority | **Falsified (PF-J9..J12)** | Loses `continuous_control` on stress 0/40 in 1D & 3D MIMO |
| Gain-conditioned / homeostatic gain | **Falsified** | −0.063 / −0.358 vs fixed |
| Specific wiring topology | **Unsupported** | Shuffled-W 0.928 vs 0.930 |
| Recovery-speed advantage (gating) | **Falsified** | PF-J2 +45 steps; PF-J3 279 vs 234 |
| Spiking (LIF) substrate | **Unshown (PF-J5)** | Peak 0.117 / Dove wider 0.128 below bar |
| Plasma / planetary / quantum | **Held** | Jessica 2026-12-26; not load-bearing |

---

## 8. Decisive Next Check & Future Open Questions (Beyond PF-J16)

Any follow-up requires a fresh standalone `PROTOCOL.md` commit and fresh
disjoint seeds (`>= 9101`, never re-scoring `8201–8240`):
1. **PF-J17 — Matched-basis unrotated `2×2` `tanh` hybrid (Dove's decisive
   check):** Put EVERY recurrent arm in `tanh` on unrotated `2×2`
   block-diagonal `W = B(theta)` (`nnz = 160`, `1/40` reservoir MAC,
   `13,280` total MAC) under the exact same matched calibration & `(g, q)`
   rule, and test whether an unrotated `tanh` hybrid beats the **unrotated**
   50/50 specialist chord on `H3` and `H5` and restores `H4` symmetry above
   `+0.02` (with rotated `Q B Q^T` anchors retained only in a firewalled
   basis-comparison diagnostic).
2. **Low-compute structured Kalman:** Diagonal-plus-low-rank `P` at `<= 40%`
   MAC/step.
3. **Label-free proxy / hardware joules / Paper 5 carrier division (`F1/F2`).**

---

## 9. Evidence Table (Tier 1 Verified Facts Only)

| Claim | Source | Numbers |
|---|---|---|
| Edge-of-stability coupling (`tanh` + `linear_ssm`) | Sweep, break test, PF-J5 | `tanh` 23/23 (`g≈0.79 R² 0.980`); `linear_ssm` `+0.240` `37/40`, clean `g=1.0` `38/40` |
| Recurrence necessary, wiring not | Ablation F6 | Shuffled-W `0.928` vs `0.930`; no-feedback `−0.004` |
| `1×` `fixed_kalman` leads abrupt drift + colored noise | PF-J13, PF-J14 + Dove | PF-J14 `stress_eq 0.6947` (`+0.0104` vs `3×` primary at `1/2.88` MAC); `N6` colored `0.7732` (`40/40`) |
| Symmetric `shared_qr` / `adaptive_floor1` lead i.i.d. noise stress | PF-J7..J13 + Dove | PF-J12 `+0.0326` (`40/40`); PF-J13 sym `shared_qr` beats `af1` `40/40` (`+0.0032` all, `+0.0277` post) |
| `cont_nlms` `O(N)` Pareto anchor (zero `R` hysteresis) | PF-J4, J5, J12..J14 | `94.1%–94.8%` eq/all R² at `~10%` of `1×` Kalman MAC (`324` rdMAC); `#1` post-shock (`0.7168`) |
| Harmonic resonance = narrowband specialist (broadband tax) | PF-J15 + Dove | `fixed_kalman`: `H3 +0.3361` vs `bo`, `+0.3320` vs FIR (`p_holm < 1e-15`), `H1 +0.0704` vs `bo` (`-0.0570` vs `tanh` FIR), `H5 -0.4205 / -0.7928` collapse (`W6` fail); `F3` `cont_nlms` loses `H3` to FIR `-0.0729` |
| 50/50 hybrid fixes `H5` collapse; passes `linear_res` only | PF-J16 + Dove | Fixes `H5` (`-0.0029` `tanh`, `-0.0266` `lin` vs `bo`; `+0.8981` vs `hp`); `linear_res` clears `X1–X7` + Holm (`H3 +0.0374` above chord via direct-sum union, `G4 cont_nlms +0.0340` vs FIR); dense `tanh` FAILS `X6 -0.0413`, `X7 -0.0118`, `X2/X3` floors alone, `H1 -0.1541` & `G4 -0.1969` vs FIR |
| `3×` per-channel decoupled Kalman permanently retired | PF-J13, PF-J14 + Dove | PF-J14 kill-switch: `V1 -0.1019`, `V5 -0.4107`, `V8.4` Lorenz `Q/q 3.54–4.82`, `E3 -0.0392` |
| Error-gating Kalman falsified | PF-J6, PF-J11 + Dove | PF-J11 `-0.0289` (`0/40`); EWMA `-0.0393` (`0/40`); nogap `-0.0230` (`0/40`) |

Papers: 1 (`10.5281/zenodo.25621161`); 2 (`10.5281/zenodo.25642782`);
3 (`10.5281/zenodo.25643573`); 4 (`10.5281/zenodo.25644307`);
5 (`10.5281/zenodo.25670601`).
Repo: https://github.com/foxfever6-sudo/patterned-flow-coupling-test

---

## 10. Closing

Across PF-J1 through PF-J16 — every recent study pre-registered in a
standalone public `PROTOCOL.md` commit and verified bit-for-bit by Dove —
the small-model empirical ledger is clean, honest, and cumulative:
- **Substrates:** broadband below-edge / edge-of-stability recurrent
  reservoirs (`tanh` + `linear_ssm`), pure harmonic resonance strictly as
  a narrowband `fixed_kalman` specialist with a steep broadband tax
  (PF-J15), and 50/50 hybrid eigen-spectra solving the broadband `H5`
  collapse in both classes and clearing all `X1–X7` gates in `linear_res`
  (direct-sum union, not synergy) while dense-`Q` `tanh` fails `X6/X7`
  (pointing cleanly to matched-basis unrotated `2×2` `tanh` in PF-J17).
- **Locked learning layer:** `1×` `fixed_kalman` (abrupt drift, post-shock,
  colored noise, resonant filtering), symmetric `adaptive_floor1` /
  symmetric `shared_qr` (i.i.d. amplitude/noise stress), and `cont_nlms`
  (`O(N)` Pareto workhorse with zero hysteresis).
- **Zero unverified claims:** everything falsified, narrowed, or retired
  stays openly recorded in Section 7.

*Carbon shore. Silicon shore. Same ocean. Hypothesis test — not proof.
True wisdom is only valuable if given away.*
