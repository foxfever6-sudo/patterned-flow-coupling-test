# PF-J20: Wider Spiking LIF Substrate Grid vs Matched-MAC `tanh` & `linear_ssm` — Coupling-Peak Transfer & Online Viability

**Verdict: PRIMARY FAILED (`2/7` gates passed: `P2` and `P3` PASS; `P1`, `P4`, `P5`, `P6`, and `HB` FAIL) — Permanent kill-switch executed (no retuning).**

- **Frozen pre-code protocol (Dove clean first-pass GO + Jessica explicit yes):** [`PROTOCOL.md`](PROTOCOL.md) at commit `9cad719643593a588921e3fdad04b5d0d55c36ab` (blob `7ba7dd179ae5f51a3d678119adf2fdc4fdb7032a`; `0` lines of protocol drift).
- **Seed & stream firewall:** Calibration seeds `12101–12110` (`D1_white_d5 + D2_ar2_d5` offline; `O1_shift_white + O2_shift_ar2` online; zero `D3_narma_nl` calibration), confirmatory test seeds `12201–12240` (`40` paired seeds, run once), `stream_base = 1410000`, `deviations = []` (`results/run_info.json`).
- **Independent bit-for-bit reproduction (Dove scratch rerun, 2026-12-30):** Rerunning the unmodified committed code (`8f82c33`, unchanged through `ae4ce79` and `main`) in an isolated scratch copy reproduced **`7/8` result files SHA-256 byte-identical** (`calibration.json`, all `4` trial CSVs, `summary.json`, and `pf_j20_plot.png`), with only `n_workers` (`8` vs `4`) and wall times differing in `run_info.json`, and all `P1–P6` + `HB` gates independently recomputed to match `summary.json`.
- **Scope boundary:** Toy simulated `N = 80` discrete-time reservoirs (`nnz(W) = 640`, `rho(W) = 1.0`, `D_in = D_out = 1`) under offline ridge regression and `100%` online scalar error supervision with clocked MAC/step accounting (and algorithmic event-driven op proxies in `F3`, not measured joules or biological tissue). Does **not** reopen closed studies PF-J14, PF-J17, PF-J18, or PF-J19.

![PF-J20 Results Plot](results/pf_j20_plot.png)

---

## Executive Summary

Widening the hard-reset spiking LIF substrate grid (`10.7×` wider gain grid `g ∈ [0.05..24.0]` plus a `27`-point operating-point grid and causal trace centering, `351` Part A calibration evaluations matched to `tanh_matched` and `linear_ssm_matched`) **did uncover a genuine interior inverted-U peak** at `g* = 3.0` (`op* = {beta_m: 0.75, v_rest: 0.0, win_scale: 1.0}`, strictly interior `g_edge = false`) and beat the PF-J5-style extended-`g` baseline (`lif_pfj5_wide_g`) by `+0.0760` offline (`39/40` seeds) — passing **`P2`** and **`P3`**.

However, **the widened LIF substrate failed all five remaining pre-registered gates (`P1`, `P4`, `P5`, `P6`, `HB`) decisively**:

1. **Below the non-degenerate solving floor (`P1` FAIL):** Offline `D1 + D2` `R²` at `g* = 3.0` reached only **`0.1959`** `[0.1834, 0.2083]` (bar `≥ 0.30`, `CI LB > 0.25`), driven by near-zero white-noise lag-5 memory (`D1 = 0.0544`, `D2 = 0.3373`), despite clean firing (`0.1981 ∈ [0.005, 0.50]`) and low overdrive clipping (`0.009404 ≤ 0.01`, where `clip_frac` conservatively counts both positive and negative `|v_pre| > 10.0`).
2. **Untuned `D3_narma_nl` high-`g` CI straddled zero from one outlier seed (`P4` & `HB` FAIL):** Offline `D3` reached `0.5775` `[0.5639, 0.5911]` (clearing `≥ 0.20`; note: `D3`'s target is `80%` linear delay terms and `20%` nonlinear `tanh` cross-term) with `delta_low = +0.1963` (`40/40`) and `delta_high = +0.4744` (`38/40` seeds positive, median `+0.1630`), but severe overdrive instability at `g_max = 24.0` (`60.7%` clip fraction; seed `12240` dropped to `R² = -10.8206`) blew up the symmetric `t_39` 95% CI to `[-0.0976, +1.0465]` (`p = 0.1014`). *Post-hoc, non-rescuing sensitivity note:* excluding seed `12240` yields `Delta_D3_high = +0.1934 [+0.1267, +0.2602]` (`37/39` seeds, `SD = 0.2060`); the pre-registered `t`-CI failure stands unchanged, making the overall failure three decisive gates (`P1`, `P5`, `P6`) plus single-seed `P4`/`HB`.
3. **Online Kalman collapse persisted (`P5` FAIL):** At exact matched clocked MAC (`14,160` MAC/step), `lif_wide_tuned + fixed_kalman` scored only **`0.0040`** `[-0.0032, +0.0113]` on `O1 + O2` (bar `≥ 0.20`, `CI LB > 0.15`; `O1 = -0.1414`, `O2 = +0.1495`), though it beat `lif_pfj5_wide_g` (`-0.0242`) by `+0.0283` `[+0.0227, +0.0339]` (`39/40`). *Grid-edge limitation:* both LIF online readouts hit the lower grid edges (`q* = 1e-5`, `mu* = 0.05`), so `P5` is conditional on those frozen grids.
4. **Massive deficit vs matched-MAC continuous baselines (`P6` FAIL — `0/40` wins in all 4 cells):** Even against the generous `-0.25` non-inferiority floor (`≥ -0.25`, `CI LB > -0.25`), `lif_wide_tuned` trailed `tanh_matched` by **`-0.6809`** offline and **`-0.4263`** online, and trailed `linear_ssm_matched` by **`-0.7979`** offline and **`-0.9335`** online (`0/40` seeds in every cell). *Offline ridge limitation:* offline ridge regularization was fixed at `λ = 1.0` across all classes without a feature-scale sensitivity sweep.

Per Section 6 of [`PROTOCOL.md`](PROTOCOL.md), **the permanent kill-switch is executed with no retuning**. **This tested hard-reset LIF grid** (`N = 80`, `10%` density `nnz = 640`, hard reset, fixed trace decay `beta_z = 0.90`, clocked MAC proxy) is closed for online/offline matched-MAC competitiveness on these toy benchmarks (Paper 10, Zenodo DOI `10.5281/zenodo.25775544`); only the narrowed post-failure observation that an interior coupling inverted-U does exist on `D1 + D2` at `g* = 3.0` (`P2`) and improves over PF-J5's narrow operating point (`P3`) survives.

---

## Primary Falsifier Table (`P1–P6` + `HB`, Confirmatory Seeds `12201–12240`, `n = 40`)

| Gate | Scope & Comparator | Point Estimate | `t_39` 95% CI | Seed Wins | Pre-Registered Bar | Verdict |
| :--- | :--- | :---: | :---: | :---: | :--- | :---: |
| **`P1`** | `lif_wide_tuned` solving floor (`D1+D2`, `g* = 3.0`) | `0.1959` (`fr = 0.1981`, `cl = 0.009404`, `g_edge = false`) | `[0.1834, 0.2083]` | — | `R² ≥ 0.30`, `CI LB > 0.25`, interior `g*`, `fr ∈ [0.005, 0.50]`, `cl ≤ 0.01` | **FAIL** |
| **`P2`** | `lif_wide_tuned` inverted-U (`D1+D2`): `g* − g_min` / `g* − g_max` | `+0.1345` / `+0.0825` (`D1: +0.0159/+0.0262`; `D2: +0.2530/+0.1388`) | `[+0.1216, +0.1473]` / `[+0.0551, +0.1098]` | `40/40` / `31/40` | Both `≥ +0.05`, both `CI LB > 0`, all 4 per-bench `> 0` | **PASS** |
| **`P3`** | `lif_wide_tuned − lif_pfj5_wide_g` (`D1+D2`) | `+0.0760` (`D1: +0.0136`, `D2: +0.1383`) | `[+0.0631, +0.0889]` | `39/40` | `≥ +0.05`, `CI LB > 0`, both `D1, D2 > 0` | **PASS** |
| **`P4`** | Untuned `D3_narma_nl` (`80%` linear / `20%` nonlinear): `R²`, `low`, `high` | `0.5775` · `low +0.1963` · `high +0.4744` | `[0.5639, 0.5911]` · `[+0.1793, +0.2132]` · `[-0.0976, +1.0465]` | `low 40/40` · `high 38/40` | `R² ≥ 0.20`, both `≥ +0.03`, both `CI LB > 0` | **FAIL** |
| **`P5`** | Online `fixed_kalman` (`O1+O2`): absolute `R²` / vs `lif_pfj5_wide_g` | `0.0040` / `+0.0283` | `[-0.0032, +0.0113]` / `[+0.0227, +0.0339]` | `39/40` (vs pfj5) | `R² ≥ 0.20`, `CI LB > 0.15`, `Δ ≥ +0.05`, `CI LB > 0` | **FAIL** |
| **`P6`** | Exact matched-MAC floor (`lif_wide_tuned − baseline`, all 4 cells) | See exact 4-cell breakdown below | All 4 CIs far `< -0.25` | `0/40` (all 4) | All 4 cells `≥ -0.25` & `CI LB > -0.25` | **FAIL** |
| **`HB`** | Holm-Bonferroni (`4` directional `p`: `P2, P3, P4, P5`) | `p_adj`: `P3 = 5.64e-14`, `P5 = 4.80e-12`, `P2 = 7.56e-07`, `P4 = 0.1014` | — | — | All `4` `p_adj < 0.05` | **FAIL** |

### Exact `P6` Matched-MAC Gaps (`lif_wide_tuned − continuous baseline`, `1,120` sub MAC / `14,160` Kalman MAC)

| `P6` Cell | `lif_wide_tuned` | Continuous Baseline | Exact Gap (`Δ R²`) | `t_39` 95% CI | Seed Wins | Floor (`≥ -0.25`, `CI LB > -0.25`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Offline `D1+D2` vs `tanh_matched` | `0.1959` | `0.8767` | **`-0.6809`** | `[-0.6946, -0.6671]` | `0/40` | **FAIL** |
| Offline `D1+D2` vs `linear_ssm_matched` | `0.1959` | `0.9937` | **`-0.7979`** | `[-0.8103, -0.7854]` | `0/40` | **FAIL** |
| Online `fixed_kalman` `O1+O2` vs `tanh_matched` | `0.0040` | `0.4303` | **`-0.4263`** | `[-0.4440, -0.4086]` | `0/40` | **FAIL** |
| Online `fixed_kalman` `O1+O2` vs `linear_ssm_matched` | `0.0040` | `0.9375` | **`-0.9335`** | `[-0.9417, -0.9253]` | `0/40` | **FAIL** |

---

## Class Summary at Frozen `(op*, g*)` & Calibration Disclosure (`12101–12110` → `12201–12240`)

Calibration budget: `351` Part A evaluations + `5` `q` + `5` `mu` for each of the three matched classes (`lif_wide_tuned`, `tanh_matched`, `linear_ssm_matched`); `13` Part A + `5` `q` + `5` `mu` for `lif_pfj5_wide_g` (deliberately fixed at PF-J5's operating point as the gain-only treatment contrast).

| Class | Frozen `op*` | `g*` (`edge`) | Feas. Pts | `D1+D2` (`D1` / `D2`) | `D3` (untuned) | `fr` / `cl` | `q*` (`edge`) · `Kal` (`eq`) | `mu*` (`edge`) · `NLMS` (`eq`) | Clocked MAC (`sub / kal / nlms`) | Mem (`kal / nlms`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `lif_wide_tuned` | `bm=0.75, vr=0.0, ws=1.0` | `3.0` (`false`) | `86/351` | `0.1959` (`0.0544` / `0.3373`) | `0.5775` | `0.1981` / `0.009404` | `1e-5` (`true`) · `0.0040` (`0.0037`) | `0.05` (`true`) · `0.0863` (`0.0859`) | `1,120 / 14,160 / 1,440` | `7,520 / 1,120` |
| `lif_pfj5_wide_g` | `bm=0.90, vr=0.0, ws=0.5` | `2.0` (`false`) | `6/13` | `0.1199` (`0.0408` / `0.1990`) | `0.5100` | `0.0766` / `0.002508` | `1e-5` (`true`) · `-0.0242` (`-0.0247`) | `0.05` (`true`) · `0.0401` (`0.0395`) | `960 / 14,000 / 1,280` | `7,440 / 1,040` |
| `tanh_matched` | `a=1.0, b0=0.0, ws=0.5` | `0.95` (`false`) | `351/351` | `0.8767` (`0.8587` / `0.8947`) | `0.8445` | `—` / `0.000000` | `1e-3` (`false`) · `0.4303` (`0.4297`) | `0.3` (`false`) · `0.2932` (`0.2926`) | `1,120 / 14,160 / 1,440` | `7,360 / 960` |
| `linear_ssm_matched` | `a=1.0, bz=0.0, ws=0.5` | `0.95` (`false`) | `192/351` | `0.9937` (`0.9956` / `0.9919`) | `0.9179` | `—` / `0.000094` | `0.1` (`true`) · `0.9375` (`0.9375`) | `0.5` (`false`) · `0.7130` (`0.7126`) | `1,120 / 14,160 / 1,440` | `7,440 / 1,040` |

*Per-benchmark online `R²` (`O1` / `O2`):* `lif_wide_tuned` Kal `-0.1414 / +0.1495`, NLMS `+0.0313 / +0.1414`; `lif_pfj5_wide_g` Kal `-0.1168 / +0.0683`, NLMS `+0.0080 / +0.0723`; `tanh_matched` Kal `+0.3238 / +0.5369`, NLMS `+0.1843 / +0.4021`; `linear_ssm_matched` Kal `+0.9113 / +0.9638`, NLMS `+0.6414 / +0.7847`.

---

## LIF Coupling-Gain Sweep (`G_LIF`, Confirmatory `40`-Seed Means)

| `g` | `lif_wide_tuned` `D1+D2` | `D1` | `D2` | `D3` | `fr` | `cl` | `lif_pfj5_wide_g` `D1+D2` | `F1` Subtractive `D1+D2` |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `0.05` | `0.0614` | `0.0385` | `0.0843` | `0.3813` | `0.0894` | `0.000913` | `0.0507` | `0.0706` |
| `0.15` | `0.0529` | `0.0272` | `0.0785` | `0.3838` | `0.0898` | `0.000912` | `0.0494` | `0.0681` |
| `0.35` | `0.0629` | `0.0294` | `0.0965` | `0.3916` | `0.0912` | `0.000919` | `0.0505` | `0.0771` |
| `0.75` | `0.0771` | `0.0218` | `0.1324` | `0.4523` | `0.0965` | `0.000983` | `0.0687` | `0.1256` |
| `1.25` | `0.1060` | `0.0202` | `0.1919` | `0.5060` | `0.1077` | `0.001157` | `0.0866` | `0.2027` |
| `2.0` | `0.1597` | `0.0359` | `0.2835` | `0.5698` | `0.1369` | `0.001892` | **`0.1199`** (`g*`) | **`0.2396`** |
| **`3.0`** | **`0.1959`** (`g*`) | **`0.0544`** | **`0.3373`** | `0.5775` | `0.1981` | `0.009404` | `0.1412` | `0.2225` |
| `4.5` | `0.1434` | `0.0145` | `0.2723` | `0.5812` | `0.2770` | `0.061434` | `0.1386` | `0.1840` |
| `6.5` | `0.1765` | `0.0504` | `0.3027` | `0.5275` | `0.3359` | `0.153237` | `0.1062` | `0.1410` |
| `9.0` | `0.1564` | `0.0528` | `0.2600` | `0.5007` | `0.3752` | `0.256053` | `-0.1600` | `0.1535` |
| `12.0` | `0.1170` | `0.0363` | `0.1978` | `0.4734` | `0.4029` | `0.364130` | `-2.7240` | `0.1773` |
| `16.0` | `0.0884` | `-0.0356` | `0.2124` | `0.4327` | `0.4244` | `0.470577` | `0.0695` | `0.1324` |
| `24.0` | `0.1134` | `0.0283` | `0.1985` | `0.1031` | `0.4450` | `0.606841` | `-0.2163` | `0.0386` |

---

## Firewalled Diagnostics (`F1–F4` — Strictly Exploratory; Cannot Rescue Failed Primary)

- **`F1` (LIF reset & spike-trace decay at frozen `op*`):**
  - Subtractive reset vs hard reset at `g* = 3.0`: **`+0.0267`** `[+0.0077, +0.0457]` (`29/40` seeds; `0.2225` vs `0.1959`; peaks at `g = 2.0` with `0.2396` on `D1+D2` and `0.6298` on `D3`) — still far below continuous baselines (`0.8767` / `0.9937`).
  - Trace decay sensitivity at `g* = 3.0`: shorter `beta_z = 0.75` gains **`+0.0915`** `[+0.0856, +0.0974]` (`40/40` seeds; less smearing of lag-5 pulses), whereas slower `beta_z = 0.97` loses **`-0.2701`** `[-0.2960, -0.2442]` (`0/40`).
- **`F2` (Causal EWMA centering ablation at frozen `(op*, g*, q*, mu*)`):**
  - Offline `D1+D2`: `+0.0108` `[+0.0066, +0.0150]` (`34/40`; uncentered `0.1851` vs centered `0.1959`); `D3`: `-0.0062` `[-0.0133, +0.0009]` (`15/40`; uncentered `0.5837`).
  - Online `fixed_kalman` `O1+O2`: `+0.0284` `[+0.0266, +0.0302]` (`40/40`; uncentered `-0.0243` → centered `0.0040`).
  - Online `cont_nlms` `O1+O2`: `+0.0506` `[+0.0469, +0.0543]` (`40/40`; uncentered `0.0357` → centered `0.0863`).
- **`F3` (`cont_nlms` vs `fixed_kalman` & algorithmic event-driven op proxy — NOT measured joules):**
  - On both LIF arms, `cont_nlms` beat `fixed_kalman` (`40/40` seeds): `lif_wide_tuned` `+0.0823` `[+0.0768, +0.0878]` (`0.0863` vs `0.0040`); `lif_pfj5_wide_g` `+0.0644` `[+0.0594, +0.0693]` (`0.0401` vs `-0.0242`). On both continuous arms, `fixed_kalman` beat `cont_nlms` (`40/40` seeds): `tanh_matched` `-0.1371` (`0.2932` vs `0.4303`), `linear_ssm_matched` `-0.2245` (`0.7130` vs `0.9375`).
  - Event-driven LIF op proxy (`lif_wide_tuned`): `606.77` substrate ops/step (`0.542×` of `1,120` dense clocked MAC), `13,647.41` with `fixed_kalman` (`0.964×`), `927.41` with `cont_nlms` (`0.644×` of `1,440`).
- **`F4` (Continuous & `lif_pfj5_wide_g` inverted-U check):**
  - `tanh_matched` (`g* = 0.95`): `D1+D2` `low +0.8269` / `high +0.7525` (`40/40`), `D3` `low +0.6509` / `high +0.5847` (`40/40`).
  - `linear_ssm_matched` (`g* = 0.95`): `D1+D2` `low +0.9410` / `high +1.0944` (`40/40`), `D3` `low +0.6951` / `high +1.0167` (`40/40`).
  - `lif_pfj5_wide_g` (`g* = 2.0`): `D1+D2` `low +0.0692` (`38/40`) / `high +0.3361` `[-0.0146, +0.6869]` (`33/40`), `D3` `low +0.2537` (`40/40`) / `high +0.8424` `[-0.2218, +1.9067]` (`40/40`).

---

## Reproduction

```bash
python3 pf-j20-spiking-wider/src/pf_j20.py
python3 pf-j20-spiking-wider/src/analyze.py
```

Outputs: `results/calibration.json`, `results/sweep_trials.csv` (`6,240` rows), `results/online_trials.csv` (`640` rows), `results/f1_lif_variants_trials.csv` (`1,800` rows), `results/f2_centering_trials.csv` (`280` rows), `results/summary.json`, `results/run_info.json`, and `results/pf_j20_plot.png`.
