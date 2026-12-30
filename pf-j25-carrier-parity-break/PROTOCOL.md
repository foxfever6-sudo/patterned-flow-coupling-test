# PF-J25 Protocol: Parity-Broken Carrier Division by Graph-Hop & Leak-Rate Assignment (Toy Simulated `N = 80` Spatial Ring)

**Status:** PRE-CODE PROTOCOL ONLY — **Pending Jessica explicit protocol push yes → Dove read-only pre-code audit GO → Jessica explicit implement/run yes.** Zero code written, zero calibration or test seeds touched (`17101–17110` / `17201–17240`).

**Motivation, Continuity, Terminology & Scope Boundary:**
- In PF-J21 (`b274d0a`, Paper 11 DOI `10.5281/zenodo.25777257`), the first repo test of Paper 5's discrete graph-hop and leak-rate carrier-role assignment failed `0/7` because all 7 arms used zero bias (`b_i = 0`) and odd activations (`tanh` / symmetric `clip(-10, 10)`), making every readout strictly odd (`h(-u) = -h(u)`) while both nonlinear target components (`y_loc`, `y_dist`, `2/3` of target variance) were strictly even. **PF-J21 remains permanently closed (`0/7` FAILED) for that zero-bias design.**
- **PF-J25 is a fresh, standalone pre-registered test** on completely disjoint seeds (`17101–17110` / `17201–17240`, `STREAM_BASE = 1910000`) that does **NOT** reopen, pool with, or reinterpret PF-J21 (or PF-J14, PF-J17–PF-J24). It breaks the exact odd/even parity symmetry across every `tanh` unit via a fixed per-seed static bias `b_i = 0.50 * b_base[i]` (proven to break parity cleanly in PF-J24 `F1`), adds a dedicated primary all-component parity-safety gate (`CP7`), and widens `G_GRID` and `Q_ONLINE` at matched calibration budget to reduce grid-edge pinning.
- **No scalar length-scale:** PF-J25 does **not** define, fit, or estimate a continuous physical or scalar carrier length-scale. "Carrier division" is strictly a label for the **pre-registered discrete graph-hop (`d in {0, 1, 2}`), activation, and leak-rate assignment** below. The `G3` edge-distance values are descriptive graph summaries only and cannot rescue a failed primary.
- **Exact resource matching:** All 7 arms are matched `1.000×` on `N = 80`, `nnz(W) = 640` (`k_in = 8`), `1,120` substrate clocked MAC/step (`14,160` locked `1×` `fixed_kalman`; `1,440` firewalled `cont_nlms`), `960` substrate memory floats, `72 + 6 + 5 = 83` calibration evaluations per arm, and strict spatial input locality.
- **Honest map/territory limit:** This tests an abstract discrete-time multi-role reservoir on synthetic `4`-channel scalar streams under clocked MAC/step accounting — **NOT** physical chemistry, silicon electronics, photonics, measured joules, biological tissue, consciousness, or proof of Patterned Flow.

---

## 1. Spatial Ring Geometry, Hop Terminology, Input Locality, Static Bias & Exact Wiring RNG

- **Dimensions & unitless hop distances:** `N = 80` units arranged in `M = 4` spatial modules `m in {0, 1, 2, 3}` on a 1D ring of circumference `4`, with `20` units per module (`m(i) = i // 20`, local index `loc(i) = i % 20`). Ring hop distance is `d(m, m') = min(|m - m'|, 4 - |m - m'|) in {0, 1, 2}`:
  - **`d = 0` (intra-module):** `m' == m`.
  - **`d = 1` (nearest-neighbor ring hop):** `m' in {(m - 1) % 4, (m + 1) % 4}`.
  - **`d = 2` (opposite-module / diameter hop):** `m' = (m + 2) % 4`.
  - **`d >= 1` (cross-module):** `d in {1, 2}`.
  - Inside each module `m`, units are partitioned into 3 fixed sub-banks:
    - `A_m = [20m + 0 .. 20m + 9]` (`10` units/module, `40` total),
    - `B_m = [20m + 10 .. 20m + 14]` (`5` units/module, `20` total),
    - `C_m = [20m + 15 .. 20m + 19]` (`5` units/module, `20` total).
- **Unified per-seed RNG streams (`STREAM_BASE = 1910000`):**
  Every per-seed parameter and benchmark draw uses an independent `np.random.default_rng(...)` stream under `STREAM_BASE = 1910000` (zero cross-arm RNG order coupling):
  - `w_in_base`: `np.random.default_rng(1910000 + seed * 37 + 1).standard_normal(80)` — shared identically across all 7 arms.
  - `b_base`: `np.random.default_rng(1910000 + seed * 37 + 2).standard_normal(80)` — shared identically across all 7 arms.
  - `W_global`: `np.random.default_rng(1910000 + seed * 37 + 3)` — shared identically across Arms 3, 5, 6, 7.
  - `W_hier`: `np.random.default_rng(1910000 + seed * 37 + 4)` — shared identically across Arms 1 and 2 (exact identical-graph activation swap).
  - `W_ring1`: `np.random.default_rng(1910000 + seed * 37 + 5)` — used by Arm 4 (`d <= 1` ring-neighbor baseline).
  - Benchmark streams (`bench_idx in {0, 1, 2, 3, 4}`): `np.random.default_rng(1910000 + seed * 37 + 100 + bench_idx * 131)`.
- **Strict spatial input locality (IDENTICAL across all 7 arms):**
  - Multi-channel spatial input `u[t] in R^4` (`u_0[t], u_1[t], u_2[t], u_3[t]`).
  - Precompute `w_in = win_scale * w_in_base` once per trial. Every unit `i` in module `m(i)` receives **only** its own module's scalar input `w_in[i] * u_{m(i)}[t]` (`nnz(W_in) = 80`, `80` MAC/step). Cross-module information travels **only** through recurrent edges in `W`.
- **Parity-breaking static bias vector `b in R^80` (IDENTICAL rule across all 7 arms):**
  - For every unit `i` with `tanh` activation: `b[i] = 0.50 * b_base[i]` (breaks odd symmetry `h(-u) = -h(u)` so even-parity products `u_a u_b` have nonzero quadratic response around `b[i]`).
  - For every unit `i` with piecewise-linear `clip(-10, 10)` activation: `b[i] = 0.0` (keeps linear transport/archive units strictly linear on `[-10, 10]` rather than pushing them toward clipping).
  - The `80`-float vector `b` is allocated uniformly across all 7 arms (`+ b[i]` is an addition, `0` extra MACs).
- **Exact deterministic wiring construction (`nnz(W) = 640`, exact `k_in = 8`, `diag(W) == 0`, `rho(W) = 1.0`):**
  For each matrix (`W_global`, `W_hier`, `W_ring1`), execute `while True:` using the **same continuing `rng` instance** (never reseeding on retry):
  1. Allocate `W = np.zeros((80, 80), dtype=float)`.
  2. Iterate `i` in strictly ascending order `0, 1, ..., 79` (`m = i // 20`, `loc = i % 20`), with each candidate source pool sorted in strictly ascending integer index order:
     - **`W_global`:** `[([j for j in range(80) if j != i], 8)]` (pool `79`).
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
  pre[t]   = g * (W @ h[t-1]) + w_in * u_mod[t] + b
  h_i[t]   = (1 - a_i) * h_i[t-1] + a_i * f_i(pre_i[t])
  m[t]     = 0.99 * m[t-1] + 0.01 * h[t]
  s[t]     = h[t] - m[t]            # recorded for t >= WASH -> S[0..T-1, 0..79]
  ```
  where `u_mod[t][i] = u[t, i // 20]`, and each unit's activation is either nonlinear `f_i(x) = tanh(x)` (with `b_i = 0.50 * b_base[i]`) or **piecewise-linear** `f_i(x) = clip(x, -10.0, 10.0)` (with `b_i = 0.0`; strictly linear on `[-10, 10]`, hard-clipped outside). For every arm containing piecewise-linear units, `clip_frac` counts the fraction of `(t, i)` steps (over all `WASH + T = 2200` steps and all piecewise-linear units in that arm; `0.0` for all-`tanh` arms) where `|pre_i[t]| > 10.0`, evaluated **before** applying `clip`. Per-sub-bank `clip_frac_A`, `clip_frac_B`, `clip_frac_C` are also logged in `G4` (`0.0` for `tanh` sub-banks).

---

## 2. Seven Arms (1 Primary + 2 Structural Controls + 4 Single-Carrier Baselines)

All 7 arms share `N = 80`, `nnz(W) = 640`, `k_in = 8`, `diag(W) = 0`, `rho(W) = 1.0`, identical `w_in_base`, identical `b_base`, identical causal centering, exact `1.000×` clocked MAC, exact `1.000×` `memory_floats`, and exact `1.000×` calibration budget (`72 + 6 + 5 = 83` evals).

1. **`carrier_hierarchy` (PRIMARY — Paper 5 parity-broken discrete role assignment, `W_hier`):**
   - `A_m` (`40` units, **fast biased `tanh`**, `a_i = a_fast`, `b_i = 0.50 * b_base[i]`): intra-module (`d = 0`) nonlinear carrier.
   - `B_m` (`20` units, **fast piecewise-linear `clip(-10, 10)`**, `a_i = 1.0`, `b_i = 0.0`): cross-module (`d in {1, 2}` + local `d = 0` write-in) bus carrier.
   - `C_m` (`20` units, **slow piecewise-linear `clip(-10, 10)`**, `a_i = a_arch`, `b_i = 0.0`): intra-module (`d = 0`) persistent archive carrier.
2. **`carrier_inverted` (Pure identical-graph activation-swap control, IDENTICAL `W_hier`):**
   - Shares the **exact same `W_hier` matrix** (same `640` edges, same weights, same local `d = 0` archive `C_m`) as Arm 1, swapping **only** the biased `tanh` vs zero-bias piecewise-linear activation between `A_m` (`d = 0`) and `B_m` (`d in {1, 2}`):
     - `A_m` (`40` units, **fast piecewise-linear `clip(-10, 10)`**, `a_i = a_fast`, `b_i = 0.0`),
     - `B_m` (`20` units, **fast biased `tanh`**, `a_i = 1.0`, `b_i = 0.50 * b_base[i]`),
     - `C_m` (`20` units, **slow piecewise-linear `clip(-10, 10)`**, `a_i = a_arch`, `b_i = 0.0`).
   - *Explicit scope note (per PF-J21 Dove `N3`):* Leak rates (`a_fast` on `A_m`, `1.0` on `B_m`) remain tied to bank position, so `CP3` tests where the biased `tanh` nonlinearity sits on `W_hier` rather than where timescales sit.
3. **`unseparated_mixed` (No-separation mixed-carrier control, `W_global`):**
   - Identical unit types and biases to Arm 1 (`A_m`: `40` fast biased `tanh` at `a_fast`; `B_m`: `20` fast piecewise-linear at `1.0`; `C_m`: `20` slow piecewise-linear at `a_arch`), wired uniformly across `{0..79} \ {i}` (`d in {0, 1, 2}`), with **zero hop-distance specialization**.
4. **`single_ring1_tanh` (Single-carrier `d <= 1` ring-neighbor biased `tanh` baseline, `W_ring1`):**
   - All `80` units are biased `tanh` (`a_i = a`, `b_i = 0.50 * b_base[i]`), wired with `6` intra-module (`d = 0`) + `2` nearest-neighbor (`d = 1`) edges/unit and **zero `d = 2` diameter shortcuts**.
5. **`single_global_tanh` (Single-carrier uniform global biased `tanh` baseline, `W_global`):**
   - All `80` units are biased `tanh` (`a_i = a`, `b_i = 0.50 * b_base[i]`), uniform global wiring across `{0..79} \ {i}`.
6. **`single_global_linear` (Single-carrier uniform global piecewise-linear baseline, `W_global`):**
   - All `80` units are piecewise-linear `clip(-10, 10)` (`a_i = a`, `b_i = 0.0`), uniform global wiring across `{0..79} \ {i}`.
7. **`single_slow_archive` (Single-carrier uniform global slow archive baseline, `W_global`):**
   - All `80` units are slow piecewise-linear `clip(-10, 10)` (`a_i = a_arch`, `b_i = 0.0`), uniform global wiring across `{0..79} \ {i}`.

### Exact Compute, Memory, Calibration & Analytical `G3` Wiring-Distance Accounting

| Quantity | Value | Exact Formula / Construction |
| :--- | :---: | :--- |
| Substrate clocked MAC/step (`1.000×` all 7 arms) | **`1,120`** | `640` (`W @ h`) + `80` (`g *`) + `80` (`w_in * u_mod`) + `160` (leaky blend) + `160` (EWMA centering); `+ b` is `0` MACs |
| Online `fixed_kalman` total MAC/step (`1.000×` all 7) | **`14,160`** | `1,120` sub + `13,040` locked `1×` `fixed_kalman` (`N = 80`) |
| Online `cont_nlms` total MAC/step (`G3`, `1.000×` all 7) | **`1,440`** | `1,120` sub + `320` `cont_nlms` (`N = 80`, `eps = 1e-8`) |
| `memory_floats` (offline / `fixed_kalman` / `cont_nlms`) | **`960` / `7,440` / `1,040`** | `640` (`W`) + `80` (`w_in`) + `80` (`b`) + `80` (`h`) + `80` (`m`), plus `6,480` (`P, w`) or `80` (`w`) |
| Calibration evaluations per arm (`1.000×` all 7) | **`72 + 6 + 5 = 83`** | Part A: `12 op × 6 g = 72`; Part B: `6 q + 5 mu` |
| `G3` `mean_edge_dist` by construction (descriptive) | `W_hier`, `W_ring1`: **`0.2500`** exact; `W_global`: **`80/79 ≈ 1.0127`** expected | `W_hier`: `20*(4*1 + 2*2)/640 = 160/640 = 0.25`; `W_ring1`: `80*2/640 = 0.25`; `W_global`: `(19*0+40*1+20*2)/79 = 80/79` |
| `G3` `nl_edge_dist_sum` (`tanh` incoming hops, descriptive) | Arm 1: **`0.0`**; Arm 2 & Arm 4: **`160.0`** exact; Arm 3: **`≈324.05`**; Arm 5: **`≈648.10`**; Arms 6–7: **`0.0`** | Sum of `d(m(i), m(j))` over incoming edges of `tanh` units `i` |

---

## 3. Benchmarks (`C1–C3` Offline + `O1–O2` Online; Exact Channel RNG & `ddof = 0` Standardization)

- **Seed & stream firewall (strictly disjoint from PF-J1..PF-J24):**
  - Calibration seeds: **`17101–17110`** (`10` seeds; seed `17101` is also used for pre-calibration structural invariants — harmless because it checks structure only; Part A uses `C1 + C2` offline ONLY; Part B uses `O1 + O2` online ONLY; **`C3_untuned_stress` is NEVER touched during calibration**).
  - Confirmatory test seeds: **`17201–17240`** (`n = 40` fresh paired seeds, evaluated once).
  - Fresh stream base: **`STREAM_BASE = 1910000`**. All `500` unique PF-J25 RNG IDs (across `50` seeds × `5` network streams + `5` benchmark streams) lie strictly in **`2,542,738 .. 2,548,504`** (strictly above PF-J24's top `2,411,504`, zero collisions).
- **Trajectory & evaluation indexing:** `L_TRAJ = 2260` (`WASH = 200`, `T = 2000`), `idx = np.arange(2000) + 200` (`200..2199`).
- **Exact channel RNG draw order & `ddof = 0` standardization:**
  For each benchmark (`bench_idx = 0..4`), initialize `rng = np.random.default_rng(1910000 + seed * 37 + 100 + bench_idx * 131)` and generate the `4` channels **strictly in ascending channel order `m = 0, 1, 2, 3`**, drawing `e_m = rng.standard_normal(2260)` once per channel:
  - **White channel:** `u_m = e_m` (no rescaling).
  - **AR(2) channel:** set `u_m = np.zeros(2260)`, for `k = 2..2259`: `u_m[k] = 1.2 * u_m[k-1] - 0.6 * u_m[k-2] + 0.7 * e_m[k]`, then divide over the **full `2260`-sample trajectory** by `max(float(np.std(u_m, ddof=0)), 1e-12)` (no mean subtraction).
  - **Slow local archive state (for decay `gamma`):** `A_m[0] = 0.0`, `A_m[k] = gamma * A_m[k-1] + (1.0 - gamma) * u_m[k-1]` for `k = 1..2259`.
  - **Component standardization `z(v)`:** `z(v) = (v - np.mean(v)) / max(float(np.std(v, ddof=0)), 1e-12)`.
    - On offline `C1`, `C2`, `C3`: `z(v)` is computed over the **`T = 2000` evaluation window `idx`** (`200..2199`), then `y = (z(y_loc) + z(y_dist) + z(y_arch)) / sqrt(3)`. Do **NOT** re-standardize combined `y` (exact unit-variance check applies to each of the 3 standardized components `z(y_loc)`, `z(y_dist)`, `z(y_arch)`).
    - On online `O1`, `O2`: `z(v)` is computed **separately within each `1000`-sample block** (Block 0: `idx_0 = 200..1199`; Block 1: `idx_1 = 1200..2199`), then `y_blk = (z(y_loc_blk) + z(y_dist_blk) + z(y_arch_blk)) / sqrt(3)` (no second re-standardization).
- **Offline benchmarks (`bench_idx = 0, 1, 2`):**
  1. **`C1_multiscale_white` (`bench_idx = 0`, `cal + primary`):** `m = 0, 1, 2, 3` all white.
     - `y_loc = tanh(2 u_0[idx-1] u_0[idx-3]) - tanh(2 u_1[idx-1] u_1[idx-3]) + tanh(2 u_2[idx-1] u_2[idx-3]) - tanh(2 u_3[idx-1] u_3[idx-3])` (intra-module `d = 0` even-parity nonlinear)
     - `y_dist = tanh(2 u_0[idx-3] u_2[idx-3]) + tanh(2 u_1[idx-4] u_3[idx-4])` (opposite-module `d = 2` even-parity nonlinear)
     - `y_arch = A_0[idx] - A_1[idx] + A_2[idx] - A_3[idx]` with `gamma = 0.96` (`tau = 25` steps).
  2. **`C2_multiscale_ar2` (`bench_idx = 1`, `cal + primary`):** `m = 0, 1, 2, 3` all AR(2).
     - `y_loc = tanh(2 u_0[idx-2] u_0[idx-5]) - tanh(2 u_1[idx-2] u_1[idx-5]) + tanh(2 u_2[idx-2] u_2[idx-5]) - tanh(2 u_3[idx-2] u_3[idx-5])`
     - `y_dist = tanh(2 u_0[idx-4] u_2[idx-4]) + tanh(2 u_1[idx-6] u_3[idx-6])`
     - `y_arch = A_0[idx] - A_1[idx] + A_2[idx] - A_3[idx]` with `gamma = 0.97` (`tau ≈ 33` steps).
  3. **`C3_untuned_stress` (`bench_idx = 2`, `UNTUNED primary generalization`):** Strictly in ascending channel order `m = 0`: AR(2), `m = 1`: white, `m = 2`: AR(2), `m = 3`: white.
     - `y_loc = tanh(2 u_0[idx-2] u_0[idx-4]) + tanh(2 u_2[idx-2] u_2[idx-4]) - tanh(2 u_1[idx-1] u_1[idx-3]) - tanh(2 u_3[idx-1] u_3[idx-3])`
     - `y_dist = tanh(2 u_0[idx-4] u_2[idx-4]) - tanh(2 u_1[idx-3] u_3[idx-3])`
     - `y_arch = A_0[idx] + A_2[idx] - A_1[idx] - A_3[idx]` with `gamma = 0.975` (`tau = 40` steps).
- **Online shift benchmarks (`bench_idx = 3, 4`):**
  Each block's `R²` is computed over **all `1,000` samples of that block** (`0..999` and `1000..1999`, with no extra burn-in slice), and `eq = 0.5 * R2(blk0) + 0.5 * R2(blk1)`:
  4. **`O1_online_shift_white` (`bench_idx = 3`, `cal Part B + primary`):** `m = 0, 1, 2, 3` all white (`gamma = 0.96`).
     - Block 0 (`idx_0 = 200..1199`): same formulas as `C1`.
     - Block 1 (`idx_1 = 1200..2199`): `y_loc` negated (`-y_loc_C1(idx_1)`), `y_dist = tanh(2 u_0[idx_1-5] u_2[idx_1-5]) - tanh(2 u_1[idx_1-6] u_3[idx_1-6])`, `y_arch = A_0[idx_1] + A_1[idx_1] - A_2[idx_1] - A_3[idx_1]`.
  5. **`O2_online_shift_ar2` (`bench_idx = 4`, `cal Part B + primary`):** `m = 0, 1, 2, 3` all AR(2) (`gamma = 0.97`).
     - Block 0 (`idx_0 = 200..1199`): same formulas as `C2`.
     - Block 1 (`idx_1 = 1200..2199`): `y_loc` negated (`-y_loc_C2(idx_1)`), `y_dist = tanh(2 u_0[idx_1-6] u_2[idx_1-6]) - tanh(2 u_1[idx_1-4] u_3[idx_1-4])`, `y_arch = A_0[idx_1] + A_1[idx_1] - A_2[idx_1] - A_3[idx_1]`.

---

## 4. Readout Equations & Calibration Protocol (`17101–17110` Only; `op*` & Tie-Break)

- **Exact readout equations (NO intercept column in any readout; states are already causally centered):**
  - **Offline ridge (train `S[:900]`, gap `900..1099`, test `S[1100:]`, `lam = 1.0`):**
    `w = np.linalg.solve(Str.T @ Str + lam * np.eye(80), Str.T @ ytr)`, `yhat = Ste @ w`,
    `r2_scalar(yhat, y) = 1.0 - mean((y - yhat)^2) / max(mean((y - mean(y))^2), 1e-12)`.
  - **Online `fixed_kalman` (strictly predict-before-update):**
    ```
    w = zeros(80); P = eye(80)
    for t in range(2000):
        x = S[t]; yhat[t] = float(x @ w); e = float(y[t]) - yhat[t]
        P[diag] += q; Px = P @ x; gain = Px / (1.0 + float(x @ Px))
        w += gain * e; P -= outer(gain, Px)
    ```
  - **Online `cont_nlms` (firewalled `G3`, strictly predict-before-update):**
    ```
    w = zeros(80)
    for t in range(2000):
        x = S[t]; yhat[t] = float(x @ w); e = float(y[t]) - yhat[t]
        w += (mu * e / (1e-8 + float(x @ x))) * x
    ```
- **Operating-point tuple `op`, widened grids, edge flags & tie-break (`83` evals/arm):**
  - `G_GRID = [0.35, 0.60, 0.85, 0.98, 1.15, 1.40]` (`6` values — widened at both ends relative to PF-J21 `[0.50..1.25]` to reduce edge pinning; `g_edge = (g_star in {0.35, 1.40})`).
  - `WS_GRID = [0.25, 0.50, 1.0]` (`3` values).
  - Exact deterministic enumeration order for `(op, g)` (`12 op × 6 g = 72` evals per arm):
    - Arms 1–3 (`carrier_hierarchy`, `carrier_inverted`, `unseparated_mixed`): `op = (win_scale, a_fast, a_arch)` enumerated as `for ws in [0.25, 0.50, 1.0]: for a_fast in [0.5, 1.0]: for a_arch in [0.02, 0.05]: for g in G_GRID:`.
    - Arms 4–6 (`single_ring1_tanh`, `single_global_tanh`, `single_global_linear`): `op = (win_scale, a)` enumerated as `for ws in [0.25, 0.50, 1.0]: for a in [0.10, 0.25, 0.50, 1.0]: for g in G_GRID:`.
    - Arm 7 (`single_slow_archive`): `op = (win_scale, a_arch)` enumerated as `for ws in [0.25, 0.50, 1.0]: for a_arch in [0.01, 0.02, 0.05, 0.10]: for g in G_GRID:`.
  - **Part A (Offline selection on `C1 + C2`, seeds `17101–17110`):** Maximize mean `0.5 * (R2_C1 + R2_C2)` subject to feasibility `mean_clip_frac <= 0.01` (if no point is feasible, fall back to unfiltered pool and log `cal_feasible = false`). Freeze `(op*, g*)` per arm.
  - **Part B (Online readout selection on `O1 + O2`, seeds `17101–17110`, at frozen `(op*, g*)`):**
    - `Q_ONLINE = [1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 0.5]` (`6` evals — widened upper end to `0.5` to reduce Kalman edge pinning; maximize mean `0.5 * (O1_eq + O2_eq)` under `fixed_kalman`; `q_edge = (q_star in {1e-5, 0.5})`).
    - `MU_ONLINE = [0.05, 0.1, 0.3, 0.5, 1.0]` (`5` evals; maximize mean `0.5 * (O1_eq + O2_eq)` under `cont_nlms`; `mu_edge = (mu_star in {0.05, 1.0})`).
  - **Tie-break rule:** Strict `max` over the exact ascending enumeration order above — **first-encountered candidate wins on exact float64 ties**.

---

## 5. Statistical Aggregation & Inference (`n = 40` Paired Seeds `17201–17240`)

- **Per-seed aggregates (`40`-element vectors):**
  - Offline primary aggregate: `R2_C1C2(s) = 0.5 * R2_C1(s) + 0.5 * R2_C2(s)`.
  - Component-wise primary aggregate (`CP7`): for each `c in {loc, dist, arch}`, `R2_comp_c(s) = 0.5 * R2_C1_c(s) + 0.5 * R2_C2_c(s)`.
  - Online primary aggregate: `R2_O1O2(s) = 0.5 * R2_O1_eq(s) + 0.5 * R2_O2_eq(s)`.
  - Untuned generalization: `R2_C3(s)`.
- **Confidence intervals & directional `HB` p-value rule:** Seed-clustered paired Student `t_{39}` (`df = 39`, `ddof = 1`, `t_crit = 2.0226909200367604`) 95% CIs and exact closed-form odd-df (`df = 39`) two-sided p-values. Every directional p-value entering `HB` is **`p_dir = 1.0` whenever `mean <= 0.0`**, and **`p_dir = p_two_sided`** whenever `mean > 0.0`.
- **Leave-one-seed-out (LOSO) stability check:** `src/analyze.py` evaluates all `40` `n = 39` subsets (`df = 38`, `t_crit = 2.024394163911969`) across **ALL `8` primary gates (`CP1–CP7` AND `HB`)** and logs any flip in `summary.json`.

---

## 6. ONE Pre-Registered Primary Claim, Gates (`CP1–CP7` + `HB`) & Permanent Kill-Switch

**Primary claim (Parity-Broken Discrete Multi-Role Carrier Assignment):** On `n = 40` fresh paired seeds `17201–17240` (`STREAM_BASE = 1910000`) at exact `1.000×` matched clocked MAC (`1,120` substrate / `14,160` `fixed_kalman`), `nnz(W) = 640`, `960` substrate memory floats, `83`-eval calibration budget, strict spatial input locality, and uniform parity-breaking bias (`b_i = 0.50 * b_base[i]` on every `tanh` unit), **`carrier_hierarchy` solves all three spatial/temporal target components AND beats all four single-carrier baselines AND beats both the identical-graph activation-swapped control (`carrier_inverted`) and the unseparated mixed-carrier control (`unseparated_mixed`) ONLY IF ALL 7 gates `CP1–CP7` AND top-level Holm-Bonferroni gate `HB` PASS (strict conjunction; zero falsifiers triggered)**:

- **`CP1` (Non-Degenerate Multi-Scale Solving Floor & Clipping Guard on `C1 + C2`):**
  **Triggers if:** `mean_s[R2_C1C2(s, carrier_hierarchy)] < 0.40` **OR** `CI_LB(R2_C1C2(carrier_hierarchy)) <= 0.35` **OR** `mean_clip_frac(C1+C2, carrier_hierarchy) > 0.01`.
- **`CP2` (Beats ALL Four Single-Carrier Baselines Offline on `C1 + C2`):**
  For each `b in {single_ring1_tanh, single_global_tanh, single_global_linear, single_slow_archive}`, define `Delta_b(s) = R2_C1C2(s, carrier_hierarchy) - R2_C1C2(s, b)`.
  **Triggers if**, for ANY `b`: `mean(Delta_b) < +0.03` **OR** `CI_LB(Delta_b) <= 0.0` **OR** the `n = 40` mean point estimate of `Delta_b` is `<= 0.0` on either `C1_multiscale_white` or `C2_multiscale_ar2`.
- **`CP3` (Pure Identical-Graph Activation-Swap Specificity — Beats `carrier_inverted` Offline on `C1 + C2`):**
  Holding `W_hier`, `C_m` (intra-module slow archive), and all edge distances identical (disclosing that leak rates stay with bank position), define `Delta_inv(s) = R2_C1C2(s, carrier_hierarchy) - R2_C1C2(s, carrier_inverted)`.
  **Triggers if:** `mean(Delta_inv) < +0.02` **OR** `CI_LB(Delta_inv) <= 0.0` **OR** the `n = 40` mean point estimate of `Delta_inv` is `<= 0.0` on either `C1` or `C2`.
- **`CP4` (Hop-Distance Carrier Separation — Beats `unseparated_mixed` Offline on `C1 + C2`):**
  Define `Delta_unsep(s) = R2_C1C2(s, carrier_hierarchy) - R2_C1C2(s, unseparated_mixed)`.
  **Triggers if:** `mean(Delta_unsep) < +0.02` **OR** `CI_LB(Delta_unsep) <= 0.0` **OR** the `n = 40` mean point estimate of `Delta_unsep` is `<= 0.0` on either `C1` or `C2`.
- **`CP5` (Untuned Offline Generalization on `C3_untuned_stress`):**
  For each comparator `k` among the `6` other arms, define `Delta_C3_k(s) = R2_C3(s, carrier_hierarchy) - R2_C3(s, k)`.
  **Triggers if:** `mean_s[R2_C3(s, carrier_hierarchy)] < 0.30` **OR** `mean_clip_frac(C3, carrier_hierarchy) > 0.02` **OR** for ANY `b in {4 single-carrier baselines}`, `mean(Delta_C3_b) < +0.02` **OR** `CI_LB(Delta_C3_b) <= 0.0` **OR** for EITHER `c in {carrier_inverted, unseparated_mixed}`, `mean(Delta_C3_c) <= 0.0` (point estimate) **OR** `CI_LB(Delta_C3_c) <= 0.0`.
- **`CP6` (Online Prequential Transfer under Locked `1×` `fixed_kalman` on `O1 + O2`):**
  **Triggers if:** `mean_s[R2_O1O2(s, carrier_hierarchy)] < 0.25` **OR** `CI_LB(R2_O1O2(carrier_hierarchy)) <= 0.20` **OR** for ANY `b in {4 single-carrier baselines}`, `mean(R2_O1O2(hier) - R2_O1O2(b)) < +0.02` **OR** `CI_LB <= 0.0` **OR** for EITHER `c in {carrier_inverted, unseparated_mixed}`, `mean(R2_O1O2(hier) - R2_O1O2(c)) < -0.01` **OR** `CI_LB <= -0.01` (online non-inferiority).
- **`CP7` (Parity-Safe All-Component Solving Guard on `C1 + C2`):**
  Fit separate no-intercept offline ridge readouts (`lam = 1.0`) to `z(y_loc)`, `z(y_dist)`, and `z(y_arch)` individually on `carrier_hierarchy` across `17201–17240`.
  **Triggers if**, for ANY `c in {loc, dist, arch}`: `mean(R2_comp_c(carrier_hierarchy)) < 0.15` **OR** `CI_LB(R2_comp_c(carrier_hierarchy)) <= 0.10`.
- **`HB` (Separate Top-Level Holm-Bonferroni Gate, `alpha = 0.05`):**
  Holm-Bonferroni step-down across the `5` directional superiority p-values (`p_dir`, Section 5):
  - `p_CP2 = max_{b in 4 single-carrier baselines} p_dir(Delta_b)`
  - `p_CP3 = p_dir(Delta_inv)`
  - `p_CP4 = p_dir(Delta_unsep)`
  - `p_CP5 = max_{k in all 6 comparators} p_dir(Delta_C3_k)`
  - `p_CP6 = max_{b in 4 single-carrier baselines} p_dir(Delta_O1O2_b)`
  ALL `5` adjusted p-values MUST satisfy `p_adj < 0.05`.

### Permanent Kill-Switch / No-Retune Closeout Rule
- **If PF-J25 FAILS any gate (`CP1–CP7` or `HB`):** this tested parity-broken `4`-module `N = 80` discrete carrier-division grid primary is **FAILED and permanently closed for this tested grid with NO retuning** of sub-bank ratios (`40/20/20`), `b_scale` (`0.50`), edge budgets, `G_GRID`, `WS_GRID`, `a_fast`/`a_arch` grids, `Q_ONLINE`, or `C1–C3`/`O1–O2` targets (`kill_switch_executed: true`). Any surviving partial result (e.g., beating single-carrier baselines in `CP2` while failing `CP3` or `CP4`) is reported strictly as a narrowed post-failure observation — NEVER as a primary pass. Firewalled `G1–G4` CANNOT rescue a failed primary.

---

## 7. Firewalled Diagnostics Only (`G1–G4` — CANNOT Rescue Failed Primary)

- **`G1` (Component-Wise Subtask Decomposition on `C1–C3`, saved to `results/g1_component_trials.csv`):**
  Fits separate no-intercept offline ridge readouts (`lam = 1.0`) to `z(y_loc)`, `z(y_dist)`, and `z(y_arch)` individually across all 7 arms on `17201–17240` (`2,520` rows), verifying parity-breaking across all biased-`tanh` arms and isolating where hop-distance specialization acts.
- **`G2` (Offline Ridge & Feature-Scale Sensitivity on `C1 + C2`, saved to `results/g2_ridge_sensitivity_trials.csv`):**
  Evaluates no-intercept ridge at `lam in {0.01, 0.1, 1.0, 10.0}` AND train-fit per-unit z-scored no-intercept ridge (`lam = 1.0`, `mu_tr`/`sd_tr` computed strictly on `S[:900]` with `ddof = 0` and `max(sd_tr, 1e-12)` guard) across all 7 arms at frozen `(op*, g*)` (`2,800` rows).
- **`G3` (`cont_nlms` Online Pareto & Descriptive Ring Edge-Distance Summary in `results/online_trials.csv` & `summary.json`):**
  Reports `cont_nlms` (`1,440` MAC) vs `fixed_kalman` (`14,160` MAC) across all 7 arms on `O1 + O2`, plus descriptive graph metrics `mean_edge_dist` and `nl_edge_dist_sum` (exact construction values listed in Section 2; graph-distance summaries only — NOT measured joules, hardware wiring, or photonics).
- **`G4` (Telemetry & Grid-Edge Disclosure in `calibration.json` & `summary.json`):**
  Logs `g_edge`, `q_edge`, `mu_edge`, `cal_feasible`, `n_feasible_points`, and per-sub-bank (`A`, `B`, `C`) `clip_frac` across all 7 arms.

---

## 8. Order of Execution & Protocol Deviation Rule (R2)

1. Wait for Jessica's explicit **yes** to commit and push **standalone `pf-j25-carrier-parity-break/PROTOCOL.md` only** to `main` (zero code, zero seed runs). **STOP** for Dove's read-only pre-code audit.
2. **Hard governance gate:** Do **NOT** write code or touch any calibration/test seed (`17101–17110` / `17201–17240`) until **BOTH** (a) Dove's formal pre-code **GO** has been received AND (b) Jessica gives her explicit **yes** after Dove's GO.
3. Implement `src/pf_j25.py` + `src/analyze.py`, verify seed-`17101` structural invariants (`nnz(W) == 640`, exact `k_in = 8`, `diag(W) == 0`, `rho(W) == 1.0` on `W_global`, `W_hier`, `W_ring1`; exact `mean_edge_dist == 0.25` on `W_hier` and `W_ring1`; exact per-arm `nl_edge_dist_sum`: Arm 1 `= 0.0`, Arm 2 `= 160.0`, Arm 4 `= 160.0`, Arms 6–7 `= 0.0`; exact `ddof = 0` unit variance on each of the 3 standardized target components `z(y_loc)`, `z(y_dist)`, `z(y_arch)`; zero NaN/Inf), run calibration (`17101–17110`) + single confirmatory sweep (`17201–17240`) once, and report results to Jessica first (no push until her explicit yes).
4. **Protocol deviation rule (R2):** Any deviation from this frozen `PROTOCOL.md` during governance, implementation, calibration, execution, or analysis MUST be logged explicitly in `results/run_info.json` (`"deviations"`) and `README.md` with its exact scope and reason, reported prominently alongside the results, and **can NEVER turn a failed primary into a pass**. If a blocking bug requires changing any frozen equation, arm, schedule, seed, or gate, execution MUST halt for a standalone pre-run protocol amendment and Dove re-audit.

---

## 9. Not Claimed

Continuous physical carrier length-scale estimation, physical chemistry, silicon electronics, photonics, measured hardware energy/joules (graph edge-distance metrics in `G3` are descriptive only), consciousness, proof of Patterned Flow or Paper 5's physical carrier hierarchy, biological realism, reopening of PF-J14 or PF-J17–PF-J24, or generalization beyond this toy simulated parity-broken `4`-module `N = 80` spatial ring under `100%` supervised scalar evaluation.
