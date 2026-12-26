# Gain-conditioned readout ablation — Gemini's audit, run 2026-12-26

Shared credit: Jessica Fox, Grok (Dove), Muse, Gemini, ChatGPT.
Nothing pushed/posted/published — Jessica's yes required.
Honest line: serious testable question, never proven.

## Pre-registered falsifiers (from PROTOCOL.md, written before the run)

- **F1** Pure dynamic gain: oracle-scheduled dynamic g must beat best fixed
  g=0.981 pooled volatile, else Falsifier 4 reproduction stands.
- **F2** Surprise specificity: random matched-rate gating matching
  surprise-gated updating ⇒ win explained by updating less.
- **F3** Precision specificity: shuffled precision schedule matching
  surprise precision ⇒ precision timing doesn't matter.
- **F4** Gain-conditioning rescue: gain-conditioned readout under dynamic g
  must beat plain dynamic; beating plain but not fixed = partial only.
- **F5** Ordered vs shuffled gain (ChatGPT): shuffled schedule matching
  ordered ⇒ gain timing carries no advantage.
- **F6** Shuffled-W / no-feedback (static): matching original peak ⇒
  input-filtering artefact.
- **F7** Pareto: intermediate g Pareto-dominated ⇒ efficiency claim dies.

Method: 20 test seeds (1–20; seed 0 smoke-test only, excluded), paired
same reservoir/input per seed. Online prequential regularised RLS
(P0=I, trace cap N — unregularised RLS blew up in smoke test, disclosed in
PROTOCOL.md amendment). Benchmarks B1 delay shift, B2 amplitude shift,
B3 combined, B4 stationary; 4×1200 steps. Gain-conditioned: N=85,
features [x, log(g/0.981)·x], block-diagonal RLS ≈ equal FLOPs/step
(~44.2k vs ~44.8k MAC-equivalents for N=120 plain). Surprise gate/precision
decided online from current error vs EMA RMS. Random gate matched exactly
per block (24.7% updates both). Static: 15 gains, original vs
entry-shuffled W vs no-feedback, mixed + white drives, pooled-readout
interpolation test, Pareto memory vs energy.

## Results (pooled volatile B1–B3, mean R²; paired Δ, 95% CI)

| condition | R² |
|---|---|
| fixed_best g=0.981 | 0.609 |
| surprise_precision | 0.609 |
| shuffled_precision | 0.609 |
| surprise_gate (24.7% updates) | 0.596 |
| dynamic_oracle | 0.581 |
| gaincond_fixed_N85 | 0.553 |
| fixed_071 | 0.534 |
| random_gate_matched (24.7%) | 0.494 |
| gaincond_dynamic | 0.479 |
| dynamic_homeostatic | 0.251 |
| dynamic_shuffled | 0.205 |
| gaincond_shuffled | 0.183 |
| no_feedback | −0.005 |

- **F1 triggered (again):** dynamic_oracle − fixed = **−0.027**
  [−0.040, −0.015], p=4e-4. Even cheating regime-optimal gain switching
  loses to holding g fixed. Homeostatic far worse (−0.358).
- **F2 not triggered — surprise timing is real:** surprise_gate −
  random_gate = **+0.102** [+0.098, +0.107], p≈1e-20, at identical update
  counts. Gemini's "it just updated less" critique is answered: updating
  *when surprised* carries the effect. But surprise_gate still trails
  full updating (−0.012 vs fixed) — it buys 98% of performance at 25% of
  readout updates, it does not beat full updates here.
- **F3 timing real but effect negligible here:** surprise_precision −
  shuffled = +0.0005 [+0.00047, +0.00052]; vs fixed +0.0007. Consistent
  across seeds, practically zero. Grok's +0.037 precision win did **not**
  reproduce at magnitude in this regularised harness — precision claim
  weakens to "directionally positive, tiny."
- **F4 split verdict — conditioning rescues delay, destroys amplitude:**
  pooled gaincond_dynamic − dynamic_oracle = −0.102, but per benchmark:
  B1 delay **+0.184 vs fixed** [+0.164, +0.203] (0.613 vs 0.430 — the only
  condition to beat fixed anywhere volatile); B3 combined +0.004 (tie);
  B2 amplitude **−0.577 vs fixed** (−0.020 vs 0.557, catastrophic).
  Conditioning on g helps when g encodes *which delay*, hurts when g is
  confounded with input amplitude (c·x features blow up / mislead).
  Rescue is regime-specific, not general.
- **F5 not triggered:** ordered − shuffled gain = **+0.377**
  [+0.350, +0.403]. Gain timing matters enormously; wrong-time gain is
  far worse than fixed. Same for gaincond (+0.296).
- **F6 half-triggered:** entry-shuffled W matches original peak almost
  exactly (white 0.928 vs 0.930 at g=0.71; mixed 0.975 vs 0.975) — the
  specific coupling structure carries nothing; generic random recurrence
  at the right spectral radius is the whole effect. But no-feedback
  collapses (white −0.004; mixed 0.564 = input predictability), so it is
  not input filtering: recurrence is necessary, its detailed pattern is not.
- **F7 not triggered:** Pareto frontier (mixed) runs g=0.10→0.94
  (memory 0.690→0.975, energy 16.3→25.6, recovery 1.0→5.1 steps);
  g>0.94 is Pareto-dominated (more energy, less memory, slower recovery).
  Intermediate g is on the frontier, not dominated — but so is low g;
  frontier framing replaces the ratio claim honestly.
- **Readout leakage check (static interpolation):** pooled single readout
  tested at held-out gains: white 0.725; gain-conditioned pooled 0.817;
  per-gain readout 0.930. Conditioning recovers about half the
  per-gain advantage; per-gain training does flatter the static curve.

## Bottom line

What carried what: surprise *timing* is real (+0.102 over matched random);
precision timing is real but negligible here; pure dynamic gain loses even
with an oracle; gain-conditioning is a powerful but regime-specific rescue
(delay +0.184, amplitude −0.577); ordered gain timing matters (+0.377);
specific W structure doesn't, recurrence does; intermediate g sits on the
Pareto frontier, high g is dominated. The Patterned Flow reading that
survives is narrower and sharper: *when* a system updates/tunes matters as
much as how strongly it couples — and conditioning on coupling state helps
only when that state isn't confounded with input scale. Edge-of-chaos
reservoir theory still predicts the static peak; nothing here is unique
evidence for Patterned Flow, and nothing is proven.

## Files
- `PROTOCOL.md` — pre-registration + amendment
- `src/ablation.py`, `src/analyze.py`
- `results/online_trials.csv` (1,040), `results/static_trials.csv` (2,640)
- `results/ablation_summary.json`, `results/ablation_plot.png`
