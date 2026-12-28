# PF-J12 — 3D MIMO Non-Delay Non-Stationary Benchmark — RESULTS

- **Protocol separate public commit BEFORE any code or test seeds:** `8577243af7b5ad2c70a43b61868a8e621c11c726` (`PROTOCOL.md` untouched after freeze; minor spec clarification: `0.7521` in §3 is Frobenius norm ratio `||A1_off||_F / ||A1||_F`, exact squared energy ratio `0.5657`).
- **Calibration (`3501–3510`, `M1 + M2` only, stream base `610000`, bisection converged within `0.25 ± 0.005`):**
  - `tanh` (all interior): `q=1e-3`, `alpha=0.002`, `rho=2.0`, `s_ref=0.086560`, `mu=0.5`, `theta_sel=0.5104` (`24.64%`).
  - `linear_ssm`: `q=1e-3`, `alpha=0.1` (**upper edge**; Dove ablation at `alpha=0.2, 0.3` confirmed no gain), `rho=0.5`, `s_ref=0.087340`, `mu=0.5`, `theta_sel=0.6667` (`24.63%`).
- **Test (`3601–3640`, 40 fresh paired seeds, run once):** `2,400` rows (`6` arms × `5` non-delay 3D MIMO benchmarks × `2` classes), wall `91.1s`. `linear_ssm` mean `clip_frac = 0.100%`; `tanh = 0.000%`.
- **Dove independent clean-room audit (2026-12-28):** independent reimplementation from `8577243:PROTOCOL.md` alone reproduced all primary & diagnostic metrics and replicated every verdict identically on 40 fresh out-of-sample seeds (`4601–4640`); pushed files now enable exact bit-for-bit `max_abs_diff = 0` check.
- **Supervision & compute disclosure:** 100% vector error supervision every step across all arms; `MAC/step` is a compute proxy, not joules.

---

## Official Primary Verdict (`adaptive_floor1`, `T1–T8`): **FAILED ONLY ON `T6`** (`7/8` passed including every per-cell floor; `T6` hard falsifier triggered)

- **T1 PASS (stress rescue + per-cell floor vs `fixed_kalman`):** pooled stress (`M3+M5`) `+0.0326` (seed-clustered `n=40` `t_39` 95% CI `[+0.0297, +0.0354]`, `40/40` seeds, `160/160` rows); all `4/4` stress cells positive (`tanh/M3 +0.0202`, `tanh/M5 +0.0287`, `linear_ssm/M3 +0.0287`, `linear_ssm/M5 +0.0527`, `min = +0.0202`; OOS `4601–4640`: `+0.0333`).
- **T2 PASS (cross-class & `>= 3/4` stress cells vs `fixed_kalman`):** wins `4/4` pooled AND `4/4` equal-block stress cells; both classes positive (`tanh +0.0244`, `linear_ssm +0.0407`).
- **T3 PASS (stationary safety + per-cell floor vs `fixed_kalman`):** pooled stationary `-0.0043` `[-0.0058, -0.0027]`; all `4/4` stationary cells `>= -0.02` (`tanh/M1 +0.0075`, `tanh/M2 -0.0000`, `linear_ssm/M1 -0.0065`, `linear_ssm/M2 -0.0180`).
- **T4 PASS (heavy-tail `M4` + per-class floor):** pooled `-0.0107` `[-0.0124, -0.0089]` (`tanh -0.0003`, `linear_ssm -0.0210`; all `>= -0.05`).
- **T5 PASS (post-shock + per-cell floor):** pooled post-shock `+0.0137` `[+0.0127, +0.0147]`, `40/40` seeds, wins `3/4` cells (`tanh/M3 +0.0333`, `tanh/M5 +0.0063`, `linear_ssm/M3 +0.0183`, `linear_ssm/M5 -0.0030`).
- **T6 FAIL (HARD falsifier vs `continuous_control`):** `adaptive_floor1` crushes `continuous_control` on **`4/4` primary family cells** (`+0.2263` pooled, `40/40` seeds: `tanh/VAR +0.1655`, `tanh/Lorenz +0.2126`, `linear_ssm/VAR +0.2926`, `linear_ssm/Lorenz +0.2318`), **but wins only `1/4` equal-block stress cells** (`tanh/M3 -0.0122 [0/40]`, `tanh/M5 -0.0053 [0/40]`, `linear_ssm/M3 -0.0063 [9/40]`, `linear_ssm/M5 +0.0226 [39/40]`; pooled eq-block `-0.0003` `[-0.0019, +0.0013]`, `17/40` seeds; OOS `4601–4640`: `-0.0009`, `1/4`).
- **T7 PASS (`floor1` vs plain `adaptive_kalman`):** beats plain adaptive on ALL THREE of pooled stress (`+0.0145`, `40/40`), equal-block stress (`+0.0055`), and post-shock (`+0.0071`).
- **T8 PASS (adaptation engaged + per-cell floor):** `mean_R` on stress = `6.51` pooled; all `4/4` stress cells `> 1.05` (`tanh/M3 2.74`, `tanh/M5 9.59`, `linear_ssm/M3 2.54`, `linear_ssm/M5 11.15`).

---

## Arm Means (Pooled Across Classes; 100% vector error supervision)

| Arm | All R² | Eq-Blk R² | Stat R² | Stress R² | Stress Eq | Post-Shock | M4 R² | VAR R² | Lorenz R² | Upd % | MIMO MAC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `adaptive_floor1` (**PRI**) | **0.8334** | 0.8605 | 0.8648 | 0.7452 | 0.8139 | **0.8890** | 0.9471 | 0.8489 | **0.8102** | 100.0% | 14,170 |
| `adaptive_kalman` (plain) | 0.8314 | **0.8622** | **0.8698** | 0.7307 | 0.8084 | 0.8819 | 0.9562 | **0.8492** | 0.8049 | 100.0% | 14,170 |
| `fixed_kalman` (anchor) | 0.8242 | 0.8587 | 0.8690 | 0.7127 | 0.7994 | 0.8753 | **0.9578** | 0.8442 | 0.7943 | 100.0% | 14,163 |
| `cont_nlms` (`D2`) | 0.7862 | 0.8205 | 0.8267 | 0.6711 | 0.7591 | 0.8466 | 0.9354 | 0.8247 | 0.7284 | 100.0% | **1,447** |
| `selective_bare` (`D1`) | 0.6481 | 0.6289 | 0.5585 | 0.7095 | 0.6970 | 0.8327 | 0.7046 | 0.6558 | 0.6366 | 20.2% | 3,760 |
| `continuous_control` (twin) | 0.6071 | 0.6006 | 0.4873 | **0.7513** | **0.8142** | 0.8815 | 0.5585 | 0.6199 | 0.5879 | 100.0% | 14,164 |

### Per-Cell Win Counts Across All 6 Arms (`>= 3/4` rule)
- **4 Primary Family Cells (`tanh/linear × VAR/Lorenz`):** `adaptive_floor1` **`3/4`**, `adaptive_kalman` `1/4`, all others `0/4`.
- **4 Stress Cells (`tanh/linear × {M3, M5}`):** pooled `continuous_control 3/4, adaptive_floor1 1/4`; equal-block `continuous_control 3/4, adaptive_kalman 1/4, adaptive_floor1 0/4`; post-shock `continuous_control 3/4, adaptive_kalman 1/4, adaptive_floor1 0/4`.
- **All 10 `(class × bench)` pooled R² cells:** `fixed_kalman 4/10`, `continuous_control 3/10`, `adaptive_kalman 2/10`, `adaptive_floor1 1/10`, `selective_bare 0/10`, `cont_nlms 0/10`.

---

## Firewalled Diagnostics (`D1–D3`) & Dove Adversarial Break-Test Findings *(CANNOT rescue failed `T6`)*

- **D1 (`selective_bare` vs `continuous_control` — narrowed per Dove audit):** Pooled `stat +0.0712` (`40/40`), `M4 +0.1461` (`40/40`), `stress -0.0418` (`0/40`), `stress_eq -0.1173` (`0/40`). **Two major narrowings:** (1) `selective_bare` **loses `tanh × M1`** by `-0.0408` (`3/40` seeds), winning only `3/4` stationary cells (not `4/4` as in PF-J11); (2) on `W*`-shifting benchmarks (`M1, M2, M4`), `continuous_control` collapses to `0.39–0.55` without `q*I` process noise and `selective_bare` merely collapses less badly (`0.46–0.73`), while both trace-cap arms lose by `-0.25` to `-0.40` to Kalman and `-0.14` to `-0.26` to `cont_nlms`, and `selective_bare` starves to `1.2%–3.8%` updates on `M3` blk2 and `M5` blk4.
- **D2 (`cont_nlms` O(N) Pareto baseline & plain `adaptive_kalman`):**
  - `cont_nlms` reaches **`94.33%` of `adaptive_floor1` all-bench R² (`0.7862 / 0.8334`) at `10.21%` total MAC/step (`1,446.9 / 14,169.9`; `2.48%` readout-only update MAC `324 / 13,047`)**, transferring cleanly across BOTH classes (`tanh 0.7947`, `linear_ssm 0.7777`; `97.4%/96.9%` on VAR vs `91.6%/88.1%` on Lorenz; `90.05%` on pooled stress) and strictly dominating both trace-cap RLS arms on all-bench, stationary, and `M4`. Still loses `0/4` family cells to Kalman (`-0.0472`, `0/40`).
  - Plain `adaptive_kalman` fails `T1` (`+0.0180 < +0.02`) and `T6` (`1/4` eq-block stress cells).
- **D3 & Dove Adversarial Break Tests (Key Mechanistic Failures of Error-Only `R_t`):**
  1. **Combined `M3` amplitude shock + structural `W*` rotation (Dove 20-seed break test):** Combining `W*` rotation with amplitude shock breaks `adaptive_floor1` catastrophically on `linear_ssm` (**`pooled = 0.1310`, `eq_block = -0.5677`** vs `fixed_kalman 0.7219 / 0.6962` and `cont_nlms 0.6288 / 0.6110`) because error-driven `R_t` mistakes real concept drift for observation noise and freezes Kalman gain!
  2. **Anisotropic `M5` blk3 clean-channel damage (`sigma = [3.0, 0.5, 0.0]`):** Shared scalar `R_t` rescues shocked `ch0` (`-0.1418 -> +0.0517` pooled) **at the cost of clean-channel `ch2` collateral damping** (`-0.0518` pooled; **`-0.0932` on `linear_ssm`: `0.8542` vs `0.9474`** for `fixed_kalman`). Dove's per-channel `(P_d, R_{t,d})` ablation rescues `ch2` (`0.9282`) but still fails `T6` (`1/4` eq-block stress wins vs `continuous_control`).
  3. **Nonlinear substrate separation:** `tanh` clearly beat `linear_ssm` on chaotic Lorenz-63 (`M2: 0.9677 vs 0.9272`; `M5: 0.7072 vs 0.6385`), while `linear_ssm` edged `tanh` on VAR(2) (`0.8630 vs 0.8349`, `clip_frac = 0.100%`).

## Honest Bottom Line

> PRIMARY FAILED (`T6` only triggered, `7/8` passed; replicated on 40 fresh seeds `4601–4640` in an independent clean-room implementation of frozen protocol `8577243`): on 3D MIMO non-delay VAR and Lorenz-63, `adaptive_floor1` rescues `fixed_kalman` on pure amplitude/noise stress (`+0.0326`, `40/40`) but loses `3/4` equal-block stress cells to `continuous_control` (`-0.0003`) and collapses under combined amplitude + `W*` concept drift (`-0.5677` eq-block on `linear_ssm`), while `cont_nlms` reaches `94.3%` of all-bench R² at `10.2%` MAC/step and the selective split reflects trace-cap RLS collapse on `W*` rotations rather than competitive MIMO accuracy — an empirical boundary, never proven.
