# PF-J28 — Organised Flow vs Shuffled, Static & Local Controls (Joules per Bit)

**Status:** Calibration freeze complete. Code implemented against frozen `PROTOCOL.md` at `404ed233b982c2303933efb9c27e0dbb9ffcbe1a` (blob `9f787577f389e934da953b7e48d2d7f351d7dfea`). Jessica Fox approved **code/calibration only, freeze, no test run yet**. Confirmatory seeds `20201–20240` and held-out depths `6–8` are reserved and unused. The test stage exists in code and is hard-disabled. No test seed was touched and no held-out test item was generated.

`PROTOCOL.md` is unmodified.

## What this freeze contains

- `src/pf_j28.py` — task generator (depths `2–4` only), arms `F/S/T/L/B`, counted-operation modelled energy, bits/`η`, seed-`20101` structural invariants, and the matched `6`-trial calibration grid on seeds `20101–20110`.
- `src/analyze.py` — selection/tie-break, between-seed SDs, power/sensitivity check, matching checks, and freeze writer.
- `results/calibration_scores.csv` — every calibration evaluation.
- `results/calibration.json` and `calibration.json` — selected hyperparameters, SDs, sensitivity, matching, RNG IDs, metadata.
- `results/run_info.json` — run metadata; `"deviations": []`.

## How to run (calibration only)

```bash
python3 pf-j28-flow-reasoning-energy/src/pf_j28.py --stage invariants
python3 pf-j28-flow-reasoning-energy/src/pf_j28.py --stage calibrate --workers 4
python3 pf-j28-flow-reasoning-energy/src/analyze.py --stage freeze
```

`--stage test` raises and exits. Test-seed RNGs and tag `20` raise if constructed.

## Implementation interpretations (protocol ambiguities)

These are the most literal readings used in code. They are flagged for audit. None of them changes a frozen numeric threshold, seed range, or gate.

1. **Adam weight decay.** The protocol says Adam with weight decay `{0, 1e-4}` and does not name AdamW. Implementation: `torch.optim.Adam(..., weight_decay=wd)`, which adds `wd * param` to the gradient (coupled L2), with `β1=0.9`, `β2=0.999`, `ε=1e-8`.
2. **Dtype.** Energy constants are 32-bit Horowitz figures. Training and inference use IEEE float32. Initial draws are float64 normals cast to float32.
3. **`U u` caching.** `u` is constant across the `8` steps, so `U u` is computed once per item in the simulator. Counted operations still charge `U u` at every step, matching Section 10.5.
4. **Training order / batches.** Tag `6` draws the split and then one permutation of the `50,000` training items. Training cycles through that frozen order. Batches are size `128`; when fewer than `128` items remain, the batch wraps to the start of the same order so every step has batch `128`. No per-epoch reshuffle beyond the single tag-`6` permutation.
5. **Relation sequences.** Each of the `k` query relations is drawn independently and uniformly from the `4` types.
6. **Graphs.** Each relation is a total function: the image of each entity is drawn uniformly from the `16` entities (not necessarily a permutation).
7. **Entity labels and edge order.** After drawing the graph, entity labels are remapped by a uniform permutation. The `64` edges are then written into the dense `4×16×16` table in a uniformly random presentation order. The dense table is order-invariant; the shuffle still consumes the tag-`6`/`7` stream.
8. **Neighbouring-depth distractors.** For depth `k`, preferential distractors are entities reachable from the start in exactly `k−1` or exactly `k+1` steps, excluding the correct entity. The parenthetical “for `k=2`, depth `0` is the start entity” is read as the definition of depth `0`, not as a change to the `k−1`/`k+1` rule. If fewer than `7` preferential entities exist, the remainder are drawn uniformly from the other non-correct entities. Preferential candidates are sampled without replacement from a sorted list.
9. **Correct slot.** The correct slot is uniformly random per item (Section 10.1). Balance is checked as a diagnostic, not enforced by quota.
10. **`S` rewiring draws.** Two distinct edge indices are drawn uniformly. A swap is unsuccessful if it is an identity (`a=c` or `b=d`) or would create a duplicate directed edge. Self-loops remain legal, as in `F`. Rewiring continues until `29,440` successful swaps.
11. **`L` ring.** Units `0..255` lie on a ring. Each unit sends directed edges to the `5` nearest neighbours in each direction (`2,560`). Symmetric distance-`6` chords are added for `i=0..191` only (`384` directed), total `2,944`. Tag `4` is reserved and not drawn, because the construction is deterministic.
12. **`B` initialisation.** Tag `5` draws `W1`, then `W2`, then `W3`, each `Normal(0, 1/fan_in)` with `fan_in` equal to `1,072`, `216`, `216`. All biases are `0`. Hidden width `216`, two ReLU hidden layers, `16` entity logits, masked to the `8` candidates.
13. **RNN initialisation order.** Tag `{1,9,10,11}` draws dense `U` row-major, then nonzero `W` entries in row-major order of receiving units, then readout row-major. Recurrent fan-in is the receiving unit’s in-degree. Readout uses `Normal(0, 1/256)`.
14. **Cross-entropy.** Softmax/CE is over the `8` candidate logits, not over all `16` entities. Prediction is the candidate with the largest logit.
15. **Tuning objective.** Mean of the `10` per-seed validation accuracies at depths `2–4` (equal `2,000` items per seed). Ties: lower learning rate, then lower weight decay. Grid order is `lr` major, then `wd`.
16. **`cal_evals_distinct` / `cal_evals_total`.** Distinct = `6` hyperparameter trials per arm (`30` across arms). Total = every arm×trial×seed evaluation (`300`).
17. **Between-seed SD.** Sample SD with `ddof=1` across the `10` calibration seeds, using the selected hyperparameters and training-depth validation accuracy. Held-out SDs are unavailable because depths `6–8` are sealed.
18. **Power/sensitivity.** Recomputed with a one-sided normal approximation at `α=0.025`, `n=40`, matching the protocol’s design statement (`d_z=0.55`, ~`90%` power). For each paired `F−control` calibration SD, report `d_z` for a `+0.05` accuracy difference, the corresponding power, and the MDE at `d_z=0.55`. Reported only; `n` and thresholds stay frozen.
19. **Memory energy.** Each counted MAC is charged two reads and one write, so `E = n_MAC × (4.6 + 10 + 5) pJ`.
20. **Hardware energy.** Not required for calibration (Section 9 places it after the confirmatory sweep). Recorded as `NOT RUN`.
21. **FR0 chance/trainability gates.** The operational tests in Section 10.8 are defined on the `40` test seeds / held-out items. Calibration reports training-depth diagnostics only and does not issue an FR0 verdict.
22. **Answer-frequency shortcut.** Fitted on training entity-answer frequencies; if the modal entity is absent from a validation candidate set, slot `0` is used. Diagnostic only.
23. **Pre-grid implementation smoke checks.** Before the frozen `20,000`-step grid, seed `20101` was used for `2`-step and `40`-step implementation smoke checks of arms `F/S/T/L/B`. Those checks were not `20,000`-step trials, were not written to `calibration_scores.csv`, and were not used for hyperparameter selection.

## Calibration freeze (seeds 20101–20110 only)

Selected hyperparameters (mean training-depth validation accuracy; ties broken by lower `lr`, then lower `wd`):

| Arm | `lr*` | `wd*` | mean val acc | between-seed SD | grid edge |
|---|---:|---:|---:|---:|---|
| `F` | `1e-3` | `0` | `0.1506` | `0.007971` | `lr` lower edge, `wd` lower edge |
| `S` | `1e-3` | `0` | `0.15215` | `0.006980` | `lr` lower edge, `wd` lower edge |
| `T` | `1e-3` | `0` | `0.1506` | `0.007824` | `lr` lower edge, `wd` lower edge |
| `L` | `1e-3` | `0` | `0.15265` | `0.007601` | `lr` lower edge, `wd` lower edge |
| `B` | `1e-3` | `0` | `0.14265` | `0.007498` | `lr` lower edge, `wd` lower edge |

Matching: parameters `F/S/T/L = 281,744` (`0%`); `B = 282,112` (`+0.1306%`). Counted MACs `F/S/T/L = 2,723,840` (`0%`); `B = 281,664` (`−89.659%`, reported, exempt). `cal_evals_total = 300`, `cal_evals_distinct = 30`.

Paired calibration SDs of training-depth validation accuracy: `F−S = 0.006693`, `F−T = 0.006587`, `F−L = 0.010329`. The protocol design figure (`n=40`, `d_z=0.55`, one-sided `α=0.025`) recomputes to normal-approx power `0.936`. Using these calibration SDs, a `+0.05` accuracy difference would have `d_z > 4` and power `≈ 1`. This check is reported only; it cannot change `n = 40` or any threshold. The SDs are **not** held-out SDs: depths `6–8` remain sealed.

Hardware secondary measurement: `NOT RUN` (not required for calibration).

## Seed firewall

- Calibration seeds: `20101–20110`.
- Test seeds: `20201–20240`, listed as reserved/unused.
- `STREAM_BASE = 2210000`; RNG ID = `2210000 + seed * 100 + tag`.
- Tag `20` (held-out depths `6–8`) is never instantiated.
