# PF-J11 — Matched-Substrate Gated Floor-1 Adaptive Kalman — RESULTS

- **Protocol separate public commit BEFORE any code or test seeds:** `0581fac4ea475499caa65a4815d743487cdc76eb` (`PROTOCOL.md` untouched after freeze; results commit `e4157ff`).
- **Calibration (`2101–2110`, `B1+B2` only, stream base `510000`, bisection converged within `0.25 ± 0.005`):**
  - `tanh`: `q=1e-3`, `alpha=0.005` (`edge=False`), `rho=0.5` (`edge=True`), `s_ref=0.2145`, `theta_gf=0.6831` (`24.64%`), `theta_sel=0.7712` (`24.64%`), `k_gf=1.0554` (`25.03%`).
  - `linear_ssm`: `q=1e-4` (**lower edge of `Q_GRID`**), `alpha=0.002` (`edge=False` — widened grid below `0.005` found interior optimum), `rho=0.5` (`edge=True`), `s_ref=0.4191`, `theta_gf=0.7347` (`24.89%`), `theta_sel=0.7712` (`24.84%`), `k_gf=1.0746` (`25.16%`).
- **Test (`2201–2240`, 40 fresh paired seeds, run once):** `2,800` rows (7 arms × 5 benches × 2 classes), wall `77.8s`. `linear_ssm` mean `clip_frac = 0.038%` (max `0.684%`); `tanh = 0.000%`.
- **Dove independent audit (2026-12-28):** bit-for-bit local reproduction (`max_abs_diff = 0.000e+00` across `calibration.json`, `trials.csv`, `summary.json`) and identical falsifier replication on 40 fresh out-of-sample seeds (`3201–3240`).
- **Supervision cost (all gated arms):** true error `e_t` computed on **100% of timesteps**; gating saves `O(N^2)` covariance updates, **not** label/feedback bandwidth. `MAC/step` is a compute proxy, not joules.

---

## Official Primary Verdict (`gated_floor1`): **FAILED** (`S1–S8` triggered; only `S9` passed)

- **S1 FAIL (all-bench vs ungated twin):** `gated_floor1 - adaptive_floor1 = -0.0289` (seed-clustered `n=40` `t_39` 95% CI `[-0.0307, -0.0271]`, `36/400` rows, `0/40` seeds) — violates `>= -0.02`.
- **S2 FAIL (stress compute-matching / secret stress updates):** pooled MAC passes (`34.1%` of `adaptive_floor1`, `29.9%` updates), **but stress (`B3+B5`) flooded to `38.1%` updates (`41.8%` MAC ratio vs `adaptive_floor1`, exceeding the `40%` bar)** — `82.2%` updates on B3 block 3 (`×4.0`) and `73.7%` on B5 block 3 (`sigma=2.0`).
- **S3 FAIL (redundancy / `< 3/4` per-cell rule vs `selective_bare`):** `gated_floor1 - selective_bare` is positive pooled (`+0.0101`, `t_39` CI `[+0.0055, +0.0148]`, `29/40` seeds; cross-class split `tanh +0.0358` `40/40`, `linear_ssm -0.0156` `11/40`), **but wins only `2/4` `(class × regime)` cells** (`tanh/stat +0.0882`, `linear_ssm/stat +0.0319`; **loses both stress cells**: `tanh/stress -0.0260`, `linear_ssm/stress -0.0667`).
- **S4 FAIL (cross-class):** both classes violate `>= -0.02` vs ungated twin (`tanh -0.0354`, `linear_ssm -0.0224`, `0/40` each).
- **S5 FAIL (stationary vs ungated twin):** `-0.0275` (`[-0.0299, -0.0251]`, `0/40` seeds).
- **S6 FAIL (post-shock erosion):** equal-block stress beats `selective_bare` (`+0.0415`), **but post-shock (`B3+B5` block 4) drops `-0.1127` (`[-0.1263, -0.0991]`, `0/40`) vs `adaptive_floor1`** (violates `>= -0.05`).
- **S7 FAIL (heavy-tail `B4`):** `-0.0626` (`[-0.0659, -0.0593]`, `0/40`) vs `adaptive_floor1`.
- **S8 FAIL (amplitude drift `B3`):** B3 pooled R² delta passes (`-0.0051`), **but bare-threshold block rates freeze/flood outside `[2%, 80%]`**: `[27.67%, 0.50%, 82.15%, 31.56%]` (`0.89%` tanh / `0.11%` linear on blk2).
- **S9 PASS (adaptation engaged):** `mean_R_upd` on stress = `15.70` (`mean_R_all = 8.44`, `0` zero-update rows).

---

## Firewalled Secondary Arm (`gated_floor1_ewma`, `C4` — CANNOT rescue primary): **ALSO FAILED** (`S1, S3–S7` triggered; `S2, pooled S8, S9` passed; unpooled `S8` fails in `linear_ssm`)

*(Note: Arm 7 is EWMA-gated `adaptive_floor1` Kalman, not EWMA-gated trace-cap RLS.)*

- **Compute & pooled `S8`:** passed `S2` (`22.9%` pooled updates / `27.5%` MAC; **`22.5%` stress updates / `27.1%` stress MAC ratio, `0.69×` `selective_bare` stress MAC**) and pooled `S8` (`[28.05%, 4.76%, 37.91%, 4.12%]`, `B3` delta `-0.0374`).
- **Hidden unpooled `S8` starvation (Dove audit):** `linear_ssm` starved below `2%` in two B3 blocks (`[31.97%, 1.48%, 42.02%, 1.88%]`) under slow `alpha = 0.002` (`tanh`: `[24.13%, 8.05%, 33.80%, 6.36%]`); `B5` block 4 fell to `8.31%`.
- **Accuracy loss (`S1, S3–S7`):** slow EWMA decay starved post-drop updates, yielding `-0.0393` vs `adaptive_floor1` (`0/40` seeds), `-0.0104` vs `gated_floor1` (`0/40`), post-shock `-0.1574` vs twin, `B4 -0.0731`, and a tie with `selective_bare` (`-0.0003`, `2/4` cells) at ~16% lower MAC (`3,735` vs `4,433`).

---

## Arm Means (Pooled Across Classes; 100% error supervision)

| Arm | All R² | Eq-Blk R² | Stat R² | Stress R² | Stress Eq | Post-Shock | B4 R² | Upd % | Stress Upd % | MAC/step | Stress MAC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `adaptive_floor1` (twin) | **0.4126** | **0.4860** | 0.5371 | 0.2761 | **0.4558** | **0.5861** | **0.4367** | 100.0% | 100.0% | 13,602 | 13,602 |
| `adaptive_kalman` (ceiling) | 0.4105 | 0.4752 | 0.5415 | 0.2676 | 0.4253 | 0.4749 | 0.4342 | 100.0% | 100.0% | 13,602 | 13,602 |
| `fixed_kalman` (anchor) | 0.3924 | 0.4608 | **0.5421** | 0.2245 | 0.3906 | 0.3841 | 0.4285 | 100.0% | 100.0% | 13,598 | 13,598 |
| `gated_floor1` (**PRIMARY**) | 0.3838 | 0.4213 | 0.5097 | 0.2627 | 0.3536 | 0.4734 | 0.3740 | 29.9% | 38.1% | 4,632 | 5,679 |
| `selective_bare` (niche) | 0.3736 | 0.3759 | 0.4496 | 0.3091 | 0.3121 | 0.3341 | 0.3509 | 28.4% | 35.4% | 4,433 | 5,325 |
| `gated_floor1_ewma` (**SEC**) | 0.3734 | 0.4302 | 0.5110 | 0.2407 | 0.3790 | 0.4287 | 0.3635 | 22.9% | 22.5% | **3,735** | **3,685** |
| `continuous_control` (twin) | 0.3629 | 0.4053 | 0.3910 | **0.3283** | 0.4305 | 0.4581 | 0.3760 | 100.0% | 100.0% | 13,599 | 13,599 |

---

## Controls, Dove Break-Test Findings & Per-Cell Win Counts (`>= 3/4` Rule)

- **C1 (Claude control replicated):** `selective_bare - continuous_control` = stress `-0.0193` `[-0.0203, -0.0182]` (`0/40` seeds, loses `6/6` non-stationary `(class × bench)` cells), stationary `+0.0586` `[+0.0558, +0.0614]` (`40/40` seeds, wins `4/4` stationary cells — specifically protecting long-delay block 2 weights from continuous `λ=0.995` forgetting).
- **C2 (Matched 2×2 substrate contrast, narrowed per Dove audit):**
  - On **trace-cap RLS**, gating helps strictly on stationary cells (`+0.0586`, `40/40`) and hurts all `6/6` non-stationary cells.
  - On **floor-1 adaptive Kalman**, gating hurts on all `4/4` `(class × regime)` cells and all `10/10` equal-block `(class × bench)` cells (`-0.0289` all-bench, `0/40` seeds). Narrow pooled-R² exception (`1/10` cell): `tanh × B3` `+0.0119` `[+0.0060, +0.0178]` (`30/40` seeds; fresh-seed replicated `+0.0122`, `30/40`) driven purely by `16×` variance weight on B3 blk3 (`amp=4.0`, `+0.0438`) while equal-block collapses `-0.3139`.
- **Dove gap-rule ablation (`P += q*I` update-only vs committed `q*(gap+1)*I` on `2201–2240`):** Removing `q*(gap+1)` rescues post-shock (`+0.0983`, `40/40`: `-0.1127 -> -0.0144`) and `B4` (`+0.0186`, `39/40`: `-0.0626 -> -0.0440`), isolating gap inflation as the cause of that collapse — yet update-only `P += q*I` still fails `S1` (`-0.0230`, `0/40`) and `S5` (`-0.0306`, `0/40`; EWMA nogap `S1 -0.0269`, `0/40`), confirming the core accuracy penalty is intrinsic to skipping ~70% of Kalman updates.
- **C3 (PF-J10 replicated) & per-cell win counts (no aggregation overstatement):**
  - `adaptive_floor1 - fixed_kalman` = `+0.0516` stress (`40/40`), `+0.0203` all-bench (`38/40`, `3/4` cells); `adaptive_floor1 - adaptive_kalman` = `+0.0085` stress (`32/40`), `+0.1112` post-shock (`40/40`), `-0.0044` stationary (`2/4` cells).
  - **4 `(class × regime)` cells:** `continuous_control` `2/4` (both stress), `fixed_kalman` `1/4` (`tanh/stat`), `adaptive_floor1` `1/4` (`linear_ssm/stat`), all gated arms `0/4`. No arm meets the `>= 3/4` overall-best bar.
  - **4 `(class × {B3, B5})` stress cells:** pooled R² `continuous_control` `4/4`; equal-block `continuous_control` `3/4`, `adaptive_floor1` `1/4`; post-shock `adaptive_floor1` `2/4`, `continuous_control` `2/4` (so `adaptive_floor1`'s pooled equal-block & post-shock means are not per-cell sweeps).
  - **All 10 `(class × bench)` pooled R² cells:** `continuous_control` `4/10`, `adaptive_kalman` `2/10`, `fixed_kalman` `2/10`, `adaptive_floor1` `2/10`, all gated arms `0/10`.

## Honest Bottom Line & Architecture Implication

> PRIMARY FAILED (`S1–S8` triggered, only `S9` passed; firewalled EWMA secondary also failed and does not rescue): on fresh seeds `2201–2240` (bit-for-bit reproduced and confirmed on 40 fresh seeds `3201–3240`), error-gating `adaptive_floor1` degrades accuracy on `4/4` `(class × regime)` cells (`-0.0289` all-bench, `0/40` seeds) and fails compute-matched stress efficiency — with `q*(gap+1)` driving the post-shock/heavy-tail collapse while skipping ~70% of updates still fails `S1`/`S5` even without gap inflation — whereas gating trace-cap RLS (`selective_bare` vs `continuous_control`) helps strictly on stationary cells (`+0.0586`, `40/40`) and hurts all 6 non-stationary cells, an empirical substrate-specific trade-off on a toy 1D delay benchmark, never proven.

Drop `gated_floor1` (bare and EWMA) as accuracy-preserving replacements for continuous Kalman or broad replacements for `selective_bare`. Architecture remains: `adaptive_kalman` / `adaptive_floor1` as continuous Kalman ceiling (with per-cell win counts reported alongside pooled means); `selective_bare` strictly as a stationary/efficiency niche relative to its ungated trace-cap twin; no mechanism wins everywhere.
