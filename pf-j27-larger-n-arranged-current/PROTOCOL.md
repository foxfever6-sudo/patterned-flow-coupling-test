# PF-J27 Protocol: Larger-`N` Arranged-Current Flow vs Shuffled, Bidirectional, Global-Input & Small-`N` Controls (Toy Simulated `N = 320` vs `N = 80` Reservoirs)

**Status:** PRE-CODE PROTOCOL ONLY — **Pending Jessica explicit protocol push yes → Dove read-only pre-code audit GO → Jessica explicit implement/run yes.** Zero code written, zero calibration or test seeds touched (`19101–19110` / `19201–19240`).

**Motivation, Operational Definition & Hard Non-Reopening Firewall:**
- In our earliest break-test ablation (`Ablation F6`, `N = 120`, 1D delay), shuffling the recurrent matrix `W` had negligible effect (`Shuffled-W = 0.928` vs `0.930`), leaving "specific wiring topology" unsupported in Section 7 of the Reference Architecture ledger. Meanwhile, all subsequent structured-substrate tests (PF-J20–PF-J26) stayed at small scale (`N = 80` or `N_s = 48`).
- **Explicit operational definition of "arranged current" (no scalar proxy, no fitted topology):** In PF-J27, *"arranged current"* refers strictly to a pre-registered discrete-time recurrent flow matrix `W_arranged` on a `20`-stage directed ring (`L = 20` stages, `d = N / 20` units per stage) in which `4` of each unit's `k_in = 8` incoming recurrent edges form an exact norm-conserving (`4×4` Walsh-Hadamard `H_4 / 2`) directed forward-transport operator from stage `(s - 1) mod 20` to stage `s`, paired with `3` intra-stage local mixing edges (`s -> s`) and `1` half-ring return/skip edge (`(s - 10) mod 20 -> s`), fed by `4` disjoint input currents injected at Stage `0`. Flow-coherence statistics in `D3` are strictly descriptive and firewalled.
- **What PF-J27 tests:** Whether scaling this arranged-current architecture `4×` to **`N = 320`** (`L = 20 × d = 16`, `nnz(W) = 2,560`) beats:
  1. an exact-weight shuffled control (`shuffled_current_n320`, same `N = 320`, `k_in = 8`, `nnz(W) = 2,560`, Stage-0 `W_in`, `b`, `rho = 1.0`),
  2. an undirected spatial control (`bidirectional_sym_n320`, same `20`-stage geometry, `k_in = 8`, Stage-0 `W_in`, `b`, `rho = 1.0`, removing current directionality),
  3. a standard unhandicapped global-input random reservoir (`random_global_n320`, `N = 320`, `k_in = 8`, `nnz(W) = 2,560`, `rho = 1.0`, global `W_in` across all `320` units with matched per-unit input variance `0.25`), and
  4. exhibits genuine **`larger-N` scaling** over its `4×`-smaller `N = 80` twin (`arranged_current_n80`, `L = 20 × d = 4`, `nnz(W) = 640`) including a positive `2 × 2` arrangement-by-scale interaction `(arranged_n320 - shuffled_n320) - (arranged_n80 - shuffled_n80)`.
- **Explicit Assay-Validity Positive Control (`AC0`):** Before any claim (pass or fail) is made on `arranged_current_n320`, a pure linear orthogonal `20`-stage forward shift-chain (`linear_shift_pos_ctrl_n320`) vs its exact-weight shuffled linear twin (`linear_shift_shuffled_n320`) MUST pass `AC0` on the linear multi-lag transport probe (`y_lin_lag`).
- **Exact identical calibration geometry & audit-grade logging:** All `6` `tanh` arms (`Arms 1–6`) receive the **100% identical** calibration grids (`15` offline `g` values + `9` online `mu` values = `24` distinct evaluations/arm, zero search-geometry asymmetry). Every evaluated configuration score is saved to `results/calibration_scores.csv`; `cal_evals_total` and `cal_evals_distinct` are computed as live runtime tallies (not hardcoded constants); `cal_seeds` and `test_seeds` are logged as full explicit integer lists.
- **Strictly does NOT reopen closed studies:** PF-J14 (`3×` decoupled Kalman), PF-J15–PF-J17 (`H1–H5` harmonic/hybrid), PF-J18 (`Z1–Z6` monolithic hybrid switching), PF-J19 (`M1–M6` retention-by-freezing), PF-J20 (tested hard-reset LIF grid), PF-J21 & PF-J25 (tested `4`-module `N = 80` carrier-division spatial rings), PF-J22 & PF-J23 (coupling-transition hysteresis), PF-J24 (cross-equation recurrent coupling), and PF-J26 (`N_s = 48` matched-tuning Hedge) remain closed.
- **Honest map/territory limit:** Strictly simulated discrete-time toy `tanh` / piecewise-linear recurrent networks (`D_in = 4`, `D_out = 1`) under clocked MAC/step accounting — **NOT** physical electrical circuits, Maxwell fields, measured joules, biological tissue, consciousness, or proof of Patterned Flow.

---

## 1. Stage Geometry, Parity-Breaking Bias, Exact Matrix Constructors & Injective RNG Firewall

- **Stage geometry (`L = 20` ordered stages on a directed ring):**
  - Larger-`N` scale (`N = 320`): `L = 20` stages `s in {0, 1, ..., 19}`, `d = 16` units per stage (`stage(i) = i // 16`, `pos(i) = i % 16`).
  - Small-`N` scale (`N = 80`): `L = 20` stages `s in {0, 1, ..., 19}`, `d = 4` units per stage (`stage(i) = i // 4`, `pos(i) = i % 4`).
- **Fixed orthogonal building blocks:**
  - `H_4 = [[1, 1, 1, 1], [1, -1, 1, -1], [1, 1, -1, -1], [1, -1, -1, 1]] / 2.0` (`H_4^T H_4 = I_4`, exact `4` nonzeros/row).
  - `H_2 = [[1, 1], [1, -1]] / sqrt(2.0)` (`H_2^T H_2 = I_2`, exact `2` nonzeros/row).
- **Pre-registered component weights (`wf^2 + wl^2 + ws^2 = 1.0`):**
  `wf = sqrt(0.60)`, `wl = sqrt(0.30)`, `ws = sqrt(0.10)`.
- **Injective per-seed RNG firewall (`STREAM_BASE = 2110000`):**
  - Calibration + structural-check seeds: `19101..19110` (`10` seeds; seed `19101` used for pre-calibration structural invariant verification).
  - Paired confirmatory test seeds: `19201..19240` (`n = 40` seeds).
  - Every stream uses `np.random.default_rng(2110000 + seed * 100 + tag)`:
    - Architecture tags `tag in {1, 2, ..., 10}` (defined below).
    - Benchmark tags `tag = 20 + bench_idx` for `bench_idx in {0, 1, 2, 3, 4}` (`A1, A2, A3, O1, O2`).
  - Across `50` seeds × `15` tags = **`750` provably injective unique RNG IDs strictly in `4,020,101 .. 4,034,024`** (`min > 2,685,242`, zero overlap with PF-J1..PF-J26, zero collisions possible since `1 <= tag <= 24 < 100`).
- **Exact deterministic input weights `W_in` & parity-breaking bias `b`:**
  - **`tag = 1` (`N = 320` Stage-0 `W_in` & shared bias `b_320`):**
    1. Allocate `W_in_320_s0 = zeros((320, 4))`. For `c` in `0, 1, 2, 3` (ascending): draw `W_in_320_s0[4*c : 4*(c+1), c] = 0.50 * rng.standard_normal(4)` (`16` nonzeros total, `4` disjoint Stage-0 units per channel, input variance `0.25` per driven unit).
    2. Draw `b_320 = 0.40 * rng.standard_normal(320)` (shared across all `N = 320` `tanh` Arms `1–4`; breaks odd/even parity symmetry so even-parity nonlinear terms are learnable).
  - **`tag = 6` (`N = 80` Stage-0 `W_in` & shared bias `b_80`):**
    1. Allocate `W_in_80_s0 = zeros((80, 4))`. For `c` in `0, 1, 2, 3` (ascending): draw `W_in_80_s0[c, c] = 0.50 * float(rng.standard_normal())` (`4` nonzeros total, `1` disjoint Stage-0 unit per channel, identical input variance `0.25` per driven unit).
    2. Draw `b_80 = 0.40 * rng.standard_normal(80)` (shared across `N = 80` `tanh` Arms `5–6`).
- **Exact deterministic recurrent matrix constructors (`diag(W) == 0`, exact `k_in`, exact `rho(W) = 1.0`):**
  For every matrix below, execute `while True:` using the **same continuing `rng` instance** (never reseeding on retry) until `rho = max(abs(eigvals(W))) >= 1e-6`, then set `W = W / rho`:
  1. **`W_arranged_320` (`tag = 2`, `N = 320`, `d = 16`, `k_in = 8`, `nnz = 2,560`) and `W_arranged_80` (`tag = 7`, `N = 80`, `d = 4`, `k_in = 8`, `nnz = 640`):**
     Allocate `W = zeros((N, N))`. For `s` in `0, 1, ..., 19` (`r0 = s * d`, `p0 = ((s - 1) % 20) * d`, `k0 = ((s - 10) % 20) * d`):
     - Forward orthogonal transport (`k_fwd = 4`): draw `perm = rng.permutation(d)`. For `blk` in `0 .. (d // 4) - 1`: set `W[np.ix_(r0 + arange(4*blk, 4*blk+4), p0 + perm[4*blk : 4*blk+4])] = wf * H_4`.
     - Local intra-stage mixing (`k_loc = 3`): for `u` in `0 .. d - 1`: sorted pool `pool = [j for j in range(d) if j != u]`; draw `js = rng.choice(pool, size=3, replace=False)` then `vals = rng.standard_normal(3)`; set `vals = vals / max(norm(vals), 1e-12) * wl`; assign `W[r0 + u, r0 + js] = vals`.
     - Half-ring skip/return (`k_skip = 1`): draw `skip_perm = rng.permutation(d)`, then `signs = rng.choice([-1.0, 1.0], size=d)`; for `u` in `0 .. d - 1`: set `W[r0 + u, k0 + skip_perm[u]] = ws * signs[u]`.
  2. **`W_shuffled_320` (`tag = 3`, from normalized `W_arranged_320`) and `W_shuffled_80` (`tag = 8`, from normalized `W_arranged_80`):**
     Allocate `W = zeros((N, N))`. For `i` in `0 .. N - 1`: extract the `8` nonzero entries of row `i` of the already `rho`-normalized `W_arranged` in ascending column-index order `nz = W_arranged[i, W_arranged[i] != 0.0]`, build sorted off-diagonal pool `pool = [j for j in range(N) if j != i]`, draw `cols = rng.choice(pool, size=8, replace=False)`, and assign `W[i, cols] = nz`. Rescale to `rho(W) = 1.0`.
  3. **`W_bidir_320` (`tag = 4`, `N = 320`, `d = 16`, `k_in = 8`, `nnz = 2,560`):**
     Identical to `W_arranged_320` except the `4` forward `H_4` edges are replaced by balanced undirected transport (`2` forward from `(s - 1) % 20` + `2` backward from `(s + 1) % 20`): for `s` in `0 .. 19` (`n0 = ((s + 1) % 20) * d`):
     - Draw `perm_p = rng.permutation(d)`, then `perm_n = rng.permutation(d)`.
     - For `blk` in `0 .. (d // 2) - 1`: assign `(wf / sqrt(2.0)) * H_2` onto `(r0 + [2*blk, 2*blk+1], p0 + perm_p[2*blk : 2*blk+2])` and `(wf / sqrt(2.0)) * H_2` onto `(r0 + [2*blk, 2*blk+1], n0 + perm_n[2*blk : 2*blk+2])`.
     - Local (`k_loc = 3`) and skip (`k_skip = 1`) draws proceed in the exact same order as `W_arranged_320`. Rescale to `rho(W) = 1.0`.
  4. **`W_random_global_320` & `W_in_320_global` (`tag = 5`, `N = 320`, `k_in = 8`, `nnz = 2,560`):**
     - First draw `W_in_320_global = 0.25 * rng.standard_normal((320, 4))` (outside the `while True` loop; exact per-unit input variance `4 * 0.25^2 = 0.25`, matching Stage-0 driven units of Arm 1 while driving all `320` units directly).
     - Inside `while True:`: allocate `W = zeros((320, 320))`. For `i` in `0 .. 319`: sorted pool `pool = [j for j in range(320) if j != i]`; draw `cols = rng.choice(pool, size=8, replace=False)`, then `vals = rng.standard_normal(8)`, set `vals = vals / max(norm(vals), 1e-12)`, assign `W[i, cols] = vals`. Rescale to `rho(W) = 1.0`.
  5. **`W_pos_ctrl_320` (`tag = 9`, `N = 320`, `k_in = 4`, `nnz = 1,280`) and `W_pos_shuf_320` (`tag = 10`, `N = 320`, `k_in = 4`, `nnz = 1,280`) — Positive-Control Assay Pair (`AC0` ONLY):**
     - `W_pos_ctrl_320`: for `s` in `0 .. 19`: draw `perm = rng.permutation(16)`; for `blk` in `0 .. 3`: assign `H_4` from `p0 + perm[4*blk : 4*blk+4]` to `r0 + arange(4*blk, 4*blk+4)`. (`W_pos^T W_pos = I_320`, exact `rho = ||W_pos||_2 = 1.0` directly without retry.)
     - `W_pos_shuf_320`: exact row-wise off-diagonal rewiring of `W_pos_ctrl_320`'s `4` nonzero entries per row (same rule as `W_shuffled`), rescaled to `rho(W) = 1.0`.

---

## 2. Seven Arms (+ Assay Twin), Dynamics & Exact MAC / Memory / Tuning Accounting

- **State evolution (`t = 0 .. WASH + T - 1`, `WASH = 200`, `T = 2000`, `L_TRAJ = 2240`, `x_{-1} = 0`):**
  - **Arms 1–6 (`tanh` with parity-breaking bias):**
    `z_t = g * (W @ x_{t-1}) + W_in @ U_full[t] + b + sigma_x * xi_arm[t]`
    `x_t = tanh(z_t)`
  - **Arms 7 & 7s (`AC0` linear assay pair only, `b = 0`):**
    `z_t = g * (W @ x_{t-1}) + W_in_320_s0 @ U_full[t] + sigma_x * xi_320[t]`
    `clip_flag[t] = (abs(z_t) >= 10.0)` (computed before clipping; `clip_frac = mean(clip_flag[200:2200])`)
    `x_t = clip(z_t, -10.0, 10.0)`
  - Recorded evaluation states: `S[t - WASH] = x_t` for `t = 200 .. 2199` (`S in R^{2000 × N}`).
  - Shared internal noise alignment: when `sigma_x > 0`, `xi_320` of shape `(2200, 320)` is shared identically across all `N = 320` arms, and `N = 80` arms take the exact Stage-aligned slice `xi_80[:, 4*s : 4*(s+1)] = xi_320[:, 16*s : 16*s + 4]` for `s = 0 .. 19`.

### Exact Compute, Memory & Matched-Tuning Accounting (Clocked MAC Proxy, NOT Joules)

| # | Arm | Role | `N` | `nnz(W)` | `nnz(W_in)` | Sub MAC/step | Online `cont_nlms` MAC/step | Sub / Online Floats | Cal Evals (Distinct) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | **`arranged_current_n320`** | **PRIMARY** (`20×16` directed `H_4` + loc + skip) | `320` | `2,560` | `16` | `3,216` (`1.000×`) | `4,178` (`1.000×`) | `3,216` / `3,536` | **`24` (`15+9`)** |
| 2 | **`shuffled_current_n320`** | **EXACT-WEIGHT SHUFFLED** (`N = 320`) | `320` | `2,560` | `16` | `3,216` (`1.000×`) | `4,178` (`1.000×`) | `3,216` / `3,536` | **`24` (`15+9`)** |
| 3 | **`bidirectional_sym_n320`** | **UNDIRECTED SPATIAL** (`20×16` sym `H_2`) | `320` | `2,560` | `16` | `3,216` (`1.000×`) | `4,178` (`1.000×`) | `3,216` / `3,536` | **`24` (`15+9`)** |
| 4 | **`random_global_n320`** | **GLOBAL-INPUT RANDOM ESN** (`N = 320`) | `320` | `2,560` | `1,280` | `4,480` (`1.393×`) | `5,442` (`1.303×`) | `4,480` / `4,800` | **`24` (`15+9`)** |
| 5 | **`arranged_current_n80`** | **SMALL-`N` ARRANGED** (`20×4`) | `80` | `640` | `4` | `804` (`0.250×`) | `1,046` (`0.250×`) | `804` / `884` | **`24` (`15+9`)** |
| 6 | **`shuffled_current_n80`** | **SMALL-`N` SHUFFLED** (`N = 80`) | `80` | `640` | `4` | `804` (`0.250×`) | `1,046` (`0.250×`) | `804` / `884` | **`24` (`15+9`)** |
| 7 | **`linear_shift_pos_ctrl_n320`** | **POSITIVE CONTROL (`AC0` ONLY)** | `320` | `1,280` | `16` | `1,936` | — | `1,936` / — | `6` (`AC0` only) |
| 7s | **`linear_shift_shuffled_n320`** | **POS-CTRL SHUFFLED TWIN (`AC0` ONLY)** | `320` | `1,280` | `16` | `1,936` | — | `1,936` / — | `6` (`AC0` only) |

*(Formula check: `sub_mac = nnz(W) + N (g scale) + nnz(W_in) + N (activation)`; `online_nlms_mac = sub_mac + 3 * N + 2`; `sub_floats = nnz(W) + nnz(W_in) + 2 * N (b, x)`; `online_floats = sub_floats + N (w)`. Notice `random_global_n320` gets `1.393×` MORE substrate MAC and `1.303×` MORE online MAC than `arranged_current_n320` due to dense `320 × 4` input projection — disclosed explicitly so the global control is never handicapped.)*

---

## 3. Benchmarks (`A1–A3` Offline, `O1–O2` Online) & Exact Standardization Rules

For each benchmark `bench_idx in {0, 1, 2, 3, 4}` (`tag = 20 + bench_idx`), initialize `rng = np.random.default_rng(2110000 + seed * 100 + 20 + bench_idx)` and draw strictly in this order (`L_TRAJ = 2240`, `WASH = 200`, `T = 2000`, `BURN = 200`):
- **Channel generation (`c = 0, 1, 2, 3` ascending):**
  - **Broadband AR(2) channel (`ar2(rng)`):** draw `eps = rng.standard_normal(2440)`; set `v = zeros(2440)`; for `i = 2..2439`: `v[i] = 0.45 * v[i-1] - 0.25 * v[i-2] + eps[i]`; slice `v = v[200:]`; standardize full trajectory (`ddof = 0`, mean-subtracted): `v = (v - mean(v)) / max(std(v, ddof=0), 1e-12)`.
  - **Modulated harmonic channel (`harm(rng, omega)`):** draw `ea = rng.standard_normal(2440)`, then `eb = rng.standard_normal(2440)`; `sc = sqrt(1 - 0.98^2)`; `a[0] = sc * ea[0]`, `b[0] = sc * eb[0]`; for `i = 1..2439`: `a[i] = 0.98 * a[i-1] + sc * ea[i]`, `b[i] = 0.98 * b[i-1] + sc * eb[i]`; `raw = a[200:] * cos(omega * arange(2240)) + b[200:] * sin(omega * arange(2240))`; standardize (`ddof = 0`, mean-subtracted): `v = (raw - mean(raw)) / max(std(raw, ddof=0), 1e-12)`.
- **Shared internal state noise draw (immediately after all 4 channels):**
  If `sigma_x > 0`: draw `xi_320 = rng.standard_normal((2200, 320))` (drawn once per `(seed, bench)`). If `sigma_x == 0`: no RNG draw (`xi_320 = 0`).
- **Standardization operator `z(v)`:**
  - Offline (`A1–A3`): `z(v) = (v - mean(v)) / max(std(v, ddof=0), 1e-12)` over the exact `2,000`-step evaluation slice `idx = arange(200, 2200)`.
  - Online (`O1–O2`): applied independently per `1,000`-step block over `i0 = arange(200, 1200)` (`t = 0..999`) and `i1 = arange(1200, 2200)` (`t = 1000..1999`), `ddof = 0`.
  - Composite target `y_comp = (y_short + y_mid + y_long) / sqrt(3)` is **NOT** double-standardized (each component has exact `ddof = 0` unit variance).

### Exact Benchmark Definitions (`idx = arange(200, 2200)`, `i0 = arange(200, 1200)`, `i1 = arange(1200, 2200)`)
1. **`A1_clean_multilag` (`bench_idx = 0`, `sigma_x = 0.0`, CAL + PRIMARY):** `4` AR(2) channels (`c = 0..3`).
   - `y_short = z(0.50 * (U[idx-2, 0] * U[idx-3, 1]) + 0.50 * (U[idx-2, 2]^2 - U[idx-4, 3]^2))` *(explicit even-parity nonlinear check)*
   - `y_mid = z(0.50 * tanh(1.5 * U[idx-8, 0] * U[idx-10, 2]) + 0.50 * (U[idx-9, 1] - U[idx-11, 3]))`
   - `y_lin_lag = z(0.25 * (U[idx-14, 0] + U[idx-15, 1] + U[idx-16, 2] + U[idx-18, 3]))` *(linear multi-lag probe for `AC0`)*
   - `y_long = z(0.75 * y_lin_lag + 0.25 * z(tanh(1.5 * U[idx-14, 0] * U[idx-16, 2])))`
   - `y_comp = (y_short + y_mid + y_long) / sqrt(3)`
2. **`A2_noisy_transit` (`bench_idx = 1`, `sigma_x = 0.05`, CAL + PRIMARY):** `4` AR(2) channels (`c = 0..3`) + shared `xi_320`.
   - `y_short = z(0.50 * (U[idx-3, 1] * U[idx-4, 2]) + 0.50 * (U[idx-3, 0]^2 - U[idx-5, 3]^2))`
   - `y_mid = z(0.50 * tanh(1.5 * U[idx-9, 1] * U[idx-11, 3]) + 0.50 * (U[idx-10, 0] - U[idx-12, 2]))`
   - `y_lin_lag = z(0.25 * (U[idx-13, 0] + U[idx-15, 1] + U[idx-16, 2] + U[idx-17, 3]))` *(linear multi-lag probe for `AC0`)*
   - `y_long = z(0.75 * y_lin_lag + 0.25 * z(tanh(1.5 * U[idx-13, 1] * U[idx-17, 3])))`
   - `y_comp = (y_short + y_mid + y_long) / sqrt(3)`
3. **`A3_untuned_mixed_stress` (`bench_idx = 2`, `sigma_x = 0.05`, UNTUNED PRIMARY — ZERO CALIBRATION):**
   Channels in order `c = 0..3`: `ar2`, `harm(pi / 10)`, `ar2`, `harm(3 * pi / 20)` + shared `xi_320`.
   - `y_short = z(0.50 * (U[idx-4, 0] * U[idx-5, 2]) + 0.50 * (U[idx-4, 1]^2 - U[idx-6, 3]^2))`
   - `y_mid = z(0.50 * tanh(1.5 * U[idx-10, 0] * U[idx-12, 3]) + 0.50 * (U[idx-11, 1] - U[idx-13, 2]))`
   - `y_long = z(0.20 * U[idx-15, 0] + 0.20 * U[idx-16, 1] + 0.20 * U[idx-17, 2] + 0.20 * U[idx-19, 3] + 0.20 * tanh(1.5 * U[idx-15, 0] * U[idx-18, 2]))`
   - `y_comp = (y_short + y_mid + y_long) / sqrt(3)`
4. **`O1_online_clean` (`bench_idx = 3`, `sigma_x = 0.0`, ONLINE `mu` CAL + PRIMARY):** `4` AR(2) channels.
   Two `1,000`-step blocks with a mid-stream `W*` target-regime shift at `t = 1000`:
   - Block 0 (`t = 0..999`, `i0 = arange(200, 1200)`): `y[0:1000] = (z(0.50 * U[i0-3, 0] * U[i0-4, 1] + 0.50 * (U[i0-2, 2]^2 - U[i0-3, 3]^2)) + z(0.50 * U[i0-10, 0] + 0.50 * U[i0-14, 2]) + z(0.50 * U[i0-15, 1] + 0.50 * U[i0-17, 3])) / sqrt(3)`
   - Block 1 (`t = 1000..1999`, `i1 = arange(1200, 2200)`): `y[1000:2000] = (z(0.50 * U[i1-3, 2] * U[i1-5, 3] + 0.50 * (U[i1-3, 0]^2 - U[i1-4, 1]^2)) + z(-0.50 * U[i1-11, 1] + 0.50 * U[i1-15, 3]) + z(0.50 * U[i1-14, 0] - 0.50 * U[i1-16, 2])) / sqrt(3)`
5. **`O2_online_noisy` (`bench_idx = 4`, `sigma_x = 0.05`, UNTUNED ONLINE PRIMARY — ZERO CALIBRATION):** `4` AR(2) channels + shared `xi_320`:
   - Block 0 (`t = 0..999`, `i0 = arange(200, 1200)`): `y[0:1000] = (z(0.50 * U[i0-4, 0] * U[i0-5, 1] + 0.50 * (U[i0-3, 2]^2 - U[i0-4, 3]^2)) + z(0.50 * U[i0-11, 0] + 0.50 * U[i0-15, 2]) + z(0.50 * U[i0-16, 1] + 0.50 * U[i0-18, 3])) / sqrt(3)`
   - Block 1 (`t = 1000..1999`, `i1 = arange(1200, 2200)`): `y[1000:2000] = (z(0.50 * U[i1-4, 2] * U[i1-6, 3] + 0.50 * (U[i1-4, 0]^2 - U[i1-5, 1]^2)) + z(-0.50 * U[i1-12, 1] + 0.50 * U[i1-16, 3]) + z(0.50 * U[i1-15, 0] - 0.50 * U[i1-17, 2])) / sqrt(3)`

---

## 4. Exact Readouts & 100% Identical Calibration Protocol (`19101–19110` Only)

- **Offline ridge readout (`A1–A3`, `AC0`, no intercept):**
  Train on `X_tr = S[0:900]`, `y_tr = y[0:900]`; discard `200`-step gap `900..1099`; evaluate on `X_te = S[1100:2000]`, `y_te = y[1100:2000]`:
  `w = solve(X_tr^T X_tr + 1.0 * I_N, X_tr^T y_tr)`; `r2_scalar(yhat, y) = 1.0 - mean((y - yhat)^2) / max(mean((y - mean(y))^2), 1e-12)`.
- **Online `O(N)` `cont_nlms` readout (`O1–O2`, strictly predict-before-update, no intercept):**
  Initialize `w = zeros(N)`. For `t = 0 .. 1999`:
  `yh[t] = float(S[t] @ w)`; `err = y[t] - yh[t]`; `w += (mu / (1.0 + float(S[t] @ S[t]))) * err * S[t]`.
  Score = `0.5 * (r2_scalar(yh[0:1000], y[0:1000]) + r2_scalar(yh[1000:2000], y[1000:2000]))` (full `1,000` samples per block, no extra burn-in slice).
- **100% Identical Calibration Grids Across Arms 1–6 (`15 + 9 = 24` distinct evals/arm, ZERO geometry asymmetry):**
  1. **Offline `g` (`15` evals, strictly ascending):**
     `G_GRID = [0.30, 0.45, 0.60, 0.72, 0.80, 0.86, 0.90, 0.94, 0.97, 1.00, 1.04, 1.10, 1.20, 1.32, 1.45]`
     Objective: `10`-seed (`19101–19110`) mean of `0.5 * (R2(A1, y_comp) + R2(A2, y_comp))`. Freeze `g*`.
     Edge flag: `g_edge = (g* in {0.30, 1.45})`.
  2. **Online `mu` (`9` evals at frozen `g*`, strictly ascending):**
     `MU_GRID = [0.02, 0.05, 0.10, 0.20, 0.35, 0.50, 0.75, 1.00, 1.50]`
     Objective: `10`-seed (`19101–19110`) mean equal-block `R²` on `O1_online_clean` ONLY (zero tuning on `O2` or `A3`). Freeze `mu*`.
     Edge flag: `mu_edge = (mu* in {0.02, 1.50})`.
- **Positive-Control Assay Pair Calibration (`Arms 7 & 7s`, `AC0` ONLY):**
  `G_POS_GRID = [0.80, 0.88, 0.93, 0.96, 0.98, 0.99]` (`6` evals, ascending) maximizing `10`-seed mean `0.5 * (R2(A1, y_lin_lag) + R2(A2, y_lin_lag))` subject to `mean_clip_frac <= 0.01` (if none satisfies `<= 0.01`, pick lowest `mean_clip_frac`, breaking ties by strict `>` score, then ascending `g`).
- **Tie-break & Audit Logging Rules:**
  - Strict `>` update in ascending grid order (first-encountered wins exact float64 ties).
  - **Every single calibration evaluation** `(arm, stage, g, mu, cal_score, clip_frac)` MUST be written to `results/calibration_scores.csv`.
  - `cal_evals_total` and `cal_evals_distinct` MUST be computed at runtime from the evaluated configuration list/set (never hardcoded).
  - `cal_seeds` and `test_seeds` MUST be written as full explicit integer arrays in `results/calibration.json` and `results/run_info.json`.

---

## 5. Statistical Inference & Full 8-Gate LOSO (`n = 40` Paired Seeds `19201–19240`)

- **Equal-benchmark aggregates:** `"A1 + A2"` is `0.5 * (M(s, A1) + M(s, A2))` per seed `s`; `"O1 + O2"` is `0.5 * (M(s, O1) + M(s, O2))` per seed `s`.
- **CIs & directional `HB` p-values:** Seed-clustered paired Student `t_{39}` (`df = 39`, `ddof = 1`, `t_crit = 2.0226909200367604`) 95% CIs and exact closed-form odd-df (`df = 39`) two-sided p-values. Every directional p-value entering `HB` is **`p_dir = 1.0` whenever `mean <= 0.0`**, and **`p_dir = p_two_sided`** whenever `mean > 0.0`.
- **Full 8-gate LOSO:** `src/analyze.py` evaluates all `40` `n = 39` subsets (`df = 38`, `t_crit = 2.024394163911969`, exact closed-form even-df `df = 38` two-sided p-values) across **ALL `8` gates (`AC0–AC6` AND `HB`)** and logs `n_flips` and any flips in `results/summary.json`.

---

## 6. Assay Validity (`AC0`), ONE Primary Claim (`AC1–AC6` + `HB`) & Permanent Kill-Switch

### Step 1: Assay Validity Gate `AC0` (Evaluated FIRST)
- **`AC0` (Linear Multi-Lag Transport Positive Control on `A1 + A2` `y_lin_lag`, `n = 40`):**
  **PASSES ONLY IF:**
  1. `mean(R2(linear_shift_pos_ctrl_n320)) >= 0.70` **AND** `CI_LB > 0.65` **AND** `mean(clip_frac) <= 0.01`, **AND**
  2. `mean(R2(linear_shift_pos_ctrl_n320) - R2(linear_shift_shuffled_n320)) >= +0.15` **AND** `CI_LB > +0.10`.
- **If `AC0` FAILS:** PF-J27 is recorded as **`ASSAY INVALID / INCONCLUSIVE`** (`kill_switch_executed: false`, `gates_passed: null`; `AC1–AC6`/`HB` are saved strictly as un-verdicted diagnostic telemetry). **No claim (pass or fail) may be made on `arranged_current_n320`**, and no retuning may occur without a new standalone protocol on fresh seeds `>= 20101` (`STREAM_BASE >= 2210000`).

### Step 2: ONE Pre-Registered Primary Claim (Evaluated ONLY IF `AC0` PASSES)
**Primary claim (Larger-`N` Arranged-Current Advantage & Scaling):** On `n = 40` fresh paired seeds `19201–19240` (`STREAM_BASE = 2110000`) under `100%` identical `24`-eval calibration grids across Arms `1–6`, **`arranged_current_n320`** (`N = 320`, `L = 20 × 16`, `k_in = 8`, `nnz(W) = 2,560`) decisively beats matched-`N` shuffled, undirected-spatial, and global-input random controls, scales super-additively over `N = 80`, generalizes to untuned `A3`, holds online under `O(N)` `cont_nlms`, and solves all `3` target components **ONLY IF `AC0` AND ALL `6` primary gates `AC1–AC6` AND top-level Holm-Bonferroni `HB` PASS (strict conjunction; `8/8`)**:

- **`AC1` (Composite Floor + All-3-Component Solvability / Parity Guard on `A1 + A2`):**
  **Triggers if:** `mean(R2(arranged_n320, y_comp)) < 0.45` **OR** `CI_LB <= 0.40` **OR** for ANY component `k in {y_short, y_mid, y_long}` fitted separately (`lam = 1.0`), `mean(R2(arranged_n320, k)) < 0.20` **OR** `CI_LB <= 0.15`.
- **`AC2` (Beats Exact-Weight Shuffled & Undirected Spatial Controls at `N = 320` on `A1 + A2`):**
  For EACH `c in {shuffled_current_n320, bidirectional_sym_n320}`:
  **Triggers if:** `mean(Delta_{A1+A2}(arranged_n320 - c)) < +0.03` **OR** `CI_LB <= 0.0` **OR** per-benchmark mean `<= 0.0` on `A1` or `A2`.
- **`AC3` (Beats Standard Global-Input Random Reservoir `random_global_n320` on `A1 + A2`):**
  **Triggers if:** `mean(Delta_{A1+A2}(arranged_n320 - random_global_n320)) < +0.02` **OR** `CI_LB <= 0.0` **OR** per-benchmark mean `<= 0.0` on `A1` or `A2`.
- **`AC4` (Genuine `Larger-N` Scaling — Direct Gain & Positive `2 × 2` Arrangement-by-Scale Interaction on `A1 + A2`):**
  **Triggers if:**
  - `mean(Delta_{A1+A2}(arranged_n320 - arranged_n80)) < +0.05` **OR** `CI_LB <= 0.0` **OR** per-benchmark mean `<= 0.0` on `A1` or `A2`, **OR**
  - `mean(Delta_int) < +0.02` **OR** `CI_LB(Delta_int) <= 0.0`, where per-seed `Delta_int(s) = (R2_{A1+A2}(arranged_n320) - R2_{A1+A2}(shuffled_n320)) - (R2_{A1+A2}(arranged_n80) - R2_{A1+A2}(shuffled_n80))`.
- **`AC5` (Untuned Out-of-Distribution Generalization on `A3_untuned_mixed_stress`):**
  **Triggers if:** `mean(R2(arranged_n320, A3)) < 0.35` **OR** `CI_LB <= 0.30` **OR** for ANY `c in {shuffled_current_n320, bidirectional_sym_n320, random_global_n320}`, `mean(Delta_{A3}(arranged_n320 - c)) < +0.02` **OR** `CI_LB <= 0.0`.
- **`AC6` (Online `O(N)` `cont_nlms` Non-Collapse & Superiority on `O1 + O2`):**
  **Triggers if:**
  - `mean(R2_{O1+O2}(arranged_n320)) < 0.25` **OR** `CI_LB <= 0.20`, **OR**
  - for ANY `c in {shuffled_current_n320, bidirectional_sym_n320}`, `mean(Delta_{O1+O2}(arranged_n320 - c)) < +0.02` **OR** `CI_LB <= 0.0`, **OR**
  - `mean(Delta_{O1+O2}(arranged_n320 - random_global_n320)) < -0.01` **OR** `CI_LB <= -0.01`.
- **`HB` (Separate Top-Level Holm-Bonferroni Gate, `alpha = 0.05`):**
  Holm-Bonferroni step-down across the `5` directional superiority p-values:
  - `p_AC2 = max_{c in {shuffled_n320, bidir_n320}} p_dir(Delta_{A1+A2}(arranged_n320 - c))`
  - `p_AC3 = p_dir(Delta_{A1+A2}(arranged_n320 - random_global_n320))`
  - `p_AC4 = max(p_dir(Delta_{A1+A2}(arranged_n320 - arranged_n80)), p_dir(Delta_int))`
  - `p_AC5 = max_{c in {shuffled_n320, bidir_n320, random_global_n320}} p_dir(Delta_{A3}(arranged_n320 - c))`
  - `p_AC6 = max_{c in {shuffled_n320, bidir_n320}} p_dir(Delta_{O1+O2}(arranged_n320 - c))`
  ALL `5` adjusted p-values MUST satisfy `p_adj < 0.05`.

### Permanent Kill-Switch / No-Retune Closeout Rule
- **If `AC0` PASSES and ANY gate (`AC1–AC6` or `HB`) FAILS:** PF-J27's primary is **`PRIMARY FAILED`** and permanently closed for this tested `N = 320` / `L = 20` arranged-current family with **NO retuning** of `wf/wl/ws`, `W_in`, `b`, `G_GRID`/`MU_GRID`, or `A1–A3`/`O1–O2` (`kill_switch_executed: true`). Any surviving gate is reported strictly as a narrowed post-failure observation — NEVER as a primary pass. Firewalled diagnostics `D1–D4` CANNOT rescue a failed primary or an invalid assay.

---

## 7. Firewalled Diagnostics Only (`D1–D4` — CANNOT Rescue Failed Primary or Invalid Assay)

- **`D1` (Per-Component `y_short`, `y_mid`, `y_long` Breakdown):** Logs all `6` arms' per-component `R²` on `A1`, `A2`, and `A3` in `results/summary.json` and `results/component_trials.csv`.
- **`D2` (Ridge Regularization & Feature-Scale Sensitivity on `A1 + A2`):** Evaluates `lam in {0.01, 0.1, 1.0, 10.0}` and train-only `zscore_features + lam = 1.0` (column mean and `max(std(..., ddof=0), 1e-12)` fit strictly on `X_tr = S[0:900]`, applied to `X_tr` and `X_te`, zero test leakage) across all `6` `tanh` arms (`results/d2_ridge_sensitivity.csv`) so offline comparisons cannot hide behind a single fixed `lam = 1.0`.
- **`D3` (Descriptive Arranged-Current Flow Telemetry on `A1 + A2`):** Logs `||W||_2`, `||W||_F / sqrt(N)`, `mean_tanh_slope = mean(1 - S^2)` (`tanh` Arms `1–6` only), and downstream stage-`16` RMS state-energy retention ratio `rms(S[:, stage=16]) / max(rms(S[:, stage=0]), 1e-12)` (where stage `0` is `0:16` / `0:4` and stage `16` is `256:272` / `64:68` at `N = 320` / `80`) across all arms (strictly descriptive).
- **`D4` (Calibration Grid-Edge Flags, Full Score Table & Live-Tallied Budgets):** Reports `g_edge`, `mu_edge`, live `cal_evals_total`/`cal_evals_distinct`, full `results/calibration_scores.csv`, and explicit per-arm MAC/memory budgets beside the verdict.

---

## 8. Order of Execution, Seed-`19101` Invariants & Protocol Deviation Rule (R2)

1. Wait for Jessica's explicit **yes** to commit and push **standalone `pf-j27-larger-n-arranged-current/PROTOCOL.md` only** to `main` (zero code, zero seed runs). **STOP** for Dove's read-only pre-code audit.
2. **Hard governance gate:** Do **NOT** write code or touch any calibration/test seed (`19101–19110` / `19201–19240`) until **BOTH** (a) Dove's formal pre-code **GO** has been received AND (b) Jessica gives her explicit **yes** after Dove's GO.
3. Implement `src/pf_j27.py` + `src/analyze.py`, verify seed-`19101` structural invariants before calibration (exact `nnz(W)`, exact `k_in`, exact `diag(W) == 0`, exact `rho(W) = 1.0`, exact `W_pos^T W_pos = I_320`, exact `nnz(W_in)`, exact `ddof = 0` unit variance on `y_short`/`y_mid`/`y_long`/`y_lin_lag`, live distinct calibration counts `24` / `6`, zero NaN/Inf, plus logged `||W||_2` and `||W||_F / sqrt(N)`), run calibration (`19101–19110`) + single confirmatory sweep (`19201–19240`) once, and report results to Jessica first (no push until her explicit yes).
4. **Protocol deviation rule (R2):** Any deviation from this frozen `PROTOCOL.md` during governance, implementation, calibration, execution, or analysis MUST be logged explicitly in `results/run_info.json` (`"deviations"`) and `README.md` with its exact scope and reason, reported prominently alongside the results, and **can NEVER turn a failed primary or invalid assay into a pass**. If a blocking bug requires changing any frozen equation, arm, benchmark, seed, or gate, execution MUST halt for a standalone pre-run protocol amendment and Dove re-audit.

---

## 9. Not Claimed

Proof of Patterned Flow, reopening of PF-J14 or PF-J15–PF-J26, physical electrical-circuit/Maxwell transport, measured hardware joules, biological tissue, consciousness, or generalization beyond toy simulated `N = 320` / `N = 80` discrete-time `tanh` / piecewise-linear reservoirs on synthetic `4`-channel streams (`A1–A3`, `O1–O2`).
