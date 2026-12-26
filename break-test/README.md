# Fork-and-break report: patterned-flow-coupling-test

GitHub cannot fork a repo into its own account, so this is the scientific
equivalent: 4,380 adversarial trials trying to falsify the two claims.
Original repo files untouched; nothing pushed or posted.

**Claims under attack**
1. Memory (delay-5 recall R²) follows an inverted-U in coupling gain g,
   peaking at intermediate g ≈ 0.79.
2. Memory per unit energy peaks at weaker coupling, g ≈ 0.50.

**Method:** 23 conditions × 15 gains (0.1–5.0, log grid; coarser than the
original 18-point grid, so peak locations are grid-quantised — original peak
0.79 falls between our 0.71 and 0.94 grid points). Varied: seeds (original
10, plus 30 fresh), N = 30/60/120/240, input drive (mixed original, white
noise, pure sine, Lorenz chaos, sparse pulses), input scale 0.1/0.5/2.0,
leak 0.3/0.7/1.0, density 0.02/0.1/1.0, state noise 0.05/0.2, training
length 300/1500, activation (tanh/sigmoid/hard-tanh/clipped-ReLU), coupling
parametrisation (spectral radius / operator norm / orthogonal W), ridge
λ = 1e-4/1e-2/1, delays 1–40, prediction task, and five energy accountings.

## Verdict: claim 1 survives; claim 2 is partly an artefact; the peak *location* is not universal

### What held (could not break)
- **Inverted-U in delay-5 memory in all 23/23 conditions.** Every condition
  had an interior peak, with large endpoint drops. Fresh 30 seeds replicate
  the original almost exactly: peak R² = 0.975 (orig 0.980), R² = 0.689 at
  g = 0.1, 0.590 at g = 5 (orig 0.694 / 0.613). Bootstrap over seeds: peak
  gain is stable (all 2,000 resamples peak at the same grid point, g = 0.94;
  per-seed peaks only ever 0.71 or 0.94). Not a seed artefact.
- Holds for N = 30–240 (peak R² 0.898–0.989), all drives, densities,
  activations, noise, short training. Hardest drives make it *stronger*:
  white-noise input, memory 0.926 at peak vs −0.009 at g = 0.1 and 0.073 at
  g = 5; sparse pulses 0.859 vs −0.004 / −0.013. The original mixed drive is
  actually a soft test because the sinusoids are partly predictable without
  recurrence (R² = 0.69 even at g = 0.1).
- Prediction task (mixed drive): interior peak too, but shallow
  (0.789 peak vs 0.770 at g = 0.1, 0.613 at g = 5) — mostly a high-g collapse,
  barely a low-g rise.

### What broke / bent
1. **Peak location is task- and parametrisation-dependent, not a constant.**
   Delay 1 peaks at g = 0.54, delay 5 at 0.94, delay 10 at 1.24, delay 20 at
   1.64. Strong input drive (scale 2.0) flattens the curve and moves the peak
   to g = 2.17 (0.850 vs 0.793 at g = 5 — a weak, plateau-like peak).
   Operator-norm parametrisation peaks at "g = 1.64", orthogonal W at 0.71,
   sigmoid at 1.64, leak 0.3 at 1.24, state noise 0.2 at 1.64, stronger ridge
   (λ = 1) at 1.64. So "intermediate coupling wins" is robust; "the sweet
   spot is g ≈ 0.79" is a property of this setup, not a universal number —
   and nothing here speaks to 1/137.
2. **Efficiency peak shift is partly mathematical, not empirical.** Dividing
   a bounded R² (≤ 1, plateauing) by an energy that rises monotonically with
   g *guarantees* the ratio peaks at or below the memory peak. The direction
   of the shift therefore isn't independent evidence; only its size is
   informative. Worse, the efficiency peak location is accounting-dependent:
   with synaptic-current² energy (Σ(Wx)², which grows 0.16 → 2251 across the
   sweep) efficiency peaks at the *boundary* g = 0.1 in 19/23 conditions —
   no interior sweet spot at all. With |x|, threshold-count, or Δx²
   accounting it peaks at g = 0.23–0.94. For easy drives (sine, Lorenz) and
   leaky reservoirs, even the original Σx² accounting peaks at/near the
   boundary (g = 0.10–0.13). Claim 2 as stated ("per-energy peak at
   intermediate g ≈ 0.50") does not survive alternative accounting; a proper
   iso-energy test would fix an energy budget and compare architectures at
   equal spend, not take a ratio.
3. **Impossible tasks break it trivially:** white-noise delay-20/40 memory
   and white-noise/pulse prediction have no interior peak (R² ≈ 0
   everywhere, best at boundary) — the inverted-U only exists where the task
   is learnable at all.
4. **Trivial control beats the reservoir:** a plain delay-line readout (last
   40 inputs, no recurrence) scores mem5 R² = 1.000. The test shows coupling
   tuning matters *within* this architecture; it does not show recurrence is
   needed for this task.

### Bottom line
We could not break the qualitative inverted-U for learnable memory tasks —
it is real in this model class, across seeds, sizes, drives, noise, and
activations, consistent with edge-of-chaos reservoir literature. We did
break the stronger readings: the peak gain moves with delay, drive strength,
activation, leak, noise, regularisation, and parametrisation (0.54–2.17),
and the per-energy peak is largely guaranteed by the ratio construction and
collapses to the boundary under synaptic energy accounting. Honest claim
that survives: *adaptive memory in recurrent networks peaks at intermediate
coupling, wherever "intermediate" sits for that system and task.*

## Files
- `src/break_test.py` — attack suite (run: `python3 src/break_test.py`)
- `results/break_trials.csv` — all 4,380 trials
- `results/break_summary.json` — per-condition peaks, drops, efficiency peaks
- `results/break_plot.png` — attack curves + delay dependence
