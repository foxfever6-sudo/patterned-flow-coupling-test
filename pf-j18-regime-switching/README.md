# PF-J18 — Single-Episode Regime Switching (`H6` Primary): Unrotated `2×2` `tanh` Hybrid vs Explicit Switching-Aware Baselines (🌟)

- **PF-J14 kill-switch & PF-J17 no-retune compliance:** PF-J18 is a **substrate & switching-architecture study in `tanh`** using `1×` `fixed_kalman` and Fixed-Share Hedge readouts (NO `3×` per-channel decoupled Kalman; NO retuning of `W_in = 0.5 N(0,1)`, `comb_hw = 0.030`, or `excl = 0.080`; the `H1–H5` `tanh` above-chord question remains permanently closed).
- **Standalone amended public protocol freeze commit (before any code or test seeds):** `9e07158d1bc5d1716569e01e5a898acf515bf412` ([PROTOCOL.md](PROTOCOL.md), Dove clean **GO** after Blocker 1 exact `1/3` equal-benchmark per-seed aggregation + Blocker 2 `Z1–Z3` per-benchmark mean point-estimate disambiguation).
- **Results commit & Dove bit-for-bit audit:** `d781fe5122573fc705175b5f2853d03f5ec1679e` — Dove reproduced `calibration.json`, all three trial CSVs, and `summary.json` **byte-identically (`max_abs_diff = 0.0`, zero protocol drift, leave-one-seed-out stable)**, confirming PF-J18 PRIMARY FAILED (`1/7`: `Z6` only; `Z1–Z5` and `HB` failed). Three wording corrections from Dove's audit are applied below.
- **Seed firewall:** Calibration `10101–10110` (`S1_switch_std` ONLY for primary arms; `H1+H2` ONLY for firewalled `K1b`), single confirmatory test sweep `10201–10240` (`40` fresh paired seeds → `840` primary rows in `results/trials.csv`, `720` `K1` calibration-sensitivity rows in `results/k1_cal_sensitivity_trials.csv`, `120` `K2` trace-capped RLS rows in `results/k2_rls_forgetting_trials.csv`), fresh `stream_base = 1210000`, wall time `245.2s`.
- **Extended `q` grid (`[1e-5..1.0]`) & zero `q_edge` hits:** Every single calibrated arm across primary and `K1` selected a **strictly interior `q`** (`q_edge = false` everywhere), and `K2` selected a **strictly interior forgetting factor** (`lam = 0.992`, `lam_edge = false`). `hedge_two_n40` was strictly interior on all four knobs `(g=0.985, q=0.05, eta=0.5, alpha=0.01)`; only `hedge_two_n56_isomac` hit the upper `g` grid edge (`g = 0.995`, `g_edge = true`).
- **B2 gap invariants (verified before calibration):** `excl = 0.080 rad`, surviving arc length `2.501593 rad`, `min_edge_gap(unrot_hybrid_50_50) = 0.058699 rad`, `min_edge_gap(concat_n80_adapt_q) = 0.048540 rad` (both `>= 0.045 rad`).
- **Supervision & compute disclosure:** All arms use **100% online scalar error supervision** (`D_in = D_out = 1`, `tanh` only). MAC/step is an algorithmic compute proxy, NOT joules.

---

## Primary Verdict: **PRIMARY FAILED DECISIVELY (`1/7` PASSED `Z6` ONLY; `6/7` TRIGGERED `Z1, Z2, Z3, Z4, Z5, HB`) → PERMANENT KILL-SWITCH EXECUTED**

Testing PF-J17 `J3`'s exploratory `H6` hint against **explicit switching-aware baselines** on fresh seeds `10201–10240` (`S1–S3`, equal-benchmark `1/3` per-seed aggregate) decisively falsified the single-reservoir hybrid switching advantage on these toy simulated `N = 80` benchmarks:
- While `unrot_hybrid_50_50` (`0.4157` equal-block `R²`, `13,280` MAC) still beat both static pure `N = 80` specialists on all three benchmarks (`+0.0365` vs `unrot_harmonic_pure` [below `+0.05` `Z1` bar], `+0.0474` vs `unrot_broadband_ortho`), **both Fixed-Share Hedge two-specialist baselines crushed it on every single switching benchmark (`S1, S2, S3`)**:
  - **`hedge_two_n40` (`0.52×` MAC `6,896`, `3,522` floats — HALF the compute & memory!)** scored **`0.4989`**, beating `unrot_hybrid_50_50` by **`+0.0832` (`40/40` seeds; `unrot_hybrid_50_50` lost `-0.0832 [-0.0892, -0.0772]`, `0/40`)**.
  - **`hedge_two_n56_isomac` (`0.996×` MAC `13,232`, `6,722` floats — exact iso-MAC & iso-memory!)** scored **`0.5053`**, beating `unrot_hybrid_50_50` by **`+0.0896` (`39/40` seeds; `unrot_hybrid_50_50` lost `-0.0896 [-0.1056, -0.0736]`, `1/40`)**, and came within **`-0.0457`** of the privileged `oracle_boundary_n80` (`0.5511`) vs `unrot_hybrid_50_50`'s **`-0.1353`** oracle regret.
- `unrot_hybrid_50_50` also lost to unconstrained `concat_n80_adapt_q` (`-0.0147 [-0.0167, -0.0126]`, failing `Z4`), failed out-of-schedule `Z5` on `S2` and `S3`, and failed `HB` (`Z2, Z3, Z5 p_adj = 1.0`).
- **Observational pattern (`Tr100` & harmonic blocks; mechanism not directly tested):** Single shared `N = 80` readouts (`unrot_hybrid_50_50` / `concat_n80_adapt_q`) showed low post-switch transients (`Tr100 = 0.0632 / 0.0834`) and harmonic blocks (`0.0435 / 0.0775`), whereas Fixed-Share Hedge with responsibility-weighted specialist updates achieved `Tr100 = 0.2298 / 0.2170`, harmonic blocks `0.2402 / 0.2687`, and mean switching latency `48.4 / 32.2` steps — plausibly because separate specialist readouts avoid cross-regime weight overwriting (mechanism not directly tested).
- **Permanent Kill-Switch Executed (Section 7):** The single-episode `H6`-style switching superiority claim for a single `N = 80` unrotated `2×2` `tanh` hybrid over explicit switching-aware baselines is **permanently closed** (no PF-J19 retune). Firewalled `K1–K3` cannot rescue the failed primary.

| Gate | Pre-Registered Bar (`unrot_hybrid_50_50`, `9e07158`, `1/3` `S1+S2+S3` aggregate) | Observed (`10201–10240`, `t_39` 95% CI, seed wins) | Verdict |
|---|---|---|---|
| **Z1** (vs pure `N=80` specialists) | vs `hp >= +0.05` & CI `> 0` & `> 0` all 3; vs `bo >= +0.02` & CI `> 0` & `> 0` all 3 | vs `hp`: **`+0.0365`** (`[+0.0302, +0.0428]`, `37/40`; `S1 +0.0539, S2 +0.0426, S3 +0.0131`) **< `+0.05`**; vs `bo`: **`+0.0474`** (`[+0.0422, +0.0526]`, `40/40`) | **FAIL** |
| **Z2** (vs `hedge_two_n40`, `0.52×` MAC) | `>= +0.02`, CI `> 0`, `> 0` all 3 benches | **`-0.0832`** (`[-0.0892, -0.0772]`, **`0/40`**; `S1 -0.0733, S2 -0.0786, S3 -0.0976`) | **FAIL** |
| **Z3** (vs `hedge_two_n56_isomac`, `0.996×`) | `>= +0.02`, CI `> 0`, `> 0` all 3 benches | **`-0.0896`** (`[-0.1056, -0.0736]`, **`1/40`**; `S1 -0.0812, S2 -0.0815, S3 -0.1061`) | **FAIL** |
| **Z4** (Non-inf vs `concat_n80_adapt_q`) | `>= -0.01` & CI `> -0.01` | **`-0.0147`** (`[-0.0167, -0.0126]`, `1/40`) — **< `-0.01`** | **FAIL** |
| **Z5** (Out-of-schedule `S2` & `S3`) | `>= +0.01` & CI `> 0` vs all 4 non-concat baselines on BOTH `S2` & `S3` | Beats `hp/bo` on `S2` (`+0.0426/+0.0444`) & `S3` (`+0.0131/+0.0524`), **crushed by `hedge_40`/`hedge_56` on `S2` (`-0.0786/-0.0815`) & `S3` (`-0.0976/-0.1061`)** | **FAIL** |
| **Z6** (Balanced regime blocks) | Broad vs `bo >= -0.10` & CI `> -0.10`; Harm vs `bo >= +0.03` & CI `> 0` | Broad **`+0.0016`** (`[-0.0012, +0.0044]`, `22/40`); Harm **`+0.0876`** (`[+0.0777, +0.0975]`, `40/40`) | **PASS** |
| **HB** (Top-level Holm-Bonferroni) | All 5 directional `p_adj < 0.05` (`Z1, Z2, Z3, Z5, Z6_harm`) | `Z6_harm = 0`, `Z1 = 9.37e-14`; **`Z2, Z3, Z5 p_adj = 1.0` FAIL** | **FAIL** |

---

## Frozen Calibration Knobs (`10101–10110`, `S1_switch_std` ONLY for Primary, Extended `q` Grid)

- **Shared `(g_shared, q_shared)` (Arms 1, 5, 6, 7):** interior **`(g = 0.920, q = 0.001)`** (`cal_mean_s1_eq = 0.4406`).
- **`concat_n80_adapt_q` (Arm 4):** interior **`(g = 0.960, q = 0.001)`** (`cal_s1_eq = 0.4838`).
- **`hedge_two_n40` (Arm 2):** all 4 knobs interior **`(g = 0.985, q = 0.05, eta = 0.5, alpha_share = 0.01)`** (`cal_s1_eq = 0.5375`).
- **`hedge_two_n56_isomac` (Arm 3):** **`(g = 0.995 [g_edge], q = 0.2, eta = 0.5, alpha_share = 0.01)`** (`cal_s1_eq = 0.5545`).
- **Firewalled `K1a` (independent `S1`):** `hyb50 (0.960, 0.001)`, `hp (0.960, 0.001)`, `bo (0.920, 0.001)`. **Firewalled `K1b` (stationary `H1+H2`):** `hyb50 (0.920, 0.0001)`, `hp (0.960, 0.01)`, `bo (0.920, 0.0001)`. **Firewalled `K2` (`concat_n80_rls`):** interior `(g = 0.985, lam = 0.992)`.

---

## Primary Arm Means (`10201–10240`, Equal-Benchmark `1/3` Aggregate)

| Arm | All `eq` (`1/3`) | `S1` Std | `S2` Fast/Inv | `S3` Asym | Harm Blks | Broad Blks | `Tr100` | Steady | Lat | MAC/step | Floats |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`unrot_hybrid_50_50` (PRI)** | 0.4157 | 0.4642 | 0.4078 | 0.3752 | 0.0435 | **0.8406** | 0.0632 | 0.5176 | — | `13,280` (`1.00×`) | `6,720` |
| **`hedge_two_n40`** | **0.4989** | **0.5375** | **0.4864** | **0.4728** | 0.2402 | 0.7935 | **0.2298** | 0.5725 | `48.4` | **`6,896` (`0.52×`)** | **`3,522`** |
| **`hedge_two_n56_isomac`** | **0.5053** | **0.5454** | **0.4893** | **0.4813** | **0.2687** | 0.7752 | 0.2170 | **0.5769** | **`32.2`** | `13,232` (`0.996×`) | `6,722` |
| `concat_n80_adapt_q` | 0.4304 | 0.4765 | 0.4225 | 0.3922 | 0.0775 | 0.8329 | 0.0834 | 0.5289 | — | `13,280` (`1.00×`) | `6,720` |
| `unrot_harmonic_pure` | 0.3792 | 0.4103 | 0.3652 | 0.3621 | 0.1987 | 0.5850 | 0.1271 | 0.4384 | — | `13,280` (`1.00×`) | `6,720` |
| `unrot_broadband_ortho` | 0.3683 | 0.4187 | 0.3633 | 0.3228 | -0.0441 | 0.8390 | 0.0094 | 0.4777 | — | `13,280` (`1.00×`) | `6,720` |
| *`oracle_boundary_n80` (ref)* | *0.5511* | *0.5809* | *0.5632* | *0.5090* | *0.2309* | *0.9163* | *0.4840* | *0.6131* | — | *`13,520` (`1.02×`)* | *`13,440`* |

---

## Firewalled Diagnostics (`K1–K3` — Cannot Rescue Failed Primary)

- **K1 (Calibration-regime sensitivity, `720` rows):**
  - Independent `S1` calibration (`k1_indep_*`, where `hyb50` also gets `g = 0.96, q = 0.001`) **ALSO FAILED `6/7` (`Z1–Z5, HB`)** — removing the shared `(g, q)` constraint does not save `unrot_hybrid_50_50`.
  - Switching (shared `S1`: `g = 0.920, q = 0.001`) vs stationary `H1+H2` calibration (`hyb50`/`bo`: `g = 0.920, q = 0.0001`; `hp`: `g = 0.960, q = 0.01`): switching calibration helped `unrot_hybrid_50_50` by `+0.0182 [+0.0165, +0.0199]` (`40/40`) and `unrot_harmonic_pure` by `+0.0591 [+0.0563, +0.0618]` (`40/40`), with no significant difference for `unrot_broadband_ortho` (`+0.0006 [-0.0014, +0.0027]`, `p = 0.539`, `22/40`).
- **K2 (Trace-capped forgetting RLS `concat_n80_rls`, `19,680` MAC `1.48×`, `120` rows):** Scored `0.3286` all (`S1 0.3867`, `S2 0.2911`, `S3 0.3080`) — losing decisively to BOTH `unrot_hybrid_50_50` (`+0.0871`, `40/40`) and `hedge_two_n56_isomac` (`+0.1767`, `40/40`), plausibly because uniform exponential forgetting penalizes noisy harmonic filtering more than it helps switching (mechanism not directly tested).
- **K3 (Oracle regret `arm - oracle_boundary_n80`):** `hedge_two_n56_isomac -0.0457 [-0.0613, -0.0301]`, `hedge_two_n40 -0.0521 [-0.0606, -0.0437]`, `concat_n80_adapt_q -0.1207`, `unrot_hybrid_50_50 -0.1353 [-0.1415, -0.1291]`, `unrot_harmonic_pure -0.1718`, `unrot_broadband_ortho -0.1828`.

![PF-J18 summary plot](results/pf_j18_plot.png)

---

## Honest Bottom Line

PRIMARY FAILED (`1/7` passed `Z6`; `6/7` triggered `Z1–Z5, HB`; zero `q_edge` hits) → **permanent kill-switch executed**: on fresh seeds `10201–10240` (`9e07158`), testing PF-J17 `J3`'s `H6` switching hint against explicit switching-aware baselines cleanly refuted the single-reservoir hybrid switching claim on these toy simulated `N = 80` benchmarks. While `unrot_hybrid_50_50` (`0.4157`, `13,280` MAC) beat static pure specialists and trace-capped RLS, **Fixed-Share Hedge over two independent responsibility-weighted specialists crushed it on every switching benchmark** — even at **half the compute and memory** (`hedge_two_n40`: `0.4989`, `0.52×` MAC, winning `40/40` seeds by `+0.0832`) and at **matched compute** (`hedge_two_n56_isomac`: `0.5053`, `0.996×` MAC, winning `39/40` seeds by `+0.0896`, within `-0.0457` of the boundary-knowing oracle) — plausibly because separate specialist readouts avoid cross-regime weight overwriting (mechanism not directly tested). No PF-J19 retune on this switching family. Serious testable question, decisive falsification, never proven.
