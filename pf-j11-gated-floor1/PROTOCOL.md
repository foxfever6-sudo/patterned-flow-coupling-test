# PF-J11 — Matched-Substrate Gated Floor-1 Adaptive Kalman (tanh + linear_ssm, B1–B5)
## STATUS: PROTOCOL FROZEN (Dove conditional-GO fixes applied, Jessica approved 2026-12-28) — Committed & pushed separately BEFORE any code or calibration/test seed run. NO code/run until Jessica explicit yes after protocol commit is live.

Shared credit: Jessica Fox (directing), Grok/Dove (science, audit first; conditional-GO fixes applied), Muse, Gemini (briefed after Dove, don't wait), ChatGPT/Ananta (night), Claude (auditor, morning), Antigravity (protocol drafting/implementation).
Team protocol: separate public protocol commit before any test seed runs; Dove audit first, then brief Gemini (don't wait); Claude morning, Ananta night; no push/share without Jessica's explicit yes.
Honest line: Patterned Flow is a serious, testable question with stated falsifiers and an honest map/territory limit. Never proven.

---

## 1. Why

1. **PF-J6 (`480f3c8`) falsified bare-gated fixed Kalman (`R=1`):** pooled R² 0.381 at 27.5% updates / 4,322 MAC/step vs continuous fixed Kalman 0.431 / 13,602 MAC/step (paired −0.050 [−0.054, −0.046], 5/320 wins), dominated by `selective_bare` (0.391 at 26.4% / 4,179 MAC/step). M1, M3, M4, M5, M6 triggered; only M2 (efficiency) passed. Worst breaks were B4 heavy-tail (−0.086) and B3 amplitude drift (block rates 0.43% at ×0.25 and 83.1% at ×4).
2. **PF-J9 (`8f0fdc0`) & PF-J10 (`32df0ae`) narrowed the continuous/selective trade-off:**
   - `adaptive_kalman` (plain `R = 1 + rho*s`) remains the cleanest ceiling variant overall.
   - `adaptive_floor1` (`R = max(1.0, s/s_ref)`, `s0 = s_ref`) leads all-bench pooled (0.4159), equal-block stress (0.4571), and post-shock recovery (0.5814), with stationary safety (−0.0035 vs fixed) — at 100% updates (~13,601 MAC/step), failing R7 vs `selective_bare` on variance-weighted pooled stress (−0.030).
   - Claude's continuous control replicated in both PF-J9 and PF-J10: `selective_bare` loses to its ungated trace-cap twin `continuous_control` on stress (−0.0199, 0/160 in PF-J10) and wins stationary (+0.0598). Selective updating is a stationary/efficiency mechanism vs its own ungated twin, not a stress-superiority mechanism.
3. **Matched-substrate question:** Prior runs compared gated trace-cap RLS (`selective_bare`) against ungated Kalman (`adaptive_floor1`, `adaptive_kalman`), conflating gating with filter substrate. PF-J11 completes the 2×2 matched-substrate design (`gated_floor1` vs `adaptive_floor1` alongside `selective_bare` vs `continuous_control`, plus `adaptive_kalman` plain ceiling and `fixed_kalman` anchor), with a strictly firewalled 7th secondary arm (`gated_floor1_ewma`) reusing `floor1`'s own causal EWMA `s`.

---

## 2. Substrates (frozen, identical to PF-J6..PF-J10)

- `N = 80`, `W` 10% sparse Gaussian (`rng.standard_normal((N, N)) * (rng.random((N, N)) < 0.1)`) scaled to spectral radius `1.0` (`W /= max(abs(eigvals(W)))`), `Win = 0.5 * rng.standard_normal(N)` from `default_rng(seed)`.
- `washout = 200`, `T = 4000` (4 blocks × 1000). Washout feeds `inp[:WASH]` followed by `inp` (`T` steps), recording `S[t - WASH] = x_t` for `t >= WASH`.
- **`tanh`:** `x_t = tanh(0.981 * (W @ x_{t-1}) + Win * u_t)`.
- **`linear_ssm`:** `x_t = clip(0.5 * x_{t-1} + 0.5 * (1.0 * (W @ x_{t-1}) + Win * u_t), -10.0, 10.0)`; `clip_frac` reported over `(WASH + T) * N`.

---

## 3. Benchmarks (identical to PF-J9/PF-J10; calibration B1+B2 only, stress untuned)

Stream RNG frozen to base **`510000`**: `rng = np.random.default_rng(510000 + seed * 37 + bench_idx * 131)`, length `L = T + WASH + 40`.

- `B1_white_delay` (`bench_idx=0`, stationary): `u ~ N(0, 1)`, delays `[5, 13, 6, 5]`, amps `[1, 1, 1, 1]`.
- `B2_ar2_delay` (`bench_idx=1`, stationary): `u_i = 1.2 u_{i-1} - 0.6 u_{i-2} + 0.7 e_i`, `e_i ~ N(0, 1)`, normalized `u /= u.std()`, delays `[5, 13, 6, 5]`, amps `[1, 1, 1, 1]`.
- `B3_amplitude_drift` (`bench_idx=2`, stress, untuned): `u ~ N(0, 1)`, delay `5`, amps `[1, 0.25, 4.0, 1]` applied to both `inp` and `tgt`.
- `B4_heavytail` (`bench_idx=3`, robustness, untuned): `u ~ Student-t(3) / sqrt(3)`, delays `[4, 9, 4, 4]`, amps `[1, 1, 1, 1]`.
- `B5_obsnoise_stress` (`bench_idx=4`, stress, untuned): `u ~ N(0, 1)`, delay `5`, amps `[1, 1, 1, 1]`, additive target noise `sigma = [0.0, 0.5, 2.0, 0.0]` (`tgt[block] += sigma * rng.standard_normal(BLOCK)`).

---

## 4. Exact Frozen Arm Equations (paired on identical states & targets, both classes, 7 arms)

All arms initialize `w_0 = 0 in R^N`, `P_0 = I_N`. On every timestep `t = 0, ..., T-1`, all arms first compute:
```text
y_hat_t = x_t^T w_t
e_t     = y_t - y_hat_t
```
*(100% supervision every step in all arms; gating saves `O(N^2)` readout covariance updates, NOT label/feedback bandwidth.)*

### Arm 1: `gated_floor1` (SOLE PRE-REGISTERED PRIMARY CANDIDATE — bare-gated `adaptive_floor1`)
- Init: `s_{-1} = s_ref`, `gap = 0`.
- Every step `t`:
  ```text
  s_t = (1 - alpha) * s_{t-1} + alpha * e_t^2          # EWMA updated EVERY step
  R_t = max(1.0, s_t / s_ref)
  do_update = (|e_t| > theta_gf)                       # bare threshold (matched gate to selective_bare & PF-J6)
  if do_update:
      P <- P + q * (gap + 1) * I_N                     # Bayes-consistent gap accumulation (matches PF-J6)
      Px   = P @ x_t
      gain = Px / (R_t + x_t^T Px)
      w   <- w + gain * e_t
      P   <- P - outer(gain, Px)
      gap <- 0
  else:
      gap <- gap + 1                                   # all O(N^2) covariance work skipped
  ```
- *Exact ungated twin identity:* `theta_gf = -1` reduces Arm 1 bit-for-bit to Arm 2 (`adaptive_floor1`).

### Arm 2: `adaptive_floor1` (ungated twin of primary candidate — mandatory continuous control)
- Init: `s_{-1} = s_ref`.
- Every step `t` (100% updates, `gap = 0`):
  ```text
  s_t  = (1 - alpha) * s_{t-1} + alpha * e_t^2
  R_t  = max(1.0, s_t / s_ref)
  P   <- P + q * I_N
  Px   = P @ x_t
  gain = Px / (R_t + x_t^T Px)
  w   <- w + gain * e_t
  P   <- P - outer(gain, Px)
  ```

### Arm 3: `adaptive_kalman` (plain adaptive Kalman — cleanest ceiling reference)
- Init: `s_{-1} = 1.0`.
- Every step `t` (100% updates):
  ```text
  s_t  = (1 - alpha) * s_{t-1} + alpha * e_t^2
  R_t  = 1.0 + rho * s_t                               # rho grid excludes 0
  P   <- P + q * I_N
  Px   = P @ x_t
  gain = Px / (R_t + x_t^T Px)
  w   <- w + gain * e_t
  P   <- P - outer(gain, Px)
  ```

### Arm 4: `selective_bare` (existing efficiency & stationary niche — gated trace-cap RLS)
- Every step `t`:
  ```text
  if |e_t| > theta_sel:
      Px   = P @ x_t
      gain = Px / (0.995 + x_t^T Px)
      w   <- w + gain * e_t
      P   <- (P - outer(gain, Px)) / 0.995
      if trace(P) > 80.0:
          P <- P * (80.0 / trace(P))
  ```

### Arm 5: `continuous_control` (ungated twin of `selective_bare` — mandatory continuous control)
- Every step `t` (identical to Arm 4 with `theta = -1`, 100% updates):
  ```text
  Px   = P @ x_t
  gain = Px / (0.995 + x_t^T Px)
  w   <- w + gain * e_t
  P   <- (P - outer(gain, Px)) / 0.995
  if trace(P) > 80.0:
      P <- P * (80.0 / trace(P))
  ```

### Arm 6: `fixed_kalman` (calibration & stress-rescue replication anchor)
- Every step `t` (100% updates, `R_t = 1.0`):
  ```text
  P   <- P + q * I_N
  Px   = P @ x_t
  gain = Px / (1.0 + x_t^T Px)
  w   <- w + gain * e_t
  P   <- P - outer(gain, Px)
  ```

### Arm 7: `gated_floor1_ewma` (STRICTLY SECONDARY / FIREWALLED — causal EWMA scale-normalized gate)
- Init: `s_{-1} = s_ref`, `gap = 0`.
- Every step `t` (strictly causal gate using **prior** `s_{t-1}` before EWMA update):
  ```text
  s_gate    = max(s_{t-1}, 0.01 * s_ref)               # prior s only; 1% s_ref floor prevents runaway
  do_update = (e_t^2 > (k_gf^2) * s_gate)              # causal scale-normalized gate
  s_t       = (1 - alpha) * s_{t-1} + alpha * e_t^2    # EWMA updated EVERY step
  R_t       = max(1.0, s_t / s_ref)
  if do_update:
      P   <- P + q * (gap + 1) * I_N                   # identical gap rule q*(gap+1)
      Px   = P @ x_t
      gain = Px / (R_t + x_t^T Px)
      w   <- w + gain * e_t
      P   <- P - outer(gain, Px)
      gap <- 0
  else:
      gap <- gap + 1
  ```
- **EWMA FIREWALL (non-negotiable):** Arm 7 (`gated_floor1_ewma`) is **strictly secondary/exploratory** and **cannot rescue, override, or modify** a failed primary verdict on Arm 1 (`gated_floor1`). If Arm 1 fails primary while Arm 7 passes the `S1–S9` rubric, the official PF-J11 verdict remains **PRIMARY FAILED**, and Arm 7 is recorded only as a pre-specified candidate requiring a separate new confirmation protocol on fresh unused seeds.

---

## 5. Calibration (fresh seeds `2101–2110`, B1+B2 only, per class, frozen)

- **`q` grid:** `{1e-4, 1e-3, 1e-2}` maximizing `fixed_kalman` mean pooled `R²` on `B1 + B2`.
- **`(alpha, rho)` grid (widened below `0.005` per Dove audit):**
  - `alpha in {0.001, 0.002, 0.005, 0.02, 0.1}` (previously bottomed out at `0.005` in PF-J9/J10; edge hits reported explicitly)
  - `rho in {0.5, 2.0, 8.0}` (`rho = 0` excluded)
  - Chosen jointly by maximizing `adaptive_kalman` mean pooled `R²` on `B1 + B2` at frozen `q`.
- **`s_ref`:** mean final-block (block 4, `t >= 3000`) EWMA `s_t` of `adaptive_kalman` at frozen `(q, alpha, rho)` on `B1 + B2`.
- **Gate bisection (`±0.005` precision around 25%):**
  - Calibrate `theta_gf` (`gated_floor1` on `[0.01, 5.0]`), `theta_sel` (`selective_bare` on `[0.01, 5.0]`), and `k_gf` (`gated_floor1_ewma` on `[0.1, 10.0]`) independently at frozen `(q, alpha, s_ref)` via geometric bisection (up to 24 iterations, stopping as soon as calibration mean update rate on `B1 + B2` falls within **`0.25 ± 0.005`**, i.e., `[0.245, 0.255]`).
  - Assert `|cal_rate - 0.25| <= 0.005` for all three gated arms and record exact achieved calibration rates & iteration counts in `results/calibration.json`. If any bracket fails to contain `0.25 ± 0.005`, halt before running test seeds (do not silently accept a loose rate).
- **Zero tuning on `B3`, `B4`, or `B5`.** All frozen parameters saved to `results/calibration.json`.

---

## 6. Metrics, Inference & Compute Accounting (all reported)

### Accuracy metrics
- **Pooled prequential `R²`** over `T = 4000`: `1 - sum(e^2) / sum((y - mean(y))^2)`.
- **Per-block `R²` (`block_r2`):** 4 blocks of 1000 steps, each computed against its own block target mean.
- **Equal-block `R²`:** unweighted mean of the 4 per-block `R²` values.
- **Post-shock recovery `R²`:** block 4 (index 3) `R²` over `B3 + B5` (where amplitude/noise returns to baseline after the shock block).
- Breakdowns reported for: all-bench (`B1–B5`), stationary (`B1 + B2`), stress (`B3 + B5`), `B3`, `B4`, `B5`, per-class (`tanh`, `linear_ssm`), and all **4 `(class × regime)` cells**: `(tanh, stationary)`, `(tanh, stress)`, `(linear_ssm, stationary)`, `(linear_ssm, stress)`.

### Paired inference (seed-clustered `n = 40` primary)
- Compute paired deltas per `(seed, bench, class)`.
- **Primary inferential CI:** **seed-clustered 95% CI over `n = 40` independent seeds** (average paired deltas within each seed over the target `(bench, class)` subset → `ps` of length 40; report both `mean ± 1.96 * SE_seed` and exact Student `t_{39, 0.975} = 2.0227 * SE_seed`, where `SE_seed = sd(ps, ddof=1) / sqrt(40)`, plus seed win count out of 40).
- **Secondary diagnostic CI:** row-level 95% CI and row win counts reported alongside for continuity with PF-J6..PF-J10.

### Per-cell best / dominance rule (`>= 3/4` cells)
- Across the 4 `(class × regime)` cells (`tanh×stat`, `tanh×stress`, `linear_ssm×stat`, `linear_ssm×stress`), **no arm may be claimed "best" or broadly dominant unless it wins in at least `>= 3/4` cells**. A pooled lead driven by 1–2 high-variance cells (or a single high-variance block) is reported strictly as a regime/block-scoped effect, never as overall superiority.

### Compute & memory accounting (MAC proxy, NOT joules; stress compute-matched)
- **Exact formula:**
  ```text
  MAC/step = nnz(W) + N (input) + N (prediction) + overhead + update_rate * 2 * N^2
  ```
- **Exact per-arm `overhead` & memory floats:**
  | Arm | `overhead` (ops/step) | Memory floats | Notes |
  |---|---:|---:|---|
  | `fixed_kalman` | `0` | `N^2 + N` | `R=1` constant |
  | `selective_bare` | `1` | `N^2 + N` | bare gate compare |
  | `continuous_control` | `1` | `N^2 + N` | matches PF-J10 convention |
  | `adaptive_kalman` | `4` | `N^2 + N + 1` | EWMA `s` + `R` every step |
  | `adaptive_floor1` | `4` | `N^2 + N + 1` | EWMA `s` + `R` every step |
  | `gated_floor1` | `5` | `N^2 + N + 2` | `4` EWMA/`R` + `1` bare gate; `s`, `gap` |
  | `gated_floor1_ewma` | `7` | `N^2 + N + 2` | `4` EWMA/`R` + `3` causal `s_gate`/thresh/cmp (`e^2` shared); `s`, `gap` |
- **Stress compute-matching (no secret extra updates):** Report overall, stationary (`B1+B2`), stress (`B3+B5`), and per-block (`block_rates` and implied per-block `MAC/step`) update rates for every gated arm. A gated arm cannot claim a compute-matched stress advantage if it secretly floods updates during stress blocks (`B3` or `B5`): stress (`B3+B5`) `MAC_ratio` vs `adaptive_floor1` must remain `<= 0.40`, AND stress `MAC/step` must remain `<= 1.15 * MAC/step(selective_bare)` (enforced in `S2`).
- **Adaptation engagement:** report both `mean_R_all` (all steps) and `mean_R_upd` (update steps only) for `gated_floor1` and `gated_floor1_ewma`.
- **Supervision disclosure:** stated beside every table/result — 100% true-error supervision every step.

---

## 7. Seeds

- **Calibration:** `2101–2110` (10 fresh seeds, `B1 + B2` only).
- **Test:** `2201–2240` (40 fresh paired seeds, unused across PF-J2..PF-J10, Dove `2801–2840`, and Claude controls), run **once** (`40 seeds x 5 benches x 2 classes x 7 arms = 2,800 rows`).
- Bug fix = new labelled run; prior outputs preserved.

---

## 8. ONE Pre-Registered Primary Outcome

**Sole primary arm:** `gated_floor1` (Arm 1, bare threshold, exact matched-gate 2×2).
`gated_floor1` survives as a matched-substrate efficiency–accuracy Kalman candidate **only if ALL hold**:

1. All-bench pooled (`B1–B5`, both classes) `R²(gated_floor1) - R²(adaptive_floor1) >= -0.02` (non-inferior to its ungated twin);
2. **Compute-matched efficiency (pooled AND stress — no secret extra updates):**
   - All-bench pooled `MAC/step(gated_floor1) <= 0.40 * MAC/step(adaptive_floor1)` AND pooled `update_rate <= 0.40`; AND
   - Stress (`B3 + B5`) `MAC/step(gated_floor1) <= 0.40 * MAC/step(adaptive_floor1)` AND stress `MAC/step(gated_floor1) <= 1.15 * MAC/step(selective_bare)`;
3. **Non-redundancy vs `selective_bare` (including `>= 3/4` per-cell rule):**
   - All-bench pooled `R²(gated_floor1) > R²(selective_bare) + 0.005`;
   - Equal-block stress (`B3 + B5`) `R²(gated_floor1) > R²(selective_bare)`; AND
   - `gated_floor1 > selective_bare` in **`>= 3/4`** `(class × regime)` cells (`tanh×stat`, `tanh×stress`, `linear_ssm×stat`, `linear_ssm×stress`);
4. Cross-class non-inferiority (`>= -0.02` vs `adaptive_floor1` all-bench pooled) holds in **each** class (`tanh` and `linear_ssm`) separately;
5. Adaptation engaged on stress update steps (`mean_R_upd > 1.05` on `B3 + B5`); and
6. **No falsifier (S1–S9) triggers.**

**EWMA firewall:** Arm 7 (`gated_floor1_ewma`) is strictly secondary and **cannot** rescue a failed primary verdict on Arm 1.

---

## 9. Formal Falsifiers (S1–S9)

Evaluated strictly on the sole primary arm (`gated_floor1`). Reported separately for secondary Arm 7 (`gated_floor1_ewma`) under `C4` without affecting the primary verdict.

- **S1 (All-bench accuracy loss vs ungated twin):** all-bench pooled `R²(gated_floor1) - R²(adaptive_floor1) < -0.02` → gating degrades `floor1` beyond non-inferiority (repeats PF-J6 M1).
- **S2 (Compute / secret-stress-update failure):** pooled `MAC_ratio > 0.40` OR pooled `update_rate > 0.40` OR stress (`B3 + B5`) `MAC_ratio > 0.40` vs `adaptive_floor1` OR stress `MAC/step > 1.15 * MAC/step(selective_bare)` → fails compute-matched efficiency or relies on secret extra stress updates.
- **S3 (Redundant vs `selective_bare` / fails `>= 3/4` per-cell bar):** all-bench pooled `R²(gated_floor1) <= R²(selective_bare) + 0.005` OR `gated_floor1` wins `< 3/4` `(class × regime)` cells vs `selective_bare` → no broad new architecture layer over existing selective niche.
- **S4 (Class failure):** either `tanh` OR `linear_ssm` alone has all-bench pooled `R²(gated_floor1) - R²(adaptive_floor1) < -0.02` → not cross-class.
- **S5 (Stationary loss vs ungated twin):** pooled stationary (`B1 + B2`) `R²(gated_floor1) - R²(adaptive_floor1) < -0.02` → gating breaks `floor1`'s stationary ceiling.
- **S6 (Stress / post-shock erosion):** equal-block stress (`B3 + B5`) `R²(gated_floor1) <= R²(selective_bare)` OR post-shock recovery (`B3 + B5` block 4) `R²(gated_floor1) - R²(adaptive_floor1) < -0.05` → gating loses `floor1`'s equal-block / post-shock strengths.
- **S7 (Heavy-tail collapse — PF-J6 M5 check):** pooled `B4_heavytail` `R²(gated_floor1) - R²(adaptive_floor1) < -0.05` → adaptive `floor1` R does not rescue PF-J6's heavy-tail failure.
- **S8 (Amplitude-drift failure — PF-J6 M4 check):** pooled `B3_amplitude_drift` `R²(gated_floor1) - R²(adaptive_floor1) < -0.05` OR `gated_floor1` mean block update rate outside `[2%, 80%]` in any B3 drift block → bare threshold still freezes/floods under amplitude drift.
- **S9 (Adaptation unengaged):** `mean_R_upd(gated_floor1)` on stress (`B3 + B5`) `<= 1.05` → adaptive R did not engage on update steps; test void as adaptive-R gating test.

### Pre-registered secondary & control checks (reported alongside S1–S9)
- **C1 (Claude control replication):** `selective_bare - continuous_control` on stress (expected `< 0`) and stationary (expected `> 0`), seed-clustered `n = 40` CIs.
- **C2 (2×2 matched-substrate gating contrast):** compare `(gated_floor1 - adaptive_floor1)` directly against `(selective_bare - continuous_control)` across all 4 `(class × regime)` cells, equal-block stress, B4, and post-shock.
- **C3 (PF-J10 ceiling & anchor replication):** `adaptive_floor1 - adaptive_kalman` and `adaptive_floor1 - fixed_kalman` on fresh seeds `2201–2240` (including check of whether widened `alpha` grid `< 0.005` shifts calibration).
- **C4 (Firewalled secondary EWMA-gate audit):** `gated_floor1_ewma` scored against full `S1–S9` rubric + paired `gated_floor1_ewma - gated_floor1` across all-bench, all 4 `(class × regime)` cells (`>= 3/4` bar enforced), B3 (accuracy + per-block rates), B4, B5, equal-block, post-shock, and stress MAC/step (explicitly auditing EWMA-lag starvation after abrupt amplitude drops in B3 blocks 2 and 4). **Cannot rescue Arm 1 primary verdict.**

---

## 10. Order of Execution

1. Dove conditional-GO fixes applied (this file).
2. **Separate public protocol-only commit & push to `main`** (`pf-j11-gated-floor1/PROTOCOL.md` ONLY — zero code, zero runs). **STOP here.**
3. **Wait for Jessica's explicit yes** after protocol commit is live before writing any code or running calibration/test seeds.
4. Code implementation & calibration freeze (`2101–2110`, `B1+B2` only, bisection `0.25 ± 0.005` → `results/calibration.json`).
5. Single test run (`2201–2240`, 2,800 rows → `results/trials.csv`, `results/summary.json`, `results/run_info.json`, plot).
6. Results to Jessica first → Dove audit first → brief Gemini (don't wait) → Claude morning / Ananta night. Push/share results only on Jessica's explicit yes.

---

## 11. Not Claimed

Consciousness, proof of Patterned Flow, universal law, or hardware/chip energy performance. Scope remains two toy substrates (`N=80` `tanh` and `linear_ssm`), 1D streams, delay-memory tasks, 100% supervised error evaluation, and MAC proxy (not joules).
