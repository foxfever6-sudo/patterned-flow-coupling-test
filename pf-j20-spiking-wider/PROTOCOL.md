# PF-J20 — Wider Spiking LIF Substrate Grid vs Matched-MAC `tanh` & `linear_ssm`: Coupling-Peak Transfer & Online Viability (🌟)
## STATUS: PROTOCOL FROZEN (Standalone `PROTOCOL.md`-only pre-code freeze pushed to `main` BEFORE any code or calibration/test seed runs — Hard gate: Pending Dove formal pre-code GO + Jessica explicit yes after Dove GO before any code/run)

Shared credit: Jessica Fox (directing, 🌟), Grok/Dove (science, audit first), Muse, Gemini (omitted per Jessica 2026-12-28), ChatGPT/Ananta (night), Claude (auditor, morning), Antigravity / Kite (protocol drafting/implementation).
Team protocol: separate public protocol commit before any code/test seeds; Dove formal pre-code GO first; Claude morning, Ananta night; no push/share without Jessica's explicit yes.
Honest line: Patterned Flow is a serious, testable question with stated falsifiers and an honest map/territory limit. Never proven.

### Hard Non-Reopening & Kill-Switch Compliance Firewall
- **DOES NOT REOPEN closed series:** PF-J14 (`3×` per-channel decoupled Kalman kill-switch), PF-J17 (`H1–H5` `tanh` hybrid above-chord closeout, Paper 7 DOI `10.5281/zenodo.25751713`), PF-J18 (`Z1–Z6` single-reservoir hybrid switching kill-switch, Paper 8 DOI `10.5281/zenodo.25768479`), and PF-J19 (`M1–M6` specialist retention-by-freezing kill-switch, Docs v13 `bb8b3f0`) remain **permanently closed** and untouched.
- **Locked Architecture v8 learning layer:** Online tests in PF-J20 use strictly the locked `1×` `fixed_kalman` and `O(N)` `cont_nlms` readouts (zero `3×` decoupled Kalman, zero gated Kalman, zero `25:1` asymmetric EWMA).
- **Direct follow-up to PF-J5's explicit open question:** In PF-J5 (`0d9cb02`), discrete-time LIF (`g in [0.05..2.25]`, zero bias, fixed `beta_m = 0.90`, `Win_scale = 0.5`, uncentered non-negative spike traces) rose monotonically to the right grid edge `g = 2.25` (`R² = 0.117`, firing `8.4%`) and collapsed online (`Kalman -0.062`, `NLMS 0.021`). PF-J5 `README.md` concluded that spiking transfer was **unshown** and required a brand-new pre-registered protocol with a wider gain grid, stronger input/operating-point range, and better trace centering. PF-J20 is that brand-new protocol on fresh disjoint seeds.

---

## 1. Why — Testing Whether Spiking LIF Transfers the Coupling Inverted-U & Online Viability at Matched MAC

PF-J5 left spiking LIF unresolved for two distinct reasons:
1. **Truncated synaptic gain grid (`g <= 2.25`):** Because binary spikes `s_t in {0, 1}^N` at firing rate `r ~ 0.08` carry RMS drive `~ g * sqrt(r)`, `g = 2.25` remained sub-critical and never crossed into an over-driven/chaotic regime.
2. **Dead-zone operating point & uncentered positive spike traces:** With `I_bias = 0` and `Win_scale = 0.5` against threshold `v_th = 1.0`, zero-mean signed inputs `u_t ~ N(0, 1)` left neurons deep below threshold most of the time, while strictly non-negative traces `z_t >= 0` injected a large DC pedestal into intercept-free online readouts.

**Exact testable question of PF-J20 (strictly simulated toy `N = 80` discrete-time reservoirs, `100%` online scalar error supervision, clocked MAC/step compute proxy — NOT joules, neuromorphic hardware, or biological tissue):**
On fresh disjoint seeds (`12101–12110` cal / `12201–12240` test, `stream_base = 1410000`) with **exact `1.000×` matched clocked MAC/step (`1,120` substrate MAC; `14,160` `fixed_kalman` total MAC; `1,440` `cont_nlms` total MAC)** and **exact `1.000×` matched `27 × 13 = 351`-evaluation operating-point calibration budget** across `lif_wide_tuned`, `tanh_matched`, and `linear_ssm_matched`:
1. Does widening the LIF synaptic gain grid (`10.7×` past PF-J5's ceiling, `g in [0.05..24.0]`) and biophysical operating point (`beta_m, v_rest, Win_scale` + causal EWMA trace centering) yield a **non-degenerate, interior coupling inverted-U** (`P1, P2`) solving `D1 + D2` (`R² >= 0.30`) and generalizing to untuned nonlinear memory `D3_narma_nl` (`P4`)?
2. Does `lif_wide_tuned` materially beat simply extending PF-J5's uncentered zero-bias LIF to `g <= 24.0` (`lif_pfj5_wide_g`) both offline (`P3`) and online (`P5`)?
3. Does `lif_wide_tuned` achieve genuine **online prequential viability** (`R² >= 0.20` on `O1 + O2` delay shift `5 -> 12` under locked `1×` `fixed_kalman`, `P5`) AND clear a pre-registered **matched-MAC competitiveness floor** (`>= -0.25`, CI LB `> -0.25`) against BOTH `tanh_matched` and `linear_ssm_matched` (`P6`)?

---

## 2. Exact Frozen Substrate Equations, Shared Sparse `W` & Matched MAC/Memory Accounting (4 Classes)

### Shared Per-Seed Sparse Matrix `W` & Input Vector `W_in` (`rng = np.random.default_rng(seed)`)
- `N = 80`, `D_in = 1`, `D_out = 1`, `WASH = 200`, `T = 2000`, `L_TRAJ = T + WASH + 40 = 2240`.
- **Exact fixed sparsity (`nnz(W) = 640`, exact `10.0%` of `80 × 80 = 6,400`) shared identically across ALL 4 classes:**
  1. Draw `idx = rng.choice(N * N, size=640, replace=False)` and `vals = rng.standard_normal(640)`; form `W` (`80 × 80`) placing `vals` at flattened indices `idx`.
  2. Resampling guard: compute `rho = max(abs(np.linalg.eigvals(W)))`; if `rho < 1e-8`, redraw `(idx, vals)` from the same `rng` until `rho >= 1e-8`. Normalize `W = W / rho` (exact `rho(W) = 1.0`, exact `nnz(W) = 640`).
  3. Draw `W_in_base = rng.standard_normal(N)` (unit variance; scaled by class `Win_scale` below — identical base vector across all 4 classes).
- **Strictly causal continuous washout:** Every stream `u[0..L_TRAJ-1]` runs from `t = 0..WASH+T-1` (`0..2199`, all states initialized to `0`), recording evaluation features `S[t - WASH]` for `t >= WASH`.
- **Causal EWMA feature centering (applied IDENTICALLY to Classes 1, 3, and 4 — NOT to Class 2 `lif_pfj5_wide_g`):**
  Initialize `m = 0 in R^80`; at every step `t = 0..WASH+T-1`, given raw substrate feature `f_t`, update `m = 0.99 * m + 0.01 * f_t` and output centered readout feature `S_t = f_t - m` (strictly causal, zero target info, zero future leakage; `160` MAC/step counted identically in Classes 1, 3, and 4).

### Exact Equations of the 4 Substrate Classes

1. **`lif_wide_tuned` (PRIMARY SPIKING CLASS — Wider Biophysical LIF Grid + Causal Centering):**
   - Operating-point grid (`3 × 3 × 3 = 27` configs):
     - Membrane leak `beta_m in {0.75, 0.90, 0.97}` (`tau_m = 4, 10, 33.3` steps).
     - Resting membrane fraction `v_rest in {0.0, 0.60, 0.95}`, defining tonic bias current `I_bias = (1.0 - beta_m) * v_rest` (guarantees `v_rest` stays cleanly in `[0, 0.95]` of `v_th = 1.0` for every `beta_m`).
     - Input scale `Win_scale in {0.5, 1.0, 2.0}`.
   - Coupling grid (`13` log-spaced synaptic gains spanning dissolution to epileptic over-drive):
     `G_LIF = [0.05, 0.15, 0.35, 0.75, 1.25, 2.0, 3.0, 4.5, 6.5, 9.0, 12.0, 16.0, 24.0]`.
   - Step dynamics (`v = s = z = m = 0` initially, threshold `v_th = 1.0`, hard reset `v = 0` on spike, numerical floor/ceiling `[-10, 10]`):
     - `v_pre = beta_m * v + g * (W @ s) + (Win_scale * W_in_base) * u[t] + I_bias`
     - `v_clip_flag = (|v_pre| > 10.0)`; `v_pre = clip(v_pre, -10.0, 10.0)`
     - `s = (v_pre >= 1.0).astype(float)`
     - `v = where(s > 0, 0.0, v_pre)`
     - `z = 0.90 * z + s` *(identical trace decay `0.90` to PF-J5)*
     - `m = 0.99 * m + 0.01 * z`; feature `x_out = z - m`
   - Logged health metrics: `fire_rate = mean(s)` over `(WASH + T) * N` and `clip_frac = mean(v_clip_flag)` over `(WASH + T) * N`.

2. **`lif_pfj5_wide_g` (PF-J5 DIRECT EXTENDED-`g` CONTROL — Uncentered, Zero-Bias Hard-Reset LIF):**
   - Exact PF-J5 equation (`beta_m = 0.90`, `v_rest = 0.0` [`I_bias = 0.0`], `Win_scale = 0.5`, `z = 0.90 * z + s`, raw uncentered `x_out = z`, numerical guard `clip(-10, 10)` logged), swept across the **exact same 13-point `G_LIF = [0.05..24.0]` grid** (`1` operating point × `13` gains = `13` cal evals). Directly isolates extending `g` alone vs widening the LIF operating point + centering.

3. **`tanh_matched` (CONTINUOUS NONLINEAR BASELINE — Exact `1.000×` Matched MAC & Matched `351`-Eval Budget):**
   - Operating-point grid (`3 × 3 × 3 = 27` configs):
     - Leak rate `a in {0.25, 0.50, 1.0}`.
     - Pre-activation bias `b_0 in {0.0, 0.30, 0.60}`.
     - Input scale `Win_scale in {0.5, 1.0, 2.0}`.
   - Coupling grid (`13` points spanning dissolution through edge of chaos to strong chaos):
     `G_CONT = [0.05, 0.15, 0.30, 0.50, 0.70, 0.85, 0.95, 1.05, 1.25, 1.60, 2.20, 3.20, 5.00]`.
   - Step dynamics (`x = m = 0` initially):
     - `x = (1.0 - a) * x + a * tanh(g * (W @ x) + (Win_scale * W_in_base) * u[t] + b_0)`
     - `m = 0.99 * m + 0.01 * x`; feature `x_out = x - m`.

4. **`linear_ssm_matched` (CONTINUOUS LINEAR BASELINE — Exact `1.000×` Matched MAC & Matched `351`-Eval Budget):**
   - Operating-point grid (`3 × 3 × 3 = 27` configs):
     - Leak rate `a in {0.25, 0.50, 1.0}`.
     - Readout trace decay `beta_z in {0.0, 0.50, 0.90}`.
     - Input scale `Win_scale in {0.5, 1.0, 2.0}`.
   - Coupling grid: exact same 13-point `G_CONT = [0.05..5.00]`.
   - Step dynamics (`x = z = m = 0` initially; pre-absorbed `ag = a * g`, `aw = a * Win_scale * W_in_base`):
     - `x_raw = (1.0 - a) * x + ag * (W @ x) + aw * u[t]`
     - `clip_flag = (|x_raw| > 10.0)`; `x = clip(x_raw, -10.0, 10.0)`
     - `z = beta_z * z + x`
     - `m = 0.99 * m + 0.01 * z`; feature `x_out = z - m`.
   - Non-degeneracy guard (inherited from PF-J5): `clip_frac > 0.01` (`1%`) marks a `(op, g)` configuration **degenerate** (excluded from feasible calibration selection and flagged in test logs).

### Exact Matched Clocked MAC/Step, Memory & Calibration-Budget Accounting (`N = 80`, `nnz(W) = 640`)

| # | Class | Role | Substrate MAC (Clocked) | Event-Driven Substrate Ops *(F3 telemetry only)* | Online `fixed_kalman` Total MAC | Online `cont_nlms` Total MAC | Total Floats (`fixed_kalman` / `cont_nlms`) | Cal Evals (Part A) |
|---|---|---|---:|---|---:|---:|---:|---:|
| 1 | **`lif_wide_tuned`** | **PRIMARY SPIKING** | **`1,120`** (`1.000×`) | `480 + 640 * r` | **`14,160`** (`1.000×`) | **`1,440`** (`1.000×`) | `7,520` / `1,120` | **`351`** (`27×13`) |
| 2 | **`lif_pfj5_wide_g`** | **PF-J5 EXTENDED-`g` CTRL** | `960` (`0.857×`) | `320 + 640 * r` | `14,000` (`0.989×`) | `1,280` (`0.889×`) | `7,440` / `1,040` | `13` (`1×13`) |
| 3 | **`tanh_matched`** | **CONTINUOUS NONLINEAR** | **`1,120`** (`1.000×`) | `1,120` (dense) | **`14,160`** (`1.000×`) | **`1,440`** (`1.000×`) | `7,360` / `960` | **`351`** (`27×13`) |
| 4 | **`linear_ssm_matched`** | **CONTINUOUS LINEAR** | **`1,120`** (`1.000×`) | `1,120` (dense) | **`14,160`** (`1.000×`) | **`1,440`** (`1.000×`) | `7,440` / `1,040` | **`351`** (`27×13`) |

*(Formula verification: clocked substrate MAC = `640 (W@state) + 80 (g) + 80 (Win*u) + 80 (leak/beta_m) + 80 (trace or a*tanh) + 160 (EWMA center) = 1,120` worst-case across all 3 matched classes; `lif_pfj5_wide_g` omits the `160`-MAC centering → `960`. Locked `fixed_kalman` readout = `2*N^2 + 3*N = 13,040` MAC; `cont_nlms` readout = `4*N = 320` MAC. All 3 matched classes share an exact `351`-eval calibration budget in Part A, and exact `5`-point per-class online grids in Part B — zero calibration-budget asymmetry between `lif_wide_tuned`, `tanh_matched`, and `linear_ssm_matched`!)*

---

## 3. Exact Frozen Benchmarks (`D1–D3` Offline Capacity; `O1–O2` Online Shift) & Stream Firewall

### Stream RNG Firewall
Fresh base **`1410000`**: `rng = np.random.default_rng(1410000 + seed * 37 + bench_idx * 131)` (RNG IDs `1,857,737..1,863,404` — strictly disjoint from PF-J1..PF-J19 [max `1,726,142`] and all prior audits). Every stream has length `L_TRAJ = 2,240`; `idx_eval = arange(T) + WASH` (`200..2199`).

1. **`D1_white_d5` (`bench_idx = 0`, Offline Capacity + Part A Calibration):**
   `u = rng.standard_normal(L_TRAJ)`; target `y = u[idx_eval - 5]`. Offline ridge readout (`alpha = 1.0`, intercept-free on centered `S` — or raw `z` for `lif_pfj5_wide_g` — trained on `S[:900]`, `200`-step guard gap `900..1100`, tested on `S[1100:]`, exact PF-J5 split).
2. **`D2_ar2_d5` (`bench_idx = 1`, Offline Capacity + Part A Calibration):**
   `u[i] = 1.2 * u[i-1] - 0.6 * u[i-2] + 0.7 * e[i]` (`e ~ N(0, 1)`, `i = 2..L_TRAJ-1`, standardized `u /= u.std()`), exact PF-J5 `Y2` dynamics; target `y = u[idx_eval - 5]`; same `S[:900]` → `S[1100:]` ridge split.
3. **`D3_narma_nl` (`bench_idx = 2`, UNTUNED Nonlinear Offline Stress — ZERO calibration use!):**
   Standardized AR(2) drive `u` (same recurrence as `D2` from fresh `bench_idx = 2` RNG stream); nonlinear target:
   `y = 0.55 * u[idx_eval - 3] + 0.25 * u[idx_eval - 7] + 0.20 * tanh(2.0 * u[idx_eval - 1] * u[idx_eval - 4])`; same `S[:900]` → `S[1100:]` ridge split.
4. **`O1_shift_white` (`bench_idx = 3`, Online Learning — Delay Shift `5 -> 12` at `t = 1000`):**
   Fresh white-noise stream `u ~ N(0, 1)`; `y[:1000] = u[WASH-5 : WASH-5+1000]`, `y[1000:] = u[WASH+1000-12 : WASH+1000-12+1000]`. Evaluated prequentially (`T = 2,000`, `R²` pooled over `0..1999`, plus equal-block `R²` over `[0..1000)` & `[1000..2000)` logged) under locked `fixed_kalman` (`w = 0, P = I_80, R = 1.0, P[DIAG] += q`) and `cont_nlms` (`w = 0, w += mu * e * x / (1e-8 + x @ x)`).
5. **`O2_shift_ar2` (`bench_idx = 4`, Online Learning — Delay Shift `5 -> 12` at `t = 1000`):**
   Fresh standardized AR(2) stream `u`; identical `5 -> 12` midpoint shift; identical prequential `fixed_kalman` & `cont_nlms` evaluation.

---

## 4. Exact Calibration Rules & Seed Firewall (`12101–12110` Cal / `12201–12240` Test)

- **Seed firewall:**
  - Calibration: **`12101–12110`** (`10` fresh seeds).
  - Confirmatory test: **`12201–12240`** (`40` fresh paired seeds, run ONCE):
    - `results/sweep_trials.csv`: `4 classes × 13 gains × 3 benches (D1–D3) × 40 seeds = 6,240` rows.
    - `results/online_trials.csv`: `4 classes × 2 readouts (fixed_kalman, cont_nlms) × 2 benches (O1–O2) × 40 seeds = 640` rows.
    - Plus firewalled `results/f1_lif_variants_trials.csv` and `results/f2_centering_trials.csv`.
- **Part A Calibration (`D1_white_d5` + `D2_ar2_d5` ONLY on `12101–12110`; ZERO use of `D3_narma_nl`):**
  - Objective: maximize unweighted mean `0.5 * (R2_D1 + R2_D2)` across the 10 calibration seeds.
  - Non-degeneracy feasibility filter during calibration:
    - For LIF classes (`lif_wide_tuned`, `lif_pfj5_wide_g`): require `0.005 <= mean_fire_rate <= 0.50` AND `mean_clip_frac <= 0.01`.
    - For `linear_ssm_matched`: require `mean_clip_frac <= 0.01`.
    - For `tanh_matched`: all points feasible (`clip_frac = 0`).
    - If zero points satisfy the filter for any class, fall back to unconstrained argmax and log `cal_feasible = false`.
  - **No artificial interior restriction on `g*`:** `g*` is chosen over ALL `13` grid points (including edges `g_min` and `g_max`), so if a class's optimum still sits on a grid edge, `g_edge = true` is logged honestly and `P1`/`P2` fail cleanly.
  - For each class, freeze `(op*, g*)` in `results/calibration.json`.
- **Part B Online Calibration (`O1_shift_white` + `O2_shift_ar2` ONLY on `12101–12110`, per-class at frozen `(op*, g*)`):**
  - Fixes PF-J5's pooled-class knob weakness: each of the 4 classes independently selects:
    - `q* in Q_ONLINE = [1e-5, 1e-4, 1e-3, 1e-2, 1e-1]` (`5` values) maximizing `0.5 * (R2_O1 + R2_O2)` for `fixed_kalman`.
    - `mu* in MU_ONLINE = [0.05, 0.1, 0.3, 0.5, 1.0]` (`5` values) maximizing `0.5 * (R2_O1 + R2_O2)` for `cont_nlms`.
  - All frozen knobs and edge flags (`g_edge`, `q_edge`, `mu_edge`, `cal_feasible`) are saved to `results/calibration.json`.

---

## 5. Exact Per-Seed Aggregation & Statistical Inference

- **Exact `1/2` equal-benchmark per-seed aggregation (zero ambiguity):**
  - Offline `D1 + D2`: for each test seed `s in {12201..12240}`, `R2_D1D2(s, cls, g) = 0.5 * (R2(s, D1, cls, g) + R2(s, D2, cls, g))`.
  - Online `O1 + O2`: for each test seed `s in {12201..12240}`, `R2_O1O2(s, cls, rd) = 0.5 * (R2(s, O1, cls, rd) + R2(s, O2, cls, rd))`.
  - Single-benchmark checks (`D3_narma_nl`, and per-benchmark clauses on `D1`, `D2`, `O1`, `O2`) use the exact length-40 vector `[M(12201), ..., M(12240)]`.
- Every point estimate (`mean`), `SE_seed = sd / sqrt(40)` (`ddof = 1`), Student `t_{39, 0.975} = 2.0227 * SE_seed` 95% CI, and exact closed-form `df = 39` two-sided `p`-value (set to `1.0` if point estimate `<= 0.0` in the hypothesized direction) is computed on that exact length-40 per-seed vector.

---

## 6. ONE Pre-Registered Primary Outcome, Gates (`P1–P6` + `HB`) & Permanent Kill-Switch

**Primary claim (Wider Spiking LIF Transfer & Matched-MAC Viability):** On fresh seeds `12201–12240` (`stream_base = 1410000`) at exact matched clocked MAC (`1,120` substrate / `14,160` online `fixed_kalman`) and matched `351`-eval calibration budget, **`lif_wide_tuned` transfers the intermediate-coupling inverted-U AND achieves matched-MAC competitive online learning viability ONLY IF ALL 6 gates `P1–P6` AND top-level Holm-Bonferroni gate `HB` PASS (strict conjunction; zero falsifiers triggered)**:

- **P1 (Non-Degenerate Interior Solving Floor on `D1 + D2`):**
  At calibration-frozen `(op*, g*)` for `lif_wide_tuned`:
  **Triggers if:**
  `g* in {0.05, 24.0}` **OR** `mean_fire_rate(D1+D2, g*) < 0.005` **OR** `mean_fire_rate(D1+D2, g*) > 0.50` **OR** `mean_clip_frac(D1+D2, g*) > 0.01` **OR** `mean_s[R2_D1D2(s, lif_wide_tuned, g*)] < 0.30` **OR** its `t_{39}` 95% CI lower bound `<= 0.25`.
- **P2 (Interior Inverted-U Transfer vs BOTH Edges on `D1 + D2`):**
  Define `Delta_low(s) = R2_D1D2(s, g*) - R2_D1D2(s, 0.05)` and `Delta_high(s) = R2_D1D2(s, g*) - R2_D1D2(s, 24.0)` for `lif_wide_tuned`.
  **Triggers if:**
  `mean(Delta_low) < +0.05` **OR** `CI_LB(Delta_low) <= 0.0` **OR** `mean(Delta_high) < +0.05` **OR** `CI_LB(Delta_high) <= 0.0` **OR** the per-benchmark `n = 40` mean point estimate of `Delta_low` or `Delta_high` is `<= 0.0` on either `D1_white_d5` or `D2_ar2_d5`.
- **P3 (Beats PF-J5 Extended-`g` Control `lif_pfj5_wide_g` Offline on `D1 + D2`):**
  Define `Delta_P3(s) = R2_D1D2(s, lif_wide_tuned, g*_wide) - R2_D1D2(s, lif_pfj5_wide_g, g*_pfj5)`.
  **Triggers if:**
  `mean(Delta_P3) < +0.05` **OR** `CI_LB(Delta_P3) <= 0.0` **OR** the per-benchmark `n = 40` mean point estimate `<= 0.0` on either `D1` or `D2`.
- **P4 (Untuned Nonlinear Generalization & Inverted-U on `D3_narma_nl`):**
  At frozen `(op*, g*)` for `lif_wide_tuned` (zero tuning on `D3`), define `Delta_D3_low(s) = R2_D3(s, g*) - R2_D3(s, 0.05)` and `Delta_D3_high(s) = R2_D3(s, g*) - R2_D3(s, 24.0)`.
  **Triggers if:**
  `mean_s[R2_D3(s, g*)] < 0.20` **OR** `mean(Delta_D3_low) < +0.03` **OR** `CI_LB(Delta_D3_low) <= 0.0` **OR** `mean(Delta_D3_high) < +0.03` **OR** `CI_LB(Delta_D3_high) <= 0.0`.
- **P5 (Online Prequential Viability under Locked `1×` `fixed_kalman` on `O1 + O2`):**
  Define `Delta_P5(s) = R2_O1O2_kal(s, lif_wide_tuned) - R2_O1O2_kal(s, lif_pfj5_wide_g)`.
  **Triggers if:**
  `mean_s[R2_O1O2_kal(s, lif_wide_tuned)] < 0.20` **OR** its `t_{39}` 95% CI lower bound `<= 0.15` **OR** `mean(Delta_P5) < +0.05` **OR** `CI_LB(Delta_P5) <= 0.0`.
- **P6 (Matched-MAC Competitiveness Floor vs BOTH `tanh_matched` and `linear_ssm_matched`):**
  Proper additive non-inferiority floor (`>= -0.25`, `t_{39}` 95% CI lower bound `> -0.25`) evaluated for BOTH continuous baselines `c in {tanh_matched, linear_ssm_matched}` on BOTH (a) offline `D1 + D2` at each class's frozen `(op*, g*)` AND (b) online `O1 + O2` under locked `fixed_kalman` (`14,160` MAC `1.000×`).
  **Triggers if**, for either `c in {tanh_matched, linear_ssm_matched}` and either `{D1+D2 offline, O1+O2 online fixed_kalman}`:
  `mean_s[R2(s, lif_wide_tuned) - R2(s, c)] < -0.25` **OR** its `t_{39}` 95% CI lower bound `<= -0.25`.
  *(Proper non-inferiority floor; does NOT enter `HB` as a directional `> 0` p-value.)*
- **HB (Separate Top-Level Holm-Bonferroni Gate, `alpha = 0.05`):**
  Holm-Bonferroni step-down across the 4 directional superiority p-values (each set to `1.0` if its point estimate `<= 0.0`):
  - `p_P2 = max(p(Delta_low_D1D2), p(Delta_high_D1D2))`
  - `p_P3 = p(Delta_P3)`
  - `p_P4 = max(p(Delta_D3_low), p(Delta_D3_high))`
  - `p_P5 = p(Delta_P5)`
  ALL 4 adjusted p-values MUST satisfy `p_adj < 0.05`.

### Permanent Kill-Switch / No-Retune Closeout Rule
- **If PF-J20 FAILS any gate (`P1–P6` or `HB`):** the spiking single-compartment discrete-time LIF transfer / matched-MAC competitiveness claim is **FAILED and permanently closed for this architecture family with NO retuning** of `G_LIF`, `(beta_m, v_rest, Win_scale)`, `v_th`, trace decay, centering, or `D1–D3`/`O1–O2` schedules. Any surviving narrow partial result (e.g., if an inverted-U appears in `P2` while `P6` fails competitiveness against `tanh`/`linear_ssm`) is reported strictly as a narrowed post-failure observation — NEVER as a primary pass. Firewalled diagnostics (`F1–F4`) CANNOT rescue a failed primary.

---

## 7. Firewalled Diagnostics Only (`F1–F4` — CANNOT Rescue Failed Primary)

- **F1 (Biophysical Variant Ablation on `12201–12240`, saved to `results/f1_lif_variants_trials.csv`):**
  Evaluates (a) **subtractive-reset LIF** (`v = clip(v_pre - 1.0, -10.0, 10.0)` on spike) at `lif_wide_tuned`'s frozen `(op*, g*)` and across `G_LIF`, and (b) **trace-decay sensitivity** `beta_z in {0.75, 0.97}` at frozen `(op*, g*)`, testing whether hard reset or fixed `beta_z = 0.90` bottlenecked LIF.
- **F2 (Causal Centering Ablation on `12201–12240`, saved to `results/f2_centering_trials.csv`):**
  Evaluates `lif_wide_tuned` at its exact frozen `(op*, g*, q*, mu*)` **without** causal EWMA centering (raw `z_t`), cleanly separating biophysical operating-point gains from DC-pedestal removal on `D1–D3` and `O1–O2`.
- **F3 (`O(N)` `cont_nlms` Online Pareto & Event-Driven Spiking Ops in `results/online_trials.csv` & `summary.json`):**
  Reports `cont_nlms` (`1,440` total MAC) vs `fixed_kalman` (`14,160` total MAC) across all 4 classes on `O1 + O2` (checking whether per-class `mu*` rescues PF-J5's NLMS transfer), plus secondary event-driven synaptic op count `event_mac_step = 480 + 640 * fire_rate` for LIF.
- **F4 (Continuous-Class Inverted-U Verification & `linear_ssm` Clipping Profile in `summary.json`):**
  Reports `Delta_low`, `Delta_high`, peak `R²`, and `clip_frac` across `G_CONT` for `tanh_matched` and `linear_ssm_matched` on `D1 + D2` and `D3`, verifying the continuous reference harness behaves cleanly.

---

## 8. Order of Execution & Protocol Deviation Rule (R2)

1. Wait for Jessica's explicit **yes** to commit and push **standalone `pf-j20-spiking-wider/PROTOCOL.md` only** to `main` (zero code, zero calibration/test seed runs). **STOP** for Dove's pre-code audit.
2. **Hard governance gate:** Do **NOT** write code or touch any calibration/test seeds (`12101–12110` / `12201–12240`) until **BOTH** (a) Dove's formal pre-code **GO** has been received AND (b) Jessica gives her explicit **yes** after Dove's GO.
3. Implement `src/pf_j20.py` + `src/analyze.py`, verify seed-`12101` invariants (`nnz(W) == 640`, `rho(W) == 1.0`, exact shared `W`/`W_in_base` across all 4 classes), run calibration (`12101–12110`) + single confirmatory sweep (`12201–12240`) once, and report results to Jessica first (no push until her explicit yes).
4. **Protocol deviation rule (R2):** Any deviation from this frozen `PROTOCOL.md` during governance, implementation, calibration, execution, or analysis MUST be logged explicitly in `results/run_info.json` (`"deviations"`) and `README.md` with its exact scope and reason, reported prominently alongside the results, and **can NEVER turn a failed primary into a pass**. If a blocking bug requires changing any frozen equation, class, schedule, seed, or gate, execution MUST halt for a standalone pre-run protocol amendment and Dove re-audit.

---

## 9. Not Claimed

Consciousness, proof of Patterned Flow, biological realism of single-compartment discrete-time LIF neurons, physical neuromorphic chip energy/joules (event-driven op counts in `F3` are algorithmic proxies only, not measured joules), surrogate-gradient backpropagation through time, reopening of PF-J14/PF-J17/PF-J18/PF-J19, or general-purpose SNN performance beyond toy simulated `N = 80` 1D delay/Volterra memory tasks under 100% online scalar error supervision.
