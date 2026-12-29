# PF-J19 — Retention-by-Freezing Mechanism Ablation: Fixed-Share Hedge `R + P` Responsibility Scaling vs No-Freeze (`R_k = 1.0, P_k[diag] += q_h`) on Fresh Switching Schedules (🌟)
## STATUS: PROTOCOL AMENDED (Dove Blocker resolved via Jessica's Reading B — explicit Paper 8 §5.3 P-scaling reconciliation; R1 Arm 7 vs Hedge calibration-budget asymmetry disclosure; R2 Section 9 deviation rule — applied 2026-12-29) — Standalone `PROTOCOL.md`-only amendment BEFORE any code or calibration/test seed runs. Pending Dove fast 3-point GO + Jessica explicit yes before any code/run.

Shared credit: Jessica Fox (directing, 🌟), Grok/Dove (science, audit first; Paper 8 Section 5.3 ablation design incorporated), Muse, Gemini (omitted per Jessica 2026-12-28), ChatGPT/Ananta (night), Claude (auditor, morning), Antigravity / Kite (protocol drafting/implementation).
Team protocol: separate public protocol commit before any code/test seeds; Dove audit first; Claude morning, Ananta night; no push/share without Jessica's explicit yes.
Honest line: Patterned Flow is a serious, testable question with stated falsifiers and an honest map/territory limit. Never proven.

### Hard Non-Reopening & Kill-Switch Compliance Firewall
- **DOES NOT REOPEN PF-J18 (`Z1–Z6` + `HB`):** PF-J18 (`9e07158` → `d781fe5`, Docs v12 `d73294d`, Paper 8 DOI `10.5281/zenodo.25768479`) permanently closed the single-reservoir `N = 80` unrotated `2×2` `tanh` hybrid switching superiority claim (`1/7` gates passed; permanent kill-switch executed). PF-J19 **does NOT retest or reopen `Z1–Z6`**, does NOT retune `unrot_hybrid_50_50`, does NOT reuse PF-J18's `S1–S3` schedules, and does NOT touch PF-J18 seeds (`10101–10110` / `10201–10240`).
- **PF-J17 no-retune compliance:** The `H1–H5` `tanh` above-chord question remains permanently closed. `W_in = 0.5 * N(0, 1)`, `comb_hw = 0.030`, and `excl = 0.080 rad` are inherited unchanged.
- **PF-J14 kill-switch compliance:** Strictly locked Architecture v8 `1×` `fixed_kalman` / Fixed-Share Hedge readouts (zero `3×` per-channel `P_d` decoupled Kalman, zero `25:1` asymmetric variance EWMA).

---

## 1. Why — Testing the Retention-by-Freezing Conjecture (Paper 8 §5.3)

In PF-J18 (`d781fe5`, Paper 8 DOI `10.5281/zenodo.25768479`), two independent unrotated `2×2` `tanh` specialists combined by Fixed-Share Hedge (`hedge_two_n40` at `0.52×` MAC and `hedge_two_n56_isomac` at `0.996×` MAC) beat the monolithic `N = 80` hybrid by `+0.0832` (`40/40` seeds) and `+0.0896` (`39/40` seeds) across `S1–S3`. Paper 8 Section 5.3 explicitly flagged that the proposed causal explanation — **"retention-by-freezing"** (that soft responsibility-weighted `R_k = 1 / max(p[k], 1e-3)` and `P_k[diag] += q_h * p[k]` scaling freeze the inactive specialist's readout weights and covariance across intervening off-regime blocks, avoiding cross-regime weight overwriting) — was **strictly an untested conjecture**, and that PF-J18 also carried a calibration-budget asymmetry between Hedge (`73` evals) and the shared-calibrated hybrid (`48` evals).

**Explicit Reconciliation with Paper 8 §5.3 (`P`-Scaling Governance — Reading B, Approved by Jessica Fox 2026-12-29):** Paper 8 Section 5.3 noted tersely that *"In the proposed ablation, Kalman covariance (`P`) scaling remains disabled."* To eliminate any ambiguity between disabling `P` scaling globally versus disabling `P` scaling in the no-freeze ablation arm, **Reading B governs PF-J19**:
- The **`freeze` primary arms** (`hedge_spec_n48_freeze`, `hedge_hyb_n48_freeze`, and firewalled `L3` `hedge_spec_n40_freeze`) retain **PF-J18's exact frozen responsibility-weighted Kalman equation** from `9e07158` (lines 64–66): **BOTH** `R_k = 1.0 / max(p[k], 1e-3)` AND diagonal process-noise scaling `P_k[DIAG] += q_h * p[k]` are **ON**.
- The **`nofreeze` ablation arms** (`hedge_spec_n48_nofreeze`, `hedge_hyb_n48_nofreeze`, and firewalled `L3` `hedge_spec_n40_nofreeze`) disable **BOTH** `R` scaling AND `P` process-noise scaling (`R_k = 1.0` and `P_k[DIAG] += q_h` regardless of `p[k]`).
- To additionally isolate each scaling factor individually (and explicitly check what happens when `P` scaling is disabled while `R` scaling stays active), **`hedge_spec_n48_r_only`** (`R_k = 1.0 / max(p[k], 1e-3)`, `P_k[DIAG] += q_h` — `P` scaling OFF) and **`hedge_spec_n48_p_only`** (`R_k = 1.0`, `P_k[DIAG] += q_h * p[k]` — `R` scaling OFF) are included as primary Arms 3 & 4 (checked in `M6` non-inferiority and decomposed in `L2`/`L4`).

**Exact testable question of PF-J19 (strictly simulated toy unrotated `2×2` `tanh` reservoirs, `100%` online scalar error supervision, MAC proxy — NOT joules, hardware, or biology):**
On **three brand-new single-episode switching schedules (`R1–R3`)** and **fresh disjoint seeds (`11101–11110` cal / `11201–11240` test)**, with **exact `1.000×` matched MAC/step (`9,808`), exact `1.000×` matched memory (`4,994` floats), and exact `1.000×` matched calibration budget (`73` evals / `72` unique tuples on `R1`)** across all six Hedge arms:
1. Does disabling BOTH `R` and `P` responsibility scaling (`R_k = 1.0`, `P_k[diag] += q_h` regardless of `p[k]`) cause a material drop in equal-block `R²` (`>= +0.02` across `R1+R2+R3`, `>= +0.01` on each untuned out-of-schedule stream `R2` and `R3`)?
2. Does disabling `R + P` freezing specifically degrade **return-transient accuracy** (`r2_return100`, first `100` steps upon returning to a previously seen regime, `>= +0.05`) and directly increase **inactive-expert off-regime weight drift** (`off_drift_norm`, cut by `>= 0.20` absolute and `>= 50%` relative)?
3. Does the `R + P` freezing gain persist **independently of spectral specialization** when both experts are identical-spectrum 50/50 hybrids (`hedge_hyb_n48_freeze - hedge_hyb_n48_nofreeze >= +0.02`) carrying the exact same total harmonic + broadband mode count (`24 + 24` pairs)?
4. How do single-component ablations (`R`-scaling only vs `P`-scaling only) and an iso-state single-readout control (`two_n48_shared_kalman`, exact same `2×48 = 96` specialist states feeding one shared `fixed_kalman` readout) decompose the full effect?

---

## 2. Substrate, Dimension Choice (`N_s = 48`) & Strictly Causal Washout

- **Single substrate class:** `tanh` ONLY: `x_t = tanh(g * (W @ x_{t-1}) + W_in * inp_full[t])` with unrotated `2×2` block-diagonal `W = B(theta)` (`B^T B = I`, `||W||_2 = rho(W) = 1.0`, `|lambda_k| = 1`).
- **Why `N_s = 48` per expert (`2 × 48 = 96` total units, exact `9,808` MAC/step across all 6 Hedge arms):**
  With `4` harmonic centers (`C_harm = [1, 2, 3, 4] * omega_0`), an exact 50/50 hybrid with equal integer pairs per harmonic center requires `4 * n_per` harmonic pairs + `4 * n_per` broadband backbone pairs = `8 * n_per` pairs = `16 * n_per` units (`N_s` divisible by `16`). At PF-J18's `N_s = 40` (`20` pairs), `10 / 4 = 2.5` is non-integer. Setting **`N_s = 48`** (`n_per = 3`: `12` harmonic + `12` `excl_backbone` pairs per hybrid; `n_per = 6`: `24` harmonic or `24` `unif(24)` pairs per pure specialist) gives **exact integer combs, exact 50/50 splits, exact equal total harmonic/broadband capacity (`24 + 24` pairs) between specialist-pair and twin-hybrid arms, exact `9,808` MAC/step (`1.000×`), and exact `4,994` floats (`1.000×`) across all 6 Hedge arms**. Firewalled diagnostic `L3` also evaluates PF-J18's exact `N_s = 40` specialist pair (`hedge_spec_n40_freeze` vs `hedge_spec_n40_nofreeze`, `6,896` MAC) on `R1–R3` to check scale continuity back to `N_s = 40`.
- `D_in = 1`, `D_out = 1`, `WASH = 200`, `T = 4000`, `L_TRAJ = T + WASH + 40 = 4240`.
- **Strictly causal continuous washout (zero phase jump, zero future leakage):** Every benchmark generates continuous length-`WASH + T = 4200` `inp_full[0..4199]` where `inp_full[0..199]` is the true continuous pre-roll of block 0's regime immediately preceding `inp_full[200..4199]`. Every reservoir evolves from `x_{-1} = 0` over `0..4199` and records `S[t - WASH]` for `t >= WASH`.
- **Observational saturation logging:** Every run logs `mean_tanh_slope = mean(1.0 - S^2)` over `T * N_tot` evaluation states.

---

## 3. Exact Frozen Arm Equations, RNG Pairing & Matched MAC Accounting (7 Primary Arms)

### Shared RNG draws from `rng = np.random.default_rng(seed)`
1. `W_in_96 = 0.5 * rng.standard_normal(96)` — shared coordinate-for-coordinate across ALL 7 primary arms:
   - Expert 0 (`x_0`, `N = 48`) uses `W_in_96[:48]`; Expert 1 (`x_1`, `N = 48`) uses `W_in_96[48:96]`.
   - In Arm 7 (`two_n48_shared_kalman`), the concatenated `N = 96` state `[x_0; x_1]` uses the exact same `W_in_96[:48]` and `W_in_96[48:96]`.
   - In Arms 5 & 6 (`hedge_hyb_n48_freeze` / `hedge_hyb_n48_nofreeze`), Expert 0 and Expert 1 have the identical 50/50 hybrid eigen-spectrum driven by independent slices `W_in_96[:48]` and `W_in_96[48:96]` — eliminating exact symmetry degeneracy (`x_0 != x_1` from `t = 0`) without any artificial initial-weight perturbation or spectral specialization.
2. `W_in_80_l3 = 0.5 * rng.standard_normal(80)` — drawn AFTER `W_in_96` and used ONLY by firewalled `L3` (`N_s = 40` continuity pair).

### Exact Eigen-Angle Constructors (Inherited Unchanged from PF-J16..J18)
- `omega_0 = pi / 10`, `C_harm = [1, 2, 3, 4] * omega_0`.
- `comb_n(C_harm, n_per) = concat([c + linspace(-0.03, 0.03, n_per) for c in C_harm])`.
- `unif(M) = [pi * (m + 0.5) / M for m in 0..M-1]`.
- `excl_backbone(C_harm, 12, excl = 0.080)`: exact PF-J16..J18 arc-length midpoint rule over `(0, pi)` excluding `[c - 0.080, c + 0.080]` around each `c in C_harm` (`L_tot = 2.501593 rad`, exact analytical `min_edge_gap = 0.071313 rad >= 0.045 rad` — verified before calibration; script aborts if violated).
- **Specialist pair (`Arms 1–4` & `Arm 7`):** Expert 0 = `comb_n(C_harm, 6)` (`24` harmonic pairs, `N = 48`); Expert 1 = `unif(24)` (`24` uniform broadband pairs covering `(0, pi)`, `N = 48`, identical pure-broadband specialist definition to PF-J15..J18).
- **Non-specialized hybrid twin pair (`Arms 5–6`):** BOTH Expert 0 and Expert 1 use `concat(comb_n(C_harm, 3), excl_backbone(C_harm, 12, 0.080))` (`12` harmonic + `12` broadband pairs = `N = 48` each; `24` harmonic + `24` broadband pairs total across the system).

### Exact Readout & Freeze-Ablation Equations (Fixed-Share Hedge; Herbster & Warmuth 1998)

All 6 Hedge arms (`Arms 1–6`) initialize `p = [0.5, 0.5]`, `w_k = 0 in R^{48}`, `P_k = I_{48}` for `k in {0, 1}`. At each `t = 0..T-1`:
1. **Expert predictions & mixer (IDENTICAL across Arms 1–6):**
   - `yh_0 = x_0 @ w_0`, `yh_1 = x_1 @ w_1`
   - `yh = p[0] * yh_0 + p[1] * yh_1`
   - Clipped squared losses: `l_k = min((tgt[t] - yh_k)^2, 10.0)` for `k in {0, 1}`
2. **Strictly causal Kalman update (using pre-update `p[k]` — ONLY place where the 4 freeze modes differ):**
   - **Mode `freeze` (Arms 1 & 5 — exact PF-J18 `R + P` scaling ON):**
     `R_k = 1.0 / max(p[k], 1e-3)` and `q_eff_k = q_h * p[k]`
   - **Mode `nofreeze` (Arms 2 & 6 — BOTH `R` and `P` scaling DISABLED):**
     `R_k = 1.0` and `q_eff_k = q_h`
   - **Mode `r_only` (Arm 3 — `R` scaling ON, `P` scaling DISABLED):**
     `R_k = 1.0 / max(p[k], 1e-3)` and `q_eff_k = q_h`
   - **Mode `p_only` (Arm 4 — `R` scaling DISABLED, `P` scaling ON):**
     `R_k = 1.0` and `q_eff_k = q_h * p[k]`
   - Then identically for all 4 modes and `k in {0, 1}`:
     - `P_k[DIAG] += q_eff_k`
     - `Px_k = P_k @ x_k`
     - `gain_k = Px_k / (R_k + x_k @ Px_k)`
     - `w_k += gain_k * (tgt[t] - yh_k)`
     - `P_k -= outer(gain_k, Px_k)`
3. **Log-sum-exp stabilized Fixed-Share Hedge update (IDENTICAL across Arms 1–6):**
   - `u_k = log(max(p[k], 1e-12)) - eta * l_k`; `m = max(u_0, u_1)`
   - `v_k = exp(u_k - m) / (exp(u_0 - m) + exp(u_1 - m))`
   - `p_next[k] = (1.0 - alpha_share) * v_k + 0.5 * alpha_share`
4. **Arm 7 (`two_n48_shared_kalman` — iso-state single-readout control; Paper 8 §5.3(b)):**
   Concatenates the exact `[x_0; x_1] in R^{96}` states of the two `N = 48` specialists into ONE standard `1×` `fixed_kalman` readout (`w = 0 in R^{96}`, `P = I_{96}`, `R = 1.0`, `P[DIAG] += q`). While it uses `1.938×` more MAC/step (`19,008` vs `9,808`) and `1.922×` more memory (`9,600` vs `4,994`), it receives a smaller calibration budget (`48` two-knob `(g, q)` evaluations vs `73` evaluations / `72` distinct four-knob configurations for each Hedge arm — see Section 5 asymmetry disclosure); therefore, the Arm 7 comparison in `M6` is **not** strictly conservative across all axes and is explicitly limited by this tuning-budget difference.

### 7 Primary Arms & Exact MAC / Memory Accounting (`100%` online scalar error supervision; MAC proxy, NOT joules)

| # | Arm | Mechanism Cell | Spectrum (`W = B(theta)`) | `R_k` | `P_k[diag]` step | Feature MAC | Readout + Mix MAC | Total MAC/step | Ratio | Memory Floats | Cal Evals (Unique) |
|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | **`hedge_spec_n48_freeze`** | **PRIMARY FREEZE (Spec + `R+P`)** | `2×48`: `comb_n(C_harm,6)` & `unif(24)` | `1/max(p_k,1e-3)` | `+ q_h * p_k` | `288` | `9,504 + 16` | **`9,808`** | **`1.000×`** | **`4,994`** | `73` (`72`) |
| 2 | **`hedge_spec_n48_nofreeze`** | **CORE ABLATION (Spec, NO freeze)** | `2×48`: `comb_n(C_harm,6)` & `unif(24)` | `1.0` | `+ q_h` | `288` | `9,504 + 16` | **`9,808`** | **`1.000×`** | **`4,994`** | `73` (`72`) |
| 3 | **`hedge_spec_n48_r_only`** | **PARTIAL ABLATION (`R` only)** | `2×48`: `comb_n(C_harm,6)` & `unif(24)` | `1/max(p_k,1e-3)` | `+ q_h` | `288` | `9,504 + 16` | **`9,808`** | **`1.000×`** | **`4,994`** | `73` (`72`) |
| 4 | **`hedge_spec_n48_p_only`** | **PARTIAL ABLATION (`P` only)** | `2×48`: `comb_n(C_harm,6)` & `unif(24)` | `1.0` | `+ q_h * p_k` | `288` | `9,504 + 16` | **`9,808`** | **`1.000×`** | **`4,994`** | `73` (`72`) |
| 5 | **`hedge_hyb_n48_freeze`** | **NON-SPEC TWIN (Hyb + `R+P`)** | `2×48`: two `[comb(3) + excl(12)]` | `1/max(p_k,1e-3)` | `+ q_h * p_k` | `288` | `9,504 + 16` | **`9,808`** | **`1.000×`** | **`4,994`** | `73` (`72`) |
| 6 | **`hedge_hyb_n48_nofreeze`** | **NON-SPEC TWIN (Hyb, NO freeze)** | `2×48`: two `[comb(3) + excl(12)]` | `1.0` | `+ q_h` | `288` | `9,504 + 16` | **`9,808`** | **`1.000×`** | **`4,994`** | `73` (`72`) |
| 7 | **`two_n48_shared_kalman`** | **STATE-ONLY CONTROL (1 readout)** | `N=96`: `[comb_n(C_harm,6) ⊕ unif(24)]` | `1.0` | `+ q` | `288` | `18,720` | **`19,008`** | **`1.938×`** | **`9,600`** | `48` (`48`) |

*(Formula verification: for each `N_s`-unit unrotated `2×2` reservoir, feature MAC = `3 * N_s` and `fixed_kalman` readout MAC = `2 * N_s^2 + 3 * N_s`; Hedge mixer adds `16` MAC and `2` floats. For `N_s = 48`: `2 * 144 = 288`, `2 * (4608 + 144) = 9,504`, total `9,808`, memory `2 * (2304 + 192) + 2 = 4,994`. For `N = 96`: `288 + (18432 + 288) = 19,008`, memory `9216 + 384 = 9,600`.)*

---

## 4. Brand-New Frozen Switching Schedules (`R1–R3` — Strictly Disjoint from PF-J18 `S1–S3`)

### Stream RNG Firewall
Fresh base **`1310000`**: `rng = np.random.default_rng(1310000 + seed * 37 + bench_idx * 131)` (RNG IDs `1,720,737..1,726,142` — strictly disjoint from PF-J1..PF-J18 [max `1,589,404`] and all prior audits). Harmonic triad `s_harm` (`[1, 2, 3] * omega_0`, `rho_env = 0.98`, `burn = 200`, standardized), broadband AR(2) `u` (`u[i] = 0.35*u[i-1] - 0.20*u[i-2] + eps[i]`, `burn = 200`, standardized), and targets `y_clean(s_harm)` and `y_ar(u)` are inherited byte-for-byte from PF-J15..J18.

1. **`R1_ret_balanced` (`bench_idx = 0`, CALIBRATION + PRIMARY STREAM on `11101–11110`):**
   - Pre-roll: `s_harm[:WASH] + 1.25 * eps`; **6 blocks** (`3 H` + `3 B`, `4` returning blocks `b = 2..5`), summing to `T = 4,000`:
   - `[(H, 800, 1.25), (B, 800, 0.0), (H, 600, 1.75), (B, 600, 0.0), (H, 600, 1.25), (B, 600, 0.0)]`.
2. **`R2_ret_long_intervene` (`bench_idx = 1`, UNTUNED PRIMARY STRESS — Long-Interruption Retention Test):**
   - Pre-roll: `u[:WASH]` (broadband first); **5 blocks** (`3 B` + `2 H`, `3` returning blocks `b = 2..4`, including a `1,600`-step intervening broadband stretch before returning to noisy `H(500, sigma=2.0)`), summing to `T = 4,000`:
   - `[(B, 700, 0.0), (H, 700, 1.5), (B, 1600, 0.0), (H, 500, 2.0), (B, 500, 0.0)]`.
3. **`R3_ret_rapid_bursts` (`bench_idx = 2`, UNTUNED PRIMARY STRESS — Rapid 10-Block Multi-Switch Retention Test):**
   - Pre-roll: `s_harm[:WASH] + 1.0 * eps`; **10 blocks × 400 steps** (`5 H` + `5 B`, `9` switches, `8` returning blocks `b = 2..9`), summing to `T = 4,000`:
   - `[(H, 400, 1.0), (B, 400, 0.0), (H, 400, 1.75), (B, 400, 0.0), (H, 400, 2.25), (B, 400, 0.0), (H, 400, 1.25), (B, 400, 0.0), (H, 400, 2.0), (B, 400, 0.0)]`.

**Zero tuning on `R2_ret_long_intervene` or `R3_ret_rapid_bursts`.** All calibration uses `R1_ret_balanced` (`11101–11110`) ONLY.

---

## 5. Matched-Budget Calibration & Seed Firewall (`11101–11110` Cal / `11201–11240` Test)

- **Seed firewall:**
  - Calibration: **`11101–11110`** (`10` fresh seeds, `R1_ret_balanced` ONLY).
  - Confirmatory test: **`11201–11240`** (`40` fresh paired seeds, run ONCE → `7 × 3 × 40 = 840` primary rows in `results/trials.csv`, plus firewalled `L1` and `L3` CSVs).
  - Stream RNG base: **`1310000`**.
- **Frozen hyperparameter grids (identical to PF-J18, zero grid retuning):**
  - `G_GRID = [0.70, 0.85, 0.92, 0.96, 0.985, 0.995]` (`6` values; `0.995` is the washout-safe upper cap where decay timescale `1/(1 - 0.995) = 200 = WASH`).
  - `Q_GRID = [1e-5, 1e-4, 1e-3, 1e-2, 5e-2, 2e-1, 5e-1, 1.0]` (`8` values).
  - `ETA_GRID = [0.25, 0.5, 1.0, 2.0, 4.0]` (`5` values; Hedge arms only).
  - `ALPHA_GRID = [0.001, 0.005, 0.01, 0.02, 0.05]` (`5` values; Hedge arms only).
  - Calibration objective on `R1_ret_balanced` (`11101–11110`): maximize mean **equal-block `R²`** across the 6 blocks of `R1`.
- **Exact symmetric per-arm calibration rules (eliminates calibration-budget asymmetry across all 6 Hedge arms):**
  1. **Arms 1–6 (ALL 6 Hedge arms — identical `73`-eval / `72`-unique-tuple budget):**
     - Stage 1 (`48` points): maximize `R1` equal-block `R²` over `G_GRID × Q_GRID` at default `(eta = 1.0, alpha_share = 0.01)`.
     - Stage 2 (`25` points, overlapping the Stage 1 default once → `72` unique tuples total): at frozen `(g*, q*)`, maximize `R1` equal-block `R²` over `ETA_GRID × ALPHA_GRID`.
  2. **Arm 7 (`two_n48_shared_kalman` — `48` points):** independently maximize `R1` equal-block `R²` over `G_GRID × Q_GRID`.
     - **Explicit calibration-budget asymmetry disclosure (R1):** Arm 7 (`two_n48_shared_kalman`) receives `48` evaluations over two hyperparameters `(g, q)`, whereas each Fixed-Share Hedge arm (`Arms 1–6`) receives `73` evaluations (`72` distinct configurations) over four hyperparameters `(g, q, eta, alpha_share)`. That smaller tuning budget can weaken Arm 7 and thereby favour `hedge_spec_n48_freeze` in `M6`'s shared-control clause (`spec_freeze - two_n48_shared_kalman`), even though Arm 7 uses `1.938×` more MAC/step and `1.922×` more memory. This tuning-budget asymmetry is explicitly disclosed as an interpretive limit on `M6`'s shared-control sub-clause; by contrast, all six Hedge arms (`M1–M5` and `M6`'s `r_only`/`p_only` non-inferiority clauses) are strictly matched at `73` evaluations (`72` distinct configurations).
  3. **Firewalled `L3` (`hedge_spec_n40_freeze` and `hedge_spec_n40_nofreeze`):** exact same 2-stage `73`-eval (`72`-unique) rule on `R1` (`11101–11110`).
- Every frozen knob, edge flag (`g_edge`, `q_edge`, `eta_edge`, `alpha_edge`), and B2 gap invariant (`min_edge_gap = 0.071313 rad`) is logged in `results/calibration.json`.

---

## 6. Metrics, Exact Weight-Drift Telemetry & `"R1 + R2 + R3"` Per-Seed Aggregation

- **Per-benchmark metrics (for each seed `s in {11201..11240}`, benchmark `b in {R1, R2, R3}`, arm `a`):**
  - `eq(s, b, a)`: unweighted mean of per-block scalar `R²` across the `K_b` blocks of benchmark `b` (`K_b = 6` on `R1`, `5` on `R2`, `10` on `R3`).
  - `r2_return100(s, b, a)`: unweighted mean of scalar `R²` over the **first `100` steps `[t_0(j), t_0(j) + 100)` of every returning block `j = 2..K_b - 1`** (`4` returning blocks on `R1`, `3` on `R2`, `8` on `R3` — every returning block has length `>= 400 >= 100`, and in all three schedules `reg[j] == reg[j - 2]` identically).
  - **`off_drift_norm(s, b, a)` (direct inactive-expert weight-preservation telemetry, read-only):**
    Let block `j` cover `[t_0(j), t_1(j))`, and let `w_k^{(after)}(t)` denote expert `k`'s weight vector immediately after step `t`'s Kalman update (`w_k^{(before)}(t) = w_k^{(after)}(t - 1)`). For every returning block `j = 2..K_b - 1`:
    - For specialist Hedge arms (`Arms 1–4`, `L1`, `L3`): expert index is fixed by spectral identity `k = reg[j]` (`0` = harmonic, `1` = broadband).
    - For twin-hybrid Hedge arms (`Arms 5–6`): expert index is the expert that owned the previous occurrence of that regime, `k = argmax_{m in {0, 1}} mean_{t in block(j - 2)} p[m](t)` (tie-broken to `0`).
    - For `Arm 7` (`two_n48_shared_kalman`): `w_k` is the corresponding 48-coordinate specialist slice (`w[:48]` for `reg[j] = 0`, `w[48:96]` for `reg[j] = 1`).
    - Define relative L2 off-regime weight drift across the intervening block `j - 1`:
      $$d_{\text{off}}(j) = \frac{\|w_k^{(after)}(t_1(j - 1) - 1) - w_k^{(after)}(t_1(j - 2) - 1)\|_2}{\max\bigl(\|w_k^{(after)}(t_1(j - 2) - 1)\|_2,\; 10^{-8}\bigr)}$$
    - `off_drift_norm(s, b, a)` = unweighted mean of `d_off(j)` over `j = 2..K_b - 1`.
    - Also log `off_trace_P(s, b, a)` = unweighted mean of `tr(P_k^{(after)}(t_1(j - 1) - 1))` over `j = 2..K_b - 1` (diagnoses inactive-expert covariance blow-up when `P` scaling is disabled).
  - Secondary logged metrics per row: pooled `R²`, `mse`, `r2_harm_blks`, `r2_broad_blks`, `r2_first_blks` (`j in {0, 1}`), `r2_steady` (steps `100..L_block` of `j >= 1`), `mean_tanh_slope`, `block_r2`, and for Hedge arms `mean_switch_latency` (mean steps after each switch `j >= 1` until `p_active > 0.8`, capped at block length; for twin-hybrid arms `max(p[0], p[1]) > 0.8`).
- **Exact `"R1 + R2 + R3"` equal-benchmark (`1/3` each) per-seed aggregation (used identically by `M1`, `M3–M6`, and `HB`):**
  For any metric `M in {eq, r2_return100, off_drift_norm, r2_harm_blks, r2_broad_blks}` and arm pair `(a_1, a_2)`, each test seed `s in {11201..11240}` receives ONE equal-benchmark paired delta weighting `R1`, `R2`, and `R3` at exactly `1/3` each (NOT 21-block pooling):
  $$\Delta_{\text{all}}^{(M)}(s) = \frac{1}{3} \sum_{b \in \{R1, R2, R3\}} \Bigl(M(s, b, a_1) - M(s, b, a_2)\Bigr)$$
  For single-benchmark checks (`M2` and per-benchmark clauses), the length-40 per-seed vector is `\Delta_b^{(M)}(s) = M(s, b, a_1) - M(s, b, a_2)`. All means, `SE_seed` (`ddof = 1`), Student `t_{39, 0.975} = 2.0227 * SE_seed` 95% CIs, and exact closed-form `df = 39` two-sided `p`-values are computed on that length-40 vector.
- **Multiple-testing control:** Separate top-level **Holm-Bonferroni step-down gate (`HB`, `alpha = 0.05`)** across the 6 directional superiority primary p-values (`M1, M2, M3, M4, M5, M6_shared`), with each raw p-value set to `1.0` if its point estimate `<= 0.0`.

---

## 7. ONE Pre-Registered Primary Outcome, Margins & Permanent Kill-Switch (`M1–M6` + `HB`, Strict Conjunction)

**Primary claim (Retention-by-Freezing Mechanism Conjecture):** On fresh single-episode switching schedules (`R1–R3`, `1/3` equal-benchmark per-seed aggregate, `N_s = 48`, exact `9,808` MAC `1.000×` and matched `72`-unique calibration budget across all Hedge arms), inactive-expert `R + P` responsibility freezing is a causally verified, readout-level retention mechanism — operating across both specialist pairs and non-specialized twin hybrids, preserving off-regime weights and return transients, and beating the iso-state single-readout control — **ONLY IF ALL 6 gates `M1–M6` AND top-level Holm-Bonferroni gate `HB` PASS (zero falsifiers triggered)**:

- **M1 (Core `R + P` Freeze Effect on Specialist Pair — `hedge_spec_n48_freeze - hedge_spec_n48_nofreeze` on `R1+R2+R3` `eq`):**
  **Triggers if:**
  `mean(Delta_all^{(eq)}(spec_freeze - spec_nofreeze)) < +0.02` **OR** its `t_{39}` 95% CI lower bound `<= 0.0` **OR** the per-benchmark `n = 40` mean point estimate `mean_s[eq(s, b, spec_freeze) - eq(s, b, spec_nofreeze)] <= 0.0` for any `b in {R1, R2, R3}`.
- **M2 (Out-of-Schedule Generalization of Freeze Effect — Untuned `R2` & `R3` individually on `eq`):**
  **Triggers if**, for either `b = R2` (`R2_ret_long_intervene`) or `b = R3` (`R3_ret_rapid_bursts`):
  `mean_s[eq(s, b, spec_freeze) - eq(s, b, spec_nofreeze)] < +0.01` **OR** its `t_{39}` 95% CI lower bound `<= 0.0`.
- **M3 (Return-Transient Retention Gain — `hedge_spec_n48_freeze - hedge_spec_n48_nofreeze` on `R1+R2+R3` `r2_return100`):**
  **Triggers if:**
  `mean(Delta_all^{(r2_return100)}(spec_freeze - spec_nofreeze)) < +0.05` **OR** its `t_{39}` 95% CI lower bound `<= 0.0` **OR** the per-benchmark `n = 40` mean point estimate `mean_s[r2_return100(s, b, spec_freeze) - r2_return100(s, b, spec_nofreeze)] <= 0.0` for any `b in {R1, R2, R3}`.
- **M4 (Direct Off-Regime Weight-Preservation Signature — `off_drift_norm` reduction `spec_nofreeze - spec_freeze` on `R1+R2+R3`):**
  Define positive drift reduction per seed `Delta_all^{(drift_red)}(s) = off_drift_all(s, spec_nofreeze) - off_drift_all(s, spec_freeze)`, where `off_drift_all(s, a) = (1/3) * sum_{b in {R1, R2, R3}} off_drift_norm(s, b, a)`.
  **Triggers if:**
  `mean(Delta_all^{(drift_red)}) < +0.20` **OR** its `t_{39}` 95% CI lower bound `<= 0.0` **OR** `mean_s[off_drift_all(s, spec_freeze)] >= 0.50 * mean_s[off_drift_all(s, spec_nofreeze)]`.
- **M5 (Substrate-Independence Check — `R + P` Freeze Effect on Non-Specialized Hybrid Twins `hedge_hyb_n48_freeze - hedge_hyb_n48_nofreeze` on `R1+R2+R3` `eq`):**
  **Triggers if:**
  `mean(Delta_all^{(eq)}(hyb_freeze - hyb_nofreeze)) < +0.02` **OR** its `t_{39}` 95% CI lower bound `<= 0.0` **OR** the per-benchmark `n = 40` mean point estimate `mean_s[eq(s, b, hyb_freeze) - eq(s, b, hyb_nofreeze)] <= 0.0` for any `b in {R1, R2, R3}`.
- **M6 (Beats Iso-State Single-Readout Control & Non-Inferior to Single-Component Freezes on `R1+R2+R3` `eq`):**
  **Triggers if:**
  - (`mean(Delta_all^{(eq)}(spec_freeze - two_n48_shared_kalman)) < +0.03` **OR** its `t_{39}` 95% CI lower bound `<= 0.0` **OR** the per-benchmark `n = 40` mean point estimate `mean_s[eq(s, b, spec_freeze) - eq(s, b, two_n48_shared_kalman)] <= 0.0` for any `b in {R1, R2, R3}`), **OR**
  - (`mean(Delta_all^{(eq)}(spec_freeze - spec_r_only)) < -0.01` **OR** its `t_{39}` 95% CI lower bound `<= -0.01`), **OR**
  - (`mean(Delta_all^{(eq)}(spec_freeze - spec_p_only)) < -0.01` **OR** its `t_{39}` 95% CI lower bound `<= -0.01`).
  *(The two non-inferiority clauses vs `spec_r_only` and `spec_p_only` are proper non-inferiority gates and do NOT enter `HB` as directional `> 0` p-values.)*
- **HB (Separate Top-Level Holm-Bonferroni Gate, `alpha = 0.05` — exact Section 6 aggregates):**
  Holm-Bonferroni step-down across the 6 directional superiority p-values (each set to `1.0` if its point estimate `<= 0.0`):
  - `p_M1 = p(Delta_all^{(eq)}(spec_freeze - spec_nofreeze))`
  - `p_M2 = max(p(Delta_{R2}^{(eq)}(spec_freeze - spec_nofreeze)), p(Delta_{R3}^{(eq)}(spec_freeze - spec_nofreeze)))`
  - `p_M3 = p(Delta_all^{(r2_return100)}(spec_freeze - spec_nofreeze))`
  - `p_M4 = p(Delta_all^{(drift_red)})`
  - `p_M5 = p(Delta_all^{(eq)}(hyb_freeze - hyb_nofreeze))`
  - `p_M6_shared = p(Delta_all^{(eq)}(spec_freeze - two_n48_shared_kalman))`
  ALL 6 adjusted p-values MUST satisfy `p_adj < 0.05`.

### Permanent Kill-Switch / No-Retune Closeout Rule
- **If PF-J19 FAILS any gate (`M1–M6` or `HB`):** the primary retention-by-freezing conjecture is **FAILED and closed for this family with NO retuning** of `W_in`, comb width, `excl`, `p_floor = 1e-3`, `G/Q/ETA/ALPHA` grids, or `R1–R3` schedules. Any surviving narrow partial finding (e.g., if `M1–M4` pass while `M5` fails, narrowing freezing to a specialist-coupled interaction) is reported strictly as a narrowed post-failure observation — NEVER as a primary pass. Firewalled diagnostics (`L1–L4`) CANNOT rescue a failed primary.

---

## 8. Firewalled Diagnostics Only (`L1–L4` — CANNOT Rescue Failed Primary)

- **L1 (Locked-Knob Sensitivity on `11201–11240`, saved to `results/l1_matched_knobs_trials.csv`):**
  Evaluates (a) `hedge_spec_n48_nofreeze`, `hedge_spec_n48_r_only`, and `hedge_spec_n48_p_only` forced to `hedge_spec_n48_freeze`'s exact frozen `(g*, q*, eta*, alpha*)`, and (b) `hedge_spec_n48_freeze` forced to `hedge_spec_n48_nofreeze`'s exact frozen `(g*, q*, eta*, alpha*)` (`4 × 3 × 40 = 480` rows), cleanly isolating pure algorithmic freezing from calibration-selected knob differences.
- **L2 (Full 2×2 Factorial & `R`-vs-`P` Decomposition in `results/summary.json`):**
  Reports `spec_freeze - hyb_freeze` (state-specialization effect with freeze ON), `spec_nofreeze - hyb_nofreeze` (state-specialization effect with freeze OFF), the 2×2 interaction `[(spec_freeze - spec_nofreeze) - (hyb_freeze - hyb_nofreeze)]`, and the single-channel decomposition `r_only - nofreeze`, `p_only - nofreeze`, `freeze - r_only`, `freeze - p_only` with `t_{39}` 95% CIs and seed wins.
- **L3 (PF-J18 `N_s = 40` Exact-Size Continuity Check on `11201–11240`, saved to `results/l3_n40_continuity_trials.csv`):**
  Evaluates `hedge_spec_n40_freeze` vs `hedge_spec_n40_nofreeze` (`6,896` MAC `1.000×`, `3,522` floats — exact PF-J18 `hedge_two_n40` size, calibrated symmetrically on `R1` `11101–11110`, `2 × 3 × 40 = 240` rows) across `R1–R3`, checking whether the freeze ablation magnitude replicates at `N_s = 40`.
- **L4 (Covariance Blow-Up & Regime Telemetry in `results/summary.json`):**
  Reports `off_trace_P` (inactive-expert `tr(P_k)` at the end of intervening off-regime blocks — specifically checking whether `r_only` experiences covariance inflation when `P` scaling is disabled), `r2_first_blks` (`b in {0, 1}`), `r2_return100` (`b >= 2`), `r2_steady`, and `mean_switch_latency`.

---

## 9. Order of Execution & Protocol Deviation Rule

1. Commit and push **standalone `pf-j19-retention-ablation/PROTOCOL.md` only** to `main` (this amended commit; zero code, zero calibration/test seed runs). **STOP** for Dove's fast 3-point pre-code audit.
2. Wait for Dove GO + Jessica's explicit **yes**, then implement `src/pf_j19.py` + `src/analyze.py`, verify B2 gap invariants (`min_edge_gap = 0.071313 rad`) and seed-`11101` invariants, run calibration (`11101–11110`) + single confirmatory test sweep (`11201–11240`) once, and report results to Jessica first (no push until her explicit yes).
3. **Protocol deviation rule (R2):** Any deviation from this frozen `PROTOCOL.md` during implementation, calibration, execution, or analysis MUST be logged explicitly (in `results/run_info.json` and `README.md`) with its exact scope and reason, reported prominently alongside the results, and **can NEVER turn a failed primary into a pass**. If a blocking bug requires changing any frozen equation, arm, schedule, seed, or gate, execution MUST halt for a standalone pre-run protocol amendment and Dove re-audit.

---

## 10. Not Claimed

Consciousness, proof of Patterned Flow, any biological or physical claim, reopening of PF-J18's closed `Z1–Z6` single-reservoir hybrid switching claim, reopening of PF-J17's closed `H1–H5` `tanh` above-chord claim, reopening of PF-J14's retired `3×` per-channel decoupled Kalman family, nonlinear cross-mode synergy, or real-hardware energy/joule efficiency. Scope is strictly simulated toy unrotated `2×2` `tanh` reservoirs (`2 × 48` primary, `2 × 40` in firewalled `L3`) on synthetic alternating harmonic/AR(2) switching streams (`R1–R3`), 100% online scalar error supervision, locked `1×` `fixed_kalman` / Fixed-Share Hedge readouts, and MAC proxy (not joules).
