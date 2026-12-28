# PF-J14 — Final Kill-Switched Drift-vs-Noise Decoupled Kalman (Asymmetric `alpha_down = 0.05`, Amplitude-Invariant Deadband Linear `d_frac`, Hard Compute Bar vs `shared_qr`)

- **Standalone amended public protocol freeze commit (before any code or test seeds):** `09f1351cb7589a674cf9dd8238bbe31c606c36b9` ([PROTOCOL.md](PROTOCOL.md), amended from `2e93bcb` with Dove's 3 surgical GO fixes: `Q = q*(1 + 49*d_frac)` decoupled from `ratio_cap`, `null_hi = 4/19 ≈ 0.210526`, `50`-step `V8.1` window, `s_0 = val_0` `s_ref_asym` init).
- **Seed firewall:** Calibration `6101–6110` (`N1 + N2` ONLY), single confirmatory test sweep `6201–6240` (`40` fresh paired seeds → `2,800` primary rows in `results/trials.csv`, `560` firewalled `E3` diagnostic rows in `results/e3_colored_trials.csv`), fresh `stream_base = 810000`, wall time `167.0s`.
- **Supervision & compute disclosure:** All 7 arms use **100% online 3D vector error supervision** (`e_t in R^3`). Primary arm `decoupled_perch_qr` uses `3×` full `80×80` covariance matrices (`P_0, P_1, P_2`) + detector = **`40,837` total MAC/step (`39,719` readout-only)** and **`19,686` floats** (**`2.88×`** `adaptive_floor1`, **`2.68×`** `shared_qr`, **`28.3×`** `cont_nlms` total / **`122.6×`** readout MAC). MAC is an algorithmic compute proxy, NOT joules.

---

## Primary Verdict: **PRIMARY FAILED (`5/9` PASSED, `4/9` TRIGGERED) → PERMANENT KILL-SWITCH TRIGGERED**

`decoupled_perch_qr` **PASSED `V2, V4, V6, V7, V9`** and **FAILED `V1, V3, V5, V8`**. Under the binding Section 7 kill-switch rule, **`3×` per-channel `P_d` drift-vs-noise decoupled Kalman is PERMANENTLY RETIRED** (no PF-J15 retry), and the Reference Architecture learning layer locks to the `1×`/`O(N)` Pareto frontier (`fixed_kalman` / `adaptive_floor1` / symmetric `shared_qr` + `cont_nlms`). Firewalled `E1–E3` diagnostics cannot rescue the primary.

| Falsifier | Criterion (`decoupled_perch_qr`, seeds `6201–6240`) | Observed (`t_39` 95% CI where applicable) | Verdict |
|---|---|---|---|
| **V1** (`N3` combined drift+amp) | vs `fixed` `>= -0.02` pool & eq (both classes); vs `af1` eq `> +0.02` | vs `fixed`: **`-0.0844` pool**, **`-0.1019` eq** (`[-0.1165, -0.0874]`, `0/40`; `tanh -0.0320`, **`lin -0.1719`**); vs `af1` eq **`-0.0429`** (`[-0.0561, -0.0296]`, `5/40`) | **FAIL** |
| **V2** (`N4` cross-ch noise+drift) | vs `fixed` `>= +0.02` pool & `> 0` both classes (pool & eq); blk3 clean `ch2 >= -0.02` | vs `fixed`: `+0.0734` pool (`40/40`), `tanh +0.0819 / +0.0690 eq`, `lin +0.0649 / +0.0355 eq`; clean `ch2`: `tanh -0.0060`, `lin -0.0088` | **PASS** |
| **V3** (`N5` & 6 stress eq cells) | `N5` vs `fixed >= +0.01` pool & `> 0` both classes eq; `>= 5/6` stress eq vs `af1` & `fixed` | `N5` pool `+0.0330`, `tanh_eq +0.0073`, `lin_eq +0.0297`; wins `5/6` vs `af1`, **`4/6` vs `fixed`** (loses both `N3` cells) | **FAIL** |
| **V4** (Stationary `N1+N2` safety) | vs `fixed >= -0.01` pool & eq; `>= -0.02` all `4/4` cells | `+0.0093` pool, `+0.0105` eq (`40/40`); cells `+0.0074, +0.0133, -0.0006, +0.0172` | **PASS** |
| **V5** (Post-shock blk4 `N3–N5`) | vs `fixed > 0` pooled; `>= 5/6` stress6 & `>= 3/4` `{N3, N5}` | pooled **`-0.0535`** (`[-0.0701, -0.0369]`, `7/40`); **`4/6`** cells (`N4, N5` pass), **`2/4`** on `{N3, N5}` (`tanh/N3 -0.0952`, **`lin/N3 -0.4107`**) | **FAIL** |
| **V6** (HARD vs `continuous_ctrl`) | `>= 3/4` fam (pool & eq); `>= 5/6` stress6 & `>= 3/4` `{N3, N5}` eq | `4/4` fam pool, `4/4` fam eq, `6/6` stress6 eq, `4/4` `{N3, N5}` eq | **PASS** |
| **V7** (Factorial isolation) | vs `perch_r_only` `N3` eq `> +0.02`; vs `shared_qr` `N4 ch2 > +0.02` & `N4 eq > 0` | vs `perch_r_only` `N3` eq `+0.0340` (`40/40`); vs `shared_qr` `N4 ch2` `+0.0863` (`40/40`), `N4 eq +0.0104` (`40/40`) | **PASS** |
| **V8** (Bilateral mech & abs `R < 3`) | Each class: (1) 50-step `Q/q > 1.5`; (2) `N4 ch0` `Q/q < 1.2, R > 1.5`; (3) `N4 ch2 R < 1.2`; (4) late4 abs `R < 3.0` & `Q/q < 1.5` | (1) **FAIL** (`N4 ch2 w50: 1.0367 / 1.2150`; `N3 w50: 1.3265 / 1.5203`); (2) **PASS** both (`Q/q 1.000 / 1.009`, `R 115.4 / 151.2`); (3) **FAIL** both (`R_ch2 1.65 / 1.47`); (4) **FAIL** (`R_late4` PASS `< 1.54` everywhere, **but `q_n5_ch2_late4 = 3.54 / 4.82 > 1.5`!**) | **FAIL** |
| **V9** (Compute bar vs `shared_qr`) | `decoupled_perch_qr - shared_qr >= +0.015` `stress_eq` & `> 0` both classes | **`+0.0303`** (`[+0.0255, +0.0352]`, `40/40`; `tanh +0.0208`, `lin +0.0398`) — *note: driven by asymmetric `shared_qr` collapsing on `N3` (`0.5031`), while `fixed_kalman` (`0.6947`) beat `decoupled_perch_qr` (`0.6843`)* | **PASS** |

---

## Frozen Calibration Knobs (`6101–6110`, `N1 + N2` ONLY)

- **`tanh`:** `q = 0.001` (`edge=False`), `alpha_sym = 0.005` (`edge=False`, `s_ref_sym = 0.08658`), **`alpha_asym = 0.002` (`alpha_asym_edge = True`, lower edge; `alpha_down = 0.05` = `25:1` ratio)**, `s_ref_asym_mse = 0.01785`, `s_ref_asym_d = [0.01224, 0.01111, 0.01069]`, `mu = 0.5` (`edge=False`).
- **`linear_ssm`:** `q = 0.001` (`edge=False`), `alpha_sym = 0.002` (`alpha_sym_edge = True`, `s_ref_sym = 0.08488`), **`alpha_asym = 0.002` (`alpha_asym_edge = True`, lower edge; `alpha_down = 0.05` = `25:1` ratio)**, `s_ref_asym_mse = 0.01691`, `s_ref_asym_d = [0.00934, 0.01276, 0.01101]`, `mu = 0.5` (`edge=False`).
- **Theory-locked:** `beta = 0.10`, `null_beta = 1/19`, `null_hi = 4/19 ≈ 0.210526`, `eta_q = 49.0`, `Q_max = 50*q = 0.05`, `alpha_down_floor = 0.05`.
- **Clipping:** `tanh = 0.00000`, `linear_ssm = 0.00124` mean.

---

## Arm Means (`6201–6240`, Pooled Across `tanh` + `linear_ssm`, `N1–N5`)

| Arm | All R² | All Eq R² | Stat R² | Stress Eq | `N3` Eq | `N4` Eq | `N4` `ch2` | `N5` Eq | Post | Total MAC | Rd MAC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`decoupled_perch_qr` (PRI)** | 0.7208 | 0.7609 | 0.8771 | 0.6843 | 0.5744 | **0.6830** | 0.6964 | **0.7956** | 0.6584 | **40,837** (`2.88×`) | **39,719** |
| `perch_r_only` (asym) | 0.7034 | 0.7407 | 0.8585 | 0.6637 | 0.5404 | 0.6827 | 0.6953 | 0.7678 | 0.6094 | 39,773 (`2.81×`) | 38,655 |
| `shared_qr` (asym, `1×`) | **0.7229** | 0.7439 | **0.8801** | 0.6540 | 0.5031 | 0.6726 | 0.6101 | 0.7863 | 0.5235 | 15,223 (`1.07×`) | 14,105 |
| `adaptive_floor1` (sym) | **0.7229** | 0.7560 | 0.8702 | 0.6815 | 0.6172 | 0.6721 | 0.6745 | 0.7552 | 0.6246 | 14,165 (`1.00×`) | 13,047 |
| `fixed_kalman` | 0.7127 | **0.7629** | 0.8678 | **0.6947** | **0.6763** | 0.6308 | **0.7038** | 0.7771 | 0.7120 | 14,158 (`1.00×`) | 13,040 |
| `continuous_control` | 0.4884 | 0.4840 | 0.4837 | 0.5389 | 0.5146 | 0.5502 | -0.2617 | 0.5520 | 0.5967 | 14,159 (`1.00×`) | 13,041 |
| `cont_nlms` (`O(N)`) | 0.6583 | 0.7210 | 0.8297 | 0.6509 | 0.6391 | 0.6002 | 0.6410 | 0.7133 | **0.7168** | **1,442** (`0.10×`) | **324** |

- **7-arm cell win counts:**
  - `family_4` pooled: `adaptive_floor1 2/4` (both VAR), `shared_qr 1/4` (`tanh/Lorenz`), `decoupled_perch_qr 1/4` (`lin/Lorenz`).
  - `stress_eq_6`: `decoupled_perch_qr 4/6` (`N4, N5` both classes), `fixed_kalman 2/6` (`N3` both classes).
- **Headline reality check:** `fixed_kalman` (`14,158` MAC) **beat `decoupled_perch_qr` (`40,837` MAC)** on pooled `stress_eq` (`0.6947` vs `0.6843`, `-0.0104`, `10/40` seeds for primary) AND on all-bench equal-block R² (`0.7629` vs `0.7609`) at `1/2.88` the MAC!

---

## Mechanistic Diagnosis — Three Structural Limits Established

1. **`25:1` asymmetric EWMA (`alpha_up = 0.002`, `alpha_down = 0.05`) flushed late-blk4 `R` (`< 1.54` everywhere) but worsened `N3` blk3/blk4:** Lowering `s_ref_asym_d` `~8×` (`0.011` vs `0.086`) amplified `R_{t,0}` during `N3` blk3 (`amp = 4.0` + `W* = C2`) from `29.0 / 19.8` (PF-J13) to **`44.1 / 54.2`**, freezing `W_out[:, 0]` at stale weights (`lin N3 blk3 = 0.3961` vs `fixed 0.6745`, `blk4 = 0.1266` vs `fixed 0.5373` = `-0.4107`; asymmetric `shared_qr` collapsed to `-0.4625` on `lin N3 blk4`).
2. **Fundamental coherence confounder exposed in `V8.1` & `V8.4`:**
   - On **VAR step drift (`N3, N4 ch2`)**, online Kalman whitens residuals too quickly for `coh > 4/19` to trigger strongly (`N4 ch2 w50 Q/q = 1.037 / 1.215`, `tanh N3 w50 = 1.327`, failing `V8.1`), even while `N4 ch0` white-noise restraint was exact (`Q/q = 1.000 / 1.009`, passing `V8.2`).
   - Conversely, on **clean stationary chaotic Lorenz-63 (`N5` late blk4)**, persistent *nonlinear approximation residual* `e_t = f(x_t) - x_t^T W` aligns deterministically with `x_t`, pushing **`q_n5_ch2_late4 = 3.54` (`tanh`) and `4.82` (`lin`) (`> 1.5`, failing `V8.4`!)**.
   - **Takeaway:** Online gradient coherence cannot cleanly separate *concept drift* from *persistent nonlinear model-misspecification error* (Lorenz) or *colored AR(1) observation noise* (`E3`).
3. **`E3` colored AR(1) noise (`phi = 0.7`, `560` rows) & `E1`/`E2` (firewalled — cannot rescue primary):**
   - **E1 (`shared_qr`, asymmetric):** FAILED `5/7` (`V1, V2, V3, V5, V8`); asymmetric `25:1` EWMA hurt `shared_qr` on `N3` (`-0.1142` vs `adaptive_floor1`), showing PF-J13's **symmetric** `1×` `shared_qr` was strictly better behaved on `N3` (`0.6229` vs `0.5031`).
   - **E2 (`cont_nlms`):** `1,442` total / `324` readout MAC (`3.53%` of primary MAC) reached `94.8%` of primary equal-block R² (`0.7210 / 0.7609`) and beat `decoupled_perch_qr` on `N3_eq` (`+0.0647`, `37/40`) and `stress_post` (`+0.0583`, `35/40`, `#1` overall post-shock `0.7168`).
   - **E3 (`N6_colored_ar1_diag`, `phi = 0.7`):** `decoupled_perch_qr` still inflated `Q_{t,0}/q = 2.477` (`R_0 = 115.0`) and lost **`-0.0392`** to `fixed_kalman` (`[-0.0411, -0.0373]`, `0/40` seeds), confirming the colored-noise boundary persists even under `null_hi = 4/19`.

![PF-J14 summary plot](results/pf_j14_plot.png)

---

## Honest Bottom Line (Kill-Switch Executed)

PRIMARY FAILED (`V1, V3, V5, V8` triggered; `V2, V4, V6, V7, V9` passed) → **PERMANENT KILL-SWITCH TRIGGERED**: on 3D MIMO non-delay VAR(2) and Lorenz-63 (`6201–6240`, frozen protocol `09f1351`), asymmetric `alpha_down = 0.05` flushed late-block-4 `R` (`< 1.54`) and `null_hi = 4/19` achieved exact white-noise `Q` restraint (`1.000–1.009`), **but** `25:1` asymmetry over-inflated `R` during `N3` block 3 (`44–54`) collapsing `N3_eq` (`-0.1019` vs `fixed_kalman`, `0/40`) and `N3` blk4 (`-0.4107` on `linear_ssm`), while online gradient coherence still under-fired on VAR step drift (`1.04–1.33`) yet falsely fired (`3.54–4.82`) on clean stationary Lorenz nonlinear residuals and colored AR(1) noise (`-0.0392` vs `fixed_kalman`). `fixed_kalman` beat `decoupled_perch_qr` on pooled `stress_eq` (`0.6947` vs `0.6843`) at `1/2.88` MAC. **`3×` per-channel `P_d` decoupled Kalman is permanently retired; no PF-J15 retry.** An empirical boundary on two toy `N = 80` substrates — never proven.
