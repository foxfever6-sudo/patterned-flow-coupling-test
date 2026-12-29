# PF-J16 — Hybrid Narrowband + Broadband Eigen-Spectrum: Can One Reservoir Beat the Spectral Convex Hull? (🌟)
## STATUS: PROTOCOL COMMITTED & FROZEN (2026-12-29) — Committed & pushed as standalone `PROTOCOL.md` BEFORE any code or calibration/test seed run. Pending Dove pre-code audit + Jessica explicit yes before any code/run.

Shared credit: Jessica Fox (directing, 🌟), Grok/Dove (science, audit first; PF-J15 bit-for-bit audit & matched-`g` methodology incorporated), Muse, Gemini (omitted per Jessica 2026-12-28), ChatGPT/Ananta (night), Claude (auditor, morning), Antigravity / Kite (protocol drafting/implementation).
Team protocol: separate public protocol commit before any code/test seeds; Dove audit first; Claude morning, Ananta night; no push/share without Jessica's explicit yes.
Honest line: Patterned Flow is a serious, testable question with stated falsifiers and an honest map/territory limit. Never proven. **PF-J14 kill-switch note:** PF-J16 is a **substrate eigen-spectrum study** using the locked Architecture v8/v9 `1×` `fixed_kalman` readout (with `cont_nlms` audited in firewalled `G4`) — NOT a PF-J14 decoupled-Kalman continuation.

---

## 1. Why — Testing Whether a Hybrid Spectrum Breaks PF-J15's Broadband Collapse

PF-J15 (`458b385 → d57b99f`, Dove bit-for-bit exact `max_abs_diff = 0.0`) established a sharp physical trade-off on `N = 80` orthogonal recurrent reservoirs (`tanh` + unleaked `linear_res`, locked `fixed_kalman`):
- Pure narrowband `harmonic_bank` (40/40 eigen-pairs on 4 harmonic combs) delivered huge broadband-noise rejection on `H3` (`+0.3361` vs iso-MAC `broadband_ortho`, `+0.3320` vs class-matched 80-tap FIR, `p_holm < 1e-15`), **but** collapsed catastrophically on broadband AR(2) `H5` (`-0.4205` `tanh`, `-0.7928` `linear_res`, failing `W6`).
- Pure `broadband_ortho` (40/40 uniform pairs) excelled on `H5` (`0.9249`), **but** collapsed on noisy harmonic `H3` (`0.2071`, `-0.2580` at `-6 dB`).
- Firewalled `F1` (`harmonic_block_diag`, `1/40` reservoir MAC) beat dense `Q B Q^T` by `+0.1047` on `tanh H3` (`40/40`, Dove cal-seed matched-`g` verified), but shared the `H5` broadband collapse.

**Exact testable question of PF-J16:**
Does an **exact iso-norm, iso-MAC, iso-dimension (`N = 80`) hybrid reservoir** (`hybrid_50_50`: 20 harmonic pairs + 20 uniform broadband pairs, `W = Q B_hyb50 Q^T`, `19,520` MAC/step):
1. Retain strong frequency-matched noise rejection on `H3` (beating `broadband_ortho`, `detuned_hybrid_50_50`, and class-matched 80-tap FIR),
2. **Eliminate PF-J15's `W6` broadband `H5` collapse** (`>= -0.15` vs `broadband_ortho` in BOTH classes and `>= +0.25` rescue over `harmonic_pure`), **AND**
3. Exhibit **true super-linear (concave) Pareto synergy** — beating the 50/50 linear convex hull `0.5 * R²(harmonic_pure) + 0.5 * R²(broadband_ortho)` by `> +0.02` on **BOTH** `H3` AND `H5` simultaneously?

---

## 2. Substrates & Strictly Causal Continuous Washout (Inherited Verified Spec from PF-J15 `458b385`)

- `N = 80`, `D_in = 1`, `D_out = 1`, `washout = 200`, `T = 4000` (4 blocks × 1000).
- Input weights `W_in = 0.5 * rng.standard_normal(N)` from `default_rng(seed)` (identical across all 6 recurrent arms on each seed).
- **Strictly causal continuous washout (zero phase jump, zero future leakage):** Every benchmark generates continuous length-`WASH + T = 4200` `inp_full[0..4199]` where `inp_full[0..199]` is the true continuous pre-roll immediately preceding `inp_full[200..4199]`. Recurrent arms evolve from `x_{-1} = 0` over `0..4199` and record `S[t - WASH]` for `t >= WASH`; `tapped_delay_ctrl` reads strictly causal `u_buf[t] = [inp_full[WASH+t], ..., inp_full[WASH+t-79]]`.
- **`tanh`:** `x_t = tanh(g * (W @ x_{t-1}) + W_in * inp_full[t])`.
- **`linear_res` (unleaked linear resonant state-space with hard linearity guard):**
  `x_t = clip(g * (W @ x_{t-1}) + W_in * inp_full[t], -10.0, 10.0)`, `g < 1`, `clip_frac` reported over `(WASH + T) * N`.
  - **Calibration feasibility filter:** exclude any `(g, q)` candidate with `mean_clip_frac >= 0.01` (`1%`) on `H1 + H2` (fallback to min `clip_frac` only if all exceed `1%`).
  - **Confirmatory linearity guard:** any `linear_res` `(arm × bench)` cell with `mean_clip_frac >= 0.05` (`5%`) flags `linearity_violation = True` and disqualifies `hybrid_50_50` on `X1`/`X2`.

---

## 3. Exact Frozen Eigen-Spectrum Topologies (7 Paired Arms, Same `seed` RNG)

### Shared RNG draws from `rng = np.random.default_rng(seed)`
1. `G = rng.standard_normal((N, N))`; `Q, R = np.linalg.qr(G)`; `Q = Q * np.where(np.diag(R) >= 0.0, 1.0, -1.0)` (Haar-uniform `Q in O(80)`, shared identically by Arms 1–5).
2. `W_in = 0.5 * rng.standard_normal(N)` (shared identically by Arms 1–6).
3. `W_fir = (1.0 / sqrt(float(N))) * rng.standard_normal((N, N))` (used by `tapped_delay_ctrl` in `tanh`).

Given 40 angles `theta_0..theta_39 in (0, pi)`, `B(theta)` is the exact `80 × 80` block-diagonal matrix of forty `2 × 2` rotations `[[cos(theta_m), -sin(theta_m)], [sin(theta_m), cos(theta_m)]]` (`B^T B = I_80`).

### Exact eigen-angle constructors (`omega_0 = pi / 10`, `phi = (1 + sqrt(5)) / 2`)
- `comb_n(centers, n_per) = concat([c + linspace(-0.03, 0.03, n_per) for c in centers])`
- `unif(M) = [pi * (m + 0.5) / M for m in 0..M-1]`
- Harmonic centers: `C_harm = [1, 2, 3, 4] * omega_0` (`[0.3142, 0.6283, 0.9425, 1.2566]`).
- Golden-ratio detuned centers: `C_det = [1, 2, 3, 4] * phi * omega_0` (`[0.5083, 1.0166, 1.5250, 2.0333]`).
- *Non-collision check for `hybrid_50_50`:* Harmonic centers lie at even multiples `(2k) * pi/20`, while `unif(20)` midpoints lie at half-integers `(m + 0.5) * pi/20` (minimum center separation `pi/40 = 0.0785 rad > 0.03 rad` — zero eigenvalue collision!).

### 7 Arms (all using locked Architecture v8/v9 `1×` `fixed_kalman`, `W_out = 0`, `P = I_N`, `R = 1.0`)
1. **`hybrid_50_50` (SOLE PRIMARY CANDIDATE — 50% harmonic + 50% broadband, iso-MAC):**
   - `theta_hyb50 = concat([comb_n(C_harm, 5), unif(20)])` (`20` harmonic + `20` uniform = `40` pairs).
   - `W = Q @ B(theta_hyb50) @ Q^T` (`nnz = 6,400`, `||W||_2 = rho(W) = 1.0`, `19,520` MAC).
2. **`hybrid_30_70` (PARETO CONTINUUM POINT — 30% harmonic + 70% broadband, iso-MAC):**
   - `theta_hyb30 = concat([comb_n(C_harm, 3), unif(28)])` (`12` harmonic + `28` uniform = `40` pairs).
   - `W = Q @ B(theta_hyb30) @ Q^T` (`nnz = 6,400`, `||W||_2 = rho(W) = 1.0`, `19,520` MAC).
3. **`detuned_hybrid_50_50` (SPECIFICITY & SYMMETRY CONTROL — 50% `phi`-detuned + 50% broadband, iso-MAC):**
   - `theta_dethyb50 = concat([comb_n(C_det, 5), unif(20)])` (`20` detuned + `20` uniform = `40` pairs).
   - `W = Q @ B(theta_dethyb50) @ Q^T` (`nnz = 6,400`, identical `Q, W_in, ||W||_2, MAC` and identical 20-pair broadband backbone as Arm 1!).
4. **`harmonic_pure` (PURE NARROWBAND ANCHOR — PF-J15 `harmonic_bank`, 100% harmonic):**
   - `theta_harm = comb_n(C_harm, 10)` (`40` harmonic pairs); `W = Q @ B(theta_harm) @ Q^T` (`19,520` MAC).
5. **`broadband_ortho` (PURE BROADBAND ANCHOR — PF-J15 `broadband_ortho`, 0% harmonic):**
   - `theta_unif = unif(40)` (`40` uniform pairs); `W = Q @ B(theta_unif) @ Q^T` (`19,520` MAC).
6. **`hybrid_block_diag` (LOW-MAC ALIGNED HYBRID ABLATION — `40×` fewer reservoir MACs, PF-J15 `F1` follow-up):**
   - `W = B(theta_hyb50)` (unrotated `2 × 2` blocks, `nnz = 160`, `13,280` total MAC; also audited at **exact matched `(g, q)`** of `hybrid_50_50` in firewalled `G1`!).
7. **`tapped_delay_ctrl` (CLASS-MATCHED NON-RECURRENT 80-TAP FIR CONTROL — zero recurrence):**
   - `linear_res`: raw causal lag vector `x_t = u_buf[t]` (`13,040` MAC).
   - `tanh`: nonlinear matched FIR `x_t = tanh(W_fir @ u_buf[t])` (`19,440` MAC).

---

## 4. Exact Frozen Benchmarks (`H1–H5` Primary + Firewalled `G3` `H6_switch_harm_broad`)

### Stream RNG firewall
Fresh base **`1010000`**: `rng = np.random.default_rng(1010000 + seed * 37 + bench_idx * 131)` (strictly disjoint from PF-J1..PF-J15 and all Dove audits). Length `L = T + WASH + 40 = 4240`, `idx_full = 0..4199`, `idx_eval = 200..4199`.

### Primary Benchmarks `H1–H5` (EXACT frozen equations from Dove-approved PF-J15 `458b385`)
1. **`H1_harmonic_clean` (`bench_idx=0`, cal):** modulated triad `[1, 2, 3] * omega_0` (`rho_env = 0.98`, `burn = 200`, unit standardized `s`), clean `inp_full = s[0..4199]`, `tgt = y_clean(s)[idx_eval]` where `y_clean(s)[t] = 0.60*s[t+5] + 0.25*s[t-7] + 0.15*tanh(2*s[t]*s[t-2]*s[t-5])`.
2. **`H2_inharmonic_clean` (`bench_idx=1`, cal):** gap-centered inharmonic triad `[0.7854, 1.3900, 1.7800] rad/step` (`>= 0.103 rad` clear of all narrowband combs, hitting both `hybrid_50_50` and `detuned_hybrid_50_50`'s shared 20-pair broadband backbone identically), clean `inp_full`, `tgt = y_clean(s)[idx_eval]`.
3. **`H3_harmonic_noisy_stress` (`bench_idx=2`, PRIMARY STRESS, untuned):** harmonic triad `[1, 2, 3] * omega_0` + broadband white noise (`pre-roll sigma = 0.5`; 4 blocks `sigma_in = [0.5, 1.0, 2.0, 0.5]`, `+6, 0, -6, +6 dB`), clean target `y_clean(s)[idx_eval]`.
4. **`H4_freq_shift_fragility` (`bench_idx=3`, ADVERSARIAL STRESS, untuned):** `s_harm` (`[1,2,3]*omega_0`) and `s_det` (`[1,2,3]*phi*omega_0`); pre-roll `s_harm + 0.5*eps`; blocks `[(s_harm, 0.5), (s_det, 0.5), (s_det, 1.5), (s_harm, 0.5)]`.
5. **`H5_broadband_ar_control` (`bench_idx=4`, PRIMARY BROADBAND SAFETY, untuned):** stationary AR(2) (`burn = 200`, `u[i] = 0.35*u[i-1] - 0.20*u[i-2] + eps[i]`, standardized `u`), `inp_full = u[0..4199]`, `tgt = 0.60*u[idx-3] + 0.25*u[idx-9] + 0.15*tanh(2*u[idx]*u[idx-2]*u[idx-5])`.

### Firewalled Single-Episode Regime-Switching Benchmark (`G3` ONLY — NOT in `X1–X7`)
6. **`H6_switch_harm_broad` (`bench_idx=5`, FIREWALLED `G3` ONLY, saved to `results/g3_switch_trials.csv`):**
   - Independent `s_harm` (`[1,2,3]*omega_0`) and standardized broadband AR(2) `u`; pre-roll `s_harm[:WASH] + 1.5 * eps`.
   - 4 alternating blocks inside ONE episode:
     - `b = 0, 2`: noisy harmonic `inp = s_harm + 1.5 * eps` (`-3.5 dB`), `tgt = y_clean(s_harm)`
     - `b = 1, 3`: clean broadband AR(2) `inp = u`, `tgt = y_ar(u)` (`0.60*u[t-3] + 0.25*u[t-9] + 0.15*tanh(2*u[t]*u[t-2]*u[t-5])`).
   - *(Tests directly whether ONE hybrid reservoir beats BOTH pure specialists `harmonic_pure` and `broadband_ortho` on equal-block R² when the world alternates between noisy harmonic and broadband regimes!)*

**Zero tuning on `H3`, `H4`, `H5`, or `H6_switch_harm_broad`.** Calibration uses `H1 + H2` ONLY.

---

## 5. Calibration & Seed Firewall (`8101–8110`, `H1 + H2` ONLY, per `(cls, arm)`, frozen)

- **Seed firewall (strictly disjoint from PF-J1..PF-J15 and all Dove audits):**
  - Calibration: **`8101–8110`** (`10` fresh seeds, `H1 + H2` ONLY).
  - Test: **`8201–8240`** (`40` fresh paired seeds, run ONCE → `2,800` primary rows in `results/trials.csv`, plus firewalled `G1` matched-`g` rows, `G3` `H6` rows, and `G4` `cont_nlms` rows in separate CSVs).
  - Stream RNG base: **`1010000`**.
- **Per-`(cls, arm)` grid search on `H1 + H2` (exact equal `24`-point budget across all recurrent arms; all `*_edge` flags and `cal_clip_frac` logged):**
  - `g in {0.70, 0.85, 0.92, 0.96, 0.985, 0.995}` (unused for `tapped_delay_ctrl`).
  - `q in {1e-5, 1e-4, 1e-3, 1e-2}`.
  - Maximize mean pooled `R²` on `H1 + H2` subject to **`mean_clip_frac < 0.01`** in `linear_res`.
  - For firewalled `G4` (`cont_nlms`, `eps = 1e-6`): calibrate `mu in {0.05, 0.1, 0.3, 0.5, 1.0}` on `H1 + H2` at frozen `g`.
- Frozen parameters + edge flags saved to `results/calibration.json`.

---

## 6. Metrics, Exact MAC/Memory Accounting & Seed-Clustered `t_39` CIs + Holm-Bonferroni

- **Accuracy:** Scalar `R²` primary (+ `mse`, `r2_lin`, per-block `blk0..blk3`, equal-block `eq`, `H4` shifted `blk1+blk2`, `H4` recovery `blk3`).
- **Inference:** Seed-clustered `n = 40` Student `t_{39, 0.975} = 2.0227 * SE_seed` 95% CIs, exact closed-form `df = 39` two-sided `p`-values, and **Holm-Bonferroni step-down adjustment (`alpha = 0.05`)** across all 7 primary directional gates (`X1–X7`, using conservative `max(...)` where a gate contains two directional sub-tests).
- **Exact MAC/step & memory accounting (MAC proxy, NOT joules; 100% scalar error supervision; `fixed_kalman` readout `13,040` matching PF-J14/J15; `G4 cont_nlms = 240`):**

  | Arm | `nnz(W)` / FIR | Feature MAC | Readout MAC (`fixed_kalman`) | Total MAC/step | Ratio vs `broadband_ortho` | Total Memory Floats |
  |---|---:|---:|---:|---:|---:|---:|
  | `hybrid_50_50` (PRI) | `6,400` | `6,480` | `13,040` | `19,520` | **`1.00×`** | `12,960` |
  | `hybrid_30_70` (PARETO) | `6,400` | `6,480` | `13,040` | `19,520` | **`1.00×`** | `12,960` |
  | `detuned_hybrid_50_50` (SPEC) | `6,400` | `6,480` | `13,040` | `19,520` | **`1.00×`** | `12,960` |
  | `harmonic_pure` (ANCHOR) | `6,400` | `6,480` | `13,040` | `19,520` | **`1.00×`** | `12,960` |
  | `broadband_ortho` (ANCHOR) | `6,400` | `6,480` | `13,040` | `19,520` | **`1.00×`** | `12,960` |
  | `hybrid_block_diag` (LOW) | `160` | `240` | `13,040` | `13,280` | `0.68×` (`40×` lower res.) | `6,720` |
  | `tapped_delay_ctrl` (`lin` / `tanh`) | `0 / 6,400` | `0 / 6,400` | `13,040` | `13,040 / 19,440` | `0.67× / 1.00×` | `6,560 / 12,880` |

---

## 7. ONE Pre-Registered Primary Outcome & Statistically Hardened Falsifiers (`X1–X7`, Strict Conjunction)

**Statistical gate rule:** Every directional pooled primary claim (`X1–X7`) MUST satisfy its effect-size floor, have seed-clustered `t_{39}` 95% CI lower bound `> 0.0`, AND survive **Holm-Bonferroni step-down correction (`alpha = 0.05`)** across the 7 directional gates (`p_X1` from `H1 R²` delta; `p_X2` from `H3` vs `broadband_ortho`; `p_X3` from `H1+H3` vs `detuned_hybrid_50_50`; `p_X4` from `H3` vs `tapped_delay_ctrl`; `p_X5` from `H5` vs `harmonic_pure`; `p_X6 = max(p_H3_hull, p_H5_hull)`; `p_X7` from `H4 blk1+2` reversal). In `linear_res`, any `hybrid_50_50` cell with `mean_clip_frac >= 0.05` triggers `linearity_violation` and fails `X1`/`X2`.

**Primary claim:** `hybrid_50_50` (Arm 1) breaks PF-J15's narrowband-vs-broadband collapse and achieves genuine concave Pareto synergy above the 50/50 spectral convex hull **ONLY IF ALL 7 falsifiers `X1–X7` PASS (zero falsifiers triggered)**:

- **X1 (Clean harmonic gain `H1` — ceiling-safe):** on `H1`, (`hybrid_50_50 - broadband_ortho < +0.005` pooled AND relative MSE reduction `< 0.10`), **OR** `t_{39}` CI lower bound `<= 0.0`, **OR** `<= 0.0` in either class (`tanh`, `linear_res`), **OR** `linear_res` `linearity_violation`.
- **X2 (Substantial resonant noise rejection `H3`):** on `H3`, `hybrid_50_50 - broadband_ortho < +0.10` pooled **OR** `t_{39}` CI lower bound `<= 0.0` **OR** `<= 0.0` in either class on pooled OR equal-block R², **OR** `linear_res` `linearity_violation`.
- **X3 (Frequency-matching specificity vs `detuned_hybrid_50_50`):** `hybrid_50_50 - detuned_hybrid_50_50 < +0.03` on `H1 + H3` pooled **OR** `t_{39}` CI lower bound `<= 0.0` **OR** `<= 0.0` in either class on `H3`.
- **X4 (Non-triviality vs class-matched 80-tap FIR `tapped_delay_ctrl`):** `hybrid_50_50 - tapped_delay_ctrl < +0.05` on `H3` pooled **OR** `t_{39}` CI lower bound `<= 0.0` **OR** `<= 0.0` in either class (`tanh` vs nonlinear `tanh` FIR; `linear_res` vs linear FIR).
- **X5 (Broadband `H5` rescue — clears PF-J15's failed `W6` bar!):** `hybrid_50_50 - broadband_ortho < -0.15` on `H5` in **EITHER** class (`tanh` or `linear_res`), **OR** `hybrid_50_50 - harmonic_pure < +0.25` pooled on `H5` (or `t_{39}` CI `<= 0.0` or `<= 0.0` in either class).
- **X6 (TRUE Super-Linear Pareto Synergy — strictly above the 50/50 convex hull on BOTH `H3` AND `H5`):**
  With `hull_50 = 0.5 * R²(harmonic_pure) + 0.5 * R²(broadband_ortho)` paired per `(seed, bench, cls)`:
  `hybrid_50_50 - hull_50 <= +0.02` on `H3` pooled **OR** `<= +0.02` on `H5` pooled **OR** either `t_{39}` CI lower bound `<= 0.0` **OR** `<= 0.0` in either class on `H3` OR `H5`.
- **X7 (`H4` shifted symmetry + `blk3` recovery + Holm-Bonferroni gate):**
  `detuned_hybrid_50_50 - hybrid_50_50 < +0.02` pooled on `H4 blk1+blk2` (or `t_{39}` CI `<= 0.0` or `<= 0.0` in either class), **OR** `hybrid_50_50 - detuned_hybrid_50_50 <= 0.0` pooled on `H4` recovery `blk3`, **OR** any of `X1–X7` fails Holm-Bonferroni (`p_adj >= 0.05`).

---

## 8. Firewalled Diagnostics Only (`G1–G4` — CANNOT Rescue Failed Primary)

- **G1 (`hybrid_block_diag` `40×` lower-reservoir-MAC + EXACT MATCHED-`g` audit, saved in `results/g1_matched_g_trials.csv`):**
  Compares unrotated `W = B(theta_hyb50)` (`nnz = 160`, `13,280` MAC) vs dense `hybrid_50_50` (`Q B Q^T`, `19,520` MAC) BOTH at independently calibrated `(g, q)` AND at **exact matched `(g, q)`** of `hybrid_50_50` on fresh test seeds `8201–8240` (directly testing PF-J15's `F1` coordinate-alignment finding without any `g` confound!).
- **G2 (4-point spectral Pareto curve `p in {0%, 30%, 50%, 100%}`):** Maps `broadband_ortho`, `hybrid_30_70`, `hybrid_50_50`, and `harmonic_pure` across `(H1, H2, H3, H4, H5)` to reveal whether `30/70` or `50/50` sits at the sharpest knee of the `(H3, H5)` Pareto curve.
- **G3 (`H6_switch_harm_broad` single-episode regime-switching audit, saved in `results/g3_switch_trials.csv`):** Evaluates all 7 arms on the alternating noisy-harmonic / broadband-AR(2) stream, reporting equal-block R² vs BOTH `harmonic_pure` and `broadband_ortho`.
- **G4 (`cont_nlms` `O(N)` readout generality audit on `H1–H5`, `eps = 1e-6`, saved in `results/g4_nlms_trials.csv`):** Reports ALL deltas transparently — vs `broadband_ortho`, vs `detuned_hybrid_50_50`, vs class-matched FIR (`H1` & `H3`), and vs `harmonic_pure` on `H5`.

---

## 9. Order of Execution

1. Draft `pf-j16-hybrid-spectrum/PROTOCOL.md` ONLY (this draft) — zero code, zero runs, zero commits/pushes.
2. **Jessica review + Dove pre-code audit first** (apply any Dove surgical fixes before freezing).
3. Upon Jessica's explicit **yes**, commit and push **standalone public `pf-j16-hybrid-spectrum/PROTOCOL.md`** to `main` (zero code, zero runs). **STOP.**
4. Wait for Dove GO + Jessica explicit **yes**, then implement `src/pf_j16.py` + `src/analyze.py`, verify invariants on dummy cal seed `8101`, run calibration (`8101–8110`) + single test sweep (`8201–8240`) once, report results to Jessica first (no push until her yes).

---

## 10. Not Claimed

Consciousness, proof of Patterned Flow, universal spectral optimality, or hardware/chip energy performance. Scope is two toy `N = 80` recurrent substrates (`tanh` and linearity-guarded unleaked `linear_res`) on synthetic modulated multi-tone and broadband AR(2) streams, 100% scalar error supervision, locked `fixed_kalman` readout (with `cont_nlms` audited in `G4`), and MAC proxy (not joules).
