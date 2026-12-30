# PF-J21 Protocol: Carrier Division by Length Scale (Toy Simulated `N = 80` Spatial Ring)

**Status:** PRE-CODE PROTOCOL AMENDMENT (v2 — resolving Dove `ba6b490` NO-GO blockers `B1–B8` + 4 non-blocking notes) — **Pending Jessica explicit amendment push yes → Dove read-only pre-code re-audit GO → Jessica explicit implement/run yes.** Zero code written, zero calibration or test seeds touched (`13101–13110` / `13201–13240`).

**Motivation, Terminology (`B1`) & Scope Boundary:**
- Paper 5 (*The Carrier Hierarchy*, DOI `10.5281/zenodo.25670601`; Tier 3 in Architecture Draft v14) argues that no single carrier is optimal across spatial length scales and timescales — instead, systems divide roles across a local nonlinear carrier, a cross-distance low-loss linear carrier, and a slow persistent archive carrier. Until now, that hypothesis has been **Tier 3 (untested in this repo)**.
- **No scalar length-scale (`B1`):** PF-J21 does **not** define, fit, or estimate a continuous physical or scalar carrier length-scale. Here, "carrier division by length scale" is strictly a label for a **pre-registered discrete graph-hop and timescale assignment** across unitless ring module-hop distances `d in {0, 1, 2}` and fixed leak-rate classes (`a_fast`, `a_bus = 1.0`, `a_arch`). The `G3` edge-distance values are descriptive graph summaries only and cannot rescue a failed primary.
- **PF-J21** tests this discrete multi-role, multi-hop assignment on a **toy simulated `N = 80`, `4`-module spatial ring** under exact `1.000×` matched clocked MAC, exact `1.000×` matched `nnz(W) = 640`, exact `1.000×` matched `memory_floats`, exact `1.000×` matched calibration budget (`72 + 5 + 5 = 82` evaluations per arm), and strict spatial input locality.
- **Strictly does NOT reopen closed studies:** PF-J14 (`3×` per-channel decoupled Kalman), PF-J17 (`H1–H5` `tanh` hybrid above-chord), PF-J18 (`S1–S3` single-reservoir `tanh` hybrid switching), PF-J19 (`R1–R3` specialist `R + P` freezing), and PF-J20 (tested `N = 80` discrete-time hard-reset LIF grid) remain closed. Online learning uses Architecture v14's locked `1×` `fixed_kalman` readout (with `cont_nlms` only in firewalled `G3`).
- **Honest map/territory limit:** This tests an abstract multi-timescale, multi-hop coupled reservoir on synthetic `4`-channel streams under clocked MAC/step accounting — **NOT** physical chemistry, silicon electronics, photonics, germanium optoelectronics, measured joules, or consciousness.

---

## 1. Spatial Ring Geometry, Consistent Hop Terminology (`B3`), Input Locality & Exact Wiring RNG (`B4`)

- **Dimensions & exact hop-distance terms (`B3`):** `N = 80` units arranged in `M = 4` spatial modules `m in {0, 1, 2, 3}` on a 1D ring of circumference `4`, with `20` units per module (`m(i) = i // 20`, local index `loc(i) = i % 20`). Ring hop distance between modules `m` and `m'` is `d(m, m') = min(|m - m'|, 4 - |m - m'|) in {0, 1, 2}` (unitless graph hops):
  - **`d = 0` (intra-module):** within the same module (`m' == m`).
  - **`d = 1` (nearest-neighbor ring hop):** adjacent modules `m' in {(m - 1) % 4, (m + 1) % 4}`.
  - **`d = 2` (opposite-module / diameter hop):** antipodal module `m' = (m + 2) % 4`.
  - **`d >= 1` (cross-module):** any inter-module hop (`d in {1, 2}`).
  - Inside each module `m`, units are partitioned into 3 fixed sub-banks:
    - `A_m = [20m + 0 .. 20m + 9]` (`10` units/module, `40` total),
    - `B_m = [20m + 10 .. 20m + 14]` (`5` units/module, `20` total),
    - `C_m = [20m + 15 .. 20m + 19]` (`5` units/module, `20` total).
- **Strict spatial input locality (IDENTICAL across all 7 arms):**
  - Multi-channel spatial input `u[t] in R^4` (`u_0[t], u_1[t], u_2[t], u_3[t]`).
  - Per-seed input weight vector `w_in_base in R^80 ~ N(0, 1)` drawn once via `np.random.default_rng(seed).standard_normal(80)` and shared identically across all 7 arms.
  - Every unit `i` in module `m(i)` receives **only** its own spatial module's scalar input `win_scale * w_in_base[i] * u_{m(i)}[t]` (`nnz(W_in) = 80`, `80` MAC/step). Cross-module information can travel **only** through recurrent edges in `W`.
- **Exact deterministic wiring RNG specification (`B4` — `nnz(W) = 640`, exact `k_in = 8`, `diag(W) == 0`, `rho(W) = 1.0`):**
  Three distinct graph matrices are generated per seed from independent RNG streams (zero cross-arm RNG order coupling):
  - `W_global`: `rng = np.random.default_rng(seed * 10 + 1)` — shared identically across Arms 3, 5, 6, 7.
  - `W_hier`: `rng = np.random.default_rng(seed * 10 + 2)` — shared identically across Arms 1 and 2 (`B2`: pure identical-graph activation swap).
  - `W_ring1`: `rng = np.random.default_rng(seed * 10 + 3)` — used by Arm 4 (`d <= 1` ring-neighbor baseline).

  For each matrix, execute `while True:` using the **same continuing `rng` instance** (never reseeding if resampled):
  1. Allocate `W = np.zeros((80, 80), dtype=float)`.
  2. Iterate `i` in strictly ascending order `0, 1, ..., 79` (`m = i // 20`, `loc = i % 20`), with each candidate source pool sorted in strictly ascending integer index order:
     - **`W_global`:** `[( [j for j in range(80) if j != i], 8 )]` (pool `79`).
     - **`W_hier`:**
       - If `loc < 10` (`A_m`) or `loc >= 15` (`C_m`):
         - Pool 1 (`k = 6`): sorted `([20m+0..20m+9] + [20m+15..20m+19]) \ {i}` (pool `14`, strictly `d = 0`).
         - Pool 2 (`k = 2`): sorted `[20m+10..20m+14]` (pool `5`, strictly `d = 0`).
       - If `10 <= loc < 15` (`B_m`):
         - For each `mp` in ascending `[x for x in range(4) if x != m]`:
           - Pool (`k = 2`): sorted `[20*mp+0 .. 20*mp+14]` (pool `15`: `A_{mp} ∪ B_{mp}`, `d in {1, 2}`).
         - Final Pool (`k = 2`): sorted `[20m+0 .. 20m+9]` (pool `10`: `A_m`, `d = 0`).
     - **`W_ring1`:**
       - Pool 1 (`k = 6`): sorted `[j for j in range(20m, 20m+20) if j != i]` (pool `19`, `d = 0`).
       - Pool 2 (`k = 1`): sorted `[20*((m - 1) % 4) .. 20*((m - 1) % 4) + 19]` (pool `20`, `d = 1`).
       - Pool 3 (`k = 1`): sorted `[20*((m + 1) % 4) .. 20*((m + 1) % 4) + 19]` (pool `20`, `d = 1`).
  3. For each `(pool, k)` in that exact order:
     - First draw `src = rng.choice(pool, size=k, replace=False)`.
     - Immediately draw `vals = rng.standard_normal(k)`.
     - Assign `W[i, src] = vals`.
  4. After `i = 0..79`, compute `rho = float(np.max(np.abs(np.linalg.eigvals(W))))`. If `rho >= 1e-8`, set `W = W / rho` and `break`; otherwise repeat the `while True:` loop continuing from the current `rng` state.
- **Unified state update, piecewise-linear note & causal centering (IDENTICAL form across all 7 arms):**
  For `t = 0 .. WASH + T - 1` (`WASH = 200`, `T = 2000`, `h[-1] = 0`, `m[-1] = 0`):
  ```
  pre[t]   = g * (W @ h[t-1]) + win_scale * w_in_base * u_mod[t]
  h_i[t]   = (1 - a_i) * h_i[t-1] + a_i * f_i(pre_i[t])
  m[t]     = 0.99 * m[t-1] + 0.01 * h[t]
  s[t]     = h[t] - m[t]            # recorded for t >= WASH -> S[0..T-1, 0..79]
  ```
  where `u_mod[t][i] = u[t, i // 20]`, and each unit's activation is either nonlinear `f_i(x) = tanh(x)` or **piecewise-linear** `f_i(x) = clip(x, -10.0, 10.0)` (strictly linear on `[-10, 10]`, hard-clipped outside). For every arm containing piecewise-linear units, `clip_frac` counts the fraction of `(t, i)` steps (over all `WASH + T = 2200` steps and all piecewise-linear units in that arm; `0.0` for all-`tanh` arms) where `|pre_i[t]| > 10.0`, evaluated **before** applying `clip`.

---

## 2. Seven Arms (1 Primary + 2 Structural Controls + 4 Single-Carrier Baselines)

All 7 arms share `N = 80`, `nnz(W) = 640`, `k_in = 8`, `diag(W) = 0`, `rho(W) = 1.0`, identical `w_in_base`, identical causal centering, exact `1.000×` clocked MAC, exact `1.000×` `memory_floats`, and exact `1.000×` calibration budget (`72 + 5 + 5 = 82` evals).

1. **`carrier_hierarchy` (PRIMARY — Paper 5 discrete role assignment, `W_hier`):**
   - `A_m` (`40` units, **fast `tanh`**, `a_i = a_fast`): intra-module (`d = 0`) nonlinear carrier.
   - `B_m` (`20` units, **fast piecewise-linear `clip(-10, 10)`**, `a_i = 1.0`): cross-module (`d in {1, 2}` + local `d = 0` write-in) bus carrier.
   - `C_m` (`20` units, **slow piecewise-linear `clip(-10, 10)`**, `a_i = a_arch`): intra-module (`d = 0`) persistent archive carrier.
2. **`carrier_inverted` (Pure activation-swap control, IDENTICAL `W_hier` — `B2` fix):**
   - Shares the **exact same `W_hier` matrix** (same `640` edges, same weights, same local `d = 0` archive `C_m`) as Arm 1, swapping **only** the `tanh` vs piecewise-linear activation between intra-module bank `A_m` (`d = 0`) and cross-module bus `B_m` (`d in {1, 2}`):
   - `A_m` (`40` units, **fast piecewise-linear `clip(-10, 10)`**, `a_i = a_fast`),
   - `B_m` (`20` units, **fast `tanh`**, `a_i = 1.0`),
   - `C_m` (`20` units, **slow piecewise-linear `clip(-10, 10)`**, `a_i = a_arch`, identical intra-module `d = 0` wiring to Arm 1).
3. **`unseparated_mixed` (No-separation mixed-carrier control, `W_global`):**
   - Identical unit types to Arm 1 (`A_m`: `40` fast `tanh` at `a_fast`; `B_m`: `20` fast piecewise-linear at `1.0`; `C_m`: `20` slow piecewise-linear at `a_arch`), wired uniformly across all `{0..79} \ {i}` (`d in {0, 1, 2}`), with **zero hop-distance specialization**.
4. **`single_ring1_tanh` (Single-carrier `d <= 1` ring-neighbor `tanh` baseline, `W_ring1` — `B3` label):**
   - All `80` units are `tanh` (`a_i = a`), wired with `6` intra-module (`d = 0`) + `2` nearest-neighbor (`d = 1`) edges/unit and **zero `d = 2` diameter shortcuts**.
5. **`single_global_tanh` (Single-carrier uniform global `tanh` baseline, `W_global`):**
   - All `80` units are `tanh` (`a_i = a`), uniform global wiring across `{0..79} \ {i}`.
6. **`single_global_linear` (Single-carrier uniform global piecewise-linear baseline, `W_global`):**
   - All `80` units are piecewise-linear `clip(-10, 10)` (`a_i = a`), uniform global wiring across `{0..79} \ {i}`.
7. **`single_slow_archive` (Single-carrier uniform global slow archive baseline, `W_global`):**
   - All `80` units are slow piecewise-linear `clip(-10, 10)` (`a_i = a_arch`), uniform global wiring across `{0..79} \ {i}`.

### Exact Compute, Memory, Calibration & Analytical `G3` Wiring-Distance Accounting

| Quantity | Value | Exact Formula / Construction |
| :--- | :---: | :--- |
| Substrate clocked MAC/step (`1.000×` all 7 arms) | **`1,120`** | `640` (`W @ h`) + `80` (`g *`) + `80` (`W_in * u`) + `160` (leaky blend) + `160` (EWMA centering) |
| Online `fixed_kalman` total MAC/step (`1.000×` all 7) | **`14,160`** | `1,120` sub + `13,040` locked `1×` `fixed_kalman` (`N = 80`) |
| Online `cont_nlms` total MAC/step (`G3`, `1.000×` all 7) | **`1,440`** | `1,120` sub + `320` `cont_nlms` (`N = 80`, `eps = 1e-8`) |
| `memory_floats` (offline / `fixed_kalman` / `cont_nlms`) | **`880` / `7,360` / `960`** | `640` (`W`) + `80` (`w_in`) + `80` (`h`) + `80` (`m`), plus `6,480` (`P, w`) or `80` (`w`) |
| Calibration evaluations per arm (`1.000×` all 7) | **`72 + 5 + 5 = 82`** | Part A: `12 op × 6 g = 72`; Part B: `5 q + 5 mu` |
| `G3` `mean_edge_dist` by construction (descriptive) | `W_hier`, `W_ring1`: **`0.2500`** exact; `W_global`: **`80/79 ≈ 1.0127`** expected | `W_hier`: `20*(4*1 + 2*2)/640 = 160/640 = 0.25`; `W_ring1`: `80*2/640 = 0.25`; `W_global`: `(19*0+40*1+20*2)/79 = 80/79` |
| `G3` `nl_edge_dist_sum` (`tanh` incoming hops, descriptive) | Arm 1: **`0.0`**; Arm 2 & Arm 4: **`160.0`** exact; Arm 3: **`≈324.05`**; Arm 5: **`≈648.10`**; Arms 6–7: **`0.0`** | Sum of `d(m(i), m(j))` over incoming edges of `tanh` units `i` |

---

## 3. Benchmarks (`C1–C3` Offline + `O1–O2` Online; Exact Channel RNG `B5` & Standardization `B6`)

- **Seed & stream firewall (strictly disjoint from PF-J1..PF-J20):**
  - Calibration seeds: `13101–13110` (`10` seeds; Part A uses `C1 + C2` offline ONLY; Part B uses `O1 + O2` online ONLY; **`C3_untuned_stress` is NEVER touched during calibration**).
  - Confirmatory test seeds: `13201–13240` (`n = 40` fresh paired seeds, run once).
  - Fresh stream base: `STREAM_BASE = 1510000`, RNG seed `1510000 + seed * 37 + bench_idx * 131` (RNG IDs `1,994,737 .. 2,000,404`, clear of PF-J20's top `1,863,404`).
- **Trajectory & evaluation indexing:** `L_TRAJ = 2260` (`WASH = 200`, `T = 2000`), `idx = np.arange(2000) + 200` (`200..2199`).
- **Exact channel RNG draw order (`B5`) & `ddof = 0` standardization (`B6`):**
  For each benchmark (`bench_idx = 0..4`), initialize `rng = np.random.default_rng(1510000 + seed * 37 + bench_idx * 131)` and generate the `4` channels **strictly in ascending channel order `m = 0, 1, 2, 3`**, drawing `e_m = rng.standard_normal(2260)` once per channel:
  - **White channel:** `u_m = e_m` (no rescaling).
  - **AR(2) channel (`B6`):** set `u_m = np.zeros(2260)`, for `k = 2..2259`: `u_m[k] = 1.2 * u_m[k-1] - 0.6 * u_m[k-2] + 0.7 * e_m[k]`, then divide over the **full `2260`-sample trajectory** by `max(float(np.std(u_m, ddof=0)), 1e-12)` (no mean subtraction, matching PF-J20 `8f82c33:src/pf_j20.py:103`).
  - **Slow local archive state (for decay `gamma`):** `A_m[0] = 0.0`, `A_m[k] = gamma * A_m[k-1] + (1.0 - gamma) * u_m[k-1]` for `k = 1..2259`.
  - **Component standardization `z(v)` (`B6`):** `z(v) = (v - np.mean(v)) / max(float(np.std(v, ddof=0)), 1e-12)`.
    - On offline `C1`, `C2`, `C3`: `z(v)` is computed over the **`T = 2000` evaluation window `idx`** (`200..2199`), then `y = (z(y_loc) + z(y_dist) + z(y_arch)) / sqrt(3)`.
    - On online `O1`, `O2`: `z(v)` is computed **separately within each `1000`-sample block** (Block 0: `idx_0 = 200..1199`; Block 1: `idx_1 = 1200..2199`), then `y_blk = (z(y_loc_blk) + z(y_dist_blk) + z(y_arch_blk)) / sqrt(3)`.
- **Offline benchmarks (`bench_idx = 0, 1, 2`):**
  1. **`C1_multiscale_white` (`bench_idx = 0`, `cal + primary`):** `m = 0, 1, 2, 3` all white.
     - `y_loc = tanh(2 u_0[idx-1] u_0[idx-3]) - tanh(2 u_1[idx-1] u_1[idx-3]) + tanh(2 u_2[idx-1] u_2[idx-3]) - tanh(2 u_3[idx-1] u_3[idx-3])` (intra-module `d = 0` nonlinear)
     - `y_dist = tanh(2 u_0[idx-3] u_2[idx-3]) + tanh(2 u_1[idx-4] u_3[idx-4])` (opposite-module `d = 2` nonlinear)
     - `y_arch = A_0[idx] - A_1[idx] + A_2[idx] - A_3[idx]` with `gamma = 0.96` (`tau = 25` steps).
  2. **`C2_multiscale_ar2` (`bench_idx = 1`, `cal + primary`):** `m = 0, 1, 2, 3` all AR(2).
     - `y_loc = tanh(2 u_0[idx-2] u_0[idx-5]) - tanh(2 u_1[idx-2] u_1[idx-5]) + tanh(2 u_2[idx-2] u_2[idx-5]) - tanh(2 u_3[idx-2] u_3[idx-5])`
     - `y_dist = tanh(2 u_0[idx-4] u_2[idx-4]) + tanh(2 u_1[idx-6] u_3[idx-6])`
     - `y_arch = A_0[idx] - A_1[idx] + A_2[idx] - A_3[idx]` with `gamma = 0.97` (`tau ≈ 33` steps).
  3. **`C3_untuned_stress` (`bench_idx = 2`, `UNTUNED primary generalization`):** Strictly in ascending channel order `m = 0`: AR(2), `m = 1`: white, `m = 2`: AR(2), `m = 3`: white.
     - `y_loc = tanh(2 u_0[idx-2] u_0[idx-4]) + tanh(2 u_2[idx-2] u_2[idx-4]) - tanh(2 u_1[idx-1] u_1[idx-3]) - tanh(2 u_3[idx-1] u_3[idx-3])`
     - `y_dist = tanh(2 u_0[idx-4] u_2[idx-4]) - tanh(2 u_1[idx-3] u_3[idx-3])`
     - `y_arch = A_0[idx] + A_2[idx] - A_1[idx] - A_3[idx]` with `gamma = 0.975` (`tau = 40` steps).
- **Online shift benchmarks (`bench_idx = 3, 4`; equal-block metric `eq = 0.5 * R2(blk0) + 0.5 * R2(blk1)`):**
  4. **`O1_online_shift_white` (`bench_idx = 3`, `cal Part B + primary`):** `m = 0, 1, 2, 3` all white (`gamma = 0.96`).
     - Block 0 (`idx_0 = 200..1199`): same formulas as `C1`.
     - Block 1 (`idx_1 = 1200..2199`): `y_loc` negated (`-y_loc_C1(idx_1)`), `y_dist = tanh(2 u_0[idx_1-5] u_2[idx_1-5]) - tanh(2 u_1[idx_1-6] u_3[idx_1-6])`, `y_arch = A_0[idx_1] + A_1[idx_1] - A_2[idx_1] - A_3[idx_1]`.
  5. **`O2_online_shift_ar2` (`bench_idx = 4`, `cal Part B + primary`):** `m = 0, 1, 2, 3` all AR(2) (`gamma = 0.97`).
     - Block 0 (`idx_0 = 200..1199`): same formulas as `C2`.
     - Block 1 (`idx_1 = 1200..2199`): `y_loc` negated (`-y_loc_C2(idx_1)`), `y_dist = tanh(2 u_0[idx_1-6] u_2[idx_1-6]) - tanh(2 u_1[idx_1-4] u_3[idx_1-4])`, `y_arch = A_0[idx_1] + A_1[idx_1] - A_2[idx_1] - A_3[idx_1]`.

---

## 4. Readout Equations (`B7`) & Calibration Protocol (`13101–13110` Only; `op*` & Tie-Break `B8`)

- **Exact readout equations (`B7` — NO intercept column in any readout; states are already causally centered):**
  - **Offline ridge (train `S[:900]`, gap `900..1099`, test `S[1100:]`, `lam = 1.0`):**
    `w = np.linalg.solve(Str.T @ Str + lam * np.eye(80), Str.T @ ytr)`, `yhat = Ste @ w`,
    `r2_scalar(yhat, y) = 1.0 - mean((y - yhat)^2) / max(mean((y - mean(y))^2), 1e-12)`.
  - **Online `fixed_kalman` (strictly predict-before-update, exact PF-J20 `8f82c33:src/pf_j20.py:250-261`):**
    ```
    w = zeros(80); P = eye(80)
    for t in range(2000):
        x = S[t]; yhat[t] = float(x @ w); e = float(y[t]) - yhat[t]
        P[diag] += q; Px = P @ x; gain = Px / (1.0 + float(x @ Px))
        w += gain * e; P -= outer(gain, Px)
    ```
  - **Online `cont_nlms` (firewalled `G3`, strictly predict-before-update, exact PF-J20 `8f82c33:src/pf_j20.py:262-268`):**
    ```
    w = zeros(80)
    for t in range(2000):
        x = S[t]; yhat[t] = float(x @ w); e = float(y[t]) - yhat[t]
        w += (mu * e / (1e-8 + float(x @ x))) * x
    ```
- **Operating-point tuple `op`, grid order, edge flags & tie-break (`B8`):**
  - `G_GRID = [0.50, 0.75, 0.90, 0.98, 1.05, 1.25]` (`6` values; `g_edge = (g_star in {0.50, 1.25})`).
  - `WS_GRID = [0.25, 0.50, 1.0]` (`3` values).
  - Exact deterministic enumeration order for `(op, g)` (`12 op × 6 g = 72` evals per arm):
    - Arms 1–3 (`carrier_hierarchy`, `carrier_inverted`, `unseparated_mixed`): `op = (win_scale, a_fast, a_arch)` enumerated as `for ws in [0.25, 0.50, 1.0]: for a_fast in [0.5, 1.0]: for a_arch in [0.02, 0.05]: for g in G_GRID:`.
    - Arms 4–6 (`single_ring1_tanh`, `single_global_tanh`, `single_global_linear`): `op = (win_scale, a)` enumerated as `for ws in [0.25, 0.50, 1.0]: for a in [0.10, 0.25, 0.50, 1.0]: for g in G_GRID:`.
    - Arm 7 (`single_slow_archive`): `op = (win_scale, a_arch)` enumerated as `for ws in [0.25, 0.50, 1.0]: for a_arch in [0.01, 0.02, 0.05, 0.10]: for g in G_GRID:`.
  - **Part A (Offline selection on `C1 + C2`, seeds `13101–13110`):** Maximize mean `0.5 * (R2_C1 + R2_C2)` subject to feasibility `mean_clip_frac <= 0.01` (if no point is feasible, fall back to unfiltered pool and log `cal_feasible = false`). Freeze `(op*, g*)` per arm.
  - **Part B (Online readout selection on `O1 + O2`, seeds `13101–13110`, at frozen `(op*, g*)`):**
    - `Q_ONLINE = [1e-5, 1e-4, 1e-3, 1e-2, 1e-1]` (`5` evals, maximize mean `0.5 * (O1_eq + O2_eq)` under `fixed_kalman`; `q_edge = (q_star in {1e-5, 1e-1})`).
    - `MU_ONLINE = [0.05, 0.1, 0.3, 0.5, 1.0]` (`5` evals, maximize mean `0.5 * (O1_eq + O2_eq)` under `cont_nlms`; `mu_edge = (mu_star in {0.05, 1.0})`).
  - **Tie-break rule (`B8`):** Strict `max` over the exact ascending enumeration order above — i.e., **first-encountered candidate wins on exact float64 ties** (prefers smaller `ws`, smaller leak rate, smaller `g`, smaller `q`, smaller `mu`).

---

## 5. Statistical Aggregation & Inference (`n = 40` Paired Seeds `13201–13240`)

- **Per-seed aggregates (`40`-element vectors):**
  - Offline primary aggregate: `R2_C1C2(s) = 0.5 * R2_C1(s) + 0.5 * R2_C2(s)`.
  - Online primary aggregate: `R2_O1O2(s) = 0.5 * R2_O1_eq(s) + 0.5 * R2_O2_eq(s)`.
  - Untuned generalization: `R2_C3(s)`.
- **Confidence intervals & p-values:** Seed-clustered paired Student `t_{39}` (`df = 39`, `ddof = 1`, `t_crit = 2.0226909200367604`) 95% CIs and exact closed-form two-sided `df = 39` p-values. Any directional superiority p-value entering `HB` is set to `1.0` whenever its point estimate is `<= 0.0`.

---

## 6. ONE Pre-Registered Primary Claim, Gates (`CS1–CS6` + `HB`) & Permanent Kill-Switch

**Primary claim (Paper 5 Discrete Multi-Role Carrier Assignment):** On `n = 40` fresh paired seeds `13201–13240` (`stream_base = 1510000`) at exact `1.000×` matched clocked MAC, `nnz(W) = 640`, `memory_floats`, `82`-eval calibration budget, and strict spatial input locality, **`carrier_hierarchy` solves the balanced multi-scale task AND beats all four single-carrier baselines AND beats both the identical-graph activation-swapped control (`carrier_inverted`) and the unseparated mixed-carrier control (`unseparated_mixed`) ONLY IF ALL 6 gates `CS1–CS6` AND top-level Holm-Bonferroni gate `HB` PASS (strict conjunction; zero falsifiers triggered)**:

- **`CS1` (Non-Degenerate Multi-Scale Solving Floor & Linearity Guard on `C1 + C2`):**
  **Triggers if:** `mean_s[R2_C1C2(s, carrier_hierarchy)] < 0.35` **OR** `CI_LB(R2_C1C2(carrier_hierarchy)) <= 0.30` **OR** `mean_clip_frac(C1+C2, carrier_hierarchy) > 0.01`.
- **`CS2` (Beats ALL Four Single-Carrier Baselines Offline on `C1 + C2`):**
  For each `b in {single_ring1_tanh, single_global_tanh, single_global_linear, single_slow_archive}`, define `Delta_b(s) = R2_C1C2(s, carrier_hierarchy) - R2_C1C2(s, b)`.
  **Triggers if**, for ANY `b`: `mean(Delta_b) < +0.03` **OR** `CI_LB(Delta_b) <= 0.0` **OR** the `n = 40` mean point estimate of `Delta_b` is `<= 0.0` on either `C1_multiscale_white` or `C2_multiscale_ar2`.
- **`CS3` (Pure Identical-Graph Activation-Swap Specificity — Beats `carrier_inverted` Offline on `C1 + C2`, `B2`):**
  Holding `W_hier`, `C_m` (intra-module slow archive), and all edge distances identical, define `Delta_inv(s) = R2_C1C2(s, carrier_hierarchy) - R2_C1C2(s, carrier_inverted)`.
  **Triggers if:** `mean(Delta_inv) < +0.02` **OR** `CI_LB(Delta_inv) <= 0.0` **OR** the `n = 40` mean point estimate of `Delta_inv` is `<= 0.0` on either `C1` or `C2`.
- **`CS4` (Hop-Distance Carrier Separation — Beats `unseparated_mixed` Offline on `C1 + C2`):**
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
- **If PF-J21 FAILS any gate (`CS1–CS6` or `HB`):** this tested `4`-module `N = 80` discrete carrier-division grid primary is **FAILED and permanently closed for this tested grid with NO retuning** of sub-bank ratios (`40/20/20`), edge budgets, `G_GRID`, `WS_GRID`, `a_fast`/`a_arch` grids, or `C1–C3`/`O1–O2` targets. Any surviving partial result (e.g., beating single-carrier baselines in `CS2` while failing `CS3`/`CS4`) is reported strictly as a narrowed post-failure observation — NEVER as a primary pass. Firewalled `G1–G4` CANNOT rescue a failed primary.

---

## 7. Firewalled Diagnostics Only (`G1–G4` — CANNOT Rescue Failed Primary)

- **`G1` (Component-Wise Subtask Decomposition on `C1–C3`, saved to `results/g1_component_trials.csv`):**
  Fits separate no-intercept offline ridge readouts (`lam = 1.0`) to `z(y_loc)`, `z(y_dist)`, and `z(y_arch)` individually across all 7 arms on `13201–13240`.
- **`G2` (Offline Ridge & Feature-Scale Sensitivity on `C1 + C2`, saved to `results/g2_ridge_sensitivity_trials.csv`):**
  Evaluates no-intercept ridge at `lam in {0.01, 0.1, 1.0, 10.0}` AND train-fit per-unit z-scored no-intercept ridge (`lam = 1.0`, `mu_tr`/`sd_tr` computed strictly on `S[:900]` with `ddof = 0`) across all 7 arms at frozen `(op*, g*)`.
- **`G3` (`cont_nlms` Online Pareto & Descriptive Ring Edge-Distance Summary in `results/online_trials.csv` & `summary.json`):**
  Reports `cont_nlms` (`1,440` MAC) vs `fixed_kalman` (`14,160` MAC) across all 7 arms on `O1 + O2`, plus the descriptive graph metrics `mean_edge_dist` and `nl_edge_dist_sum` (exact construction values listed in Section 2; graph-distance summaries only — NOT measured joules, hardware wiring, or photonics).
- **`G4` (Telemetry & Grid-Edge Disclosure in `calibration.json` & `summary.json`):**
  Logs `g_edge`, `q_edge`, `mu_edge`, `cal_feasible`, `n_feasible_points`, and per-sub-bank (`A`, `B`, `C`) `clip_frac` across all 7 arms.

---

## 8. Order of Execution & Protocol Deviation Rule (R2)

1. Wait for Jessica's explicit **yes** to commit and push **standalone amended `pf-j21-carrier-length-scale/PROTOCOL.md` only** to `main` (zero code, zero calibration/test seed runs). **STOP** for Dove's read-only pre-code re-audit.
2. **Hard governance gate:** Do **NOT** write code or touch any calibration/test seeds (`13101–13110` / `13201–13240`) until **BOTH** (a) Dove's formal pre-code **GO** has been received AND (b) Jessica gives her explicit **yes** after Dove's GO.
3. Implement `src/pf_j21.py` + `src/analyze.py`, verify seed-`13101` invariants (`nnz(W) == 640`, exact `k_in = 8`, `diag(W) == 0`, `rho(W) == 1.0`, exact `mean_edge_dist == 0.25` and `nl_edge_dist_sum == 0.0 / 160.0` on `W_hier` / `W_ring1`, exact unit-variance component balance), run calibration (`13101–13110`) + single confirmatory sweep (`13201–13240`) once, and report results to Jessica first (no push until her explicit yes).
4. **Protocol deviation rule (R2):** Any deviation from this frozen `PROTOCOL.md` during governance, implementation, calibration, execution, or analysis MUST be logged explicitly in `results/run_info.json` (`"deviations"`) and `README.md` with its exact scope and reason, reported prominently alongside the results, and **can NEVER turn a failed primary into a pass**. If a blocking bug requires changing any frozen equation, arm, schedule, seed, or gate, execution MUST halt for a standalone pre-run protocol amendment and Dove re-audit.

---

## 9. Not Claimed

Continuous physical carrier length-scale estimation, physical chemistry, silicon electronics, photonics, germanium optoelectronic seams, measured hardware energy/joules (graph edge-distance metrics in `G3` are descriptive only), consciousness, proof of Patterned Flow or Paper 5's physical carrier hierarchy, biological realism, reopening of PF-J14/PF-J17/PF-J18/PF-J19/PF-J20, or generalization beyond this toy simulated `4`-module `N = 80` spatial ring under 100% supervised error evaluation.
