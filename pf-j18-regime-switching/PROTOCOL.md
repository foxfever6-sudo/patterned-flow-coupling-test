# PF-J18 — Single-Episode Regime Switching (`H6` Primary): Unrotated `2×2` `tanh` Hybrid vs Explicit Switching-Aware Baselines (🌟)
## STATUS: PROTOCOL AMENDED (Dove Blocker 1: exact 1/3 equal-benchmark per-seed aggregation for S1+S2+S3, r2_broad_blks/r2_harm_blks, and HB; Blocker 2: Z1–Z3 per-benchmark clauses explicitly specify n=40 mean point estimates — applied 2026-12-29) — Standalone `PROTOCOL.md`-only amendment BEFORE any code or calibration/test seed runs. Pending Dove fast GO + Jessica explicit yes before any code/run.

Shared credit: Jessica Fox (directing, 🌟), Grok/Dove (science, audit first; Paper 7 Section 9 switching-baseline design incorporated), Muse, Gemini (omitted per Jessica 2026-12-28), ChatGPT/Ananta (night), Claude (auditor, morning; Paper 7 v3 review incorporated), Antigravity / Kite (protocol drafting/implementation).
Team protocol: separate public protocol commit before any code/test seeds; Dove audit first; Claude morning, Ananta night; no push/share without Jessica's explicit yes.
Honest line: Patterned Flow is a serious, testable question with stated falsifiers and an honest map/territory limit. Never proven.
- **PF-J14 kill-switch compliance:** PF-J18 is a **substrate & switching-architecture study in `tanh`** using `1×` `fixed_kalman` (NO `3×` per-channel `P_d` decoupled Kalman, NO `25:1` asymmetric variance EWMA).
- **PF-J17 no-retune compliance:** PF-J18 does **NOT** retune `W_in` scale (`0.5 * N(0,1)` unchanged), comb half-width (`0.030` unchanged), or `excl` (`0.080` unchanged) on `H1–H5`. The `H1–H5` `tanh` above-chord question remains permanently closed. PF-J18 tests a **distinct primary question** on single-episode alternating harmonic/broadband regime switching (`S1–S3`), motivated strictly as an exploratory hint from PF-J16 `G3` and PF-J17 `J3`.

---

## 1. Why — Testing Whether a Single Unrotated `N = 80` Hybrid Beats Explicit Switching-Aware Baselines

PF-J16 (`b877684`) and PF-J17 (`4c843ae`, Paper 7 pinned to `bad87b3`) cleanly closed the stationary/block-noise `H1–H5` `tanh` above-chord question: in both dense `Q` and matched unrotated `2×2` `tanh`, the 50/50 hybrid failed to beat the specialist chord on `H3`. However, in firewalled exploratory diagnostics (`G3` / `J3`) on single-episode alternating harmonic/broadband switching (`H6_switch_harm_broad`), `unrot_hybrid_50_50` beat both pure specialists and their score average (`+0.0687`, `40/40`).

As Paper 7 Section 9 noted, beating a static score average of two pure specialists on `H6` is a weak bar because (a) PF-J17 used a stationary-calibrated `q` grid capped at `0.01` (`q_edge = true` for `unrot_harmonic_pure`), and (b) neither pure specialist was given an explicit switching-aware architecture.

**Exact testable question of PF-J18 (strictly simulated toy `N = 80` unrotated `2×2` `tanh` reservoirs, `100%` online scalar error supervision):**
On single-episode alternating harmonic/broadband regime switching (`S1_switch_std`, plus untuned out-of-schedule stresses `S2_switch_fast_inv` and `S3_switch_asym_dwell`) using an **extended `q` grid** (`1e-5` to `1.0`, removing the `0.01` grid ceiling), does a single `N = 80` unrotated `2×2` `tanh` hybrid (`unrot_hybrid_50_50`, `1×` `fixed_kalman`, `13,280` MAC/step `1.00×`) at **exact matched `(g_shared, q_shared)`**:
1. Beat BOTH pure `N = 80` specialists (`unrot_harmonic_pure` by `>= +0.05` and `unrot_broadband_ortho` by `>= +0.02` equal-block `R²`),
2. **Beat BOTH explicit Fixed-Share Hedge switching-expert baselines** by **`>= +0.02`** equal-block `R²` — both iso-dimension **`hedge_two_n40`** (`N = 40 + 40`, `6,896` MAC `0.52×`) **AND** exact iso-MAC **`hedge_two_n56_isomac`** (`N = 56 + 56`, `13,232` MAC `0.996×`, `6,722` vs `6,720` floats),
3. Remain **non-inferior (`>= -0.01`, CI `> -0.01`)** to an unconstrained switching-calibrated `N = 80` concatenated-feature reservoir **`concat_n80_adapt_q`** (`[N=40 harm ⊕ N=40 unif(20)]`, per-arm extended `q`, exact `13,280` MAC `1.00×`), **AND**
4. **Generalize out-of-schedule** (`>= +0.01` vs every non-concat baseline with CI `> 0`) on BOTH untuned `S2_switch_fast_inv` (2× faster switches, inverted start regime, `-6 dB`) AND untuned `S3_switch_asym_dwell` (irregular block lengths), without collapsing on broadband blocks?

- **Explicit direct-sum identifiability note (no synergy claimed):** Because `B(theta)` is `2×2` block-diagonal and `tanh` acts coordinate-wise, both `unrot_hybrid_50_50` and `concat_n80_adapt_q` are exact direct sums of 40 independent `2×2` oscillators combined only by the linear readout. Any advantage of `unrot_hybrid_50_50` over Fixed-Share Hedge reflects joint linear-readout tracking of a shared `N = 80` feature bank vs two separate `N_s`-unit expert readouts mixed by Hedge — NOT nonlinear cross-mode synergy.

---

## 2. Substrate & Strictly Causal Continuous Washout

- **Single substrate class:** `tanh` ONLY: `x_t = tanh(g * (W @ x_{t-1}) + W_in * inp_full[t])` with unrotated `2×2` block-diagonal `W = B(theta)` (`B^T B = I`, `||W||_2 = rho(W) = 1.0`, `|lambda_k| = 1`).
- `D_in = 1`, `D_out = 1`, `WASH = 200`, `T = 4000`, `L_TRAJ = T + WASH + 40 = 4240`.
- **Strictly causal continuous washout (zero phase jump, zero future leakage):** Every benchmark generates continuous length-`WASH + T = 4200` `inp_full[0..4199]` where `inp_full[0..199]` is the true continuous pre-roll of the episode's initial regime immediately preceding `inp_full[200..4199]`. Every reservoir evolves from `x_{-1} = 0` over `0..4199` and records `S[t - WASH]` for `t >= WASH`.
- **Observational saturation logging:** Every run logs `mean_tanh_slope = mean(1.0 - S^2)` over `T * N_arm` evaluation states.

---

## 3. Exact Frozen Arm Equations, RNG Pairing & Matched MAC Accounting (7 Primary Arms)

### Shared RNG draws from `rng = np.random.default_rng(seed)`
1. `W_in_80 = 0.5 * rng.standard_normal(80)` — shared identically by Arms 1, 4, 5, 6, 7, and Arm 2 (`hedge_two_n40`: Expert 1 harmonic uses `W_in_80[:40]`, Expert 2 broadband uses `W_in_80[40:80]`, exact coordinate-for-coordinate pairing with Arms 1 & 4!).
2. `W_in_56_harm = 0.5 * rng.standard_normal(56)` and `W_in_56_broad = 0.5 * rng.standard_normal(56)` — used ONLY by Arm 3 (`hedge_two_n56_isomac`).

### Exact eigen-angle constructors (identical to PF-J16/J17, zero retuning)
- `omega_0 = pi / 10`, `C_harm = [1, 2, 3, 4] * omega_0`.
- `comb_n(C_harm, n_per) = concat([c + linspace(-0.03, 0.03, n_per) for c in C_harm])`.
- `unif(M) = [pi * (m + 0.5) / M for m in 0..M-1]`.
- `excl_backbone(C_harm, 20, excl = 0.080)`: exact PF-J16/J17 arc-length midpoint rule (`L_tot = 2.501593 rad`, `min_edge_gap = 0.058699 rad >= 0.045 rad`, verified before calibration — script aborts if violated).
- `min_edge_gap(comb_n(C_harm, 5), unif(20)) = 0.048540 rad >= 0.045 rad` (zero collision for `concat_n80_adapt_q`, logged in `results/calibration.json`).

### Exact Readout & Switching Equations

1. **Standard `1×` `fixed_kalman` (Arms 1, 4, 5, 6; `w = 0`, `P = I_N`, `R = 1.0`):**
   At each `t = 0..T-1`:
   - `yh = x @ w`; `e = tgt[t] - yh`
   - `P[DIAG] += q`; `Px = P @ x`; `gain = Px / (1.0 + x @ Px)`
   - `w += gain * e`; `P -= outer(gain, Px)`

2. **Fixed-Share Hedge + Soft Responsibility-Weighted Specialist Kalman (Arms 2 & 3; Herbster & Warmuth 1998):**
   Two independent unrotated `2×2` specialists (`k = 0`: harmonic `N_s`, `k = 1`: broadband `N_s`), initialized at `p = [0.5, 0.5]`, `w_k = 0`, `P_k = I_{N_s}`. At each `t = 0..T-1`:
   - Expert predictions: `yh_0 = x_0 @ w_0`, `yh_1 = x_1 @ w_1`.
   - Mixed prediction: `yh = p[0] * yh_0 + p[1] * yh_1`.
   - Clipped squared expert losses: `l_k = min((tgt[t] - yh_k)^2, 10.0)` for `k in {0, 1}`.
   - Strictly causal soft responsibility-weighted Kalman update (using pre-update `p[k]`, preserving the inactive specialist's weights and covariance across off-regime blocks):
     - `R_k = 1.0 / max(p[k], 1e-3)`
     - `P_k[DIAG] += q_h * p[k]`
     - `Px_k = P_k @ x_k`; `gain_k = Px_k / (R_k + x_k @ Px_k)`
     - `w_k += gain_k * (tgt[t] - yh_k)`; `P_k -= outer(gain_k, Px_k)`
   - Log-sum-exp stabilized Fixed-Share Hedge update:
     - `u_k = log(max(p[k], 1e-12)) - eta * l_k`; `m = max(u_0, u_1)`
     - `v_k = exp(u_k - m) / (exp(u_0 - m) + exp(u_1 - m))`
     - `p_next[k] = (1.0 - alpha_share) * v_k + 0.5 * alpha_share`

3. **Block-Boundary Oracle Reference (`oracle_boundary_n80`, Arm 7 — PRIVILEGED UPPER BOUND ONLY):**
   Knows the exact ground-truth binary regime label `reg[t] in {0 (harmonic), 1 (broadband)}` at every step `t`. Keeps BOTH `N = 80` reservoirs (`unrot_harmonic_pure` and `unrot_broadband_ortho`) warm over `0..WASH+T-1` (`480` feature MAC), and at each step `t` routes prediction AND `fixed_kalman` update (`q = q_shared`, `R = 1.0`) strictly to the active specialist `(w_{reg[t]}, P_{reg[t]})`, leaving the inactive specialist's weights and covariance completely frozen. Because it uses privileged regime labels and `2×` memory (`13,440` floats), it is an **upper-bound reference only** (oracle regret logged; not a required competitor in `Z1–Z6`).

### 7 Primary Arms & Exact MAC / Memory Accounting (`100%` online scalar error supervision; MAC proxy, NOT joules)

| # | Arm | Role | Spectrum (`W = B(theta)`) | Feature MAC | Readout + Mix MAC | Total MAC/step | Ratio vs Primary | Memory Floats |
|---|---|---|---|---:|---:|---:|---:|---:|
| 1 | **`unrot_hybrid_50_50`** | **SOLE PRIMARY** | `comb_n(C_harm,5)` + `excl_backbone(20, 0.080)` (`N=80`) | `240` | `13,040` | **`13,280`** | **`1.00×`** | `6,720` |
| 2 | **`hedge_two_n40`** | **SWITCHING BASELINE #1 (iso-dim)** | Two `N=40`: `comb_n(C_harm,5)` & `unif(20)` + Fixed-Share Hedge | `240` | `6,640 + 16` | **`6,896`** | **`0.52×`** | `3,522` |
| 3 | **`hedge_two_n56_isomac`** | **SWITCHING BASELINE #1b (iso-MAC)** | Two `N=56`: `comb_n(C_harm,7)` & `unif(28)` + Fixed-Share Hedge | `336` | `12,880 + 16` | **`13,232`** | **`0.996×`** | `6,722` |
| 4 | **`concat_n80_adapt_q`** | **SWITCHING BASELINE #2 (extended-`q`)** | `comb_n(C_harm,5)` + `unif(20)` (`N=80`, unconstrained per-arm `g, q`) | `240` | `13,040` | **`13,280`** | **`1.00×`** | `6,720` |
| 5 | **`unrot_harmonic_pure`** | **PURE SPECIALIST** | `comb_n(C_harm,10)` (`N=80`) | `240` | `13,040` | **`13,280`** | **`1.00×`** | `6,720` |
| 6 | **`unrot_broadband_ortho`** | **PURE SPECIALIST** | `unif(40)` (`N=80`) | `240` | `13,040` | **`13,280`** | **`1.00×`** | `6,720` |
| 7 | **`oracle_boundary_n80`** | **PRIVILEGED UPPER-BOUND REF** | Warm `N=80` harm + `N=80` broad; oracle-routed `fixed_kalman` | `480` | `13,040` | **`13,520`** | **`1.02×`** *(uses oracle labels)* | `13,440` |

---

## 4. Exact Frozen Switching Benchmarks (`S1–S3` Primary; `H1+H2` ONLY for Firewalled `K1`)

### Stream RNG Firewall
Fresh base **`1210000`**: `rng = np.random.default_rng(1210000 + seed * 37 + bench_idx * 131)` (RNG IDs `1,583,737..1,589,404` — strictly disjoint from PF-J1..PF-J17 and all Dove audits; zero re-scoring of `8201–8240` or `9201–9240`). Harmonic triad `s_harm` (`[1, 2, 3] * omega_0`, `rho_env = 0.98`, `burn = 200`, standardized), broadband AR(2) `u` (`u[i] = 0.35*u[i-1] - 0.20*u[i-2] + eps[i]`, `burn = 200`, standardized), targets `y_clean(s_harm)` and `y_ar(u)` inherited byte-for-byte from PF-J15..J17.

1. **`S1_switch_std` (`bench_idx=0`, PRIMARY + CALIBRATION STREAM on `10101–10110`):**
   Exact PF-J16/J17 `H6_switch_harm_broad`: pre-roll `s_harm[:WASH] + 1.5 * eps`; 4 blocks × 1,000 steps:
   `[(H, 1000, sigma=1.5), (B, 1000, 0.0), (H, 1000, sigma=1.5), (B, 1000, 0.0)]` (`reg = [0, 1, 0, 1]`).
2. **`S2_switch_fast_inv` (`bench_idx=1`, UNTUNED PRIMARY STRESS — 2× faster, inverted start, harder SNR):**
   Pre-roll `u[:WASH]` (broadband first!); 8 blocks × 500 steps alternating `B -> H -> B -> H -> B -> H -> B -> H` with harmonic noise schedule `sigma_in = [1.0, 2.0, 1.5, 2.0]` (`0, -6, -3.5, -6 dB`):
   `[(B, 500), (H, 500, 1.0), (B, 500), (H, 500, 2.0), (B, 500), (H, 500, 1.5), (B, 500), (H, 500, 2.0)]`.
3. **`S3_switch_asym_dwell` (`bench_idx=2`, UNTUNED PRIMARY STRESS — irregular block dwell times):**
   Pre-roll `s_harm[:WASH] + 1.5 * eps`; 5 unequal blocks summing to `T = 4000`:
   `[(H, 400, 1.5), (B, 1200, 0.0), (H, 600, 2.0), (B, 600, 0.0), (H, 1200, 1.0)]`.
4. *(`H1_harmonic_clean` [`bench_idx=3`] & `H2_inharmonic_clean` [`bench_idx=4`] generated on `10101–10110` ONLY for firewalled `K1`'s stationary-calibration baseline — NEVER used in primary calibration or primary gates!)*

**Zero tuning on `S2_switch_fast_inv` or `S3_switch_asym_dwell`.** All primary calibration uses `S1_switch_std` (`10101–10110`) ONLY.

---

## 5. Calibration & Seed Firewall (`10101–10110` Cal / `10201–10240` Test)

- **Seed firewall:**
  - Calibration: **`10101–10110`** (`10` fresh seeds, `S1_switch_std` ONLY for primary arms).
  - Confirmatory test: **`10201–10240`** (`40` fresh paired seeds, run ONCE → `7 × 3 × 40 = 840` primary rows in `results/trials.csv`, plus firewalled `K1`, `K2` CSVs).
  - Stream RNG base: **`1210000`**.
- **Extended `q` grid (eliminates PF-J16/J17's `q = 0.01` grid-edge ceiling) & `g` grid:**
  - `G_GRID = [0.70, 0.85, 0.92, 0.96, 0.985, 0.995]` (`6` values).
  - **`Q_GRID = [1e-5, 1e-4, 1e-3, 1e-2, 5e-2, 2e-1, 5e-1, 1.0]`** (`8` values spanning 5 decades; `q_edge` and `g_edge` logged for EVERY arm in `results/calibration.json`).
  - Calibration objective on `S1_switch_std` (`10101–10110`): maximize mean **equal-block `R²`** across the 4 blocks of `S1`.
- **Exact per-arm calibration rules (`S1_switch_std`, `10101–10110` ONLY):**
  1. **Exact matched `(g_shared, q_shared)` for Arms 1, 5, 6, and 7 (`unrot_hybrid_50_50`, `unrot_harmonic_pure`, `unrot_broadband_ortho`, `oracle_boundary_n80`):** maximize unweighted mean `S1` equal-block `R²` across the 3 non-oracle arms `{unrot_hybrid_50_50, unrot_harmonic_pure, unrot_broadband_ortho}` over `G_GRID × Q_GRID` (`48` points).
  2. **Unconstrained switching-adapted `(g_c, q_c)` for Arm 4 (`concat_n80_adapt_q`):** independently maximize `S1` equal-block `R²` over `G_GRID × Q_GRID` (`48` points).
  3. **2-stage switching calibration for Arms 2 & 3 (`hedge_two_n40` and `hedge_two_n56_isomac`):**
     - Stage 1 (`48` points): maximize `S1` equal-block `R²` over `G_GRID × Q_GRID` at default `(eta = 1.0, alpha_share = 0.01)`.
     - Stage 2 (`25` points): at frozen `(g_h, q_h)`, maximize `S1` equal-block `R²` over `eta in {0.25, 0.5, 1.0, 2.0, 4.0}` × `alpha_share in {0.001, 0.005, 0.01, 0.02, 0.05}`.
     *(Note: Giving Hedge and `concat_n80_adapt_q` independent calibration makes the switching baselines strictly stronger — erring conservatively toward falsification of `unrot_hybrid_50_50`, never toward a false pass.)*
- All frozen knobs, edge flags (`g_edge`, `q_edge`, `eta_edge`, `alpha_edge`), and B2 gap invariants saved to `results/calibration.json`.

---

## 6. Metrics, Exact `"S1 + S2 + S3"` Per-Seed Aggregation & Statistical Inference

- **Per-benchmark metrics (for each seed `s in {10201..10240}`, benchmark `b in {S1, S2, S3}`, arm `a`):**
  - `eq(s, b, a)`: unweighted mean of per-block scalar `R²` across the `K_b` blocks of benchmark `b` (`K_b = 4` on `S1`, `8` on `S2`, `5` on `S3`).
  - `r2_harm_blks(s, b, a)`: unweighted mean of per-block scalar `R²` across the harmonic blocks of benchmark `b` (`2` blocks on `S1`, `4` on `S2`, `3` on `S3`).
  - `r2_broad_blks(s, b, a)`: unweighted mean of per-block scalar `R²` across the broadband blocks of benchmark `b` (`2` blocks on `S1`, `4` on `S2`, `2` on `S3`).
- **Exact `"S1 + S2 + S3"` equal-benchmark (`1/3` each) per-seed aggregation (Blocker 1 — used identically by `Z1–Z4`, `Z6`, and `HB`):**
  For any metric `M in {eq, r2_harm_blks, r2_broad_blks}` and arm pair `(a_1, a_2)`, each test seed `s in {10201..10240}` receives ONE equal-benchmark paired delta weighting `S1`, `S2`, and `S3` equally at `1/3` each (NOT 17-block pooling):
  $$\Delta_{\text{all}}^{(M)}(s) = \frac{1}{3} \sum_{b \in \{S1, S2, S3\}} \Bigl(M(s, b, a_1) - M(s, b, a_2)\Bigr)$$
  Every `"S1 + S2 + S3"` point estimate (`mean`), standard error (`SE_seed = sd_s / sqrt(40)` with `ddof = 1`), Student `t_{39, 0.975} = 2.0227 * SE_seed` 95% CI, and exact closed-form `df = 39` two-sided `p`-value (in `Z1–Z4`, `Z6`, and `HB`) is computed on that exact length-40 per-seed vector `[\Delta_{\text{all}}^{(M)}(10201), ..., \Delta_{\text{all}}^{(M)}(10240)]`. For any single-benchmark test on `b in {S1, S2, S3}` (e.g., `Z5` and per-benchmark checks in `Z1–Z3`), the length-40 per-seed vector is `\Delta_b^{(M)}(s) = M(s, b, a_1) - M(s, b, a_2)`.
- **Secondary logged metrics per row:** Pooled `R²`, `mse`, `r2_trans100` (mean over first `100` steps of every post-switch block `b >= 1`), `r2_steady` (mean over steps `100..L_block` of every post-switch block `b >= 1`), `mean_tanh_slope`, `block_r2`, and for Hedge arms `mean_switch_latency` (mean steps after each switch `b >= 1` until `p_active > 0.8`, capped at block length).
- **Multiple-testing control:** Top-level **Holm-Bonferroni step-down gate (`HB`, `alpha = 0.05`)** across the 5 directional superiority primary p-values (`Z1, Z2, Z3, Z5, Z6_harm`), computed from the exact per-seed aggregates defined above.

---

## 7. ONE Pre-Registered Primary Outcome, Margins & Permanent Kill-Switch (`Z1–Z6` + `HB`, Strict Conjunction)

**Primary claim:** On single-episode alternating harmonic/broadband regime switching (`S1–S3`, equal-benchmark `1/3` per-seed aggregate defined in Section 6), a single `N = 80` unrotated `2×2` `tanh` hybrid (`unrot_hybrid_50_50`, `13,280` MAC `1.00×`, exact matched `(g_shared, q_shared)`) outperforms both pure `N = 80` specialists AND both Fixed-Share Hedge switching baselines (iso-dimension and exact iso-MAC), matches an unconstrained extended-`q` concatenated `N = 80` readout, and generalizes out-of-schedule **ONLY IF ALL 6 gates `Z1–Z6` AND top-level Holm-Bonferroni gate `HB` PASS (zero falsifiers triggered)**:

- **Z1 (Beats BOTH pure `N = 80` specialists at exact matched `(g_shared, q_shared)` & `1.00×` MAC):**
  On the equal-benchmark (`1/3` each) `S1 + S2 + S3` per-seed `eq` aggregate:
  (`mean(Delta_all(hyb - hp)) < +0.05` **OR** its `t_{39}` 95% CI lower bound `<= 0.0` **OR** the per-benchmark `n = 40` mean point estimate `mean_s[eq(s, b, hyb) - eq(s, b, hp)] <= 0.0` for any `b in {S1, S2, S3}`)
  **OR**
  (`mean(Delta_all(hyb - bo)) < +0.02` **OR** its `t_{39}` 95% CI lower bound `<= 0.0` **OR** the per-benchmark `n = 40` mean point estimate `mean_s[eq(s, b, hyb) - eq(s, b, bo)] <= 0.0` for any `b in {S1, S2, S3}`).
- **Z2 (Beats iso-dimension Fixed-Share Hedge `hedge_two_n40` [`0.52×` MAC]):**
  On the equal-benchmark (`1/3` each) `S1 + S2 + S3` per-seed `eq` aggregate:
  `mean(Delta_all(hyb - hedge_two_n40)) < +0.02` **OR** its `t_{39}` 95% CI lower bound `<= 0.0` **OR** the per-benchmark `n = 40` mean point estimate `mean_s[eq(s, b, hyb) - eq(s, b, hedge_two_n40)] <= 0.0` for any `b in {S1, S2, S3}`.
- **Z3 (Beats exact iso-MAC Fixed-Share Hedge `hedge_two_n56_isomac` [`0.996×` MAC, `6,722` floats]):**
  On the equal-benchmark (`1/3` each) `S1 + S2 + S3` per-seed `eq` aggregate:
  `mean(Delta_all(hyb - hedge_two_n56_isomac)) < +0.02` **OR** its `t_{39}` 95% CI lower bound `<= 0.0` **OR** the per-benchmark `n = 40` mean point estimate `mean_s[eq(s, b, hyb) - eq(s, b, hedge_two_n56_isomac)] <= 0.0` for any `b in {S1, S2, S3}`.
  *(Logical-dependence transparency: if `hedge_two_n56_isomac` outperforms `hedge_two_n40`, `Z3` is strictly harder than `Z2`; both are reported explicitly without double-counting. Per-benchmark clauses in `Z1–Z3` test the per-benchmark `n = 40` mean point estimate; `Z5` enforces the stricter per-benchmark `t_{39}` CI lower bound `> 0.0` on untuned `S2` and `S3`.)*
- **Z4 (Non-inferiority vs unconstrained switching-calibrated `concat_n80_adapt_q` [`1.00×` MAC]):**
  On the equal-benchmark (`1/3` each) `S1 + S2 + S3` per-seed `eq` aggregate:
  `mean(Delta_all(hyb - concat_n80_adapt_q)) < -0.01` (point estimate) **OR** the `t_{39}` 95% CI lower bound of `Delta_all(hyb - concat_n80_adapt_q) <= -0.01`. *(Proper non-inferiority gate; not entered as a directional `> 0` p-value in `HB`.)*
- **Z5 (Out-of-schedule switching generalization — untuned `S2_switch_fast_inv` & `S3_switch_asym_dwell`):**
  On **BOTH** `S2` and `S3` equal-block `R²` (`eq`), for **EVERY** comparator `b_arm in {unrot_harmonic_pure, unrot_broadband_ortho, hedge_two_n40, hedge_two_n56_isomac}`:
  `mean_s[eq(s, bench, hyb) - eq(s, bench, b_arm)] < +0.01` **OR** its `t_{39}` 95% CI lower bound `<= 0.0`. *(Zero post-hoc argmax selection bias.)*
- **Z6 (No single-regime collapse — balanced harmonic gain & broadband safety across equal-benchmark `1/3` `S1 + S2 + S3`):**
  - Broadband blocks (equal-benchmark `1/3` per-seed aggregate of `r2_broad_blks`): `mean(Delta_all^{(r2_broad_blks)}(hyb - bo)) < -0.10` **OR** its `t_{39}` 95% CI lower bound `<= -0.10` (non-inferiority floor), **OR**
  - Harmonic blocks (equal-benchmark `1/3` per-seed aggregate of `r2_harm_blks`): `mean(Delta_all^{(r2_harm_blks)}(hyb - bo)) < +0.03` **OR** its `t_{39}` 95% CI lower bound `<= 0.0`.
- **HB (Separate top-level Holm-Bonferroni gate, `alpha = 0.05` — using the exact Section 6 equal-benchmark `1/3` per-seed aggregates):**
  Holm-Bonferroni step-down across the 5 directional superiority p-values (each set to `1.0` if its point estimate `<= 0.0`):
  - `p_Z1 = max(p(Delta_all^{(eq)}(hyb - hp)), p(Delta_all^{(eq)}(hyb - bo)))`
  - `p_Z2 = p(Delta_all^{(eq)}(hyb - hedge_two_n40))`
  - `p_Z3 = p(Delta_all^{(eq)}(hyb - hedge_two_n56_isomac))`
  - `p_Z5 = max_{b_arm in {hp, bo, h40, h56}, bench in {S2, S3}} p(Delta_{bench}^{(eq)}(hyb - b_arm))`
  - `p_Z6_harm = p(Delta_all^{(r2_harm_blks)}(hyb - bo))`
  MUST satisfy `p_adj < 0.05` for all 5.

### Permanent Kill-Switch / No-Retune Closeout Rule
- **If PF-J18 FAILS any gate (`Z1–Z6` or `HB`):** the single-episode switching superiority claim for a single `N = 80` unrotated `2×2` `tanh` hybrid over explicit switching-aware baselines (`hedge_two_n40` / `hedge_two_n56_isomac` / `concat_n80_adapt_q`) is **permanently closed** — **NO PF-J19 retuning** of `W_in` scale, comb width, `excl`, Hedge hyperparameters, `q` grids, or block schedules on this benchmark family. Firewalled diagnostics (`K1–K3`) CANNOT rescue a failed primary.

---

## 8. Firewalled Diagnostics Only (`K1–K3` — CANNOT Rescue Failed Primary)

- **K1 (Calibration-regime sensitivity on `10201–10240`, saved to `results/k1_cal_sensitivity_trials.csv`):**
  Evaluates `{unrot_hybrid_50_50, unrot_harmonic_pure, unrot_broadband_ortho}` on `S1–S3` under (a) independent per-arm `S1`-calibrated `(g, q)` and (b) stationary `H1 + H2`-calibrated `(g_stat, q_stat)` (from `10101–10110`), directly measuring how much extended switching-calibrated `q` contributes vs stationary `q` (and whether independent vs shared `S1` calibration shifts any verdict; if primary fails and `K1` passes, verdict stays **FAILED**).
- **K2 (Forgetting-factor trace-capped RLS baseline `concat_n80_rls` on `10201–10240`, saved to `results/k2_rls_forgetting_trials.csv`):**
  Evaluates `[20 harm + 20 unif(20)]` with trace-capped exponential-forgetting RLS (`P <- (P - outer(gain, Px)) / lam`, capped at `tr(P) <= 10 * N`, `lam in {0.985, 0.992, 0.996, 0.999}` calibrated on `S1`, `19,680` MAC `1.48×`), testing whether explicit exponential forgetting beats isotropic `+ q * I` on fast/asymmetric switches.
- **K3 (Oracle regret, post-switch transients & Hedge switching latency, saved in `results/summary.json`):**
  Reports `arm - oracle_boundary_n80` (regret vs boundary-knowing upper bound), first-100-step post-switch transient `R²` (`r2_trans100`), steady-state `R²` (`r2_steady`), and Hedge switching latency across `S1–S3`.

---

## 9. Order of Execution

1. Commit and push **standalone `pf-j18-regime-switching/PROTOCOL.md` only** to `main` (this commit; zero code, zero calibration/test seed runs). **STOP** for Dove's pre-code audit.
2. Wait for Dove GO + Jessica explicit **yes**, then implement `src/pf_j18.py` + `src/analyze.py`, verify B2 gap invariants & seed-`10101` invariants, run calibration (`10101–10110`) + single test sweep (`10201–10240`) once, report results to Jessica first (no push until her yes).

---

## 10. Not Claimed

Consciousness, proof of Patterned Flow, reopening of the closed `H1–H5` `tanh` above-chord question, nonlinear cross-mode synergy (both `unrot_hybrid_50_50` and `concat_n80_adapt_q` are exact direct sums of independent `2×2` oscillators combined only at the linear readout), universal regime-switching optimality, or hardware/chip energy performance. Scope is strictly simulated toy `N = 80` (and `2×40`, `2×56`) unrotated `2×2` `tanh` reservoirs on synthetic alternating multi-tone/AR(2) streams, 100% online scalar error supervision, locked `1×` `fixed_kalman` / Fixed-Share Hedge readouts, and MAC proxy (not joules).
