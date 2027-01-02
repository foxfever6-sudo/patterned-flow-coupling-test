# PF-J32 Protocol: Redesign Following PF-J31 Learnability-Pilot Floor Failure — Directed Local Ring-Flow vs Locality-Matched Symmetric, Ring-Lattice & Shuffled Controls (Modelled Joules per Bit)

**Status:** Protocol (revision 1): pre-code; pushed with Jessica's explicit yes (protocol only); no code, no seeds generated, no run.

**Author:** Jessica Fox, Independent Researcher (ORCID: [0009-0009-1770-8260](https://orcid.org/0009-0009-1770-8260)).  
**AI assistance credit:** Protocol drafting, repository verification and mathematical checks were carried out with AI research assistants (including Dove) under Jessica Fox's direction. No AI system is presented as a human author.  
**Date:** 1 January 2027  
**Proposed target folder (upon PI approval to push):** `pf-j32-locality-vs-flow-redesign/`  
**Audit status (honest labelling):** All protocol, pre-code and code audits in this workflow to date are **AI-only, with no human auditor**. Jessica Fox (PI) decides conformance classification (for example, exploratory/non-conformant vs conformant if an independent human auditor is engaged).

**Governance:** Pre-registration protocol draft only. Nothing in this document authorises code, a commit, a push, a pilot, calibration, a test, or any seed generation. Required stage order: (1) PI review and explicit yes to freeze and push this protocol → (2) read-only pre-code protocol audit (GO/NO-GO) → (3) Jessica's explicit yes to write code → (4) **independent code audit (separate from the implementer's self-check, GO/NO-GO)** → (5) Jessica's explicit yes to run the learnability pilot only → (6) pilot results committed → (7) if the pilot passes, Jessica's explicit yes for calibration → (8) calibration freeze committed → (9) Jessica's explicit yes for the single confirmatory test. **Every stage requires Jessica's explicit yes.**

**Motivation, Tested Claim & Strict Firewall:**
- **Testable hypothesis:** Patterned Flow is a serious, testable hypothesis and is never treated as proven. PF-J32 retains the scientific question of PF-J31: whether, in a nonbiological leaky rate recurrent neural network trained with per-step readout supervision on a fixed relational world, **directed organised local ring-flow** (`F_dir`) improves held-out multi-hop sequential composition (depths `4–6`) and delivered information per modelled joule **above and beyond local wiring structure and degree uniformity** — specifically beating a stage- and distance-matched symmetric local control (`L_sym`), a uniform symmetric ring lattice (`L_ring`), and a degree-matched global shuffle (`S`).
- **Standalone test & firewall:** PF-J32 is a fresh, standalone pre-registered study with fresh seeds (`24001–24005`, `24101–24110`, `24201–24250`) and a fresh `STREAM_BASE = 2610000`. It does not reopen, rescore or rescue PF-J31, PF-J30, PF-J29, PF-J28 or any earlier study.
- **PF-J31 Pilot Firewall Statement (strictly enforced):** Under Jessica Fox's instruction and PF-J31 Protocol §3 ("per-arm floor numbers may never be used to redesign PF-J31"), the drafter **did not open, read, grep or parse any file under `pf-j31-locality-vs-flow/results/` and did not open or read the post-pilot `pf-j31-locality-vs-flow/README.md`** (at commit `00572514e68d7d539b32493ab65e5f4d0d479260`). No PF-J31 per-arm pilot numbers were viewed or compared. Every redesign choice in PF-J32 is driven solely by the binary fact of the PF-J31 Step 2 floor failure, PF-J31's disclosed operational deviations, PF-J31's pre-code audit notes, and published PF-J30 (`807089b`, Paper 18 DOI `10.5281/zenodo.25880539`) baseline facts.

---

## 0. Background: PF-J30 Audit, PF-J31 Pilot Floor Failure, and PF-J32 Redesign Rationale

### 0.1 Source Commit Pins (Addressing PF-J31 Pre-Code Audit Note N4)

Every carried-over convention and historical fact in this protocol is pinned to an exact repository commit on `origin/main`:
- **PF-J30 frozen protocol:** `83da0f577a2693868ffa1abff735a5ad663bec44` (`PROTOCOL.md` blob `df1f9b225faccbf324f67b18c9c708bf12ab290c`, SHA-256 `6ae572d34dc7743cfd63c0d21bc22e09e1808648ceed9bf582dc165196feec9d`).
- **PF-J30 calibration freeze:** `ec2b204559f96f24a0ad90bc13b371643b28171b`.
- **PF-J30 confirmatory test results & task/diagnostic/statistics implementation:** `807089b9d96d8098274941a64d6f57015a7dc98b` (published as Paper 18, Zenodo DOI `10.5281/zenodo.25880539`).
- **PF-J30 README closeout:** `b76049d58d386896cf014e712636fc2b2cf7315e`.
- **PF-J31 frozen protocol & seed check:** `2b2f109a8838f7190a05dd2ef8fe81bba3f0df9f`.
- **PF-J31 mask-wiring & standalone-analysis code conventions:** `6260184386017925bf27b35c3cbba02361de1a2c` (`pf-j31-locality-vs-flow/src/pf_j31.py` and `src/analyze.py`).
- **PF-J31 pilot closeout commit (not opened under firewall; verified only by `git diff --name-only 6260184 00572514`):** `00572514e68d7d539b32493ab65e5f4d0d479260`.

### 0.2 Summary of Published PF-J30 Confirmatory Results (`807089b`)

1. **Verdict:** `INCONCLUSIVE` (middle zone); `kill_switch = false`; `floor = false`, `ceiling = false`.
2. **Assay validity (`FR0`) PASSED** on all four conditions (`shortcut = 0.12425` within `[0.105, 0.145]`, `n_overlap_checked = 40`, `0` non-finite runs across `200` test runs); firewalled `D1–D6` classified `F, S, L` as Compositional and `T, B` as Memorisation.
3. **Confirmatory held-out depths `4–6` (`n = 40` seeds `22201–22240`, `120,000` queries/arm, chance `0.125`):**
   - `L` (ring lattice, no organised flow): `A(L) = 0.314142`, pooled `Bits = 21,332.109646`.
   - `F` (8-module acyclic flow): `A(F) = 0.302858`, pooled `Bits = 19,178.610508`.
   - `S` (degree-matched global shuffle): `A(S) = 0.264442`, pooled `Bits = 12,262.987005`.
   - `T` (static recurrence): `A(T) = 0.117500`; `B` (context-only MLP): `A(B) = 0.078650`.
   - `FR1` FAIL: `C = S`, `Delta = +0.038417`, 95% CI `[+0.031050, +0.045800]` (below `+0.05` bar); `FR2` PASS: `R = 0.639410`, 95% CI `[0.590427, 0.693895]` at identical modelled energy `E = 0.898351 J` (hardware `NOT MEASURED`); `FR3` FAIL: `L` beat `F` (`Delta_L = −0.011283`, 95% CI `[−0.018734, −0.003383]`; `R_L = 1.112287`, 95% CI `[1.029995, 1.198420]`).
   - Calibration (`ec2b204`): `F, S, L` all sat at the upper `lr` edge (`lr = 1e-2, wd = 1e-4`) after PF-J30's pilot selected `25,000` steps.

### 0.3 PF-J31 Pilot Outcome (Allowed Facts Only) and Redesign Mapping

Under the strict firewall, PF-J32 uses **only** the following four facts from PF-J31:
1. Step 1 (training-depth compositional bar on `val_d3_sys`, requiring `>= 0.50` for at least one primary arm and `>= 0.175` for all four primary arms) passed and selected the **smallest** listed budget, **`10,000` steps**, at fixed `lr = 1e-3, wd = 1e-4`.
2. Step 2 failed: at that single `10,000`-step budget, **all four primary arms (`F_dir, L_sym, L_ring, S`) scored below the `0.20` pooled held-out floor at depths `4–6`** (chance `0.125`). Under PF-J31's stop-for-redesign rule, PF-J31 stopped; calibration and test seeds were never touched.
3. All `75` pilot runs completed with `0` non-finite values and no runtime crash.
4. Disclosed PF-J31 operational/process issues: (a) pre-pilot static mask checks ran on all five pilot seeds `23001–23005` instead of `23001` only, instantiating tags `2, 3, 5`; (b) pilot deviations were logged to pilot files rather than the `test_*` files named in PF-J31 §9; (c) no independent code audit ran before the pilot (only the implementer's self-check); and (d) PF-J31 was labelled *"exploratory and non-conformant, with no human auditor (pre-code and code audits were AI-only)"*.

| PF-J31 Failure / Audit Finding | PF-J32 Redesign Change & Floor-Failure Justification (Zero Arm Comparison) |
|---|---|
| **1. Premature budget lock-in by Step 1:** PF-J31 picked the smallest budget (`10,000` steps) crossing `0.50` on `val_d3_sys` and tested Step 2 at that budget alone, never floor-checking `25,000` or `50,000` steps even though depth-3 systematic accuracy emerges earlier than depth `4–6` extrapolation. | **Drop `10,000` steps; use pilot budgets `{25,000; 50,000}` with sequential joint Step 1 + Step 2 selection:** check `25,000` first, and if it fails Step 1 or Step 2, check `50,000`. Select the **smallest** budget passing **both** Step 1 and Step 2. Never compares arms. |
| **2. Low Step 1 `val_d3_sys` bar (`>= 0.50` / `>= 0.175`):** Crossing `0.50` on depth 3 leaves a per-hop error rate too high to sustain `>= 0.20` across unseen depths `4–6`. | **Raise Step 1 bar to `>= 0.70` (at least one primary arm) and `>= 0.35` (all four primary arms)** on pooled `val_d3_sys` (`2,560` queries), ensuring depth-3 composition is consolidated before evaluating depth `4–6` extrapolation. |
| **3. Low fixed pilot `lr = 1e-3`:** In published PF-J30 calibration (`ec2b204`), `lr = 1e-3` was an order of magnitude below the converged `lr = 1e-2` regime, slowing convergence at fixed pilot budgets. | **Raise fixed pilot learning rate to `lr = 3e-3, wd = 1e-4`:** an interior point of the widened calibration grid `{3e-4, 1e-3, 3e-3, 1e-2, 2e-2, 3e-2}` that had `0` diverged runs in PF-J30 (`ec2b204`). |
| **4. Task depths (`4–6`) and arm set:** PF-J30 (`807089b`) already achieved `0.264–0.314` on depths `4–6` at `25,000` steps; PF-J31 only failed Step 2 at `10,000` steps / `lr = 1e-3`. | **Keep held-out depths `4–6` and all five arms (`F_dir, L_sym, L_ring, S, F_mod`) unchanged** to preserve exact comparability and variance-planning validity with PF-J30. (If PF-J32's pilot still fails Step 2 at `25,000` and `50,000` steps with `lr = 3e-3`, shortening the held-out band to depths `4–5` is the pre-identified next redesign lever.) |
| **5. Pre-code audit note N1 (`F_dir` vs `L_sym` geometry):** `F_dir` and `L_sym` differ in undirected neighbourhood size (`20` vs `12`) and directed shortest-path length (`15.6000` / diam `31` vs `8.1020` / diam `16`). | **Disclose explicitly in §2 and §10**; never claim `F_dir` vs `L_sym` varies "only direction". |
| **6. Pre-code audit note N3 (`S` and `F_mod` RNG wiring):** Unspecified draw order/index mapping in PF-J31 protocol text. | **Pin exact `F_mod` (`tag = 2`) and `S` (`tag = 3`) algorithms in §2**, matching `6260184:pf-j31-locality-vs-flow/src/pf_j31.py`. |
| **7. Pre-code audit note N5 & PF-J31 logging deviation:** PF-J31 §9 named only `test_*` files and did not specify a failed-analysis rerun rule. | **Require stage-appropriate unified deviation logging** (`pilot_*`, `calibration*`, `test_*`, plus `README.md`) and an **explicit standalone `analyze.py` rerun policy** (§9). |
| **8. PF-J31 pre-pilot check & missing independent code audit:** Static checks ran on all five pilot seeds; no independent code audit ran before the pilot. | **Restrict pre-pilot static checks to pilot seed `24001` only (never `tag = 13`)** or non-study scratch seeds (§1, §9), and **require an independent code audit (GO/NO-GO) before the pilot** (§9). |

---

## 1. Seed Ranges & RNG Firewall

**Status: declared, untouched until Jessica approves protocol freeze, code, independent code audit, and pilot execution.** No code exists, no seeds have been generated and no RNG stream has been instantiated.

- **Fresh ranges (exact integer lists):**
  - **Learnability pilot (`5` seeds):** `24001, 24002, 24003, 24004, 24005`.
  - **Calibration and structural checks (`10` seeds):** `24101, 24102, 24103, 24104, 24105, 24106, 24107, 24108, 24109, 24110` (`24101` for calibration structural invariants).
  - **Paired confirmatory test (`n = 50` seeds):** `24201, 24202, 24203, 24204, 24205, 24206, 24207, 24208, 24209, 24210, 24211, 24212, 24213, 24214, 24215, 24216, 24217, 24218, 24219, 24220, 24221, 24222, 24223, 24224, 24225, 24226, 24227, 24228, 24229, 24230, 24231, 24232, 24233, 24234, 24235, 24236, 24237, 24238, 24239, 24240, 24241, 24242, 24243, 24244, 24245, 24246, 24247, 24248, 24249, 24250`.
  - **`STREAM_BASE = 2610000`**; every RNG stream uses `np.random.default_rng(2610000 + seed * 100 + tag)`, `1 <= tag <= 99`.
- **Pre-pilot static-check seed rule (resolving PF-J31's pre-pilot deviation):**
  - Pre-pilot implementation and static mask/invariant self-checks are permitted on **pilot seed `24001` only** (instantiating at most tags `1, 2, 3, 5, 6, 7, 9, 10, 11, 12, 14`; **never** `tag = 13`).
  - Pre-pilot checks must **never** instantiate any stream for pilot seeds `24002–24005`, calibration seeds `24101–24110`, or confirmatory test seeds `24201–24250`.
  - Unit tests or static mask verification using non-study scratch seeds (outside `24001–24250`, with a non-study `STREAM_BASE`) are permitted freely. Any instantiation of a reserved study seed outside its authorised stage is a protocol deviation and must be logged.
- **Full tag table (identical tag semantics to PF-J31):**
  - `1` `F_dir` initial parameters; `9` `S` initial parameters; `10` `L_sym` initial parameters; `11` `L_ring` initial parameters; `5` `F_mod` initial parameters.
  - `2` `F_mod` 8-module organised-flow mask; `3` `S` degree-preserving rewiring of `F_dir`; `4` deterministic masks (`F_dir, L_sym, L_ring`, reserved, not drawn).
  - `12` fixed relational world of the seed (`4` permutations of `32` entities, drawn via `rng.permutation(32)` in relation order `0..3`).
  - `14` systematic holdout selection: `16` of the `64` length-3 relation sequences (lexicographic order `(0,0,0)..(3,3,3)`) drawn uniformly without replacement, defining the `512` held-back depth-3 validation queries (`val_d3_sys`) per seed.
  - `6` training candidate sets for the `K = 8` training-fit evaluation (sorted training-query order `(depth, start, relation_seq)`), followed by successive epoch permutations of the `2,176` training queries from the same continuously advanced stream.
  - `7` candidate sets for `val_d3_sys` (sorted start-major `(start, relation_seq)`; pilot and calibration seeds only).
  - `8` candidate sets for `val_d3_sys` (sorted start-major `(start, relation_seq)`; confirmatory test seeds only).
  - `13` pilot held-out queries at depths `4–6` and their candidate sets (pilot seeds `24001–24005` only; instantiated **only** after at least one listed budget passes Step 1; never calibration or confirmatory test seeds).
  - `15` answer-frequency shortcut baseline fallback predictions (confirmatory test seeds `24201–24250` only, after the final freeze).
  - `16` firewalled lookup/memorisation baseline (`D5`) uniform candidate fallback predictions (diagnostic only; never enters any gate).
  - `17` firewalled additional shortcut diagnostics (`D6`) tie-break/fallback predictions (diagnostic only; never enters any gate).
  - `20` confirmatory held-out queries at depths `4–6` and their candidate sets (confirmatory test seeds `24201–24250` only, after the final freeze). Strictly confirmatory-only.
  - `21` paired bootstrap resampling (evaluated at seed `24101`: `2610000 + 24101 × 100 + 21 = 5,020,121`).
  - `22` hardware interleaving order (evaluated at seed `24201`: `2610000 + 24201 × 100 + 22 = 5,030,122`).
  - All other tags (`18–19`, `23–99`) are reserved; assigning one requires a pre-run amendment.
- **RNG envelope:** `5,010,101 .. 5,035,099` (seed `24001`, tag `1` to seed `24250`, tag `99`), strictly above PF-J31's envelope `4,810,101 .. 4,835,099`, PF-J30's `4,610,101 .. 4,634,099`, PF-J29's `4,410,101 .. 4,434,099`, and PF-J28's `4,220,101 .. 4,234,099`.
- **Collision check (read-only on `origin/main` at `6260184`, confirmed unchanged outside PF-J31 results/README at `00572514`; full log in `SEED_CHECK.md`):** across all `348` tracked pre-pilot files, the highest existing `STREAM_BASE` is PF-J31's `2510000` and the highest existing seed range is PF-J31's `23201–23250`. `2610000` and `5010101–5035099` have `0` matches; none of `24001–24005`, `24101–24110`, or `24201–24250` appears as a seed anywhere in the repository (the only `9` non-decimal occurrences of `240xx–242xx` are unrelated metric values on three PF-J30 seeds in `pf-j30-compositional-fixed-world/results/`). **Zero collision.**
- Shared worlds, splits, queries and candidate sets are drawn once per seed and given identically to every arm.

---

## 2. Arms, Matching, Pinned Wiring Conventions & Exact Counts

All five arms are leaky rate RNNs with `N = 256` units, `nnz(W) = 3,072` nonzero recurrent weights (`mask[dst, src] = 1`), `E = 32` entities, `R = 4` relations and `max_depth = 6`. All four primary arms (`F_dir, L_sym, L_ring, S`) have **exact uniform `k_in = k_out = 12`** and `0` self-loops, eliminating degree heterogeneity and zero-fan-in units by construction.

| Arm | Role | Topology & Exact Pinned Definition |
|---|---|---|
| **`F_dir`** | **PRIMARY — directed local ring-flow** | `32` ordered stages of `8` units on a ring (`stage(i) = i // 8`, `pos(i) = i % 8`, unit index `8s + p`). Each unit `(s, p)` receives: (a) `4` deterministic intra-stage local edges from `(s, (p + j) mod 8)` for `j ∈ {1, 2, 6, 7}`, and (b) `8` deterministic **forward** inter-stage edges from all `8` units of stage `((s − 1) mod 32, q)` for `q ∈ {0..7}`. Exact `k_in = k_out = 12`, `nnz(W) = 3,072`, `0` self-loops, `1,024` intra-stage + `2,048` forward + `0` backward edges (100% forward inter-stage flow). |
| **`L_sym`** | **PRIMARY control — stage- & distance-matched symmetric local ring** | Exact same `32 × 8` ring geometry. Each unit `(s, p)` receives: (a) the **exact same `4`** intra-stage edges `(s, (p + j) mod 8)`, `j ∈ {1, 2, 6, 7}`, and (b) `4` forward edges from `((s − 1) mod 32, (p + j) mod 8)` **plus** `4` backward edges from `((s + 1) mod 32, (p + j) mod 8)` for `j ∈ {0, 1, 4, 7}`. Because `-J mod 8 = J`, `mask == mask.T` (100% symmetric, zero net flow). Exact `k_in = k_out = 12`, `nnz(W) = 3,072`, `0` self-loops, `1,024` intra-stage + `1,024` forward + `1,024` backward edges. |
| **`L_ring`** | **PRIMARY control — uniform symmetric ring lattice** | Direct uniform-degree counterpart to PF-J30's `L` arm. Each unit `i ∈ {0..255}` receives edges from `(i ± d) mod 256` for `d ∈ {1, 2, 3, 4, 5, 6}`. `mask == mask.T` (100% symmetric, zero net flow). Exact `k_in = k_out = 12`, `nnz(W) = 3,072`, `0` self-loops. |
| **`S`** | **PRIMARY control — degree-matched global shuffle (pinned per N3)** | Starts from `F_dir`'s mask (`mask[dst, src] = 1`). Build initial edge list `edges` of `3,072` pairs `(src, dst)` via `dst, src = np.nonzero(mask)` (C-order: increasing `dst`, then increasing `src`). Using `rng = make_rng(seed, 3)`, execute `30,720` (`10 × 3,072`) successful swaps (hard attempt cap `3,072,000 = 100 × 30,720`). Each attempt draws `i = int(rng.integers(0, 3072))` then `j = int(rng.integers(0, 3072))`; reject if `i == j`, or `a == c` or `b == d` (identity swap), or `mask[d, a] == 1` or `mask[b, c] == 1` (duplicate edge), or `a == d` or `c == b` (self-loop), where `edges[i] = (a, b)` and `edges[j] = (c, d)`. On acceptance, replace `(a, b), (c, d)` with `(a, d), (c, b)` in `mask` and `edges`. Fixed before training. Exact `k_in = k_out = 12`, `nnz(W) = 3,072`, `0` self-loops. |
| **`F_mod`** | **SECONDARY bridge arm — 8-module acyclic organised flow (pinned per N3)** | Continuity bridge to PF-J30's `F` arm, scaled to `nnz(W) = 3,072`. `8` ordered modules of `32` units, module `m` occupying `[32m, 32(m+1))`. Using `rng = make_rng(seed, 2)`: **first**, for `m = 0..7` in ascending order, draw `chosen = rng.choice(1024, size=272, replace=False)`, setting `mask[32m + chosen // 32, 32m + chosen % 32] = 1` (self-loops legal as in PF-J30; `8 × 272 = 2,176`); **second**, for `m = 0..6` in ascending order, draw `chosen = rng.choice(1024, size=128, replace=False)`, setting `mask[32(m+1) + chosen // 32, 32m + chosen % 32] = 1` (`7 × 128 = 896`, `0` backward edges). Total `3,072` exact. Never rescues the primary. |

- **Explicit graph-geometry disclosure (addressing PF-J31 pre-code audit note N1):**
  - `F_dir` and `L_sym` are strictly matched on `N = 256`, `nnz(W) = 3,072`, `k_in = k_out = 12`, `0` self-loops, `32 × 8` stage geometry, intra-stage wiring, and stage-distance distribution (`4` edges at stage distance `0`, `8` at stage distance `1`).
  - However, replacing reciprocal inter-stage edges (`4` forward + `4` backward in `L_sym`) with unidirectional inter-stage edges (`8` forward + `0` backward in `F_dir`) **necessarily** changes two companion graph properties:
    1. **Undirected neighbourhood size:** every unit in `F_dir` touches **`20`** distinct units (`4` intra-stage + `8` incoming from `s − 1` + `8` outgoing to `s + 1`), whereas every unit in `L_sym` and `L_ring` touches **`12`** distinct units (because every edge is reciprocal).
    2. **Directed shortest-path geometry:** verified exactly on the deterministic masks, mean directed shortest path length / diameter is **`15.6000` / `31`** for `F_dir`, **`8.1020` / `16`** for `L_sym`, and **`11.1294` / `22`** for `L_ring` (all pairs reachable, `0` unreachable pairs).
  - Accordingly, any performance difference between `F_dir` and `L_sym` reflects **directed inter-stage ring flow together with its accompanying non-reciprocal neighbourhood and path-length geometry** — **never** "direction alone in isolation". No report or paper from PF-J32 may claim that `F_dir` and `L_sym` differ "only" in direction.
- **Dynamics (all five arms):** `x_{t+1} = (1 − α) x_t + α · tanh(W x_t + U u_{t+1} + b)`, `α = 0.5`, `x_0 = 0`. A depth-`k` query runs `k` steps; inference readout is taken from `x_k`.
- **Readout:** linear from `x_t` (`256`) to `32` entity logits with bias. At inference/evaluation, logits at step `k` only are masked to the `K = 8` candidates.
- **Sparse `W` implementation:** dense `256 × 256` float32 tensor with off-mask zeros restored after each Adam step, pinned to PF-J30 (`807089b`) and PF-J31 (`6260184`).
- **Initialisation & zero-fan-in policy:** tag stream draws dense `U` row-major (`fan_in = 36`), then nonzero `W` entries row-major by receiving unit `i` (`fan_in = in_degree(i)`), then readout weights row-major (`fan_in = 256`), all float64 `Normal(0, SD = 1/fan_in)` cast to float32; biases `0`. **Explicit zero-fan-in rule:** if any unit `i` in a random mask (`F_mod`) has `in_degree(i) == 0`, row `i` of `W` remains all zeros, `0` RNG draws are consumed for that row, and **no exception is raised**. (All four primary arms have `in_degree(i) = 12` by construction.)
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

## 3. Redesigned Learnability Pilot (Before Calibration or Any Freeze)

- **Purpose:** verify that the five uniform-`3,072` recurrent arms achieve consolidated compositional relation learning on `val_d3_sys` **and** sit above the `0.20` held-out floor at depths `4–6`, and select the smallest listed training budget satisfying **both** gates before touching any calibration or test seed.
- **Seeds:** pilot seeds `24001–24005` only (`5` seeds). Calibration seeds `24101–24110` and confirmatory test seeds `24201–24250` remain untouched.
- **Fixed pilot setting & budgets (redesigned after PF-J31 floor failure):**
  - Fixed **`lr = 3e-3, wd = 1e-4`** (no tuning in the pilot; interior point of the widened calibration grid, replacing PF-J31's `lr = 1e-3`).
  - Candidate budgets: **`{25,000; 50,000}`** steps (dropping `10,000` steps, which failed PF-J31's Step 2 floor; keeping PF-J30's working `25,000`-step budget and `50,000` steps). Two separate trainings from the same initialisation and same `tag = 6` data-order prefix per `(arm, seed)`. Batch `128`.
- **Step 1 — Training-depth compositional bar (pooled over `5` pilot seeds, `2,560` `val_d3_sys` queries, `K = 8` masked; evaluated at each budget in `{25,000; 50,000}`):**
  1. At least one of the four primary arms (`F_dir, L_sym, L_ring, S`) reaches pooled `val_d3_sys` accuracy **`>= 0.70`** (raised from PF-J31's `0.50`).
  2. Each of the four primary arms (`F_dir, L_sym, L_ring, S`) reaches pooled `val_d3_sys` accuracy **`>= 0.35`** (raised from PF-J31's `0.175`). (`F_mod` is reported for transparency and does not gate Step 1.)
- **Step 2 — Sequential held-out floor check (evaluated in ascending budget order `25,000 → 50,000` only among budgets passing Step 1):**
  - If **neither** budget passes Step 1, **stop immediately** (`tag = 13` is never instantiated).
  - Otherwise, generate `1,000` pilot held-out queries per pilot seed via `tag = 13`: `334` at depth `4`, `333` at depth `5`, `333` at depth `6` (`5,000` pooled queries).
  - Check candidate budgets that passed Step 1 in **strict ascending order (`25,000` first; `50,000` only if `25,000` failed Step 1 or failed Step 2)**:
    - A budget **passes Step 2** iff **at least one** of the four primary arms (`F_dir, L_sym, L_ring, S`) scores **`>= 0.20`** pooled on depths `4–6` (i.e., Step 2 **fails** at that budget iff all four primary arms score `< 0.20` pooled).
    - **Joint budget selection:** select the **smallest** budget in `{25,000; 50,000}` that passes **both** Step 1 and Step 2. If `25,000` passes both Step 1 and Step 2, `25,000` is selected and `50,000` is **not** evaluated on `tag = 13`.
  - **Strict firewall:** pass/fail on the `0.20` floor only; never compares, ranks, or uses margins between arms; `tag = 13` is never instantiated for any budget that failed Step 1; per-arm pilot floor numbers may never be used to redesign PF-J32 or any successor study.
- **Stop-for-redesign rule:** if no listed budget passes **both** Step 1 and Step 2, PF-J32 **stops for redesign**; calibration and test seeds remain untouched.
- **Pilot diagnostics:** `D1–D6` are computed and reported on pilot seeds at every budget on `train / val_d3_sys`, and at depths `4–6` only for any budget actually evaluated in Step 2, strictly firewalled.
- **Compute estimate:**
  - Pilot: `2 budgets × 5 arms × 5 seeds = 50` runs (`1,875,000` arm-steps — 11.8% fewer arm-steps than PF-J31's `2,125,000`).
  - Calibration: `5 arms × 18 trials × 10 seeds = 900` runs.
  - Confirmatory: `5 arms × 50 seeds = 250` runs.
  - Total: up to `1,200` runs. No wall-clock is guaranteed.

---

## 4. Task Design: Fixed-World Compositional Sequential Reasoning

Carried over **unchanged** from PF-J30 (`807089b`, where the task passed `FR0` assay validity and was classified as Compositional under firewalled `D1–D6` — addressing PF-J31 pre-code audit note N6 by avoiding "proven valid" wording), so that PF-J32 isolates the locality-vs-flow question without introducing task confounds:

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

All six diagnostics from PF-J30 (`807089b`) are carried over **unchanged** and remain **strictly firewalled** (descriptive only; can never pass, fail, rescue or alter `FR0–FR2`, `S1–S3` or any verdict):
- **`D1`:** Train vs held-out gap by depth (`train_d1/d2/d3`, `val_d3_sys`, `G_d3 = acc(train_d3) − acc(val_d3_sys)`, `heldout_d4/d5/d6`).
- **`D2`:** Per-step full `32`-way linear entity probes (chance `0.03125`) — (1) zero-shot frozen readout `W_out x_t + b_out`, and (2) one shared closed-form ridge probe `W = (XᵀX + λI)⁻¹XᵀY` (`λ = 1e-2`, unpenalised intercept) fit once per arm/seed on all training steps `t = 1..k` and evaluated on `t = 1..k−1` of unseen queries.
- **`D3`:** Compositional self-consistency (`SC_match`, `SC_err_agree`, `N/A` if `n_err = 0`, lowest-index ties).
- **`D4`:** Depth-accuracy curve `A(k)` (`K = 8`) vs `p_1^k` and `A(3)^{k/3}`, OLS slope of `ln A(k)` vs `k` (omitting any `A(k) = 0`, `N/A` if `< 2` depths remain).
- **`D5`:** Pure lookup/memorisation baseline `M_mem` (`tag = 16`).
- **`D6`:** Majority-class shortcut predictors by (a) start entity, (b) last relation, (c) `(start, last_relation)` (`tag = 17`, consumed in order (a) → (b) → (c), `val_d3_sys` sorted then `heldout_d4..d6` in drawn order).
- **Descriptive classification criteria:** identical to PF-J30 (`807089b`): Compositional / Memorisation / Inconclusive-mixed.

---

## 6. Training, Tuning & Calibration

- **Optimiser:** Adam (`β1 = 0.9`, `β2 = 0.999`, `ε = 1e-8`), batch `128`, float32, coupled L2 weight decay (`torch.optim.Adam(..., weight_decay=wd)`), no gradient clipping, fixed steps = pilot-selected budget (`25,000` or `50,000`), no early stopping.
- **Batches, wrapping & padding:** mixed-depth batches from successive epoch permutations (`tag = 6`), end-of-epoch wrap into next shuffled epoch, padded to longest depth in batch with `36`-dim zeros (ignored by loss/readout). Evaluation batches grouped by depth `k`.
- **Non-finite / diverged runs:** any NaN/Inf in loss, parameter, gradient or logit stops training for that run; it scores accuracy `0` and bits `0` on every split (energy still counted, `η = 0`) and is never rerun or dropped. In confirmatory test, `> 5` of `50` (`> 10%`) diverged seeds for any primary arm (`F_dir, L_sym, L_ring, S`) fails `FR0` condition 4; `<= 5` (and any number for secondary `F_mod`) are retained at `0`.
- **Widened tuning grid (identical `18` trials for all five arms):**
  - `lr ∈ {3e-4, 1e-3, 3e-3, 1e-2, 2e-2, 3e-2}` × `wd ∈ {0, 1e-4, 1e-3}` = **`18` trials per arm**.
  - Rationale (disclosed as informed by PF-J30 `ec2b204`): in PF-J30, `lr = 1e-4` was uncompetitive for every arm while `F, S, L` all sat at the upper edge `lr = 1e-2`; dropping `1e-4` and adding `2e-2, 3e-2` resolves the upper regime.
- **Tuning objective:** mean `val_d3_sys` accuracy (`512` queries/seed, `K = 8` masked) averaged equally over calibration seeds `24101–24110` only. Ties: lower `lr`, then lower `wd`.
- **Edge-handling rule (pre-specified):** any grid-edge selection (`lr ∈ {3e-4, 3e-2}` or `wd ∈ {0, 1e-3}`) is flagged prominently in `calibration.json` and the final report, together with the runner-up interior point and its validation gap. Edge selections **do not** authorise post-hoc grid expansion, retuning, or verdict changes.
- **Calibration freeze:** code hash, pilot budget, selected hyperparameters, calibration between-seed SDs, `n = 50` sensitivity check (reported only), energy constants and analysis plan are frozen and committed before any `tag = 20` query is generated.

---

## 7. Bits, Modelled Energy, Sample Size & Statistics

### 7.1 Bits and Modelled Energy (Unchanged)

- **Bits:** `K = 8`, chance `= 0.125`; `b = log2(8) − H_b(e) − e · log2(7)`, clipped to `0` for `e >= 0.875`; `Bits = 3,000 × b` per seed on confirmatory held-out depths `4–6`; `η = Bits / E >= 0`.
- **Primary energy (modelled):** `E = 4.6 pJ × n_MAC + 5 pJ × n_read + 5 pJ × n_write`, two reads and one write per MAC (Horowitz, ISSCC 2014, 45 nm; `c_write = c_read = 5 pJ` is an assumption). Per seed (`1,000` queries each at depths `4, 5, 6`, `1,145,856,000` MACs): `E_seed = 0.0224587776 J`; pooled across `n = 50` seeds: `E_total = 1.1229388800 J`, **identical across all five arms**.
- **Energy-gate disclosure:** because all five arms have identical counted inference MACs and identical modelled inference energy per item by design, `R = Q(F_dir) / Q(C_eff)` reduces identically to `ΣBits_{C_eff} / ΣBits_{F_dir}` and `E(F_dir) <= 1.05 × E(C_eff)` holds by construction. `FR2` tests **delivered information (bits) at matched modelled energy**, **not** an energy saving and **not** measured hardware efficiency.
- **Secondary hardware energy:** CPU package energy via Intel RAPL (or AMD equivalent), fixed `performance` governor, batch `256`, interleaved arms (`tag = 22`), `5` repeats, idle subtracted; variation `(max − min) / median`; descriptive only, never gates (`> 10%` → `UNRELIABLE`; unavailable → `NOT MEASURED`). No hardware efficiency claim may be made unless measured reliably.

### 7.2 Sample Size & Power Justification (Disclosed as Planned from PF-J30 Only)

- **Chosen sample size:** `n = 50` paired confirmatory seeds (`24201–24250`, `150,000` held-out queries/arm).
- **Planning basis (explicitly disclosed):** variance planning uses **only** PF-J30's published paired between-seed standard deviations on the identical task (`807089b:results/test_scores.csv`, `n = 40`): `SD(F − S) = 0.024425` and `SD(F − L) = 0.024690`. No PF-J31 data entered sample-size planning.
- At `n = 50` with `SD ≈ 0.024690`, `SE ≈ 0.003492` and the 95% CI half-width is `≈ ±0.006844`:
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
- **Bootstrap:** `10,000` paired whole-seed resamples restarting `np.random.default_rng(5020121)` for each analysis (including each of the `50` LOSO subsets); type-7 linear interpolation for `2.5%` and `97.5%` percentile bounds; zero-`Bits` `F_dir` resamples ordered as worst possible `R`, propagating to any interpolated endpoint with nonzero weight.
- **Hypothesis tests & multiplicity:**
  - One-sided paired Wilcoxon signed-rank tests (Pratt zeros, average-rank ties, exact p-value only without ties/zeros else normal approximation with continuity correction).
  - For `FR1`, `p_FR1 = max(p_acc(F_dir vs L_sym), p_acc(F_dir vs L_ring), p_acc(F_dir vs S))` (intersection-union test: `F_dir` must significantly beat **every** primary control).
  - For `FR2`, `p_FR2 = max(p_eta(F_dir vs L_sym), p_eta(F_dir vs L_ring), p_eta(F_dir vs S))`.
  - Holm correction across `FR1` and `FR2` at family-wise one-sided `α = 0.025` (`0.0125`, then `0.025`).
- **LOSO:** recompute all `50` leave-one-seed-out subsets (point estimates, restarted bootstrap, Wilcoxon, Holm); **joint LOSO** requires `FR1` and `FR2` to pass jointly on all `50 / 50` subsets.
- **Zero pooled bits:** `F_dir` pooled `Bits = 0` → `R` undefined, `FR2` fails and triggers `FALSIFIED` under Precedence 3; a control's pooled `Bits = 0` with `F_dir > 0` → pairwise ratio `0`.
- **Planned secondary comparisons (separate Holm families at `α = 0.025`; strictly non-rescuing):**
  - **`S1` (Pure locality decomposition — no directed flow):** `L_sym vs S` and `L_ring vs S` (paired accuracy differences, 95% bootstrap CIs, `R`, one-sided Wilcoxon tests, separate Holm family across the `4` tests at `α = 0.025`).
  - **`S2` (Bridge to PF-J30's 8-module acyclic flow):** `F_dir vs F_mod` and `F_mod vs max(L_sym, L_ring, S)` (paired accuracy differences, 95% bootstrap CIs, `R`, one-sided Wilcoxon tests on accuracy and `η` — `4` tests in a separate Holm family at `α = 0.025`, using intersection-union `max` p-value across `{L_sym, L_ring, S}` for the `F_mod` vs best-control tests).
  - **`S3` (Per-control breakdown):** individual pairwise `F_dir vs L_sym`, `F_dir vs L_ring`, `F_dir vs S` reported with point estimates, 95% bootstrap CIs and Wilcoxon p-values.

---

## 8. Gates, Verdict Rules, Precedence & Kill Switch

### `FR0` — Assay Validity (Evaluated FIRST)

`FR0` passes if and only if **all four** conditions hold:
1. **Above-chance validity (uniform across all four primary arms `F_dir, L_sym, L_ring, S`):** on `val_d3_sys` (`50 × 512 = 25,600` queries, `K = 8` masked), each primary arm achieves pooled accuracy `>= 0.175`, one-sided exact binomial `p < 0.001` against `0.125`, and at least `45 / 50` seeds (`90%`) individually `> 0.125` (at least `65 / 512`). (`F_mod` is reported transparently and cannot invalidate `FR0`.)
2. **Shortcut baseline at chance:** answer-frequency shortcut baseline (`tag = 15`) pooled accuracy on confirmatory held-out depths `4–6` (`150,000` queries) lies within `[0.105, 0.145]` (band only; no binomial test).
3. **Matching:** parameters within `±1%` of `F_dir` (exact `0.000%`) and inference MACs within `±5%` of `F_dir` (exact `0.000%`) for all five arms; identical worlds, splits, queries, order, training steps and `18` tuning trials for all five arms.
4. **Split integrity & numerical health:** no `tag = 20` before freeze; no depth `4–6` generation on calibration seeds; `tag = 13` on pilot seeds only after Step 1 passes at a candidate budget; zero overlap across train / `val_d3_sys` / held-out and zero within-split duplicates across all `50` seeds; none of the four primary arms (`F_dir, L_sym, L_ring, S`) has `> 5 / 50` non-finite test seeds (`F_mod` non-finite runs reported only).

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
4. **`PRIMARY PASS`:** `FR0` passes, range check passes, Precedence 3 does not hold, AND `FR1` and `FR2` both pass jointly with `50 / 50` joint LOSO stability. *(Mathematically disjoint from Precedence 3: `FR1` requires `Delta >= +0.025` ⇒ `UB(Delta) >= +0.025 >= +0.015`, and `FR2` requires `R <= 0.88` and `ΣBits(F_dir) > 0` ⇒ `LB(R) <= 0.88 < 0.95`.)*
5. **`INCONCLUSIVE` (narrow middle zone):** `FR0` passes, range check passes, and neither Precedence 3 nor Precedence 4 holds (e.g., `Delta ∈ [+0.015, +0.025)` with straddling CI, `R ∈ (0.88, 0.95)`, only one of `FR1 / FR2` passing, or a LOSO flip). *(No kill switch.)*

### Kill Switch & No-Rescue Rule

- **Kill switch:** if PF-J32 returns **`FALSIFIED`**, the claim that directed local organised flow outperforms locality- and degree-matched symmetric local controls in this fixed-world sequential composition architecture is **permanently closed** for this design, with no retuning, no threshold revision, and no rescue by secondary comparisons (`S1–S3`) or diagnostics (`D1–D6`).
- **No rescue:** no post-hoc change to task, depths, metric, thresholds, arms, diagnostics or seeds can alter a verdict. Any inconclusive outcome requires a new protocol, fresh seeds, an independent audit and Jessica's explicit yes.

---

## 9. Operational Policies: Stage-Appropriate Deviation Logging, Independent Code Audit, Crashes & Analysis Reruns

Directly resolving PF-J31 pre-code audit note N5 and PF-J31's pilot process findings:

1. **Stage-appropriate unified deviation logging:** every deviation at a stage must be appended identically to **all three** stage-appropriate records:
   - **Pilot stage:** `results/pilot_summary.json["execution_deviations"]`, `results/pilot_run_info.json["execution_deviations"]`, and `README.md`.
   - **Calibration stage:** `results/calibration.json["execution_deviations"]`, `results/calibration_run_info.json["execution_deviations"]`, and `README.md`.
   - **Confirmatory test stage:** `results/test_summary.json["execution_deviations"]`, `results/test_run_info.json["execution_deviations"]`, and `README.md` (carrying forward all prior-stage deviations for a complete ledger).
   A discrepancy between the stage's summary JSON and run-info JSON is a closeout audit blocker.
2. **Mandatory independent code audit before the pilot (and before any calibration or test code change):**
   - Before running the pilot, an **independent code audit** (separate from the implementer's own self-check) must review the committed code by commit hash and issue an explicit **GO / NO-GO** verdict, verifying: (a) exact `k_in = k_out = 12`, `nnz = 3,072`, and `0` self-loops on all four primary arms, (b) pinned `S` and `F_mod` RNG algorithms and zero-fan-in handling on `F_mod`, (c) exact Step 1 + sequential Step 2 pilot gate logic, (d) seed/tag firewall enforcement preventing pre-pilot checks outside seed `24001` (and blocking `tag = 13` on `24001` during pre-pilot checks), and (e) clean single-process execution of `src/analyze.py` on synthetic non-study data.
   - Until an independent human auditor is engaged, audits are labelled honestly as **AI-only, with no human auditor**.
3. **Analysis-script isolation & failed standalone analysis rerun policy:**
   - `src/analyze.py` must be a standalone, pure-read CLI script that reads cached scores/manifests from disk and never mutates or depends on module-level stage flags in `src/pf_j32.py`. Before running `analyze.py --stage <pilot|calibration|test>`, the runner writes a stage cache manifest (`results/<stage>_cache_manifest.json`) containing SHA-256 checksums of all checkpoint files and score CSVs for that stage.
   - **Failed analysis rerun rule:** if `src/analyze.py` crashes due to a runtime or IO error without modifying any score or checkpoint file, work halts immediately and reports the exact traceback and manifest hashes to Jessica. A **single** rerun of `src/analyze.py` on the unchanged, SHA-256-verified files is permitted **only** after Jessica's explicit yes (plus an independent code audit if `src/analyze.py` itself was modified), and must be disclosed in all three stage deviation records.
4. **Training crash & resume policy:** if a training run crashes before any held-out evaluation (`tag = 13` in pilot or `tag = 20` in test) or primary endpoint is computed, work halts immediately and reports the exact exception and cache state to Jessica. Resuming from cached checkpoints requires (a) Jessica's explicit yes, (b) an independently audited code fix if code changed, (c) SHA-256 verification of all retained checkpoints, and (d) full disclosure in `execution_deviations`. No seed is ever selectively rerun after inspecting any held-out score.

---

## 10. Confounds, Scope & Not Claimed

- **Confounds addressed:** locality/clustering (`L_sym`, `L_ring`), degree heterogeneity / source-module starvation (exact uniform `k_in = k_out = 12` across all primary arms), global sparsity (`S`), path memorisation (systematic holdout `val_d3_sys`, per-step supervision, `D1–D6`), shortcutting (`FR0` condition 2, `D6`), upper-`lr` grid-edge saturation (widened `18`-trial grid), and pilot premature budget lock-in (sequential joint Step 1 + Step 2 selection on `{25,000; 50,000}` at `lr = 3e-3`).
- **Remaining scope limits:** any result applies strictly to nonbiological `N = 256` leaky `tanh` RNNs trained with Adam and per-step readout supervision on `E = 32, R = 4` fixed permutation worlds; `F_dir` uses periodic ring flow (`32` stages) rather than acyclic flow (bridged via secondary arm `F_mod`); `F_dir` and `L_sym` differ in undirected neighbourhood size (`20` vs `12`) and directed shortest-path geometry (`15.6000` / diam `31` vs `8.1020` / diam `16`), so `F_dir vs L_sym` tests directed local ring flow together with its non-reciprocal geometry rather than "direction alone"; `FR2` measures delivered information at matched **modelled** energy, not measured hardware energy.
- **Not claimed:** proof of Patterned Flow; evidence about biological brains or consciousness; that PF-J32 is learnable before its pilot passes; that `F_dir` and `L_sym` differ only in direction; that organised flow uses less energy than controls; equivalence between modelled and measured hardware energy; proximity to the Landauer limit; reopening, rescoring or rescue of PF-J31, PF-J30 or any earlier study; or generalisation beyond the tested nonbiological system and task.
