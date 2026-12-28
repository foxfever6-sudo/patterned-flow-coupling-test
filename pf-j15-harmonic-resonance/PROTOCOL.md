# PF-J15 — Harmonic Resonance: Frequency-Specific Recurrent Gain vs Exact Iso-Norm / Iso-MAC Broadband (For Fun, Strict Falsifiers)
## STATUS: PROTOCOL COMMITTED & FROZEN (2026-12-28) — Committed & pushed as standalone `PROTOCOL.md` BEFORE any code or calibration/test seed run. Pending Dove pre-code audit + Jessica explicit yes before any code/run.

Shared credit: Jessica Fox (directing), Grok/Dove (science, audit first), Muse, Gemini (omitted per Jessica 2026-12-28), ChatGPT/Ananta (night), Claude (auditor, morning), Antigravity (protocol drafting/implementation).
Team protocol: separate public protocol commit before any code/test seeds; Dove audit first; Claude morning, Ananta night; no push/share without Jessica's explicit yes.
Honest line: Patterned Flow is a serious, testable question with stated falsifiers and an honest map/territory limit. Never proven. This is a fun, tightly falsifiable test of harmonic/frequency-specific recurrent coupling after locking the learning layer in Architecture v8.

---

## 1. Why (Queued End-of-Series Fun Test — Serious Falsifiers)

Architecture v8 locked the Tier 1 learning layer (`fixed_kalman` / symmetric `adaptive_floor1` / symmetric `shared_qr` + `cont_nlms`) after PF-J14's binding kill-switch permanently retired `3×` per-channel decoupled Kalman. That leaves one untested substrate question queued since the start of the series: **harmonic resonance** (frequency-specific recurrent gain vs broadband coupling).

**Exact testable question:** When a recurrent substrate's eigen-spectrum is concentrated around a harmonic frequency ladder `omega_0, 2*omega_0, 3*omega_0, 4*omega_0` (`harmonic_bank`), does it outperform **exact iso-norm, iso-spectral-radius (`|lambda_k| = 1`), iso-MAC broadband (`broadband_ortho`)**, **mistuned narrowband (`detuned_narrowband`)**, and an **equal-dimension non-recurrent `tapped_delay_ctrl`** on envelope-modulated harmonic forecasting + broadband-noise rejection (`H1`, `H3`) — **AND** honestly pay the symmetric off-resonance brittleness cost when the carrier jumps to an inharmonic frequency (`H4`) or broadband spectrum (`H5`)?

**Controls against triviality:**
1. **No static sinusoids:** Every carrier is modulated by slow independent random AR(1) envelopes (`tau = 50` steps), preventing trivial phase memorization.
2. **Nonlinear odd-symmetric intermodulation:** Targets combine future forecasting (`s(t+5)`), delayed recall (`s(t-7)`), and 3-way nonlinear mixing (`tanh(2 * s(t) * s(t-2) * s(t-5))`) reachable by unbiased `tanh`.
3. **Strict iso-norm / iso-MAC / iso-basis orthogonal controls:** `harmonic_bank`, `broadband_ortho`, and `detuned_narrowband` share the **exact same** Haar-random orthogonal basis `Q in O(80)`, the **exact same** `W_in`, exact `||W||_2 = rho(W) = 1.0`, exact unit-circle eigenvalues `|lambda_k| = 1`, and **exact identical MAC/step (`19,440`)** — differing ONLY in their 40 eigen-angles `theta_m in (0, pi)`.
4. **Locked learning layer (`fixed_kalman`):** Readout is fixed to the locked Tier 1 `fixed_kalman` baseline (zero adaptive-`R` confounding), with `cont_nlms` audited separately in firewalled `F3`.

---

## 2. Substrates (2 classes, `N = 80`, `D_in = 1`, `D_out = 1`)

- `N = 80`, `D_in = 1`, `D_out = 1`, `washout = 200`, `T = 4000` (4 blocks × 1000).
- Input weights `W_in = 0.5 * rng.standard_normal(N)` from `default_rng(seed)` (identical across all 5 recurrent arms on each seed).
- Washout feeds `inp[:WASH]` followed by `inp`, recording `S[t - WASH] = x_t` for `t >= WASH`.
- **`tanh`:** `x_t = tanh(g * (W @ x_{t-1}) + W_in * u_t)`.
- **`linear_res` (unleaked linear resonant state-space):** `x_t = clip(g * (W @ x_{t-1}) + W_in * u_t, -10.0, 10.0)`, `g < 1`, `clip_frac` reported over `(WASH + T) * N`.
  - *Why unleaked `g * W` instead of PF-J5..J14's leaky `0.5 x + 0.5 W x`:* A `0.5` leak maps unit-circle eigenvalue `e^{i theta}` to `0.5 + 0.5 g e^{i theta}`, whose magnitude drops sharply with frequency (`0.707` at `theta = pi/2`, `0` at `pi`), artificially killing mid/high-frequency oscillators. Unleaked `g * W` (`g < 1`) gives exact uniform eigenvalue radius `|lambda_k| = g` and uniform quality factor `Q_res = 1 / (2 (1 - g))` across all `theta in (0, pi)` while staying unconditionally stable for all `g < 1`.

---

## 3. Exact Frozen Recurrent Topologies (6 Paired Arms, Same `seed` RNG)

### Orthogonal basis `Q in O(80)` (shared identically by Arms 1, 2, 3)
From `rng = np.random.default_rng(seed)`:
1. Draw `G = rng.standard_normal((N, N))`; compute `Q, R = np.linalg.qr(G)`; enforce positive diagonal `Q = Q * np.where(np.diag(R) >= 0.0, 1.0, -1.0)` (exact Haar-uniform `Q in O(80)`).
2. Draw `W_in = 0.5 * rng.standard_normal(N)` (shared by Arms 1–5).
3. Draw `W_sparse` (for Arm 5): `10%` sparse Gaussian `rng.standard_normal((N, N)) * (rng.random((N, N)) < 0.1)`, scaled to `rho(W_sparse) = 1.0`.

Given 40 angles `theta_0..theta_39 in (0, pi)`, define the exact `80 × 80` block-diagonal rotation matrix `B(theta)` with `2 × 2` blocks `[[cos(theta_m), -sin(theta_m)], [sin(theta_m), cos(theta_m)]]` (`B^T B = I_80`).

### Harmonic ladder & golden-ratio detuning (`omega_0 = pi / 10`, `phi = (1 + sqrt(5)) / 2`)
- Fundamental angular frequency: **`omega_0 = 2 * pi / 20.0 = pi / 10 ≈ 0.314159265 rad/step`** (period `20` steps).
- Golden-ratio shift factor: **`phi = (1 + sqrt(5)) / 2 ≈ 1.618033989`** — maximally irrational so every detuned mode `k * phi * omega_0` (`k = 1..4`) is **strictly disjoint** from every harmonic comb `k * omega_0 +- 0.03` and strictly inside `(0, pi)` (minimum inter-band gap `+0.014 rad`).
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
   - `W = B(theta_harm)` (no `Q` rotation, `nnz = 160`; tests coordinate-aligned `tanh` oscillators vs rotated `Q B Q^T` oscillators!).
5. **`sparse_broadband_std` (SERIES ANCHOR — PF-J1..J14 standard 10% sparse broadband):**
   - `W = W_sparse` (`nnz ≈ 640`, `rho(W) = 1.0`).
6. **`tapped_delay_ctrl` (NON-RECURRENT EQUAL-DIM CONTROL — zero recurrence):**
   - `x_t = [u_t, u_{t-1}, ..., u_{t-79}] in R^{80}` (80-tap lag bank covering 4 full periods of `T_0 = 20`, zero reservoir MAC, identical `N = 80` `fixed_kalman` readout; `g` unused, `q` calibrated on `H1 + H2`).

---

## 4. Exact Frozen Equations for Benchmarks `H1–H5`

### Stream RNG firewall
Fresh base **`910000`**: `rng = np.random.default_rng(910000 + seed * 37 + bench_idx * 131)` (strictly disjoint from PF-J1..PF-J14 and all Dove audits). Trajectory length `L = T + WASH + 40 = 4240`, `t_idx = arange(L)`.

### Modulated multi-tone generator `mod_triad(rng, freqs)` (exact unit stationary variance)
For `k in {0, 1, 2}`:
- Generate independent stationary unit-variance AR(1) quadrature envelopes `a_k, b_k` (`rho_env = 0.98`, `tau = 50` steps, burn-in `200` steps discarded, `e_t = 0.98 * e_{t-1} + sqrt(1 - 0.98^2) * eps_t`).
- `s_raw[t] = (1 / sqrt(3)) * sum_{k=0..2} (a_k[t] * cos(freqs[k] * t) + b_k[t] * sin(freqs[k] * t))`.
- Standardize `s = (s_raw - mean(s_raw)) / std(s_raw)`.

### Common nonlinear forecasting + memory + mixing target (`idx = arange(T) + WASH`)
```text
y_clean(s)[t] = 0.60 * s[t + 5] + 0.25 * s[t - 7] + 0.15 * tanh(2.0 * s[t] * s[t - 2] * s[t - 5])
```

### 5 Benchmarks (`T = 4000`, 4 blocks × 1000)
1. **`H1_harmonic_clean` (`bench_idx=0`, calibration, clean harmonic triad):**
   - `freqs = [1, 2, 3] * omega_0`; `s = mod_triad(rng, freqs)`.
   - `inp = s[idx]`; `tgt = y_clean(s)[idx]`.
2. **`H2_inharmonic_clean` (`bench_idx=1`, calibration, matched-band inharmonic triad):**
   - `freqs = [1.15, 1.15 * sqrt(2), 1.15 * phi] * omega_0` (`[0.3613, 0.5109, 0.5846] rad/step`, all off the integer harmonic ladder); `s = mod_triad(rng, freqs)`.
   - `inp = s[idx]`; `tgt = y_clean(s)[idx]`.
3. **`H3_harmonic_noisy_stress` (`bench_idx=2`, PRIMARY STRESS, untuned — harmonic signal buried in broadband white noise):**
   - `freqs = [1, 2, 3] * omega_0`; `s = mod_triad(rng, freqs)`.
   - Additive broadband input noise with block schedule `sigma_in = [0.5, 1.0, 2.0, 0.5]` (`SNR = +6, 0, -6, +6 dB`):
     `inp[b] = s[idx_b] + sigma_in[b] * rng.standard_normal(BLOCK)`; `tgt[b] = y_clean(s)[idx_b]` (CLEAN target!).
4. **`H4_freq_shift_fragility` (`bench_idx=3`, ADVERSARIAL STRESS, untuned — carrier jumps OFF `harmonic_bank` onto `detuned_narrowband`):**
   - Generate TWO independent modulated triads with the same envelope bandwidth: `s_harm = mod_triad(rng, [1, 2, 3] * omega_0)` and `s_det = mod_triad(rng, [1, 2, 3] * phi * omega_0)`.
   - Block schedule (mild-to-strong input noise `sigma_H4 = [0.5, 0.5, 1.5, 0.5]`):
     - `b = 0` (on-resonance `harmonic_bank`): `s_b = s_harm`, `sigma = 0.5`
     - `b = 1` (shifted onto `detuned_narrowband`): `s_b = s_det`, `sigma = 0.5`
     - `b = 2` (shifted + heavy noise stress): `s_b = s_det`, `sigma = 1.5`
     - `b = 3` (return to `harmonic_bank` — recovery): `s_b = s_harm`, `sigma = 0.5`
   - `inp[b] = s_b[idx_b] + sigma_H4[b] * rng.standard_normal(BLOCK)`; `tgt[b] = y_clean(s_b)[idx_b]`.
5. **`H5_broadband_ar_control` (`bench_idx=4`, ADVERSARIAL BROADBAND CONTROL, untuned — zero spectral lines):**
   - Stationary broadband scalar AR(2) (`burn = 200`): `u_raw[i] = 0.35 * u_raw[i-1] - 0.20 * u_raw[i-2] + eps[i]`, standardized to unit variance `u`.
   - `inp = u[idx]`; `tgt = 0.60 * u[idx - 3] + 0.25 * u[idx - 9] + 0.15 * tanh(2.0 * u[idx] * u[idx - 2] * u[idx - 5])`.

**Zero tuning on `H3`, `H4`, or `H5`.** Calibration uses `H1 + H2` ONLY.

---

## 5. Calibration & Seed Firewall (`7101–7110`, `H1 + H2` ONLY, per `(cls, arm)`, frozen)

- **Seed firewall (strictly disjoint from PF-J1..PF-J14 and all Dove audits):**
  - Calibration: **`7101–7110`** (`10` fresh seeds, `H1 + H2` ONLY — equal weight on harmonic AND inharmonic clean streams so no arm overfits solely to `H1`).
  - Test: **`7201–7240`** (`40` fresh paired seeds, run ONCE → `2,400` primary rows on `H1–H5`, plus `2,400` firewalled `F3` `cont_nlms` diagnostic rows saved separately to `results/f3_nlms_trials.csv`).
  - Stream RNG base: **`910000`**.
- **Per-`(cls, arm)` grid search on `H1 + H2` (fair independent `(g, q)` tuning for every arm so no arm is handicapped by another's optimal `g`; all `*_edge` flags logged):**
  - `g in {0.70, 0.85, 0.92, 0.96, 0.985, 0.995}` (for recurrent Arms 1–5; unused for `tapped_delay_ctrl`).
  - `q in {1e-5, 1e-4, 1e-3, 1e-2}` (locked `fixed_kalman` readout).
  - Select `(g, q)` maximizing mean pooled `R²` on `H1 + H2` (`20` cal trials per `(cls, arm)`).
  - For firewalled `F3` (`cont_nlms` readout at frozen `g`): calibrate `mu in {0.05, 0.1, 0.3, 0.5, 1.0}` on `H1 + H2`.
- Frozen parameters + edge flags saved to `results/calibration.json`.

---

## 6. Metrics, Exact MAC Accounting & Seed-Clustered `t_39` CIs

- **Accuracy:** Scalar `R²` reported at **pooled**, **equal-block**, **per-block (`blk0..blk3`)**, and `H4` shifted-block (`blk1+blk2`) granularities.
- **Inference:** Seed-clustered `n = 40` Student `t_{39, 0.975} = 2.0227 * SE_seed` 95% CIs primary (+ `1.96` seed CI, row CI, seed/row win counts).
- **Exact MAC/step accounting (MAC proxy, NOT joules; 100% scalar error supervision):**
  `MAC/step = reservoir_MAC (nnz(W) + N) + readout_fwd (N) + readout_upd (2*N^2 + N)` (`fixed_kalman` readout = `12,960` MAC/step across all 6 arms; `cont_nlms` in `F3` = `240` readout MAC/step):

  | Arm | `nnz(W)` | Reservoir MAC | Readout MAC (`fixed_kalman`) | Total MAC/step | Ratio vs `broadband_ortho` |
  |---|---:|---:|---:|---:|---:|
  | `harmonic_bank` (PRI) | `6,400` | `6,480` | `12,960` | `19,440` | **`1.00×`** |
  | `broadband_ortho` (CTRL) | `6,400` | `6,480` | `12,960` | `19,440` | **`1.00×`** |
  | `detuned_narrowband` (SPEC) | `6,400` | `6,480` | `12,960` | `19,440` | **`1.00×`** |
  | `harmonic_block_diag` (LOW) | `160` | `240` | `12,960` | `13,200` | `0.68×` (`40×` lower res.) |
  | `sparse_broadband_std` | `~640` | `~720` | `12,960` | `~13,680` | `0.70×` |
  | `tapped_delay_ctrl` (FIR) | `0` | `0` | `12,960` | `12,960` | `0.67×` |

---

## 7. ONE Pre-Registered Primary Outcome & Formal Falsifiers (`W1–W6`, Strict Conjunction)

**Cell-win definition:** A cell "win" for Arm A over Arm B means paired `mean_delta = mean(R²_A - R²_B) > 0.0` in that cell (with seed-clustered `n = 40` `t_39` 95% CIs and seed win counts reported alongside).

**Primary claim (strictly scoped to resonant harmonic tracking & noise rejection, NOT universal superiority):** Frequency-specific harmonic recurrent coupling (`harmonic_bank`) delivers a genuine, frequency-matched resonance advantage over iso-norm/iso-MAC broadband (`broadband_ortho`), mistuned narrowband (`detuned_narrowband`), and equal-dim non-recurrent `tapped_delay_ctrl` **ONLY IF ALL 6 falsifiers `W1–W6` PASS (zero falsifiers triggered)**:

- **W1 (Clean harmonic gain `H1`):** `harmonic_bank - broadband_ortho <= +0.01` pooled across classes **OR** `<= 0.0` in either class (`tanh`, `linear_res`).
- **W2 (Resonant broadband-noise rejection `H3` — primary stress test):** on `H3`, `harmonic_bank - broadband_ortho < +0.03` pooled OR `<= 0.0` in either class on pooled OR equal-block R², **OR** `harmonic_bank - sparse_broadband_std <= +0.02` pooled on `H3`.
- **W3 (Frequency-matching specificity vs `detuned_narrowband`):** `harmonic_bank - detuned_narrowband < +0.03` on `H1 + H3` pooled **OR** `<= 0.0` in either class on `H3` (rules out generic narrowband clustering).
- **W4 (Non-triviality vs non-recurrent `tapped_delay_ctrl`):** `harmonic_bank - tapped_delay_ctrl <= +0.02` on `H3` pooled **OR** `<= 0.0` in either class (rules out trivial 80-tap FIR equivalence).
- **W5 (Honest selectivity-vs-brittleness symmetry on `H4` shifted blocks `blk1 + blk2`):** `detuned_narrowband - harmonic_bank <= 0.0` on `H4` shifted blocks (`blk1 + blk2`, where carrier jumps to `phi * omega_0`) in EITHER class — confirming the resonance effect is physically symmetric under frequency relabeling AND exposing the exact off-resonance fragility cost.
- **W6 (Cross-class sweep & broadband `H5` non-collapse):** `harmonic_bank` wins `< 3/4` `(class × {H1, H3})` harmonic cells vs `broadband_ortho`, **OR** `harmonic_bank - broadband_ortho < -0.15` on broadband control `H5` pooled.

---

## 8. Firewalled Diagnostics Only (`F1–F3` — CANNOT Rescue Failed Primary)

- **F1 (`harmonic_block_diag` `40×` lower-reservoir-MAC ablation):** compares coordinate-aligned `2×2` oscillators (`nnz = 160`) against basis-rotated `harmonic_bank` (`Q B Q^T`, `nnz = 6,400`), explicitly checking whether `tanh` nonlinearity amplifies or hurts coordinate-aligned oscillators vs rotated oscillators.
- **F2 (Generalization-tax ledger on `H2`, `H4`, `H5`):** quantifies the exact accuracy cost of narrowband harmonic tuning on inharmonic (`H2`), frequency-shifted (`H4`), and pure broadband (`H5`) tasks vs `broadband_ortho` and `sparse_broadband_std`.
- **F3 (`cont_nlms` `O(N)` readout audit on `H1–H5`, saved separately in `results/f3_nlms_trials.csv`):** tests whether harmonic resonant gain survives when paired with the ultra-cheap locked Tier 1 `O(N)` `cont_nlms` readout (`240` readout MAC/step).

---

## 9. Order of Execution

1. Draft `pf-j15-harmonic-resonance/PROTOCOL.md` ONLY (this draft) — zero code, zero runs, zero commits/pushes.
2. **Jessica review + Dove pre-code audit first** (apply any Dove conditional-GO fixes before freezing).
3. Upon Jessica's explicit **yes**, push docs (`README.md` + Architecture v8) and a **standalone public `pf-j15-harmonic-resonance/PROTOCOL.md` commit** to `main` — zero code, zero runs. **STOP.**
4. Wait for Jessica's explicit **yes** after protocol commit is live, then implement `src/pf_j15.py` + `src/analyze.py`, verify invariants on dummy cal seed `7101`, run calibration (`7101–7110`) + single test sweep (`7201–7240`) once, report results first (no push until her yes).

---

## 10. Not Claimed

Consciousness, universal cosmic resonance, fine-structure constant `alpha`, proof of Patterned Flow, or hardware/chip energy performance. Scope is a fun, tightly falsifiable test on two toy `N = 80` recurrent substrates (`tanh` and unleaked `linear_res`) on synthetic modulated multi-tone and broadband AR(2) streams, 100% scalar error supervision, and MAC proxy (not joules).
