# PF-J28 Protocol: Organised Flow vs Shuffled, Static & Local Controls on Held-Out Multi-Hop Reasoning in a Nonbiological System (Joules per Bit)

**Status:** Protocol only — pre-code freeze for Dove audit; no code, no seeds generated, no run.

**Governance:** **Pending Jessica explicit protocol push yes → Dove read-only pre-code audit GO → Jessica explicit implement/run yes.** Zero code written, zero calibration or test seeds touched (`20101–20110` / `20201–20240`).

**Motivation, Tested Claim & Hard Non-Reopening Firewall:**
- **Motivation only (NOT tested):** The proposal that the brain is a natural engine whose organised flow enables complex reasoning motivates this study. PF-J28 is a nonbiological simulation and does **NOT** test that proposal. Patterned Flow is treated as a testable hypothesis, not as an established fact. This protocol follows the theoretical and review paper *Patterned Flow in the Brain* (DOI `10.5281/zenodo.25818760`), which references the PF-J27 closeout (Paper 16, DOI `10.5281/zenodo.25814069`).
- **Tested claim:** In a nonbiological system, organised flow delivers more correct reasoning bits per joule than the same system with its flow shuffled or frozen, at matched resources. PF-J28 additionally requires an accuracy advantage on held-out reasoning, so an energy saving obtained by losing accuracy cannot pass.
- **Scope of a pass:** A pass supports only the translation to the tested nonbiological system and task. It provides no evidence that establishes the proposal about the brain and is **NOT** proof of Patterned Flow.
- **Strictly does NOT reopen closed studies:** PF-J14 through PF-J27 remain closed. PF-J28 does not pool with, rescore, retune or reinterpret any earlier study. Its organised-flow architecture must be specified as a new construction before code (Section 10); it may not be used to relabel or rescue a closed result.
- **PF-J26 matched-tuning lesson:** Every arm receives the identical number of tuning trials, with no geometry asymmetry favouring organised flow.
- **Unspecified values:** No numerical value beyond those approved for PF-J28 is assumed here. Any value not yet specified is listed in Section 10 and MUST be fixed before the step named there. Values that must come from calibration come **only** from calibration seeds `20101–20110`.

---

## 1. Injective RNG Firewall & Reserved Seed Ranges

- **Injective per-seed RNG firewall (`STREAM_BASE = 2210000`):**
  - Calibration + structural-check seeds: `20101..20110` (`10` seeds; seed `20101` used for pre-calibration structural invariant verification).
  - Paired confirmatory test seeds: `20201..20240` (`n = 40` seeds).
  - Every stream uses `np.random.default_rng(2210000 + seed * 100 + tag)`, with `1 <= tag <= 99`:
    - `tag = 1`: `F` initial parameters and shared initialisation draws.
    - `tag = 2`: `F` organised-flow construction.
    - `tag = 3`: `S` degree- and sparsity-preserving rewiring.
    - `tag = 4`: `L` local-connectivity construction.
    - `tag = 5`: `B` reference-model initialisation.
    - `tag = 6`: training data and training order.
    - `tag = 7`: calibration validation data at depths `2–4`.
    - `tag = 8`: training-depth validity data for confirmatory seeds.
    - `tag = 20`: held-out test data at depths `6–8` (confirmatory test seeds only, after the final freeze).
    - `tag = 21`: paired bootstrap resampling.
    - `tag = 22`: hardware-measurement interleaving order.
    - `T` uses the same parameters as `F` and has no separate initialisation stream.
    - All other tags from `1` to `99` are reserved as unused; assigning one requires a pre-run amendment.
  - This reserves the envelope **`4,220,101 .. 4,234,099`**, strictly above PF-J27's `4,020,101 .. 4,034,024`. Distinct `(seed, tag)` pairs give distinct RNG IDs because every tag is less than `100`.
  - These ranges are declarations only. No seed, generator or random draw is created by this protocol.
  - Shared data and shared inputs are drawn once per seed and given identically to every arm. Arm execution order cannot change any other arm's stream.

---

## 2. Five Arms, Matching & Matched-Tuning Accounting

| Arm | Role | Definition |
|---|---|---|
| **`F`** | **PRIMARY — organised flow** | Nonbiological system whose directed connections and state dynamics are organised to route information through successive relational steps. |
| **`S`** | **PRIMARY control — shuffled** | The same system as `F`, with its connections randomly rewired while preserving each unit's in-degree and out-degree, the weight distribution and the sparsity of `F`. |
| **`T`** | **PRIMARY control — static** | The same parameters as `F`, with flow dynamics frozen, run for the same number of steps so compute stays matched. |
| **`L`** | **SECONDARY control — local connectivity without organised flow** | Local connections with the same sparsity as `F`, but without organised directed flow. Separates a sparsity or locality bias from an effect of organised flow. |
| **`B`** | **CONTEXT ONLY — standard reference model** | A standard, non-handicapped model with matched parameters. Included so `F` is not judged only against weakened versions of itself. It is subject to the validity gate and does not enter the primary or secondary superiority gates. |

- **Operational definition of organised flow:** Before any code is written, a standalone amendment MUST write down the exact equations of `F`, the exact construction of each control, the exact meaning of freezing in `T`, and whether controls are trained independently or derived from `F`. This definition must be fixed before calibration and may not be chosen after seeing held-out results. Controls must be genuine removals of organised flow, not deliberately degraded systems.
- **Resource matching:**
  - Parameters: every arm within **`±1%`** of `F`, counting all stored and trainable parameters, including those frozen in `T`.
  - Operations per inference: every arm within **`±5%`** of `F`, using the actual executed operation counts defined in Section 4.
  - Data: identical training, calibration-validation and test instances, in identical order, for every arm at a given seed.
  - Training steps: identical fixed number for every arm. No arm-specific early stopping.
  - Tuning: identical number of distinct tuning trials per arm, with equal search opportunity (PF-J26 matched-tuning lesson). Extra manual or unlogged trials are forbidden.
  - Energy: energy per inference is reported for every arm alongside the operation counts. Energy is a measured outcome, so matching is enforced through parameters, operations, data, training steps and tuning rather than by adjusting energy after measurement. If measured energy differs materially between arms, the difference and its cause MUST be reported.
- **Matching tolerance reference:** Relative differences are computed against `F`. `B` must also meet the parameter and operation tolerances; it remains contextual for the superiority gates.

---

## 3. Benchmark: Procedurally Generated Multi-Hop Relational Composition

- **Instances:** Each instance is a randomly generated directed graph whose nodes are entities and whose edges are labelled by relation types. A **`k`-hop query** names a start entity and an ordered sequence of `k` relations. The correct answer is the entity reached by following that sequence in order. Each query has exactly one correct answer among **`K`** answer options.
- **Exact scoring:** A prediction is correct only if the selected answer is exactly the correct entity. Each arm must output one of the `K` answer options. Partial credit, intermediate-hop credit and confidence-weighted credit are not used in the primary score.
- **Splits:**
  - **Training depths:** `k in {2, 3, 4}`. Calibration and tuning use these depths only.
  - **Held-out scoring depths:** `k in {6, 7, 8}`, with entity combinations never seen in training or calibration. The primary score pools these depths equally.
  - **Unseen combinations:** No ordered entity sequence traversed by a held-out query may appear as a queried or traversed sequence in any training or calibration instance. After generation, overlap and duplicate instances MUST be checked; any overlap makes the assay invalid unless the pre-frozen generation rule itself rejected the duplicate before any model saw it.
  - All arms receive the same number `N_items` of held-out items per seed, shared item for item.
- **Anti-shortcut construction:** Correct answers are balanced across the `K` options; entity labels and the presentation order of edges are randomised; distractor edges are included so that the answer cannot be read from input position, label identity or a single local edge. The model receives no ground-truth path, intermediate answer or test label. The specification of the distractors, graph size, number of relation types and `K` must be fixed before code (Section 10).
- **Test generation firewall:** Test instances are generated **only after** the final freeze of code, architecture, hyperparameters, energy constants and analysis rules, from the preregistered test seeds `20201–20240`. Calibration seeds never generate or expose depths `6–8`.
- **Shortcut baseline:** An answer-frequency predictor, fitted only on training-answer frequencies, must score at chance (`1 / K`) on the evaluated data. Additional diagnostic shortcuts (input position, entity label, start entity, and single-edge features) are reported as firewalled diagnostics.
- **Trainability check:** Every arm (`F`, `S`, `T`, `L`, `B`) must score above chance at training depths `2–4`.

---

## 4. Definition of a Bit, Energy Boundary & Measurement

### Delivered Information (What Counts as a Bit)

- A bit in PF-J28 is a unit of **delivered answer information**, estimated from exact-answer accuracy. It is not a stored parameter bit, a memory byte or the entropy of the model's output distribution.
- For each arm and each seed, let `e` be the fraction of held-out items at depths `6–8` answered incorrectly. The delivered information per item is:
  - `b = log2(K) − H_b(e) − e · log2(K − 1)`, where `H_b(e) = −e · log2(e) − (1 − e) · log2(1 − e)`, with `0 · log2(0) = 0`.
  - This is the information delivered through a symmetric `K`-option channel with error rate `e`: `b = log2(K)` for perfect answers and `b = 0` at chance (`e = (K − 1) / K`).
- **Bits per run:** `Bits = N_items × b`.
- **Energy per bit:** `J/bit = E / Bits`, where `E` is the energy spent on inference over the same `N_items`.
- If `Bits <= 0` (at or below chance), energy per bit is not a meaningful positive quantity. The raw value is recorded without clipping or replacing it, and the outcome follows the floor rule in Section 6.

### PRIMARY Energy: Counted Inference Operations

- **Included:** Inference only, from presentation of the frozen model's input encoding through production of the final answer. Count multiply-accumulates (MACs), memory reads and memory writes actually executed, including recurrent steps, routing or gating, encoder and readout operations.
  - `E_primary = c_MAC × n_MAC + c_read × n_read + c_write × n_write`.
  - The per-operation constants `c_MAC`, `c_read` and `c_write` (joules per operation), their sources, and the counting convention (scalar or block access, numerical precision) MUST be fixed in advance, before code.
- **Determinism:** For a frozen model and fixed inputs, this estimate is deterministic and reproducible. The constants cancel in a ratio between arms only if the same constant applies to all counted operations or if the arms have the same mix of operation types; otherwise the ratio also depends on the relative constants. Raw operation counts are therefore reported alongside `E_primary`.
- **Sparse operations:** Skipped multiplications by zero do **NOT** count as savings unless the operations are actually executed sparsely by the deployed kernels. Dense execution of sparse matrices is counted as dense. The same counting rule applies to every arm.

### SECONDARY Energy: Measured Hardware Energy

- Measured with the processor's or graphics card's built-in counters: **RAPL** for the processor and/or **NVML** for the graphics card, as applicable to the fixed execution hardware.
- **Boundary:** The counter domains included (for example processor package and device memory) MUST be listed in advance. Training, data generation and logging are outside the inference measurement window.
- **Idle subtraction:** Subtract idle energy estimated from idle power measured in the same session, multiplied by the duration of the inference window.
- **Procedure:** Arms run interleaved, at fixed clock speeds, with at least **`5`** repeats per arm. Report the median net energy for each arm, plus every repeat.
- Hardware energy is secondary and does not replace `E_primary`. Both are reported. Disagreement in direction between primary and secondary energy ratios MUST be reported prominently.

### Reported but Not Gated, and Exclusions

- **Training energy:** Reported separately for every arm, including calibration and tuning energy where recorded. It does not count toward any gate.
- **Excluded:** Data generation, logging and cooling.
- **No Landauer argument:** No comparison with the Landauer limit is used as evidence for or against the claim.
- Estimated counted-operation joules and measured hardware joules are always labelled as distinct quantities.

---

## 5. Matched Calibration, Freeze & Statistical Inference

### Calibration (`20101–20110` Only)

- Tune all arms **only** on calibration seeds `20101–20110`, using only depths `2–4`. The tuning objective, candidate grids and tie-breaking rule are fixed before code and applied identically to every arm.
- The actual between-seed standard deviation of each arm, and of the paired `F`-versus-control differences, is estimated **only** from the calibration seeds; no value is assumed. These estimates use training-depth validation data, because held-out depths remain sealed. This limitation MUST be reported.
- Every evaluated configuration is saved to `results/calibration_scores.csv`. `cal_evals_total` and `cal_evals_distinct` are live runtime tallies. `cal_seeds` and `test_seeds` are logged as full explicit integer lists.
- **Final pre-test freeze:** Before generating any test instance, record the hash of the code, the selected hyperparameters, the calibration results, the energy constants and the analysis plan. If calibration indicates that the planned sample is inadequate, execution halts before the test seeds are touched; any change requires a standalone amendment and Dove re-audit.

### Statistical Plan (`n = 40` Paired Seeds `20201–20240`)

- **Sample size and power:** `10` calibration seeds and `40` confirmatory test seeds. `n = 40` gives approximately **`90%`** power for a paired standardised effect of **`d_z = 0.55`** at one-sided **`α = 0.025`**. No optional stopping and no addition of seeds after looking at results.
- **Unit of inference:** The seed. Individual items within a seed are not treated as independent replicates. Arms are paired by seed and evaluated on identical items.
- **Primary statistics:**
  - Accuracy `A(X)` for arm `X` is the mean across the `40` seeds of that arm's exact accuracy at depths `6–8`.
  - **Accuracy difference:** `Delta = A(F) − max(A(S), A(T))`.
  - **Energy per bit** `Q(X)` for arm `X` is the total primary inference energy divided by total delivered bits, summed over the `40` seeds, provided the denominator is positive.
  - **Energy ratio:** `R = Q(F) / min(Q(S), Q(T))`.
  - The better control is reselected within every bootstrap resample and every leave-one-seed-out subset.
- **Confidence intervals:** `95%` paired bootstrap confidence intervals, resampling whole seeds with replacement and keeping all arms together. Both ends of the two-sided interval are used, so the same interval can support a pass or a falsification.
- **Hypothesis tests:** One-sided paired Wilcoxon signed-rank test per gate. For accuracy, compare `A(F, s)` with each of `A(S, s)` and `A(T, s)`; for efficiency, compare per-seed energy per bit of `F` with each control, testing whether `F` is lower. Each primary gate's p-value is the larger of its two control-specific p-values, so the gate requires evidence against both controls.
- **Multiplicity:** Holm correction across the primary gates `FR1` and `FR2`, at family-wise one-sided `α = 0.025`. The named secondary gate `FR3` is evaluated as a separate Holm-corrected secondary family across its own accuracy and efficiency tests.
- **Leave-one-seed-out (LOSO) stability:** Recompute every gate on all `40` subsets omitting one seed. A primary gate is stable only if it passes on every subset. Log all flips in `results/summary.json`.
- **All seeds reported:** Report every calibration and test seed for every arm, including failed, divergent or non-finite runs. No seed may be dropped or replaced.

---

## 6. Assay Validity (`FR0`), ONE Primary Claim (`FR1` + `FR2`), Secondary Gate & Permanent Kill-Switch

### Step 1: Assay Validity Gate `FR0` (Evaluated FIRST; `AC0`-Style)

- **`FR0` PASSES ONLY IF:**
  1. Every arm (`F`, `S`, `T`, `L`, `B`) scores above chance at training depths `2–4`.
  2. The answer-frequency shortcut baseline scores at chance.
  3. Matching is satisfied: parameters within `±1%`, operations per inference within `±5%`, identical data and training steps, and identical tuning-trial counts.
  4. Split integrity and numerical checks hold: no train/test overlap, no generation or inspection of test instances before the final freeze, all reserved seeds completed, and no unexplained non-finite values.
- The operational chance tests for conditions 1 and 2 MUST be fixed before code (Section 10).
- **If `FR0` FAILS:** PF-J28 is recorded as **`ASSAY INVALID / INCONCLUSIVE`** (`kill_switch_executed: false`, `gates_passed: null`; remaining results are saved strictly as un-verdicted diagnostic telemetry). **No claim (pass or fail) may be made.** No retuning may occur without a new standalone protocol on fresh disjoint seeds.

### Step 2: ONE Pre-Registered Primary Claim (Evaluated ONLY IF `FR0` PASSES)

- **`FR1` (Accuracy gate):** `Delta = A(F) − max(A(S), A(T)) >= +0.05` absolute at held-out depths `6–8`, **AND** the lower bound of the `95%` paired bootstrap confidence interval for `Delta` is **`> 0`**, **AND** the Holm-adjusted one-sided paired Wilcoxon test is significant, **AND** LOSO stability holds.
- **`FR2` (Efficiency gate):** `Q(F) <= 0.80 × min(Q(S), Q(T))` (a saving of at least `20%` in primary joules per bit), **AND** the upper bound of the `95%` confidence interval for `R` is **`< 1`**, **AND** the Holm-adjusted one-sided paired Wilcoxon test is significant, **AND** LOSO stability holds.
- **PRIMARY PASS** requires `FR0`, **`FR1` AND `FR2`**.
- **`FR3` (Named secondary gate — `F` vs `L`):** Report separately whether `F` beats the local-connectivity control `L` on the same accuracy and efficiency criteria: `A(F) − A(L) >= +0.05` with paired bootstrap lower bound `> 0`, and `Q(F) <= 0.80 × Q(L)` with ratio upper bound `< 1`, plus the secondary Holm-adjusted Wilcoxon tests and LOSO results. `FR3` does not enter the primary conjunction. If the primary passes and `FR3` fails, the finding MUST be reported as not separated from a locality or sparsity advantage. `FR3` can never rescue a failed primary.
- **`B` comparison:** Report `F` versus `B` accuracy and energy per bit as context only.

### Falsification, Inconclusive Outcomes & Precedence

Evaluate the following in order:

1. **`ASSAY INVALID / INCONCLUSIVE`:** `FR0` fails. No kill switch.
2. **`INCONCLUSIVE — MEASUREMENT OR RANGE`:**
   - **Floor or ceiling:** `F`, `S` or `T` is at the floor or ceiling on held-out accuracy, or delivers zero or negative bits. The exact floor and ceiling limits are fixed before code (Section 10).
   - **Hardware measurement instability:** hardware energy repeats vary by **`> 10%`**.
   - This step preserves the invalid and inconclusive distinctions: a floor or an unstable measurement is not treated as falsification.
3. **`FALSIFIED`:** Validity passes **AND** (the upper bound of the `95%` confidence interval for `Delta` is **`< +0.02`** **OR** the lower bound of the `95%` confidence interval for `R` is **`>= 0.95`**). Either condition means that organised flow gives no meaningful advantage on that required dimension. The kill switch runs.
4. **`PRIMARY PASS`:** `FR1` and `FR2` both pass.
5. **`INCONCLUSIVE`:** Any remaining outcome, including confidence intervals that span both the pass and falsification regions, or point estimates and significance tests that do not jointly satisfy a pass.

### Permanent Kill-Switch / No-Retune Closeout Rule

- **If FALSIFIED:** PF-J28's primary is **`PRIMARY FAILED / FALSIFIED`** and permanently closed for this tested organised-flow family (`kill_switch_executed: true`), with **NO retuning** of architecture, task, depths, metric, controls or thresholds.
- **Inconclusive outcomes** do not permit an automatic rerun. Any further test requires a new standalone protocol, fresh disjoint seeds, a Dove audit and Jessica's explicit yes.
- **No post-failure rescue:** Since PF-J20, no change after a failed result to the task, depth, metric, thresholds, arms or seeds can alter the verdict. Any surviving gate is reported strictly as a narrowed post-failure observation — NEVER as a primary pass. Firewalled diagnostics CANNOT rescue a failed primary or an invalid assay.

---

## 7. Firewalled Diagnostics Only (`D1–D5` — CANNOT Rescue Failed Primary or Invalid Assay)

- **`D1` (Per-depth breakdown):** Exact accuracy, delivered bits and energy for every depth and every arm.
- **`D2` (Additional shortcut diagnostics):** Position-only, label-only, start-entity and single-edge predictors, fitted without test labels.
- **`D3` (Descriptive flow telemetry):** Directionality, locality, effective depth and activation statistics for every arm.
- **`D4` (Calibration & budget records):** Calibration grid-edge flags, full `results/calibration_scores.csv`, live tuning tallies, parameter counts, operation counts and training energy.
- **`D5` (Hardware energy detail):** All hardware repeats, idle measurements, clock settings and primary-versus-secondary energy agreement.

---

## 8. Confounds, Leakage, Cherry-Picking Risks & Alternative Explanations

| Risk | Control |
|---|---|
| **Unmatched parameters or compute** | Check parameters within `±1%` and operations per inference within `±5%` before the test; failure makes the assay invalid. `T` runs the same number of steps as `F`. |
| **Unmatched tuning** | Identical number of tuning trials and equal search opportunity for every arm; all trials logged. |
| **Shuffle breaking trainability** | `S` preserves per-unit degree and sparsity. `FR0` requires every arm to learn the training depths; if `S` or another arm cannot train, the assay is invalid rather than a win for `F`. |
| **Early stopping on test data** | Fixed identical training steps; final checkpoints only. No early stopping based on any test data. |
| **Peeking at held-out depths** | Depths `6–8` are generated only after the final freeze. Calibration and tuning use depths `2–4` only. |
| **Data leakage** | Held-out entity combinations are unseen; duplicate and overlap checks are mandatory. Models receive no labels or ground-truth paths at inference. |
| **Metric switching** | Exact accuracy, the bit formula, energy boundaries and aggregation rules are frozen. No alternative metric can replace them. |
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

1. Wait for Jessica's explicit **yes** to push **standalone `pf-j28-flow-reasoning-energy/PROTOCOL.md` only** (zero code, zero seed runs). **STOP** for Dove's read-only pre-code audit.
2. **Hard governance gate:** Do **NOT** write code or touch any calibration/test seed (`20101–20110` / `20201–20240`) until **BOTH** (a) Dove's formal pre-code **GO** has been received AND (b) Jessica gives her explicit **yes** after Dove's GO.
3. Implement `src/pf_j28.py` + `src/analyze.py`, verify seed-`20101` structural invariants before calibration (parameter and operation matching, degree and sparsity preservation in `S`, frozen dynamics and equal step count in `T`, absence of organised flow in `L`, unique answers, balanced answer distribution, live distinct calibration counts, delivered bits equal to zero at chance, zero NaN/Inf, disjoint RNG streams), then run calibration (`20101–20110`) only. Performing a structural check does not authorise generating held-out test data.
4. Record the final pre-test freeze. Only then generate test instances and run the **single** confirmatory sweep (`20201–20240`) once, followed by the interleaved hardware energy measurements. Report results to Jessica first (no push or publication until her explicit yes).
5. **Protocol deviation rule (R2):** Any deviation from this frozen `PROTOCOL.md` during governance, implementation, calibration, execution, or analysis MUST be logged explicitly in `results/run_info.json` (`"deviations"`) and `README.md` with its exact scope and reason, reported prominently alongside the results, and **can NEVER turn a failed primary or invalid assay into a pass**. If a blocking bug requires changing any frozen equation, arm, benchmark, seed, or gate, execution MUST halt for a standalone pre-run protocol amendment and Dove re-audit.

---

## 10. Open Specifications Required Before Execution

The approved PF-J28 design did not specify the following values. None is assumed in this document.

- **Must be fixed in a standalone amendment, with Dove's audit and Jessica's approval, before any code is written:**
  - Exact architecture and equations of `F`; exact constructions of `S`, `T`, `L` and `B`, including what freezing means for `T` and whether each control is trained separately.
  - Number of answer options `K`, graph size, number of relation types, distractor construction, and numbers of training and evaluation items.
  - Training procedure, training steps, tuning grids, number of tuning trials, tuning objective and tie-breaking.
  - Energy constants `c_MAC`, `c_read`, `c_write` and their sources; hardware, counter domains, clock settings and batch size; action to take if the required hardware counters are unavailable.
  - Operational tests for "above chance" and "at chance" in `FR0`.
  - Numerical floor and ceiling limits for held-out accuracy.
  - The definition of hardware repeat variation used for the `> 10%` rule, and whether an isolated hardware-measurement failure applies only to the secondary measurement or to the whole verdict. Under Section 6 as written, it makes the verdict inconclusive.
  - Number of bootstrap resamples and the handling of zero differences and ties in the Wilcoxon tests.
  - Treatment of edge cases in aggregation when an individual seed has non-positive delivered bits.
- **Must come from calibration seeds `20101–20110` only, and be frozen before test generation:**
  - Selected hyperparameters.
  - Between-seed standard deviations and the resulting check of sensitivity for the planned `40` test seeds.
  - Any other data-dependent quantity expressly identified as calibration-derived.

---

## 11. Not Claimed

Proof of Patterned Flow; evidence about the brain as a natural engine; biological tissue or consciousness; reopening of PF-J14 through PF-J27; equivalence between counted-operation energy estimates and measured hardware energy; proximity to the Landauer limit; or generalisation beyond the tested nonbiological system, hardware and synthetic multi-hop relational composition task.
