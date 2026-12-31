# PF-J28 Protocol: Organised Flow vs Shuffled, Static & Local Controls on Held-Out Multi-Hop Reasoning in a Nonbiological System (Joules per Bit)

**Status:** Amendment 2 — pre-code; awaiting Dove re-audit and Jessica's approval; no code, no seeds generated, no run.

**Governance:** **Protocol pushed at `2498b2b` → Amendment 1 pushed at `2e0f7e6` (Section 10 frozen; Claude/Gemini review fixes incorporated) → Amendment 2 drafted (resolution of the Amendment 1 re-audit blockers) → pending Dove read-only pre-code re-audit → Jessica's explicit approval → Jessica's explicit implement/run yes.** Zero code written, zero calibration or test seeds touched (`20101–20110` / `20201–20240`).

**Amendment 1 (2026-12-30) changelog:**
- Section 10, formerly "Open Specifications Required Before Execution", is replaced by "Frozen Specifications (Amendment 1)". It fixes the architecture and equations of `F`, the constructions of `S`, `T`, `L` and `B`, the task sizes, the training and tuning procedure, the energy constants and hardware procedure, the chance, floor and ceiling cut-offs, the bootstrap and Wilcoxon rules, and the treatment of seeds with non-positive delivered bits. All values in Section 10 are frozen pre-registered design choices, not data.
- Claude/Gemini review fixes incorporated: (1) the middle zone is explicitly `INCONCLUSIVE`; (2) `PRIMARY PASS` requires `FR1` and `FR2` jointly; (3) the primary efficiency claim is a modelled joules-per-bit ratio; (4) bits are clipped at zero at or below chance; (5) every arm, including `B`, receives exactly the same tuning grid and trial count; (6) `FR2` is coupled to energy, with modelled `E` and `Bits` reported separately; (7) `T` is independently trained from scratch; (8) hardware jitter or unavailable counters affect only the secondary measurement; (9) per-seed efficiency tests use bits per modelled joule `η`, so seeds with `Bits <= 0` enter as `η = 0`; (10) all Section 10 specifications are frozen.
- Cross-references in Sections 1–9 updated to the frozen specifications. Thresholds (`+0.05` / `0.80` / `+0.02` / `0.95`), seed ranges and `STREAM_BASE` are unchanged.

**Amendment 2 (2026-12-30) changelog:**
- Operations matching: the `±5%` operations-per-inference rule now applies only to `F`, `S`, `T` and `L`. `B` must still match parameters within `±1%`, but is exempt from the operations rule because it is context only and is never gated (Sections 2, 6, 8, 10.5 and 10.9).
- Energy gate disclosure: `F`, `S`, `T` and `L` have identical modelled energy per inference by design, so `FR2` restates accuracy as delivered information at matched modelled energy; PF-J28 makes no claim that organised flow uses less energy (Sections 4, 5, 6 and 11). `FR2` and all thresholds are otherwise unchanged.
- Zero bits: if `F`'s pooled `Bits` is `0`, `FR2` fails and the verdict is `FALSIFIED`, subject to the existing precedence; pairwise rules for a control with zero pooled `Bits` are made explicit (Sections 5 and 6).
- Floor and ceiling: stated explicitly that these rules trigger only when all three of `F`, `S` and `T` are past the cut-off (Sections 6 and 10.8).
- Thresholds (`+0.05` / `0.80` / `+0.02` / `0.95`), operation counting, seed ranges and `STREAM_BASE` are unchanged.

**Motivation, Tested Claim & Hard Non-Reopening Firewall:**
- **Motivation only (NOT tested):** The proposal that the brain is a natural engine whose organised flow enables complex reasoning motivates this study. PF-J28 is a nonbiological simulation and does **NOT** test that proposal. Patterned Flow is treated as a testable hypothesis, not as an established fact. This protocol follows the theoretical and review paper *Patterned Flow in the Brain* (DOI `10.5281/zenodo.25818760`), which references the PF-J27 closeout (Paper 16, DOI `10.5281/zenodo.25814069`).
- **Tested claim:** In a nonbiological system, organised flow delivers more correct reasoning bits per joule than the same system with its flow shuffled or frozen, at matched resources. PF-J28 additionally requires an accuracy advantage on held-out reasoning, so a favourable modelled joules-per-bit ratio obtained by losing accuracy cannot pass. Because the primary energy is modelled from counted operations (Section 4), the efficiency part of this claim is a claim about a **modelled** joules-per-bit ratio. As disclosed in Amendment 2 (Section 4), `F`, `S`, `T` and `L` have identical modelled energy per inference, so this tests delivered reasoning information at matched modelled energy; PF-J28 makes no claim that organised flow uses less energy.
- **Scope of a pass:** A pass supports only the translation to the tested nonbiological system and task. It provides no evidence that establishes the proposal about the brain and is **NOT** proof of Patterned Flow.
- **Strictly does NOT reopen closed studies:** PF-J14 through PF-J27 remain closed. PF-J28 does not pool with, rescore, retune or reinterpret any earlier study. Its organised-flow architecture is specified as a new construction in Section 10 (Amendment 1); it may not be used to relabel or rescue a closed result.
- **PF-J26 matched-tuning lesson:** Every arm receives the identical number of tuning trials, with no geometry asymmetry favouring organised flow.
- **Specified values:** Amendment 1, as modified by Amendment 2, fixes every value that the original protocol left open (Section 10). Only the selected hyperparameters and the between-seed standard deviations come from data, and they come **only** from calibration seeds `20101–20110`.

---

## 1. Injective RNG Firewall & Reserved Seed Ranges

- **Injective per-seed RNG firewall (`STREAM_BASE = 2210000`):**
  - Calibration + structural-check seeds: `20101..20110` (`10` seeds; seed `20101` used for pre-calibration structural invariant verification).
  - Paired confirmatory test seeds: `20201..20240` (`n = 40` seeds).
  - Every stream uses `np.random.default_rng(2210000 + seed * 100 + tag)`, with `1 <= tag <= 99`:
    - `tag = 1`: `F` initial parameters.
    - `tag = 2`: `F` organised-flow construction.
    - `tag = 3`: `S` degree- and sparsity-preserving rewiring.
    - `tag = 4`: `L` local-connectivity construction.
    - `tag = 5`: `B` reference-model initialisation.
    - `tag = 6`: training data and training order.
    - `tag = 7`: calibration validation data at depths `2–4`.
    - `tag = 8`: training-depth validity data for confirmatory seeds.
    - `tag = 9`: `S` initial parameters (Amendment 1; `S` is trained from scratch).
    - `tag = 10`: `T` initial parameters (Amendment 1; `T` is trained from scratch).
    - `tag = 11`: `L` initial parameters (Amendment 1; `L` is trained from scratch).
    - `tag = 20`: held-out test data at depths `6–8` (confirmatory test seeds only, after the final freeze).
    - `tag = 21`: paired bootstrap resampling.
    - `tag = 22`: hardware-measurement interleaving order.
    - `T` has the same parameter shapes and mask as `F` but is initialised and trained independently (Amendment 1), so it has its own initialisation stream (`tag = 10`).
    - All other tags from `1` to `99` are reserved as unused; assigning one requires a pre-run amendment.
  - This reserves the envelope **`4,220,101 .. 4,234,099`**, strictly above PF-J27's `4,020,101 .. 4,034,024`. Distinct `(seed, tag)` pairs give distinct RNG IDs because every tag is less than `100`.
  - These ranges are declarations only. No seed, generator or random draw is created by this protocol.
  - Shared data and shared inputs are drawn once per seed and given identically to every arm. Arm execution order cannot change any other arm's stream.
  - **Bootstrap stream (Amendment 1):** the paired bootstrap uses one generator, `np.random.default_rng(2210000 + 20101 * 100 + 21) = np.random.default_rng(4220121)`, that is, `tag = 21` evaluated at the reserved seed number `20101`. This ID lies inside the reserved envelope and is used only for resampling seed indices, never to generate data or parameters. Declaration only; nothing is generated.

---

## 2. Five Arms, Matching & Matched-Tuning Accounting

| Arm | Role | Definition |
|---|---|---|
| **`F`** | **PRIMARY — organised flow** | Leaky rate RNN, `N = 256` units in `8` ordered modules of `32`, with sparse directed recurrent connections within modules and forward from module `m` to module `m+1` only (Section 10.2). |
| **`S`** | **PRIMARY control — shuffled** | The same system as `F`, with its recurrent mask rewired by degree-preserving random rewiring (each unit's in-degree and out-degree preserved), fixed before training. Independently initialised and trained from scratch (Section 10.3). |
| **`T`** | **PRIMARY control — static** | The same parameter shapes and mask as `F`, with the recurrence frozen to the first state `x_1` and run for the same `8` steps so compute stays matched. Independently initialised and trained from scratch (Section 10.3). |
| **`L`** | **SECONDARY control — local connectivity without organised flow** | Symmetric ring-lattice mask with the same `N` and the same total number of nonzero recurrent connections as `F`, with no module ordering. Independently initialised and trained from scratch (Section 10.3). |
| **`B`** | **CONTEXT ONLY — standard reference model** | Two-hidden-layer ReLU MLP on the same input, hidden width `216`, matched to `F` in parameters within `±1%` (Section 10.3). It is subject to the validity gate and does not enter the primary or secondary superiority gates. |

- **Operational definition of organised flow:** Amendment 1 writes down the exact equations of `F`, the exact construction of each control, the exact meaning of freezing in `T`, and that every control is trained independently from scratch (Section 10.2–10.3). These definitions are fixed before calibration and may not be chosen after seeing held-out results. Controls must be genuine removals of organised flow, not deliberately degraded systems.
- **Resource matching:**
  - Parameters: every arm within **`±1%`** of `F`, counting all stored and trainable parameters, including those frozen in `T`. Frozen counts are in Section 10.4.
  - Operations per inference: **only `F`, `S`, `T` and `L`** must each be within **`±5%`** of `F`, using the actual executed operation counts defined in Section 4 and counted in Section 10.5. `B` must match parameters within `±1%`, but is exempt from the operations rule because it is context only and is never gated (Amendment 2). `B`'s operation count is still reported.
  - Data: identical training, calibration-validation and test instances, in identical order, for every arm at a given seed.
  - Training steps: identical fixed number for every arm (`20,000`; Section 10.6). No arm-specific early stopping.
  - Tuning: identical grid and identical number of distinct tuning trials per arm — exactly `6` for every arm, including `B` — with equal search opportunity (PF-J26 matched-tuning lesson; Section 10.6). Extra manual or unlogged trials are forbidden.
  - Energy: modelled energy per inference is reported for every arm alongside the operation counts. Energy is an outcome, so matching is enforced through parameters, operations, data, training steps and tuning rather than by adjusting energy afterwards. If modelled energy differs materially between arms, the difference and its cause MUST be reported.
- **Matching tolerance reference:** Relative differences are computed against `F`. `B` must meet the parameter tolerance (`±1%`) but is exempt from the operations tolerance; it remains contextual for the superiority gates (Section 10.9).

---

## 3. Benchmark: Procedurally Generated Multi-Hop Relational Composition

- **Instances:** Each instance is a randomly generated directed graph whose nodes are entities and whose edges are labelled by relation types. A **`k`-hop query** names a start entity and an ordered sequence of `k` relations. The correct answer is the entity reached by following that sequence in order. Each query has exactly one correct answer among **`K = 8`** answer options. Sizes and encodings are frozen in Section 10.1.
- **Exact scoring:** A prediction is correct only if the selected answer is exactly the correct entity. Each arm must output one of the `K` answer options. Partial credit, intermediate-hop credit and confidence-weighted credit are not used in the primary score.
- **Splits:**
  - **Training depths:** `k in {2, 3, 4}`, balanced. Calibration and tuning use these depths only.
  - **Held-out scoring depths:** `k in {6, 7, 8}`, balanced, with entity combinations never seen in training or calibration. The primary score pools these depths equally.
  - **Unseen combinations:** No ordered entity sequence traversed by a held-out query may appear as a queried or traversed sequence in any training or calibration instance. After generation, overlap and duplicate instances MUST be checked; any overlap makes the assay invalid unless the pre-frozen generation rule itself rejected the duplicate before any model saw it.
  - All arms receive the same number `N_items = 3,000` of held-out items per seed, shared item for item.
- **Anti-shortcut construction:** Correct answers are balanced across the `K` options; entity labels and the presentation order of edges are randomised; distractors are drawn preferentially from entities reachable at neighbouring depths (Section 10.1) so that the answer cannot be read from input position, label identity or a single local edge. The model receives no ground-truth path, intermediate answer or test label.
- **Test generation firewall:** Test instances are generated **only after** the final freeze of code, architecture, hyperparameters, energy constants and analysis rules, from the preregistered test seeds `20201–20240`. Calibration seeds never generate or expose depths `6–8`.
- **Shortcut baseline:** An answer-frequency predictor, fitted only on training-answer frequencies, must score at chance (`1 / K = 0.125`) on the evaluated data, by the operational test in Section 10.8. Additional diagnostic shortcuts (input position, entity label, start entity, and single-edge features) are reported as firewalled diagnostics.
- **Trainability check:** Every arm (`F`, `S`, `T`, `L`, `B`) must score above chance at training depths `2–4`, by the operational test in Section 10.8.

---

## 4. Definition of a Bit, Energy Boundary & Measurement

### Delivered Information (What Counts as a Bit)

- A bit in PF-J28 is a unit of **delivered answer information**, estimated from exact-answer accuracy. It is not a stored parameter bit, a memory byte or the entropy of the model's output distribution.
- For each arm and each seed, let `e` be the fraction of held-out items at depths `6–8` answered incorrectly. The delivered information per item is:
  - `b = log2(K) − H_b(e) − e · log2(K − 1)`, where `H_b(e) = −e · log2(e) − (1 − e) · log2(1 − e)`, with `0 · log2(0) = 0`.
  - This is the information delivered through a symmetric `K`-option channel with error rate `e`: `b = log2(K)` for perfect answers and `b = 0` at chance (`e = (K − 1) / K = 0.875`).
  - **Chance handling (Amendment 1):** for `e >= 1 − 1/K = 0.875` (at or below chance) the formula is clipped: `b = 0`. `b` is therefore never negative.
- **Bits per run:** `Bits = N_items × b`, with `N_items = 3,000`.
- **Bits per modelled joule (Amendment 1):** `η = Bits / E` per seed per arm, where `E` is the modelled primary inference energy over the same `N_items`. Because `E > 0` and `Bits >= 0`, `η` is always finite and non-negative; a seed with `Bits = 0` has `η = 0`.
- **Energy per bit:** `J/bit = E / Bits` is reported only where `Bits > 0`. Where `Bits = 0` it is reported as undefined (not as infinity), and the seed enters the per-seed efficiency tests through `η = 0`.

### PRIMARY Energy: Modelled from Counted Inference Operations

- **The primary energy is a MODELLED energy (Amendment 1).** It is computed from counted operations and fixed per-operation constants; it is not a measured energy. Every primary efficiency claim, including `R` and `FR2`, MUST be stated as a **modelled joules-per-bit ratio**.
- **Included:** Inference only, from presentation of the frozen model's input encoding through production of the final answer. Count multiply-accumulates (MACs), memory reads and memory writes actually executed, including recurrent steps, encoder and readout operations.
  - `E_primary = c_MAC × n_MAC + c_read × n_read + c_write × n_write`.
  - Constants (Section 10.7): `c_MAC = 4.6 pJ`, `c_read = 5 pJ`, `c_write = 5 pJ` (32-bit floating point, 45 nm figures from Horowitz, ISSCC 2014).
- **Determinism:** For a frozen model and fixed inputs, this estimate is deterministic and reproducible. The constants cancel in a ratio between arms only if the same constant applies to all counted operations or if the arms have the same mix of operation types; otherwise the ratio also depends on the relative constants. Because `F`, `S`, `T` and `L` have identical counted operations (Section 10.5), the primary ratio between them does not depend on the constants. Raw operation counts are therefore reported alongside `E_primary`.
- **Identical modelled energy (Amendment 2 disclosure):** `F`, `S`, `T` and `L` have identical counted operations and therefore identical modelled energy per inference by design. The primary modelled efficiency result `FR2` is therefore accuracy restated: `R` reduces to `ΣBits_C / ΣBits_F`, where `C` is the comparison control, and `E(F) <= 1.05 × E(C)` holds by construction. `FR2` tests delivered information (bits) at matched modelled energy, not an energy saving. PF-J28 makes no claim that organised flow uses less energy. Any genuine energy difference could only appear in the secondary hardware measurement, which is descriptive and never gates.

- **Reason for disclosing rather than changing the counting (Amendment 2):** Changing to counting only the operations actually executed would reopen the frozen Section 10 counting rule and would still give identical counts for `F`, `S` and `L`, because all of them have `2,944` nonzero recurrent weights and the same `U` and readout. It would therefore not make the energy gate informative. Disclosure is the minimal correct fix, and the counting rule of Section 10.5 remains frozen.
- **Sparse operations:** Skipped multiplications by zero do **NOT** count as savings unless the operations are actually executed sparsely by the deployed kernels. Dense execution of sparse matrices is counted as dense. The same counting rule applies to every arm. PF-J28 counts the recurrent product as densely executed (Section 10.5).

### SECONDARY Energy: Measured Hardware Energy

- Measured as CPU package energy via **Intel RAPL** (or the AMD equivalent) on the run machine (Section 10.7).
- **Boundary:** The counter domain is the CPU package. Training, data generation and logging are outside the inference measurement window.
- **Idle subtraction:** Subtract idle energy estimated from idle power measured in the same session, multiplied by the duration of the inference window.
- **Procedure:** Fixed `performance` governor, batch `256`, arms run interleaved, **`5`** repeats per arm. Report the median net energy for each arm, plus every repeat.
- **Repeat variation (Amendment 1):** `(max − min) / median` across the `5` repeats, computed per arm.
- Hardware energy is secondary and descriptive: it does not replace `E_primary` and never enters any gate. Both are reported. Disagreement in direction between primary and secondary energy ratios MUST be reported prominently. **A hardware repeat variation `> 10%`, or unavailable counters, marks ONLY the secondary measurement as `UNRELIABLE` or `NOT MEASURED`; it never changes the primary verdict (Amendment 1).**

### Reported but Not Gated, and Exclusions

- **Training energy:** Reported separately for every arm, including calibration and tuning energy where recorded. It does not count toward any gate.
- **Excluded:** Data generation, logging and cooling.
- **No Landauer argument:** No comparison with the Landauer limit is used as evidence for or against the claim.
- Modelled counted-operation joules and measured hardware joules are always labelled as distinct quantities.

---

## 5. Matched Calibration, Freeze & Statistical Inference

### Calibration (`20101–20110` Only)

- Tune all arms **only** on calibration seeds `20101–20110`, using only depths `2–4`. The tuning objective, candidate grid and tie-breaking rule are frozen in Section 10.6 and applied identically to every arm.
- The actual between-seed standard deviation of each arm, and of the paired `F`-versus-control differences, is estimated **only** from the calibration seeds; no value is assumed. These estimates use training-depth validation data, because held-out depths remain sealed. This limitation MUST be reported.
- Every evaluated configuration is saved to `results/calibration_scores.csv`. `cal_evals_total` and `cal_evals_distinct` are live runtime tallies. `cal_seeds` and `test_seeds` are logged as full explicit integer lists.
- **Final pre-test freeze:** Before generating any test instance, record the hash of the code, the selected hyperparameters, the calibration results, the energy constants and the analysis plan. The power/sensitivity check is recomputed from the calibration standard deviations and reported, but it **cannot change `n = 40` or any threshold** (Amendment 1). If calibration indicates that the planned sample is inadequate, this is reported; any change requires a standalone amendment and Dove re-audit before the test seeds are touched.

### Statistical Plan (`n = 40` Paired Seeds `20201–20240`)

- **Sample size and power:** `10` calibration seeds and `40` confirmatory test seeds. `n = 40` gives approximately **`90%`** power for a paired standardised effect of **`d_z = 0.55`** at one-sided **`α = 0.025`**. No optional stopping and no addition of seeds after looking at results.
- **Unit of inference:** The seed. Individual items within a seed are not treated as independent replicates. Arms are paired by seed and evaluated on identical items.
- **Primary statistics:**
  - Accuracy `A(X)` for arm `X` is the mean across the `40` seeds of that arm's exact accuracy at depths `6–8`.
  - **Accuracy difference:** `Delta = A(F) − max(A(S), A(T))`.
  - **Modelled energy per bit** `Q(X)` for arm `X` is the pooled ratio `ΣE / ΣBits` across the `40` test seeds, provided the pooled `Bits` is positive.
  - **Modelled energy ratio:** `R = Q(F) / min(Q(S), Q(T))`.
  - **Zero pooled bits (Amendment 2):**
    - If the pooled `Bits` of `F` over the `40` test seeds is `0`, `R` is reported as undefined and `FR2` fails. The verdict is **`FALSIFIED`**, with the kill switch, provided `FR0` passes and the floor rule did not trigger (Section 6).
    - If `F`'s pooled `Bits` is positive and a control `X` (`S`, `T` or `L`) has pooled `Bits` of `0`, the ratio for that comparison, `R(F, X)`, is **`0`** (`F` better). The control's own `Q(X)` is not a finite number and is treated as infinite only when selecting the better control.
    - The headline `R = Q(F) / min(Q(S), Q(T))` is still taken against the better of `S` and `T`. If exactly one of `S` and `T` has pooled `Bits` of `0`, the other is the better control and `R` is computed against it. If both have pooled `Bits` of `0` while `F`'s is positive, `R = 0` is recorded with a note. The same rules apply to `FR3` and to the `B` comparison.
    - These rules apply within every bootstrap resample and every leave-one-seed-out subset. If a single bootstrap resample has `F`'s resampled `Bits = 0` although `F`'s pooled `Bits` over all `40` seeds is positive, that resample is ordered as the worst possible value of `R` (larger than any finite ratio) when computing the percentile interval, and the number of such resamples is reported. No resample is discarded.
  - The better control is reselected within every bootstrap resample and every leave-one-seed-out subset.
  - **Reduction of `R` (Amendment 2 disclosure):** because `F`, `S`, `T` and `L` have identical counted operations and therefore identical modelled energy per inference by design, `ΣE_F = ΣE_C` and `R = ΣBits_C / ΣBits_F`, where `C` is the better control. `FR2` is therefore accuracy restated: it tests delivered information (bits) at matched modelled energy, not an energy saving, and `E(F) <= 1.05 × E(C)` holds by construction. PF-J28 makes no claim that organised flow uses less energy. Any genuine energy difference could only appear in the secondary hardware measurement, which is descriptive and never gates. Per-seed `η` likewise differs between these arms only through `Bits`.
  - **Decomposition (Amendment 1):** `R = (ΣE_F / ΣE_C) × (ΣBits_C / ΣBits_F)`, where `C` is the control attaining `min(Q(S), Q(T))`. The report MUST state the modelled energy ratio `ΣE_F / ΣE_C` and the bits ratio `ΣBits_F / ΣBits_C`, and so how much of `R` comes from bits versus energy. Modelled `E` per item and `Bits` are reported separately for every arm. If both `S` and `T` have pooled `Bits = 0` and `F`'s is positive, the decomposition records the energy ratio as `1` and the bits contribution as `ΣBits_C / ΣBits_F = 0`, giving `R = 0`; `ΣBits_F / ΣBits_C` is reported as not finite. If `F`'s pooled `Bits = 0`, no decomposition is computed.
- **Confidence intervals:** `95%` paired bootstrap confidence intervals from **`10,000`** paired resamples of whole seeds with replacement, keeping all arms together, percentile method, using the bootstrap stream declared in Section 1. Both ends of the two-sided interval are used, so the same interval can support a pass or a falsification.
- **Hypothesis tests:** One-sided paired Wilcoxon signed-rank test per gate. For accuracy, compare `A(F, s)` with each of `A(S, s)` and `A(T, s)` (alternative: `F` higher). For efficiency, compare per-seed `η(F, s)` with each of `η(S, s)` and `η(T, s)` (alternative: `F` higher); `η` is used rather than joules per bit so that seeds with `Bits <= 0` enter as `η = 0` without infinities (Amendment 1). Each primary gate's p-value is the larger of its two control-specific p-values, so the gate requires evidence against both controls.
  - **Zero differences and ties (Amendment 1):** zero differences are handled by the Pratt method (zeros ranked with the non-zero absolute differences, then dropped from the signed-rank sums); tied absolute differences receive average ranks. The exact p-value is used if there are no ties and no zero differences; otherwise the normal approximation with continuity correction is used.
- **Multiplicity:** Holm correction across the primary gates `FR1` and `FR2`, at family-wise one-sided `α = 0.025`. The named secondary gate `FR3` is evaluated as a separate Holm-corrected secondary family across its own accuracy and efficiency tests.
- **Leave-one-seed-out (LOSO) stability:** Recompute every gate on all `40` subsets omitting one seed. A primary gate is stable only if it passes on every subset. **Joint LOSO (Amendment 1):** the primary is jointly stable only if, for every omitted seed, `FR1` and `FR2` both still pass on the remaining `39` seeds. Log all flips in `results/summary.json`.
- **All seeds reported:** Report every calibration and test seed for every arm, including failed, divergent or non-finite runs. No seed may be dropped or replaced.

---

## 6. Assay Validity (`FR0`), ONE Primary Claim (`FR1` + `FR2`), Secondary Gate & Permanent Kill-Switch

### Step 1: Assay Validity Gate `FR0` (Evaluated FIRST; `AC0`-Style)

- **`FR0` PASSES ONLY IF:**
  1. Every arm (`F`, `S`, `T`, `L`, `B`) scores above chance at training depths `2–4`, by the operational test in Section 10.8.
  2. The answer-frequency shortcut baseline scores at chance, by the operational test in Section 10.8.
  3. Matching is satisfied: parameters within `±1%` for every arm, including `B`; operations per inference within `±5%` for `F`, `S`, `T` and `L` only (`B` is exempt from the operations rule because it is context only and is never gated); identical data and training steps; and identical tuning-trial counts (exactly `6` per arm).
  4. Split integrity and numerical checks hold: no train/test overlap, no generation or inspection of test instances before the final freeze, all reserved seeds completed, and no unexplained non-finite values.
- **If `FR0` FAILS:** PF-J28 is recorded as **`ASSAY INVALID / INCONCLUSIVE`** (`kill_switch_executed: false`, `gates_passed: null`; remaining results are saved strictly as un-verdicted diagnostic telemetry). **No claim (pass or fail) may be made.** No retuning may occur without a new standalone protocol on fresh disjoint seeds.

### Step 2: ONE Pre-Registered Primary Claim (Evaluated ONLY IF `FR0` PASSES)

- **`FR1` (Accuracy gate):** `Delta = A(F) − max(A(S), A(T)) >= +0.05` absolute at held-out depths `6–8`, **AND** the lower bound of the `95%` paired bootstrap confidence interval for `Delta` is **`> 0`**, **AND** the Holm-adjusted one-sided paired Wilcoxon test is significant, **AND** LOSO stability holds.
- **`FR2` (Efficiency gate, modelled):** `Q(F) <= 0.80 × min(Q(S), Q(T))` (at least a `20%` reduction in modelled primary joules per bit), **AND** the upper bound of the `95%` confidence interval for `R` is **`< 1`**, **AND** the Holm-adjusted one-sided paired Wilcoxon test on `η` is significant, **AND** LOSO stability holds, **AND** (Amendment 1) the modelled energy condition `E(F) <= 1.05 × E(C)` holds, where `E` is total modelled inference energy over the `40` test seeds and `C` is the control attaining `min(Q(S), Q(T))`, so that an efficiency win is not bought with more energy. Because `Bits` depends on accuracy, `FR2` can be driven by `FR1`; the separate reports of modelled `E` per item and `Bits`, and the decomposition of `R` (Section 5), make this visible.
  - **`FR2` disclosure (Amendment 2):** `F`, `S`, `T` and `L` have identical counted operations and therefore identical modelled energy per inference by design, so `FR2` is accuracy restated: `R` reduces to `ΣBits_C / ΣBits_F`, and `E(F) <= 1.05 × E(C)` holds by construction. `FR2` tests delivered information (bits) at matched modelled energy, not an energy saving; the `20%` reduction at `R <= 0.80` is a reduction in modelled joules per bit arising entirely from delivering more bits (equivalently, `ΣBits_F >= 1.25 × ΣBits_C`). PF-J28 makes no claim that organised flow uses less energy. Any genuine energy difference could only appear in the secondary hardware measurement, which is descriptive and never gates.
  - **`FR2` with zero bits (Amendment 2):** if `F`'s pooled `Bits` over the `40` test seeds is `0`, `R` is undefined and `FR2` fails; the verdict is `FALSIFIED`, with the kill switch, if `FR0` passes and the floor rule did not trigger. If a control's pooled `Bits` is `0` and `F`'s is positive, `R` for that comparison is `0` (`F` better), as specified in Section 5.
- **PRIMARY PASS** requires `FR0`, **`FR1` AND `FR2` jointly**, on the same `40` test seeds, with Holm across the two primary tests, and joint LOSO stability (Amendment 1).
- **`FR3` (Named secondary gate — `F` vs `L`):** Report separately whether `F` beats the local-connectivity control `L` on the same accuracy and efficiency criteria: `A(F) − A(L) >= +0.05` with paired bootstrap lower bound `> 0`, and `Q(F) <= 0.80 × Q(L)` with ratio upper bound `< 1`, plus the secondary Holm-adjusted Wilcoxon tests (efficiency on `η`) and LOSO results. The `FR3` efficiency comparison is likewise a comparison of delivered information at identical modelled energy (Amendment 2). `FR3` does not enter the primary conjunction. If the primary passes and `FR3` fails, the finding MUST be reported as not separated from a locality or sparsity advantage. `FR3` can never rescue a failed primary.
- **`B` comparison:** Report `F` versus `B` accuracy, modelled `E` per item, `Bits` and modelled energy per bit as context only.

### Falsification, Inconclusive Outcomes & Precedence

Evaluate the following in order: invalid assay → floor/ceiling → falsified → primary pass → middle-zone inconclusive. The first matching rule determines the verdict.

1. **`ASSAY INVALID / INCONCLUSIVE`:** `FR0` fails. No kill switch.
2. **`INCONCLUSIVE — RANGE`:**
   - **Floor:** held-out accuracy of every one of `F`, `S` and `T` is `< 0.20`.
   - **Ceiling:** held-out accuracy of every one of `F`, `S` and `T` is `> 0.95`.
   - **Scope (Amendment 2):** the floor rule triggers **only** when all three primary arms `F`, `S` and `T` are below `0.20`, and the ceiling rule triggers **only** when all three are above `0.95`. If only one or two of these arms are past a cut-off, neither rule triggers and the run proceeds to the normal verdict rules (steps 3–5). `L` and `B` do not enter the floor or ceiling rules.
   - This step preserves the invalid and inconclusive distinctions: a floor or ceiling is not treated as falsification.
   - Hardware measurement instability is **not** part of this step (Amendment 1): a repeat variation `> 10%` or unavailable counters marks only the secondary hardware measurement as `UNRELIABLE` or `NOT MEASURED` and never changes the primary verdict.
3. **`FALSIFIED`:** Validity passes **AND** (the upper bound of the `95%` confidence interval for `Delta` is **`< +0.02`** **OR** the lower bound of the `95%` confidence interval for `R` is **`>= 0.95`** **OR** `F`'s pooled `Bits` over the `40` test seeds is **`0`**, in which case `R` is undefined and `FR2` fails (Amendment 2)). Any of these conditions means that organised flow gives no meaningful advantage on that required dimension. The kill switch runs. If the floor rule in step 2 has triggered, step 2 takes precedence and the verdict is inconclusive, even when `F`'s pooled `Bits` is `0`. If `FR0` fails, step 1 takes precedence.
4. **`PRIMARY PASS`:** `FR1` and `FR2` both pass, jointly, with joint LOSO stability.
5. **`INCONCLUSIVE` (middle zone, Amendment 1):** Validity passes, but the result is neither `PRIMARY PASS` nor `FALSIFIED`. This includes: a `Delta` point estimate in `[+0.02, +0.05)`; `R` in `(0.80, 0.95)`; confidence intervals that straddle the pass and falsification boundaries; `FR1` passing while `FR2` fails, or the reverse; a Holm-adjusted test or LOSO check failing while the point estimates meet a threshold; or `FR2` failing only on the energy condition `E(F) <= 1.05 × E(C)` (which holds by construction under the frozen counting, Section 4). There is no follow-up rescue on the same seeds and no retuning; any later test needs a new protocol with fresh seeds.

### Permanent Kill-Switch / No-Retune Closeout Rule

- **If FALSIFIED:** PF-J28's primary is **`PRIMARY FAILED / FALSIFIED`** and permanently closed for this tested organised-flow family (`kill_switch_executed: true`), with **NO retuning** of architecture, task, depths, metric, controls or thresholds.
- **Inconclusive outcomes** do not permit an automatic rerun. Any further test requires a new standalone protocol, fresh disjoint seeds, a Dove audit and Jessica's explicit yes.
- **No post-failure rescue:** Since PF-J20, no change after a failed result to the task, depth, metric, thresholds, arms or seeds can alter the verdict. Any surviving gate is reported strictly as a narrowed post-failure observation — NEVER as a primary pass. Firewalled diagnostics CANNOT rescue a failed primary or an invalid assay.

---

## 7. Firewalled Diagnostics Only (`D1–D5` — CANNOT Rescue Failed Primary or Invalid Assay)

- **`D1` (Per-depth breakdown):** Exact accuracy, delivered bits and modelled energy for every depth and every arm.
- **`D2` (Additional shortcut diagnostics):** Position-only, label-only, start-entity and single-edge predictors, fitted without test labels.
- **`D3` (Descriptive flow telemetry):** Directionality, locality, effective depth and activation statistics for every arm.
- **`D4` (Calibration & budget records):** Calibration grid-edge flags, full `results/calibration_scores.csv`, live tuning tallies, parameter counts, operation counts and training energy.
- **`D5` (Hardware energy detail):** All hardware repeats, idle measurements, governor and clock settings, repeat variation, the secondary status (`RELIABLE`, `UNRELIABLE` or `NOT MEASURED`) and primary-versus-secondary energy agreement.

---

## 8. Confounds, Leakage, Cherry-Picking Risks & Alternative Explanations

| Risk | Control |
|---|---|
| **Unmatched parameters or compute** | Check parameters within `±1%` for every arm, including `B`, and operations per inference within `±5%` for `F`, `S`, `T` and `L` only, before the test; failure makes the assay invalid. `B` is exempt from the operations rule because it is context only and is never gated; its operation count is reported (Sections 10.5 and 10.9). `T` runs the same number of steps as `F`. |
| **Unmatched tuning** | Identical grid and identical number of tuning trials (exactly `6`) and equal search opportunity for every arm, including `B`; all trials logged. |
| **Shuffle breaking trainability** | `S` preserves per-unit degree and sparsity. `FR0` requires every arm to learn the training depths; if `S` or another arm cannot train, the assay is invalid rather than a win for `F`. |
| **Static control inheriting `F`'s training** | `T` is independently initialised and trained from scratch, so it cannot inherit weights fitted under `F`'s dynamics. |
| **Early stopping on test data** | Fixed identical training steps; final checkpoints only. No early stopping based on any test data. |
| **Peeking at held-out depths** | Depths `6–8` are generated only after the final freeze. Calibration and tuning use depths `2–4` only. |
| **Data leakage** | Held-out entity combinations are unseen; duplicate and overlap checks are mandatory. Models receive no labels or ground-truth paths at inference. |
| **Metric switching** | Exact accuracy, the bit formula, energy boundaries and aggregation rules are frozen. No alternative metric can replace them. |
| **Efficiency driven by accuracy** | `FR2` also requires `E(F) <= 1.05 × E(C)`, which holds by construction because `F`, `S`, `T` and `L` have identical modelled energy; `FR2` is accuracy restated as delivered information (Amendment 2 disclosure, Section 4). Modelled `E` and `Bits` are reported separately and `R` is decomposed into energy and bits ratios. |
| **Post-hoc seed picking** | All seeds are declared in advance; every seed is reported; LOSO tests whether any single seed drives the result. |
| **Fake zero-skip savings** | Count energy savings from sparsity only when execution is actually sparse. |
| **Task gaming by shortcuts** | Balanced answers, randomised labels and edge order, the answer-frequency validity check and additional shortcut diagnostics. |
| **Weakened controls** | `B`, a standard matched-parameter reference model, provides context; `L` tests locality and sparsity separately. |

- **Pre-specified alternative explanations:**
  1. **Sparsity or locality bias:** An advantage may come from sparse or local connections generally. `F` versus `L` (`FR3`) tests this.
  2. **Regularisation:** Organised structure may act as a regulariser that improves generalisation without any specific contribution of flow. Report training-depth versus held-out gaps for every arm, and interpret a pass as unable to exclude regularisation unless the difference is absent from the matched controls.
  3. **Effective depth:** Organised flow may give `F` greater effective depth than the controls. `T` uses the same number of steps, and `D3` reports effective-depth diagnostics; any residual difference MUST be disclosed.
- A pass does not eliminate every alternative explanation. The report must state which alternatives remain open.

---

## 9. Order of Execution, Seed-`20101` Invariants & Protocol Deviation Rule (R2)

1. The standalone protocol was pushed at `2498b2b`, and Amendment 1, which freezes Section 10, was pushed at `2e0f7e6`. Amendment 2 (this document) awaits Dove's read-only pre-code re-audit and Jessica's approval. Pushing Amendment 2 requires Jessica's explicit yes.
2. **Hard governance gate:** Do **NOT** write code or touch any calibration/test seed (`20101–20110` / `20201–20240`) until **BOTH** (a) Dove's formal pre-code **GO** has been received AND (b) Jessica gives her explicit **yes** after Dove's GO.
3. Implement `src/pf_j28.py` + `src/analyze.py`, verify seed-`20101` structural invariants before calibration (parameter matching for every arm and operation matching for `F`, `S`, `T` and `L`, with `B` exempt from operation matching, degree and sparsity preservation in `S`, frozen dynamics and equal step count in `T`, absence of organised flow in `L`, `L` nonzero count equal to `F`, unique answers, balanced answer distribution, live distinct calibration counts, delivered bits equal to zero at or below chance, zero NaN/Inf, disjoint RNG streams), then run calibration (`20101–20110`) only. Performing a structural check does not authorise generating held-out test data.
4. Record the final pre-test freeze. Only then generate test instances and run the **single** confirmatory sweep (`20201–20240`) once, followed by the interleaved hardware energy measurements. Report results to Jessica first (no push or publication until her explicit yes).
5. **Protocol deviation rule (R2):** Any deviation from this frozen `PROTOCOL.md` during governance, implementation, calibration, execution, or analysis MUST be logged explicitly in `results/run_info.json` (`"deviations"`) and `README.md` with its exact scope and reason, reported prominently alongside the results, and **can NEVER turn a failed primary or invalid assay into a pass**. If a blocking bug requires changing any frozen equation, arm, benchmark, seed, or gate, execution MUST halt for a standalone pre-run protocol amendment and Dove re-audit.

---

## 10. Frozen Specifications (Amendment 1)

All values in this section are **frozen pre-registered design choices**, not data. They replace every item that the original Section 10 listed as open. Amendment 2 changes only the scope of the operations rule for `B` (Sections 10.3, 10.5 and 10.9) and adds clarifications on operations, energy and the floor and ceiling scope (Sections 10.7 and 10.8); all other values remain as frozen. **Any change to any value in this section requires a further audited amendment before code is written.** Only hyperparameter selection and between-seed standard deviations come from calibration seeds `20101–20110`, and they are frozen before test generation. The power/sensitivity check is recomputed from the calibration standard deviations and reported, but it cannot change `n = 40` or any threshold.

### 10.1 Task

- **Graph:** per instance, a random graph of `16` entities and `4` functional relation types. Each relation maps every entity to exactly one entity (the image of each entity under each relation is drawn uniformly from the `16` entities).
- **Input encoding (`1,072` dims):**
  - the graph as a `4 × 16 × 16` one-hot table (`1,024` dims);
  - the start entity as a one-hot vector (`16`);
  - the relation sequence of up to `8` steps as `8 × 4` one-hot with zero padding (`32`).
  - `1,024 + 16 + 32 = 1,072`.
- **Answer:** one of `K = 8` candidate entities, shown through an `8`-slot candidate mask over entities: the correct entity plus `7` distractors. Distractors are drawn preferentially from entities reachable from the start in exactly `k − 1` or exactly `k + 1` steps (for `k = 2`, depth `0` is the start entity); if fewer than `7` such entities exist, the remainder are drawn uniformly from the remaining entities. The correct slot position is uniformly random. Chance is `1 / K = 0.125`.
- **Depths:** training depths `2–4`, balanced; held-out depths `6–8`, balanced.
- **Items per seed:**
  - `50,000` training items: `16,667` at depth `2`, `16,667` at depth `3`, `16,666` at depth `4` (`50,000` is not divisible by `3`);
  - `2,000` training-depth validation items: `667`, `667`, `666` at depths `2`, `3`, `4`;
  - `3,000` held-out test items: `1,000` per depth `6`, `7`, `8`.
- **Held-out generation:** held-out test items are generated only after the final freeze, from test seeds `20201–20240` (`tag = 20`).
- **Entity-combination novelty:** held-out items use relation sequences of length `6–8`, which are never present in training by construction because the depth itself guarantees this, and fresh random graphs. The overlap and duplicate checks of Section 3 still apply.

### 10.2 Arm `F` (Organised Flow)

- Leaky rate RNN with `N = 256` units in `8` ordered modules of `32` units.
- **Recurrent mask `W`:** sparse and directed. Within-module density `0.25`; forward module `m → m+1` density `0.125`; no backward edges (no connection from module `m` to any module `m' < m`, and no connection that skips forward). Within-module connections include self-connections, so each module has `32 × 32 × 0.25 = 256` nonzero within-module connections, and each of the `7` forward module pairs has `32 × 32 × 0.125 = 128`. Nonzero positions are chosen uniformly without replacement within each allowed block, using `tag = 2`.
- **Dynamics:** `x_{t+1} = (1 − α) x_t + α · tanh(W x_t + U u + b)`, with `α = 0.5`, `x_0 = 0`, `8` steps, and `u` the constant `1,072`-dimensional input at every step.
- **Readout:** linear readout from `x_8` to `16` entity logits, with bias, masked to the `8` candidates; the prediction is the candidate with the largest logit.
- The sparsity mask is fixed; nonzero weights are trained.
- **Initialisation:** each nonzero input or recurrent weight is drawn from `Normal(0, 1 / fan_in)`, where `fan_in` is the number of nonzero inputs to the receiving unit (`1,072` for `U`); recurrent and readout biases are `0`; readout weights are drawn from `Normal(0, 1 / 256)`. The same rule is used for every arm, from that arm's own initialisation stream.

### 10.3 Controls

- **`S` (shuffled):** same as `F`, but the mask is rewired by degree-preserving random rewiring that preserves each unit's in-degree and out-degree and the total nonzero count. Rewiring uses directed edge swaps (`a → b`, `c → d` replaced by `a → d`, `c → b`), rejecting any swap that would create a duplicate edge, for `10 × 2,944 = 29,440` successful swaps, using `tag = 3`. The mask is fixed before training. `S` is independently initialised (`tag = 9`) and trained from scratch.
- **`T` (static):** same parameter shapes and mask as `F`, with the recurrence frozen to the first state: `x_1 = (1 − α) x_0 + α · tanh(W x_0 + U u + b)`, and `x_{t+1} = (1 − α) x_t + α · tanh(W x_1 + U u + b)` for `t >= 1`. It runs the same `8` steps with the same operation count, and `W x_1` is recomputed at every step `t >= 1` so that the executed count matches `F`. **`T` is independently initialised (`tag = 10`) and trained from scratch**; it does not inherit `F`'s initial or trained parameters.
- **`L` (local, no organised flow):** same `N` and same total number of nonzero recurrent connections as `F` (`2,944`). Units `0..255` lie on a ring. Base mask: each unit is connected to its `5` nearest neighbours in each direction (`2,560` directed connections). Adjustment to the same nonzero count: add the symmetric distance-`6` chords `{i, i+6 mod 256}` for `i = 0..191` (`192` undirected chords, `384` directed connections). Total `2,560 + 384 = 2,944`. There is no module ordering. `L` is independently initialised (`tag = 11`) and trained from scratch. (`tag = 4` is reserved for this construction but the construction is deterministic.)
- **`B` (context only):** two-hidden-layer MLP on the same `1,072`-dimensional input, ReLU activations, output `16` entity logits with bias, masked to the `8` candidates. Hidden width `216`, chosen so that total trainable parameters match `F` within `±1%` (Section 10.4). `B` is context only and is not gated; it must match `F`'s parameters within `±1%` and is exempt from the operations-per-inference rule (Section 10.9).

### 10.4 Parameter Counts

| Component of `F` | Count |
|---|---|
| `U` (input weights, `256 × 1,072`) | `274,432` |
| Nonzero `W` (`8 × 256` within-module `+ 7 × 128` forward `= 2,048 + 896`) | `2,944` |
| `b` (recurrent bias) | `256` |
| Readout weights (`16 × 256`) | `4,096` |
| Readout bias | `16` |
| **Total `F`** | **`281,744`** |

- `S`, `T` and `L` match this count by construction: same `U`, `b` and readout, and `2,944` nonzero recurrent weights each (`L` adjusted as in Section 10.3). All stored parameters are counted, including those whose recurrence input is frozen in `T`. Fixed masks are structural and are not counted as parameters.
- **`B` width by hand:** with biases on every layer, `P(h) = (1,072 h + h) + (h² + h) + (16 h + 16) = h² + 1,090 h + 16`.
  - `h = 215`: `46,225 + 234,350 + 16 = 280,591`, which is `1,153` below `F` (`−0.409%`).
  - `h = 216`: `46,656 + 235,440 + 16 = 282,112`, which is `368` above `F` (`+0.131%`).
  - `h = 216` is the closest and is within `±1%`.

### 10.5 Counted Operations per Inference

Counting convention: one inference is one item; a MAC is one multiply-accumulate; the recurrent product is executed densely, so it is counted as dense (`256 × 256 = 65,536` MACs per step) under the sparse-operation rule of Section 4; `U u` is recomputed at every step.

| Arm | Counted MACs per inference | Relative to `F` |
|---|---|---|
| `F` | `8 × (65,536 + 274,432) + 16 × 256 = 8 × 339,968 + 4,096 = 2,723,840` | — |
| `S` | same as `F`: `2,723,840` | `0%` |
| `T` | same as `F`: `2,723,840` | `0%` |
| `L` | same as `F`: `2,723,840` | `0%` |
| `B` | `1,072 × 216 + 216 × 216 + 216 × 16 = 231,552 + 46,656 + 3,456 = 281,664` | `−89.7%` (reported; exempt from the `±5%` rule) |

- If the recurrent product were instead executed sparsely over the `2,944` nonzero connections, `F`, `S`, `T` and `L` would each count `8 × (2,944 + 274,432) + 4,096 = 2,223,104` MACs, still matched to each other, and `B` would be `−87.3%`. The execution mode of the recurrent product must be the same in `F`, `S`, `T` and `L`.
- The `±5%` operations-per-inference tolerance applies only to `F`, `S`, `T` and `L` (Amendment 2). `B`'s counted operations are reported as context and do not affect `FR0`.
- Elementwise operations (bias additions, the leak combination, `tanh`, ReLU) are not MACs; their counts are reported in `D4` and are identical across `F`, `S`, `T` and `L`.

### 10.6 Training and Tuning (Identical for All Arms)

- Adam, batch `128`, `20,000` steps, cross-entropy over the `8` candidates. Adam constants `β1 = 0.9`, `β2 = 0.999`, `ε = 1e-8`.
- **Tuning grid:** learning rate `{1e-3, 3e-3, 1e-2}` × weight decay `{0, 1e-4}` = exactly `6` trials per arm, with the same grid and the same trial count for every arm, including `B`.
- **Tuning objective:** mean validation accuracy at training depths `2–4` over calibration seeds `20101–20110` only.
- **Ties:** lower learning rate, then lower weight decay.
- No early stopping on any data; final checkpoints only. No held-out data is used for tuning or stopping.

### 10.7 Energy Constants and Hardware Procedure

- **Primary modelled constants** (Horowitz, "Computing's Energy Problem (and what we can do about it)", ISSCC 2014, Figure 1.1.9, "Rough energy costs for various operations in 45nm 0.9V"):
  - 32-bit floating-point multiply: `3.7 pJ`;
  - 32-bit floating-point add: `0.9 pJ`;
  - `c_MAC = 3.7 + 0.9 = 4.6 pJ`;
  - 8 KB cache, labelled "(64bit)" in that figure: `10 pJ`. The 32-bit 8 KB SRAM read is taken as half of that, `c_read = 5 pJ`, consistent with the 32-bit SRAM figure of `5 pJ` attributed to Horowitz in Han, Pool, Tran and Dally, "Learning both Weights and Connections for Efficient Neural Networks" (NeurIPS 2015);
  - `c_write = c_read = 5 pJ`. **This is an assumption**; the source does not give a separate write energy.
- **Memory counting convention:** each counted MAC is charged two 32-bit reads and one 32-bit write. Elementwise operations are not charged memory or arithmetic energy in the primary model; their counts are reported.
- Because `F`, `S`, `T` and `L` have identical counted operations, their modelled energy per inference is identical and the primary modelled ratio between them does not depend on these constants (Section 4 disclosure).
- **Secondary hardware:** CPU package energy via Intel RAPL (or the AMD equivalent) on the run machine; fixed `performance` governor; batch `256`; arms interleaved (order from `tag = 22`); `5` repeats; idle subtracted from the same session. Repeat variation `= (max − min) / median` across the `5` repeats, per arm.
- **Secondary failure:** if any arm's repeat variation is `> 10%`, the secondary measurement is `UNRELIABLE`; if the counters are unavailable, it is `NOT MEASURED`. Either way, only the secondary measurement is affected; the primary verdict is unchanged.

### 10.8 Chance, Floor and Ceiling

- Chance `= 1 / K = 0.125`.
- **"Above chance" (FR0), per arm:** pooled validation accuracy at depths `2–4` over the `40` test seeds `>= 0.175`, **AND** one-sided exact binomial `p < 0.001` against `0.125`, **AND** at least `36` of `40` seeds individually above `0.125`.
- **"At chance" (answer-frequency shortcut baseline):** pooled held-out accuracy within `[0.105, 0.145]` **AND** two-sided binomial `p > 0.01` against `0.125`.
- **Floor:** held-out accuracy of every one of `F`, `S` and `T` `< 0.20` → `INCONCLUSIVE` (floor).
- **Ceiling:** held-out accuracy of every one of `F`, `S` and `T` `> 0.95` → `INCONCLUSIVE` (ceiling).
- **Scope of floor and ceiling (Amendment 2):** each rule triggers **only** when all three primary arms `F`, `S` and `T` are past its cut-off. If only one or two are past a cut-off, the run proceeds to the normal verdict rules in Section 6.

### 10.9 Matching Scope for the Context Arm `B` (Amendment 2)

- `B` matches `F` in parameters (`+0.131%`) and must remain within `±1%`. Its counted operations per inference are reported as context (`281,664` versus `2,723,840`, about `−89.7%`; about `−87.3%` if the recurrent product were counted sparsely).
- The `±5%` operations-per-inference rule in Section 2 and `FR0` condition 3 applies **only** to `F`, `S`, `T` and `L`. `B` is exempt from that rule because it is context only and is never gated. Comparisons between `F` and `B` in operations or modelled energy must be reported with this difference stated.

### 10.10 Calibration-Derived Quantities

- **Must come from calibration seeds `20101–20110` only, and be frozen before test generation:**
  - Selected hyperparameters.
  - Between-seed standard deviations and the resulting power/sensitivity check for the planned `40` test seeds. This check is reported and cannot change `n = 40` or any threshold.
  - Any other data-dependent quantity expressly identified as calibration-derived.

---

## 11. Not Claimed

Proof of Patterned Flow; evidence about the brain as a natural engine; biological tissue or consciousness; reopening of PF-J14 through PF-J27; equivalence between counted-operation energy estimates and measured hardware energy; proximity to the Landauer limit; or generalisation beyond the tested nonbiological system, hardware and synthetic multi-hop relational composition task.

Also not claimed (Amendment 2): that organised flow uses less energy than the shuffled, static or local controls. `F`, `S`, `T` and `L` have identical counted operations and therefore identical modelled energy per inference by design, so `FR2` is accuracy restated: `R` reduces to `ΣBits_C / ΣBits_F`, and `E(F) <= 1.05 × E(C)` holds by construction. `FR2` tests delivered information (bits) at matched modelled energy, not an energy saving. Any genuine energy difference could only appear in the secondary hardware measurement, which is descriptive and never gates.
