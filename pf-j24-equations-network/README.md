# PF-J24 — Heterogeneous Coupled Equations Network vs Homogeneous & Uncoupled Controls

**Status:** **COMPLETE — `PRIMARY FAILED (2/7 passed) — KILL-SWITCH EXECUTED`** (`EN1` and `EN2` passed; `EN3`, `EN4`, `EN5`, `EN6`, and `HB` failed; `0` leave-one-seed-out flips).  
**Frozen Protocol Pin:** Commit `2099fbe89ec57bd4a27a3f8ad71586a68bf75a70` (`pf-j24-equations-network/PROTOCOL.md`, git blob `bca45632075516ea1b8e9cd604cc59c74baf90e7`, byte-identical — zero edits after freeze).  
**Governance:** Clean first-pass Dove read-only pre-code **GO** at `2099fbe` (`2026-12-29 21:55:40 PST` / `2026-12-30 00:55:40 EST`) + Jessica Fox explicit **yes** (`2026-12-29 21:56:04 PST` / `2026-12-30 00:56:04 EST`) prior to code execution. `results/run_info.json` logs `"deviations": []`.  
**Seeds & Streams:** Fresh calibration seeds `16101–16110` (`n = 10`, `82` evals/arm), fresh paired test seeds `16201–16240` (`n = 40`, evaluated once), `STREAM_BASE = 1810000`, RNG ID range `2,405,738..2,411,504` (exact upper bound per Dove Note 2; `PROTOCOL.md:105` had typographical `2,411,648` with no collisions).

---

## 1. Headline Verdict & Scope

Under frozen protocol `2099fbe`, **PF-J24's primary claim FAILED (`2/7` gates passed: `EN1`, `EN2`; `5/7` failed: `EN3`, `EN4`, `EN5`, `EN6`, `HB`)**, executing the permanent kill-switch (`kill_switch_executed: true`) with **no retuning**.

The experiment cleanly separated **equation-class diversity** from **cross-equation recurrent coupling** at exact `1.000×` matched clocked compute (`1,120` substrate MAC/step; `14,160` online `fixed_kalman` MAC/step), exact `640` off-diagonal couplings, `1,120` substrate floats, and `82` calibration evaluations per arm:

1. **Equation-class heterogeneity beat all three matched-MAC homogeneous baselines by large margins** (`EN2` PASS: `+0.1364` vs `homog_tanh`, `+0.1685` vs `homog_osc`, `+0.1641` vs `homog_slow_lin`, `40/40` seeds each on `E1 + E2`; also `+0.1109` to `+0.2189` on untuned `E3` and `+0.0330` to `+0.1474` online on `O1 + O2` under `fixed_kalman`). *Caveat (`F4`): `homog_tanh` and `homog_osc` hit `g_edge = true` (`g* = 1.25`), and `homog_tanh` and `homog_slow_lin` hit `q_edge = true` (`q* = 0.1`), so homogeneous margins are conditional on those frozen grids.*
2. **Cross-equation recurrent coupling HURT relative to the uncoupled heterogeneous direct-sum control (`eq_net_uncoupled`),** causing `EN3`, `EN4`, `EN5`, and `HB` to fail (and `eq_net_coupled` also missed `EN6`'s `nl_cross ≥ 0.20` guard at `0.1924`):
   - **Offline `E1 + E2` (`EN3` FAIL):** `eq_net_coupled` (`0.7147`) − `eq_net_uncoupled` (`0.7366`) = **`−0.0219 [−0.0310, −0.0128]`** (`9/40` seeds positive; `E1 = −0.0256`, `E2 = −0.0182`, `p_adj = 1.0`).
   - **Untuned noisy `E3` (`EN4` FAIL):** `eq_net_coupled` (`0.4697`) − `eq_net_uncoupled` (`0.4946`) = **`−0.0249 [−0.0352, −0.0147]`** (`9/40` seeds positive, `p_adj = 1.0`).
   - **Online `O1 + O2` `fixed_kalman` (`EN5` FAIL):** `eq_net_coupled` (`0.6302`) − `eq_net_uncoupled` (`0.6524`) = **`−0.0222 [−0.0276, −0.0168]`** (`3/40` seeds positive; past the `−0.01` non-inferiority margin).
   - **All-component guard (`EN6` FAIL):** `eq_net_coupled` reached `osc = 0.9761`, `slow = 0.9003`, **`nl_cross = 0.1924 [0.1724, 0.2125]`** (below the `≥ 0.20` mean bar; `eq_net_uncoupled` reached `0.2392` and `homog_tanh` reached `0.2433`). Both `eq_net_coupled` and `eq_net_uncoupled` were **strictly interior on all three calibration grids (`g_edge = q_edge = mu_edge = false`)**, so the coupling loss is not a calibration-edge artifact.

Per Section 6 of `PROTOCOL.md`, **this tested `N = 80` `20/40/20` heterogeneous coupled equations network primary is permanently closed for this tested grid with no retuning.** The surviving `EN2` advantage over homogeneous baselines is reported strictly as a narrowed post-failure observation — not a primary pass. Patterned Flow remains a testable, unproven hypothesis.

![PF-J24 Heterogeneous Coupled Equations Network Results](results/pf_j24_equations_network.png)

---

## 2. Pre-Registered Gates (`EN1–EN6` + `HB`, `n = 40` Paired Seeds `16201–16240`)

| Gate | Description | Result (`mean` and `t_39` 95% CI, wins) | Pre-Registered Bar | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **`EN1`** | `E1 + E2` solving floor & clip guard (`eq_net_coupled`) | `0.7147 [0.7014, 0.7280]` (`40/40`), `clip = 0.000006` | `≥ 0.40`, `CI LB > 0.35`, `clip ≤ 0.01` | **PASS** |
| **`EN2`** | `eq_net_coupled` vs 3 homogeneous baselines (`E1 + E2`) | vs `homog_tanh`: `+0.1364 [+0.1218, +0.1511]` (`40/40`, `E1=+0.1121`, `E2=+0.1607`)<br>vs `homog_osc`: `+0.1685 [+0.1580, +0.1789]` (`40/40`, `E1=+0.1292`, `E2=+0.2077`)<br>vs `homog_slow_lin`: `+0.1641 [+0.1542, +0.1740]` (`40/40`, `E1=+0.1096`, `E2=+0.2186`) | All 3: `≥ +0.03`, `CI LB > 0`, `E1 > 0`, `E2 > 0` | **PASS** |
| **`EN3`** | Cross-equation coupling vs `eq_net_uncoupled` (`E1 + E2`) | **`−0.0219 [−0.0310, −0.0128]`** (`9/40`; `E1=−0.0256`, `E2=−0.0182`) | `≥ +0.02`, `CI LB > 0`, `E1 > 0`, `E2 > 0` | **FAIL** |
| **`EN4`** | Untuned noisy generalization (`E3_untuned_stress`) | `coupled = 0.4697 [0.4477, 0.4918]`, `clip = 0.000028`<br>vs `eq_net_uncoupled`: **`−0.0249 [−0.0352, −0.0147]` (`9/40`)**<br>vs `homog_tanh`: `+0.1723 [+0.1540, +0.1906]` (`40/40`)<br>vs `homog_osc`: `+0.1109 [+0.0916, +0.1302]` (`39/40`)<br>vs `homog_slow_lin`: `+0.2189 [+0.1994, +0.2384]` (`40/40`) | `≥ 0.30`, `clip ≤ 0.02`, vs homog `≥ +0.02` & `CI LB > 0`, vs uncoupled `> 0` & `CI LB > 0` | **FAIL** |
| **`EN5`** | Online prequential transfer (`O1 + O2`, `fixed_kalman`) | `coupled = 0.6302 [0.6236, 0.6369]` (`40/40`)<br>vs `eq_net_uncoupled`: **`−0.0222 [−0.0276, −0.0168]` (`3/40`)**<br>vs `homog_tanh`: `+0.0330 [+0.0243, +0.0417]` (`37/40`)<br>vs `homog_osc`: `+0.1362 [+0.1279, +0.1444]` (`40/40`)<br>vs `homog_slow_lin`: `+0.1474 [+0.1418, +0.1531]` (`40/40`) | `≥ 0.25`, `CI LB > 0.20`, vs homog `≥ +0.02` & `CI LB > 0`, vs uncoupled `≥ −0.01` & `CI LB > −0.01` | **FAIL** |
| **`EN6`** | Parity-safe all-component guard (`E1 + E2`, `eq_net_coupled`) | `osc = 0.9761 [0.9736, 0.9785]` (PASS)<br>`slow = 0.9003 [0.8817, 0.9189]` (PASS)<br>**`nl_cross = 0.1924 [0.1724, 0.2125]` (FAIL)** | All 3: `mean ≥ 0.20` and `CI LB > 0.15` | **FAIL** |
| **`HB`** | Holm-Bonferroni (`4` directional `p_dir`, `α = 0.05`) | `p_adj(EN2) = 0.0`, `p_adj(EN5) = 7.103e-09`, **`p_adj(EN3) = 1.0`**, **`p_adj(EN4) = 1.0`** | All 4 `p_adj < 0.05` | **FAIL** |

- **Leave-one-seed-out stability:** **`0` flips** across all `40` test seeds on `EN1–EN6` (as computed in `src/analyze.py:190`; Dove's independent results audit of `cf287cf` confirmed `0` flips when `HB` is included as well).

---

## 3. Five-Arm Test Summary & Calibration Telemetry (`F4`)

| Arm | `E1 + E2` Offline `R²` | `E3` Untuned `R²` | `O1 + O2` `fixed_kalman` | `O1 + O2` `cont_nlms` (`F3`) | `op*` | `g*` (`g_edge`) | `q*` (`q_edge`) | `mu*` (`mu_edge`) | Test Clip `E1+E2` / `E3` |
| :--- | :---: | :---: | :---: | :---: | :--- | :---: | :---: | :---: | :---: |
| **`eq_net_coupled`** | `0.7147` | `0.4697` | `0.6302` | `0.4787` | `(1.0, 0.90, 0.02)` | `1.05` (`false`) | `0.01` (`false`) | `0.5` (`false`) | `0.000006` / `0.000028` |
| **`eq_net_uncoupled`** | **`0.7366`** | **`0.4946`** | **`0.6524`** | `0.4191` | `(0.5, 0.96, 0.02)` | `0.95` (`false`) | `0.01` (`false`) | `0.5` (`false`) | `0.000000` / `0.000000` |
| **`homog_tanh`** | `0.5783` | `0.2974` | `0.5972` | `0.3523` | `(0.25, 0.50)` | `1.25` (`true`) | `0.10` (`true`) | `0.3` (`false`) | `0.000000` / `0.000000` |
| **`homog_osc`** | `0.5463` | `0.3588` | `0.4941` | `0.3382` | `(1.0, 0.85)` | `1.25` (`true`) | `0.01` (`false`) | `0.1` (`false`) | `0.000009` / `0.000023` |
| **`homog_slow_lin`** | `0.5506` | `0.2508` | `0.4828` | `0.3570` | `(1.0, 0.15)` | `0.95` (`false`) | `0.10` (`true`) | `0.5` (`false`) | `0.000008` / `0.000023` |

*(Per-bank `E1 + E2` clipping in `eq_net_coupled`: `O = 0.000006`, `T = 0.0`, `L = 0.000006`; feasible calibration points: `eq_net_coupled = 61/72`, `eq_net_uncoupled = 60/72`, `homog_tanh = 72/72`, `homog_osc = 72/72`, `homog_slow_lin = 60/72`.)*

---

## 4. Firewalled Diagnostics Only (`F1–F3` — Cannot Rescue Failed Primary)

### `F1`: Component & Sub-Component Decomposition (`E1 + E2`, Mean `R²` across `40` Seeds)

| Arm | `y_osc` | `y_slow` | `y_nl_cross` | `even_fast` (`u_{t-1} u_{t-3}`) | `odd_fast` (cubic) | `cross_A_q` (`tanh(2 A_s q_s)`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`eq_net_coupled`** | `0.9761` | `0.9003` | `0.1924` | `0.2550` | `0.0932` | `0.0994` |
| **`eq_net_uncoupled`** | `0.9777` | **`0.9236`** | `0.2392` | **`0.4076`** | **`0.1110`** | `0.0610` |
| **`homog_tanh`** | `0.8592` | `0.5388` | **`0.2433`** | `0.2927` | `0.0778` | **`0.2085`** |
| **`homog_osc`** | **`0.9926`** | `0.5746` | `−0.0324` | `−0.0183` | `0.0238` | `−0.0790` |
| **`homog_slow_lin`** | `0.7035` | `0.8693` | `−0.0174` | `−0.0122` | `0.0052` | `−0.0392` |

- **Parity-breaking succeeded (unlike PF-J21):** every arm with biased `tanh` units learned `even_fast` (`+0.2550` to `+0.4076`) and `y_nl_cross` (`+0.1924` to `+0.2433`), while the piecewise-linear/oscillator arms (`homog_osc`, `homog_slow_lin`) stayed near zero on `y_nl_cross` (`−0.0324`, `−0.0174`).
- **Where coupling lost:** relative to `eq_net_uncoupled`, cross-equation coupling in `eq_net_coupled` lowered `y_slow` (`0.9003` vs `0.9236`), lowered `even_fast` (`0.2550` vs `0.4076`), and lowered `odd_fast` (`0.0932` vs `0.1110`), while nudging `cross_A_q` from `0.0610` to `0.0994` (still less than half of `homog_tanh`'s `0.2085`).

### `F2`: Offline Ridge & Feature-Scale Sensitivity (`E1 + E2`, Mean `R²` across `40` Seeds)

| Arm | `lam = 0.01` | `lam = 0.1` | `lam = 1.0` (Primary) | `lam = 10.0` | `zscore + lam = 1.0` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`eq_net_coupled`** | `0.7128` | `0.7236` | `0.7147` | **`0.6713`** | `0.7060` |
| **`eq_net_uncoupled`** | **`0.7665`** | **`0.7642`** | **`0.7366`** | `0.6521` | **`0.7533`** |
| **`homog_tanh`** | `0.6365` | `0.6237` | `0.5783` | `0.4972` | `0.6347` |
| **`homog_osc`** | `0.5748` | `0.5638` | `0.5463` | `0.5201` | `0.5646` |
| **`homog_slow_lin`** | `0.6037` | `0.5902` | `0.5506` | `0.4805` | `0.5857` |

- `eq_net_uncoupled` beats `eq_net_coupled` at `lam = 0.01` (`+0.0537`), `lam = 0.1` (`+0.0406`), `lam = 1.0` (`+0.0219`), and `zscore + lam = 1.0` (`+0.0474`). Only at heavy over-regularization (`lam = 10.0`, where every arm degrades) does `eq_net_coupled` edge `eq_net_uncoupled`. Thus `EN3`'s failure is not a ridge-regularization or feature-scale artifact.

### `F3`: Online `O(N)` `cont_nlms` (`1,440` MAC) vs `fixed_kalman` (`14,160` MAC) on `O1 + O2`

- `cont_nlms` lost to `fixed_kalman` on **`0/40` seeds in all 5 arms** (`nlms − kalman`: `eq_net_coupled = −0.1515`, `eq_net_uncoupled = −0.2334`, `homog_tanh = −0.2449`, `homog_osc = −0.1559`, `homog_slow_lin = −0.1258`).
- Purely as a firewalled observation (cannot rescue primary): under `cont_nlms`, `eq_net_coupled` (`0.4787 [0.4665, 0.4909]`) exceeded `eq_net_uncoupled` (`0.4191 [0.4047, 0.4335]`), though both trailed `fixed_kalman` by large margins.

---

## 5. Seed-`16101` Invariants & Dove Non-Blocking Pre-Code Notes

All structural checks on seed `16101` passed before calibration (`results/run_info.json`):
- Total off-diagonal couplings = `640` in every arm (`W_coupled: 620 + 20`, `W_uncoupled: 620 + 20`, `W_global: 640`, `W_osc: 560 + 80`); `diag(W) == 0`; `W[2p, 2p+1] == 0` on all oscillator pairs.
- Spectral radii: `rho(W_coupled) = 1.000000000000`, `rho(W_uncoupled_blocks) = [1.0, 1.0, 1.0]` with `w_uncoupled_cross_max = 0.0`, `rho(W_global) = 1.000000000000`, `rho(W_osc) = 1.000000000000`.
- Dove's 5 non-blocking pre-code notes applied cleanly (logged in `results/run_info.json`):
  1. Unit-variance check (`ddof = 0`) applied to the 3 standardized components (`1.0` each); combined `y = (z_osc + z_slow + z_nl_cross) / sqrt(3)` was not re-standardized (variance `1.0918` on `E1`, `1.0968` on `E2`, `1.0911` on `E3`).
  2. Exact RNG upper bound recorded as `2,411,504` (`PROTOCOL.md:105` had typo `2,411,648`).
  3. Target frequencies `0.315` and `0.585` sit `~0.002 rad/step` off exact `OMEGA_10` midpoints (`0.3167`, `0.5833`), still `≥ 0.0317 rad/step` clear of every oscillator frequency.
  4. Online `O1`/`O2` block `R²` computed over all `1,000` samples per block (`0..999` and `1000..1999`).
  5. `F2` train-fit per-unit z-score ridge used `max(sd, 1e-12)` guard (`ddof = 0` on `S[:900]`).

---

## 6. Reproducibility & Artifacts

```bash
python3 pf-j24-equations-network/src/pf_j24.py
python3 pf-j24-equations-network/src/analyze.py
```

- `PROTOCOL.md` — frozen pre-registered protocol (`2099fbe`, blob `bca45632075516ea1b8e9cd604cc59c74baf90e7`).
- `src/pf_j24.py` — complete simulation, seed-`16101` invariant check, calibration (`16101–16110`), and single confirmatory sweep (`16201–16240`).
- `src/analyze.py` — exact `df = 39` Student-`t` statistics, `EN1–EN6` + `HB`, leave-one-seed-out check, `F1–F4`, and 4-panel figure.
- `results/calibration.json`, `results/run_info.json`, `results/offline_trials.csv` (`600` rows), `results/online_trials.csv` (`800` rows), `results/f1_component_trials.csv` (`3,600` rows), `results/f2_ridge_sensitivity_trials.csv` (`2,000` rows), `results/summary.json`, `results/pf_j24_equations_network.png`.
