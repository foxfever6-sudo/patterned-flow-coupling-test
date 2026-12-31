# PF-J29 — Learnable Fixed-World Sequential Composition

**Status:** Learnability pilot complete. Code implemented against frozen `PROTOCOL.md` at `bd6655ce9f136b26b5bfc59edf3c02005b4d11b5` (blob `0426870986ed7b222c7953d21f1447b25a9b3451`), committed at `d37008eeb057022b138e6ec948227ae0bb966b59`. Jessica Fox approved **learnability pilot only** (seeds `21001–21005`). **PILOT FAIL:** no listed budget met the training-depth bars. Held-out pilot queries (tag `13`) were not generated. Calibration seeds `21101–21110` and test seeds `21201–21240` remain sealed and unused. Tag `20` was not instantiated. PF-J29 stops for redesign. The calibration and test stages remain hard-disabled.

`PROTOCOL.md` is unmodified.

## What this study contains

- `src/pf_j29.py` — fixed relational world, sequential encoding, arms `F/S/T/L/B`, matching checks, seed/tag firewall, and the Section 3 pilot runner.
- `src/analyze.py` — pools held-back depth-3 validation accuracy, applies the two pilot bars, and writes summaries. It does not generate queries.
- `results/pilot_scores.csv` — every pilot training run (`3` budgets × `5` arms × `5` seeds).
- `results/pilot_pooled.csv` — pooled held-back depth-3 accuracy and training-fit diagnostic.
- `results/pilot_val_per_seed.csv` — per-seed held-back depth-3 accuracy.
- `results/pilot.json` / `results/summary.json` — bars, selected budget, floor-check status, RNG IDs.
- `results/run_info.json` — run metadata; `"deviations": []`.
- `results/seed21001_invariants.json` — pilot-seed structural self-check.

## How to run (pilot only)

```bash
python3 pf-j29-learnable-fixed-world/src/pf_j29.py --stage invariants
python3 pf-j29-learnable-fixed-world/src/pf_j29.py --stage pilot --workers 4
python3 pf-j29-learnable-fixed-world/src/analyze.py
```

`--stage calibrate` and `--stage test` raise and exit. Calibration/test seeds and tag `20` raise if an RNG is constructed. Tag `13` raises until a budget has been selected by the training-depth bars.

## Implementation interpretations (protocol ambiguities)

These are the most literal readings used in code. They are flagged for audit. None of them changes a frozen numeric threshold, seed range, bar, or gate.

1. **World draws.** Tag `12` draws four permutations with `rng.permutation(16)` in relation order `0..3`. `world[r, e]` is the image of entity `e` under relation `r`.
2. **Sorted query lists.** Distinct queries at a depth are enumerated start-major (`0..15`), then relation sequences in lexicographic order. Tag `14` draws `205` indices uniformly without replacement from the `1,024` sorted depth-3 queries via `rng.choice(..., replace=False)`. Held-back queries are then re-sorted for candidate-set generation.
3. **Tag `7` order.** The protocol specifies sorted order for tag `6` candidate sets and drawn order for tag `13`. Tag `7` order is not named. Candidate sets for the `205` held-back queries are drawn in sorted query order.
4. **Training set order.** The `1,139` training queries are the remaining distinct depth-`1–3` queries, sorted by `(depth, start, relation sequence)`. Tag `6` draws their candidate sets in that order, then draws successive epoch permutations from the same stream.
5. **Preferential distractors.** From the query's own sequence: the truncated entity first (the start itself at depth `1`), then the four one-step extensions in relation order `0..3`, skipping the correct entity and duplicates. Remaining slots are filled by `rng.choice` without replacement from entities that are neither correct nor already chosen. The correct slot is `rng.integers(0, 8)`. Distractors occupy the other slots in preferential-then-fill order.
6. **Padding token.** Mixed-depth batches are padded to the longest depth in the batch. Steps after an item's own depth `k` use the `20`-dimensional zero vector. Each item's loss and prediction are read from the state at step `k`.
7. **`T` at step 1.** Step `1` is the same leaky update as `F` from `x_0 = 0` with `u_1`. For `t >= 1`, the recurrence reads the frozen state `x_1`, matching the written equation `x_{t+1} = (1-α)x_t + α tanh(W x_1 + U u_{t+1} + b)`. `W x_1` is recomputed at every later step.
8. **Sparse `W`.** Nonzero recurrent weights are stored in a dense `256×256` tensor with structural zeros off-mask. Off-mask entries are restored to zero after each Adam step. Counted MACs use the dense recurrent product, as in PF-J28 / PF-J29 Section 2.
9. **Initialisation order.** As in PF-J28: tag stream draws dense `U` row-major, then nonzero `W` entries in row-major order of receiving units, then readout row-major. `U` fan-in is `20`. Recurrent fan-in is the receiving unit's in-degree. Readout uses `Normal(0, 1/256)`. `B` draws `W1`, `W2`, `W3` with fan-in `40`, `86`, `86`. Draws are float64 normals cast to float32. `Normal(0, 1/fan_in)` means standard deviation `1/fan_in`.
10. **`S` swaps.** Degree-preserving directed swaps follow the PF-J28 construction: two distinct edge indices, reject identity swaps (`a=c` or `b=d`) and swaps that would duplicate an edge, continue until `29,440` successful swaps. Self-loops remain legal.
11. **`L` ring.** Units `0..255` on a ring; `5` neighbours each side (`2,560`) plus symmetric distance-`6` chords for `i=0..191` (`384`); total `2,944`. Tag `4` is reserved and not drawn.
12. **Separate budget trainings.** Each `(arm, seed, budget)` is a fresh training from the same initial parameters. Tag `6` is replayed from the start of the stream, so the three budgets share the same data-order prefix. They are not checkpoints of one run.
13. **Batch wrap.** If fewer than `128` queries remain in an epoch, those queries are kept, a new epoch is shuffled from the continuous tag-`6` stream, and the batch is completed from the start of the new epoch.
14. **Adam.** `torch.optim.Adam(..., weight_decay=wd)` (coupled L2), `β1=0.9`, `β2=0.999`, `ε=1e-8`, float32, no gradient clipping. Cross-entropy is over the `8` candidate logits. Logit ties take the lowest candidate slot (`argmax`).
15. **Pooled accuracy.** Pooled accuracy is total correct divided by total queries (`1,025` held-back depth-3 queries; `5,000` floor-check queries). Each seed contributes the same number of queries.
16. **Non-finite runs.** A run is diverged if any loss, parameter, gradient, or output logit is NaN or infinite. Training stops, the run is scored `0` on every evaluation set, and it is not rerun.
17. **Structural self-check seed.** Protocol structural invariants are named on calibration seed `21101`, which this stage must not touch. Pre-pilot implementation checks therefore run on pilot seed `21001` only and do not generate tag `13`.
18. **Evaluation batching.** Evaluation groups items by their own depth so each item runs exactly `k` steps. This matches padded mixed-depth readout at step `k`.
19. **Held-out sampling.** Tag `13` draws depths `4`, then `5`, then `6`. At each depth, queries are drawn without replacement from the sorted list (`rng.choice`), then candidate sets are drawn in that drawn order.
20. **Pilot setting.** Fixed `lr=1e-3`, `wd=0`, batch `128`. No tuning.

## Learnability pilot (seeds 21001–21005 only)

Fixed setting: `lr = 1e-3`, `wd = 0`, batch `128`. Three separate trainings per arm per seed. Pooled accuracy is over `5 × 205 = 1,025` held-back depth-3 validation queries. `B` is reported only and counts toward neither bar.

| Budget | `F` | `S` | `T` | `L` | `B` (reported only) | bar `>= 0.50` for at least one of `F,S,T,L` | bar each of `F,S,T,L` `>= 0.175` | both bars |
|---|---:|---:|---:|---:|---:|---|---|---|
| `20,000` | `0.259512` | `0.262439` | `0.116098` | `0.261463` | `0.149268` | no | no | no |
| `50,000` | `0.293659` | `0.307317` | `0.117073` | `0.283902` | `0.161951` | no | no | no |
| `100,000` | `0.332683` | `0.291707` | `0.114146` | `0.308293` | `0.168780` | no | no | no |

**Selected budget:** none. No listed budget met the training-depth bars.

**Held-out floor check:** not run. Tag `13` was not instantiated. Depths `4–6` were not generated.

**Overall:** `PILOT FAIL`. PF-J29 stops for redesign. No other budget was tried. Calibration and test seeds remain untouched.

**Non-finite runs:** none (`0` of `75`).

**Wall-clock:** `3,669.7` seconds of pilot training (`4` workers), plus data preparation.

### Training-fit diagnostic (reported only; not used for bars or budget selection)

Pooled accuracy on the `1,139` training queries, with training candidate sets:

| Budget | `F` | `S` | `T` | `L` | `B` |
|---|---:|---:|---:|---:|---:|
| `20,000` | `1.000000` | `1.000000` | `0.886040` | `1.000000` | `1.000000` |
| `50,000` | `1.000000` | `1.000000` | `0.951888` | `1.000000` | `1.000000` |
| `100,000` | `1.000000` | `1.000000` | `0.951010` | `1.000000` | `1.000000` |

The gap between training-fit accuracy and held-back depth-3 validation accuracy is a memorisation diagnostic only.

## Seed firewall

- Pilot seeds: `21001–21005`.
- Calibration seeds: `21101–21110`, refused.
- Test seeds: `21201–21240`, refused.
- `STREAM_BASE = 2310000`; RNG ID = `2310000 + seed * 100 + tag`.
- Tag `20` is never instantiated.
- Tag `13` is instantiated only after Step 1 selects a budget, and only for the floor check at that budget.

## Pre-pilot implementation smoke checks

Before the frozen pilot budgets, seed `21001` was used for implementation checks only: structural invariants, firewall refusals, and short `200`-step and `2,000`-step trainings of arms `F/S/T/L/B`. Those checks were not `20,000`/`50,000`/`100,000`-step pilot trials, were not written to `results/pilot_scores.csv`, and were not used for budget selection.

## DEVIATIONS

None.
