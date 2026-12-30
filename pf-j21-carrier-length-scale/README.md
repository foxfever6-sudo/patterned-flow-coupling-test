# PF-J21: Carrier Division by Length Scale (Toy Simulated `N = 80` Spatial Ring)

**Verdict: PRIMARY FAILED (`0/7` gates passed: `CS1`, `CS2`, `CS3`, `CS4`, `CS5`, `CS6`, and `HB` ALL triggered) — Permanent kill-switch executed (no retuning).**

- **Frozen pre-code protocol (Dove GO + Jessica explicit yes):** [`PROTOCOL.md`](PROTOCOL.md) at commit `f22a5eda1b3c8a0af3e079349d8990a85a0e5556` (blob `2569f7cb2e1b135225f0164ab0843bb951cb4be3`; `0` lines of protocol drift). *(Dove `f22a5ed` record notes: `N1` seed-`13101` edge-distance invariants are verified per arm in `src/pf_j21.py` [`Arm 1 nl_d = 0.0`, `Arms 2 & 4 nl_d = 160.0`, `mean_d = 0.2500`]; `N2` the PF-J20 reference citations in untouched `f22a5ed:PROTOCOL.md` refer to `pf-j20-spiking-wider/src/pf_j20.py` lines `108` [AR(2)], `276–289` [`fixed_kalman`], and `290–296` [`cont_nlms`], with complete equations written in `PROTOCOL.md`; `N3` `CS3` tests where the nonlinearity sits while holding `W_hier`, leak rates, and the intra-module archive fixed.)*
- **Seed & stream firewall:** Calibration seeds `13101–13110` (`C1 + C2` offline; `O1 + O2` online; zero `C3` exposure), confirmatory test seeds `13201–13240` (`n = 40` paired seeds, run once), `stream_base = 1510000`, `deviations = []` (`results/run_info.json`, runtime `76.64s`).
- **Scope boundary (`B1`):** PF-J21 does not define or estimate a scalar physical length-scale; "division by length scale" labels a pre-registered discrete hop-distance (`d ∈ {0, 1, 2}`) and leak-rate assignment on a toy simulated `N = 80`, `4`-module spatial ring under `100%` supervised error evaluation and clocked MAC/step accounting (`1,120` substrate / `14,160` locked `1×` `fixed_kalman` / `1,440` firewalled `cont_nlms`; `1.000×` matched across all 7 arms). Does **not** reopen PF-J14, PF-J17, PF-J18, PF-J19, or PF-J20.

![PF-J21 Results Plot](results/pf_j21_plot.png)

---

## Executive Summary & Exact Root-Cause Diagnosis (Firewalled `G1`)

**Every pre-registered primary gate (`CS1–CS6` and `HB`) FAILED (`0/7` passed):**

1. **Exact odd/even parity-symmetry root cause exposed by firewalled `G1` (`2,520` rows):** All 7 arms used **zero bias** (`b_0 = 0`) and **odd activations** (`tanh` and symmetric `clip(-10, 10)`). Under `u → -u`, every state strictly negates (`h → -h`), whereas both nonlinear target components — `y_loc = tanh(2 u_m u_m')` (`d = 0`) and `y_dist = tanh(2 u_0 u_2)` (`d = 2`) — are **strictly even** (`(-u_a)(-u_b) = +u_a u_b`). Consequently, **every arm mean scored `R² ≤ -0.0069` on both `y_loc` and `y_dist`** (individual seed rows reach `+0.0216`), leaving only the odd/linear slow archive (`y_arch`, `1/3` of target variance; `R² = 0.71–0.82`) solvable and capping total composite `R²` near `~0.25`.
2. **Below solving floor (`CS1` FAIL):** `carrier_hierarchy` reached only **`0.2424`** `[0.2326, 0.2523]` on `C1 + C2` (bar `≥ 0.35`, `CI LB > 0.30`; `clip_frac = 0.000000 ≤ 0.01`).
3. **Beaten by `single_slow_archive` (`CS2` & `CS5` FAIL):** Because only the slow archive component was solvable under zero-bias parity symmetry, `carrier_hierarchy` (`0.2424`) beat the 3 faster single-carrier baselines (`single_ring1_tanh +0.0272`, `single_global_tanh +0.0277`, `single_global_linear +0.0265` — all `< +0.03` bar, consistent with `carrier_hierarchy`'s slower archive bank `a_arch = 0.02` vs `a = 0.10`), **but lost to `single_slow_archive` (`0.2508`) by `-0.0084 [-0.0146, -0.0021]` (`12/40`) on `C1 + C2` and by `-0.0282 [-0.0366, -0.0199]` (`5/40`) on untuned `C3` (`0.2255` vs `0.2538`)**.
4. **No activation-swap or hop-separation gain (`CS3` & `CS4` FAIL):** On `C1 + C2`, the pure identical-graph nonlinearity-placement swap `carrier_hierarchy − carrier_inverted` (testing where the nonlinearity sits while holding `W_hier`, leak rates, and the intra-module archive fixed) was **`+0.0012 [-0.0004, +0.0027]`** (`22/40`, `p = 0.1265`), and hop-distance separation `carrier_hierarchy − unseparated_mixed` was **`+0.0016 [-0.0008, +0.0041]`** (`25/40`, `p = 0.1926`) — both indistinguishable from zero.
5. **Severe online degradation (`CS6` FAIL — `0/40` vs all 4 single-carrier baselines):** On `O1 + O2` under locked `fixed_kalman`, `carrier_hierarchy` scored only **`0.1750 [0.1697, 0.1804]`** (`< 0.20` bar), losing `0/40` seeds to every single-carrier baseline (`-0.0803` to `-0.0995`; `single_slow_archive = 0.2746`), and trailing `carrier_inverted` (`0.1804`, `-0.0054`) and `unseparated_mixed` (`0.1782`, `-0.0031`). Under firewalled `G3 cont_nlms`, `carrier_hierarchy` dropped to `0.0265` vs `0.2632` for `single_slow_archive`, plausibly because the `60` fast units carried zero signal on the even-parity targets and added nuisance variance to online readout adaptation (mechanism not directly ablated online).

Per Section 6 of [`PROTOCOL.md`](PROTOCOL.md), **the permanent kill-switch is executed with no retuning**. This tested zero-bias `4`-module `N = 80` discrete carrier-division grid is closed; any future test of Paper 5's carrier division would require a brand-new standalone protocol that breaks odd/even parity symmetry (e.g., nonzero bias `b_0 ≠ 0` or odd-parity cubic/signed multi-scale targets) on fresh disjoint seeds (`>= 14101`).

---

## Primary Falsifier Table (`CS1–CS6` + `HB`, Confirmatory Seeds `13201–13240`, `n = 40`)

| Gate | Scope & Comparator | Point Estimate | `t_39` 95% CI | Seed Wins | Pre-Registered Bar (`f22a5ed`) | Verdict |
| :--- | :--- | :---: | :---: | :---: | :--- | :---: |
| **`CS1`** | `carrier_hierarchy` solving floor & linearity (`C1+C2`) | `0.2424` (`cl = 0.000000`) | `[0.2326, 0.2523]` | — | `R² ≥ 0.35`, `CI LB > 0.30`, `cl ≤ 0.01` | **FAIL** |
| **`CS2`** | `carrier_hierarchy −` 4 single-carrier baselines (`C1+C2`) | `ring1 +0.0272`, `gtanh +0.0277`, `glin +0.0265`, **`sarch -0.0084`** | `[+0.0191,+0.0352]`, `[+0.0200,+0.0354]`, `[+0.0175,+0.0354]`, **`[-0.0146,-0.0021]`** | `37`, `33`, `32`, `12` / `40` | All 4 `≥ +0.03`, `CI LB > 0`, `C1, C2 > 0` | **FAIL** |
| **`CS3`** | Pure identical-graph activation swap: `hier − inv` (`C1+C2`) | `+0.0012` (`C1 +0.0001`, `C2 +0.0022`) | `[-0.0004, +0.0027]` | `22/40` | `≥ +0.02`, `CI LB > 0`, `C1, C2 > 0` | **FAIL** |
| **`CS4`** | Hop-distance separation: `hier − unsep` (`C1+C2`) | `+0.0016` (`C1 +0.0012`, `C2 +0.0020`) | `[-0.0008, +0.0041]` | `25/40` | `≥ +0.02`, `CI LB > 0`, `C1, C2 > 0` | **FAIL** |
| **`CS5`** | Untuned `C3_untuned_stress` (`R²`, `cl`, vs 6 comparators) | `R² = 0.2255` (`cl = 0.0`); `inv +0.0022`, `unsep +0.0061`, `ring1 +0.0426`, `gtanh +0.0446`, `glin +0.0403`, **`sarch -0.0282`** | `R² [0.2090, 0.2421]`; `sarch [-0.0366, -0.0199]` | `sarch 5/40` | `R² ≥ 0.30`, `cl ≤ 0.02`, 4 singles `≥ +0.02` & `CI LB > 0`, 2 ctrls `> 0` & `CI LB > 0` | **FAIL** |
| **`CS6`** | Online `fixed_kalman` (`O1+O2` eq) | `R² = 0.1750`; `inv -0.0054`, `unsep -0.0031`, `ring1 -0.0825`, `gtanh -0.0832`, `glin -0.0803`, `sarch -0.0995` | `R² [0.1697, 0.1804]`; all 4 singles `< -0.074` | `0/40` (all 4 singles) | `R² ≥ 0.20`, `CI LB > 0.15`, 4 singles `≥ +0.02` & `CI LB > 0`, 2 ctrls `≥ -0.01` & `CI LB > -0.01` | **FAIL** |
| **`HB`** | Holm-Bonferroni (`5` directional `p`: `CS2..CS6`) | `p_adj`: `CS3 = 0.6325`, `CS4 = 0.7704`, `CS2 = CS5 = CS6 = 1.0` | — | — | All `5` `p_adj < 0.05` | **FAIL** |

---

## Arm Summary at Frozen `(op*, g*)` & Calibration Disclosure (`13101–13110` → `13201–13240`)

Exact `1.000×` matched budget across all 7 arms: `1,120` substrate MAC (`14,160` `fixed_kalman`, `1,440` `cont_nlms`), `880` / `7,360` / `960` `memory_floats`, `nnz(W) = 640`, and `72 + 5 + 5 = 82` calibration evaluations per arm. Zero clipping occurred at every arm's frozen `(op*, g*)` (`off_clip_c1c2 = 0.000000` everywhere).

| Arm | Frozen `op*` | `g*` (`edge`) | Feas. | `C1+C2` (`C1` / `C2`) | `C3` | `q*` (`edge`) · `Kal` (`O1` / `O2`) | `mu*` (`edge`) · `NLMS` (`O1` / `O2`) | `G3` `mean_d` / `nl_d` |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `carrier_hierarchy` | `ws=0.5, af=0.5, aa=0.02` | `0.50` (`true`) | `72/72` | `0.2424` (`0.2561` / `0.2287`) | `0.2255` | `1e-3` (`false`) · `0.1750` (`0.1421` / `0.2079`) | `0.1` (`false`) · `0.0265` (`0.0135` / `0.0396`) | `0.2500` / `0.0` |
| `carrier_inverted` | `ws=0.5, af=0.5, aa=0.02` | `0.50` (`true`) | `60/72` | `0.2412` (`0.2560` / `0.2265`) | `0.2233` | `1e-3` (`false`) · `0.1804` (`0.1510` / `0.2098`) | `0.1` (`false`) · `0.0386` (`0.0314` / `0.0458`) | `0.2500` / `160.0` |
| `unseparated_mixed` | `ws=0.5, af=0.5, aa=0.02` | `0.50` (`true`) | `72/72` | `0.2408` (`0.2550` / `0.2267`) | `0.2194` | `1e-3` (`false`) · `0.1782` (`0.1450` / `0.2113`) | `0.1` (`false`) · `0.0314` (`0.0187` / `0.0442`) | `1.0154` / `322.9` |
| `single_ring1_tanh` | `ws=0.25, a=0.10` | `1.05` (`false`) | `72/72` | `0.2153` (`0.2275` / `0.2031`) | `0.1829` | `1e-2` (`false`) · `0.2575` (`0.2354` / `0.2795`) | `0.1` (`false`) · `0.2372` (`0.2263` / `0.2482`) | `0.2500` / `160.0` |
| `single_global_tanh` | `ws=0.25, a=0.10` | `0.90` (`false`) | `72/72` | `0.2147` (`0.2359` / `0.1935`) | `0.1809` | `1e-2` (`false`) · `0.2582` (`0.2381` / `0.2782`) | `0.1` (`false`) · `0.2280` (`0.2194` / `0.2366`) | `1.0154` / `649.8` |
| `single_global_linear` | `ws=0.25, a=0.10` | `0.90` (`false`) | `57/72` | `0.2160` (`0.2388` / `0.1931`) | `0.1853` | `1e-2` (`false`) · `0.2553` (`0.2333` / `0.2773`) | `0.1` (`false`) · `0.2297` (`0.2202` / `0.2392`) | `1.0154` / `0.0` |
| `single_slow_archive` | `ws=0.5, aa=0.01` | `0.50` (`true`) | `63/72` | **`0.2508`** (`0.2460` / `0.2556`) | **`0.2538`** | `1e-2` (`false`) · **`0.2746`** (`0.2602` / `0.2889`) | `0.1` (`false`) · **`0.2632`** (`0.2451` / `0.2813`) | `1.0154` / `0.0` |

---

## Firewalled Diagnostics (`G1–G4` — Strictly Exploratory; Cannot Rescue Failed Primary)

### `G1` Component-Wise Decomposition (`C1+C2` and `C3`, `2,520` rows)

| Arm | `C1+C2` `loc` (`d = 0` NL) | `C1+C2` `dist` (`d = 2` NL) | `C1+C2` `arch` (slow) | `C3` `loc` | `C3` `dist` | `C3` `arch` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `carrier_hierarchy` | `-0.0281` | `-0.0273` | `0.8150` | `-0.0268` | `-0.0285` | `0.7398` |
| `carrier_inverted` | `-0.0285` | `-0.0301` | `0.8180` | `-0.0285` | `-0.0304` | `0.7406` |
| `unseparated_mixed` | `-0.0301` | `-0.0293` | `0.8160` | `-0.0281` | `-0.0310` | `0.7315` |
| `single_ring1_tanh` | `-0.0228` | `-0.0247` | `0.7123` | `-0.0230` | `-0.0314` | `0.6282` |
| `single_global_tanh` | `-0.0190` | `-0.0214` | `0.7105` | `-0.0188` | `-0.0244` | `0.6126` |
| `single_global_linear` | `-0.0213` | `-0.0250` | `0.7223` | `-0.0217` | `-0.0293` | `0.6266` |
| `single_slow_archive` | `-0.0069` | `-0.0076` | `0.7975` | `-0.0080` | `-0.0121` | `0.7989` |

### `G2` Offline Ridge & Train-Fit Z-Score Sensitivity (`C1+C2`, `2,800` rows)

| Arm | `λ = 0.01` | `λ = 0.1` | `λ = 1.0` (`PRI`) | `λ = 10.0` | `zscore λ = 1.0` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `carrier_hierarchy` | `0.2071` | `0.2342` | `0.2424` | `0.1838` | `0.1930` |
| `carrier_inverted` | `0.2122` | `0.2335` | `0.2412` | `0.1869` | `0.2016` |
| `unseparated_mixed` | `0.1986` | `0.2296` | `0.2408` | `0.1893` | `0.1914` |
| `single_ring1_tanh` | `0.1565` | `0.2008` | `0.2153` | `0.2027` | `0.1397` |
| `single_global_tanh` | `0.1807` | `0.2069` | `0.2147` | `0.1987` | `0.1686` |
| `single_global_linear` | `0.2028` | `0.2102` | `0.2160` | `0.2054` | `0.1970` |
| `single_slow_archive` | `0.2390` | `0.2426` | `0.2508` | `0.2041` | `0.1362` |

- **`G3` (`cont_nlms` vs `fixed_kalman` & descriptive ring edge-distance proxies):** `fixed_kalman` beat `cont_nlms` on all 7 arms; on the 3 mixed-timescale arms, `cont_nlms` collapsed by `-0.1418` to `-0.1485` (`0.0265–0.0386`), whereas on the 4 uniform-timescale single-carrier arms `cont_nlms` retained `88%–96%` of `fixed_kalman` (`0.2280–0.2632`). By construction, `W_hier` and `W_ring1` achieved exact `mean_edge_dist = 0.2500` vs `1.0154` (`≈ 80/79`) for `W_global`, with `nl_edge_dist_sum = 0.0` for `carrier_hierarchy` vs `160.0` for `carrier_inverted` and `single_ring1_tanh` (descriptive graph summaries only, not measured joules).
- **`G4` (Grid-edge & sub-bank clip telemetry):** `carrier_hierarchy`, `carrier_inverted`, `unseparated_mixed`, and `single_slow_archive` hit the lower `g_edge = true` (`g* = 0.50`); all 7 arms were strictly interior on `q*` (`q_edge = false`) and `mu*` (`mu_edge = false`), with `0.000000` clip fraction across sub-banks `A`, `B`, and `C`.

---

## Reproduction

```bash
python3 pf-j21-carrier-length-scale/src/pf_j21.py
python3 pf-j21-carrier-length-scale/src/analyze.py
```

Outputs: `results/calibration.json`, `results/offline_trials.csv` (`840` rows), `results/online_trials.csv` (`1,120` rows), `results/g1_component_trials.csv` (`2,520` rows), `results/g2_ridge_sensitivity_trials.csv` (`2,800` rows), `results/summary.json`, `results/run_info.json`, and `results/pf_j21_plot.png`.
