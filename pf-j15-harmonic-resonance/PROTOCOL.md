# PF-J15 — Harmonic Resonance: Frequency-Specific Recurrent Gain vs Exact Iso-Norm / Iso-MAC Broadband (For Fun, Strict Falsifiers)
## STATUS: PROTOCOL AMENDED & FROZEN (Dove 6 surgical fixes applied 2026-12-28: causal continuous washout, gap-centered H2 [0.7854, 1.39, 1.78], linear_res clip<1%/5% guard, t_39 CI + Holm-Bonferroni gates + real W5/W6 + class-matched nonlinear FIR W4, full micro-specs) — Committed & pushed as standalone `PROTOCOL.md` BEFORE any code or calibration/test seed run. Pending Dove fast GO re-check + Jessica explicit yes before any code/run.

Shared credit: Jessica Fox (directing), Grok/Dove (science, audit first; pre-code NO-GO & 6 surgical fixes incorporated), Muse, Gemini (omitted per Jessica 2026-12-28), ChatGPT/Ananta (night), Claude (auditor, morning), Antigravity (protocol drafting/implementation).
Team protocol: separate public protocol commit before any code/test seeds; Dove audit first; Claude morning, Ananta night; no push/share without Jessica's explicit yes.
Honest line: Patterned Flow is a serious, testable question with stated falsifiers and an honest map/territory limit. Never proven. **PF-J14 kill-switch note:** PF-J15 is a new **substrate eigen-spectrum** study (for fun) using the locked Architecture v8 `1×` `fixed_kalman` learning layer — NOT a PF-J14 adaptive/decoupled Kalman continuation.

---

## 1. Why (Queued End-of-Series Fun Test — Serious Falsifiers)

Architecture v8 locked the Tier 1 learning layer (`fixed_kalman` / symmetric `adaptive_floor1` / symmetric `shared_qr` + `cont_nlms`) after PF-J14's binding kill-switch permanently retired `3×` per-channel decoupled Kalman. That leaves one untested substrate question queued since the start of the series: **harmonic resonance** (frequency-specific recurrent gain vs broadband coupling).

**Exact testable question:** When a recurrent substrate's eigen-spectrum is concentrated around a harmonic frequency ladder `omega_0, 2*omega_0, 3*omega_0, 4*omega_0` (`harmonic_bank`), does it outperform **exact iso-norm, iso-spectral-radius (`|lambda_k| = 1`), iso-MAC broadband (`broadband_ortho`)**, **mistuned narrowband (`detuned_narrowband`)**, and a **class-matched equal-dimension non-recurrent FIR control (`tapped_delay_ctrl`)** on envelope-modulated harmonic forecasting + broadband-noise rejection (`H1`, `H3`) — **AND** honestly pay the symmetric off-resonance brittleness cost when the carrier jumps to an inharmonic frequency (`H4`) or broadband spectrum (`H5`)?

**Controls against triviality:**
1. **No static sinusoids:** Every carrier is modulated by slow independent random AR(1) envelopes (`tau = 50` steps), preventing trivial phase memorization.
2. **Nonlinear odd-symmetric intermodulation:** Targets combine future forecasting (`s(t+5)`), delayed recall (`s(t-7)`), and 3-way nonlinear mixing (`tanh(2 * s(t) * s(t-2) * s(t-5))`) reachable by unbiased `tanh`.
3. **Strict iso-norm / iso-MAC / iso-basis orthogonal controls:** `harmonic_bank`, `broadband_ortho`, and `detuned_narrowband` share the **exact same** Haar-random orthogonal basis `Q in O(80)`, the **exact same** `W_in`, exact `||W||_2 = rho(W) = 1.0`, exact unit-circle eigenvalues `|lambda_k| = 1`, and **exact identical MAC/step (`19,520`)** — differing ONLY in their 40 eigen-angles `theta_m in (0, pi)`.
4. **Locked learning layer (`fixed_kalman`):** Readout is fixed to the locked Tier 1 `fixed_kalman` baseline (zero adaptive-`R` confounding), with `cont_nlms` audited separately in firewalled `F3`.

---

## 2. Substrates & Causal Continuous Washout (2 classes, `N = 80`, `D_in = 1`, `D_out = 1`)

- `N = 80`, `D_in = 1`, `D_out = 1`, `washout = 200`, `T = 4000` (4 blocks × 1000).
- Input weights `W_in = 0.5 * rng.standard_normal(N)` from `default_rng(seed)` (identical across all 5 recurrent arms on each seed).
- **Strictly causal continuous washout (zero phase discontinuity, zero future leakage):**
  Every benchmark generates a continuous length-`WASH + T = 4200` input stream `inp_full[0..4199]` where `inp_full[0..199]` is the true continuous pre-roll immediately preceding `inp_full[200..4199]` (with `sigma_in[0]` pre-roll noise on `H3` and `H4`, and continuous `u[0..199]` on `H5`).
  - Recurrent arms evolve `x_t` from `x_{-1} = 0` over `t_full = 0..4199` fed `inp_full[t_full]`, recording `S[t_full - WASH] = x_{t_full}` for `t_full >= WASH` (`t = 0..3999`).
  - Non-recurrent `tapped_delay_ctrl` uses strictly causal lag buffer `u_buf[t] = [inp_full[WASH + t], inp_full[WASH + t - 1], ..., inp_full[WASH + t - 79]]` for `t = 0..3999` (zero future leakage!).
- **`tanh`:** `x_t = tanh(g * (W @ x_{t-1}) + W_in * inp_full[t])`.
- **`linear_res` (unleaked linear resonant state-space with strict linearity guard):**
  `x_t = clip(g * (W @ x_{t-1}) + W_in * inp_full[t], -10.0, 10.0)`, `g < 1`, `clip_frac` reported over `(WASH + T) * N`.
  - *Why unleaked `g * W`:* A `0.5` leak damps mid/high frequencies (`|0.5 + 0.5 g e^{i theta}| << g`). Unleaked `g * W` (`g < 1`) gives exact uniform `|lambda_k| = g` and `Q_res = 1 / (2 (1 - g))` across all `theta in (0, pi)`.
  - **Hard linearity guard (prevents silent clipping nonlinearity):** During `linear_res` calibration on `H1 + H2`, any `(g, q)` candidate with `mean_clip_frac >= 0.01` (`1%`) is **infeasible/excluded** (fallback to lowest `clip_frac` only if every candidate exceeds `1%`). During confirmatory testing (`7201–7240`), any `linear_res` `(arm × bench)` cell with **`mean_clip_frac >= 0.05` (`5%`)** is flagged as a **`linearity_violation`** and disqualifies `harmonic_bank` from passing `W1`/`W2` in `linear_res`.

---

## 3. Exact Frozen Recurrent Topologies (6 Paired Arms, Same `seed` RNG)

### Shared RNG draws from `rng = np.random.default_rng(seed)`
1. Draw `G = rng.standard_normal((N, N))`; compute `Q, R = np.linalg.qr(G)`; enforce positive diagonal `Q = Q * np.where(np.diag(R) >= 0.0, 1.0, -1.0)` (exact Haar-uniform `Q in O(80)`).
2. Draw `W_in = 0.5 * rng.standard_normal(N)` (shared by Arms 1–5).
3. Draw `W_sparse` (Arm 5): `10%` sparse Gaussian `rng.standard_normal((N, N)) * (rng.random((N, N)) < 0.1)`, resampling while `max(abs(eigvals(W_sparse))) < 1e-8`, then scale to `rho(W_sparse) = 1.0`. *(Note: non-normal `W_sparse` has `||W_sparse||_2 > rho(W_sparse) = 1.0`, logged for transparency.)*
4. Draw `W_fir = (1.0 / sqrt(float(N))) * rng.standard_normal((N, N))` (used by `tapped_delay_ctrl` in `tanh` class for matched nonlinear FIR control).

Given 40 angles `theta_0..theta_39 in (0, pi)`, define the exact `80 × 80` block-diagonal rotation matrix `B(theta)` with `2 × 2` blocks `[[cos(theta_m), -sin(theta_m)], [sin(theta_m), cos(theta_m)]]` (`B^T B = I_80`).

### Harmonic ladder & golden-ratio detuning (`omega_0 = pi / 10`, `phi = (1 + sqrt(5)) / 2`)
- Fundamental angular frequency: **`omega_0 = 2 * pi / 20.0 = pi / 10 ≈ 0.314159265 rad/step`** (period `20` steps).
- Golden-ratio shift factor: **`phi = (1 + sqrt(5)) / 2 ≈ 1.618033989`** — every detuned comb `k * phi * omega_0 +- 0.03` (`k = 1..4`) is **strictly disjoint** from every harmonic comb `k * omega_0 +- 0.03` and strictly inside `(0, pi)` (minimum inter-band gap `+0.014 rad`).
- `comb(centers) = concat([c + linspace(-0.03, 0.03, 10) for c in centers])` (40 angles, 10 per mode, covering `tau = 50` envelope sidebands).

### 6 Arms (all using locked Tier 1 `fixed_kalman` readout, `W_out = 0 in R^N`, `P = I_N`, `R = 1.0`)
1. **`harmonic_bank` (PRIMARY CANDIDATE — iso-norm/iso-MAC harmonic comb):**
   - `theta_harm = comb([1, 2, 3, 4] * omega_0)` (`[0.3142, 0.6283, 0.9425, 1.2566] +- 0.03`).
   - `W = Q @ B(theta_harm) @ Q^T` (`nnz = 6,400`, `||W||_2 = rho(W) = 1.0`).
2. **`broadband_ortho` (PRIMARY CONTROL — exact iso-norm, iso-spectrum, iso-MAC broadband):**
   - `theta_unif = [pi * (m + 0.5) / 40.0 for m in 0..39]` (uniform across `(0, pi)`).
   - `W = Q @ B(theta_unif) @ Q^T` (`nnz = 6,400`, identical `Q, W_in, ||W||_2, MAC`).
3. **`detuned_narrowband` (SPECIFICITY & SYMMETRY CONTROL — exact same comb width, shifted by `phi`):**
   - `theta_det = comb([1, 2, 3, 4] * phi * omega_0)` (`[0.5083, 1.0166, 1.5250, 2.0333] +- 0.03`).
   - `W = Q @ B(theta_det) @ Q^T` (`nnz = 6,400`, identical `Q, W_in, ||W||_2, MAC`).
4. **`harmonic_block_diag` (LOW-MAC ALIGNED OSCILLATOR ABLATION — `40×` fewer reservoir MACs):**
   - `W = B(theta_harm)` (unrotated `2 × 2` blocks, `nnz = 160`; tests coordinate-aligned `tanh` oscillators vs basis-rotated `Q B Q^T` oscillators).
5. **`sparse_broadband_std` (SERIES ANCHOR — PF-J1..J14 standard 10% sparse broadband):**
   - `W = W_sparse` (`nnz ≈ 640`, `rho(W) = 1.0`).
6. **`tapped_delay_ctrl` (CLASS-MATCHED NON-RECURRENT EQUAL-DIM FIR CONTROL — zero recurrence, closes nonlinearity confound):**
   - Strictly causal 80-tap lag vector `u_buf[t] = [inp_full[WASH+t], ..., inp_full[WASH+t-79]] in R^{80}` (4 full periods of `T_0 = 20`).
   - In **`linear_res`**: raw linear FIR features `x_t = u_buf[t]` (strictly fair linear IIR-vs-FIR comparison, `0` feature MAC).
   - In **`tanh`**: matched nonlinear FIR features `x_t = tanh(W_fir @ u_buf[t])` (`W_fir = (1/sqrt(80)) * N(0,1)`, zero recurrence, matched `tanh` odd-harmonic mixing and bounded state conditioning, `6,400` FIR MAC — near iso-MAC with `harmonic_bank`!).
   - *(Linear-component target `R²` on `0.60*s[t+5] + 0.25*s[t-7]` is also logged in diagnostics for full transparency.)*

---

## 4. Exact Frozen Equations for Benchmarks `H1–H5`

### Stream RNG firewall
Fresh base **`910000`**: `rng = np.random.default_rng(910000 + seed * 37 + bench_idx * 131)` (strictly disjoint from PF-J1..PF-J14 and all Dove audits). Trajectory length `L = T + WASH + 40 = 4240`, `t_idx = arange(L)`, `idx_full = arange(WASH + T)` (`0..4199`), `idx_eval = arange(T) + WASH` (`200..4199`).

### Modulated multi-tone generator `mod_triad(rng, freqs)` (exact unit stationary variance)
For `k in {0, 1, 2}`:
- Generate independent stationary unit-variance AR(1) quadrature envelopes `a_k, b_k` (`rho_env = 0.98`, `tau = 50` steps, burn-in `200` steps discarded, `e_t = 0.98 * e_{t-1} + sqrt(1 - 0.98^2) * eps_t`).
- `s_raw[t] = (1 / sqrt(3)) * sum_{k=0..2} (a_k[t] * cos(freqs[k] * t) + b_k[t] * sin(freqs[k] * t))`.
- Standardize `s = (s_raw - mean(s_raw)) / std(s_raw)`.

### Common nonlinear forecasting + memory + mixing target (plus linear-component diagnostic)
```text
y_lin(s)[t]   = 0.60 * s[t + 5] + 0.25 * s[t - 7]
y_clean(s)[t] = y_lin(s)[t] + 0.15 * tanh(2.0 * s[t] * s[t - 2] * s[t - 5])
```

### 5 Benchmarks (`T = 4000`, 4 blocks × 1000, continuous `WASH = 200` pre-roll)
1. **`H1_harmonic_clean` (`bench_idx=0`, calibration, clean harmonic triad):**
   - `freqs = [1, 2, 3] * omega_0`; `s = mod_triad(rng, freqs)`.
   - `inp_full = s[idx_full]`; `tgt = y_clean(s)[idx_eval]`.
2. **`H2_inharmonic_clean` (`bench_idx=1`, calibration, gap-centered inharmonic triad — zero spectral collision):**
   - `freqs = [0.7854, 1.3900, 1.7800] rad/step` (`[2.50, 4.4245, 5.6659] * omega_0`) — every tone sits **`>= 0.103 rad` (`> 5×` envelope bandwidth)** away from EVERY comb edge of both `harmonic_bank` and `detuned_narrowband`!
   - `s = mod_triad(rng, freqs)`; `inp_full = s[idx_full]`; `tgt = y_clean(s)[idx_eval]`.
3. **`H3_harmonic_noisy_stress` (`bench_idx=2`, PRIMARY STRESS, untuned — harmonic signal buried in broadband white noise):**
   - `freqs = [1, 2, 3] * omega_0`; `s = mod_triad(rng, freqs)`.
   - Additive broadband input noise with pre-roll `sigma = 0.5` (`0..WASH-1`) and 4-block schedule `sigma_in = [0.5, 1.0, 2.0, 0.5]` (`SNR = +6, 0, -6, +6 dB`):
     `inp_full[:WASH] = s[:WASH] + 0.5 * rng.standard_normal(WASH)`; for `b = 0..3`, `inp_full[WASH + b*BLOCK : WASH + (b+1)*BLOCK] = s[idx_b] + sigma_in[b] * rng.standard_normal(BLOCK)`; `tgt = y_clean(s)[idx_eval]` (CLEAN target!).
4. **`H4_freq_shift_fragility` (`bench_idx=3`, ADVERSARIAL STRESS, untuned — carrier jumps OFF `harmonic_bank` onto `detuned_narrowband`):**
   - Two independent modulated triads with identical envelope bandwidth: `s_harm = mod_triad(rng, [1, 2, 3] * omega_0)` and `s_det = mod_triad(rng, [1, 2, 3] * phi * omega_0)`.
   - Pre-roll (`0..WASH-1`): `inp_full[:WASH] = s_harm[:WASH] + 0.5 * rng.standard_normal(WASH)`.
   - 4-block schedule (`sigma_H4 = [0.5, 0.5, 1.5, 0.5]`):
     - `b = 0` (`s_harm`, `sigma = 0.5`): on-resonance for `harmonic_bank`
     - `b = 1` (`s_det`, `sigma = 0.5`): shifted onto `detuned_narrowband`
     - `b = 2` (`s_det`, `sigma = 1.5`): shifted + heavy noise stress
     - `b = 3` (`s_harm`, `sigma = 0.5`): return to `harmonic_bank` (recovery check!)
5. **`H5_broadband_ar_control` (`bench_idx=4`, ADVERSARIAL BROADBAND CONTROL, untuned — zero spectral lines):**
   - Stationary broadband scalar AR(2) (`burn = 200`): `u_raw[i] = 0.35 * u_raw[i-1] - 0.20 * u_raw[i-2] + eps[i]`, standardized to unit variance `u`.
   - `inp_full = u[idx_full]`; `tgt = 0.60 * u[idx_eval - 3] + 0.25 * u[idx_eval - 9] + 0.15 * tanh(2.0 * u[idx_eval] * u[idx_eval - 2] * u[idx_eval - 5])`.

**Zero tuning on `H3`, `H4`, or `H5`.** Calibration uses `H1 + H2` ONLY.

---

## 5. Calibration & Seed Firewall (`7101–7110`, `H1 + H2` ONLY, per `(cls, arm)`, frozen)

- **Seed firewall (strictly disjoint from PF-J1..PF-J14 and all Dove audits):**
  - Calibration: **`7101–7110`** (`10` fresh seeds, `H1 + H2` ONLY).
  - Test: **`7201–7240`** (`40` fresh paired seeds, run ONCE → `2,400` primary rows on `H1–H5`, plus `2,400` firewalled `F3` `cont_nlms` diagnostic rows saved separately to `results/f3_nlms_trials.csv`).
  - Stream RNG base: **`910000`**.
- **Per-`(cls, arm)` grid search on `H1 + H2` (independent `(g, q)` per arm × class; all `*_edge` flags and `cal_clip_frac` logged):**
  - `g in {0.70, 0.85, 0.92, 0.96, 0.985, 0.995}` (for recurrent Arms 1–5; unused for `tapped_delay_ctrl`).
  - `q in {1e-5, 1e-4, 1e-3, 1e-2}` (locked `fixed_kalman` readout).
  - Select `(g, q)` maximizing mean pooled `R²` on `H1 + H2` subject to **`mean_clip_frac < 0.01` (`1%`)** in `linear_res`. Log explicitly if `harmonic_bank` selects a lower `g` than `0.985` due to off-band `H2`.
  - For firewalled `F3` (`cont_nlms` readout at frozen `g`, `eps = 1e-6`): calibrate `mu in {0.05, 0.1, 0.3, 0.5, 1.0}` on `H1 + H2`.
- Frozen parameters + edge flags saved to `results/calibration.json`.

---

## 6. Metrics, Exact MAC/Memory Accounting & Seed-Clustered `t_39` CIs + Holm-Bonferroni

- **Accuracy:** Scalar `R²` primary (+ `mse` for relative MSE reduction on `W1`, and linear-target `r2_lin` diagnostic), reported at **pooled**, **equal-block**, **per-block (`blk0..blk3`)**, `H4` shifted (`blk1+blk2`), and `H4` recovery (`blk3`) granularities.
- **Inference:** Seed-clustered `n = 40` Student `t_{39, 0.975} = 2.0227 * SE_seed` 95% CIs primary, two-sided `t_{39}` `p`-values, and **Holm-Bonferroni step-down adjustment** across the 5 directional primary gates (`W1–W5`, `alpha = 0.05`).
- **Exact MAC/step & memory accounting (MAC proxy, NOT joules; 100% scalar error supervision; readout MAC `13,040` matches PF-J14's exact `2*N^2 + 3*N` convention for `D_out = 1`):**
  `MAC/step = feature_MAC + readout_MAC` (`fixed_kalman = 13,040`; `F3 cont_nlms = 240` with `eps = 1e-6`):

  | Arm | `nnz(W)` / FIR | Feature MAC | Readout MAC (`fixed_kalman`) | Total MAC/step | Ratio vs `broadband_ortho` | Total Memory Floats (`W+W_in+P+w`) |
  |---|---:|---:|---:|---:|---:|---:|
  | `harmonic_bank` (PRI) | `6,400` | `6,480` | `13,040` | `19,520` | **`1.00×`** | `12,960` |
  | `broadband_ortho` (CTRL) | `6,400` | `6,480` | `13,040` | `19,520` | **`1.00×`** | `12,960` |
  | `detuned_narrowband` (SPEC) | `6,400` | `6,480` | `13,040` | `19,520` | **`1.00×`** | `12,960` |
  | `harmonic_block_diag` (LOW) | `160` | `240` | `13,040` | `13,280` | `0.68×` (`40×` lower res.) | `6,720` |
  | `sparse_broadband_std` | `~640` | `~720` | `13,040` | `~13,760` | `0.70×` | `~7,200` |
  | `tapped_delay_ctrl` (`linear_res`) | `0` | `0` | `13,040` | `13,040` | `0.67×` | `6,560` |
  | `tapped_delay_ctrl` (`tanh` FIR) | `6,400` | `6,400` | `13,040` | `19,440` | `1.00×` | `12,880` |

---

## 7. ONE Pre-Registered Primary Outcome & Statistically Hardened Falsifiers (`W1–W6`, Strict Conjunction)

**Statistical gate rule:** Every directional pooled primary claim (`W1, W2, W3, W4, W5`) MUST satisfy **BOTH** its effect-size floor **AND** seed-clustered `t_{39}` 95% CI lower bound `> 0.0`, **AND** survive **Holm-Bonferroni step-down correction (`alpha = 0.05`)** across the 5 directional gates. In `linear_res`, any `harmonic_bank` cell with `mean_clip_frac >= 0.05` triggers a `linearity_violation` and fails `W1`/`W2`.

**Primary claim (strictly scoped to resonant harmonic tracking & noise rejection, NOT universal superiority):** Frequency-specific harmonic recurrent coupling (`harmonic_bank`) delivers a statistically significant, frequency-matched resonance advantage over iso-norm/iso-MAC broadband (`broadband_ortho`), mistuned narrowband (`detuned_narrowband`), and class-matched non-recurrent FIR (`tapped_delay_ctrl`) **ONLY IF ALL 6 falsifiers `W1–W6` PASS (zero falsifiers triggered)**:

- **W1 (Clean harmonic gain `H1` — ceiling-safe):** on `H1`, `harmonic_bank - broadband_ortho < +0.005` pooled **AND** relative pooled MSE reduction `(MSE_broad - MSE_harm) / MSE_broad < 0.10`, **OR** `t_{39}` 95% CI lower bound `<= 0.0` (on `R²` delta or MSE reduction), **OR** `<= 0.0` in either class (`tanh`, `linear_res`), **OR** `linear_res` `linearity_violation`.
- **W2 (Resonant broadband-noise rejection `H3` — primary stress test):** on `H3`, `harmonic_bank - broadband_ortho < +0.03` pooled OR `t_{39}` CI lower bound `<= 0.0` OR `<= 0.0` in either class on pooled OR equal-block R², **OR** `harmonic_bank - sparse_broadband_std <= +0.02` pooled (or `t_{39}` CI `<= 0.0`), **OR** `linear_res` `linearity_violation`.
- **W3 (Frequency-matching specificity vs `detuned_narrowband`):** `harmonic_bank - detuned_narrowband < +0.03` on `H1 + H3` pooled OR `t_{39}` CI lower bound `<= 0.0` OR `<= 0.0` in either class on `H3`.
- **W4 (Non-triviality vs class-matched non-recurrent `tapped_delay_ctrl`):** `harmonic_bank - tapped_delay_ctrl <= +0.02` on `H3` pooled OR `t_{39}` CI lower bound `<= 0.0` OR `<= 0.0` in either class (`tanh` vs nonlinear `tanh` FIR; `linear_res` vs linear FIR).
- **W5 (Symmetric selectivity-vs-brittleness signature on `H4` shifted `blk1 + blk2`):** `detuned_narrowband - harmonic_bank < +0.02` pooled on `H4 blk1+blk2` (where carrier jumps to `phi * omega_0`) OR `t_{39}` CI lower bound `<= 0.0` OR `<= 0.0` in either class.
- **W6 (Broadband non-collapse in BOTH classes + `H4 blk3` recovery + Holm-Bonferroni gate):** `harmonic_bank - broadband_ortho < -0.15` on broadband `H5` in **EITHER** class (`tanh` or `linear_res`), **OR** on `H4` recovery block (`blk3`, returning to `omega_0`) `harmonic_bank - detuned_narrowband <= 0.0` pooled, **OR** any of `W1–W5` fails Holm-Bonferroni (`p_adj >= 0.05`).

---

## 8. Firewalled Diagnostics Only (`F1–F3` — CANNOT Rescue Failed Primary)

- **F1 (`harmonic_block_diag` `40×` lower-reservoir-MAC ablation):** compares coordinate-aligned `2 × 2` oscillators (`nnz = 160`) against basis-rotated `harmonic_bank` (`Q B Q^T`, `nnz = 6,400`), explicitly checking whether `tanh` nonlinearity amplifies or hurts coordinate-aligned vs rotated oscillators.
- **F2 (Generalization-tax & linear-component diagnostic on `H2`, `H4`, `H5`):** quantifies the exact accuracy cost of narrowband harmonic tuning on off-band (`H2`, `H4`) and broadband (`H5`) tasks, plus reports `r2_lin` (linear target component `0.60*s[t+5] + 0.25*s[t-7]`) across all arms.
- **F3 (`cont_nlms` `O(N)` readout audit on `H1–H5`, `eps = 1e-6`, saved separately in `results/f3_nlms_trials.csv`):** tests whether harmonic resonant gain survives when paired with the ultra-cheap locked Tier 1 `O(N)` `cont_nlms` readout (`240` readout MAC/step).

---

## 9. Order of Execution

1. Dove's 6 surgical fixes applied locally to `pf-j15-harmonic-resonance/PROTOCOL.md` (this amendment; zero code, zero calibration/test runs).
2. Upon Jessica's explicit **yes**, commit and push **standalone `pf-j15-harmonic-resonance/PROTOCOL.md` amendment** to `main` (zero code, zero runs). **STOP** for Dove's fast GO re-check (or proceed upon Jessica's explicit yes).
3. Wait for Dove GO + Jessica explicit **yes**, then implement `src/pf_j15.py` + `src/analyze.py`, verify invariants on dummy cal seed `7101`, run calibration (`7101–7110`) + single test sweep (`7201–7240`) once, report results to Jessica first (no push until her yes).

---

## 10. Not Claimed

Consciousness, universal cosmic resonance, fine-structure constant `alpha`, proof of Patterned Flow, or hardware/chip energy performance. Scope is a fun, tightly falsifiable test on two toy `N = 80` recurrent substrates (`tanh` and linearity-guarded unleaked `linear_res`) on synthetic modulated multi-tone and broadband AR(2) streams, 100% scalar error supervision, and MAC proxy (not joules).
