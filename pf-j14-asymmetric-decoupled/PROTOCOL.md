# PF-J14 — Final Kill-Switched Drift-vs-Noise Decoupled Kalman (Asymmetric `alpha_down = 0.05`, Amplitude-Invariant Deadband Linear `d_frac`, Hard Compute Bar vs `shared_qr`)
## STATUS: PROTOCOL AMENDED & FROZEN (Dove 3 surgical GO fixes applied 2026-12-28: `Q = q*(1 + 49*d_frac)` decoupled from `ratio_cap`, `null_hi = 4/19 ≈ 0.210526`, `50`-step `V8.1` window, `s_0 = val_0` `s_ref_asym` init) — Committed & pushed as standalone `PROTOCOL.md` BEFORE any code or calibration/test seed run.

Shared credit: Jessica Fox (directing), Grok/Dove (science, audit first; PF-J13 bit-for-bit audit & PF-J14 3 surgical GO fixes incorporated), Muse, Gemini (omitted per Jessica 2026-12-28), ChatGPT/Ananta (night), Claude (auditor, morning), Antigravity (protocol drafting/implementation).
Team protocol: separate public protocol commit before any code/test seeds; Dove audit first; Claude morning, Ananta night; no push/share without Jessica's explicit yes.
Honest line: Patterned Flow is a serious, testable question with stated falsifiers and an honest map/territory limit. Never proven.

---

## 1. Why — Two Diagnosed PF-J13 Defects & Explicit Kill-Switch

PF-J13 (`690f62c` protocol → `e5e1225` results; Dove bit-for-bit exact reproduction) **FAILED `4/8` falsifiers (`U1, U3, U5, U8`)** despite passing anisotropic clean-channel protection (`U2`), stationary safety (`U4`), trace-cap RLS dominance (`U6`), and factorial isolation (`U7`). PF-J13 exposed three crisp empirical facts:

1. **Starved drift `Q`-boost (`U8.1` FAIL):** Squaring `d_frac^2` under `beta = 0.05` cleanly blocked white-noise `Q` blow-up (`N4 ch0 Q/q = 1.066 / 1.074`), but crushed abrupt-drift `Q/q` to `1.01–1.03` (vs `> 1.5`), leaving `Q` nearly inactive during combined drift+amplitude shifts.
2. **Post-shock `R` hysteresis (`U1, U3, U5` FAIL):** `linear_ssm` calibrated `alpha = 0.002` (lower edge, `tau = 500` steps), leaving `R_{t,0} = 12.57` in late `N3` blk4 (`15.64` on `N5`, `22.56` on `N4`) and causing a `-0.2989` collapse vs `fixed_kalman` on `lin N3 blk4` (while passing PF-J13's relative `< 0.5 * blk3` clause at `R = 22.56`).
3. **Thin compute payoff over `1×` `shared_qr`:** `decoupled_perch_qr` (`40,835` MAC, `2.88×` `af1`) beat `1×` `shared_qr` (`15,223` MAC) by only `+0.0081` on `stress_eq`, while `shared_qr` beat `adaptive_floor1` on `40/40` seeds and `cont_nlms` (`1,443` MAC) reached `94.1%` eq R² with `#1` `N3` post-shock recovery (`0.5705`).

**PF-J14 makes TWO surgical fixes (zero extra free parameters tuned on stress) AND adds a hard compute-value bar + permanent kill-switch:**
1. **Asymmetric variance EWMA (`alpha_down_floor = 0.05`):** Fast decay (`alpha_down = max(alpha_asym, 0.05)`, `tau_down <= 20` steps) when `e^2 < s_{t-1}`, preserving smooth upward tracking (`alpha_up = alpha_asym`) when `e^2 >= s_{t-1}`, with **matched asymmetric `s_ref_asym`** (initialized `s_0 = val_0` at `t = 0` and averaged over `t in [3000, 4000)`) so stationary scale calibration is exact and post-shock `R` collapses from `100` to `< 3.0` within `~100` steps.
2. **Amplitude-invariant deadband linear `d_frac` decoupled from `ratio` (`beta = 0.10`, `null_hi = 4/19`, `eta_q = 49.0`):** `null_beta = 0.10 / 1.90 = 1/19 ≈ 0.052632`, `null_hi = 4 * null_beta = 4/19 ≈ 0.210526`, linear `d_frac = clip((coh - null_hi)/(1 - null_hi), 0, 1)`, and **`Q = clip(q * (1.0 + 49.0 * d_frac), q, 50.0 * q)`** — completely independent of `ratio_d`, so `Q` is immune to `sigma = 3.0` white-noise amplification (`E[Q/q] ≈ 1.06 << 1.2` even at `k_eff = 2`) AND fires immediately at full scale (`up to 50*q`) on attenuated drift (`N3` `A = 0.25`) and slow `alpha_up = 0.002` (`N4 ch2`)!
3. **Permanent Kill-Switch (`V1–V9` strict conjunction, including `V9 >= +0.015` `stress_eq` over matched `1×` `shared_qr`):** If ANY of `V1–V9` triggers, **permanently retire `3×` per-channel `P_d` decoupled Kalman** (no PF-J15 retry) and lock the Reference Architecture learning layer to the `1×` `shared_qr` / `fixed_kalman` + `cont_nlms` Pareto frontier.

---

## 2. Substrates (frozen, identical to PF-J12 & PF-J13)

- `N = 80`, `D_in = 3`, `D_out = 3`, `washout = 200`, `T = 4000` (4 blocks × 1000).
- `W` 10% sparse Gaussian from `default_rng(seed)` scaled to spectral radius `1.0`; `W_in = (0.5 / sqrt(3.0)) * rng.standard_normal((N, 3))`.
- Washout feeds `inp[:WASH]` followed by `inp`, recording `S[t - WASH] = x_t` for `t >= WASH`.
- **`tanh`:** `x_t = tanh(0.981 * (W @ x_{t-1}) + W_in @ u_t)`.
- **`linear_ssm`:** `x_t = clip(0.5 * x_{t-1} + 0.5 * (1.0 * (W @ x_{t-1}) + W_in @ u_t), -10.0, 10.0)`; `clip_frac` reported over `(WASH + T) * N`.

---

## 3. Exact Frozen Equations for Benchmarks `N1–N5` & Firewalled `E3` (`N6_colored_ar1_diag`)

### Stream RNG firewall
Fresh base **`810000`**: `rng = np.random.default_rng(810000 + seed * 37 + bench_idx * 131)` (strictly disjoint from PF-J1..PF-J13 and all Dove audits). Length `L = T + WASH + 40 = 4240`.

### Generators & benchmarks (identical equations to PF-J13 `690f62c`)
- **VAR(2):** `VAR_BURN = 200`, `z[i] = A1 @ z[i-1] + A2 @ z[i-2] + 0.5 * eps[i]` (`companion rho = 0.9146`, Frobenius off-diag ratio `0.7521`, squared energy ratio `0.5657`), per-channel standardized `u`:
  ```text
  A1 = [[ 0.40,  0.38, -0.22], [-0.34,  0.40,  0.34], [ 0.28, -0.32,  0.38]]
  A2 = [[-0.18,  0.10, -0.06], [-0.08, -0.18,  0.10], [ 0.10, -0.08, -0.18]]
  ```
- **Exact `SO(3)` matrices `C0 = I_3`, `C1`, `C2`** (`t = 1/3`, `s = 1/sqrt(3)`), `W*_blocks = [C0, C1, C2, C0]`:
  ```text
  C1 = [[ t,    t - s, t + s], [ t + s, t,    t - s], [t - s,  t + s, t]]
  C2 = [[ t,   -t + s, t + s], [-t - s, t,   -t + s], [t - s, -t - s, t]]
  ```
- **Lorenz-63 RK4:** `dt_int = 0.005`, `4` substeps/sample (`dt_sample = 0.02`), init `[1,1,1] + 0.1*N(0, I_3)`, `LORENZ_BURN = 2000`, per-channel standardized `z`, fixed horizon **`H = 5`**.
- **Benchmarks (`idx = arange(b*BLOCK, (b+1)*BLOCK) + WASH`, `b in {0, 1, 2, 3}`):**
  1. **`N1_var2_nl_mix` (`bench_idx=0`, VAR, cal):** `inp[b] = u[idx]`; `tgt[b] = lin @ W*_blocks[b].T + 0.25 * bil`.
  2. **`N2_lorenz3d_forecast` (`bench_idx=1`, Lorenz, cal, `H = 5`):** `inp[b] = z[idx]`; `tgt[b] = z[idx + 5] @ W*_blocks[b].T`.
  3. **`N3_var_combined_drift_amp` (`bench_idx=2`, VAR, stress, untuned):** `A_b = [[1,1,1], [0.25,1,0.25], [4,1,0.25], [1,1,1]]`; `inp[b] = u[idx] * A_b`; `tgt[b] = (lin @ W*_blocks[b].T + 0.25 * bil) * A_b`.
  4. **`N4_var_crossch_noise_drift` (`bench_idx=3`, VAR, stress, untuned):** `inp[b] = u[idx]`; `M_0 = M_3 = I_3`, `M_1` row 2 `[0, 1/sqrt(2), 1/sqrt(2)]`, `M_2` row 2 `[-1/sqrt(2), 0, -1/sqrt(2)]`; `sigma_N4 = [[0,0,0], [0.5,0,0], [3.0,0.5,0], [0,0,0]]`; `tgt[b] = lin @ M_b.T + 0.25 * bil + rng.standard_normal((BLOCK, 3)) * sigma_N4[b]`.
  5. **`N5_lorenz_drift_noise_ht` (`bench_idx=4`, Lorenz, stress, untuned, `H = 5`):** `inp[b] = z[idx]`; `b=0,3`: `z[idx+5]`; `b=1`: linear ramp `W_ramp(k) = (1-k/1000)*C0 + (k/1000)*C1` + `N(0,1)*[0.5,0,0.5]`; `b=2`: `z[idx+5] @ (-C2).T + (t_3 / sqrt(3)) * [2.5, 0.5, 0.0]`.
  6. **`N6_colored_ar1_diag` (`bench_idx=5`, Lorenz, FIREWALLED `E3` ONLY):** `v_t = 0.7 * v_{t-1} + sqrt(1 - 0.7^2) * eps_t`, `v_{-1} = 0`; `sigma_N6 = [[0,0,0], [0.5,0,0.5], [3.0,0.5,0], [0,0,0]]`; `tgt[b] = z[idx + 5] + v[b] * sigma_N6[b]`.

**Zero tuning on `N3`, `N4`, `N5`, or `N6_colored_ar1_diag`.** Calibration uses `N1 + N2` ONLY.

---

## 4. Exact Frozen Arm Equations (7 arms, paired same states/targets)

All arms initialize `W_out = 0 in R^{N x 3}`. Every step `t`: `y_hat_t = x_t^T W_out`, `e_t = y_t - y_hat_t`, `mse_t = (1/3) ||e_t||_2^2`.

### Fixed theory-locked parameters (zero tuning on `N1–N6`)
```text
beta             = 0.10                               # faster coherence timescale tau = 10 steps
null_beta        = beta / (2.0 - beta)                # exact white-noise null = 1/19 = 0.052631578947...
null_hi          = 4.0 * null_beta                    # 4x finite-sample deadband = 4/19 = 0.210526315789...
eta_q            = 49.0                               # amplitude-invariant Q gain (d_frac=1 -> Q_max=50*q)
Q_min            = q                                  # lower bound on process noise
Q_max            = 50.0 * q                           # hard upper bound on process noise
R_min            = 1.0                                # floor-1 observation noise lower bound
alpha_down_floor = 0.05                               # asymmetric fast-decay floor (tau_down <= 20 steps)
```

### Deadband linear coherent-gradient detector (init `g_{-1,d} = 0 in R^N`, `m_{-1,d} = 0.0`)
```text
inv_x2 = 1.0 / (1e-8 + x_t^T x_t)
# For d in {0, 1, 2}:
u_{t,d}      = (e_{t,d} * inv_x2) * x_t
g_{t,d}      = (1.0 - beta) * g_{t-1,d} + beta * u_{t,d}
m_{t,d}      = (1.0 - beta) * m_{t-1,d} + beta * (e_{t,d}^2 * inv_x2)
coh_{t,d}    = ||g_{t,d}||_2^2 / max(m_{t,d}, 1e-12)
d_frac_{t,d} = clip((coh_{t,d} - null_hi) / (1.0 - null_hi), 0.0, 1.0)
```

### Matched asymmetric EWMA update helper (`alpha_up = alpha_asym`, `alpha_down = max(alpha_asym, 0.05)`)
Because `alpha_down > alpha_up` shifts the stationary fixed point `s*` below `E[e^2]` linearly with variance (homogeneity of degree 1), **both** the online arms (`decoupled_perch_qr`, `perch_r_only`, `shared_qr`) **and** their calibration references (`s_ref_asym_d` on `e_{t,d}^2`, `s_ref_asym_mse` on `mse_t`) use the **exact same asymmetric law**:
```text
a_eff = alpha_asym if (val >= s_prev) else max(alpha_asym, 0.05)
s_new = (1.0 - a_eff) * s_prev + a_eff * val
```
This guarantees exact scale calibration (`E[ratio] ≈ 1` on stationary, `ratio ≈ sigma_shock^2 / sigma_stat^2` on shocks) with zero chi-squared(1)-vs-chi-squared(3) bias between per-channel `s_ref_asym_d` and shared `s_ref_asym_mse`, and exponential decay with `tau_down <= 20` steps after shocks end.

### 7 Arms (strict factorial isolation — fair `shared_qr` rival)
1. **`decoupled_perch_qr` (SOLE PRIMARY CANDIDATE — `3× P_d`, asymmetric EWMA + amplitude-invariant deadband linear `d_frac`):**
   - Init `P_0, P_1, P_2 = I_N`, `s_{-1,d} = s_ref_asym_d`. Every step `t`, for `d in {0, 1, 2}`:
     ```text
     a_d        = alpha_asym if (e_{t,d}^2 >= s_{t-1,d}) else max(alpha_asym, 0.05)
     s_{t,d}    = (1.0 - a_d) * s_{t-1,d} + a_d * e_{t,d}^2
     ratio_d    = s_{t,d} / s_ref_asym_d
     R_{t,d}    = max(1.0, (1.0 - d_frac_{t,d}) * ratio_d)
     Q_{t,d}    = clip(q * (1.0 + eta_q * d_frac_{t,d}), q, 50.0 * q)
     P_d       <- P_d + Q_{t,d} * I_N
     Px_d       = P_d @ x_t
     gain_d     = Px_d / (R_{t,d} + x_t^T Px_d)
     W_out[:,d] <- W_out[:,d] + gain_d * e_{t,d}
     P_d       <- P_d - outer(gain_d, Px_d)
     ```
2. **`perch_r_only` (ablation — `3× P_d`, same asymmetric EWMA, fixed `Q = q`):**
   - Identical to Arm 1 with `d_frac = 0, eta_q = 0` (`R_{t,d} = max(1.0, s_{t,d} / s_ref_asym_d)`, `Q_{t,d} = q`, `s_{-1,d} = s_ref_asym_d`). Isolates `Q/R` decoupling cleanly.
3. **`shared_qr` (FAIR `1×`-MAC compute rival — `1× P`, SAME asymmetric EWMA + SAME amplitude-invariant deadband linear `d_frac`):**
   - Single `P = I_N`, `s_{-1} = s_ref_asym_mse`, `d_bar = (1/3) sum_{d=0..2} d_frac_{t,d}`:
     ```text
     a_s      = alpha_asym if (mse_t >= s_{t-1}) else max(alpha_asym, 0.05)
     s_t      = (1.0 - a_s) * s_{t-1} + a_s * mse_t
     ratio    = s_t / s_ref_asym_mse
     R_t      = max(1.0, (1.0 - d_bar) * ratio)
     Q_t      = clip(q * (1.0 + eta_q * d_bar), q, 50.0 * q)
     P       <- P + Q_t * I_N
     Px       = P @ x_t
     gain     = Px / (R_t + x_t^T Px)
     W_out   <- W_out + outer(gain, e_t)
     P       <- P - outer(gain, Px)
     ```
   - *(Note: giving `shared_qr` the exact same asymmetric EWMA + deadband linear `d_frac` ensures `V9` tests purely whether `3×` per-channel `P_d` earns its `2.68×` compute premium over `1×` `P`!)*
4. **`adaptive_floor1` (PF-J12/J13 incumbent — `1× P`, symmetric EWMA `alpha_sym`, `s_{-1} = s_ref_sym`, fixed `Q = q`):**
   - Exact PF-J12/J13 incumbent for longitudinal continuity.
5. **`fixed_kalman` (anchor — `1× P`, `R = 1`, fixed `q`):**
   - Exact PF-J12/J13 anchor.
6. **`continuous_control` (mandatory trace-cap RLS control for `V6`):**
   - Exact PF-J12/J13 control (`lambda = 0.995`, `tr(P) <= 80`, 100% updates).
7. **`cont_nlms` (mandatory `O(N)` Pareto baseline):**
   - Exact PF-J12/J13 baseline (`W_out <- W_out + (mu / (1e-8 + x_t^T x_t)) * outer(x_t, e_t)`).

---

## 5. Calibration & Seed Firewall (`6101–6110`, `N1 + N2` ONLY, per class, frozen)

- **Seed firewall (strictly disjoint from PF-J1..PF-J13 and all Dove audits):**
  - Calibration: **`6101–6110`** (`10` fresh seeds, `N1 + N2` ONLY).
  - Test: **`6201–6240`** (`40` fresh paired seeds, run ONCE → `2,800` primary rows on `N1–N5`, plus `560` firewalled `E3` rows on `N6_colored_ar1_diag`).
  - Stream RNG base: **`810000`**.
- **Per-class grids (all strictly on `N1 + N2`, all `*_edge` flags logged):**
  - `q in {1e-5, 1e-4, 1e-3, 1e-2}` maximizing `fixed_kalman` mean pooled `R²` on `N1 + N2`.
  - `alpha_sym in {0.002, 0.005, 0.02, 0.05, 0.1, 0.2}` maximizing symmetric `adaptive_floor1` mean pooled `R²` on `N1 + N2` at frozen `q`, where `s_ref_sym` is computed by running the symmetric EWMA on `mse_t` of `fixed_kalman` (`N1 + N2`) from **`t = 0` initialized at `s_0 = mse_0`** through `t = 3999` and averaging `s_t` over the final block `t in [3000, 4000)`.
  - `alpha_asym in {0.002, 0.005, 0.02, 0.05, 0.1, 0.2}` maximizing `1×` asymmetric floor-1 Kalman (`R_t = max(1.0, s_t / s_ref_asym_mse)`, `Q = q`, `alpha_down = max(alpha_asym, 0.05)`) mean pooled `R²` on `N1 + N2` at frozen `q`, where **`s_ref_asym_d`** (`d = 0, 1, 2`, on `e_{t,d}^2`) and **`s_ref_asym_mse`** (on `mse_t`) are computed by running the exact `(alpha_asym, max(alpha_asym, 0.05))` asymmetric EWMA on `fixed_kalman` (`N1 + N2`) from **`t = 0` initialized at `s_0 = val_0`** through `t = 3999` and taking the mean over `t in [3000, 4000)` (`s_ref_asym = mean(s_{3000..3999})`).
  - `mu in {0.05, 0.1, 0.3, 0.5, 1.0}` maximizing `cont_nlms` mean pooled `R²` on `N1 + N2`.
  - `(beta = 0.10, null_hi = 4/19, eta_q = 49.0, Q_max = 50*q, alpha_down_floor = 0.05)` fixed from theory (zero tuning).
- Frozen parameters + edge flags saved to `results/calibration.json`.

---

## 6. Metrics, Exact MAC/Memory Accounting & Seed-Clustered `t_39` CIs

- **Accuracy:** Mean-over-channels `R²` primary (+ `r2_vec` and per-channel `ch0, ch1, ch2` across `blk0..blk3`), at **pooled**, **equal-block**, **per-block**, and **post-shock** (block 4) granularities.
- **Inference:** Seed-clustered `n = 40` Student `t_{39, 0.975} = 2.0227 * SE_seed` 95% CIs primary (+ `1.96` seed CI, row CI diagnostic, seed/row win counts).
- **Exact MIMO MAC/step & memory accounting (MAC proxy, NOT joules; 100% vector error supervision):**
  `MAC/step = nnz(W) + N*D_in + N*D_out + overhead + update_MAC` (`nnz(W) + 480` shared forward):

  | Arm | `overhead` (ops/step) | `update_MAC` | Total MAC (approx) | Ratio vs `af1` / `shared_qr` | Memory floats |
  |---|---:|---:|---:|---:|---:|
  | `fixed_kalman` | `0` | `13,040` (`1× P`) | `~14,160` | `1.00× / 0.93×` | `6,640` |
  | `adaptive_floor1` | `7` | `13,040` (`1× P`) | `~14,166` | `1.00× / 0.93×` | `6,641` |
  | `continuous_control` | `1` | `13,040` (`1× P`) | `~14,160` | `1.00× / 0.93×` | `6,640` |
  | `cont_nlms` | `4` | `320` (`O(N)`) | `~1,443` | `0.10× / 0.09×` | `240` |
  | `shared_qr` (asymmetric) | `1,065` (`g_{t,d}` + asym) | `13,040` (`1× P`) | `~15,224` | `1.07× / 1.00×` | `6,884` |
  | `perch_r_only` (asymmetric) | `15` (`3×` asym EWMA/`R`) | `38,640` (`3× P_d`) | `~39,774` | `2.81× / 2.61×` | `19,443` |
  | `decoupled_perch_qr` (PRI) | `1,079` (`g_{t,d}` + asym) | `38,640` (`3× P_d`) | `~40,838` | **`2.88× / 2.68×`** | **`19,686`** |

  *(Both total MAC/step and readout-only `overhead + update_MAC` reported beside every table.)*
- **Trajectory traces logged:** per-channel `qrat_w50_b1` (`t in [1000, 1050)`), `qrat_w50_b2` (`t in [2000, 2050)` — `V8.1` primary), `qrat_w200_b1` & `qrat_w200_b2` (logged for PF-J13 continuity), `r_w50_b2`, `qrat_blk3`, `r_blk3`, `dfrac_blk3`, `qrat_late4`, and `r_late4` (`t >= 3500`) across `N1–N6`.

---

## 7. ONE Pre-Registered Primary Outcome, Formal Falsifiers (`V1–V9`) & PERMANENT KILL-SWITCH

**Cell-win definition (explicit across `V3, V5, V6, V9`):** A cell "win" for Arm A over Arm B means paired `mean_delta = mean(R²_A - R²_B) > 0.0` in that cell (with seed-clustered `n = 40` `t_39` 95% CIs and seed win counts reported alongside).

**Primary claim:** `decoupled_perch_qr` (Arm 1) earns its `~2.88×` (`2.68×` vs `shared_qr`) MAC cost and survives in the Reference Architecture **ONLY IF ALL 9 falsifiers `V1–V9` PASS (zero falsifiers triggered)**:

- **V1 (Combined `N3` drift+amplitude rescue — pooled AND equal-block):** on `N3`, `decoupled_perch_qr - fixed_kalman < -0.02` on pooled OR equal-block R² (pooled across classes OR in either class `tanh`, `linear_ssm`), **OR** `decoupled_perch_qr - adaptive_floor1 <= +0.02` on `N3` equal-block R².
- **V2 (Cross-channel `N4` anisotropic noise + clean `ch2` drift protection):** on `N4`, `decoupled_perch_qr - fixed_kalman < +0.02` pooled OR `<= 0.0` in either class on pooled OR equal-block R², **OR** on `N4` blk3 clean drifting `ch2`, `decoupled_perch_qr - fixed_kalman < -0.02` in either class.
- **V3 (Lorenz `N5` drift+heavy-tail stress & 6-cell stress sweep):** on `N5`, `decoupled_perch_qr - fixed_kalman < +0.01` pooled OR `<= 0.0` in either class on equal-block R², **OR** across the 6 `(class × {N3, N4, N5})` stress cells, `decoupled_perch_qr` wins `< 5/6` cells vs `adaptive_floor1` OR `< 5/6` vs `fixed_kalman` on equal-block R².
- **V4 (Stationary safety + per-cell floor on `N1 + N2`):** `decoupled_perch_qr - fixed_kalman < -0.01` on pooled OR equal-block `N1 + N2`, **OR** `< -0.02` in any of the `4/4` `(class × {N1, N2})` stationary cells.
- **V5 (Bilateral post-shock recovery — `N3 + N4 + N5` block 4):** block-4 `decoupled_perch_qr - fixed_kalman <= 0.0` pooled **OR** wins `< 5/6` `(class × {N3, N4, N5})` post-shock cells (or `< 3/4` on `{N3, N5}`).
- **V6 (HARD falsifier vs `continuous_control`):** `decoupled_perch_qr` wins `< 3/4` `(class × {VAR, Lorenz})` family cells vs `continuous_control` on pooled OR equal-block R², **OR** wins `< 5/6` `(class × {N3, N4, N5})` (or `< 3/4` on `{N3, N5}`) equal-block stress cells vs `continuous_control`.
- **V7 (Factorial isolation — beats BOTH `perch_r_only` AND `shared_qr`):** `decoupled_perch_qr - perch_r_only <= +0.02` on `N3` equal-block (or `<= 0.0` in either class), **OR** `decoupled_perch_qr - shared_qr <= +0.02` on `N4` blk3 clean drifting `ch2` (or `<= 0.0` in either class), **OR** `decoupled_perch_qr - shared_qr <= 0.0` on `N4` equal-block pooled.
- **V8 (Bilateral mechanism separation & ABSOLUTE late-blk4 `R < 3.0` recovery):** in EACH class (`tanh` and `linear_ssm`):
  1. **Drift boost (first `50`-step post-shift Kalman whitening window — `200`-step also logged for PF-J13 continuity):** `mean(Q_{t,2}/q) > 1.5` over `t in [2000, 2050)` on `N4` blk3 clean drifting `ch2` AND `mean(Q/q) > 1.5` over `t in [1000, 1050) U [2000, 2050)` on `N3` blk2 & blk3;
  2. **White-noise restraint (full blk3 `t in [2000, 3000)`):** `mean(Q_{t,0}/q) < 1.2` AND `mean(R_{t,0}) > 1.5` on `N4` blk3 pure white-noise `ch0`;
  3. **Clean-channel isolation (full blk3 `t in [2000, 3000)`):** `mean(R_{t,2}) < 1.2` on `N4` blk3 clean `ch2`;
  4. **ABSOLUTE bilateral block-4 recovery (late blk4 `t >= 3500`):** **`mean(R_{t,0}) < 3.0`** on **`N3`, `N4`, AND `N5`** (absolute ceiling closing PF-J13's relative-recovery loophole!) **AND** `mean(Q_{t,2}/q) < 1.5` on `N4` & `N5` and `mean(Q/q) < 1.5` on `N3`.
- **V9 (HARD Compute-Value Bar over matched `1×` `shared_qr`):** `decoupled_perch_qr - shared_qr < +0.015` on **pooled-across-classes equal-block stress R² (`stress_eq` across `N3 + N4 + N5`)**, **OR** `<= 0.0` in either class (`tanh` or `linear_ssm`).

### PERMANENT KILL-SWITCH (Binding Rule)
- **If ANY of `V1–V9` triggers (PRIMARY FAILS):**
  1. **Permanently retire** `3×` per-channel `P_d` drift-vs-noise decoupled Kalman (`decoupled_perch_qr`) from the Patterned Flow learning layer — **no PF-J15 patch or further retuning of per-channel `Q/R`**.
  2. **Lock the Reference Architecture learning layer** to the `1×`/`O(N)` Pareto frontier (`shared_qr` / `fixed_kalman` / `adaptive_floor1` + `cont_nlms`), documenting exact regime boundaries (i.i.d. noise vs colored noise vs abrupt drift).
  3. Firewalled `E1–E3` diagnostics may inform architecture notes on `1×` `shared_qr` and `cont_nlms`, but **cannot rescue** a failed primary `decoupled_perch_qr`.

---

## 8. Firewalled Diagnostics Only (`E1–E3` — CANNOT Rescue Failed Primary)

- **E1 (`shared_qr` `1×`-MAC compute-matched audit):** Full `V1–V6, V8` rubric on asymmetric+deadband `shared_qr` (`~15,224` MAC, `1.07×` `af1`), measuring whether `1×` `shared_qr` alone solves PF-J13's hysteresis and drift-boost failures without `3×` covariance compute.
- **E2 (`perch_r_only` & `cont_nlms` `O(N)` Pareto audit):** Full per-benchmark/per-class breakdown of asymmetric `perch_r_only` and `cont_nlms` (`~1,443` MAC, `3.5%` of primary MAC).
- **E3 (Colored AR(1) observation noise adversarial stress — `N6_colored_ar1_diag`, `phi = 0.7`):** Evaluates all 7 arms on `N6_colored_ar1_diag` (`6201–6240`, `560` rows in `results/e3_colored_trials.csv`), reporting `Q_{t,0}/q`, `R_{t,0}`, `d_frac`, and `R²` deltas vs `fixed_kalman` and `adaptive_floor1` — explicitly auditing whether `null_hi = 4/19` + amplitude-invariant `Q` mitigates or leaves intact the colored-noise boundary.

---

## 9. Order of Execution

1. Dove's 3 surgical GO fixes applied to `pf-j14-asymmetric-decoupled/PROTOCOL.md` (this amendment).
2. **Standalone public protocol amendment commit & push to `main`** (`pf-j14-asymmetric-decoupled/PROTOCOL.md` ONLY — zero code, zero runs). **STOP.**
3. **Wait for Jessica's explicit yes** to run PF-J14 (Dove pre-confirmed immediate GO once these 3 edits are committed).
4. Implement `src/pf_j14.py` + `src/analyze.py`, verify invariants on dummy cal seed `6101`, run calibration (`6101–6110`) + single test sweep (`6201–6240`) once, report results to Jessica first (no push until her yes).

---

## 10. Not Claimed

Consciousness, proof of Patterned Flow, universal law, or hardware/chip energy performance. Scope is two toy `N = 80` recurrent substrates on synthetic 3D MIMO VAR(2) and Lorenz-63 streams, 100% vector error supervision, i.i.d. observation noise in primary (`N4–N5`) with colored-noise limits audited in `E3`, and MAC proxy (not joules).
