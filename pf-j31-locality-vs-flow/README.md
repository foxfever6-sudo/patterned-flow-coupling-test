# PF-J31 — Disentangling Organised Flow from Local Wiring in Compositional Fixed-World Sequential Reasoning

**Status:** Code implemented against frozen `PROTOCOL.md` (revision 1, SHA-256 `9c0a3ac498fa79728f5c42640eab748bd263977d26eb613d1cfa0b6bf6f6bf6f`, commit `2b2f109a8838f7190a05dd2ef8fe81bba3f0df9f`). Jessica Fox approved **learnability pilot only** (seeds `23001–23005`). The pilot has not yet been run. Calibration seeds `23101–23110` and test seeds `23201–23250` remain sealed and unused. Tag `13` has not been instantiated. Tag `20` is not instantiated. The calibration and test stages are hard-disabled. Exploratory and non-conformant: code and pilot only, with no human auditor (pre-code and code audits were AI-only). Not a conformant pre-registered confirmatory study at this stage.

## Status qualification

Exploratory and non-conformant: code and pilot only, with no human auditor (pre-code and code audits were AI-only). Not a conformant pre-registered confirmatory study at this stage.

`PROTOCOL.md` and `SEED_CHECK.md` are unmodified.

## Purpose

PF-J31 is a standalone follow-up designed to resolve the ambiguity left by PF-J30 (`807089b`, Paper 18 DOI `10.5281/zenodo.25880539`), whose confirmatory verdict was **INCONCLUSIVE (middle zone)** and in which the symmetric local ring-lattice control `L` (no organised flow) beat the organised-flow arm `F` on held-out depth `4–6` accuracy (`L = 0.314142` vs `F = 0.302858`, `Delta_L = −0.011283`).

PF-J31 promotes local wiring controls to the **primary** comparison and matches degree and locality strictly:
- **`F_dir` (PRIMARY):** directed local ring-flow (`32 × 8` stages, `4` intra-stage + `8` forward edges, exact `k_in = k_out = 12`, `nnz(W) = 3,072`).
- **`L_sym` (PRIMARY control):** stage- and distance-matched symmetric local ring (same `4` intra-stage + `4` forward + `4` backward edges, exact `k_in = k_out = 12`, `nnz(W) = 3,072`, zero net flow).
- **`L_ring` (PRIMARY control):** uniform symmetric ring lattice (`d ∈ 1..6`, exact `k_in = k_out = 12`, `nnz(W) = 3,072`, zero net flow).
- **`S` (PRIMARY control):** degree-matched global shuffle of `F_dir` (`30,720` swaps, exact `k_in = k_out = 12`, `nnz(W) = 3,072`).
- **`F_mod` (SECONDARY bridge arm):** PF-J30's 8-module acyclic organised flow scaled to `nnz(W) = 3,072`.

All five arms have exact `20,768` parameters and identical counted inference MACs at every depth `1–6`.

`F_dir` and `L_sym` share `N`, `nnz(W)`, `k_in = k_out = 12`, zero self-loops, the `32 × 8` stage geometry, the same four intra-stage offsets `{1, 2, 6, 7}`, and the same stage-distance counts (`4` at distance `0`, `8` at distance `1`). They differ in inter-stage pair mapping: `F_dir` takes all `8` units of the previous stage; `L_sym` takes offsets `{0, 1, 4, 7}` from the previous stage and the same offsets from the next stage.

## Reserved Fresh Seeds

- **`STREAM_BASE`:** `2510000` (RNG envelope `4,810,101 .. 4,835,099`).
- **Pilot (`5` seeds):** `23001–23005` (approved for this learnability pilot).
- **Calibration (`10` seeds):** `23101–23110` (sealed).
- **Confirmatory test (`n = 50` seeds):** `23201–23250` (sealed).

## Contents

- `PROTOCOL.md` — Frozen pre-registration protocol (revision 1). Unmodified.
- `SEED_CHECK.md` — Seed and `STREAM_BASE` collision check. Unmodified.
- `src/pf_j31.py` — world, sequential encoding, five recurrent arms, matching, seed/tag firewall, firewalled diagnostics `D1–D6`, and the Section 3 pilot runner. Carried-over task/world/training/readout conventions are copied from `pf-j30-compositional-fixed-world/src/pf_j30.py` at commit `807089b9d96d8098274941a64d6f57015a7dc98b`.
- `src/analyze.py` — standalone pure-read pilot analysis. It does not import `pf_j31.py`.

## How to run (pilot only)

```bash
python3 pf-j31-locality-vs-flow/src/pf_j31.py --stage static-masks
python3 pf-j31-locality-vs-flow/src/pf_j31.py --stage invariants
python3 pf-j31-locality-vs-flow/src/pf_j31.py --stage pilot --workers 4
python3 pf-j31-locality-vs-flow/src/analyze.py
```

`--stage calibrate` and `--stage test` raise and exit. Calibration/test seeds and tags `8`, `15`, `20`, `21` and `22` raise if an RNG is constructed. Tag `13` raises until Step 1 selects a budget.

## Implementation conventions

These readings fill protocol under-specification. They do not change a frozen numeric threshold, seed range, bar, or gate. Carried-over source: `pf_j30.py` at `807089b9d96d8098274941a64d6f57015a7dc98b` (N4).

1. **World draws.** Tag `12` draws four permutations with `rng.permutation(32)` in relation order `0..3`. `world[r, e]` is the image of entity `e` under relation `r`. Copied from PF-J30.
2. **Tag `14` holdout.** The `64` length-3 relation sequences are enumerated in lexicographic order `(0,0,0)..(3,3,3)`. Tag `14` draws `16` indices uniformly without replacement via `rng.choice(64, size=16, replace=False)`. Held-back queries are sorted start-major `(start, relation_seq)`.
3. **Sorted query lists.** Distinct queries at a depth are enumerated start-major (`0..31`), then relation sequences in lexicographic order.
4. **Training set order.** The `2,176` training queries are sorted by `(depth, start, relation sequence)`. Tag `6` draws their candidate sets in that order, then draws successive epoch permutations from the same stream.
5. **Tag `7` order.** Candidate sets for the `512` `val_d3_sys` queries are drawn in sorted start-major `(start, relation_seq)` order.
6. **Preferential distractors.** Truncated entity first (the start itself at depth `1`), then the four one-step extensions in relation order `0..3`, skipping the correct entity and duplicates. Remaining slots filled by `rng.choice` without replacement. Correct slot is `rng.integers(0, 8)`.
7. **Padding token.** Mixed-depth batches pad to the longest depth with the `36`-dimensional zero vector. Loss and readout ignore padded steps after each item's own depth `k`.
8. **Per-step training loss.** Shared readout at every real step `t = 1..k`. `L_train` is the mean of the `k` full `32`-way cross-entropies. Batch loss is the unweighted mean across `128` items.
9. **Sparse `W`.** Dense `256×256` tensor; off-mask entries restored to zero after each Adam step. Counted MACs use the dense recurrent product.
10. **Initialisation order.** Tag stream draws dense `U` row-major (fan-in `36`), then nonzero `W` entries row-major by receiving unit (fan-in = in-degree), then readout weights row-major (fan-in `256`). Float64 normals cast to float32. `Normal(0, 1/fan_in)` means standard deviation `1/fan_in`. Biases are `0`. If `in_degree(i) == 0`, row `i` of `W` stays zero, no RNG draws are consumed for that row, and no exception is raised.
11. **`F_dir` / `L_sym` / `L_ring` masks.** Deterministic. Tag `4` is reserved and not drawn. `mask[dst, src] = 1`. Unit `i` has `stage = i // 8`, `pos = i % 8`.
12. **`S` swaps (N3).** Degree-preserving directed swaps copy PF-J30: the edge list is built from `np.nonzero(mask)` in C-order, stored as `(src, dst)` (increasing destination, then source). Two distinct edge indices are drawn with `rng.integers`. Identity swaps (`a=c` or `b=d`) and duplicate-edge swaps (`mask[d, a]` or `mask[b, c]`) are rejected. PF-J31 additionally rejects self-loop proposals (`a=d` or `c=b`). Successful swap replaces `(a,b)` and `(c,d)` with `(a,d)` and `(c,b)`. Attempt cap is `S_SWAPS * 100 = 3,072,000`. `S` rewires `F_dir`, not `F_mod`. Target is `30,720` successful swaps.
13. **`F_mod` draws (N3).** Module `m` occupies units `[m*32, (m+1)*32)`. Draw order: within-module samples for `m = 0..7` first (`rng.choice(1024, size=272, replace=False)`), then forward samples for adjacent pairs `m → m+1` for `m = 0..6` (`size=128`). Pair index `chosen` maps as row offset `chosen // 32`, column offset `chosen % 32`, matching PF-J30. Self-loops remain legal on `F_mod`.
14. **Separate budget trainings.** Each `(arm, seed, budget)` is a fresh training from the same initial parameters. Tag `6` is replayed from the start of the stream.
15. **Batch wrap.** If fewer than `128` queries remain in an epoch, those queries are kept, a new epoch is shuffled from the continuous tag-`6` stream, and the batch is completed from the start of the new epoch.
16. **Adam.** `torch.optim.Adam(..., weight_decay=wd)`, `β1=0.9`, `β2=0.999`, `ε=1e-8`, float32, no gradient clipping. Evaluation masks the `32` logits to the `K = 8` candidates. Logit ties take the lowest candidate slot.
17. **Pooled accuracy.** Total correct divided by total queries (`2,560` `val_d3_sys`; `5,000` floor-check queries).
18. **Non-finite runs.** NaN/Inf in loss, parameter, gradient or logit stops that run; it scores `0` and is not rerun.
19. **Structural self-check seed.** Pre-pilot / pilot implementation checks use pilot seed `23001` only and do not generate tag `13` until Step 1 selects a budget.
20. **Held-out sampling.** Tag `13` draws depths `4`, then `5`, then `6`. At each depth, queries are drawn without replacement from the sorted list, then candidate sets are drawn in that drawn order.
21. **Pilot setting.** Fixed `lr=1e-3`, `wd=1e-4`, batch `128`. No tuning. Step 1 uses the four primary arms; `F_mod` is reported only. Step 2 fails only if all four primary arms score `< 0.20` pooled.
22. **`D2`–`D6`.** Carried over from PF-J30, applied to all five recurrent arms. Classification is descriptive only.
23. **Analysis isolation.** `src/analyze.py` does not import `src/pf_j31.py`. A standalone analysis rerun requires disclosure.

## Pre-pilot implementation self-check

Before commit 1, `--stage static-masks` built masks for pilot seeds `23001–23005` and checked `nnz = 3,072`, `k_in = k_out = 12` on the four primary arms, `L_sym`/`L_ring` symmetry, no primary-arm self-loops, and `20,768` parameters. A section-by-section in-process check confirmed the RNG formula, seed lists, firewall refusals (via `assert_seed_allowed`, no RNG), MAC counts, and Step 1 gate logic on synthetic accuracies. No trial training runs were executed. Tag `13` was not instantiated. Calibration and test seeds were not touched.

## DEVIATIONS

Pre-pilot execution disclosure: before the PF-J31 code commit, static mask construction ran on pilot seeds `23001–23005`. That instantiated tag `2` (`F_mod` mask), tag `3` (`S` rewiring) and tag `5` (synthetic zero-fan-in `F_mod` initialisation) on those pilot seeds. No worlds, candidate sets, tag `13` queries, or training runs were generated. Calibration seeds `23101–23110` and test seeds `23201–23250` were not instantiated. These checks were not used for tuning, budget selection, or protocol changes.

## Governance

Calibration and confirmatory test remain sealed. This stage is the learnability pilot only. Exploratory and non-conformant: code and pilot only, with no human auditor (pre-code and code audits were AI-only). Not a conformant pre-registered confirmatory study at this stage.
