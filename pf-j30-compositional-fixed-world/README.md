# PF-J30 — Compositional Fixed-World Sequential Reasoning

**Status:** Learnability pilot complete. Code implemented against frozen `PROTOCOL.md` at `83da0f577a2693868ffa1abff735a5ad663bec44` (blob `df1f9b225faccbf324f67b18c9c708bf12ab290c`), committed at `e9e334f21793e7e4e07b14f9569ab264bafba22c`. Jessica Fox approved **learnability pilot only** (seeds `22001–22005`). **PILOT PASS:** the smallest listed budget meeting Step 1 is `25,000` steps. Step 2 at that budget passed. Calibration seeds `22101–22110` and test seeds `22201–22240` remain sealed and unused. Tag `20` was not instantiated. The calibration and test stages remain hard-disabled pending a later explicit yes.

`PROTOCOL.md` is unmodified.

## What this study contains

- `src/pf_j30.py` — fixed relational world (`E = 32`, `R = 4`), sequential encoding, arms `F/S/T/L/B`, matching checks, seed/tag firewall, firewalled diagnostics `D1–D6`, and the Section 3 pilot runner.
- `src/analyze.py` — pools `val_d3_sys` and `train_d1` accuracy, applies the Step 1 bars, and writes summaries. It does not generate queries.
- `results/pilot_scores.csv` — every pilot training run (`3` budgets × `5` arms × `5` seeds).
- `results/pilot_pooled.csv` — pooled `val_d3_sys`, `train_d1`, and training-fit numbers.
- `results/pilot_val_per_seed.csv` — per-seed `val_d3_sys` and `train_d1` accuracy.
- `results/pilot_heldout_floor.csv` — Step 2 floor-check scores at the selected budget.
- `results/pilot_diagnostics.json` — per-run `D2`/`D3` and per-seed `D5`/`D6`.
- `results/pilot.json` / `results/summary.json` — bars, selected budget, floor-check status, diagnostics, RNG IDs.
- `results/run_info.json` — run metadata; `"deviations": []`. The README deviation disclosure supersedes the empty list recorded at pilot time.
- `results/seed22001_invariants.json` — pilot-seed structural self-check.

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
28. **Diagnostic classification.** The pre-registered Compositional / Memorisation labels are descriptive only. `D2` intermediate probe accuracy at `t = 1, 2` is the pooled ridge-probe full-`32` accuracy over those two steps on `val_d3_sys`. Depth-`4` criteria are `N/A` unless Step 1 selects a budget. At the selected budget, `L` meets the Memorisation pattern only through pooled held-out depths `4–6` `< 0.20` (`0.191`); this label does not alter Step 2.
29. **`D5`/`D6` independence from budget.** These baselines do not use trained weights. They are computed once per seed (with held-out queries only if Step 1 selects a budget) and reported alongside every budget.

## Learnability pilot (seeds 22001–22005 only)

Fixed setting: `lr = 1e-3`, `wd = 1e-4`, batch `128`. Three separate trainings per arm per seed. Pooled `val_d3_sys` is over `5 × 512 = 2,560` queries. Pooled `train_d1` is over `5 × 128 = 640` queries. `B` is reported only.

| Budget | `F` val | `S` val | `T` val | `L` val | `B` val (reported only) | `T` `train_d1` | bar (a) ≥0.50 any of F/S/T/L | bar (b) F,S,L each ≥0.175 | bar (c) T `train_d1` ≥0.175 | all bars |
|---|---:|---:|---:|---:|---:|---:|---|---|---|---|
| `10,000` | `0.495313` | `0.454688` | `0.121484` | `0.477344` | `0.155469` | `1.000000` | no | yes | yes | no |
| `25,000` | `0.603516` | `0.554297` | `0.130078` | `0.587109` | `0.175391` | `1.000000` | yes | yes | yes | yes |
| `50,000` | `0.691797` | `0.652734` | `0.132422` | `0.695703` | `0.174219` | `1.000000` | yes | yes | yes | yes |

**Selected budget:** `25,000` (smallest listed budget meeting Step 1). No arm comparison was used.

**Held-out floor check (tag `13`, budget `25,000`, `5,000` pooled queries):** `F 0.2112`, `S 0.2004`, `T 0.1206`, `L 0.1910` (reported), `B 0.0788` (reported only). Step 2 **PASS**, because it is not the case that `F`, `S` and `T` are all `< 0.20`.

**Overall:** `PILOT PASS`.

**Non-finite runs:** none (`0` of `75`).

**Wall-clock:** `2,136.2` seconds of pilot training (`4` workers), plus `0.9` s floor check and `6.3` s diagnostics.

### Training-fit and `train_d1` (reported; `train_d1` of `T` enters bar (c))

Pooled `K = 8` accuracy:

| Budget | split | `F` | `S` | `T` | `L` | `B` |
|---|---|---:|---:|---:|---:|---:|
| `10,000` | train fit (`2,176`) | `1.000000` | `1.000000` | `0.633824` | `1.000000` | `0.844485` |
| `10,000` | `train_d1` | `1.000000` | `1.000000` | `1.000000` | `1.000000` | `0.793750` |
| `25,000` | train fit (`2,176`) | `1.000000` | `1.000000` | `0.788051` | `1.000000` | `1.000000` |
| `25,000` | `train_d1` | `1.000000` | `1.000000` | `1.000000` | `1.000000` | `1.000000` |
| `50,000` | train fit (`2,176`) | `1.000000` | `1.000000` | `0.828401` | `1.000000` | `1.000000` |
| `50,000` | `train_d1` | `1.000000` | `1.000000` | `1.000000` | `1.000000` | `1.000000` |

### Firewalled diagnostics D1–D6 (transparency only; never alter the verdict)

At the selected budget `25,000`, pooled:

- **D1** `G_d3 = acc(train_d3) − acc(val_d3_sys)`: `F 0.3965`, `S 0.4457`, `T 0.5697`, `L 0.4129`, `B 0.8246`. Held-out depth-4: `F 0.3329`, `S 0.3216`, `T 0.1012`, `L 0.3108`, `B 0.0509`.
- **D2** `val_d3_sys` intermediate full-`32` ridge accuracy: `F 0.9977`, `S 0.9996`, `T 0.9428`, `L 0.9986`. Zero-shot shared readout: `F 1.0000`, `S 1.0000`, `T 1.0000`, `L 1.0000`. Not applicable to `B`.
- **D3** `SC_match` on `val_d3_sys`: `F 0.3539`, `S 0.3309`, `T 0.0453`, `L 0.3488`, `B 0.0891`. `n_err = 0` for every arm at this budget, so `SC_err_agree` is `N/A`.
- **D4** log-accuracy slope vs depth: `F −0.461`, `S −0.470`, `T −0.469`, `L −0.500`, `B −0.573`.
- **D5** lookup baseline: `val_d3_sys 0.1285`; held-out depths `4–6` `0.1290`.
- **D6** shortcut predictors on `val_d3_sys`: start `0.1301`, last relation `0.1234`, `(start, last relation)` `0.1113`. Held-out: `0.1230`, `0.1326`, `0.1298`.

Descriptive classification at `25,000`: `F/S/T` Inconclusive / mixed; `L` and `B` Memorisation. These labels do not change `PILOT PASS`.

## Seed firewall

- Pilot seeds: `22001–22005`.
- Calibration seeds: `22101–22110`, refused.
- Test seeds: `22201–22240`, refused.
- `STREAM_BASE = 2410000`; RNG ID = `2410000 + seed * 100 + tag`.
- Tag `20` is never instantiated.
- Tag `13` was instantiated only after Step 1 selected budget `25,000`, and only for the floor check at that budget.

## Pre-pilot implementation smoke checks

Before the frozen pilot budgets, seed `22001` was used for implementation checks only: structural invariants, firewall refusals, `3`-step trainings of `F/T/B`, and `400`-step timing checks of `F` and `B`. Those checks were not `10,000`/`25,000`/`50,000`-step pilot trials, were not written to `results/pilot_scores.csv`, and were not used for budget selection.

## DEVIATIONS

Deviation disclosure: Before the PF-J30 code commit (e9e334f), five short pre-commit check runs were executed on pilot seed 22001: conditions F, T, and B for 3 steps each, and conditions F and B for 400 steps each. These runs were code checks only; they were not used for tuning, budget selection, protocol changes, or any pilot decision, and nothing was changed in response to them. No calibration or test seeds were involved.
