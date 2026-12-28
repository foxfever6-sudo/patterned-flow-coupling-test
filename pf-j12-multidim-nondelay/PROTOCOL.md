# PF-J12 — Non-Delay Multidimensional Non-Stationary Benchmark (3D MIMO, tanh + linear_ssm, M1–M5)
## STATUS: PROTOCOL FROZEN (Dove conditional-GO fixes applied, Jessica approved 2026-12-28) — Committed & pushed separately BEFORE any code or calibration/test seed run. NO code/run until Jessica explicit yes after protocol commit is live.

Shared credit: Jessica Fox (directing), Grok/Dove (science, audit first; conditional-GO fixes applied), Muse, Gemini (briefed after Dove, don't wait), ChatGPT/Ananta (night), Claude (auditor, morning), Antigravity (protocol drafting/implementation).
Team protocol: separate public protocol commit before any code/test seeds; Dove audit first, then brief Gemini (don't wait); Claude morning, Ananta night; no push/share without Jessica's explicit yes.
Honest line: Patterned Flow is a serious, testable question with stated falsifiers and an honest map/territory limit. Never proven.

---

## 1. Why

Every Tier-1 empirical test from PF-J1 through PF-J11 is scope-locked to **1D scalar input, 1D scalar readout, and scalar delay-memory tasks (`y_t = u_{t-d}`)**. PF-J11's Dove audit (`e4157ff`) sharpened two open generalization questions:

1. **Does the adaptive-Kalman ceiling (`adaptive_floor1`) generalize beyond 1D delay memory?** Across PF-J7..PF-J11, `adaptive_kalman` and `adaptive_floor1` rescued `fixed_kalman` under 1D delay stress (`B3+B5`), yet across the 4 `(class × {B3, B5})` stress cells `continuous_control` still won `4/4` pooled R² and `3/4` equal-block cells. PF-J12 tests generalization on **3D MIMO (`D_in = D_out = 3`) non-delay tasks** across two distinct dynamical families (**strongly coupled 3D VAR(2)** and **chaotic 3D Lorenz-63**), with **structural `W*` target-map shifts**, **per-channel standardization**, and **anisotropic per-channel shocks**.
2. **Do the secondary Tier-1 niches survive outside 1D delay?** Dove's PF-J11 block audit showed `selective_bare`'s stationary win over `continuous_control` came mainly from protecting 1D `delay = 13` weights against `λ = 0.995` forgetting, while NLMS efficiency was tanh-scoped (PF-J4/PF-J5). PF-J12 includes `selective_bare`, `continuous_control`, and `cont_nlms` (calibrated on the exact same `M1 + M2` split) as pre-registered diagnostics (`D1–D3`, strictly firewalled from the primary verdict).

---

## 2. Substrates (minimal 3D MIMO extension of PF-J6..PF-J11, frozen)

- `N = 80` recurrent units, `D_in = 3` inputs, `D_out = 3` outputs, `washout = 200`, `T = 4000` (4 blocks × 1000).
- Recurrent matrix `W` from `default_rng(seed)`: `W = rng.standard_normal((N, N)) * (rng.random((N, N)) < 0.1)`, scaled to spectral radius `1.0` (`W /= max(abs(eigvals(W)))`).
- Input matrix `W_in in R^{N x 3}` from the same `default_rng(seed)`: `W_in = (0.5 / sqrt(3.0)) * rng.standard_normal((N, 3))` (variance-matched so total per-unit input drive variance matches 1D `0.5 * N(0, 1)`).
- Washout feeds `inp[:WASH]` (`200 x 3`) followed by `inp` (`T x 3`), recording `S[t - WASH] = x_t` for `t >= WASH`.
- **`tanh`:** `x_t = tanh(0.981 * (W @ x_{t-1}) + W_in @ u_t)`.
- **`linear_ssm`:** `x_t = clip(0.5 * x_{t-1} + 0.5 * (1.0 * (W @ x_{t-1}) + W_in @ u_t), -10.0, 10.0)`; `clip_frac` reported over `(WASH + T) * N`.

---

## 3. Exact Frozen Equations for Non-Delay Benchmarks `M1–M5` (`D_in = D_out = 3`)

### Stream RNG firewall
Fresh base **`610000`**: `rng = np.random.default_rng(610000 + seed * 37 + bench_idx * 131)` (disjoint from all PF-J1..PF-J11 bases and seeds). Length parameter `L = T + WASH + 40 = 4240`.

### Frozen strongly coupled 3D VAR(2) matrices (shared across all seeds)
Companion 6×6 spectral radius = **`0.9146`** (strictly stable `< 0.95`); `A1` off-diagonal energy ratio = **`0.7521`** (>75% cross-channel coupling):
```text
A1 = [[ 0.40,  0.38, -0.22],
      [-0.34,  0.40,  0.34],
      [ 0.28, -0.32,  0.38]]

A2 = [[-0.18,  0.10, -0.06],
      [-0.08, -0.18,  0.10],
      [ 0.10, -0.08, -0.18]]
```
VAR(2) generator: initialize `z_0 = z_1 = 0 in R^3`, iterate `z_i = A1 @ z_{i-1} + A2 @ z_{i-2} + 0.5 * eps_i` for `VAR_BURN + L` steps (`VAR_BURN = 200`), discard first `200` burn-in steps, keep `u_raw` of shape `(L, 3)`.
Exact theoretical marginal std of `u_raw` under unit-variance isotropic innovations (`Cov(eps) = I_3`, solved from discrete Lyapunov equation):
```text
SIGMA_VAR_THEORY = [0.865219, 0.920234, 0.855278]
```

### Frozen structural `W*` target-map shift matrices (`SO(3)`, orthogonal `C^T C = I_3`, `det = +1`)
Using exact Rodrigues 90° rotations (`cos(pi/2)=0, sin(pi/2)=1`):
- `C0 = I_3`
- `C1 = R(axis=[1, 1, 1]/sqrt(3), angle=+90°)`:
  ```text
  C1 = [[ 1/3,            1/3 - 1/sqrt(3), 1/3 + 1/sqrt(3)],
        [ 1/3 + 1/sqrt(3), 1/3,            1/3 - 1/sqrt(3)],
        [ 1/3 - 1/sqrt(3), 1/3 + 1/sqrt(3), 1/3           ]]
  ```
- `C2 = R(axis=[1, -1, 1]/sqrt(3), angle=-90°)`:
  ```text
  C2 = [[  1/3,            -1/3 + 1/sqrt(3),  1/3 + 1/sqrt(3)],
        [ -1/3 - 1/sqrt(3), 1/3,             -1/3 + 1/sqrt(3)],
        [  1/3 - 1/sqrt(3),-1/3 - 1/sqrt(3),  1/3            ]]
  ```
Block structural shift schedule on shifting benchmarks: `W*_blocks = [C0, C1, C2, C0]`.

### Frozen Lorenz-63 RK4 generator (`dt_int = 0.005`, `dt_sample = 0.02`, `H = 5`)
ODE:
```text
dx/dt = 10.0 * (y - x)
dy/dt = x * (28.0 - z) - y
dz/dt = x * y - (8.0 / 3.0) * z
```
- Init: `z = [1.0, 1.0, 1.0] + 0.1 * rng.standard_normal(3)`.
- Integrator: 4th-order Runge–Kutta with **`dt_int = 0.005`** and **4 substeps per sample** (`dt_sample = 4 * 0.005 = 0.02`).
- Burn-in: **`2000` samples** (`8000` RK4 substeps = `40.0` time units), discarded.
- Collect `L = T + WASH + 40 = 4240` samples `z_raw` of shape `(L, 3)`.
- **Per-channel standardization:** for each channel `d in {0, 1, 2}`, `z[:, d] = (z_raw[:, d] - mean(z_raw[:, d])) / std(z_raw[:, d])`.

### Exact benchmark definitions (`idx = arange(b*BLOCK, (b+1)*BLOCK) + WASH` for `b in {0, 1, 2, 3}`)

1. **`M1_var2_nl_mix` (`bench_idx=0`, family=`VAR`, calibration stationary + structural `W*` shift):**
   - `eps_i ~ N(0, I_3)`. Generate `u_raw` (`L x 3`), **per-channel standardize:** `u[:, d] = (u_raw[:, d] - mean(u_raw[:, d])) / std(u_raw[:, d])`.
   - For each block `b` with `W*_b = W*_blocks[b]` (`[C0, C1, C2, C0]`):
     ```text
     inp[block] = u[idx]
     lin        = 0.50 * u[idx] + 0.35 * u[idx - 1] + 0.15 * u[idx - 2]
     bil        = stack([u[idx, 0]*u[idx - 1, 1],
                         u[idx, 1]*u[idx - 1, 2],
                         u[idx, 2]*u[idx - 1, 0]], axis=1)
     tgt[block] = lin @ W*_b.T + 0.25 * bil
     ```
2. **`M2_lorenz3d_forecast` (`bench_idx=1`, family=`Lorenz`, calibration chaotic forecast + structural `W*` shift, `H = 5`):**
   - Generate per-channel standardized Lorenz trajectory `z` (`L x 3`, `dt_int=0.005`, `dt_sample=0.02`).
   - Fixed forecast horizon **`H = 5`** (`0.10` time units ahead), with block structural `W*` shift `W*_b = W*_blocks[b]` (`[C0, C1, C2, C0]`):
     ```text
     inp[block] = z[idx]
     tgt[block] = z[idx + 5] @ W*_b.T
     ```
3. **`M3_var_aniso_amp` (`bench_idx=2`, family=`VAR`, stress, untuned — anisotropic per-channel amplitude shock):**
   - Same per-channel standardized strongly coupled VAR(2) `u` and nonlinear target formula as `M1` with fixed `W*_b = C0 = I_3` (isolating amplitude shock without structural-shift confound).
   - Anisotropic per-channel block amplitude vectors `A_b in R^3`:
     ```text
     A_0 = [1.0,  1.0,  1.0 ]   # baseline
     A_1 = [0.25, 1.0,  0.25]   # anisotropic drop on ch0 & ch2; ch1 held at 1.0
     A_2 = [4.0,  1.0,  0.25]   # simultaneous 4x surge ch0, 1x ch1, 0.25x drop ch2
     A_3 = [1.0,  1.0,  1.0 ]   # post-shock recovery
     ```
     Applied elementwise per channel to both input and target:
     ```text
     inp[block] = u[idx] * A_b
     tgt[block] = (0.50 * u[idx] + 0.35 * u[idx - 1] + 0.15 * u[idx - 2] + 0.25 * bil) * A_b
     ```
4. **`M4_var_heavytail` (`bench_idx=3`, family=`VAR`, robustness, untuned — heavy-tailed `t(3)` + structural `W*` shift):**
   - `eps_i ~ Student-t(3) / sqrt(3)` (independent across channels and steps). Generate `u_raw` (`L x 3`).
   - **Per-channel theoretical standardization** (finite-variance, zero outlier-compression bias): `u[:, d] = u_raw[:, d] / SIGMA_VAR_THEORY[d]`.
   - Strictly linear cross-channel target (ensuring finite target variance `E[||y_t||^2] < inf` under `t(3)`) with structural `W*` shift `W*_b in [C0, C1, C2, C0]`:
     ```text
     inp[block] = u[idx]
     tgt[block] = (0.50 * u[idx] + 0.35 * u[idx - 1] + 0.15 * u[idx - 2]) @ W*_b.T
     ```
5. **`M5_lorenz_aniso_noise` (`bench_idx=4`, family=`Lorenz`, stress, untuned — anisotropic observation-noise shock, `H = 5`):**
   - Same per-channel standardized Lorenz trajectory `z` (`L x 3`, `dt_int=0.005`, `dt_sample=0.02`), fixed `H = 5` and fixed `W*_b = C0 = I_3`.
   - Anisotropic per-channel additive Gaussian target noise `sigma_b in R^3`:
     ```text
     sigma_0 = [0.0, 0.0, 0.0]   # baseline
     sigma_1 = [0.5, 0.0, 0.5]   # moderate noise on ch0 & ch2; ch1 clean
     sigma_2 = [3.0, 0.5, 0.0]   # severe ch0 shock, mild ch1, ch2 clean
     sigma_3 = [0.0, 0.0, 0.0]   # post-shock recovery
     ```
     ```text
     inp[block] = z[idx]
     tgt[block] = z[idx + 5] + rng.standard_normal((BLOCK, 3)) * sigma_b
     ```

**Zero tuning on `M3`, `M4`, or `M5`.** Calibration uses `M1 + M2` only.

---

## 4. Exact Frozen Arm Equations (6 arms, shared-`P` MIMO readout, paired same states/targets)

All arms initialize `W_out = 0 in R^{N x 3}` (and `P = I_N` for Kalman/RLS arms). Every step `t = 0, ..., T-1`:
```text
y_hat_t = x_t^T W_out           in R^3
e_t     = y_t - y_hat_t         in R^3
mse_t   = (1 / 3) * ||e_t||_2^2 (per-channel mean squared error)
```
*(100% vector error supervision every step; MAC proxy, not joules.)*

1. **`adaptive_floor1` (PRIMARY candidate):**
   - Init: `s_{-1} = s_ref`. Every step `t` (100% updates):
     ```text
     s_t    = (1 - alpha) * s_{t-1} + alpha * mse_t
     R_t    = max(1.0, s_t / s_ref)
     P     <- P + q * I_N
     Px     = P @ x_t
     gain   = Px / (R_t + x_t^T Px)
     W_out <- W_out + outer(gain, e_t)
     P     <- P - outer(gain, Px)
     ```
2. **`adaptive_kalman` (plain adaptive Kalman ceiling reference):**
   - Init: `s_{-1} = 1.0`. Every step `t` (100% updates):
     ```text
     s_t    = (1 - alpha) * s_{t-1} + alpha * mse_t
     R_t    = 1.0 + rho * s_t                           # rho grid excludes 0
     P     <- P + q * I_N
     Px     = P @ x_t
     gain   = Px / (R_t + x_t^T Px)
     W_out <- W_out + outer(gain, e_t)
     P     <- P - outer(gain, Px)
     ```
3. **`fixed_kalman` (fixed `R=1` Kalman baseline — rescue anchor):**
   - Every step `t` (100% updates, `R_t = 1.0`):
     ```text
     P     <- P + q * I_N
     Px     = P @ x_t
     gain   = Px / (1.0 + x_t^T Px)
     W_out <- W_out + outer(gain, e_t)
     P     <- P - outer(gain, Px)
     ```
4. **`selective_bare` (gated trace-cap RLS — diagnostic `D1`):**
   - Every step `t`:
     ```text
     if sqrt(mse_t) > theta_sel:                        # RMS vector error gate (exact 1D |e| generalization)
         Px     = P @ x_t
         gain   = Px / (0.995 + x_t^T Px)
         W_out <- W_out + outer(gain, e_t)
         P     <- (P - outer(gain, Px)) / 0.995
         if trace(P) > 80.0:
             P <- P * (80.0 / trace(P))
     ```
5. **`continuous_control` (ungated twin of `selective_bare` — mandatory continuous control):**
   - Identical to Arm 4 with `theta_sel = -1.0` (100% updates every step).
6. **`cont_nlms` (continuous MIMO NLMS — calibrated on same split, diagnostic `D2`):**
   - Every step `t` (100% updates, no `N x N` covariance matrix):
     ```text
     W_out <- W_out + (mu / (1e-8 + x_t^T x_t)) * outer(x_t, e_t)
     ```

---

## 5. Calibration & Seed Firewall (`3501–3510`, `M1 + M2` only, per class, frozen)

- **Seed firewall (strictly disjoint from PF-J1..PF-J11 `<= 2240` and Dove audits `2801–2840`, `3201–3240`):**
  - Calibration: **`3501–3510`** (`10` fresh seeds, `M1 + M2` ONLY).
  - Test: **`3601–3640`** (`40` fresh paired seeds, run ONCE → `40 x 5 x 2 x 6 = 2,400` rows).
  - Stream RNG base: **`610000`**.
- **Per-class grids (all calibrated on the exact same `3501–3510` `M1 + M2` split; zero stress tuning; edge hits logged explicitly):**
  - `q in {1e-5, 1e-4, 1e-3, 1e-2}` maximizing `fixed_kalman` mean pooled `R²` on `M1 + M2`.
  - `alpha in {0.001, 0.002, 0.005, 0.02, 0.1}` × `rho in {0.1, 0.5, 2.0, 8.0}` (`rho = 0` excluded) maximizing `adaptive_kalman` mean pooled `R²` on `M1 + M2` at frozen `q`.
  - `s_ref` = mean final-block (block 4, `t >= 3000`) EWMA `s_t` of `adaptive_kalman` at frozen `(q, alpha, rho)` on `M1 + M2`.
  - `mu in {0.05, 0.1, 0.3, 0.5, 1.0}` maximizing `cont_nlms` mean pooled `R²` on `M1 + M2` (same split!).
  - `theta_sel` (`selective_bare`) via geometric bisection on `[0.01, 5.0]` (up to 24 iterations, stopping as soon as calibration mean update rate on `M1 + M2` is within **`0.25 ± 0.005`**, assertion enforced before any test seed runs).
- Frozen parameters + edge flags + achieved `cal_rate_sel` saved to `results/calibration.json`.

---

## 6. Metrics, 4-Cell Partition, Seed-Clustered Inference & MIMO MAC Accounting

### Multivariate `R²`
- **Primary score:** mean-over-channels `R²`: `(1/3) * sum_{d=0..2} [1 - sum(e_{:,d}^2) / sum((y_{:,d} - mean(y_{:,d}))^2)]`.
- **Diagnostic score:** total vector-variance `R²` (`1 - sum(||e||^2) / sum(||y - mean(y)||^2)`) plus per-channel `R²` (`ch0, ch1, ch2`) logged in `trials.csv` (explicitly auditing anisotropic shock channels in `M3` and `M5`).
- Reported at **pooled**, **equal-block** (unweighted mean of 4 blocks), **per-block** (`block_r2`), and **post-shock** (`M3 + M5` block 4) granularities.

### Primary 4-cell partition: `tanh/linear × VAR/Lorenz`
- **4 `(class × family)` cells (all-bench):**
  1. `(tanh, VAR)` (`M1, M3, M4`)
  2. `(tanh, Lorenz)` (`M2, M5`)
  3. `(linear_ssm, VAR)` (`M1, M3, M4`)
  4. `(linear_ssm, Lorenz)` (`M2, M5`)
- **4 `(class × {M3_VAR, M5_Lorenz})` stress cells:** `(tanh, M3)`, `(tanh, M5)`, `(linear_ssm, M3)`, `(linear_ssm, M5)`.
- **4 `(class × {M1_VAR, M2_Lorenz})` stationary cells:** `(tanh, M1)`, `(tanh, M2)`, `(linear_ssm, M1)`, `(linear_ssm, M2)`.
- All 10 `(class × bench)` cells also reported. Per-cell best / dominance requires `>= 3/4` cells.

### Paired inference (seed-clustered `n = 40` primary)
- Primary CI: seed-clustered 95% Student `t_{39, 0.975} = 2.0227 * SE_seed` over `n = 40` independent seeds (`3601–3640`), plus `1.96` seed CI, row-level CI diagnostic, and seed/row win counts.

### Exact MIMO MAC/step accounting (MAC proxy, NOT joules)
```text
MAC/step = nnz(W) + N*D_in + N*D_out + overhead + update_rate * update_MAC
```
With `N = 80, D_in = 3, D_out = 3` (`N*D_in + N*D_out = 480`):

| Arm | `overhead` (ops/step) | `update_MAC` | Memory floats | Notes |
|---|---:|---:|---:|---|
| `fixed_kalman` | `0` | `2*N^2 + N*D_out` (`13,040`) | `N^2 + N*D_out` (`6,640`) | `R = 1` constant |
| `adaptive_kalman` | `7` | `2*N^2 + N*D_out` (`13,040`) | `N^2 + N*D_out + 1` (`6,641`) | `3` sq + mean + EWMA/`R` |
| `adaptive_floor1` | `7` | `2*N^2 + N*D_out` (`13,040`) | `N^2 + N*D_out + 1` (`6,641`) | `3` sq + mean + EWMA/`R` |
| `selective_bare` | `5` | `2*N^2 + N*D_out` (`13,040`) | `N^2 + N*D_out` (`6,640`) | `3` sq + mean + thresh cmp |
| `continuous_control` | `1` | `2*N^2 + N*D_out` (`13,040`) | `N^2 + N*D_out` (`6,640`) | ungated twin (`theta=-1`) |
| `cont_nlms` | `4` | `N + N*D_out` (`320`) | `N*D_out` (`240`) | `x^T x` (`N`) + `outer(x,e)` (`N*D_out`) + step-size |

- Per-block `block_rates` & `block_macs` reported for `selective_bare`. 100% vector error supervision stated beside every table.

---

## 7. ONE Pre-Registered Primary Outcome (`T1–T8` ALL Pass With Per-Cell Floors)

**Primary generalization claim:** `adaptive_floor1` generalizes beyond 1D scalar delay memory to 3D MIMO non-delay tasks across `tanh/linear × VAR/Lorenz` **ONLY IF ALL of `T1–T8` pass (zero falsifiers triggered, including every per-cell floor)**.

---

## 8. Formal Falsifiers (`T1–T8`, ALL Hard, With Explicit Per-Cell Floors)

- **T1 (Stress rescue + per-cell floor vs `fixed_kalman`):** pooled stress (`M3 + M5`) `R²(adaptive_floor1) - R²(fixed_kalman) < +0.02` **OR** any of the 4 `(class × {M3_VAR, M5_Lorenz})` stress cells has delta `< 0.0` → stress rescue fails to generalize or breaks in a cell.
- **T2 (Cross-class & `>= 3/4` stress-cell bar vs `fixed_kalman`):** `adaptive_floor1 - fixed_kalman` wins `< 3/4` `(class × {M3_VAR, M5_Lorenz})` stress cells (on pooled OR equal-block stress) **OR** either class (`tanh`, `linear_ssm`) stress delta `<= 0.0`.
- **T3 (Stationary safety + per-cell floor vs `fixed_kalman`):** pooled stationary (`M1 + M2`) `R²(adaptive_floor1) - R²(fixed_kalman) < -0.01` **OR** any of the 4 `(class × {M1_VAR, M2_Lorenz})` stationary cells has delta `< -0.02` → stationary safety breaks in 3D MIMO.
- **T4 (Heavy-tail `M4` + per-class floor vs `fixed_kalman`):** `M4` delta `< -0.05` pooled **OR** `< -0.05` in either class (`tanh` or `linear_ssm`) → heavy-tail fragile in 3D.
- **T5 (Post-shock recovery + per-cell floor vs `fixed_kalman`):** post-shock (`M3 + M5` block 4) `adaptive_floor1 - fixed_kalman <= 0.0` pooled **OR** wins `< 3/4` `(class × {M3_VAR, M5_Lorenz})` post-shock cells.
- **T6 (HARD falsifier vs `continuous_control` — Dove PF-J11 audit bar):** `adaptive_floor1` wins **`< 3/4`** `(class × {VAR, Lorenz})` all-bench cells vs `continuous_control` **OR** wins **`< 3/4`** `(class × {M3_VAR, M5_Lorenz})` equal-block stress cells vs `continuous_control` → trace-cap RLS still matches/beats `adaptive_floor1` outside 1D delay memory.
- **T7 (`floor1` vs plain `adaptive_kalman` non-redundancy):** `adaptive_floor1 <= adaptive_kalman` on ALL THREE of pooled stress, equal-block stress, and post-shock (`M3 + M5` block 4) → `floor1` adds nothing over plain adaptive R in 3D MIMO.
- **T8 (Adaptation engagement + per-cell floor):** `mean_R(adaptive_floor1)` on stress (`M3 + M5`) `<= 1.05` pooled **OR** `<= 1.05` in any of the 4 `(class × {M3_VAR, M5_Lorenz})` stress cells → adaptation unengaged in a cell, test void.

---

## 9. Firewalled Diagnostics Only (`D1–D3` — CANNOT Rescue Primary Verdict)

- **D1 (`selective_bare` vs `continuous_control` without 1D delay):** paired deltas on stationary (`M1+M2`), stress (`M3+M5`), equal-block stress, post-shock, `M4`, 4 `(class × {VAR, Lorenz})` cells, and `M3`/`M5` per-block update rates & MACs (testing whether `selective_bare`'s stationary win survives without 1D `delay=13` blocks, and whether vector gating avoids/repeats bare-threshold freeze/flood on anisotropic `M3`).
- **D2 (Plain `adaptive_kalman` & `cont_nlms` full diagnostics):** evaluate `adaptive_kalman` on `T1–T6`/`T8` (checking whether plain adaptive is cleaner than `floor1` in 3D MIMO) and evaluate `cont_nlms` accuracy vs MAC/step across both classes (`tanh` vs `linear_ssm`, testing whether NLMS remains tanh-scoped in 3D MIMO).
- **D3 (Nonlinear substrate & anisotropic channel diagnostics):** `tanh` vs `linear_ssm` per benchmark (`M1–M5`), `linear_ssm` `clip_frac`, and per-channel `R²` (`ch0, ch1, ch2`) on anisotropic stress blocks (`M3` blk2/blk3, `M5` blk2/blk3) to inspect how shared scalar `R_t` behaves when one channel shocks while another stays clean.

**Diagnostic firewall:** `D1–D3` are strictly exploratory/diagnostic and **cannot rescue, override, or modify** a failed `T1–T8` primary verdict.

---

## 10. Order of Execution

1. Dove conditional-GO fixes applied (this file).
2. **Separate public protocol-only commit & push to `main`** (`pf-j12-multidim-nondelay/PROTOCOL.md` ONLY — zero code, zero runs). **STOP here.**
3. **Wait for Jessica's explicit yes** after protocol commit is live before writing code or running calibration/test seeds.
4. Code implementation (`src/pf_j12.py`, `src/analyze.py`), invariant verification on dummy calibration seed, calibration freeze (`3501–3510`, `M1 + M2` only), and single test run (`3601–3640`, `2,400` rows).
5. Report results to Jessica first → Dove audit first → brief Gemini (don't wait) → Claude morning / Ananta night. Push/share results only on Jessica's explicit yes.

---

## 11. Not Claimed

Consciousness, proof of Patterned Flow, universal law, or hardware/chip energy performance. Scope is two toy `N = 80` recurrent substrates on synthetic 3D coupled VAR(2) and Lorenz-63 streams, 100% vector error supervision, and MAC proxy (not joules).
