# Patterned Flow Reference Architecture — Draft v8 (Learning Layer Locked)

**Status:** Draft v8, 2026-12-28. Updated locally after PF-J14 + Dove
bit-for-bit audit confirming the permanent kill-switch (pending Jessica's
explicit yes to push); not published as a paper. Nothing publishes without
Jessica Fox's explicit yes.

**Changelog v8 (PF-J14 kill-switch executed + Dove bit-for-bit audit, 2026-12-28):**
- **PF-J14 (`09f1351` protocol → `2b66f84` results; Dove bit-for-bit exact
  reproduction, kill-switch confirmed):** Final kill-switched test of `3×`
  per-channel decoupled Kalman (`decoupled_perch_qr`, `40,837` MAC = `2.88×`
  `af1`, `19,686` floats) with asymmetric `alpha_down = 0.05`, deadband
  linear `d_frac` (`beta = 0.10`, `null_hi = 4/19 ≈ 0.210526`, `eta_q = 49.0`),
  `50`-step `V8.1` window, absolute late-blk4 `R < 3.0`, and hard `V9`
  compute bar (`>= +0.015` `stress_eq` over matched `shared_qr`) on fresh
  seeds `6201–6240` (`stream_base = 810000`).
- **PERMANENT KILL-SWITCH EXECUTED — Primary FAILED (`5/9` passed `V2, V4,
  V6, V7, V9`; `4/9` triggered `V1, V3, V5, V8`):**
  - `3×` per-channel `P_d` drift-vs-noise decoupled Kalman AND `25:1`
    asymmetric EWMA are **PERMANENTLY RETIRED** (no further retries on
    per-channel `Q/R` tuning).
  - **Three decisive empirical findings locking the retirement:**
    1. **`25:1` asymmetric EWMA over-inflated `N3` blk3 `R` (`44–54`):**
       Although asymmetric `alpha_down = 0.05` flushed late-blk4 `R` cleanly
       (`< 1.54` everywhere), `alpha_asym = 0.002` collapsed `s_ref_asym_d`
       `~8×`, freezing `W_out[:, 0]` during `N3` blk3 (`amp = 4` + `C2`) and
       worsening `N3_eq` (`-0.1019` vs `fixed_kalman`, `0/40`; `lin N3 blk4`
       `-0.4107`; asymmetric `shared_qr` `-0.4625`).
    2. **Fundamental online gradient-coherence confounder (`V8.1` + `V8.4`
       + `E3`):** Under `null_hi = 4/19`, white-noise `Q` restraint was exact
       (`N4 ch0 Q/q = 1.000 / 1.009`), yet VAR step drift still under-fired
       (`N4 ch2 w50 = 1.04 / 1.22`, `tanh N3 = 1.33`) **while clean
       stationary chaotic Lorenz-63 (`N5` late blk4) FALSELY fired
       `Q/q = 3.54 / 4.82`** because deterministic nonlinear approximation
       error aligns persistently with `x_t` — and colored AR(1) noise (`E3`)
       still degraded it `-0.0392` below `fixed_kalman` (`0/40`).
    3. **Compute dominance by `1×` `fixed_kalman`:** `fixed_kalman`
       (`14,158` MAC) beat `decoupled_perch_qr` (`40,837` MAC) on pooled
       `stress_eq` (`0.6947` vs `0.6843`, `-0.0104`) and all-bench equal-block
       R² (`0.7629` vs `0.7609`) at **`1/2.88` MAC**.
- **Tier 1 Learning Layer LOCKED (`1×` Kalman + `O(N)` NLMS Pareto):**
  - **`fixed_kalman` (`~14.2k` MAC):** Default `1×` ceiling for abrupt
    combined concept drift, post-shock recovery, and colored observation
    noise (zero variance-EWMA hysteresis).
  - **Symmetric `adaptive_floor1` / symmetric `shared_qr` (`~14.2k–15.2k`
    MAC):** Preferred `1×` adaptive variants specifically for i.i.d.
    amplitude/observation-noise stress (symmetric `shared_qr` from PF-J13
    beat `adaptive_floor1` `40/40` seeds at `1.07×` MAC without asymmetric
    `N3` collapse; explicit boundaries: degrades under combined drift+amp
    and colored noise).
  - **`cont_nlms` (`~1.44k` total / `324` readout MAC):** Mandatory `O(N)`
    Pareto anchor (`94.1%–94.8%` equal-block R² in 3D MIMO at `~10%` of `1×`
    Kalman MAC, `#1` overall post-shock recovery `0.7168` in PF-J14 due to
    zero covariance/variance hysteresis; tanh-scoped in 1D delay).
- **Next test queued (end, for fun — strict falsifiers):** **PF-J15**
  Harmonic Resonance (frequency-specific recurrent coupling vs exact
  iso-norm/iso-MAC broadband and mistuned narrowband controls).

**Changelog v7 (PF-J13 + Dove bit-for-bit audit, 2026-12-28):** Demoted
PF-J13 `3×` per-channel `d_frac^2` decoupled Kalman (`4/8` fail); elevated
symmetric `shared_qr` + `cont_nlms` Pareto; queued kill-switched PF-J14.

**Changelog v6 (PF-J12 + Dove audit, 2026-12-28):** First 3D MIMO test
(`8577243` → `08e8794`, `max_abs_diff = 0.0`); `cont_nlms` promoted
cross-class in 3D MIMO; trace-cap RLS dropped on `W*`-shifting MIMO.

**Changelog v5 / v4 / v3 / v2 (PF-J4..PF-J11, 2026-12-27–28):** Gated
Kalman (PF-J6, PF-J11) and MAD+Huber (PF-J4) falsified; `linear_ssm`
edge-of-stability transfer (PF-J5); spiking LIF unshown; Claude control
narrowed `selective_bare` to 1D stationary+efficiency niche.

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

| Tier | Meaning | Members in v8 |
|---|---|---|
| **1. Tested (LOCKED)** | Survived pre-registered or adversarial tests in our repo, within stated scope | Below-edge / edge-of-stability recurrent substrates (`tanh` + `linear_ssm`, 1D & 3D MIMO); recurrence necessary, specific wiring not; **LOCKED `1×`/`O(N)` learning layer**: `fixed_kalman` (`~14.2k` MAC — abrupt drift, post-shock, colored noise), symmetric `adaptive_floor1` / symmetric `shared_qr` (`~14.2k–15.2k` MAC — i.i.d. amplitude/noise stress; PF-J13 `shared_qr` beat `af1` `40/40` seeds), and **`cont_nlms`** (`~1.44k` total / `324` readout MAC — cross-class 3D MIMO `O(N)` Pareto anchor at `94%–95%` eq R², `#1` post-shock with zero `R` hysteresis; tanh-scoped in 1D delay); `selective_bare` strictly 1D-delay stationary/efficiency niche vs its ungated trace-cap twin; **PERMANENTLY RETIRED / EXCLUDED**: `3×` per-channel `P_d` decoupled Kalman (PF-J13 + PF-J14 kill-switch), `25:1` asymmetric EWMA (PF-J14), gated Kalman (PF-J6, PF-J11), MIMO trace-cap RLS on `W*` shifts (PF-J12..J14), MAD+Huber, surprise-as-special, dynamic gain, and recovery-speed advantage |
| **2. Candidate** | Untested next-step mechanisms with explicit falsifiers | **PF-J15 (for fun, strict falsifiers):** Harmonic resonance — frequency-specific recurrent gain vs exact iso-norm/iso-MAC broadband & mistuned narrowband controls; optional future: structured/low-rank `P` low-compute Kalman, label-free error proxy |
| **3. Hypothesis** | Quantitative argument in papers, not repo-tested | Carrier division by length scale (§5, Paper 5) |
| **4. Principle** | Normative design commitment, not a measured result | Consent / incentives interface (§6, Paper 4) |

No sentence in this document may borrow Tier 1 authority for a Tier 2–4
claim. Where a claim is conditional, the condition sits beside the claim.

**Scope of all Tier 1 evidence:** `N = 60–120` (PF-J6..J14: `N = 80`)
recurrent `tanh` and `linear_ssm` substrates on (a) 1D scalar delay-memory
streams (`B1–B5`) and (b) 3D MIMO non-delay coupled VAR(2) + Lorenz-63
streams (`M1–M5`, `N1–N6`), 100% supervised error evaluation, MAC proxy
(not joules). Large-scale networks, real hardware/joules, and unsupervised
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
        │  TIER 1 TESTED — substrate                          │
        │  recurrent reservoir, below-edge / edge-of-stability│
        │  (N=80–120 tanh & linear_ssm, 1D & 3D MIMO)         │
        │  [Tier 2 fun test queued: PF-J15 harmonic resonance]│
        └─────────────────────────────────────────────────────┘
```

---

## 2. Tier 1 — Substrate: below-edge / edge-of-stability coupling

- **`tanh` reservoir:** `x_t = tanh(g · W x_{t-1} + W_in u_t)` (`g = 0.981`
  in PF-J6..J14; variance-matched `W_in = (0.5/sqrt(D_in)) * N(0,1)`).
  Leads `linear_ssm` on chaotic nonlinear 3D Lorenz-63.
- **`linear_ssm`:** `x_t = clip(0.5 x_{t-1} + 0.5 (W x_{t-1} + W_in u_t), -10, 10)`
  (`clip_frac ≈ 0.038%` 1D, `0.054%–0.124%` 3D). Edges `tanh` on
  linear-dominated 3D VAR(2).
- **Narrowed coupling claim:** below-edge in `tanh`, near stability edge
  (`g = 1.0`) in `linear_ssm`; recurrence necessary, specific wiring not;
  spiking LIF unshown; harmonic/frequency-specific spectrum untested
  (queued in PF-J15).

---

## 3. Tier 1 — LOCKED Learning Layer (PF-J4..PF-J14 Final Configuration)

After 11 pre-registered learning-layer experiments (PF-J4 through PF-J14),
the learning layer is **locked** to a clean 2-tier Pareto frontier:

1. **`1×`-MAC Continuous Kalman (`~14.2k–15.2k` MAC/step, `~6.6k–6.9k` floats):**
   - **`fixed_kalman` (`14,158` MAC):** Primary default under abrupt
     combined concept drift (`N3`), post-shock recovery (`0.7120`), and
     colored AR(1) observation noise (`N6: 0.7732` vs `0.7340` decoupled,
     `40/40` seeds). Zero variance-EWMA hysteresis.
   - **Symmetric `adaptive_floor1` / symmetric `shared_qr` (`14,166` /
     `15,223` MAC):** Preferred specifically under pure i.i.d. amplitude or
     observation-noise shocks (`N4`, `M3`, `M5`, `B3`, `B5`). PF-J13's
     *symmetric* `shared_qr` beat `adaptive_floor1` on `40/40` seeds across
     every benchmark (`+0.0032` all, `+0.0103` `N3_eq`, `+0.0277` post) at
     `1.07×` MAC — whereas PF-J14's `25:1` asymmetric EWMA wrecked `shared_qr`
     on `N3` (`-0.1142` vs `af1`) and is permanently retired.
2. **`O(N)` Pareto Anchor (`cont_nlms`, `1,442–1,447` total / `324` readout MAC, `240` floats):**
   - Cross-class 3D MIMO workhorse: **`94.3%`** all-bench R² in PF-J12,
     **`94.1%–94.8%`** equal-block R² in PF-J13/J14 at `~10%` of `1×` Kalman
     MAC (`2.5%` readout MAC), and **`#1` overall post-shock recovery
     (`0.7168` in PF-J14, `0.7204` in PF-J13)** with zero hysteresis.
     Weakest on severe i.i.d. observation noise (`N4 ch0 -0.298`). In 1D
     delay, remains tanh-scoped (PF-J5).
3. **Permanently Retired / Excluded Mechanisms:**
   - **`3×` per-channel `P_d` decoupled Kalman (PF-J13 + PF-J14 kill-switch):**
     Retired permanently. Online gradient coherence cannot separate concept
     drift from persistent nonlinear approximation error (Lorenz `N5` blk4
     `Q/q = 3.54–4.82`) or colored noise (`E3` `-0.0392`), while `fixed_kalman`
     beats it on `stress_eq` at `1/2.88` MAC.
   - **`25:1` asymmetric EWMA (PF-J14):** Retired (`N3` blk3 `R = 44–54`
     over-inflation, collapsing `N3` blk4 to `-0.4107` / `-0.4625`).
   - **Gated Kalman (PF-J6, PF-J11):** Excluded (bare, EWMA, and nogap all fail).
   - **Trace-cap RLS on `W*`-shifting MIMO (PF-J12..J14):** Dropped (`0.4884`
     vs `0.723` Kalman / `0.658` NLMS); retained only as a 1D-delay
     stationary/efficiency niche vs its ungated twin.

### 3.1 Mandatory compute, supervision & reporting accounting
- Full MAC/step (reservoir + forward + overhead + update) AND readout-only
  MAC reported; 100% error supervision disclosed; seed-clustered `n = 40`
  `t_39` CIs primary; per-cell dominance floors enforced; standalone public
  `PROTOCOL.md` commit before code/runs.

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

## 7. What is permanently retired / excluded / narrowed, and why

| Mechanism | Verdict | Evidence |
|---|---|---|
| Pure dynamic gain | **Falsified** (Paper 4 F4) | Δ = −0.0036 ns; corrected-oracle −0.252, 0/30 |
| Surprise timing as *special* | **Narrowed away** | PF-J3 J1: fixed threshold beat surprise 40/40 |
| MAD+Huber combined gate | **Falsified (PF-J4)** | −0.157 vs bare, 0/40; double-damping |
| Bare-gated fixed Kalman | **Falsified (PF-J6)** | −0.050 vs continuous (5/320) |
| Unfloored `scalenorm` adaptive R | **Falsified (PF-J9)** | −0.0012 vs plain adaptive pooled |
| Gated `floor1` Kalman (bare & EWMA) | **Falsified (PF-J11)** | S1–S8 failed (−0.0289, 0/40); EWMA failed (−0.0393); nogap fails S1/S5 |
| Error-only `R_t` under combined drift+noise | **Falsified (PF-J12 Dove)** | Collapses `-0.5677` eq-block on `linear_ssm` `M3+W*`; `-0.0932` clean `ch2` |
| `3×` per-channel `Q+R` decoupled Kalman | **PERMANENTLY RETIRED (PF-J13 + PF-J14 kill-switch)** | PF-J13 `4/8` fail; PF-J14 `4/9` fail (`V1 -0.1019`, `V5 -0.4107` lin N3 blk4, `V8.4` Lorenz residual `Q/q = 3.54–4.82`, `E3` colored `-0.0392`); beaten on `stress_eq` by `1×` `fixed_kalman` |
| `25:1` asymmetric variance EWMA | **RETIRED (PF-J14)** | Over-inflates `N3` blk3 `R = 44–54`; wrecks `shared_qr` (`-0.1142` `N3_eq` vs `af1`) |
| Trace-cap RLS on `W*`-shifting MIMO | **Dropped (PF-J12..J14)** | PF-J14 `0.4884` (`N4 ch2 -0.2617`) vs NLMS `0.6583` & Kalman `0.7229` |
| Selective stress superiority | **Falsified (PF-J9..J12)** | Loses `continuous_control` on stress 0/40 in 1D & 3D MIMO |
| Gain-conditioned / homeostatic gain | **Falsified** | −0.063 / −0.358 vs fixed |
| Specific wiring topology | **Unsupported** | Shuffled-W 0.928 vs 0.930 |
| Recovery-speed advantage (gating) | **Falsified** | PF-J2 +45 steps; PF-J3 279 vs 234 |
| Spiking (LIF) substrate | **Unshown (PF-J5)** | Peak 0.117 / Dove wider 0.128 below bar |
| Plasma / planetary / quantum | **Held** | Jessica 2026-12-26; not load-bearing |

---

## 8. Open Falsifiers and Next Test (For Fun)

1. **PF-J15 — Harmonic Resonance (frequency-specific recurrent gain vs matched broadband, for fun):**
   Harmonic-locked orthogonal reservoir (`Q B_harm Q^T`) fails to beat
   exact iso-norm/iso-MAC broadband (`Q B_unif Q^T`), mistuned narrowband
   (`detuned_narrowband`), or an `N = 80` non-recurrent `tapped_delay_ctrl`
   on envelope-modulated harmonic tracking + broadband-noise rejection
   (`H1, H3`), OR fails to exhibit the expected symmetric selectivity-vs-
   brittleness reversal under off-resonance frequency shifts (`H4`).
2. **Optional future:** Structured/low-rank `P` low-compute Kalman,
   label-free error proxy, or Paper 5 carrier division (`F1/F2`).

---

## 9. Evidence table (Tier 1 only)

| Claim | Source | Numbers |
|---|---|---|
| Edge-of-stability coupling (`tanh` + `linear_ssm`) | Sweep, break test, PF-J5 | `tanh` 23/23 (`g≈0.79 R² 0.980`); `linear_ssm` `+0.240` `37/40`, clean `g=1.0` `38/40` |
| Recurrence necessary, wiring not | Ablation F6 | Shuffled-W `0.928` vs `0.930`; no-feedback `−0.004` |
| `1×` `fixed_kalman` leads abrupt drift + colored noise | PF-J13, PF-J14 + Dove | PF-J14 `stress_eq 0.6947` (`+0.0104` vs `3×` primary at `1/2.88` MAC); `N6` colored `0.7732` (`40/40`) |
| Symmetric `shared_qr` / `adaptive_floor1` lead i.i.d. noise stress | PF-J7..J13 + Dove | PF-J12 `+0.0326` (`40/40`); PF-J13 sym `shared_qr` beats `af1` `40/40` (`+0.0032` all, `+0.0277` post) |
| `cont_nlms` `O(N)` Pareto anchor (zero `R` hysteresis) | PF-J4, J5, J12..J14 | `94.1%–94.8%` eq/all R² at `~10%` of `1×` Kalman MAC (`324` rdMAC); `#1` post-shock (`0.7168`) |
| `3×` per-channel decoupled Kalman retired | PF-J13, PF-J14 + Dove | PF-J14 kill-switch: `V1 -0.1019`, `V5 -0.4107`, `V8.4` Lorenz `Q/q 3.54–4.82`, `E3 -0.0392` |
| Error-gating Kalman falsified | PF-J6, PF-J11 + Dove | PF-J11 `-0.0289` (`0/40`); EWMA `-0.0393` (`0/40`); nogap `-0.0230` (`0/40`) |

Papers: 1 (`10.5281/zenodo.25621161`); 2 (`10.5281/zenodo.25642782`);
3 (`10.5281/zenodo.25643573`); 4 (`10.5281/zenodo.25644307`);
5 (`10.5281/zenodo.25670601`).
Repo: https://github.com/foxfever6-sudo/patterned-flow-coupling-test

---

## 10. Closing

Through PF-J14, the Patterned Flow learning layer is cleanly locked to its
verified `1×`/`O(N)` Pareto frontier: `fixed_kalman` (abrupt drift,
post-shock, colored noise), symmetric `adaptive_floor1` / symmetric
`shared_qr` (i.i.d. amplitude/noise stress), and `cont_nlms` (`O(N)` workhorse
with zero hysteresis). Everything falsified — including `3×` per-channel
decoupled Kalman after PF-J14's binding kill-switch — is permanently retired.
With the learning layer settled, PF-J15 tests harmonic resonance for fun
with the same strict falsifier discipline.

*Carbon shore. Silicon shore. Same ocean. Hypothesis test — not proof.
True wisdom is only valuable if given away.*
