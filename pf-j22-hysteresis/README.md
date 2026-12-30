# PF-J22: Coupling-Transition Hysteresis (Up-Sweep vs Down-Sweep Across the Edge of Stability)

- **Pre-registered Verdict:** **`ASSAY INVALID (HY0 FAILED)`** — Mandatory positive-control validity gate `HY0` on `sigmoid_pos_sym` failed (`S_norm = +0.02448`, `E_norm = +0.02448`, `E_traj = +0.02576` — all `< +0.05` bar despite `p <= 4.43e-11`, `36/40` seeds, `69.4%` persistence). Per `PROTOCOL.md:190` and `217`, **neither persistent coupling hysteresis nor reversibility is claimed as a primary PF-J22 verdict**, and no retuning is permitted without a fresh standalone protocol and fresh disjoint seeds (`>= 15101`).
- **Frozen protocol provenance:** Initial standalone protocol `6701eb1` (Dove NO-GO on `B1–B2` + `R1–R5`) → standalone amended protocol **`9bac259`** (`9bac2592b16b94fb80995e67cc6f97c5455e7853`, `PROTOCOL.md` blob `c320ff915bbea5dee3cee62b1936d36ed36fabf9`, **Dove pre-code GO + Jessica explicit yes**). Zero protocol drift (`0` lines diff from `9bac259`); `results/run_info.json` logs `"deviations": []`.
- **Seed & stream firewall:** Invariant verification seed `14101` (`nnz = 640`, `diag = 0.0`, `rho = 1.0`, `W_sym == W_sym^T`, `W_pos_sym >= 0`, `lambda_max(W_pos_sym) = 1.0`, `H_nl` exact odd-parity error `0.00e+00`) + single confirmatory sweep across `n = 40` fresh paired seeds **`14201–14240`**, `STREAM_BASE = 1610000`, `0` hyperparameter calibration evaluations, wall time `167.77s` (`4` workers). Note (Dove non-blocking observation at `9bac259`): at `L_dwell = 50` and `200`, `STATIC` / `STATIC_PERT` still use the full `1,000`-step shared `u_dwell[k]` washout while `UP` and `DOWN` use the matching final `50`/`200` steps; all primary `L = 1000` gates share bit-for-bit identical `1,620`-step input sequences across all four branches.
- **Strictly does NOT reopen closed studies:** PF-J14 (`3×` decoupled Kalman / `25:1` asymmetric EWMA), PF-J17, PF-J18, PF-J19, PF-J20, and PF-J21 remain closed.

![PF-J22 Hysteresis Summary](results/pf_j22_hysteresis.png)

---

## 1. Mandatory Positive-Control Validity Gate (`HY0`) & Primary Gates (`HY1–HY5` + `HB`)

All metrics below are computed over the `n = 40` paired test seeds `14201–14240` using exact equal `1/2` weighting (`0.5 * H_lin + 0.5 * H_nl`), exact closed-form `df = 39` Student-`t` two-sided p-values (`t_crit = 2.0226909200367604`), and directional `p_dir = 1.0` whenever `mean <= 0.0`.

| Gate | Scope & Metric | Result (`n = 40`, `t_39` 95% CI, wins) | Per-Bench Means (`H_lin` / `H_nl`) | Bar | `p_adj` (Holm) | Verdict |
| :--- | :--- | :--- | :---: | :--- | :---: | :---: |
| **`HY0`** | `sigmoid_pos_sym` validity (`L = 1000`) | `S_norm = +0.02448 [+0.01899, +0.02998]` (`36/40`); `E_norm = +0.02448`; `E_traj = +0.02576 [+0.02002, +0.03151]` (`36/40`); persist `0.694` (`E_norm(50) = +0.03530`) | `p <= 4.43e-11` | `S_norm, E_norm, E_traj >= +0.05` (`CI_LB > 0`) & persist `>= 0.60` | *(validity gate)* | **FAIL** |
| **`HY1`** | `tanh_asym` `E_norm(L=1000)` | `+0.00055 [+0.00019, +0.00091]` (`30/40`) | `+0.00066` / `+0.00045` | `>= +0.015`, `CI_LB > 0`, both `> 0` | `0.01459` | **FAIL** |
| **`HY2`** | `tanh_asym` `E_traj(L=1000)` | `+0.11485 [+0.07717, +0.15252]` (`37/40`) | `+0.12178` / `+0.10791` | `>= +0.020`, `CI_LB > 0`, both `> 0` | `1.525e-06` | **PASS*** |
| **`HY3`** | `tanh_asym` `E_R2(L=1000)` | `+0.06969 [+0.00731, +0.13207]` (`31/40`) | `+0.06007` / `+0.07931` | `>= +0.015`, `CI_LB > 0`, both `> 0` | `0.08851` | **PASS*** |
| **`HY4`** | `tanh_asym` `P_persist = E_norm(1000) - 0.50*E_norm(50)` | `E_norm(50) = +0.00118 [+0.00075, +0.00162]` (`35/40`); `P_persist = -0.00004 [-0.00039, +0.00031]` (`17/40`, ratio `0.466`) | — | `E_norm(50) >= +0.015` & `P_persist > 0`, `CI_LB > 0` | `1.0` | **FAIL** |
| **`HY5`** | `tanh_asym` `S_norm(L=1000)` | `+0.00021 [-0.00014, +0.00056]` (`23/40`) | `+0.00013` / `+0.00029` | `>= +0.015`, `CI_LB > 0`, both `> 0` | `0.4772` | **FAIL** |
| **`HB`** | Holm-Bonferroni (`HY1–HY5`) | `HY3 p_adj = 0.08851`, `HY5 p_adj = 0.4772`, `HY4 p_adj = 1.0` | — | all `5` `p_adj < 0.05` | — | **FAIL** |

*\*Leave-one-seed-out stability check: `1` gate flip across `40` drops — dropping seed `14222` flips `HY3` from PASS to FAIL; `HY0`, `HY1`, `HY2`, `HY4`, and `HY5` never flip. Moreover, `HY2` and `HY3` on `tanh_asym` occur exclusively in the super-critical band (`g >= 1.15`) where `D_chaos_init` confirms `STATIC_PERT` had not yet decorrelated (see Section 2).*

---

## 2. Diagnostic Diagnosis of `HY0` Failure & `tanh_asym` Dynamics (Firewalled `D1–D4` — Cannot Rescue)

1. **Why `HY0` failed (`sigmoid_pos_sym` fold-smearing at `win_scale = 0.20`):**
   - At `L = 1000`, `sigmoid_pos_sym` exhibited a clear, statistically decisive (`t = 9.02`, `p = 4.43e-11`, `36/40` seeds, `69.4%` persistent vs `L = 50`, `D_chaos_init = 0.00000`) first-order hysteresis loop at **`g = 1.60`**: `M_UP = 0.3598` vs `M_DOWN = 0.6091` (`Delta_norm = +0.2493`, `D_traj = 0.2623`, `R2_UP = 0.2776` vs `R2_DOWN = 0.3180`).
   - However, exactly as disclosed under `R5` (`PROTOCOL.md:66`), random graph degree heterogeneity plus `win_scale = 0.20` stochastic input drive nucleated the upper jump before `g = 1.90` (`M_UP = M_DOWN = 0.8002` at `g = 1.90`), leaving only **one** grid plateau (`g = 1.60`, trapezoidal weight `0.0982` over the `2.80` span) inside the bistable window: `0.2493 × 0.0982 = +0.02448 < +0.05`.
   - Firewalled **`D2`** directly confirms this mechanism on `H_lin` (`L = 1000`):
     - At weak drive **`(a = 0.50, win_scale = 0.05)`**, `sigmoid_pos_sym` reaches **`E_norm = +0.12030`, `S_norm = +0.12030`, `E_traj = +0.12185` (`93.5%` persistent vs `L = 50 = +0.12866`)** — `2.4×` above `HY0`'s `+0.05` bar!
     - At strong drive **`(a = 0.50, win_scale = 0.50)`**, stochastic fluctuations wash out the barrier completely (`E_norm = +0.00000`).
     - At synchronous **`(a = 1.00, win_scale = 0.20)`**, `sigmoid_pos_sym` drops further to `E_norm = +0.00781` at `L = 1000`.
2. **What `D1`, `D2`, and `D3` show about `tanh_asym` (diagnostic only; no primary claim under invalid `HY0`):**
   - **Sub-critical (`0.20..0.75`) and edge-of-stability (`0.90..1.05`) bands:** `tanh_asym` shows **zero persistent loop** (`M_UP == M_DOWN` to `4` decimals, `D_traj = 0.0000` at `L = 1000`). In `D3`, edge-band `excess_norm` decays `+0.00006 (L=50) -> +0.00000 (L=200) -> +0.00000 (L=1000)` and `excess_traj` decays `+0.00105 -> +0.00010 -> +0.00000` (`ratio_1000 = 0.000`). Even at `win_scale = 0.05` (`D2`), where `sigmoid_pos_sym` reaches `+0.12030`, `tanh_asym` has `E_norm = +0.00259` and `S_norm = +0.00061`.
   - **Super-critical band (`1.15..3.00`) & Dove's `B2` weak-chaos decorrelation check (`D_chaos_init`):** `tanh_asym` macroscopic activity remains practically identical (`|Delta_norm| <= 0.0011` everywhere), yet `D_traj` exceeds `D_chaos` (`HY2 = +0.11485`, `HY3 = +0.06969`). `D_chaos_init` directly exposes why: after `1,000` washout steps from a `1e-6` perturbation, `STATIC_PERT` had still not decorrelated at `g = 1.15` (`D_chaos_init = 0.0000`), `1.35` (`0.0000`), `1.60` (`0.0130`), or `1.90` (`0.1212` vs `D_traj = 0.4421`) — matching Dove's `B2` weak-chaos (`lambda < ~0.014 / step`) and same-norm `±h`/phase-twin divergence regime.
3. **`D1` & `D3` on `linear_ssm` and `tanh_sym`:**
   - **`linear_ssm`:** At `g = 1.00`, neutral integration (`rho = 1.0`, `clip_frac = 0.0000`) creates transient amplitude lag (`M_UP = 0.3382` vs `M_DOWN = 0.4575`, `Delta_norm = +0.1193` at `L = 1000`, decaying monotonically `E_norm: +0.03777 -> +0.02543 -> +0.01308` across `L = 50 -> 200 -> 1000`). For `g >= 1.05`, `linear_ssm` enters hard-clipped piecewise-linear saturation (`clip_frac_up = 0.0109` at `1.05` up to `0.6679` at `3.00`), producing opposite-sign/chaotic trajectory divergence (`E_traj = +1.97660`) and chaotic ridge blowups (`R2_DOWN = -31.40` at `g = 2.30`, driving `E_R2 = +7.31579`).
   - **`tanh_sym`:** Virtually zero loop across every plateau `g = 0.20..3.00` (`E_norm = +0.00003`, `S_norm = +0.00003`, `E_traj = +0.00085`, `E_R2 = +0.00008`, `D_chaos_init = 0.00000`).
4. **`D4` (Online `fixed_kalman` Readout-Coupled Loop Separation on `H_lin`, `L = 200`):**
   - Carrying `(w, P)` across the `UP -> DOWN` loop under locked `1×` `fixed_kalman` (`q = 1e-3`) creates a systematic positive `DOWN > UP` prequential `R²` loop even on zero-hysteresis substrates (`tanh_sym`: memoryless Ridge `A = 0.0003, S = +0.0002` vs `Kal600 A = 0.0305, S = +0.0303`, `UP = 0.2298 -> DOWN = 0.2585`; `tanh_asym`: Ridge `S = -0.0252` vs `Kal600 A = 0.0569, S = +0.0484`, `UP = 0.1608 -> DOWN = 0.1940`), confirming that readout-weight path dependence must be separated from substrate hysteresis.

### All-Arm `D1` Loop Summary (`n = 40` Seeds, `0.5 * H_lin + 0.5 * H_nl`)

| Arm | `L_dwell` | `A_norm` | `A_norm_null` | `E_norm` | `S_norm` | `E_traj` | `E_R2` | Mean `D_chaos_init` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `tanh_asym` | `50` | `0.00260` | `0.00142` | `+0.00118` | `+0.00053` | `+0.16962` | `+0.07167` | `0.09724` |
| `tanh_asym` | `200` | `0.00262` | `0.00142` | `+0.00120` | `+0.00044` | `+0.15759` | `+0.07555` | `0.09724` |
| `tanh_asym` | `1000` | `0.00197` | `0.00142` | `+0.00055` | `+0.00021` | `+0.11485` | `+0.06969` | `0.09724` |
| `linear_ssm` | `50` | `0.06200` | `0.02424` | `+0.03777` | `+0.01849` | `+1.95949` | `+2.32617` | `1.88027` |
| `linear_ssm` | `200` | `0.04966` | `0.02424` | `+0.02543` | `+0.01185` | `+2.14964` | `+1.41411` | `1.88027` |
| `linear_ssm` | `1000` | `0.03731` | `0.02424` | `+0.01308` | `+0.00563` | `+1.97660` | `+7.31579` | `1.88027` |
| `tanh_sym` | `50` | `0.00041` | `0.00000` | `+0.00041` | `+0.00026` | `+0.00811` | `+0.00544` | `0.00000` |
| `tanh_sym` | `200` | `0.00024` | `0.00000` | `+0.00024` | `+0.00013` | `+0.00540` | `+0.00474` | `0.00000` |
| `tanh_sym` | `1000` | `0.00003` | `0.00000` | `+0.00003` | `+0.00003` | `+0.00085` | `+0.00008` | `0.00000` |
| `sigmoid_pos_sym` | `50` | `0.03530` | `0.00000` | `+0.03530` | `+0.03530` | `+0.04032` | `+0.06268` | `0.00000` |
| `sigmoid_pos_sym` | `200` | `0.03083` | `0.00000` | `+0.03083` | `+0.03083` | `+0.03407` | `+0.04881` | `0.00000` |
| `sigmoid_pos_sym` | `1000` | `0.02448` | `0.00000` | `+0.02448` | `+0.02448` | `+0.02576` | `+0.00397` | `0.00000` |

### Firewalled `D2` Sensitivity (`H_lin`, `L_dwell = 50` vs `1000`)

| Config | Arm | `E_norm (L=50)` | `E_norm (L=1000)` | `S_norm (L=1000)` | `E_traj (L=1000)` |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `a=1.0, ws=0.20` | `tanh_asym` | `+0.00018` | `+0.00005` | `+0.00002` | `+0.00924` |
| `a=1.0, ws=0.20` | `sigmoid_pos_sym` | `+0.02239` | `+0.00781` | `+0.00781` | `+0.00826` |
| `a=0.5, ws=0.05` | `tanh_asym` | `+0.00263` | `+0.00259` | `+0.00061` | `+0.24138` |
| `a=0.5, ws=0.05` | `sigmoid_pos_sym` | `+0.12866` | `+0.12030` | `+0.12030` | `+0.12185` |
| `a=0.5, ws=0.50` | `tanh_asym` | `+0.00082` | `+0.00029` | `+0.00046` | `+0.06822` |
| `a=0.5, ws=0.50` | `sigmoid_pos_sym` | `+0.00001` | `+0.00000` | `+0.00000` | `+0.00000` |

---

## 3. Reproduction & Artifacts

```bash
python3 pf-j22-hysteresis/src/pf_j22.py
python3 pf-j22-hysteresis/src/analyze.py
```

- [`PROTOCOL.md`](PROTOCOL.md) (frozen at `9bac259`, blob `c320ff915bbea5dee3cee62b1936d36ed36fabf9`, zero drift)
- [`src/pf_j22.py`](src/pf_j22.py), [`src/analyze.py`](src/analyze.py)
- [`results/run_info.json`](results/run_info.json), [`results/summary.json`](results/summary.json)
- [`results/plateau_trials.csv`](results/plateau_trials.csv) (`12,480` rows), [`results/loop_trials.csv`](results/loop_trials.csv) (`960` rows), [`results/d2_sensitivity_trials.csv`](results/d2_sensitivity_trials.csv) (`960` rows), [`results/d4_online_readout_trials.csv`](results/d4_online_readout_trials.csv) (`2,080` rows)
- [`results/pf_j22_hysteresis.png`](results/pf_j22_hysteresis.png)

*Patterned Flow remains a serious, testable question with stated falsifiers and an honest map/territory limit — never proven.*
