# PF-J25 — Parity-Broken Carrier Division by Graph-Hop & Leak-Rate Assignment

**Status:** **COMPLETE — `PRIMARY FAILED (0/8 passed) — KILL-SWITCH EXECUTED`** (`CP1–CP7` and `HB` all failed; **`0` leave-one-seed-out flips across all 8 gates `CP1–CP7` and `HB`**).  
**Frozen Protocol Pin:** Commit `5b1e32b8db7fdbd4b6aeb4e1b0956104ce74b723` (`pf-j25-carrier-parity-break/PROTOCOL.md`, git blob `07c0f81df575db48f0a1d4585ce1c927e857deb3`, byte-identical — zero edits after freeze).  
**Governance:** Clean first-pass Dove read-only pre-code **GO** at `5b1e32b` (`2026-12-29 22:56:43 PST` / `2026-12-30 01:56:43 EST`) + Jessica Fox explicit **yes** (`2026-12-29 22:57:40 PST` / `2026-12-30 01:57:40 EST`) prior to code execution; Dove read-only results audit of `13951b8` **CONFIRMED** (zero blockers, all 8 gates verified to `≥ 6` decimals, `0` LOSO flips across `CP1–CP7` + `HB`). `results/run_info.json` logs `"deviations": []`.  
**Seeds & Streams:** Fresh calibration seeds `17101–17110` (`n = 10`, `83` evals/arm), fresh paired test seeds `17201–17240` (`n = 40`, evaluated once), `STREAM_BASE = 1910000`, `500` unique RNG IDs strictly in `2,542,738..2,548,504` (disjoint from PF-J1..PF-J24). Does **NOT** reopen PF-J14 or PF-J15–PF-J24.

---

## 1. Headline Verdict & Scope

Under frozen protocol `5b1e32b`, **PF-J25's primary claim FAILED decisively (`0/8` gates passed: `CP1–CP7` and `HB` all triggered)**, executing the permanent kill-switch (`kill_switch_executed: true`) with **no retuning**.

Breaking PF-J21's exact odd/even parity symmetry (`b[i] = 0.50 * b_base[i]` on every `tanh` unit) removed the strict zero-bias collapse on intra-module `y_loc` in `carrier_hierarchy`, yet the tested discrete carrier-division spatial ring still failed every pre-registered gate:

1. **Modest local parity-break only (`CP7` FAIL, `CP1` FAIL):** `carrier_hierarchy` lifted `y_loc` (`d = 0`) to `+0.0425 [+0.0332, +0.0519]` (`37/40` seeds positive; max individual seed row `+0.1531`) — the only arm meaningfully positive on `y_loc`, yet far below `CP7`'s `0.15` bar. Meanwhile, opposite-module `y_dist` (`d = 2`) remained **negative in every single arm** (`carrier_hierarchy = −0.0507 [−0.0577, −0.0438]`, `0/40`; all 7 arm means `−0.0507` to `−0.0079`), leaving the linear slow archive `y_arch` (`0.8103`) carrying nearly all composite `R²` (`C1 + C2 = 0.2675 [0.2540, 0.2809] < 0.40`).
2. **Offline margins missed `CP2`, `CP3`, `CP4`, `CP5`, and `HB`:** `carrier_hierarchy` beat the three faster single-carrier baselines (`+0.0515` to `+0.0614`, `38–40/40`, which calibrated slow `a = 0.10` to chase `y_arch`), but edged `single_slow_archive` (`0.2569`) by only `+0.0106 [+0.0008, +0.0204]` (`24/40`, `< +0.03` bar, `CP2` fail), and showed no statistically significant gain over identical-graph activation swap `carrier_inverted` (`+0.0078 [−0.0007, +0.0164]`, `28/40`, `p_adj = 0.2891`, `CP3` fail) or unseparated global control `unseparated_mixed` (`+0.0075 [−0.0009, +0.0158]`, `31/40`, `p_adj = 0.2891`, `CP4` fail). Untuned `C3` (`0.2491 < 0.30`) failed `CP5` against `single_slow_archive` (`+0.0083`) and both structural controls (`+0.0092`, `+0.0099`, CIs spanning `0`).
3. **Online `fixed_kalman` collapse (`CP6` FAIL):** On `O1 + O2`, `carrier_hierarchy` scored `0.1521 [0.1453, 0.1589]` (`< 0.25`) and **lost `0/40` seeds to every single other arm** (`−0.0555` vs `carrier_inverted`, `−0.0494` vs `unseparated_mixed`, `−0.0966` to `−0.1269` vs the 4 single-carrier baselines; `G3` `cont_nlms = 0.0327` vs `single_slow_archive 0.2652`).
4. **Widened grids eliminated edge artifacts on all primary comparators (`G4`):** All `6` non-archive arms landed strictly interior on `G_GRID` (`g_edge = false`), and **all `7` arms landed strictly interior on `Q_ONLINE` (`q_edge = false`)**. Only `single_slow_archive` hit the lower `g_edge = 0.35`, and `carrier_hierarchy` hit lower `mu_edge = 0.05` (in firewalled `G3` NLMS).

Per Section 6 of `PROTOCOL.md`, **this tested parity-broken `4`-module `N = 80` discrete carrier-division spatial ring grid is permanently closed with no retuning.** Patterned Flow remains a testable, unproven hypothesis.

![PF-J25 Parity-Broken Carrier Division Spatial Ring Results](results/pf_j25_carrier_parity_break.png)

---

## 2. Pre-Registered Gates (`CP1–CP7` + `HB`, `n = 40` Paired Seeds `17201–17240`)

| Gate | Description | Result (`mean` and `t_39` 95% CI, wins) | Pre-Registered Bar | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **`CP1`** | `C1 + C2` solving floor & clip guard (`carrier_hierarchy`) | `0.2675 [0.2540, 0.2809]` (`40/40`), `clip = 0.000000` | `≥ 0.40`, `CI LB > 0.35`, `clip ≤ 0.01` | **FAIL** |
| **`CP2`** | `carrier_hierarchy` vs 4 single-carrier baselines (`C1 + C2`) | vs `single_ring1_tanh`: `+0.0614 [+0.0509, +0.0719]` (`40/40`, `C1=+0.0432`, `C2=+0.0796`)<br>vs `single_global_tanh`: `+0.0591 [+0.0483, +0.0698]` (`39/40`, `C1=+0.0403`, `C2=+0.0779`)<br>vs `single_global_linear`: `+0.0515 [+0.0404, +0.0626]` (`38/40`, `C1=+0.0340`, `C2=+0.0690`)<br>vs `single_slow_archive`: **`+0.0106 [+0.0008, +0.0204]` (`24/40`, `C1=+0.0175`, `C2=+0.0037`)** | All 4: `≥ +0.03`, `CI LB > 0`, `C1 > 0`, `C2 > 0` | **FAIL** |
| **`CP3`** | Pure identical-graph `W_hier` activation swap (`vs carrier_inverted`) | **`+0.0078 [−0.0007, +0.0164]`** (`28/40`; `C1=+0.0065`, `C2=+0.0091`) | `≥ +0.02`, `CI LB > 0`, `C1 > 0`, `C2 > 0` | **FAIL** |
| **`CP4`** | Hop-distance separation (`vs unseparated_mixed`) | **`+0.0075 [−0.0009, +0.0158]`** (`31/40`; `C1=+0.0113`, `C2=+0.0036`) | `≥ +0.02`, `CI LB > 0`, `C1 > 0`, `C2 > 0` | **FAIL** |
| **`CP5`** | Untuned generalization (`C3_untuned_stress`) | `hier = 0.2491 [0.2314, 0.2668]`, `clip = 0.000000`<br>vs `carrier_inverted`: `+0.0092 [−0.0019, +0.0203]` (`26/40`)<br>vs `unseparated_mixed`: `+0.0099 [−0.0029, +0.0228]` (`24/40`)<br>vs `single_ring1_tanh`: `+0.0835 [+0.0687, +0.0984]` (`39/40`)<br>vs `single_global_tanh`: `+0.0909 [+0.0770, +0.1048]` (`39/40`)<br>vs `single_global_linear`: `+0.0737 [+0.0595, +0.0880]` (`38/40`)<br>vs `single_slow_archive`: `+0.0083 [−0.0040, +0.0205]` (`23/40`) | `≥ 0.30`, `clip ≤ 0.02`, vs 4 singles `≥ +0.02` & `CI LB > 0`, vs 2 controls `> 0` & `CI LB > 0` | **FAIL** |
| **`CP6`** | Online prequential transfer (`O1 + O2`, `fixed_kalman`) | `hier = 0.1521 [0.1453, 0.1589]` (`40/40`)<br>vs `carrier_inverted`: **`−0.0555 [−0.0601, −0.0510]` (`0/40`)**<br>vs `unseparated_mixed`: **`−0.0494 [−0.0558, −0.0430]` (`0/40`)**<br>vs `single_ring1_tanh`: **`−0.1087 [−0.1144, −0.1030]` (`0/40`)**<br>vs `single_global_tanh`: **`−0.1061 [−0.1121, −0.1002]` (`0/40`)**<br>vs `single_global_linear`: **`−0.0966 [−0.1023, −0.0909]` (`0/40`)**<br>vs `single_slow_archive`: **`−0.1269 [−0.1329, −0.1208]` (`0/40`)** | `≥ 0.25`, `CI LB > 0.20`, vs 4 singles `≥ +0.02` & `CI LB > 0`, vs 2 controls `≥ −0.01` & `CI LB > −0.01` | **FAIL** |
| **`CP7`** | Parity-safe all-component guard (`C1 + C2`, `carrier_hierarchy`) | **`loc = +0.0425 [+0.0332, +0.0519]` (FAIL)**<br>**`dist = −0.0507 [−0.0577, −0.0438]` (FAIL)**<br>`arch = +0.8103 [+0.7924, +0.8282]` (PASS) | All 3: `mean ≥ 0.15` and `CI LB > 0.10` | **FAIL** |
| **`HB`** | Holm-Bonferroni (`5` directional `p_dir`, `α = 0.05`) | `p_adj(CP2) = 0.1760`, `p_adj(CP3) = 0.2891`, `p_adj(CP4) = 0.2891`, `p_adj(CP5) = 0.3605`, `p_adj(CP6) = 1.0` | All 5 `p_adj < 0.05` | **FAIL** |

- **Leave-one-seed-out stability (`src/analyze.py`, exact `df = 38` Student-`t`):** **`0` flips** across all `40` `n = 39` subsets and **all `8` gates (`CP1–CP7` and `HB`)**.

---

## 3. Seven-Arm Test Summary & Calibration Telemetry (`G4`)

| Arm | `C1 + C2` Offline `R²` | `C3` Untuned `R²` | `O1 + O2` `fixed_kalman` | `O1 + O2` `cont_nlms` (`G3`) | `op*` | `g*` (`g_edge`) | `q*` (`q_edge`) | `mu*` (`mu_edge`) | Test Clip `C1+C2` / `C3` |
| :--- | :---: | :---: | :---: | :---: | :--- | :---: | :---: | :---: | :---: |
| **`carrier_hierarchy`** | **`0.2675`** | **`0.2491`** | `0.1521` | `0.0327` | `(ws=0.5, a_f=1.0, a_a=0.02)` | `0.98` (`false`) | `1e-4` (`false`) | `0.05` (`true`) | `0.000000` / `0.000000` |
| **`carrier_inverted`** | `0.2597` | `0.2399` | `0.2076` | `0.0962` | `(ws=0.5, a_f=0.5, a_a=0.02)` | `0.85` (`false`) | `1e-3` (`false`) | `0.10` (`false`) | `0.000000` / `0.000000` |
| **`unseparated_mixed`** | `0.2600` | `0.2392` | `0.2015` | `0.0844` | `(ws=0.5, a_f=0.5, a_a=0.02)` | `0.98` (`false`) | `1e-3` (`false`) | `0.10` (`false`) | `0.000000` / `0.000000` |
| **`single_ring1_tanh`** | `0.2061` | `0.1656` | `0.2608` | `0.2272` | `(ws=0.25, a=0.10)` | `1.15` (`false`) | `1e-2` (`false`) | `0.10` (`false`) | `0.000000` / `0.000000` |
| **`single_global_tanh`** | `0.2084` | `0.1582` | `0.2582` | `0.2231` | `(ws=0.25, a=0.10)` | `0.98` (`false`) | `1e-2` (`false`) | `0.10` (`false`) | `0.000000` / `0.000000` |
| **`single_global_linear`** | `0.2160` | `0.1754` | `0.2487` | `0.2083` | `(ws=1.0, a=0.10)` | `0.60` (`false`) | `1e-3` (`false`) | `0.10` (`false`) | `0.000009` / `0.000011` |
| **`single_slow_archive`** | `0.2569` | `0.2409` | **`0.2790`** | **`0.2652`** | `(ws=0.5, a_a=0.01)` | `0.35` (`true`) | `1e-2` (`false`) | `0.10` (`false`) | `0.000000` / `0.000000` |

*(Feasible Part A calibration points: `carrier_hierarchy = 72/72`, `carrier_inverted = 60/72`, `unseparated_mixed = 60/72`, `single_ring1_tanh = 72/72`, `single_global_tanh = 72/72`, `single_global_linear = 48/72`, `single_slow_archive = 54/72`.)*

---

## 4. Firewalled Diagnostics Only (`G1–G3` — Cannot Rescue Failed Primary)

### `G1`: Component-Wise Decomposition (`C1 + C2`, Mean `R²` across `40` Seeds)

| Arm | `y_loc` (`d = 0` even) | `y_dist` (`d = 2` even) | `y_arch` (slow linear) |
| :--- | :---: | :---: | :---: |
| **`carrier_hierarchy`** | **`+0.0425`** (`[+0.0332, +0.0519]`, `37/40`) | `−0.0507` (`[−0.0577, −0.0438]`, `0/40`) | `+0.8103` (`40/40`) |
| **`carrier_inverted`** | `−0.0032` (`[−0.0100, +0.0035]`, `16/40`) | `−0.0324` (`[−0.0385, −0.0264]`, `4/40`) | **`+0.8194`** (`40/40`) |
| **`unseparated_mixed`** | `+0.0009` (`[−0.0068, +0.0087]`, `19/40`) | `−0.0308` (`[−0.0371, −0.0246]`, `2/40`) | `+0.8103` (`40/40`) |
| **`single_ring1_tanh`** | `−0.0143` (`[−0.0171, −0.0115]`, `2/40`) | `−0.0189` (`[−0.0219, −0.0159]`, `1/40`) | `+0.6630` (`40/40`) |
| **`single_global_tanh`** | `−0.0165` (`[−0.0190, −0.0139]`, `1/40`) | `−0.0167` (`[−0.0195, −0.0138]`, `1/40`) | `+0.6667` (`40/40`) |
| **`single_global_linear`** | `−0.0256` (`[−0.0287, −0.0224]`, `0/40`) | `−0.0252` (`[−0.0297, −0.0207]`, `0/40`) | `+0.7199` (`40/40`) |
| **`single_slow_archive`** | `−0.0090` (`[−0.0111, −0.0069]`, `2/40`) | `−0.0079` (`[−0.0103, −0.0055]`, `1/40`) | `+0.7973` (`40/40`) |

### `G2`: Offline Ridge & Feature-Scale Sensitivity (`C1 + C2`, Mean `R²` across `40` Seeds)

| Arm | `lam = 0.01` | `lam = 0.1` | `lam = 1.0` (Primary) | `lam = 10.0` | `zscore + lam = 1.0` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`carrier_hierarchy`** | `0.2284` | **`0.2574`** | **`0.2675`** | `0.2153` | `0.2041` |
| **`carrier_inverted`** | **`0.2286`** | `0.2534` | `0.2597` | `0.2202` | `0.2069` |
| **`unseparated_mixed`** | `0.1999` | `0.2439` | `0.2600` | **`0.2215`** | `0.1843` |
| **`single_ring1_tanh`** | `0.1747` | `0.2011` | `0.2061` | `0.1723` | `0.1465` |
| **`single_global_tanh`** | `0.1801` | `0.2040` | `0.2084` | `0.1748` | `0.1437` |
| **`single_global_linear`** | `0.2064` | `0.2140` | `0.2160` | `0.2124` | **`0.2072`** |
| **`single_slow_archive`** | `0.2212` | `0.2414` | `0.2569` | `0.2091` | `0.1725` |

- `lam = 1.0` was the peak offline regularization across all `7` arms; z-scoring features degraded every arm.

### `G3`: Online `cont_nlms` Pareto & Descriptive Graph Edge-Distance Summary

- `cont_nlms` trailed `fixed_kalman` in all `7` arms (`0/40` wins in Arms 1–6; `1/40` in `single_slow_archive`), with `carrier_hierarchy` dropping to `0.0327` (`−0.1194` vs its `fixed_kalman` `0.1521`).
- Descriptive graph edge distances (40-seed means, exact by construction on `W_hier` and `W_ring1`): `mean_edge_dist = 0.2500` (`carrier_hierarchy`, `carrier_inverted`, `single_ring1_tanh`) vs `1.0107` (`W_global` arms); `nl_edge_dist_sum = 0.0` (Arms 1, 6, 7), `160.0` (Arms 2, 4), `324.1` (Arm 3), `646.9` (Arm 5).

---

## 5. Seed-`17101` Invariants & Dove Non-Blocking Pre-Code Notes (`5b1e32b`)

All seed-`17101` structural checks passed cleanly before calibration (`results/run_info.json`): `nnz(W) = 640`, exact `k_in = 8`, `diag(W) = 0`, `rho(W) = 1.0` on `W_global`, `W_hier`, `W_ring1`; exact `mean_edge_dist = 0.25` on `W_hier`/`W_ring1`; exact per-arm `nl_edge_dist_sum` (Arm 1 `= 0.0`, Arm 2 `= 160.0`, Arm 4 `= 160.0`, Arms 6–7 `= 0.0`); exact `ddof = 0` unit variance on each standardized target component (`z(y_loc)`, `z(y_dist)`, `z(y_arch)`).

Dove's 6 substantive non-blocking pre-code notes on `5b1e32b` (recorded without altering frozen `PROTOCOL.md`, logged in `results/run_info.json`):
1. `PROTOCOL.md:7` cited PF-J24 `F1` as "proven to break parity cleanly"; more accurately, PF-J24 `F1` was supporting evidence from a different task (PF-J24 itself failed `EN6` at `nl_cross = 0.1924`).
2. Arms 6 and 7 (`single_global_linear`, `single_slow_archive`) use zero-bias piecewise-linear `clip` units and remain strictly odd on `[-10, 10]`; they cannot fit even-parity components (`CP2` also required beating parity-broken `tanh` Arms 4 and 5).
3. `CP7` (`0.15 / 0.10`) is lower than PF-J24's `EN6` (`0.20 / 0.15`), still far above PF-J21's collapse (`≤ −0.0069`) — and `carrier_hierarchy` failed `CP7` decisively regardless.
4. `CP1` (`0.40 / 0.35`) and `CP6` (`0.25 / 0.20`) are stricter than PF-J21's `CS1` (`0.35 / 0.30`) and `CS6` (`0.20 / 0.15`).
5. Grid-edge flags (`g_edge`, `q_edge`, `mu_edge`) are reported for all 7 arms in Section 3 (`G4`).
6. Non-reopening covers the full prior series PF-J14 through PF-J24 (including PF-J15 and PF-J16, as stated at `PROTOCOL.md:118`).
7. Pre-code Note 7 (`N1`, cosmetic): frozen `PROTOCOL.md:3` still states the pre-push status line and is left byte-identical by governance rule. Results-audit Note `N2`: exact MAC (`1,120` substrate / `14,160` `fixed_kalman` / `1,440` `cont_nlms`) and memory (`960` substrate floats) matching hold identically by construction across all 7 arms (`PROTOCOL.md` Section 2) rather than being emitted as separate numeric fields in `results/run_info.json`.

---

## 6. Reproducibility & Artifacts

```bash
python3 pf-j25-carrier-parity-break/src/pf_j25.py
python3 pf-j25-carrier-parity-break/src/analyze.py
```

- `PROTOCOL.md` — frozen pre-registered protocol (`5b1e32b`, blob `07c0f81df575db48f0a1d4585ce1c927e857deb3`).
- `src/pf_j25.py` — full simulation, seed-`17101` invariant verification, calibration (`17101–17110`), and single confirmatory sweep (`17201–17240`).
- `src/analyze.py` — exact closed-form `df = 39` / `df = 38` Student-`t` statistics, `CP1–CP7` + `HB`, full 8-gate LOSO, `G1–G4`, and 4-panel figure.
- `results/calibration.json`, `results/run_info.json`, `results/offline_trials.csv` (`840` rows), `results/online_trials.csv` (`1,120` rows), `results/g1_component_trials.csv` (`2,520` rows), `results/g2_ridge_sensitivity_trials.csv` (`2,800` rows), `results/summary.json`, `results/pf_j25_carrier_parity_break.png`.
