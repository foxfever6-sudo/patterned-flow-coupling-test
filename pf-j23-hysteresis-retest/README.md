# PF-J23: Coupling-Transition Hysteresis Retest (Dense Non-Aliased Grid, Low-Drive Positive Control & `O(1)` Same-Basin Null)

- **Pre-registered Verdict:** **`PRIMARY FAILED (1/7 passed; HY0 VALID, tanh_asym 0/6) — KILL-SWITCH EXECUTED`**
  - **Mandatory assay validity gate `HY0` (`sigmoid_pos_sym` positive control): DECISIVE PASS (`40/40` seeds, `0` LOSO flips)** — `S_norm = +0.08480 [+0.07800, +0.09159]`, `E_norm = +0.08437 [+0.07784, +0.09090]`, `E_traj = +0.08515 [+0.07848, +0.09182]` (all `~1.7×` above the `+0.05` bar, `p < 1e-15`), with **`94.7%` dwell persistence** (`0.9474 >= 0.60`) across `L_dwell = 50 -> 1000` and `D_null_init = 0.00051`.
  - **Primary `tanh_asym` conjunction (`HY1–HY5` + `HB`): DECISIVE `0/6` FAIL (`0` LOSO flips, every Holm-Bonferroni `p_adj = 1.0`) → permanent kill-switch executed (`kill_switch_executed: true`, no retuning).**
  - **Scoped conclusion (`R1`):** **No persistent coupling-transition hysteresis was detected in canonical `tanh_asym` within this tested `N = 80`, `win_scale = 0.05`, `a = 0.50`, `K = 19` (`[0.20 .. 3.00]`) grid.** This closes the tested grid permanently with no retuning (without claiming strict mathematical reversibility outside this grid or below these effect bars).
- **Frozen protocol provenance & governance:** Initial standalone protocol `b2a3c3d` (Dove NO-GO on `B1` data-informed disclosure + `R1`, `R3`) → standalone amended protocol **`f37282e`** (`f37282e38ab400cf5eeee78417186c71c7e63ef4`, `PROTOCOL.md` blob `d248fe197aaac2b9e032cb0b9c645157f944e8ed`, **Dove pre-code GO at 2026-12-29 20:55:26 PST → Jessica explicit yes at 20:55:53 PST / 23:55:53 EST → code/run at 20:57–21:01 PST**) → results commit **`4d2cf52`** (**Dove results audit CONFIRMED**, zero blockers; non-blocking comment note: `src/analyze.py:479` comment cites `PROTOCOL.md` lines `190 & 218` instead of `192 & 219`). Zero protocol drift (`0` lines diff from `f37282e`); `results/run_info.json` logs `"deviations": []`.
- **Data-informed design disclosure (`B1`):** `win_scale = 0.05` (uniform across all 4 arms) was informed by PF-J22's firewalled `D2` diagnostic on PF-J22's separate seeds `14201–14240` (`sigmoid_pos_sym +0.12030`, `tanh_asym +0.00259`). PF-J23 tested this prospectively on strictly fresh disjoint seeds **`15101`** (invariants) and **`15201–15240`** (`n = 40` confirmatory test seeds, `STREAM_BASE = 1710000`, `0` hyperparameter calibration evals, wall time `190.96s` across `4` workers) without pooling with, reinterpreting, or rescuing PF-J22 (`5f302b7`, which remains `ASSAY INVALID / INCONCLUSIVE`).
- **Strictly does NOT reopen closed studies:** PF-J14 (`3×` decoupled Kalman / `25:1` asymmetric EWMA), PF-J17, PF-J18, PF-J19, PF-J20, PF-J21, and PF-J22 remain untouched and closed.

![PF-J23 Hysteresis Retest Summary](results/pf_j23_hysteresis.png)

---

## 1. Mandatory Validity Gate (`HY0`) & Primary Conjunction (`HY1–HY5` + `HB`)

Computed over `n = 40` fresh paired seeds `15201–15240` with exact `1/2` benchmark weighting (`0.5 * H_lin + 0.5 * H_nl`), exact closed-form `df = 39` Student-`t` two-sided p-values (`t_crit = 2.0226909200367604`), and directional `p_dir = 1.0` whenever `mean <= 0.0`.

| Gate | Scope & Metric | Result (`n = 40`, `t_39` 95% CI, wins) | Per-Bench Means (`H_lin` / `H_nl`) | Bar | `p_adj` (Holm) | Verdict |
| :--- | :--- | :--- | :---: | :--- | :---: | :---: |
| **`HY0`** | `sigmoid_pos_sym` validity (`L = 1000`) | `S_norm = +0.08480 [+0.07800, +0.09159]` (`40/40`); `E_norm = +0.08437 [+0.07784, +0.09090]` (`40/40`); `E_traj = +0.08515 [+0.07848, +0.09182]` (`40/40`); persist **`0.9474`** (`E_norm(50) = +0.08905`) | `p < 1e-15` | `S_norm, E_norm, E_traj >= +0.05` (`CI_LB > 0`) & persist `>= 0.60` | *(validity gate)* | **PASS** |
| **`HY1`** | `tanh_asym` `E_norm(L=1000)` | `+0.00046 [-0.00078, +0.00171]` (`16/40`) | `+0.00115` / `-0.00023` | `>= +0.015`, `CI_LB > 0`, both `> 0` | `1.0` | **FAIL** |
| **`HY2`** | `tanh_asym` `E_traj(L=1000)` | `-0.14622 [-0.22023, -0.07221]` (`14/40`) | `-0.12550` / `-0.16694` | `>= +0.020`, `CI_LB > 0`, both `> 0` | `1.0` | **FAIL** |
| **`HY3`** | `tanh_asym` `E_R2(L=1000)` | `+0.13570 [-0.28475, +0.55614]` (`15/40`) | `-0.02911` / `+0.30050` | `>= +0.015`, `CI_LB > 0`, both `> 0` | `1.0` | **FAIL** |
| **`HY4`** | `tanh_asym` `P_persist = E_norm(1000) - 0.50*E_norm(50)` | `E_norm(50) = +0.00028 [-0.00067, +0.00122]` (`24/40`); `P_persist = +0.00032 [-0.00071, +0.00136]` (`14/40`) | — | `E_norm(50) >= +0.015` & `P_persist > 0`, `CI_LB > 0` | `1.0` | **FAIL** |
| **`HY5`** | `tanh_asym` `S_norm(L=1000)` | `+0.00025 [-0.00155, +0.00206]` (`23/40`) | `-0.00008` / `+0.00058` | `>= +0.015`, `CI_LB > 0`, both `> 0` | `1.0` | **FAIL** |
| **`HB`** | Holm-Bonferroni (`HY1–HY5`) | All `5` `p_adj = 1.0` | — | all `5` `p_adj < 0.05` | — | **FAIL** |

- **Leave-one-seed-out stability:** **`0` flips** across all `40` single-seed drops for `HY0` and `HY1–HY5`.

---

## 2. Key Physics Findings & Firewalled Diagnostics (`D1–D4` — Cannot Rescue Failed Primary)

1. **Positive-control first-order bistable loop cleanly resolved across `5` plateaus (`sigmoid_pos_sym`):**
   - With `K = 19` dense sampling and `win_scale = 0.05`, `sigmoid_pos_sym` opens a textbook first-order loop at `L = 1000`:
     - `g = 1.45`: `M_UP = 0.0682`, `M_DOWN = 0.0682` (`+0.0000`)
     - `g = 1.55`: `M_UP = 0.0712`, `M_DOWN = 0.3819` (`+0.3107`, `D_traj = 0.3150`, `D_null = 0.0000`)
     - `g = 1.65`: `M_UP = 0.0751`, `M_DOWN = 0.6875` (`+0.6124`, `D_traj = 0.6166`, `D_null = 0.0000`)
     - `g = 1.75`: `M_UP = 0.0803`, `M_DOWN = 0.7571` (`+0.6768`, `D_traj = 0.6801`, `D_null = 0.0000`)
     - `g = 1.85`: `M_UP = 0.1482`, `M_DOWN = 0.8015` (`+0.6533`, `D_traj = 0.6562`, `D_null = 0.0000`)
     - `g = 1.95`: `M_UP = 0.7362`, `M_DOWN = 0.8331` (`+0.0969`, `D_traj = 0.1027`, `D_null = 0.0096`)
     - `g = 2.10`: `M_UP = 0.8671`, `M_DOWN = 0.8671` (`+0.0000`)
   - Both `STATIC_A` and `STATIC_B` remained locked in the low basin (`mean D_null_init = 0.00051`, `A_norm_null = 0.00043`), yielding `S_norm = +0.08480`, `E_norm = +0.08437`, `E_traj = +0.08515` (`40/40` seeds), `E_R2 = +0.09724`, and `94.7%` dwell persistence.
2. **Canonical `tanh_asym` shows zero detected persistent hysteresis across the entire `[0.20 .. 3.00]` sweep:**
   - **Sub-critical (`0.20..0.75`) and edge-of-stability (`0.90..1.05`):** `M_UP` and `M_DOWN` match to `4` decimals (`<= 0.0002`); in `D3`, raw edge-band `|Delta_norm|` decays `0.00166 (L=50) -> 0.00056 (L=200) -> 0.00032 (L=1000)` (`ratio = 0.191`, transient critical slowing down), while `excess_norm = -0.00004`.
   - **Super-critical (`1.15..3.00`) & effect of the `O(1)` same-basin pre-washout null `(STATIC_A, STATIC_B)`:** Replacing PF-J22's under-decorrelated `1e-6` twin with the `O(1)` same-basin pre-washout null raised `mean D_null_init` on `tanh_asym` to `0.42177` (matching the super-critical attractor scale) and drove **`E_traj = -0.14622 [-0.22023, -0.07221]`** (strictly negative: `UP` and `DOWN` stayed *closer* on average than two independent same-basin initializations, confirming PF-J22's positive raw `E_traj` was weak-chaos / `±h` phase-twin under-decorrelation rather than hysteresis). `HY1`, `HY3`, `HY4`, `HY5`, and `HB` all failed with `p_adj = 1.0`.
3. **Other substrates (`linear_ssm`, `tanh_sym`) & `D2` / `D4`:**
   - **`tanh_sym`:** No persistent hysteresis anywhere (`E_norm = -0.00314`, `S_norm = +0.00009`, `E_traj = -0.48139`, `E_R2 = -0.04378`; edge-band raw `|Delta_norm|` decays `0.00356 -> 0.00124 -> 0.00036`, `ratio = 0.101`).
   - **`linear_ssm`:** Neutral integration right at `g = 1.00` creates a decaying transient amplitude spike (`Delta_norm = +0.752` at `g = 1.00` at `L = 1000`; `E_norm` decays monotonically `+0.04204 -> +0.03874 -> +0.02062` across `L = 50 -> 200 -> 1000`), while hard-clipped super-critical saturation yields `E_traj = -1.35522` against the `O(1)` null.
   - **`D2` sensitivity (`H_lin`, `L = 1000`):** `tanh_asym` stays near zero across all 3 sensitivity configs (`a=1.0, ws=0.05`: `E_norm = -0.00001, S_norm = +0.00006`; `a=0.5, ws=0.10`: `+0.00056 / -0.00016`; `a=0.5, ws=0.20`: `-0.00061 / -0.00059`), while `sigmoid_pos_sym` passes `+0.05` at both `a=1.0, ws=0.05` (`+0.08180`) and `a=0.5, ws=0.10` (`+0.06206`) and drops to `+0.01540` at `ws=0.20` (reproducing PF-J22's fold-smearing mechanism on fresh seeds!).
   - **`D4` online `fixed_kalman` (`q = 1e-3`, unscaled relative to `lam = 0.05` per `R3` note, `H_lin`, `L = 200`):** Continuous `(w, P)` readout carryover again creates a `DOWN > UP` prequential `R²` loop across every arm (`tanh_sym`: Ridge `A = 0.0003, S = +0.0001` vs `Kal600 A = 0.0467, S = +0.0467`; `tanh_asym`: Ridge `S = -0.0319` vs `Kal600 A = 0.0528, S = +0.0393`), demonstrating readout-weight path dependence even on zero-hysteresis substrates.

### All-Arm `D1` Loop Summary (`n = 40` Seeds, `0.5 * H_lin + 0.5 * H_nl`)

| Arm | `L_dwell` | `A_norm` | `A_norm_null` | `E_norm` | `S_norm` | `E_traj` | `E_R2` | Mean `D_null_init` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `tanh_asym` | `50` | `0.00332` | `0.00304` | `+0.00028` | `+0.00089` | `-0.13400` | `+0.11750` | `0.44971` |
| `tanh_asym` | `200` | `0.00235` | `0.00262` | `-0.00026` | `+0.00018` | `-0.12428` | `-0.03201` | `0.44704` |
| `tanh_asym` | `1000` | `0.00310` | `0.00264` | `+0.00046` | `+0.00025` | `-0.14622` | `+0.13570` | `0.42177` |
| `linear_ssm` | `50` | `0.08832` | `0.04629` | `+0.04204` | `+0.05428` | `-1.19589` | `+4.04792` | `5.72902` |
| `linear_ssm` | `200` | `0.07391` | `0.03517` | `+0.03874` | `+0.03393` | `-1.14759` | `-3.64732` | `5.72749` |
| `linear_ssm` | `1000` | `0.05404` | `0.03341` | `+0.02062` | `+0.01955` | `-1.35522` | `+6.10223` | `5.66338` |
| `tanh_sym` | `50` | `0.00055` | `0.00332` | `-0.00277` | `+0.00053` | `-0.47987` | `-0.06215` | `0.42856` |
| `tanh_sym` | `200` | `0.00024` | `0.00327` | `-0.00303` | `+0.00023` | `-0.48075` | `-0.04428` | `0.42659` |
| `tanh_sym` | `1000` | `0.00010` | `0.00324` | `-0.00314` | `+0.00009` | `-0.48139` | `-0.04378` | `0.42512` |
| `sigmoid_pos_sym` | `50` | `0.09052` | `0.00147` | `+0.08905` | `+0.09052` | `+0.09254` | `+0.15198` | `0.00296` |
| `sigmoid_pos_sym` | `200` | `0.08878` | `0.00120` | `+0.08759` | `+0.08878` | `+0.08919` | `+0.14616` | `0.00194` |
| `sigmoid_pos_sym` | `1000` | `0.08480` | `0.00043` | `+0.08437` | `+0.08480` | `+0.08515` | `+0.09724` | `0.00051` |

---

## 3. Reproduction & Artifacts

```bash
python3 pf-j23-hysteresis-retest/src/pf_j23.py
python3 pf-j23-hysteresis-retest/src/analyze.py
```

- [`PROTOCOL.md`](PROTOCOL.md) (frozen at `f37282e`, blob `d248fe197aaac2b9e032cb0b9c645157f944e8ed`, zero drift)
- [`src/pf_j23.py`](src/pf_j23.py), [`src/analyze.py`](src/analyze.py)
- [`results/run_info.json`](results/run_info.json), [`results/summary.json`](results/summary.json)
- [`results/plateau_trials.csv`](results/plateau_trials.csv) (`18,240` rows), [`results/loop_trials.csv`](results/loop_trials.csv) (`960` rows), [`results/d2_sensitivity_trials.csv`](results/d2_sensitivity_trials.csv) (`960` rows), [`results/d4_online_readout_trials.csv`](results/d4_online_readout_trials.csv) (`3,040` rows)
- [`results/pf_j23_hysteresis.png`](results/pf_j23_hysteresis.png)

*Patterned Flow remains a serious, testable question with stated falsifiers and an honest map/territory limit — never proven.*
