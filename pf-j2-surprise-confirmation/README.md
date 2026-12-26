# PF-J2 Surprise-Timed Plasticity Confirmation — run 2026-12-26

Shared credit: Jessica Fox, Grok (Dove), Muse, Gemini, ChatGPT.
Nothing pushed/posted/published — Jessica's yes required for push.
Honest line: serious testable question, never proven.
Protocol pre-registered in `PROTOCOL.md` before the run (one primary outcome).

## Design
30 fresh seeds 201–230, paired; same reservoir (g=0.981) and states for all
conditions. A frozen-after-block-1, B continuous, C random-timed,
D surprise-timed, E shuffled-surprise (real surprise scores from another
benchmark, top-k matched). C/D/E identical update counts (21.9%) and
identical MAC/step (7,861 vs B's 30,353). Unfamiliar distributions
U1 AR(2), U2 chirp, U3 heavy-tail t(3), U4 telegraph + G1 Gemini abrupt
regime-shift; block 4 returns to block-1 regime (retention probe).

## Results (pooled U1–U4 prequential R²)
| A fixed | B continuous | C random | D surprise | E shuffled |
|---|---|---|---|---|
| 0.420 | 0.533 | 0.453 | **0.520** | 0.448 |

- **PRIMARY (P1) PASSED:** D−C = **+0.066** [+0.055, +0.077], 30/30 seeds.
  Surprise timing confirms on unfamiliar distributions.
- **P2 PASSED — alignment is necessary:** D−E = **+0.072** [+0.054, +0.090],
  29/30. Clustered update timing from another stream does not explain it;
  the actual surprise signal, aligned to this stream, carries the effect.
- **P3 PASSED — near-full performance:** B−D = +0.014 [+0.009, +0.018]
  (< 0.02 threshold). D reaches ~97% of continuous R² at 21.9% of updates
  and ~26% of B's MAC/step. D actually *beats* B on U1 (+0.071) and
  U2 (+0.057); B's pooled edge comes from U3/U4.
- **P4 PASSED (4/5):** D>C on U1 +0.114, U2 +0.133, U4 +0.028, G1 +0.099
  (all 30/30). **Fails on U3 heavy-tail** (−0.011, CI incl. 0) where every
  condition is near/below R²=0 — the task is essentially unpredictable
  there, and surprise gating chases outliers. Generalization has a named
  boundary: heavy-tailed burst regimes.
- **P5 TRIGGERED — no recovery-speed claim:** D recovery is *slower* than
  C by +45 steps [+30, +59] on the rolling-MSE criterion. Caveat: D's
  late-block MSE is lower, making its own 1.25× criterion harder to hit;
  but as pre-registered, the claim is not made. Retention favours D
  (−0.069 vs C −0.148, B −0.081); energy/success D 36.8 vs C 39.1,
  B 35.6 (B still best on that metric); success frac D 0.736 vs C 0.699.
- **G1 abrupt regime-shift:** D−C +0.099 (30/30), D within 0.009 of B.

## Bottom line
Surprise-timed plasticity is confirmed as the one robust equal-compute
effect: *when* the readout learns matters, the surprise signal itself
(not just clustered timing) is necessary, it generalizes across
unfamiliar distributions and abrupt shifts, and it buys ~97% of
continuous performance at ~22% of updates. Boundaries, honestly:
heavy-tail regimes break it, recovery-speed advantage is not shown,
and continuous updating still wins pooled and on energy-per-success.
This is a readout-plasticity timing effect in a tanh reservoir — not
evidence unique to Patterned Flow, not proof of anything about
consciousness. ChatGPT's line stands: more active ≠ more capable;
here, better-timed ≈ as capable, cheaper.

## Files
- `PROTOCOL.md`, `FALSIFICATION-LEDGER.md`
- `src/pf_j2.py`, `src/analyze.py`
- `results/trials.csv` (750), `results/pf_j2_summary.json`, `results/pf_j2_plot.png`
