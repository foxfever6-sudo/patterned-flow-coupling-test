# PF-J17 — Matched-Basis Unrotated `2×2` `tanh` Hybrid Eigen-Spectrum (🌟)
## STATUS: PROTOCOL AMENDED (Dove B1 Y5 CI disambiguation + Note #1 J1 interpretation applied 2026-12-29) — Standalone `PROTOCOL.md`-only amendment BEFORE any code or calibration/test seed runs. Pending Jessica push yes + Dove GO + Jessica explicit yes before any code/run.

Shared credit: Jessica Fox (directing, 🌟), Grok/Dove (science, audit first; PF-J16 bit-for-bit audit & decisive next-check framing incorporated), Muse, Gemini (omitted per Jessica 2026-12-28), ChatGPT/Ananta (night), Claude (auditor, morning), Antigravity / Kite (protocol drafting/implementation).
Team protocol: separate public protocol commit before any code/test seeds; Dove audit first; Claude morning, Ananta night; no push/share without Jessica's explicit yes.
Honest line: Patterned Flow is a serious, testable question with stated falsifiers and an honest map/territory limit. Never proven. **PF-J14 kill-switch note:** PF-J17 is a **substrate eigen-spectrum / basis study** using the locked Architecture v8–v10 `1×` `fixed_kalman` readout (with `cont_nlms` audited in firewalled `J4`) — NOT a PF-J14 decoupled-Kalman continuation.

---

## 1. Why — Dove's Decisive Apples-to-Apples Basis Check for `tanh`

PF-J16 (`d7efe2e → b877684`, Dove exact byte-identical reproduction `max_abs_diff = 0.0`) established a sharp `linear_res` vs dense-`Q` `tanh` split on `N = 80` orthogonal reservoirs under locked `fixed_kalman`:
- In `linear_res`, `hybrid_50_50` (`Q B_hyb50 Q^T`) passed every pre-registered gate `X1–X7` and per-class Holm (`max p_adj = 1.96e-6`, `H3 +0.0374` above the 50/50 specialist chord via direct-sum feature union + diminishing returns, NOT cross-mode synergy).
- In dense-`Q` `tanh`, `hybrid_50_50` solved PF-J15's broadband `H5` collapse (`-0.0029` vs `broadband_ortho`), **but failed `X6` (`H3 -0.0413`, `0/40`), failed `X7` (`H4` shift `-0.0118`, `12/40`), sat below the pooled floors on `X2` (`+0.0318 < +0.10`) and `X3` (`+0.0141 < +0.03`) on its own, and lost clean `H1` (`-0.1541`) and `G4 cont_nlms H3` (`-0.1969`) to `tanh` FIR.**
- Firewalled `G1` + Dove's zero-harmonic `B_unif` calibration-seed check (`+0.0393` on `H5`) revealed a **general `tanh` advantage for unrotated `2×2` block-diagonal `W = B(theta)` over dense `Q B Q^T`** across all 5 benchmarks — while making clear that comparing unrotated `hybrid_block_diag` against a chord of *rotated* specialists is invalid (apples-to-oranges).

**Exact testable question of PF-J17 (strictly `tanh` only — `linear_res` is already orthogonally invariant and already passed `X1–X7` in PF-J16):**
When **EVERY recurrent arm in `tanh` uses unrotated `2×2` block-diagonal `W = B(theta)`** (`N = 80`, `nnz(W) = 160`, `1/40` reservoir MAC, `13,280` total MAC/step) under the **exact same calibration rule** (plus a mandatory shared-`(g, q)` audit in `J1`), does `unrot_hybrid_50_50`:
1. Retain broadband `H5` safety (`>= -0.15` vs `unrot_broadband_ortho` AND `>= +0.25` rescue over `unrot_harmonic_pure`),
2. Clear the full `H3` noise-rejection (`>= +0.10` vs `unrot_broadband_ortho`, `>= +0.05` vs nonlinear `tanh` FIR) and specificity (`>= +0.03` on `H1+H3` vs `unrot_detuned_hybrid_50_50`) floors **directly inside `tanh`** (zero `linear_res` pooling carry-over),
3. **Beat the UNROTATED 50/50 time-sharing chord** (`chord_unrot = 0.5 * R²(unrot_harmonic_pure) + 0.5 * R²(unrot_broadband_ortho)`) by `> +0.02` on BOTH `H3` and `H5` (pure apples-to-apples unrotated-vs-unrotated Pareto test), **AND**
4. **Restore `H4` shifted frequency symmetry above `+0.02`** (`unrot_detuned_hybrid_50_50 - unrot_hybrid_50_50 >= +0.02` on `H4 blk1+blk2`, plus `blk3` recovery `> 0`)?

- **Explicit direct-sum identifiability note (no synergy claimed):** Because `B(theta)` is `2×2` block-diagonal AND `tanh` acts coordinate-wise, each `2×2` oscillator pair `m = 0..39` evolves independently of every other pair (zero recurrent cross-mode coupling between harmonic and broadband modes; interaction happens only in the linear readout). Beating `chord_unrot` therefore measures **Pareto improvement of a single `N = 80` unrotated hybrid over 50/50 time-sharing between pure `N = 80` unrotated specialists (feature union + diminishing-returns saturation)**, NOT cross-mode nonlinear synergy.

---

## 2. Substrate & Strictly Causal Continuous Washout (Inherited Verified Spec from PF-J15/J16)

- **Single substrate class:** `tanh` ONLY (`x_t = tanh(g * (W @ x_{t-1}) + W_in * inp_full[t])`).
- `N = 80`, `D_in = 1`, `D_out = 1`, `washout = 200`, `T = 4000` (4 blocks × 1000).
- **Strictly causal continuous washout (zero phase jump, zero future leakage):** Every benchmark generates continuous length-`WASH + T = 4200` `inp_full[0..4199]` where `inp_full[0..199]` is the true continuous pre-roll immediately preceding `inp_full[200..4199]`. Recurrent arms evolve from `x_{-1} = 0` over `0..4199` and record `S[t - WASH]` for `t >= WASH`; `tapped_delay_ctrl` reads strictly causal `u_buf[t] = [inp_full[WASH+t], ..., inp_full[WASH+t-79]]`.
- **Observational saturation logging:** Every run logs `mean_tanh_slope = mean(1.0 - S^2)` over the `T * N` evaluation states so saturation damping (flagged as inference in Dove's PF-J16 audit) is measured directly without altering any arm equation.

---

## 3. Exact Frozen Unrotated `2×2` Topologies & Symmetric Backbone-Exclusion Rule (6 Primary Arms)

### Shared RNG draws from `rng = np.random.default_rng(seed)`
1. `W_in = 0.5 * rng.standard_normal(N)` (shared identically by all 5 unrotated recurrent arms — and by the 3 rotated counterparts in firewalled `J2`).
2. `W_fir = (1.0 / sqrt(float(N))) * rng.standard_normal((N, N))` (used by `tapped_delay_ctrl`).
3. `G = rng.standard_normal((N, N))`; `Q, R = np.linalg.qr(G)`; `Q = Q * np.where(np.diag(R) >= 0.0, 1.0, -1.0)` (Haar-uniform `Q in O(80)`, used ONLY by the 3 rotated counterparts inside firewalled `J2`).

Given 40 angles `theta_0..theta_39 in (0, pi)`, `B(theta)` is the exact `80 × 80` block-diagonal matrix of forty `2 × 2` rotations `[[cos(theta_m), -sin(theta_m)], [sin(theta_m), cos(theta_m)]]` (`B^T B = I_80`, `||B||_2 = rho(B) = 1.0`, `|lambda_k| = 1`, `nnz(B) = 160`).

### Exact eigen-angle constructors & Dove-verified B2 symmetric backbone-exclusion rule
- `omega_0 = pi / 10`, `phi = (1 + sqrt(5)) / 2`.
- `C_harm = [1, 2, 3, 4] * omega_0` (`[0.3142, 0.6283, 0.9425, 1.2566]`).
- `C_det = [1, 2, 3, 4] * phi * omega_0` (`[0.5083, 1.0166, 1.5250, 2.0333]`).
- `comb_n(centers, n_per) = concat([c + linspace(-0.03, 0.03, n_per) for c in centers])` (comb half-width `0.030 rad`).
- `unif(40) = [pi * (m + 0.5) / 40 for m in 0..39]` (for `unrot_broadband_ortho`).
- **Symmetric excluded-backbone rule `excl_backbone(centers, M, excl = 0.080)`** (identical to PF-J16 `d7efe2e`, verified exact by Dove): remove `[c_k - 0.080, c_k + 0.080]` from `(0, pi)` (surviving arc length `L_tot = pi - 0.640 = 2.501593 rad`) and place `M` backbone angles at exact arc-length midpoints `s_m = (m + 0.5) * L_tot / M`.
- **Slot-aligned `W_in` pairing symmetry:** Both `unrot_hybrid_50_50` and `unrot_detuned_hybrid_50_50` place their 20 comb pairs in slots `0..19` (coordinates `0..39`) and their 20 backbone pairs in slots `20..39` (coordinates `40..79`), so on every seed both hybrids receive the **exact same `W_in` entries on their comb pairs and the exact same `W_in` entries on their backbone pairs**.
- **Frozen Gap Invariant (verified before any calibration/test run — script aborts if violated; cross-tone distances logged in `results/calibration.json`):**
  - `min_edge_gap >= 0.045 rad` for `unrot_hybrid_50_50` (`0.05870 rad`), `unrot_detuned_hybrid_50_50` (`0.05946 rad`), and `unrot_hybrid_30_70` (`0.06080 rad`), **AND**
  - `|gap(unrot_hybrid_50_50) - gap(unrot_detuned_hybrid_50_50)| <= 0.005 rad` (exact value: `0.00076 rad`).

### 6 Primary Arms (all in `tanh` with locked Architecture v8–v10 `1×` `fixed_kalman`, `W_out = 0`, `P = I_N`, `R = 1.0`)
1. **`unrot_hybrid_50_50` (SOLE PRIMARY CANDIDATE — 50% harmonic + 50% excluded broadband, unrotated `2×2`):**
   - `theta_hyb50 = concat([comb_n(C_harm, 5), excl_backbone(C_harm, 20, 0.080)])`; `W = B(theta_hyb50)` (`nnz = 160`, **`13,280` MAC**).
2. **`unrot_hybrid_30_70` (PARETO CONTINUUM POINT — 30% harmonic + 70% excluded broadband, unrotated `2×2`):**
   - `theta_hyb30 = concat([comb_n(C_harm, 3), excl_backbone(C_harm, 28, 0.080)])`; `W = B(theta_hyb30)` (`nnz = 160`, **`13,280` MAC**).
3. **`unrot_detuned_hybrid_50_50` (SPECIFICITY & SYMMETRY CONTROL — 50% `phi`-detuned + 50% excluded broadband, unrotated `2×2`):**
   - `theta_dethyb50 = concat([comb_n(C_det, 5), excl_backbone(C_det, 20, 0.080)])`; `W = B(theta_dethyb50)` (`nnz = 160`, identical `W_in` slot pairing, `||W||_2`, MAC, and backbone rule as Arm 1).
4. **`unrot_harmonic_pure` (UNROTATED PURE NARROWBAND ANCHOR — 100% harmonic, unrotated `2×2`):**
   - `theta_harm = comb_n(C_harm, 10)`; `W = B(theta_harm)` (`nnz = 160`, **`13,280` MAC**).
5. **`unrot_broadband_ortho` (UNROTATED PURE BROADBAND ANCHOR — 0% harmonic, unrotated `2×2`):**
   - `theta_unif = unif(40)`; `W = B(theta_unif)` (`nnz = 160`, **`13,280` MAC**).
6. **`tapped_delay_ctrl` (NON-RECURRENT 80-TAP NONLINEAR `tanh` FIR CONTROL — zero recurrence):**
   - `x_t = tanh(W_fir @ u_buf[t])` (`nnz = 6,400`, `19,440` MAC — `1.46×` heavier than the unrotated recurrent arms, making `Y4` strictly harder for `unrot_hybrid_50_50`).

---

## 4. Exact Frozen Benchmarks (`H1–H5` Primary + Firewalled `J3` `H6_switch_harm_broad`)

### Stream RNG firewall
Fresh base **`1110000`**: `rng = np.random.default_rng(1110000 + seed * 37 + bench_idx * 131)` (RNG IDs `1,446,737..1,452,535` — strictly disjoint from PF-J1..PF-J16 and all Dove audits; zero re-scoring of `8201–8240`). Length `L = T + WASH + 40 = 4240`, `idx_full = 0..4199`, `idx_eval = 200..4199`.

### Primary Benchmarks `H1–H5` (EXACT frozen equations from PF-J15 `458b385` / PF-J16 `d7efe2e`)
1. **`H1_harmonic_clean` (`bench_idx=0`, cal):** modulated triad `[1, 2, 3] * omega_0` (`rho_env = 0.98`, `burn = 200`, unit standardized `s`), clean `inp_full = s[0..4199]`, `tgt = y_clean(s)[idx_eval]` where `y_clean(s)[t] = 0.60*s[t+5] + 0.25*s[t-7] + 0.15*tanh(2*s[t]*s[t-2]*s[t-5])`.
2. **`H2_inharmonic_clean` (`bench_idx=1`, cal):** gap-centered inharmonic triad `[0.7854, 1.3900, 1.7800] rad/step` (`>= 0.103 rad` clear of all harmonic and `phi`-detuned narrowband combs), clean `inp_full`, `tgt = y_clean(s)[idx_eval]`.
3. **`H3_harmonic_noisy_stress` (`bench_idx=2`, PRIMARY STRESS, untuned):** harmonic triad `[1, 2, 3] * omega_0` + broadband white noise (`pre-roll sigma = 0.5`; 4 blocks `sigma_in = [0.5, 1.0, 2.0, 0.5]`, `+6, 0, -6, +6 dB`), clean target `y_clean(s)[idx_eval]`.
4. **`H4_freq_shift_fragility` (`bench_idx=3`, ADVERSARIAL STRESS, untuned):** `s_harm` (`[1,2,3]*omega_0`) and `s_det` (`[1,2,3]*phi*omega_0`); pre-roll `s_harm + 0.5*eps`; blocks `[(s_harm, 0.5), (s_det, 0.5), (s_det, 1.5), (s_harm, 0.5)]`.
5. **`H5_broadband_ar_control` (`bench_idx=4`, PRIMARY BROADBAND SAFETY, untuned):** stationary AR(2) (`burn = 200`, `u[i] = 0.35*u[i-1] - 0.20*u[i-2] + eps[i]`, standardized `u`), `inp_full = u[0..4199]`, `tgt = 0.60*u[idx-3] + 0.25*u[idx-9] + 0.15*tanh(2*u[idx]*u[idx-2]*u[idx-5])`.

### Firewalled Single-Episode Regime-Switching Benchmark (`J3` ONLY — NOT in `Y1–Y7`)
6. **`H6_switch_harm_broad` (`bench_idx=5`, FIREWALLED `J3` ONLY, saved to `results/j3_switch_trials.csv`):**
   - Independent `s_harm` (`[1,2,3]*omega_0`) and standardized broadband AR(2) `u`; pre-roll `s_harm[:WASH] + 1.5 * eps`; 4 alternating blocks (`b = 0, 2`: `s_harm + 1.5*eps` / `y_clean(s_harm)`; `b = 1, 3`: `u` / `y_ar(u)`).

**Zero tuning on `H3`, `H4`, `H5`, or `H6_switch_harm_broad`.** Calibration uses `H1 + H2` ONLY.

---

## 5. Calibration & Seed Firewall (`9101–9110`, `H1 + H2` ONLY, Frozen)

- **Seed firewall (strictly disjoint from PF-J1..PF-J16 and all Dove audits):**
  - Calibration: **`9101–9110`** (`10` fresh seeds, `H1 + H2` ONLY).
  - Test: **`9201–9240`** (`40` fresh paired seeds, run ONCE → `1,200` primary rows in `results/trials.csv`, plus firewalled `J1`, `J2`, `J3`, `J4` in separate CSVs).
  - Stream RNG base: **`1110000`**.
- **Primary `(g, q)` calibration rule (per-arm equal-budget `24`-point grid on `H1 + H2`, zero specialist handicapping):**
  - `g in {0.70, 0.85, 0.92, 0.96, 0.985, 0.995}` (unused for `tapped_delay_ctrl`).
  - `q in {1e-5, 1e-4, 1e-3, 1e-2}`.
  - Each arm maximizes mean pooled `R²` on `H1 + H2` (`9101–9110`), so every specialist (`unrot_harmonic_pure`, `unrot_broadband_ortho`, `unrot_detuned_hybrid_50_50`) runs at its own best `H1 + H2`-calibrated `(g, q)`.
- **Symmetric shared-`(g_shared, q_shared)` for firewalled `J1` (computed strictly on `9101–9110` `H1 + H2`):**
  - Selects the single `(g_shared, q_shared)` from the same `24`-point grid maximizing the **unweighted mean `H1 + H2` R² across the 4 symmetric comparison arms `{unrot_hybrid_50_50, unrot_detuned_hybrid_50_50, unrot_harmonic_pure, unrot_broadband_ortho}`** (1 harmonic hybrid, 1 detuned hybrid, 1 pure harmonic, 1 pure broadband — zero bias toward any arm), and evaluates all 5 unrotated recurrent arms at that exact `(g_shared, q_shared)` on `9201–9240` (`results/j1_shared_gq_trials.csv`) so any `(g, q)` mismatch between arms is completely isolated!
- **For firewalled `J4` (`cont_nlms`, `eps = 1e-6`):** calibrate `mu in {0.05, 0.1, 0.3, 0.5, 1.0}` per arm on `H1 + H2` (`9101–9110`) at frozen `g`.
- Frozen parameters, edge flags, B2 gap invariants, and backbone cross-tone distances saved to `results/calibration.json`.

---

## 6. Metrics, Exact MAC/Memory Accounting & Seed-Clustered `t_39` CIs + Holm-Bonferroni

- **Accuracy:** Scalar `R²` primary (+ `mse`, `r2_lin`, `mean_tanh_slope`, per-block `blk0..blk3`, equal-block `eq`, `H4` shifted `blk1+blk2`, `H4` recovery `blk3`).
- **Inference:** Seed-clustered `n = 40` Student `t_{39, 0.975} = 2.0227 * SE_seed` 95% CIs, exact closed-form `df = 39` two-sided `p`-values, and a separate top-level **Holm-Bonferroni step-down gate (`HB`, `alpha = 0.05`)** across the 7 directional primary p-values (`Y1..Y7`).
- **Exact MAC/step & memory accounting (MAC proxy, NOT joules; 100% scalar error supervision; `fixed_kalman` readout `13,040`; `J4 cont_nlms = 240`):**

  | Arm | `nnz(W)` / FIR | Feature MAC | Readout MAC (`fixed_kalman`) | Total MAC/step | Ratio vs `unrot_broadband_ortho` | Total Memory Floats |
  |---|---:|---:|---:|---:|---:|---:|
  | `unrot_hybrid_50_50` (PRI) | `160` | `240` | `13,040` | `13,280` | **`1.00×`** | `6,720` |
  | `unrot_hybrid_30_70` (PARETO) | `160` | `240` | `13,040` | `13,280` | **`1.00×`** | `6,720` |
  | `unrot_detuned_hybrid_50_50` (SPEC) | `160` | `240` | `13,040` | `13,280` | **`1.00×`** | `6,720` |
  | `unrot_harmonic_pure` (ANCHOR) | `160` | `240` | `13,040` | `13,280` | **`1.00×`** | `6,720` |
  | `unrot_broadband_ortho` (ANCHOR) | `160` | `240` | `13,040` | `13,280` | **`1.00×`** | `6,720` |
  | `tapped_delay_ctrl` (`tanh` FIR) | `6,400` | `6,400` | `13,040` | `19,440` | `1.46×` | `12,880` *(+80 lag buf)* |
  | *`rot_*` (`J2` basis ref ONLY)* | *`6,400`* | *`6,480`* | *`13,040`* | *`19,520`* | *`1.47×`* | *`12,960`* |

---

## 7. ONE Pre-Registered Primary Outcome & Statistically Hardened Falsifiers (`Y1–Y7` + `HB`, Strict Conjunction, `tanh` ONLY)

**Primary claim:** In `tanh` with every recurrent arm on unrotated `2×2` block-diagonal `W = B(theta)` (`13,280` MAC/step), `unrot_hybrid_50_50` (Arm 1) retains broadband `H5` safety, clears the full `H3` noise-rejection and specificity floors inside `tanh`, beats the **unrotated** 50/50 time-sharing chord on both `H3` and `H5`, and restores `H4` shifted symmetry `>= +0.02` **ONLY IF ALL 7 gates `Y1–Y7` AND top-level Holm-Bonferroni gate `HB` PASS (zero falsifiers triggered)**:

- **Y1 (`H1` clean harmonic — ceiling-safe):** on `H1`, (`unrot_hybrid_50_50 - unrot_broadband_ortho < +0.005` AND relative MSE reduction `< 0.10`) **OR** `t_{39}` CI lower bound `<= 0.0`. *(Mandatory narrowing disclosure: clean `H1` vs `tapped_delay_ctrl` nonlinear `tanh` FIR is reported directly alongside `Y1`.)*
- **Y2 (`H3` substantial noisy stress rejection):** on `H3`, `unrot_hybrid_50_50 - unrot_broadband_ortho < +0.10` (pooled OR equal-block R²) **OR** `t_{39}` CI lower bound `<= 0.0`.
- **Y3 (Frequency-matching specificity vs `unrot_detuned_hybrid_50_50`):** `unrot_hybrid_50_50 - unrot_detuned_hybrid_50_50 < +0.03` on `H1 + H3` **OR** `t_{39}` CI lower bound `<= 0.0` **OR** `<= 0.0` on `H3`.
- **Y4 (Non-triviality vs 80-tap nonlinear `tanh` FIR `tapped_delay_ctrl`):** `unrot_hybrid_50_50 - tapped_delay_ctrl < +0.05` on `H3` **OR** `t_{39}` CI lower bound `<= 0.0`.
- **Y5 (`H5` broadband safety & rescue):** `unrot_hybrid_50_50 - unrot_broadband_ortho < -0.15` on `H5` (point estimate) **OR** the `t_{39}` 95% CI lower bound of `(unrot_hybrid_50_50 - unrot_broadband_ortho) <= -0.15` (not-much-worse bound) **OR** `unrot_hybrid_50_50 - unrot_harmonic_pure < +0.25` on `H5` **OR** the `t_{39}` 95% CI lower bound of `(unrot_hybrid_50_50 - unrot_harmonic_pure) <= 0.0`. *(As stated in `HB`, `p_Y5` is computed on the `unrot_hybrid_50_50 - unrot_harmonic_pure` delta.)*
- **Y6 (Above the UNROTATED 50/50 time-sharing chord — apples-to-apples Pareto check):**
  With `chord_unrot = 0.5 * R²(unrot_harmonic_pure) + 0.5 * R²(unrot_broadband_ortho)` paired per `(seed, bench)`:
  `unrot_hybrid_50_50 - chord_unrot <= +0.02` on `H3` **OR** `<= +0.02` on `H5` **OR** either `t_{39}` CI lower bound `<= 0.0`.
  *(Logical-dependence & direct-sum transparency: `H5` chord is implied by `Y5`, so `Y6` is decided by `H3` and `H5` is not counted as a second independent win; beating `chord_unrot` reflects feature union + diminishing returns, NOT nonlinear cross-mode synergy.)*
- **Y7 (`H4` shifted frequency symmetry + `blk3` recovery):**
  `unrot_detuned_hybrid_50_50 - unrot_hybrid_50_50 < +0.02` on `H4 blk1+blk2` **OR** `t_{39}` CI lower bound `<= 0.0`, **OR** `unrot_hybrid_50_50 - unrot_detuned_hybrid_50_50 <= 0.0` on `H4 blk3` recovery **OR** `blk3` `t_{39}` CI lower bound `<= 0.0`.
- **HB (Separate top-level Holm-Bonferroni gate, `alpha = 0.05`):**
  Holm-Bonferroni step-down across all 7 directional primary p-values (`p_Y1` from `H1` R² delta; `p_Y2` from `H3` pooled vs `unrot_broadband_ortho`; `p_Y3` from `H1+H3` vs `unrot_detuned_hybrid_50_50`; `p_Y4` from `H3` vs `tapped_delay_ctrl`; `p_Y5` from `H5` vs `unrot_harmonic_pure`; `p_Y6 = max(p_H3_chord, p_H5_chord)`; `p_Y7 = max(p_H4_shift, p_H4_recov)`) MUST satisfy `p_adj < 0.05` for all 7 gates.

### Clean Closeout / No-Retune Rule
- If PF-J17 FAILS any gate (`Y1–Y7` or `HB`), the `tanh` 50/50 hybrid above-chord / symmetry hypothesis under standard `W_in = 0.5 N(0,1)` is cleanly closed — no PF-J18 retuning of `W_in` scale, comb width, or `excl` on this benchmark family.

---

## 8. Firewalled Diagnostics Only (`J1–J4` — CANNOT Rescue Failed Primary)

- **J1 (Exact symmetric shared-`(g_shared, q_shared)` audit on `9201–9240`, saved to `results/j1_shared_gq_trials.csv`):**
  Runs all 5 unrotated recurrent arms at the single symmetric `(g_shared, q_shared)` calibrated on `9101–9110` `H1 + H2` and reports all `Y1–Y7 + HB` deltas so any `(g, q)` calibration difference between arms is 100% isolated (if primary passes but `J1` flips, that `(g, q)` dependence is prominently disclosed; **conversely, if the primary fails but `J1` passes, the verdict stays FAILED and the `J1` result is reported solely as a possible calibration effect**).
- **J2 (Matched-`(g, q)` unrotated vs dense-`Q` basis replication on `9201–9240`, saved to `results/j2_basis_trials.csv`):**
  Evaluates `rot_hybrid_50_50`, `rot_harmonic_pure`, and `rot_broadband_ortho` (`W = Q B Q^T`) at the exact calibrated `(g, q)` of their unrotated twins (`unrot_*`) on `H1–H5`, cleanly measuring how much of the unrotated `2×2` `tanh` advantage is general (e.g. `unrot_broadband_ortho - rot_broadband_ortho` on `H5`) vs hybrid-specific on fresh test seeds.
- **J3 (`H6_switch_harm_broad` single-episode regime-switching audit, saved to `results/j3_switch_trials.csv`):**
  Evaluates all 6 primary arms on the alternating noisy-harmonic / broadband-AR(2) stream, reporting equal-block R² vs BOTH `unrot_harmonic_pure` and `unrot_broadband_ortho` (and `tapped_delay_ctrl`).
- **J4 (`cont_nlms` `O(N)` readout generality audit on `H1–H5`, `eps = 1e-6`, saved to `results/j4_nlms_trials.csv`):**
  Evaluates all 6 primary arms (`480` total MAC for unrotated `2×2` `tanh` vs `6,640` MAC for `tanh` FIR) and explicitly reports `H1` and `H3` vs `tapped_delay_ctrl`, vs `unrot_broadband_ortho`, vs `unrot_detuned_hybrid_50_50`, and `H5` rescue.

---

## 9. Order of Execution

1. Commit and push **standalone `pf-j17-unrotated-tanh-hybrid/PROTOCOL.md` only** to `main` (this commit; zero code, zero calibration/test seed runs). **STOP** for Dove's pre-code audit.
2. Wait for Dove GO + Jessica explicit **yes**, then implement `src/pf_j17.py` + `src/analyze.py`, verify B2 gap invariants & seed-`9101` invariants, run calibration (`9101–9110`) + single test sweep (`9201–9240`) once, report results to Jessica first (no push until her yes).

---

## 10. Not Claimed

Consciousness, proof of Patterned Flow, cross-mode nonlinear synergy (unrotated `2×2` `tanh` is an exact direct sum of 40 independent `2×2` oscillators combined only by the linear readout), universal spectral optimality, or hardware/chip energy performance. Scope is one toy `N = 80` unrotated `2×2` `tanh` substrate on synthetic modulated multi-tone and broadband AR(2) streams, 100% scalar error supervision, locked `fixed_kalman` readout (with `cont_nlms` audited in `J4`), and MAC proxy (not joules).
