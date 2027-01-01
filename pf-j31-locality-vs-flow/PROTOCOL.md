# PF-J31 Protocol: Disentangling Organised Flow from Local Wiring in Compositional Fixed-World Sequential Reasoning — Directed Local Ring-Flow vs Locality-Matched Symmetric, Ring-Lattice & Shuffled Controls (Modelled Joules per Bit)

**Status:** Protocol (revision 1): pre-code; awaiting Jessica's explicit yes before any code or learnability pilot; no code, no seeds generated, no run.

**Author:** Jessica Fox, Independent Researcher (ORCID: [0009-0009-1770-8260](https://orcid.org/0009-0009-1770-8260)).  
**AI assistance credit:** Protocol drafting, repository verification and mathematical checks were carried out with AI research assistants (including Dove) under Jessica Fox's direction. No AI system is presented as a human author.  
**Date:** 1 January 2027  
**Target folder:** `pf-j31-locality-vs-flow/`

**Governance:** Pre-registration protocol only. Nothing in this document authorises code, a commit, a push, a pilot, calibration, a test, or any seed generation. Required stage order: read-only pre-code protocol audit → Jessica's explicit yes → implementation and learnability pilot only → pilot results committed → if the pilot passes, Jessica's explicit yes for calibration → calibration freeze committed → Jessica's explicit yes for the single confirmatory test. Each stage requires Jessica's explicit yes.

**Motivation, Tested Claim & Firewall:**
- **Testable hypothesis:** Patterned Flow is a serious, testable hypothesis and is never treated as proven. PF-J31 tests whether, in a nonbiological leaky rate recurrent neural network trained with per-step readout supervision on a fixed relational world, **directed organised flow** (`F_dir`) improves held-out multi-hop sequential composition (depths `4–6`) and delivered information per modelled joule **above and beyond local wiring structure and degree uniformity** — specifically beating a stage- and distance-matched symmetric local control (`L_sym`), a uniform symmetric ring lattice (`L_ring`), and a degree-matched global shuffle (`S`).
- **Standalone test & firewall:** PF-J31 is a fresh, standalone pre-registered study with fresh seeds (`23001–23005`, `23101–23110`, `23201–23250`) and a fresh `STREAM_BASE = 2510000`. It does not reopen, rescore or rescue PF-J30, PF-J29, PF-J28 or any earlier study.

---

## 0. Audit of PF-J30 and How PF-J31 Resolves Its Ambiguities

PF-J30 is cited from `origin/main` commits `83da0f577a2693868ffa1abff735a5ad663bec44` (frozen `PROTOCOL.md`, blob `df1f9b225faccbf324f67b18c9c708bf12ab290c`, SHA-256 `6ae572d34dc7743cfd63c0d21bc22e09e1808648ceed9bf582dc165196feec9d`), `ec2b204559f96f24a0ad90bc13b371643b28171b` (calibration freeze), `807089b9d96d8098274941a64d6f57015a7dc98b` (confirmatory test results) and `b76049d58d386896cf014e712636fc2b2cf7315e` (README closeout), and Paper 18 (Zenodo DOI `10.5281/zenodo.25880539`). Every number below was verified directly against `results/test_summary.json`, `results/test_scores.csv`, `results/calibration.json`, `results/calibration_grid.csv`, `results/test_run_info.json` and `results/test_cache_manifest.json` at `b76049d`.

### 0.1 What PF-J30 showed — and what it did NOT show

1. **Verdict:** **`INCONCLUSIVE` (middle zone)**; kill switch **not** fired (`kill_switch = false`); neither floor nor ceiling triggered (`floor = false`, `ceiling = false`).
2. **Assay validity (`FR0`) PASSED on all four conditions:**
   - Held-back depth-3 validation (`val_d3_sys`, `20,480` queries/arm): `L = 0.889990`, `F = 0.8515625`, `S = 0.810596` (all `40/40` seeds above chance `0.125`, binomial `p < 0.001`); static control `T` scored `1.000000` on `train_d1` (`0.144336` on `val_d3_sys`).
   - Answer-frequency shortcut baseline on held-out depths `4–6` (`120,000` queries): `0.12425`, inside `[0.105, 0.145]`.
   - Exact parameter/MAC matching verified; `n_overlap_checked = 40` with zero split overlap; `0` non-finite runs across all `200` test runs.
   - Firewalled diagnostics `D1–D6` classified `F`, `S` and `L` as **Compositional** and `T` and `B` as **Memorisation**.
3. **Confirmatory held-out depths `4–6` (`n = 40` paired seeds `22201–22240`, `120,000` queries/arm, `K = 8` chance `0.125`):**
   - Mean held-out accuracy `A(X)` (per-depth `d4 / d5 / d6`):
     - `L` (symmetric ring lattice, no organised flow): **`0.314142`** (`0.521525 / 0.252700 / 0.168200`), pooled `Bits = 21,332.109646`.
     - `F` (8-module acyclic organised flow): **`0.302858`** (`0.514975 / 0.242300 / 0.151300`), pooled `Bits = 19,178.610508`.
     - `S` (degree-matched global shuffle): **`0.264442`** (`0.449525 / 0.205075 / 0.138725`), pooled `Bits = 12,262.987005`.
     - `T` (static recurrence): **`0.117500`** (`0.102725 / 0.125500 / 0.124275`), pooled `Bits = 6.229587`.
     - `B` (context-only MLP): **`0.078650`** (`0.045100 / 0.098675 / 0.092175`), pooled `Bits = 0.000000`.
   - **`FR1` FAIL:** best primary control `C = S`; `Delta = A(F) − A(S) = +0.038417` (95% bootstrap CI `[+0.031050, +0.045800]`, paired SD `0.024425`, `F > S` on `37/40` seeds, Wilcoxon `p = 3.656618 × 10⁻⁸`), statistically significant but **below** the `+0.05` threshold; joint LOSO failed (`joint_LOSO = false`).
   - **`FR2` PASS:** `R = Q(F) / Q(S) = 0.639410` (95% bootstrap CI `[0.590427, 0.693895]`, Wilcoxon `p = 4.571643 × 10⁻⁸`, `40/40` LOSO stable) at **identical modelled inference energy** `E = 0.898351 J` pooled across `120,000` queries (`0.022459 J`/seed) for `F, S, T, L`. Secondary hardware energy was **`NOT MEASURED`** (no RAPL/AMD counters available).
   - **`FR3` FAIL (the `L` advantage):** `L`, which has **no organised directional flow**, beat `F` on both held-out accuracy (`Delta_L = A(F) − A(L) = −0.011283`, 95% CI `[−0.018734, −0.003383]`, paired SD `0.024690`, `L > F` on `28/40` seeds, one-sided `F > L` Wilcoxon `p = 0.996187`) and modelled efficiency (`R_L = Q(F) / Q(L) = 1.112287`, 95% CI `[1.029995, 1.198420]`, Wilcoxon `p = 0.996522`). Moreover, `L` beat `S` on **`40/40`** seeds (`L − S = +0.049700`, paired SD `0.021075`).
4. **Calibration edge saturation (`ec2b204`):** across `750/750` runs (`0` diverged), `F`, `S` and `L` all selected `lr = 1e-2, wd = 1e-4` — sitting at the **upper `lr` grid edge**, with steep validation gains from `lr = 3e-3` to `lr = 1e-2` (`F`: `0.737891 → 0.847070`, `S`: `0.682031 → 0.807031`, `L`: `0.760742 → 0.874414`). `T` selected `lr = 3e-3, wd = 0` (lower `wd` edge); `B` selected `lr = 1e-3, wd = 1e-4`.
5. **Six disclosed PF-J30 deviations:** (1) five pre-pilot check runs on seed `22001`; (2) an in-memory RNG probe creating a `Generator` for seed `22201`, tag `6` (nothing drawn/written); (3) the seed `22204` crash (`F unit 27 has zero recurrent fan-in`) and PI Option 1 guard-removal + seed `22204` rerun (`e9f91bf`); (4) the in-process analysis crash from double-importing the module (`refusing calibration seed 22101 (tag=21)`) and the single standalone `analyze.py --stage test` run (logged in `test_run_info.json` and `test_cache_manifest.json`, omitted from `test_summary.json["execution_deviations"]`); (5) hardware energy `NOT MEASURED`; and (6) pre-run audits missed both runtime crashes.
6. **What PF-J30 does NOT establish:** PF-J30 does **not** show that organised flow drives compositional sequential reasoning, nor does it show any hardware energy saving. Because `L` (pure symmetric local wiring) beat both `S` (`+0.049700`) and `F` (`+0.011283`), PF-J30 is entirely consistent with the alternative hypothesis that **local sparse connectivity and uniform degree** — not directed organised flow — drove the entire `F > S` gap.

### 0.2 Ambiguity-to-Resolution Mapping in PF-J31

| PF-J30 Ambiguity / Issue | How PF-J31 Directly Resolves It |
|---|---|
| **1. `L` advantage & locality confound:** `F` differed from `S` in both directed flow and modular locality, while `L` was only a secondary diagnostic (`FR3`) and beat `F`. | Promote **both** a stage- and distance-matched symmetric local ring (`L_sym`) **and** the uniform symmetric ring lattice (`L_ring`) to **PRIMARY controls** alongside `S`. Test a locality- and degree-matched directed local ring-flow arm (`F_dir`) directly against `max(L_sym, L_ring, S)`. |
| **2. Degree heterogeneity & zero-fan-in crash:** PF-J30's `F` had lower in-degree in module 0 (mean `8` vs `12`) and random sampling allowed `fan_in = 0` (unit 27 on seed `22204`), whereas `L` had tight degree `10–12`. | All four primary arms (`F_dir, L_sym, L_ring, S`) have **exact uniform `k_in = k_out = 12`** (`nnz(W) = 3,072`), making `fan_in = 0` impossible on any primary arm. Keep PF-J30's 8-module acyclic flow (`F_mod`, `nnz = 3,072`) as a **secondary bridge arm** with an explicit zero-fan-in initialisation rule (no guard crash). |
| **3. Wide middle zone (`INCONCLUSIVE`):** PF-J30's gap between falsification (`UB < +0.02`) and pass (`Delta >= +0.05`) was `3.0` percentage points (`0.15` on `R`), trapping `Delta = +0.0384`. | Increase confirmatory sample size to **`n = 50`** paired seeds and narrow the verdict band to **`1.0` percentage point** on accuracy (falsify if `UB(Delta) < +0.015`; pass if `Delta >= +0.025` and `LB > +0.010`) and **`0.07`** on `R` (falsify if `LB(R) >= 0.95`; pass if `R <= 0.88` and `UB < 0.95`). |
| **4. Upper `lr` calibration edge:** `F, S, L` all sat at `lr = 1e-2` with steep upward slopes. | Shift and refine the calibration grid to `lr ∈ {3e-4, 1e-3, 3e-3, 1e-2, 2e-2, 3e-2}` × `wd ∈ {0, 1e-4, 1e-3}` (`18` trials/arm) with pre-specified edge disclosure and no post-hoc expansion. |
| **5. Modelled vs hardware energy:** Hardware was `NOT MEASURED`; `FR2` tested bits at matched modelled energy. | Keep `FR2` explicitly labelled as **delivered information at matched modelled inference energy**; never claim hardware energy savings unless measured reliably (`<= 10%` variation). |
| **6. Analysis crash & deviation-ledger drift:** Dual-module import crashed analysis; deviation lists differed across JSONs. | Pre-specify a single-entry standalone analysis script with no mutable module-global stage flags, pre-analysis SHA-256 checkpoint manifests, and unified deviation logging across `test_summary.json`, `test_run_info.json` and `README.md`. |
| **7. Non-informative `T` and `B` arms:** `T` (`0.1175`) and `B` (`0.07865`) sat at/below chance on depths `4–6` and required a special `FR0` carve-out (Decision 1B). | Retire `T` and `B` from PF-J31 (disclosed). All five arms are recurrent networks evaluated under one uniform `FR0` rule on `val_d3_sys`, focusing compute on the locality-vs-flow question. |

---

## 1. Seed Ranges & RNG Firewall

**Status: declared, untouched until Jessica approves implementation and pilot execution.** No code exists, no seeds have been generated and no RNG stream has been instantiated.

- **Fresh ranges (exact integer lists):**
  - **Learnability pilot (`5` seeds):** `23001, 23002, 23003, 23004, 23005`.
  - **Calibration and structural checks (`10` seeds):** `23101, 23102, 23103, 23104, 23105, 23106, 23107, 23108, 23109, 23110` (`23101` for calibration structural invariants; pre-pilot implementation self-checks use pilot seed `23001` only without instantiating tag `13`).
  - **Paired confirmatory test (`n = 50` seeds):** `23201, 23202, 23203, 23204, 23205, 23206, 23207, 23208, 23209, 23210, 23211, 23212, 23213, 23214, 23215, 23216, 23217, 23218, 23219, 23220, 23221, 23222, 23223, 23224, 23225, 23226, 23227, 23228, 23229, 23230, 23231, 23232, 23233, 23234, 23235, 23236, 23237, 23238, 23239, 23240, 23241, 23242, 23243, 23244, 23245, 23246, 23247, 23248, 23249, 23250`.
  - **`STREAM_BASE = 2510000`**; every RNG stream uses `np.random.default_rng(2510000 + seed * 100 + tag)`, `1 <= tag <= 99`.
- **Full tag table:**
  - `1` `F_dir` initial parameters; `9` `S` initial parameters; `10` `L_sym` initial parameters; `11` `L_ring` initial parameters; `5` `F_mod` initial parameters.
  - `2` `F_mod` 8-module organised-flow mask (random within/forward edge draw); `3` `S` degree-preserving rewiring of `F_dir`; `4` deterministic masks (`F_dir, L_sym, L_ring`, reserved, not drawn).
  - `12` fixed relational world of the seed (`4` permutations of `32` entities, drawn via `rng.permutation(32)` in relation order `0..3`).
  - `14` systematic holdout selection: `16` of the `64` length-3 relation sequences (lexicographic order `(0,0,0)..(3,3,3)`) drawn uniformly without replacement, defining the `512` held-back depth-3 validation queries (`val_d3_sys`) per seed.
  - `6` training candidate sets for the `K = 8` training-fit evaluation, drawn first in sorted training-query order `(depth, start, relation_seq)`, followed by successive epoch permutations of the `2,176` training queries from the same continuously advanced stream.
  - `7` candidate sets for `val_d3_sys` (sorted start-major `(start, relation_seq)`; pilot and calibration seeds only).
  - `8` candidate sets for `val_d3_sys` (sorted start-major `(start, relation_seq)`; confirmatory test seeds only).
  - `13` pilot held-out queries at depths `4–6` and their candidate sets (pilot seeds `23001–23005` only; instantiated **only** if Step 1 selects a budget; never calibration or confirmatory test seeds).
  - `15` answer-frequency shortcut baseline fallback predictions (confirmatory test seeds `23201–23250` only, after the final freeze).
  - `16` firewalled lookup/memorisation baseline (`D5`) uniform candidate fallback predictions (diagnostic only; never enters any gate).
  - `17` firewalled additional shortcut diagnostics (`D6`) tie-break/fallback predictions (diagnostic only; never enters any gate).
  - `20` confirmatory held-out queries at depths `4–6` and their candidate sets (confirmatory test seeds `23201–23250` only, after the final freeze). Strictly confirmatory-only.
  - `21` paired bootstrap resampling (evaluated at seed `23101`: `2510000 + 23101 × 100 + 21 = 4,820,121`).
  - `22` hardware interleaving order (evaluated at seed `23201`: `2510000 + 23201 × 100 + 22 = 4,830,122`).
  - All other tags (`18–19`, `23–99`) are reserved; assigning one requires a pre-run amendment.
- **RNG envelope:** `4,810,101 .. 4,835,099` (seed `23001`, tag `1` to seed `23250`, tag `99`), strictly above PF-J30's envelope `4,610,101 .. 4,634,099`, PF-J29's `4,410,101 .. 4,434,099`, and PF-J28's `4,220,101 .. 4,234,099`.
- **Collision check (read-only on `origin/main` at `b76049d`, full log in `SEED_CHECK.md`):** across all `343` tracked files in the repository, the highest existing `STREAM_BASE` is PF-J30's `2410000` and the highest existing seed range is PF-J30's `22201–22240`. `2510000` and `4810101–4835099` have `0` matches; none of `23001–23005`, `23101–23110`, or `23201–23250` appears as a seed anywhere in the repository (the only `8` non-decimal occurrences of `230xx–232xx` are unrelated query counts/metric integers in PF-J30's result files). **Zero collision.**
- Shared worlds, splits, queries and candidate sets are drawn once per seed and given identically to every arm.

---

## 2. Arms, Matching & Exact Counts

All five arms are leaky rate RNNs with `N = 256` units, `nnz(W) = 3,072` nonzero recurrent weights, `E = 32` entities, `R = 4` relations and `max_depth = 6`. All four primary arms (`F_dir, L_sym, L_ring, S`) have **exact uniform `k_in = k_out = 12`** and `0` self-loops, eliminating degree heterogeneity and zero-fan-in units by construction.

| Arm | Role | Topology & Exact Definition |
|---|---|---|
| **`F_dir`** | **PRIMARY — directed local ring-flow** | `32` ordered stages of `8` units on a ring (`stage(i) = i // 8`, `pos(i) = i % 8`). Each unit `(s, p)` receives: (a) `4` deterministic intra-stage local edges from `(s, (p + j) mod 8)` for `j ∈ {1, 2, 6, 7}`, and (b) `8` deterministic **forward** inter-stage edges from all `8` units of stage `((s − 1) mod 32, q)` for `q ∈ {0..7}`. Exact `k_in = k_out = 12`, `nnz(W) = 3,072`, `0` self-loops, `1,024` intra-stage + `2,048` forward + `0` backward edges (100% forward inter-stage flow). |
| **`L_sym`** | **PRIMARY control — stage- & distance-matched symmetric local ring** | Exact same `32 × 8` ring geometry. Each unit `(s, p)` receives: (a) the **exact same `4`** intra-stage edges `(s, (p + j) mod 8)`, `j ∈ {1, 2, 6, 7}`, and (b) `4` forward edges from `((s − 1) mod 32, (p + j) mod 8)` **plus** `4` backward edges from `((s + 1) mod 32, (p + j) mod 8)` for `j ∈ {0, 1, 4, 7}`. Because `-J mod 8 = J`, `mask == mask.T` (100% symmetric, zero net flow). Exact `k_in = k_out = 12`, `nnz(W) = 3,072`, `0` self-loops, `1,024` intra-stage + `1,024` forward + `1,024` backward edges (exact stage-distance distribution match to `F_dir`). |
| **`L_ring`** | **PRIMARY control — uniform symmetric ring lattice** | Direct uniform-degree counterpart to PF-J30's winning `L` arm. Each unit `i ∈ {0..255}` receives edges from `(i ± d) mod 256` for `d ∈ {1, 2, 3, 4, 5, 6}`. `mask == mask.T` (100% symmetric, zero net flow). Exact `k_in = k_out = 12`, `nnz(W) = 3,072`, `0` self-loops. |
| **`S`** | **PRIMARY control — degree-matched global shuffle** | `F_dir`'s mask rewired by `30,720` (`10 × nnz`) successful degree-preserving directed edge swaps (`tag = 3`; rejecting identity and duplicate-edge swaps; self-loops disallowed to match `0` self-loops in `F_dir, L_sym, L_ring`), fixed before training. Exact `k_in = k_out = 12`, `nnz(W) = 3,072`; destroys both locality and directed flow. |
| **`F_mod`** | **SECONDARY bridge arm — 8-module acyclic organised flow** | Direct continuity bridge to PF-J30's `F` arm, scaled to `nnz(W) = 3,072`: `8` ordered modules of `32` units; per module, `272` within-module edges drawn uniformly without replacement from `32 × 32 = 1,024` pairs (density `0.265625`, self-loops allowed as in PF-J30; `8 × 272 = 2,176`), plus `128` forward `m → m+1` edges per adjacent pair (`7 × 128 = 896`), `0` backward edges (`tag = 2`). Total `3,072` exact. Never rescues the primary. |

- **Why `F_dir` vs `{L_sym, L_ring, S}` cleanly resolves PF-J30:**
  - `F_dir` vs `L_sym` holds `N`, `nnz(W)`, `k_in = k_out = 12`, self-loop count (`0`), stage geometry (`32 × 8`), intra-stage wiring, and stage-distance distribution (`4` at distance `0`, `8` at distance `1`) **strictly identical**, varying **only** whether inter-stage coupling is directed (`8` forward / `0` backward) or symmetric (`4` forward / `4` backward).
  - `F_dir` vs `L_ring` directly tests whether directed local flow overcomes PF-J30's winning ring-lattice control.
  - `F_dir` vs `S` tests whether directed local flow beats global random sparse wiring.
  - `L_sym` and `L_ring` vs `S` (planned secondary decomposition) quantify the pure locality advantage at zero net flow.
  - `F_dir` vs `F_mod` (planned secondary bridge) tests whether PF-J30's acyclic module-0 degree deficit / degree variance handicapped `F` relative to uniform-degree directed flow.
- **Dynamics (all five arms):** `x_{t+1} = (1 − α) x_t + α · tanh(W x_t + U u_{t+1} + b)`, `α = 0.5`, `x_0 = 0`. A depth-`k` query runs `k` steps; inference readout is taken from `x_k`.
- **Readout:** linear from `x_t` (`256`) to `32` entity logits with bias. At inference/evaluation, logits at step `k` only are masked to the `K = 8` candidates.
- **Sparse `W` implementation:** dense `256 × 256` float32 tensor with off-mask zeros restored after each Adam step, as in PF-J30.
- **Initialisation & zero-fan-in policy (resolving PF-J30 deviation 3):** tag stream draws dense `U` row-major (`fan_in = 36`), then nonzero `W` entries row-major by receiving unit `i` (`fan_in = in_degree(i)`), then readout weights row-major (`fan_in = 256`), all float64 `Normal(0, SD = 1/fan_in)` cast to float32; biases `0`. **Explicit zero-fan-in rule:** if any unit `i` in a random mask (`F_mod`) has `in_degree(i) == 0`, row `i` of `W` remains all zeros, `0` RNG draws are consumed for that row, and **no exception is raised**. (All four primary arms have `in_degree(i) = 12` for every unit `i` by construction.)
- **Matching rules:**
  - Parameters: exact `0.000%` match across all five arms (within `±1%` rule).
  - Inference operations: exact `0.000%` match across all five arms at every depth `k = 1..6` (within `±5%` rule).
  - Identical worlds, splits, queries, batch order, training steps, per-step training supervision, and `18` tuning trials for every arm.

### Parameter counts (`E = 32, R = 4, d_in = 36, nnz(W) = 3,072`)

| Component | Arithmetic | Count |
|---|---|---:|
| `U` (`256 × 36`) | `256 × 36` | `9,216` |
| Nonzero `W` | fixed mask | `3,072` |
| `b` | `256` | `256` |
| Readout weights (`32 × 256`) | `32 × 256` | `8,192` |
| Readout bias | `32` | `32` |
| **Total (all five arms: `F_dir, L_sym, L_ring, S, F_mod`)** | `9,216 + 3,072 + 256 + 8,192 + 32` | **`20,768`** |

### Counted MACs per inference (identical across all five arms)

Dense recurrent product `256 × 256 = 65,536` MACs/step + `U u_t` `256 × 36 = 9,216` MACs/step = `74,752` MACs/step; single final-step readout `32 × 256 = 8,192` MACs. Per-step training supervision adds `0` inference MACs.

| Depth `k` | MACs (`k × 74,752 + 8,192`) | Relative to `F_dir` |
|---:|---:|---:|
| `1` | `82,944` | `0.000%` |
| `2` | `157,696` | `0.000%` |
| `3` | `232,448` | `0.000%` |
| `4` | `307,200` | `0.000%` |
| `5` | `381,952` | `0.000%` |
| `6` | `456,704` | `0.000%` |

---

## 3. Learnability Pilot (Before Calibration or Any Freeze)

- **Purpose:** verify that the five uniform-`3,072` recurrent arms achieve compositional relation learning on `val_d3_sys` and sit above the held-out floor at depths `4–6`, and select the training budget before touching any calibration or test seed.
- **Seeds:** pilot seeds `23001–23005` only (`5` seeds). Calibration seeds `23101–23110` and confirmatory test seeds `23201–23250` remain untouched.
- **Fixed pilot setting & budgets:** fixed `lr = 1e-3`, `wd = 1e-4` (no tuning in the pilot), at each budget in `{10,000; 25,000; 50,000}` steps — three separate trainings from the same initialisation and same `tag = 6` data-order prefix per `(arm, seed)`. Batch `128`. (For reference, PF-J30's pilot passed at `25,000` steps.)
- **Step 1 — Training-depth compositional bar (pooled over `5` pilot seeds, `2,560` `val_d3_sys` queries, `K = 8` masked):**
  1. At least one of the four primary arms (`F_dir, L_sym, L_ring, S`) reaches pooled `val_d3_sys` accuracy `>= 0.50`.
  2. Each of the four primary arms (`F_dir, L_sym, L_ring, S`) reaches pooled `val_d3_sys` accuracy `>= 0.175`. (`F_mod` is reported for transparency and does not gate Step 1.)
  3. **Budget selection:** choose the **smallest** listed budget meeting Step 1. No arm comparison, ranking or margin between arms is used.
- **Step 2 — Held-out floor check (at the single budget chosen in Step 1 only):**
  - Generate `1,000` pilot held-out queries per pilot seed via `tag = 13`: `334` at depth `4`, `333` at depth `5`, `333` at depth `6` (`5,000` pooled queries).
  - Step 2 **fails** if **all four** primary arms (`F_dir, L_sym, L_ring, S`) score `< 0.20` pooled. If at least one scores `>= 0.20`, Step 2 passes.
  - Strict firewall: pass/fail on the `0.20` floor only; never compares arms; tag `13` is never instantiated if Step 1 fails; per-arm floor numbers may never be used to redesign PF-J31.
- **Stop-for-redesign rule:** if no listed budget passes Step 1, or if Step 2 fails, PF-J31 **stops for redesign**; calibration and test seeds remain untouched.
- **Pilot diagnostics:** `D1–D6` are computed and reported on pilot seeds at every budget (and depths `4–6` at the selected budget if Step 1 passes), strictly firewalled.
- **Compute estimate:**
  - Pilot: `3 budgets × 5 arms × 5 seeds = 75` runs (`2,125,000` arm-steps).
  - Calibration: `5 arms × 18 trials × 10 seeds = 900` runs.
  - Confirmatory: `5 arms × 50 seeds = 250` runs.
  - Total: up to `1,225` runs (comparable to PF-J30's `1,025` runs). No wall-clock is guaranteed.

---

## 4. Task Design: Fixed-World Compositional Sequential Reasoning

Carried over **unchanged** from PF-J30 (proven valid and compositional under `FR0` and `D1–D6` in `807089b`), so that PF-J31 isolates the topological locality-vs-flow question without introducing task confounds:

- **World:** one fixed relational world per seed (`tag = 12`), shared by all arms and splits: `E = 32` entities and `R = 4` uniformly random permutation relations (`world[r, e]`). Not given as input.
- **Sequential input (all five arms):** `36` dimensions/step — step `1`: start entity one-hot (`32`) concatenated with relation `1` one-hot (`4`); step `t >= 2`: zeros (`32`) concatenated with relation `t` one-hot (`4`).
- **Training objective (identical across all five arms):** shared linear readout `z_t = W_out x_t + b_out` (`32` logits) at every step `t = 1..k`, minimising mean full `32`-way cross-entropy `L_train = (1 / k) Σ_{t=1}^k CrossEntropy_32(z_t, e_t)`. Batch loss = unweighted mean across `128` items.
- **Inference / evaluation:** read out at **final step `k` only**, mask the `32` logits to the `K = 8` candidates, take argmax (ties → lowest candidate slot index). Exact match; chance `= 1/8 = 0.125`.
- **Candidates (`K = 8`):** correct entity plus `7` distractors drawn preferentially from (a) depth `k − 1` truncation (start entity for `k = 1`) and (b) the `4` one-step extensions `0..3` (depth `k + 1`), excluding the correct answer and duplicates (at most `5` preferential distractors), remaining slots filled uniformly without replacement from remaining entities. Correct slot uniform in `0..7`.
- **Systematic compositional split:**
  - Held-back depth-3 validation (`val_d3_sys`, `tag = 14`): `16 / 64` length-3 relation sequences held back for all `32` start entities = `512` queries/seed (`2,560` pooled in pilot; `25,600` pooled in confirmatory). Never trained on or added back.
  - Training set: remaining `2,176` distinct queries (`128` d1 + `512` d2 + `1,536` d3), sorted by `(depth, start, relation_seq)`.
  - Confirmatory held-out depths `4–6` (`tag = 20`, post-freeze only): `3,000` queries/seed (`1,000` each at depths `4, 5, 6`, drawn without replacement from sorted lists, depths `4, 5, 6` in order; all queries drawn before candidate sets within each depth) = **`150,000`** pooled queries/arm across `n = 50` seeds.
  - Overlap check: train, `val_d3_sys` and held-out depths `4–6` verified pairwise disjoint with zero within-split duplicates on every seed; any overlap fails `FR0` condition 4.
- **Answer-frequency shortcut baseline (`tag = 15`):** per confirmatory seed, preferred entity = most frequent correct answer among the `2,176` training queries (ties → lowest entity index `0..31`). Predict preferred entity if among the `8` candidates, else draw uniformly from `0..7` via `tag = 15`.

---

## 5. Firewalled Diagnostics (`D1–D6`)

All six diagnostics from PF-J30 are carried over **unchanged** and remain **strictly firewalled** (descriptive only; can never pass, fail, rescue or alter `FR0–FR2`, `S1–S3` or any verdict):
- **`D1`:** Train vs held-out gap by depth (`train_d1/d2/d3`, `val_d3_sys`, `G_d3 = acc(train_d3) − acc(val_d3_sys)`, `heldout_d4/d5/d6`).
- **`D2`:** Per-step full `32`-way linear entity probes (chance `0.03125`) — (1) zero-shot frozen readout `W_out x_t + b_out`, and (2) one shared closed-form ridge probe `W = (XᵀX + λI)⁻¹XᵀY` (`λ = 1e-2`, unpenalised intercept) fit once per arm/seed on all training steps `t = 1..k` and evaluated on `t = 1..k−1` of unseen queries.
- **`D3`:** Compositional self-consistency (`SC_match`, `SC_err_agree`, `N/A` if `n_err = 0`, lowest-index ties).
- **`D4`:** Depth-accuracy curve `A(k)` (`K = 8`) vs `p_1^k` and `A(3)^{k/3}`, OLS slope of `ln A(k)` vs `k` (omitting any `A(k) = 0`, `N/A` if `< 2` depths remain).
- **`D5`:** Pure lookup/memorisation baseline `M_mem` (`tag = 16`).
- **`D6`:** Majority-class shortcut predictors by (a) start entity, (b) last relation, (c) `(start, last_relation)` (`tag = 17`, consumed in order (a) → (b) → (c), `val_d3_sys` sorted then `heldout_d4..d6` in drawn order).
- **Descriptive classification criteria:** identical to PF-J30 (Compositional / Memorisation / Inconclusive-mixed).

---

## 6. Training, Tuning & Calibration

- **Optimiser:** Adam (`β1 = 0.9`, `β2 = 0.999`, `ε = 1e-8`), batch `128`, float32, coupled L2 weight decay (`torch.optim.Adam(..., weight_decay=wd)`), no gradient clipping, fixed steps = pilot-selected budget, no early stopping.
- **Batches, wrapping & padding:** mixed-depth batches from successive epoch permutations (`tag = 6`), end-of-epoch wrap into next shuffled epoch, padded to longest depth in batch with `36`-dim zeros (ignored by loss/readout). Evaluation batches grouped by depth `k`.
- **Non-finite / diverged runs:** any NaN/Inf in loss, parameter, gradient or logit stops training for that run; it scores accuracy `0` and bits `0` on every split (energy still counted, `η = 0`) and is never rerun or dropped. In confirmatory test, `> 5` of `50` (`> 10%`) diverged seeds for any primary arm (`F_dir, L_sym, L_ring, S`) fails `FR0` condition 4; `<= 5` (and any number for secondary `F_mod`) are retained at `0`.
- **Widened tuning grid (resolving PF-J30's upper-`lr` edge saturation; identical `18` trials for all five arms):**
  - `lr ∈ {3e-4, 1e-3, 3e-3, 1e-2, 2e-2, 3e-2}` × `wd ∈ {0, 1e-4, 1e-3}` = **`18` trials per arm**.
  - Rationale (disclosed as informed by PF-J30 `ec2b204`): in PF-J30, `lr = 1e-4` was uncompetitive for every arm, while `F, S, L` all sat at the upper edge `lr = 1e-2` with `+0.109–0.125` jumps over `lr = 3e-3`. Dropping `1e-4` and adding `2e-2` and `3e-2` resolves the upper regime without excessive compute.
- **Tuning objective:** mean `val_d3_sys` accuracy (`512` queries/seed, `K = 8` masked) averaged equally over calibration seeds `23101–23110` only. Ties: lower `lr`, then lower `wd`.
- **Edge-handling rule (pre-specified):** any grid-edge selection (`lr ∈ {3e-4, 3e-2}` or `wd ∈ {0, 1e-3}`) is flagged prominently in `calibration.json` and the final report, together with the runner-up interior point and its validation gap. Edge selections **do not** authorise post-hoc grid expansion, retuning, or verdict changes.
- **Calibration freeze:** code hash, pilot budget, selected hyperparameters, calibration between-seed SDs, `n = 50` sensitivity check (reported only), energy constants and analysis plan are frozen and committed before any `tag = 20` query is generated.

---

## 7. Bits, Modelled Energy, Sample Size & Statistics

### 7.1 Bits and Modelled Energy (Unchanged)

- **Bits:** `K = 8`, chance `= 0.125`; `b = log2(8) − H_b(e) − e · log2(7)`, clipped to `0` for `e >= 0.875`; `Bits = 3,000 × b` per seed on confirmatory held-out depths `4–6`; `η = Bits / E >= 0`.
- **Primary energy (modelled):** `E = 4.6 pJ × n_MAC + 5 pJ × n_read + 5 pJ × n_write`, two reads and one write per MAC (Horowitz, ISSCC 2014, 45 nm; `c_write = c_read = 5 pJ` is an assumption). Per seed (`1,000` queries each at depths `4, 5, 6`): `E_seed = 0.0224587776 J`; pooled across `n = 50` seeds: `E_total = 1.1229388800 J`, **identical across all five arms**.
- **Energy-gate disclosure:** because all five arms have identical counted inference MACs and identical modelled inference energy per item by design, `R = Q(F_dir) / Q(C_eff)` reduces identically to `ΣBits_{C_eff} / ΣBits_{F_dir}` and `E(F_dir) <= 1.05 × E(C_eff)` holds by construction. `FR2` tests **delivered information (bits) at matched modelled energy**, **not** an energy saving and **not** measured hardware efficiency.
- **Secondary hardware energy:** CPU package energy via Intel RAPL (or AMD equivalent), fixed `performance` governor, batch `256`, interleaved arms (`tag = 22`), `5` repeats, idle subtracted; variation `(max − min) / median`; descriptive only, never gates (`> 10%` → `UNRELIABLE`; unavailable → `NOT MEASURED`). No hardware efficiency claim may be made unless measured reliably.

### 7.2 Sample Size & Power Justification (Disclosed as Planned from PF-J30)

- **Chosen sample size:** `n = 50` paired confirmatory seeds (`23201–23250`, `150,000` held-out queries/arm).
- **Planning basis (explicitly disclosed):** variance planning uses PF-J30's observed paired between-seed standard deviations on the identical task (`807089b:results/test_scores.csv`, `n = 40`): `SD(F − S) = 0.024425` and `SD(F − L) = 0.024690`.
- At `n = 50` with `SD ≈ 0.02469`, `SE ≈ 0.00349` and the 95% CI half-width is `≈ ±0.00684`:
  - Under the **null / locality-only hypothesis** (true `Delta = 0.000`), `P(UB(Delta) < +0.015) ≈ 99.0%` (clean `FALSIFIED`; `P(middle zone) <= 1.0%`).
  - Under a **moderate directed-flow advantage** (true `Delta = +0.030`), `P(Delta >= +0.025 and LB > +0.010) ≈ 92.4%` (`P(middle zone) ≈ 7.6%`).
  - Under a **clear advantage** (true `Delta = +0.035`), `P(FR1 core pass) ≈ 99.8%` (`P(middle zone) ≈ 0.2%`).
- These planning estimates are fixed at protocol time; calibration SDs are reported for transparency only and may not alter `n = 50` or any threshold.

### 7.3 Primary, Secondary & Diagnostic Estimators and Tests

- **Primary comparison (`F_dir` vs best of `{L_sym, L_ring, S}`):**
  - `A(X)` = mean held-out accuracy across the `50` confirmatory seeds at depths `4–6`.
  - `Delta = A(F_dir) − max(A(L_sym), A(L_ring), A(S))`.
  - `Q(X) = ΣE / ΣBits` pooled over the `50` seeds; `C_eff = argmin_{X ∈ {L_sym, L_ring, S}} Q(X)` (tie order: `L_sym`, then `L_ring`, then `S`); `R = Q(F_dir) / Q(C_eff)`.
  - The best control is **reselected inside every bootstrap resample and every LOSO subset**, separately for accuracy (`max`) and efficiency (`min Q`).
- **Bootstrap:** `10,000` paired whole-seed resamples restarting `np.random.default_rng(4820121)` for each analysis (including each of the `50` LOSO subsets); type-7 linear interpolation for `2.5%` and `97.5%` percentile bounds; zero-`Bits` `F_dir` resamples ordered as worst possible `R`, propagating to any interpolated endpoint with nonzero weight.
- **Hypothesis tests & multiplicity:**
  - One-sided paired Wilcoxon signed-rank tests (Pratt zeros, average-rank ties, exact p-value only without ties/zeros else normal approximation with continuity correction).
  - For `FR1`, `p_FR1 = max(p_acc(F_dir vs L_sym), p_acc(F_dir vs L_ring), p_acc(F_dir vs S))` (intersection-union test: `F_dir` must significantly beat **every** primary control).
  - For `FR2`, `p_FR2 = max(p_eta(F_dir vs L_sym), p_eta(F_dir vs L_ring), p_eta(F_dir vs S))`.
  - Holm correction across `FR1` and `FR2` at family-wise one-sided `α = 0.025` (`0.0125`, then `0.025`).
- **LOSO:** recompute all `50` leave-one-seed-out subsets (point estimates, restarted bootstrap, Wilcoxon, Holm); **joint LOSO** requires `FR1` and `FR2` to pass jointly on all `50 / 50` subsets.
- **Zero pooled bits:** `F_dir` pooled `Bits = 0` → `R` undefined, `FR2` fails and triggers `FALSIFIED` under Precedence 3; a control's pooled `Bits = 0` with `F_dir > 0` → pairwise ratio `0`.
- **Planned secondary comparisons (separate Holm families at `α = 0.025`; strictly non-rescuing):**
  - **`S1` (Pure locality decomposition — no directed flow):** `L_sym vs S` and `L_ring vs S` (paired accuracy differences, 95% bootstrap CIs, `R`, one-sided Wilcoxon tests, separate Holm family across the `4` tests at `α = 0.025`). Directly quantifies how much of the `F > S` effect in PF-J30 is explained by local wiring alone.
  - **`S2` (Bridge to PF-J30's 8-module acyclic flow):** `F_dir vs F_mod` and `F_mod vs max(L_sym, L_ring, S)` (paired accuracy differences, 95% bootstrap CIs, `R`, one-sided Wilcoxon tests on accuracy and `η` — `4` tests in a separate Holm family at `α = 0.025`, using intersection-union `max` p-value across `{L_sym, L_ring, S}` for the `F_mod` vs best-control tests). Tests whether degree uniformity / ring closure accounts for `F`'s shortfall behind `L` in PF-J30.
  - **`S3` (Per-control breakdown):** individual pairwise `F_dir vs L_sym`, `F_dir vs L_ring`, `F_dir vs S` reported with point estimates, 95% bootstrap CIs and Wilcoxon p-values.

---

## 8. Gates, Verdict Rules, Precedence & Kill Switch

### `FR0` — Assay Validity (Evaluated FIRST)

`FR0` passes if and only if **all four** conditions hold:
1. **Above-chance validity (uniform across all four primary arms `F_dir, L_sym, L_ring, S`):** on `val_d3_sys` (`50 × 512 = 25,600` queries, `K = 8` masked), each primary arm achieves pooled accuracy `>= 0.175`, one-sided exact binomial `p < 0.001` against `0.125`, and at least `45 / 50` seeds (`90%`) individually `> 0.125` (at least `65 / 512`). (`F_mod` is reported transparently and cannot invalidate `FR0`.)
2. **Shortcut baseline at chance:** answer-frequency shortcut baseline (`tag = 15`) pooled accuracy on confirmatory held-out depths `4–6` (`150,000` queries) lies within `[0.105, 0.145]` (band only; no binomial test).
3. **Matching:** parameters within `±1%` of `F_dir` (exact `0.000%`) and inference MACs within `±5%` of `F_dir` (exact `0.000%`) for all five arms; identical worlds, splits, queries, order, training steps and `18` tuning trials for all five arms.
4. **Split integrity & numerical health:** no `tag = 20` before freeze; no depth `4–6` generation on calibration seeds; `tag = 13` on pilot seeds only after Step 1 passes; zero overlap across train / `val_d3_sys` / held-out and zero within-split duplicates across all `50` seeds; none of the four primary arms (`F_dir, L_sym, L_ring, S`) has `> 5 / 50` non-finite test seeds (`F_mod` non-finite runs reported only).

If `FR0` fails: **`ASSAY INVALID / INCONCLUSIVE`**, no kill switch, no claim.

### Primary Gates (Evaluated Only If `FR0` Passes)

- **`FR1` (accuracy over best primary control):** `Delta >= +0.025`, 95% bootstrap `LB(Delta) > +0.010`, Holm-adjusted intersection-union Wilcoxon significant at `α = 0.025`, and `50 / 50` LOSO stable.
- **`FR2` (delivered information at matched modelled energy):** `R <= 0.88`, 95% bootstrap `UB(R) < 0.95`, Holm-adjusted intersection-union Wilcoxon on `η` significant at `α = 0.025`, `50 / 50` LOSO stable, and `E(F_dir) <= 1.05 × E(C_eff)`.
- **`PRIMARY PASS`:** `FR0`, `FR1` and `FR2` jointly on the same `50` seeds, with **joint LOSO stability** (`FR1` and `FR2` passing jointly on all `50 / 50` subsets).

### Exhaustive, Non-Overlapping Precedence Order

Every possible confirmatory outcome maps to **exactly one** verdict by applying rules 1 → 5 in strict order:

1. **`ASSAY INVALID / INCONCLUSIVE`:** `FR0` fails. *(No kill switch.)*
2. **`INCONCLUSIVE — RANGE`:** `FR0` passes, AND either **floor** (`A(X) < 0.20` for **all four** primary arms `F_dir, L_sym, L_ring, S`) OR **ceiling** (`A(X) > 0.95` for **all four** primary arms). *(No kill switch.)*
3. **`FALSIFIED`:** `FR0` passes, range check passes, AND any of:
   - 95% bootstrap `UB(Delta) < +0.015`, **OR**
   - 95% bootstrap `LB(R) >= 0.95`, **OR**
   - `F_dir` pooled `Bits = 0`.
   **Triggers the Kill Switch.**
4. **`PRIMARY PASS`:** `FR0` passes, range check passes, Precedence 3 does not hold, AND `FR1` and `FR2` both pass jointly with `50 / 50` joint LOSO stability. *(Note: mathematically disjoint from Precedence 3 because `FR1` requires `Delta >= +0.025` ⇒ `UB(Delta) >= +0.025 >= +0.015`, and `FR2` requires `R <= 0.88` and `ΣBits(F_dir) > 0` ⇒ `LB(R) <= 0.88 < 0.95`.)*
5. **`INCONCLUSIVE` (narrow middle zone):** `FR0` passes, range check passes, and neither Precedence 3 nor Precedence 4 holds (e.g., `Delta ∈ [+0.015, +0.025)` with straddling CI, `R ∈ (0.88, 0.95)`, only one of `FR1 / FR2` passing, or a LOSO flip). *(No kill switch.)*

### Kill Switch & No-Rescue Rule

- **Kill switch:** if PF-J31 returns **`FALSIFIED`**, the claim that directed local organised flow outperforms locality- and degree-matched symmetric local controls in this fixed-world sequential composition architecture is **permanently closed** for this design, with no retuning, no threshold revision, and no rescue by secondary comparisons (`S1–S3`) or diagnostics (`D1–D6`).
- **No rescue:** no post-hoc change to task, depths, metric, thresholds, arms, diagnostics or seeds can alter a verdict. Any inconclusive outcome requires a new protocol, fresh seeds, an independent audit and Jessica's explicit yes.

---

## 9. Operational Policies: Deviations, Crashes, Resumes & Pre-Run Audit

Directly addressing PF-J30's runtime deviations (3, 4 and 6):

1. **Unified deviation logging:** every deviation at any stage (pre-pilot, pilot, calibration, test) must be appended to **all three** of `results/test_summary.json["execution_deviations"]`, `results/test_run_info.json["execution_deviations"]`, and `README.md`. A discrepancy between `test_summary.json` and `test_run_info.json` is a closeout audit blocker.
2. **Analysis-script isolation (preventing dual-import crashes):** `src/analyze.py` must be a standalone, pure-read CLI script that reads cached scores/manifests from disk and never mutates or depends on module-level stage flags in `src/pf_j31.py`. Before running `analyze.py --stage test`, the runner writes `results/test_cache_manifest.json` containing SHA-256 checksums of all `250` checkpoint files and `test_scores.csv`.
3. **Crash & resume policy:** if a training run crashes before any `tag = 20` held-out evaluation or primary endpoint is computed, work halts immediately and reports the exact exception and cache state to Jessica. Resuming from cached checkpoints requires (a) Jessica's explicit yes, (b) an audited code fix if code changed, (c) SHA-256 verification of all retained checkpoints, and (d) full disclosure in `execution_deviations`. No seed is ever selectively rerun after inspecting any held-out score.
4. **Pre-run audit runtime check:** before giving a GO on code for any stage, the pre-run code audit must verify (a) exact `k_in = k_out = 12` and `nnz = 3,072` invariants on all primary arms, (b) zero-fan-in safe handling on `F_mod`, and (c) clean single-process execution of `analyze.py`'s import and stage-dispatch path on synthetic in-memory data without instantiating any reserved seed.

---

## 10. Confounds, Scope & Not Claimed

- **Confounds addressed:** locality/clustering (`L_sym`, `L_ring`), degree heterogeneity / source-module starvation (exact uniform `k_in = k_out = 12` across all primary arms), global sparsity (`S`), path memorisation (systematic holdout `val_d3_sys`, per-step supervision, `D1–D6`), shortcutting (`FR0` condition 2, `D6`), and upper-`lr` grid-edge saturation (widened `18`-trial grid).
- **Remaining scope limits:** any result applies strictly to nonbiological `N = 256` leaky `tanh` RNNs trained with Adam and per-step readout supervision on `E = 32, R = 4` fixed permutation worlds; `F_dir` uses periodic ring flow (`32` stages) rather than acyclic flow (bridged via secondary arm `F_mod`); `FR2` measures delivered information at matched **modelled** energy, not measured hardware energy.
- **Not claimed:** proof of Patterned Flow; evidence about biological brains or consciousness; that PF-J31 is learnable before its pilot passes; that organised flow uses less energy than controls; equivalence between modelled and measured hardware energy; proximity to the Landauer limit; reopening, rescoring or rescue of PF-J30 or any earlier study; or generalisation beyond the tested nonbiological system and task.
