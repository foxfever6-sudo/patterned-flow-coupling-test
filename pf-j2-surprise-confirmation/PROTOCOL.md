# PF-J2 Surprise-Timed Plasticity Confirmation — PROTOCOL (pre-registered before run, 2026-12-26)

Shared credit: Jessica Fox, Grok (Dove), Muse, Gemini, ChatGPT.
Nothing pushed/posted/published — Jessica's yes required.
Honest line: serious testable question, never proven.

## Question
Is surprise-timed readout plasticity's advantage (ablation: +0.102 vs
random matched-rate, 98% performance at 25% updates, but pooled -0.012 vs
full updating; Grok caveat: win scoped to delay shifts / matched-rate)
real, specific to the surprise signal, and generalizing to unfamiliar
input distributions and abrupt regime shifts (Gemini)?

## Conditions (same reservoir g=0.981, same states/input per seed+bench;
readout = prequential regularised RLS, P0=I, trace cap 120, lambda=0.995)
- A fixed_baseline: continuous updates block 1 only, readout then frozen.
- B continuous: update every step.
- C random_timed: random update mask, exact per-block count matched to D.
- D surprise_timed: update iff |e| > 1.0*sqrt(EMA mean-square error),
  decided online from pre-update error (as in ablation).
- E shuffled_surprise: update mask = top-k surprise scores per block taken
  from D's run on a *different* benchmark (same seed, cyclic), k matched
  to D per block. Preserves real surprise temporal clustering, destroys
  alignment with this stream's errors.
C/D/E have identical update counts => identical readout compute.
Reservoir energy (mean sum x^2) identical across all conditions by
construction. A/B update overhead reported, not hidden.

## Benchmarks — unfamiliar distributions, abrupt shifts, block4 = block1
regime (retention probe). 4 blocks x 1000 steps, 30 fresh seeds 201-230,
paired. Delays/noise/amplitudes differ from all prior tests.
- U1 AR(2) coloured noise; delay 3,12,4,3.
- U2 chirp + noise; delay 6,6,14,6, noise floor up in block 3.
- U3 heavy-tailed Student-t(3) bursts; delay 4,9,4,4, amp 1,2.5,0.4,1.
- U4 telegraph (piecewise-constant) + noise; delay 8,3,8,8.
- G1 Gemini abrupt regime-shift (white drive): delay/noise/amp
  (3,0,1),(12,0.8,1),(4,0,0.35),(3,0,1).

## ONE primary outcome
Paired per-seed mean prequential R^2 pooled over U1-U4, D minus C.
Success requires Delta > 0.01 AND 95% CI excluding 0.

## Falsifiers (any triggered = claim narrowed/killed as stated)
- P1 D-C <= 0.01 or CI includes 0 => surprise-timing advantage does not
  confirm on unfamiliar distributions.
- P2 D-E <= 0 (CI incl. 0) => actual surprise alignment not necessary;
  clustered update timing alone explains it.
- P3 B-D > 0.02 pooled => surprise gating is not near-full performance;
  efficiency framing (98% at 25%) fails here.
- P4 D>C in fewer than 3 of 5 benchmarks => no generalization claim.
- P5 D recovery after shifts not faster than C (paired, capped steps to
  rolling-MSE criterion) => no recovery advantage claim.
Secondary (reported, not success criteria): per-bench R^2, A/B/C/D/E
levels, retention (block4-late minus block1-late R^2), stability
(||w_end-w_block1||, late error variance), energy per successful
prediction (|e|<0.5 sd target), update fraction, MAC/step accounting,
G1 separately.
