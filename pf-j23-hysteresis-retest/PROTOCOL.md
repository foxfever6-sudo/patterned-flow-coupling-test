# PF-J23 Protocol: Coupling-Transition Hysteresis Retest (Dense Non-Aliased Grid, Low-Drive Positive Control & `O(1)` Same-Basin Chaotic Null on Toy Simulated `N = 80` Reservoirs)

**Status:** PRE-CODE PROTOCOL AMENDMENT (v2 — resolving Dove `b2a3c3d` NO-GO blocker `B1` + non-blocking items `R1`, `R3`) — **Pending Jessica explicit amendment push yes → Dove read-only pre-code re-audit GO → Jessica explicit implement/run yes.** Zero code written, zero invariant/test seeds touched (`15101` / `15201–15240`).

**Motivation, Relation to PF-J22 & Scope Boundary:**
- In PF-J22 (`9bac259` → `5f302b7`, Dove audit **CONFIRMED**), the coupling-transition hysteresis assay returned **`ASSAY INVALID (HY0 FAILED)`** (`kill_switch_executed: false`; neither hysteresis nor reversibility claimed; nothing concluded on `tanh_asym`). Per `pf-j22-hysteresis/PROTOCOL.md:217`, no retuning was performed on PF-J22 seeds (`14201–14240`).
- PF-J22 and Dove's audit exposed **two specific methodological flaws** in PF-J22's assay design:
  1. **Positive-control grid aliasing & stochastic fold-smearing (`HY0` failure):** PF-J22 placed only `2` coupling plateaus (`1.60`, `1.90`) inside `sigmoid_pos_sym`'s mean-field bistable window `(1.366, 2.116)`, and `win_scale = 0.20` input noise nucleated the upper jump before `1.90`, leaving only `1` grid point (`1.60`) in the loop (`+0.02448 < +0.05`).
  2. **Weak-chaos & `±h`/phase-twin under-decorrelation of the `1e-6` static twin (`B2` diagnostic):** Starting `STATIC_PERT` only `1e-6` from `STATIC` left it under-decorrelated after `1,000` washout steps in weak-chaos (`lambda < ~0.014 / step`) and symmetric `±h`/phase-degenerate super-critical regimes (`g = 1.15..1.90`).
- **PF-J23** is a **brand-new standalone pre-registered test** on fresh disjoint seeds (`15101` invariant / `15201–15240` test, `STREAM_BASE = 1710000`) that fixes both methodological flaws by construction:
  1. **Dense, non-aliased `K = 19` coupling grid** (`7` plateaus spanning `(1.366, 2.116)`: `1.45, 1.55, 1.65, 1.75, 1.85, 1.95, 2.10`) at cleaner low drive **`win_scale = 0.05`** (`a = 0.50`, scaled ridge `lam = 0.05`), preserving a wide, tall, un-aliased bistable loop on `sigmoid_pos_sym`.
  2. **Matched-dwell `O(1)` same-basin pre-washout chaotic null (`STATIC_A` vs `STATIC_B`):** At every plateau `k` and every dwell `L_dwell in {50, 200, 1000}`, `STATIC_A` and `STATIC_B` both initialize from `h = 0` (same low basin), run `200` **independent** pre-washout steps (`u_pre_A[k]` vs `u_pre_B[k]`) at `g_k`, and then run the **exact same `(L_dwell + 620)`-step shared sequence (`u_dwell[k][1000 - L_dwell : 1000] + u_eval[k]`)** as `UP` and `DOWN`. This:
     - enters the shared dwell **`O(1)` apart on the same `g_k` attractor** (eliminating both the `lambda < 0.014` weak-chaos blind spot and `±h`/phase-twin false positives),
     - keeps both `STATIC_A` and `STATIC_B` strictly inside the low basin of `sigmoid_pos_sym` under weak drive `win_scale = 0.05`, and
     - matches `STATIC` washout length identically to `UP` and `DOWN` at all three `L_dwell in {50, 200, 1000}` (resolving Dove's `9bac259` non-blocking washout-length note).
  3. **Record-hygiene fixes from Dove's `5f302b7` audit:** `D_null_init` is recorded strictly **pre-evaluation** (immediately after the last step of `u_dwell[k]`, before step `t_local = 0` of `u_eval[k]`), and `summary.json` MUST emit `gates_passed: null` whenever `HY0` fails.
- **Explicit data-informed design disclosure (`B1`):** The choice of `win_scale = 0.05` (applied uniformly across all four arms, including primary `tanh_asym`) was explicitly informed by PF-J22's firewalled sensitivity diagnostic `D2` (`5f302b7:pf-j22-hysteresis/results/d2_sensitivity_trials.csv`, evaluated on PF-J22's separate seeds `14201–14240`, `H_lin`, `L_dwell = 1000`), where `sigmoid_pos_sym` scored `E_norm = +0.12030` (`93.5%` persistence vs `L = 50`) and `tanh_asym` scored `E_norm = +0.00259` (`S_norm = +0.00061`). PF-J23 tests this design prospectively on strictly fresh disjoint seeds (`15101` / `15201–15240`, `STREAM_BASE = 1710000`) without pooling with, reinterpreting, or rescuing PF-J22, and **all PF-J23 conclusions are strictly scoped to this `win_scale = 0.05` low-drive operating point** (with firewalled `D2` probing sensitivity at `win_scale in {0.10, 0.20}`).
- **Strictly does NOT reopen closed studies:** PF-J14 (`3×` decoupled Kalman & `25:1` asymmetric EWMA), PF-J17, PF-J18, PF-J19, PF-J20, and PF-J21 remain permanently closed; PF-J22 (`5f302b7`) remains untouched and closed as `ASSAY INVALID / INCONCLUSIVE`.
- **Honest map/territory limit:** Tests synthetic scalar-driven `N = 80` discrete-time recurrent maps under MAC/step accounting — **NOT** physical phase-change materials, biological tissue, thermodynamic entropy production, measured joules, or consciousness. Patterned Flow remains a testable, unproven hypothesis.

---

## 1. Four Matched `N = 80` Substrates, Exact Wiring RNG & Unified Dynamics

All 4 arms share `N = 80`, `nnz(W) = 640`, `diag(W) = 0`, `rho(W) = 1.0`, identical leak rate `a = 0.50`, identical input scale `win_scale = 0.05`, identical input vector `w_in`, exact `1.000×` substrate clocked MAC (`960`/step), exact `1.000×` `memory_floats` (`800`), and `0` per-arm hyperparameter tuning.

### Exact Deterministic Per-Seed Matrix & Vector RNG Specification
For every seed `s` (verification seed `15101`; confirmatory test seeds `15201–15240`), initialize three independent NumPy `default_rng` streams from `STREAM_BASE = 1710000` (zero cross-arm RNG order coupling):

1. **Shared input vector `w_in` (`R^80`):**
   `rng_in = np.random.default_rng(1710000 + s * 37 + 1)`
   `w_in = rng_in.standard_normal(80)` (shared identically across all 4 arms).
2. **Asymmetric directed sparse matrix `W_asym` (shared identically by Arms 1 & 2):**
   `rng_a = np.random.default_rng(1710000 + s * 37 + 2)`
   Execute `while True:` continuing from `rng_a`:
   - Allocate `W = np.zeros((80, 80), dtype=float)`.
   - For `i` in strictly ascending order `0, 1, ..., 79`:
     - Candidate pool `pool = [j for j in range(80) if j != i]` (sorted ascending, length `79`).
     - First draw `src = rng_a.choice(pool, size=8, replace=False)`.
     - Immediately draw `vals = rng_a.standard_normal(8)`.
     - Assign `W[i, src] = vals`.
   - Compute `rho = float(np.max(np.abs(np.linalg.eigvals(W))))`. If `rho >= 1e-8`, set `W_asym = W / rho` and `break`.
3. **Symmetric undirected sparse matrices `W_sym` (Arm 3) & `W_pos_sym` (Arm 4):**
   `rng_s = np.random.default_rng(1710000 + s * 37 + 3)`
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

### Four Arms (Exact Disclosures Preserved)
1. **`tanh_asym` (PRIMARY — Canonical Patterned Flow Asymmetric Sparse `tanh` Reservoir):**
   - Matrix `W_asym`, activation `f(x) = tanh(x)` (max slope `1.0`).
2. **`linear_ssm` (Second Canonical Patterned Flow Substrate — Piecewise-Linear Comparator):**
   - Identical matrix `W_asym`, activation `f(x) = clip(x, -10.0, 10.0)` (strictly linear on `[-10, 10]` with slope `1.0`, hard-clipped outside).
   - **Piecewise-linear disclosure:** Strictly linear for sub-critical `g < 1` (`|pre_i[t]| <= 10.0`), but unstable growth once `g > 1` hits `±10.0`, making `linear_ssm` piecewise-linear / hard-saturating in the super-critical regime.
   - **Exact `clip_frac` definition:** For every `(arm, bench, seed, L_dwell, plateau k)`, `clip_frac_up`, `clip_frac_down`, and `clip_frac_static_a` count the fraction of `(t_local, i)` pairs over the **`600` scored evaluation steps `t_local = 20..619` and all `80` units (`48,000` unit-steps per plateau)** where `|pre_i[t]| > 10.0`, evaluated **before** clipping (`0.0` identically for `tanh_asym`, `tanh_sym`, and `sigmoid_pos_sym`).
3. **`tanh_sym` (Symmetric Zero-Bias `tanh` Comparator — Spin-Glass / Real-Spectrum Control):**
   - Matrix `W_sym` (`W_sym == W_sym^T`, real spectrum, `nnz = 640`, `rho = 1.0`), activation `f(x) = tanh(x)` (`a = 0.50` suppresses spurious synchronous period-2 ringing across `[0.20, 3.00)`).
4. **`sigmoid_pos_sym` (MANDATORY POSITIVE CONTROL — First-Order Bistable Wilson-Cowan / Excitatory Substrate):**
   - Matrix `W_pos_sym` (`W_pos_sym == W_pos_sym^T >= 0`, `nnz = 640`, Perron eigenvalue `lambda_max = +1.0`), shifted unit-slope excitatory activation:
     `f(x) = 0.5 * (1.0 + tanh(2.0 * (x - 0.75)))`
   - Maximum derivative `max_x f'(x) = 1.000`, range `(0, 1)`. Under homogeneous mean-field fixed points `h* = f(g h*)`, saddle-node folds sit at `g_down = 1.366` (`h* = 0.759`) and `g_up = 2.116` (`h* = 0.137`).
   - **Fold-smearing disclosure:** Random graph degree heterogeneity and `win_scale = 0.05` drive still mildly smear the sharp mean-field fold thresholds across neighboring `g` values; `K = 19` dense sampling (`7` plateaus across `(1.366, 2.116)`) plus `win_scale = 0.05` prevents grid aliasing and early barrier crossing, verified empirically by `HY0`.

### Unified State Update Equation (IDENTICAL Across All 4 Arms)
At step `t` with active coupling gain `g` and scalar input `u[t]`:
```
pre[t] = g * (W @ h[t-1]) + 0.05 * w_in * u[t]
h[t]   = 0.50 * h[t-1] + 0.50 * f(pre[t])
```
- **Compute accounting:** `640` (`W @ h`) + `80` (`g *`) + `80` (`0.05 * w_in * u[t]`) + `160` (leaky blend) = **`960` clocked substrate MAC/step** (`1.000×` across all 4 arms; `sigmoid_pos_sym`'s scalar activation `f(x)` includes 2 internal scalar affine ops per unit if counted outside activation lookup).
- **Memory accounting:** `640` (`W`) + `80` (`w_in`) + `80` (`h`) = **`800` floats** (`1.000×` across all 4 arms).
- **Calibration budget:** **`0` evaluations** across all 4 arms (all operating constants frozen by protocol).

---

## 2. Dense Coupling Grid (`K = 19`), Matched-Dwell Shared-Input Sweep & `O(1)` Same-Basin Null

- **Dense non-aliased coupling grid (`K = 19` strictly ascending plateaus, span `g_18 - g_0 = 2.80`):**
  `G_GRID = [0.20, 0.50, 0.75, 0.90, 0.95, 1.00, 1.05, 1.15, 1.30, 1.45, 1.55, 1.65, 1.75, 1.85, 1.95, 2.10, 2.30, 2.60, 3.00]`
  - Sub-critical band (`k = 0..2`): `0.20, 0.50, 0.75`
  - Edge-of-stability band (`k = 3..6`): `0.90, 0.95, 1.00, 1.05`
  - Super-critical band (`k = 7..18`): `1.15, 1.30, 1.45, 1.55, 1.65, 1.75, 1.85, 1.95, 2.10, 2.30, 2.60, 3.00` (with **`7` plateaus `k = 9..15` (`1.45 .. 2.10`)** sampling `sigmoid_pos_sym`'s mean-field bistable window `(1.366, 2.116)` at `0.10–0.15` resolution, and `g_18 = 3.00` sitting `+0.884` above `g_up = 2.116`).
- **Dwell schedule (`20×` settling range):** `L_DWELL_GRID = [50, 200, 1000]`.
- **Evaluation window per plateau:** `L_EVAL = 620` steps (`t_local = 0..619`):
  - `t_local = 0..19` (`20` steps): causal lag-prefix buffer (all target lags `<= 10 < 20`; effective settling before first scored sample is `L_eff = L_dwell + 20 in {70, 220, 1020}`).
  - `t_local = 20..619` (`600` scored steps): used for ALL dynamical hysteresis observables (`M_B`, `D_traj`, `D_null`, `clip_frac`) and split strictly causally for within-plateau memoryless ridge (`Train: 20..319`, `Gap: 320..369`, `Test: 370..619`).
- **Exact Matched-Dwell Execution per `(arm, bench, seed, L_dwell)`:**
  Let `u_d = u_dwell[k][1000 - L_dwell : 1000]` (length `L_dwell`). At every `L_dwell in {50, 200, 1000}`, ALL FOUR branches (`UP`, `DOWN`, `STATIC_A`, `STATIC_B`) execute the **exact same `(L_dwell + 620)`-step sequence `u_d + u_eval[k]`** at plateau `k`:
  1. **Matched-Dwell `O(1)` Same-Basin Static Null Pair (`STATIC_A` vs `STATIC_B`):** For each `k = 0..18`:
     - Initialize `h_A = np.zeros(80)` and `h_B = np.zeros(80)` (same zero initial basin).
     - Run `200` **independent** pre-washout steps at `g = G_GRID[k]`: `h_A` on `u_pre_A[k]` and `h_B` on `u_pre_B[k]`.
     - Immediately continue (no reset) for `L_dwell` shared settling steps at `g = G_GRID[k]` on **`u_d`**.
     - **Immediately after the last step of `u_d` and strictly BEFORE step `t_local = 0` of `u_eval[k]`:** record `h_A_pre = h_A.copy()` and `h_B_pre = h_B.copy()` to compute **`D_null_init(k) = float(np.sqrt(np.mean((h_B_pre - h_A_pre) ** 2)))`** (exact post-dwell, pre-evaluation separation).
     - Immediately continue (no reset) for `620` evaluation steps at `g = G_GRID[k]` on **`u_eval[k]`**, recording `H_STATIC_A[k]` and `H_STATIC_B[k]` (`600 × 80`, `t_local = 20..619`).
     - *(Note: For any single-attractor chaotic system — weak OR strong — or symmetric `±h` / limit-cycle phase-degenerate system, `STATIC_A` and `STATIC_B` enter `u_d` already `O(1)` apart on the same `g_k` attractor, matching `UP` vs `DOWN`'s decorrelation scale with zero weak-chaos Lyapunov blind spot. On `sigmoid_pos_sym` at `win_scale = 0.05`, both start at `0` inside the low basin and remain on the low branch across `u_pre`, `u_d`, and `u_eval` — verified empirically by `HY0` and logged `M_STATIC_A`, `M_STATIC_B`, and `D_null_init`.)*
  2. **Unbroken Continuous `UP → DOWN` Loop:**
     - Initialize `h = np.zeros(80)` **ONCE** at the start of the loop.
     - Run `200` initial washout steps at `g = G_GRID[0] = 0.20` on `u_wash_init`.
     - **`UP` leg (`k = 0, 1, ..., 18`, strictly continuous, ZERO state reset):**
       At each `k`, hold `g = G_GRID[k]`, run `L_dwell` settling steps on **`u_d`**, immediately followed by `620` steps on **`u_eval[k]`**, recording `H_UP[k]` (`600 × 80`, `t_local = 20..619`).
     - **`DOWN` leg (`k = 18, 17, ..., 0`, continuing IMMEDIATELY from the final state of `UP` `k = 18` with ZERO state reset):**
       At each `k`, hold `g = G_GRID[k]`, run `L_dwell` settling steps on the **EXACT SAME `u_d`**, immediately followed by `620` steps on the **EXACT SAME `u_eval[k]`**, recording `H_DOWN[k]` (`600 × 80`, `t_local = 20..619`).

---

## 3. Benchmarks (`H_lin`, `H_nl`), Exact Stream RNG Order & Odd-Parity Guarantee

- **Seed & stream firewall (strictly disjoint from PF-J1..PF-J22):**
  - Verification / invariant-only seed: `15101` (used strictly to verify structural matrix & stream invariants; NEVER used to tune any parameter or threshold).
  - Confirmatory test seeds: `15201–15240` (`n = 40` fresh paired seeds, run once).
  - Fresh stream base: `STREAM_BASE = 1710000`. For `bench_idx in {0, 1}`, initialize `rng_stream = np.random.default_rng(1710000 + seed * 37 + 100 + bench_idx * 131)` (all PF-J23 RNG IDs lie in `2,268,738 .. 2,274,111`, strictly clear of PF-J22's top `2,137,111`).
- **Exact stream generator & draw order inside `rng_stream`:**
  Define `gen_series(rng, length, is_ar1)`:
  - If `not is_ar1`: return `rng.standard_normal(length)`.
  - If `is_ar1`: draw `e = rng.standard_normal(length + 50)`; set `x = np.empty(length + 50)`, `x[0] = e[0]`, for `t = 1..length+49`: `x[t] = 0.6 * x[t-1] + 0.8 * e[t]`; return `x[50:]` (exact stationary marginal `N(0, 1)`, zero post-hoc rescaling).
  Draw strictly in this exact order:
  1. `u_wash_init = gen_series(rng_stream, 200, is_ar1)`
  2. For `k = 0..18` ascending: `u_eval[k] = gen_series(rng_stream, 620, is_ar1)`
  3. For `k = 0..18` ascending: `u_dwell[k] = gen_series(rng_stream, 1000, is_ar1)` (shared by `UP`, `DOWN`, `STATIC_A`, and `STATIC_B`)
  4. For `k = 0..18` ascending: `u_pre_A[k] = gen_series(rng_stream, 200, is_ar1)`
  5. For `k = 0..18` ascending: `u_pre_B[k] = gen_series(rng_stream, 200, is_ar1)`
- **Two Parity-Safe Benchmarks (strictly odd-parity targets):**
  For each plateau `k` and `idx = np.arange(20, 620)` (`600` scored steps, all lags `<= 10 < 20`), standardize `y_raw` over `idx` via `z(v) = (v - np.mean(v)) / max(float(np.std(v, ddof=0)), 1e-12)`:
  1. **`H_lin` (`bench_idx = 0`, white Gaussian input `is_ar1 = False`):**
     `y_raw = 0.50 * u[idx - 3] + 0.35 * u[idx - 6] - 0.25 * u[idx - 10]`, `y_eval[k] = z(y_raw)`.
  2. **`H_nl` (`bench_idx = 1`, stationary AR(1) input `is_ar1 = True`):**
     `y_raw = 0.60 * u[idx - 4] + 0.40 * tanh(2.0 * u[idx - 2] * u[idx - 4] * u[idx - 7])`, `y_eval[k] = z(y_raw)`.
     *(Strictly odd parity: `y(-u) == -y(u)`.)*

---

## 4. Exact Observables, Memoryless Within-Plateau Readout (`lam = 0.05`) & Loop Integrals

For each `(arm, bench, seed, L_dwell)` and each plateau `k = 0..18`, using the `600 × 80` recorded state matrices `H_UP[k]`, `H_DOWN[k]`, `H_STATIC_A[k]`, `H_STATIC_B[k]` (`t_local = 20..619`):

1. **Plateau RMS state norm (`B in {UP, DOWN, STATIC_A, STATIC_B}`):**
   `M_B(k) = float(np.sqrt(np.mean(H_B[k] ** 2)))`
   - Signed activity gap: `Delta_norm(k) = M_DOWN(k) - M_UP(k)`
   - Same-basin null activity floor: `N_norm(k) = abs(M_STATIC_B(k) - M_STATIC_A(k))`
2. **Paired trajectory divergence:**
   - `D_traj(k) = float(np.sqrt(np.mean((H_DOWN[k] - H_UP[k]) ** 2)))`
   - `D_null(k) = float(np.sqrt(np.mean((H_STATIC_B[k] - H_STATIC_A[k]) ** 2)))`
   - `D_null_init(k) = float(np.sqrt(np.mean((h_B_pre[k] - h_A_pre[k]) ** 2)))` (recorded immediately after `u_d` ends and strictly BEFORE step `t_local = 0` of `u_eval[k]`).
3. **Memoryless within-plateau offline ridge `R²` (`B in {UP, DOWN, STATIC_A, STATIC_B}`, `lam = 0.05`):**
   - Split `H_B[k]` into `H_tr = H_B[k][:300]`, `H_te = H_B[k][350:]` (`50`-step gap `300..349`), and `y_tr = y_eval[k][:300]`, `y_te = y_eval[k][350:]`.
   - Train-window mean centering (zero test leakage): `mu_tr = np.mean(H_tr, axis=0, keepdims=True)`, `X_tr = H_tr - mu_tr`, `X_te = H_te - mu_tr`.
   - Fit no-intercept ridge with `lam = 0.05` (scaled for `win_scale = 0.05` state variance):
     `w = np.linalg.solve(X_tr.T @ X_tr + 0.05 * np.eye(80), X_tr.T @ y_tr)`, `yhat = X_te @ w`,
     `r2_scalar(yhat, y) = 1.0 - mean((y - yhat)^2) / max(mean((y - mean(y))^2), 1e-12)`.
     Set `R2_B(k) = r2_scalar(yhat, y_te)`.
   - Task loop gap & null floor: `Delta_R2(k) = R2_DOWN(k) - R2_UP(k)`, `N_R2(k) = abs(R2_STATIC_B(k) - R2_STATIC_A(k))`.
4. **Coupling-Weighted Trapezoidal Loop Integrals (`I(v)` over `K = 19` plateaus):**
   For any `19`-element plateau vector `v[0..18]`:
   `I(v) = (1.0 / (G_GRID[18] - G_GRID[0])) * sum_{k=0}^{17} 0.5 * (v[k] + v[k+1]) * (G_GRID[k+1] - G_GRID[k])`
   Compute for each `(arm, bench, seed, L_dwell)`:
   - `A_norm = I(|Delta_norm|)`, `A_norm_null = I(N_norm)`, **`E_norm = A_norm - A_norm_null`**
   - **`S_norm = I(Delta_norm)`** (signed activity loop; `> 0` when `DOWN` stays higher-activity than `UP`)
   - `A_Dtraj = I(D_traj)`, `A_Dnull = I(D_null)`, **`E_traj = A_Dtraj - A_Dnull`**
   - `A_R2 = I(|Delta_R2|)`, `A_R2_null = I(N_R2)`, **`E_R2 = A_R2 - A_R2_null`**

---

## 5. Statistical Aggregation & Inference (`n = 40` Paired Seeds `15201–15240`)

- **Exact per-seed primary aggregate (`40`-element vector):** For every metric `X in {E_norm, S_norm, E_traj, E_R2}` at dwell `L`:
  `X_agg(s, L) = 0.5 * X(s, H_lin, L) + 0.5 * X(s, H_nl, L)` (exact equal `1/2` weighting per seed across `H_lin` and `H_nl`).
- **Confidence intervals & exact `df = 39` directional `HB` p-value rule:**
  For any `40`-element paired per-seed vector `d`:
  - `mean = np.mean(d)`, `sd = np.std(d, ddof=1)`, `se = sd / sqrt(40)`.
  - 95% Student-`t` CI (`df = 39`, `t_crit = 2.0226909200367604`): `[CI_LB, CI_UB] = [mean - t_crit * se, mean + t_crit * se]`.
  - Compute `t_stat = mean / se` (if `se <= 1e-15`: `p_two_sided = 0.0` if `mean != 0.0` else `1.0`) and exact closed-form odd-df (`df = 39`) two-sided Student-`t` p-value `p_two_sided`.
  - **Directional `HB` p-value rule:** `p_dir = 1.0` whenever `mean <= 0.0`, and `p_dir = p_two_sided` whenever `mean > 0.0` (strictly matching PF-J18..PF-J22).

---

## 6. ONE Pre-Registered Primary Claim, Mandatory Validity Gate (`HY0`), Gates (`HY1–HY5` + `HB`) & Permanent Kill-Switch

### Mandatory Positive-Control Assay Validity Gate (`HY0` on `sigmoid_pos_sym`)
Before any primary verdict (pass OR reversibility closeout) is interpreted, the assay MUST validate positive detection power on **`sigmoid_pos_sym`** across `15201–15240`:
- **`HY0` PASSES ONLY IF ALL 4 clauses hold on `sigmoid_pos_sym` (`0.5 * H_lin + 0.5 * H_nl`):**
  1. `mean(S_norm_agg(L=1000)) >= +0.05` AND `CI_LB > 0.0`,
  2. `mean(E_norm_agg(L=1000)) >= +0.05` AND `CI_LB > 0.0`,
  3. `mean(E_traj_agg(L=1000)) >= +0.05` AND `CI_LB > 0.0`,
  4. `mean(E_norm_agg(L=1000)) >= 0.60 * mean(E_norm_agg(L=50))`.
- **If `HY0` FAILS:** PF-J23 is declared **`ASSAY INVALID (HY0 FAILED)`** — `summary.json` MUST record `gates_passed: null` and `kill_switch_executed: false`; neither hysteresis nor reversibility may be claimed and nothing may be concluded on `tanh_asym`!

### Primary Claim & Gates (`HY1–HY5` + `HB` on `tanh_asym`)
**Primary claim (Persistent Coupling-Transition Hysteresis in Canonical `tanh_asym`):** On `n = 40` fresh paired seeds `15201–15240` (`stream_base = 1710000`, `N = 80`, `nnz = 640`, `rho = 1.0`, `a = 0.50`, `win_scale = 0.05`, `G_GRID` `K = 19` spanning `[0.20 .. 3.00]`), **`tanh_asym` exhibits persistent (non-transient) coupling-transition hysteresis across the edge of stability ONLY IF `HY0` (assay validity) AND ALL 5 primary gates `HY1–HY5` AND top-level Holm-Bonferroni gate `HB` PASS (strict conjunction; zero falsifiers triggered)**:

- **`HY1` (Persistent Excess Macroscopic Activity Loop at Long Dwell `L = 1000`):**
  **Triggers if:** `mean(E_norm_agg(L=1000)) < +0.015` **OR** `CI_LB(E_norm_agg(L=1000)) <= 0.0` **OR** either per-benchmark mean point estimate (`H_lin` or `H_nl`) is `<= 0.0`.
- **`HY2` (Persistent Excess Trajectory Separation Beyond `O(1)` Same-Basin Null at `L = 1000`):**
  **Triggers if:** `mean(E_traj_agg(L=1000)) < +0.020` **OR** `CI_LB(E_traj_agg(L=1000)) <= 0.0` **OR** either per-benchmark mean point estimate (`H_lin` or `H_nl`) is `<= 0.0`.
- **`HY3` (Persistent Excess Functional Task-`R²` Loop at `L = 1000`):**
  **Triggers if:** `mean(E_R2_agg(L=1000)) < +0.015` **OR** `CI_LB(E_R2_agg(L=1000)) <= 0.0` **OR** either per-benchmark mean point estimate (`H_lin` or `H_nl`) is `<= 0.0`.
- **`HY4` (Persistence Against `20×` Dwell Increase — Separates Static Hysteresis from Transient Critical Slowing Down):**
  Define per-seed persistence residual `P_persist(s) = E_norm_agg(s, L=1000) - 0.50 * E_norm_agg(s, L=50)`.
  **Triggers if:** `mean(E_norm_agg(L=50)) < +0.015` **OR** `CI_LB(E_norm_agg(L=50)) <= 0.0` **OR** `mean(P_persist) <= 0.0` **OR** `CI_LB(P_persist) <= 0.0`.
- **`HY5` (Directional High-to-Low Activity Lock-In at `L = 1000`):**
  **Triggers if:** `mean(S_norm_agg(L=1000)) < +0.015` **OR** `CI_LB(S_norm_agg(L=1000)) <= 0.0` **OR** either per-benchmark mean point estimate (`H_lin` or `H_nl`) is `<= 0.0`.
- **`HB` (Separate Top-Level Holm-Bonferroni Gate, `alpha = 0.05`):**
  Holm-Bonferroni step-down across the `5` directional `tanh_asym` p-values (`p_dir`, Section 5):
  - `p_HY1 = p_dir(E_norm_agg(L=1000))`
  - `p_HY2 = p_dir(E_traj_agg(L=1000))`
  - `p_HY3 = p_dir(E_R2_agg(L=1000))`
  - `p_HY4 = p_dir(P_persist)`
  - `p_HY5 = p_dir(S_norm_agg(L=1000))`
  ALL `5` adjusted p-values MUST satisfy `p_adj < 0.05`.

### Permanent Kill-Switch / Interpretation Rule (`R1`)
- **If `HY0` PASSES and ANY of `HY1–HY5` or `HB` FAILS:** Persistent coupling-transition hysteresis in canonical `tanh_asym` is **FALSIFIED and permanently closed for this tested `N = 80`, `win_scale = 0.05` grid with NO retuning** of `G_GRID`, `L_dwell`, `a`, `win_scale`, `lam`, or targets (`kill_switch_executed: true`). The outcome is recorded strictly as **no persistent coupling-transition hysteresis detected in `tanh_asym` within this tested `N = 80`, `win_scale = 0.05` grid** (not proving strict mathematical reversibility outside this grid or below these effect bars; any short-dwell `L = 50` lag that decays by `L = 1000` is reported explicitly as transient lag, never as a primary pass). Firewalled `D1–D4` CANNOT rescue a failed primary.
- **If `HY0` FAILS:** Recorded as **`ASSAY INVALID (HY0 FAILED)`** (`gates_passed: null`, `kill_switch_executed: false`); no claim on `tanh_asym`; no retuning without a fresh standalone protocol and fresh disjoint seeds (`>= 16101`).

---

## 7. Firewalled Diagnostics Only (`D1–D4` — CANNOT Rescue Failed Primary or Invalid `HY0`)

- **`D1` (Full 4-Arm × 19-Plateau Hysteresis Profiles, saved to `results/plateau_trials.csv` & `summary.json`):**
  Evaluates all `HY1–HY5` loop metrics on `linear_ssm`, `tanh_sym`, and `sigmoid_pos_sym` alongside `tanh_asym`, plus per-plateau `(M_UP, M_DOWN, M_STATIC_A, M_STATIC_B, D_traj, D_null, D_null_init, R2_UP, R2_DOWN, R2_STATIC_A, R2_STATIC_B, clip_frac_up, clip_frac_down, clip_frac_static_a)` across all `19` values of `G_GRID` and all `3` dwell lengths (`50, 200, 1000`).
- **`D2` (Leak-Rate `a = 1.0` & Input-Drive Sensitivity `win_scale in {0.10, 0.20}`, saved to `results/d2_sensitivity_trials.csv`):**
  Runs the `L_dwell in {50, 1000}` matched-dwell sweep on `H_lin` across all 4 arms at `(a = 1.0, win_scale = 0.05)`, `(a = 0.50, win_scale = 0.10)`, and `(a = 0.50, win_scale = 0.20)` (using `lam = 0.05` throughout for comparability).
- **`D3` (Band-Resolved Critical Slowing Down Decay Ratios in `summary.json`):**
  For each arm and band (`sub_critical: k=0..2 [0.20..0.75]`, `edge: k=3..6 [0.90..1.05]`, `super_critical: k=7..18 [1.15..3.00]`), first compute the `40`-seed mean of the band-averaged metric `mu_band(L) = mean_{s in 15201..15240}[ 0.5 * mean_{k in band} X(s, H_lin, k, L) + 0.5 * mean_{k in band} X(s, H_nl, k, L) ]` for `X in {|Delta_norm|, |Delta_norm| - N_norm, D_traj - D_null}` at `L in {50, 200, 1000}`, and report ratios of means `mu_band(200) / max(abs(mu_band(50)), 1e-12)` and `mu_band(1000) / max(abs(mu_band(50)), 1e-12)`.
- **`D4` (Online Readout-Coupled Loop Separation on `H_lin`, saved to `results/d4_online_readout_trials.csv`, `R3` note):**
  Runs locked `1×` `fixed_kalman` (`q = 1e-3`, initialized once with `w = np.zeros(80)`, `P = np.eye(80)`, `m = np.zeros(80)` at the very start of `u_wash_init` before `UP` `k = 0` on the `L_dwell = 200` `H_lin` loop):
  - Causal EWMA centering `m[t] = 0.99 * m[t-1] + 0.01 * h[t]`, `x[t] = h[t] - m[t]` updates continuously at **every step** (`u_wash_init`, every `u_dwell[k][800:1000]`, and every `u_eval[k][0..619]`) with zero reset across the entire `UP → DOWN` loop.
  - Predict-before-update Kalman (`yhat = x @ w; e = y - yhat; P[diag] += q; Px = P @ x; gain = Px / (1.0 + x @ Px); w += gain * e; P -= outer(gain, Px)`) executes strictly on the `600` scored steps `t_local = 20..619` of each plateau (`k = 0..18` `UP`, then `k = 18..0` `DOWN`), carrying `(w, P)` unbroken across plateaus.
  - Logs `r2_kal_600` (`t_local = 20..619`), `r2_kal_250` (final `250` scored steps `350..599`), and `r2_ridge` (`lam = 0.05`) for `UP` and `DOWN` across all `4` arms × `19` plateaus. *(Scale note `R3`: whereas offline ridge regularization is scaled to `lam = 0.05` for `win_scale = 0.05`, online `fixed_kalman` retains `q = 1e-3` unscaled relative to PF-J22's `win_scale = 0.20`; read `D4` `fixed_kalman`-vs-ridge levels with that scale difference noted.)*

---

## 8. Order of Execution & Protocol Deviation Rule (R2)

1. Wait for Jessica's explicit **yes** to commit and push **standalone amended `pf-j23-hysteresis-retest/PROTOCOL.md` only** to `main` (zero code, zero seed runs). **STOP** for Dove's read-only pre-code re-audit.
2. **Hard governance gate:** Do **NOT** write code or touch any seed (`15101` / `15201–15240`) until **BOTH** (a) Dove's formal pre-code **GO** has been received AND (b) Jessica gives her explicit **yes** after Dove's GO.
3. Implement `src/pf_j23.py` + `src/analyze.py`, verify seed-`15101` structural invariants (`nnz(W) == 640`, `diag(W) == 0`, `rho(W) == 1.0`, exact `W_sym == W_sym^T`, `W_pos_sym >= 0`, `lambda_max(W_pos_sym) == 1.0`, exact `H_nl` odd parity, zero NaN/Inf), run the single confirmatory sweep (`15201–15240`) once, and report results to Jessica first (no push until her explicit yes).
4. **Protocol deviation rule (R2):** Any deviation from this frozen `PROTOCOL.md` during governance, implementation, execution, or analysis MUST be logged explicitly in `results/run_info.json` (`"deviations"`) and `README.md` with its exact scope and reason, reported prominently alongside the results, and **can NEVER turn a failed primary or failed `HY0` validity gate into a pass**. If a blocking bug requires changing any frozen equation, arm, grid, seed, or gate, execution MUST halt for a standalone pre-run protocol amendment and Dove re-audit.

---

## 9. Not Claimed

Physical phase transitions, thermodynamic hysteresis / Landauer dissipation, measured hardware joules, memristive / ferroelectric / biological hysteresis, reopening of PF-J14 (`3×` decoupled Kalman / `25:1` asymmetric EWMA) or PF-J17/J18/J19/J20/J21, retuning of PF-J22 (`14201–14240`), proof of Patterned Flow, consciousness, or generalization beyond this toy simulated `N = 80` discrete-time coupling sweep (`a = 0.50`, `win_scale = 0.05`, `G_GRID` `K = 19` over `[0.20 .. 3.00]`, `L_dwell in {50, 200, 1000}`).
