# PF-J13 — Drift-vs-Noise Decoupled Kalman (Per-Channel `P_d, Q_{t,d}, R_{t,d}`, 3D MIMO, tanh + linear_ssm, N1–N5)

- **Standalone public protocol freeze commit (before any code or test seeds):** `690f62caadd23584f0d22d3c083d8f320540fcdf` ([PROTOCOL.md](PROTOCOL.md), amended from `c750657` with Dove's surgical GO fixes: `d_frac^2` in `Q`, 200-step post-shift `U8` window, unified `N6_colored_ar1_diag`, explicit cell-win rule).
- **Seed firewall:** Calibration `5101–5110` (`N1 + N2` ONLY), single confirmatory test sweep `5201–5240` (`40` fresh paired seeds → `2,800` primary rows in `results/trials.csv`, `560` firewalled `E3` diagnostic rows in `results/e3_colored_trials.csv`), fresh `stream_base = 710000`, wall time `159.2s`.
- **Supervision & compute disclosure:** All 7 arms use **100% online 3D vector error supervision** (`e_t in R^3`). Primary arm `decoupled_perch_qr` uses `3×` full `80×80` covariance matrices (`P_0, P_1, P_2`) plus coherent-gradient detector (`1,076` ops/step) = **`40,835` total MAC/step (`39,716` readout-only)** and **`19,686` floats** (**`2.88×`** `adaptive_floor1` MAC, **`28.3×`** `cont_nlms` total MAC / **`122.6×`** readout MAC). MAC is an algorithmic compute proxy, NOT joules.

---

## Primary Verdict: **PRIMARY FAILED (`4/8` PASSED, `4/8` TRIGGERED)**

`decoupled_perch_qr` **PASSED `U2, U4, U6, U7`** and **FAILED `U1, U3, U5, U8`** (strict conjunction; firewalled `E1–E3` diagnostics cannot rescue a failed primary):

| Falsifier | Criterion (`decoupled_perch_qr`, seeds `5201–5240`) | Observed (`t_39` 95% CI where applicable) | Verdict |
|---|---|---|---|
| **U1** (`N3` combined drift+amp) | vs `fixed` `>= -0.02` pool & eq (both classes); vs `af1` eq `> +0.02` | vs `fixed`: `-0.0186` pool, **`-0.0418` eq** (`tanh -0.0036`, **`lin -0.0799`**, `0/40` seeds); vs `af1` eq **`+0.0162`** (`[+0.0117, +0.0208]`, `36/40`, `< +0.02`) | **FAIL** |
| **U2** (`N4` cross-ch noise+drift) | vs `fixed` `>= +0.02` pool & `> 0` both classes (pool & eq); blk3 clean `ch2 >= -0.02` | vs `fixed`: `+0.0675` pool (`40/40`), `tanh +0.0784 / +0.0645 eq`, `lin +0.0566 / +0.0293 eq`; clean `ch2`: `tanh +0.0037`, `lin +0.0020` | **PASS** |
| **U3** (`N5` & 6 stress eq cells) | `N5` vs `fixed >= +0.01` pool & `> 0` both classes eq; `>= 5/6` stress eq vs `af1` & `fixed` | `N5` pool `+0.0286` (`39/40`), `lin_eq +0.0167`, **`tanh_eq -0.0004`**; wins vs `af1` `5/6`, vs `fixed` **`3/6`** | **FAIL** |
| **U4** (Stationary `N1+N2` safety) | vs `fixed >= -0.01` pool & eq; `>= -0.02` all `4/4` cells | `+0.0031` pool, `+0.0033` eq (`40/40`); all `4/4` cells positive (`+0.0071, +0.0010, +0.0022, +0.0022`) | **PASS** |
| **U5** (Post-shock blk4 `N3–N5`) | vs `fixed > 0` pooled; `>= 5/6` stress6 & `>= 3/4` `{N3, N5}` | pooled **`-0.0313`** (`[-0.0391, -0.0235]`, `4/40`); **`2/6`** cells (`N4` only: `+0.1324, +0.0295`), **`0/4`** on `{N3, N5}` (`lin/N3 -0.2989`) | **FAIL** |
| **U6** (HARD vs `continuous_ctrl`) | `>= 3/4` family (pool & eq); `>= 5/6` stress6 & `>= 3/4` `{N3, N5}` eq | `4/4` fam pool, `4/4` fam eq, `6/6` stress6 eq, `4/4` `{N3, N5}` eq (`+0.2405` all, `40/40`, `400/400` rows) | **PASS** |
| **U7** (Factorial isolation) | vs `perch_r_only` `N3` eq `> +0.02` (`>0` both); vs `shared_qr` `N4` `ch2 > +0.02` (`>0` both) & `N4` eq `> 0` | vs `perch_r_only` `N3` eq `+0.0332` (`40/40`: `+0.0269 / +0.0396`); vs `shared_qr` `N4 ch2` `+0.0212` (`36/40`: `+0.0318 / +0.0106`), `N4` eq `+0.0058` (`40/40`) | **PASS** |
| **U8** (Bilateral mechanism) | Each class: (1) 200-step drift `Q/q > 1.5`; (2) `N4 ch0` `Q/q < 1.2, R > 1.5`; (3) `N4 ch2` `R < 1.2`; (4) blk4 late recovery | (1) **FAIL** both (`N4 ch2 w200: 1.0104 / 1.0072`; `N3 w200: 1.0329 / 1.0177`); (2) **PASS** both (`Q/q 1.066 / 1.074`, `R 74.44 / 62.34`); (3) **FAIL `tanh`** (`1.4835`, `w50 1.7785`), PASS `lin` (`1.1586`); (4) **PASS** both | **FAIL** |

---

## Frozen Calibration Knobs (`5101–5110`, `N1 + N2` ONLY)

- **`tanh`:** `q = 0.001` (`edge=False`), `alpha = 0.005` (`edge=False`), `s_ref = 0.091545`, `s_ref_d = [0.099655, 0.090226, 0.084754]`, `mu = 0.5` (`edge=False`).
- **`linear_ssm`:** `q = 0.001` (`edge=False`), **`alpha = 0.002` (`alpha_edge = True` — lower grid edge, timescale `tau = 500` steps)**, `s_ref = 0.091537`, `s_ref_d = [0.086074, 0.091975, 0.096562]`, `mu = 0.5` (`edge=False`).
- **Theory-locked (zero tuning):** `beta = 0.05` (`null_beta = 0.025641`), `eta_q = 10.0`, `Q_max = 50.0 * q = 0.05`.
- **Clipping:** `tanh = 0.00000`, `linear_ssm = 0.00054` mean.

---

## Arm Means (`5201–5240`, Pooled Across `tanh` + `linear_ssm`, `N1–N5`)

| Arm | All R² | All Eq-Blk R² | Stat R² | `N3` Eq | `N4` Eq | `N4` blk3 `ch2` | `N5` Eq | Stress Post | Total MAC/step | Readout MAC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`decoupled_perch_qr` (PRI)** | **0.7300** | **0.7675** | 0.8740 | 0.6289 | **0.6797** | **0.7055** | **0.7857** | 0.6775 | **40,835** (`2.88×`) | **39,716** |
| `perch_r_only` | 0.7258 | 0.7583 | 0.8719 | 0.5956 | 0.6796 | 0.7048 | 0.7771 | 0.6246 | 39,771 (`2.81×`) | 38,652 |
| `shared_qr` (`1×` MAC) | 0.7282 | 0.7628 | **0.8743** | 0.6229 | 0.6739 | 0.6843 | 0.7731 | 0.6505 | 15,223 (`1.07×`) | 14,104 |
| `adaptive_floor1` | 0.7250 | 0.7575 | 0.8729 | 0.6127 | 0.6729 | 0.6822 | 0.7613 | 0.6228 | 14,166 (`1.00×`) | 13,047 |
| `fixed_kalman` | 0.7132 | 0.7635 | 0.8708 | **0.6706** | 0.6328 | 0.7026 | 0.7776 | 0.7087 | 14,159 (`1.00×`) | 13,040 |
| `continuous_control` | 0.4895 | 0.4854 | 0.4828 | 0.5223 | 0.5521 | -0.2518 | 0.5523 | 0.5989 | 14,160 (`1.00×`) | 13,041 |
| `cont_nlms` (`O(N)`) | 0.6591 | 0.7219 | 0.8292 | 0.6449 | 0.6030 | 0.6740 | 0.7119 | **0.7204** | **1,443** (`0.10×`) | **324** |

- **Cell win counts across all 7 arms:**
  - `4` `(class × {VAR, Lorenz})` family pooled cells: `decoupled_perch_qr 2/4` (both Lorenz), `shared_qr 2/4` (both VAR), all others `0/4`.
  - `6` `(class × {N3, N4, N5})` stress equal-block cells: `decoupled_perch_qr 3/6` (`tanh/N4`, `lin/N4`, `lin/N5`), `fixed_kalman 3/6` (`tanh/N3`, `tanh/N5`, `lin/N3`), all others `0/6`.

---

## Mechanistic Diagnosis: Why `U1, U3, U5, U8` Failed Despite Passing `U2, U4, U6, U7`

1. **Why `U8` Clause 1 failed (`Q/q ≈ 1.01–1.03` instead of `> 1.5`):** Under `beta = 0.05` (`tau = 20`) inside an `N = 80` online-updating reservoir, normalized gradient coherence `d_frac` on abrupt `W*` step shifts (`N3`, `N4 ch2`) stays tiny (`mean d_frac_blk3 = 0.003–0.008`, far below `0.5–0.8`). While Dove's `d_frac^2` fix cleanly succeeded on white-noise restraint (`U8` Clause 2 PASS: `N4 ch0 Q/q = 1.066 / 1.074`), squaring tiny `d_frac` also suppressed drift `Q`-boost to `1.01–1.03` — too weak to re-inflate `P` rapidly during combined drift + amplitude shifts.
2. **Why `U1` & `U5` failed (post-shock hysteresis on `N3` block 4):** `linear_ssm` calibrated **`alpha = 0.002`** (lower grid edge, `tau = 500` steps). After `N3` block 3 (`amp = 4.0` pushes `R_{t,0}` to `19.75`), `s_{t,0}` decays so slowly that in late block 4 (`t >= 3500`) `R_{t,0}` is still `12.57` (and `15.64` on `N5`), starving Kalman gain right when `W*` resets to `C0` (`linear_ssm N3 blk4 = 0.2210` vs `fixed_kalman 0.5198`, `-0.2989`). By contrast, stateless `cont_nlms` (`0.5895`) and `fixed_kalman` (`0.5198`) suffer zero variance-EWMA hysteresis after amplitude drops.
3. **What genuinely worked (`U2, U4, U6, U7`):** Per-channel `(P_d, R_{t,d})` completely eliminated PF-J12's clean-channel collateral damping (`N4` blk3 `ch2`: `+0.0028` vs `fixed_kalman`, `+0.0233` vs `adaptive_floor1`, `+0.0212` vs `shared_qr`), and even weak `Q/R` decoupling beat `perch_r_only` on `40/40` seeds on `N3` eq-block (`+0.0332`, lifting `lin N3 blk4` from `0.0659` to `0.2210`) and lifted `decoupled_perch_qr` to `#1` overall all-bench pooled (`0.7300`) and equal-block (`0.7675`) R² (`+0.0168 / +0.0040` vs `fixed_kalman`, `40/40` pooled seeds).

---

## Firewalled Diagnostics (`E1–E3` — CANNOT Rescue Primary)

- **E1 (`shared_qr`, `1×` MAC `15,223`):** ALSO FAILED (`6/8` triggered: `U1, U2, U3, U5, U7, U8`). Still beats `adaptive_floor1` on **`40/40` seeds** across every benchmark (`+0.0032` all, `+0.0052` eq, `+0.0103` `N3_eq`, `+0.0119` `N5_eq`, `+0.0277` post-shock) at only `+7.5%` MAC (`1.07×`), and wins `2/4` family cells (both VAR).
- **E2 (`perch_r_only` & `cont_nlms`):** `perch_r_only` (`2.81×` MAC) collapses to `0.0659` on `linear_ssm N3` blk4 without `Q` decoupling. `cont_nlms` (`1,443` total MAC = `3.53%` of primary; `324` readout MAC = `0.82%` of primary) achieves `90.3%` pooled / `94.1%` equal-block of primary R² (`0.6591 / 0.7219`) and **beats `decoupled_perch_qr` on `N3_eq` (`+0.0160`, `31/40`) and `stress_post` (`+0.0429`, `37/40`)** due to zero post-shock variance hysteresis.
- **E3 (Colored AR(1) noise `N6_colored_ar1_diag`, `phi = 0.7`, `560` rows):** Explicitly confirms the theoretical colored-noise boundary — temporal correlation pushes `decoupled_perch_qr` `d_frac` to `0.0401` and inflates `Q_{t,0}/q = 3.584` (vs `1.07` under white noise), leaving `decoupled_perch_qr` `-0.0358` behind `fixed_kalman` (`[-0.0373, -0.0344]`, `0/40` seeds; `0.7395` vs `0.7754` pooled, `0.8638` vs `0.8763` eq-block), while still beating `adaptive_floor1` by `+0.0111` (`40/40`) and protecting clean `ch2` (`0.9684` vs `0.9269`).

![PF-J13 summary plot](results/pf_j13_plot.png)

---

## Honest Bottom Line

PRIMARY FAILED (`U1, U3, U5, U8` triggered; `U2, U4, U6, U7` passed; firewalled `E1–E3` do not rescue): on 3D MIMO non-delay VAR(2) and Lorenz-63 (`5201–5240`, frozen protocol `690f62c`), per-channel decoupled Kalman (`decoupled_perch_qr`, `2.88×` MAC, 100% vector error supervision) eliminates anisotropic clean-channel collateral damping (`U2`), passes factorial isolation (`U7`), and sweeps `continuous_control` (`U6`), reaching the highest all-bench pooled (`0.7300`) and equal-block (`0.7675`) R² — **but** squared coherence `d_frac^2` under `beta = 0.05` barely activates `Q`-boost (`1.01–1.03` vs `> 1.5`, failing `U8`) and slow calibrated `alpha = 0.002` on `linear_ssm` causes severe post-shock `R` hysteresis on `N3` block 4 (`-0.2989` vs `fixed_kalman`, failing `U1, U3, U5`), while colored AR(1) noise (`E3`) degrades it `-0.0358` below `fixed_kalman`. An empirical boundary on two toy `N = 80` substrates — never proven.
