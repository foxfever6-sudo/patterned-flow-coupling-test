# PF-J24 Protocol: Heterogeneous Coupled Equations Network (Multi-Law Node Dynamics vs Matched-MAC Homogeneous & Uncoupled Controls on Toy Simulated `N = 80` Reservoirs)

**Status:** PRE-CODE PROTOCOL ONLY (v1) — **Pending Jessica explicit push yes → Dove read-only pre-code audit GO → Jessica explicit implement/run yes.** Zero code written, zero calibration or test seeds touched (`16101–16110` / `16201–16240`).

**Motivation, Scientific Question & Scope Boundary:**
- Across PF-J1 through PF-J23, every recurrent test (except PF-J21's zero-bias spatial ring, which collapsed under an odd/even parity-symmetry confound) used **homogeneous node dynamics** where all `N = 80` units obeyed a single update equation (`tanh`, `linear_ssm`, `linear_res`, hard-reset LIF, or `sigmoid_pos_sym`).
- **PF-J24** tests a distinct, orthogonal architectural question: **Does coupling three distinct node-level dynamical equations inside a single `N = 80` recurrent graph — damped 2D harmonic oscillator pairs (`O`), parity-broken biased nonlinear leaky `tanh` integrators (`T`), and slow piecewise-linear integrators (`L`) — outperform BOTH (a) all three matched-MAC homogeneous single-equation baselines AND (b) an exact matched-MAC uncoupled heterogeneous direct-sum control (`eq_net_uncoupled`, same `20/40/20` equation mix with zero cross-equation edges) on a parity-safe multi-regime composite dynamical task?**
- **Exact `1.000×` resource matching across all 5 arms:** Every arm shares `N = 80`, exact **`640` off-diagonal dynamical couplings**, exact **`1,120` substrate clocked MAC/step** (`14,160` online `fixed_kalman`; `1,440` online `cont_nlms`), exact **`1,120` substrate `memory_floats`**, and exact **`82` calibration evaluations** (`72` Part A offline + `5` Kalman + `5` NLMS Part B online).
- **Parity-safe by construction (avoiding PF-J21's even-target collapse):** All `tanh` units (in `eq_net_coupled`, `eq_net_uncoupled`, and `homog_tanh`) receive a fixed nonzero static bias `b_i = 0.50 * b_base[i]`, breaking `h(-u) = -h(u)` odd symmetry so both even quadratic (`u_{t-1} u_{t-3}`, `A_s q_s`) and odd cubic (`u_{t-2} u_{t-4} u_{t-6}`) terms are learnable. Pre-registered gate `EN6` additionally enforces non-degenerate solving (`mean R² >= 0.20`, `CI_LB > 0.15`) on **every one** of the three target components individually.
- **Strictly does NOT reopen closed studies:** PF-J14 (`3×` decoupled Kalman / `25:1` asymmetric EWMA), PF-J15–PF-J17 (harmonic / hybrid eigen-spectra), PF-J18–PF-J19 (Hedge switching & retention-by-freezing), PF-J20 (hard-reset LIF grid), PF-J21 (zero-bias spatial ring), and PF-J22–PF-J23 (coupling-transition hysteresis) remain closed. Online learning uses Architecture v8's locked `1×` `fixed_kalman` readout (`cont_nlms` only in firewalled `F3`).
- **Honest map/territory limit:** Tests synthetic scalar-driven `N = 80` discrete-time coupled equations under clocked MAC/step accounting and `100%` online scalar supervision — **NOT** physical oscillators, biological circuits, measured joules, or consciousness. Patterned Flow remains a testable, unproven hypothesis.

---

## 1. Node-Level Equations, Exact `1.000×` MAC Matching & Deterministic Wiring RNG

### Index Partition (`N = 80`) & Fixed Broadband Oscillator Bank
For heterogeneous arms (`eq_net_coupled`, `eq_net_uncoupled`), units `0..79` are partitioned into three fixed equation banks:
- **`O` bank (`0..19`, `20` units = `10` damped 2D oscillator pairs `(2p, 2p+1)` for `p = 0..9`):**
  Fixed linearly spaced frequencies `OMEGA_10 = np.linspace(0.15, 0.75, 10)` (`[0.1500, 0.2167, 0.2833, 0.3500, 0.4167, 0.4833, 0.5500, 0.6167, 0.6833, 0.7500]` rad/step).
  *(Non-oracle guarantee: all benchmark target frequencies `0.315`, `0.450`, `0.585` rad/step sit strictly midway between adjacent `OMEGA_10` entries.)*
- **`T` bank (`20..59`, `40` units):** biased nonlinear leaky `tanh` integrators (`a_fast = 0.75`, static bias `b_i = 0.50 * b_base[i]`).
- **`L` bank (`60..79`, `20` units):** slow piecewise-linear leaky integrators (`a_slow`, `b_i = 0.0`).
- For **`homog_osc`** (`80` units = `40` pairs `(2p, 2p+1)` for `p = 0..39`): `OMEGA_40 = np.linspace(0.15, 0.75, 40)` (same `[0.15, 0.75]` band, `4×` denser resolution — conservative against `eq_net_coupled`).

### Exact Node-Level Update Equations & Causal Centering (All 5 Arms)
For `t = 0 .. WASH + T - 1` (`WASH = 200`, `T = 2000`, `h[-1] = 0`, `m[-1] = 0`), with scalar input `u[t]`:
```
pre[t] = g * (W @ h[t-1]) + ws * w_in * u[t]
```
1. **Damped 2D harmonic oscillator pair `(2p, 2p+1)` (peak resonant gain `1.000` via `a_osc = 1 - r_osc`):**
   With precomputed `c_p = r_osc * cos(omega_p)`, `s_p = r_osc * sin(omega_p)`, `a_osc = 1.0 - r_osc`:
   ```
   h_{2p}[t]   = c_p * h_{2p}[t-1]   - s_p * h_{2p+1}[t-1] + a_osc * clip(pre_{2p}[t],   -10.0, 10.0)
   h_{2p+1}[t] = s_p * h_{2p}[t-1]   + c_p * h_{2p+1}[t-1] + a_osc * clip(pre_{2p+1}[t], -10.0, 10.0)
   ```
   *(Piecewise-linear drive note: strictly linear on `[-10, 10]`, hard-clipped outside. Each oscillator unit has `k_in = 7` incoming sparse edges in `W` with `W[2p, 2p+1] = W[2p+1, 2p] = 0`, plus its `1` local rotation partner term `±s_p` → exact `8` off-diagonal couplings and exact `14` total clocked MAC/step/unit.)*
2. **Biased nonlinear leaky `tanh` unit `i`:**
   ```
   h_i[t] = (1.0 - a_i) * h_i[t-1] + a_i * tanh(pre_i[t] + b_i)
   ```
   *(Each `tanh` unit has `k_in = 8` incoming sparse edges in `W`, static bias `b_i = 0.50 * b_base[i]` breaking odd/even parity symmetry, and exact `14` total clocked MAC/step/unit.)*
3. **Slow piecewise-linear leaky integrator unit `i`:**
   ```
   h_i[t] = (1.0 - a_i) * h_i[t-1] + a_i * clip(pre_i[t], -10.0, 10.0)
   ```
   *(Each slow linear unit has `k_in = 8` incoming sparse edges in `W`, `b_i = 0.0`, and exact `14` total clocked MAC/step/unit.)*
4. **Causal EWMA state centering (identical across all 5 arms):**
   ```
   m[t] = 0.99 * m[t-1] + 0.01 * h[t]
   s[t] = h[t] - m[t]            # recorded for t >= WASH -> S[0..1999, 0..79]
   ```
5. **Exact `clip_frac` definition:** For every arm containing clipped units (`O` and/or `L` units; `0.0` identically for `homog_tanh`), `clip_frac` counts the fraction of `(t, i)` pairs over all `WASH + T = 2,200` steps and all clipped units in that arm (`40` units in `eq_net_*`, `80` units in `homog_osc` & `homog_slow_lin`) where `|pre_i[t]| > 10.0`, evaluated **before** clipping.

### Exact Deterministic Per-Seed Matrix & Vector RNG Specification
For every seed `s` (`16101–16110` cal; `16201–16240` test), initialize six independent NumPy `default_rng` streams from `STREAM_BASE = 1810000` (zero cross-arm RNG order coupling):

1. **Shared input vector `w_in` (`R^80`):** `np.random.default_rng(1810000 + s * 37 + 1).standard_normal(80)` (shared identically across all 5 arms).
2. **Shared bias base `b_base` (`R^80`):** `np.random.default_rng(1810000 + s * 37 + 2).standard_normal(80)` (applied as `b_i = 0.50 * b_base[i]` to all `tanh` units in `eq_net_coupled`, `eq_net_uncoupled`, and `homog_tanh`; `0.0` on `O` and `L` units).
3. **Helper `fill_row(rng, W, i, specs)`:** For each `(pool, k)` in ascending `specs` order (each `pool` strictly ascending integers), first draw `src = rng.choice(pool, size=k, replace=False)`, immediately draw `vals = rng.standard_normal(k)`, and assign `W[i, src] = vals`.
4. **`W_coupled` (Arm 1 — `eq_net_coupled`, `nnz = 620` in `W` + `20` local oscillator partner couplings = `640` off-diagonal couplings, `rho = 1.0`):**
   `rng_c = np.random.default_rng(1810000 + s * 37 + 3)`. Execute `while True:` continuing from `rng_c`:
   - Allocate `W = np.zeros((80, 80), dtype=float)`. Iterate `i = 0..79` ascending:
     - If `i < 20` (`O`, partner `p_i = i ^ 1`): `specs = [( [j for j in range(80) if j != i and j != p_i], 7 )]` (`pool = 78`).
     - If `20 <= i < 60` (`T`): `specs = [( list(range(0, 20)), 2 ), ( [j for j in range(20, 60) if j != i], 4 ), ( list(range(60, 80)), 2 )]` (`2` from `O`, `4` from `T`, `2` from `L` → `8` total).
     - If `60 <= i < 80` (`L`): `specs = [( list(range(0, 20)), 2 ), ( list(range(20, 60)), 2 ), ( [j for j in range(60, 80) if j != i], 4 )]` (`2` from `O`, `2` from `T`, `4` from `L` → `8` total).
   - Compute `rho = float(np.max(np.abs(np.linalg.eigvals(W))))`. If `rho >= 1e-8`, set `W_coupled = W / rho` and `break`.
5. **`W_uncoupled` (Arm 2 — `eq_net_uncoupled`, exact block-diagonal `O⊕T⊕L`, `nnz = 620` + `20` local partner couplings = `640`, EACH diagonal block independently normalized to exact `rho_block = 1.0`!):**
   `rng_u = np.random.default_rng(1810000 + s * 37 + 4)`. Build three independent blocks in strictly ascending order `O` (`0..19`), `T` (`20..59`), `L` (`60..79`) using the continuing `rng_u`:
   - **Block `W_OO` (`20 × 20`):** `while True:` for `i = 0..19`, `p_i = i ^ 1`, draw `7` from `[j for j in range(20) if j != i and j != p_i]` (`pool = 18`) + `vals`; normalize by `rho_O >= 1e-8`.
   - **Block `W_TT` (`40 × 40`):** `while True:` for `i = 0..39`, draw `8` from `[j for j in range(40) if j != i]` (`pool = 39`) + `vals`; normalize by `rho_T >= 1e-8`.
   - **Block `W_LL` (`20 × 20`):** `while True:` for `i = 0..19`, draw `8` from `[j for j in range(20) if j != i]` (`pool = 19`) + `vals`; normalize by `rho_L >= 1e-8`.
   - Assemble `W_uncoupled = block_diag(W_OO, W_TT, W_LL)` (guaranteed `rho(W_uncoupled) = 1.0` and all three sub-banks at full unit spectral radius!).
6. **`W_global` (Arms 3 & 5 — `homog_tanh` and `homog_slow_lin`, `nnz = 640`, `rho = 1.0`):**
   `rng_g = np.random.default_rng(1810000 + s * 37 + 5)`. `while True:` for `i = 0..79`, draw `8` from `[j for j in range(80) if j != i]` (`pool = 79`) + `vals`; normalize by `rho >= 1e-8`.
7. **`W_osc` (Arm 4 — `homog_osc`, `nnz = 560` in `W` + `80` local oscillator partner couplings = `640` off-diagonal couplings, `rho = 1.0`):**
   `rng_o = np.random.default_rng(1810000 + s * 37 + 6)`. `while True:` for `i = 0..79`, `p_i = i ^ 1`, draw `7` from `[j for j in range(80) if j != i and j != p_i]` (`pool = 78`) + `vals`; normalize by `rho >= 1e-8`.

---

## 2. Five Arms & Exact `1.000×` Resource Accounting

1. **`eq_net_coupled` (PRIMARY):** `O` (`0..19`, `OMEGA_10`, `r_osc`) + `T` (`20..59`, `a_fast = 0.75`, biased `tanh`) + `L` (`60..79`, `a_slow`, slow piecewise-linear), coupled via `W_coupled`.
2. **`eq_net_uncoupled` (Direct-Sum Uncoupled Control):** Identical `O`, `T`, `L` node equations and parameters, wired strictly block-diagonally via `W_uncoupled` (zero cross-equation edges; isolates cross-equation coupling from pure equation-diversity feature union).
3. **`homog_tanh` (Homogeneous Biased Nonlinear Baseline):** All `80` units biased leaky `tanh` (`b_i = 0.50 * b_base[i]`), wired via `W_global`.
4. **`homog_osc` (Homogeneous Damped Oscillator Baseline):** All `80` units (`40` pairs, `OMEGA_40`) damped 2D oscillators (`r_osc`, `a_osc = 1 - r_osc`), wired via `W_osc`.
5. **`homog_slow_lin` (Homogeneous Slow Piecewise-Linear Baseline):** All `80` units slow piecewise-linear leaky integrators (`a_slow`), wired via `W_global`.

| Quantity | Value (`1.000×` All 5 Arms) | Exact Construction |
| :--- | :---: | :--- |
| Off-diagonal dynamical couplings | **`640`** | `W_global`: `640`; `W_coupled`/`W_uncoupled`: `620 + 20` local `±s_p`; `W_osc`: `560 + 80` local `±s_p` |
| Substrate clocked MAC/step | **`1,120`** | Scalar unit: `8 (W) + 1 (g) + 1 (u) + 2 (leaky) + 2 (EWMA) = 14`; Osc unit: `7 (W) + 1 (g) + 1 (u) + 3 (2×2 rot+drive) + 2 (EWMA) = 14`; `80 × 14 = 1,120` |
| Online `fixed_kalman` total MAC/step | **`14,160`** | `1,120` sub + `13,040` locked `1×` `fixed_kalman` (`N = 80`) |
| Online `cont_nlms` total MAC/step (`F3`) | **`1,440`** | `1,120` sub + `320` `cont_nlms` (`N = 80`, `eps = 1e-8`) |
| Substrate `memory_floats` | **`1,120`** | `640` off-diag + `80` self-ret + `80` drive-scale + `80` `w_in` + `80` `b` + `80` `h` + `80` `m` |
| Calibration evals per arm | **`72 + 5 + 5 = 82`** | Part A: `12 op × 6 g = 72`; Part B: `5 q + 5 mu` |

---

## 3. Parity-Safe Multi-Regime Benchmarks (`E1–E3` Offline + `O1–O2` Online)

- **Seed & stream firewall (strictly disjoint from PF-J1..PF-J23):**
  - Calibration seeds: **`16101–16110`** (`10` seeds; Part A uses `E1 + E2` offline ONLY; Part B uses `O1 + O2` online ONLY; **`E3_untuned_stress` is NEVER touched during calibration**).
  - Confirmatory test seeds: **`16201–16240`** (`n = 40` fresh paired seeds, run once).
  - Fresh stream base: **`STREAM_BASE = 1810000`**, benchmark stream seed `1810000 + seed * 37 + 100 + bench_idx * 131` (all PF-J24 RNG IDs lie in `2,405,738 .. 2,411,648`, strictly clear of PF-J23's top `2,274,111`).
- **Trajectory & evaluation indexing:** `L_TRAJ = 2260` (`WASH = 200`, `T = 2000`), `idx = np.arange(2000) + 200` (`200..2199`).
- **Exact causal signal, component generators & `ddof = 0` standardization:**
  Initialize `rng = np.random.default_rng(1810000 + seed * 37 + 100 + bench_idx * 131)`:
  - Draw `e_sig = rng.standard_normal(2260)` first (for `E3`, immediately draw `e_noise = rng.standard_normal(2260)` second).
  - **White signal:** `u_sig = e_sig`.
  - **AR(2) signal:** `u_sig = np.zeros(2260)`; for `k = 2..2259`: `u_sig[k] = 1.2 * u_sig[k-1] - 0.6 * u_sig[k-2] + 0.7 * e_sig[k]`; divide over full `2260` samples by `max(float(np.std(u_sig, ddof=0)), 1e-12)` (no mean subtraction, matching PF-J20/PF-J21).
  - **Observed reservoir input `u_obs`:** `u_obs = u_sig` on `E1, E2, O1, O2`; `u_obs = u_sig + 0.50 * e_noise` on `E3_untuned_stress`.
  - **Causal resonator state `(q_x, q_v)` (parameters `omega`, `r_t`):**
    `q_x[0] = q_v[0] = 0.0`; for `k = 1..2259`:
    `q_x[k] = r_t * (cos(omega) * q_x[k-1] - sin(omega) * q_v[k-1]) + (1.0 - r_t) * u_sig[k-1]`
    `q_v[k] = r_t * (sin(omega) * q_x[k-1] + cos(omega) * q_v[k-1])`
    Causal scale constant: `sd_q = sqrt(0.5 * (1.0 - r_t) / (1.0 + r_t))`, `q_s = q_x / sd_q`.
  - **Causal slow integrator state `A` (parameter `gamma`):**
    `A[0] = 0.0`; for `k = 1..2259`: `A[k] = gamma * A[k-1] + (1.0 - gamma) * u_sig[k-1]`.
    Causal scale constant: `sd_A = sqrt((1.0 - gamma) / (1.0 + gamma))`, `A_s = A / sd_A`.
  - **Component standardization `z(v)`:** `z(v) = (v - np.mean(v)) / max(float(np.std(v, ddof=0)), 1e-12)`, computed over `idx` (`200..2199`) on offline `E1–E3` and **separately per `1,000`-sample block** (`idx_0 = 200..1199`, `idx_1 = 1200..2199`) on online `O1–O2`. Composite target: `y = (z(y_osc) + z(y_slow) + z(y_nl_cross)) / sqrt(3)`.
- **Five Benchmarks (all target frequencies strictly midway between `OMEGA_10` entries):**
  1. **`E1_multiregime_white` (`bench_idx = 0`, cal Part A + primary):** white `u_sig`, `omega = 0.315`, `r_t = 0.94`, `gamma = 0.96`.
     - `y_osc = q_x[idx]`
     - `y_slow = A[idx]`
     - `y_nl_cross = (1/3) * tanh(2.0 * u_sig[idx-1] * u_sig[idx-3]) + (1/3) * tanh(2.0 * u_sig[idx-2] * u_sig[idx-4] * u_sig[idx-6]) + (1/3) * tanh(2.0 * A_s[idx] * q_s[idx])`
  2. **`E2_multiregime_ar2` (`bench_idx = 1`, cal Part A + primary):** AR(2) `u_sig`, `omega = 0.450`, `r_t = 0.94`, `gamma = 0.97`.
     - `y_osc = q_x[idx]`
     - `y_slow = A[idx]`
     - `y_nl_cross = (1/3) * tanh(2.0 * u_sig[idx-2] * u_sig[idx-5]) + (1/3) * tanh(2.0 * u_sig[idx-1] * u_sig[idx-3] * u_sig[idx-5]) + (1/3) * tanh(2.0 * A_s[idx] * q_s[idx])`
  3. **`E3_untuned_stress` (`bench_idx = 2`, UNTUNED noisy primary generalization):** white `u_sig` with noisy observation `u_obs = u_sig + 0.50 * e_noise`, `omega = 0.585`, `r_t = 0.95`, `gamma = 0.975`.
     - `y_osc = q_x[idx]`, `y_slow = A[idx]`, `y_nl_cross = (1/3) * tanh(2.0 * u_sig[idx-1] * u_sig[idx-4]) + (1/3) * tanh(2.0 * u_sig[idx-2] * u_sig[idx-4] * u_sig[idx-7]) + (1/3) * tanh(2.0 * A_s[idx] * q_s[idx])`.
  4. **`O1_online_shift_white` (`bench_idx = 3`, cal Part B + primary; `eq = 0.5 * R2(blk0) + 0.5 * R2(blk1)`):** white `u_sig`, `omega = 0.315`, `r_t = 0.94`, `gamma = 0.96`.
     - Block 0 (`idx_0 = 200..1199`): exact `E1` component formulas.
     - Block 1 (`idx_1 = 1200..2199`): `y_osc = q_v[idx_1]` (90° quadrature shift), `y_slow = -A[idx_1]`, `y_nl_cross = -(1/3) * tanh(2.0 * u_sig[idx_1-1] * u_sig[idx_1-3]) + (1/3) * tanh(2.0 * u_sig[idx_1-2] * u_sig[idx_1-4] * u_sig[idx_1-6]) - (1/3) * tanh(2.0 * A_s[idx_1] * q_s[idx_1])`.
  5. **`O2_online_shift_ar2` (`bench_idx = 4`, cal Part B + primary; `eq = 0.5 * R2(blk0) + 0.5 * R2(blk1)`):** AR(2) `u_sig`, `omega = 0.450`, `r_t = 0.94`, `gamma = 0.97`.
     - Block 0 (`idx_0 = 200..1199`): exact `E2` component formulas.
     - Block 1 (`idx_1 = 1200..2199`): `y_osc = q_v[idx_1]`, `y_slow = -A[idx_1]`, `y_nl_cross = -(1/3) * tanh(2.0 * u_sig[idx_1-2] * u_sig[idx_1-5]) + (1/3) * tanh(2.0 * u_sig[idx_1-1] * u_sig[idx_1-3] * u_sig[idx_1-5]) - (1/3) * tanh(2.0 * A_s[idx_1] * q_s[idx_1])`.

---

## 4. Readout Equations & Exact Calibration Protocol (`16101–16110` Only)

- **Exact readout equations (NO intercept column; states are already causally EWMA-centered):**
  - **Offline ridge (train `S[:900]`, gap `900..1099`, test `S[1100:]`, `lam = 1.0`):**
    `w = np.linalg.solve(Str.T @ Str + 1.0 * np.eye(80), Str.T @ ytr)`, `yhat = Ste @ w`,
    `r2_scalar(yhat, y) = 1.0 - mean((y - yhat)^2) / max(mean((y - mean(y))^2), 1e-12)`.
  - **Online `fixed_kalman` (strictly predict-before-update):**
    ```
    w = zeros(80); P = eye(80)
    for t in range(2000):
        x = S[t]; yhat[t] = float(x @ w); e = float(y[t]) - yhat[t]
        P[diag] += q; Px = P @ x; gain = Px / (1.0 + float(x @ Px))
        w += gain * e; P -= outer(gain, Px)
    ```
  - **Online `cont_nlms` (firewalled `F3`, strictly predict-before-update):**
    ```
    w = zeros(80)
    for t in range(2000):
        x = S[t]; yhat[t] = float(x @ w); e = float(y[t]) - yhat[t]
        w += (mu * e / (1e-8 + float(x @ x))) * x
    ```
- **Operating-point grid `op`, ascending enumeration order, edge flags & tie-break (`72 + 5 + 5 = 82` evals/arm):**
  - `G_GRID = [0.40, 0.70, 0.85, 0.95, 1.05, 1.25]` (`6` values; `g_edge = (g_star in {0.40, 1.25})`).
  - `WS_GRID = [0.25, 0.50, 1.00]` (`3` values).
  - Exact deterministic enumeration order for `(op, g)` (`12 op × 6 g = 72` evals per arm):
    - Arms 1–2 (`eq_net_coupled`, `eq_net_uncoupled`): `op = (ws, r_osc, a_slow)` (fixed `a_fast = 0.75`) enumerated as `for ws in [0.25, 0.50, 1.00]: for r_osc in [0.90, 0.96]: for a_slow in [0.02, 0.05]: for g in G_GRID:`.
    - Arm 3 (`homog_tanh`): `op = (ws, a)` enumerated as `for ws in [0.25, 0.50, 1.00]: for a in [0.05, 0.20, 0.50, 1.00]: for g in G_GRID:`.
    - Arm 4 (`homog_osc`): `op = (ws, r_osc)` enumerated as `for ws in [0.25, 0.50, 1.00]: for r_osc in [0.85, 0.90, 0.94, 0.97]: for g in G_GRID:`.
    - Arm 5 (`homog_slow_lin`): `op = (ws, a_slow)` enumerated as `for ws in [0.25, 0.50, 1.00]: for a_slow in [0.01, 0.02, 0.05, 0.15]: for g in G_GRID:`.
  - **Part A (Offline selection on `E1 + E2`, seeds `16101–16110`):** Maximize mean `0.5 * (R2_E1 + R2_E2)` subject to feasibility `mean_clip_frac <= 0.01` (if no point is feasible, fall back to unfiltered pool and log `cal_feasible = false`). Freeze `(op*, g*)` per arm.
  - **Part B (Online selection on `O1 + O2`, seeds `16101–16110`, at frozen `(op*, g*)`):**
    - `Q_ONLINE = [1e-5, 1e-4, 1e-3, 1e-2, 1e-1]` (`5` evals, maximize mean `0.5 * (O1_eq + O2_eq)` under `fixed_kalman`; `q_edge = (q_star in {1e-5, 1e-1})`).
    - `MU_ONLINE = [0.05, 0.1, 0.3, 0.5, 1.0]` (`5` evals, maximize mean `0.5 * (O1_eq + O2_eq)` under `cont_nlms`; `mu_edge = (mu_star in {0.05, 1.0})`).
  - **Tie-break rule:** Strict `max` over the exact ascending enumeration order above — first-encountered candidate wins on exact float64 ties.

---

## 5. Statistical Aggregation & Inference (`n = 40` Paired Seeds `16201–16240`)

- **Per-seed aggregates (`40`-element vectors):**
  - Offline primary aggregate: `R2_E1E2(s) = 0.5 * R2_E1(s) + 0.5 * R2_E2(s)`.
  - Component-wise primary aggregate (`EN6`): for each `c in {osc, slow, nl_cross}`, `R2_comp_c(s) = 0.5 * R2_E1_c(s) + 0.5 * R2_E2_c(s)`.
  - Online primary aggregate: `R2_O1O2(s) = 0.5 * R2_O1_eq(s) + 0.5 * R2_O2_eq(s)`.
  - Untuned generalization: `R2_E3(s)`.
- **Confidence intervals & directional `HB` p-value rule:** Seed-clustered paired Student `t_{39}` (`df = 39`, `ddof = 1`, `t_crit = 2.0226909200367604`) 95% CIs and exact closed-form odd-df (`df = 39`) two-sided p-values. Every directional p-value entering `HB` is **`p_dir = 1.0` whenever `mean <= 0.0`**, and **`p_dir = p_two_sided`** whenever `mean > 0.0`.

---

## 6. ONE Pre-Registered Primary Claim, Gates (`EN1–EN6` + `HB`) & Permanent Kill-Switch

**Primary claim (Heterogeneous Coupled Equations Network Advantage):** On `n = 40` fresh paired seeds `16201–16240` (`STREAM_BASE = 1810000`) at exact `1.000×` matched clocked MAC (`1,120` substrate / `14,160` `fixed_kalman`), `640` off-diagonal couplings, `1,120` substrate floats, and `82`-eval calibration budget, **`eq_net_coupled` solves all three dynamical regimes AND beats all three homogeneous single-equation baselines AND beats the uncoupled heterogeneous direct-sum control (`eq_net_uncoupled`) ONLY IF ALL 6 gates `EN1–EN6` AND top-level Holm-Bonferroni gate `HB` PASS (strict conjunction; zero falsifiers triggered)**:

- **`EN1` (Non-Degenerate Multi-Regime Solving Floor & Clipping Guard on `E1 + E2`):**
  **Triggers if:** `mean(R2_E1E2(eq_net_coupled)) < 0.40` **OR** `CI_LB(R2_E1E2(eq_net_coupled)) <= 0.35` **OR** `mean_clip_frac(E1+E2, eq_net_coupled) > 0.01`.
- **`EN2` (Beats ALL Three Homogeneous Single-Equation Baselines Offline on `E1 + E2`):**
  For each `b in {homog_tanh, homog_osc, homog_slow_lin}`, define `Delta_b(s) = R2_E1E2(s, eq_net_coupled) - R2_E1E2(s, b)`.
  **Triggers if**, for ANY `b`: `mean(Delta_b) < +0.03` **OR** `CI_LB(Delta_b) <= 0.0` **OR** either per-benchmark mean point estimate (`E1` or `E2`) of `Delta_b` is `<= 0.0`.
- **`EN3` (Cross-Equation Coupling Advantage — Beats `eq_net_uncoupled` Direct-Sum Control on `E1 + E2`):**
  Define `Delta_unc(s) = R2_E1E2(s, eq_net_coupled) - R2_E1E2(s, eq_net_uncoupled)`.
  **Triggers if:** `mean(Delta_unc) < +0.02` **OR** `CI_LB(Delta_unc) <= 0.0` **OR** either per-benchmark mean point estimate (`E1` or `E2`) of `Delta_unc` is `<= 0.0`.
- **`EN4` (Untuned Noisy Generalization on `E3_untuned_stress`):**
  For each comparator `k` among the `4` other arms, define `Delta_E3_k(s) = R2_E3(s, eq_net_coupled) - R2_E3(s, k)`.
  **Triggers if:** `mean(R2_E3(eq_net_coupled)) < 0.30` **OR** `mean_clip_frac(E3, eq_net_coupled) > 0.02` **OR** for ANY `b in {3 homog baselines}`, `mean(Delta_E3_b) < +0.02` **OR** `CI_LB(Delta_E3_b) <= 0.0` **OR** for `eq_net_uncoupled`, `mean(Delta_E3_unc) <= 0.0` (point estimate) **OR** `CI_LB(Delta_E3_unc) <= 0.0`.
- **`EN5` (Online Prequential Transfer under Locked `1×` `fixed_kalman` on `O1 + O2`):**
  **Triggers if:** `mean(R2_O1O2(eq_net_coupled)) < 0.25` **OR** `CI_LB(R2_O1O2(eq_net_coupled)) <= 0.20` **OR** for ANY `b in {3 homog baselines}`, `mean(R2_O1O2(coupled) - R2_O1O2(b)) < +0.02` **OR** `CI_LB <= 0.0` **OR** for `eq_net_uncoupled`, `mean(R2_O1O2(coupled) - R2_O1O2(unc)) < -0.01` **OR** `CI_LB <= -0.01` (online non-inferiority).
- **`EN6` (Parity-Safe All-Component Solving Guard on `E1 + E2`):**
  Fit separate no-intercept offline ridge readouts (`lam = 1.0`) to `z(y_osc)`, `z(y_slow)`, and `z(y_nl_cross)` individually on `eq_net_coupled` across `16201–16240`.
  **Triggers if**, for ANY `c in {osc, slow, nl_cross}`: `mean(R2_comp_c(eq_net_coupled)) < 0.20` **OR** `CI_LB(R2_comp_c(eq_net_coupled)) <= 0.15`.
- **`HB` (Separate Top-Level Holm-Bonferroni Gate, `alpha = 0.05`):**
  Holm-Bonferroni step-down across the `4` directional superiority p-values (`p_dir`, Section 5):
  - `p_EN2 = max_{b in 3 homog baselines} p_dir(Delta_b)`
  - `p_EN3 = p_dir(Delta_unc)`
  - `p_EN4 = max_{k in all 4 comparators} p_dir(Delta_E3_k)`
  - `p_EN5 = max_{b in 3 homog baselines} p_dir(Delta_O1O2_b)`
  ALL `4` adjusted p-values MUST satisfy `p_adj < 0.05`.

### Permanent Kill-Switch / No-Retune Closeout Rule
- **If PF-J24 FAILS any gate (`EN1–EN6` or `HB`):** this tested `N = 80` `20/40/20` heterogeneous coupled equations network primary is **FAILED and permanently closed for this tested grid with NO retuning** of bank ratios (`20/40/20`), `OMEGA_10`, `b_i` scale (`0.50`), `a_fast` (`0.75`), `G_GRID`, `WS_GRID`, `r_osc`/`a_slow` grids, or `E1–E3`/`O1–O2` targets (`kill_switch_executed: true`). Any surviving partial result (e.g., beating homogeneous baselines in `EN2` while failing cross-equation coupling `EN3` vs `eq_net_uncoupled`) is reported strictly as a narrowed post-failure observation — NEVER as a primary pass. Firewalled `F1–F4` CANNOT rescue a failed primary.

---

## 7. Firewalled Diagnostics Only (`F1–F4` — CANNOT Rescue Failed Primary)

- **`F1` (Full Component & Sub-Component Decomposition on `E1–E3`, saved to `results/f1_component_trials.csv`):**
  Fits separate no-intercept offline ridge readouts (`lam = 1.0`) across ALL `5` arms on `16201–16240` to: `z(y_osc)`, `z(y_slow)`, `z(y_nl_cross)`, AND the three sub-terms of `y_nl_cross` individually (`z(even_fast)`, `z(odd_fast)`, `z(cross_A_q) = z(tanh(2 A_s q_s))`), isolating exactly where equation diversity vs cross-equation coupling acts.
- **`F2` (Offline Ridge & Feature-Scale Sensitivity on `E1 + E2`, saved to `results/f2_ridge_sensitivity_trials.csv`):**
  Evaluates no-intercept ridge at `lam in {0.01, 0.1, 1.0, 10.0}` AND train-fit per-unit z-scored no-intercept ridge (`lam = 1.0`, `mu_tr`/`sd_tr` computed strictly on `S[:900]` with `ddof = 0`) across all `5` arms at frozen `(op*, g*)`.
- **`F3` (`cont_nlms` Online `O(N)` Pareto Audit in `results/online_trials.csv` & `summary.json`):**
  Reports `cont_nlms` (`1,440` MAC) vs `fixed_kalman` (`14,160` MAC) across all `5` arms on `O1 + O2`.
- **`F4` (Calibration Grid-Edge & Sub-Bank Clipping Telemetry in `calibration.json` & `summary.json`):**
  Logs `g_edge`, `q_edge`, `mu_edge`, `cal_feasible`, `n_feasible_points`, and per-bank (`O`, `T`, `L`) `clip_frac` across all `5` arms.

---

## 8. Order of Execution & Protocol Deviation Rule (R2)

1. Wait for Jessica's explicit **yes** to commit and push **standalone `pf-j24-equations-network/PROTOCOL.md` only** to `main` (zero code, zero seed runs). **STOP** for Dove's read-only pre-code audit.
2. **Hard governance gate:** Do **NOT** write code or touch any calibration/test seed (`16101–16110` / `16201–16240`) until **BOTH** (a) Dove's formal pre-code **GO** has been received AND (b) Jessica gives her explicit **yes** after Dove's GO.
3. Implement `src/pf_j24.py` + `src/analyze.py`, verify seed-`16101` structural invariants (`640` off-diagonal couplings in every arm, `diag(W) == 0`, `W[2p, 2p+1] == 0` on all oscillator pairs, exact `rho(W) == 1.0`, exact per-block `rho_O == rho_T == rho_L == 1.0` and zero cross-block entries in `W_uncoupled`, exact unit-variance `ddof = 0` targets, zero NaN/Inf), run calibration (`16101–16110`) + single confirmatory sweep (`16201–16240`) once, and report results to Jessica first (no push until her explicit yes).
4. **Protocol deviation rule (R2):** Any deviation from this frozen `PROTOCOL.md` during governance, implementation, calibration, execution, or analysis MUST be logged explicitly in `results/run_info.json` (`"deviations"`) and `README.md` with its exact scope and reason, reported prominently alongside the results, and **can NEVER turn a failed primary into a pass**. If a blocking bug requires changing any frozen equation, arm, grid, seed, or gate, execution MUST halt for a standalone pre-run protocol amendment and Dove re-audit.

---

## 9. Not Claimed

Physical oscillators, biological circuits, measured hardware energy/joules, consciousness, proof of Patterned Flow, reopening of PF-J14..PF-J23, or generalization beyond this toy simulated `N = 80` `20/40/20` discrete-time coupled equations network under `100%` supervised scalar evaluation.
