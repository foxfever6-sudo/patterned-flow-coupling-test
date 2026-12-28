# PF-J11 — Matched-Substrate Gated Floor-1 Adaptive Kalman — RESULTS

- **Protocol separate public commit BEFORE any code or test seeds:** `0581fac4ea475499caa65a4815d743487cdc76eb`
- **Calibration (`2101–2110`, `B1+B2` only, stream base `510000`, bisection converged within `0.25 ± 0.005`):**
  - `tanh`: `q=1e-3`, `alpha=0.005` (`edge=False`), `rho=0.5` (`edge=True`), `s_ref=0.2145`, `theta_gf=0.6831` (`24.64%`), `theta_sel=0.7712` (`24.64%`), `k_gf=1.0554` (`25.03%`).
  - `linear_ssm`: `q=1e-4`, `alpha=0.002` (`edge=False` — widened grid below `0.005` found interior optimum), `rho=0.5` (`edge=True`), `s_ref=0.4191`, `theta_gf=0.7347` (`24.89%`), `theta_sel=0.7712` (`24.84%`), `k_gf=1.0746` (`25.16%`).
- **Test (`2201–2240`, 40 fresh paired seeds, run once):** `2,800` rows (7 arms × 5 benches × 2 classes), wall `77.8s`. `linear_ssm` mean `clip_frac = 0.038%`; `tanh = 0.000%`.
- **Supervision cost (all gated arms):** true error `e_t` computed on **100% of timesteps**; gating saves `O(N^2)` covariance updates, **not** label/feedback bandwidth. `MAC/step` is a compute proxy, not joules.

---

## Official Primary Verdict (`gated_floor1`): **FAILED** (`S1–S8` triggered; only `S9` passed)

Error-gating `adaptive_floor1` did **not** preserve Kalman ceiling accuracy and did **not** beat `selective_bare` broadly across regimes:

- **S1 FAIL (all-bench vs ungated twin):** `gated_floor1 - adaptive_floor1 = -0.0289` (seed-clustered `n=40` `t_39` 95% CI `[-0.0307, -0.0271]`, `0/40` seeds) — violates `>= -0.02`.
- **S2 FAIL (stress compute-matching / secret stress updates):** pooled MAC passes (`34.1%` of `adaptive_floor1`, `29.9%` updates), **but stress (`B3+B5`) flooded to `38.1%` updates (`41.8%` MAC ratio vs `adaptive_floor1`, exceeding the `40%` bar)** — `82.2%` updates on B3 block 3 (`×4.0`) and `73.7%` on B5 block 3 (`sigma=2.0`).
- **S3 FAIL (redundancy / `< 3/4` per-cell rule vs `selective_bare`):** `gated_floor1 - selective_bare` is positive pooled (`+0.0101`, `t_39` CI `[+0.0055, +0.0148]`, `29/40` seeds), **but wins only `2/4` `(class × regime)` cells** (`tanh/stat +0.0882`, `linear_ssm/stat +0.0319`; **loses both stress cells**: `tanh/stress -0.0260`, `linear_ssm/stress -0.0667`).
- **S4 FAIL (cross-class):** both classes violate `>= -0.02` vs ungated twin (`tanh -0.0354`, `linear_ssm -0.0224`).
- **S5 FAIL (stationary vs ungated twin):** `-0.0275` (`[-0.0299, -0.0251]`).
- **S6 FAIL (post-shock erosion):** equal-block stress beats `selective_bare` (`+0.0415`), **but post-shock (`B3+B5` block 4) drops `-0.1127` vs `adaptive_floor1`** (violates `>= -0.05`).
- **S7 FAIL (heavy-tail `B4`):** `-0.0626` (`[-0.0659, -0.0593]`) vs `adaptive_floor1` — adaptive `floor1` R does not rescue PF-J6's heavy-tail gating loss under `q*(gap+1)`.
- **S8 FAIL (amplitude drift `B3`):** B3 pooled R² delta passes (`-0.0051`), **but bare-threshold block rates freeze/flood outside `[2%, 80%]`**: `[27.7%, 0.50%, 82.2%, 31.6%]`.
- **S9 PASS (adaptation engaged):** `mean_R_upd` on stress = `15.70` (`mean_R_all = 8.44`, 0 zero-update rows).

---

## Firewalled Secondary Arm (`gated_floor1_ewma`, `C4` — CANNOT rescue primary): **ALSO FAILED** (`S1, S3, S4, S5, S6, S7` triggered; `S2, S8, S9` passed)

- **What causal EWMA normalization fixed:** passed `S2` (`22.9%` pooled updates / `27.5%` MAC; **`22.5%` stress updates / `27.1%` stress MAC ratio, `0.69×` `selective_bare` stress MAC**) and passed `S8` (`B3` block rates all inside `[2%, 80%]`: `[28.1%, 4.76%, 37.9%, 4.12%]`, `B3` delta `-0.0374`).
- **Why it still failed (`S1, S3–S7`):** slow EWMA decay (`alpha = 0.005` / `0.002`) starved updates after abrupt amplitude/noise drops (`4.76%` on B3 blk2, `4.12%` on B3 blk4, `8.30%` on B5 blk4), driving worse all-bench R² (`0.3734`, `-0.0393` vs `adaptive_floor1`, `0/40` seeds; `-0.0104` vs `gated_floor1`, `0/40` seeds), worse post-shock (`-0.1574` vs twin), worse heavy-tail `B4` (`-0.0731`), and tied with `selective_bare` (`-0.0003`, `2/4` cells) albeit at ~16% lower MAC (`3,735` vs `4,433`).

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

## Controls & Core Scientific Takeaway (`C1–C3` & `>= 3/4` Cell Rule)

- **C1 (Claude control replicated):** `selective_bare - continuous_control` = stress `-0.0193` `[-0.0203, -0.0182]` (`0/40` seeds), stationary `+0.0586` `[+0.0558, +0.0614]` (`40/40` seeds).
- **C2 (Matched 2×2 substrate contrast — key finding):**
  - On **trace-cap RLS**, gating **improves stationary (`+0.0586`, `40/40`)** because continuous forgetting (`lambda=0.995`) destabilizes stationary weights.
  - On **floor-1 adaptive Kalman**, gating **hurts everywhere (`0/4` cells, `0/40` seeds)**: stationary `-0.0275`, pooled stress `-0.0134`, equal-block `-0.1022`, post-shock `-0.1127`, heavy-tail `-0.0626`.
  - Error-gating's stationary gain is **substrate-specific to trace-cap RLS**, not a general accuracy-preserving mechanism on well-regularized Kalman filters.
- **C3 (PF-J10 replicated with widened `alpha` grid):** `adaptive_floor1 - fixed_kalman` = `+0.0516` stress (`40/40`), `+0.0203` all-bench (`38/40`, `3/4` cells); `adaptive_floor1 - adaptive_kalman` = `+0.0085` stress (`32/40`), `+0.1112` post-shock (`40/40`), `-0.0044` stationary (`2/4` cells).
- **4-cell `>= 3/4` dominance check:** NO arm wins `>= 3/4` cells overall (`continuous_control` 2/4 [both stress], `fixed_kalman` 1/4 [`tanh/stat`], `adaptive_floor1` 1/4 [`linear_ssm/stat`], all gated arms 0/4).

## Architecture Implication

Gated `floor1` (both bare and EWMA-normalized) is **falsified** as an accuracy-preserving replacement for continuous Kalman or broad replacement for `selective_bare` under `q*(gap+1)`. Architecture unchanged: plain adaptive Kalman (`adaptive_kalman`) / `adaptive_floor1` (equal-block & post-shock leader) for continuous ceiling; `selective_bare` for efficiency + stationary safety vs its ungated trace-cap twin only; no single mechanism wins everywhere.

Honest line: serious testable question, never proven.
