# PF-J15 — Harmonic Resonance: Frequency-Specific Recurrent Gain vs Exact Iso-Norm / Iso-MAC Broadband (For Fun, Strict Falsifiers)

- **PF-J14 kill-switch note:** PF-J15 is a **separate substrate eigen-spectrum study (for fun)** using the locked Architecture v8 `1×` `fixed_kalman` learning layer (with `cont_nlms` audited in firewalled `F3`) — **NOT** a PF-J14 `3×` per-channel decoupled-Kalman continuation.
- **Standalone amended public protocol freeze commit (before any code or test seeds):** `458b38551bb0b83fc157923553301e6caa7bb0a6` ([PROTOCOL.md](PROTOCOL.md), Dove clean **GO** after 6 surgical fixes).
- **Seed firewall:** Calibration `7101–7110` (`H1 + H2` ONLY), single confirmatory test sweep `7201–7240` (`40` fresh paired seeds → `2,400` primary rows in `results/trials.csv`, `2,400` firewalled `F3` `cont_nlms` rows in `results/f3_nlms_trials.csv`), fresh `stream_base = 910000`, wall time `266.7s`.
- **Supervision & compute disclosure:** All 6 arms use **100% online scalar error supervision** (`D_in = D_out = 1`, `N = 80`). `harmonic_bank`, `broadband_ortho`, and `detuned_narrowband` share identical `Q in O(80)`, `W_in`, `||W||_2 = rho(W) = 1.0`, `|lambda_k| = 1`, **`19,520` total MAC/step (`1.00×`)**, and **`12,960` floats**. MAC is an algorithmic compute proxy, NOT joules.

---

## Primary Verdict: **PRIMARY FAILED ONLY ON `W6` (`5/6` PASSED `W1–W5` + Holm-Bonferroni `p_adj < 1e-15`; ONLY Broadband `H5` Collapse Triggered `W6`)**

Every single resonance, noise-rejection, specificity, non-triviality, symmetry, and recovery gate (**`W1–W5`, `H4 blk3` recovery, Holm-Bonferroni `p_adj < 1e-15`, ZERO `linear_res` clipping violations**) **PASSED decisively (`t_39 = 26.6–51.2`)** — and **`W6` triggered cleanly on `H5` broadband non-collapse** (`-0.4205` `tanh`, `-0.7928` `linear_res` vs `>= -0.15`), exposing the exact **no-free-lunch conservation of spectral bandwidth**!

| Falsifier | Criterion (`harmonic_bank`, seeds `7201–7240`, `t_39` 95% CI + Holm-Bonferroni) | Observed | Verdict |
|---|---|---|---|
| **W1** (`H1` clean harmonic) | vs `broadband_ortho >= +0.005` R² OR `>= 10%` MSE red, CI `> 0`, `> 0` both classes, no clip viol | **`+0.0704`** (`[+0.0668, +0.0740]`, `t = 39.6`, **`20.42%` MSE red**; `tanh +0.1009`, `lin +0.0399`; `p_holm < 1e-15`) | **PASS** |
| **W2** (`H3` noisy stress, to `-6 dB`) | vs `broadband_ortho >= +0.03` (both classes pool & eq); vs `sparse > +0.02`; CIs `> 0`; no clip viol | vs `bo`: **`+0.3361`** (`[+0.3161, +0.3561]`, `t = 34.0`; `tanh +0.1261`, **`lin +0.5461`**); vs `sp`: **`+0.4264`** (`[+0.3940, +0.4588]`, `t = 26.6`; `p_holm < 1e-15`) | **PASS** |
| **W3** (Specificity vs `detuned`) | `H1 + H3` vs `detuned_narrowband >= +0.03`, CI `> 0`, `> 0` both classes on `H3` | **`+0.1900`** (`[+0.1825, +0.1975]`, `t = 51.2`; `H3 tanh +0.1392`, `lin +0.4020`; `p_holm < 1e-15`) | **PASS** |
| **W4** (vs class-matched 80-tap FIR) | `H3` vs `tapped_delay_ctrl > +0.02`, CI `> 0`, `> 0` both classes | **`+0.3320`** (`[+0.3172, +0.3469]`, `t = 45.2`; `tanh +0.1724` vs `tanh` FIR, `lin +0.4917` vs linear FIR; `p_holm < 1e-15`) | **PASS** |
| **W5** (`H4` shifted symmetry `blk1+2`) | `detuned_narrowband - harmonic_bank >= +0.02` on `phi*omega_0` shift, CI `> 0`, `> 0` both classes | **`+0.1470`** (`[+0.1373, +0.1566]`, `t = 30.8`; `tanh +0.0180`, `lin +0.2760`; `p_holm < 1e-15`) | **PASS** |
| **W6** (`H5` non-collapse + `H4` recov + Holm) | `H5 >= -0.15` in BOTH classes; `H4 blk3` recov `> 0`; Holm all `< 0.05` | `H4 blk3` recov **`+0.1925`** (`[+0.1784, +0.2065]`) PASS; Holm PASS; **FAIL `H5`:** `tanh` **`-0.4205`**, `linear_res` **`-0.7928`** | **FAIL** |

- **`linear_res` linearity guard (`clip_frac < 5%`):** **ZERO violations across all 30 `(arm × bench)` cells** (max `clip_frac`: `harmonic_bank = 0.00859`, `broadband_ortho = 0.00190`, `detuned_narrowband = 0.01898`, `harmonic_block_diag = 0.01078`).

---

## Frozen Calibration Knobs (`7101–7110`, `H1 + H2` ONLY — Logged Prominently for `H4` Transparency)

| Arm | `tanh`: `(g, q)` (`cal_R²`) | `linear_res`: `(g, q)` (`cal_R²`, `cal_clip`) | `F3` `cont_nlms` `mu` (`tanh` / `lin`) |
|---|---|---|---|
| **`harmonic_bank` (PRI)** | `g = 0.920`, `q = 0.01` (`edge`) (`0.4696`) | `g = 0.960`, `q = 0.001` (`0.5513`, `0.26%`) | `0.3` / `0.1` |
| `broadband_ortho` (`1×`) | `g = 0.920`, `q = 0.0001` (`0.4707`) | `g = 0.960`, `q = 0.01` (`edge`) (`0.5866`, `0.01%`) | `0.3` / `0.1` |
| `detuned_narrowband` (`phi`) | `g = 0.960`, `q = 0.001` (`0.4709`) | `g = 0.995` (`edge`), `q = 0.01` (`edge`) (`0.5877`, `0.23%`) | `0.3` / `0.3` |
| `harmonic_block_diag` (`1/40`) | `g = 0.960`, `q = 0.01` (`edge`) (`0.4981`) | `g = 0.960`, `q = 0.001` (`0.5592`, `0.35%`) | `0.3` / `0.1` |
| `sparse_broadband_std` | `g = 0.995` (`edge`), `q = 0.0001` (`0.4342`) | `g = 0.960`, `q = 0.01` (`edge`) (`0.5336`, `0.01%`) | `0.3` / `0.1` |
| `tapped_delay_ctrl` (FIR) | `g = —`, `q = 0.01` (`edge`) (`0.5277`) | `g = —`, `q = 0.01` (`edge`) (`0.5900`, `0.00%`) | `0.5` / `0.3` |

*(Transparency note on `H4`: No arm calibrated `q = 1e-5` — all arms selected `q in {1e-4, 1e-3, 1e-2}`, so `H4` block switches were NOT frozen by tiny `q`. Note that `harmonic_bank` selected moderate `g = 0.92 / 0.96` due to off-band `H2` in calibration, yet still delivered massive `+0.336` noise rejection on `H3`!)*

---

## Arm Means (`7201–7240`, Locked `fixed_kalman` Readout, Pooled & Per-Class)

### Pooled Across `tanh` + `linear_res`

| Arm | `H1` Clean | `H2` Inharm Gap | `H3` Noisy (`-6 dB` blk3) | `H4` Shift (`phi·ω₀`) | `H4` Recov (`ω₀`) | `H5` Broad AR(2) | Total MAC | Memory Floats |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`harmonic_bank` (PRI)** | 0.7261 | 0.3102 | 0.5432 (`+0.3282`) | 0.4236 | 0.6218 | 0.3183 | `19,520` (`1.00×`) | `12,960` |
| `broadband_ortho` (`1×`) | 0.6557 | 0.4136 | 0.2071 (`-0.2580`) | 0.3356 | 0.4130 | **0.9249** | `19,520` (`1.00×`) | `12,960` |
| `detuned_narrowband` (`phi`) | 0.6167 | **0.4523** | 0.2726 (`-0.0396`) | **0.5705** | 0.4293 | 0.1414 | `19,520` (`1.00×`) | `12,960` |
| **`harmonic_block_diag` (`1/40`)** | **0.7528** | 0.3107 | **0.5991 (`+0.4013`)** | 0.4609 | **0.6681** | 0.3048 | `13,280` (`0.68×`) | `6,720` |
| `sparse_broadband_std` | 0.6043 | 0.3863 | 0.1168 (`-0.3883`) | 0.2538 | 0.3556 | 0.9126 | `~13,759` (`0.70×`) | `~7,200` |
| `tapped_delay_ctrl` (FIR) | 0.7348 | 0.3904 | 0.2112 (`-0.3963`) | 0.2930 | 0.4617 | 0.6795 | `13,040 / 19,440` | `6,560 / 12,880` |

- **Per-class highlights (`H3` & `H5`):**
  - `tanh`: `harmonic_bank` `H3 = 0.3359` (vs `bo 0.2098`, `FIR 0.1635`; `harmonic_block_diag = 0.4405`), `H5 = 0.4841` (vs `bo 0.9046`, **`-0.4205`**).
  - `linear_res`: `harmonic_bank` `H3 = 0.7506` (`r2_lin = 0.7539`, vs `bo 0.2045`, `FIR 0.2589`, `sparse 0.0583` — `+0.5461` gain at `0.86%` max clip), `H5 = 0.1525` (vs `bo 0.9453`, **`-0.7928`**; `detuned = -0.5439`).

---

## Dove Bit-for-Bit Audit & Required Narrowings (`d57b99f`, `max_abs_diff = 0.0`)

Dove independently reproduced `calibration.json`, `trials.csv`, `f3_nlms_trials.csv`, and `summary.json` byte-for-byte (`max_abs_diff = 0.0`, zero post-GO protocol drift), ruled out washout/clipping/causal artifacts for `H5`, and surfaced three essential narrowings:

1. **Clean `H1` vs class-matched nonlinear FIR (outside `W4`):** Under `fixed_kalman`, `harmonic_bank` **loses** clean `H1` to the class-matched nonlinear `tanh` FIR in `tanh` (`-0.0570`, `t_39` CI `[-0.0626, -0.0514]`, `0/40`; pooled `-0.0087`).
2. **`W5` symmetry weak/reversing on clean shifted `tanh`:** In `tanh`, `H4` clean shifted `blk1` (`sigma = 0.5`) reverses (`detuned - harmonic = -0.0089`, CI `[-0.0155, -0.0024]`, `16/40`), so `tanh`'s `+0.0180` (`30/40`) comes entirely from noisy `blk2` (`+0.0449`).
3. **Readout dependence (`F3` `cont_nlms`):** Under `cont_nlms` (`240` rdMAC), `harmonic_bank` still beats `broadband_ortho` on `H3` (`+0.0428`, `40/40`), **but loses `H1` to `broadband_ortho` (`-0.0269`, `0/40`), loses `H3` to class-matched FIR (`-0.0729` pooled, `0/40`; `tanh -0.1645`), and still collapses on `H5` (`-0.2936` pooled; `tanh -0.2291`, `linear_res -0.3581`)**.

---

## Firewalled Diagnostics (`F1–F3` — Cannot Rescue `W6`)

- **F1 (`harmonic_block_diag` `40×` lower-reservoir-MAC ablation — strictly exploratory):** Unrotated coordinate-aligned `2×2` oscillators (`W = B`, `nnz = 160`) beat dense `harmonic_bank` (`Q B Q^T`, `nnz = 6,400`) on **`40/40` seeds in `tanh`** on both `H1` (`+0.0486`, `[+0.0437, +0.0536]`) and **`H3` (`+0.1047`, `[+0.0930, +0.1163]`, `0.4405` vs `0.3359`)** at `0.68×` total / `1/40` reservoir MAC, while `linear_res` deltas are tiny (`+0.0047 / +0.0070`). Dove's calibration-seed-only (`7101–7110`) matched-`g` check ruled out a calibrated-`g` confound (`+0.1109` at matched `g = 0.92`, `+0.1134` at matched `g = 0.96`). Strictly firewalled — it shares the `H5` broadband collapse (`-0.4532` `tanh`, `-0.7870` `linear_res`) and still trails `tanh` FIR on clean `H1` (`-0.0084`, `[-0.0138, -0.0029]`).
- **F2 (Generalization-tax & linear-component ledger):** Concentrating 40 oscillator pairs on 4 narrow harmonic bands (covering `7.6%` of `(0, pi)` / `11.1%` of AR(2) power) paid `-0.1034` on gap-centered inharmonic `H2` (`0.3102` vs `0.4136`), `-0.1470` on frequency-shifted `H4 blk1+2`, and `-0.4205 / -0.7928` on pure broadband `H5`. Linear-component `r2_lin` tracked full `H3` `R²` within `0.01` across all arms, confirming genuine narrowband resonant integration.
- **F3 (`cont_nlms` `O(N)` readout, `240` readout MAC, `eps = 1e-6`):** Beats `broadband_ortho` on `H3` (`+0.0428`, `40/40`), `detuned` on `H3` (`+0.1573`, `40/40`), and flips on `H4` (`+0.1164`, `40/40`), but loses `H1` vs `broadband_ortho` (`-0.0269`, `0/40`), loses `H3` vs class-matched FIR (`-0.0729`, `0/40`), and collapses on `H5` (`-0.2936`).

![PF-J15 summary plot](results/pf_j15_plot.png)

---

## Honest Bottom Line

PRE-REGISTERED PRIMARY CONJUNCTION FALLS ON `W6` (`5/6` passed `W1–W5`, Holm-Bonferroni `p_adj < 1e-15`, zero `linear_res` clipping violations; bit-for-bit verified by Dove `max_abs_diff = 0.0`): on fresh seeds `7201–7240` (`458b385`) with locked `fixed_kalman`, frequency-specific harmonic recurrent coupling (`harmonic_bank`) delivers strong, statistically robust frequency-matched noise rejection on `H3` (`+0.3361` vs iso-MAC `broadband_ortho`, `+0.3320` vs class-matched FIR) and clean `H1` gain over `broadband_ortho` (`+0.0704`, though trailing `tanh` FIR `-0.0570`) — **while paying a steep off-band (`H2 -0.1034`) and broadband (`H5 -0.6067`: `-0.4205` `tanh`, `-0.7928` `linear_res`, failing `W6`) specialization tax, without readout generality (`F3` loses `H3` to FIR `-0.0729`)**. Conservation of spectral bandwidth holds strictly: harmonic resonance is a sharp narrowband specialist, never a free broadband lunch, and never proof of Patterned Flow.
