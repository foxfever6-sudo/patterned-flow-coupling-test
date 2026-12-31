# PF-J29 Protocol (Draft): Learnable Fixed-World Sequential Composition — Organised Flow vs Shuffled, Static & Local Controls on Held-Out Multi-Hop Reasoning (Modelled Joules per Bit)

**Status:** Protocol (draft revision 3) — committed pre-code; awaiting Jessica's explicit yes before any code or learnability pilot; no code, no seeds generated, no run.

**Draft revision 1 (2026-12-31) changelog:** Jessica accepted the initial PF-J29 draft and approved this revision, which incorporates Dove's pre-code audit fixes.
- **Fix 1:** the pilot now also runs a pass/fail held-out floor check at depths `4–6`, on pilot seeds `21001–21005` only (new tag `13`), at the single budget already chosen by the training-depth rule (Sections 1, 3, 4.5, 5, 7 and 8).
- **Fix 2:** `205` of the `1,024` depth-3 queries per seed (new tag `14`) are held back and never trained on; tuning, the pilot training-depth bar and `FR0` condition 1 use these queries, and training fit is reported separately (Sections 1, 3, 4.5, 4.6, 5, 7 and 8).
- **Wording clarification:** distractor construction is defined from the query's own relation sequence (Section 4.4).
- Thresholds, seed ranges, `STREAM_BASE` and parameter and MAC counts are unchanged.

**Draft revision 2 (2026-12-31) changelog:**
- The context arm `B` is removed from the accuracy (above-chance) requirement of `FR0` condition 1, which now applies to `F`, `S`, `T` and `L` only (Sections 2, 7 and 8). `B` must still match parameters within `±1%` and receive identical data, queries, order and training steps and the identical `15` tuning trials.
- `B`'s accuracy is reported as context. Its accuracy can never make the assay invalid or affect any verdict. In the pilot, `B` may still count toward "at least one of `F` or `B` `>= 0.50`"; `B` falling below `0.175` never fails the pilot (Section 3). **[Pilot rule superseded by Draft revision 3: `B` no longer counts toward any pilot bar.]**
- Thresholds, splits, seed ranges, tags, `STREAM_BASE` and parameter and MAC counts are unchanged.

**Draft revision 3 (2026-12-31) changelog:** fixes from the pre-code re-audit of Draft revision 2.
- Pilot: the `0.50` bar now requires at least one recurrent arm (`F`, `S`, `T` or `L`) to reach it; `B` is reported only and counts toward no pilot bar. The `0.175` bar and the held-out floor check are unchanged (Section 3).
- Statistics: restored and completed the bootstrap, percentile, Holm and leave-one-seed-out rules, gave `FR3` its own Holm family, and defined `C` (Sections 6 and 7).
- Shortcut baseline: defined exactly, with fallback draws from new tag `15`; the at-chance condition is the band `[0.105, 0.145]` only (Sections 1, 4.5 and 7).
- Held-out and validation queries: specified as drawn without replacement, so there are no duplicates (Section 4.5).
- Training: specified batches, reshuffling, weight decay, gradient clipping, logit ties, separate pilot trainings, non-finite runs and deviation logging (Sections 1, 3, 4.4, 5 and 7).
- Minor: clarified the per-seed `FR0` rule, tag `20` candidate sets, the descriptions of `T` and the five arms, and the seed-collision note; added a compute note (Sections 1, 2, 4.5, 5, 7 and 8).
- Gate thresholds, the data split, seed ranges, `STREAM_BASE` and parameter and MAC counts are unchanged.

**Governance:** Draft only. Nothing in this draft authorises code, a pilot, calibration or a test. Order: Jessica's review of this draft revision → Dove read-only pre-code re-audit → Jessica's explicit yes → implementation and learnability pilot only → pilot result committed → if the pilot passes, calibration → final pre-test freeze → single confirmatory test. Each stage needs Jessica's explicit yes.

**Motivation, Tested Claim & Firewall:**
- **Motivation only (NOT tested):** The proposal that the brain is a natural engine whose organised flow enables complex reasoning motivates this study. PF-J29 is a nonbiological simulation and does **NOT** test that proposal. Patterned Flow is treated as a testable hypothesis, not as an established fact.
- **Tested claim:** In a nonbiological system, organised flow delivers more correct reasoning information (delivered bits) than the same system with its flow shuffled or frozen, at matched resources, on held-out longer compositions. PF-J29 also requires an accuracy advantage, so a favourable modelled joules-per-bit ratio obtained by losing accuracy cannot pass.
- **Energy disclosure:** As in PF-J28 Amendment 2, the primary energy is modelled from counted operations, and `F`, `S`, `T` and `L` have identical counted operations by design. `FR2` is therefore accuracy restated as delivered information at matched modelled energy. PF-J29 makes no claim that organised flow uses less energy.
- **Scope of a pass:** A pass supports only the translation to the tested nonbiological system and task. It is **NOT** proof of Patterned Flow and is not evidence that establishes the proposal about the brain.
- **Does not reopen or rescue PF-J28:** PF-J28 stopped at calibration and is not rescored, retuned or reinterpreted. PF-J29 is a new study with new seeds. PF-J14 through PF-J28 are not pooled with PF-J29.

---

## 0. Lessons from PF-J28

PF-J28 is cited from main commits `dad4f88` (code, pre-calibration) and `ab145fc` (calibration freeze), against protocol `404ed23` (Amendment 2).

1. **The PF-J28 task was not learned by any arm.** At the calibration freeze, mean training-depth validation accuracy was `F 0.1506`, `S 0.1522`, `T 0.1506`, `L 0.1527`, `B 0.1426`, against chance `0.125`. `FR0` requires at least `0.175`, so the confirmatory test would be `ASSAY INVALID`. PF-J28 therefore stops at calibration. Test seeds `20201–20240` remain sealed and unused.
2. **Likely cause (design diagnosis, not demonstrated):** every PF-J28 instance carried a fresh random graph as a `1,024`-dimensional one-hot table, and the whole relation sequence was presented at once. The network had to read an arbitrary graph from its input and compose it within `8` recurrent steps, with no stable relational structure stored in its weights.
3. **Every arm selected the grid edge** `lr = 1e-3`, `wd = 0`, the lowest learning rate and lowest weight decay in the grid. With all arms near chance, the grid could not show whether a better setting existed.
4. **Lesson applied:** PF-J29 uses a fixed relational world per seed that can be stored in the weights, feeds one relation per recurrent step, trains on short compositions and tests on longer ones, adds a learnability pilot before calibration (including a held-out floor check on pilot seeds only), validates on depth-3 queries that are never trained on, and widens the tuning grid with an explicit edge rule.
5. **Seed separation:** PF-J29 does not reuse any PF-J28 seed (`20101–20110`, `20201–20240`) or PF-J28's `STREAM_BASE = 2210000`.

---

## 1. Seed Ranges & RNG Firewall

- **Proposed fresh ranges (declarations only; nothing generated):**
  - Learnability pilot: `21001..21005` (`5` seeds).
  - Calibration and structural checks: `21101..21110` (`10` seeds; `21101` for structural invariants).
  - Paired confirmatory test: `21201..21240` (`n = 40`).
  - `STREAM_BASE = 2310000`; every stream uses `np.random.default_rng(2310000 + seed * 100 + tag)`, `1 <= tag <= 99`.
- **Tags:**
  - `1` `F` initial parameters; `9` `S` initial parameters; `10` `T` initial parameters; `11` `L` initial parameters; `5` `B` initialisation.
  - `2` `F` organised-flow mask; `3` `S` rewiring; `4` `L` construction (deterministic, reserved).
  - `12` fixed relational world of the seed.
  - `6` candidate sets for training queries (drawn first, in sorted query order), then training order: successive shuffles from the same continuously advanced stream, one per epoch.
  - `7` candidate sets for held-back depth-3 validation queries (pilot and calibration seeds).
  - `8` candidate sets for held-back depth-3 validity queries (confirmatory seeds only).
  - `13` pilot held-out queries at depths `4–6` and their candidate sets (pilot seeds `21001–21005` only; never calibration or confirmatory test seeds; Section 3).
  - `14` selection of the `205` held-back depth-3 validation queries (pilot, calibration and confirmatory seeds; each seed selects within its own world).
  - `20` confirmatory held-out queries at depths `4–6` and their candidate sets (confirmatory test seeds `21201–21240` only, after the final freeze). Tag `20` remains confirmatory-only.
  - `15` answer-frequency shortcut baseline fallback predictions (confirmatory test seeds `21201–21240` only, after the final freeze).
  - `21` paired bootstrap resampling; `22` hardware interleaving order (evaluated at seed `21201`).
  - All other tags are reserved; assigning one requires a pre-run amendment.
- **Envelope:** `4,410,101 .. 4,434,099` (seed `21001`, tag `1` to seed `21240`, tag `99`). This is strictly above PF-J28's envelope `4,220,101 .. 4,234,099`.
- **Bootstrap stream:** `np.random.default_rng(2310000 + 21101 * 100 + 21) = np.random.default_rng(4420121)`, used only to resample seed indices.
- **Collision check (read-only, `git grep` and `git show` on `origin/main` at `ab145fc`, re-verified for Draft revision 3):** the declared seed ranges in the repository run up to PF-J28's `20201–20240`; no declared range uses `21xxx`. The highest declared `STREAM_BASE` is PF-J28's `2210000`; `2310000` does not occur. Word matches for the proposed seed numbers occur only inside decimal result values in four CSV files (for example `21003.4` and `0.21225`), not as seeds. PF-J28's `calibration_scores.csv` stores its seeds in the second column (`seed`, `20101–20110`), not the first; checking every column named as a seed column, those PF-J28 seeds are the highest recorded seed values, and none is in the PF-J29 ranges. No collision found.
- Shared worlds, data and inputs are drawn once per seed and given identically to every arm.

---

## 2. Arms, Matching & Tuning

All five arms keep their PF-J28 roles. The four recurrent arms `F`, `S`, `T` and `L` keep their PF-J28 recurrent constructions; `B` remains a feed-forward MLP. All arms use the new input encoding (Section 4).

| Arm | Role | Definition |
|---|---|---|
| **`F`** | PRIMARY — organised flow | Leaky rate RNN, `N = 256`, `8` ordered modules of `32`; within-module density `0.25` (including self-connections), forward `m → m+1` density `0.125`, no backward edges; `2,944` nonzero recurrent weights. |
| **`S`** | PRIMARY control — shuffled | `F`'s mask rewired by degree-preserving directed swaps (`29,440` successful swaps), fixed before training; trained from scratch. |
| **`T`** | PRIMARY control — static | Same shapes and mask as `F`; recurrence frozen to `x_1`: for `t >= 1`, `x_{t+1} = (1 − α) x_t + α · tanh(W x_1 + U u_{t+1} + b)`. It still receives each relation input, though earlier inputs decay in its leaky state; its recurrent connection reads only the fixed state `x_1`. Trained from scratch. |
| **`L`** | SECONDARY control — local, no organised flow | Symmetric ring lattice, `5` neighbours each side plus `192` distance-`6` chords, `2,944` nonzero weights; trained from scratch. |
| **`B`** | CONTEXT ONLY | Two-hidden-layer ReLU MLP on the concatenated query (Section 4.3), width `86`. Never gated; exempt from the operations rule and from the `FR0` accuracy requirement. Its accuracy is reported as context only. |

- **Dynamics of `F`, `S`, `L`:** `x_{t+1} = (1 − α) x_t + α · tanh(W x_t + U u_{t+1} + b)`, `α = 0.5`, `x_0 = 0`. A depth-`k` query runs exactly `k` steps, and the readout is taken from `x_k`.
- **Readout:** linear, from the final state to `16` entity logits with bias, masked to the `8` candidates.
- **Initialisation:** as in PF-J28: nonzero weights `Normal(0, 1/fan_in)`, biases `0`, readout `Normal(0, 1/256)`.
- **Matching:**
  - Parameters: every arm, including `B`, within `±1%` of `F`.
  - Operations per inference: `F`, `S`, `T` and `L` within `±5%` of `F`, compared at the same depth. `B` is exempt because it is context only and never gated; its count is reported.
  - Identical worlds, queries, order, training steps and `15` tuning trials for every arm, including `B`.
- **Accuracy validity and `B`:** the `FR0` accuracy requirement applies to `F`, `S`, `T` and `L` only. `B`'s held-back depth-3 accuracy and held-out accuracy are reported as context. `B` can never make the assay invalid or affect any verdict through its accuracy.

### Parameter counts

| Component | Count |
|---|---|
| `U` (`256 × 20`) | `5,120` |
| Nonzero `W` | `2,944` |
| `b` | `256` |
| Readout weights (`16 × 256`) | `4,096` |
| Readout bias | `16` |
| **Total `F`** | **`12,432`** |

- `S`, `T` and `L`: `12,432` each, by construction.
- `B`, input `40`, width `h`, biases on every layer: `P(h) = 40h + h + h² + h + 16h + 16 = h² + 58h + 16`.
  - `h = 86`: `7,396 + 4,988 + 16 = 12,400`, `32` below `F` (`−0.257%`).
  - `h = 87`: `7,569 + 5,046 + 16 = 12,631`, `199` above `F` (`+1.601%`, outside `±1%`).
  - Chosen width: `86`.

### Counted MACs per inference

Convention as in PF-J28: the recurrent product is counted as densely executed (`65,536` MACs per step); `U u_t` is counted at every step (`256 × 20 = 5,120`); readout `4,096`. Per step: `70,656`.

| Depth `k` | `F`, `S`, `T`, `L` MACs | Relative to `F` |
|---|---|---|
| 1 | `74,752` | `0%` |
| 2 | `145,408` | `0%` |
| 3 | `216,064` | `0%` |
| 4 | `286,720` | `0%` |
| 5 | `357,376` | `0%` |
| 6 | `428,032` | `0%` |

- `B`: `40 × 86 + 86 × 86 + 86 × 16 = 3,440 + 7,396 + 1,376 = 12,212` MACs, independent of depth; reported, exempt from the `±5%` rule.
- Because the step count depends on depth, modelled energy is computed per item at its own depth and summed. All arms see the same items, so `F`, `S`, `T` and `L` have identical modelled energy on every split.

---

## 3. Learnability Pilot (Before Calibration)

- **Purpose:** confirm that the task can be learned on unseen depth-3 compositions, and that the primary arms are not all at the floor on longer compositions, before any calibration seed is touched.
- **Seeds:** pilot seeds `21001–21005` only. These are the only seeds before the final freeze permitted to generate held-out depths `4–6` (`tag = 13`). Calibration seeds `21101–21110` never generate depths `4–6`. Confirmatory test seeds `21201–21240` generate depths `4–6` only with `tag = 20`, after the final freeze.
- **Pilot training:** all five arms, fixed pilot setting `lr = 1e-3`, `wd = 0` (no tuning in the pilot), at each budget in the pre-listed set `{20,000; 50,000; 100,000}` steps. The three budgets are three separate trainings from the same initialisation (and the same data order) for each arm and pilot seed, not checkpoints of one run. All three are trained and evaluated on the held-back depth-3 validation queries. Batch `128`, otherwise as Section 5.
- **Pilot bar, evaluated at each budget on accuracy on the held-back depth-3 validation queries (Section 4.5), pooled over the `5` pilot seeds (`5 × 205 = 1,025` queries):**
  1. At least one of the recurrent arms `F`, `S`, `T` or `L` reaches `>= 0.50`.
  2. Each of `F`, `S`, `T` and `L` reaches at least the `FR0` bar `0.175`.

- **`B` in the pilot:** `B`'s pilot accuracy is reported only. `B` counts toward neither pilot bar and does not enter the held-out floor check, so `B`'s accuracy can neither pass nor fail the pilot, and cannot affect budget selection.
- The bars `0.50` and `0.175` are unchanged. They now apply to held-back depth-3 queries, which are expected to be harder than previously trained queries because the model has never been trained on them, so the same bars are a stricter learnability test. Training-fit accuracy does not enter this bar.
- **Decision order (fixed):**
  1. **Step 1 — choose the budget.** Choose the **smallest** listed budget at which the training-depth bar above is met. This choice uses only the held-back depth-3 validation queries.
  2. **Step 2 — held-out floor check, at that budget only.** Generate `1,000` pilot held-out queries per pilot seed, using `tag = 13`: `334` at depth `4`, `333` at depth `5` and `333` at depth `6` (`5,000` queries over the `5` pilot seeds). Evaluate the models at the budget chosen in Step 1. The pilot **fails** if every one of `F`, `S` and `T` scores below the `0.20` floor, with accuracy pooled over the `5` pilot seeds and all three depths `4–6`. If at least one of `F`, `S` and `T` scores `>= 0.20`, the floor check passes.
  3. The pilot passes only if both steps pass. The budget chosen in Step 1 is then the training budget for calibration and test.
- **Strict limits on the held-out floor check:** it is pass/fail on the floor only. It never compares arms with one another, never ranks them, and never feeds into choosing the budget. Held-out pilot queries are not generated if no budget meets the training-depth bar, and are not evaluated at any budget other than the one chosen in Step 1. Its per-arm numbers are committed, but must **not** be used for any design choice, including the task, architecture, budget, tuning grid, thresholds or gates. If the pilot stops and PF-J29 is redesigned, those per-arm numbers still must not be used to choose a new design; only the pass/fail outcome may be cited.
- The pilot may set only the training budget, by Step 1. It may not change the task, architecture, grid, thresholds or gates.
- **If the pilot fails:** if no listed budget meets the training-depth bar, or if the held-out floor check fails at the chosen budget, PF-J29 stops for redesign. No other budget is tried. Any redesign requires a new draft or amendment, a Dove audit and Jessica's yes. Calibration seeds `21101–21110` and test seeds `21201–21240` remain untouched.
- **Commitment:** pilot results, including every budget and arm, the training-fit diagnostic, and the per-arm held-out floor-check accuracies and outcome, are committed and reported to Jessica before calibration begins. The pilot result is not a verdict on the tested claim.
- **Pilot limitation:** the pilot uses one fixed setting, so a failure may reflect that setting rather than the task. This is disclosed; it does not permit unlisted pilot trials.

---

## 4. Task: Fixed Relational World with Sequential Queries

### 4.1 World

- One relational world per seed, fixed for that seed and shared by all arms and splits: `16` entities and `4` relations. Each relation is a uniformly random **permutation** of the `16` entities, so every relation is invertible and every entity has exactly one pre-image.
- The world is **not** given as input. It can only be learned from training queries and stored in the weights.

### 4.2 Query and sequential input

- A query is a start entity and an ordered sequence of `k` relations. The answer is the entity reached by applying the relations in order.
- Recurrent input, one hop per step, `20` dimensions per step:
  - step `1`: start entity one-hot (`16`) concatenated with relation `1` one-hot (`4`);
  - step `t`, `2 <= t <= k`: zeros (`16`) concatenated with relation `t` one-hot (`4`).
- The answer is read after step `k`.

### 4.3 Context arm input

- `B` receives the concatenated query: start one-hot (`16`) plus `6` relation slots of `4` one-hot with zero padding (`24`), total `40` dimensions.

### 4.4 Candidates and scoring

- `K = 8` candidates: the correct entity plus `7` distractors. Distractors are drawn preferentially from (a) the entity reached by the query's own relation sequence truncated by its last step (depth `k − 1`, the start itself when `k = 1`) and (b) the entities reached by extending the query's own sequence by one more step with each of the `4` relations (depth `k + 1`), excluding the correct answer and duplicates. The remaining slots are filled uniformly from the other entities, without duplicates and excluding the correct answer. The correct slot is uniformly random.
- The preferential set contains at most `5` entities, so at least `2` of the `7` distractors are always filled uniformly.
- The candidate set is **not** an input; it is used only to mask the `16` output logits. The prediction is the candidate with the largest logit; ties between logits are broken by choosing the lowest candidate slot index. Exact match scoring; chance is `0.125`.

### 4.5 Splits and sizes

- **Training depths:** `1–3`. There are `16 × (4 + 16 + 64) = 64 + 256 + 1,024 = 1,344` distinct queries at these depths.
- **Held-back depth-3 validation (training-depth validation):** for each seed, `20%` of the `1,024` distinct depth-3 queries, rounded to **exactly `205`** (`205 / 1,024 = 20.02%`), are chosen uniformly without replacement from the sorted list of depth-3 queries using `tag = 14`. These `205` queries are **never trained on**, in the pilot, in calibration or in the confirmatory run, and are not added back after tuning. All arms share the same split at a given seed. Candidate sets use `tag = 7` (pilot and calibration) or `tag = 8` (confirmatory). This set measures composition on unseen queries. Everywhere in this protocol, **training-depth validation** for PF-J29 means these held-back depth-3 validation queries.
- **Training set:** the remaining **`1,139`** distinct queries: `64` at depth `1` + `256` at depth `2` + `819` at depth `3` (`1,024 − 205 = 819`; `64 + 256 + 819 = 1,139`; `1,139 + 205 = 1,344`), each with its own candidate set (`tag = 6`).
- **Training-fit diagnostic (reported only):** accuracy of the final model on all `1,139` training queries, with their training candidate sets, overall and per depth, for every arm in the pilot, calibration and confirmatory run. It is never used for tuning, budget selection or any gate.
- **Confirmatory held-out depths:** `4–6`, `3,000` queries (`1,000` per depth), generated only for confirmatory test seeds (`tag = 20`) after the final freeze. The candidate sets for these queries are also drawn from `tag = 20`.
- **Pilot held-out depths:** `4–6`, `1,000` queries per pilot seed (`334`, `333`, `333`), generated only for pilot seeds `21001–21005` (`tag = 13`), with their candidate sets from the same tag, for the floor check in Section 3.
- **Sampling without replacement:** within each depth and each seed, confirmatory and pilot held-out queries are drawn uniformly **without replacement** from the sorted list of distinct (start entity, relation sequence) queries. Depths `4`, `5` and `6` are drawn in that order. For each depth, all queries of that depth are drawn first, then their candidate sets in the order drawn. The numbers of distinct queries are `16 × 4⁴ = 16 × 256 = 4,096` at depth `4`, `16 × 4⁵ = 16 × 1,024 = 16,384` at depth `5`, and `16 × 4⁶ = 16 × 4,096 = 65,536` at depth `6`, all larger than `1,000`. There are therefore no duplicate queries within any held-out set. The `205` held-back depth-3 validation queries are likewise chosen without replacement (`tag = 14`), and the `1,139` training queries are distinct, so neither set contains duplicates.
- **Answer-frequency shortcut baseline:** computed separately per confirmatory seed. Its preferred entity is the entity that occurs most frequently as the correct answer among that seed's `1,139` training queries; ties go to the lowest entity index (`0..15`). For each confirmatory held-out query, ordered by depth `4`, `5`, `6` and within each depth in the order drawn:
  - if the preferred entity is one of the `8` candidates, the baseline predicts it;
  - otherwise, it draws one candidate uniformly from the `8` candidate slots using `tag = 15`, and predicts that candidate.
  - The baseline does not use held-out answers.
- Every relation sequence of length `4–6` is longer than any training sequence, so no held-out query at depths `4–6` appears in training. Held-out depths test systematic generalisation to longer compositions. Pilot worlds are independent of calibration and confirmatory worlds because they are drawn from different seeds.
- Each relation in a sequence is drawn independently and uniformly from the `4` types; the start is uniform.

### 4.6 Why this should be learnable (design expectation, not demonstrated)

- The world is fixed per seed and small (`64` relation facts), so it can be stored in the weights.
- Each step applies one relation to the current state, which matches the compositional structure of the query.
- Training covers every depth-1 query, that is, all `64` single-hop relation facts, and every depth-2 query, so the whole world is still observed. The `205` held-back depth-3 queries then test whether the learned relations can be combined for unseen queries within the training depths; depths `4–6` test generalisation to longer compositions.
- This is an expectation only. PF-J28 shows that a plausible design can remain near chance. The pilot exists to check learnability before calibration.

---

## 5. Training, Tuning & Calibration

- Adam (`β1 = 0.9`, `β2 = 0.999`, `ε = 1e-8`), batch `128`, cross-entropy over the `8` candidates at each item's own final state, float32. Training steps: the budget chosen by the pilot. Fixed steps; no early stopping.
- **Regularisation and clipping:** weight decay is coupled L2 regularisation, implemented as PyTorch Adam's `weight_decay` (`torch.optim.Adam(..., weight_decay=wd)`), which adds `wd × parameter` to the gradient, as in PF-J28. It applies to all trainable parameters. No gradient clipping is used.
- **Batches and order:** every arm, including `B`, trains on mixed-depth batches. Each epoch is one uniformly random permutation of the `1,139` training queries, drawn from the continuous `tag = 6` stream. Batches take successive queries from that shuffled list. If fewer than `128` queries remain at the end of an epoch, the batch keeps those queries, a new epoch is shuffled, and the batch is completed from the start of the new epoch. Every batch therefore has `128` queries, and none is discarded.
- **Padding:** each mixed-depth batch is padded to the longest depth in that batch. Recurrent arms run the padded steps, but each item's loss and prediction are read at its own step `k`; padded steps after `k` do not affect that item's loss or prediction. Padded steps are not counted in modelled inference energy, which counts each item at its own depth (Section 2). The same batches are used by every arm.
- **Non-finite or diverged runs:** a run is non-finite if any loss, parameter, gradient or output logit becomes `NaN` or infinite during training or evaluation. Training then stops for that run. The run is recorded as diverged and scores accuracy `0` and bits `0` on every evaluation set for that arm and seed; its modelled energy is still the counted energy of that arm on those items, so `η = 0`. It is never rerun and never dropped.
  - In the pilot, a diverged run enters the pooled pilot accuracies with accuracy `0`.
  - In calibration, a diverged run enters the tuning objective with accuracy `0`.
  - In the confirmatory run, if **any one** primary arm (`F`, `S` or `T`) has non-finite runs in more than `4` of the `40` test seeds, `FR0` condition 4 fails and the assay is invalid. With `4` or fewer such seeds per primary arm, and with any number for `L`, the run is retained with score `0` and the normal rules apply. `B`'s non-finite runs are reported only and never affect `FR0` or any verdict.
- **Tuning grid (identical for every arm, including `B`):** learning rate `{1e-4, 3e-4, 1e-3, 3e-3, 1e-2}` × weight decay `{0, 1e-5, 1e-4}` = `15` trials per arm. The grid extends below and above PF-J28's grid and adds an interior weight-decay value.
- **Tuning objective:** mean accuracy on the `205` held-back depth-3 validation queries per seed, averaged with equal weight over calibration seeds `21101–21110` only. These queries are never used for gradient updates. Ties: lower learning rate, then lower weight decay.
- **Edge rule:** a selection is on a grid edge if the learning rate is `1e-4` or `1e-2`, or the weight decay is `0` or `1e-4`. An edge selection is reported prominently for every arm. It does **not** change the verdict, does not authorise extending the grid, and does not permit retuning.
- Calibration estimates between-seed SDs from accuracy on the held-back depth-3 validation queries and recomputes the power/sensitivity check for `n = 40`; reported only, and it cannot change `n` or thresholds.
- **Final pre-test freeze:** code hash, pilot budget, selected hyperparameters, calibration results, energy constants and analysis plan are recorded before any confirmatory held-out query is generated. The only held-out queries generated earlier are the pilot held-out queries of Section 3.

- **Compute:** pilot up to `3 × 5 × 5 = 75` runs (`3` budgets, `5` arms, `5` seeds); calibration `5 × 15 × 10 = 750` runs (`5` arms, `15` trials, `10` seeds); confirmatory `5 × 40 = 200` runs (`5` arms, `40` seeds); at most `1,025` training runs in total. The only measured reference is PF-J28 calibration, whose `300` runs took about `6.5` hours (`23,579.3` seconds, recorded in PF-J28's calibration freeze). PF-J29 models are smaller and its budget may differ, so no PF-J29 run time is assumed here.

---

## 6. Bits, Modelled Energy & Statistics

- **Bits:** unchanged from PF-J28. `b = log2(K) − H_b(e) − e · log2(K − 1)`, clipped to `0` for `e >= 0.875`; `Bits = 3,000 × b` on held-out depths; `η = Bits / E`, finite and `>= 0`.
- **Primary energy:** modelled, `E = 4.6 pJ × n_MAC + 5 pJ × n_read + 5 pJ × n_write`, with two reads and one write per MAC (Horowitz, ISSCC 2014, 45 nm; `c_write = c_read` is an assumption). Primary efficiency claims are stated as modelled joules-per-bit ratios.
- **Disclosure:** `F`, `S`, `T` and `L` have identical counted operations and identical modelled energy per inference by design, so `R` reduces to `ΣBits_C / ΣBits_F`, where `C` is the better of `S` and `T` as defined in Section 6, and `E(F) <= 1.05 × E(C)` holds by construction. `FR2` tests delivered information at matched modelled energy, not an energy saving.
- **Secondary hardware:** CPU package energy via Intel RAPL (or AMD equivalent), fixed `performance` governor, batch `256`, interleaved arms, `5` repeats, idle subtracted from the same session; variation `(max − min) / median`. Descriptive only, never gates; `> 10%` variation or unavailable counters marks it `UNRELIABLE` or `NOT MEASURED` only.
- **Statistics:** `n = 40` paired test seeds; unit of inference is the seed. Accuracy `A(X)` for arm `X` is the mean across the `40` seeds of that arm's exact accuracy at held-out depths `4–6`.
  - **Accuracy difference:** `Delta = A(F) − max(A(S), A(T))`.
  - **Modelled energy ratio:** `Q(X) = ΣE / ΣBits`, pooled across the `40` test seeds; `R = Q(F) / min(Q(S), Q(T))`. In the primary comparison, **`C`** is the control attaining `min(Q(S), Q(T))`, so `R = Q(F) / Q(C) = ΣBits_C / ΣBits_F` when both are positive. If `S` and `T` have equal pooled bits, `C = S`.
  - **Better control:** The better control is reselected within every bootstrap resample and every leave-one-seed-out subset, separately for accuracy (`max(A(S), A(T))`) and for efficiency (`min(Q(S), Q(T))`).
  - **Bootstrap:** `95%` paired bootstrap percentile intervals from `10,000` resamples of whole seeds with replacement, keeping all arms together. Each bootstrap analysis, including every leave-one-seed-out analysis, restarts the single declared bootstrap stream of Section 1 (`2310000 + 21101 × 100 + 21`) and therefore uses the same draws.
    - When resampling, a draw is an index into the list of seeds included in that analysis (the `40` seeds, or the `39` remaining seeds in ascending order). Exactly `10,000` resamples are drawn per bootstrap analysis; the same resample matrix is used for `Delta`, `R` and both `FR3` comparisons.
    - **Percentile method:** sort the `10,000` bootstrap values `v[0]..v[9999]`. The endpoints are the `2.5%` and `97.5%` quantiles by type-7 linear interpolation: for probability `p`, `h = (10,000 − 1) × p`, `j = floor(h)`, and the quantile is `v[j] + (h − j) × (v[j + 1] − v[j])`. If the interpolation uses a bootstrap value in which `F` has zero bits (ordered as the worst possible value of `R`), the endpoint is itself treated as the worst possible value, unless that bootstrap value has weight zero.
  - **Hypothesis tests:** one-sided paired Wilcoxon signed-rank tests. For accuracy, `A(F, s)` is compared with each of `A(S, s)` and `A(T, s)`; for efficiency, `η(F, s)` is compared with each of `η(S, s)` and `η(T, s)` (alternative: `F` higher). Zero differences use the Pratt method, ties use average ranks, and the exact p-value is used only without ties or zeros; otherwise the normal approximation with continuity correction is used. Each primary gate's p-value is the larger of its two control comparisons.
  - **Multiplicity:** Holm correction across the primary gates `FR1` and `FR2`, at family-wise one-sided `α = 0.025`. The named secondary gate `FR3` is evaluated as a separate Holm-corrected secondary family across its own two tests, accuracy and efficiency of `F` versus `L`, at family-wise one-sided `α = 0.025`. In each family, the smaller p-value is compared with `0.025 / 2 = 0.0125`; if it passes, the larger is compared with `0.025`.
  - **Leave-one-seed-out (LOSO):** recompute every gate on all `40` subsets omitting one seed. Each subset recomputes **all** gate conditions: point estimates (`Delta`, `R` and the energy condition), bootstrap intervals using the same declared stream restarted as above, Wilcoxon tests, and Holm correction within each family. A gate is stable only if it passes on every subset. **Joint LOSO:** the primary is jointly stable only if, for every omitted seed, `FR1` and `FR2` both pass on the remaining `39` seeds.
  - All seeds are reported; no seed is dropped or replaced.
- **Zero pooled bits:** if `F`'s pooled `Bits` is `0`, `R` is undefined and `FR2` fails. If `F`'s pooled `Bits` is positive and a control's is `0`, the pairwise ratio for that comparison is `0`; the headline `R` uses the better of `S` and `T`, and is `0` if both have zero pooled bits. Bootstrap resamples in which `F` has zero bits are ordered as the worst possible `R` and counted in the report.

---

## 7. Gates & Verdicts

### FR0 — assay validity (first)

`FR0` passes only if:
1. Each of `F`, `S`, `T` and `L` (**only** these four arms) is above chance on the held-back depth-3 validation queries (**only** these queries; training-fit accuracy does not count): pooled accuracy over the `40` test seeds (`40 × 205 = 8,200` queries) `>= 0.175`, one-sided exact binomial `p < 0.001` against `0.125`, and at least `36` of `40` seeds individually above `0.125` (at least `26` of `205` queries). The per-seed rule is a minimal consistency check; the pooled accuracy of at least `0.175` is the binding criterion. `B`'s accuracy on the same queries is reported as context and does not enter this condition. `B` can never make the assay invalid or affect any verdict through its accuracy.
2. The answer-frequency shortcut baseline defined in Section 4.5 is at chance on confirmatory held-out queries: pooled accuracy over the `40` test seeds lies within `[0.105, 0.145]`. This band is the **only** condition; no binomial p-value is applied, because with about `120,000` queries (`40 × 3,000`) the binomial test would reject tiny, harmless deviations from `0.125`.
3. Matching holds: parameters within `±1%` of `F` for every arm, including `B`; operations within `±5%` for `F`, `S`, `T` and `L` only; identical data and queries, identical order, identical training steps and identical `15` tuning trials for every arm, including `B`.
4. Split integrity and numerical checks hold, including no confirmatory held-out generation before the final freeze, no generation of depths `4–6` by calibration seeds, pilot held-out generation only with `tag = 13` on pilot seeds, no training on any held-back depth-3 validation query, and no duplicate queries within any split. In addition, none of the primary arms `F`, `S` and `T` may have non-finite or diverged runs in more than `4` of the `40` test seeds (Section 5). `B`'s non-finite runs do not affect this condition.

If `FR0` fails: `ASSAY INVALID / INCONCLUSIVE`, no kill switch, no claim.

### Primary gates (only if FR0 passes)

- **`FR1` (accuracy):** `Delta >= +0.05` at held-out depths `4–6`, bootstrap lower bound `> 0`, Holm-adjusted Wilcoxon significant, LOSO stable.
- **`FR2` (modelled efficiency, disclosed as delivered information at matched modelled energy):** `R <= 0.80`, bootstrap upper bound `< 1`, Holm-adjusted Wilcoxon on `η` significant, LOSO stable, and `E(F) <= 1.05 × E(C)`, where `E` is total modelled inference energy over the `40` test seeds and `C` is the control attaining `min(Q(S), Q(T))` (Section 6).
- **PRIMARY PASS:** `FR0` and both `FR1` and `FR2` jointly on the same `40` seeds, with joint LOSO stability.
- **`FR3` (secondary, `F` vs `L`):** the same accuracy and efficiency criteria against `L`: `A(F) − A(L) >= +0.05` with paired bootstrap lower bound `> 0`; `Q(F) <= 0.80 × Q(L)` with ratio upper bound `< 1`; `E(F) <= 1.05 × E(L)`; and LOSO stability under the same recomputation rules. Its accuracy and efficiency Wilcoxon tests form their own separate Holm family at family-wise one-sided `α = 0.025` (Section 6). For `FR3`, the comparison control is always `L`, in place of `C`. `FR3` never rescues the primary. If the primary passes and `FR3` fails, the result is reported as not separated from locality or sparsity.
- **`B`:** context only. Report `B`'s accuracy at held-back depth-3 validation and at held-out depths `4–6`, and its delivered bits and modelled energy, alongside the other arms. `B` does not enter `FR1`, `FR2`, `FR3` or the floor and ceiling rules. `B` can never make the assay invalid or affect any verdict through its accuracy.

### Precedence

1. `ASSAY INVALID / INCONCLUSIVE`: `FR0` fails.
2. `INCONCLUSIVE — RANGE`: floor, held-out accuracy `< 0.20` for all three of `F`, `S` and `T`; or ceiling, `> 0.95` for all three. If only one or two are past a cut-off, the run proceeds to the normal rules.
3. `FALSIFIED`: validity passes and (upper bound of `Delta` `< +0.02`, or lower bound of `R` `>= 0.95`, or `F`'s pooled `Bits` is `0`). Kill switch.
4. `PRIMARY PASS`: `FR1` and `FR2` both pass, jointly, with joint LOSO stability.
5. `INCONCLUSIVE` (middle zone): validity passes but the result is neither pass nor falsified, including `Delta` in `[+0.02, +0.05)`, `R` in `(0.80, 0.95)`, intervals straddling boundaries, or one primary gate passing while the other fails.

### Kill switch and no rescue

- A falsified primary is permanently closed for this design, with no retuning.
- No post-failure change to task, depths, metric, thresholds, arms or seeds can alter a verdict. Inconclusive outcomes require a new protocol, fresh seeds, a Dove audit and Jessica's explicit yes.
- Any deviation is logged in a **DEVIATIONS** section of the PF-J29 results `README.md`, with its exact scope and reason, and is reported alongside the results. A deviation can never turn a failure or invalid assay into a pass.

---

## 8. Confounds & Alternative Explanations

- **Unlearnable task:** addressed by the pilot, which must pass both its training-depth bar and its held-out floor check before calibration.
- **Leakage from the pilot held-out check:** the check is confined to pilot seeds `21001–21005`, is pass/fail on the `0.20` floor only, and occurs after the budget has been chosen; its per-arm results cannot be used for any design choice.
- **Unmatched resources or tuning:** matching checks and identical `15`-trial grids. These matching requirements apply to every arm, including `B`.
- **Context arm trainability:** whether `B` learns the task does not affect `FR0`, the pilot or any verdict. `B` could invalidate the assay only through a protocol mismatch (parameters, data, order, training steps or tuning trials). If `B` performs poorly, the report says so and notes that `B` provides a weak context comparison for that run.
- **Static control losing the sequence:** `T` still receives each relation input, though earlier inputs decay in its leaky state.
- **Memorisation:** the `205` held-back depth-3 validation queries per seed are never trained on, so tuning, the pilot training-depth bar and `FR0` measure composition rather than recall of training queries. Held-out sequences at depths `4–6` are longer than any training sequence. Training, held-back validation and held-out queries are checked for overlap, and any overlap makes the assay invalid. The gap between the training-fit diagnostic and held-back validation accuracy is reported as a memorisation diagnostic only.
- **Shortcut learning:** distractors drawn from the query's own truncated and extended sequences (Section 4.4), randomised correct slot, answer-frequency check, and diagnostic shortcut predictors.
- **Alternative explanations:** locality or sparsity (`FR3`), regularisation, and effective depth, as in PF-J28. A pass does not exclude every alternative.

---

## 9. Decisions for Jessica

- Jessica accepted the initial draft, including its training depths `1–3` and held-out depths `4–6`, the pilot bars `0.50` and `0.175`, the pilot budgets and fixed pilot setting, the `15`-trial grid, and the proposed seed ranges and `STREAM_BASE = 2310000`.
- Jessica approved Draft revision 2, which removes `B` from the `FR0` accuracy requirement while keeping its parameter, data, training-step and tuning matching requirements.
- Jessica approved Draft revision 3, which fixes the gaps found in the re-audit of Draft revision 2.
- **Awaiting Dove re-audit:** this Draft revision 3. No other new decision is introduced by this revision.

---

## 10. Not Claimed

Proof of Patterned Flow; evidence about the brain as a natural engine; that the PF-J29 task is learnable before the pilot shows it; that organised flow uses less energy than the controls; equivalence between modelled and measured energy; proximity to the Landauer limit; reopening, rescoring or rescue of PF-J28 or any earlier study; or generalisation beyond the tested nonbiological system and task.
