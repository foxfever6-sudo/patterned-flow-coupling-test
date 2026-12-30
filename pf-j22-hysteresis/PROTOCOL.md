# PF-J22 Protocol: Coupling-Transition Hysteresis (Up-Sweep vs Down-Sweep Across the Edge of Stability on Toy Simulated `N = 80` Reservoirs)

**Status:** PRE-CODE PROTOCOL ONLY (v1) — **Pending Jessica explicit push yes → Dove read-only pre-code audit GO → Jessica explicit implement/run yes.** Zero code written, zero invariant/test seeds touched (`14101` / `14201–14240`).

**Motivation, Scientific Question & Scope Boundary:**
- Across `src/coupling_sweep.py`, `break-test`, PF-J5, and PF-J20, the Patterned Flow ledger documented an intermediate-coupling inverted-U / edge-of-stability transition in `tanh`, `linear_ssm`, and spiking LIF substrates using **static, zero-reset coupling sweeps** (`h(0) = 0` at every `g`). Whether that coupling transition is **reversible (continuous / second-order, echo-state)** or **path-dependent / hysteretic (first-order bistable lock-in)** when coupling gain `g` is swept continuously **up** across the edge of stability and back **down** without resetting state has never been tested in this repo.
- **PF-J22** tests **coupling-transition hysteresis** on toy simulated `N = 80` recurrent substrates (`nnz(W) = 640`, `diag(W) = 0`, `rho(W) = 1.0`, fixed `a = 0.50`, fixed `win_scale = 0.20`, exact `1.000×` matched substrate clocked MAC = `960`/step, `memory_floats = 800`, and `0` per-arm hyperparameter tuning) across a continuous unbroken `UP → DOWN` coupling loop (`G_GRID = [0.20 .. 3.00]`, `13` plateaus) compared against a paired **zero-reset static control** (`STATIC`) and its **chaotic-sensitivity twin** (`STATIC_PERT`).
- **Two structural confounds explicitly eliminated by construction:**
  1. **Transient critical slowing down vs persistent bistable hysteresis:** Every `UP → DOWN` sweep is run at three dwell durations spanning a `20×` range (`L_dwell in {50, 200, 1000}` settling steps per plateau before the `620`-step evaluation window). Transient rate-dependent lag near `g ≈ 1` decays sharply with `L_dwell`, whereas true first-order bistable hysteresis persists at `L_dwell = 1000`.
  2. **Chaotic ergodic noise vs true hysteresis:** In the super-critical regime (`g > 1`), two trajectories on the *same* chaotic attractor have nonzero finite-sample differences even with zero hysteresis. Subtracting the paired `STATIC_PERT` vs `STATIC` ergodic floor on the exact same evaluation drive `u_eval[k]` guarantees zero expected excess under single-attractor chaos.
  3. **Assay sensitivity (anti-vacuity positive control):** Arm 4 (`sigmoid_pos_sym`) is a mathematically verified first-order bistable Wilson-Cowan / excitatory positive control (analytic mean-field saddle-node folds `g_down = 1.366`, `g_up = 2.116`, strictly inside `[0.20, 3.00]`). Mandatory validity gate `HY0` verifies that the assay detects persistent hysteresis on `sigmoid_pos_sym` before any verdict on `tanh_asym` is interpreted.
- **Strictly does NOT reopen closed studies:** PF-J14 (`3×` decoupled Kalman & `25:1` asymmetric EWMA), PF-J17 (`H1–H5` `tanh` hybrid above-chord), PF-J18 (`S1–S3` single-reservoir `tanh` hybrid switching), PF-J19 (`R1–R3` specialist `R + P` freezing), PF-J20 (tested `N = 80` hard-reset LIF grid), and PF-J21 (tested zero-bias `4`-module carrier-division spatial ring) remain permanently closed.
- **Honest map/territory limit:** Tests synthetic scalar-driven `N = 80` discrete-time recurrent maps under MAC/step accounting — **NOT** physical phase-change materials, biological tissue, thermodynamic entropy production, measured joules, or consciousness. Patterned Flow remains a testable, unproven hypothesis.

---

## 1. Four Matched `N = 80` Substrates, Exact Wiring RNG & Unified Dynamics

All 4 arms share `N = 80`, `nnz(W) = 640`, `diag(W) = 0`, `rho(W) = 1.0`, identical leak rate `a = 0.50`, identical input scale `win_scale = 0.20`, identical input vector `w_in`, identical perturbation direction `v_pert`, exact `1.000×` substrate clocked MAC (`960`/step), exact `1.000×` `memory_floats` (`800`), and `0` per-arm hyperparameter tuning.

### Exact Deterministic Per-Seed Matrix & Vector RNG Specification
For every seed `s` (verification seed `14101`; confirmatory test seeds `14201–14240`), initialize four independent NumPy `default_rng` streams from `STREAM_BASE = 1610000` (zero cross-arm RNG order coupling):

1. **Shared input vector `w_in` (`R^80`):**
   `rng_in = np.random.default_rng(1610000 + s * 37 + 1)`
   `w_in = rng_in.standard_normal(80)` (shared identically across all 4 arms).
2. **Shared unit perturbation vector `v_pert` (`R^80`, for `STATIC_PERT`):**
   `rng_p = np.random.default_rng(1610000 + s * 37 + 2)`
   Execute `while True:` continuing from `rng_p`: draw `v = rng_p.standard_normal(80)`; if `norm = float(np.linalg.norm(v)) >= 1e-12`, set `v_pert = v / norm` and `break`. Shared identically across all 4 arms.
3. **Asymmetric directed sparse matrix `W_asym` (shared identically by Arms 1 & 2):**
   `rng_a = np.random.default_rng(1610000 + s * 37 + 3)`
   Execute `while True:` continuing from `rng_a`:
   - Allocate `W = np.zeros((80, 80), dtype=float)`.
   - For `i` in strictly ascending order `0, 1, ..., 79`:
     - Candidate pool `pool = [j for j in range(80) if j != i]` (sorted ascending, length `79`).
     - First draw `src = rng_a.choice(pool, size=8, replace=False)`.
     - Immediately draw `vals = rng_a.standard_normal(8)`.
     - Assign `W[i, src] = vals`.
   - Compute `rho = float(np.max(np.abs(np.linalg.eigvals(W))))`. If `rho >= 1e-8`, set `W_asym = W / rho` and `break`.
4. **Symmetric undirected sparse matrices `W_sym` (Arm 3) & `W_pos_sym` (Arm 4):**
   `rng_s = np.random.default_rng(1610000 + s * 37 + 4)`
   Define the deterministic lexicographically sorted list `PAIRS` of all `80 * 79 // 2 = 3,160` upper-triangular index pairs `(i, j)` with `0 <= i < j < 80`.
   Execute `while True:` continuing from `rng_s`:
   - First draw `e_idx = rng_s.choice(3160, size=320, replace=False)`.
   - Immediately draw `vals = rng_s.standard_normal(320)`.
   - Construct `W_s = np.zeros((80, 80), dtype=float)` and `W_p = np.zeros((80, 80), dtype=float)`.
   - For `m` in `0..319`, let `(i, j) = PAIRS[e_idx[m]]`:
     - `W_s[i, j] = W_s[j, i] = vals[m]`
     - `W_p[i, j] = W_p[j, i] = abs(vals[m])`
   - Compute `rho_s = float(np.max(np.abs(np.linalg.eigvalsh(W_s))))` and `rho_p = float(np.max(np.abs(np.linalg.eigvalsh(W_p))))`.
   - If `rho_s >= 1e-8` and `rho_p >= 1e-8`, set `W_sym = W_s / rho_s`, `W_pos_sym = W_p / rho_p`, and `break`.

### Four Arms
1. **`tanh_asym` (PRIMARY — Canonical Patterned Flow Asymmetric Sparse `tanh` Reservoir):**
   - Matrix `W_asym`, activation `f(x) = tanh(x)` (max slope `1.0`).
2. **`linear_ssm` (Second Canonical Patterned Flow Substrate — Piecewise-Linear Comparator):**
   - Identical matrix `W_asym`, activation `f(x) = clip(x, -10.0, 10.0)` (strictly linear on `[-10, 10]` with slope `1.0`, hard-clipped outside). `clip_frac` counts the fraction of `(t, i)` steps where `|pre_i[t]| > 10.0`, evaluated **before** clipping (`0.0` for bounded `tanh` / `sigmoid` arms).
3. **`tanh_sym` (Symmetric Zero-Bias `tanh` Comparator — Spin-Glass / Real-Spectrum Control):**
   - Matrix `W_sym` (`W_sym == W_sym^T`, real spectrum, `nnz = 640`, `rho = 1.0`), activation `f(x) = tanh(x)`. Tests whether symmetric coupling alone induces persistent hysteresis in zero-bias `tanh` (with `a = 0.50` suppressing spurious synchronous period-2 ringing across `[0.20, 3.00)`).
4. **`sigmoid_pos_sym` (MANDATORY POSITIVE CONTROL — First-Order Bistable Wilson-Cowan / Excitatory Substrate):**
   - Matrix `W_pos_sym` (`W_pos_sym == W_pos_sym^T >= 0`, `nnz = 640`, Perron eigenvalue `lambda_max = +1.0`), shifted unit-slope excitatory activation:
     `f(x) = 0.5 * (1.0 + tanh(2.0 * (x - 0.75)))`
   - Maximum derivative `max_x f'(x) = 1.000` (matching `tanh'(0) = 1.0` and `clip'(0) = 1.0`), range `(0, 1)`. Under exact mean-field fixed points `h* = f(g h*)`, the lower and upper saddle-node folds sit at `g_down = 1.366` (`h* = 0.759`) and `g_up = 2.116` (`h* = 0.137`), placing a bistable window of width `0.750` strictly inside `G_GRID = [0.20 .. 3.00]`.

### Unified State Update Equation (IDENTICAL Across All 4 Arms)
At step `t` with active coupling gain `g` and scalar input `u[t]`:
```
pre[t] = g * (W @ h[t-1]) + 0.20 * w_in * u[t]
h[t]   = 0.50 * h[t-1] + 0.50 * f(pre[t])
```
- **Compute accounting:** `640` (`W @ h`) + `80` (`g *`) + `80` (`0.20 * w_in * u[t]`) + `160` (leaky blend) = **`960` clocked substrate MAC/step** (`1.000×` across all 4 arms; note `sigmoid_pos_sym`'s scalar activation `f(x)` includes 2 internal scalar affine ops per unit if counted outside activation lookup).
- **Memory accounting:** `640` (`W`) + `80` (`w_in`) + `80` (`h`) = **`800` floats** (`1.000×` across all 4 arms).
- **Calibration budget:** **`0` evaluations** across all 4 arms (all operating constants frozen by protocol).

---

## 2. Coupling Grid, Dwell Schedule & Paired Sweep Protocol

- **Coupling grid (`K = 13` strictly ascending plateaus, span `g_12 - g_0 = 2.80`):**
  `G_GRID = [0.20, 0.50, 0.75, 0.90, 0.95, 1.00, 1.05, 1.15, 1.35, 1.60, 1.90, 2.30, 3.00]`
  - Sub-critical band (`k = 0..2`): `0.20, 0.50, 0.75`
  - Edge-of-stability band (`k = 3..6`): `0.90, 0.95, 1.00, 1.05`
  - Super-critical band (`k = 7..12`): `1.15, 1.35, 1.60, 1.90, 2.30, 3.00` (with `k = 9, 10`, i.e., `g in {1.60, 1.90}`, lying inside `sigmoid_pos_sym`'s analytic bistable window `(1.366, 2.116)`, and `g_12 = 3.00` sitting `+0.884` above `g_up = 2.116`).
- **Dwell schedule (`20×` settling range):** `L_DWELL_GRID = [50, 200, 1000]`.
- **Evaluation window per plateau:** `L_EVAL = 620` steps (`t_local = 0..619`):
  - `t_local = 0..19` (`20` steps): causal lag-prefix buffer (driven continuously at `g_k`, never reset; ensures all target lags `<= 10` depend strictly on `u_eval[k]` with zero boundary discontinuity; effective settling before first scored sample is `L_eff = L_dwell + 20 in {70, 220, 1020}`).
  - `t_local = 20..619` (`600` scored steps): used for ALL dynamical hysteresis observables (`M_B`, `D_traj`, `D_chaos`) and split strictly causally for the within-plateau memoryless ridge readout:
    - Train: `t_local = 20..319` (`300` steps),
    - Gap: `t_local = 320..369` (`50` steps),
    - Test: `t_local = 370..619` (`250` steps).
- **Exact Three-Branch Execution per `(arm, bench, seed)`:**
  1. **Zero-Reset Static Control (`STATIC`) & Chaos Twin (`STATIC_PERT`):** Independent of `L_dwell` (run once per `(arm, bench, seed)`). For each `k = 0..12`:
     - Initialize `h_st = np.zeros(80)` and `h_pt = 1e-6 * v_pert`.
     - Run `200` washout steps at `g = G_GRID[k]` on `u_static_wash[k]`.
     - Immediately continue (no reset) for `620` evaluation steps at `g = G_GRID[k]` on `u_eval[k]`, recording `H_STATIC[k]` and `H_PERT[k]` (`600 × 80`, `t_local = 20..619`).
  2. **Unbroken Continuous `UP → DOWN` Loop (for each `L_dwell in {50, 200, 1000}`):**
     - Initialize `h = np.zeros(80)` **ONCE** at the start of the loop.
     - Run `200` initial washout steps at `g = G_GRID[0] = 0.20` on `u_wash_init`.
     - **`UP` leg (`k = 0, 1, ..., 12`, strictly continuous, ZERO state reset):**
       At each `k`, hold `g = G_GRID[k]`, run `L_dwell` settling steps on `u_dwell_up[k][1000 - L_dwell : 1000]`, immediately followed by `620` steps on `u_eval[k]`, recording `H_UP[k]` (`600 × 80`, `t_local = 20..619`).
     - **`DOWN` leg (`k = 12, 11, ..., 0`, continuing IMMEDIATELY from the final state of `UP` `k = 12` with ZERO state reset):**
       At each `k`, hold `g = G_GRID[k]`, run `L_dwell` settling steps on `u_dwell_down[k][1000 - L_dwell : 1000]`, immediately followed by `620` steps on the **EXACT SAME `u_eval[k]`**, recording `H_DOWN[k]` (`600 × 80`, `t_local = 20..619`).

---

## 3. Benchmarks (`H_lin`, `H_nl`), Exact Stream RNG Order & Odd-Parity Guarantee

- **Seed & stream firewall (strictly disjoint from PF-J1..PF-J21):**
  - Verification / invariant-only seed: `14101` (used strictly to verify structural matrix & stream invariants; NEVER used to tune any parameter or threshold).
  - Confirmatory test seeds: `14201–14240` (`n = 40` fresh paired seeds, run once).
  - Fresh stream base: `STREAM_BASE = 1610000`. For `bench_idx in {0, 1}`, initialize `rng_stream = np.random.default_rng(1610000 + seed * 37 + 100 + bench_idx * 131)` (all PF-J22 RNG IDs lie in `2,131,738 .. 2,137,111`, strictly clear of PF-J21's top `2,000,404`).
- **Exact stream generator & draw order inside `rng_stream`:**
  Define `gen_series(rng, length, is_ar1)`:
  - If `not is_ar1`: return `rng.standard_normal(length)`.
  - If `is_ar1`: draw `e = rng.standard_normal(length + 50)`; set `x = np.empty(length + 50)`, `x[0] = e[0]`, for `t = 1..length+49`: `x[t] = 0.6 * x[t-1] + 0.8 * e[t]`; return `x[50:]` (exact stationary marginal `N(0, 1)` since `0.8^2 / (1 - 0.6^2) = 1.000`, zero post-hoc rescaling).
  Draw strictly in this exact order:
  1. `u_wash_init = gen_series(rng_stream, 200, is_ar1)`
  2. For `k = 0..12` ascending: `u_eval[k] = gen_series(rng_stream, 620, is_ar1)`
  3. For `k = 0..12` ascending: `u_dwell_up[k] = gen_series(rng_stream, 1000, is_ar1)`
  4. For `k = 0..12` ascending: `u_dwell_down[k] = gen_series(rng_stream, 1000, is_ar1)`
  5. For `k = 0..12` ascending: `u_static_wash[k] = gen_series(rng_stream, 200, is_ar1)`
- **Two Parity-Safe Benchmarks (strictly odd-parity targets, fully learnable by zero-bias `tanh` AND shifted `sigmoid` — avoiding PF-J21's even-target parity collapse):**
  For each plateau `k` and `idx = np.arange(20, 620)` (`600` scored steps, all lags `<= 10 < 20`), standardize `y_raw` over `idx` via `z(v) = (v - np.mean(v)) / max(float(np.std(v, ddof=0)), 1e-12)`:
  1. **`H_lin` (`bench_idx = 0`, white Gaussian input `is_ar1 = False`):**
     `y_raw = 0.50 * u[idx - 3] + 0.35 * u[idx - 6] - 0.25 * u[idx - 10]`, `y_eval[k] = z(y_raw)`.
  2. **`H_nl` (`bench_idx = 1`, stationary AR(1) input `is_ar1 = True`):**
     `y_raw = 0.60 * u[idx - 4] + 0.40 * tanh(2.0 * u[idx - 2] * u[idx - 4] * u[idx - 7])`, `y_eval[k] = z(y_raw)`.
     *(Parity check: `tanh(2 (-u_a)(-u_b)(-u_c)) = -tanh(2 u_a u_b u_c)` — strictly odd!)*

---

## 4. Exact Observables, Memoryless Within-Plateau Readout & Loop Integrals

For each `(arm, bench, seed, L_dwell)` and each plateau `k = 0..12`, using the `600 × 80` recorded state matrices `H_UP[k]`, `H_DOWN[k]`, `H_STATIC[k]`, `H_PERT[k]` (`t_local = 20..619`):

1. **Plateau RMS state norm (`B in {UP, DOWN, STATIC, PERT}`):**
   `M_B(k) = float(np.sqrt(np.mean(H_B[k] ** 2)))`
   - Signed activity gap: `Delta_norm(k) = M_DOWN(k) - M_UP(k)`
   - Chaotic noise floor: `N_norm(k) = abs(M_PERT(k) - M_STATIC(k))`
2. **Paired trajectory divergence (catches even same-norm multistability):**
   - `D_traj(k) = float(np.sqrt(np.mean((H_DOWN[k] - H_UP[k]) ** 2)))`
   - `D_chaos(k) = float(np.sqrt(np.mean((H_PERT[k] - H_STATIC[k]) ** 2)))`
3. **Memoryless within-plateau offline ridge `R²` (`B in {UP, DOWN, STATIC, PERT}`):**
   - Split `H_B[k]` (rows `0..599` corresponding to `t_local = 20..619`) into `H_tr = H_B[k][:300]`, `H_te = H_B[k][350:]` (`50`-step gap `300..349`), and `y_tr = y_eval[k][:300]`, `y_te = y_eval[k][350:]`.
   - Center states strictly using the **train-window mean** (zero test leakage; removes DC offset cleanly for `sigmoid_pos_sym` without adding an extra readout parameter):
     `mu_tr = np.mean(H_tr, axis=0, keepdims=True)`, `X_tr = H_tr - mu_tr`, `X_te = H_te - mu_tr`.
   - Fit no-intercept ridge (`lam = 1.0`):
     `w = np.linalg.solve(X_tr.T @ X_tr + 1.0 * np.eye(80), X_tr.T @ y_tr)`, `yhat = X_te @ w`,
     `R2_B(k) = 1.0 - mean((y_te - yhat)^2) / max(mean((y_te - mean(y_te))^2), 1e-12)`.
   - Task loop gap & chaotic floor: `Delta_R2(k) = R2_DOWN(k) - R2_UP(k)`, `N_R2(k) = abs(R2_PERT(k) - R2_STATIC(k))`.
4. **Coupling-Weighted Trapezoidal Loop Integrals (`trapz_norm(v)`):**
   For any `13`-element plateau vector `v[0..12]`, define its normalized trapezoidal integral over `G_GRID`:
   `I(v) = (1.0 / (G_GRID[12] - G_GRID[0])) * sum_{k=0}^{11} 0.5 * (v[k] + v[k+1]) * (G_GRID[k+1] - G_GRID[k])`
   Compute for each `(arm, bench, seed, L_dwell)`:
   - `A_norm = I(|Delta_norm|)`, `A_norm_null = I(N_norm)`, **`E_norm = A_norm - A_norm_null`** (excess unsigned activity loop above chaotic floor)
   - **`S_norm = I(Delta_norm)`** (signed activity loop; `> 0` when `DOWN` stays higher-activity than `UP`)
   - `A_Dtraj = I(D_traj)`, `A_Dchaos = I(D_chaos)`, **`E_traj = A_Dtraj - A_Dchaos`** (excess trajectory separation beyond chaos)
   - `A_R2 = I(|Delta_R2|)`, `A_R2_null = I(N_R2)`, **`E_R2 = A_R2 - A_R2_null`** (excess task-`R²` loop above chaotic floor)

---

## 5. Statistical Aggregation & Inference (`n = 40` Paired Seeds `14201–14240`)

- **Exact per-seed primary aggregate (`40`-element vector):** For every metric `X in {E_norm, S_norm, E_traj, E_R2}` at dwell `L`:
  `X_agg(s, L) = 0.5 * X(s, H_lin, L) + 0.5 * X(s, H_nl, L)` (exact equal `1/2` weighting per seed across the two benchmarks).
- **Confidence intervals & p-values:** Seed-clustered paired Student `t_{39}` (`df = 39`, `ddof = 1`, `t_crit = 2.0226909200367604`) 95% CIs and exact closed-form odd-df (`df = 39`) two-sided p-values. Every directional p-value entering `HB` is set to `1.0` whenever its `40`-seed mean point estimate is `<= 0.0`.

---

## 6. ONE Pre-Registered Primary Claim, Mandatory Validity Gate (`HY0`), Gates (`HY1–HY5` + `HB`) & Permanent Kill-Switch

### Mandatory Positive-Control Assay Validity Gate (`HY0` on `sigmoid_pos_sym`)
Before any primary verdict (pass OR reversibility closeout) is interpreted, the assay MUST validate positive detection power on the first-order bistable positive control **`sigmoid_pos_sym`** across `14201–14240`:
- **`HY0` PASSES ONLY IF ALL 4 clauses hold on `sigmoid_pos_sym` (`0.5 * H_lin + 0.5 * H_nl`):**
  1. `mean(S_norm_agg(L=1000)) >= +0.05` AND `CI_LB > 0.0`,
  2. `mean(E_norm_agg(L=1000)) >= +0.05` AND `CI_LB > 0.0`,
  3. `mean(E_traj_agg(L=1000)) >= +0.05` AND `CI_LB > 0.0`,
  4. `mean(E_norm_agg(L=1000)) >= 0.60 * mean(E_norm_agg(L=50))` (at least `60%` loop persistence across `20×` dwell, allowing for fold-edge critical slowing down at `L = 50` while still exceeding `HY4`'s `50%` bar).
- **If `HY0` FAILS:** PF-J22 is declared **ASSAY INVALID / INCONCLUSIVE** — neither hysteresis nor reversibility may be claimed!

### Primary Claim & Gates (`HY1–HY5` + `HB` on `tanh_asym`)
**Primary claim (Persistent Coupling-Transition Hysteresis in Canonical `tanh_asym`):** On `n = 40` fresh paired seeds `14201–14240` (`stream_base = 1610000`, `N = 80`, `nnz = 640`, `rho = 1.0`, `a = 0.50`, `win_scale = 0.20`, `G_GRID = [0.20 .. 3.00]`), **`tanh_asym` exhibits persistent (non-transient) coupling-transition hysteresis across the edge of stability ONLY IF `HY0` (assay validity) AND ALL 5 primary gates `HY1–HY5` AND top-level Holm-Bonferroni gate `HB` PASS (strict conjunction; zero falsifiers triggered)**:

- **`HY1` (Persistent Excess Macroscopic Activity Loop at Long Dwell `L = 1000`):**
  **Triggers if:** `mean(E_norm_agg(L=1000)) < +0.015` **OR** `CI_LB(E_norm_agg(L=1000)) <= 0.0` **OR** either per-benchmark mean point estimate (`H_lin` or `H_nl`) is `<= 0.0`.
- **`HY2` (Persistent Excess Trajectory Separation Beyond Chaos at `L = 1000`):**
  **Triggers if:** `mean(E_traj_agg(L=1000)) < +0.020` **OR** `CI_LB(E_traj_agg(L=1000)) <= 0.0` **OR** either per-benchmark mean point estimate (`H_lin` or `H_nl`) is `<= 0.0`.
- **`HY3` (Persistent Excess Functional Task-`R²` Loop at `L = 1000`):**
  **Triggers if:** `mean(E_R2_agg(L=1000)) < +0.015` **OR** `CI_LB(E_R2_agg(L=1000)) <= 0.0` **OR** either per-benchmark mean point estimate (`H_lin` or `H_nl`) is `<= 0.0`.
- **`HY4` (Persistence Against `20×` Dwell Increase — Separates Static Hysteresis from Transient Critical Slowing Down):**
  Define per-seed persistence residual `P_persist(s) = E_norm_agg(s, L=1000) - 0.50 * E_norm_agg(s, L=50)`.
  **Triggers if:** `mean(E_norm_agg(L=50)) < +0.015` **OR** `CI_LB(E_norm_agg(L=50)) <= 0.0` **OR** `mean(P_persist) <= 0.0` **OR** `CI_LB(P_persist) <= 0.0`.
- **`HY5` (Directional High-to-Low Activity Lock-In at `L = 1000`):**
  **Triggers if:** `mean(S_norm_agg(L=1000)) < +0.015` **OR** `CI_LB(S_norm_agg(L=1000)) <= 0.0` **OR** either per-benchmark mean point estimate (`H_lin` or `H_nl`) is `<= 0.0`.
- **`HB` (Separate Top-Level Holm-Bonferroni Gate, `alpha = 0.05`):**
  Holm-Bonferroni step-down across the `5` directional `tanh_asym` p-values (each set to `1.0` if its `40`-seed mean point estimate `<= 0.0`):
  - `p_HY1 = p(E_norm_agg(L=1000))`
  - `p_HY2 = p(E_traj_agg(L=1000))`
  - `p_HY3 = p(E_R2_agg(L=1000))`
  - `p_HY4 = p(P_persist)`
  - `p_HY5 = p(S_norm_agg(L=1000))`
  ALL `5` adjusted p-values MUST satisfy `p_adj < 0.05`.

### Permanent Kill-Switch / Interpretation Rule
- **If `HY0` PASSES and ANY of `HY1–HY5` or `HB` FAILS:** Persistent coupling-transition hysteresis in canonical `tanh_asym` is **FALSIFIED and permanently closed for this tested `N = 80` grid with NO retuning** of `G_GRID`, `L_dwell`, `a`, `win_scale`, or targets. The coupling transition in `tanh_asym` is recorded as **reversible / non-hysteretic** within this grid (with any short-dwell `L = 50` lag that decays by `L = 1000` reported explicitly as transient critical slowing down, never as a primary pass). Firewalled `D1–D4` CANNOT rescue a failed primary.
- **If `HY0` FAILS:** The run is recorded as **ASSAY INVALID**, no claim is made on `tanh_asym`, and no retuning may occur without a new standalone protocol and fresh disjoint seeds (`>= 15101`).

---

## 7. Firewalled Diagnostics Only (`D1–D4` — CANNOT Rescue Failed Primary)

- **`D1` (Full 4-Arm × 13-Plateau Hysteresis Profiles, saved to `results/plateau_trials.csv` & `summary.json`):**
  Evaluates all `HY1–HY5` loop metrics on `linear_ssm`, `tanh_sym`, and `sigmoid_pos_sym` alongside `tanh_asym`, plus per-plateau `(M_UP, M_DOWN, M_STATIC, M_PERT, D_traj, D_chaos, R2_UP, R2_DOWN, R2_STATIC, R2_PERT, clip_frac)` across all `13` values of `G_GRID` and all `3` dwell lengths (`50, 200, 1000`).
- **`D2` (Leak-Rate `a = 1.0` & Input-Drive Sensitivity `win_scale in {0.05, 0.50}`, saved to `results/d2_sensitivity_trials.csv`):**
  Runs the `L_dwell in {50, 1000}` sweep on `H_lin` across all 4 arms at `(a = 1.0, win_scale = 0.20)`, `(a = 0.50, win_scale = 0.05)`, and `(a = 0.50, win_scale = 0.50)` to quantify how leak rate and drive amplitude shift transient lag vs bistability.
- **`D3` (Band-Resolved Critical Slowing Down Decay Ratios in `summary.json`):**
  Reports mean `|Delta_norm|`, `E_norm`, and `D_traj - D_chaos` decay ratios (`L=200/L=50` and `L=1000/L=50`) separately across the sub-critical (`0.20..0.75`), edge-of-stability (`0.90..1.05`), and super-critical (`1.15..3.00`) bands for all 4 arms.
- **`D4` (Online Readout-Coupled Loop Separation on `H_lin`, saved to `results/d4_online_readout_trials.csv`):**
  Runs locked `1×` `fixed_kalman` (`q = 1e-3`, initialized once with `w = zeros(80)`, `P = eye(80)`, `m = zeros(80)` at the start of the `L_dwell = 200` `UP → DOWN` loop on `H_lin`; causal EWMA `m[t] = 0.99*m[t-1] + 0.01*h[t]`, `x[t] = h[t] - m[t]` updated at every step, and predict-before-update Kalman `yhat = x @ w; e = y - yhat; P[diag] += q; Px = P @ x; gain = Px / (1.0 + x @ Px); w += gain * e; P -= outer(gain, Px)` executed strictly on the `600` scored steps `t_local = 20..619` of each plateau, carrying `(w, P)` unbroken across `UP` `k=0..12` and `DOWN` `k=12..0`), comparing its prequential `R²` loop (`t_local = 20..619`) against memoryless within-plateau ridge across all 4 arms to separate **readout-weight path dependence** from **substrate state hysteresis**.

---

## 8. Order of Execution & Protocol Deviation Rule (R2)

1. Wait for Jessica's explicit **yes** to commit and push **standalone `pf-j22-hysteresis/PROTOCOL.md` only** to `main` (zero code, zero seed runs). **STOP** for Dove's read-only pre-code audit.
2. **Hard governance gate:** Do **NOT** write code or touch any seed (`14101` / `14201–14240`) until **BOTH** (a) Dove's formal pre-code **GO** has been received AND (b) Jessica gives her explicit **yes** after Dove's GO.
3. Implement `src/pf_j22.py` + `src/analyze.py`, verify seed-`14101` structural invariants (`nnz(W) == 640`, `diag(W) == 0`, `rho(W) == 1.0`, exact `W_sym == W_sym^T`, `W_pos_sym >= 0`, `lambda_max(W_pos_sym) == 1.0`, exact `H_nl` odd parity, zero NaN/Inf), run the single confirmatory sweep (`14201–14240`) once, and report results to Jessica first (no push until her explicit yes).
4. **Protocol deviation rule (R2):** Any deviation from this frozen `PROTOCOL.md` during governance, implementation, execution, or analysis MUST be logged explicitly in `results/run_info.json` (`"deviations"`) and `README.md` with its exact scope and reason, reported prominently alongside the results, and **can NEVER turn a failed primary or failed `HY0` validity gate into a pass**. If a blocking bug requires changing any frozen equation, arm, grid, seed, or gate, execution MUST halt for a standalone pre-run protocol amendment and Dove re-audit.

---

## 9. Not Claimed

Physical phase transitions, thermodynamic hysteresis / Landauer dissipation, measured hardware joules, memristive / ferroelectric / biological hysteresis, reopening of PF-J14 (`3×` decoupled Kalman / `25:1` asymmetric EWMA) or PF-J17/J18/J19/J20/J21, proof of Patterned Flow, consciousness, or generalization beyond this toy simulated `N = 80` discrete-time coupling sweep (`a = 0.50`, `win_scale = 0.20`, `G_GRID = [0.20 .. 3.00]`, `L_dwell in {50, 200, 1000}`).
