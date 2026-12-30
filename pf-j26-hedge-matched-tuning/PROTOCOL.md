# PF-J26 Protocol: Unfrozen Modular Fixed-Share Hedge vs Matched-Tuning Single Shared Kalman Readouts on Regime Switching (Toy Simulated `N_s = 48` Reservoirs)

**Status:** PRE-CODE PROTOCOL ONLY — **Pending Jessica explicit protocol push yes → Dove read-only pre-code audit GO → Jessica explicit implement/run yes.** Zero code written, zero calibration or test seeds touched (`18101–18110` / `18201–18240`).

**Motivation, Continuity & Hard Non-Reopening Firewall:**
- In PF-J19 (`3bad682`, Paper 9 DOI `10.5281/zenodo.25770388`), the retention-by-freezing conjecture (`R + P` responsibility scaling) failed `2/7` and was permanently closed (`spec_freeze - spec_nofreeze = +0.0046`, failing `M1–M4` & `HB`). However, PF-J19's most informative observation was that **even with `R + P` freezing completely disabled**, unfrozen specialist Fixed-Share Hedge (`hedge_spec_n48_nofreeze = 0.5065`, `9,808` MAC/step) beat the iso-state single shared `N = 96` readout control (`two_n48_shared_kalman = 0.4574`, `19,008` MAC/step) by `+0.0491`, retaining `~91.5%` of the frozen arm's `+0.0536` margin (`M6`, `39/40` seeds).
- **The unresolved PF-J19 `R1` methodological caveat:** In PF-J19, each Hedge arm received `73` calibration evaluations (`72` distinct configurations), whereas `two_n48_shared_kalman` received only `48` calibration evaluations — leaving open whether modular unfrozen Hedge routing truly beats a single shared Kalman readout once calibration budgets are strictly matched.
- **PF-J26 is a fresh, standalone pre-registered test** on completely disjoint seeds (`18101–18110` cal / `18201–18240` test, `STREAM_BASE = 2010000`) and three brand-new switching schedules (`T1–T3`) that eliminates the `R1` asymmetry completely: **every one of the `6` arms receives EXACTLY `72` total evaluations and EXACTLY `72` distinct configurations (`0` duplicates)**, and the iso-state shared controls receive both `1.000×` matched tuning (`72` distinct configs, including a dual-`q` `(q_0, q_1)` shared readout) AND `1.938×` more MAC/step and `1.922×` more memory.
- **Strictly does NOT reopen closed studies:** PF-J14 (`3×` decoupled Kalman), PF-J15–PF-J17 (`H1–H5` harmonic/hybrid), PF-J18 (`Z1–Z6` monolithic hybrid switching), PF-J19 (`M1–M6` retention-by-freezing conjecture), PF-J20 (tested hard-reset LIF grid), PF-J21 & PF-J25 (tested `4`-module carrier-division spatial rings), PF-J22 & PF-J23 (coupling-transition hysteresis), and PF-J24 (cross-equation recurrent coupling) remain closed.
- **Honest map/territory limit:** Strictly simulated toy unrotated `2×2` `tanh` reservoirs (`D_in = D_out = 1`) under `100%` online scalar error supervision and clocked MAC/step accounting — **NOT** physical hardware energy/joules, biological tissue, consciousness, or proof of Patterned Flow.

---

## 1. Substrate, Eigen-Angle Constructors & Unified Per-Seed RNG

- **Substrate class (`tanh` ONLY, identical across all 6 arms):**
  For each unrotated `2×2` block-diagonal reservoir of even dimension `N_s` (`M = N_s / 2` angles `theta_0 .. theta_{M-1}`):
  - `B(theta)` is block-diagonal with `2×2` rotation blocks `[[cos(theta_m), -sin(theta_m)], [sin(theta_m), cos(theta_m)]]` (`B^T B = I`, `||B||_2 = rho(B) = 1.0`).
  - Evolution from `x_{-1} = 0` over `t = 0 .. WASH + T - 1` (`WASH = 200`, `T = 4000`, `L_TRAJ = 4240`):
    `x_t = tanh(g * (B @ x_{t-1}) + W_in * inp_full[t])`
    with recorded evaluation states `S[t - WASH] = x_t` for `t >= WASH` (`S in R^{4000 × N_s}`).
  - Strictly causal continuous washout: `inp_full[0..199]` is the continuous pre-roll of Block 0's regime immediately preceding `inp_full[200..4199]`.
  - Observational saturation telemetry: log `mean_tanh_slope = mean(1.0 - S^2)` over all `T * N_tot` evaluation states.
- **Exact eigen-angle constructors:**
  - `omega_0 = pi / 10`, `C_harm = [1, 2, 3, 4] * omega_0`, `comb_hw = 0.03`.
  - `comb_n(C_harm, n_per) = concat([c + np.linspace(-0.03, 0.03, n_per) for c in C_harm])`.
  - `unif(M) = [pi * (m + 0.5) / M for m in range(M)]`.
  - **`N_s = 48` specialist pair (Arms 1, 2, 3, 5, 6):** Expert 0 = `comb_n(C_harm, 6)` (`24` harmonic pairs, `N = 48`); Expert 1 = `unif(24)` (`24` uniform broadband pairs covering `(0, pi)`, `N = 48`).
  - **`N_s = 32` specialist pair (Arm 4):** Expert 0 = `comb_n(C_harm, 4)` (`16` harmonic pairs, `N = 32`); Expert 1 = `unif(16)` (`16` uniform broadband pairs covering `(0, pi)`, `N = 32`).
- **Unified per-seed RNG firewall (`STREAM_BASE = 2010000`):**
  Every per-seed weight and benchmark draw uses an independent `np.random.default_rng(...)` stream under `STREAM_BASE = 2010000`:
  - `W_in_96 = 0.5 * np.random.default_rng(2010000 + seed * 37 + 1).standard_normal(96)` — shared coordinate-for-coordinate across Arms 1, 2, 3, 5, 6 (Expert 0 uses `[:48]`, Expert 1 uses `[48:96]`).
  - `W_in_64 = 0.5 * np.random.default_rng(2010000 + seed * 37 + 2).standard_normal(64)` — used by Arm 4 (`two_n32_shared_kalman`: Expert 0 uses `[:32]`, Expert 1 uses `[32:64]`).
  - Benchmark streams (`bench_idx in {0, 1, 2}`): `np.random.default_rng(2010000 + seed * 37 + 100 + bench_idx * 131)`.
  - Across `50` seeds (`18101–18110` cal + `18201–18240` test) × `5` streams = **`250` unique RNG IDs strictly in `2,679,738 .. 2,685,242`** (strictly clear of PF-J25's top `2,548,504`, zero collisions).

---

## 2. Six Arms, Exact Readout Equations & Exact MAC / Memory / Tuning Accounting

All `6` arms use strictly predict-before-update online readouts (no intercept column) and receive **EXACTLY `72` total evaluations = `72` distinct configurations (`0` duplicates)** on `T1_tune_balanced` (`18101–18110`).

### Exact Readout Equations (`t = 0 .. T - 1`, `T = 4000`)

1. **Arm 1 — `hedge_spec_n48_nofreeze` (PRIMARY — Unfrozen Modular Fixed-Share Hedge):**
   Initialize `p = [0.5, 0.5]`, `w_k = zeros(48)`, `P_k = eye(48)` for `k in {0, 1}`. At each `t`:
   - Predictions: `yh_0 = float(x_0 @ w_0)`, `yh_1 = float(x_1 @ w_1)`, `yh[t] = p[0] * yh_0 + p[1] * yh_1`.
   - Clipped squared losses: `l_k = min((tgt[t] - yh_k)^2, 10.0)` for `k in {0, 1}`.
   - Unfrozen Kalman update (ZERO `R` or `P` responsibility scaling): for each `k in {0, 1}`:
     `P_k[diag] += q_h`; `Px_k = P_k @ x_k`; `gain_k = Px_k / (1.0 + float(x_k @ Px_k))`; `w_k += gain_k * (tgt[t] - yh_k)`; `P_k -= outer(gain_k, Px_k)`.
   - Log-sum-exp stabilized Fixed-Share Hedge update:
     `u_k = log(max(p[k], 1e-12)) - eta * l_k`; `m = max(u_0, u_1)`; `v_k = exp(u_k - m) / (exp(u_0 - m) + exp(u_1 - m))`; `p[k] = (1.0 - alpha_share) * v_k + 0.5 * alpha_share`.
2. **Arm 2 — `two_n48_shared_kalman` (ISO-STATE SHARED CONTROL — Single `N = 96` Readout, Scalar `q`):**
   Concatenate `x = [x_0; x_1] in R^{96}`. Initialize `w = zeros(96)`, `P = eye(96)`. At each `t`:
   `yh[t] = float(x @ w)`; `P[diag] += q`; `Px = P @ x`; `gain = Px / (1.0 + float(x @ Px))`; `w += gain * (tgt[t] - yh[t])`; `P -= outer(gain, Px)`.
3. **Arm 3 — `two_n48_shared_2q_kalman` (ISO-STATE DUAL-`q` SHARED CONTROL — Single `N = 96` Readout, Block `(q_0, q_1)`):**
   Identical to Arm 2 except the diagonal process noise adds `q_0` to `P[0:48, 0:48]` diagonal and `q_1` to `P[48:96, 48:96]` diagonal (`P[diag[:48]] += q_0; P[diag[48:]] += q_1`), allowing the single shared `N = 96` readout to tune harmonic and broadband adaptation rates separately.
4. **Arm 4 — `two_n32_shared_kalman` (SUB-ISO-MAC SHARED CONTROL — Single `N = 64` Readout, Scalar `q`):**
   Concatenate `x = [x_0; x_1] in R^{64}` (`comb_n(C_harm, 4)` + `unif(16)`). Identical scalar-`q` Kalman update to Arm 2 at `N = 64`.
5. **Arm 5 — `two_n48_mean_unfrozen` (MODULAR UNROUTED CONTROL — Static `0.5 / 0.5` Average, Zero Hedge Routing):**
   Identical two independent `N = 48` unfrozen Kalman readouts to Arm 1 (`R_k = 1.0`, `P_k[diag] += q`), combined with fixed static equal weights `yh[t] = 0.5 * yh_0 + 0.5 * yh_1` (isolates dynamic Hedge routing `p_t` from block-diagonal readout covariance splitting).
6. **Arm 6 — `hedge_spec_n48_freeze` (PF-J19 FREEZE PARITY REFERENCE — `R + P` Scaling ON):**
   Identical to Arm 1 except Kalman update uses `R_k = 1.0 / max(p[k], 1e-3)` and `P_k[diag] += q_h * p[k]` (with `gain_k = Px_k / (R_k + float(x_k @ Px_k))`). Used strictly for `H5` non-inferiority checking (does NOT reopen PF-J19's closed retention-by-freezing claim).

### Exact Compute, Memory & Matched-Tuning Accounting (`100%` Online Scalar Supervision; MAC Proxy, NOT Joules)

| # | Arm | Role | States | Feature MAC | Readout + Mix MAC | Total MAC/step (Ratio) | Memory Floats (Ratio) | Cal Evals (Distinct) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | **`hedge_spec_n48_nofreeze`** | **PRIMARY** (unfrozen modular Hedge) | `2×48 = 96` | `288` | `9,504 + 16` | **`9,808`** (`1.000×`) | **`4,994`** (`1.000×`) | **`72` (`72`)** |
| 2 | **`two_n48_shared_kalman`** | **ISO-STATE SHARED** (scalar `q`) | `96` | `288` | `18,720` | **`19,008`** (`1.938×`) | **`9,600`** (`1.922×`) | **`72` (`72`)** |
| 3 | **`two_n48_shared_2q_kalman`** | **ISO-STATE DUAL-`q` SHARED** | `96` | `288` | `18,720` | **`19,008`** (`1.938×`) | **`9,600`** (`1.922×`) | **`72` (`72`)** |
| 4 | **`two_n32_shared_kalman`** | **SUB-ISO-MAC SHARED** (`N = 64`) | `64` | `192` | `8,384` | **`8,576`** (`0.874×`) | **`4,352`** (`0.871×`) | **`72` (`72`)** |
| 5 | **`two_n48_mean_unfrozen`** | **MODULAR UNROUTED** (`0.5/0.5`) | `2×48 = 96` | `288` | `9,504 + 2` | **`9,794`** (`0.999×`) | **`4,992`** (`1.000×`) | **`72` (`72`)** |
| 6 | **`hedge_spec_n48_freeze`** | **FREEZE PARITY REF** (`R+P` ON) | `2×48 = 96` | `288` | `9,504 + 16` | **`9,808`** (`1.000×`) | **`4,994`** (`1.000×`) | **`72` (`72`)** |

*(Formula check: per `N_s`-unit unrotated `2×2` reservoir with pre-multiplied `g * B`, feature MAC = `3 * N_s`, Kalman readout MAC = `2 * N^2 + 3 * N`, memory per `N`-dim block = `N^2 (P) + 4 * N (w, W_in, x, cos/sin)`. Every arm's exact `total_mac_per_step`, `memory_floats`, and `cal_evals_distinct = 72` are emitted directly in `results/run_info.json`.)*

---

## 3. Brand-New Frozen Switching Schedules (`T1–T3` — Disjoint from PF-J18 `S1–S3` and PF-J19 `R1–R3`)

### Exact Signal & Target Generation Equations (Per Seed `s`, Benchmark `bench_idx in {0, 1, 2}`)
Initialize `rng = np.random.default_rng(2010000 + seed * 37 + 100 + bench_idx * 131)` and draw strictly in this order (`L_TRAJ = 4240`, `WASH = 200`, `T = 4000`, `ENV_BURN = 200`, `AR_BURN = 200`, `RHO_ENV = 0.98`):
1. **Harmonic triad `s_harm` (`len = 4240`):** For `f` in ascending `[1 * omega_0, 2 * omega_0, 3 * omega_0]` (`omega_0 = pi / 10`), draw `eps_a = rng.standard_normal(4440)`, then `eps_b = rng.standard_normal(4440)`. Set `sc = sqrt(1 - 0.98^2)`, `a[0] = sc * eps_a[0]`, `b[0] = sc * eps_b[0]`; for `i = 1..4439`: `a[i] = 0.98 * a[i-1] + sc * eps_a[i]`, `b[i] = 0.98 * b[i-1] + sc * eps_b[i]`. Accumulate `s_raw += a[200:] * cos(f * t_idx) + b[200:] * sin(f * t_idx)` (`t_idx = 0..4239`). Divide `s_raw` by `sqrt(3)`, then standardize with `ddof = 0`: `s_harm = (s_raw - mean(s_raw)) / max(std(s_raw, ddof=0), 1e-12)`.
2. **Broadband AR(2) `u` (`len = 4240`):** Draw `eps = rng.standard_normal(4440)`. Set `u_raw = zeros(4440)`; for `i = 2..4439`: `u_raw[i] = 0.35 * u_raw[i-1] - 0.20 * u_raw[i-2] + eps[i]`. Slice `u_s = u_raw[200:]`, then standardize with `ddof = 0`: `u = (u_s - mean(u_s)) / max(std(u_s, ddof=0), 1e-12)`.
3. **Pre-roll (`inp_full[0..199]`):** If Block 0 has regime `0` (`H`, noise `sig0`), draw `e0 = rng.standard_normal(200)` and set `inp_full[:200] = s_harm[:200] + sig0 * e0`; if Block 0 has regime `1` (`B`), set `inp_full[:200] = u[:200]` (no RNG draw).
4. **Block assembly (`pos` advancing from `0` to `4000`):** For each `(reg_b, len_b, sig_b)` in the schedule (`idx_b = np.arange(pos, pos + len_b) + 200`):
   - If `reg_b == 0` (`H`): draw `eb = rng.standard_normal(len_b)`, set `inp_full[idx_b] = s_harm[idx_b] + sig_b * eb`, and `tgt[pos:pos+len_b] = 0.60 * s_harm[idx_b + 5] + 0.25 * s_harm[idx_b - 7] + 0.15 * tanh(2.0 * s_harm[idx_b] * s_harm[idx_b - 2] * s_harm[idx_b - 5])`.
   - If `reg_b == 1` (`B`): set `inp_full[idx_b] = u[idx_b]` (no RNG draw), and `tgt[pos:pos+len_b] = 0.60 * u[idx_b - 3] + 0.25 * u[idx_b - 9] + 0.15 * tanh(2.0 * u[idx_b] * u[idx_b - 2] * u[idx_b - 5])`.

### Three Brand-New Frozen Schedules (`T = 4,000` Exact Each)
1. **`T1_tune_balanced` (`bench_idx = 0`, CALIBRATION + PRIMARY STREAM on `18101–18110`):**
   `6` blocks (`3 B` + `3 H`, broadband-first):
   `[(B, 700, 0.0), (H, 700, 1.50), (B, 650, 0.0), (H, 650, 1.25), (B, 650, 0.0), (H, 650, 1.75)]`.
2. **`T2_untuned_asymmetric` (`bench_idx = 1`, UNTUNED PRIMARY STRESS — Asymmetric Dwell & High-Noise Harmonic):**
   `7` blocks (`4 H` + `3 B`, harmonic-first):
   `[(H, 900, 1.50), (B, 350, 0.0), (H, 500, 2.00), (B, 1100, 0.0), (H, 450, 2.25), (B, 350, 0.0), (H, 350, 1.25)]`.
3. **`T3_untuned_fast_uneven` (`bench_idx = 2`, UNTUNED PRIMARY STRESS — 9-Block Fast Uneven Switching):**
   `9` blocks (`5 B` + `4 H`, broadband-first):
   `[(B, 500, 0.0), (H, 450, 1.25), (B, 400, 0.0), (H, 500, 1.75), (B, 450, 0.0), (H, 350, 2.25), (B, 500, 0.0), (H, 450, 1.50), (B, 400, 0.0)]`.

**Zero tuning on `T2` or `T3`.** All calibration uses `T1_tune_balanced` (`18101–18110`) ONLY.

---

## 4. Exact `1.000×` Matched-Tuning Calibration Protocol (`72` Distinct Configs / Arm, `18101–18110` Only)

- **Calibration objective (identical across all 6 arms):** Maximize `10`-seed mean equal-block `R²` across the `6` blocks of `T1_tune_balanced` (`r2_scalar(yhat, y) = 1.0 - mean((y - yhat)^2) / max(mean((y - mean(y))^2), 1e-12)` over every sample of each block, no extra burn-in slice).
- **Exact `72`-distinct-configuration grids & deterministic ascending enumeration order (ZERO duplicate evaluations in any arm):**
  1. **Arms 1 & 6 (`hedge_spec_n48_nofreeze`, `hedge_spec_n48_freeze` — `48 + 24 = 72` distinct evals):**
     - **Stage 1 (`48` evals):** `for g in [0.70, 0.85, 0.92, 0.96, 0.985, 0.995]: for q in [1e-5, 1e-4, 1e-3, 1e-2, 5e-2, 2e-1, 5e-1, 1.0]:` at fixed `(eta = 1.0, alpha_share = 0.01)`. Freeze `(g*, q*)` and retain its exact Stage 1 score `sc_default`.
     - **Stage 2 (`24` NEW evals):** At frozen `(g*, q*)`, initialize best candidate to `((1.0, 0.01), sc_default)`, then iterate `for eta in [0.25, 0.5, 1.0, 2.0, 4.0]: for alpha in [0.001, 0.005, 0.01, 0.02, 0.05]:`, **skipping** `(1.0, 0.01)` (already evaluated in Stage 1).
     - Edge flags: `g_edge = g* in {0.70, 0.995}`, `q_edge = q* in {1e-5, 1.0}`, `eta_edge = eta* in {0.25, 4.0}`, `alpha_edge = alpha* in {0.001, 0.05}`.
  2. **Arms 2, 4, 5 (`two_n48_shared_kalman`, `two_n32_shared_kalman`, `two_n48_mean_unfrozen` — `8 × 9 = 72` distinct evals):**
     - **Single-stage exhaustive (`72` evals):** `for g in [0.70, 0.80, 0.88, 0.92, 0.95, 0.97, 0.985, 0.995]: for q in [1e-5, 1e-4, 5e-4, 1e-3, 5e-3, 2e-2, 1e-1, 5e-1, 2.0]:`.
     - Edge flags: `g_edge = g* in {0.70, 0.995}`, `q_edge = q* in {1e-5, 2.0}`.
  3. **Arm 3 (`two_n48_shared_2q_kalman` — `42 + 30 = 72` distinct evals):**
     - **Stage 1 (`42` evals):** `for g in [0.70, 0.85, 0.92, 0.96, 0.985, 0.995]: for q in [1e-5, 1e-4, 1e-3, 1e-2, 5e-2, 1e-1, 1.0]:` with `q_0 = q_1 = q`. Freeze `(g*, q*)` and retain its exact Stage 1 score `sc_sym`.
     - **Stage 2 (`30` NEW evals):** At frozen `g*`, initialize best candidate to incumbent `((q*, q*), sc_sym)`, then iterate `for q0 in [1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0]: for q1 in [1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0]:` **skipping** `q0 == q1` (zero overlap with Stage 1; exact shared endpoints `{1e-5, 1.0}`).
     - Edge flags: `g_edge = g* in {0.70, 0.995}`, `q0_edge = q0* in {1e-5, 1.0}`, `q1_edge = q1* in {1e-5, 1.0}`.
- **Tie-break rule:** Strict `>` update over the exact enumeration order above — within single-stage or Stage 1 grids, first-encountered candidate in ascending order wins on exact float64 ties; in Stage 2 (Arms 1, 3, 6), the incumbent Stage 1 winner wins exact ties against Stage 2 candidates, and among Stage 2 candidates, first-encountered in ascending order wins exact ties.

---

## 5. Statistical Aggregation & Inference (`n = 40` Paired Seeds `18201–18240`)

- **Per-benchmark metrics (`s in 18201..18240`, `b in {T1, T2, T3}`, arm `a`):**
  - `eq(s, b, a)`: unweighted mean of per-block scalar `R²` across the `K_b` blocks of `b` (`K_b = 6` on `T1`, `7` on `T2`, `9` on `T3`).
  - `r2_harm_blks(s, b, a)`: unweighted mean of per-block scalar `R²` across the harmonic blocks of `b` (`3` on `T1`, `4` on `T2`, `4` on `T3`).
  - `r2_broad_blks(s, b, a)`: unweighted mean of per-block scalar `R²` across the broadband blocks of `b` (`3` on `T1`, `3` on `T2`, `5` on `T3`).
  - Secondary telemetry logged per row: pooled `R²`, `mse`, `r2_first_blks` (`j in {0, 1}`), `r2_return100` (first `100` steps of returning blocks `j >= 2`), `r2_steady` (steps `100..L_block` of `j >= 1`), `mean_tanh_slope`, and for Hedge arms `mean_switch_latency` (mean steps after each switch `j >= 1` until `p[reg_b] > 0.8`, capped at block length).
- **Exact `"T1 + T2 + T3"` equal-benchmark (`1/3` each) per-seed aggregation (NOT 22-block pooling):**
  For any metric `M in {eq, r2_harm_blks, r2_broad_blks}` and arm pair `(a_1, a_2)`:
  `Delta_all^{(M)}(s) = (1/3) * sum_{b in {T1, T2, T3}} (M(s, b, a_1) - M(s, b, a_2))`
  (and similarly `M_all(s, a) = (1/3) * sum_{b in {T1, T2, T3}} M(s, b, a)` for single-arm floors).
- **Confidence intervals & directional `HB` p-values:** Seed-clustered paired Student `t_{39}` (`df = 39`, `ddof = 1`, `t_crit = 2.0226909200367604`) 95% CIs and exact closed-form odd-df (`df = 39`) two-sided p-values. Every directional p-value entering `HB` is **`p_dir = 1.0` whenever `mean <= 0.0`**, and **`p_dir = p_two_sided`** whenever `mean > 0.0`.
- **Full 7-gate leave-one-seed-out (LOSO) stability check:** `src/analyze.py` evaluates all `40` `n = 39` subsets (`df = 38`, `t_crit = 2.024394163911969`, exact closed-form even-df `df = 38` two-sided p-values) across **ALL `7` primary gates (`H1–H6` AND `HB`)** and logs any flip in `results/summary.json`.

---

## 6. ONE Pre-Registered Primary Claim, Gates (`H1–H6` + `HB`) & Permanent Kill-Switch

**Primary claim (Matched-Tuning Unfrozen Modular Hedge Routing Advantage):** On `n = 40` fresh paired seeds `18201–18240` (`STREAM_BASE = 2010000`) and three brand-new switching schedules (`T1–T3`, `1/3` equal-benchmark per-seed aggregate), with **exact `1.000×` matched `72`-distinct-configuration calibration budget across all `6` arms**, unfrozen modular Fixed-Share Hedge (`hedge_spec_n48_nofreeze`, `9,808` MAC/step, `4,994` floats, zero `R + P` freezing) decisively outperforms single shared Kalman readouts (at both `1.938×` iso-state and `0.874×` sub-iso-MAC compute, including dual-`q`), outperforms static unrouted modular averaging, remains non-inferior to frozen Hedge, and avoids regime collapse **ONLY IF ALL 6 gates `H1–H6` AND top-level Holm-Bonferroni gate `HB` PASS (strict conjunction; zero falsifiers triggered)**:

- **`H1` (Beats Iso-State Single Shared `N = 96` Kalman Readout on `T1 + T2 + T3` `eq` at Matched `72`-Config Tuning):**
  **Triggers if:** `mean(Delta_all^{(eq)}(nofreeze - two_n48_shared_kalman)) < +0.03` **OR** `CI_LB <= 0.0` **OR** the `n = 40` per-benchmark mean point estimate is `<= 0.0` on any `b in {T1, T2, T3}`.
- **`H2` (Beats Dual-`q` Iso-State & Sub-Iso-MAC Shared Readouts on `T1 + T2 + T3` `eq`):**
  For EACH `c in {two_n48_shared_2q_kalman, two_n32_shared_kalman}`:
  **Triggers if:** `mean(Delta_all^{(eq)}(nofreeze - c)) < +0.03` **OR** `CI_LB <= 0.0` **OR** the `n = 40` per-benchmark mean point estimate is `<= 0.0` on any `b in {T1, T2, T3}`.
- **`H3` (Untuned Out-of-Schedule Generalization on `T2` and `T3` Individually vs ALL Three Shared Controls):**
  For EACH `b in {T2_untuned_asymmetric, T3_untuned_fast_uneven}` AND EACH `c in {two_n48_shared_kalman, two_n48_shared_2q_kalman, two_n32_shared_kalman}` (`6` cells):
  **Triggers if:** `mean_s[eq(s, b, nofreeze) - eq(s, b, c)] < +0.02` **OR** `CI_LB <= 0.0`.
- **`H4` (Dynamic Routing Specificity — Beats Modular Unrouted Static Mean `two_n48_mean_unfrozen` on `T1 + T2 + T3` `eq`):**
  **Triggers if:** `mean(Delta_all^{(eq)}(nofreeze - two_n48_mean_unfrozen)) < +0.02` **OR** `CI_LB <= 0.0` **OR** the `n = 40` per-benchmark mean point estimate is `<= 0.0` on any `b in {T1, T2, T3}`.
- **`H5` (Non-Inferiority to Frozen Hedge Reference `hedge_spec_n48_freeze` on `T1 + T2 + T3` `eq`):**
  **Triggers if:** `mean(Delta_all^{(eq)}(nofreeze - hedge_spec_n48_freeze)) < -0.01` **OR** `CI_LB <= -0.01`. *(Proper non-inferiority gate; does NOT enter `HB` and does NOT reopen PF-J19's closed retention-by-freezing claim.)*
- **`H6` (Regime-Balance & Non-Collapse Guard on `T1 + T2 + T3` `r2_harm_blks` & `r2_broad_blks`):**
  For EACH regime `r in {harm, broad}` (using exact `1/3` equal-benchmark per-seed averages):
  **Triggers if:** `mean(r2_r(nofreeze)) < 0.30` **OR** `CI_LB(r2_r(nofreeze)) <= 0.25` **OR** `mean(r2_r(nofreeze) - r2_r(two_n48_shared_kalman)) < -0.02` **OR** `CI_LB <= -0.02`.
- **`HB` (Separate Top-Level Holm-Bonferroni Gate, `alpha = 0.05`):**
  Holm-Bonferroni step-down across the `4` directional superiority p-values (`p_dir`, Section 5):
  - `p_H1 = p_dir(Delta_all^{(eq)}(nofreeze - two_n48_shared_kalman))`
  - `p_H2 = max_{c in {shared_2q, shared_n32}} p_dir(Delta_all^{(eq)}(nofreeze - c))`
  - `p_H3 = max_{b in {T2, T3}, c in {shared_n48, shared_2q, shared_n32}} p_dir(Delta_b^{(eq)}(nofreeze - c))`
  - `p_H4 = p_dir(Delta_all^{(eq)}(nofreeze - two_n48_mean_unfrozen))`
  ALL `4` adjusted p-values MUST satisfy `p_adj < 0.05`.

### Permanent Kill-Switch / No-Retune Closeout Rule
- **If PF-J26 FAILS any gate (`H1–H6` or `HB`):** this matched-tuning unfrozen modular Fixed-Share Hedge routing primary is **FAILED and permanently closed for this tested `N_s = 48` family with NO retuning** of `W_in` scale, comb width, `G`/`Q`/`ETA`/`ALPHA` grids, or `T1–T3` schedules (`kill_switch_executed: true`). Any surviving partial result is reported strictly as a narrowed post-failure observation — NEVER as a primary pass. Firewalled `N1–N4` CANNOT rescue a failed primary.

---

## 7. Firewalled Diagnostics Only (`N1–N4` — CANNOT Rescue Failed Primary)

- **`N1` (Matched-Grid & Locked-Knob Sensitivity on `18201–18240`, saved to `results/n1_matched_knob_trials.csv`):**
  Evaluates (a) `two_n48_shared_kalman` calibrated strictly on Hedge's coarser Stage-1 `48`-point grid (`G_GRID_6 × Q_GRID_8`) on `T1` (`18101–18110`) to quantify how much the denser `72`-point `G_GRID_8 × Q_GRID_9` grid helped Arm 2, and (b) `two_n48_shared_kalman` forced to `hedge_spec_n48_nofreeze`'s exact `(g*, q*)` (`2 × 3 × 40 = 240` rows).
- **`N2` (Modular-Split vs Dynamic-Routing & Freeze-Reference Decomposition in `results/summary.json`):**
  Reports `two_n48_mean_unfrozen - two_n48_shared_kalman` (pure block-diagonal readout split without routing), `hedge_spec_n48_nofreeze - two_n48_mean_unfrozen` (pure dynamic Hedge routing), and `hedge_spec_n48_freeze - hedge_spec_n48_nofreeze` (freeze difference at matched `72`-config tuning).
- **`N3` (Transient & Regime-Switch Telemetry in `results/summary.json`):**
  Reports `r2_first_blks`, `r2_return100`, `r2_steady`, `mean_switch_latency`, and `mean_tanh_slope` across all `6` arms.
- **`N4` (Calibration Grid-Edge & Explicit MAC / Memory Budget Telemetry in `calibration.json`, `run_info.json`, & `summary.json`):**
  Logs all grid-edge flags (`g_edge`, `q_edge`, `q0_edge`, `q1_edge`, `eta_edge`, `alpha_edge`) plus explicit per-arm `total_mac_per_step`, `memory_floats`, and `cal_evals_distinct = 72`.

---

## 8. Order of Execution & Protocol Deviation Rule (R2)

1. Wait for Jessica's explicit **yes** to commit and push **standalone `pf-j26-hedge-matched-tuning/PROTOCOL.md` only** to `main` (zero code, zero seed runs). **STOP** for Dove's read-only pre-code audit.
2. **Hard governance gate:** Do **NOT** write code or touch any calibration/test seed (`18101–18110` / `18201–18240`) until **BOTH** (a) Dove's formal pre-code **GO** has been received AND (b) Jessica gives her explicit **yes** after Dove's GO.
3. Implement `src/pf_j26.py` + `src/analyze.py`, verify seed-`18101` structural invariants (exact `B^T B = I` and `rho(B) = 1.0` on `B_HARM48`, `B_BROAD48`, `B_HARM32`, `B_BROAD32`; exact `sum(len_b) == 4000` on `T1`, `T2`, `T3`; exact `ddof = 0` unit variance on `s_harm` and `u`; exact `72` distinct configs per arm with `0` duplicates; zero NaN/Inf), run calibration (`18101–18110`) + single confirmatory sweep (`18201–18240`) once, and report results to Jessica first (no push until her explicit yes).
4. **Protocol deviation rule (R2):** Any deviation from this frozen `PROTOCOL.md` during governance, implementation, calibration, execution, or analysis MUST be logged explicitly in `results/run_info.json` (`"deviations"`) and `README.md` with its exact scope and reason, reported prominently alongside the results, and **can NEVER turn a failed primary into a pass**. If a blocking bug requires changing any frozen equation, arm, schedule, seed, or gate, execution MUST halt for a standalone pre-run protocol amendment and Dove re-audit.

---

## 9. Not Claimed

Proof of Patterned Flow, reopening of PF-J14 or PF-J15–PF-J25 (especially PF-J18 `Z1–Z6` or PF-J19 retention-by-freezing), physical hardware energy/joules, biological circuits, consciousness, or generalization beyond toy simulated unrotated `2×2` `tanh` reservoirs (`N_s = 48` / `N_s = 32`) on synthetic alternating harmonic/AR(2) switching streams (`T1–T3`) under `100%` online scalar error supervision.
