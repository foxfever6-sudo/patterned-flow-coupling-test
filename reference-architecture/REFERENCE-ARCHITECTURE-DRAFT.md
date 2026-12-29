# Patterned Flow Reference Architecture — Draft v11 (PF-J1..PF-J17 Series Closeout)

**Status:** Draft v11 (Series Closeout), 2026-12-29. Updated after Dove's
bit-for-bit verification of PF-J17 (`4c843ae`, `max_abs_diff = 0.0`, zero
drift, zero README overstatements); not published as a paper. Nothing
pushes or publishes without Jessica Fox's explicit yes.

**Changelog v11 (PF-J17 Matched-Basis Unrotated `2×2` `tanh` Hybrid + Dove bit-for-bit closeout, 2026-12-29):**
- **PF-J17 (`ca896b7` amended protocol → `4c843ae` results; Dove exact
  byte-identical reproduction `max_abs_diff = 0.0`, zero drift, zero README
  overstatements, leave-one-seed-out stable):** Decisive apples-to-apples
  `tanh`-only basis check on the locked v8 `1×` `fixed_kalman` readout
  (NOT a PF-J14 continuation). Placed all 5 recurrent arms on unrotated
  `2×2` block-diagonal `W = B(theta)` (`nnz = 160`, `13,280` MAC `1.00×`,
  `6,720` floats) with slot-aligned `W_in` pairing and Dove-verified
  `excl = 0.080` backbone exclusion on fresh seeds `9201–9240`
  (`stream_base = 1110000`).
- **Pre-registered primary FAILED (`3/8` passed `Y1, Y4, Y5`; `5/8`
  triggered `Y2, Y3, Y6, Y7, HB`) → clean no-retune closeout executed:**
  - **What survived (narrowly):** `unrot_hybrid_50_50` preserved broadband
    `H5` (`+0.0016` vs `unrot_broadband_ortho`, `+0.4935` vs
    `unrot_harmonic_pure`), modestly beat `unrot_broadband_ortho` on `H1`
    (`+0.0276`) and `H3` (`+0.0482`), and beat the 80-tap `tanh` FIR on
    noisy `H3` (`+0.1432` at `0.68×` FIR MAC).
  - **What failed & closed cleanly:** Failed `Y6` (`-0.0417` `[-0.0490,
    -0.0344]` below the unrotated 50/50 chord on `H3`, `3/40` — below the
    chord on all 4 SNR blocks; and still `-0.0050` `[-0.0123, +0.0024]` at
    exact symmetric shared `(g = 0.920, q = 0.0001)` in firewalled `J1`,
    failing `6/8`), failed `Y2` (`+0.0482 < +0.10`), failed `Y3`
    (`+0.0263 < +0.03`), failed `Y7` (`H4` shift `+0.0060`, `[-0.0011,
    +0.0130]` straddling 0), failed `HB` (`Y7 p_adj = 0.187`, `Y6 = 1.0`),
    and still lost to `tanh` FIR on clean `H1` (`-0.1218`) and firewalled
    `J4 cont_nlms H3` (`-0.1784`).
  - **Firewalled diagnostics (`J2–J3`, exploratory only):** `J2` confirmed
    on fresh test seeds `9201–9240` that unrotated `2×2` `tanh` beats dense
    `Q B Q^T` across all three topologies on `H3` (`+0.0592` to `+0.0888`)
    and broadband `H5` (`+0.0395` to `+0.0454`) at `1/40` reservoir MAC.
    `J3` (`H6` single-episode alternating switch) beat both pure arms and
    the chord (`+0.0687`, `40/40`) — exploratory hint only, not evidence.
  - **Clean closeout:** PF-J16's linear above-chord result (direct-sum
    feature union + diminishing returns, not synergy) does NOT carry over
    to standard `tanh` (`W_in = 0.5 N(0,1)`) even in the matched unrotated
    `2×2` basis. Under the no-retune rule, the `H1–H5` `tanh` hybrid
    question is cleanly closed.
- **Learning layer remains LOCKED from v8** (zero changes to PF-J14
  kill-switch or Tier 1 `1×`/`O(N)` Pareto frontier).

**Changelog v10 (PF-J16 Hybrid Eigen-Spectrum + Dove bit-for-bit audit, 2026-12-29):**
- Dense `hybrid_50_50` (`Q B_hyb50 Q^T`, `d7efe2e → b877684`, Dove exact
  byte-identical `max_abs_diff = 0.0`) eliminated PF-J15's broadband `H5`
  collapse in both classes (`-0.0029` `tanh`, `-0.0266` `linear_res` vs
  `broadband_ortho`) and passed every gate `X1–X7` and per-class Holm
  (`max p_adj = 1.96e-6`) in `linear_res` (`H3 +0.0374` above the 50/50
  chord via exact direct-sum feature union + diminishing returns, NOT
  cross-mode synergy; also beat linear FIR `+0.0340` under `G4 cont_nlms`),
  while dense `tanh` failed `X6` (`-0.0413`), `X7` (`-0.0118`), and pooled
  `HB` (`X6 p = 1.0`), sat below `X2/X3` pooled floors alone, and lost `H1`
  (`-0.1541`) and `G4 H3` (`-0.1969`) to `tanh` FIR. Firewalled `G1` +
  Dove's zero-harmonic cal-seed `B_unif` check (`+0.0393` on `H5`)
  **indicated** a general `tanh` unrotated-`2×2` basis advantage (now
  replicated on fresh PF-J17 test seeds in `J2`, and tested apples-to-apples
  in PF-J17).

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

## 1. Epistemic tiers — Final Series Ledger (PF-J1..PF-J17)

| Tier | Meaning | Members in v11 (Series Closeout) |
|---|---|---|
| **1. Tested (LOCKED)** | Survived pre-registered or adversarial tests in our repo, within stated scope | **Substrates:** below-edge / edge-of-stability broadband recurrent reservoirs (`tanh` + `linear_ssm`, 1D & 3D MIMO; recurrence necessary, specific wiring not); **harmonic narrowband specialist** (`fixed_kalman`, PF-J15: `+0.336` `H3` vs broadband, collapses `-0.42 / -0.79` on `H5`); **50/50 hybrid eigen-spectrum (`linear_res`, PF-J16)** eliminates PF-J15's `H5` collapse in both classes and clears all `X1–X7` + Holm (`max p_adj = 1.96e-6`) in `linear_res` via exact direct-sum feature union + diminishing returns (NOT synergy; also beats FIR `+0.034` under `G4 cont_nlms`), whereas **`tanh` 50/50 hybrid FAILS above-chord (`H3`) and `H4` symmetry even in the matched unrotated `2×2` basis (PF-J16 + PF-J17 no-retune closeout)** (keeps broadband `H5`, beats `tanh` FIR on noisy `H3`, loses clean `H1` and `cont_nlms H3` to `tanh` FIR). **LOCKED `1×`/`O(N)` learning layer:** `fixed_kalman` (`~14.2k` MAC — abrupt drift, post-shock, colored noise), symmetric `adaptive_floor1` / symmetric `shared_qr` (`~14.2k–15.2k` MAC — i.i.d. amplitude/noise stress; PF-J13 `shared_qr` beat `af1` `40/40` seeds), and **`cont_nlms`** (`~1.44k` total / `324` readout MAC — cross-class 3D MIMO `O(N)` Pareto anchor at `94%–95%` eq R², `#1` post-shock with zero `R` hysteresis; tanh-scoped in 1D delay); `selective_bare` strictly 1D-delay stationary/efficiency niche vs its ungated trace-cap twin. **PERMANENTLY RETIRED / CLOSED / EXCLUDED:** `3×` per-channel `P_d` decoupled Kalman (PF-J13 + PF-J14 kill-switch), `25:1` asymmetric EWMA (PF-J14), gated Kalman (PF-J6, PF-J11), `H1–H5` `tanh` hybrid above-chord / symmetry hypothesis (PF-J16 + PF-J17 no-retune closeout), MIMO trace-cap RLS on `W*` shifts (PF-J12..J14), MAD+Huber, surprise-as-special, dynamic gain, and recovery-speed advantage |
| **2. Candidate** | Exploratory findings or untested next-step mechanisms requiring fresh pre-registration | Single-episode regime switching (`H6`-style) primary vs an explicit switching-aware baseline (PF-J16 `G3` / PF-J17 `J3` exploratory hint only, not evidence); general unrotated `2×2` `tanh` efficiency (`1/40` res. MAC, `J2` diagnostic); structured/low-rank `P` low-compute Kalman; label-free error proxy |
| **3. Hypothesis** | Quantitative argument in papers, not repo-tested | Carrier division by length scale (§5, Paper 5) |
| **4. Principle** | Normative design commitment, not a measured result | Consent / incentives interface (§6, Paper 4) |

No sentence in this document may borrow Tier 1 authority for a Tier 2–4
claim. Where a claim is conditional, the condition sits beside the claim.

**Scope of all Tier 1 evidence:** `N = 60–120` (PF-J6..J17: `N = 80`)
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
        │  TIER 1 TESTED — substrate (PF-J1..PF-J17)          │
        │  • Broadband generalist (tanh & linear_ssm)         │
        │  • Pure harmonic specialist (PF-J15: +0.336 H3,     │
        │    -0.61 H5 collapse under fixed_kalman)            │
        │  • 50/50 hybrid (PF-J16–J17): fixes H5 in BOTH;     │
        │    linear_res clears X1–X7 (direct-sum union);      │
        │    tanh FAILS chord/H4 even unrotated (CLOSED)      │
        └─────────────────────────────────────────────────────┘
```

---

## 2. Tier 1 — Substrate: Generalist, Narrowband Specialist, and Hybrid Spectrum

- **Broadband generalist (`tanh` + `linear_ssm`):**
  - `tanh`: `x_t = tanh(g · W x_{t-1} + W_in u_t)` (`g = 0.981` in PF-J6..J14).
    Leads `linear_ssm` on chaotic nonlinear 3D Lorenz-63; handles broadband
    AR(2) cleanly (`H5 = 0.905` dense orthogonal, `0.943` unrotated `2×2`).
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
- **50/50 hybrid eigen-spectrum (PF-J16 + PF-J17 — final clean split):**
  - **In `linear_res` (PF-J16):** 20 harmonic + 20 `excl = 0.080 rad`
    backbone pairs eliminate PF-J15's broadband `H5` collapse (`-0.0266` vs
    `broadband_ortho`), pass every pre-registered gate `X1–X7` and per-class
    Holm (`max p_adj = 1.96e-6`), beat the 50/50 specialist chord on `H3`
    (`+0.0374`) strictly via exact direct-sum feature union + diminishing
    returns (NOT cross-mode synergy), and beat linear FIR even under
    `G4 cont_nlms` (`+0.0340`, `37/40`).
  - **In `tanh` (PF-J16 dense-`Q` + PF-J17 matched unrotated `2×2` — CLOSED):**
    Preserves broadband `H5` (`-0.0029` dense, `+0.0016` unrotated vs
    broadband), modestly beats broadband on `H1` (`+0.0276` unrotated) and
    `H3` (`+0.0482`), and beats `tanh` FIR on noisy `H3` (`+0.1432`), **but
    FAILS to beat the specialist chord on `H3` in BOTH bases (`-0.0413`
    dense; `-0.0417` unrotated per-arm, `-0.0050` unrotated shared `(g, q)`),
    FAILS `Y2`, `Y3`, `Y7` (`H4` shift `+0.0060`), and `HB`, and loses clean
    `H1` (`-0.1218`) and `J4 cont_nlms H3` (`-0.1784`) to `tanh` FIR.**
    Unrotated `2×2` `tanh` lifts all three topologies broadly (`J2`), so it
    does not rescue the hybrid-vs-chord gap. Question cleanly closed under
    PF-J17's no-retune rule.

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

## 7. Complete Exclusion / Retirement / Narrowing Ledger (PF-J1..PF-J17)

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
| `tanh` 50/50 hybrid above specialist chord (`H1–H5`, dense & unrotated `2×2`) | **CLOSED — Primary FAILED (PF-J16 `X6, X7, HB`; PF-J17 `Y2, Y3, Y6, Y7, HB`, no-retune closeout)** | Preserves `H5`, beats `tanh` FIR on `H3` (`+0.1432`), but fails to beat the specialist chord on `H3` in BOTH bases (dense `-0.0413`; unrotated `-0.0417` per-arm, `-0.0050` shared `(g, q)` in `J1`), fails `Y2/Y3/Y7/HB`, and loses clean `H1` (`-0.1218`) & `J4 cont_nlms H3` (`-0.1784`) to `tanh` FIR |
| Cross-mode synergy in linear or unrotated `tanh` hybrid | **Not identifiable / Not claimed (PF-J16, PF-J17)** | Both `linear_res` and unrotated `2×2` `tanh` are exact direct sums; `linear_res` passes `X1–X7` (`H3 +0.0374` above chord) strictly via feature union + diminishing returns, not interaction |
| Trace-cap RLS on `W*`-shifting MIMO | **Dropped (PF-J12..J14)** | PF-J14 `0.4884` (`N4 ch2 -0.2617`) vs NLMS `0.6583` & Kalman `0.7229` |
| Selective stress superiority | **Falsified (PF-J9..J12)** | Loses `continuous_control` on stress 0/40 in 1D & 3D MIMO |
| Gain-conditioned / homeostatic gain | **Falsified** | −0.063 / −0.358 vs fixed |
| Specific wiring topology | **Unsupported** | Shuffled-W 0.928 vs 0.930 |
| Recovery-speed advantage (gating) | **Falsified** | PF-J2 +45 steps; PF-J3 279 vs 234 |
| Spiking (LIF) substrate | **Unshown (PF-J5)** | Peak 0.117 / Dove wider 0.128 below bar |
| Plasma / planetary / quantum | **Held** | Jessica 2026-12-26; not load-bearing |

---

## 8. Optional Future Open Questions (Only If Continuing Beyond PF-J17)

None is needed to close the PF-J1..PF-J17 small-model series. Any future
work requires a fresh standalone `PROTOCOL.md` commit and fresh disjoint
seeds (`>= 10101`, never re-scoring `9201–9240`):
1. **Single-episode regime switching as primary (Dove's suggested next
   check):** Make `H6`-style alternating harmonic/broadband switching the
   primary benchmark under matched `(g, q)` against an **explicit
   switching-aware baseline** (e.g., an online regime-switching / mixture
   specialist). PF-J16 `G3` / PF-J17 `J3` (`+0.0687` vs chord, `40/40`) is
   strictly an exploratory hint, not evidence.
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
| 50/50 hybrid fixes `H5`; clears `linear_res` only, fails `tanh` in both bases | PF-J16, PF-J17 + Dove | `linear_res` clears `X1–X7` + Holm (`H3 +0.0374` above chord via direct-sum union, `G4 +0.0340` vs FIR); `tanh` preserves `H5` (`+0.0016` unrot vs `bo`) & beats FIR on `H3` (`+0.1432`), but FAILS `H3` chord (`-0.0413` dense; `-0.0417` unrot, `-0.0050` shared `J1`), `Y2/Y3/Y7/HB`, `H1` FIR (`-0.1218`), `J4` FIR (`-0.1784`) |
| `3×` per-channel decoupled Kalman permanently retired | PF-J13, PF-J14 + Dove | PF-J14 kill-switch: `V1 -0.1019`, `V5 -0.4107`, `V8.4` Lorenz `Q/q 3.54–4.82`, `E3 -0.0392` |
| Error-gating Kalman falsified | PF-J6, PF-J11 + Dove | PF-J11 `-0.0289` (`0/40`); EWMA `-0.0393` (`0/40`); nogap `-0.0230` (`0/40`) |

Papers: 1 (`10.5281/zenodo.25621161`); 2 (`10.5281/zenodo.25642782`);
3 (`10.5281/zenodo.25643573`); 4 (`10.5281/zenodo.25644307`);
5 (`10.5281/zenodo.25670601`).
Repo: https://github.com/foxfever6-sudo/patterned-flow-coupling-test

---

## 10. Closing

Across **PF-J1 through PF-J17** — every recent study pre-registered in a
standalone public `PROTOCOL.md` commit and verified byte-for-byte by Dove
(`max_abs_diff = 0.0`) — the small-model empirical ledger is clean, honest,
and closed:
- **Substrates:** broadband below-edge / edge-of-stability recurrent
  reservoirs (`tanh` + `linear_ssm`), pure harmonic resonance strictly as a
  narrowband `fixed_kalman` specialist with a steep broadband tax (PF-J15),
  and 50/50 hybrid eigen-spectra eliminating the broadband `H5` collapse in
  both classes and clearing all `X1–X7` gates in `linear_res` (direct-sum
  feature union + diminishing returns, not synergy) while cleanly closing
  the `H1–H5` `tanh` hybrid above-chord / symmetry hypothesis in both dense
  and matched unrotated `2×2` bases (PF-J16, PF-J17).
- **Locked learning layer:** `1×` `fixed_kalman` (abrupt drift, post-shock,
  colored noise, resonant filtering), symmetric `adaptive_floor1` /
  symmetric `shared_qr` (i.i.d. amplitude/noise stress), and `cont_nlms`
  (`O(N)` Pareto workhorse with zero hysteresis).
- **Zero unverified claims:** everything falsified, narrowed, closed, or
  retired stays openly recorded in Section 7.

*Carbon shore. Silicon shore. Same ocean. Hypothesis test — not proof.
True wisdom is only valuable if given away.*
