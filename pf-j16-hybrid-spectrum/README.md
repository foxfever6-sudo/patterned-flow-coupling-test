# PF-J16 — Hybrid Narrowband + Broadband Eigen-Spectrum: Above the 50/50 Specialist Chord? (🌟)

- **PF-J14 kill-switch note:** PF-J16 is a **substrate eigen-spectrum study** using the locked Architecture v8/v9 `1×` `fixed_kalman` readout (with `cont_nlms` audited in firewalled `G4`) — **NOT** a PF-J14 decoupled-Kalman continuation.
- **Standalone amended public protocol freeze commit (before any code or test seeds):** `d7efe2e19199bad164ae5c9a7c9f05442855a1fa` ([PROTOCOL.md](PROTOCOL.md), Dove clean **GO** after B1/B2 + 6 hygiene fixes).
- **Results commit & Dove bit-for-bit audit:** `b877684fa9702c50bce84514c2000723c88d186c` — Dove reproduced `calibration.json`, `trials.csv`, `g1_matched_g_trials.csv`, `g3_switch_trials.csv`, `g4_nlms_trials.csv`, and `summary.json` **byte-identically (`max_abs_diff = 0.0`, 0 mismatches)** with `0` lines of protocol drift. Three README narrowings from Dove's audit are incorporated below.
- **Seed firewall:** Calibration `8101–8110` (`H1 + H2` ONLY), single confirmatory test sweep `8201–8240` (`40` fresh paired seeds → `2,800` primary rows in `results/trials.csv`, `400` `G1` matched-`g` rows in `results/g1_matched_g_trials.csv`, `560` `G3` `H6` switching rows in `results/g3_switch_trials.csv`, `2,800` `G4` `cont_nlms` rows in `results/g4_nlms_trials.csv`), fresh `stream_base = 1010000`, wall time `308.4s`.
- **B2 symmetric backbone-exclusion invariants (verified before calibration):** `excl = 0.080 rad`, surviving arc length `2.501593 rad` identically for both hybrids; min comb-edge gaps `hybrid_50_50 = 0.058699 rad`, `detuned_hybrid_50_50 = 0.059458 rad`, `hybrid_30_70 = 0.060803 rad`, `|Δ| = 0.000759 rad <= 0.005`. Nearest backbone cross-tone distances logged in `results/calibration.json` (detuned backbone to `ω₀ = 0.00146 rad`, hybrid backbone to detuned tones `0.0262–0.0531 rad`).
- **Supervision & compute disclosure:** All 7 arms use **100% online scalar error supervision** (`D_in = D_out = 1`, `N = 80`). Arms 1–5 share identical `Q in O(80)`, `W_in`, `||W||_2 = rho(W) = 1.0`, `|lambda_k| = 1`, **`19,520` total MAC/step (`1.00×`)**, and **`12,960` floats**. MAC is an algorithmic compute proxy, NOT joules.

---

## Primary Verdict: **PRIMARY FAILED (`5/8` PASSED `X1–X5`; `3/8` TRIGGERED `X6, X7, HB`) — Sharp `linear_res` vs `tanh` Basis Split**

Dense rotated `hybrid_50_50` (`Q B_hyb50 Q^T`) **PASSED `X1, X2, X3, X4, X5` cleanly (ZERO `linear_res` clipping violations `{}`)** — **solving PF-J15's `W6` broadband `H5` collapse in both classes** (`0.9025` `tanh` / `0.9194` `linear_res`, within `-0.0029 / -0.0266` of pure `broadband_ortho` while keeping `+0.1763` pooled `H3` noise rejection) — **and PASSED every gate `X1–X7` and per-class Holm (`max p_adj = 1.96e-6`) inside `linear_res`** (via direct-sum feature union + diminishing-returns saturation, NOT cross-mode synergy). **However, the pre-registered primary FAILED on `X6`, `X7`, and pooled `HB`:** dense `tanh` failed `X6` (`-0.0413`) and `X7` (`-0.0118`), AND fell below the pooled floors on `X2` (`+0.0318 < +0.10`) and `X3` (`+0.0141 < +0.03`) on its own (those two gates passed only via pooling with `linear_res`). Firewalled `G1–G4` diagnostics cannot rescue the primary.

| Gate | Criterion (`hybrid_50_50`, seeds `8201–8240`, `t_39` 95% CI) | Observed | Verdict |
|---|---|---|---|
| **X1** (`H1` clean harmonic) | vs `broadband_ortho >= +0.005` R² OR `>= 10%` MSE red, CI `> 0`, `> 0` both classes | **`+0.0221`** (`[+0.0196, +0.0247]`; `tanh +0.0106`, `lin +0.0337`; `6.34%` MSE red; *mandatory narrowing: `H1` vs `tanh` FIR `-0.1541`, vs `lin` FIR `+0.0323`*) | **PASS** |
| **X2** (`H3` noisy stress) | vs `broadband_ortho >= +0.10`, CI `> 0`, `> 0` both classes (pool & eq) | **`+0.1763`** (`[+0.1598, +0.1929]`; **`tanh +0.0318`** / `+0.0317 eq` [below `+0.10` alone], **`lin +0.3208`** / `+0.3243 eq`) | **PASS** *(pooled)* |
| **X3** (Specificity vs `detuned_hyb`) | `H1 + H3 >= +0.03`, CI `> 0`, `> 0` both classes on `H3` | **`+0.0712`** (`[+0.0643, +0.0781]`; **`tanh H1+H3 +0.0141`** [below `+0.03` alone], `H3 tanh +0.0215`, `lin H1+H3 +0.1283` / `H3 +0.2251`) | **PASS** *(pooled)* |
| **X4** (vs class-matched 80-tap FIR) | `H3 >= +0.05`, CI `> 0`, `> 0` both classes | **`+0.1817`** (`[+0.1678, +0.1957]`; `tanh +0.0840`, `lin +0.2795`) | **PASS** |
| **X5** (`H5` broadband rescue) | vs `bo >= -0.15` BOTH classes AND vs `harmonic_pure >= +0.25` (CI `> 0`) | vs `bo`: **`-0.0029` `tanh`**, **`-0.0266` `lin`**; vs `hp`: **`+0.8981`** (`[+0.8857, +0.9106]`; `tanh +0.4571`, `lin +1.3391`) | **PASS** |
| **X6** (Above 50/50 chord) | `> +0.02` above `0.5*(hp + bo)` on BOTH `H3` & `H5`, CIs `> 0`, `> 0` both classes | `H5`: **`+0.4417`** (`tanh +0.2271`, `lin +0.6563`) PASS; **`H3`:** pooled **`-0.0020`** (`[-0.0088, +0.0048]`, `17/40`) — **`lin +0.0374` (`36/40`) PASS**, **`tanh -0.0413` (`0/40`) FAIL** | **FAIL** |
| **X7** (`H4` symmetry & recovery) | `det_hyb - hyb >= +0.02` on `blk1+2` (CI `> 0`, `> 0` both); `blk3` recov `> 0` | pooled shift **`+0.0567`** (`[+0.0440, +0.0695]`), `blk3` recov **`+0.0647`** (`[+0.0570, +0.0724]`), `lin +0.1252` PASS, **`tanh -0.0118` (`[-0.0172, -0.0063]`, `12/40`) FAIL** | **FAIL** |
| **HB** (Top-level pooled Holm-Bonferroni) | All 7 pooled directional `p_adj < 0.05` (`X1..X7`) | Single pooled gate: `X1–X5` & `X7` all `p_adj <= 9.5e-11`, **`X6` `p_adj = 1.0` FAIL** *(per-class Holm: `linear_res` passes all 7 `max p_adj = 1.96e-6`; `tanh` fails `X6, X7`)* | **FAIL** |

- **`linear_res` linearity guard (`clip_frac < 5%`):** **0 violations across all 35 `(arm × bench)` cells** (max `clip_frac`: `hybrid_50_50 = 0.00394`, `harmonic_pure = 0.02428`, `broadband_ortho = 0.00186`).

---

## Frozen Calibration Knobs (`8101–8110`, `H1 + H2` ONLY)

- **`tanh`:** `hybrid_50_50`, `hybrid_30_70`, `detuned_hybrid_50_50`, and `broadband_ortho` ALL calibrated the exact same **`(g = 0.920, q = 0.0001)`** (all interior); `harmonic_pure = (0.960, 0.01 edge)`, `hybrid_block_diag = (0.920, 0.001)`, `tapped_delay_ctrl = (—, 0.01 edge)`.
- **`linear_res`:** `hybrid_50_50`, `hybrid_30_70`, `detuned_hybrid_50_50`, `broadband_ortho`, and `hybrid_block_diag` ALL calibrated the exact same **`(g = 0.960, q = 0.01 edge)`** (`cal_clip <= 0.20%`); `harmonic_pure = (0.985, 0.001, clip 0.98%)`, `tapped_delay_ctrl = (—, 0.01 edge)`.

---

## Arm Means (`8201–8240`, Locked `fixed_kalman`, Pooled & Per-Class)

### Pooled Across `tanh` + `linear_res`

| Arm | `H1` Clean | `H2` Gap | `H3` Noisy | `H4` Shift | `H4` Recov | `H5` Broad AR(2) | `H6` Switch (`G3` eq) | Total MAC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`hybrid_50_50` (PRI)** | 0.6737 | 0.3925 | 0.3861 | 0.4151 | 0.5034 | 0.9110 | 0.5010 | `19,520` (`1.00×`) |
| `hybrid_30_70` (30%) | 0.6609 | 0.4026 | 0.2837 | 0.3650 | 0.4506 | 0.9237 | 0.4295 | `19,520` (`1.00×`) |
| `detuned_hybrid_50_50` | 0.6546 | **0.4127** | 0.2628 | **0.4718** | 0.4386 | 0.9147 | 0.4070 | `19,520` (`1.00×`) |
| `harmonic_pure` (100%) | **0.7359** | 0.2924 | **0.5664** | 0.4121 | **0.6347** | 0.0128 | 0.2230 | `19,520` (`1.00×`) |
| `broadband_ortho` (0%) | 0.6516 | 0.4011 | 0.2098 | 0.3568 | 0.4131 | 0.9257 | 0.3760 | `19,520` (`1.00×`) |
| **`hybrid_block_diag` (`1/40`)** | 0.7025 | 0.3918 | 0.4087 | 0.4372 | 0.5363 | **0.9323** | **0.5292** | **`13,280` (`0.68×`)** |
| `tapped_delay_ctrl` (FIR) | 0.7346 | 0.3780 | 0.2044 | 0.3227 | 0.4531 | 0.6965 | 0.2130 | `13,040 / 19,440` |

- **Class split on `(H3, H5)` and Dove audit diagnostics:**
  - `linear_res`: `hybrid_50_50` `H3 = 0.5359` (chord `0.4985`, **`+0.0374` above chord**, `36/40`), `H5 = 0.9194` (vs `bo 0.9460`, `hp -0.4197`), `H4` shift `det - hyb = +0.1252`, `H6_eq = 0.6055` (vs `bo 0.3722`, `hp 0.1657`). Beats the 50/50 chord purely via direct-sum feature union + diminishing-returns saturation (not cross-mode synergy).
  - `tanh`: dense `hybrid_50_50` `H3 = 0.2364` (chord `0.2777`, **`-0.0413` below chord**, `0/40`), `H5 = 0.9025` (vs `bo 0.9054`), `H4` shift `det - hyb = -0.0118` (`12/40`), `X2 = +0.0318 < +0.10`, `X3 = +0.0141 < +0.03`. Dove cal-seed checks ruled out `(g, q)` mismatch as the root cause of `X6` (`-0.0186` to `-0.0565` even at matched `(g, q)`), ruled out backbone asymmetry and `blk0` carry-over as causes of `X7`, and showed dense `Q` contributes to both failures (while unrotated `tanh` shifts turn positive at `+0.0103`, still `< +0.02`, likely damped by `tanh` saturation). Leave-one-seed-out stability confirmed.

---

## Firewalled Diagnostics (`G1–G4` — Cannot Rescue Failed Primary)

- **G1 (`tanh`-only exact matched-`(g, q)` audit of `hybrid_block_diag`, `1/40` reservoir MAC, `400` rows — corrected per Dove audit):**
  At **exact matched `(g = 0.920, q = 0.0001)`** of `hybrid_50_50` on fresh test seeds `8201–8240`, unrotated coordinate-aligned `W = B(theta_hyb50)` (`nnz = 160`) beat dense `Q B Q^T` on **all five benchmarks in `tanh`**:
  - **`H1`:** **`+0.0355`** (`[+0.0281, +0.0429]`, `35/40`); **`H2`:** **`+0.0204`**; **`H3`:** **`+0.0768`** (`[+0.0645, +0.0891]`, **`40/40`**); **`H4` shift:** **`+0.0579`**; **`H5`:** **`+0.0449`** (`[+0.0413, +0.0484]`, **`40/40`**).
  - `linear_res` sanity check was near-zero as predicted by orthogonal similarity (`H1 +0.0058`, `H3 -0.0102` n.s., `H5 +0.0013` n.s.).
  - **Narrowing (Dove audit):** Because `block_diag` also wins on clean `H2` and pure broadband `H5` — and Dove's calibration-seed check showed unrotated `B_unif` (zero harmonic modes) beats dense `broadband_ortho` on `H5` by `+0.0393` — this is a **general `tanh` advantage for unrotated `2×2` blocks over dense `Q`**, NOT a hybrid-specific broadband-to-harmonic isolation mechanism. Comparing unrotated `hybrid_block_diag` against the chord of *rotated* specialists (`0.2777`) is apples-to-oranges (and at its own calibrated `(g, q)`, `hybrid_block_diag` sits only `+0.0140 < +0.02` above that rotated chord). An apples-to-apples unrotated-basis test requires a fresh pre-registered study (PF-J17).
- **G2 (4-point Pareto frontier `p in {0%, 30%, 50%, 100%}`):** `broadband_ortho` (`0.210, 0.926`) → `hybrid_30_70` (`0.284, 0.924`) → `hybrid_50_50` (`0.386, 0.911`) → `harmonic_pure` (`0.566, 0.013`). `H5` stays nearly flat (`0.926 -> 0.911`) all the way to `50%` harmonic before falling off a cliff at `100%`.
- **G3 (`H6_switch_harm_broad` single-episode alternating stream, `560` rows):** `hybrid_50_50` (`0.5010` eq-block) beat BOTH pure specialists on **`40/40` seeds**: **`+0.2779`** vs `harmonic_pure` (`0.2230`), **`+0.1250`** vs `broadband_ortho` (`0.3760`), **`+0.0940`** vs `detuned_hybrid_50_50` (`0.4070`), and **`+0.2880`** vs 80-tap FIR (`0.2130`). `hybrid_block_diag` topped the table at **`0.5292`**.
- **G4 (`cont_nlms` `O(N)` readout generality, `2,800` rows, `eps = 1e-6`):** `hybrid_50_50` beat `broadband_ortho` (`+0.0361`, `40/40`), `detuned_hybrid_50_50` (`+0.0349`, `40/40`), and rescued `H5` (`+0.4133`, `40/40`, `-0.0032` vs `bo`), **but STILL lost to class-matched FIR on `H1` (`-0.0739`, `0/40`) and `H3` (`-0.0814` pooled, `0/40`)** — with a sharp class split noted by Dove: the `H3` FIR loss is entirely **`tanh` (`-0.1969`)**, whereas **`linear_res` beats FIR (`+0.0340`, `37/40`)**.

![PF-J16 summary plot](results/pf_j16_plot.png)

---

## Honest Bottom Line

PRIMARY FAILED (`5/8` passed `X1–X5`; `X6, X7, HB` triggered; Dove bit-for-bit verified `max_abs_diff = 0.0`, zero `linear_res` clipping violations): on fresh seeds `8201–8240` (`d7efe2e`), dense `hybrid_50_50` (`Q B_hyb50 Q^T`, `19,520` MAC) **eliminated PF-J15's broadband `H5` collapse in both classes** (`-0.0029` `tanh`, `-0.0266` `lin` vs `broadband_ortho`; `+0.8981` over `harmonic_pure`), kept strong pooled `H3` noise rejection (`+0.1763` vs `bo`, `+0.1817` vs FIR), crushed both pure specialists on alternating `H6` (`40/40`), and **cleared every gate `X1–X7` and per-class Holm (`max p_adj = 1.96e-6`) in `linear_res`** (via direct-sum feature union + diminishing returns, NOT cross-mode synergy) — **but dense `tanh` failed `X6` (`-0.0413`) and `X7` (`-0.0118`), fell below the pooled floors on `X2` (`+0.0318`) and `X3` (`+0.0141`) on its own, lost `H1` to `tanh` FIR (`-0.1541`), and lost `G4 cont_nlms H3` to FIR (`-0.1969`, whereas `linear_res` beat FIR `+0.0340`)**. Firewalled `G1` (`hybrid_block_diag`, `1/40` reservoir MAC) reflects a general `tanh` advantage for unrotated `2×2` blocks over dense `Q` across all 5 benchmarks (including zero-harmonic `H5`), not hybrid-specific cross-saturation isolation, and cannot be compared apples-to-oranges against a rotated specialist chord. Serious testable question, never proven.
