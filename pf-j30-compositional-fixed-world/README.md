# PF-J30 — Compositional Fixed-World Sequential Reasoning

**Status:** Code implemented against frozen `PROTOCOL.md` at `83da0f577a2693868ffa1abff735a5ad663bec44` (blob `df1f9b225faccbf324f67b18c9c708bf12ab290c`). Jessica Fox approved **learnability pilot only** (seeds `22001–22005`). The pilot has not yet been run. Calibration seeds `22101–22110` and test seeds `22201–22240` remain sealed and unused. Tag `20` is not instantiated. The calibration and test stages are hard-disabled.

`PROTOCOL.md` is unmodified.

## What this study contains

- `src/pf_j30.py` — fixed relational world (`E = 32`, `R = 4`), sequential encoding, arms `F/S/T/L/B`, matching checks, seed/tag firewall, firewalled diagnostics `D1–D6`, and the Section 3 pilot runner.
- `src/analyze.py` — pools `val_d3_sys` and `train_d1` accuracy, applies the Step 1 bars, and writes summaries. It does not generate queries.

## How to run (pilot only)

```bash
python3 pf-j30-compositional-fixed-world/src/pf_j30.py --stage invariants
python3 pf-j30-compositional-fixed-world/src/pf_j30.py --stage pilot --workers 4
python3 pf-j30-compositional-fixed-world/src/analyze.py
```

`--stage calibrate` and `--stage test` raise and exit. Calibration/test seeds and tag `20` raise if an RNG is constructed. Tag `13` raises until Step 1 selects a budget.

## Implementation interpretations (protocol ambiguities)

These are the most literal readings used in code. They are flagged for audit. None of them changes a frozen numeric threshold, seed range, bar, or gate.

1. **World draws.** Tag `12` draws four permutations with `rng.permutation(32)` in relation order `0..3`. `world[r, e]` is the image of entity `e` under relation `r`.
2. **Tag `14` holdout.** The `64` length-3 relation sequences are enumerated in lexicographic order `(0,0,0)..(3,3,3)`. Tag `14` draws `16` indices uniformly without replacement via `rng.choice(64, size=16, replace=False)`. All `32` start entities of those sequences form `val_d3_sys`. Held-back queries are then sorted start-major `(start, relation_seq)` for candidate-set generation.
3. **Sorted query lists.** Distinct queries at a depth are enumerated start-major (`0..31`), then relation sequences in lexicographic order.
4. **Training set order.** The `2,176` training queries are the remaining distinct depth-`1–3` queries, sorted by `(depth, start, relation sequence)`. Tag `6` draws their candidate sets in that order, then draws successive epoch permutations from the same stream.
5. **Tag `7` order.** Candidate sets for the `512` `val_d3_sys` queries are drawn in sorted start-major `(start, relation_seq)` order, as the protocol names.
6. **Preferential distractors.** From the query's own sequence: the truncated entity first (the start itself at depth `1`), then the four one-step extensions in relation order `0..3`, skipping the correct entity and duplicates. Remaining slots are filled by `rng.choice` without replacement from entities that are neither correct nor already chosen. The correct slot is `rng.integers(0, 8)`. Distractors occupy the other slots in preferential-then-fill order.
7. **Padding token.** Mixed-depth batches are padded to the longest depth in the batch. Steps after an item's own depth `k` use the `36`-dimensional zero vector. Per-step training loss and evaluation readout ignore padded steps after each item's own depth `k`.
8. **Per-step training loss.** For `F/S/T/L`, the shared readout is applied at every real step `t = 1..k`. `L_train` is the mean of the `k` full `32`-way cross-entropies. The batch loss is the unweighted mean of `L_train` across the `128` items. `B` is trained with full `32`-way cross-entropy on the final answer only.
9. **`T` at step 1.** Step `1` is the same leaky update as `F` from `x_0 = 0` with `u_1`. For `t >= 1`, the recurrence reads the frozen state `x_1`, matching the written equation `x_{t+1} = (1-α)x_t + α tanh(W x_1 + U u_{t+1} + b)`. `W x_1` is recomputed at every later step. Per-step readout still uses the evolving `x_t`.
10. **Sparse `W`.** Nonzero recurrent weights are stored in a dense `256×256` tensor with structural zeros off-mask. Off-mask entries are restored to zero after each Adam step. Counted MACs use the dense recurrent product, as in Section 2.
11. **Initialisation order.** Tag stream draws dense `U` row-major (fan-in `36`), then nonzero `W` entries in row-major order of receiving units (fan-in = receiving unit's in-degree), then readout weights row-major (fan-in `256`). `B` draws `W1`, `W2`, `W3` with fan-in `56`, `105`, `105`. Draws are float64 normals cast to float32. `Normal(0, 1/fan_in)` means standard deviation `1/fan_in`. Biases are `0`.
12. **`S` swaps.** Degree-preserving directed swaps follow the PF-J29 construction: two distinct edge indices, reject identity swaps (`a=c` or `b=d`) and swaps that would duplicate an edge, continue until `29,440` successful swaps. Self-loops remain legal.
13. **`L` ring.** Units `0..255` on a ring; `5` neighbours each side (`2,560`) plus symmetric distance-`6` chords for `i=0..191` (`384`); total `2,944`. Tag `4` is reserved and not drawn.
14. **Separate budget trainings.** Each `(arm, seed, budget)` is a fresh training from the same initial parameters. Tag `6` is replayed from the start of the stream, so the three budgets share the same data-order prefix. They are not checkpoints of one run.
15. **Batch wrap.** If fewer than `128` queries remain in an epoch, those queries are kept, a new epoch is shuffled from the continuous tag-`6` stream, and the batch is completed from the start of the new epoch.
16. **Adam.** `torch.optim.Adam(..., weight_decay=wd)` (coupled L2), `β1=0.9`, `β2=0.999`, `ε=1e-8`, float32, no gradient clipping. Evaluation masks the `32` logits to the `K = 8` candidates. Logit ties take the lowest candidate slot (`argmax`). Full-`32` argmax ties take the lowest entity index.
17. **Pooled accuracy.** Pooled accuracy is total correct divided by total queries (`2,560` `val_d3_sys` queries; `640` pooled `train_d1` queries; `5,000` floor-check queries). Each seed contributes the same number of queries.
18. **Non-finite runs.** A run is diverged if any loss, parameter, gradient, or output logit is NaN or infinite. Training stops, the run is scored `0` on every evaluation set, and it is not rerun.
19. **Structural self-check seed.** Protocol structural invariants are named on calibration seed `22101`, which this stage must not touch. Pre-pilot implementation checks therefore run on pilot seed `22001` only and do not generate tag `13`.
20. **Evaluation batching.** Evaluation groups items by their own depth so each item runs exactly `k` steps. This matches padded mixed-depth readout at step `k`.
21. **Held-out sampling.** Tag `13` draws depths `4`, then `5`, then `6`. At each depth, queries are drawn without replacement from the sorted list (`rng.choice`), then candidate sets are drawn in that drawn order.
22. **Pilot setting.** Fixed `lr=1e-3`, `wd=1e-4`, batch `128`. No tuning.
23. **`D2` probe.** Hidden states are the recurrent `x_t` after each real step. The ridge probe is fit once per arm and seed on all training `(x_t, e_t)` rows, including each training query's final step. Intermediate-step accuracy is full `32`-way. Score ties take the lowest entity index. `D2` is not computed for `B`.
24. **`D3` one-hop table.** `z_1(ê, r)` is obtained by running the trained network on the depth-1 query `(ê, r)`. For `B`, that input is the start one-hot plus relation `r` in the first relation slot, with the other five slots zero-padded.
25. **`D4` slope.** Ordinary least squares of `ln A(k)` against `k`. Depths with `A(k) = 0` are omitted. The slope is `N/A` if fewer than two depths remain. In the pilot, `A(4..6)` exist only at the selected budget.
26. **`D5` order and fallback.** Tag `16` is consumed only for unseen queries, in `val_d3_sys` sorted start-major order, then `heldout_d4..d6` in drawn order when those queries exist. The unseen-query fallback draws a candidate slot uniformly via `rng.integers(0, 8)`. One tag-`16` stream per seed is replayed from the start for this diagnostic; `D5` does not depend on budget.
27. **`D6` majority and fallback.** Majority ties take the lowest entity index (`argmax` of the `32` counts). If the preferred entity is absent from the `8` candidates, or the key never occurs, tag `17` draws a candidate slot uniformly via `rng.integers(0, 8)`. Tag `17` is consumed predictor `(a)`, then `(b)`, then `(c)`; within each predictor, `val_d3_sys` in sorted order, then held-out depths `4–6` in drawn order when generated. One tag-`17` stream per seed.
28. **Diagnostic classification.** The pre-registered Compositional / Memorisation labels are descriptive only. `D2` intermediate probe accuracy at `t = 1, 2` is the pooled ridge-probe full-`32` accuracy over those two steps on `val_d3_sys`. Depth-`4` criteria are `N/A` unless Step 1 selects a budget.
29. **`D5`/`D6` independence from budget.** These baselines do not use trained weights. They are computed once per seed (with held-out queries only if Step 1 selects a budget) and reported alongside every budget.

## Seed firewall

- Pilot seeds: `22001–22005`.
- Calibration seeds: `22101–22110`, refused.
- Test seeds: `22201–22240`, refused.
- `STREAM_BASE = 2410000`; RNG ID = `2410000 + seed * 100 + tag`.
- Tag `20` is never instantiated.
- Tag `13` is instantiated only after Step 1 selects a budget, and only for the floor check at that budget.

## DEVIATIONS

None recorded at code-commit time. Pilot numbers will be filled after the run.
