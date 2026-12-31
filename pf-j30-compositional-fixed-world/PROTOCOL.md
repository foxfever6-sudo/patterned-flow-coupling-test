# PF-J30 Protocol (Draft): Compositional Fixed-World Sequential Reasoning — Organised Flow vs Shuffled, Static & Local Controls on Held-Out Multi-Hop Reasoning (Modelled Joules per Bit)

**Status:** Protocol (revision 2) — committed pre-code; pilot-gated: awaiting Jessica's explicit yes before any code or learnability pilot; no code, no seeds generated, no run.

**Draft revision 1 (2026-12-31) changelog:** incorporates Jessica's acceptance of all seven design choices (`1B`, `2A`, `3A`, `4A`, `5A`, `6A`, `7A`) as the single frozen design, removes all open options and pending markers, converts Section 11 into a decision record, and adds minor editorial clarifications (lexicographic sequence ordering, `K = 8` masking on `train_d1` for `T`, unweighted item-mean batch loss). No substantive change beyond the seven accepted choices.

**Draft revision 2 (2026-12-31) changelog:** Jessica approved the B1 diagnostic fix and the M1 defaults.
- **B1 (`D2`):** at intermediate steps, `D2` reports full `32`-way accuracy only (chance `0.03125`); `K = 8`-masked intermediate-step accuracy is removed. The classification thresholds are restated as `>= 0.35` (compositional) and `< 0.15` (memorisation), full `32`-way. One shared closed-form ridge probe `W = (XᵀX + λI)⁻¹XᵀY` (`λ = 1e-2`, unpenalised intercept column, one-hot `32`-dimensional targets) is fit once per arm and seed on the final-trained network's training hidden states `(x_t, e_t)`, pooled across all steps `t = 1..k` of all training queries, including each training query's trained final step, and is evaluable at every step `t = 1..5` of the held-out queries. `D2` is not applicable to `B`.
- **M1 (`D3`, `D4`, `D6`):** pins `SC_err_agree` as `N/A` when `n_err = 0`, lowest-index argmax ties, and `B`'s zero-padded depth-1 input (`D3`); `K = 8` accuracy, `N/A` for any depth with `A(k) = 0`, and an `N/A` slope when fewer than two depths remain (`D4`); lowest-entity-index majority ties, and tag `17` consumed in the order predictor (a), then (b), then (c), with `val_d3_sys` in sorted order before `heldout_d4..d6` in drawn order (`D6`).
- No other change from Draft revision 1.

**Governance:** Draft only. Nothing in this draft authorises code, a commit, a push, a pilot, calibration, a test, or any seed generation. Order: Dove read-only pre-code audit of revision 1 → Jessica's explicit yes (after any blockers are resolved) → implementation and learnability pilot only → pilot result committed → if the pilot passes, calibration → final pre-test freeze → single confirmatory test. Each stage needs Jessica's explicit yes.

**Motivation, Tested Claim & Firewall:**
- **Testable hypothesis:** Patterned Flow is a serious, testable hypothesis and is not treated as proven. PF-J30 tests whether, in a nonbiological recurrent network trained on a fixed relational world designed to favour compositional relation learning over path memorisation, an organised-flow sparse topology (`F`) achieves higher accuracy and higher delivered information per unit of modelled inference energy (lower modelled joules per bit) on held-out longer compositions (depths `4–6`) than degree-matched shuffled (`S`), static-recurrence (`T`) and local-ring (`L`) controls.
- **Standalone test & firewall:** PF-J30 is a fresh, standalone pre-registered test with fresh seeds and a fresh `STREAM_BASE`. It does not reopen, rescore or rescue PF-J28, PF-J29 or any earlier study.

---

## 0. Lessons from PF-J28 and PF-J29

PF-J28 is cited from main commits `404ed23` (protocol, Amendment 2), `dad4f88` (code) and `ab145fc` (calibration freeze). PF-J29 is cited from main commits `bd6655c` (protocol, revision 3, blob `0426870`), `d37008e` (code) and `e85b0e6` (pilot results).

1. **PF-J28 stopped at calibration (`ASSAY INVALID` if tested):** every instance carried a fresh random graph as a `1,024`-dimensional input table; all arms stayed near chance `0.125` (`F 0.1506`, `S 0.1522`, `T 0.1506`, `L 0.1527`, `B 0.1426`). Test seeds `20201–20240` remain sealed and unused.
2. **PF-J29 stopped at the learnability pilot (`PILOT FAIL`):** on pilot seeds `21001–21005` (fixed `lr = 1e-3`, `wd = 0`, `1,025` pooled held-back depth-3 validation queries), no budget met either pilot bar (at least one of `F, S, T, L >= 0.50`; each of `F, S, T, L >= 0.175`):
   - `20,000` steps: `F 0.2595`, `S 0.2624`, `T 0.1161`, `L 0.2615`, `B 0.1493` (reported only).
   - `50,000` steps: `F 0.2937`, `S 0.3073`, `T 0.1171`, `L 0.2839`, `B 0.1620` (reported only).
   - `100,000` steps: `F 0.3327`, `S 0.2917`, `T 0.1141`, `L 0.3083`, `B 0.1688` (reported only).
   - No runs diverged (`0 / 75`). Because no budget was selected, the depth `4–6` floor check was never run and tag `13` was never instantiated. Calibration seeds `21101–21110` and test seeds `21201–21240` remain sealed and unused.
3. **Training-fit diagnostic pinpointed memorisation:** on the `1,139` training queries (`5,695` pooled over `5` seeds), `F`, `S`, `L` and `B` hit `1.0000` at every budget, and `T` reached `0.8860` / `0.9519` / `0.9510`. The train–validation gap was `0.67–0.74` for `F/S/L` and `~0.84` for `T`.
4. **Diagnosis of two distinct failure modes (design diagnosis, not demonstrated):**
   - **Path memorisation in `F, S, L`:** with `12,432` parameters, `1,139` training queries (`71.9%` at depth 3), final-step-only loss and `wd = 0`, gradient descent memorised individual `(start, r_1, r_2, r_3) -> answer` trajectories rather than learning a shared, reusable one-step state transition `(e_t, r_{t+1}) -> e_{t+1}`.
   - **Structural inability of static control `T` to compose unseen depth-3 queries:** `T` freezes its recurrence at `x_1`, so for `t >= 2` its recurrent input `W x_1` never depends on `x_2`. `T` memorised `95.2%` of trained paths via readout combinations of `x_1` and decaying additive relation terms, yet scored `0.114–0.117` (at chance `0.125`) on unseen depth-3 queries.
5. **Seed separation:** PF-J30 does not reuse any seed or `STREAM_BASE` from PF-J28, PF-J29 or any earlier PF-J study.

---

## 1. Seed Ranges & RNG Firewall

**Status: declared, untouched until Jessica approves implementation and pilot execution.** No seeds have been generated and no RNG stream has been instantiated.

- **Fresh ranges (Decision 6A):**
  - Learnability pilot: `22001..22005` (`5` seeds).
  - Calibration and structural checks: `22101..22110` (`10` seeds; `22101` for calibration structural invariants; pre-pilot implementation self-checks use pilot seed `22001` only without instantiating tag `13`).
  - Paired confirmatory test: `22201..22240` (`n = 40`).
  - `STREAM_BASE = 2410000`; every stream uses `np.random.default_rng(2410000 + seed * 100 + tag)`, `1 <= tag <= 99`.
- **Full tag table:**
  - `1` `F` initial parameters; `9` `S` initial parameters; `10` `T` initial parameters; `11` `L` initial parameters; `5` `B` initial parameters.
  - `2` `F` organised-flow mask; `3` `S` rewiring; `4` `L` construction (deterministic, reserved, not drawn).
  - `12` fixed relational world of the seed (`4` permutations of `32` entities, drawn via `rng.permutation(32)` in relation order `0..3`).
  - `14` systematic holdout selection: `16` of the `64` length-3 relation sequences (enumerated in lexicographic order `(0,0,0)..(3,3,3)`) drawn uniformly without replacement, defining the `512` held-back depth-3 validation queries (`val_d3_sys`) per seed.
  - `6` training candidate sets for the `K = 8` training-fit evaluation (including `T`'s `train_d1` check), drawn first in sorted training-query order `(depth, start, relation_seq)`, followed by successive epoch permutations of the `2,176` training queries from the same continuously advanced stream.
  - `7` candidate sets for held-back depth-3 validation queries (`val_d3_sys`, sorted start-major `(start, relation_seq)`; pilot and calibration seeds).
  - `8` candidate sets for held-back depth-3 validation queries (`val_d3_sys`, sorted start-major `(start, relation_seq)`; confirmatory test seeds only).
  - `13` pilot held-out queries at depths `4–6` and their candidate sets (pilot seeds `22001–22005` only; instantiated **only** if Step 1 selects a budget; never calibration or confirmatory test seeds).
  - `15` answer-frequency shortcut baseline fallback predictions (confirmatory test seeds `22201–22240` only, after the final freeze).
  - `16` firewalled lookup/memorisation baseline (`D5`) uniform candidate fallback predictions (diagnostic only; never enters any gate).
  - `17` firewalled additional shortcut diagnostics (`D6`) tie-break/fallback predictions (diagnostic only; never enters any gate).
  - `20` confirmatory held-out queries at depths `4–6` and their candidate sets (confirmatory test seeds `22201–22240` only, after the final freeze). Tag `20` remains strictly confirmatory-only.
  - `21` paired bootstrap resampling (evaluated at seed `22101`: `2410000 + 22101 × 100 + 21 = 4,620,121`).
  - `22` hardware interleaving order (evaluated at seed `22201`: `2410000 + 22201 × 100 + 22 = 4,630,122`).
  - All other tags (`18–19`, `23–99`) are reserved; assigning one requires a pre-run amendment.
- **Envelope:** `4,610,101 .. 4,634,099` (seed `22001`, tag `1` to seed `22240`, tag `99`), strictly above PF-J29's envelope `4,410,101 .. 4,434,099` and PF-J28's `4,220,101 .. 4,234,099`.
- **Collision check (read-only, `git grep` on `origin/main` at `e85b0e6`):** the highest declared `STREAM_BASE` in the repository is PF-J29's `2310000`; `2410000` does not appear anywhere in the repository. The highest declared seed range is PF-J29's `21201–21240`; none of `22001–22005`, `22101–22110`, or `22201–22240` appears as a seed anywhere in the repository (regex matches in older CSVs occur only inside unrelated decimal metric values such as `0.22225`). No collision exists.
- Shared worlds, splits, queries and candidate sets are drawn once per seed and given identically to every arm.

---

## 2. Arms, Matching & Exact Counts

All five arms keep their PF-J28 / PF-J29 recurrent topologies and roles. The four recurrent arms `F`, `S`, `T` and `L` keep `N = 256` units and `2,944` nonzero recurrent weights; `B` remains a two-hidden-layer ReLU MLP. Dimensions reflect Decision 3A (`E = 32` entities, `R = 4` relations, `max_depth = 6`).

| Arm | Role | Definition |
|---|---|---|
| **`F`** | PRIMARY — organised flow | Leaky rate RNN, `N = 256`, `8` ordered modules of `32`; within-module density `0.25` (including self-connections), forward `m → m+1` density `0.125`, no backward edges; `2,944` nonzero recurrent weights. |
| **`S`** | PRIMARY control — shuffled | `F`'s mask rewired by `29,440` successful degree-preserving directed swaps (rejecting identity and duplicate-edge swaps; self-loops legal), fixed before training; trained from scratch. |
| **`T`** | PRIMARY control — static | Same shapes and mask as `F`; step `1` is identical to `F` from `x_0 = 0`; for `t >= 1`, recurrence is frozen to `x_1`: `x_{t+1} = (1 − α) x_t + α · tanh(W x_1 + U u_{t+1} + b)`, with `W x_1` recomputed each step. Trained from scratch. Under Decision 1B, `T`'s `>= 0.175` bar in the pilot and `FR0` condition 1 is checked on `train_d1`, while `T` stays fully active in `FR1`, `FR2` and the floor/ceiling rule. |
| **`L`** | SECONDARY control — local, no organised flow | Symmetric ring lattice on units `0..255`: `5` neighbours each side (`2,560`) plus symmetric distance-`6` chords for `i = 0..191` (`384`), total `2,944` nonzero weights; trained from scratch. |
| **`B`** | CONTEXT ONLY | Two-hidden-layer ReLU MLP on the concatenated query (width `105`). Never gated; exempt from the `±5%` operations rule, from pilot bars, and from the `FR0` accuracy requirement. Its accuracy is reported as context only. |

- **Dynamics of `F`, `S`, `L`:** `x_{t+1} = (1 − α) x_t + α · tanh(W x_t + U u_{t+1} + b)`, `α = 0.5`, `x_0 = 0`. A depth-`k` query runs exactly `k` steps; inference readout is taken from `x_k`.
- **Readout:** linear, from hidden state `x_t` (`256`) to `32` entity logits with bias. At inference/evaluation, logits at step `k` only are masked to the `K = 8` candidates.
- **Sparse `W` implementation:** stored as a dense `256 × 256` float32 tensor with structural zeros off-mask restored to `0` after each Adam step, as in PF-J29.
- **Initialisation:** as in PF-J29: tag stream draws dense `U` row-major (fan-in `36`), then nonzero `W` entries in row-major order of receiving units (fan-in = receiving unit's in-degree), then readout weights row-major (fan-in `256`), all float64 `Normal(0, SD = 1/fan_in)` cast to float32; biases `0`. `B` draws `W1, W2, W3` with fan-in `56, 105, 105`.
- **Matching rules:**
  - Parameters: every arm, including `B`, within `±1%` of `F`.
  - Operations per inference: `F`, `S`, `T` and `L` within `±5%` of `F`, compared at the same depth. `B` is exempt because it is context only and never gated; its count is reported.
  - Identical worlds, splits, queries, batch order, training steps and `15` tuning trials for every arm, including `B`. (Disclosed under Decision 2A: `F, S, T, L` receive per-step supervision across `t = 1..k` on each training query, while non-recurrent `B` receives final-step supervision only.)

### Parameter counts (`E = 32, R = 4`, `d_in = 36`)

| Component | Arithmetic | Count |
|---|---|---:|
| `U` (`256 × 36`) | `256 × 36` | `9,216` |
| Nonzero `W` | fixed mask | `2,944` |
| `b` | `256` | `256` |
| Readout weights (`32 × 256`) | `32 × 256` | `8,192` |
| Readout bias | `32` | `32` |
| **Total `F` (and `S, T, L`)** | `9,216 + 2,944 + 256 + 8,192 + 32` | **`20,640`** |

- `S`, `T` and `L`: `20,640` each, exact `0.000%` match by construction.
- `B` (input `32 + 6 × 4 = 56`, output `32`, two hidden layers of width `h`, biases on every layer):
  `P(h) = (56h + h) + (h² + h) + (32h + 32) = h² + 90h + 32`.
  - `h = 104`: `10,816 + 9,360 + 32 = 20,208` (`−432`, `−2.093%`, outside `±1%`).
  - `h = 105`: `11,025 + 9,450 + 32 = 20,507` (`−133`, **`−0.644%`**, inside `±1%`, closest).
  - `h = 106`: `11,236 + 9,540 + 32 = 20,808` (`+168`, `+0.814%`, inside `±1%`, farther).
  - **Chosen width:** `h = 105` (`20,507` parameters, `−0.644%` vs `F`).

### Counted MACs per inference (`E = 32, R = 4`)

Convention unchanged from PF-J28 / PF-J29: dense recurrent product `256 × 256 = 65,536` MACs per step; `U u_t` counted at every step (`256 × 36 = 9,216`); per step `65,536 + 9,216 = 74,752`; single final-step readout at inference `32 × 256 = 8,192`. Per-step supervision applies during **training only** and adds **zero** inference MACs.

| Depth `k` | `F, S, T, L` MACs (`k × 74,752 + 8,192`) | Relative to `F` |
|---:|---:|---:|
| `1` | `82,944` | `0%` |
| `2` | `157,696` | `0%` |
| `3` | `232,448` | `0%` |
| `4` | `307,200` | `0%` |
| `5` | `381,952` | `0%` |
| `6` | `456,704` | `0%` |

- `B` (`h = 105`): `56 × 105 + 105 × 105 + 105 × 32 = 5,880 + 11,025 + 3,360 = 20,265` MACs, independent of depth (`−75.6%` at depth `1` to `−95.6%` at depth `6` relative to `F`; reported, exempt from `±5%`).
- Modelled energy is computed per item at its own depth and summed; `F, S, T, L` have identical modelled energy on every split.

---

## 3. Learnability Pilot (Before Calibration or Any Freeze)

- **Purpose:** verify that the redesigned task elicits compositional relation learning (not mere path memorisation) on unseen depth-3 relation sequences, and that the primary arms are not all at the floor on held-out depths `4–6`, before touching any calibration or test seed.
- **Seeds:** pilot seeds `22001–22005` only (`5` seeds). Calibration seeds `22101–22110` and confirmatory test seeds `22201–22240` remain untouched during the pilot.
- **Fixed pilot setting & budgets (Decision 5A):** fixed `lr = 1e-3`, `wd = 1e-4` (no tuning in the pilot), at each budget in `{10,000; 25,000; 50,000}` steps. The three budgets are three separate trainings from the same initialisation and same `tag = 6` data-order prefix per `(arm, seed)`, not checkpoints of one run. Batch `128`.
- **Step 1 — Training-depth compositional bar (pooled over `5` pilot seeds):**
  1. At least one of `F`, `S`, `T` or `L` reaches pooled accuracy `>= 0.50` on `val_d3_sys` (`5 × 512 = 2,560` unseen depth-3 queries, `K = 8` masked).
  2. Under Decision 1B: each of `F`, `S` and `L` reaches pooled accuracy `>= 0.175` on `val_d3_sys` (`2,560` queries, `K = 8` masked), **and** `T` reaches pooled accuracy `>= 0.175` on depth-1 single-hop facts `train_d1` (`5 × 128 = 640` queries, `K = 8` masked using `tag = 6` candidate sets). `T`'s `val_d3_sys` accuracy is also reported.
  3. **`B` in the pilot:** reported only. `B` counts toward neither bar and does not enter the held-out floor check.
  4. **Budget selection:** choose the **smallest** listed budget meeting Step 1. No arm comparison, ranking or margin between arms is used for selection.
- **Step 2 — Held-out floor check (at the single budget chosen in Step 1 only; Decision 7A):**
  - Generate `1,000` pilot held-out queries per pilot seed using `tag = 13`: `334` at depth `4`, `333` at depth `5`, `333` at depth `6` (`5,000` pooled queries).
  - The pilot **fails** if **every one** of `F`, `S` and `T` scores `< 0.20` pooled across the `5,000` queries. If at least one of `F`, `S` and `T` scores `>= 0.20`, Step 2 passes. (Because this requires all three of `F, S, T` to be `< 0.20`, `T < 0.20` alone does not fail Step 2.)
  - Strict limits unchanged from PF-J29: pass/fail on the `0.20` floor only; never compares arms; never feeds into budget selection; tag `13` is never instantiated if Step 1 fails; per-arm floor-check numbers may never be used to choose a redesign.
- **Stop-for-redesign rule:** if no listed budget passes Step 1, or if Step 2 fails at the selected budget, PF-J30 **stops for redesign**. No other budget or pilot setting is tried. Calibration seeds `22101–22110` and test seeds `22201–22240` remain untouched.
- **Pilot diagnostics:** all memorisation vs composition diagnostics (`D1–D6`, Section 5) are computed and reported on pilot seeds at every budget (using `val_d3_sys`, plus depths `4–6` at the selected budget if Step 1 passes), for transparency only; they do not override Step 1 or Step 2.
- **Commitment:** pilot results, all budgets/arms, diagnostics and pass/fail outcome are committed and reported to Jessica before calibration begins.
- **Compute estimate:**
  - Pilot: `3 budgets × 5 arms × 5 seeds = 75` training runs (`2,125,000` total arm-steps).
  - Calibration: `5 arms × 15 trials × 10 seeds = 750` runs.
  - Confirmatory: `5 arms × 40 seeds = 200` runs.
  - Total: up to `1,025` training runs.
  - Empirical reference from PF-J29's pilot (`e85b0e6:results/summary.json`): `75` runs totalling `4,250,000` arm-steps took `3,669.7` seconds (`~61.2` min) on `4` workers (`~0.86` s per `1,000` arm-steps across the `4`-worker pool). PF-J30's `E = 32` adds `~8–11%` MACs per step plus intermediate readout projections during training, while `{10k, 25k, 50k}` halves total arm-steps; pilot wall-clock is estimated at roughly `35–50` minutes on `4` workers. No wall-clock is guaranteed.

---

## 4. Task Design: Compositional Relation Learning Over Memorisation

### 4.1 Design rationale (mechanism selection)

Five anti-memorisation designs were evaluated in Draft revision 0: M1 (per-step readout supervision + `E = 32` + systematic relation-sequence holdout + nonzero `wd`), M2 (final-step loss + depths `1–2` / grokking), M3 (`E = 64` final-step loss), M4 (multi-world in-context), and M5 (curriculum / noise). Jessica selected **M1** (Decisions 2A, 3A, 4A, 5A) because it directly pressures `x_t` into a single reusable entity basis across steps, adds zero parameters or inference MACs, preserves exact `F/S/T/L` matching and `K = 8` chance `0.125`, and blocks triple memorisation on validation.

### 4.2 Frozen task specification

- **World:** one fixed relational world per seed (`tag = 12`), shared by all arms and splits: `E = 32` entities and `R = 4` uniformly random **permutation** relations (`world[r, e]` = image of entity `e` under relation `r`). Not given as input.
- **Sequential input (`F, S, T, L`):** `36` dimensions per step:
  - step `1`: start entity one-hot (`32`) concatenated with relation `1` one-hot (`4`);
  - step `t` (`2 <= t <= k`): zeros (`32`) concatenated with relation `t` one-hot (`4`).
- **Context arm input (`B`):** start one-hot (`32`) plus `6` relation slots of `4` one-hot with zero padding (`24`), total `56` dimensions.
- **Training objective (Decisions 2A & 4A):**
  - For `F, S, T, L`: apply the shared linear readout `z_t = W_out x_t + b_out` (`32` logits) at **every step** `t = 1, ..., k` and minimise the mean full `32`-way cross-entropy against the true intermediate entities `e_1, ..., e_k`:
    `L_train = (1 / k) Σ_{t=1}^k CrossEntropy_32(z_t, e_t)`.
  - For `B`: minimise `CrossEntropy_32(z_k, e_k)` on the exact same training queries (disclosed asymmetry; `B` is non-recurrent and context-only).
  - Batch loss is the unweighted mean of `L_train` across the `128` items in the batch.
  - **Inference / evaluation (all splits, all arms):** read out at the **final step `k` only**, mask the `32` logits to the `K = 8` candidates, and take the candidate with the largest logit (ties broken by lowest candidate slot index). Exact match; chance `= 1 / 8 = 0.125`.
- **Candidates (`K = 8`, unchanged from PF-J29):** the correct entity plus `7` distractors drawn preferentially from (a) the entity reached by truncating the query's own relation sequence by its last step (depth `k − 1`, start entity when `k = 1`) and (b) the entities reached by extending the query's own sequence by one step with each of the `4` relations `0..3` (depth `k + 1`), excluding the correct answer and duplicates (at most `5` preferential distractors). Remaining slots (at least `2`) are filled uniformly without replacement from the remaining entities. Correct slot is uniform in `0..7`; distractors occupy remaining slots in preferential-then-fill order.
- **Systematic compositional split (`E = 32, R = 4`; Decision 3A):**
  - Distinct queries by depth (enumerated start-major `0..31`, then relation sequences in lexicographic order): depth `1` = `128`; depth `2` = `512`; depth `3` = `2,048` (`32 × 64`); depth `4` = `8,192`; depth `5` = `32,768`; depth `6` = `131,072`.
  - **Held-back depth-3 validation (`val_d3_sys`):** using `tag = 14`, choose **`16` of the `64`** lexicographically sorted length-3 relation sequences `(r_1, r_2, r_3)` uniformly without replacement (`25%`). Hold back **all `32` start entities** for those `16` relation sequences, giving **`512`** held-back depth-3 validation queries per seed (`5 × 512 = 2,560` pooled in pilot; `40 × 512 = 20,480` pooled in confirmatory). These `16` relation triples are **never seen for any start entity** during training, calibration or confirmatory training, and are never added back. Every single-hop fact (`128`) and every two-hop composition (`512`) is trained, so every held-back query is novel as a 3-hop path/sequence yet fully determined by trained hops.
  - **Training set:** the remaining **`2,176`** distinct queries: `128` at depth `1` + `512` at depth `2` + `1,536` at depth `3` (`48 × 32`). Sorted by `(depth, start, relation_seq)`.
  - **Confirmatory held-out depths `4–6`:** `3,000` queries per confirmatory seed (`1,000` per depth, drawn without replacement from the sorted list via `tag = 20`, depths `4, 5, 6` in order; within each depth, draw all queries first then candidate sets in drawn order; after the final freeze only).
  - **Pilot held-out depths `4–6`:** `1,000` queries per pilot seed (`334 / 333 / 333`, drawn without replacement via `tag = 13` in the same depth and candidate order, only if Step 1 selects a budget).
  - **Overlap check:** training, `val_d3_sys` and held-out depths `4–6` are verified pairwise disjoint with zero within-split duplicates; any overlap invalidates `FR0` condition 4.
- **Answer-frequency shortcut baseline (unchanged from PF-J29):** computed per confirmatory seed; preferred entity = most frequent correct answer among the `2,176` training queries (ties → lowest entity index `0..31`). On confirmatory held-out queries (depths `4, 5, 6` in drawn order), predict the preferred entity if present among the `8` candidates, else draw uniformly from `0..7` via `tag = 15`.

---

## 5. Firewalled Diagnostics: Separating Composition from Memorisation

All six diagnostics below are **reported only** and are **strictly firewalled**: they can never pass or fail `FR0–FR3`, rescue a failed primary, or alter any verdict.

- **`D1` — Train vs Held-Out Gap Split by Path Novelty:** report `K = 8` accuracy separately on `train_d1` (`128`), `train_d2` (`512`), `train_d3` (`1,536`), `val_d3_sys` (`512`, novel 3-hop relation sequences built from trained hops), and `heldout_d4 / d5 / d6` (novel lengths). Report the depth-3 novelty gap `G_d3 = acc(train_d3) − acc(val_d3_sys)`.
- **`D2` — Per-Step Linear Entity Probes (Intermediate State Decoding):** on unseen queries (`val_d3_sys` in pilot/calibration; `val_d3_sys` and `heldout_d4..d6` in confirmatory), freeze the final-trained network of each recurrent arm (`F`, `S`, `T`, `L`) and seed, extract hidden states `x_t` at each intermediate step `t = 1, ..., k − 1`, and report:
  1. *Zero-shot shared-readout probe:* apply the model's own frozen `W_out x_t + b_out` at step `t` to predict `e_t` (no probe fitting).
  2. *Shared closed-form ridge probe:* one probe per arm and seed, `W = (XᵀX + λI)⁻¹XᵀY`, with `λ = 1e-2`. Each row of `X` is a hidden state `x_t` (`256` dimensions) followed by an intercept column of ones; the intercept entry of `I` is `0`, so the intercept is unpenalised. Each row of `Y` is the one-hot `32`-dimensional target `e_t`. The probe is fit **once** on the training hidden states `(x_t, e_t)` of that final-trained network, pooled across **all steps `t = 1..k` of all `2,176` training queries, including each training query's trained final step `t = k`**. The same fitted probe is applied at every evaluated step, so it is evaluable at every step `t = 1..5` of the held-out queries (depths `4–6`). The predicted entity is the class with the largest score `Wᵀ[x_t; 1]`; score ties go to the lowest entity index.
  At intermediate steps, both probes are reported as **full `32`-way accuracy only** (chance `= 1/32 = 0.03125`); no `K = 8`-masked intermediate-step accuracy is computed or reported. `D2` is **not applicable to `B`**, which has no recurrent hidden states `x_t`.
- **`D3` — Compositional Self-Consistency:** on unseen queries `(e_0, r_1, ..., r_k)`, compute the network's iterated one-hop prediction `ê_0 = e_0`, `ê_t = argmax_{e in 0..31} z_1(ê_{t-1}, r_t)`. Report:
  1. `SC_match`: fraction of queries where the network's full-`32` depth-`k` prediction equals `ê_k`;
  2. `SC_err_agree`: among queries where `ê_k != e_k`, fraction where the depth-`k` prediction agrees with `ê_k`.
  - `z_1(ê, r)` is the `32` logits of the same trained network on the depth-1 query with start entity `ê` and relation `r`, read at step `1`. For `B`, that depth-1 input is the start one-hot (`32`) plus relation `r` in the first relation slot, with the other five relation slots zero-padded, as in `B`'s normal encoding.
  - Every `argmax` over the `32` entity logits (each `ê_t`, and the network's full-`32` depth-`k` prediction) breaks ties by choosing the lowest entity index.
  - `n_err` is the number of evaluated queries with `ê_k != e_k`. `SC_err_agree` is reported as `N/A` when `n_err = 0`.
  - Unseen queries are `val_d3_sys` in the pilot and calibration, and `val_d3_sys` and `heldout_d4..d6` in the confirmatory run. `SC_match` and `SC_err_agree` are reported separately for each of these sets.
- **`D4` — Depth-Accuracy Curve vs Independent-Hop Product Bound:** compare observed accuracy `A(k)` across `k = 1..6` against `p_1^k` (where `p_1 = acc(train_d1)`) and the depth-3 geometric continuation `A(3)^{k/3}`, reporting log-accuracy slope vs `k`.
  - All `D4` accuracies (`A(k)`, `p_1` and `A(3)`) are `K = 8` accuracies, consistent with the primary readout.
  - `A(1) = acc(train_d1)`, `A(2) = acc(train_d2)`, `A(3) = acc(val_d3_sys)`, and `A(4)`, `A(5)`, `A(6)` are the `K = 8` accuracies on `heldout_d4`, `heldout_d5` and `heldout_d6`. In the pilot, depths `4–6` exist only at the selected budget after Step 1 passes.
  - The log-accuracy slope is the ordinary-least-squares slope of `ln A(k)` against `k` (natural logarithm) over the depths used.
  - Any depth with `A(k) = 0` is omitted from the log-slope and reported as `N/A`. If fewer than two depths remain, the slope is `N/A`.
- **`D5` — Pure Lookup / Memorisation Baseline (`M_mem`):** non-parametric lookup table returning the exact answer for every query in the `2,176` training set (`1.000` train accuracy) and a uniform draw from the `K = 8` candidates (`tag = 16`, expected `0.125`) for any unseen query. Anchors the exact signature of pure memorisation.
- **`D6` — Shortcut Baselines:** the primary answer-frequency shortcut baseline (`tag = 15`, gated in `FR0` condition 2), plus firewalled diagnostic majority-class predictors trained on (a) start entity only, (b) last relation only, and (c) `(start, last_relation)` (tie-breaks/fallbacks via `tag = 17`), evaluated on `val_d3_sys` and `heldout_d4..d6`.
  - Each predictor is computed separately per seed from that seed's `2,176` training queries. For a query, the predictor's preferred entity is the most frequent correct answer among the training queries that share the predictor's key: (a) the start entity, (b) the last relation, (c) the pair `(start, last_relation)`. Majority ties in training go to the lowest entity index.
  - If the preferred entity is one of the query's `8` candidates, the predictor predicts it; otherwise it draws one candidate uniformly from the `8` candidate slots using `tag = 17`. If a key never occurs among the training queries, the predictor draws one candidate uniformly from the `8` candidate slots using `tag = 17`. Predictions are scored by `K = 8` exact match.
  - Tag `17` is consumed in the order predictor (a), then (b), then (c). Within each predictor, `val_d3_sys` is evaluated in sorted start-major `(start, relation_seq)` order first, then `heldout_d4..d6` in drawn order (depths `4`, `5`, `6`). One `tag = 17` stream per seed is advanced continuously across this order. Held-out depths `4–6` are included only where they have been generated.

### Pre-registered diagnostic classification (descriptive only)

| Pattern | Pre-registered criteria (per arm, pooled over seeds) |
|---|---|
| **Compositional** | `val_d3_sys >= 0.50` **AND** `G_d3 <= 0.25` **AND** held-out depth-4 accuracy `>= 0.35` **AND** `D2` intermediate probe accuracy at `t = 1, 2` on `val_d3_sys` `>= 0.35` (full `32`-way) **AND** `D3` `SC_match >= 0.50`. |
| **Memorisation** | `train_d3 >= 0.85` **AND** (`val_d3_sys < 0.35` [`G_d3 >= 0.50`] **OR** pooled held-out depths `4–6 < 0.20` **OR** `D2` intermediate probe accuracy on `val_d3_sys` `< 0.15` (full `32`-way)). *(Note: PF-J29's pilot fell cleanly here: `train = 1.000`, `val_d3 = 0.26–0.33`, `G_d3 = 0.67–0.74`.)* |
| **Inconclusive / mixed** | Any outcome meeting neither the Compositional nor the Memorisation criteria (e.g., partial generalisation `0.35 <= val_d3_sys < 0.50`, or high `val_d3_sys` with low linear probe accuracy indicating nonlinear/unfactored representations). |

---

## 6. Training, Tuning & Calibration

- **Optimiser:** Adam (`β1 = 0.9`, `β2 = 0.999`, `ε = 1e-8`), batch `128`, float32, coupled L2 weight decay (`torch.optim.Adam(..., weight_decay=wd)`) on all trainable parameters, no gradient clipping, fixed steps = pilot-selected budget, no early stopping.
- **Batches, wrapping & padding:** mixed-depth batches from successive epoch permutations of the `2,176` training queries (`tag = 6`); end-of-epoch remainder wraps cleanly into the next shuffled epoch so every batch has `128` items. Batches are padded to the longest depth in the batch with `36`-dimensional zero vectors; loss and readout ignore padded steps after each item's own depth `k`. Evaluation batches group items by depth `k`.
- **Non-finite / diverged runs (unchanged from PF-J29):** any NaN/Inf in loss, parameter, gradient or output logit stops training for that run; it scores accuracy `0` and bits `0` on every split (energy still counted, `η = 0`) and is never rerun or dropped. In confirmatory test, `> 4` of `40` diverged seeds for any primary arm (`F, S, T`) fails `FR0` condition 4; `<= 4` (and any number for `L`) are retained at `0`; `B` non-finite runs are reported only.
- **Tuning grid (identical `15` trials for every arm, including `B`; Decision 5A):** `lr ∈ {1e-4, 3e-4, 1e-3, 3e-3, 1e-2}` × `wd ∈ {0, 1e-4, 1e-3}` = `15` trials per arm.
- **Tuning objective:** mean accuracy on `val_d3_sys` (`512` queries/seed, `K = 8` masked) averaged equally over calibration seeds `22101–22110` only. Ties: lower `lr`, then lower `wd`.
- **Edge rule (unchanged):** grid-edge selections (`lr ∈ {1e-4, 1e-2}` or `wd ∈ {0, 1e-3}`) are reported prominently; they do not change the verdict or permit grid expansion/retuning.
- **Calibration freeze:** code hash, pilot budget, selected hyperparameters, calibration between-seed SDs and `n = 40` power check (reported only), energy constants and analysis plan are frozen and committed before any confirmatory held-out query (`tag = 20`) is generated.

---

## 7. Bits, Modelled Energy & Statistics (Carried Over Unchanged)

Carried over **unchanged** from PF-J28 Amendment 2 (`404ed23`) and PF-J29 revision 3 (`bd6655c`):

- **Bits:** `K = 8`, chance `= 0.125`; `b = log2(8) − H_b(e) − e · log2(7)`, clipped to `0` for `e >= 0.875`; `Bits = 3,000 × b` on confirmatory held-out depths `4–6`; `η = Bits / E >= 0`.
- **Primary energy (modelled):** `E = 4.6 pJ × n_MAC + 5 pJ × n_read + 5 pJ × n_write`, two reads and one write per MAC (Horowitz, ISSCC 2014, 45 nm; `c_write = c_read = 5 pJ` is an assumption).
- **Energy-gate disclosure (unchanged from Amendment 2):** `F, S, T` and `L` have identical counted inference MACs and identical modelled inference energy per item by design, so `R` reduces to `ΣBits_C / ΣBits_F` and `E(F) <= 1.05 × E(C)` holds by construction. `FR2` tests delivered information (bits) at matched modelled energy, **not** an energy saving.
- **Secondary hardware energy:** CPU package energy via Intel RAPL (or AMD equivalent), fixed `performance` governor, batch `256`, interleaved arms (`tag = 22`), `5` repeats, idle subtracted; variation `(max − min) / median`; descriptive only, never gates (`> 10%` variation → `UNRELIABLE`; unavailable → `NOT MEASURED`).
- **Statistics (`n = 40` paired test seeds `22201–22240`):**
  - `A(X)` = mean exact accuracy across the `40` seeds at held-out depths `4–6`; `Delta = A(F) − max(A(S), A(T))`.
  - `Q(X) = ΣE / ΣBits` pooled over the `40` seeds; `C` = control attaining `min(Q(S), Q(T))` (tie → `S`); `R = Q(F) / Q(C)`.
  - Better control reselected inside every bootstrap resample and every LOSO subset, separately for accuracy and efficiency.
  - **Bootstrap:** `10,000` paired whole-seed resamples restarting `np.random.default_rng(4620121)` for each analysis (including each LOSO subset); type-7 linear interpolation for `2.5%` and `97.5%` percentile bounds; zero-`Bits` `F` resamples ordered as worst possible `R`, propagating to any interpolated endpoint with nonzero weight.
  - **Hypothesis tests & multiplicity:** one-sided paired Wilcoxon signed-rank tests (Pratt zeros, average-rank ties, exact p-value only without ties/zeros else normal approximation with continuity correction); each primary gate uses the larger of its two control p-values. Holm correction across `FR1` and `FR2` at family-wise one-sided `α = 0.025` (`0.0125`, then `0.025`). `FR3` (`F` vs `L`) uses its own separate Holm family across its accuracy and efficiency tests at `α = 0.025`.
  - **LOSO:** recompute all `40` leave-one-seed-out subsets (point estimates, restarted bootstrap, Wilcoxon, Holm); **joint LOSO** requires `FR1` and `FR2` to pass jointly on every one of the `40` subsets.
  - **Zero pooled bits:** `F` pooled `Bits = 0` → `R` undefined, `FR2` fails (and triggers `FALSIFIED` under Precedence 3); control pooled `Bits = 0` with `F > 0` → pairwise ratio `0`.

---

## 8. Gates, Precedence & Kill Switch (Carried Over Unchanged Apart From Accepted 1B)

### `FR0` — Assay validity (evaluated FIRST)

`FR0` passes only if all four conditions hold:
1. **Above-chance validity (Decision 1B; `B` excluded — `B` is context-only and can never invalidate `FR0`):**
   - Each of `F`, `S` and `L` is above chance on `val_d3_sys` (`40 × 512 = 20,480` queries, `K = 8` masked): pooled accuracy `>= 0.175`, one-sided exact binomial `p < 0.001` against `0.125`, and at least `36 / 40` seeds individually `> 0.125` (at least `65 / 512`).
   - For `T`, the same above-chance bar (`>= 0.175`, one-sided exact binomial `p < 0.001` against `0.125`, and at least `36 / 40` seeds individually `> 0.125`, i.e., at least `17 / 128`) is evaluated on depth-1 single-hop facts `train_d1` (`40 × 128 = 5,120` queries, `K = 8` masked using `tag = 6` candidate sets), while `T`'s `val_d3_sys` accuracy is reported transparently.
2. **Shortcut baseline at chance (unchanged):** answer-frequency shortcut baseline pooled accuracy on confirmatory held-out depths `4–6` (`120,000` queries) lies within `[0.105, 0.145]` (band only; no binomial test).
3. **Matching (unchanged):** parameters within `±1%` of `F` for all five arms including `B`; inference operations within `±5%` for `F, S, T, L` only; identical worlds, splits, queries, order, training steps and `15` tuning trials for all five arms including `B`.
4. **Split integrity & numerical health (unchanged):** no tag `20` before freeze; no depth `4–6` generation on calibration seeds; tag `13` on pilot seeds only after Step 1 passes; zero overlap across train / `val_d3_sys` / held-out and zero within-split duplicates; none of `F, S, T` has `> 4 / 40` non-finite test seeds (`B` non-finite runs reported only).

If `FR0` fails: **`ASSAY INVALID / INCONCLUSIVE`**, no kill switch, no claim.

### Primary & Secondary Gates (Unchanged; Evaluated Only If `FR0` Passes)

- **`FR1` (accuracy):** `Delta >= +0.05` at held-out depths `4–6`, bootstrap LB `> 0`, Holm-adjusted Wilcoxon significant, LOSO stable.
- **`FR2` (modelled efficiency — delivered information at matched modelled energy):** `R <= 0.80`, bootstrap UB `< 1`, Holm-adjusted Wilcoxon on `η` significant, LOSO stable, and `E(F) <= 1.05 × E(C)`.
- **`PRIMARY PASS`:** `FR0`, `FR1` and `FR2` jointly on the same `40` seeds, with joint LOSO stability.
- **`FR3` (secondary, `F` vs `L`):** `A(F) − A(L) >= +0.05` (LB `> 0`), `Q(F) <= 0.80 × Q(L)` (UB `< 1`), `E(F) <= 1.05 × E(L)`, separate Holm family at `α = 0.025`, LOSO stable. Never rescues the primary.
- **`B`:** context only; never enters `FR0` accuracy, `FR1–FR3`, or floor/ceiling.

### Precedence (Unchanged from PF-J28 Amendment 2)

1. **`ASSAY INVALID / INCONCLUSIVE`:** `FR0` fails.
2. **`INCONCLUSIVE — RANGE`:** floor, held-out accuracy `< 0.20` for **all three** of `F, S, T`; or ceiling, `> 0.95` for **all three** of `F, S, T`.
3. **`FALSIFIED`:** validity passes and (bootstrap UB of `Delta < +0.02`, or bootstrap LB of `R >= 0.95`, or `F`'s pooled `Bits = 0`). **Kill switch.**
4. **`PRIMARY PASS`:** `FR1` and `FR2` both pass jointly with joint LOSO stability.
5. **`INCONCLUSIVE` (middle zone):** validity passes, neither pass nor falsified (including `Delta ∈ [+0.02, +0.05)`, `R ∈ (0.80, 0.95)`, straddling intervals, or only one of `FR1, FR2` passing).

### Kill Switch & No Rescue (Unchanged)

- A falsified primary is permanently closed for this design, with no retuning.
- No post-failure change to task, depths, metric, thresholds, arms, diagnostics or seeds can alter a verdict. Inconclusive outcomes require a new protocol, fresh seeds, a Dove audit and Jessica's explicit yes.

---

## 9. Confounds & Alternative Explanations

- **Path memorisation vs genuine composition:** directly targeted by systematic relation-sequence holdout (`val_d3_sys`), per-step supervision (Decision 2A), enlarged world (`E = 32`, Decision 3A), nonzero weight decay (Decision 5A), and audited by firewalled diagnostics `D1–D6`.
- **Static control `T` inability to compose:** addressed by Decision 1B; `T` remains an active primary control in `FR1`, `FR2`, and the floor/ceiling rule so `F` must still beat `max(S, T)` and `min(Q(S), Q(T))`.
- **Stepwise supervision scaffold scope:** any positive result under Decision 2A is explicitly scoped to recurrent networks trained with per-step readout supervision, not to unassisted final-step-only emergence.
- **Unmatched resources, shortcutting, pilot leakage, locality/sparsity (`FR3`):** mitigated identically to PF-J29.

---

## 10. Not Claimed

Proof of Patterned Flow; evidence about the brain as a natural engine; that PF-J30 is learnable before the pilot demonstrates it; that organised flow uses less energy than controls; equivalence between modelled and measured hardware energy; proximity to the Landauer limit; reopening, rescoring or rescue of PF-J28, PF-J29 or any earlier study; or generalisation beyond the tested nonbiological system, training objective and task.

---

## 11. Decisions recorded (Jessica, Dec 31, 2026)

Jessica accepted all seven recommendations from Draft revision 0; no design options remain open:

- **1B:** `T` is checked at `>= 0.175` on `train_d1` (`K = 8` masked) in the pilot and `FR0` condition 1, while staying fully active in `FR1`, `FR2` and the floor/ceiling rule; `F, S, L` are checked at `>= 0.175` on `val_d3_sys`.
- **2A:** Per-step training supervision through the shared readout for `F, S, T, L`; `B` is trained on the final step only (disclosed).
- **3A:** `E = 32` entities, `R = 4` permutations, with `16 / 64` three-hop relation sequences held out for all `32` start entities (`512` `val_d3_sys`, `2,176` training queries; `F/S/T/L = 20,640` params, `B` width `105 = 20,507`).
- **4A:** Full `32`-way cross-entropy training loss, with `K = 8` preferential-distractor masking applied at evaluation (chance `0.125`).
- **5A:** Pilot at fixed `lr = 1e-3`, `wd = 1e-4`; pilot budgets `{10,000; 25,000; 50,000}` steps; calibration grid `lr ∈ {1e-4, 3e-4, 1e-3, 3e-3, 1e-2}` × `wd ∈ {0, 1e-4, 1e-3}` (`15` trials).
- **6A:** Pilot seeds `22001–22005`, calibration `22101–22110`, test `22201–22240`, `STREAM_BASE = 2410000` (verified unused across the repo at `e85b0e6`).
- **7A:** Held-out depth `4–6` floor check in the pilot is carried over unchanged (fails only if all three of `F, S, T < 0.20` pooled).
