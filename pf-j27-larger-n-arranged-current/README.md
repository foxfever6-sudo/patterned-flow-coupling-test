# PF-J27 — Larger-`N` Arranged-Current Flow vs Shuffled, Bidirectional, Global-Input & Small-`N` Controls

**Status:** **COMPLETE — `PRIMARY FAILED (2/8 passed) — KILL-SWITCH EXECUTED`** (`AC0` assay valid and `AC3` met its bar as a narrowed post-failure observation only; **`AC1`, `AC2`, `AC4`, `AC5`, `AC6`, and `HB` failed**; **`0` leave-one-seed-out flips across all `8` gates `AC0–AC6` and `HB`**).  
**Frozen Protocol Pin:** Commit `d0bcf880f2913b69ad6f220275a948ef73a457be` (`pf-j27-larger-n-arranged-current/PROTOCOL.md`, git blob `5560322a2c192bb7e5a805528a5fbd788adf1d93`, byte-identical — zero edits after freeze).  
**Governance:** Clean first-pass Dove read-only pre-code **GO** at `d0bcf88` (`2026-12-30 07:04:45 PST` / `10:04:45 EST`) + Jessica Fox explicit **yes** (`2026-12-30 07:05:10 PST` / `10:05:10 EST`) prior to writing code or touching any seed. Results commit `21f75ff` (`2026-12-30 10:19:52 AM EST`) — **Dove read-only results audit CONFIRMED** (zero blockers, exact match across every mean/CI/p-value/win count, all `g*`/`mu*` re-derived from `calibration_scores.csv`, `0` LOSO flips across all `8` gates, `0` protocol drift from `d0bcf88`). `results/run_info.json` logs `"deviations": []`.  
**Seeds & Streams:** Fresh calibration + seed-`19101` invariant seeds `19101–19110` (`10` seeds; `100%` identical `15 + 9 = 24` distinct calibration grids across Arms `1–6`, `6` evals for `AC0` Arms `7`/`7s`, live runtime tallies, full `results/calibration_scores.csv`), fresh paired test seeds `19201–19240` (`n = 40`), `STREAM_BASE = 2110000`, `750` provably injective unique RNG IDs strictly in `4,020,101..4,034,024`. Does **NOT** reopen PF-J1–PF-J13 or PF-J14–PF-J26.

---

## 1. Headline Verdict, Grid-Edge Telemetry & Scope

Under frozen protocol `d0bcf88`, the positive-control assay **`AC0` PASSED decisively (`40/40` seeds, zero clipping)**, validating that the `20`-stage multi-channel transport assay genuinely detects coherent arranged current in the linear orthogonal limit (`0.8631` vs `0.5009` shuffled, **`+0.3623 [+0.3443, +0.3802]`**).

With the assay validated, **PF-J27's primary claim FAILED (`2/8` gates passed: `AC0` and `AC3` only; `AC1`, `AC2`, `AC4`, `AC5`, `AC6`, and `HB` failed)**, executing the permanent kill-switch (`kill_switch_executed: true`) with **no retuning**.

### Grid-Edge Telemetry Beside Verdict (`D4`, Dove Pre-Code Notes 5–6)
- `arranged_current_n320` (primary): `g* = 1.20` (`g_edge = false`, interior), **`mu* = 0.02` (`mu_edge = true`, lower edge)** — live evals `24/24`.
- `shuffled_current_n320` (exact-weight shuffled): `g* = 1.20` (`g_edge = false`, interior), **`mu* = 0.02` (`mu_edge = true`, lower edge)** — live evals `24/24`.
- `bidirectional_sym_n320` (undirected spatial): `g* = 1.20` (`g_edge = false`, interior), **`mu* = 0.02` (`mu_edge = true`, lower edge)** — live evals `24/24`.
- `random_global_n320` (global-input random ESN): **`g* = 0.30` (`g_edge = true`, lower edge)**, **`mu* = 0.02` (`mu_edge = true`, lower edge)** — live evals `24/24`.
- `arranged_current_n80` (small-`N` arranged): `g* = 1.20` (`g_edge = false`, interior), **`mu* = 0.02` (`mu_edge = true`, lower edge)** — live evals `24/24`.
- `shuffled_current_n80` (small-`N` shuffled): `g* = 1.20` (`g_edge = false`, interior), **`mu* = 0.02` (`mu_edge = true`, lower edge)** — live evals `24/24`.
- `linear_shift_pos_ctrl_n320` (`AC0` only): `g* = 0.96` (`g_edge_telemetry = false`, interior) — live evals `6/6`.
- `linear_shift_shuffled_n320` (`AC0` only): **`g* = 0.99` (`g_edge_telemetry = true`, upper edge)** — live evals `6/6`.

### What Failed (Triggering the Kill-Switch)
1. **Even at `4×` larger `N = 320`, `tanh` arranged current failed to beat shuffling the exact same edges (`AC2`, `AC5`, `HB` FAIL):** `arranged_current_n320` (`0.1718`) beat undirected `bidirectional_sym_n320` (`0.0887`) decisively by **`+0.0831 [+0.0652, +0.1010]`** (`38/40`, `p_dir = 1.45e-11`), confirming that directedness outperformed diffusive bidirectional spread — **but** against exact-weight **`shuffled_current_n320`** (`0.1574`), `arranged_current_n320` led by only **`+0.0144 [−0.0056, +0.0345]`** (`23/40`, CI crosses zero, `p_adj = 0.6117`), and on untuned `A3` (`0.1720` vs `0.1729`) it trailed `shuffled_current_n320` by **`−0.0009 [−0.0272, +0.0253]`** (`18/40`).
2. **Low absolute nonlinear accuracy under `tanh` + internal noise (`AC1` FAIL):** `arranged_current_n320` scored `0.1718 [0.1552, 0.1884]` on `A1 + A2` (`A1 = +0.3679`, `A2 = −0.0243`, below the `0.45` floor): `y_short = +0.0940` (`< 0.20`), `y_mid = +0.3219` (above `0.20`), `y_long = +0.1012` (`< 0.20`, though nearly `2×` `shuffled_current_n320`'s `+0.0559` and `11×` `bidirectional_sym_n320`'s `+0.0086`).
3. **Larger-`N` scaling failed both the `A2 > 0` clause and the `2 × 2` interaction (`AC4` FAIL):** Direct `N = 320` vs `N = 80` scaling averaged **`+0.1446 [+0.1252, +0.1640]`** (`40/40`, subject to Dove Notes 1–2 on `4×` compute and `4`-vs-`1` fan-in), but `A2` was **`−0.0013`** (`<= 0`) and the `2 × 2` arrangement-by-scale interaction `Delta_int` was only **`+0.0140 [−0.0103, +0.0383]`** (`25/40`, CI crosses zero, `p_adj = 0.7534`).
4. **Online `O(N)` `cont_nlms` collapsed across all arms (`AC6` FAIL):** Every arm hit lower `mu_edge = 0.02` and scored `−0.0046` to `−0.0074` on `O1 + O2` (`< 0.25`, diffs vs shuffled/bidir `<= +0.0021`).

### Narrowed Post-Failure Observation (`AC3` — NOT a Primary Pass)
- `arranged_current_n320` beat `random_global_n320` (`−0.1307`, `g_edge = 0.30`) by **`+0.3025 [+0.2840, +0.3210]`** (`40/40`, `p_adj = 0.0`) on `A1 + A2` and by **`+0.1218 [+0.0970, +0.1466]`** (`38/40`) on `A3`, because global lag-`0` input injection across all `320` units caused severe `320`-feature ridge overfitting (`D2` shows `random_global_n320` stayed negative from `lam = 0.01` `−0.4721` through `lam = 10.0` `−0.0371`). This does **not** rescue the failed primary.

This tested `N = 320` / `L = 20` arranged-current family is **permanently closed with no retuning**. Patterned Flow remains a testable, unproven hypothesis.

![PF-J27 Larger-N Arranged-Current Results](results/pf_j27_larger_n_arranged_current.png)

---

## 2. Pre-Registered Gates (`AC0–AC6` + `HB`, `n = 40` Paired Seeds `19201–19240`)

| Gate | Description | Result (`mean` and `t_39` 95% CI, wins) | Pre-Registered Bar | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **`AC0`** | Assay validity (`linear_shift_pos_ctrl` vs `linear_shift_shuffled`, `A1+A2` `y_lin_lag`) | Pos: **`0.8631 [0.8487, 0.8775]`**, `clip = 0.000000`<br>Diff vs shuf (`0.5009`): **`+0.3623 [+0.3443, +0.3802]`** (`40/40`) | Pos `≥ 0.70`, `CI LB > 0.65`, `clip ≤ 0.01`;<br>Diff `≥ +0.15`, `CI LB > +0.10` | **PASS** |
| **`AC1`** | Primary composite floor & 3-component solvability (`A1+A2`) | Comp: **`0.1718 [0.1552, 0.1884]`** (`A1=+0.3679`, `A2=−0.0243`)<br>`y_short = +0.0940 [+0.0686, +0.1193]`; `y_mid = +0.3219 [+0.3016, +0.3421]`; `y_long = +0.1012 [+0.0795, +0.1230]` | Comp `≥ 0.45`, `CI LB > 0.40`;<br>Each comp `≥ 0.20`, `CI LB > 0.15` | **FAIL** |
| **`AC2`** | Beats `shuffled_current_n320` & `bidirectional_sym_n320` (`A1+A2`) | vs `shuffled_n320`: **`+0.0144 [−0.0056, +0.0345]`** (`23/40`; `A1=+0.0118`, `A2=+0.0170`)<br>vs `bidir_n320`: **`+0.0831 [+0.0652, +0.1010]`** (`38/40`; `A1=+0.0858`, `A2=+0.0804`) | Both: `≥ +0.03`, `CI LB > 0`, `A1, A2 > 0` | **FAIL** |
| **`AC3`** | Beats `random_global_n320` (`A1+A2`) | **`+0.3025 [+0.2840, +0.3210]`** (`40/40`; `A1=+0.4268`, `A2=+0.1783`) | `≥ +0.02`, `CI LB > 0`, `A1, A2 > 0` | **PASS** *(post-failure obs)* |
| **`AC4`** | Larger-`N` scaling (`N=320` vs `N=80` direct & `2×2` interaction, `A1+A2`) | Direct `arr320 − arr80`: **`+0.1446 [+0.1252, +0.1640]`** (`40/40`; `A1=+0.2905`, **`A2=−0.0013`**)<br>Interaction `Delta_int`: **`+0.0140 [−0.0103, +0.0383]`** (`25/40`) | Direct `≥ +0.05`, `CI LB > 0`, `A1, A2 > 0`;<br>Int `≥ +0.02`, `CI LB > 0` | **FAIL** |
| **`AC5`** | Untuned `A3` floor & superiority vs all 3 `N=320` controls | Abs: **`0.1720 [0.1440, 0.1999]`**; vs `shuf320`: **`−0.0009 [−0.0272, +0.0253]`** (`18/40`); vs `bidir320`: **`+0.0635 [+0.0413, +0.0856]`** (`34/40`); vs `randglob`: **`+0.1218 [+0.0970, +0.1466]`** (`38/40`) | Abs `≥ 0.35`, `CI LB > 0.30`;<br>All 3 diffs `≥ +0.02`, `CI LB > 0` | **FAIL** |
| **`AC6`** | Online `O(N)` `cont_nlms` (`O1+O2`) floor, superiority & NI | Abs: **`−0.0046 [−0.0058, −0.0035]`**; vs `shuf320`: `+0.0004 [−0.0009, +0.0017]` (`20/40`); vs `bidir320`: `+0.0021 [+0.0010, +0.0032]` (`32/40`); NI vs `randglob`: `+0.0028 [+0.0016, +0.0040]` (`34/40`) | Abs `≥ 0.25`, `CI LB > 0.20`; shuf/bidir `≥ +0.02`; NI `≥ −0.01` | **FAIL** |
| **`HB`** | Holm-Bonferroni (`5` directional `p_dir`: `AC2–AC6`, `α = 0.05`) | `p_adj(AC3) = 0.0`, `p_adj(AC2) = 0.6117`, `p_adj(AC4) = 0.7534`, `p_adj(AC5) = 1.0`, `p_adj(AC6) = 1.0` | All 5 `p_adj < 0.05` | **FAIL** |

- **Leave-one-seed-out stability (`src/analyze.py`, exact `df = 38` Student-`t`):** **`0` flips** across all `40` `n = 39` subsets and **all `8` gates (`AC0–AC6` and `HB`)**.

---

## 3. Six-Arm Summary, Firewalled Diagnostics (`D1–D4`) & Budgets

| Arm | `A1+A2` | `A1` | `A2` | `A3` (untuned) | `O1+O2` NLMS | `y_short` / `y_mid` / `y_long` (`D1`) | `D3` `||W||₂` / Frob / `s16` | Sub / NLMS MAC | Knobs (`24` distinct) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`arranged_current_n320`** | **`+0.1718`** | `+0.3679` | `−0.0243` | `+0.1720` | `−0.0046` | `+0.0940` / `+0.3219` / **`+0.1012`** | `1.689` / `0.977` / `0.907` | `3,216` / `4,178` | `g=1.20, μ=0.02(E)` |
| **`shuffled_current_n320`** | `+0.1574` | `+0.3561` | `−0.0414` | **`+0.1729`** | `−0.0050` | **`+0.1209`** / `+0.3022` / `+0.0559` | `1.923` / `0.964` / `0.930` | `3,216` / `4,178` | `g=1.20, μ=0.02(E)` |
| **`bidirectional_sym_n320`** | `+0.0887` | `+0.2821` | `−0.1047` | `+0.1085` | `−0.0067` | `+0.0526` / `+0.2223` / `+0.0086` | `1.692` / `0.931` / `0.908` | `3,216` / `4,178` | `g=1.20, μ=0.02(E)` |
| **`random_global_n320`** | `−0.1307` | `−0.0589` | `−0.2026` | `+0.0501` | `−0.0074` | `−0.0911` / `−0.1478` / `−0.1521` | `1.973` / `0.963` / `1.024` | `4,480` / `5,442` | `g=0.30(E), μ=0.02(E)` |
| **`arranged_current_n80`** | `+0.0272` | `+0.0774` | `−0.0230` | `+0.0739` | `−0.0058` | `−0.0058` / `+0.0953` / `+0.0119` | `1.599` / `0.969` / `0.989` | `804` / `1,046` | `g=1.20, μ=0.02(E)` |
| **`shuffled_current_n80`** | `+0.0268` | `+0.0787` | `−0.0252` | `+0.0815` | `−0.0052` | `+0.0015` / `+0.0811` / `+0.0028` | `1.862` / `0.961` / `0.949` | `804` / `1,046` | `g=1.20, μ=0.02(E)` |

### Firewalled `D2` Ridge & Feature-Scale Sensitivity (`A1+A2` `y_comp`, `results/d2_ridge_sensitivity.csv`)
| Arm | `λ = 0.01` | `λ = 0.1` | `λ = 1.0` (primary) | `λ = 10.0` | Train-only `zscore + λ = 1.0` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`arranged_current_n320`** | `+0.0750` | `+0.1192` | **`+0.1718`** | `+0.1562` | `+0.0669` |
| **`shuffled_current_n320`** | `+0.0322` | `+0.0929` | **`+0.1574`** | `+0.1392` | `+0.0309` |
| **`bidirectional_sym_n320`** | `+0.0028` | `+0.0392` | **`+0.0887`** | `+0.0793` | `−0.0019` |
| **`random_global_n320`** | `−0.4721` | `−0.3156` | `−0.1307` | `−0.0371` | `−0.2905` |
| **`arranged_current_n80`** | `+0.0411` | `+0.0329` | `+0.0272` | `+0.0220` | `+0.0536` |
| **`shuffled_current_n80`** | `+0.0207` | `+0.0231` | `+0.0268` | `+0.0244` | `+0.0252` |

*(Mean `tanh` slope `1 - S^2` on `A1+A2`: `0.6972–0.7583` across Arms `1–6`. `AC0` linear pair `D3`: `linear_shift_pos_ctrl_n320` `||W||₂ = 1.000`, `frob = 1.000`, `s16 = 0.554`; `linear_shift_shuffled_n320` `||W||₂ = 1.940`, `frob = 0.971`, `s16 = 0.638`.)*

---

## 4. Seed-`19101` Invariants & Dove Audit Notes (`d0bcf88` Pre-Code & `21f75ff` Results)

All seed-`19101` structural checks passed before calibration (`results/run_info.json`): exact `nnz(W)` (`2,560` / `640` / `1,280`), exact `k_in` (`8` / `4`), exact `diag(W) == 0`, exact `rho(W) = 1.0`, exact orthogonality `max|W_pos^T W_pos - I| < 1e-12`, exact `nnz(W_in)` (`16` / `1,280` / `4`), exact `ddof = 0` unit variance on `y_short`/`y_mid`/`y_long`/`y_lin_lag`, `750/750` injective RNG IDs in `4,020,101..4,034,024`, live runtime calibration tallies (`24/24` and `6/6`), full `results/calibration_scores.csv` (`156` rows), and explicit full `cal_seeds`/`test_seeds` arrays in JSON.

Dove's 8 non-blocking pre-code notes on `d0bcf88` (recorded without altering frozen `PROTOCOL.md`, logged in `results/run_info.json`):
1. Only two sizes (`N = 80` and `N = 320`) are tested, and `N = 80` arms use `0.25×` compute, so `AC4`'s direct `+0.05` comparison includes size/compute scaling.
2. Input fan-in is `4` units/channel at `N = 320` vs `1` unit/channel at `N = 80` (disclosed beside `AC4`).
3. `bidirectional_sym_n320` removes directionality from the transport edges only; the half-ring skip `(s - 10) mod 20` still runs one way.
4. `AC0` validates linear multi-lag transport only, not nonlinear `tanh` components (which are guarded separately by `AC1`).
5. Grid-edge flags (`g_edge`, `mu_edge`) are reported beside the verdict in Section 1 and Section 3.
6. Positive-control edge telemetry (`g_edge_telemetry` for `g* in {0.80, 0.99}`) is logged for Arms `7` and `7s`.
7. Non-reopening completeness: PF-J1–PF-J13 remain closed/untouched alongside PF-J14–PF-J26.
8. Both clauses of `AC4` (direct larger-`N` scaling and `2 × 2` arrangement-by-scale interaction) are reported explicitly in Section 2.

Dove's 3 non-blocking results-audit record notes on `21f75ff` (CONFIRMED, zero blockers):
1. `PROTOCOL.md:163` requests `test_seeds` in both `results/calibration.json` and `results/run_info.json`; `calibration.json` records `cal_seeds` only, while the full `40`-element `test_seeds` array is logged in `results/run_info.json` and `results/summary.json` (logging gap only, not a deviation, zero effect on any gate or verdict).
2. Line 3 of this README now explicitly qualifies `AC3` as a narrowed post-failure observation only, matching Sections 1 and 2.
3. Every `tanh` arm (`Arms 1–6`) landed on the lower `mu* = 0.02` grid edge (`mu_edge = true`), `random_global_n320` also hit lower `g* = 0.30` (`g_edge = true`), and Arm `7s` hit upper `g* = 0.99` (`g_edge_telemetry = true`); noted explicitly beside the verdict (does not invalidate any gate).

---

## 5. Reproducibility & Artifacts

```bash
python3 pf-j27-larger-n-arranged-current/src/pf_j27.py
python3 pf-j27-larger-n-arranged-current/src/analyze.py
```

- `PROTOCOL.md` — frozen pre-registered protocol (`d0bcf88`, blob `5560322a2c192bb7e5a805528a5fbd788adf1d93`).
- `src/pf_j27.py` — seed-`19101` invariants, matched `24`-eval calibration (`19101–19110`) with full score logging & live tallies, and single confirmatory sweep (`19201–19240`).
- `src/analyze.py` — exact closed-form `df = 39` / `df = 38` Student-`t` statistics, `AC0–AC6` + `HB`, full `8`-gate LOSO, `D1–D4`, and 4-panel figure.
- `results/calibration_scores.csv` (`156` rows), `results/calibration.json`, `results/run_info.json`, `results/offline_trials.csv` (`720` rows), `results/component_trials.csv` (`720` rows), `results/d2_ridge_sensitivity.csv` (`2,400` rows), `results/ac0_trials.csv` (`160` rows), `results/online_trials.csv` (`480` rows), `results/summary.json`, `results/pf_j27_larger_n_arranged_current.png`.
