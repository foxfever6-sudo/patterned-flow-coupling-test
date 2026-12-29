# PF-J19 — Retention-by-Freezing Mechanism Ablation: Fixed-Share Hedge `R + P` Responsibility Scaling vs No-Freeze (`R_k = 1.0, P_k[diag] += q_h`) on Fresh Switching Schedules (`R1–R3`)

- **Frozen protocol commit (BEFORE any code or calibration/test runs):** `cce7a5b47241bcd27d262c825ba2a6594a4e3df2` (`pf-j19-retention-ablation/PROTOCOL.md`, blob `1417642ad6deb118fd570b0184ad9d089b197a59`, amended from `671d3d5` with Reading B `P`-scaling reconciliation, R1 Arm 7 calibration-budget disclosure, and R2 deviation rule; zero protocol drift; `deviations: []` in `results/run_info.json`). **Dove read-only audit of `3bad682`:** confirmed all 3 protocol amendment points cleared, exact byte-for-bit reproduction (`max_abs_diff = 0.0`) across `calibration.json`, all 3 trial CSVs, and `summary.json`, zero leave-one-seed-out gate flips, and `PRIMARY FAILED (2/7)`. *(Process note: `3bad682` ran after Jessica's explicit yes before Dove's formal 3-point write-up; Dove subsequently verified all 3 points cleanly.)*
- **Non-reopening & kill-switch compliance:** Does **NOT** reopen PF-J18 (`Z1–Z6`, Paper 8 DOI `10.5281/zenodo.25768479`), PF-J17 (`H1–H5`, Paper 7 DOI `10.5281/zenodo.25751713`), or PF-J14 (`3×` decoupled Kalman). Uses locked Architecture v8 `1×` `fixed_kalman` / Fixed-Share Hedge readouts only.
- **Seed & calibration firewall:** Calibration seeds `11101–11110` (`R1_ret_balanced` ONLY); confirmatory test seeds `11201–11240` (`40` fresh paired seeds, run ONCE); fresh `stream_base = 1310000` (`840` primary rows in `results/trials.csv`, `480` firewalled `L1` rows in `results/l1_matched_knobs_trials.csv`, `240` firewalled `L3` rows in `results/l3_n40_continuity_trials.csv`). B2 gap invariant verified before calibration: `min_edge_gap(hedge_hyb_n48) = 0.071313 rad ≥ 0.045 rad`.
- **Calibration grid-edge & R1 asymmetry disclosure:**
  - `q_edge = false` across every arm (`8/8` Hedge arms + Arm 7).
  - Washout-safe upper gain cap `g = 0.995` (`g_edge = true`, where `1/(1 - g) = 200 = WASH`) was selected by all 4 specialist `N_s = 48` Hedge arms, `hedge_hyb_n48_nofreeze`, and both `L3` `N_s = 40` arms; `hedge_hyb_n48_nofreeze` also hit `eta = 4.0` (`eta_edge = true`) and `alpha_share = 0.05` (`alpha_edge = true`). `hedge_hyb_n48_freeze` (`g = 0.96, q = 1e-4, eta = 1.0, alpha = 0.005`) and `two_n48_shared_kalman` (`g = 0.985, q = 0.001`) were strictly interior on all parameters.
  - All 6 primary Hedge arms (`M1–M5` and `M6`'s `r_only`/`p_only` non-inferiority clauses) were strictly matched on MAC (`9,808`, `1.000×`), memory (`4,994` floats, `1.000×`), and calibration budget (`73` evals / `72` unique tuples). As disclosed in Protocol R1, Arm 7 (`two_n48_shared_kalman`, `19,008` MAC `1.938×`, `9,600` floats `1.922×`) received `48` two-knob `(g, q)` evaluations vs `73`/`72` four-knob evaluations for Hedge, which limits interpretation of `M6`'s shared-control sub-clause.
- **Supervision & compute disclosure:** All arms use **100% online scalar error supervision** (`D_in = D_out = 1`, `tanh` only) on toy simulated switching streams (`R1–R3`). MAC/step is an algorithmic compute proxy, NOT joules, hardware, or biological tissue.

---

## Primary Verdict: **PRIMARY FAILED (`2/7` PASSED `M5, M6` ONLY; `5/7` TRIGGERED `M1, M2, M3, M4, HB`) → PERMANENT KILL-SWITCH EXECUTED**

Testing Paper 8 §5.3's **retention-by-freezing conjecture** on three brand-new switching schedules (`R1–R3`, equal-benchmark `1/3` per-seed aggregate, `n = 40` fresh seeds `11201–11240`) **falsified the primary conjecture on specialist pairs** at exact matched `9,808` MAC (`1.000×`) and matched `73`-eval (`72`-unique) calibration budget:

- **Specialist pair (`M1–M4` ALL FAILED):** Disabling BOTH `R` and `P` responsibility scaling (`hedge_spec_n48_nofreeze`: `R_k = 1.0`, `P_k[diag] += q_h`) reduced `R1+R2+R3` equal-block `R²` by only **`+0.0046 [+0.0013, +0.0078]`** (`29/40` seeds; `0.5111` vs `0.5065` — far below `M1`'s `+0.02` bar), **reversed on untuned `R2_ret_long_intervene`** (`-0.0071 [-0.0111, -0.0031]`, `14/40`, failing `M2` — unfrozen specialists actually beat frozen specialists across the `1,600`-step interruption), **reversed on return-transient `r2_return100`** (`-0.0071 [-0.0141, -0.0001]`, `11/40`, failing `M3`), and cut off-regime weight drift by only **`+0.1777`** (`1.2421` vs `1.4199`, ratio `0.8748 ≥ 0.50`, failing `M4`).
- **Specialist Hedge vs the single shared `N = 96` readout (subject to R1 budget disclosure):** Even with BOTH `R` and `P` freezing completely disabled, `hedge_spec_n48_nofreeze` (`0.5065`) retained **`91.5%`** of `hedge_spec_n48_freeze`'s (`0.5111`) `+0.0536` margin over `two_n48_shared_kalman` (`0.4574`, `19,008` MAC), beating the shared `N = 96` readout by `+0.0491`. Moreover, `hedge_spec_n48_r_only` (`0.5128`, `P` scaling disabled) slightly outperformed `hedge_spec_n48_freeze` (`-0.0017`, within `M6`'s `-0.01` non-inferiority margin), while `hedge_spec_n48_p_only` (`0.5009`) underperformed `nofreeze` (`-0.0055`).
- **Narrow post-failure observation on non-specialized twin hybrids (`M5` PASS — cannot rescue failed primary):** On twin 50/50 hybrid reservoirs (`hedge_hyb_n48_freeze` vs `hedge_hyb_n48_nofreeze`, `M5` PASS), calibrated `R + P` freezing was associated with a `+0.0213 [+0.0168, +0.0257]` (`36/40`, `p_adj = 3.30e-11`) equal-block gain alongside lower-`q` (`q = 1e-4` vs `1e-3`) weight preservation (`off_drift_norm = 0.3081` vs `1.1768`, `r2_return100 = +0.3576` vs `+0.1106`; separately calibrated knobs — no twin-hybrid locked-knob `L1` check was run), yielding a negative 2×2 interaction (`-0.0167`, `L2`) — yet even frozen twin hybrids (`0.4878`) still lagged *unfrozen* specialists (`0.5065`).
- **Permanent Kill-Switch Executed (Section 7):** The primary retention-by-freezing conjecture is **FAILED and closed for this family** with no retuning. Firewalled `L1–L4` cannot rescue the failed primary.

| Gate | Pre-Registered Bar (`cce7a5b`, `1/3` `R1+R2+R3` aggregate) | Observed (`11201–11240`, `t_39` 95% CI, seed wins) | Verdict |
|---|---|---|---|
| **M1** (core spec freeze `eq`) | `spec_freeze - spec_nofreeze ≥ +0.02`, CI `> 0`, `> 0` on `R1, R2, R3` | **`+0.0046 [+0.0013, +0.0078]`** (`29/40`; `R1 +0.0147, R2 -0.0071, R3 +0.0062`) | **FAIL** (`< +0.02` & `R2 < 0`) |
| **M2** (untuned `R2` & `R3` `eq`) | Both `R2` & `R3`: `≥ +0.01`, CI `> 0` | `R2`: **`-0.0071 [-0.0111, -0.0031]`** (`14/40`); `R3`: `+0.0062 [+0.0019, +0.0104]` (`29/40`) | **FAIL** (`R2 < 0`, `R3 < +0.01`) |
| **M3** (return transient `r2_return100`) | `spec_freeze - spec_nofreeze ≥ +0.05`, CI `> 0`, `> 0` per bench | **`-0.0071 [-0.0141, -0.0001]`** (`11/40`; `R1 +0.0052, R2 -0.0193, R3 -0.0073`) | **FAIL** (reversed) |
| **M4** (weight drift cut `off_drift_norm`) | `drift(nofreeze) - drift(freeze) ≥ +0.20`, CI `> 0`, ratio `< 0.50` | **`+0.1777 [+0.1587, +0.1968]`** (`40/40`; `1.2421` vs `1.4199`, ratio **`0.8748`**) | **FAIL** (`< +0.20` & ratio `≥ 0.50`) |
| **M5** (hybrid twin freeze `eq`) | `hyb_freeze - hyb_nofreeze ≥ +0.02`, CI `> 0`, `> 0` per bench | **`+0.0213 [+0.0168, +0.0257]`** (`36/40`; `R1 +0.0185, R2 +0.0146, R3 +0.0306`) | **PASS** |
| **M6** (vs shared `N=96` & non-inf vs `r_only`/`p_only`) | vs shared `≥ +0.03` (CI `> 0`, `> 0` per bench); vs `r_only` & `p_only` `≥ -0.01` (CI `> -0.01`) | vs shared **`+0.0536 [+0.0463, +0.0610]`** (`39/40`; `R1 +0.0733, R2 +0.0223, R3 +0.0653`); vs `r_only` `-0.0017 [-0.0028, -0.0007]` (`14/40`); vs `p_only` `+0.0101 [+0.0084, +0.0118]` (`37/40`) | **PASS** *(subject to R1 budget disclosure)* |
| **HB** (Holm-Bonferroni, `α = 0.05`) | All 6 directional `p_adj < 0.05` | `M4 = 0.0, M6_sh = 0.0, M5 = 3.30e-11, M1 = 0.0206,` **`M2 = 1.0, M3 = 1.0`** | **FAIL** |

---

## Primary Arm Means (`11201–11240`, `840` rows)

| Arm | All-Eq (`1/3`) | `R1` | `R2` | `R3` | FirstBlks | Ret100 (`b≥2`) | Steady | Off-Drift | Off `tr(P)` | Latency | Cal Knobs `(g, q, η, α)` | MAC (Ratio) | Mem |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| `hedge_spec_n48_r_only` | **0.5128** | 0.5298 | 0.5395 | 0.4691 | 0.5662 | +0.2382 | 0.5507 | 1.2000 | 761.94 | 22.9 | `(0.995*, 0.05, 1.0, 0.02)` | `9,808` (`1.00×`) | `4,994` |
| `hedge_spec_n48_freeze` **(PRI)** | **0.5111** | 0.5331 | 0.5353 | 0.4648 | 0.5731 | +0.1880 | 0.5558 | 1.2421 | 683.15 | 33.2 | `(0.995*, 0.2, 0.5, 0.01)` | `9,808` (`1.00×`) | `4,994` |
| `hedge_spec_n48_nofreeze` | **0.5065** | 0.5184 | 0.5424 | 0.4587 | 0.5521 | +0.1952 | 0.5544 | 1.4199 | 134.42 | 35.8 | `(0.995*, 0.01, 1.0, 0.01)` | `9,808` (`1.00×`) | `4,994` |
| `hedge_spec_n48_p_only` | 0.5009 | 0.5201 | 0.5319 | 0.4509 | 0.5605 | +0.1793 | 0.5463 | 1.4833 | 131.67 | 23.7 | `(0.995*, 0.05, 1.0, 0.02)` | `9,808` (`1.00×`) | `4,994` |
| `hedge_hyb_n48_freeze` | 0.4878 | 0.4846 | 0.5367 | 0.4421 | 0.4319 | +0.3576 | 0.5311 | 0.3081 | 11.23 | 1.3 | `(0.960, 1e-4, 1.0, 0.005)` | `9,808` (`1.00×`) | `4,994` |
| `hedge_hyb_n48_nofreeze` | 0.4665 | 0.4661 | 0.5221 | 0.4115 | 0.4940 | +0.1106 | 0.5306 | 1.1768 | 21.39 | 2.8 | `(0.995*, 0.001, 4.0*, 0.05*)` | `9,808` (`1.00×`) | `4,994` |
| `two_n48_shared_kalman` | 0.4574 | 0.4597 | 0.5130 | 0.3995 | 0.4891 | +0.0968 | 0.5188 | 0.9993 | 43.64 | — | `(0.985, 0.001, —, —)` | `19,008` (`1.94×`) | `9,600` |

*(`*` indicates a grid-edge hit; `q_edge = false` everywhere.)*

---

## Firewalled Diagnostics (`L1–L4` — CANNOT Rescue Failed Primary)

- **L1 (Locked-Knob Sensitivity, `480` rows):**
  - At `hedge_spec_n48_freeze`'s high-`q` knobs `(0.995, 0.2, 0.5, 0.01)`, forcing `nofreeze` onto `q = 0.2` produces a large artificial drop (`freeze - nofreeze`: `+0.0354 [+0.0337, +0.0372]`, `40/40`; `ret100 +0.1160`, `40/40`; drift cut `+0.5541`, `40/40`; vs `r_only +0.0107`, vs `p_only +0.0304`).
  - Conversely, at `hedge_spec_n48_nofreeze`'s lower-`q` knobs `(0.995, 0.01, 1.0, 0.01)`, `freeze - nofreeze` shrinks back to `+0.0067 [+0.0043, +0.0091]` (`32/40`). Comparing primary (`+0.0046`) against `L1` (`+0.0354` at `q = 0.2`) shows that once `nofreeze` chooses its own optimal `q = 0.01`, `~87%` of the locked-knob gap disappears.
- **L2 (2×2 Factorial & `R`-vs-`P` Decomposition):**
  - Spectral state specialization (`spec - hyb`): **`+0.0232 [+0.0119, +0.0346]`** (`33/40`) with freeze ON, and **`+0.0399 [+0.0308, +0.0490]`** (`36/40`) with freeze OFF; 2×2 interaction `(spec freeze gain) - (hyb freeze gain) = -0.0167 [-0.0227, -0.0107]` (`7/40` — calibrated freezing was associated with a larger gain on twin hybrids than on specialists).
  - Single-channel decomposition on specialists: `r_only - nofreeze = +0.0063 [+0.0038, +0.0089]` (`33/40`; `ret100 +0.0430`, drift cut `+0.2198`), whereas `p_only - nofreeze = -0.0055 [-0.0075, -0.0036]` (`7/40`; `ret100 -0.0159`, drift cut `-0.0635`).
- **L3 (PF-J18 `N_s = 40` Exact-Size Continuity Check, `6,896` MAC `1.000×`, `240` rows):**
  - `hedge_spec_n40_freeze` (`q = 0.05`) vs `hedge_spec_n40_nofreeze` (`q = 0.01`): `eq +0.0120 [+0.0103, +0.0136]` (`40/40`, still below `M1`'s `+0.02` bar; `R1 +0.0150, R2 +0.0057, R3 +0.0152`), `ret100 +0.0305 [+0.0245, +0.0364]` (`36/40`, below `M3`'s `+0.05`), drift cut `+0.2590 [+0.2384, +0.2796]` (`40/40`). Confirms the specialist freeze effect remains modest (`+0.005` to `+0.012`) across both `N_s = 48` and `N_s = 40`.
- **L4 (Covariance & Telemetry):** Both `spec_freeze` (`off_trace_P = 683.15` at `q = 0.2`) and `spec_r_only` (`761.94` at `q = 0.05`) maintained large inactive `tr(P)` and large off-regime drift (`1.242` / `1.200`), contrasting sharply with low-`q` `hyb_freeze` (`off_trace_P = 11.23`, `off_drift_norm = 0.308`).

![PF-J19 summary plot](results/pf_j19_plot.png)

---

## Honest Bottom Line

PRIMARY FAILED (`2/7` passed `M5, M6`; `5/7` triggered `M1, M2, M3, M4, HB`; zero protocol deviations; Dove byte-identical reproduction `max_abs_diff = 0.0`) → **permanent kill-switch executed**: on fresh switching schedules `R1–R3` and fresh seeds `11201–11240` (`cce7a5b`), PF-J19 **falsified the retention-by-freezing conjecture as the main driver of specialist Fixed-Share Hedge's switching advantage** on these toy simulated `N_s = 48` (`N_s = 40` in `L3`) benchmarks. On specialist pairs, disabling both `R` and `P` scaling cost only `+0.0046` equal-block `R²` (`R2` reversed `-0.0071`; `r2_return100` reversed `-0.0071`; drift ratio `0.875`), and unfrozen specialist Hedge (`0.5065`) still kept `~91.5%` of Hedge's advantage over the shared `N = 96` readout (`0.4574`, subject to R1 budget disclosure). By contrast, on non-specialized twin hybrids (`M5`), calibrated `R + P` freezing was associated with a `+0.0213` (`36/40`) gain and lower-`q` (`q = 1e-4` vs `1e-3`) weight preservation (`drift 0.308` vs `1.177`; separately calibrated knobs, no twin-hybrid locked-knob `L1` check was run), though frozen twin hybrids still trailed unfrozen specialists. PF-J18 (`Z1–Z6`) remains closed; no retuning of this ablation family. Serious testable question, clean falsification, never proven.
