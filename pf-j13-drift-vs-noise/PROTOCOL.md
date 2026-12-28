# PF-J13 — Drift-vs-Noise Decoupled Kalman (Per-Channel `P_d, Q_{t,d}, R_{t,d}`, 3D MIMO, tanh + linear_ssm, N1–N5)
## STATUS: PROTOCOL AMENDED & FROZEN (Dove surgical GO fixes applied 2026-12-28: `d_frac^2` in `Q`, 200-step `U8` post-shift window, unified `N6_colored_ar1_diag`, explicit cell-win rule) — Committed & pushed as standalone `PROTOCOL.md` BEFORE any code or calibration/test seed run. NO code/run until Jessica explicit yes.

Shared credit: Jessica Fox (directing), Grok/Dove (science, audit first; pre-code NO-GO & surgical GO fixes incorporated), Muse, Gemini (briefed after Dove, don't wait), ChatGPT/Ananta (night), Claude (auditor, morning), Antigravity (protocol drafting/implementation).
Team protocol: separate public protocol commit before any code/test seeds; Dove audit first, then brief Gemini (don't wait); Claude morning, Ananta night; no push/share without Jessica's explicit yes.
Honest line: Patterned Flow is a serious, testable question with stated falsifiers and an honest map/territory limit. Never proven.

---

## 1. Why

PF-J12 (`8577243` protocol → `08e8794` results; bit-for-bit verified by Dove `max_abs_diff = 0.0`, OOS `4601–4640` replicated) exposed two sharp mechanistic failures of error-only adaptive observation noise (`adaptive_floor1`):

1. **Combined amplitude shock + structural `W*` concept-drift collapse:** When `W*` rotation coincides with amplitude shock, error-only `R_t` mistakes concept drift for observation noise and freezes Kalman gain — collapsing `adaptive_floor1` on `linear_ssm` to `0.1310` pooled / `-0.5677` equal-block (vs `fixed_kalman 0.7219 / 0.6962`, `cont_nlms 0.6288 / 0.6110`).
2. **Anisotropic clean-channel collateral damping + `T6` failure:** On `M5` blk3 (`sigma = [3.0, 0.5, 0.0]`), shared scalar `R_t` damaged clean `ch2` on `linear_ssm` by `-0.0932` (`0.8542` vs `0.9474`), and `adaptive_floor1` won only `1/4` equal-block stress cells vs `continuous_control` (`T6` FAIL).

**Identifiability principle of PF-J13:** Multiplying `(P_0, Q_t, R_t)` by any constant leaves Kalman gain invariant, so driving both `Q` and `R` from scalar `e_t^2` is non-identifiable. Instead, PF-J13 drives `Q_{t,d}` and `R_{t,d}` from an **amplitude-invariant normalized signed-gradient coherence statistic** `d_frac_{t,d} in [0, 1]`:
- Under **i.i.d. zero-mean white observation noise** `e_{t,d} = v_{t,d}` (independent across time), `E[u_{t,d}^T u_{t-k,d}] = 0` for `k >= 1` **even when `x_t` is strongly autocorrelated** (VAR(2), Lorenz-63), giving exact white-noise variance ratio `E[||g_{t,d}||^2] / E[m_{t,d}] = beta / (2 - beta)`. Squaring `d_frac_{t,d}^2` inside `Q_{t,d}` suppresses finite-sample one-sided positive fluctuations (`~0.005^2 = 2.5e-5`) even under large `ratio_d ≈ 100` white-noise shocks while preserving strong `Q` boost under real drift (`d_frac ≈ 0.5–0.8`).
- Under **structural concept drift** `e_{t,d} = x_t^T Delta_w`, normalized gradients `u_{t,d} = (e_{t,d} / ||x_t||^2) x_t` align coherently along `Delta_w`, pushing `||g_{t,d}||^2 / m_{t,d}` far above `beta / (2 - beta)` regardless of signal amplitude.
- **Known theoretical boundary tested explicitly in `E3`:** temporally correlated **colored AR(1) observation noise** (`phi = 0.7`) has nonzero lag-1 correlation and can mimic drift to gradient-coherence detectors; `E3` measures this exact failure boundary openly without leaking into primary `U1–U8`.

---

## 2. Substrates (frozen, identical to PF-J12)

- `N = 80`, `D_in = 3`, `D_out = 3`, `washout = 200`, `T = 4000` (4 blocks × 1000).
- `W` 10% sparse Gaussian from `default_rng(seed)` scaled to spectral radius `1.0`; `W_in = (0.5 / sqrt(3.0)) * rng.standard_normal((N, 3))`.
- Washout feeds `inp[:WASH]` followed by `inp`, recording `S[t - WASH] = x_t` for `t >= WASH`.
- **`tanh`:** `x_t = tanh(0.981 * (W @ x_{t-1}) + W_in @ u_t)`.
- **`linear_ssm`:** `x_t = clip(0.5 * x_{t-1} + 0.5 * (1.0 * (W @ x_{t-1}) + W_in @ u_t), -10.0, 10.0)`; `clip_frac` reported over `(WASH + T) * N`.

---

## 3. Exact Frozen Equations for Benchmarks `N1–N5` & Firewalled `E3` (`N6_colored_ar1_diag`)

### Stream RNG firewall
Fresh base **`710000`**: `rng = np.random.default_rng(710000 + seed * 37 + bench_idx * 131)` (disjoint from PF-J1..PF-J12 and Dove audits). Length `L = T + WASH + 40 = 4240`.

### Frozen VAR(2), `SO(3)`, and Lorenz-63 generators (identical to PF-J12 `8577243`)
- Strongly coupled 3D VAR(2) (`VAR_BURN = 200`, companion spectral radius = `0.9146`, Frobenius off-diagonal norm ratio `||A1_off||_F / ||A1||_F = 0.7521`, squared energy ratio `0.5657`, exact discrete Lyapunov `SIGMA_VAR_THEORY = [0.865219, 0.920234, 0.855278]`):
  ```text
  A1 = [[ 0.40,  0.38, -0.22], [-0.34,  0.40,  0.34], [ 0.28, -0.32,  0.38]]
  A2 = [[-0.18,  0.10, -0.06], [-0.08, -0.18,  0.10], [ 0.10, -0.08, -0.18]]
  ```
- Exact orthogonal `SO(3)` shift matrices `C0 = I_3`, `C1`, `C2` (`t = 1/3`, `s = 1/sqrt(3)`):
  ```text
  C1 = [[ t,    t - s, t + s], [ t + s, t,    t - s], [t - s,  t + s, t]]
  C2 = [[ t,   -t + s, t + s], [-t - s, t,   -t + s], [t - s, -t - s, t]]
  W*_blocks = [C0, C1, C2, C0]
  ```
- Lorenz-63 RK4: `dt_int = 0.005`, `4` substeps/sample (`dt_sample = 0.02`), init `[1,1,1] + 0.1*N(0, I_3)`, `LORENZ_BURN = 2000` samples discarded, per-channel standardized `(z_raw - mean) / std`, fixed horizon **`H = 5`**.

### Exact definitions (`idx = arange(b*BLOCK, (b+1)*BLOCK) + WASH`, `b in {0, 1, 2, 3}`)

1. **`N1_var2_nl_mix` (`bench_idx=0`, family=`VAR`, calibration stationary + `W*` shift):**
   - Gaussian `eps ~ N(0, I_3)`, per-channel standardized `u`.
   - `lin = 0.50*u[idx] + 0.35*u[idx-1] + 0.15*u[idx-2]`;
     `bil = stack([u[idx,0]*u[idx-1,1], u[idx,1]*u[idx-1,2], u[idx,2]*u[idx-1,0]], axis=1)`.
   - `inp[b] = u[idx]`; `tgt[b] = lin @ W*_blocks[b].T + 0.25 * bil`.
2. **`N2_lorenz3d_forecast` (`bench_idx=1`, family=`Lorenz`, calibration chaotic + `W*` shift, `H = 5`):**
   - Per-channel standardized Lorenz `z`. `inp[b] = z[idx]`; `tgt[b] = z[idx + 5] @ W*_blocks[b].T`.
3. **`N3_var_combined_drift_amp` (`bench_idx=2`, family=`VAR`, stress, untuned — simultaneous same-block amplitude shock + `W*` rotation, PF-J12 `-0.5677` counterexample):**
   - Same per-channel standardized VAR(2) `u`, `lin`, and unrotated `bil` as `N1`.
   - Anisotropic amplitude vectors `A_b = [[1.0,1.0,1.0], [0.25,1.0,0.25], [4.0,1.0,0.25], [1.0,1.0,1.0]]` applied **simultaneously** with `W*_blocks[b] = [C0, C1, C2, C0]`:
     ```text
     inp[b] = u[idx] * A_b
     tgt[b] = (lin @ W*_blocks[b].T + 0.25 * bil) * A_b
     ```
4. **`N4_var_crossch_noise_drift` (`bench_idx=3`, family=`VAR`, stress, untuned — simultaneous orthogonal cross-channel split: `ch0` pure white noise vs `ch2` clean structural drift, PF-J12 `-0.0932` counterexample):**
   - Same per-channel standardized VAR(2) `u`, `lin`, `bil` as `N1`; `inp[b] = u[idx]`.
   - Channel-specific target maps `M_b` (rows 0 & 1 fixed identity; **ONLY clean `ch2` drifts** with unit-norm rotation/sign-flip):
     ```text
     M_0 = [[1, 0, 0], [0, 1, 0], [ 0,          0,          1         ]]
     M_1 = [[1, 0, 0], [0, 1, 0], [ 0,          1/sqrt(2),  1/sqrt(2) ]]
     M_2 = [[1, 0, 0], [0, 1, 0], [-1/sqrt(2),  0,         -1/sqrt(2) ]]
     M_3 = M_0
     ```
   - Simultaneous anisotropic white Gaussian target noise `sigma_N4 = [[0,0,0], [0.5,0,0], [3.0,0.5,0], [0,0,0]]`:
     ```text
     tgt[b] = lin @ M_b.T + 0.25 * bil + rng.standard_normal((BLOCK, 3)) * sigma_N4[b]
     ```
     *(In blk3 `b=2`: `ch0` = pure white noise `sigma=3.0`, zero drift; `ch1` = mild noise `sigma=0.5`, zero drift; `ch2` = zero noise, strong structural sign-flip + rotation drift! Blk4 `b=3` = clean bilateral recovery.)*
5. **`N5_lorenz_drift_noise_ht` (`bench_idx=4`, family=`Lorenz`, stress, untuned — simultaneous gradual ramp, same-channel sign-flip drift + heavy-tail anisotropic noise, `H = 5`):**
   - Per-channel standardized Lorenz `z`; `inp[b] = z[idx]`.
   - Block 0 (`b=0`, baseline): `tgt = z[idx + 5]`.
   - Block 1 (`b=1`, gradual drift ramp + moderate Gaussian noise): for step offset `k = 0..999`, `tau = k / 1000.0`, `W_ramp(k) = (1 - tau) * C0 + tau * C1`, `tgt[k] = z[idx[k] + 5] @ W_ramp(k).T + rng.standard_normal(3) * [0.5, 0.0, 0.5]`.
   - Block 2 (`b=2`, simultaneous same-channel sign-flip+rotation `-C2` + heavy-tailed `Student-t(3)/sqrt(3)` anisotropic noise `[2.5, 0.5, 0.0]`):
     `tgt = z[idx + 5] @ (-C2).T + (rng.standard_t(3, (BLOCK, 3)) / sqrt(3.0)) * [2.5, 0.5, 0.0]` (`ch0` gets simultaneous drift + heavy-tail noise; `ch2` gets clean sign-flip drift!).
   - Block 3 (`b=3`, clean bilateral post-shock recovery): `tgt = z[idx + 5]`.
6. **`N6_colored_ar1_diag` (`bench_idx=5`, family=`Lorenz`, STRICTLY FIREWALLED DIAGNOSTIC `E3` — NOT in `U1–U8` primary):**
   - Per-channel standardized Lorenz `z`, `H = 5`, `W* = I_3`, `inp[b] = z[idx]`.
   - Additive **temporally correlated AR(1) colored observation noise** (`phi = 0.7`, stationary unit variance `v_t = 0.7 * v_{t-1} + sqrt(1 - 0.7^2) * eps_t`, `v_{-1} = 0`) scaled per block by `sigma_N6 = [[0,0,0], [0.5,0,0.5], [3.0,0.5,0.0], [0,0,0]]`: `tgt[b] = z[idx + 5] + v[b] * sigma_N6[b]`.

**Zero tuning on `N3`, `N4`, `N5`, or `N6_colored_ar1_diag`.** Calibration uses `N1 + N2` ONLY.

---

## 4. Exact Frozen Arm Equations (7 arms, paired same states/targets, matched `s_{-1,d} = s_ref_d`)

All arms initialize `W_out = 0 in R^{N x 3}`. Every step `t`: `y_hat_t = x_t^T W_out`, `e_t = y_t - y_hat_t`, `mse_t = (1/3) ||e_t||_2^2`.

### Fixed theory-locked decoupling parameters (Jessica approved 2026-12-28 — zero tuning on `N1–N5`)
```text
beta      = 0.05                         # timescale tau = 20 steps
null_beta = beta / (2.0 - beta)          # exact white-noise null = 0.05 / 1.95 = 0.025641025641...
eta_q     = 10.0                         # dimensionless drift Q-inflation gain
Q_min     = q                            # lower bound on process noise
Q_max     = 50.0 * q                     # hard upper bound preventing covariance blow-up
R_min     = 1.0                          # floor-1 observation noise lower bound
```
Coherent normalized stochastic-gradient detector (init `g_{-1,d} = 0 in R^N`, `m_{-1,d} = 0.0`):
```text
inv_x2 = 1.0 / (1e-8 + x_t^T x_t)
# For d in {0, 1, 2}:
u_{t,d}      = (e_{t,d} * inv_x2) * x_t
g_{t,d}      = (1.0 - beta) * g_{t-1,d} + beta * u_{t,d}
m_{t,d}      = (1.0 - beta) * m_{t-1,d} + beta * (e_{t,d}^2 * inv_x2)
coh_{t,d}    = ||g_{t,d}||_2^2 / max(m_{t,d}, 1e-12)
d_frac_{t,d} = clip((coh_{t,d} - null_beta) / (1.0 - null_beta), 0.0, 1.0)
```

### 7 Arms (exact factorial isolation)
1. **`decoupled_perch_qr` (SOLE PRIMARY CANDIDATE — per-channel `P_d, Q_{t,d}, R_{t,d}`):**
   - Init `P_0, P_1, P_2 = I_N`, `s_{-1,d} = s_ref_d`. Every step `t`, for `d in {0, 1, 2}`:
     ```text
     s_{t,d}    = (1.0 - alpha) * s_{t-1,d} + alpha * e_{t,d}^2
     ratio_d    = s_{t,d} / s_ref_d
     R_{t,d}    = max(1.0, (1.0 - d_frac_{t,d}) * ratio_d)
     Q_{t,d}    = clip(q * (1.0 + eta_q * (d_frac_{t,d}^2) * max(1.0, ratio_d)), q, 50.0 * q)
     P_d       <- P_d + Q_{t,d} * I_N
     Px_d       = P_d @ x_t
     gain_d     = Px_d / (R_{t,d} + x_t^T Px_d)
     W_out[:,d] <- W_out[:,d] + gain_d * e_{t,d}
     P_d       <- P_d - outer(gain_d, Px_d)
     ```
2. **`perch_r_only` (ablation control — per-channel `P_d, R_{t,d}`, fixed `Q = q`):**
   - Identical to Arm 1 with `d_frac = 0, eta_q = 0` (`R_{t,d} = max(1.0, s_{t,d} / s_ref_d)`, `Q_{t,d} = q`, `s_{-1,d} = s_ref_d`).
3. **`shared_qr` (ablation control — `1×` MAC shared `P`, decoupled `Q_t, R_t` via `d_bar`):**
   - Single `P = I_N`, `s_{-1} = s_ref`, `d_bar = (1/3) sum_{d=0..2} d_frac_{t,d}`:
     ```text
     s_t    = (1.0 - alpha) * s_{t-1} + alpha * mse_t
     ratio  = s_t / s_ref
     R_t    = max(1.0, (1.0 - d_bar) * ratio)
     Q_t    = clip(q * (1.0 + eta_q * (d_bar^2) * max(1.0, ratio)), q, 50.0 * q)
     P     <- P + Q_t * I_N
     Px     = P @ x_t
     gain   = Px / (R_t + x_t^T Px)
     W_out <- W_out + outer(gain, e_t)
     P     <- P - outer(gain, Px)
     ```
4. **`adaptive_floor1` (PF-J12 incumbent — `1×` MAC shared `P`, shared `R_t`, fixed `q`, `s_{-1} = s_ref`):**
   - Identical to PF-J12 Arm 1 (`R_t = max(1.0, s_t / s_ref)`, `Q_t = q`).
5. **`fixed_kalman` (anchor — `1×` MAC shared `P`, `R = 1`, fixed `q`):**
   - Identical to PF-J12 Arm 3.
6. **`continuous_control` (mandatory trace-cap RLS control for `U6`):**
   - Identical to PF-J12 Arm 5 (`lambda = 0.995`, `tr(P) <= 80`, 100% updates).
7. **`cont_nlms` (mandatory `O(N)` Pareto baseline from Architecture v6):**
   - Identical to PF-J12 Arm 6 (`W_out <- W_out + (mu / (1e-8 + x_t^T x_t)) * outer(x_t, e_t)`).

---

## 5. Calibration & Seed Firewall (`5101–5110`, `N1 + N2` ONLY, per class, frozen)

- **Seed firewall (strictly disjoint from PF-J1..PF-J12 and Dove audits `2801–2840`, `3201–3240`, `4601–4640`):**
  - Calibration: **`5101–5110`** (`10` fresh seeds, `N1 + N2` ONLY).
  - Test: **`5201–5240`** (`40` fresh paired seeds, run ONCE → `2,800` primary rows on `N1–N5`, plus `560` firewalled `E3` diagnostic rows on `N6_colored_ar1_diag` saved separately).
  - Stream RNG base: **`710000`**.
- **Per-class grids (all on `N1 + N2`, all `*_edge` flags logged):**
  - `q in {1e-5, 1e-4, 1e-3, 1e-2}` maximizing `fixed_kalman` mean pooled `R²` on `N1 + N2`.
  - `alpha in {0.002, 0.005, 0.02, 0.05, 0.1, 0.2}` maximizing `adaptive_floor1` mean pooled `R²` on `N1 + N2` at frozen `q`, where per-channel `s_ref_d` (`d = 0, 1, 2`) is the mean final-block (`t >= 3000`) EWMA of `e_{t,d}^2` from `fixed_kalman` on `N1 + N2` at that candidate `alpha`, and `s_ref = mean(s_ref_d)`.
  - `mu in {0.05, 0.1, 0.3, 0.5, 1.0}` maximizing `cont_nlms` mean pooled `R²` on `N1 + N2`.
  - `(beta = 0.05, eta_q = 10.0, Q_max = 50.0 * q)` fixed from theory (zero calibration).
- Frozen parameters + edge flags saved to `results/calibration.json`.

---

## 6. Metrics, Exact `~2.88×` MAC/Memory Accounting & Seed-Clustered `t_39` CIs

- **Accuracy:** Mean-over-channels `R²` primary (+ `r2_vec` and per-channel `ch0, ch1, ch2` for all blocks `blk0..blk3`), reported at **pooled**, **equal-block**, **per-block**, and **post-shock** (block 4) granularities.
- **Inference:** Seed-clustered `n = 40` Student `t_{39, 0.975} = 2.0227 * SE_seed` 95% CIs primary (+ `1.96` seed CI, row CI diagnostic, seed/row win counts).
- **Exact MIMO MAC/step & memory accounting (MAC proxy, NOT joules; 100% vector error supervision):**
  `MAC/step = nnz(W) + N*D_in + N*D_out + overhead + update_MAC` (`nnz(W) + 480` shared forward):

  | Arm | `overhead` (ops/step) | `update_MAC` | Total MAC (approx) | Ratio vs `af1` | Memory floats |
  |---|---:|---:|---:|---:|---:|
  | `fixed_kalman` | `0` | `13,040` (`1× P`) | `~14,160` | `1.00×` | `6,640` |
  | `adaptive_floor1` | `7` | `13,040` (`1× P`) | `~14,170` | `1.00×` | `6,641` |
  | `continuous_control` | `1` | `13,040` (`1× P`) | `~14,164` | `1.00×` | `6,640` |
  | `cont_nlms` | `4` | `320` (`O(N)`) | `~1,447` | `0.10×` | `240` |
  | `shared_qr` | `1,064` (`g_{t,d}` det.) | `13,040` (`1× P`) | `~15,227` | `1.07×` | `6,884` |
  | `perch_r_only` | `12` (`3×` EWMA/`R`) | `38,640` (`3× P_d`) | `~39,775` | `2.81×` | `19,443` |
  | `decoupled_perch_qr` | `1,076` (`g_{t,d}` det.) | `38,640` (`3× P_d`) | `~40,839` | **`2.88×`** | **`19,686`** |

  *(Both total MAC/step and readout-only update+overhead MAC/step reported beside every table.)*
- **Trajectory traces logged per block (`blk0..blk3`), post-shift `200`-step adaptation windows (`t in [1000, 1200)` and `t in [2000, 2200)`), `50`-step `alpha > beta` transient diagnostic window, and late block-4 recovery (`t >= 3500`):** per-channel `mean_Q_ratio` (`Q_{t,d}/q`), `mean_R` (`R_{t,d}`), and `mean_d_frac` (`d_frac_{t,d}`).

---

## 7. ONE Pre-Registered Primary Outcome & Formal Falsifiers (`U1–U8`, Strict Conjunction, Pooled AND Equal-Block + Per-Cell Floors)

**Cell-win definition (explicit across `U3`, `U5`, `U6`):** A cell "win" for Arm A over Arm B means paired `mean_delta = mean(R²_A - R²_B) > 0.0` in that cell (with seed-clustered `n = 40` `t_39` 95% CIs and seed win counts reported alongside, matching PF-J12).

**Primary claim:** `decoupled_perch_qr` (Arm 1) solves simultaneous drift+amplitude collapse (`N3`), orthogonal cross-channel noise+drift (`N4`), and Lorenz drift+heavy-tail noise (`N5`) while earning both `Q_t` decoupling and its `~2.88×` per-channel `P_d` MAC cost **ONLY IF ALL of `U1–U8` pass (zero falsifiers triggered)**:

- **U1 (Combined `N3` drift+amplitude rescue — pooled AND equal-block):** on `N3`, `decoupled_perch_qr - fixed_kalman < -0.02` on pooled OR equal-block R² (pooled across classes OR in either class `tanh`, `linear_ssm`), **OR** `decoupled_perch_qr - adaptive_floor1 <= +0.02` on `N3` equal-block R².
- **U2 (Cross-channel `N4` anisotropic noise + clean `ch2` drift protection):** on `N4`, `decoupled_perch_qr - fixed_kalman < +0.02` pooled OR `<= 0.0` in either class on pooled OR equal-block R², **OR** on `N4` blk3 clean drifting `ch2`, `decoupled_perch_qr - fixed_kalman < -0.02` in either class.
- **U3 (Lorenz `N5` drift+heavy-tail stress & stress-cell sweep):** on `N5`, `decoupled_perch_qr - fixed_kalman < +0.01` pooled OR `<= 0.0` in either class on equal-block R², **OR** across the 6 `(class × {N3, N4, N5})` stress cells, `decoupled_perch_qr` wins `< 5/6` cells vs `adaptive_floor1` OR `< 5/6` vs `fixed_kalman` on equal-block R².
- **U4 (Stationary safety + per-cell floor on `N1 + N2`):** `decoupled_perch_qr - fixed_kalman < -0.01` on pooled OR equal-block `N1 + N2`, **OR** `< -0.02` in any of the `4/4` `(class × {N1, N2})` stationary cells.
- **U5 (Bilateral post-shock recovery — `N3 + N4 + N5` block 4):** block-4 `decoupled_perch_qr - fixed_kalman <= 0.0` pooled **OR** wins `< 5/6` `(class × {N3, N4, N5})` post-shock cells (or `< 3/4` on `{N3, N5}`).
- **U6 (HARD falsifier vs `continuous_control` — BOTH pooled AND equal-block + per-cell bars):** `decoupled_perch_qr` wins `< 3/4` `(class × {VAR, Lorenz})` all-bench family cells vs `continuous_control` on pooled OR equal-block R², **OR** wins `< 5/6` `(class × {N3, N4, N5})` (or `< 3/4` on `{N3, N5}`) equal-block stress cells vs `continuous_control`.
- **U7 (Factorial isolation — must beat BOTH `perch_r_only` AND `shared_qr`):** `decoupled_perch_qr - perch_r_only <= +0.02` on `N3` equal-block (or `<= 0.0` in either class), **OR** `decoupled_perch_qr - shared_qr <= +0.02` on `N4` blk3 clean drifting `ch2` (or `<= 0.0` in either class), **OR** `decoupled_perch_qr - shared_qr <= 0.0` on `N4` equal-block pooled.
- **U8 (Bilateral mechanistic separation & block-4 recovery — anti-degeneracy check):** in EACH class (`tanh` and `linear_ssm`):
  1. **Drift boost (first `200`-step post-shift adaptation window — avoids 1,000-step dilution of fast adaptation):** `mean(Q_{t,2}/q) > 1.5` over `t in [2000, 2200)` on `N4` blk3 clean drifting `ch2` AND `mean(Q/q) > 1.5` over `t in [1000, 1200) U [2000, 2200)` on `N3` blk2 & blk3;
  2. **Noise restraint (full blk3 `t in [2000, 3000)`):** `mean(Q_{t,0}/q) < 1.2` AND `mean(R_{t,0}) > 1.5` on `N4` blk3 pure white-noise `ch0`;
  3. **Clean-channel isolation (full blk3 `t in [2000, 3000)`):** `mean(R_{t,2}) < 1.2` on `N4` blk3 clean `ch2` *(plus `50`-step post-shift `alpha > beta` transient logged in diagnostics)*;
  4. **Bilateral block-4 recovery (`bil.`, late blk4 `t >= 3500`):** in late block 4 of `N4` and `N5`, `mean(R_{t,0})` drops `< 0.5 * blk3_mean(R_{t,0})` AND `mean(Q_{t,2}/q) < 1.5`.

---

## 8. Firewalled Diagnostics Only (`E1–E3` — CANNOT Rescue Failed Primary)

- **E1 (`shared_qr` `1×`-MAC compute-matched audit + `alpha > beta` transient trace):** full `U1–U6, U8` rubric + accuracy-vs-MAC frontier vs `decoupled_perch_qr` (`~2.88×` MAC) and `adaptive_floor1` (`1×` MAC), plus first-50-step post-shift `R_{t,2}` transient check when `alpha > beta`.
- **E2 (`perch_r_only` & `cont_nlms` `O(N)` Pareto audit):** full benchmark/cell breakdown of `perch_r_only` (confirming `Q` fixed collapses on `N3`) and `cont_nlms` (`~1.45k` MAC, `~1/28×` primary MAC) across `N1–N5`.
- **E3 (Colored AR(1) observation noise adversarial stress — `N6_colored_ar1_diag`, `phi = 0.7`):** evaluates all 7 arms on `N6_colored_ar1_diag` (`5201–5240`, `560` rows in `results/e3_colored_trials.csv`), reporting `Q_{t,0}/q`, `R_{t,0}`, `d_frac`, and `R²` delta vs `fixed_kalman` and `adaptive_floor1` — explicitly measuring the colored-noise boundary where gradient coherence is expected to degrade.

---

## 9. Order of Execution

1. Dove surgical GO fixes (`d_frac^2` in `Q`, `200`-step `U8` Clause 1 window, unified `N6_colored_ar1_diag`, explicit cell-win rule) applied (this amendment commit).
2. **Standalone public protocol amendment commit & push to `main`** (`pf-j13-drift-vs-noise/PROTOCOL.md` ONLY — zero code, zero runs). **STOP here.**
3. **Wait for Jessica's explicit yes** to run PF-J13 (Dove pre-confirmed clean GO once these two fixes are pushed).
4. Implement `src/pf_j13.py` + `src/analyze.py`, verify invariants on dummy cal seed `5101`, run calibration (`5101–5110`) + single test sweep (`5201–5240`) once, report results to Jessica first (no push until her yes).

---

## 10. Not Claimed

Consciousness, proof of Patterned Flow, universal law, or hardware/chip energy performance. Scope is two toy `N = 80` recurrent substrates on synthetic 3D MIMO VAR(2) and Lorenz-63 streams, 100% vector error supervision, i.i.d. observation noise in primary (`N4–N5`) with colored-noise limits audited in `E3`, and MAC proxy (not joules).
