# PF-J21 Protocol: Carrier Division by Length Scale (Toy Simulated `N = 80` Spatial Ring)

**Status:** PRE-CODE PROTOCOL DRAFT — **Pending Jessica explicit push yes → Dove read-only pre-code audit GO → Jessica explicit implement/run yes.** Zero code written, zero calibration or test seeds touched (`13101–13110` / `13201–13240`).

**Motivation & Scope Boundary:**
- Paper 5 (*The Carrier Hierarchy*, DOI `10.5281/zenodo.25670601`; Tier 3 in Architecture Draft v14) argues that no single carrier is optimal across spatial length scales and timescales — instead, systems divide roles across a **local nonlinear carrier** (fast local switching/mixing), a **long-range low-loss linear carrier** (cross-distance transport), and a **slow persistent archive carrier** (long-horizon context retention). Until now, that hypothesis has been **Tier 3 (untested in this repo)**.
- **PF-J21** is the first pre-registered, falsifiable repo test of the **abstract dynamical core** of Paper 5's carrier division on a **toy simulated `N = 80`, `4`-module spatial ring** under exact `1.000×` matched clocked MAC, exact `1.000×` matched `nnz(W) = 640`, exact `1.000×` matched `memory_floats`, exact `1.000×` matched calibration budget (`72 + 5 + 5 = 82` evaluations per arm), and strict spatial input locality.
- **Strictly does NOT reopen closed studies:** PF-J14 (`3×` per-channel decoupled Kalman), PF-J17 (`H1–H5` `tanh` hybrid above-chord), PF-J18 (`S1–S3` single-reservoir `tanh` hybrid switching), PF-J19 (`R1–R3` specialist `R + P` freezing), and PF-J20 (tested `N = 80` discrete-time hard-reset LIF grid) remain closed. Online learning uses Architecture v14's locked `1×` `fixed_kalman` readout (with `cont_nlms` only in firewalled `G3`).
- **Honest map/territory limit:** This tests an abstract multi-timescale, multi-range coupled reservoir on synthetic `4`-channel streams under clocked MAC/step accounting — **NOT** physical chemistry, silicon electronics, photonics, germanium optoelectronics, measured joules, or consciousness.

---

## 1. Spatial Ring Geometry, Strict Input Locality & Shared Seeds

- **Dimensions:** `N = 80` units arranged in `M = 4` spatial modules `m in {0, 1, 2, 3}` on a 1D ring of circumference `4`, with `20` units per module (`m(i) = i // 20`).
  - Ring distance between modules `m` and `m'`: `d(m, m') = min(|m - m'|, 4 - |m - m'|) in {0, 1, 2}`.
  - Inside each module `m`, units are partitioned into 3 fixed sub-banks:
    - `A_m = [20m + 0 .. 20m + 9]` (`10` units/module, `40` total),
    - `B_m = [20m + 10 .. 20m + 14]` (`5` units/module, `20` total),
    - `C_m = [20m + 15 .. 20m + 19]` (`5` units/module, `20` total).
- **Strict spatial input locality (IDENTICAL across all 7 arms):**
  - Multi-channel spatial input `u[t] in R^4` (`u_0[t], u_1[t], u_2[t], u_3[t]`).
  - Per-seed input weight vector `w_in_base in R^80 ~ N(0, 1)` drawn once from `np.random.default_rng(seed)` and shared identically across all 7 arms.
  - Every unit `i` in module `m(i)` receives **only** its own spatial module's scalar input `win_scale * w_in_base[i] * u_{m(i)}[t]` (`nnz(W_in) = 80`, `80` MAC/step). No unit receives another module's input directly via `W_in`; cross-module information can travel **only** through recurrent edges in `W`.
- **Recurrent connectivity (`nnz(W) = 640`, exact row in-degree `k_in = 8`, `diag(W) == 0`, `rho(W) = 1.0`):**
  - Every unit `i in {0..79}` draws exactly `8` distinct incoming source indices `j != i` (without replacement from its arm's allowed source pool below) with i.i.d. `N(0, 1)` weights, then `W` is rescaled once by `W /= rho(W)` (resampling if `rho(W) < 1e-8`).
  - Deterministic RNG derivation per seed (zero order coupling across arms):
    - `W_global`: drawn from `np.random.default_rng(seed * 10 + 1)` (shared identically across the 4 uniform-global arms: Arms 3, 5, 6, 7).
    - `W_hier`: drawn from `np.random.default_rng(seed * 10 + 2)` (Arm 1).
    - `W_inv`: drawn from `np.random.default_rng(seed * 10 + 3)` (Arm 2).
    - `W_local`: drawn from `np.random.default_rng(seed * 10 + 4)` (Arm 4).
- **Unified state update & causal centering (IDENTICAL form across all 7 arms):**
  For `t = 0 .. WASH + T - 1` (`WASH = 200`, `T = 2000`, zero initial state `h[-1] = 0`, `m[-1] = 0`):
  ```
  pre[t]   = g * (W @ h[t-1]) + win_scale * w_in_base * u_mod[t]
  h_i[t]   = (1 - a_i) * h_i[t-1] + a_i * f_i(pre_i[t])
  m[t]     = 0.99 * m[t-1] + 0.01 * h[t]
  s[t]     = h[t] - m[t]            # recorded for t >= WASH -> S[0..T-1, 0..79]
  ```
  where `u_mod[t][i] = u[t, i // 20]`, and each unit's activation is either `f_i(x) = tanh(x)` or `f_i(x) = clip(x, -10.0, 10.0)`. For every linear-clipped unit `i`, `clip_frac` counts the fraction of `(t, i)` steps (over all `WASH + T = 2200` steps and all linear units in that arm; `0.0` for all-`tanh` arms) where `|pre_i[t]| > 10.0`, computed **before** applying `clip`.

---

## 2. Seven Arms (1 Primary + 2 Structural Carrier Controls + 4 Single-Carrier Baselines)

All 7 arms share `N = 80`, `nnz(W) = 640`, `k_in = 8`, `diag(W) = 0`, `rho(W) = 1.0`, identical `w_in_base`, identical causal centering, exact `1.000×` clocked MAC, exact `1.000×` `memory_floats`, and exact `1.000×` calibration budget (`72 + 5 + 5 = 82` evals).

1. **`carrier_hierarchy` (PRIMARY — Paper 5 length-scale division, `W_hier`):**
   - `A_m` (`40` units, **fast `tanh`**, `a_i = a_fast`): local nonlinear carrier. In-edges: `6` from `(A_m ∪ C_m) \ {i}` (`d = 0`, pool `14`) + `2` from `B_m` (`d = 0`, pool `5`).
   - `B_m` (`20` units, **fast linear `clip(-10, 10)`**, `a_i = 1.0`): long-range optical-like linear bus. In-edges: `2` from `A_{m'} ∪ B_{m'}` for each of the `3` other modules `m' != m` (`6` long-range edges across `d = 1, 2`, pool `15` per `m'`) + `2` from `A_m` (`d = 0`, pool `10`).
   - `C_m` (`20` units, **slow linear archive `clip(-10, 10)`**, `a_i = a_arch`): local persistent archive. In-edges: `6` from `(A_m ∪ C_m) \ {i}` (`d = 0`, pool `14`) + `2` from `B_m` (`d = 0`, pool `5`).
2. **`carrier_inverted` (Length-scale inversion control, `W_inv` — exact same `40/20/20` counts & `nnz = 640`, swapped length-scale roles):**
   - `A_m` (`40` units, **fast linear `clip(-10, 10)`**, `a_i = a_fast`): local edges (`6` from `(A_m ∪ C_m) \ {i}` + `2` from `B_m`).
   - `B_m` (`20` units, **fast `tanh`**, `a_i = 1.0`): long-range edges (`2` from `A_{m'} ∪ B_{m'}` for each `m' != m` + `2` from `A_m`).
   - `C_m` (`20` units, **slow linear archive `clip(-10, 10)`**, `a_i = a_arch`): long-range edges (`2` from `A_{m'} ∪ C_{m'}` for each `m' != m` + `2` from `B_m`).
3. **`unseparated_mixed` (No-division mixed-carrier control, `W_global`):**
   - Exact same unit composition as Arm 1 (`A_m`: `40` fast `tanh` at `a_fast`; `B_m`: `20` fast linear at `1.0`; `C_m`: `20` slow linear at `a_arch`), wired uniformly at random across all `{0..79} \ {i}` (`d in {0, 1, 2}`), with **zero length-scale specialization**.
4. **`single_local_tanh` (Single-carrier local electrical baseline, `W_local`):**
   - All `80` units are fast `tanh` (`a_i = a`). In-edges for unit `i` in module `m`: `6` from `M_m \ {i}` (`d = 0`, pool `19`) + `1` from `M_{(m-1)%4}` (`d = 1`, pool `20`) + `1` from `M_{(m+1)%4}` (`d = 1`, pool `20`). Zero `d = 2` opposite-module edges.
5. **`single_global_tanh` (Single-carrier monolithic global nonlinear baseline, `W_global`):**
   - All `80` units are fast `tanh` (`a_i = a`), uniform global wiring across `{0..79} \ {i}`.
6. **`single_global_linear` (Single-carrier monolithic global linear baseline, `W_global`):**
   - All `80` units are fast linear `clip(-10, 10)` (`a_i = a`), uniform global wiring across `{0..79} \ {i}`.
7. **`single_slow_archive` (Single-carrier monolithic slow archive baseline, `W_global`):**
   - All `80` units are slow linear `clip(-10, 10)` (`a_i = a_arch`), uniform global wiring across `{0..79} \ {i}`.

### Exact Compute, Memory & Calibration Budget Accounting (`1.000×` Matched Across ALL 7 Arms)

| Quantity | Value (Identical Across All 7 Arms) | Accounting Formula |
| :--- | :---: | :--- |
| Substrate clocked MAC/step | **`1,120`** (`1.000×`) | `640` (`W @ h`) + `80` (`g *`) + `80` (`W_in * u`) + `160` (leaky blend) + `160` (EWMA centering) |
| Online `fixed_kalman` total MAC/step | **`14,160`** (`1.000×`) | `1,120` sub + `13,040` locked `1×` `fixed_kalman` (`N = 80`) |
| Online `cont_nlms` total MAC/step (`G3`) | **`1,440`** (`1.000×`) | `1,120` sub + `320` `cont_nlms` (`N = 80`, `eps = 1e-8`) |
| `memory_floats` (offline / `fixed_kalman` / `cont_nlms`) | **`880` / `7,360` / `960`** (`1.000×`) | `640` (`W`) + `80` (`w_in`) + `80` (`h`) + `80` (`m`), plus `6,480` (`P, w`) or `80` (`w`) |
| Part A offline calibration evaluations | **`72`** (`1.000×`) | Arms 1–3: `6 g × 3 ws × 2 a_fast × 2 a_arch`; Arms 4–7: `6 g × 3 ws × 4 a` |
| Part B online calibration evaluations | **`5 q + 5 mu`** (`1.000×`) | `Q_ONLINE` (`5`) + `MU_ONLINE` (`5`) at frozen `(op*, g*)` |

---

## 3. Benchmarks (`C1–C3` Offline + `O1–O2` Online; Exact `1/3` Balanced Multi-Scale Targets)

- **Seed & stream firewall (strictly disjoint from PF-J1..PF-J20):**
  - Calibration seeds: `13101–13110` (`10` seeds; Part A uses `C1 + C2` offline ONLY; Part B uses `O1 + O2` online ONLY; **`C3_untuned_stress` is NEVER touched during calibration**).
  - Confirmatory test seeds: `13201–13240` (`n = 40` fresh paired seeds, run once).
  - Fresh stream base: `STREAM_BASE = 1510000`, RNG seed `1510000 + seed * 37 + bench_idx * 131` (RNG IDs `1,994,737 .. 2,000,404`, clear of PF-J20's top `1,863,404`).
- **Trajectory & evaluation indexing:** `L_TRAJ = WASH + T + 60 = 2260`, `WASH = 200`, `T = 2000`, `idx = np.arange(T) + WASH` (`200..2199`).
- **Spatial channel generators (independent across `m in {0, 1, 2, 3}`):**
  - White channel: `u_m ~ i.i.d. N(0, 1)` of length `L_TRAJ`.
  - AR(2) channel: `u_m[k] = 1.2 u_m[k-1] - 0.6 u_m[k-2] + 0.7 e_m[k]` (`u_m[0]=u_m[1]=0`), standardized to unit variance over `L_TRAJ`.
  - Slow local archive state (for decay `gamma`): `A_m[0] = 0`, `A_m[k] = gamma * A_m[k-1] + (1 - gamma) * u_m[k-1]`.
- **Component standardization:** Define `z(v) = (v - mean(v)) / max(std(v), 1e-12)`. Every benchmark target combines three equal-variance components (`1/3` local fast nonlinear + `1/3` long-range `d = 2` opposite-module nonlinear + `1/3` slow persistent archive) as `y = (z(y_loc) + z(y_dist) + z(y_arch)) / sqrt(3)`.
  - **Offline benchmarks (`bench_idx = 0, 1, 2`; ridge split: train `S[:900]`, gap `900..1099`, test `S[1100:]`, `λ = 1.0`, `r2_scalar` with `var = max(mean((y - mean(y))^2), 1e-12)`):**
    1. **`C1_multiscale_white` (`cal + primary`):** `4` independent white channels;
       - `y_loc = tanh(2 u_0[idx-1] u_0[idx-3]) - tanh(2 u_1[idx-1] u_1[idx-3]) + tanh(2 u_2[idx-1] u_2[idx-3]) - tanh(2 u_3[idx-1] u_3[idx-3])`
       - `y_dist = tanh(2 u_0[idx-3] u_2[idx-3]) + tanh(2 u_1[idx-4] u_3[idx-4])` (`d = 2` opposite modules `0↔2` and `1↔3`)
       - `y_arch = A_0[idx] - A_1[idx] + A_2[idx] - A_3[idx]` with `gamma = 0.96` (`tau = 25` steps).
    2. **`C2_multiscale_ar2` (`cal + primary`):** `4` independent AR(2) channels;
       - `y_loc = tanh(2 u_0[idx-2] u_0[idx-5]) - tanh(2 u_1[idx-2] u_1[idx-5]) + tanh(2 u_2[idx-2] u_2[idx-5]) - tanh(2 u_3[idx-2] u_3[idx-5])`
       - `y_dist = tanh(2 u_0[idx-4] u_2[idx-4]) + tanh(2 u_1[idx-6] u_3[idx-6])`
       - `y_arch = A_0[idx] - A_1[idx] + A_2[idx] - A_3[idx]` with `gamma = 0.97` (`tau ≈ 33` steps).
    3. **`C3_untuned_stress` (`UNTUNED primary generalization`):** Heterogeneous spatial channels (`u_0, u_2` AR(2); `u_1, u_3` white);
       - `y_loc = tanh(2 u_0[idx-2] u_0[idx-4]) + tanh(2 u_2[idx-2] u_2[idx-4]) - tanh(2 u_1[idx-1] u_1[idx-3]) - tanh(2 u_3[idx-1] u_3[idx-3])`
       - `y_dist = tanh(2 u_0[idx-4] u_2[idx-4]) - tanh(2 u_1[idx-3] u_3[idx-3])`
       - `y_arch = A_0[idx] + A_2[idx] - A_1[idx] - A_3[idx]` with `gamma = 0.975` (`tau = 40` steps).
  - **Online shift benchmarks (`bench_idx = 3, 4`; predict-before-update `fixed_kalman` and firewalled `cont_nlms`; `T = 2000`, abrupt structural shift at `t = 1000`; each block `0..999` and `1000..1999` standardizes its three components separately on that block before `/ sqrt(3)`; equal-block metric `eq = 0.5 * R2(blk0) + 0.5 * R2(blk1)`):**
    4. **`O1_online_shift_white` (`cal Part B + primary`):** `4` independent white channels.
       - Block 0 (`t = 0..999`): same formulas as `C1` (`gamma = 0.96`).
       - Block 1 (`t = 1000..1999`): `y_loc` inverted (`-y_loc_C1`), `y_dist = tanh(2 u_0[idx-5] u_2[idx-5]) - tanh(2 u_1[idx-6] u_3[idx-6])`, `y_arch = A_0[idx] + A_1[idx] - A_2[idx] - A_3[idx]`.
    5. **`O2_online_shift_ar2` (`cal Part B + primary`):** `4` independent AR(2) channels.
       - Block 0 (`t = 0..999`): same formulas as `C2` (`gamma = 0.97`).
       - Block 1 (`t = 1000..1999`): `y_loc` inverted (`-y_loc_C2`), `y_dist = tanh(2 u_0[idx-6] u_2[idx-6]) - tanh(2 u_1[idx-4] u_3[idx-4])`, `y_arch = A_0[idx] + A_1[idx] - A_2[idx] - A_3[idx]`.

---

## 4. Calibration Protocol (`13101–13110` Only — Strictly Matched `82` Evals/Arm)

- **Shared grids:**
  - `G_GRID = [0.50, 0.75, 0.90, 0.98, 1.05, 1.25]` (`6` values)
  - `WS_GRID = [0.25, 0.50, 1.0]` (`3` values)
  - Arms 1–3 (`carrier_hierarchy`, `carrier_inverted`, `unseparated_mixed`): `a_fast in {0.5, 1.0}` × `a_arch in {0.02, 0.05}` → `6 × 3 × 2 × 2 = 72` evals.
  - Arms 4–6 (`single_local_tanh`, `single_global_tanh`, `single_global_linear`): `a in {0.10, 0.25, 0.50, 1.0}` → `6 × 3 × 4 = 72` evals.
  - Arm 7 (`single_slow_archive`): `a_arch in {0.01, 0.02, 0.05, 0.10}` → `6 × 3 × 4 = 72` evals.
- **Part A (Offline selection on `C1 + C2`):** Maximize mean `0.5 * (R2_C1 + R2_C2)` over `13101–13110` subject to feasibility `mean_clip_frac <= 0.01` (if no point is feasible, fall back to best unfiltered point and log `cal_feasible = false`). Freeze `(op*, g*)` per arm; log `g_edge`, `n_feasible_points`, `cal_clip_frac`.
- **Part B (Online readout selection on `O1 + O2` at frozen `(op*, g*)`):**
  - `Q_ONLINE = [1e-5, 1e-4, 1e-3, 1e-2, 1e-1]` (`5` evals, maximize mean `0.5 * (O1_eq + O2_eq)` under `fixed_kalman`, `P_0 = I`, `R = 1.0`). Log `q_edge`.
  - `MU_ONLINE = [0.05, 0.1, 0.3, 0.5, 1.0]` (`5` evals, maximize mean `0.5 * (O1_eq + O2_eq)` under `cont_nlms`, `eps = 1e-8`, for firewalled `G3`). Log `mu_edge`.

---

## 5. Statistical Aggregation & Inference (`n = 40` Paired Seeds `13201–13240`)

- **Per-seed aggregates:**
  - Offline primary aggregate: `R2_C1C2(s) = 0.5 * R2_C1(s) + 0.5 * R2_C2(s)` (exact `1/2` weight per benchmark; `40`-element vector).
  - Online primary aggregate: `R2_O1O2(s) = 0.5 * R2_O1_eq(s) + 0.5 * R2_O2_eq(s)` (exact `1/2` weight per benchmark; `40`-element vector).
  - Untuned generalization: `R2_C3(s)` (`40`-element vector).
- **Confidence intervals & p-values:** Seed-clustered paired Student `t_{39}` (`df = 39`, `ddof = 1`, `t_crit = 2.0226909200367604`) 95% CIs and exact closed-form two-sided `df = 39` p-values. Any directional superiority p-value entering `HB` is set to `1.0` whenever its point estimate is `<= 0.0`.

---

## 6. ONE Pre-Registered Primary Claim, Gates (`CS1–CS6` + `HB`) & Permanent Kill-Switch

**Primary claim (Paper 5 Carrier Division by Length Scale):** On `n = 40` fresh paired seeds `13201–13240` (`stream_base = 1510000`) at exact `1.000×` matched clocked MAC, `nnz(W) = 640`, `memory_floats`, `82`-eval calibration budget, and strict spatial input locality, **`carrier_hierarchy` solves the multi-scale spatial task AND beats all four single-carrier baselines AND beats both `carrier_inverted` and `unseparated_mixed` ONLY IF ALL 6 gates `CS1–CS6` AND top-level Holm-Bonferroni gate `HB` PASS (strict conjunction; zero falsifiers triggered)**:

- **`CS1` (Non-Degenerate Multi-Scale Solving Floor & Linearity Guard on `C1 + C2`):**
  **Triggers if:** `mean_s[R2_C1C2(s, carrier_hierarchy)] < 0.35` **OR** `CI_LB(R2_C1C2(carrier_hierarchy)) <= 0.30` **OR** `mean_clip_frac(C1+C2, carrier_hierarchy) > 0.01`.
- **`CS2` (Beats ALL Four Single-Carrier Baselines Offline on `C1 + C2`):**
  For each `b in {single_local_tanh, single_global_tanh, single_global_linear, single_slow_archive}`, define `Delta_b(s) = R2_C1C2(s, carrier_hierarchy) - R2_C1C2(s, b)`.
  **Triggers if**, for ANY `b`: `mean(Delta_b) < +0.03` **OR** `CI_LB(Delta_b) <= 0.0` **OR** the `n = 40` mean point estimate of `Delta_b` is `<= 0.0` on either `C1_multiscale_white` or `C2_multiscale_ar2`.
- **`CS3` (Length-Scale Assignment Specificity — Beats `carrier_inverted` Offline on `C1 + C2`):**
  Define `Delta_inv(s) = R2_C1C2(s, carrier_hierarchy) - R2_C1C2(s, carrier_inverted)`.
  **Triggers if:** `mean(Delta_inv) < +0.02` **OR** `CI_LB(Delta_inv) <= 0.0` **OR** the `n = 40` mean point estimate of `Delta_inv` is `<= 0.0` on either `C1` or `C2`.
- **`CS4` (Spatial Carrier Separation — Beats `unseparated_mixed` Offline on `C1 + C2`):**
  Define `Delta_unsep(s) = R2_C1C2(s, carrier_hierarchy) - R2_C1C2(s, unseparated_mixed)`.
  **Triggers if:** `mean(Delta_unsep) < +0.02` **OR** `CI_LB(Delta_unsep) <= 0.0` **OR** the `n = 40` mean point estimate of `Delta_unsep` is `<= 0.0` on either `C1` or `C2`.
- **`CS5` (Untuned Offline Generalization on `C3_untuned_stress`):**
  For each comparator `k` among the `6` other arms, define `Delta_C3_k(s) = R2_C3(s, carrier_hierarchy) - R2_C3(s, k)`.
  **Triggers if:** `mean_s[R2_C3(s, carrier_hierarchy)] < 0.30` **OR** `mean_clip_frac(C3, carrier_hierarchy) > 0.02` **OR** for ANY `b in {4 single-carrier baselines}`, `mean(Delta_C3_b) < +0.02` **OR** `CI_LB(Delta_C3_b) <= 0.0` **OR** for EITHER `c in {carrier_inverted, unseparated_mixed}`, `mean(Delta_C3_c) <= 0.0` (point estimate) **OR** `CI_LB(Delta_C3_c) <= 0.0`.
- **`CS6` (Online Prequential Transfer under Locked `1×` `fixed_kalman` on `O1 + O2`):**
  **Triggers if:** `mean_s[R2_O1O2(s, carrier_hierarchy)] < 0.20` **OR** `CI_LB(R2_O1O2(carrier_hierarchy)) <= 0.15` **OR** for ANY `b in {4 single-carrier baselines}`, `mean(R2_O1O2(hier) - R2_O1O2(b)) < +0.02` **OR** `CI_LB <= 0.0` **OR** for EITHER `c in {carrier_inverted, unseparated_mixed}`, `mean(R2_O1O2(hier) - R2_O1O2(c)) < -0.01` **OR** `CI_LB <= -0.01` (explicit non-inferiority vs the two structured controls online).
- **`HB` (Separate Top-Level Holm-Bonferroni Gate, `alpha = 0.05`):**
  Holm-Bonferroni step-down across the `5` directional superiority p-values (each set to `1.0` if its point estimate `<= 0.0`):
  - `p_CS2 = max_{b in 4 single-carrier baselines} p(Delta_b)`
  - `p_CS3 = p(Delta_inv)`
  - `p_CS4 = p(Delta_unsep)`
  - `p_CS5 = max_{k in all 6 comparators} p(Delta_C3_k)`
  - `p_CS6 = max_{b in 4 single-carrier baselines} p(Delta_O1O2_b)`
  ALL `5` adjusted p-values MUST satisfy `p_adj < 0.05`.

### Permanent Kill-Switch / No-Retune Closeout Rule
- **If PF-J21 FAILS any gate (`CS1–CS6` or `HB`):** the tested `4`-module `N = 80` carrier-division-by-length-scale primary claim is **FAILED and permanently closed for this tested carrier grid with NO retuning** of sub-bank ratios (`40/20/20`), edge budgets, `G_GRID`, `WS_GRID`, `a_fast`/`a_arch` grids, or `C1–C3`/`O1–O2` targets. Any surviving partial result (e.g., beating single-carrier baselines in `CS2` while failing `CS3`/`CS4` length-scale specificity) is reported strictly as a narrowed post-failure observation — NEVER as a primary pass. Firewalled `G1–G4` CANNOT rescue a failed primary.

---

## 7. Firewalled Diagnostics Only (`G1–G4` — CANNOT Rescue Failed Primary)

- **`G1` (Component-Wise Subtask Decomposition on `C1–C3`, saved to `results/g1_component_trials.csv`):**
  Fits separate offline ridge readouts (`λ = 1.0`) to each of the 3 standardized components `z(y_loc)`, `z(y_dist)`, and `z(y_arch)` individually across all 7 arms on `13201–13240`, exposing mechanistically which carrier carries local nonlinear, long-range cross-module, and slow archive accuracy.
- **`G2` (Offline Ridge & Feature-Scale Sensitivity on `C1 + C2`, saved to `results/g2_ridge_sensitivity_trials.csv`):**
  Evaluates `λ in {0.01, 0.1, 1.0, 10.0}` AND per-unit z-score standardized ridge (`λ = 1.0`, fit on train `[:900]` mean/std only — zero test leakage!) across all 7 arms at frozen `(op*, g*)`, verifying whether offline rankings depend on feature scale or ridge penalty.
- **`G3` (`cont_nlms` Online Pareto & Geometric Wiring-Length Proxy in `results/online_trials.csv` & `summary.json`):**
  Reports `cont_nlms` (`1,440` MAC) vs `fixed_kalman` (`14,160` MAC) across all 7 arms on `O1 + O2`, PLUS reports the purely geometric ring wiring-length proxies: `mean_edge_dist = mean_{(i,j) in W} d(m(i), m(j))` and `nl_edge_dist_sum = sum_{i in tanh, j in W_i} d(m(i), m(j))` (explicitly algorithmic graph-distance proxies only — NOT measured joules, hardware wiring, or photonics).
- **`G4` (Telemetry & Grid-Edge Disclosure in `calibration.json` & `summary.json`):**
  Logs `g_edge`, `q_edge`, `mu_edge`, `cal_feasible`, `n_feasible_points`, and per-sub-bank (`A`, `B`, `C`) `clip_frac` across all 7 arms.

---

## 8. Order of Execution & Protocol Deviation Rule (R2)

1. Wait for Jessica's explicit **yes** to commit and push **standalone `pf-j21-carrier-length-scale/PROTOCOL.md` only** to `main` (zero code, zero calibration/test seed runs). **STOP** for Dove's read-only pre-code audit.
2. **Hard governance gate:** Do **NOT** write code or touch any calibration/test seeds (`13101–13110` / `13201–13240`) until **BOTH** (a) Dove's formal pre-code **GO** has been received AND (b) Jessica gives her explicit **yes** after Dove's GO.
3. Implement `src/pf_j21.py` + `src/analyze.py`, verify seed-`13101` invariants (`nnz(W) == 640`, exact `k_in = 8`, `diag(W) == 0`, `rho(W) == 1.0`, exact spatial edge-distance constraints per arm, exact unit-variance component balance), run calibration (`13101–13110`) + single confirmatory sweep (`13201–13240`) once, and report results to Jessica first (no push until her explicit yes).
4. **Protocol deviation rule (R2):** Any deviation from this frozen `PROTOCOL.md` during governance, implementation, calibration, execution, or analysis MUST be logged explicitly in `results/run_info.json` (`"deviations"`) and `README.md` with its exact scope and reason, reported prominently alongside the results, and **can NEVER turn a failed primary into a pass**. If a blocking bug requires changing any frozen equation, arm, schedule, seed, or gate, execution MUST halt for a standalone pre-run protocol amendment and Dove re-audit.

---

## 9. Not Claimed

Physical chemistry, silicon electronics, photonics, germanium optoelectronic seams, measured hardware energy/joules (geometric wiring-length metrics in `G3` are graph-distance proxies only), consciousness, proof of Patterned Flow or Paper 5's physical carrier hierarchy, biological realism, reopening of PF-J14/PF-J17/PF-J18/PF-J19/PF-J20, or generalization beyond this toy simulated `4`-module `N = 80` spatial ring under 100% supervised error evaluation.
