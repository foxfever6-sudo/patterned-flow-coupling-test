# Patterned Flow Reference Architecture — Draft v7

**Status:** Draft v7, 2026-12-28. Updated locally after PF-J13 + Dove
bit-for-bit audit (pending Jessica's explicit yes to push); not published
as a paper. Nothing publishes without Jessica Fox's explicit yes.

**Changelog v7 (PF-J13 drift-vs-noise decoupled Kalman + Dove bit-for-bit audit, 2026-12-28):**
- **PF-J13 (`690f62c` protocol → `e5e1225` results; Dove bit-for-bit exact
  reproduction):** Tested per-channel drift-vs-noise decoupled Kalman
  (`decoupled_perch_qr`, `3× P_d`, `40,835` MAC = `2.88×` `adaptive_floor1`,
  `19,686` floats) on 3D MIMO simultaneous drift+amplitude (`N3`),
  orthogonal cross-channel noise vs clean drift (`N4`), Lorenz
  ramp+sign-flip+heavy-tail (`N5`), and firewalled colored AR(1) noise
  (`E3`, `N6_colored_ar1_diag`, `phi = 0.7`) on fresh seeds `5201–5240`.
- **Demoted — Primary FAILED (`4/8` passed `U2, U4, U6, U7`; `4/8` triggered
  `U1, U3, U5, U8`; firewalled `E1–E3` cannot rescue):**
  - **What survived:** Per-channel `(P_d, R_{t,d})` eliminated PF-J12's
    anisotropic clean-channel collateral damping (`U2` PASS: `N4 ch2`
    `+0.0028` vs `fixed_kalman`, `+0.0233` vs `adaptive_floor1`), swept
    `continuous_control` (`U6` PASS: `4/4` family, `6/6` stress eq), passed
    stationary safety (`U4` PASS), and passed factorial isolation (`U7`
    PASS: `+0.0332` vs `perch_r_only` on `N3_eq`, `+0.0212` vs `shared_qr`
    on `N4 ch2`).
  - **Why it failed (`U1, U3, U5, U8`) and is demoted:**
    1. **Starved drift `Q`-boost (`U8.1` FAIL):** Squared coherence
       `d_frac^2` under `beta = 0.05` protected white-noise restraint
       (`U8.2` PASS: `N4 ch0 Q/q = 1.066 / 1.074`) but crushed abrupt-drift
       `Q/q` down to `1.01–1.03` (vs `> 1.5`), failing to re-inflate `P`
       under combined drift+amplitude shifts.
    2. **Post-shock `R` hysteresis (`U1, U3, U5` FAIL):** `linear_ssm`
       calibrated `alpha = 0.002` (lower grid edge, `tau = 500` steps),
       leaving `R_{t,0} = 12.57` in late `N3` blk4 (`15.64` on `N5`) and
       causing a `-0.2989` collapse vs `fixed_kalman` on `lin N3 blk4`
       (`U1`: `N3_eq -0.0418` vs `fixed`, `0/40`; `U5`: `0/4` `{N3, N5}`
       post-shock wins; `U3`: `3/6` stress eq vs `fixed`).
    3. **Colored-noise boundary confirmed (`E3`):** On AR(1) colored noise
       (`phi = 0.7`), gradient coherence misclassified correlated noise as
       drift (`Q_{t,0}/q = 3.584`), dropping `decoupled_perch_qr` `-0.0358`
       below `fixed_kalman` (`0/40` seeds).
    4. **Unearned `2.88×` MAC overhead:** Overall `stress_eq` margin of
       `decoupled_perch_qr` (`40,835` MAC) over `1×` `shared_qr` (`15,223`
       MAC) was only `+0.0081` (`0.6289` vs `0.6229` on `N3_eq`), too thin
       to justify nearly tripling `O(N^2)` covariance compute and memory.
- **Pareto frontier sharpened — `shared_qr` (`1×` MAC) + `cont_nlms` (`O(N)`):**
  - **`shared_qr` (`15,223` total / `14,104` readout MAC, `1.07×` `af1`):**
    Although it also failed PF-J13's full primary (`6/8` triggered), it beat
    `adaptive_floor1` on **`40/40` seeds across every benchmark** (`+0.0032`
    all, `+0.0052` eq, `+0.0103` `N3_eq`, `+0.0119` `N5_eq`, `+0.0277`
    post-shock) and won `2/4` family cells (both VAR) at `1×` `P` cost.
  - **`cont_nlms` (`1,443` total / `324` readout MAC, `0.10×` `af1` / `0.035×`
    primary):** Reached `94.1%` of primary equal-block R² (`0.7219 / 0.7675`)
    and **beat `decoupled_perch_qr` on `N3_eq` (`+0.0160`, `31/40`) and
    `stress_post` (`+0.0429`, `37/40`; `#1` arm on `N3` blk4 at `0.5705`)**
    because stateless `O(N)` updates suffer zero post-shock `R` hysteresis.
- **Final kill-switched test queued (PF-J14):** One final test of `3×`
  per-channel `decoupled_perch_qr` fixing both diagnosed PF-J13 defects
  (asymmetric `alpha_down = 0.05`, deadband linear `d_frac` at `beta = 0.10`,
  `null_hi = 0.15789`, `ratio` cap `10`, absolute `R < 3` late blk4, AND a
  hard compute-value bar `>= +0.015` `stress_eq` over matched `shared_qr`).
  **Explicit kill-switch:** if PF-J14 fails, permanently retire `3×`
  per-channel `P_d` and lock the learning layer to the `shared_qr` +
  `cont_nlms` Pareto frontier.

**Changelog v6 (PF-J12 3D MIMO non-delay + Dove clean-room & bit-for-bit audit, 2026-12-28):**
- First 3D MIMO test (`8577243` → `08e8794`, `max_abs_diff = 0.0`); `adaptive_floor1`
  failed only `T6` (`7/8` pass); `cont_nlms` promoted to cross-class `O(N)`
  Pareto (`94.3%` R² at `10.2%` MAC); trace-cap RLS dropped on `W*`-shifting
  MIMO; Dove break tests exposed combined drift+noise collapse (`-0.5677`)
  and anisotropic clean-channel damage (`-0.0932`).

**Changelog v5 (PF-J6..PF-J11 + audits, 2026-12-28):** Gated fixed Kalman
(PF-J6) and gated `floor1` (PF-J11, bare/EWMA/nogap) falsified; Claude
control narrowed `selective_bare` strictly to 1D stationary+efficiency vs
its ungated twin; standalone `PROTOCOL.md` commit discipline hardened.

**Changelog v4 / v3 / v2 (PF-J4..J5, 2026-12-27):** `linear_ssm`
edge-of-stability transfer (+0.240); spiking LIF unshown; MAD+Huber
falsified; epistemic tiers separated.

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

| Tier | Meaning | Members in v7 |
|---|---|---|
| **1. Tested** | Survived pre-registered or adversarial tests in our repo, within stated scope | Below-edge / edge-of-stability coupling (`tanh` + `linear_ssm`, 1D & 3D MIMO); recurrence necessary, specific wiring not; **`1×`-MAC Kalman + `O(N)` NLMS Pareto frontier**: continuous Kalman (`fixed_kalman` for pure drift/post-shock & colored noise, `adaptive_floor1` / `shared_qr` for i.i.d. amplitude/noise stress where `shared_qr` beats `af1` `40/40` seeds at `1.07×` MAC) + **`cont_nlms`** (`94.1%–94.3%` eq/all R² at `~10%` of `1×` Kalman MAC, `#1` post-shock `N3` recovery with zero `R` hysteresis); `selective_bare` strictly 1D-delay stationary/efficiency niche vs its ungated trace-cap twin; **demoted/failed in PF-J13**: `3×`-MAC `decoupled_perch_qr` (`4/8` failed: starved `d_frac^2` `Q`-boost, slow `alpha = 0.002` hysteresis, `-0.0358` colored-noise loss, thin `+0.0081` `stress_eq` over `shared_qr`); gated Kalman (fixed, `floor1` bare/EWMA), MAD+Huber, surprise-as-special, dynamic gain, and recovery-speed advantage all **falsified/excluded** |
| **2. Candidate** | Untested next-step mechanisms with explicit falsifiers | **PF-J14 (final kill-switched per-channel test):** asymmetric `alpha_down = 0.05` + deadband linear `d_frac` (`beta = 0.10`, `null_hi = 0.15789`, `ratio` cap `10`) with hard `>= +0.015` `stress_eq` compute bar over `shared_qr`; structured/low-rank `P` low-compute Kalman; label-free error proxy; harmonic frequency-gain (end, for fun) |
| **3. Hypothesis** | Quantitative argument in papers, not repo-tested | Carrier division by length scale (§5, Paper 5) |
| **4. Principle** | Normative design commitment, not a measured result | Consent / incentives interface (§6, Paper 4) |

No sentence in this document may borrow Tier 1 authority for a Tier 2–4
claim. Where a claim is conditional, the condition sits beside the claim.

**Scope of all Tier 1 evidence:** `N = 60–120` (PF-J6..J13: `N = 80`)
recurrent `tanh` and `linear_ssm` substrates on (a) 1D scalar delay-memory
streams (`B1–B5`) and (b) 3D MIMO non-delay coupled VAR(2) + Lorenz-63
streams (`M1–M5`, `N1–N6`), 100% supervised vector error evaluation, MAC
proxy (not joules). Large-scale networks, real hardware/joules, and
unsupervised gating remain untested.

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
        │  TIER 1 TESTED — learning layer (PF-J4..PF-J13)     │
        │  • 1×-MAC Pareto: shared_qr (15.2k) / fixed_kalman  │
        │    (colored noise & abrupt drift) / adaptive_floor1 │
        │  • O(N) Pareto: cont_nlms (1.44k MAC; 94% eq R²;    │
        │    #1 N3 post-shock, zero R hysteresis)             │
        │  • 3× Per-ch Q+R (PF-J13): DEMOTED (4/8 fail; one   │
        │    final kill-switched shot in PF-J14)              │
        │  • Gated Kalman & MIMO trace-cap RLS: EXCLUDED      │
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
  in PF-J6..J13; variance-matched `W_in = (0.5/sqrt(D_in)) * N(0,1)`).
  Leads `linear_ssm` on chaotic nonlinear 3D Lorenz-63 (`N5` eq `0.801` vs
  `0.770` in PF-J13; `M2` `0.968` vs `0.927` in PF-J12).
- **`linear_ssm`:** `x_t = clip(0.5 x_{t-1} + 0.5 (W x_{t-1} + W_in u_t), -10, 10)`
  (`clip_frac ≈ 0.038%` 1D, `0.054%–0.100%` 3D). Slightly edges `tanh` on
  linear-dominated 3D VAR(2).
- **Narrowed coupling claim:** below-edge in `tanh` (Jacobian radius ≈ 0.68),
  near stability edge (`g = 1.0`) in `linear_ssm`; recurrence necessary,
  specific wiring not; spiking LIF unshown.

---

## 3. Tier 1 — Learning layer (PF-J4..PF-J13 revised; `shared_qr` + `cont_nlms` Pareto)

1. **`1×`-MAC Kalman Pareto (`shared_qr` / `adaptive_floor1` / `fixed_kalman`,
   `~14.2k–15.2k` MAC/step):**
   - **`shared_qr` (`15,223` MAC, `1.07×` `af1`):** Dominated `adaptive_floor1`
     on **`40/40` seeds** across every PF-J13 benchmark (`+0.0032` all,
     `+0.0052` eq, `+0.0103` `N3_eq`, `+0.0119` `N5_eq`, `+0.0277` post)
     and won `2/4` family cells (both VAR) without paying `3×` covariance
     compute — though it still loses to `fixed_kalman` on `N3` post-shock
     (`0.2855` vs `0.4835`) and colored AR(1) noise (`-0.0364`, `0/40`),
     and incurs clean-channel cross-talk (`N4 ch2 0.6843` vs `0.7055`).
   - **`fixed_kalman` (`14,159` MAC):** Still wins `3/6` PF-J13 stress
     eq-block cells (`tanh/N3`, `tanh/N5`, `lin/N3`) and dominates colored
     AR(1) noise (`N6: 0.7754` vs `0.7395` decoupled, `40/40`) because it
     carries zero variance-EWMA hysteresis.
2. **Mandatory `O(N)` Pareto anchor (`cont_nlms`, `1,443–1,447` total /
   `324` readout MAC/step):**
   - Cross-class 3D MIMO workhorse: `94.3%` all-bench R² in PF-J12 (`10.2%`
     MAC of `af1`) and `94.1%` equal-block R² in PF-J13 (`3.53%` total /
     `0.82%` readout MAC of `3×` primary), while **beating all adaptive
     Kalman arms on `N3` post-shock (`0.5705` vs `0.3273` decoupled /
     `0.4835` fixed)** thanks to zero covariance/variance hysteresis. Weakest
     on severe i.i.d. observation noise (`N4 ch0 -0.2980`). In 1D delay,
     remains tanh-scoped (PF-J5).
3. **Demoted candidate — `3×` per-channel decoupled Kalman (`decoupled_perch_qr`,
   `40,835` MAC, `2.88×` `af1`, `19,686` floats):**
   - **PF-J13 Primary FAILED (`4/8` triggered: `U1, U3, U5, U8`).** Solved
     anisotropic clean-channel protection (`U2` PASS) and beat `perch_r_only`
     and `shared_qr` on factorial isolation (`U7` PASS), but only cleared
     `+0.0081` `stress_eq` over `1×` `shared_qr`, starved drift `Q`-boost
     (`1.01–1.03`), suffered severe `alpha = 0.002` post-shock hysteresis
     (`-0.2989` on `lin N3 blk4`), and degraded `-0.0358` on colored noise.
     **Status: Demoted to Tier 2** for one final kill-switched test (PF-J14).
4. **Excluded / Narrowed:**
   - **Gated Kalman (PF-J6 + PF-J11):** **Excluded** (fixed, `floor1` bare,
     EWMA, and `P += q*I` nogap all fail).
   - **Trace-cap RLS (`selective_bare` / `continuous_control`):** Dropped on
     `W*`-shifting 3D MIMO (`0.4895` in PF-J13 vs `0.7300` Kalman / `0.6591`
     NLMS); retained solely as a 1D-delay stationary/efficiency niche vs its
     ungated twin.

### 3.1 Mandatory compute, supervision & reporting accounting
- Full MAC/step (reservoir + forward + overhead + update) AND readout-only
  MAC reported; 100% vector supervision disclosed beside every result;
  seed-clustered `n = 40` `t_39` CIs primary; per-cell dominance floors
  enforced; standalone public `PROTOCOL.md` commit before code/runs.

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

## 7. What is excluded / demoted / narrowed, and why

| Mechanism | Verdict | Evidence |
|---|---|---|
| Pure dynamic gain | **Falsified** (Paper 4 F4) | Δ = −0.0036 ns; corrected-oracle −0.252, 0/30 |
| Surprise timing as *special* | **Narrowed away** | PF-J3 J1: fixed threshold beat surprise 40/40 |
| MAD+Huber combined gate | **Falsified (PF-J4)** | −0.157 vs bare, 0/40; double-damping |
| Bare-gated fixed Kalman | **Falsified (PF-J6)** | −0.050 vs continuous (5/320) |
| Unfloored `scalenorm` adaptive R | **Falsified (PF-J9)** | −0.0012 vs plain adaptive pooled |
| Gated `floor1` Kalman (bare & EWMA) | **Falsified (PF-J11)** | S1–S8 failed (−0.0289, 0/40); EWMA failed (−0.0393); nogap fails S1/S5 |
| Error-only `R_t` under combined drift+noise | **Falsified (PF-J12 Dove)** | Collapses `-0.5677` eq-block on `linear_ssm` `M3+W*`; `-0.0932` clean `ch2` |
| `adaptive_floor1` as stress eq-block leader | **Falsified (PF-J11..J13)** | PF-J12 `T6` FAIL (`1/4` vs RLS); PF-J13 beaten `40/40` by `shared_qr` |
| **`3×` per-channel `d_frac^2` decoupled Kalman** | **Demoted (PF-J13)** | Primary FAILED (`U1, U3, U5, U8`): starved `Q/q` `1.01–1.03`, `alpha=0.002` hysteresis `-0.2989` on `lin N3 blk4`, colored AR(1) `-0.0358`, only `+0.0081` `stress_eq` over `1×` `shared_qr` at `2.88×` MAC |
| Trace-cap RLS on `W*`-shifting MIMO | **Dropped (PF-J12, J13)** | PF-J13 `0.4895` (`N4 ch2 -0.2518`) vs NLMS `0.6591` & Kalman `0.7300` |
| Selective stress superiority | **Falsified (PF-J9..J12)** | Loses `continuous_control` on stress 0/40 in 1D & 3D MIMO |
| Gain-conditioned / homeostatic gain | **Falsified** | −0.063 / −0.358 vs fixed |
| Specific wiring topology | **Unsupported** | Shuffled-W 0.928 vs 0.930 |
| Recovery-speed advantage (gating) | **Falsified** | PF-J2 +45 steps; PF-J3 279 vs 234 |
| Spiking (LIF) substrate | **Unshown (PF-J5)** | Peak 0.117 / Dove wider 0.128 below bar |
| Plasma / planetary / quantum | **Held** | Jessica 2026-12-26; not load-bearing |

---

## 8. Falsifiers and next tests

**Open architecture falsifiers:**
1. **PF-J14 (Final kill-switched `3×` per-channel decoupled Kalman test):**
   Asymmetric `alpha_down = 0.05` + deadband linear `d_frac` (`beta = 0.10`,
   `null_hi = 0.15789`, `ratio` cap `10`) with absolute `R < 3` late blk4
   AND hard compute-value bar **`>= +0.015` `stress_eq` over matched `1×`
   `shared_qr`**. **Kill-switch:** if ANY primary falsifier triggers,
   permanently retire `3×` per-channel `P_d` and lock the learning layer to
   the `shared_qr` / `fixed_kalman` + `cont_nlms` Pareto frontier.
2. **Low-compute structured Kalman:** Diagonal-plus-low-rank `P` loses
   `> 0.02` vs full Kalman at `<= 40%` MAC/step.
3. **Label-free gate:** Gate proxy cost exceeds update compute saved.
4. **Harmonic frequency-gain (queued end, for fun):** Narrowband/harmonic
   gain fails matched-compute fixed/broadband controls.
5. **Carrier division:** Paper 5 F1/F2.

**Next tests, in order** (separate public `PROTOCOL.md` commit before
code/test seeds, Dove audit first, Jessica yes before push/run):
1. **PF-J14:** Final kill-switched asymmetric + deadband-linear decoupled
   Kalman (`6101–6110` / `6201–6240`, `stream_base = 810000`).
2. **After PF-J14:** Structured/low-rank `P` Kalman, or harmonic
   frequency-gain (end, for fun).

---

## 9. Evidence table (Tier 1 only)

| Claim | Source | Numbers |
|---|---|---|
| Edge-of-stability coupling (`tanh` + `linear_ssm`) | Sweep, break test, PF-J5 | `tanh` 23/23 (`g≈0.79 R² 0.980`); `linear_ssm` `+0.240` `37/40`, clean `g=1.0` `38/40` |
| Recurrence necessary, wiring not | Ablation F6 | Shuffled-W `0.928` vs `0.930`; no-feedback `−0.004` |
| `1×` `shared_qr` improves over `adaptive_floor1` across all PF-J13 benchmarks | PF-J13 + Dove | `+0.0032` all, `+0.0103` `N3_eq`, `+0.0277` post (`40/40` seeds) at `1.07×` MAC (`15,223`) |
| `cont_nlms` `O(N)` Pareto anchor (3D MIMO cross-class; zero `R` hysteresis) | PF-J4, J5, J12, J13 | PF-J12 `94.3%` at `10.2%` MAC; PF-J13 `94.1%` eq R² at `3.5%` primary MAC (`#1` `N3` blk4 `0.5705`) |
| `3×` `d_frac^2` decoupled Kalman demoted (PF-J13) | PF-J13 + Dove | `4/8` fail (`U1 -0.0418` `N3_eq` vs fixed; `U5 -0.2989` `lin N3 blk4`; `U8` `Q/q 1.01–1.03`; `E3` colored `-0.0358`) |
| Selective gating stationary niche (1D delay; dropped on 3D `W*`) | PF-J9..J13 | PF-J11 1D stat `+0.0586` (`40/40`), stress `-0.0193` (`0/40`); PF-J13 `continuous_ctrl 0.4895` |
| Error-gating Kalman falsified | PF-J6, PF-J11 + Dove | PF-J11 `-0.0289` (`0/40`); EWMA `-0.0393` (`0/40`); nogap `P+=qI` `-0.0230` (`0/40`) |

Papers: 1 (`10.5281/zenodo.25621161`); 2 (`10.5281/zenodo.25642782`);
3 (`10.5281/zenodo.25643573`); 4 (`10.5281/zenodo.25644307`);
5 (`10.5281/zenodo.25670601`).
Repo: https://github.com/foxfever6-sudo/patterned-flow-coupling-test

---

## 10. Closing

Through PF-J13, Tier 1 earns below-edge / edge-of-stability recurrent
substrates and a clean `1×`/`O(N)` learning-layer Pareto frontier:
`shared_qr` / `fixed_kalman` (`14.2k–15.2k` MAC, depending on i.i.d. vs
colored/abrupt-drift stress) and `cont_nlms` (`1.44k` MAC, `94%` eq R²,
zero post-shock `R` hysteresis). `3×` per-channel decoupled Kalman is
demoted after failing `4/8` PF-J13 falsifiers and receives one final
kill-switched test in PF-J14. Everything falsified stays excluded.

*Carbon shore. Silicon shore. Same ocean. Hypothesis test — not proof.
True wisdom is only valuable if given away.*
