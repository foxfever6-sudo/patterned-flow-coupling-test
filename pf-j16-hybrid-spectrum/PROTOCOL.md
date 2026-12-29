# PF-J16 — Hybrid Narrowband + Broadband Eigen-Spectrum: Above the 50/50 Specialist Chord? (🌟)
## STATUS: PROTOCOL AMENDED & FROZEN (Dove B1 + B2 + 6 hygiene fixes applied 2026-12-29: X6 renamed to 50/50 time-sharing chord w/ linear direct-sum note, symmetric excl=0.080 rad backbone rule & gap invariant [0.05870 vs 0.05946, |Δ|=0.00076], separated top-level HB Holm gate, tanh-only G1, mandatory H1-FIR & G4-FIR diagnostics) — Committed & pushed as standalone `PROTOCOL.md` BEFORE any code or calibration/test seed run. Pending Dove fast GO recheck + Jessica explicit yes before any code/run.

Shared credit: Jessica Fox (directing, 🌟), Grok/Dove (science, audit first; PF-J15 bit-for-bit audit & PF-J16 B1/B2 surgical fixes incorporated), Muse, Gemini (omitted per Jessica 2026-12-28), ChatGPT/Ananta (night), Claude (auditor, morning), Antigravity / Kite (protocol drafting/implementation).
Team protocol: separate public protocol commit before any code/test seeds; Dove audit first; Claude morning, Ananta night; no push/share without Jessica's explicit yes.
Honest line: Patterned Flow is a serious, testable question with stated falsifiers and an honest map/territory limit. Never proven. **PF-J14 kill-switch note:** PF-J16 is a **substrate eigen-spectrum study** using the locked Architecture v8/v9 `1×` `fixed_kalman` readout (with `cont_nlms` audited in firewalled `G4`) — NOT a PF-J14 decoupled-Kalman continuation.

---

## 1. Why — Testing Whether a Hybrid Spectrum Breaks PF-J15's Broadband Collapse

PF-J15 (`458b385 → d57b99f`, Dove bit-for-bit exact `max_abs_diff = 0.0`) established a sharp physical trade-off on `N = 80` orthogonal recurrent reservoirs (`tanh` + unleaked `linear_res`, locked `fixed_kalman`):
- Pure narrowband `harmonic_bank` (40/40 eigen-pairs on 4 harmonic combs) delivered huge broadband-noise rejection on `H3` (`+0.3361` vs iso-MAC `broadband_ortho`, `+0.3320` vs class-matched 80-tap FIR, `p_holm < 1e-15`), **but** collapsed catastrophically on broadband AR(2) `H5` (`-0.4205` `tanh`, `-0.7928` `linear_res`, failing `W6`).
- Pure `broadband_ortho` (40/40 uniform pairs) excelled on `H5` (`0.9249`), **but** collapsed on noisy harmonic `H3` (`0.2071`, `-0.2580` at `-6 dB`).
- Firewalled `F1` (`harmonic_block_diag`, `1/40` reservoir MAC) beat dense `Q B Q^T` by `+0.1047` on `tanh H3` (`40/40`, Dove cal-seed matched-`g` verified), but shared the `H5` broadband collapse.

**Exact testable question of PF-J16:**
Does an **exact iso-norm, iso-MAC, iso-dimension (`N = 80`) hybrid reservoir** (`hybrid_50_50`: 20 harmonic pairs + 20 arc-length-excluded broadband backbone pairs, `W = Q B_hyb50 Q^T`, `19,520` MAC/step):
1. Retain strong frequency-matched noise rejection on `H3` (beating `broadband_ortho`, `detuned_hybrid_50_50`, and class-matched 80-tap FIR),
2. **Eliminate PF-J15's `W6` broadband `H5` collapse** (`>= -0.15` vs `broadband_ortho` in BOTH classes and `>= +0.25` rescue over `harmonic_pure`), **AND**
3. **Lie strictly above the 50/50 time-sharing chord** (Pareto improvement over switching 50/50 between pure specialists: `R²(hybrid_50_50) > 0.5 * R²(harmonic_pure) + 0.5 * R²(broadband_ortho) + 0.02` on BOTH `H3` and `H5`)?
   - *Identifiability note (Dove B1):* In `linear_res`, `Q B_hyb50 Q^T` is an exact orthogonal direct sum of invariant harmonic and broadband subspaces that do not interact; beating the 50/50 chord there reflects feature union and diminishing-returns saturation, NOT cross-mode interaction synergy. `X6` tests strictly whether a single `N = 80` hybrid reservoir beats 50/50 time-sharing between pure specialists.

---

## 2. Substrates & Strictly Causal Continuous Washout (Inherited Verified Spec from PF-J15 `458b385`)

- `N = 80`, `D_in = 1`, `D_out = 1`, `washout = 200`, `T = 4000` (4 blocks × 1000).
- Input weights `W_in = 0.5 * rng.standard_normal(N)` from `default_rng(seed)` (identical across all 6 recurrent arms on each seed).
- **Strictly causal continuous washout (zero phase jump, zero future leakage):** Every benchmark generates continuous length-`WASH + T = 4200` `inp_full[0..4199]` where `inp_full[0..199]` is the true continuous pre-roll immediately preceding `inp_full[200..4199]`. Recurrent arms evolve from `x_{-1} = 0` over `0..4199` and record `S[t - WASH]` for `t >= WASH`; `tapped_delay_ctrl` reads strictly causal `u_buf[t] = [inp_full[WASH+t], ..., inp_full[WASH+t-79]]`.
- **`tanh`:** `x_t = tanh(g * (W @ x_{t-1}) + W_in * inp_full[t])`.
- **`linear_res` (unleaked linear resonant state-space with hard linearity guard):**
  `x_t = clip(g * (W @ x_{t-1}) + W_in * inp_full[t], -10.0, 10.0)`, `g < 1`, `clip_frac` reported over `(WASH + T) * N`.
  - **Calibration feasibility filter:** exclude any `(g, q)` candidate with `mean_clip_frac >= 0.01` (`1%`) on `H1 + H2` (fallback to min `clip_frac` only if all exceed `1%`).
  - **Confirmatory linearity guard:** any `linear_res` `(arm × bench)` cell with `mean_clip_frac >= 0.05` (`5%`) flags `linearity_violation = True` and disqualifies `hybrid_50_50` on `X1`/`X2`.

---

## 3. Exact Frozen Eigen-Spectrum Topologies & Symmetric Backbone-Exclusion Rule (7 Paired Arms)

### Shared RNG draws from `rng = np.random.default_rng(seed)`
1. `G = rng.standard_normal((N, N))`; `Q, R = np.linalg.qr(G)`; `Q = Q * np.where(np.diag(R) >= 0.0, 1.0, -1.0)` (Haar-uniform `Q in O(80)`, shared identically by Arms 1–5).
2. `W_in = 0.5 * rng.standard_normal(N)` (shared identically by Arms 1–6).
3. `W_fir = (1.0 / sqrt(float(N))) * rng.standard_normal((N, N))` (used by `tapped_delay_ctrl` in `tanh`).

Given 40 angles `theta_0..theta_39 in (0, pi)`, `B(theta)` is the exact `80 × 80` block-diagonal matrix of forty `2 × 2` rotations `[[cos(theta_m), -sin(theta_m)], [sin(theta_m), cos(theta_m)]]` (`B^T B = I_80`).

### Exact eigen-angle constructors & symmetric backbone-exclusion rule (Dove B2)
- `omega_0 = pi / 10`, `phi = (1 + sqrt(5)) / 2`.
- Harmonic centers: `C_harm = [1, 2, 3, 4] * omega_0` (`[0.3142, 0.6283, 0.9425, 1.2566]`).
- Golden-ratio detuned centers: `C_det = [1, 2, 3, 4] * phi * omega_0` (`[0.5083, 1.0166, 1.5250, 2.0333]`).
- `comb_n(centers, n_per) = concat([c + linspace(-0.03, 0.03, n_per) for c in centers])` (comb half-width `0.030 rad`).
- `unif(M) = [pi * (m + 0.5) / M for m in 0..M-1]` (used only for pure `broadband_ortho`, `M = 40`).
- **Symmetric excluded-backbone rule `excl_backbone(centers, M, excl = 0.080)` (applied identically to `hybrid_50_50`, `detuned_hybrid_50_50`, and `hybrid_30_70`):**
  1. Remove the 4 exclusion windows `[c_k - 0.080, c_k + 0.080]` (`c_k in centers`, clipped to `[0, pi]` and merged if overlapping) from `(0, pi)` to obtain the sorted surviving open intervals `I_j = [a_j, b_j]` with total surviving arc length `L_tot = sum_j (b_j - a_j)` (`L_tot = pi - 0.640 = 2.50159 rad` identically for both `C_harm` and `C_det`).
  2. Place `M` backbone angles at exact arc-length midpoints `s_m = (m + 0.5) * L_tot / M` (`m = 0..M-1`), mapped piecewise-linearly onto `I_j`.
- **Frozen Gap Invariant (verified before any calibration/test run — script aborts if violated, logged in `results/calibration.json`):**
  - `min_edge_gap >= 0.045 rad` for `hybrid_50_50` (`0.05870 rad`), `detuned_hybrid_50_50` (`0.05946 rad`), and `hybrid_30_70` (`0.06080 rad`), **AND**
  - `|gap(hybrid_50_50) - gap(detuned_hybrid_50_50)| <= 0.005 rad` (exact value: `0.00076 rad`).
- *Spacing note vs `broadband_ortho` (Dove note #6):* `broadband_ortho` (`unif(40)`) places its nearest mode `0.039 rad` from each `H1/H3` tone, while the `20`-pair excluded backbone sits `>= 0.089 rad` from comb centers (`>= 0.059 rad` from comb edges); this structural spacing difference is part of what `X2` measures.

### 7 Arms (all using locked Architecture v8/v9 `1×` `fixed_kalman`, `W_out = 0`, `P = I_N`, `R = 1.0`)
1. **`hybrid_50_50` (SOLE PRIMARY CANDIDATE — 50% harmonic + 50% excluded broadband, iso-MAC):**
   - `theta_hyb50 = concat([comb_n(C_harm, 5), excl_backbone(C_harm, 20, 0.080)])` (`20 + 20 = 40` pairs).
   - `W = Q @ B(theta_hyb50) @ Q^T` (`nnz = 6,400`, `||W||_2 = rho(W) = 1.0`, `19,520` MAC).
2. **`hybrid_30_70` (PARETO CONTINUUM POINT — 30% harmonic + 70% excluded broadband, iso-MAC):**
   - `theta_hyb30 = concat([comb_n(C_harm, 3), excl_backbone(C_harm, 28, 0.080)])` (`12 + 28 = 40` pairs; same B2 exclusion rule prevents Pareto-curve kinks).
   - `W = Q @ B(theta_hyb30) @ Q^T` (`nnz = 6,400`, `||W||_2 = rho(W) = 1.0`, `19,520` MAC).
3. **`detuned_hybrid_50_50` (SPECIFICITY & SYMMETRY CONTROL — 50% `phi`-detuned + 50% excluded broadband, iso-MAC):**
   - `theta_dethyb50 = concat([comb_n(C_det, 5), excl_backbone(C_det, 20, 0.080)])` (`20 + 20 = 40` pairs).
   - `W = Q @ B(theta_dethyb50) @ Q^T` (`nnz = 6,400`, identical `Q, W_in, ||W||_2, MAC`, and **identical backbone rule** as Arm 1).
4. **`harmonic_pure` (PURE NARROWBAND ANCHOR — PF-J15 `harmonic_bank`, 100% harmonic):**
   - `theta_harm = comb_n(C_harm, 10)` (`40` harmonic pairs); `W = Q @ B(theta_harm) @ Q^T` (`19,520` MAC).
5. **`broadband_ortho` (PURE BROADBAND ANCHOR — PF-J15 `broadband_ortho`, 0% harmonic):**
   - `theta_unif = unif(40)` (`40` uniform pairs); `W = Q @ B(theta_unif) @ Q^T` (`19,520` MAC).
6. **`hybrid_block_diag` (LOW-MAC ALIGNED HYBRID ABLATION — `40×` fewer reservoir MACs, PF-J15 `F1` follow-up):**
   - `W = B(theta_hyb50)` (unrotated `2 × 2` blocks, `nnz = 160`, `13,280` total MAC; pre-registered as a **`tanh`-only** coordinate-alignment check at matched `(g, q)` in firewalled `G1`).
7. **`tapped_delay_ctrl` (CLASS-MATCHED NON-RECURRENT 80-TAP FIR CONTROL — zero recurrence):**
   - `linear_res`: raw causal lag vector `x_t = u_buf[t]` (`13,040` MAC).
   - `tanh`: nonlinear matched FIR `x_t = tanh(W_fir @ u_buf[t])` (`19,440` MAC).

---

## 4. Exact Frozen Benchmarks (`H1–H5` Primary + Firewalled `G3` `H6_switch_harm_broad`)

### Stream RNG firewall
Fresh base **`1010000`**: `rng = np.random.default_rng(1010000 + seed * 37 + bench_idx * 131)` (strictly disjoint from PF-J1..PF-J15 and all Dove audits). Length `L = T + WASH + 40 = 4240`, `idx_full = 0..4199`, `idx_eval = 200..4199`.

### Primary Benchmarks `H1–H5` (EXACT frozen equations from Dove-approved PF-J15 `458b385`)
1. **`H1_harmonic_clean` (`bench_idx=0`, cal):** modulated triad `[1, 2, 3] * omega_0` (`rho_env = 0.98`, `burn = 200`, unit standardized `s`), clean `inp_full = s[0..4199]`, `tgt = y_clean(s)[idx_eval]` where `y_clean(s)[t] = 0.60*s[t+5] + 0.25*s[t-7] + 0.15*tanh(2*s[t]*s[t-2]*s[t-5])`.
2. **`H2_inharmonic_clean` (`bench_idx=1`, cal):** gap-centered inharmonic triad `[0.7854, 1.3900, 1.7800] rad/step` (`>= 0.103 rad` clear of all harmonic and `phi`-detuned narrowband combs), clean `inp_full`, `tgt = y_clean(s)[idx_eval]`.
3. **`H3_harmonic_noisy_stress` (`bench_idx=2`, PRIMARY STRESS, untuned):** harmonic triad `[1, 2, 3] * omega_0` + broadband white noise (`pre-roll sigma = 0.5`; 4 blocks `sigma_in = [0.5, 1.0, 2.0, 0.5]`, `+6, 0, -6, +6 dB`), clean target `y_clean(s)[idx_eval]`.
4. **`H4_freq_shift_fragility` (`bench_idx=3`, ADVERSARIAL STRESS, untuned):** `s_harm` (`[1,2,3]*omega_0`) and `s_det` (`[1,2,3]*phi*omega_0`); pre-roll `s_harm + 0.5*eps`; blocks `[(s_harm, 0.5), (s_det, 0.5), (s_det, 1.5), (s_harm, 0.5)]`.
5. **`H5_broadband_ar_control` (`bench_idx=4`, PRIMARY BROADBAND SAFETY, untuned):** stationary AR(2) (`burn = 200`, `u[i] = 0.35*u[i-1] - 0.20*u[i-2] + eps[i]`, standardized `u`), `inp_full = u[0..4199]`, `tgt = 0.60*u[idx-3] + 0.25*u[idx-9] + 0.15*tanh(2*u[idx]*u[idx-2]*u[idx-5])`.

### Firewalled Single-Episode Regime-Switching Benchmark (`G3` ONLY — NOT in `X1–X7`)
6. **`H6_switch_harm_broad` (`bench_idx=5`, FIREWALLED `G3` ONLY, saved to `results/g3_switch_trials.csv`):**
   - Independent `s_harm` (`[1,2,3]*omega_0`) and standardized broadband AR(2) `u`; pre-roll `s_harm[:WASH] + 1.5 * eps`.
   - 4 alternating blocks inside ONE episode:
     - `b = 0, 2`: noisy harmonic `inp = s_harm + 1.5 * eps` (`-3.5 dB`), `tgt = y_clean(s_harm)`
     - `b = 1, 3`: clean broadband AR(2) `inp = u`, `tgt = y_ar(u)` (`0.60*u[t-3] + 0.25*u[t-9] + 0.15*tanh(2*u[t]*u[t-2]*u[t-5])`).

**Zero tuning on `H3`, `H4`, `H5`, or `H6_switch_harm_broad`.** Calibration uses `H1 + H2` ONLY.

---

## 5. Calibration & Seed Firewall (`8101–8110`, `H1 + H2` ONLY, per `(cls, arm)`, frozen)

- **Seed firewall (strictly disjoint from PF-J1..PF-J15 and all Dove audits):**
  - Calibration: **`8101–8110`** (`10` fresh seeds, `H1 + H2` ONLY).
  - Test: **`8201–8240`** (`40` fresh paired seeds, run ONCE → `2,800` primary rows in `results/trials.csv`, plus firewalled `G1` matched-`g` rows, `G3` `H6` rows, and `G4` `cont_nlms` rows in separate CSVs).
  - Stream RNG base: **`1010000`**.
- **Per-`(cls, arm)` grid search on `H1 + H2` (exact equal `24`-point budget across all recurrent arms; all `*_edge` flags, `cal_clip_frac`, and B2 angle-gap invariants logged):**
  - `g in {0.70, 0.85, 0.92, 0.96, 0.985, 0.995}` (unused for `tapped_delay_ctrl`).
  - `q in {1e-5, 1e-4, 1e-3, 1e-2}`.
  - Maximize mean pooled `R²` on `H1 + H2` subject to **`mean_clip_frac < 0.01`** in `linear_res`.
  - For firewalled `G4` (`cont_nlms`, `eps = 1e-6`): calibrate `mu in {0.05, 0.1, 0.3, 0.5, 1.0}` on `H1 + H2` at frozen `g`.
- Frozen parameters + edge flags + B2 gap invariants saved to `results/calibration.json`.

---

## 6. Metrics, Exact MAC/Memory Accounting & Seed-Clustered `t_39` CIs + Holm-Bonferroni

- **Accuracy:** Scalar `R²` primary (+ `mse`, `r2_lin`, per-block `blk0..blk3`, equal-block `eq`, `H4` shifted `blk1+blk2`, `H4` recovery `blk3`).
- **Inference:** Seed-clustered `n = 40` Student `t_{39, 0.975} = 2.0227 * SE_seed` 95% CIs, exact closed-form `df = 39` two-sided `p`-values, and a separate top-level **Holm-Bonferroni step-down gate (`HB`, `alpha = 0.05`)** across the 7 directional primary p-values (`X1..X7`).
- **Exact MAC/step & memory accounting (MAC proxy, NOT joules; 100% scalar error supervision; `fixed_kalman` readout `13,040` matching PF-J14/J15; `G4 cont_nlms = 240`):**

  | Arm | `nnz(W)` / FIR | Feature MAC | Readout MAC (`fixed_kalman`) | Total MAC/step | Ratio vs `broadband_ortho` | Total Memory Floats |
  |---|---:|---:|---:|---:|---:|---:|
  | `hybrid_50_50` (PRI) | `6,400` | `6,480` | `13,040` | `19,520` | **`1.00×`** | `12,960` |
  | `hybrid_30_70` (PARETO) | `6,400` | `6,480` | `13,040` | `19,520` | **`1.00×`** | `12,960` |
  | `detuned_hybrid_50_50` (SPEC) | `6,400` | `6,480` | `13,040` | `19,520` | **`1.00×`** | `12,960` |
  | `harmonic_pure` (ANCHOR) | `6,400` | `6,480` | `13,040` | `19,520` | **`1.00×`** | `12,960` |
  | `broadband_ortho` (ANCHOR) | `6,400` | `6,480` | `13,040` | `19,520` | **`1.00×`** | `12,960` |
  | `hybrid_block_diag` (LOW) | `160` | `240` | `13,040` | `13,280` | `0.68×` (`40×` lower res.) | `6,720` |
  | `tapped_delay_ctrl` (`lin` / `tanh`) | `0 / 6,400` | `0 / 6,400` | `13,040` | `13,040 / 19,440` | `0.67× / 1.00×` | `6,560 / 12,880` |

---

## 7. ONE Pre-Registered Primary Outcome & Statistically Hardened Falsifiers (`X1–X7` + `HB`, Strict Conjunction)

**Primary claim:** `hybrid_50_50` (Arm 1) breaks PF-J15's narrowband-vs-broadband collapse and achieves a Pareto improvement above the 50/50 time-sharing chord of pure specialists **ONLY IF ALL 7 gates `X1–X7` AND top-level Holm-Bonferroni gate `HB` PASS (zero falsifiers triggered)**:

- **X1 (Clean harmonic gain `H1` — ceiling-safe):** on `H1`, (`hybrid_50_50 - broadband_ortho < +0.005` pooled AND relative MSE reduction `< 0.10`), **OR** `t_{39}` CI lower bound `<= 0.0`, **OR** `<= 0.0` in either class (`tanh`, `linear_res`), **OR** `linear_res` `linearity_violation`. *(Clean `H1` vs class-matched `tanh` FIR delta is also reported explicitly alongside `X1` per PF-J15 narrowing.)*
- **X2 (Substantial resonant noise rejection `H3`):** on `H3`, `hybrid_50_50 - broadband_ortho < +0.10` pooled **OR** `t_{39}` CI lower bound `<= 0.0` **OR** `<= 0.0` in either class on pooled OR equal-block R², **OR** `linear_res` `linearity_violation`.
- **X3 (Frequency-matching specificity vs `detuned_hybrid_50_50`):** `hybrid_50_50 - detuned_hybrid_50_50 < +0.03` on `H1 + H3` pooled **OR** `t_{39}` CI lower bound `<= 0.0` **OR** `<= 0.0` in either class on `H3`.
- **X4 (Non-triviality vs class-matched 80-tap FIR `tapped_delay_ctrl`):** `hybrid_50_50 - tapped_delay_ctrl < +0.05` on `H3` pooled **OR** `t_{39}` CI lower bound `<= 0.0` **OR** `<= 0.0` in either class (`tanh` vs nonlinear `tanh` FIR; `linear_res` vs linear FIR).
- **X5 (Broadband `H5` rescue — clears PF-J15's failed `W6` bar):** `hybrid_50_50 - broadband_ortho < -0.15` on `H5` in **EITHER** class (`tanh` or `linear_res`), **OR** `hybrid_50_50 - harmonic_pure < +0.25` pooled on `H5` (or `t_{39}` CI `<= 0.0` or `<= 0.0` in either class).
- **X6 (Above the 50/50 time-sharing chord — Pareto improvement over switching between pure specialists):**
  With `chord_50 = 0.5 * R²(harmonic_pure) + 0.5 * R²(broadband_ortho)` paired per `(seed, bench, cls)`:
  `hybrid_50_50 - chord_50 <= +0.02` on `H3` pooled **OR** `<= +0.02` on `H5` pooled **OR** either `t_{39}` CI lower bound `<= 0.0` **OR** `<= 0.0` in either class on `H3` OR `H5`.
  *(Logical-dependence transparency, Dove note #2: Given PF-J15's `H5` levels [`~0.92` broadband vs `~0.32` pure harmonic], passing `X5`'s `>= -0.15` floor already implies `X5`'s `+0.25` rescue and `X6`'s `H5` chord margin; in practice `X6` is decided by `H3`, and `H5` is NOT counted as a second independent win. In `linear_res`, beating `chord_50` reflects feature union + diminishing-returns saturation, not nonlinear interaction.)*
- **X7 (`H4` shifted symmetry + `blk3` recovery):**
  `detuned_hybrid_50_50 - hybrid_50_50 < +0.02` pooled on `H4 blk1+blk2` (or `t_{39}` CI `<= 0.0` or `<= 0.0` in either class), **OR** `hybrid_50_50 - detuned_hybrid_50_50 <= 0.0` pooled on `H4` recovery `blk3`.
- **HB (Separate top-level Holm-Bonferroni gate, `alpha = 0.05`):**
  Holm-Bonferroni step-down across the 7 directional primary p-values (`p_X1` from `H1 R²` delta; `p_X2` from `H3` vs `broadband_ortho`; `p_X3` from `H1+H3` vs `detuned_hybrid_50_50`; `p_X4` from `H3` vs `tapped_delay_ctrl`; `p_X5` from `H5` vs `harmonic_pure`; `p_X6 = max(p_H3_chord, p_H5_chord)`; `p_X7` from `H4 blk1+2` reversal) MUST satisfy `p_adj < 0.05` for all 7 gates.

---

## 8. Firewalled Diagnostics Only (`G1–G4` — CANNOT Rescue Failed Primary)

- **G1 (`tanh`-only `hybrid_block_diag` `40×` lower-reservoir-MAC + EXACT MATCHED-`(g, q)` audit, saved in `results/g1_matched_g_trials.csv`):**
  Pre-registered as a **`tanh`-only** coordinate-alignment question (since `linear_res` is orthogonally similar up to `Q^T W_in` and clipping; `linear_res` is logged only as a sanity check): compares unrotated `W = B(theta_hyb50)` (`nnz = 160`, `13,280` MAC) vs dense `hybrid_50_50` (`Q B Q^T`, `19,520` MAC) at **exact matched `(g, q)`** of `hybrid_50_50` on fresh test seeds `8201–8240` (and also at independently calibrated `(g, q)`).
- **G2 (4-point spectral Pareto curve `p in {0%, 30%, 50%, 100%}`):** Maps `broadband_ortho`, `hybrid_30_70`, `hybrid_50_50`, and `harmonic_pure` across `(H1, H2, H3, H4, H5)` — all hybrid arms built with the exact same `excl = 0.080` rule (zero collision kinks) — plus explicitly reports clean `H1` vs class-matched `tanh` FIR (`PF-J15` narrowing carry-forward).
- **G3 (`H6_switch_harm_broad` single-episode regime-switching audit, saved in `results/g3_switch_trials.csv`):** Evaluates all 7 arms on the alternating noisy-harmonic / broadband-AR(2) stream, reporting equal-block R² vs BOTH `harmonic_pure` and `broadband_ortho`.
- **G4 (`cont_nlms` `O(N)` readout generality audit on `H1–H5`, `eps = 1e-6`, saved in `results/g4_nlms_trials.csv`):** Reports ALL deltas transparently — vs `broadband_ortho`, vs `detuned_hybrid_50_50`, **explicitly vs class-matched FIR on `H1` and `H3`** (PF-J15 narrowing carry-forward), and vs `harmonic_pure` / `broadband_ortho` on `H5`.

---

## 9. Order of Execution

1. Dove's B1 + B2 + 6 hygiene fixes applied locally to `pf-j16-hybrid-spectrum/PROTOCOL.md` (this amendment; zero code, zero runs).
2. Upon Jessica's explicit **yes**, commit and push **standalone `pf-j16-hybrid-spectrum/PROTOCOL.md` amendment** to `main` (zero code, zero runs). **STOP** for Dove's fast GO re-check.
3. Wait for Dove GO + Jessica explicit **yes**, then implement `src/pf_j16.py` + `src/analyze.py`, verify B2 gap invariants & seed-`8101` invariants, run calibration (`8101–8110`) + single test sweep (`8201–8240`) once, report results to Jessica first (no push until her yes).

---

## 10. Not Claimed

Consciousness, proof of Patterned Flow, universal spectral optimality, nonlinear cross-mode synergy in `linear_res`, or hardware/chip energy performance. Scope is two toy `N = 80` recurrent substrates (`tanh` and linearity-guarded unleaked `linear_res`) on synthetic modulated multi-tone and broadband AR(2) streams, 100% scalar error supervision, locked `fixed_kalman` readout (with `cont_nlms` audited in `G4`), and MAC proxy (not joules).
