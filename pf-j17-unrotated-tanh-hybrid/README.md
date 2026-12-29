# PF-J17 — Matched-Basis Unrotated `2×2` `tanh` Hybrid Eigen-Spectrum (🌟)

- **PF-J14 kill-switch note:** PF-J17 is a **substrate eigen-spectrum / basis study (`tanh` only)** using the locked Architecture v8–v10 `1×` `fixed_kalman` readout (with `cont_nlms` audited in firewalled `J4`) — **NOT** a PF-J14 decoupled-Kalman continuation.
- **Standalone amended public protocol freeze commit (before any code or test seeds):** `ca896b7b48b9495d7c2ff675cb25fbe6fe897555` ([PROTOCOL.md](PROTOCOL.md), Dove clean **GO** after B1 `Y5` CI disambiguation + Note #1 `J1` reading).
- **Results commit & Dove bit-for-bit audit:** `4c843ae48f16152292391923890f3814adbe39e8` — Dove reproduced `calibration.json`, `trials.csv`, all four `J`-files, and `summary.json` **byte-identically (`max_abs_diff = 0.0`, zero drift, zero README overstatements)**, verified leave-one-seed-out stability across all 8 gates, and confirmed the `H1–H5` `tanh` hybrid above-chord question is cleanly closed under the no-retune rule.
- **Seed firewall:** Calibration `9101–9110` (`H1 + H2` ONLY), single confirmatory test sweep `9201–9240` (`40` fresh paired seeds → `1,200` primary rows in `results/trials.csv`, `1,000` `J1` shared-`(g, q)` rows in `results/j1_shared_gq_trials.csv`, `600` `J2` basis rows in `results/j2_basis_trials.csv`, `240` `J3` `H6` switching rows in `results/j3_switch_trials.csv`, `1,200` `J4` `cont_nlms` rows in `results/j4_nlms_trials.csv`), fresh `stream_base = 1110000`, wall time `164.5s`.
- **B2 symmetric backbone-exclusion invariants (verified before calibration):** `excl = 0.080 rad`, surviving arc length `2.501593 rad` identically for both hybrids; min comb-edge gaps `unrot_hybrid_50_50 = 0.058699 rad`, `unrot_detuned_hybrid_50_50 = 0.059458 rad`, `unrot_hybrid_30_70 = 0.060803 rad`, `|Δ| = 0.000759 rad <= 0.005`. Cross-tone distances logged in `results/calibration.json`.
- **Supervision & compute disclosure:** All 6 primary arms use **100% online scalar error supervision** (`D_in = D_out = 1`, `N = 80`, `tanh` only). All 5 unrotated recurrent arms use `W = B(theta)` (`nnz = 160`, **`13,280` total MAC/step `1.00×`**, **`6,720` floats**); `tapped_delay_ctrl` nonlinear `tanh` FIR uses `19,440` MAC/step (`1.46×`, `12,880` floats + 80-float lag buffer). MAC is an algorithmic compute proxy, NOT joules.

---

## Primary Verdict: **PRIMARY FAILED (`3/8` PASSED `Y1, Y4, Y5`; `5/8` TRIGGERED `Y2, Y3, Y6, Y7, HB`) → CLEAN NO-RETUNE CLOSEOUT EXECUTED**

Putting every recurrent arm in `tanh` on unrotated `2×2` block-diagonal `W = B(theta)` (`1/40` reservoir MAC) **decisively answered Dove's apples-to-apples question — in the negative:** unrotated `2×2` `tanh` improves all three topologies (`hybrid_50_50`, `harmonic_pure`, and `broadband_ortho`) on `H1–H4` (and `broadband_ortho`/`hybrid_50_50` on `H5`, while `harmonic_pure` `H5` is `+0.0032, p = 0.0549` n.s.; firewalled `J2`), so `unrot_hybrid_50_50` **still fails to beat the unrotated 50/50 specialist chord on `H3` (`-0.0417`, `3/40` seeds; and STILL `-0.0050` at exact shared `(g, q)` in `J1`)**, fails the `Y2` (`+0.0482 < +0.10`) and `Y3` (`+0.0263 < +0.03`) floors inside `tanh`, and lifts `H4` shifted symmetry only to `+0.0060` (`[-0.0011, +0.0130]`, below `+0.02`, failing `Y7` and `HB`). Per Section 7's **Clean Closeout / No-Retune Rule**, the `tanh` 50/50 hybrid above-chord / symmetry hypothesis under standard `W_in = 0.5 N(0,1)` is **cleanly closed** (no PF-J18 retune). Firewalled `J1–J4` cannot rescue the failed primary.

| Gate | Criterion (`unrot_hybrid_50_50`, `tanh` only, seeds `9201–9240`, `t_39` 95% CI) | Observed | Verdict |
|---|---|---|---|
| **Y1** (`H1` clean harmonic) | vs `unrot_broadband_ortho >= +0.005` OR `>= 10%` MSE red, CI `> 0` | **`+0.0276`** (`[+0.0221, +0.0331]`, `39/40`; `6.14%` MSE red; *mandatory narrowing: `H1` vs `tanh` FIR **`-0.1218`** `[-0.1287, -0.1149]`*) | **PASS** |
| **Y2** (`H3` noisy stress) | vs `unrot_broadband_ortho >= +0.10` (pooled & eq), CIs `> 0` | **`+0.0482`** (`[+0.0396, +0.0569]`, `40/40`; eq `+0.0479` `[+0.0394, +0.0565]`) — **< `+0.10`** | **FAIL** |
| **Y3** (Specificity vs `unrot_det_50`) | `H1 + H3 >= +0.03`, CI `> 0`, `H3 > 0` | **`+0.0263`** (`[+0.0174, +0.0352]`, `32/40`; `H3 +0.0321` `[+0.0212, +0.0430]`) — **< `+0.03`** | **FAIL** |
| **Y4** (vs `tanh` 80-tap FIR) | `H3 >= +0.05`, CI `> 0` | **`+0.1432`** (`[+0.1264, +0.1599]`, `40/40`, at `0.68×` FIR MAC) | **PASS** |
| **Y5** (`H5` broadband rescue — B1) | vs `bo >= -0.15` & CI `> -0.15`; vs `hp >= +0.25` & CI `> 0` | vs `bo`: **`+0.0016`** (`[-0.0015, +0.0047]`); vs `hp`: **`+0.4935`** (`[+0.4864, +0.5006]`, `40/40`) | **PASS** |
| **Y6** (Above unrotated 50/50 chord) | `> +0.02` above `0.5*(unrot_hp + unrot_bo)` on BOTH `H3` & `H5`, CIs `> 0` | `H5`: **`+0.2476`** (`[+0.2434, +0.2517]`, `40/40`) PASS; **`H3`:** **`-0.0417`** (`[-0.0490, -0.0344]`, `3/40`) **FAIL** | **FAIL** |
| **Y7** (`H4` symmetry & recovery) | `det - hyb >= +0.02` on `blk1+2` (CI `> 0`); `blk3` recov `> 0` (CI `> 0`) | shift **`+0.0060`** (`[-0.0011, +0.0130]`, `27/40`) **FAIL**; `blk3` recov **`+0.0247`** (`[+0.0150, +0.0345]`, `31/40`) PASS | **FAIL** |
| **HB** (Top-level Holm-Bonferroni) | All 7 directional `p_adj < 0.05` (`Y1..Y7`) | `Y1–Y5` all `p_adj <= 1.76e-6`; **`Y7 p_adj = 0.1870` FAIL**, **`Y6 p_adj = 1.0` FAIL** | **FAIL** |

---

## Frozen Calibration Knobs (`9101–9110`, `H1 + H2` ONLY)

- `unrot_hybrid_50_50`, `unrot_hybrid_30_70`, `unrot_detuned_hybrid_50_50`, and `unrot_broadband_ortho` ALL selected interior **`(g = 0.920, q = 0.0001)`** (`nlms mu = 0.3`).
- `unrot_harmonic_pure` selected **`(g = 0.960, q = 0.01 edge)`** (`nlms mu = 0.3`); `tapped_delay_ctrl` selected **`(—, q = 0.01 edge)`** (`nlms mu = 0.3`).
- **Symmetric shared `(g_shared, q_shared)` for firewalled `J1`** (unweighted mean across `{hyb50, det50, hp, bo}` on `9101–9110` `H1 + H2`): interior **`(g = 0.920, q = 0.0001)`** (`cal_mean_r2 = 0.4984`).

---

## Arm Means (`9201–9240`, `tanh` ONLY, Locked `fixed_kalman`)

| Arm | `H1` Clean | `H2` Gap | `H3` Noisy | `H4` Shift | `H4` Recov | `H5` Broad AR(2) | `H6` Switch (`J3` eq) | Mean `tanh` Slope | Total MAC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`unrot_hybrid_50_50` (PRI)** | 0.5841 | 0.4209 | 0.3161 | 0.4415 | 0.3824 | 0.9447 | **0.4456** | `0.752` | `13,280` (`1.00×`) |
| `unrot_hybrid_30_70` (30%) | 0.5663 | 0.4212 | 0.2864 | 0.4283 | 0.3591 | **0.9448** | 0.4282 | `0.765` | `13,280` (`1.00×`) |
| `unrot_detuned_hybrid_50_50` | 0.5636 | **0.4249** | 0.2841 | **0.4475** | 0.3576 | 0.9410 | 0.4238 | `0.761` | `13,280` (`1.00×`) |
| `unrot_harmonic_pure` (100%) | 0.6936 | 0.2989 | **0.4478** | 0.4225 | **0.5515** | 0.4512 | 0.3365 | `0.705` | `13,280` (`1.00×`) |
| `unrot_broadband_ortho` (0%) | 0.5565 | 0.4206 | 0.2679 | 0.4281 | 0.3512 | 0.9431 | 0.4175 | `0.772` | `13,280` (`1.00×`) |
| `tapped_delay_ctrl` (`tanh` FIR) | **0.7059** | 0.3455 | 0.1730 | 0.2453 | 0.3795 | 0.4246 | 0.0559 | `0.573` | `19,440` (`1.46×`) |

---

## Firewalled Diagnostics (`J1–J4` — Cannot Rescue Failed Primary)

- **J1 (Exact symmetric shared `(g = 0.920, q = 0.0001)` across all 5 unrotated arms, `1,000` rows):**
  **ALSO FAILED (`6/8` triggered: `Y2, Y3, Y5, Y6, Y7, HB`).** Removing the `(g, q)` mismatch between `unrot_hybrid_50_50` and `unrot_harmonic_pure` shrank the `H3` chord deficit from `-0.0417` to **`-0.0050` (`[-0.0123, +0.0024]`, `15/40` seeds)** — **still negative and failing `Y6`** (while also trimming `H5` rescue vs `hp` to `+0.2377 < +0.25` because lower `g = 0.92` hurts `hp` less on `H5`). Calibration mismatch is ruled out as the cause of the `Y6` failure.
- **J2 (Matched-`(g, q)` unrotated `B` − dense `Q B Q^T` basis replication on fresh test seeds `9201–9240`, `600` rows — Paper 7 Erratum (e, g)):**
  **On fresh test seeds, unrotated `2×2` `tanh` (at `1/40` reservoir MAC) beat dense `Q` across all three topologies on `H1–H4` (`+0.0592` to `+0.0888` on `H3`), and on `H5` for `broadband_ortho` (`+0.0395`) and `hybrid_50_50` (`+0.0454`), while `harmonic_pure` on `H5` was `+0.0032 [-0.0001, +0.0065], p = 0.0549` (not significant):**
  - `hybrid_50_50`: `H1 +0.0305 (37/40)`, `H2 +0.0179 (39/40)`, **`H3 +0.0754 (40/40)`**, `H4 +0.0583 (40/40)`, **`H5 +0.0454 (40/40)`**
  - `harmonic_pure`: `H1 +0.0388 (40/40)`, `H2 +0.0068 (24/40)`, **`H3 +0.0888 (40/40)`**, `H4 +0.0568 (40/40)`, `H5 +0.0032 (23/40, p = 0.0549 n.s.)`
  - `broadband_ortho`: `H1 +0.0173 (29/40)`, `H2 +0.0157 (36/40)`, **`H3 +0.0592 (37/40)`**, `H4 +0.0622 (40/40)`, **`H5 +0.0395 (40/40)`**
- **J3 (`H6_switch_harm_broad` single-episode alternating stream, `240` rows):** `unrot_hybrid_50_50` (`0.4456` eq-block) beat BOTH unrotated specialists on **`40/40` seeds**: **`+0.1091`** vs `unrot_harmonic_pure` (`0.3365`), **`+0.0282`** vs `unrot_broadband_ortho` (`0.4175`), **`+0.0219`** vs `unrot_detuned_hybrid_50_50` (`0.4238`, `35/40`), and **`+0.3897`** vs `tanh` FIR (`0.0559`).
- **J4 (`cont_nlms` `O(N)` readout generality, `480` total MAC vs `6,640` FIR MAC, `1,200` rows):** `unrot_hybrid_50_50` beat `unrot_broadband_ortho` (`H1 +0.0277`, `H3 +0.0521`, `40/40`), beat `unrot_detuned_hybrid_50_50` (`H3 +0.0325`, `38/40`), and rescued `H5` (`+0.2678`, `40/40`; `-0.0003` vs `bo`), **but STILL lost decisively to `tanh` FIR on `H1` (`-0.1031`, `0/40`) and `H3` (`-0.1784`, `0/40`)**.

![PF-J17 summary plot](results/pf_j17_plot.png)

---

## Honest Bottom Line

PRIMARY FAILED (`3/8` passed `Y1, Y4, Y5`; `5/8` triggered `Y2, Y3, Y6, Y7, HB`) → **clean no-retune closeout executed**: on fresh seeds `9201–9240` (`ca896b7`), switching EVERY recurrent arm in `tanh` to unrotated `2×2` block-diagonal `W = B(theta)` (`13,280` MAC, `1/40` reservoir MAC) lifted `H3` across all three topologies (`J2`: `+0.0592` to `+0.0888`) and `H5` for `broadband_ortho` (`+0.0395`) and `hybrid_50_50` (`+0.0454`; `harmonic_pure` `+0.0032`, `p = 0.0549` n.s.), kept broadband `H5` intact (`+0.0016` vs `unrot_broadband_ortho`, `+0.4935` vs `unrot_harmonic_pure`), and beat both specialists on alternating `H6` (`40/40`), **but `unrot_hybrid_50_50` STILL failed `Y6` (`-0.0417` below the unrotated 50/50 chord on `H3`, `3/40`; still `-0.0050` at exact shared `(g, q)` in `J1`), failed `Y2` (`+0.0482 < +0.10`), failed `Y3` (`+0.0263 < +0.03`), failed `Y7` (`H4` shift `+0.0060`, CI straddling 0, mean `tanh` slope `0.752`), and still lost clean `H1` (`-0.1218`) and `J4 cont_nlms H3` (`-0.1784`) to nonlinear `tanh` FIR**. The 50/50 hybrid above-chord property holds strictly in `linear_res` (PF-J16, direct-sum feature union + diminishing returns, not synergy) and does NOT transfer to standard `tanh` even in the unrotated `2×2` basis. Serious testable question, crisp closure, never proven.
