# PF-J30 — Compositional Fixed-World Sequential Reasoning

**Status:** Confirmatory test complete — verdict **INCONCLUSIVE (middle zone)**, kill switch not fired (results commit `807089b`; see **Confirmatory test closeout** below). Earlier status, kept for the record: Calibration freeze complete. Code implemented against frozen `PROTOCOL.md` at `83da0f577a2693868ffa1abff735a5ad663bec44` (blob `df1f9b225faccbf324f67b18c9c708bf12ab290c`). Pilot code was committed at `e9e334f21793e7e4e07b14f9569ab264bafba22c`; calibration-stage code was committed at `4c3e98127a83b020bfc93cdd69f65ba77e16b83b`. Jessica Fox approved **calibration only** after the learnability pilot. **PILOT PASS** selected budget `25,000`. Calibration used seeds `22101–22110` only. Test-stage **code** is now present for the held-out confirmatory test on seeds `22201–22240` at the frozen calibration settings, contingent on independent audit. At the calibration freeze, the confirmatory test itself had **not** been run and test seeds `22201–22240` remained unused. Tag `13` was not instantiated on calibration seeds. At the calibration freeze, tags `8`, `15`, `20`, `21` and `22` had not been instantiated.

`PROTOCOL.md` is unmodified.

## What this study contains

- `src/pf_j30.py` — fixed relational world (`E = 32`, `R = 4`), sequential encoding, arms `F/S/T/L/B`, matching checks, seed/tag firewall, firewalled diagnostics `D1–D6`, the Section 3 pilot runner, the Section 6 calibration grid, and the Section 7–8 confirmatory test runner.
- `src/analyze.py` — pools `val_d3_sys` and `train_d1` accuracy, applies the Step 1 bars, and writes summaries. `--stage test` computes `FR0–FR3`, bootstrap, Wilcoxon/Holm, LOSO and the verdict from saved test scores. It does not generate queries.
- `results/pilot_scores.csv` — every pilot training run (`3` budgets × `5` arms × `5` seeds).
- `results/pilot_pooled.csv` — pooled `val_d3_sys`, `train_d1`, and training-fit numbers.
- `results/pilot_val_per_seed.csv` — per-seed `val_d3_sys` and `train_d1` accuracy.
- `results/pilot_heldout_floor.csv` — Step 2 floor-check scores at the selected budget.
- `results/pilot_diagnostics.json` — per-run `D2`/`D3` and per-seed `D5`/`D6`.
- `results/pilot.json` / `results/summary.json` — bars, selected budget, floor-check status, diagnostics, RNG IDs.
- `results/run_info.json` — run metadata; `"deviations": []`. The README deviation disclosure supersedes the empty list recorded at pilot time.
- `results/seed22001_invariants.json` — pilot-seed structural self-check.
- `results/seed22101_invariants.json` — calibration structural invariants on seed `22101`.
- `results/calibration_scores.csv` — every calibration training run (`5` arms × `15` trials × `10` seeds).
- `results/calibration_grid.csv` — per-arm `5×3` mean `val_d3_sys` grid.
- `results/calibration_selected_per_seed.csv` — frozen-hyperparameter `val_d3_sys` per seed.
- `results/calibration_diagnostics.json` — `D1–D6` on `val_d3_sys` at the frozen hyperparameters.
- `results/calibration.json` / `calibration.json` — frozen per-arm `lr`/`wd`, code hash, pilot budget `25,000`, energy constants, analysis-plan reference, SDs, and power check.

## How to run

```bash
python3 pf-j30-compositional-fixed-world/src/pf_j30.py --stage invariants
python3 pf-j30-compositional-fixed-world/src/pf_j30.py --stage pilot --workers 4
python3 pf-j30-compositional-fixed-world/src/analyze.py
python3 pf-j30-compositional-fixed-world/src/pf_j30.py --stage calibrate --workers 4
python3 pf-j30-compositional-fixed-world/src/pf_j30.py --stage test --workers 4
python3 pf-j30-compositional-fixed-world/src/analyze.py --stage test
```

`--stage test` asserts the frozen `PROTOCOL.md` blob, loads frozen per-arm `lr`/`wd` from the committed calibration file, and is the only path that may use seeds `22201–22240` and tags `8`, `15`, `20`, `21` and `22`. Outside that path, test seeds and those confirmatory tags raise if an RNG is constructed. Calibration seeds are allowed only during `--stage calibrate`, except the declared tag-`21` bootstrap stream at seed `22101` during `--stage test`. Tag `13` is never generated on calibration or test seeds. The confirmatory test had not been executed when this paragraph was written; it has since been run (results commit `807089b`; see **Confirmatory test closeout** below).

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
30. **Calibration seed firewall.** Calibration seeds `22101–22110` are accepted only while `--stage calibrate` is active. Test seeds `22201–22240` and tag `20` remain hard-refused. Tag `13` remains refused on calibration seeds.
31. **Calibration checkpoints.** Calibration checkpoints are named with arm, seed, `lr` and `wd`, because the `15` trials share budget `25,000`.
32. **Calibration objective.** Mean `val_d3_sys` is the equal average of the `10` per-seed accuracies. Ties take lower `lr`, then lower `wd`. A non-finite run scores `0` and is not rerun.
33. **Calibration diagnostics.** `D1–D6` are computed on `val_d3_sys` only, at the frozen per-arm hyperparameters, and are reported only. Depths `4–6` are not generated on calibration seeds, so the Compositional depth-4 criterion is `N/A`.
34. **Between-seed SD and power check.** Sample SD uses `ddof=1` across the `10` calibration seeds at the frozen hyperparameters, on `val_d3_sys`. The `n = 40` power check uses the PF-J28 normal approximation (`d_z = 0.55`, one-sided `α = 0.025`) and is reported only.
35. **Calibration structural invariants.** Protocol structural checks for calibration run on seed `22101`.
36. **Test-stage `val_d3_sys` candidates.** Confirmatory seeds draw `val_d3_sys` candidate sets with tag `8`, in the same sorted start-major order used by tag `7` on pilot and calibration seeds.
37. **Tag `21` seed number.** The bootstrap stream is opened only through `make_rng(22101, 21)`, which is `np.random.default_rng(4620121)`. Calibration seeds remain refused for every other tag during `--stage test`.
38. **Tag `22` seed number.** Hardware interleaving uses tag `22` at seed `22201` only. Each of the `5` repeats draws one permutation of the five arms from that continuous stream.
39. **Held-out accuracy `A(X)`.** `A(X)` is the unweighted mean of the `40` per-seed held-out accuracies. Floor and ceiling use the same `A(X)`.
40. **`FR0` pooled accuracy.** Above-chance `FR0` uses pooled query accuracy, the exact binomial tail against `0.125`, and the discrete per-seed counts `65/512` (`F,S,L`) and `17/128` (`T`).
41. **Wilcoxon normal approximation.** When zeros or ties are present, Pratt ranks are assigned on all absolute differences, zero-difference ranks are dropped, and the null moments are `E[W] = (1/2) Σ r_i` and `Var[W] = (1/4) Σ r_i²`, with continuity correction.
42. **Hardware query set.** Secondary hardware measurement, if counters exist, runs confirmatory held-out inference for all `40` test seeds at batch `256`. Unavailable counters yield `NOT MEASURED` and do not instantiate tag `22`.
43. **Idle subtraction.** Idle package energy is sampled in the same session and subtracted at the idle rate times the inference duration of that arm/repeat.
44. **LOSO Holm.** Each leave-one-seed-out subset recomputes Wilcoxon tests and Holm correction on the remaining `39` seeds, restarting the bootstrap stream.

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

## Calibration freeze (seeds 22101–22110 only)

Budget `25,000` only. Grid: `lr ∈ {1e-4, 3e-4, 1e-3, 3e-3, 1e-2}` × `wd ∈ {0, 1e-4, 1e-3}` (`15` trials × `5` arms × `10` seeds = `750` runs). Objective: mean `val_d3_sys` (`512` queries/seed, `K = 8`) averaged equally over the `10` calibration seeds. No depth-`4–6` queries were generated.

### Grid-edge selections (reported; grid not expanded)

- `F`: `lr = 1e-2` is the upper `lr` edge; `wd = 1e-4` is interior.
- `S`: `lr = 1e-2` is the upper `lr` edge; `wd = 1e-4` is interior.
- `T`: `lr = 3e-3` is interior; `wd = 0` is the lower `wd` edge.
- `L`: `lr = 1e-2` is the upper `lr` edge; `wd = 1e-4` is interior.
- `B`: `lr = 1e-3` and `wd = 1e-4` are both interior.

### Frozen hyperparameters

| Arm | `lr*` | `wd*` | mean `val_d3_sys` | between-seed SD | grid edge |
|---|---:|---:|---:|---:|---|
| `F` | `1e-2` | `1e-4` | `0.847070` | `0.031400` | `lr` upper edge |
| `S` | `1e-2` | `1e-4` | `0.807031` | `0.044868` | `lr` upper edge |
| `T` | `3e-3` | `0` | `0.138672` | `0.032474` | `wd` lower edge |
| `L` | `1e-2` | `1e-4` | `0.874414` | `0.022308` | `lr` upper edge |
| `B` | `1e-3` | `1e-4` | `0.162305` | `0.028250` | none |

No ties occurred at the selected mean for any arm.

### Per-arm mean `val_d3_sys` (`5×3`)

`F`:

| `lr` \ `wd` | `0` | `1e-4` | `1e-3` |
|---|---:|---:|---:|
| `1e-4` | `0.166211` | `0.160742` | `0.178906` |
| `3e-4` | `0.416992` | `0.442578` | `0.251953` |
| `1e-3` | `0.477539` | `0.583008` | `0.501367` |
| `3e-3` | `0.472461` | `0.737891` | `0.599609` |
| `1e-2` | `0.501758` | **`0.847070`** | `0.624219` |

`S`:

| `lr` \ `wd` | `0` | `1e-4` | `1e-3` |
|---|---:|---:|---:|
| `1e-4` | `0.163086` | `0.154297` | `0.160156` |
| `3e-4` | `0.402930` | `0.419336` | `0.220313` |
| `1e-3` | `0.454688` | `0.558398` | `0.422656` |
| `3e-3` | `0.475195` | `0.682031` | `0.520313` |
| `1e-2` | `0.451758` | **`0.807031`** | `0.546094` |

`T`:

| `lr` \ `wd` | `0` | `1e-4` | `1e-3` |
|---|---:|---:|---:|
| `1e-4` | `0.106836` | `0.107031` | `0.115039` |
| `3e-4` | `0.113672` | `0.103906` | `0.109961` |
| `1e-3` | `0.129102` | `0.122070` | `0.079102` |
| `3e-3` | **`0.138672`** | `0.125195` | `0.081641` |
| `1e-2` | `0.136914` | `0.126172` | `0.082617` |

`L`:

| `lr` \ `wd` | `0` | `1e-4` | `1e-3` |
|---|---:|---:|---:|
| `1e-4` | `0.179883` | `0.169336` | `0.188477` |
| `3e-4` | `0.425391` | `0.448242` | `0.257031` |
| `1e-3` | `0.481250` | `0.602344` | `0.529297` |
| `3e-3` | `0.484766` | `0.760742` | `0.639648` |
| `1e-2` | `0.473828` | **`0.874414`** | `0.670898` |

`B` (reported only):

| `lr` \ `wd` | `0` | `1e-4` | `1e-3` |
|---|---:|---:|---:|
| `1e-4` | `0.134961` | `0.130469` | `0.119727` |
| `3e-4` | `0.135547` | `0.144531` | `0.119336` |
| `1e-3` | `0.152734` | **`0.162305`** | `0.123438` |
| `3e-3` | `0.151367` | `0.131055` | `0.120117` |
| `1e-2` | `0.144922` | `0.150195` | `0.132031` |

**Non-finite runs:** none (`0` of `750`).

**Wall-clock:** `37,848.3` seconds of calibration training (`4` workers), plus `4.2` s diagnostics. Total stage wall-clock `37,855.9` seconds (`2027-01-01T02:10:46Z` to `2027-01-01T12:41:42Z`).

### Between-seed SDs and `n = 40` power check (reported only)

SDs use `val_d3_sys` at the frozen hyperparameters. They are not held-out depth-`4–6` SDs.

Paired calibration SDs: `F−S = 0.038815`, `F−T = 0.039666`, `F−L = 0.035456`. The carried-over design figure (`n=40`, `d_z=0.55`, one-sided `α=0.025`) recomputes to normal-approx power `0.936`. Using these calibration SDs, a `+0.05` `val_d3_sys` difference has power `≈ 1`. This check cannot change `n = 40` or any threshold.

### Firewalled diagnostics D1–D6 at frozen hyperparameters (`val_d3_sys` only)

Pooled over `10 × 512 = 5,120` queries:

- **D1** `G_d3`: `F 0.1529`, `S 0.1930`, `T 0.8193`, `L 0.1256`, `B 0.8373`. Held-out depths `4–6`: not generated.
- **D2** ridge full-`32` intermediate accuracy: `F 1.0000`, `S 0.9997`, `T 0.9024`, `L 1.0000`. Not applicable to `B`.
- **D3** `SC_match`: `F 0.6572`, `S 0.6123`, `T 0.0412`, `L 0.7104`, `B 0.0775`. `SC_err_agree` is `N/A` for `F/S/T/L` (`n_err = 0`) and `0.0769` for `B` (`n_err = 13`).
- **D4** log-accuracy slope on depths `1–3`: `F −0.083`, `S −0.107`, `T −0.988`, `L −0.067`, `B −0.909`. Depths `4–6` are `N/A`.
- **D5** lookup baseline: `val_d3_sys 0.1260`.
- **D6** shortcut predictors on `val_d3_sys`: start `0.1170`, last relation `0.1260`, `(start, last relation)` `0.1203`.

Descriptive classification: `F/S/L` Inconclusive / mixed, because the Compositional depth-4 criterion is unavailable on calibration seeds; `T` and `B` Memorisation. These labels do not alter hyperparameter selection.

## Seed firewall

- Pilot seeds: `22001–22005`.
- Calibration seeds: `22101–22110`, used only for this freeze.
- Test seeds: `22201–22240`, used only by the confirmatory test (results commit `807089b`); usable only inside `--stage test`. At the calibration freeze they were unused.
- `STREAM_BASE = 2410000`; RNG ID = `2410000 + seed * 100 + tag`.
- Tag `20` was instantiated only by the confirmatory test, for the held-out depth `4–6` items (results commit `807089b`). At the calibration freeze it had not been instantiated.
- Tag `13` was instantiated only on pilot seeds after Step 1 selected budget `25,000`, and only for the floor check at that budget. Tag `13` was not instantiated on calibration seeds.

## Pre-pilot implementation smoke checks

Before the frozen pilot budgets, seed `22001` was used for implementation checks only: structural invariants, firewall refusals, `3`-step trainings of `F/T/B`, and `400`-step timing checks of `F` and `B`. Those checks were not `10,000`/`25,000`/`50,000`-step pilot trials, were not written to `results/pilot_scores.csv`, and were not used for budget selection.

## DEVIATIONS

Deviation disclosure: Before the PF-J30 code commit (e9e334f), five short pre-commit check runs were executed on pilot seed 22001: conditions F, T, and B for 3 steps each, and conditions F and B for 400 steps each. These runs were code checks only; they were not used for tuning, budget selection, protocol changes, or any pilot decision, and nothing was changed in response to them. No calibration or test seeds were involved.

Calibration-stage deviations: none. No extra smoke trainings were run. The `750` protocol grid runs, seed-`22101` structural invariants, and a non-training firewall check were the only calibration executions.

Test-stage code deviations: during a local firewall check, `--stage test` was left enabled and the existing pilot-invariant refusal probe called `make_rng(22201, 6)`. That constructed one test-seed RNG stream in memory. No world, query, candidate set, training run, held-out item, or confirmatory tag (`8`, `15`, `20`, `21`, `22`) was generated from it, and nothing was written to `results/`. The refusal probes were then changed to use `assert_seed_allowed` so a failed refusal cannot instantiate an RNG. This pre-run event is recorded in the `deviations` list that the test stage will write to `results/test.json`, `results/test_summary.json`, and `results/test_run_info.json`. Runtime events go in a separate `execution_deviations` list. The confirmatory test was not run at the time of this pre-run disclosure; it has since been run (see **Confirmatory test closeout** below).

Confirmatory-run deviation: the first `--stage test` execution on code `3ac8c16` crashed on seed `22204` with `RuntimeError: F unit 27 has zero recurrent fan-in`. That init guard was stricter than `PROTOCOL.md` line 84, which draws nonzero `W` entries with fan-in equal to the receiving unit's in-degree; a unit with in-degree `0` has no entries to draw. Jessica Fox chose Option 1 before any tag `20` held-out item was generated and before any primary endpoint was computed: remove only that zero recurrent fan-in guard, keep the `197` finished runs, and retrain all five arms of seed `22204` from scratch. The original exception entry is preserved verbatim in `execution_deviations`, followed by this disclosure.

## Confirmatory test closeout

- **Run.** The held-out confirmatory test on seeds `22201–22240` was run at the frozen calibration settings with the test-stage code committed at `3ac8c16`. After the seed-`22204` crash disclosed above, the fan-in fix and resume code `e9f91bf` finished it. The results were committed at `807089b` (`results/test_summary.json`, identical to `results/test.json`; `results/test_scores.csv`, `200` rows). `PROTOCOL.md` is unchanged (blob `df1f9b225faccbf324f67b18c9c708bf12ab290c`).
- **Verdict.** `INCONCLUSIVE` (reason: middle zone). The kill switch did not fire. `FR0` passed on all four conditions. Held-out depth `4–6` accuracy: `F 0.302858`, `S 0.264442`, `T 0.117500`, `L 0.314142`, `B 0.078650` (context only). `FR1` failed: `Delta = +0.038417` (95% bootstrap CI `[+0.031050, +0.045800]`), below `+0.05`. `FR2` passed: `R = 0.639410` (95% CI `[0.590427, 0.693895]`). `FR3` failed: the local lattice control `L` beat `F`, with `Delta_L = -0.011283` and `R_L = 1.112287`.
- **Confirmatory-run deviations.**
  1. Seed `22204` crash and Option 1 rerun, as disclosed above: the first execution on `3ac8c16` crashed on seed `22204` (`F unit 27 has zero recurrent fan-in`). Under Jessica Fox's Option 1, only the zero fan-in guard was removed (`e9f91bf`), the finished runs were kept, and all five arms of seed `22204` were retrained. The retrained `L` and `B` checkpoints for seed `22204` are bit-identical to the originals (`results/test_run_info.json`, `resume`).
  2. In-process analysis crash: the in-process analysis crashed (`refusing calibration seed 22101 (tag=21)`) because a duplicate-module import left the test-stage flag off in the second copy. Per Jessica Fox's decision, the audited standalone `analyze.py --stage test` was run once at code `e9f91bf`, with no code change, on the already-written run files. This is recorded in `results/test_run_info.json` (`execution_deviations`) and `results/test_cache_manifest.json` (`analysis_crash_disclosure`), but not in `execution_deviations` of `results/test_summary.json` or `results/test.json`.
  3. Hardware energy: `NOT MEASURED` (Intel RAPL / AMD equivalent counters unavailable). This is secondary and never gates.
