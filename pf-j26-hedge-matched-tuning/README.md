# PF-J26 — Unfrozen Modular Fixed-Share Hedge vs Matched-Tuning Single Shared Kalman Readouts

**Status:** **COMPLETE — `PRIMARY FAILED (6/7 passed) — KILL-SWITCH EXECUTED`** (`H1`, `H2`, `H3`, `H4`, `H5`, and `HB` passed; **`H6` failed**; **`0` leave-one-seed-out flips across all `7` gates `H1–H6` and `HB`**).  
**Frozen Protocol Pin:** Commit `180bf82547ca609a33e2e0ab1674abcb01df8cba` (`pf-j26-hedge-matched-tuning/PROTOCOL.md`, git blob `662c06929af50c3b193cc2b7a565c2f6666277d4`, byte-identical — zero edits after freeze).  
**Governance:** Clean first-pass Dove read-only pre-code **GO** at `180bf82` (`2026-12-30 06:07:02 PST` / `09:07:02 EST`) + Jessica Fox explicit **yes** (`2026-12-30 06:07:51 PST` / `09:07:51 EST`) prior to code execution. Results commit `cfb4aa8` (`2026-12-30 06:16 PST` / `09:16 EST`) — **Dove read-only results audit CONFIRMED** (zero blockers, all `43` recomputed values matched to `4` decimals, `0` LOSO flips across all `7` gates, `0` protocol drift from `180bf82`). `results/run_info.json` logs `"deviations": []`.  
**Seeds & Streams:** Fresh calibration seeds `18101–18110` (`T1_tune_balanced` only; exact `72` distinct configs/arm, `0` duplicates), fresh paired test seeds `18201–18240` (`n = 40`, evaluated once across `T1–T3`), `STREAM_BASE = 2010000`, `250` unique RNG IDs strictly in `2,679,738..2,685,242`. Does **NOT** reopen PF-J14 or PF-J15–PF-J25.

---

## 1. Headline Verdict, Grid-Edge Disclosure & Scope

Under frozen protocol `180bf82`, **PF-J26's primary claim FAILED (`6/7` gates passed: `H1–H5` and `HB` passed; `H6` failed)**, executing the permanent kill-switch (`kill_switch_executed: true`) with **no retuning**.

### Grid-Edge Telemetry Beside Verdict (Dove Pre-Code Note 2)
- `hedge_spec_n48_nofreeze` (primary): **`g* = 0.995` (`g_edge = true`)**, `q* = 0.01` (`false`), `eta* = 2.0` (`false`), `alpha* = 0.005` (`false`).
- `two_n48_shared_kalman` (iso-state shared): `g* = 0.97` (`false`), `q* = 0.0005` (`false`) — **strictly interior**.
- `two_n48_shared_2q_kalman` (dual-`q` shared): `g* = 0.96` (`false`), `q0* = 0.01` (`false`), `q1* = 0.001` (`false`) — **strictly interior**.
- `two_n32_shared_kalman` (sub-iso-MAC shared): **`g* = 0.995` (`g_edge = true`)**, `q* = 0.001` (`false`).
- `two_n48_mean_unfrozen` (static unrouted mean): **`g* = 0.995` (`g_edge = true`)**, `q* = 0.001` (`false`).
- `hedge_spec_n48_freeze` (freeze reference): `g* = 0.96` (`false`), `q* = 0.0001` (`false`), `eta* = 2.0` (`false`), **`alpha* = 0.001` (`alpha_edge = true`)**.

### Why `H6` Failed (Triggering the Kill-Switch)
1. **Harmonic floor missed (`0.1788 < 0.30`):** On the high-noise harmonic blocks (`sigma = 1.25..2.25`), `hedge_spec_n48_nofreeze` scored `0.1788 [0.1581, 0.1996]` — below `H6`'s `0.30` absolute floor even though it beat `two_n48_shared_kalman` (`0.0513`) by **`+0.1275 [+0.1166, +0.1385]`** (`40/40` seeds) and was the highest harmonic scorer of all `6` arms.
2. **Broadband non-inferiority breached (`−0.0238 < −0.02`):** On broadband blocks, `hedge_spec_n48_nofreeze` (`0.7790 [0.7712, 0.7867]`) trailed `two_n48_shared_kalman` (`0.8028`) by **`−0.0238 [−0.0301, −0.0175]`** (`1/40` seeds) — breaching `H6`'s `−0.02` non-inferiority margin by `0.0038`, revealing a genuine small broadband routing tax accompanying the `+0.1275` harmonic gain.

### Narrowed Post-Failure Observations (`H1–H5`, `HB`, `N1`, `N2` — NOT a Primary Pass)
Per Section 6 of `PROTOCOL.md`, the surviving `H1–H5` and `HB` results are reported strictly as narrowed post-failure observations (they do NOT rescue the failed primary):
- **PF-J19's `R1` tuning-budget caveat did not explain Hedge's advantage:** At exact `72`-vs-`72` distinct configurations (with the iso-state shared controls using `1.938×` more MAC/step and `1.922×` more memory, and staying strictly interior on their denser `8 × 9` and dual-`q` grids), `hedge_spec_n48_nofreeze` (`0.4759`) beat `two_n48_shared_kalman` (`0.4237`) by **`+0.0521 [+0.0460, +0.0583]`** (`40/40`, `H1`), beat dual-`q` `two_n48_shared_2q_kalman` (`0.4436`) by **`+0.0323 [+0.0282, +0.0364]`** (`39/40`, `H2`), beat `two_n32_shared_kalman` (`0.4092`) by **`+0.0666 [+0.0542, +0.0791]`** (`39/40`, `H2`), and cleared all `6/6` untuned `T2`/`T3` cells (`+0.0265` to `+0.0749`, `36–40/40`, `H3`, `HB` `max p_adj = 3.07e-12`). Firewalled `N1` showed the denser `72`-point shared grid added only **`+0.0030 [+0.0022, +0.0037]`** over the `48`-point grid.
- **Dynamic Hedge routing (`p_t`) — not block-diagonal covariance splitting or `R + P` freezing — drove the gain:** Static `0.5 / 0.5` modular averaging (`two_n48_mean_unfrozen`, `0.4131`) scored **below** `two_n48_shared_kalman` (`−0.0106 [−0.0124, −0.0088]`, `N2`), whereas adding dynamic Fixed-Share Hedge routing produced **`+0.0628 [+0.0563, +0.0692]`** (`40/40`, `H4`). Unfrozen Hedge also beat frozen Hedge (`0.4655`, which hit `alpha_edge = 0.001` and dropped to `0.3247` on `T2`) by **`+0.0104 [+0.0021, +0.0187]`** (`26/40`, `H5`).

This tested `N_s = 48` matched-tuning primary is **permanently closed with no retuning**. Patterned Flow remains a testable, unproven hypothesis.

![PF-J26 Unfrozen Modular Fixed-Share Hedge vs Matched-Tuning Shared Kalman](results/pf_j26_hedge_matched_tuning.png)

---

## 2. Pre-Registered Gates (`H1–H6` + `HB`, `n = 40` Paired Seeds `18201–18240`, `1/3` Equal-Benchmark)

| Gate | Description | Result (`mean` and `t_39` 95% CI, wins) | Pre-Registered Bar | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **`H1`** | `nofreeze − two_n48_shared_kalman` (`T1+T2+T3` `eq`) | **`+0.0521 [+0.0460, +0.0583]`** (`40/40`; `T1=+0.0499`, `T2=+0.0609`, `T3=+0.0456`) | `≥ +0.03`, `CI LB > 0`, `T1, T2, T3 > 0` | **PASS** |
| **`H2`** | `nofreeze` vs dual-`q` `N = 96` & `N = 64` shared controls | vs `shared_2q`: **`+0.0323 [+0.0282, +0.0364]`** (`39/40`; `T1=+0.0276`, `T2=+0.0427`, `T3=+0.0265`)<br>vs `shared_n32`: **`+0.0666 [+0.0542, +0.0791]`** (`39/40`; `T1=+0.0665`, `T2=+0.0749`, `T3=+0.0586`) | Both: `≥ +0.03`, `CI LB > 0`, `T1, T2, T3 > 0` | **PASS** |
| **`H3`** | Untuned `T2` & `T3` individually vs all `3` shared controls (`6` cells) | `T2`: vs `sh96 +0.0609` (`40/40`), vs `sh2q +0.0427` (`40/40`), vs `sh64 +0.0749` (`38/40`)<br>`T3`: vs `sh96 +0.0456` (`39/40`), vs `sh2q +0.0265` (`38/40`), vs `sh64 +0.0586` (`36/40`) | All 6 cells: `≥ +0.02`, `CI LB > 0` | **PASS** |
| **`H4`** | Dynamic routing: `nofreeze − two_n48_mean_unfrozen` (`T1+T2+T3`) | **`+0.0628 [+0.0563, +0.0692]`** (`40/40`; `T1=+0.0682`, `T2=+0.0595`, `T3=+0.0606`) | `≥ +0.02`, `CI LB > 0`, `T1, T2, T3 > 0` | **PASS** |
| **`H5`** | Non-inferiority vs `hedge_spec_n48_freeze` (`T1+T2+T3`) | **`+0.0104 [+0.0021, +0.0187]`** (`26/40`) | `≥ −0.01` and `CI LB > −0.01` | **PASS** |
| **`H6`** | Regime balance & non-collapse (`r2_harm_blks` & `r2_broad_blks`) | **Harmonic:** `0.1788 [0.1581, 0.1996]` (FAIL `< 0.30`), diff vs `sh96 = +0.1275 [+0.1166, +0.1385]` (`40/40`)<br>**Broadband:** `0.7790 [0.7712, 0.7867]` (PASS), diff vs `sh96 = −0.0238 [−0.0301, −0.0175]` (`1/40`, FAIL `< −0.02`) | Both regimes: `≥ 0.30`, `CI LB > 0.25`, diff vs `sh96 ≥ −0.02` & `CI LB > −0.02` | **FAIL** |
| **`HB`** | Holm-Bonferroni (`4` directional `p_dir`: `H1–H4`, `α = 0.05`) | `p_adj(H1) = 0.0`, `p_adj(H4) = 0.0`, `p_adj(H2) = 4.992e-13`, `p_adj(H3) = 3.070e-12` | All 4 `p_adj < 0.05` | **PASS** |

- **Leave-one-seed-out stability (`src/analyze.py`, exact `df = 38` Student-`t`):** **`0` flips** across all `40` `n = 39` subsets and **all `7` gates (`H1–H6` and `HB`)**.

---

## 3. Six-Arm Test Summary, Budgets & Calibration Telemetry (`N3`, `N4`)

| Arm | `1/3` All `eq` | `T1` | `T2` (untuned) | `T3` (untuned) | `Harm` | `Broad` | `First` | `Ret100` | `Steady` | MAC / Mem | Frozen Knobs (`72` distinct) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`hedge_spec_n48_nofreeze`** | **`0.4759`** | `0.5142` | **`0.4113`** | `0.5020` | **`0.1788`** | `0.7790` | **`0.5273`** | `0.1731` | **`0.5109`** | `9,808` / `4,994` | `g=0.995(E), q=1e-2, η=2.0, α=0.005` |
| **`two_n48_shared_kalman`** | `0.4237` | `0.4643` | `0.3504` | `0.4564` | `0.0513` | `0.8028` | `0.4644` | `0.0553` | `0.4679` | `19,008` / `9,600` | `g=0.97, q=5e-4` (interior) |
| **`two_n48_shared_2q_kalman`** | `0.4436` | `0.4866` | `0.3686` | `0.4755` | `0.0824` | **`0.8119`** | `0.4960` | `0.1012` | `0.4820` | `19,008` / `9,600` | `g=0.96, q0=1e-2, q1=1e-3` (interior) |
| **`two_n32_shared_kalman`** | `0.4092` | `0.4477` | `0.3364` | `0.4435` | `0.0300` | `0.7957` | `0.4522` | `0.0578` | `0.4497` | `8,576` / `4,352` | `g=0.995(E), q=1e-3` |
| **`two_n48_mean_unfrozen`** | `0.4131` | `0.4461` | `0.3518` | `0.4414` | `0.0877` | `0.7447` | `0.4517` | `0.1081` | `0.4486` | `9,794` / `4,992` | `g=0.995(E), q=1e-3` |
| **`hedge_spec_n48_freeze`** | `0.4655` | **`0.5252`** | `0.3247` | **`0.5464`** | `0.1372` | `0.7910` | `0.4535` | **`0.3220`** | `0.4728` | `9,808` / `4,994` | `g=0.96, q=1e-4, η=2.0, α=0.001(E)` |

*(`(E)` marks a grid-edge hit. Switch latency `N3`: `hedge_spec_n48_nofreeze = 21.76 [20.56, 22.95]` steps vs `hedge_spec_n48_freeze = 50.44 [38.37, 62.50]` steps. Mean `tanh` slope `1 - S^2`: `0.6802–0.6963` across all 6 arms.)*

---

## 4. Firewalled Diagnostics (`N1`, `N2` — Reported Unconditionally, Cannot Rescue Failed Primary)

### `N1`: Matched-Grid & Locked-Knob Sensitivity (`results/n1_matched_knob_trials.csv`, `240` rows)
- `two_n48_shared_kalman` on Hedge's coarser `48`-point grid (`G_GRID_6 × Q_GRID_8` → `g* = 0.96, q* = 0.001`, interior): `1/3` All `eq = 0.4207 [0.4124, 0.4291]`.
- Denser `72`-point grid gain (`shared_72 − shared_coarse48`): **`+0.0030 [+0.0022, +0.0037]`** (`36/40` seeds) — tiny compared to Hedge's `+0.0521` margin.
- `nofreeze − shared_coarse48`: **`+0.0551 [+0.0493, +0.0610]`** (`40/40`).
- `two_n48_shared_kalman` forced to `nofreeze`'s exact `(g* = 0.995, q* = 0.01)`: `0.3550 [0.3431, 0.3670]` (`nofreeze − locked = +0.1208 [+0.1157, +0.1260]`, `40/40`).

### `N2`: Modular Split vs Dynamic Routing & Freeze Reference Decomposition
- Pure modular split without routing (`two_n48_mean_unfrozen − two_n48_shared_kalman`): **`−0.0106 [−0.0124, −0.0088]`** (`1/40`).
- Pure dynamic Fixed-Share Hedge routing (`hedge_spec_n48_nofreeze − two_n48_mean_unfrozen`): **`+0.0628 [+0.0563, +0.0692]`** (`40/40`).
- Freeze minus no-freeze at matched `72`-config tuning (`hedge_spec_n48_freeze − hedge_spec_n48_nofreeze`): **`−0.0104 [−0.0187, −0.0021]`** (`14/40`).

---

## 5. Seed-`18101` Invariants & Dove Audit Notes (`180bf82` Pre-Code & `cfb4aa8` Results)

All seed-`18101` structural checks passed before calibration (`results/run_info.json`): exact orthogonality (`B^T B = I`) and `rho(B) = 1.0` across `B_HARM48`, `B_BROAD48`, `B_HARM32`, `B_BROAD32`; exact `4,000`-step sums on `T1` (`6` blocks), `T2` (`7` blocks), and `T3` (`9` blocks); exact `ddof = 0` unit variance on `s_harm` and `u`; exact `72` distinct calibration configs (`0` duplicates) across all `6` arms; explicit per-arm `arm_budgets` logged in `results/run_info.json`.

Dove's 7 non-blocking pre-code notes on `180bf82` (recorded without altering frozen `PROTOCOL.md`, logged in `results/run_info.json`):
1. `PROTOCOL.md:8`: calibration budget is matched in exact count (`72` distinct configs/arm), not identical search geometry (shared controls get denser `8 × 9` `g × q` up to `q = 2.0`; Hedge uses `6 × 8` + `24` `eta × alpha`).
2. Grid-edge flags for all `6` arms are reported directly beside the verdict in Section 1 and in Section 3 (`N4`).
3. Firewalled `N1` is reported unconditionally in Section 4.
4. There is no separate positive-control arm; `H6` is a regime floor/balance guard on the primary.
5. `two_n48_mean_unfrozen` (Arm 5) also uses the denser `8 × 9` `(g, q)` grid.
6. `PROTOCOL.md:92`: `T1_tune_balanced` is calibrated on `18101–18110` and scored in the primary on test seeds `18201–18240` only.
7. `PROTOCOL.md:3` (cosmetic): frozen protocol status line remains unchanged by governance rule.

Dove's 2 non-blocking results-audit record notes on `cfb4aa8` (CONFIRMED, zero blockers):
1. Per-configuration calibration score tables were not committed, and `cal_evals_distinct = 72` is logged as a constant rather than a live tally, so the selected settings cannot be re-derived from a committed score table alone (code search order, skip rules, and tie-breaks were verified statically against `PROTOCOL.md:109–121`).
2. `cal_seeds` is stored in `results/calibration.json` and `results/run_info.json` as endpoints `[18101, 18110]`.

---

## 6. Reproducibility & Artifacts

```bash
python3 pf-j26-hedge-matched-tuning/src/pf_j26.py
python3 pf-j26-hedge-matched-tuning/src/analyze.py
```

- `PROTOCOL.md` — frozen pre-registered protocol (`180bf82`, blob `662c06929af50c3b193cc2b7a565c2f6666277d4`).
- `src/pf_j26.py` — full simulation, seed-`18101` invariant verification, matched `72`-distinct calibration (`18101–18110`), and single confirmatory sweep (`18201–18240`).
- `src/analyze.py` — exact closed-form `df = 39` / `df = 38` Student-`t` statistics, `H1–H6` + `HB`, full `7`-gate LOSO, `N1–N4`, and 4-panel figure.
- `results/calibration.json`, `results/run_info.json`, `results/trials.csv` (`720` rows), `results/n1_matched_knob_trials.csv` (`240` rows), `results/summary.json`, `results/pf_j26_hedge_matched_tuning.png`.
