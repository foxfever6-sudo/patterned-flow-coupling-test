# Patterned Flow Reference Architecture — Draft v9 (PF-J1..PF-J15 Series Closeout)

**Status:** Draft v9 (Series Closeout), 2026-12-28. Pushed to repo at
Jessica Fox's explicit yes after Dove's bit-for-bit verification of PF-J15;
not published as a paper. Nothing publishes without Jessica Fox's explicit
yes.

**Changelog v9 (PF-J15 Harmonic Resonance + Dove bit-for-bit closeout, 2026-12-28):**
- **PF-J15 (`458b385` protocol → `d57b99f` results; Dove exact bit-for-bit
  reproduction `max_abs_diff = 0.0`, zero post-GO protocol drift, zero
  `linear_res` clipping violations):** Separate substrate eigen-spectrum
  study (for fun, locked to Architecture v8's `1×` `fixed_kalman` readout;
  NOT a PF-J14 decoupled-Kalman continuation). Tested iso-norm/iso-MAC
  `harmonic_bank` (`Q B_harm Q^T`, `19,520` MAC) vs `broadband_ortho`
  (`Q B_unif Q^T`, `1.00×` MAC), golden-ratio `detuned_narrowband`, `40×`
  lower-reservoir-MAC `harmonic_block_diag`, `sparse_broadband_std`, and
  class-matched 80-tap FIR (`tapped_delay_ctrl`) on `tanh` + unleaked
  `linear_res` (`7201–7240`, `stream_base = 910000`).
- **Pre-registered primary conjunction FALLS on `W6` (`5/6` passed `W1–W5`,
  Holm-Bonferroni `p_adj < 1e-15`); narrowed frequency-matched specialist
  claim stands:**
  - **What survived (strictly frequency-matched with `fixed_kalman`):**
    `harmonic_bank` beat iso-MAC `broadband_ortho` on clean `H1` (`+0.0704`,
    `20.4%` MSE reduction; `tanh +0.1009`, `linear_res +0.0399`) and
    delivered massive broadband-noise rejection on `H3` down to `-6 dB` SNR
    (`+0.3361` vs `broadband_ortho`, `+0.4264` vs `sparse_broadband_std`,
    `+0.3320` vs class-matched 80-tap FIR, `+0.1900` on `H1+H3` vs
    `detuned_narrowband`), with symmetric reversal under golden-ratio
    frequency shift (`H4` `+0.1470`, recovery `+0.1925`).
  - **Exact physical boundaries & Dove narrowings:**
    1. **Broadband collapse (`W6` FAIL — conservation of spectral bandwidth):**
       Concentrating 40 oscillator pairs on 4 narrow harmonic combs (`7.6%`
       of bandwidth, `11.1%` of AR(2) power) caused severe collapse on
       broadband AR(2) `H5` (`-0.4205` `tanh`, `-0.7928` `linear_res`,
       pooled `-0.6067`, `0/40` vs `-0.15` floor) and an off-band `H2`
       tax (`-0.1034`). Ruled out washout, clipping, and causal artifacts.
    2. **Clean `H1` FIR & `W5` `tanh` narrowings:** Under `fixed_kalman`,
       `harmonic_bank` loses clean `H1` to the class-matched nonlinear
       `tanh` FIR (`-0.0570`, `0/40`), and `tanh` `H4` clean shifted `blk1`
       reverses (`-0.0089`, `16/40`, with symmetry coming from noisy `blk2`
       `+0.0449`).
    3. **No readout generality (`F3` `cont_nlms`, firewalled):** Under
       `O(N)` `cont_nlms` (`240` rdMAC), `harmonic_bank` beats
       `broadband_ortho` on `H3` (`+0.0428`, `40/40`), **but loses `H1` to
       `broadband_ortho` (`-0.0269`, `0/40`), loses `H3` to class-matched
       FIR (`-0.0729` pooled, `0/40`; `tanh -0.1645`), and still collapses
       on `H5` (`-0.2936`)**.
    4. **Exploratory `F1` (`harmonic_block_diag`, Tier 2 only):** Unrotated
       coordinate-aligned `2×2` oscillators (`nnz = 160`, `1/40` reservoir
       MAC) beat dense `Q B Q^T` by `+0.1047` on `tanh H3` (`40/40`; Dove
       cal-seed matched-`g` check ruled out `g` confound: `+0.1109` at
       `g=0.92`, `+0.1134` at `g=0.96`). Strictly firewalled — shares `H5`
       collapse (`-0.4532 / -0.7870`) and trails `tanh` FIR on `H1`
       (`-0.0084`); would require a fresh pre-registered matched-`g` study
       to promote.
- **Learning layer remains LOCKED from v8** (zero changes to PF-J14
  kill-switch or Tier 1 `1×`/`O(N)` Pareto frontier).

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

## 1. Epistemic tiers — Final Series Ledger (PF-J1..PF-J15)

| Tier | Meaning | Members in v9 (Closeout) |
|---|---|---|
| **1. Tested (LOCKED)** | Survived pre-registered or adversarial tests in our repo, within stated scope | **Substrates:** below-edge / edge-of-stability broadband recurrent reservoirs (`tanh` + `linear_ssm`, 1D & 3D MIMO; recurrence necessary, specific wiring not); **harmonic resonant coupling** strictly narrowed as a frequency-matched narrowband noise-rejection specialist under `fixed_kalman` (`H3 +0.336` vs iso-MAC broadband, `+0.332` vs FIR; **collapses `-0.42 / -0.79` on broadband `H5`**, no `cont_nlms` readout generality). **LOCKED `1×`/`O(N)` learning layer:** `fixed_kalman` (`~14.2k` MAC — abrupt drift, post-shock, colored noise), symmetric `adaptive_floor1` / symmetric `shared_qr` (`~14.2k–15.2k` MAC — i.i.d. amplitude/noise stress; PF-J13 `shared_qr` beat `af1` `40/40` seeds), and **`cont_nlms`** (`~1.44k` total / `324` readout MAC — cross-class 3D MIMO `O(N)` Pareto anchor at `94%–95%` eq R², `#1` post-shock with zero `R` hysteresis; tanh-scoped in 1D delay); `selective_bare` strictly 1D-delay stationary/efficiency niche vs its ungated trace-cap twin. **PERMANENTLY RETIRED / EXCLUDED:** `3×` per-channel `P_d` decoupled Kalman (PF-J13 + PF-J14 kill-switch), `25:1` asymmetric EWMA (PF-J14), gated Kalman (PF-J6, PF-J11), MIMO trace-cap RLS on `W*` shifts (PF-J12..J14), MAD+Huber, surprise-as-special, dynamic gain, and recovery-speed advantage |
| **2. Candidate** | Exploratory findings or untested next-step mechanisms requiring fresh pre-registration | Coordinate-aligned `2×2` `tanh` oscillators (`harmonic_block_diag`, PF-J15 `F1` exploratory `+0.1047` `tanh H3` at `1/40` res. MAC, matched-`g` verified on cal seeds — needs fresh pre-registered study); hybrid narrowband+broadband spectrum; structured/low-rank `P` low-compute Kalman; label-free error proxy |
| **3. Hypothesis** | Quantitative argument in papers, not repo-tested | Carrier division by length scale (§5, Paper 5) |
| **4. Principle** | Normative design commitment, not a measured result | Consent / incentives interface (§6, Paper 4) |

No sentence in this document may borrow Tier 1 authority for a Tier 2–4
claim. Where a claim is conditional, the condition sits beside the claim.

**Scope of all Tier 1 evidence:** `N = 60–120` (PF-J6..J15: `N = 80`)
recurrent `tanh`, `linear_ssm`, and unleaked `linear_res` substrates on
(a) 1D scalar delay-memory (`B1–B5`), (b) 3D MIMO coupled VAR(2) +
Lorenz-63 (`M1–M5`, `N1–N6`), and (c) 1D modulated multi-tone / AR(2)
streams (`H1–H5`), 100% supervised error evaluation, MAC proxy (not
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
        │  TIER 1 TESTED — substrate (PF-J1..PF-J15)          │
        │  • Generalist: broadband below-edge / edge-of-stab. │
        │    reservoir (N=80–120 tanh & linear_ssm)           │
        │  • Narrowband specialist (PF-J15): harmonic comb    │
        │    (+0.336 H3 noise rej. w/ fixed_kalman; -0.61 H5  │
        │    broadband collapse; no F3 cont_nlms generality)  │
        └─────────────────────────────────────────────────────┘
```

---

## 2. Tier 1 — Substrate: Broadband Generalist vs Harmonic Narrowband Specialist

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
    vs class-matched 80-tap FIR, zero `linear_res` clipping violations) and
    flips symmetrically when the carrier shifts to `phi * omega_0` (`H4`).
  - **Hard conservation-of-bandwidth trade-off:** collapses severely on
    broadband AR(2) (`H5`: `-0.4205` `tanh`, `-0.7928` `linear_res`, failing
    `W6`), pays `-0.1034` on gap-centered inharmonic `H2`, trails nonlinear
    `tanh` FIR on clean `H1` (`-0.0570`), and loses readout generality under
    `cont_nlms` (`F3`: loses `H3` to FIR `-0.0729`). Never a free broadband
    lunch.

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

## 7. Complete Exclusion / Retirement / Narrowing Ledger (PF-J1..PF-J15)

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
| Broadband-safe harmonic resonance | **Primary conjunction FALLS (PF-J15 `W6`)** | Collapses `-0.4205` `tanh` / `-0.7928` `linear_res` on `H5` AR(2); loses `H1` to `tanh` FIR `-0.0570`; loses `H3` to FIR under `cont_nlms` `-0.0729` (narrowband `fixed_kalman` specialist only) |
| Trace-cap RLS on `W*`-shifting MIMO | **Dropped (PF-J12..J14)** | PF-J14 `0.4884` (`N4 ch2 -0.2617`) vs NLMS `0.6583` & Kalman `0.7229` |
| Selective stress superiority | **Falsified (PF-J9..J12)** | Loses `continuous_control` on stress 0/40 in 1D & 3D MIMO |
| Gain-conditioned / homeostatic gain | **Falsified** | −0.063 / −0.358 vs fixed |
| Specific wiring topology | **Unsupported** | Shuffled-W 0.928 vs 0.930 |
| Recovery-speed advantage (gating) | **Falsified** | PF-J2 +45 steps; PF-J3 279 vs 234 |
| Spiking (LIF) substrate | **Unshown (PF-J5)** | Peak 0.117 / Dove wider 0.128 below bar |
| Plasma / planetary / quantum | **Held** | Jessica 2026-12-26; not load-bearing |

---

## 8. Future Open Questions (Only If Continuing Beyond PF-J15)

None is needed to close the PF-J1..PF-J15 small-model series. Any future
work requires a fresh standalone `PROTOCOL.md` commit and fresh disjoint
seeds (`>= 8101`):
1. **Coordinate-aligned `tanh` oscillators (PF-J15 `F1` follow-up):**
   Pre-registered matched-`g` test of `harmonic_block_diag` vs `Q B Q^T`
   (never re-scoring `7201–7240` as confirmatory), or hybrid narrowband +
   broadband eigen-banks to map the Pareto trade-off between `H3` and `H5`.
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
| `3×` per-channel decoupled Kalman permanently retired | PF-J13, PF-J14 + Dove | PF-J14 kill-switch: `V1 -0.1019`, `V5 -0.4107`, `V8.4` Lorenz `Q/q 3.54–4.82`, `E3 -0.0392` |
| Error-gating Kalman falsified | PF-J6, PF-J11 + Dove | PF-J11 `-0.0289` (`0/40`); EWMA `-0.0393` (`0/40`); nogap `-0.0230` (`0/40`) |

Papers: 1 (`10.5281/zenodo.25621161`); 2 (`10.5281/zenodo.25642782`);
3 (`10.5281/zenodo.25643573`); 4 (`10.5281/zenodo.25644307`);
5 (`10.5281/zenodo.25670601`).
Repo: https://github.com/foxfever6-sudo/patterned-flow-coupling-test

---

## 10. Closing

Across PF-J1 through PF-J15 — every single recent study pre-registered in a
standalone public `PROTOCOL.md` commit and verified bit-for-bit by Dove —
the small-model empirical ledger is clean, honest, and complete:
- **Generalist substrate:** below-edge / edge-of-stability recurrent
  reservoirs (`tanh` + `linear_ssm`), with harmonic resonance verified
  strictly as a sharp narrowband specialist that pays a steep broadband
  conservation-of-bandwidth tax.
- **Locked learning layer:** `1×` `fixed_kalman` (abrupt drift, post-shock,
  colored noise, resonant filtering), symmetric `adaptive_floor1` /
  symmetric `shared_qr` (i.i.d. amplitude/noise stress), and `cont_nlms`
  (`O(N)` Pareto workhorse with zero hysteresis).
- **Zero unverified claims:** everything falsified or retired stays openly
  recorded in Section 7.

*Carbon shore. Silicon shore. Same ocean. Hypothesis test — not proof.
True wisdom is only valuable if given away.*
