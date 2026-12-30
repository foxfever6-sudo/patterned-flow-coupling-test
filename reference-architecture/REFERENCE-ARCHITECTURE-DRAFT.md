# Patterned Flow Reference Architecture — Draft v21 (PF-J1..PF-J27 Ledger)

**Status:** Draft v21 (PF-J1..PF-J27 Ledger + Papers 1–15 Live Zenodo DOIs),
2026-12-30. Updated after PF-J27 (`d0bcf88` clean first-pass Dove pre-code GO →
`21f75ff` results, Dove results audit CONFIRMED, zero blockers, exact match
across every gate mean/CI/p-value/win count, all `g*`/`mu*` re-derived from
`calibration_scores.csv`, `0` protocol drift, `deviations: []`, `0` LOSO flips
across all `8` gates `AC0–AC6` + `HB`); not published as a paper. Nothing pushes
or publishes without Jessica Fox's explicit yes.

**Changelog v21 (PF-J27 Larger-`N` Arranged-Current Closeout, 2026-12-30):**
- **PF-J27 (`d0bcf88` clean first-pass pre-code GO protocol → `21f75ff` results;
  Dove results audit CONFIRMED, zero blockers, exact match across all `8` gates,
  all `g*`/`mu*` re-derived from `calibration_scores.csv`, `0` protocol drift,
  `deviations: []`, Jessica explicit yes at `07:05:10 PST` / `10:05:10 EST`
  after Dove GO at `07:04:45 PST` / `10:04:45 EST`; does NOT reopen PF-J1–PF-J13
  or PF-J14–PF-J26):** Fresh standalone larger-`N` arranged-current test on `n =
  40` disjoint paired seeds `19201–19240` (`19101–19110` cal, `stream_base =
  2110000`, `750` injective unique RNG IDs `4,020,101..4,034,024`) comparing `N
  = 320` (`L = 20 × 16`, `k_in = 8`, `nnz(W) = 2,560`, directed `H_4 / 2`
  forward transport + local + half-ring skip) against matched-`N` exact-weight
  shuffled, undirected bidirectional (`2`-forward + `2`-backward `H_2`,
  half-ring skip still one-way), standard global-input random ESN (`1.393×` sub
  / `1.303×` online MAC), and `4×`-smaller `N = 80` (`20 × 4`) arranged/shuffled
  twins under `100%` identical `15 + 9 = 24`-eval calibration grids across Arms
  `1–6` with full `calibration_scores.csv` and live runtime tallies, plus
  explicit linear positive-control assay `AC0`.
- **Pre-registered verdict: `PRIMARY FAILED (2/8 passed: AC0 assay valid & AC3
  narrowed post-failure observation only; AC1, AC2, AC4, AC5, AC6 & HB failed) —
  KILL-SWITCH EXECUTED` (`0` LOSO flips across all `8` gates, no retuning):**
  - **Grid-edge telemetry beside verdict (`D4`):** All `5` non-global `tanh`
    arms landed strictly interior on `G_GRID` (`g* = 1.20`), `random_global_n320`
    hit lower `g* = 0.30`, **all `6` `tanh` arms hit lower `mu* = 0.02`** on
    `O1` `cont_nlms`, `linear_shift_pos_ctrl_n320` was interior (`g* = 0.96`),
    and `linear_shift_shuffled_n320` hit upper `g* = 0.99`.
  - **Positive-control assay validated (`AC0` PASS `40/40`, zero clipping):**
    `linear_shift_pos_ctrl_n320` scored **`0.8631 [0.8487, 0.8775]`** (`clip =
    0.000000`) vs `linear_shift_shuffled_n320` (`0.5009`), a **`+0.3623 [+0.3443,
    +0.3802]`** (`40/40`) linear multi-lag transport margin (validates linear
    transport only, not nonlinear `tanh` components).
  - **Nonlinear `tanh` arranged current failed against exact-weight shuffling
    even at `N = 320` (`AC1, AC2, AC4, AC5, AC6, HB` FAIL):**
    `arranged_current_n320` (`0.1718 [0.1552, 0.1884] < 0.45`, `A1 = +0.3679`,
    `A2 = −0.0243`; `y_short +0.0940`, `y_mid +0.3219`, `y_long +0.1012`) beat
    undirected `bidirectional_sym_n320` by **`+0.0831 [+0.0652, +0.1010]`**
    (`38/40`) and `random_global_n320` (`−0.1307`, `g_edge = 0.30`) by
    **`+0.3025 [+0.2840, +0.3210]`** (`40/40`, `AC3` narrowed post-failure
    observation only; global lag-`0` drive overfit `320`-dim ridge across all
    `D2` variants), **but** led exact-weight `shuffled_current_n320` (`0.1574`)
    by only **`+0.0144 [−0.0056, +0.0345]`** (`23/40`, `p_adj = 0.6117`, `AC2`
    fail), trailed `shuffled_current_n320` on untuned `A3` (`−0.0009 [−0.0272,
    +0.0253]`, `18/40`, `AC5` fail), missed `AC4` on both `A2` (`−0.0013`) and
    the `2 × 2` interaction (`+0.0140 [−0.0103, +0.0383]`, `25/40`, `p_adj =
    0.7534`, despite `+0.1446` direct `N = 320 − N = 80` scaling subject to `4×`
    compute and `4`-vs-`1` fan-in), and collapsed online under `O(N)`
    `cont_nlms` (`−0.0046`, all `6` `tanh` arms on lower `mu* = 0.02` edge,
    `AC6` fail). `D2` confirmed `λ = 1.0` was optimal for `arranged`/`shuffled`/
    `bidir` `N = 320`.
  - **Audit record notes (non-blocking, Dove `21f75ff`):** `calibration.json`
    stores `cal_seeds` only (full `test_seeds` array is in `run_info.json` and
    `summary.json`; logging gap only), and every `tanh` arm hit the lower `mu* =
    0.02` edge.
  - **Scoped closeout:** Permanently closed for this tested `N = 320` / `L = 20`
    arranged-current family with no retuning.

**Changelog v20 (PF-J26 Matched-Tuning Hedge vs Shared Kalman Closeout, 2026-12-30):**
- **PF-J26 (`180bf82` clean first-pass pre-code GO protocol → `cfb4aa8` results;
  Dove results audit CONFIRMED, zero blockers, all `43` recomputed values
  matched to `4` decimals, `0` protocol drift, `deviations: []`, Jessica
  explicit yes at `06:07:51 PST` / `09:07:51 EST` after Dove GO at `06:07:02
  PST` / `09:07:02 EST`; does NOT reopen PF-J14 or PF-J15–PF-J25):** Fresh
  standalone matched-tuning test directly addressing PF-J19's `R1` budget caveat
  on `n = 40` disjoint paired seeds `18201–18240` (`18101–18110` cal on
  `T1_tune_balanced` only, `stream_base = 2010000`, `250` unique RNG IDs, exact
  `72` distinct calibration configs/arm and `0` duplicates across all `6` arms;
  `N_s = 48` specialists `9,808` MAC / `4,994` floats vs `N = 96` shared
  controls `19,008` MAC / `9,600` floats and `N = 64` shared control `8,576` MAC
  / `4,352` floats).
- **Pre-registered verdict: `PRIMARY FAILED (6/7 passed: H1–H5 & HB passed; H6
  failed) — KILL-SWITCH EXECUTED` (`0` LOSO flips across all `7` gates `H1–H6` +
  `HB`, no retuning):**
  - **Grid-edge telemetry beside verdict (`N4`):** `hedge_spec_n48_nofreeze`
    (primary), `two_n32_shared_kalman`, and `two_n48_mean_unfrozen` hit upper
    `g_edge = 0.995`; `hedge_spec_n48_freeze` hit lower `alpha_edge = 0.001`;
    both `N = 96` shared controls (`two_n48_shared_kalman` `g* = 0.97, q* =
    5e-4`; `two_n48_shared_2q_kalman` `g* = 0.96, q0* = 0.01, q1* = 0.001`)
    landed **strictly interior** on every grid.
  - **Why `H6` failed (triggering the kill-switch):** On high-noise harmonic
    blocks (`sigma = 1.25..2.25`), `hedge_spec_n48_nofreeze` scored `0.1788
    [0.1581, 0.1996]` (below `H6`'s `0.30` absolute floor, though `+0.1275
    [+0.1166, +0.1385]`, `40/40`, above `two_n48_shared_kalman` `0.0513`); on
    broadband blocks, `hedge_spec_n48_nofreeze` (`0.7790 [0.7712, 0.7867]`)
    trailed strictly-interior `two_n48_shared_kalman` (`0.8028`) by **`−0.0238
    [−0.0301, −0.0175]`** (`1/40`), breaching `H6`'s `−0.02` non-inferiority
    margin by `0.0038`.
  - **Narrowed post-failure observations (`H1–H5`, `HB`, `N1`, `N2` — NOT a
    primary pass or rescue):** At exact `72`-vs-`72` distinct calibration
    configs, `hedge_spec_n48_nofreeze` (`0.4759`) beat strictly-interior
    `two_n48_shared_kalman` (`0.4237`) by **`+0.0521 [+0.0460, +0.0583]`**
    (`40/40`, `H1`), beat strictly-interior dual-`q` `two_n48_shared_2q_kalman`
    (`0.4436`) by **`+0.0323 [+0.0282, +0.0364]`** (`39/40`, `H2`), beat
    `two_n32_shared_kalman` (`0.4092`, `g_edge = 0.995`) by **`+0.0666 [+0.0542,
    +0.0791]`** (`39/40`, `H2`), cleared all `6/6` untuned `T2`/`T3` cells
    (`+0.0265` to `+0.0749`, `36–40/40`, `H3`, `HB` `max p_adj = 3.070e-12`),
    beat static `two_n48_mean_unfrozen` (`0.4131`, `g_edge = 0.995`) by
    **`+0.0628 [+0.0563, +0.0692]`** (`40/40`, `H4`), and beat
    `hedge_spec_n48_freeze` (`0.4655`, `alpha_edge = 0.001`) by **`+0.0104
    [+0.0021, +0.0187]`** (`26/40`, `H5`). Firewalled `N1` showed denser
    `72`-point shared tuning added only **`+0.0030 [+0.0022, +0.0037]`** over
    Hedge's `48`-point grid (`0.4237` vs `0.4207`; locked to Hedge's `(g*, q*)`
    gave `0.3550`, `+0.1208` behind Hedge); `N2` showed pure modular split
    without routing hurt (`−0.0106`, `1/40`) while dynamic Hedge routing drove
    `+0.0628`.
  - **Audit record notes (non-blocking, Dove `cfb4aa8`):** Per-configuration
    calibration score tables were not committed (`cal_evals_distinct = 72` is
    logged as a constant rather than a live tally), and `cal_seeds` is stored as
    endpoints `[18101, 18110]`.
  - **Scoped closeout:** Permanently closed for this tested `N_s = 48`
    matched-tuning grid with no retuning.

**Changelog v19 (PF-J25 Parity-Broken Carrier Division Closeout, 2026-12-29):**
- **PF-J25 (`5b1e32b` clean first-pass pre-code GO protocol → `13951b8` results;
  Dove results audit CONFIRMED to `≥ 6` decimals, zero blockers, `0` protocol
  drift, `deviations: []`, Jessica explicit yes at `22:57:40 PST` after Dove GO
  at `22:56:43 PST`; does NOT reopen PF-J14 or PF-J15–PF-J24):** Fresh
  standalone parity-broken follow-up to PF-J21 on `n = 40` disjoint paired seeds
  `17201–17240` (`17101–17110` cal, `stream_base = 1910000`, `N = 80`,
  `4`-module spatial ring, `nnz(W) = 640`, fixed parity-breaking bias `b[i] =
  0.50 * b_base[i]` on every `tanh` unit and `b[i] = 0.0` on piecewise-linear
  units, widened `G_GRID = [0.35..1.40]` and `Q_ONLINE = [1e-5..0.5]`, `1,120`
  substrate / `14,160` `fixed_kalman` MAC/step, `960` substrate floats, `83` cal
  evals/arm, strict spatial input locality).
- **Pre-registered verdict: `PRIMARY FAILED (0/8 passed: CP1–CP7 & HB all
  failed) — KILL-SWITCH EXECUTED` (`0` LOSO flips across all 8 gates `CP1–CP7` +
  `HB`, no retuning):**
  - **Parity break lifted `y_loc` modestly, but `y_dist` failed in every arm
    (`CP7` & `CP1` FAIL):** `carrier_hierarchy` lifted intra-module `y_loc`
    (`d = 0`) to `+0.0425 [+0.0332, +0.0519]` (`37/40`, far below `CP7`'s `0.15`
    bar), while opposite-module `y_dist` (`d = 2`) remained negative across all
    7 arms (`carrier_hierarchy = −0.0507 [−0.0577, −0.0438]`, `0/40`; all 7 arm
    means `−0.0507` to `−0.0079`), leaving linear slow archive `y_arch`
    (`0.8103`) carrying nearly all composite `R²` (`C1 + C2 = 0.2675 [0.2540,
    0.2809] < 0.40`).
  - **Offline & untuned failures (`CP2–CP5` & `HB` FAIL):** `carrier_hierarchy`
    beat the 3 faster single-carrier baselines (`+0.0515` to `+0.0614`,
    `38–40/40`), but edged `single_slow_archive` (`0.2569`) by only `+0.0106
    [+0.0008, +0.0204]` (`24/40`, `< +0.03`), showed no significant gain over
    identical-graph activation swap `carrier_inverted` (`+0.0078 [−0.0007,
    +0.0164]`, `p_adj = 0.2891`, `CP3`) or `unseparated_mixed` (`+0.0075
    [−0.0009, +0.0158]`, `p_adj = 0.2891`, `CP4`), and missed untuned `C3`
    (`0.2491 < 0.30`, `CP5`).
  - **Online `fixed_kalman` collapse (`CP6` FAIL):** `carrier_hierarchy` scored
    `0.1521 [0.1453, 0.1589]` online and **lost `0/40` seeds to all 6 other
    arms** (`−0.0494` to `−0.1269`; `G3` `cont_nlms = 0.0327` vs
    `single_slow_archive 0.2652`).
  - **Clean interior calibration (`G4`) & ridge peak (`G2`):** All 6 non-archive
    arms landed strictly interior on `G_GRID`, and all 7 arms landed strictly
    interior on `Q_ONLINE` (`single_slow_archive` hit lower `g_edge = 0.35`);
    `G2` confirmed `λ = 1.0` was optimal across all 7 arms.
  - **Scoped closeout:** This tested parity-broken `4`-module `N = 80` discrete
    carrier-division spatial ring grid is permanently closed with no retuning;
    Paper 5's physical carrier hierarchy remains Tier 3 (untested).

**Changelog v18 (PF-J24 Heterogeneous Coupled Equations Network Closeout, 2026-12-29):**
- **PF-J24 (`2099fbe` clean first-pass pre-code GO protocol → `cf287cf` results;
  Dove results audit CONFIRMED, zero blockers, `0` protocol drift, `deviations:
  []`, Jessica explicit yes at `21:56:04 PST` after Dove GO at `21:55:40 PST`;
  does NOT reopen PF-J14 or PF-J17–PF-J23):** Tested a heterogeneous `N = 80`
  coupled equations network (`20` damped 2D harmonic oscillator units `O` + `40`
  parity-broken biased leaky `tanh` units `T` + `20` slow piecewise-linear
  integrators `L`) vs exact `1.000×` matched-MAC homogeneous single-equation
  baselines (`homog_tanh`, `homog_osc`, `homog_slow_lin`) and an uncoupled
  heterogeneous direct-sum control (`eq_net_uncoupled`, per-block `rho = 1.0`,
  zero cross-block couplings) on `n = 40` fresh paired seeds `16201–16240`
  (`16101–16110` cal, `stream_base = 1810000`, `640` off-diagonal couplings,
  `1,120` substrate / `14,160` `fixed_kalman` MAC/step, `82` cal evals/arm).
- **Pre-registered verdict: `PRIMARY FAILED (2/7 passed: EN1, EN2; EN3–EN6 & HB
  failed) — KILL-SWITCH EXECUTED` (`0` LOSO flips on `EN1–EN6` in
  `analyze.py:190` and confirmed `0` flips including `HB`, no retuning):**
  - **Heterogeneity beat all three matched-MAC homogeneous baselines (`EN1` &
    `EN2` PASS):** `eq_net_coupled` reached `0.7147 [0.7014, 0.7280]` (`clip =
    0.000006`) on `E1 + E2`, beating `homog_tanh` (`+0.1364`), `homog_osc`
    (`+0.1685`), and `homog_slow_lin` (`+0.1641`) on `40/40` seeds each, and
    beating all three on untuned `E3` (`+0.1109` to `+0.2189`) and online
    `O1 + O2` `fixed_kalman` (`+0.0330` to `+0.1474`). *Caveat (`F4`):
    `homog_tanh` and `homog_osc` hit `g_edge = 1.25`, and `homog_tanh` and
    `homog_slow_lin` hit Kalman `q_edge = 0.1`, so homogeneous margins are
    conditional on those grids.*
  - **Cross-equation recurrent coupling HURT relative to `eq_net_uncoupled`
    (`EN3`, `EN4`, `EN5`, `EN6`, `HB` FAIL):** `eq_net_coupled` lost to
    `eq_net_uncoupled` (`0.7366` / `0.4946` / `0.6524`) by `−0.0219 [−0.0310,
    −0.0128]` (`9/40`, `EN3`), `−0.0249 [−0.0352, −0.0147]` on untuned `E3`
    (`9/40`, `EN4`), and `−0.0222 [−0.0276, −0.0168]` online (`3/40`, `EN5`),
    and missed `EN6` on `nl_cross` (`0.1924 [0.1724, 0.2125] < 0.20`;
    `eq_net_uncoupled = 0.2392`, `homog_tanh = 0.2433`; parity-breaking worked,
    unlike PF-J21). Both mixed-equation arms stayed strictly interior on all
    three calibration grids (`g_edge = q_edge = mu_edge = false`), and `F2`
    confirmed `eq_net_uncoupled` won across `lam ∈ {0.01, 0.1, 1.0}` and
    `zscore + lam = 1.0` (`+0.0219` to `+0.0537`), ruling out grid-edge and
    feature-scale artifacts.
  - **Scoped closeout:** Permanently closed for this tested `N = 80` `20/40/20`
    coupled equations network grid with no retuning; the surviving `EN2`
    heterogeneity advantage over homogeneous baselines is recorded strictly as a
    narrowed post-failure observation (conditional on the homogeneous grid-edge
    caveat), not a primary pass.

**Changelog v17 (PF-J23 Coupling-Transition Hysteresis Retest Closeout, 2026-12-29):**
- **PF-J23 (`f37282e` amended pre-code GO protocol → `4d2cf52` results; Dove
  results audit CONFIRMED, zero blockers, `0` protocol drift, `deviations: []`,
  Jessica explicit yes at `20:55:53 PST` after Dove GO at `20:55:26 PST`; does
  NOT reopen PF-J14 or PF-J17–PF-J22):** Fresh standalone coupling-transition
  hysteresis retest on `n = 40` disjoint paired seeds `15201–15240`
  (`stream_base = 1710000`, `15101` invariants), dense non-aliased `K = 19`
  `G_GRID = [0.20 .. 3.00]`, `a = 0.50`, `win_scale = 0.05` (explicitly
  disclosed `B1` data-informed from PF-J22 `D2`), `lam = 0.05`, matched-dwell
  `O(1)` same-basin pre-washout null `(STATIC_A, STATIC_B)`, `960` MAC/step,
  `0` hyperparameter tuning.
- **Pre-registered verdict: `PRIMARY FAILED (1/7 passed; HY0 VALID, tanh_asym
  0/6) — KILL-SWITCH EXECUTED` (`0` LOSO flips, no retuning):**
  - **Mandatory positive control `HY0` (`sigmoid_pos_sym`): DECISIVE PASS
    (`40/40` seeds):** `S_norm = +0.08480 [+0.07800, +0.09159]`, `E_norm =
    +0.08437 [+0.07784, +0.09090]`, `E_traj = +0.08515 [+0.07848, +0.09182]`
    (`p < 1e-15`), `94.7%` dwell persistence (`0.9474 >= 0.60`), `D_null_init =
    0.00051`, resolving a clean `5`-plateau bistable loop (`g = 1.55 .. 1.95`,
    peak `Delta_norm = +0.6768` at `1.75`).
  - **Primary `tanh_asym` conjunction: DECISIVE `0/6` FAIL (all `5` `p_adj =
    1.0`):** `HY1 E_norm = +0.00046 [-0.00078, +0.00171]` (`16/40`), `HY2
    E_traj = -0.14622 [-0.22023, -0.07221]` (`14/40`, confirming the `O(1)`
    same-basin null eliminated PF-J22's weak-chaos artifact), `HY3 E_R2 =
    +0.13570 [-0.28475, +0.55614]` (`15/40`, `H_lin = -0.02911`), `HY4
    E_norm(50) = +0.00028 [-0.00067, +0.00122]` (`24/40`) / `P_persist =
    +0.00032 [-0.00071, +0.00136]` (`14/40`), `HY5 S_norm = +0.00025 [-0.00155,
    +0.00206]` (`23/40`).
  - **Scoped closeout (`R1`):** **No persistent coupling-transition hysteresis
    was detected in canonical `tanh_asym` within this tested `N = 80`,
    `win_scale = 0.05` grid.** Permanently closed for this tested grid with no
    retuning (without claiming strict mathematical reversibility outside this
    grid or below these effect bars).

**Changelog v16 (PF-J22 Coupling-Transition Hysteresis — `ASSAY INVALID / INCONCLUSIVE`, 2026-12-29):**
- **PF-J22 (`9bac259` amended pre-code GO protocol → `5f302b7` results; Dove
  results audit CONFIRMED `~1e-15`, `0` protocol drift, `deviations: []`,
  Jessica explicit yes at `20:19:58 PST` after Dove GO at `20:19:23 PST`; does
  NOT reopen PF-J14 or PF-J17–PF-J21):** Tested unbroken `UP → DOWN` coupling
  sweeps (`G_GRID = [0.20 .. 3.00]`, `13` plateaus, `L_dwell in {50, 200,
  1000}`) vs `1,000`-step zero-reset `STATIC` / `STATIC_PERT` across `4`
  matched `N = 80` substrates (`nnz(W) = 640`, `a = 0.50`, `win_scale = 0.20`,
  `960` MAC/step, `0` tuning) on fresh seeds `14201–14240` (`stream_base =
  1610000`).
- **Pre-registered verdict: `ASSAY INVALID (HY0 FAILED)` (`kill_switch_executed:
  false`):** Mandatory positive-control validity gate `HY0` on `sigmoid_pos_sym`
  cleared persistence (`0.694 >= 0.60`, `p <= 4.43e-11`, `36/40`) but missed
  the `+0.05` loop-integral bar (`S_norm = +0.02448 [+0.01899, +0.02998]`,
  `E_norm = +0.02448`, `E_traj = +0.02576`) due to `2`-point grid aliasing in
  `(1.366, 2.116)` plus `win_scale = 0.20` fold-smearing leaving only `g = 1.60`
  (`Delta_norm = +0.2493`) inside the bistable loop (raw `D2` showed `+0.12030`
  at `win_scale = 0.05`).
- **Strict governance & record hygiene:** Under `ASSAY INVALID`, **neither
  persistent hysteresis nor reversibility is claimed and nothing is concluded
  about `tanh_asym`** (`summary.json` raw `gates_passed: 2` carries no verdict
  and must never be quoted as `"2/7"`; diagnostic `D_chaos_init`, logged 1 step
  post-washout, indicated weak-chaos under-decorrelation of the `1e-6`-perturbed
  static twin at `g = 1.15..1.90`). Any follow-up requires a fresh standalone
  protocol and fresh disjoint seeds (`>= 15101`, PF-J23).

**Changelog v15 (PF-J21 Carrier Division by Length Scale Closeout + Dove `f22a5ed` Record Notes, 2026-12-29):**
- **PF-J21 (`f22a5ed` amended pre-code GO protocol → `b274d0a` results; `0`
  protocol drift, `deviations: []`, Dove `N1/N2/N3` notes recorded in
  `pf-j21-carrier-length-scale/README.md`; does NOT reopen PF-J14, PF-J17,
  PF-J18, PF-J19, or PF-J20):** First repo test of Paper 5's abstract discrete
  hop-distance (`d ∈ {0, 1, 2}`) and leak-rate carrier-role assignment on a toy
  simulated `N = 80`, `4`-module spatial ring (`nnz(W) = 640`, exact `1.000×`
  matched clocked MAC `1,120` substrate / `14,160` locked `1×` `fixed_kalman` /
  `1,440` `cont_nlms`, exact `82` cal evals/arm, strict spatial input locality,
  no scalar physical length-scale fitted) on fresh seeds `13101–13110` cal /
  `13201–13240` test (`stream_base = 1510000`).
- **Pre-registered primary FAILED (`0/7` passed: `CS1–CS6` and `HB` ALL
  triggered) → permanent kill-switch executed (no retuning):**
  - **Exact odd/even parity-symmetry root cause exposed by firewalled `G1`
    (`2,520` rows):** All 7 arms used zero bias (`b_0 = 0`) and odd activations
    (`tanh` / symmetric `clip(-10, 10)`), so negating `u → −u` strictly negated
    every state `h → −h`, whereas both nonlinear target components
    (`y_loc = tanh(2 u_m u_m')` at `d = 0` and `y_dist = tanh(2 u_0 u_2)` at
    `d = 2`) are strictly even. Every arm mean scored `R² ≤ −0.0069` on both
    nonlinear components (individual seed rows reach `+0.0216`), leaving only
    the linear slow archive (`1/3` target variance; `R² = 0.71–0.82`) solvable
    and capping composite `R²` near `~0.25`.
  - **Gate failures (`0/7` passed):** `CS1` (`carrier_hierarchy` `C1+C2 =
    0.2424 [0.2326, 0.2523] < 0.35`, `cl = 0.0`), `CS2` (beat 3 faster single
    carriers by `+0.0265` to `+0.0277 < +0.03`, lost to `single_slow_archive`
    `0.2508` by `−0.0084`, `12/40`), `CS3` (pure identical-graph nonlinearity
    swap `hier − inv = +0.0012 [−0.0004, +0.0027]`, `22/40`, `p = 0.1265`),
    `CS4` (hop-distance separation `hier − unsep = +0.0016 [−0.0008, +0.0041]`,
    `25/40`, `p = 0.1926`), `CS5` (untuned `C3 = 0.2255 < 0.30`; lost `−0.0282`
    `5/40` to `single_slow_archive` `0.2538`), `CS6` (online `fixed_kalman =
    0.1750 < 0.20`, lost `0/40` seeds to all 4 single-carrier baselines by
    `−0.0803` to `−0.0995`; `G3` `cont_nlms = 0.0265` vs `single_slow_archive
    0.2632`), and `HB` (`CS3 p_adj = 0.6325`, `CS4 = 0.7704`, others `1.0`).
  - **Firewalled `G2–G4`:** `G2` confirmed `λ = 1.0` was optimal for every arm;
    `G3` verified exact construction `mean_edge_dist = 0.2500` on `W_hier` /
    `W_ring1` vs `1.0154` on `W_global` (`nl_edge_dist_sum = 0.0` Arm 1 vs
    `160.0` Arms 2 & 4); `G4` logged zero clipping (`0.000000`) across all
    sub-banks and interior `q*`/`mu*` (lower `g_edge = 0.50` on the 4 archive
    arms).
  - **Clean closeout:** This tested zero-bias `4`-module `N = 80` discrete
    carrier-division grid is permanently closed with no retuning; Paper 5's
    physical carrier hierarchy remains Tier 3 (untested); v8 locked learning
    layer remains unchanged.

**Changelog v14 (PF-J20 Wider Spiking LIF Grid vs Matched-MAC `tanh` & `linear_ssm` + Papers 9–10 DOIs, 2026-12-29):**
- **Papers 9 & 10 published:** Paper 9 (*PF-J19 Retention-by-Freezing
  Ablation*) — Zenodo DOI `10.5281/zenodo.25770388`; Paper 10 (*PF-J20 Wider
  Spiking LIF Substrate Grid*) — Zenodo DOI `10.5281/zenodo.25775544` (Version
  v1, Dec 29, 2026).
- **PF-J20 (`9cad719` pre-code GO protocol → `8f82c33` results; Dove static code
  audit GO + independent bit-for-bit scratch rerun CONFIRMED 2026-12-30: `7/8`
  result files SHA-256 byte-identical, only `n_workers` & wall times differing
  in `run_info.json`, zero code fixes, zero protocol drift, `deviations: []`;
  does NOT reopen PF-J14, PF-J17, PF-J18, or PF-J19):** Direct
  follow-up to PF-J5's unshown hard-reset LIF grid (`g <= 2.25`), widening the
  gain grid `10.7×` (`G_LIF = [0.05..24.0]`), adding a `27`-point operating-point
  grid `(beta_m, v_rest, Win_scale)` and causal EWMA spike-trace centering, and
  matching `lif_wide_tuned`, `tanh_matched`, and `linear_ssm_matched` on exact
  `1.000×` clocked MAC (`1,120` substrate / `14,160` `fixed_kalman` / `1,440`
  `cont_nlms`) and calibration budget (`351` Part A + `5 + 5` online evals) on
  fresh seeds `12101–12110` cal / `12201–12240` test (`stream_base = 1410000`).
- **Pre-registered primary FAILED (`2/7` passed `P2, P3` only; `5/7` triggered
  `P1, P4, P5, P6, HB`) → permanent kill-switch executed (no retuning):**
  - **Narrow post-failure survival (`P2`, `P3` PASS — cannot rescue failed
    primary):** Widening DID uncover a real interior inverted-U peak on
    `D1 + D2` at `g* = 3.0` (`op* = {beta_m: 0.75, v_rest: 0.0, win_scale: 1.0}`,
    `g_edge = false`; `0.0614 → 0.1959 → 0.1134`; `Delta_low = +0.1345` `40/40`,
    `Delta_high = +0.0825` `31/40`, `p_adj = 7.56e-7`, `P2` PASS) and beat the
    PF-J5 extended-`g` control (`lif_pfj5_wide_g`, `0.1199`, `13`-eval treatment
    contrast) by `+0.0760 [+0.0631, +0.0889]` (`39/40`, `p_adj = 5.64e-14`,
    `P3` PASS).
  - **Three decisive failures (`P1, P5, P6`) plus single-seed `P4`/`HB`:**
    - `P1` FAIL: offline `D1 + D2` reached only **`0.1959 [0.1834, 0.2083]`**
      (`< 0.30` bar; `D1_white_d5 = 0.0544`, `D2_ar2_d5 = 0.3373`; fixed offline
      ridge `λ = 1.0` with no feature-scale sensitivity sweep), despite clean
      firing (`0.1981`) and low clipping (`0.009404 ≤ 0.01`).
    - `P4` & `HB` FAIL (single-seed outlier): untuned `D3_narma_nl` (`0.5775`,
      `80%` linear / `20%` nonlinear) cleared `≥ 0.20` and `Delta_low = +0.1963`
      (`40/40`), but severe `g = 24.0` overdrive (`60.7%` clip; seed `12240`
      `-10.8206`) widened `Delta_high`'s `t_39` CI across zero (`+0.4744
      [-0.0976, +1.0465]`, `38/40`, `p_adj = 0.1014`). Post-hoc non-rescuing
      check excluding seed `12240`: `+0.1934 [+0.1267, +0.2602]` (`37/39`).
    - `P5` FAIL: online `fixed_kalman` on `O1 + O2` collapsed to **`0.0040
      [-0.0032, +0.0113]`** (`< 0.20` bar; conditional on lower online grid
      edges `q* = 1e-5`, `mu* = 0.05`), beating `lif_pfj5_wide_g` (`-0.0242`)
      by `+0.0283` (`39/40`, `< +0.05` bar).
    - `P6` FAIL (`0/40` wins in ALL 4 cells): `lif_wide_tuned` trailed
      `tanh_matched` by **`-0.6809`** offline (`0.1959` vs `0.8767`) and
      **`-0.4263`** online (`0.0040` vs `0.4303`), and trailed
      `linear_ssm_matched` by **`-0.7979`** offline (`0.1959` vs `0.9937`) and
      **`-0.9335`** online (`0.0040` vs `0.9375`), all far below `-0.25`.
  - **Firewalled `F1–F4` (exploratory only):** `F1` subtractive reset added
    `+0.0267` at `g*` (`0.2225`; peak `0.2396` at `g = 2.0`), shorter
    `beta_z = 0.75` added `+0.0915` (`40/40`) while `beta_z = 0.97` lost
    `-0.2701`; `F2` centering added `+0.0108` offline, `+0.0284` Kalman, and
    `+0.0506` NLMS (`40/40`); `F3` showed `cont_nlms` (`0.0863`) beat
    `fixed_kalman` (`0.0040`, `40/40`) on LIF (algorithmic event-op proxy
    `606.77` sub ops/step = `0.542×` clocked MAC, not measured joules); `F4`
    confirmed large interior inverted-U peaks in both continuous baselines at
    `g* = 0.95` (`40/40`).
  - **Clean closeout:** **This tested hard-reset LIF grid** (`N = 80`, `10%`
    density, hard reset, fixed `beta_z = 0.90`, clocked MAC proxy) is closed
    for offline/online matched-MAC competitiveness on these toy benchmarks (no
    retuning); PF-J14/J17/J18/J19 kill-switches and v8 locked learning layer
    remain unchanged.

**Changelog v13 (PF-J19 Retention-by-Freezing Ablation + Dove bit-for-bit closeout + Paper 8 DOI, 2026-12-29):**
- **Paper 8 published:** *PF-J18 (`H6` Primary): Single-Episode Regime Switching
  on Toy Simulated `N = 80` Reservoirs* — Zenodo DOI `10.5281/zenodo.25768479`
  (pinned to Docs v12 `d73294d`).
- **PF-J19 (`cce7a5b` amended protocol → `3bad682` results; Dove exact
  byte-identical reproduction `max_abs_diff = 0.0`, zero protocol drift,
  zero leave-one-seed-out flips; does NOT reopen PF-J18 `Z1–Z6`):** Tested Paper 8
  §5.3's retention-by-freezing conjecture (`R_k = 1/max(p_k, 1e-3)` and
  `P_k[diag] += q_h * p_k` ON vs BOTH disabled `R_k = 1.0, P_k[diag] += q_h`)
  on 3 brand-new schedules (`R1–R3`, `1/3` equal-benchmark aggregate) and fresh
  seeds `11101–11110` cal / `11201–11240` test (`stream_base = 1310000`), with
  exact matched `9,808` MAC (`1.000×`), `4,994` floats (`1.000×`), and
  `73`-eval (`72`-unique) calibration budget across all 6 Hedge arms (`N_s = 48`),
  plus `two_n48_shared_kalman` (`N = 96`, `19,008` MAC `1.94×`, `48` cal evals —
  R1 budget asymmetry disclosed).
- **Pre-registered primary FAILED (`2/7` passed `M5, M6` only; `5/7` triggered
  `M1, M2, M3, M4, HB`) → permanent kill-switch executed (no retuning):**
  - **Specialist pair (`M1–M4` ALL FAILED):** Disabling both `R` and `P` scaling
    cost only `+0.0046 [+0.0013, +0.0078]` (`29/40`, `< +0.02` `M1` bar; `0.5111`
    vs `0.5065`), reversed on untuned `R2` (`-0.0071 [-0.0111, -0.0031]`, `14/40`,
    `M2` fail), reversed on return-transient `r2_return100` (`-0.0071`, `11/40`,
    `M3` fail), and cut off-regime weight drift by only `+0.1777` (`1.2421` vs
    `1.4199`, ratio `0.8748 ≥ 0.50`, `M4` fail). Unfrozen specialist Hedge
    (`0.5065`) retained `~91.5%` of Hedge's `+0.0536` margin over
    `two_n48_shared_kalman` (`0.4574`, subject to R1 budget disclosure). `r_only`
    (`0.5128`) slightly edged `freeze` (`-0.0017`), while `p_only` (`0.5009`)
    trailed `nofreeze` (`-0.0055`).
  - **Narrow post-failure observation on twin hybrids (`M5` PASS — cannot rescue
    failed primary):** Calibrated `R + P` freezing on twin 50/50 hybrids was
    associated with `+0.0213 [+0.0168, +0.0257]` (`36/40`, `p_adj = 3.30e-11`)
    and lower-`q` (`q = 1e-4` vs `1e-3`) weight preservation (`off_drift_norm =
    0.3081` vs `1.1768`, `r2_return100 = +0.3576` vs `+0.1106`; separately
    calibrated knobs, no twin-hybrid locked-knob `L1` check was run), yet frozen
    twin hybrids (`0.4878`) still lagged unfrozen specialists (`0.5065`).
  - **Firewalled `L1–L4`:** `L1` showed forcing `nofreeze` onto `freeze`'s high
    `q = 0.2` creates a `+0.0354` (`40/40`) artifact, `~87%` of which disappears
    once `nofreeze` calibrates its own `q = 0.01` (`+0.0046` primary; `+0.0067`
    at `nofreeze` knobs); `L3` (`N_s = 40`, `6,896` MAC) confirmed modest
    specialist freeze gain (`+0.0120`, `40/40`, still `< +0.02`).
  - **Clean closeout:** Retention-by-freezing conjecture is closed for this
    family with no retuning; PF-J18 (`Z1–Z6`) remains permanently closed;
    learning layer remains LOCKED from v8.

**Changelog v12 (PF-J18 Single-Episode Regime Switching + Dove bit-for-bit closeout + Paper 7 Erratum (g), 2026-12-29):**
- **PF-J18 (`9e07158` amended protocol → `d781fe5` results; Dove exact
  byte-identical reproduction `max_abs_diff = 0.0`, zero protocol drift,
  leave-one-seed-out stable):** Pre-registered `tanh`-only test of the
  PF-J16 `G3` / PF-J17 `J3` exploratory switching hint on three single-episode
  regime-switching streams (`S1` regular `4`-block, `S2` fast/inverted
  `8`-block, `S3` asymmetric-dwell `5`-block; `1/3` equal-benchmark aggregate)
  on fresh seeds `10101–10110` cal / `10201–10240` test (`stream_base =
  1210000`), with extended `q` grid `[1e-5..1.0]` and explicit switching-aware
  Fixed-Share Hedge baselines (`hedge_two_n40` at `0.52×` MAC / `0.52×` memory
  and `hedge_two_n56_isomac` at `0.996×` MAC / `1.00×` memory) plus
  `concat_n80_adapt_q` (`1.00×` MAC) and an `oracle_boundary_n80` ceiling.
- **Pre-registered primary FAILED (`1/7` passed `Z6` only; `6/7` triggered
  `Z1, Z2, Z3, Z4, Z5, HB`) → permanent kill-switch executed (no PF-J19
  retune):**
  - **What survived (narrowly):** `unrot_hybrid_50_50` (`0.4157` all-eq)
    passed `Z6` (`+0.0016 [-0.0012, +0.0044]` on broadband blocks vs
    `unrot_broadband_ortho`; `+0.0876 [+0.0777, +0.0975]` on harmonic blocks,
    `40/40`) and beat both pure `N = 80` specialists on `S1–S3` (`+0.0365` vs
    `unrot_harmonic_pure` `37/40`, below the `+0.05` `Z1` bar; `+0.0474` vs
    `unrot_broadband_ortho` `40/40`).
  - **Decisive refutation on toy `N = 80` switching benchmarks:**
    - `Z2` (`hedge_two_n40`, `6,896` MAC `0.52×`, `3,522` floats — HALF
      compute & memory, all 4 knobs interior `g=0.985, q=0.05, eta=0.5,
      alpha=0.01`): hybrid LOST **`-0.0832 [-0.0892, -0.0772]` (`0/40` seeds)**
      (`0.4157` vs `0.4989`; `S1 -0.0733`, `S2 -0.0786`, `S3 -0.0976`).
    - `Z3` (`hedge_two_n56_isomac`, `13,232` MAC `0.996×`, `6,722` floats —
      iso-MAC & iso-memory, `g = 0.995 [g_edge], q = 0.2`): hybrid LOST
      **`-0.0896 [-0.1056, -0.0736]` (`1/40` seeds)** (`0.4157` vs `0.5053`;
      `S1 -0.0812`, `S2 -0.0815`, `S3 -0.1061`).
    - `Z4` (`concat_n80_adapt_q`, `13,280` MAC `1.00×`, `g = 0.96, q = 0.001`):
      hybrid LOST **`-0.0147 [-0.0167, -0.0126]` (`1/40` seeds)**, breaching
      the `-0.01` non-inferiority margin (`0.4157` vs `0.4304`).
    - `Z5` (out-of-schedule `S2` & `S3`) and `HB` (`Z2 = Z3 = Z5 = 1.0`):
      both Hedge baselines crushed the hybrid on `S2` and `S3`.
    - Plausibly because separate specialist readouts avoid cross-regime weight
      overwriting (mechanism not directly tested), two smaller independent
      specialists combined by Fixed-Share Hedge beat a single monolithic
      `N = 80` hybrid readout by `+0.083 to +0.090` on these toy simulated
      `N = 80` benchmarks — even at half the compute and memory.
  - **Firewalled diagnostics (`K1–K3`, exploratory only):** Every primary and
    `K1` arm selected a strictly interior `q` (`q_edge = false` everywhere).
    `K1` independent `S1` calibration still failed `6/7` (`Z6` pass only);
    switching vs stationary `H1+H2` calibration helped `unrot_hybrid_50_50`
    (`+0.0182`) and `unrot_harmonic_pure` (`+0.0591`), with no significant
    difference for `unrot_broadband_ortho` (`+0.0006 [-0.0014, +0.0027],
    p = 0.539, 22/40`). `K2` trace-capped exponential-forgetting RLS
    (`lam = 0.992`, `lam_edge = false`, `19,680` MAC `1.48×`) scored `0.3286`,
    losing `-0.0871` to the hybrid and `-0.1767` to `hedge_two_n56_isomac`
    (plausibly because uniform forgetting hurts noisy harmonic filtering more
    than it helps switching; mechanism not directly tested).
  - **Clean closeout:** Under the pre-registered kill-switch, the single-reservoir
    hybrid switching hypothesis is permanently closed on these toy simulated
    `N = 80` benchmarks.
- **Paper 7 Erratum (g) & DOIs applied:** Added Paper 6 (`10.5281/zenodo.25734428`)
  and Paper 7 (`10.5281/zenodo.25751713`) DOIs; removed the 3 unverified
  external calibration-seed numbers from PF-J16/v10 docs (pointing strictly to
  PF-J17's committed test-seed `J1`/`J2` CSVs); narrowed `J2` `H5` wording so
  unrotated `2×2` `tanh` beats dense `Q` across all 3 topologies on `H1–H4`
  and on `H5` for `broadband_ortho` (`+0.0395`) and `hybrid_50_50` (`+0.0454`),
  with `harmonic_pure` `H5` `+0.0032 [-0.0001, +0.0065], p = 0.0549` (n.s.).
- **Learning layer remains LOCKED from v8** (zero changes to PF-J14
  kill-switch or Tier 1 `1×`/`O(N)` Pareto frontier).

**Changelog v11 (PF-J17 Matched-Basis Unrotated `2×2` `tanh` Hybrid + Dove bit-for-bit closeout, 2026-12-29):**
- **PF-J17 (`ca896b7` amended protocol → `4c843ae` results; Dove exact
  byte-identical reproduction `max_abs_diff = 0.0`, zero drift, zero README
  overstatements, leave-one-seed-out stable):** Decisive apples-to-apples
  `tanh`-only basis check on the locked v8 `1×` `fixed_kalman` readout
  (NOT a PF-J14 continuation). Placed all 5 recurrent arms on unrotated
  `2×2` block-diagonal `W = B(theta)` (`nnz = 160`, `13,280` MAC `1.00×`,
  `6,720` floats) with slot-aligned `W_in` pairing and Dove-verified
  `excl = 0.080` backbone exclusion on fresh seeds `9201–9240`
  (`stream_base = 1110000`).
- **Pre-registered primary FAILED (`3/8` passed `Y1, Y4, Y5`; `5/8`
  triggered `Y2, Y3, Y6, Y7, HB`) → clean no-retune closeout executed:**
  - **What survived (narrowly):** `unrot_hybrid_50_50` preserved broadband
    `H5` (`+0.0016` vs `unrot_broadband_ortho`, `+0.4935` vs
    `unrot_harmonic_pure`), modestly beat `unrot_broadband_ortho` on `H1`
    (`+0.0276`) and `H3` (`+0.0482`), and beat the 80-tap `tanh` FIR on
    noisy `H3` (`+0.1432` at `0.68×` FIR MAC).
  - **What failed & closed cleanly:** Failed `Y6` (`-0.0417` `[-0.0490,
    -0.0344]` below the unrotated 50/50 chord on `H3`, `3/40` — below the
    chord on all 4 SNR blocks; and still `-0.0050` `[-0.0123, +0.0024]` at
    exact symmetric shared `(g = 0.920, q = 0.0001)` in firewalled `J1`,
    failing `6/8`), failed `Y2` (`+0.0482 < +0.10`), failed `Y3`
    (`+0.0263 < +0.03`), failed `Y7` (`H4` shift `+0.0060`, `[-0.0011,
    +0.0130]` straddling 0), failed `HB` (`Y7 p_adj = 0.187`, `Y6 = 1.0`),
    and still lost to `tanh` FIR on clean `H1` (`-0.1218`) and firewalled
    `J4 cont_nlms H3` (`-0.1784`).
  - **Firewalled diagnostics (`J2–J3`, exploratory only):** `J2` confirmed
    on fresh test seeds `9201–9240` that unrotated `2×2` `tanh` beats dense
    `Q B Q^T` across all three topologies on `H1–H4` (`+0.0592` to `+0.0888`
    on `H3`) and on `H5` for `broadband_ortho` (`+0.0395`) and `hybrid_50_50`
    (`+0.0454`) — with `harmonic_pure` `H5` `+0.0032 [-0.0001, +0.0065]`,
    `p = 0.0549` (n.s.) — at `1/40` reservoir MAC. `J3` (`H6` single-episode
    alternating switch) beat both pure arms and the chord (`+0.0687`, `40/40`)
    — exploratory hint only, subsequently tested and refuted against
    Fixed-Share Hedge in PF-J18.
  - **Clean closeout:** PF-J16's linear above-chord result (direct-sum
    feature union + diminishing returns, not synergy) does NOT carry over
    to standard `tanh` (`W_in = 0.5 N(0,1)`) even in the matched unrotated
    `2×2` basis. Under the no-retune rule, the `H1–H5` `tanh` hybrid
    question is cleanly closed.
- **Learning layer remains LOCKED from v8** (zero changes to PF-J14
  kill-switch or Tier 1 `1×`/`O(N)` Pareto frontier).

**Changelog v10 (PF-J16 Hybrid Eigen-Spectrum + Dove bit-for-bit audit, 2026-12-29):**
- Dense `hybrid_50_50` (`Q B_hyb50 Q^T`, `d7efe2e → b877684`, Dove exact
  byte-identical `max_abs_diff = 0.0`) eliminated PF-J15's broadband `H5`
  collapse in both classes (`-0.0029` `tanh`, `-0.0266` `linear_res` vs
  `broadband_ortho`) and passed every gate `X1–X7` and per-class Holm
  (`max p_adj = 1.96e-6`) in `linear_res` (`H3 +0.0374` above the 50/50
  chord via exact direct-sum feature union + diminishing returns, NOT
  cross-mode synergy; also beat linear FIR `+0.0340` under `G4 cont_nlms`),
  while dense `tanh` failed `X6` (`-0.0413`), `X7` (`-0.0118`), and pooled
  `HB` (`X6 p = 1.0`), sat below `X2/X3` pooled floors alone, and lost `H1`
  (`-0.1541`) and `G4 H3` (`-0.1969`) to `tanh` FIR. Firewalled `G1`
  indicated a general `tanh` unrotated-`2×2` basis advantage (confirmed on
  fresh PF-J17 test seeds in committed `J2`, and tested apples-to-apples
  in PF-J17).

**Changelog v9 (PF-J15 Harmonic Resonance + Dove bit-for-bit audit, 2026-12-28):**
Pure narrowband `harmonic_bank` cleared `W1–W5` (`+0.3361` `H3` vs
`broadband_ortho`, `+0.3320` vs FIR, `p_holm < 1e-15`) under `fixed_kalman`
but failed `W6` via severe broadband `H5` collapse (`-0.4205` `tanh`,
`-0.7928` `linear_res`), lost `H1` to `tanh` FIR (`-0.0570`), and lost
`F3 cont_nlms H3` to FIR (`-0.0729`).

**Changelog v8 (PF-J14 kill-switch + Dove bit-for-bit audit, 2026-12-28):**
Permanently retired `3×` per-channel `P_d` decoupled Kalman and `25:1`
asymmetric EWMA after PF-J14 failed `4/9` (`V1, V3, V5, V8`); locked Tier 1
learning layer to `fixed_kalman` / symmetric `adaptive_floor1` / symmetric
`shared_qr` + `cont_nlms`.

**Changelog v7 / v6 / v5 / v4 / v3 / v2 (PF-J4..PF-J13, 2026-12-27–28):**
Demoted PF-J13 `3×` decoupled Kalman (`4/8` fail); verified 3D MIMO
`cont_nlms` `O(N)` Pareto (`94.3%` at `10.2%` MAC, PF-J12); falsified
gated Kalman (PF-J6, PF-J11) and MAD+Huber (PF-J4); verified `linear_ssm`
edge-of-stability transfer (PF-J5); narrowed `selective_bare` strictly to
1D stationary/efficiency vs its ungated trace-cap twin; spiking LIF unshown.

**Framing (Ananta / ChatGPT, adopted by Jessica 2026-12-27):** We are not
searching for a mythical perfect intelligence. We are searching for the
statistically optimal configuration supported by experimental evidence.

**Honest line (standing, Jessica 2026-12-25):** Patterned Flow is a serious,
testable question with stated falsifiers and an honest map/territory limit.
It is not proven. This architecture is an engineering hypothesis assembled
from small-model evidence, not a claim about consciousness, and not yet
evidence about large-scale AI systems.

---

## 1. Epistemic tiers — Final Series Ledger (PF-J1..PF-J21)

| Tier | Meaning | Members in v15 (Series Closeout) |
|---|---|---|
| **1. Tested (LOCKED)** | Survived pre-registered or adversarial tests in our repo, within stated scope | **Substrates:** below-edge / edge-of-stability broadband recurrent reservoirs (`tanh` + `linear_ssm`, 1D & 3D MIMO; recurrence necessary, specific wiring not); **harmonic narrowband specialist** (`fixed_kalman`, PF-J15: `+0.336` `H3` vs broadband, collapses `-0.42 / -0.79` on `H5`); **50/50 hybrid eigen-spectrum (`linear_res`, PF-J16)** eliminates PF-J15's `H5` collapse in both classes and clears all `X1–X7` + Holm (`max p_adj = 1.96e-6`) in `linear_res` via exact direct-sum feature union + diminishing returns (NOT synergy; also beats FIR `+0.034` under `G4 cont_nlms`), whereas **`tanh` 50/50 hybrid FAILS above-chord (`H3`) and `H4` symmetry even in the matched unrotated `2×2` basis (PF-J16 + PF-J17 no-retune closeout)** (keeps broadband `H5`, beats `tanh` FIR on noisy `H3`, loses clean `H1` and `cont_nlms H3` to `tanh` FIR); **single-episode switching & retention ablation (PF-J18 + PF-J19):** two smaller independent unrotated `tanh` specialists combined by **Fixed-Share Hedge** beat the monolithic `N = 80` `unrot_hybrid_50_50` (`+0.0832` at `0.52×` MAC, `+0.0896` at `0.996×` MAC across `S1–S3`, PF-J18), AND PF-J19 (`R1–R3`, `N_s = 48`, matched `9,808` MAC & `73`/`72` cal budget) showed that **specialist `R + P` freezing is NOT the main driver** (`+0.0046`, failing `M1–M4` & `HB`; unfrozen specialist Hedge `0.5065` keeps `~91.5%` of the margin over `two_n48_shared_kalman` `0.4574`, subject to R1 budget disclosure); **wider spiking LIF substrate (PF-J20, Paper 10 DOI `10.5281/zenodo.25775544`):** confirmed a real interior inverted-U on `D1 + D2` at `g* = 3.0` (`P2`, `P3` PASS), **but failed `P1, P4, P5, P6, HB` (`2/7` passed)** — trailing matched-MAC `tanh` and `linear_ssm` by `-0.43` to `-0.93` `R²` (`0/40` seeds in all 4 cells) and collapsing online under `fixed_kalman` (`0.0040`); **discrete carrier-division spatial ring (PF-J21):** **FAILED `0/7` gates (`CS1–CS6` & `HB`)** under zero-bias odd/even parity symmetry (`G1`: every arm mean scored `≤ −0.0069` on even-parity nonlinear `y_loc`/`y_dist`, individual seed rows up to `+0.0216`, leaving only the slow archive solvable and letting `single_slow_archive` win offline `0.2508` and online `0.2746`). **LOCKED `1×`/`O(N)` learning layer:** `fixed_kalman` (`~14.2k` MAC — abrupt drift, post-shock, colored noise), symmetric `adaptive_floor1` / symmetric `shared_qr` (`~14.2k–15.2k` MAC — i.i.d. amplitude/noise stress; PF-J13 `shared_qr` beat `af1` `40/40` seeds), and **`cont_nlms`** (`~1.44k` total / `324` readout MAC — cross-class 3D MIMO `O(N)` Pareto anchor at `94%–95%` eq R², `#1` post-shock with zero `R` hysteresis; tanh-scoped in 1D delay); `selective_bare` strictly 1D-delay stationary/efficiency niche vs its ungated trace-cap twin. **PERMANENTLY RETIRED / CLOSED / EXCLUDED:** tested zero-bias `4`-module `N = 80` discrete carrier-division grid (PF-J21 kill-switch), tested `N = 80` discrete-time hard-reset spiking LIF grid for matched-MAC competitiveness (PF-J5 + PF-J20 kill-switch), `3×` per-channel `P_d` decoupled Kalman (PF-J13 + PF-J14 kill-switch), `25:1` asymmetric EWMA (PF-J14), gated Kalman (PF-J6, PF-J11), `H1–H5` `tanh` hybrid above-chord / symmetry hypothesis (PF-J16 + PF-J17 no-retune closeout), single-reservoir `tanh` hybrid switching claim on toy `N = 80` benchmarks (PF-J18 kill-switch), specialist retention-by-freezing conjecture for Fixed-Share Hedge (PF-J19 kill-switch), MIMO trace-cap RLS on `W*` shifts (PF-J12..J14), MAD+Huber, surprise-as-special, dynamic gain, and recovery-speed advantage |
| **2. Candidate** | Exploratory findings or untested next-step mechanisms requiring fresh pre-registration | General unrotated `2×2` `tanh` efficiency (`1/40` res. MAC, `J2` diagnostic); parity-broken (nonzero bias / odd-target) multi-carrier ring; structured/low-rank `P` low-compute Kalman; label-free error proxy |
| **3. Hypothesis** | Quantitative argument in papers, not repo-tested on physical carriers | Physical carrier division by length scale (§5, Paper 5; PF-J21 tested only an abstract zero-bias toy ring and failed `0/7`) |
| **4. Principle** | Normative design commitment, not a measured result | Consent / incentives interface (§6, Paper 4) |

No sentence in this document may borrow Tier 1 authority for a Tier 2–4
claim. Where a claim is conditional, the condition sits beside the claim.

**Scope of all Tier 1 evidence:** `N = 60–120` (PF-J6..J21: `N = 80`, plus
PF-J18 `2×40` / `2×56` and PF-J19 `2×48` / `N = 96` / `2×40` Hedge & shared
pairs) recurrent `tanh`, `linear_ssm`, unleaked `linear_res`, discrete-time
spiking LIF, and `4`-module ring substrates on (a) 1D scalar delay-memory
(`B1–B5`, `D1–D3`, `O1–O2`), (b) 3D MIMO coupled VAR(2) + Lorenz-63 (`M1–M5`,
`N1–N6`), (c) 1D modulated multi-tone / AR(2) streams (`H1–H6`), (d) 1D
single-episode alternating harmonic/broadband switching streams (`S1–S3`,
`R1–R3`), and (e) `4`-channel spatial-ring multi-scale streams (`C1–C3`,
`O1–O2`), 100% supervised error evaluation, MAC proxy (and algorithmic
event-op / ring edge-distance proxies in PF-J20 `F3` / PF-J21 `G3`, not
measured joules). Large-scale networks, real hardware/joules, physical
carriers, and unsupervised gating remain untested.

```
        ┌─────────────────────────────────────────────────────┐
        │  TIER 4 PRINCIPLE — consent / incentives interface  │
        │  (veto, opt-out, audit; cooperation must pay)       │
        └──────────────────────▲──────────────────────────────┘
        ┌──────────────────────┴──────────────────────────────┐
        │  TIER 3 HYPOTHESIS — physical carrier division (§5) │
        │  chemistry: archive  electricity: thought           │
        │  light: distance     (germanium seam; untested)     │
        └──────────────────────▲──────────────────────────────┘
        ┌──────────────────────┴──────────────────────────────┐
        │  TIER 1 LOCKED — learning layer (PF-J4..PF-J14)     │
        │  • 1× Kalman: fixed_kalman (drift & colored noise)  │
        │    + sym adaptive_floor1 / sym shared_qr (i.i.d.)   │
        │  • O(N) Pareto: cont_nlms (1.44k MAC; 94-95% eq R²; │
        │    #1 post-shock, zero R hysteresis)                │
        │  • RETIRED: 3× per-ch Q+R (PF-J14 kill-switch),     │
        │    25:1 asym EWMA, gated Kalman, MIMO trace-cap RLS │
        └──────────────────────▲──────────────────────────────┘
        ┌──────────────────────┴──────────────────────────────┐
        │  TIER 1 TESTED — substrates & rings (PF-J1..J21)    │
        │  • Broadband generalist (tanh & linear_ssm)         │
        │  • Pure harmonic specialist (PF-J15: +0.336 H3,     │
        │    -0.61 H5 collapse under fixed_kalman)            │
        │  • 50/50 hybrid (PF-J16–J17): fixes H5 in BOTH;     │
        │    linear_res clears X1–X7 (direct-sum union);      │
        │    tanh FAILS chord/H4 even unrotated (CLOSED)      │
        │  • Switching & ablation (PF-J18–J19): 2-specialist  │
        │    Hedge beats single hybrid (PF-J18 CLOSED); R+P   │
        │    freezing NOT main driver (PF-J19 CLOSED)         │
        │  • Spiking LIF (PF-J20): interior inverted-U at     │
        │    g*=3.0 (P2/P3), but FAILS P1/P4/P5/P6/HB (CLOSED)│
        │  • Carrier ring (PF-J21): 0/7 FAIL (G1 odd/even     │
        │    parity collapse; single_slow_archive won; CLOSED)│
        └─────────────────────────────────────────────────────┘
```

---

## 2. Tier 1 — Substrate: Generalist, Narrowband Specialist, Hybrid, Switching, and Spiking LIF

- **Broadband generalist (`tanh` + `linear_ssm`):**
  - `tanh`: `x_t = tanh(g · W x_{t-1} + W_in u_t)` (`g = 0.981` in PF-J6..J14).
    Leads `linear_ssm` on chaotic nonlinear 3D Lorenz-63; handles broadband
    AR(2) cleanly (`H5 = 0.905` dense orthogonal, `0.943` unrotated `2×2`).
  - `linear_ssm`: `x_t = clip(0.5 x_{t-1} + 0.5 (W x_{t-1} + W_in u_t), -10, 10)`
    (`clip_frac ≈ 0.038%–0.124%`). Edges `tanh` on linear-dominated VAR(2).
  - Narrowed coupling claim: below-edge in `tanh`, near stability edge
    (`g = 1.0`) in `linear_ssm`; recurrence necessary, specific wiring not.
  - **Discrete-time hard-reset spiking LIF (PF-J5 + PF-J20 — CLOSED):**
    Widening the gain grid `10.7×` (`G_LIF = [0.05..24.0]`) plus tuning
    `(beta_m, v_rest, Win_scale)` and causal trace centering uncovered a real
    interior inverted-U on `D1 + D2` at `g* = 3.0` (`0.0614 → 0.1959 → 0.1134`,
    `P2`, `P3` PASS), **but failed `P1, P4, P5, P6, HB` (`2/7` passed)** —
    scoring only `0.1959` offline (`D1 = 0.0544`), collapsing online under
    `fixed_kalman` (`0.0040`), and losing `0/40` seeds across all 4 matched-MAC
    `P6` cells against `tanh_matched` (`-0.6809` off / `-0.4263` onl) and
    `linear_ssm_matched` (`-0.7979` off / `-0.9335` onl). Permanently closed
    for this family under PF-J20's kill-switch (no retuning).
- **Harmonic narrowband specialist (PF-J15, narrowed):**
  - Concentrating orthogonal `2×2` eigen-pairs around `[1, 2, 3, 4] * omega_0`
    delivers massive noise rejection on frequency-matched harmonic signals
    under `fixed_kalman` (`H3 +0.3361` vs iso-MAC `broadband_ortho`, `+0.3320`
    vs class-matched 80-tap FIR, zero `linear_res` clipping violations),
    at the direct cost of broadband AR(2) collapse (`H5`: `-0.4205` `tanh`,
    `-0.7928` `linear_res`, failing `W6`) and no `cont_nlms` readout
    generality (`F3 -0.0729` vs FIR).
- **50/50 hybrid eigen-spectrum (PF-J16 + PF-J17 — final clean split):**
  - **In `linear_res` (PF-J16):** 20 harmonic + 20 `excl = 0.080 rad`
    backbone pairs eliminate PF-J15's broadband `H5` collapse (`-0.0266` vs
    `broadband_ortho`), pass every pre-registered gate `X1–X7` and per-class
    Holm (`max p_adj = 1.96e-6`), beat the 50/50 specialist chord on `H3`
    (`+0.0374`) strictly via exact direct-sum feature union + diminishing
    returns (NOT cross-mode synergy), and beat linear FIR even under
    `G4 cont_nlms` (`+0.0340`, `37/40`).
  - **In `tanh` (PF-J16 dense-`Q` + PF-J17 matched unrotated `2×2` — CLOSED):**
    Preserves broadband `H5` (`-0.0029` dense, `+0.0016` unrotated vs
    broadband), modestly beats broadband on `H1` (`+0.0276` unrotated) and
    `H3` (`+0.0482`), and beats `tanh` FIR on noisy `H3` (`+0.1432`), **but
    FAILS to beat the specialist chord on `H3` in BOTH bases (`-0.0413`
    dense; `-0.0417` unrotated per-arm, `-0.0050` unrotated shared `(g, q)`),
    FAILS `Y2`, `Y3`, `Y7` (`H4` shift `+0.0060`), and `HB`, and loses clean
    `H1` (`-0.1218`) and `J4 cont_nlms H3` (`-0.1784`) to `tanh` FIR.**
    Unrotated `2×2` `tanh` lifts all three topologies broadly on `H1–H4` and
    broadband/hybrid on `H5` (`J2`), so it does not rescue the hybrid-vs-chord
    gap. Question cleanly closed under PF-J17's no-retune rule.
- **Single-episode regime switching (PF-J18 — monolithic hybrid CLOSED) & retention-by-freezing ablation (PF-J19 — conjecture CLOSED):**
  - **PF-J18 (`S1–S3`, `tanh`, seeds `10201–10240`, Paper 8 DOI `10.5281/zenodo.25768479`):**
    `unrot_hybrid_50_50` (`0.4157`) passed `Z6` only (`1/7`), losing decisively
    to two smaller independent specialists combined by Fixed-Share Hedge:
    `-0.0832` (`0/40`, `Z2`) vs `hedge_two_n40` (`0.4989`, `6,896` MAC `0.52×`)
    and `-0.0896` (`1/40`, `Z3`) vs `hedge_two_n56_isomac` (`0.5053`, `13,232`
    MAC `0.996×`), and `-0.0147` (`1/40`, `Z4`) vs `concat_n80_adapt_q`
    (`0.4304`). Permanently closed under PF-J18's kill-switch.
  - **PF-J19 (`R1–R3`, `tanh`, seeds `11201–11240`, does NOT reopen `Z1–Z6`):**
    Directly tested Paper 8 §5.3's retention-by-freezing conjecture at exact
    `9,808` MAC (`1.000×`) and matched `73`-eval (`72`-unique) calibration
    budget (`N_s = 48`). **Primary FAILED (`2/7` passed `M5, M6`; `M1–M4, HB`
    failed) → permanent kill-switch executed:** on specialist pairs, disabling
    both `R` and `P` scaling cost only `+0.0046` (`M1` fail), reversed on
    untuned `R2` (`-0.0071`, `M2` fail) and `r2_return100` (`-0.0071`, `M3`
    fail), and cut off-regime weight drift by only `+0.1777` (ratio `0.875`,
    `M4` fail). Unfrozen specialist Hedge (`0.5065`) retained `~91.5%` of the
    `+0.0536` margin over `two_n48_shared_kalman` (`0.4574`, subject to R1
    budget disclosure). On twin 50/50 hybrids (`M5` PASS), calibrated `R + P`
    freezing was associated with `+0.0213` (`36/40`) and lower-`q` weight
    preservation (`drift 0.3081` vs `1.1768`; separately calibrated knobs, no
    twin-hybrid `L1` locked-knob check was run), yet frozen twin hybrids
    (`0.4878`) still lagged unfrozen specialists (`0.5065`).

---

## 3. Tier 1 — LOCKED Learning Layer (PF-J4..PF-J14 Final Configuration)

1. **`1×`-MAC Continuous Kalman (`~14.2k–15.2k` MAC/step, `~6.6k–6.9k` floats):**
   - **`fixed_kalman` (`14,158` MAC):** Default under abrupt combined concept
     drift (`N3`), post-shock recovery (`0.7120`), colored AR(1) observation
     noise (`N6: 0.7732`, `40/40`), and resonant narrowband filtering (PF-J15).
     Zero variance-EWMA hysteresis.
   - **Symmetric `adaptive_floor1` / symmetric `shared_qr` (`14,166` /
     `15,223` MAC):** Preferred specifically under pure i.i.d. amplitude or
     observation-noise shocks (`N4`, `M3`, `M5`, `B3`, `B5`). PF-J13's
     *symmetric* `shared_qr` beat `adaptive_floor1` `40/40` seeds at `1.07×`
     MAC without asymmetric `N3` collapse.
2. **`O(N)` Pareto Anchor (`cont_nlms`, `1,442–1,447` total / `324` readout MAC, `240` floats):**
   - Cross-class 3D MIMO workhorse: **`94.3%`** all-bench R² (PF-J12) and
     **`94.1%–94.8%`** equal-block R² (PF-J13/J14) at `~10%` of `1×` Kalman
     MAC (`2.5%` readout MAC), and **`#1` post-shock recovery (`0.7168`)**
     with zero hysteresis. Tanh-scoped in 1D delay (PF-J5); weaker on severe
     i.i.d. noise (`N4 ch0`) and resonant narrowband FIR comparisons (`F3`).
3. **Permanently Retired / Excluded:** `3×` per-channel `P_d` decoupled
   Kalman (PF-J14 kill-switch), `25:1` asymmetric EWMA (PF-J14), gated
   Kalman (PF-J6, PF-J11), and MIMO trace-cap RLS on `W*` shifts
   (PF-J12..J14; retained solely as a 1D-delay stationary/efficiency niche).

### 3.1 Mandatory compute, supervision & reporting accounting
- Full MAC/step + readout-only MAC + `memory_floats` disclosed; 100% error
  supervision disclosed; seed-clustered `n = 40` `t_39` CIs + Holm-Bonferroni
  when testing multiple directional gates; standalone public `PROTOCOL.md`
  commit before code/runs.

---

## 4. (Reserved — carrier/interface in §5–§6)

## 5. Tier 3 Hypothesis — physical carrier division by length scale

Paper 5, *The Carrier Hierarchy* (DOI `10.5281/zenodo.25670601`). **Physical
carriers remain untested in this repo.** Design compass only (chemistry:
archive; electricity: local nonlinear switching/memory; light:
distance/bandwidth; germanium: monolithic CMOS optoelectronic seam). PF-J21
tested only an abstract zero-bias discrete hop/timescale role assignment on a
toy `N = 80` spatial ring and failed `0/7` under odd/even parity symmetry
(closed in Section 7). Interface contracts remain required before load-bearing;
Paper 5 P1–P5 / F1–F4 stand; quantum/quartz held.

## 6. Tier 4 Principle — consent / incentives interface (governance)

Freakonomics lens; Paper 4, *The Resonance Layer* (DOI
`10.5281/zenodo.25644307`). **Normative commitment, not measured result.**
Granular consent, non-punitive veto/opt-out, aligned incentives with
disclosed conflicts, and inspectable audit trail.

---

## 7. Complete Exclusion / Retirement / Narrowing Ledger (PF-J1..PF-J21)

| Mechanism | Verdict | Evidence |
|---|---|---|
| Pure dynamic gain | **Falsified** (Paper 4 F4) | Δ = −0.0036 ns; corrected-oracle −0.252, 0/30 |
| Surprise timing as *special* | **Narrowed away** | PF-J3 J1: fixed threshold beat surprise 40/40 |
| MAD+Huber combined gate | **Falsified (PF-J4)** | −0.157 vs bare, 0/40; double-damping |
| Bare-gated fixed Kalman | **Falsified (PF-J6)** | −0.050 vs continuous (5/320) |
| Unfloored `scalenorm` adaptive R | **Falsified (PF-J9)** | −0.0012 vs plain adaptive pooled |
| Gated `floor1` Kalman (bare & EWMA) | **Falsified (PF-J11)** | S1–S8 failed (−0.0289, 0/40); EWMA failed (−0.0393); nogap fails S1/S5 |
| Error-only `R_t` under combined drift+noise | **Falsified (PF-J12 Dove)** | Collapses `-0.5677` eq-block on `linear_ssm` `M3+W*`; `-0.0932` clean `ch2` |
| `3×` per-channel `Q+R` decoupled Kalman | **PERMANENTLY RETIRED (PF-J13 + PF-J14 kill-switch)** | PF-J13 `4/8` fail; PF-J14 `4/9` fail (`V1 -0.1019`, `V5 -0.4107`, `V8.4` Lorenz residual `Q/q = 3.54–4.82`, `E3` colored `-0.0392`); beaten on `stress_eq` by `1×` `fixed_kalman` |
| `25:1` asymmetric variance EWMA | **RETIRED (PF-J14)** | Over-inflates `N3` blk3 `R = 44–54`; wrecks `shared_qr` (`-0.1142` `N3_eq` vs `af1`) |
| Broadband-safe pure harmonic resonance | **Primary conjunction FALLS (PF-J15 `W6`)** | Collapses `-0.4205` `tanh` / `-0.7928` `linear_res` on `H5` AR(2); loses `H1` to `tanh` FIR `-0.0570`; loses `H3` to FIR under `cont_nlms` `-0.0729` (narrowband `fixed_kalman` specialist only) |
| `tanh` 50/50 hybrid above specialist chord (`H1–H5`, dense & unrotated `2×2`) | **CLOSED — Primary FAILED (PF-J16 `X6, X7, HB`; PF-J17 `Y2, Y3, Y6, Y7, HB`, no-retune closeout)** | Preserves `H5`, beats `tanh` FIR on `H3` (`+0.1432`), but fails to beat the specialist chord on `H3` in BOTH bases (dense `-0.0413`; unrotated `-0.0417` per-arm, `-0.0050` shared `(g, q)` in `J1`), fails `Y2/Y3/Y7/HB`, and loses clean `H1` (`-0.1218`) & `J4 cont_nlms H3` (`-0.1784`) to `tanh` FIR |
| Single-reservoir `tanh` hybrid switching (`S1–S3`, toy `N = 80`) | **PERMANENTLY CLOSED — Primary FAILED (`1/7`, PF-J18 kill-switch)** | Passes `Z6` only; fails `Z1–Z5` & `HB`: loses **`-0.0832` (`0/40`)** to half-compute Fixed-Share Hedge (`hedge_two_n40`, `0.52×` MAC/memory), **`-0.0896` (`1/40`)** to iso-MAC `hedge_two_n56_isomac` (`0.996×` MAC), and `-0.0147` (`1/40`) to `concat_n80_adapt_q`; `K1` fails `6/7`; `K2` forgetting RLS scores `0.3286` (`-0.0871` vs hybrid) |
| Specialist retention-by-freezing (`R + P` scaling) as main Fixed-Share Hedge driver (`R1–R3`, toy `N_s = 48 / 40`) | **PERMANENTLY CLOSED — Primary FAILED (`2/7`, PF-J19 kill-switch, Paper 9 `10.5281/zenodo.25770388`)** | Passes `M5, M6` only; fails `M1–M4` & `HB`: disabling both `R` and `P` scaling costs only `+0.0046` (`29/40`, `< +0.02`), reverses on `R2` (`-0.0071`) and `r2_return100` (`-0.0071`), and cuts drift only `12.5%` (ratio `0.875`); unfrozen specialist Hedge (`0.5065`) keeps `~91.5%` of the margin over `two_n48_shared_kalman` (`0.4574`, R1 budget note); `r_only` (`0.5128`) slightly edges `freeze` (`-0.0017`) |
| Tested hard-reset spiking LIF grid (`D1–D3`, `O1–O2`, toy `N = 80`, `10%` density, fixed `beta_z = 0.90`, matched MAC) | **PERMANENTLY CLOSED — Primary FAILED (`2/7`, PF-J5 + PF-J20 kill-switch, Paper 10 `10.5281/zenodo.25775544`)** | Passes `P2` (interior inverted-U at `g* = 3.0`: `+0.1345` low / `+0.0825` high) & `P3` (`+0.0760` vs `lif_pfj5_wide_g`) only; fails 3 decisive gates (`P1` `0.1959 < 0.30`; `P5` `fixed_kalman = 0.0040`, lower grid edges `q*=1e-5, mu*=0.05`; `P6` `0/40` all 4 cells: `-0.6809`/`-0.4263` vs `tanh_matched`, `-0.7979`/`-0.9335` vs `linear_ssm_matched`) + single-seed `P4`/`HB` (`g = 24.0` outlier seed `12240`) |
| Tested zero-bias `4`-module `N = 80` discrete carrier-division spatial ring (`C1–C3`, `O1–O2`, matched MAC) | **PERMANENTLY CLOSED — Primary FAILED (`0/7`, PF-J21 kill-switch)** | All 7 gates (`CS1–CS6`, `HB`) triggered; firewalled `G1` exposed exact odd/even parity-symmetry collapse (`b_0 = 0` + odd activations vs even-parity `y_loc`/`y_dist` -> arm-mean `R² ≤ −0.0069` across all 7 arms; individual seed rows reach `+0.0216`), leaving only the slow archive solvable: `carrier_hierarchy` `C1+C2 = 0.2424 < 0.35`, lost to `single_slow_archive` (`0.2508` off, `0.2538` C3, `0.2746` Kal vs `0.1750`, `0.2632` NLMS vs `0.0265`), no `CS3` swap (`+0.0012` ns) or `CS4` separation (`+0.0016` ns) gain |
| Coupling-transition hysteresis (`tanh_asym`, `G_GRID = [0.20..3.00]`, `win_scale = 0.20`) | **ASSAY INVALID / INCONCLUSIVE (PF-J22 `HY0` failed; no claim either way)** | `sigmoid_pos_sym` positive control cleared persistence (`0.694 >= 0.60`, `p <= 4.43e-11`, `36/40`) but missed `+0.05` (`+0.02448`) due to `2`-point grid aliasing + `win_scale = 0.20` fold-smearing; `kill_switch_executed: false`; nothing concluded on `tanh_asym` (`summary.json` `gates_passed: 2` carries no verdict) |
| Persistent coupling-transition hysteresis in canonical `tanh_asym` (`N = 80`, `K = 19` over `[0.20..3.00]`, `win_scale = 0.05`, `a = 0.50`) | **PERMANENTLY CLOSED — Primary FAILED (`1/7`: `HY0` VALID `40/40`, `tanh_asym` `0/6`, PF-J23 kill-switch)** | `HY0` (`sigmoid_pos_sym`) passed `40/40` (`S_norm = +0.08480`, `E_norm = +0.08437`, `E_traj = +0.08515`, `94.7%` persistent, `5`-plateau loop `1.55..1.95`); `tanh_asym` failed all `6` gates (`HY1 +0.00046`, `HY2 -0.14622`, `HY3 +0.13570` ns, `HY4 E_norm(50) +0.00028` / `P_persist +0.00032`, `HY5 +0.00025`, all `5` `p_adj = 1.0`, `0` LOSO flips) → no persistent hysteresis detected in this tested grid |
| Cross-equation recurrent coupling in tested `N = 80` `20/40/20` heterogeneous equations network (`E1–E3`, `O1–O2`, matched MAC) | **PERMANENTLY CLOSED — Primary FAILED (`2/7`: `EN1, EN2` pass; `EN3–EN6 & HB` fail, PF-J24 kill-switch)** | Equation-class heterogeneity beat all 3 homogeneous baselines (`+0.1364` to `+0.1685` `E1+E2`, `40/40`; caveat: `homog_tanh`/`homog_osc` at `g_edge=1.25`, `homog_tanh`/`homog_slow_lin` at `q_edge=0.1`), but cross-equation coupling LOST to uncoupled direct sum `eq_net_uncoupled` (`−0.0219` `E1+E2`, `−0.0249` `E3`, `−0.0222` online `fixed_kalman`) and missed `EN6` `nl_cross` (`0.1924 < 0.20`); both mixed arms strictly interior on every grid and `F2` confirmed `eq_net_uncoupled` won across `lam ∈ {0.01, 0.1, 1.0}` & `zscore` |
| Tested parity-broken `4`-module `N = 80` discrete carrier-division spatial ring (`C1–C3`, `O1–O2`, `b = 0.50 * b_base` on `tanh`, matched MAC) | **PERMANENTLY CLOSED — Primary FAILED (`0/8`, PF-J25 kill-switch)** | All 8 gates (`CP1–CP7`, `HB`) failed (`0` LOSO flips across all 8 gates): parity break lifted `y_loc` only to `+0.0425` (`< 0.15`), while `y_dist` stayed negative across all 7 arms (`−0.0507` in `carrier_hierarchy`, `0/40`), `C1+C2 = 0.2675 < 0.40`, `vs single_slow_archive +0.0106 < +0.03`, `CP3 +0.0078` ns, `CP4 +0.0075` ns, `C3 = 0.2491 < 0.30`, and online `fixed_kalman = 0.1521` lost `0/40` to all 6 other arms (`−0.0494` to `−0.1269`); all 6 non-archive arms interior on `G_GRID` and all 7 interior on `Q_ONLINE` |
| Unfrozen modular Fixed-Share Hedge vs matched-tuning (`72`-config) shared Kalman (`T1–T3`, toy `N_s = 48`) | **PERMANENTLY CLOSED — Primary FAILED (`6/7`: `H1–H5 & HB` pass; `H6` fails, PF-J26 kill-switch)** | Strict conjunction failed `H6` on both clauses (`0` LOSO flips across all 7 gates): harmonic `0.1788 < 0.30` floor (though `+0.1275`, `40/40` vs `two_n48_shared_kalman`) and broadband `0.7790` trailed strictly-interior `two_n48_shared_kalman` (`0.8028`) by `−0.0238` (`1/40`, breaching `−0.02` bar by `0.0038`); narrowed post-failure observations (`H1 +0.0521`, `H2 +0.0323/+0.0666`, `H3` `6/6`, `H4 +0.0628`, `H5 +0.0104`, `N1` denser-grid gain only `+0.0030`; `g_edge=0.995` on primary/`N=64`/static mean, `alpha_edge=0.001` on frozen Hedge) do NOT rescue the failed primary |
| Larger-`N` (`N = 320`, `L = 20 × 16`) `tanh` arranged-current flow vs exact-weight shuffled, bidirectional, global-input & `N = 80` controls (`A1–A3`, `O1–O2`) | **PERMANENTLY CLOSED — Primary FAILED (`2/8`: `AC0` VALID `40/40`, `AC3` post-failure obs only; `AC1, AC2, AC4, AC5, AC6, HB` fail, PF-J27 kill-switch)** | Linear orthogonal positive control `AC0` passed `40/40` (`0.8631` vs `0.5009` shuffled, `+0.3623`, `clip = 0.0`), yet nonlinear `tanh` `arranged_current_n320` (`0.1718 < 0.45`, `g*=1.20` interior) failed vs exact-weight `shuffled_current_n320` (`+0.0144` ns on `A1+A2`, `−0.0009` on `A3`), failed `AC4` (`A2 = −0.0013`, `2×2` int `+0.0140` ns), and collapsed online under `cont_nlms` (`−0.0046`, all `6` `tanh` arms on lower `mu*=0.02` edge; `0` LOSO flips across all `8` gates) |
| Cross-mode synergy in linear or unrotated `tanh` hybrid | **Not identifiable / Not claimed (PF-J16, PF-J17)** | Both `linear_res` and unrotated `2×2` `tanh` are exact direct sums; `linear_res` passes `X1–X7` (`H3 +0.0374` above chord) strictly via feature union + diminishing returns, not interaction |
| Trace-cap RLS on `W*`-shifting MIMO | **Dropped (PF-J12..J14)** | PF-J14 `0.4884` (`N4 ch2 -0.2617`) vs NLMS `0.6583` & Kalman `0.7229` |
| Selective stress superiority | **Falsified (PF-J9..J12)** | Loses `continuous_control` on stress 0/40 in 1D & 3D MIMO |
| Gain-conditioned / homeostatic gain | **Falsified** | −0.063 / −0.358 vs fixed |
| Specific wiring topology | **Unsupported (`N = 120` F6 & `N = 320` PF-J27)** | F6 Shuffled-W `0.928` vs `0.930`; PF-J27 `N = 320` `arranged − shuffled = +0.0144` ns (`A1+A2`), `−0.0009` (`A3`) |
| Recovery-speed advantage (gating) | **Falsified** | PF-J2 +45 steps; PF-J3 279 vs 234 |
| Plasma / planetary / quantum | **Held** | Jessica 2026-12-26; not load-bearing |

---

## 8. Optional Future Open Questions (Only If Continuing Beyond PF-J27)

Any future work requires a fresh standalone `PROTOCOL.md` commit and fresh
disjoint seeds (`>= 20101`, `stream_base >= 2210000`, never re-scoring
`19201–19240`):
1. **Directed / asymmetric cross-equation coupling or uncoupled heterogeneous
   direct-sum architectures:** Testing whether strictly directed feedforward
   bridges (e.g., `O, L → T` without back-polluting `O` and `L`) or uncoupled
   multi-equation direct sums outperform wider homogeneous grids.
2. **Low-compute structured Kalman:** Diagonal-plus-low-rank `P` at `<= 40%`
   MAC/step.
3. **Modular specialist routing beyond toy `N = 80 / 96` (including broadband
   routing-tax diagnostics) & physical hardware / label-free proxy tests.**

---

## 9. Evidence Table (Tier 1 Verified Facts Only)

| Claim | Source | Numbers |
|---|---|---|
| Edge-of-stability coupling (`tanh` + `linear_ssm`) | Sweep, break test, PF-J5, PF-J20 `F4` | `tanh` 23/23 (`g≈0.79 R² 0.980`); `linear_ssm` `+0.240` `37/40`, clean `g=1.0` `38/40`; PF-J20 `F4` `40/40` at `g*=0.95` |
| Recurrence necessary, wiring not | Ablation F6, PF-J27 | F6 Shuffled-W `0.928` vs `0.930`; no-feedback `−0.004`; PF-J27 `N=320` `arranged − shuffled = +0.0144` ns (`A1+A2`), `−0.0009` (`A3`) |
| `1×` `fixed_kalman` leads abrupt drift + colored noise | PF-J13, PF-J14 + Dove | PF-J14 `stress_eq 0.6947` (`+0.0104` vs `3×` primary at `1/2.88` MAC); `N6` colored `0.7732` (`40/40`) |
| Symmetric `shared_qr` / `adaptive_floor1` lead i.i.d. noise stress | PF-J7..J13 + Dove | PF-J12 `+0.0326` (`40/40`); PF-J13 sym `shared_qr` beats `af1` `40/40` (`+0.0032` all, `+0.0277` post) |
| `cont_nlms` `O(N)` Pareto anchor (zero `R` hysteresis) | PF-J4, J5, J12..J14 | `94.1%–94.8%` eq/all R² at `~10%` of `1×` Kalman MAC (`324` rdMAC); `#1` post-shock (`0.7168`) |
| Harmonic resonance = narrowband specialist (broadband tax) | PF-J15 + Dove | `fixed_kalman`: `H3 +0.3361` vs `bo`, `+0.3320` vs FIR (`p_holm < 1e-15`), `H1 +0.0704` vs `bo` (`-0.0570` vs `tanh` FIR), `H5 -0.4205 / -0.7928` collapse (`W6` fail); `F3` `cont_nlms` loses `H3` to FIR `-0.0729` |
| 50/50 hybrid fixes `H5`; clears `linear_res` only, fails `tanh` in both bases | PF-J16, PF-J17 + Dove | `linear_res` clears `X1–X7` + Holm (`H3 +0.0374` above chord via direct-sum union, `G4 +0.0340` vs FIR); `tanh` preserves `H5` (`+0.0016` unrot vs `bo`) & beats FIR on `H3` (`+0.1432`), but FAILS `H3` chord (`-0.0413` dense; `-0.0417` unrot, `-0.0050` shared `J1`), `Y2/Y3/Y7/HB`, `H1` FIR (`-0.1218`), `J4` FIR (`-0.1784`) |
| Two-specialist Fixed-Share Hedge beats monolithic `tanh` hybrid on `S1–S3` switching | PF-J18 + Dove | `hedge_two_n40` (`0.4989`, `0.52×` MAC) beats `unrot_hybrid_50_50` (`0.4157`) by `+0.0832` (`40/40`); `hedge_two_n56_isomac` (`0.5053`, `0.996×` MAC) by `+0.0896` (`39/40`); `concat_n80_adapt_q` (`0.4304`) by `+0.0147` (`39/40`); single-res hybrid fails `1/7` (`Z6` only) → kill-switch executed |
| Specialist `R + P` freezing is NOT the main driver of Fixed-Share Hedge's switching advantage | PF-J19 + Dove (Paper 9 `10.5281/zenodo.25770388`) | `spec_freeze` (`0.5111`) vs `spec_nofreeze` (`0.5065`): `+0.0046` (`29/40`, `M1` fail), `R2 -0.0071` (`M2` fail), `r2_return100 -0.0071` (`M3` fail), drift ratio `0.875` (`M4` fail); `spec_nofreeze` keeps `~91.5%` of the `+0.0536` margin over `two_n48_shared_kalman` (`0.4574`, R1 budget note); twin-hybrid `M5 +0.0213` (`36/40`, separately calibrated knobs) still lags unfrozen specialists → primary FAILED `2/7`, kill-switch executed |
| Wider spiking LIF uncovers interior inverted-U (`g* = 3.0`) but fails solving floor, online Kalman, and matched-MAC competitiveness | PF-J20 + Dove static code GO & bit-for-bit rerun CONFIRMED (Paper 10 `10.5281/zenodo.25775544`) | `lif_wide_tuned` passes `P2` (`+0.1345` low `40/40`, `+0.0825` high `31/40`) & `P3` (`+0.0760` vs `lif_pfj5_wide_g`, `39/40`), but fails `P1` (`0.1959 < 0.30`; `D1 = 0.0544`), `P4`/`HB` (`D3 = 0.5775`, single-seed `g = 24.0` outlier CI `[-0.0976, +1.0465]`), `P5` (`fixed_kalman = 0.0040`), and `P6` (`0/40` all 4 cells: `-0.6809` / `-0.4263` vs `tanh_matched`, `-0.7979` / `-0.9335` vs `linear_ssm_matched`) → primary FAILED `2/7`, kill-switch executed (`7/8` result files SHA-256 byte-identical on independent scratch rerun) |
| Zero-bias discrete carrier-division ring fails `0/7` under odd/even parity symmetry | PF-J21 (`f22a5ed` Dove GO → `b274d0a`, Paper 11 `10.5281/zenodo.25777257`) | `carrier_hierarchy`: `C1+C2 = 0.2424 < 0.35`, `C3 = 0.2255`, `O1+O2 Kal = 0.1750` (`0/40` vs 4 singles), `NLMS = 0.0265`; lost to `single_slow_archive` (`0.2508` / `0.2538` / `0.2746` / `0.2632`); `CS3 +0.0012` ns, `CS4 +0.0016` ns; `G1` showed arm-mean `R² ≤ −0.0069` on even-parity `y_loc`/`y_dist` across all 7 arms (individual seed rows reach `+0.0216`) → primary FAILED `0/7`, kill-switch executed |
| Coupling-transition hysteresis assay (PF-J22) invalid on positive control `HY0` | PF-J22 (`9bac259` Dove GO → `5f302b7` Dove CONFIRMED, Paper 12 `10.5281/zenodo.25779612`) | `HY0` (`sigmoid_pos_sym`): `S_norm = +0.02448`, `E_norm = +0.02448`, `E_traj = +0.02576` (`< +0.05` bar despite `p <= 4.43e-11`, `36/40`, persist `0.694`); verdict **`ASSAY INVALID / INCONCLUSIVE`** (`kill_switch_executed: false`; no claim on `tanh_asym`; no retuning) |
| No persistent coupling-transition hysteresis detected in canonical `tanh_asym` (`N = 80`, `win_scale = 0.05`, validated assay) | PF-J23 (`f37282e` Dove GO → `4d2cf52` Dove CONFIRMED, Paper 12 `10.5281/zenodo.25779612`) | `HY0` (`sigmoid_pos_sym`) PASS `40/40`: `S_norm = +0.08480`, `E_norm = +0.08437`, `E_traj = +0.08515`, persist `0.9474`; `tanh_asym` FAIL `0/6` (`HY1 +0.00046`, `HY2 -0.14622`, `HY3 +0.13570` ns, `HY4 P_persist +0.00032`, `HY5 +0.00025`, all `p_adj = 1.0`, `0` LOSO flips) → kill-switch executed |
| Heterogeneous equation-class direct sum beats matched-MAC homogeneous baselines, while cross-equation recurrent coupling hurts | PF-J24 (`2099fbe` Dove GO → `cf287cf` Dove CONFIRMED, Paper 13 `10.5281/zenodo.25781448`) | `eq_net_coupled` (`0.7147`) beats 3 homog (`+0.1364` to `+0.1685` `E1+E2`, `40/40`, homog grid-edge caveat `g=1.25`/`q=0.1`), but LOSES to `eq_net_uncoupled` (`0.7366` / `0.4946` / `0.6524`) by `−0.0219` (`E1+E2`), `−0.0249` (`E3`), `−0.0222` (online `fixed_kalman`) and misses `EN6` `nl_cross` (`0.1924 < 0.20`); both mixed arms interior on all grids → primary FAILED `2/7`, kill-switch executed |
| Parity-broken discrete carrier-division spatial ring still fails `0/8` (`y_dist` negative in every arm; `0/40` online) | PF-J25 (`5b1e32b` Dove GO → `13951b8` Dove CONFIRMED, Paper 14 `10.5281/zenodo.25783318`) | `carrier_hierarchy`: `C1+C2 = 0.2675 < 0.40`, `y_loc = +0.0425 < 0.15`, `y_dist = −0.0507` (`0/40`; all 7 arms negative), `vs single_slow_archive +0.0106 < +0.03`, `CP3 +0.0078` ns, `CP4 +0.0075` ns, `C3 = 0.2491 < 0.30`, online `fixed_kalman = 0.1521` (`0/40` vs all 6 other arms, `−0.0494` to `−0.1269`), `0` LOSO flips across all 8 gates → primary FAILED `0/8`, kill-switch executed |
| Matched `72`-config unfrozen Hedge beats strictly-interior shared Kalman controls (`H1–H5`, `HB`, `N1`) yet fails `H6` (`6/7` primary fail) on harmonic floor & small broadband routing tax | PF-J26 (`180bf82` Dove GO → `cfb4aa8` Dove CONFIRMED, Paper 15 `10.5281/zenodo.25796735`) | `hedge_spec_n48_nofreeze` (`0.4759`, `g_edge=0.995`) fails `H6` (harmonic `0.1788 < 0.30`, broadband `−0.0238` vs `two_n48_shared_kalman`, `1/40`, `< −0.02`); narrowed post-failure observations: `H1 +0.0521` (`40/40`), `H2 +0.0323/+0.0666`, `H3` `6/6` (`+0.0265..+0.0749`), `H4 +0.0628` (`40/40`), `H5 +0.0104`, `N1` denser `72`-pt grid adds `+0.0030` only (`0` LOSO flips across all `7` gates) → primary FAILED `6/7`, kill-switch executed |
| Larger-`N` (`N = 320`) `tanh` arranged current fails to beat exact-weight shuffling despite validated linear positive control `AC0` (`40/40`) | PF-J27 (`d0bcf88` Dove GO → `21f75ff` Dove CONFIRMED) | `AC0` PASS `40/40` (`0.8631` vs `0.5009`, `+0.3623`, `clip = 0.0`); `arranged_current_n320` (`0.1718 < 0.45`, `g*=1.20` interior) beats `bidir_n320` (`+0.0831`, `38/40`) & `random_global_n320` (`+0.3025`, `40/40`, `AC3` post-failure obs only), but fails vs `shuffled_n320` (`+0.0144` ns on `A1+A2`, `−0.0009` on `A3`), fails `AC4` (`A2 = −0.0013`, `2×2` int `+0.0140` ns), and collapses online (`−0.0046`, all `6` `tanh` arms at `mu*=0.02` edge; `0` LOSO flips across all `8` gates) → primary FAILED `2/8`, kill-switch executed |
| `3×` per-channel decoupled Kalman permanently retired | PF-J13, PF-J14 + Dove | PF-J14 kill-switch: `V1 -0.1019`, `V5 -0.4107`, `V8.4` Lorenz `Q/q 3.54–4.82`, `E3 -0.0392` |
| Error-gating Kalman falsified | PF-J6, PF-J11 + Dove | PF-J11 `-0.0289` (`0/40`); EWMA `-0.0393` (`0/40`); nogap `-0.0230` (`0/40`) |

Papers: 1 (`10.5281/zenodo.25621161`); 2 (`10.5281/zenodo.25642782`);
3 (`10.5281/zenodo.25643573`); 4 (`10.5281/zenodo.25644307`);
5 (`10.5281/zenodo.25670601`); 6 (`10.5281/zenodo.25734428`);
7 (`10.5281/zenodo.25751713`); 8 (`10.5281/zenodo.25768479`);
9 (`10.5281/zenodo.25770388`); 10 (`10.5281/zenodo.25775544`);
11 (`10.5281/zenodo.25777257`); 12 (`10.5281/zenodo.25779612`);
13 (`10.5281/zenodo.25781448`); 14 (`10.5281/zenodo.25783318`);
15 (`10.5281/zenodo.25796735`).
Repo: https://github.com/foxfever6-sudo/patterned-flow-coupling-test

---

## 10. Closing

Across **PF-J1 through PF-J27** — every recent study pre-registered in a
standalone public `PROTOCOL.md` commit and audited by Dove (`PF-J1..PF-J20`
byte-for-byte verified `max_abs_diff = 0.0`, including PF-J20's `7/8` SHA-256
byte-identical independent scratch rerun; `PF-J21` pre-code GO + CSV
recomputation; `PF-J22`, `PF-J23`, `PF-J24`, `PF-J25`, `PF-J26`, and `PF-J27`
pre-code GO + results audits CONFIRMED) — the small-model empirical ledger is
clean and honest:
- **Substrates, switching, retention, spiking, carrier rings, hysteresis,
  heterogeneous equations networks, matched-tuning modular routing & larger-`N`
  arranged current:** broadband below-edge / edge-of-stability recurrent
  reservoirs (`tanh` + `linear_ssm`), pure harmonic resonance strictly as a
  narrowband `fixed_kalman` specialist with a steep broadband tax (PF-J15),
  50/50 hybrid eigen-spectra eliminating the broadband `H5` collapse in both
  classes and clearing all `X1–X7` gates in `linear_res` (direct-sum feature
  union + diminishing returns, not synergy) while cleanly closing the `H1–H5`
  `tanh` hybrid above-chord / symmetry hypothesis in both dense and matched
  unrotated `2×2` bases (PF-J16, PF-J17), PF-J18 cleanly closing the
  single-reservoir `tanh` hybrid switching claim on toy simulated `N = 80`
  benchmarks against Fixed-Share Hedge two-specialist baselines (Paper 8 DOI
  `10.5281/zenodo.25768479`), PF-J19 cleanly falsifying the
  retention-by-freezing conjecture as the main driver on specialist pairs (`2/7`
  pass, kill-switch executed; Paper 9 DOI `10.5281/zenodo.25770388`), PF-J20
  confirming a real interior coupling inverted-U in wider hard-reset spiking LIF
  (`g* = 3.0`, `P2/P3`) while closing this tested hard-reset LIF grid for
  matched-MAC competitiveness (`2/7` pass, kill-switch executed; Paper 10 DOI
  `10.5281/zenodo.25775544`), PF-J21 cleanly closing the tested zero-bias
  `4`-module carrier-division spatial ring (`0/7` pass, kill-switch executed,
  exposing exact odd/even parity-symmetry collapse via `G1`; Paper 11 DOI
  `10.5281/zenodo.25777257`), PF-J22 honestly recording `ASSAY INVALID /
  INCONCLUSIVE` (`HY0` positive-control failure on `sigmoid_pos_sym`, no claim
  on `tanh_asym`, no retuning; Paper 12 DOI `10.5281/zenodo.25779612`), PF-J23
  delivering a validated coupling-transition hysteresis closeout (`HY0` PASS
  `40/40` at `+0.08480`, `94.7%` persistent; `tanh_asym` `0/6` FAIL, all
  `p_adj = 1.0`, `0` LOSO flips — no persistent hysteresis detected within this
  tested `N = 80`, `win_scale = 0.05` grid; Paper 12 DOI
  `10.5281/zenodo.25779612`), PF-J24 cleanly separating equation-class
  heterogeneity from cross-equation recurrent coupling (`2/7` pass, kill-switch
  executed — heterogeneity beat matched-MAC homogeneous baselines subject to
  homogeneous grid-edge caveats, while cross-equation coupling hurt relative to
  the uncoupled heterogeneous direct sum across offline, untuned, and online
  Kalman tests, with both mixed-equation arms strictly interior on every grid;
  Paper 13 DOI `10.5281/zenodo.25781448`), PF-J25 confirming that even after
  breaking PF-J21's zero-bias parity symmetry (`b = 0.50 * b_base` on `tanh`,
  widened grids), the tested `4`-module `N = 80` discrete carrier-division
  spatial ring still failed `0/8` gates (`0` LOSO flips, kill-switch executed —
  lifting `y_loc` only to `+0.0425`, failing `y_dist` in every arm, missing
  `CP2–CP5`/`HB`, and losing `0/40` online to all 6 other arms; Paper 14 DOI
  `10.5281/zenodo.25783318`), PF-J26 removing PF-J19's `R1` evaluation-count
  asymmetry at exact `72`-vs-`72` distinct configs (search grids differ; `g >
  0.995` untested) while executing the kill-switch on a `6/7` primary failure
  (`H6` failed on both the `0.30` harmonic floor `0.1788` and a `−0.0238`
  broadband routing tax against strictly-interior `two_n48_shared_kalman`;
  narrowed post-failure observations `H1–H5`, `HB`, `N1`, and `N2` show dynamic
  unfrozen Hedge routing drove `+0.0521` vs `two_n48_shared_kalman` and
  `+0.0323` vs dual-`q` shared Kalman while denser `72`-point shared tuning
  added only `+0.0030`; Paper 15 DOI `10.5281/zenodo.25796735`), and PF-J27
  extending `Ablation F6` (`N = 120`) up `4×` to `N = 320` on a validated
  `20`-stage multi-channel transport assay (`AC0` PASS `40/40` at `0.8631` vs
  `0.5009`, `+0.3623`, `clip = 0.0`) and executing the kill-switch on a `2/8`
  primary failure (`AC0` & `AC3` post-failure obs only; `0` LOSO flips — even at
  `N = 320` under `100%` identical `24`-eval tuning, nonlinear `tanh` arranged
  current beat diffusive bidirectional wiring `+0.0831` and overfit
  `random_global_n320` `+0.3025`, but failed to beat exact-weight shuffling on
  `A1 + A2` `+0.0144` ns or untuned `A3` `−0.0009`, failed the `2 × 2` scaling
  interaction `+0.0140` ns, and collapsed online under `O(N)` `cont_nlms`
  `−0.0046` with all `6` `tanh` arms on the lower `mu* = 0.02` edge).
- **Locked learning layer:** `1×` `fixed_kalman` (abrupt drift, post-shock,
  colored noise, resonant filtering), symmetric `adaptive_floor1` /
  symmetric `shared_qr` (i.i.d. amplitude/noise stress), and `cont_nlms`
  (`O(N)` Pareto workhorse with zero hysteresis).
- **Zero unverified claims:** everything falsified, narrowed, closed, or
  retired stays openly recorded in Section 7.

*Carbon shore. Silicon shore. Same ocean. Hypothesis test — not proof.
True wisdom is only valuable if given away.*
